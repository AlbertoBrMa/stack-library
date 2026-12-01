# Sincronizar

Un *mutex* (capítulo 13) impide que dos hilos estén a la vez en una sección crítica, pero no sirve para **esperar a que pase algo**: que llegue un elemento a una cola, que se libere una conexión, que todos los hilos terminen una fase. Esperar bien significa dormir sin gastar CPU y despertar justo cuando la condición se cumpla, sin perder avisos por el camino.

En este capítulo verás las herramientas clásicas para eso: **variables de condición**, **semáforos**, cerrojos de **lectores y escritores** y **barreras**, cómo se combinan en el problema del **productor-consumidor**, qué es un **monitor**, por qué los cerrojos de `asyncio` no se mezclan con los de los hilos y por qué el *pool* de conexiones de tu base de datos es un semáforo.

## Esperar sin gastar CPU

Un hilo tiene que esperar a que otro ponga `listo = True`. Lo más directo es preguntar en bucle (*busy waiting*). Lo correcto es dormir en una **variable de condición** hasta que alguien avise. La diferencia se ve en el tiempo de CPU del proceso:

```python
import threading
import time

listo = False
cond = threading.Condition()

def girando():
    while not listo:
        pass

def durmiendo():
    with cond:
        while not listo:
            cond.wait()

def cpu_gastada(espera):
    global listo
    listo = False
    hilo = threading.Thread(target=espera)
    antes = time.process_time()
    hilo.start()
    time.sleep(0.3)                 # el «suceso» tarda 0,3 s en llegar
    with cond:
        listo = True
        cond.notify_all()
    hilo.join()
    return time.process_time() - antes

cpu_girando = cpu_gastada(girando)
cpu_durmiendo = cpu_gastada(durmiendo)
print(cpu_girando > cpu_durmiendo)  # => True
```

`time.process_time()` suma la CPU de todos los hilos del proceso. En mi máquina, 0,306 s girando y 0,000 durmiendo: el hilo que espera en `cond.wait()` está en estado S (capítulo 4), fuera de la cola de ejecución del planificador, y no cuesta nada. Un `time.sleep(0.01)` dentro del bucle sería un apaño intermedio: gasta poco, pero responde tarde (hasta 10 ms) y despierta 100 veces por segundo para nada.

## Variables de condición

Una **variable de condición** es una cola de hilos dormidos esperando a que cambie algo protegido por un *mutex*. Tiene tres operaciones:

- `wait(cond, mutex)`: **suelta el *mutex* y duerme, de forma atómica**; al despertar, vuelve a coger el *mutex* antes de regresar.
- `signal` (en Python, `notify`): despierta a uno de los que esperan.
- `broadcast` (`notify_all`): despierta a todos.

Lo de «atómica» es la clave, y es el mismo problema que resolvía `FUTEX_WAIT` (capítulo 13): si soltaras el *mutex* y después te durmieras, otro hilo podría cambiar la condición y avisar justo entre medias, y el aviso se perdería. Una variable de condición **no guarda memoria**: un `notify` sin nadie esperando no hace nada. Por eso la condición real vive siempre en una variable tuya (`listo`, la longitud de una cola), protegida por el *mutex*, y la variable de condición solo sirve para dormir hasta que merezca la pena volver a mirarla.

La regla de oro: **se espera siempre dentro de un bucle `while`**, nunca con un `if`:

```py
with cond:
    while not hay_datos():    # nunca «if»
        cond.wait()
    procesa()
```

Hay dos motivos:

1. **Despertares espurios**: POSIX permite expresamente que `pthread_cond_wait` vuelva sin que nadie haya llamado a `signal` (simplifica la implementación sobre futex y el manejo de señales). Al despertar no sabes nada; tienes que volver a comprobar.
2. **Te lo han quitado**: entre el `notify` y el momento en que recuperas el *mutex*, otro hilo puede haber entrado y consumido el dato. Con `notify_all` es lo normal: despiertan todos y solo uno encuentra el elemento.

Python lo empaqueta en `cond.wait_for(predicado)`, que es ese mismo bucle. Por dentro, `threading.Condition` está escrito en Python puro (`Lib/threading.py`): cada `wait` crea un `Lock`, lo coge, lo mete en una lista de esperas y lo vuelve a coger, así que se queda dormido en él; `notify` suelta los cerrojos de los primeros de la lista. En glibc, `pthread_cond_t` se implementa sobre futex con contadores de secuencia, para que un `signal` despierte exactamente a alguien que ya estaba esperando cuando se envió.

## El productor-consumidor con *buffer* acotado

Es el patrón que más vas a ver: unos hilos **producen** trabajo y otros lo **consumen**, a través de un *buffer* de tamaño fijo. Si el *buffer* está lleno, el productor espera; si está vacío, espera el consumidor. Es una cola de Celery, el *backlog* de conexiones de un servidor o una tubería entre procesos (capítulo 16). Que el *buffer* sea **acotado** es lo que da la **contrapresión** (*backpressure*): un productor rápido no puede llenar la memoria, se frena al ritmo del consumidor.

En C, con un *mutex* y dos variables de condición, una para «ya no está lleno» y otra para «ya no está vacío»:

```c
// cc: -pthread
#include <pthread.h>
#include <stdio.h>

#define CAPACIDAD 8
#define POR_PRODUCTOR 100000

static int buffer[CAPACIDAD];
static int cabeza, cola, cuantos;          // cola circular
static pthread_mutex_t m = PTHREAD_MUTEX_INITIALIZER;
static pthread_cond_t no_lleno = PTHREAD_COND_INITIALIZER;
static pthread_cond_t no_vacio = PTHREAD_COND_INITIALIZER;

static void mete(int x) {
    pthread_mutex_lock(&m);
    while (cuantos == CAPACIDAD) pthread_cond_wait(&no_lleno, &m);
    buffer[cola] = x;
    cola = (cola + 1) % CAPACIDAD;
    cuantos++;
    pthread_cond_signal(&no_vacio);        // quizá haya un consumidor dormido
    pthread_mutex_unlock(&m);
}

static int saca(void) {
    pthread_mutex_lock(&m);
    while (cuantos == 0) pthread_cond_wait(&no_vacio, &m);
    int x = buffer[cabeza];
    cabeza = (cabeza + 1) % CAPACIDAD;
    cuantos--;
    pthread_cond_signal(&no_lleno);
    pthread_mutex_unlock(&m);
    return x;
}

static void *productor(void *arg) {
    (void)arg;
    for (int i = 1; i <= POR_PRODUCTOR; i++) mete(i);
    mete(-1);                              // «píldora venenosa»: ya no hay más
    return NULL;
}

static void *consumidor(void *arg) {
    long *suma = arg;
    for (int x; (x = saca()) != -1;) *suma += x;
    return NULL;
}

int main(void) {
    pthread_t p[2], c[2];
    long sumas[2] = {0, 0};
    for (int i = 0; i < 2; i++) {
        pthread_create(&p[i], NULL, productor, NULL);
        pthread_create(&c[i], NULL, consumidor, &sumas[i]);
    }
    for (int i = 0; i < 2; i++) {
        pthread_join(p[i], NULL);
        pthread_join(c[i], NULL);
    }
    long esperado = 2L * POR_PRODUCTOR * (POR_PRODUCTOR + 1) / 2;
    printf("%s\n", sumas[0] + sumas[1] == esperado ? "ni perdidos ni repetidos" : "fallo");  // => ni perdidos ni repetidos
    return 0;
}
```

Dos productores, dos consumidores y 200.000 elementos a través de 8 huecos, y la suma cuadra siempre: ninguno se pierde ni se lee dos veces. Cada consumidor termina al sacar un `-1`, la **píldora venenosa**: como hay dos productores y cada uno mete una, cada consumidor recibe exactamente una. Cuánto se lleva cada consumidor varía en cada ejecución, por eso solo se comprueba el total.

Dos detalles. Con **una sola** variable de condición para las dos esperas habría que usar `broadcast`, porque un `signal` podría despertar a otro productor en vez de al consumidor que lo necesita, y el aviso se gastaría en balde. Y el `signal` puede ir antes o después del `unlock`: dentro es más fácil de razonar; fuera evita que el despertado se encuentre el *mutex* todavía cogido.

## `threading.Condition` y `queue.Queue`

El mismo patrón en Python, con un `Condition` que comparte el cerrojo con otro:

```python
from collections import deque

class BufferAcotado:
    def __init__(self, capacidad):
        self.datos = deque()
        self.capacidad = capacidad
        cerrojo = threading.Lock()
        self.no_lleno = threading.Condition(cerrojo)   # las dos comparten
        self.no_vacio = threading.Condition(cerrojo)   # el mismo cerrojo

    def mete(self, x):
        with self.no_lleno:
            self.no_lleno.wait_for(lambda: len(self.datos) < self.capacidad)
            self.datos.append(x)
            self.no_vacio.notify()

    def saca(self):
        with self.no_vacio:
            self.no_vacio.wait_for(lambda: len(self.datos) > 0)
            x = self.datos.popleft()
            self.no_lleno.notify()
            return x

buf = BufferAcotado(4)
recibidos = []
consumidor = threading.Thread(target=lambda: recibidos.extend(buf.saca() for _ in range(1000)))
consumidor.start()
for i in range(1000):
    buf.mete(i)
consumidor.join()
print(recibidos == list(range(1000)))  # => True
```

Con un productor y un consumidor, además, el orden se conserva. En la práctica no escribes esto: **`queue.Queue(maxsize=n)` es exactamente esta clase**. Su `__init__` crea un `threading.Lock` y tres `Condition` sobre él: `not_empty`, `not_full` y `all_tasks_done` (esta última para `task_done()` y `join()`). Desde Python 3.13 tiene además `shutdown()`, que despierta a todos los que esperan con una excepción `ShutDown`: el sustituto oficial de la píldora venenosa.

```python
import queue

cola = queue.Queue(maxsize=4)
resultados = []

def trabajador():
    while True:
        try:
            tarea = cola.get()
        except queue.ShutDown:
            return
        resultados.append(tarea * tarea)
        cola.task_done()

hilos = [threading.Thread(target=trabajador) for _ in range(3)]
for h in hilos:
    h.start()
for n in range(10):
    cola.put(n)          # se bloquea si hay 4 pendientes
cola.join()              # espera a que se hayan procesado todas
cola.shutdown()          # despierta a los trabajadores para que terminen
for h in hilos:
    h.join()
print(sorted(resultados))  # => [0, 1, 4, 9, 16, 25, 36, 49, 64, 81]
```

`ThreadPoolExecutor` de `concurrent.futures` es esto mismo con una cola sin límite por dentro.

## Semáforos

Un **semáforo** (Dijkstra, 1965) es un contador que nunca baja de cero, con dos operaciones: `wait` (o *P*, o `acquire`) resta uno, y si ya estaba a cero duerme hasta que pueda restar; `post` (o *V*, o `release`) suma uno y despierta a quien espere. A diferencia de una variable de condición, **sí tiene memoria**: un `post` sin nadie esperando queda guardado en el contador.

Un semáforo que empieza en `n` deja pasar a `n` hilos a la vez: es un **limitador de concurrencia**. Empezando en 1 hace de *mutex* (aunque cualquiera puede soltarlo, no solo quien lo cogió), y empezando en 0 sirve para avisar de que algo ha pasado. En C, `sem_t` de POSIX:

```c
// cc: -pthread
#define _GNU_SOURCE
#include <pthread.h>
#include <semaphore.h>
#include <stdatomic.h>
#include <stdio.h>
#include <unistd.h>

static sem_t huecos;
static atomic_int dentro, maximo;

static void *usa_recurso(void *arg) {
    (void)arg;
    sem_wait(&huecos);                     // P: resta uno o duerme
    int ahora = atomic_fetch_add(&dentro, 1) + 1;
    int visto = atomic_load(&maximo);
    while (ahora > visto && !atomic_compare_exchange_weak(&maximo, &visto, ahora)) {}
    usleep(10000);                         // «usa la conexión» 10 ms
    atomic_fetch_sub(&dentro, 1);
    sem_post(&huecos);                     // V: suma uno y despierta
    return NULL;
}

int main(void) {
    pthread_t h[10];
    sem_init(&huecos, 0, 3);               // 3 recursos; 0: solo entre hilos
    for (int i = 0; i < 10; i++) pthread_create(&h[i], NULL, usa_recurso, NULL);
    for (int i = 0; i < 10; i++) pthread_join(h[i], NULL);
    printf("¿nunca más de 3 dentro? %s\n", atomic_load(&maximo) <= 3 ? "sí" : "no");  // => ¿nunca más de 3 dentro? sí
    sem_destroy(&huecos);
    return 0;
}
```

El máximo con CAS es el del capítulo 20 de *Cómo funciona un ordenador*. El segundo argumento de `sem_init` dice si el semáforo se comparte entre procesos (entonces tiene que vivir en memoria compartida, capítulo 16). En glibc, `sem_t` es un contador atómico con un futex: `sem_wait` con el contador positivo no entra en el kernel. En macOS, ojo: `sem_init` no está implementado (devuelve error) y hay que usar semáforos con nombre o los de Grand Central Dispatch.

En Python, `threading.Semaphore(n)` está escrito sobre un `Condition`, y `threading.BoundedSemaphore(n)` lanza `ValueError` si haces más `release` que `acquire`: casi siempre es lo que quieres, porque ese exceso es un fallo que, si no, pasaría desapercibido.

## Lectores y escritores

Muchas estructuras se leen mucho y se escriben poco: una caché de configuración, una tabla de rutas. Con un *mutex*, dos lectores se excluyen sin necesidad. Un **cerrojo de lectores-escritores** permite **muchos lectores a la vez o un solo escritor**:

```c
// cc: -pthread
#define _GNU_SOURCE                        // sin esto, -std=c17 oculta pthread_rwlock_t
#include <pthread.h>
#include <stdatomic.h>
#include <stdio.h>

static pthread_rwlock_t rw = PTHREAD_RWLOCK_INITIALIZER;
static long a, b;                          // invariante: a == b
static atomic_long incoherentes;

static void *lector(void *arg) {
    (void)arg;
    for (int i = 0; i < 200000; i++) {
        pthread_rwlock_rdlock(&rw);        // compartido con otros lectores
        if (a != b) atomic_fetch_add(&incoherentes, 1);
        pthread_rwlock_unlock(&rw);
    }
    return NULL;
}

static void *escritor(void *arg) {
    (void)arg;
    for (int i = 0; i < 20000; i++) {
        pthread_rwlock_wrlock(&rw);        // exclusivo
        a++;
        b++;                               // entre a++ y b++, a != b
        pthread_rwlock_unlock(&rw);
    }
    return NULL;
}

int main(void) {
    pthread_t h[5];
    for (int i = 0; i < 4; i++) pthread_create(&h[i], NULL, lector, NULL);
    pthread_create(&h[4], NULL, escritor, NULL);
    for (int i = 0; i < 5; i++) pthread_join(h[i], NULL);
    printf("lecturas incoherentes: %ld\n", atomic_load(&incoherentes));  // => lecturas incoherentes: 0
    printf("a = %ld, b = %ld\n", a, b);  // => a = 20000, b = 20000
    return 0;
}
```

Ningún lector ve nunca el estado intermedio. El problema clásico de este cerrojo es **a quién da preferencia**. Si deja entrar a lectores nuevos mientras un escritor espera, con lectores continuos el escritor no entra nunca (**inanición**, capítulo 15); si da preferencia al escritor, sufren los lectores. Según la página de manual de `pthread_rwlockattr_setkind_np`, el valor por defecto de glibc es `PTHREAD_RWLOCK_PREFER_READER_NP`, que puede dejar al escritor esperando para siempre; para evitarlo hay que pedir `PTHREAD_RWLOCK_PREFER_WRITER_NONRECURSIVE_NP` (y no coger el cerrojo de lectura de forma recursiva). POSIX deja la política a cada implementación.

Y no siempre compensa: un `rwlock` es más caro que un *mutex* (lleva la cuenta de lectores en una variable que todos modifican, con su rebote de línea de caché), así que para secciones de nanosegundos suele ganar el *mutex*. Mide antes de cambiar. La biblioteca estándar de Python no trae cerrojo de lectores-escritores.

## Barreras

Una **barrera** para a `n` hilos hasta que **todos** llegan a ella, y entonces los suelta a la vez. Sirve para cálculos por fases, en los que la fase 2 de un hilo necesita los resultados de la fase 1 de todos (una simulación por pasos, un algoritmo paralelo sobre una matriz):

```python
barrera = threading.Barrier(3)
registro = []
apunta = threading.Lock()

def fases(nombre):
    with apunta:
        registro.append(("fase 1", nombre))
    barrera.wait()                     # nadie pasa hasta que lleguen los 3
    with apunta:
        registro.append(("fase 2", nombre))

hilos = [threading.Thread(target=fases, args=(n,)) for n in "ABC"]
for h in hilos:
    h.start()
for h in hilos:
    h.join()
print([fase for fase, _ in registro])  # => ['fase 1', 'fase 1', 'fase 1', 'fase 2', 'fase 2', 'fase 2']
```

El orden de los nombres dentro de cada fase cambia de una ejecución a otra; el de las fases, nunca. En C es `pthread_barrier_t` (`pthread_barrier_init` con la cuenta y `pthread_barrier_wait`). La barrera se puede reutilizar: tras soltar a los `n`, vuelve a contar desde cero.

## Monitores

Repartir un *mutex* y varias variables de condición por el código es fácil de hacer mal: un acceso sin el cerrojo, un `wait` con el cerrojo equivocado. Un **monitor** (Hoare y Brinch Hansen, años 70) es la idea de juntarlo todo en un objeto: los datos son privados, **cada método se ejecuta con el cerrojo del objeto** y las esperas usan variables de condición del propio objeto. Desde fuera, nadie puede tocar el estado sin sincronizar.

Algunos lenguajes lo llevan dentro: en Java, cada objeto tiene un monitor (`synchronized`, `wait`, `notifyAll`). En Python y en C se escribe a mano, y `BufferAcotado` es exactamente eso: estado privado, un cerrojo y dos condiciones que solo usan sus métodos. `queue.Queue` también. Si en una revisión ves un `Lock` global y código que lo usa desde diez sitios, proponer encapsularlo en una clase así suele ser la mejor mejora.

## `asyncio` tiene sus propios cerrojos

`asyncio` (*Python por dentro*, capítulo 21) tiene `asyncio.Lock`, `Event`, `Condition`, `Semaphore`, `Barrier` y `Queue`, con los mismos nombres y la misma semántica que los de `threading`, pero **no son lo mismo**:

- Coordinan **corrutinas dentro de un solo hilo**: el bucle de eventos solo cambia de corrutina en un `await`, así que no hace falta ninguna instrucción atómica ni futex. Un `asyncio.Lock` es un indicador y una cola de *futures*: esperar es suspender la corrutina, no dormir el hilo.
- **No son seguros entre hilos.** Llamar a `asyncio.Queue.put_nowait` desde otro hilo corrompe el estado del bucle. Para pasar datos de un hilo al bucle se usa `loop.call_soon_threadsafe` o `asyncio.run_coroutine_threadsafe`.
- Al revés también falla: un `threading.Lock` o un `queue.Queue.get()` dentro de una corrutina **bloquea el hilo del bucle**, y con él a todas las corrutinas (en FastAPI, todas las peticiones de ese *worker*). Si tienes que llamar a algo bloqueante, `await asyncio.to_thread(funcion)`.

```python
import asyncio

async def productor(cola):
    for i in range(5):
        await cola.put(i)          # suspende la corrutina si la cola está llena
    await cola.put(None)

async def consumidor(cola, salida):
    while (x := await cola.get()) is not None:
        salida.append(x * 10)

async def main():
    cola = asyncio.Queue(maxsize=2)
    salida = []
    await asyncio.gather(productor(cola), consumidor(cola, salida))
    return salida

print(asyncio.run(main()))  # => [0, 10, 20, 30, 40]
```

Es el mismo productor-consumidor acotado, sin un solo cerrojo del sistema operativo.

## Un *pool* de conexiones es un semáforo

Una base de datos acepta un número limitado de conexiones, y abrir una es caro (en PostgreSQL, un proceso nuevo; *Bases de datos relacionales por dentro*, capítulo 21). Por eso las aplicaciones usan un ***pool***: un conjunto fijo de conexiones abiertas que se prestan y se devuelven. Por dentro es un semáforo inicializado al tamaño del *pool* más una cola de conexiones libres:

```python
import time

class Pool:
    def __init__(self, tamaño):
        self.huecos = threading.BoundedSemaphore(tamaño)
        self.libres = queue.SimpleQueue()
        for i in range(tamaño):
            self.libres.put(f"conexión-{i}")

    def presta(self, timeout):
        if not self.huecos.acquire(timeout=timeout):
            raise TimeoutError("pool agotado")
        return self.libres.get()

    def devuelve(self, conexion):
        self.libres.put(conexion)
        self.huecos.release()

pool = Pool(2)
c1 = pool.presta(timeout=1)
c2 = pool.presta(timeout=1)
inicio = time.monotonic()
try:
    pool.presta(timeout=0.1)
except TimeoutError as e:
    print(e)  # => pool agotado
print(time.monotonic() - inicio >= 0.1)  # => True
pool.devuelve(c1)
print(pool.presta(timeout=1))  # => conexión-0
```

Eso es, a grandes rasgos, el `QueuePool` de SQLAlchemy: `pool_size` conexiones, hasta `max_overflow` extra, y `pool_timeout` (30 s por defecto) antes de lanzar un error. El mensaje «QueuePool limit of size 5 overflow 10 reached, connection timed out» en producción es un semáforo a cero: todas las conexiones prestadas y nadie devolviéndolas a tiempo, normalmente porque las peticiones tardan (o porque alguna no la devuelve). Subir el tamaño del *pool* solo mueve el cuello de botella a la base de datos; hay que mirar cuánto tiempo se queda cada petición con la conexión.

## Resumen

- Esperar girando gasta CPU; dormir en una **variable de condición** no gasta nada.
- `wait` suelta el *mutex* y duerme **de forma atómica**; la variable de condición no guarda avisos, así que la condición real va en tus datos.
- Se espera **siempre en un `while`**: hay **despertares espurios** y otro hilo puede llevarse el dato antes.
- **Productor-consumidor acotado**: un *mutex* y dos condiciones (no lleno, no vacío); da **contrapresión**. En Python, `queue.Queue` (con `shutdown()` desde 3.13).
- Un **semáforo** es un contador con memoria: limita la concurrencia a `n`. `BoundedSemaphore` detecta `release` de más.
- **Lectores-escritores**: muchos lectores o un escritor. En glibc, por defecto, prefiere lectores y puede matar de hambre al escritor.
- Una **barrera** sincroniza fases; un **monitor** encierra datos, cerrojo y condiciones en un objeto.
- Las primitivas de `asyncio` coordinan corrutinas de un hilo y **no se mezclan** con las de `threading`.
- Un **pool de conexiones** es un semáforo con una cola de conexiones.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. En el productor-consumidor en C, cambia los dos <code>while</code> por <code>if</code>. ¿Qué puede fallar con dos consumidores, aunque no hubiera despertares espurios?</summary>

Con el *buffer* vacío, los dos consumidores duermen en `no_vacio`. Un productor mete un elemento y hace `signal`: despierta al consumidor A. Antes de que A recupere el *mutex*, el consumidor B, que acababa de llegar y no dormía, coge el *mutex*, ve `cuantos == 1` y saca el elemento. Cuando A recupera el *mutex*, con un `if` no vuelve a comprobar: lee de un *buffer* vacío, deja `cuantos` en -1 y devuelve basura. Con el `while`, A ve `cuantos == 0` y vuelve a dormir. La pregunta tras despertar no es «¿me han avisado?», sino «¿se cumple ya la condición?».
</details>

<details class="ej" markdown="1">
<summary>2. Con un <code>threading.Semaphore</code>, limita a 2 las «descargas» simultáneas de 6 hilos y comprueba que nunca hay más de 2 a la vez.</summary>

```python
limite = threading.Semaphore(2)
contador_lock = threading.Lock()
activas = 0
pico = 0

def descarga():
    global activas, pico
    with limite:
        with contador_lock:
            activas += 1
            pico = max(pico, activas)
        time.sleep(0.02)
        with contador_lock:
            activas -= 1

hilos = [threading.Thread(target=descarga) for _ in range(6)]
for h in hilos:
    h.start()
for h in hilos:
    h.join()
print(pico <= 2)  # => True
```

El semáforo deja pasar a dos; el resto duerme en su `acquire` hasta que alguno sale del `with`. El contador `activas` necesita **su propio** cerrojo, porque dentro del semáforo puede haber dos hilos a la vez: el semáforo limita cuántos, no los excluye. Se comprueba con `<=` porque que el pico llegue exactamente a 2 depende del planificador. Es lo que hace `asyncio.Semaphore` para limitar las peticiones simultáneas de un cliente HTTP, con corrutinas en vez de hilos.
</details>

<details class="ej" markdown="1">
<summary>3. Un endpoint <code>async def</code> de FastAPI llama a una función de una biblioteca que, por dentro, hace <code>cola.get()</code> sobre un <code>queue.Queue</code> que alimenta un hilo. Con poca carga va bien; con carga, todas las peticiones del <i>worker</i> se congelan a ratos. ¿Por qué?</summary>

`queue.Queue.get()` es bloqueante: si la cola está vacía, el hilo se duerme en la variable de condición `not_empty`. Ese hilo es el del **bucle de eventos**, así que mientras espera no se ejecuta ninguna otra corrutina: ni otras peticiones, ni *timeouts*, ni la respuesta a la propia petición. Con poca carga la cola casi siempre tiene algo y no se nota; con carga se vacía a menudo y el *worker* entero se para.

Opciones: declarar el endpoint con `def` (FastAPI lo ejecuta en su *threadpool*, donde bloquear un hilo es aceptable), envolver la llamada en `await asyncio.to_thread(...)`, o rediseñar para que el hilo productor entregue los datos al bucle con `loop.call_soon_threadsafe(cola_async.put_nowait, dato)` y el endpoint haga `await cola_async.get()`.
</details>
