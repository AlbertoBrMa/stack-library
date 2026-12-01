# Interbloqueos y otros males

Los cerrojos de los capítulos 13 y 14 arreglan las condiciones de carrera, pero traen fallos propios. El más famoso es el **interbloqueo** (*deadlock*): dos hilos que se esperan mutuamente y no avanzan nunca. No da error ni consume CPU; el programa simplemente se queda quieto, y suele pasar solo con carga, en producción, un día de cada cien.

Verás cómo se produce un interbloqueo y las cuatro condiciones que lo hacen posible, las tres estrategias para tratarlo (prevenir, evitar, detectar), lo que hacen las bases de datos, otros males de la concurrencia (*livelock*, inanición, inversión de prioridad, con la historia del Mars Pathfinder), el problema de los filósofos y las herramientas para encontrar un interbloqueo en un proceso vivo.

## Un interbloqueo de verdad

Dos operaciones de un mismo servicio: `transferir` coge el cerrojo de las cuentas y luego el del historial; `auditar`, al revés. Si cada una coge su primer cerrojo a la vez, cada una espera el que tiene la otra, para siempre. Para que el ejemplo no se cuelgue, el segundo `acquire` lleva un tiempo de espera, y dos barreras (capítulo 14) fuerzan el peor intercalado:

```python
import threading

cuentas = threading.Lock()
historial = threading.Lock()
ambos_tienen_uno = threading.Barrier(2)
ambos_lo_han_intentado = threading.Barrier(2)
consiguio = {}

def tarea(nombre, primero, segundo):
    with primero:
        ambos_tienen_uno.wait()                 # cada uno tiene ya su primer cerrojo
        ok = segundo.acquire(timeout=0.5)       # sin timeout, esperaría para siempre
        consiguio[nombre] = ok
        if ok:
            segundo.release()
        ambos_lo_han_intentado.wait()           # nadie suelta antes de tiempo

hilos = [
    threading.Thread(target=tarea, args=("transferir", cuentas, historial)),
    threading.Thread(target=tarea, args=("auditar", historial, cuentas)),
]
for h in hilos:
    h.start()
for h in hilos:
    h.join()
print(sorted(consiguio.items()))  # => [('auditar', False), ('transferir', False)]
```

Ninguno consigue su segundo cerrojo. Sin las barreras, el interbloqueo solo aparecería si los dos hilos coincidieran justo en la ventana entre el primer y el segundo `acquire`, que es lo que lo hace tan traicionero: puede pasar millones de veces bien.

Un caso degenerado es el **autointerbloqueo**: un hilo que coge dos veces el mismo cerrojo no recursivo se espera a sí mismo. `threading.Lock` no detecta nada (con `timeout`, devuelve `False`); `threading.RLock` lo permite a propósito. En C, el *mutex* normal de glibc se queda bloqueado para siempre, pero un *mutex* de tipo `PTHREAD_MUTEX_ERRORCHECK` lo detecta:

```c
#define _GNU_SOURCE
#include <pthread.h>
#include <stdio.h>
#include <string.h>

int main(void) {
    pthread_mutexattr_t atributos;
    pthread_mutex_t m;
    pthread_mutexattr_init(&atributos);
    pthread_mutexattr_settype(&atributos, PTHREAD_MUTEX_ERRORCHECK);
    pthread_mutex_init(&m, &atributos);

    pthread_mutex_lock(&m);
    int error = pthread_mutex_lock(&m);            // el mismo hilo, otra vez
    printf("segundo lock: %s\n", strerrorname_np(error));  // => segundo lock: EDEADLK
    pthread_mutex_unlock(&m);
    pthread_mutex_destroy(&m);
    return 0;
}
```

Las funciones de pthreads no usan `errno`: devuelven el código de error directamente. `strerrorname_np` (glibc 2.32 o posterior) da su nombre simbólico.

## Las cuatro condiciones de Coffman

En 1971, Coffman, Elphick y Shoshani describieron las cuatro condiciones que tienen que darse **a la vez** para que haya un interbloqueo. Si rompes una, no puede haberlo:

| Condición | Qué significa | Cómo romperla |
|---|---|---|
| **Exclusión mutua** | el recurso solo lo usa uno a la vez | recursos compartibles (lectores, datos inmutables) |
| **Retener y esperar** | tienes uno y esperas otro sin soltarlo | pedirlos todos de golpe, o soltar y reintentar |
| **Sin expropiación** | nadie puede quitarte un recurso | *timeouts*, abortar a uno (bases de datos) |
| **Espera circular** | A espera a B, que espera a A (o un ciclo más largo) | un **orden global** de los cerrojos |

La primera casi nunca se puede romper (un cerrojo existe para excluir). La tercera es lo que hace el `timeout` del ejemplo, a costa de que el código sepa qué hacer cuando falla. La cuarta es la que se rompe en la práctica.

El estado se dibuja como un **grafo de espera** (*wait-for graph*): un nodo por hilo y una flecha de A a B si A espera un recurso que tiene B. **Hay interbloqueo si y solo si hay un ciclo** (con recursos de una sola unidad, como los cerrojos). Detectarlo es un recorrido en profundidad:

```python
def ciclo(espera):
    """espera: {hilo: hilo al que espera}. Devuelve un ciclo o None."""
    for inicio in espera:
        camino = [inicio]
        actual = espera.get(inicio)
        while actual is not None:
            if actual in camino:
                return camino[camino.index(actual):] + [actual]
            camino.append(actual)
            actual = espera.get(actual)
    return None

print(ciclo({"T1": "T2", "T2": "T3"}))  # => None
print(ciclo({"T1": "T2", "T2": "T3", "T3": "T1", "T4": "T1"}))  # => ['T1', 'T2', 'T3', 'T1']
```

Cada hilo espera a lo sumo a uno, así que basta seguir las flechas. T4 está bloqueado, pero no forma parte del ciclo: se liberará en cuanto se rompa.

## Prevención: un orden global de cerrojos

La regla que evita casi todos los interbloqueos reales: **todos los hilos cogen los cerrojos en el mismo orden**. Si siempre se coge `cuentas` antes que `historial`, nadie puede tener `historial` y esperar `cuentas`, y no puede formarse un ciclo. Cuando el orden no sale del diseño (transferir de la cuenta A a la B y de la B a la A), se impone uno arbitrario pero fijo, por ejemplo por identificador:

```python
from contextlib import ExitStack

def en_orden(*cerrojos):
    pila = ExitStack()
    for c in sorted(cerrojos, key=id):   # el mismo orden para todos los hilos
        pila.enter_context(c)
    return pila

saldos = {"A": 100, "B": 100}
cerrojo_de = {"A": threading.Lock(), "B": threading.Lock()}

def transfiere(origen, destino, n):
    with en_orden(cerrojo_de[origen], cerrojo_de[destino]):
        saldos[origen] -= n
        saldos[destino] += n

hilos = [threading.Thread(target=lambda o=o, d=d: [transfiere(o, d, 1) for _ in range(5000)])
         for o, d in (("A", "B"), ("B", "A"))]
for h in hilos:
    h.start()
for h in hilos:
    h.join()
print(saldos)  # => {'A': 100, 'B': 100}
```

Los dos hilos transfieren en sentidos opuestos 5.000 veces y no se bloquean nunca. Las bases de datos aplican lo mismo cuando recomiendan actualizar las filas en un orden fijo (por clave primaria). El kernel de Linux lo comprueba automáticamente con **lockdep**, un validador que, en los kernels compilados para depuración, registra en qué orden se cogen las clases de cerrojos y avisa en `dmesg` en cuanto ve dos órdenes contradictorios, aunque el interbloqueo no haya llegado a pasar.

## Evitación: el algoritmo del banquero

La **evitación** es más ambiciosa: dejar que se den las cuatro condiciones, pero no conceder nunca una petición que pueda llevar a un interbloqueo. El método clásico es el **algoritmo del banquero** de Dijkstra. Cada proceso declara de antemano el máximo de cada recurso que llegará a pedir. Ante una petición, el sistema simula concederla y comprueba si el estado resultante es **seguro**: si existe algún orden en el que todos los procesos pueden terminar, pidiendo cada uno su máximo y devolviendo después todo lo que tiene. Si lo hay, concede; si no, el proceso espera aunque los recursos estén libres. Es lo que hace un banquero prudente con los créditos: no presta si, en el peor caso, no podría atender a todos los clientes.

En la práctica casi no se usa en sistemas operativos de propósito general: exige conocer de antemano los máximos de cada proceso, que el número de procesos sea fijo y comprobar en cada petición, con un coste que crece con procesos por recursos. Linux no hace nada parecido con los cerrojos de tus programas. Su valor es conceptual: separa **estado inseguro** (podría acabar en interbloqueo) de **interbloqueo** (ya ha pasado).

## Detección y recuperación: lo que hacen las bases de datos

La tercera estrategia es dejar que ocurra, **detectarlo** y **romperlo**. Es lo que hace PostgreSQL con los bloqueos de filas (*Bases de datos relacionales por dentro*, capítulo 18): cuando una transacción lleva esperando un bloqueo más de `deadlock_timeout` (1 s por defecto), construye el grafo de espera, busca un ciclo y, si lo hay, **aborta una** de las transacciones para que las demás sigan. Es la expropiación de la tabla de Coffman. Dos transacciones que actualizan las filas 1 y 2 en orden opuesto, contra el PostgreSQL 19 del autor:

```text
psycopg.errors.DeadlockDetected: deadlock detected
DETAIL:  Process 10474 waits for ShareLock on transaction 32211; blocked by process 10475.
Process 10475 waits for ShareLock on transaction 32210; blocked by process 10474.
HINT:  See server log for query details.
CONTEXT:  while updating tuple (0,2) in relation "c15_cuentas"
```

La otra transacción hizo `COMMIT` sin problemas, y todo tardó 1,01 s: el `deadlock_timeout`. El `DETAIL` es el ciclo del grafo. Para tu código, la consecuencia práctica es que **un interbloqueo en la base de datos es un error recuperable** (SQLSTATE `40P01`): la transacción abortada se puede reintentar, igual que un error de serialización. Un servicio robusto reintenta esas transacciones, y uno bien diseñado las evita actualizando en orden.

Dentro de un proceso, en cambio, nadie detecta ciclos entre tus `threading.Lock` o tus `pthread_mutex_t`: un interbloqueo de hilos dura hasta que reinicias el proceso.

## *Livelock* e inanición

Arreglar un interbloqueo con «si no consigo el segundo cerrojo, suelto el primero y reintento» rompe la condición de retener y esperar, pero puede producir un ***livelock***: los dos hilos sueltan a la vez, reintentan a la vez y vuelven a chocar, una y otra vez. A diferencia del interbloqueo, los hilos **están activos** (gastan CPU), pero no avanzan, como dos personas que se apartan hacia el mismo lado en un pasillo. La solución es romper la simetría con una **espera aleatoria** que crece con cada intento (*exponential backoff with jitter*), la misma que usaba Ethernet ante colisiones y la que debería usar tu cliente HTTP al reintentar contra una API saturada.

La **inanición** (*starvation*) es que un hilo concreto no avance nunca porque los demás siempre se le adelantan, aunque el sistema en conjunto sí avance. Ya has visto dos casos: el escritor ante un flujo continuo de lectores en el `rwlock` de glibc (capítulo 14) y un cerrojo sin ninguna equidad, donde quien acaba de soltarlo lo vuelve a coger antes de que el que esperaba se despierte (por eso el `PyMutex` de CPython se lo entrega directamente al que lleva más de 1 ms esperando, capítulo 13). El requisito de **espera acotada** del capítulo 13 es justo la garantía contra la inanición.

## Inversión de prioridad y el Mars Pathfinder

En sistemas con prioridades estrictas (los de tiempo real, o `SCHED_FIFO` en Linux, capítulo 6) aparece un problema más sutil. Tres tareas: **A** de prioridad alta, **M** media y **B** baja, y un cerrojo que comparten A y B:

```text
t0  B coge el cerrojo
t1  A despierta, expulsa a B, pide el cerrojo y se duerme esperándolo
t2  M despierta: tiene más prioridad que B, así que la expulsa
t3  M se ejecuta todo lo que quiere; B no avanza y no suelta;
    A, la más prioritaria, espera a M sin compartir nada con ella
```

Es la **inversión de prioridad**: una tarea de prioridad media retrasa indefinidamente a una de prioridad alta. Le pasó al **Mars Pathfinder** en julio de 1997, días después de aterrizar en Marte. Según el relato de Mike Jones (diciembre de 1997), basado en la charla de David Wilner, de Wind River, en el IEEE Real-Time Systems Symposium: el sistema operativo era VxWorks; la tarea de alta prioridad gestionaba el «bus de información», protegido por un *mutex* que también cogía una tarea de baja prioridad de datos meteorológicos; una tarea de comunicaciones de prioridad media se interponía, y un temporizador de vigilancia (*watchdog*), al ver que la tarea del bus llevaba demasiado tiempo sin ejecutarse, **reiniciaba el sistema entero**. Los ingenieros del JPL lo reprodujeron en una réplica en tierra con el trazado de eventos de VxWorks activado. El *mutex* se había creado con la herencia de prioridad desactivada; como el intérprete de C de VxWorks seguía activo en la nave, subieron un pequeño programa que cambió ese parámetro, y los reinicios cesaron.

La **herencia de prioridad** es el arreglo estándar: mientras una tarea de alta prioridad espera un cerrojo, la que lo tiene **hereda** temporalmente esa prioridad, de modo que M ya no puede expulsarla; al soltar el cerrojo, vuelve a la suya. En POSIX se pide con `pthread_mutexattr_setprotocol(&atributos, PTHREAD_PRIO_INHERIT)`, y Linux lo implementa con los futex PI (`FUTEX_LOCK_PI`, donde el entero guarda el identificador del dueño para que el kernel sepa a quién subirle la prioridad) y, dentro del kernel, con los `rt_mutex`, la base de PREEMPT_RT, integrado en Linux en la 6.12. `threading.Lock` no tiene herencia de prioridad; con el planificador normal (EEVDF, capítulo 6) no hay prioridades estrictas y el problema se diluye, pero sigue existiendo en forma de latencias raras cuando mezclas hilos con `nice` distintos.

## Los filósofos comensales

El problema con el que Dijkstra resumió todo esto (1965, en la versión de Hoare): cinco filósofos alrededor de una mesa redonda, con un tenedor entre cada dos. Para comer, cada uno necesita los dos tenedores de sus lados. Si todos cogen a la vez el de su izquierda, todos esperan el de la derecha: **espera circular**, interbloqueo.

Las soluciones son las de este capítulo: un **orden global** (numerar los tenedores y coger siempre primero el de número menor, así que un filósofo coge en orden distinto que los demás y rompe el ciclo), un **camarero** (un semáforo que deja sentarse a cuatro como mucho: alguno siempre tendrá dos tenedores), o soltar y reintentar con espera aleatoria. Con el orden global:

```python
N = 5
tenedores = [threading.Lock() for _ in range(N)]
comidas = [0] * N

def filosofo(i):
    izquierdo, derecho = i, (i + 1) % N
    primero, segundo = sorted((izquierdo, derecho))   # siempre el menor antes
    for _ in range(2000):
        with tenedores[primero], tenedores[segundo]:
            comidas[i] += 1                           # come

mesa = [threading.Thread(target=filosofo, args=(i,)) for i in range(N)]
for f in mesa:
    f.start()
for f in mesa:
    f.join()
print(comidas)  # => [2000, 2000, 2000, 2000, 2000]
```

El filósofo 4 tiene a su izquierda el tenedor 4 y a su derecha el 0; con la regla, coge primero el 0, al revés que los demás. Ese único cambio hace imposible el ciclo. La versión ingenua (`with tenedores[izquierdo], tenedores[derecho]`) se colgaría tarde o temprano, por eso no está aquí sin *timeout*.

## Encontrar un interbloqueo en un proceso vivo

Un proceso interbloqueado no da errores: no consume CPU y no responde. Lo primero es confirmar que está esperando y en qué. Con el programa en C del ejemplo de `transferir` y `auditar` (cada hilo coge su primer *mutex*, duerme un segundo y pide el otro):

```bash
ps -L -o pid,lwp,stat,wchan:20,comm -p "$PID"
```

```text
    PID     LWP STAT WCHAN                COMMAND
 652475  652475 SNl  futex_wait           interbloqueo
 652475  652477 SNl  futex_wait           interbloqueo
 652475  652478 SNl  futex_wait           interbloqueo
```

`-L` muestra un renglón por hilo; los tres están en estado S (durmiendo) y la columna `WCHAN` (también en `/proc/<pid>/task/<tid>/wchan`) dice en qué función del kernel: `futex_wait`. Esperar en un futex es esperar un cerrojo, una condición o un `join` (el hilo principal). Para saber cuál, **gdb**. En esta máquina, Yama (`/proc/sys/kernel/yama/ptrace_scope` = 1) solo deja depurar procesos hijos, así que lanzo el programa desde gdb y lo interrumpo cuando se cuelga (salida recortada):

```bash
timeout -s INT 3 gdb -q -batch -ex run -ex "thread apply all bt" \
    -ex "print cuentas.__data.__owner" -ex "print historial.__data.__owner" ./interbloqueo
```

```text
Thread 3 (Thread 0x7ffff73fe6c0 (LWP 652613) "interbloqueo"):
#1  0x00007ffff7cb0c5d in pthread_mutex_lock () from /usr/lib/libc.so.6
#2  0x0000555555555208 in auditar (arg=0x0) at interbloqueo.c:19
Thread 2 (Thread 0x7ffff7bff6c0 (LWP 652612) "interbloqueo"):
#1  0x00007ffff7cb0c5d in pthread_mutex_lock () from /usr/lib/libc.so.6
#2  0x00005555555551cd in transferir (arg=0x0) at interbloqueo.c:11
…
$1 = 652612
$2 = 652613
```

Los dos hilos están en `pthread_mutex_lock`, y el campo `__owner` del `pthread_mutex_t` de glibc guarda el identificador del hilo que lo tiene: `cuentas` es del 652612 (el que espera en `transferir`, línea 11) y `historial` del 652613. Ya tienes el ciclo. En un proceso que no lanzaste tú hace falta `gdb -p <pid>` con permisos (o `ptrace_scope` a 0).

En **Python**, gdb enseña los marcos del intérprete en C, no tu código. Hay tres opciones:

- **`faulthandler.dump_traceback_later(segundos)`**: un hilo vigilante de la biblioteca estándar que, si el programa no lo cancela antes, vuelca la pila de **todos** los hilos. Es una alarma barata para tareas que no deberían tardar más de cierto tiempo.
- **`faulthandler.register(signal.SIGUSR1)`** al arrancar: después, `kill -USR1 <pid>` vuelca las pilas sin parar el proceso.
- **`py-spy dump --pid <pid>`**: lee la memoria del proceso desde fuera y muestra la pila de Python de cada hilo, sin modificar el programa (necesita los mismos permisos de `ptrace` que gdb). No está instalado en mi máquina, así que no enseño su salida.

```python
import faulthandler
import tempfile

ocupado = threading.Lock()
ocupado.acquire()

def atascado():
    ocupado.acquire(timeout=2)     # se queda «colgado» 2 segundos

hilo = threading.Thread(target=atascado)
with tempfile.TemporaryFile("w+") as volcado:
    faulthandler.dump_traceback_later(0.5, file=volcado)   # alarma a los 0,5 s
    hilo.start()
    hilo.join()
    faulthandler.cancel_dump_traceback_later()
    volcado.seek(0)
    texto = volcado.read()
ocupado.release()
print("in atascado" in texto)  # => True
```

Ejecutando los bloques de este capítulo como un solo programa, `capitulo15.py`, con 3.14, el volcado es este (recortado, con la ruta acortada):

```text
Timeout (0:00:00.500000)!
Thread 0x00007ffbb37fe6c0 [Thread-10 (atas] (most recent call first):
  File "…/capitulo15.py", line 92 in atascado
  File "/usr/lib/python3.14/threading.py", line 1025 in run
…
Thread 0x00007ffbba4ecbc0 [python] (most recent call first):
  File "/usr/lib/python3.14/threading.py", line 1134 in join
  File "…/capitulo15.py", line 98 in <module>
```

Cada hilo con su pila y la línea exacta donde espera. El nombre sale cortado porque es el que CPython (desde 3.14) le pone al hilo en el sistema operativo, y Linux limita esos nombres a 15 caracteres (los que ves también en `ps -L` y en `/proc/<pid>/task/<tid>/comm`). En un servidor, lo habitual es exponer esto por una señal y mirar los volcados cuando un *worker* deja de responder.

## Resumen

- Un **interbloqueo** es una espera circular: cada hilo tiene un recurso y espera el de otro. No da error ni gasta CPU.
- Las **cuatro condiciones de Coffman**: exclusión mutua, retener y esperar, sin expropiación y espera circular. Rompe una y desaparece.
- Un **ciclo en el grafo de espera** es un interbloqueo.
- **Prevenir**: un **orden global** de cerrojos (lockdep lo comprueba en el kernel). **Evitar**: el banquero, más teórico que práctico. **Detectar y recuperar**: lo que hace PostgreSQL tras `deadlock_timeout`, abortando una transacción (`40P01`, reintentable).
- ***Livelock***: hilos activos que no avanzan; se rompe con esperas aleatorias. **Inanición**: un hilo que nunca entra.
- **Inversión de prioridad**: una tarea media retrasa a una alta a través de una baja con el cerrojo (Mars Pathfinder, 1997). Se arregla con **herencia de prioridad** (`PTHREAD_PRIO_INHERIT`, futex PI).
- **Filósofos comensales**: el orden global rompe el ciclo.
- Para diagnosticar: `ps -L`/`wchan`, gdb (`thread apply all bt`, el `__owner` del *mutex*), `faulthandler` y `py-spy dump` en Python.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un hilo coge el cerrojo A y espera una respuesta por una <code>queue.Queue</code>; el hilo que debe responder necesita el cerrojo A para preparar la respuesta. ¿Es un interbloqueo aunque solo haya un cerrojo? ¿Qué condiciones de Coffman se cumplen?</summary>

Sí. El grafo de espera tiene un ciclo: el primer hilo espera un elemento de la cola que solo pondrá el segundo, y el segundo espera el cerrojo A, que tiene el primero. Los «recursos» no tienen por qué ser cerrojos: un mensaje, un hueco en un *buffer* acotado o una conexión de un *pool* también cuentan. Se cumplen las cuatro: A es exclusivo, el primer hilo retiene A mientras espera, nadie puede quitárselo y la espera es circular.

La regla que lo evita: **no esperes nada con un cerrojo cogido** (ni una cola, ni una respuesta de red, ni un `join`). Suelta el cerrojo antes de esperar, o usa una variable de condición, cuyo `wait` lo suelta por ti.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe el camarero de los filósofos: un semáforo que solo deja que se sienten cuatro a la vez, y comprueba que todos comen aunque cada uno coja primero el tenedor izquierdo.</summary>

```python
camarero = threading.Semaphore(N - 1)
comidas = [0] * N

def filosofo_con_camarero(i):
    izquierdo, derecho = i, (i + 1) % N
    for _ in range(2000):
        with camarero:                               # como mucho 4 en la mesa
            with tenedores[izquierdo], tenedores[derecho]:
                comidas[i] += 1

mesa = [threading.Thread(target=filosofo_con_camarero, args=(i,)) for i in range(N)]
for f in mesa:
    f.start()
for f in mesa:
    f.join()
print(comidas)  # => [2000, 2000, 2000, 2000, 2000]
```

Con cuatro filósofos y cinco tenedores, por el principio del palomar al menos uno de los sentados tiene libres sus dos tenedores: puede comer, soltarlos y dejar avanzar a los demás. El ciclo necesitaría a los cinco sentados. Se rompe la espera circular limitando cuántos compiten, sin imponer un orden. Es la misma idea que limitar los *workers* que pueden coger conexiones de un *pool* pequeño.
</details>

<details class="ej" markdown="1">
<summary>3. Un trabajo nocturno en Python actualiza filas de <code>pedidos</code> en lotes de 500, en el orden en que llegan de una cola, con varios procesos en paralelo. A veces falla con «deadlock detected». ¿Qué pasa y cómo lo arreglas?</summary>

Cada proceso bloquea las filas de su lote en un orden distinto (el de la cola). Si el proceso 1 ha bloqueado la fila 10 y quiere la 20, y el proceso 2 ha bloqueado la 20 y quiere la 10, hay un ciclo; PostgreSQL lo detecta pasado `deadlock_timeout` y aborta una de las dos transacciones.

Dos arreglos, mejor juntos. **Prevenir**: ordena cada lote por clave primaria antes de actualizar (`sorted(lote, key=lambda p: p.id)`, o `SELECT … ORDER BY id FOR UPDATE` al principio de la transacción): con un orden global no hay ciclos. **Recuperar**: captura el error de SQLSTATE `40P01` (en psycopg, `errors.DeadlockDetected`) y reintenta la transacción entera con una espera aleatoria corta. Lotes más pequeños también reducen la ventana en la que dos procesos pueden chocar.
</details>
