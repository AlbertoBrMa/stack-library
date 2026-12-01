# Hilos

Un proceso tiene su propio espacio de direcciones, sus descriptores y sus credenciales (capítulo 4). Ese aislamiento es justo lo que quieres entre tu navegador y tu editor, pero estorba cuando un mismo programa quiere hacer varias cosas a la vez sobre los mismos datos: un servidor que atiende cien peticiones contra la misma caché, un programa que calcula en los 16 núcleos sobre la misma matriz. Con procesos, compartir esos datos obliga a copiarlos o a montar memoria compartida (capítulos 9 y 16). Los **hilos** resuelven el problema al revés: varios flujos de ejecución **dentro del mismo proceso**, que ven la misma memoria sin hacer nada.

Al terminar sabrás qué comparten los hilos y qué tiene cada uno, por qué en Linux un hilo es casi un proceso (la misma llamada, `clone`, con otras opciones), cómo se crean en C con pthreads, cómo funciona la memoria local de cada hilo (y por qué `errno` no se pisa entre hilos), en qué se diferencian de las corrutinas de asyncio y cuánto cuesta crear un hilo comparado con un proceso.

## Qué comparten los hilos y qué no

Un hilo es **un flujo de ejecución**: un contador de programa que avanza, unos registros y una pila donde guardar las variables locales y las direcciones de vuelta de las funciones (capítulo 17 de *Cómo funciona un ordenador*). Todo lo demás es del proceso y lo comparten todos sus hilos:

| De cada hilo | Del proceso (compartido) |
|---|---|
| registros, incluido el contador de programa | espacio de direcciones: código, datos globales, montículo |
| su pila (variables locales) | descriptores de fichero abiertos |
| su identificador (TID) | directorio actual, `umask`, credenciales |
| su máscara de señales (capítulo 7) | manejadores de señales |
| su almacenamiento local (TLS, `errno`) | límites de recursos, PID |

La consecuencia práctica de la columna derecha: si un hilo hace `os.chdir`, cambia el directorio de todos; si un hilo cierra un descriptor, los demás lo pierden; y si un hilo escribe en una lista global, los demás ven el cambio al instante. En Python:

```python
import os
import threading

vistos = []                     # global: la ven todos los hilos

def trabajo(n):
    doble = n * 2               # local: vive en la pila de este hilo
    vistos.append((n, doble, threading.get_native_id()))

hilos = [threading.Thread(target=trabajo, args=(i,)) for i in range(3)]
for h in hilos:
    h.start()
for h in hilos:
    h.join()                    # esperar a que terminen todos

print(sorted((n, d) for n, d, _ in vistos))  # => [(0, 0), (1, 2), (2, 4)]
print(threading.get_native_id() == os.getpid())  # => True
print(os.getpid() in {tid for _, _, tid in vistos})  # => False
```

Los tres hilos escribieron en la misma lista sin pasarse nada. `get_native_id()` devuelve el **TID**, el identificador que el kernel da a cada hilo: el del principal coincide con el PID. Escribir a la vez en los mismos datos es también el origen de las **condiciones de carrera** (capítulo 13).

## En Linux, un hilo es una tarea más

Para el kernel de Linux solo existen **tareas** (`task_struct`, capítulo 4): lo que distingue un proceso de un hilo es **qué comparte** la tarea nueva con la que la creó. Las dos se crean con la misma llamada, `clone` (o `clone3`), con distintos *flags*. Mira qué hace Python al crear un hilo y al hacer `fork`:

```bash
strace -f -o traza.txt -e trace=clone,clone3 python3 -c '
import os, threading
t = threading.Thread(target=print, args=("hola",)); t.start(); t.join()
if os.fork() == 0: os._exit(0)
os.wait()'
```

```text
589039 clone3({flags=CLONE_VM|CLONE_FS|CLONE_FILES|CLONE_SIGHAND|
       CLONE_THREAD|CLONE_SYSVSEM|CLONE_SETTLS|CLONE_PARENT_SETTID|
       CLONE_CHILD_CLEARTID, …, stack=0x7f9a69dff000,
       stack_size=0x7fff40, tls=0x7f9a6a5ff6c0} …) = 589040
589039 clone(child_stack=NULL, flags=CLONE_CHILD_CLEARTID|
       CLONE_CHILD_SETTID|SIGCHLD, …) = 589041
```

(Salida recortada y partida en líneas.) La primera llamada es el hilo; la segunda, el `fork`. Los *flags* dicen qué se comparte en vez de copiarse (`man 2 clone`):

| *Flag* | Qué comparte la tarea nueva |
|---|---|
| `CLONE_VM` | el espacio de direcciones (sin él, copia al escribir) |
| `CLONE_FS` | directorio actual, raíz y `umask` |
| `CLONE_FILES` | la tabla de descriptores |
| `CLONE_SIGHAND` | los manejadores de señales |
| `CLONE_THREAD` | el **grupo de hilos**: mismo PID, no avisa con SIGCHLD |
| `CLONE_SETTLS` | le da su propio bloque de memoria local (TLS) |

El `fork` no pasa ninguno: copia todo y pide SIGCHLD para el padre cuando el hijo termine. El hilo comparte casi todo y recibe su propia **pila**: `stack_size=0x7fff40` son 8 MiB, que glibc reservó antes con `mmap`. Otros *flags* (`CLONE_NEWPID`, `CLONE_NEWNS`…) crean la tarea en otros *namespaces*: la base de los contenedores (capítulo 23).

Con `CLONE_THREAD`, las tareas forman un **grupo de hilos**. Lo que llamamos PID es en realidad el identificador del grupo (en el kernel, `tgid`), y cada tarea tiene además su propio TID. Cada hilo aparece como una entrada en `/proc/<pid>/task`:

```python
import os
import threading

def tareas():
    return {int(t) for t in os.listdir(f"/proc/{os.getpid()}/task")}

salir = threading.Event()
hilos = [threading.Thread(target=salir.wait) for _ in range(3)]
antes = tareas()
for h in hilos:
    h.start()
durante = tareas()
salir.set()
for h in hilos:
    h.join()

print(len(durante) - len(antes))  # => 3
print(durante - antes == {h.native_id for h in hilos})  # => True
print(os.getpid() in antes)  # => True
```

`ps` y `top` muestran una línea por grupo; con `-L` (o `H` en `top`), una por hilo, y la columna `NLWP` los cuenta. En mi escritorio, el editor tiene 56 hilos; cada proceso de PostgreSQL, uno solo, porque PostgreSQL usa un proceso por conexión (*Bases de datos relacionales por dentro*, capítulo 21). Este modelo, en el que cada hilo de la biblioteca es una tarea del kernel, se llama **1:1**; en glibc lo implementa NPTL (*Native POSIX Thread Library*) desde Linux 2.6.

## pthreads en C

**pthreads** es la interfaz de hilos de POSIX; ya la usaste en el capítulo 20 de *Cómo funciona un ordenador*. Este programa reparte la suma de un vector entre cuatro hilos; cada uno recibe un puntero a su trozo y deja el resultado en él:

```c
// cc: -pthread
#include <pthread.h>
#include <stdio.h>

#define N 1000000
#define HILOS 4

struct trozo { const int *datos; long desde, hasta, suma; };

static void *sumar(void *arg) {
    struct trozo *t = arg;              // void * → el tipo que sabemos que es
    t->suma = 0;
    for (long i = t->desde; i < t->hasta; i++) t->suma += t->datos[i];
    return NULL;
}

static int datos[N];

int main(void) {
    for (int i = 0; i < N; i++) datos[i] = i % 10;
    pthread_t hilos[HILOS];
    struct trozo trozos[HILOS];
    for (int h = 0; h < HILOS; h++) {
        trozos[h] = (struct trozo){datos, (long)h * N / HILOS,
                                   (long)(h + 1) * N / HILOS, 0};
        pthread_create(&hilos[h], NULL, sumar, &trozos[h]);
    }
    long total = 0;
    for (int h = 0; h < HILOS; h++) {
        pthread_join(hilos[h], NULL);   // esperar antes de leer su resultado
        total += trozos[h].suma;
    }
    printf("total: %ld\n", total);  // => total: 4500000
    return 0;
}
```

Los hilos leen el mismo vector sin copiarlo y cada uno escribe **en su propio** `struct trozo` (si sumaran en una variable compartida, tendrías la carrera del capítulo 13). El hilo principal solo lee `trozos[h].suma` **después** del `join`: `pthread_join` garantiza que todo lo que escribió el hilo es visible para quien lo espera.

Un hilo que termina sin `join` ni `pthread_detach` deja su pila reservada, como un zombi (capítulo 4). Y si el hilo principal sale de `main`, el proceso termina y se lleva por delante a los demás hilos.

La **pila** de cada hilo es una región `mmap` del tamaño que diga `ulimit -s` (8 MiB aquí), más una **página de guarda** sin permisos al final: si un hilo se pasa de su pila, toca la guarda y recibe SIGSEGV en vez de machacar la memoria del vecino. Si el límite es «unlimited», glibc usa 2 MiB (`man pthread_create`). Es memoria virtual: solo ocupa RAM lo que el hilo toque (capítulo 9).

## Cada hilo con su identidad y su memoria local

A veces cada hilo necesita **su propia copia** de una global: un contador, una conexión a la base de datos, el usuario de la petición. Es el **almacenamiento local de hilo** (TLS, *thread-local storage*). En C11 se declara con `_Thread_local` y en el kernel lo hace posible el *flag* `CLONE_SETTLS` que viste en `strace`: cada hilo recibe un bloque de memoria propio, y en x86-64 el registro de segmento `fs` apunta a él. El acceso se compila como «`fs` más un desplazamiento»: el mismo código máquina toca una variable distinta en cada hilo.

El caso más famoso es **`errno`**. Si fuera una variable global de verdad, un hilo podría leer el error que dejó la llamada fallida de otro. POSIX exige que sea local de cada hilo, y glibc lo define como una macro, `(*__errno_location ())`, que devuelve la dirección del `errno` del hilo actual. Este programa lo comprueba, junto con los identificadores:

```c
// cc: -pthread
#define _GNU_SOURCE                      // gettid() y otras extensiones de Linux
#include <errno.h>
#include <pthread.h>
#include <stdio.h>
#include <unistd.h>

static _Thread_local int contador = 0;   // una copia por hilo

struct info { pid_t pid, tid; int *errno_de; int contador; };

static void *trabajo(void *arg) {
    struct info *yo = arg;
    for (int i = 0; i < 1000; i++) contador++;
    yo->pid = getpid();
    yo->tid = gettid();
    yo->errno_de = &errno;               // dirección del errno de este hilo
    yo->contador = contador;
    return NULL;
}

int main(void) {
    struct info a, b;
    pthread_t ha, hb;
    pthread_create(&ha, NULL, trabajo, &a);
    pthread_join(ha, NULL);
    pthread_create(&hb, NULL, trabajo, &b);
    pthread_join(hb, NULL);
    printf("contadores: %d %d %d\n", a.contador, b.contador, contador);  // => contadores: 1000 1000 0
    printf("mismo PID: %d\n", a.pid == getpid() && b.pid == getpid());  // => mismo PID: 1
    printf("TID propio: %d\n", a.tid != getpid() && b.tid != getpid());  // => TID propio: 1
    printf("errno propio: %d\n", a.errno_de != &errno);  // => errno propio: 1
    return 0;
}
```

Con `-std=c17`, glibc esconde las funciones de POSIX y de Linux; `#define _GNU_SOURCE` **antes** de los `#include` le pide que las declare (`gettid` es de Linux, en glibc desde la 2.30). Cada hilo contó hasta 1000 en **su** `contador` y el del principal sigue a 0; comparten PID, pero cada uno tiene su TID y su `errno`.

En Python, el equivalente es `threading.local()`: un objeto cuyos atributos son distintos en cada hilo.

```python
import threading

contexto = threading.local()
atendidas = {}

def atender(peticion):
    contexto.usuario = f"usuario-{peticion}"   # este atributo es solo de este hilo
    atendidas[peticion] = contexto.usuario

hilos = [threading.Thread(target=atender, args=(n,)) for n in range(3)]
for h in hilos:
    h.start()
for h in hilos:
    h.join()

print(atendidas)  # => {0: 'usuario-0', 1: 'usuario-1', 2: 'usuario-2'}
print(hasattr(contexto, "usuario"))  # => False
```

El hilo principal nunca asignó `contexto.usuario`, así que para él no existe. Es lo que hacen Flask o Django para que `request` parezca una global: es local de cada hilo. Pero cuidado con asyncio, donde **un solo hilo** atiende muchas peticiones intercaladas. Ahí `threading.local` no separa nada; para eso existen las `contextvars`, que guardan un valor por tarea de asyncio:

```python
import asyncio
import contextvars

local_hilo = threading.local()
id_peticion = contextvars.ContextVar("id_peticion")

async def con_local(n):
    local_hilo.id = n
    await asyncio.sleep(0)          # cede el turno a las otras corrutinas
    return local_hilo.id

async def con_contextvar(n):
    id_peticion.set(n)
    await asyncio.sleep(0)
    return id_peticion.get()

async def principal(atender):
    return await asyncio.gather(*(atender(n) for n in range(3)))

print(asyncio.run(principal(con_local)))  # => [2, 2, 2]
print(asyncio.run(principal(con_contextvar)))  # => [0, 1, 2]
```

Las tres corrutinas comparten hilo, así que la última en asignar `local_hilo.id` gana; con `ContextVar`, cada tarea de `gather` trabaja sobre su copia del contexto.

## Hilos del kernel, hilos de usuario y corrutinas

«Hilo» se usa para cosas distintas, y conviene separarlas:

- **Hilos planificados por el kernel** (1:1): pthreads, `threading` de Python, los hilos clásicos de Java. El planificador (capítulo 6) los reparte entre núcleos y puede **expulsar** a uno en cualquier instrucción; corren en paralelo, y una llamada bloqueante duerme solo a ese hilo.
- **Hilos del kernel** en sentido estricto: tareas sin espacio de usuario, hijas de `kthreadd` (PID 2), que `ps` muestra entre corchetes: `[ksoftirqd/0]` (trabajo diferido de las interrupciones), `[kswapd0]` (recupera memoria, capítulo 11), `[kworker/…]`. En mi máquina hay 311.
- ***Green threads*** (N:1): una biblioteca reparte N flujos dentro de **un** hilo del kernel cambiando de pila ella misma. Cambiar es baratísimo, pero no hay paralelismo y una llamada bloqueante los para a todos.
- **M:N**: muchos hilos de usuario sobre unos pocos del kernel, con un planificador del lenguaje que convierte las esperas en E/S no bloqueante. Son las *goroutines* de Go y los hilos virtuales de Java (JDK 21).
- **Corrutinas** (`async`/`await` en asyncio y JavaScript): muchos flujos en un hilo, **cooperativos**: solo ceden el turno en un `await`. Las organiza un bucle de eventos sobre `epoll` (capítulo 20; *Python por dentro*, capítulo 21; *JavaScript por dentro*, capítulo 14).

Lo que más importa es **quién decide cuándo se cambia de flujo**. Con hilos del kernel, el planificador, en cualquier momento: dos hilos pueden intercalarse en mitad de `x += 1`. Con corrutinas, tú, en cada `await`: nadie te interrumpe entre dos `await`, pero una corrutina que calcula un segundo sin ceder bloquea a todas (el `async def` que llama a algo síncrono en FastAPI, *FastAPI por dentro*, capítulo 4).

## Cuánto cuesta crear un hilo y un proceso

Crear un hilo es `mmap` de la pila más `clone` compartiendo casi todo. Crear un proceso con `fork` es `clone` copiando la tabla de descriptores y, sobre todo, las **tablas de páginas** del padre, aunque no copie las páginas (capítulo 9). Por eso el coste del `fork` crece con la memoria del proceso y el del hilo no. Medido:

```c
// cc: -pthread
#define _GNU_SOURCE
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

#define N 2000

static void *nada(void *arg) { return arg; }

static double ahora(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec + t.tv_nsec / 1e9;
}

static double con_hilos(void) {
    double t0 = ahora();
    for (int i = 0; i < N; i++) {
        pthread_t h;
        pthread_create(&h, NULL, nada, NULL);
        pthread_join(h, NULL);
    }
    return (ahora() - t0) / N * 1e6;            // µs por hilo
}

static double con_procesos(void) {
    double t0 = ahora();
    for (int i = 0; i < N; i++) {
        pid_t pid = fork();
        if (pid == 0) _exit(0);                 // el hijo termina en el acto
        waitpid(pid, NULL, 0);
    }
    return (ahora() - t0) / N * 1e6;
}

int main(void) {
    printf("hilo:               %5.1f µs\n", con_hilos());
    printf("proceso pequeño:    %5.1f µs\n", con_procesos());
    size_t tam = (size_t)256 << 20;             // 256 MiB
    char *grande = malloc(tam);
    if (grande == NULL) return 1;
    memset(grande, 1, tam);                     // tocarlos: que existan de verdad
    printf("proceso de 256 MiB: %5.1f µs\n", con_procesos());
    printf("hilo (con 256 MiB): %5.1f µs\n", con_hilos());
    free(grande);
    return 0;
}
```

En mi máquina:

```text
hilo:                14.5 µs
proceso pequeño:     92.3 µs
proceso de 256 MiB: 207.8 µs
hilo (con 256 MiB):  15.3 µs
```

Un hilo cuesta unos 15 µs con o sin memoria; un proceso, seis veces más vacío y el doble con 256 MiB que mapear. Aun así, los servidores no crean un hilo por petición: reutilizan un ***pool*** creado al arrancar, porque tener miles vivos también cuesta (pila, trabajo para el planificador).

Elegir entre hilos y procesos es también elegir **aislamiento**: un *segfault* en un hilo tira el proceso entero; si cae un *worker* de gunicorn, el maestro arranca otro (capítulo 4).

## Hilos y `fork` no se llevan bien

¿Qué pasa si un proceso con varios hilos hace `fork`? POSIX responde que el hijo tiene **un solo hilo**, el que llamó a `fork`. Pero la memoria se copia tal cual: si otro hilo tenía cogido un cerrojo (el interno de `malloc`, el de un *logger*), en el hijo queda cerrado para siempre, porque el hilo que lo iba a soltar no existe, y el hijo se cuelga al intentar cogerlo. POSIX solo garantiza que el hijo puede llamar a funciones *async-signal-safe* (capítulo 7) hasta que haga `exec`.

Por eso Python avisa con un `DeprecationWarning` si haces `os.fork()` con más de un hilo vivo (desde la 3.12), y por eso `multiprocessing` dejó de usar `fork` por defecto en Linux en la 3.14:

```python
import multiprocessing

print(multiprocessing.get_start_method())  # => forkserver
```

Con `forkserver` se arranca al principio un proceso servidor limpio, sin hilos, y cada proceso nuevo es un `fork` de ese servidor (*Python por dentro*, capítulo 20). La regla práctica: haz `fork` antes de crear hilos (es lo que hace gunicorn: el maestro crea los *workers* y son ellos los que arrancan sus hilos) o haz `exec` justo después, como una shell (capítulo 8).

## El GIL de CPython y el *free-threading*

Los hilos de `threading` son hilos del kernel de verdad: los acabas de contar en `/proc/<pid>/task`. Pero en la compilación normal de CPython, un cerrojo global, el **GIL**, deja que solo uno ejecute *bytecode* a la vez. El kernel puede tener los dos hilos listos en dos núcleos, pero uno estará esperando el GIL: en mi máquina, con Python 3.14, dos hilos que cuentan hacia atrás desde 20 millones tardan 0,77 s, lo mismo que hacer las dos cuentas seguidas (0,76 s). El GIL se suelta en las llamadas al sistema bloqueantes y en muchas extensiones en C, así que los hilos de Python sí sirven para E/S, que es lo que hace el *pool* de 40 hilos de FastAPI.

Desde la 3.13 existe una compilación **sin GIL** (*free-threaded*, PEP 703), soportada oficialmente desde la 3.14 (PEP 779) pero opcional: se instala aparte (`python3.14t`) y `sys._is_gil_enabled()` devuelve `False`. Los detalles están en *Python por dentro* (capítulo 20); para este libro, lo importante es que el GIL es un cerrojo **del intérprete**: el kernel no sabe nada de él.

## Resumen

- Un hilo tiene sus registros, su pila, su TID, su máscara de señales y su memoria local; comparte con los demás hilos la memoria, los descriptores, el directorio actual y los manejadores de señales.
- En Linux, hilos y procesos son **tareas** creadas con `clone`, y los *flags* deciden qué se comparte. El PID identifica al grupo de hilos; cada hilo está en `/proc/<pid>/task`.
- pthreads (NPTL) es 1:1. `pthread_join` espera y hace visible lo que escribió el hilo; la pila mide lo que diga `ulimit -s` y tiene una página de guarda.
- `_Thread_local` y `threading.local` dan una copia por hilo, y `errno` es local de cada hilo. Con asyncio, un hilo atiende muchas tareas: usa `contextvars`.
- Hilos del kernel, *green threads*, M:N y corrutinas se diferencian en quién decide cuándo se cambia de flujo.
- Crear un hilo cuesta unos 15 µs aquí; un `fork`, varias veces más, y crece con la memoria. Los servidores reutilizan *pools*.
- Tras `fork`, el hijo solo tiene el hilo que lo llamó: haz `fork` antes de crear hilos o `exec` justo después.
- El GIL es un cerrojo del intérprete: los hilos de CPython son reales, pero solo uno ejecuta *bytecode* a la vez.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un hilo hace <code>os.chdir("/tmp")</code> y otro abre <code>"datos.txt"</code> con una ruta relativa. ¿Qué fichero abre? ¿Y si fueran dos procesos?</summary>

El directorio actual es del proceso (los hilos lo comparten por `CLONE_FS`): si el `chdir` llega antes que el `open`, el segundo hilo abre `/tmp/datos.txt`, y como no sabes en qué orden se ejecutan, a veces abrirá uno y a veces otro. Es una carrera sobre el estado del proceso.

Con dos procesos no pasa: `fork` copia el directorio y cada uno tiene el suyo. Por eso, con hilos, se evita `chdir` y se usan rutas absolutas o descriptores de directorio (`dir_fd`, la familia `openat`). Lo mismo vale para `umask` y las variables de entorno.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe una función <code>hilos_de(pid)</code> que devuelva cuántos hilos tiene un proceso, y compruébala con el propio proceso de Python tras lanzar dos hilos que esperan un <code>Event</code>.</summary>

Cada hilo es una entrada en `/proc/<pid>/task`; también podrías leer la línea `Threads:` de `/proc/<pid>/status`.

```python
import os
import threading

def hilos_de(pid):
    with open(f"/proc/{pid}/status") as f:
        for linea in f:
            if linea.startswith("Threads:"):
                return int(linea.split()[1])
    return None

base = hilos_de(os.getpid())
fin = threading.Event()
esperando = [threading.Thread(target=fin.wait) for _ in range(2)]
for h in esperando:
    h.start()
print(hilos_de(os.getpid()) - base)  # => 2
print(hilos_de(os.getpid()) == len(os.listdir(f"/proc/{os.getpid()}/task")))  # => True
fin.set()
for h in esperando:
    h.join()
```

Se compara con `base` porque el intérprete podría tener hilos propios. Es el dato de `ps -o nlwp -p <pid>`.
</details>

<details class="ej" markdown="1">
<summary>3. Un servicio en Python guarda el usuario autenticado en un <code>threading.local()</code>. Lo migras de Flask con hilos a FastAPI con endpoints <code>async def</code> y, bajo carga, empiezan a aparecer datos de un usuario en la respuesta de otro. ¿Por qué?</summary>

Con Flask y hilos, cada petición ocupaba su hilo de principio a fin y `threading.local` separaba bien a los usuarios. En FastAPI, los `async def` corren todos en el **mismo hilo**, el del bucle de eventos, intercalados en cada `await`: una petición asigna su usuario, hace `await` a la base de datos, otra asigna el suyo, y la primera, al continuar, lee el de la segunda. Es el `[2, 2, 2]` del capítulo.

La solución es `contextvars.ContextVar`: cada tarea de asyncio trabaja con su propia copia del contexto, así que cada petición ve su valor aunque compartan hilo. En FastAPI, mejor aún, pasa el usuario con una dependencia (`Depends`). Y en los `def`, que van al *pool* de hilos, un hilo atiende una petición tras otra: un `threading.local` sin limpiar también filtraría datos entre peticiones.
</details>
