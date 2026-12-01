# Condiciones de carrera y exclusión mutua

En *Cómo funciona un ordenador* (capítulo 20) viste que `contador++` con dos hilos pierde incrementos y que los atómicos lo arreglan. Pero un contador es solo el caso más pequeño de un problema general, **varios hilos que modifican el mismo estado**, y lo que hay que proteger suele ser una lista, un diccionario o tres variables que cambian juntas: ninguna instrucción atómica lo cubre. Hacen falta **cerrojos**, y un buen cerrojo necesita al sistema operativo, que es quien puede dormir al hilo que espera y despertarlo cuando le toque.

Verás qué es una condición de carrera y una sección crítica, por qué desactivar interrupciones no sirve en tu portátil, cómo se hace un *spinlock*, cómo funciona el **futex** de Linux (por qué un *mutex* libre no cuesta ni una llamada al sistema), qué hay dentro de `pthread_mutex_lock` y de `threading.Lock`, y cuánto cuesta la contención.

## El problema: leer, cambiar y escribir

Una **condición de carrera** (*race condition*) es un fallo en el que el resultado depende de cómo se intercalan las operaciones de varios hilos o procesos sobre un estado compartido. `contador += 1` son tres pasos: **leer**, **sumar** y **escribir**, y entre dos de ellos el planificador (capítulo 6) puede expulsar al hilo, o el otro puede ejecutarse a la vez en otro núcleo. Puedes enumerar todos los intercalados de dos hilos:

```python
from collections import Counter
from itertools import combinations

def ejecuta(orden):
    memoria, registro = 0, {}
    for hilo, paso in orden:
        if paso == "lee":
            registro[hilo] = memoria
        elif paso == "suma":
            registro[hilo] += 1
        else:
            memoria = registro[hilo]
    return memoria

def intercalados():
    pasos = ["lee", "suma", "escribe"]
    for posiciones_a in combinations(range(6), 3):  # dónde caen los pasos de A
        a, b = iter(pasos), iter(pasos)
        yield [("A", next(a)) if i in posiciones_a else ("B", next(b)) for i in range(6)]

resultados = Counter(ejecuta(orden) for orden in intercalados())
print(resultados)  # => Counter({1: 18, 2: 2})
```

De los 20 órdenes posibles, solo 2 dan el resultado correcto: los que ejecutan un hilo entero antes que el otro. En los otros 18, los dos leen 0 y escriben 1. Por vuelta el fallo es raro, pero con millones de vueltas aparece. En C, con dos hilos de verdad:

```c
// cc: -pthread
#include <pthread.h>
#include <stdio.h>

#define VUELTAS 1000000

static long contador = 0;

static void *incrementa(void *arg) {
    (void)arg;
    for (int i = 0; i < VUELTAS; i++) contador++;   // carrera de datos
    return NULL;
}

int main(void) {
    pthread_t h1, h2;
    pthread_create(&h1, NULL, incrementa, NULL);
    pthread_create(&h2, NULL, incrementa, NULL);
    pthread_join(h1, NULL);
    pthread_join(h2, NULL);
    printf("esperado %d, obtenido %ld\n", 2 * VUELTAS, contador);
    return contador <= 2 * VUELTAS ? 0 : 1;   // nunca puede pasarse
}
```

En mi máquina sale `obtenido 1079968`, y otro número en cada ejecución. El programa solo comprueba lo garantizado, que **no pasa** de 2.000.000: cuánto se queda corto depende del momento y de los núcleos libres (con una sola CPU se pierden muchos menos). Por eso estos fallos pasan los tests y aparecen en producción.

!!! nota "Carrera de datos frente a condición de carrera"
    Una **carrera de datos** es un concepto del modelo de memoria de C, Java o Rust: dos accesos simultáneos sin sincronizar a la misma posición, al menos uno de escritura (en C, comportamiento indefinido). Una **condición de carrera** es un fallo lógico, y puede darse sin carrera de datos (cada acceso con su cerrojo, pero «comprobar saldo» y «restar saldo» en secciones distintas) o entre procesos (dos *workers* que leen una fila, calculan y la escriben).

## En Python: el GIL no es una garantía

En Python la sorpresa es la contraria: `contador += 1` en un bucle con cuatro hilos suele dar el resultado exacto en CPython 3.14. No porque sea atómico, sino porque el GIL (*Python por dentro*, capítulo 20) solo cambia de hilo en puntos concretos del intérprete, como el salto hacia atrás de un bucle o la entrada en una función de Python, y en un `+=` sencillo no hay ninguno entre la lectura y la escritura. Basta con poner uno:

```python
import threading

N = 1_000_000
contador = 0

def mas_uno(x):
    return x + 1

def suma():
    global contador
    for _ in range(N):
        contador = mas_uno(contador)   # leer, llamar (punto de cambio), escribir

hilos = [threading.Thread(target=suma) for _ in range(4)]
for h in hilos:
    h.start()
for h in hilos:
    h.join()
print(contador <= 4 * N)  # => True
```

En mis ejecuciones con 3.14 salen 2.536.250, 2.784.983 y 3.011.606 en vez de 4.000.000; con 3.15, entre 1,9 y 2,5 millones. **El GIL protege los objetos del intérprete, no tus invariantes.** Que el `+=` a secas funcione es un detalle de implementación que ya ha cambiado (en versiones anteriores a la 3.10 también perdía incrementos), y con el *free-threading* los pierde siempre. Un estado compartido entre hilos sin cerrojo es un fallo, aunque los tests pasen.

## La sección crítica y sus tres requisitos

El trozo de código que accede al estado compartido es la **sección crítica**. El objetivo es la **exclusión mutua**: que nunca haya dos hilos dentro a la vez. Los libros de sistemas operativos piden tres cosas a cualquier solución:

| Requisito | Qué significa | Qué pasa si falla |
|---|---|---|
| **Exclusión mutua** | como mucho un hilo dentro | el estado se corrompe |
| **Progreso** | si la sección está libre y alguien quiere entrar, alguien entra | todos esperan con la puerta abierta |
| **Espera acotada** | quien pide entrar entra tras un número limitado de turnos ajenos | **inanición** de un hilo (capítulo 15) |

Y todo sin suponer nada sobre la velocidad de los hilos ni el número de núcleos. El patrón es siempre adquirir (protocolo de entrada), sección crítica lo más corta posible, liberar (protocolo de salida).

Hay protocolos con lecturas y escrituras normales (el algoritmo de **Peterson**, de 1981, para dos hilos), pero en una CPU moderna fallan: necesitan que una escritura sea visible antes que la lectura siguiente, justo la reordenación que permite el búfer de escritura (*Cómo funciona un ordenador*, capítulo 20). Hoy toda exclusión mutua se apoya en **instrucciones atómicas**.

## Desactivar interrupciones, y por qué no basta

Con **un solo núcleo**, otro código solo se cuela en tu sección crítica si una interrupción (el temporizador, un disco) hace que el kernel cambie de tarea. Desactivándolas al entrar (`cli` en x86) y reactivándolas al salir (`sti`), nadie te interrumpe. Los kernels de un procesador se protegían así, y Linux aún lo usa (`local_irq_save`) para datos que comparte con un manejador de interrupción del mismo núcleo. Como solución general falla dos veces: **solo afecta al núcleo actual** (las otras 15 CPU lógicas siguen entrando) y es una **instrucción privilegiada**, porque un programa que pudiera desactivar las interrupciones se quedaría con la CPU para siempre. En modo usuario (capítulo 1), `cli` provoca una excepción de protección general que el kernel convierte en SIGSEGV: un programa en C con `__asm__ volatile("cli")` muere en esa línea (compruébalo con `fork` y `WTERMSIG` en el hijo, como en el capítulo 4).

## Atómicos y *spinlocks*

Lo que sí funciona entre núcleos son las **instrucciones atómicas** de lectura-modificación-escritura (`xchg`, `lock cmpxchg`; en C11, `atomic_exchange` y el CAS del capítulo 20 del libro anterior). Ninguna mueve un elemento de una lista a otra, pero con ellas se construye un **cerrojo** que protege una sección crítica de cualquier tamaño. El más sencillo es el *spinlock*: una bandera que se intenta poner a 1 hasta conseguirlo.

```c
// cc: -pthread
#include <pthread.h>
#include <stdatomic.h>
#include <stdio.h>

static atomic_flag cerrojo = ATOMIC_FLAG_INIT;
static long contador = 0;

static void *trabaja(void *arg) {
    (void)arg;
    for (int i = 0; i < 500000; i++) {
        while (atomic_flag_test_and_set(&cerrojo)) {}  // gira hasta cogerlo
        contador++;                                    // sección crítica
        atomic_flag_clear(&cerrojo);                   // suelta
    }
    return NULL;
}

int main(void) {
    pthread_t h1, h2;
    pthread_create(&h1, NULL, trabaja, NULL);
    pthread_create(&h2, NULL, trabaja, NULL);
    pthread_join(h1, NULL);
    pthread_join(h2, NULL);
    printf("%ld\n", contador);  // => 1000000
    return 0;
}
```

`atomic_flag_test_and_set` pone la bandera a 1 y devuelve lo que valía, en una sola instrucción (`xchg`): si devuelve 0, la has cogido tú. Las operaciones `seq_cst` hacen además de **barrera**: lo escrito dentro de la sección crítica es visible para el siguiente que entre.

Girar es lo más rápido si el dueño está en otro núcleo y va a soltar en nanosegundos. Pero si el planificador lo ha expulsado, los que giran queman su *quantum* sin avanzar. Por eso **dentro del kernel** los *spinlocks* son para secciones muy cortas, y al cogerlos se **desactiva la expulsión** en ese núcleo: el dueño nunca se duerme con él. **En espacio de usuario** no puedes impedir que te expulsen: hace falta un cerrojo que **duerma** al hilo que espera, y eso solo lo hace el kernel.

## El *mutex* que duerme: el futex

Lo ingenuo sería una llamada al sistema para coger el cerrojo y otra para soltarlo. Pero casi siempre el cerrojo está **libre**, y pagar dos llamadas al sistema (capítulo 2) por un `contador++` es carísimo. El **futex** (*fast userspace mutex*, Linux 2.6) resuelve las dos cosas: el cerrojo es un entero en **tu** memoria, se coge con un CAS en espacio de usuario y solo se llama al kernel si **hay contención**. `futex(2)` ofrece dos operaciones básicas:

- `FUTEX_WAIT(dir, valor)`: «duérmeme **si** `*dir` sigue valiendo `valor`». La comprobación y el paso a dormir son atómicos respecto a `FUTEX_WAKE`: si otro hilo cambió el valor entretanto, vuelve enseguida con `EAGAIN`. Sin esta condición habría un despertar perdido: compruebas que está ocupado, el dueño lo suelta y avisa, y tú te duermes después de que llegara el aviso.
- `FUTEX_WAKE(dir, n)`: «despierta a `n` hilos dormidos en `dir`».

El kernel guarda una tabla *hash* de colas de espera indexada por la dirección del futex; si nadie espera, no guarda nada. Este es el *mutex* de tres estados del artículo de Ulrich Drepper *Futexes are tricky*, que es en esencia lo que hace glibc:

```c
// cc: -pthread
#define _GNU_SOURCE
#include <linux/futex.h>
#include <pthread.h>
#include <stdatomic.h>
#include <stdio.h>
#include <sys/syscall.h>
#include <unistd.h>

#define VUELTAS 1000000

// 0 = libre, 1 = cogido, 2 = cogido y quizá con alguien durmiendo
static atomic_int cerrojo = 0;
static atomic_long al_kernel = 0;
static long contador = 0;

static void futex(atomic_int *dir, int op, int valor) {
    atomic_fetch_add(&al_kernel, 1);
    syscall(SYS_futex, (int *)dir, op, valor, NULL, NULL, 0);
}

static void bloquea(atomic_int *c) {
    int visto = 0;
    if (atomic_compare_exchange_strong(c, &visto, 1)) return;  // vía rápida
    if (visto != 2) visto = atomic_exchange(c, 2);              // marca «hay espera»
    while (visto != 0) {
        futex(c, FUTEX_WAIT_PRIVATE, 2);    // duerme solo si sigue valiendo 2
        visto = atomic_exchange(c, 2);
    }
}

static void desbloquea(atomic_int *c) {
    if (atomic_fetch_sub(c, 1) != 1) {      // valía 2: puede haber durmientes
        atomic_store(c, 0);
        futex(c, FUTEX_WAKE_PRIVATE, 1);    // despierta a uno
    }
}

static void *trabaja(void *arg) {
    int vueltas = *(int *)arg;
    for (int i = 0; i < vueltas; i++) {
        bloquea(&cerrojo);
        contador++;
        desbloquea(&cerrojo);
    }
    return NULL;
}

static long prueba(int hilos) {
    pthread_t h[8];
    int vueltas = VUELTAS / hilos;
    contador = 0;
    atomic_store(&al_kernel, 0);
    for (int i = 0; i < hilos; i++) pthread_create(&h[i], NULL, trabaja, &vueltas);
    for (int i = 0; i < hilos; i++) pthread_join(h[i], NULL);
    return atomic_load(&al_kernel);
}

int main(void) {
    long uno = prueba(1);
    printf("1 hilo: %ld, llamadas futex: %ld\n", contador, uno);  // => 1 hilo: 1000000, llamadas futex: 0
    long cuatro = prueba(4);
    printf("4 hilos: %ld\n", contador);  // => 4 hilos: 1000000
    fprintf(stderr, "llamadas futex con 4 hilos: %ld\n", cuatro);  // varía
    return 0;
}
```

Con un hilo, un millón de bloqueos y **ninguna** llamada al sistema: cada `bloquea` es un CAS que acierta y cada `desbloquea`, una resta que ve un 1. Con cuatro hilos, en mi máquina salen unas 115.000 a 120.000 llamadas futex, distintas en cada ejecución (por eso esa línea va a la salida de errores y no se anota). El estado 2 existe para que quien suelta sepa si tiene que llamar a `FUTEX_WAKE`: con solo dos estados, tendría que llamar siempre «por si acaso». `syscall(SYS_futex, …)` es la llamada cruda, porque glibc no tiene envoltura para `futex` (capítulo 2); el `#define _GNU_SOURCE` antes de los `#include` hace que glibc declare `syscall`, que con `-std=c17` quedaría oculta.

!!! nota "En otros sistemas"
    Windows tiene la misma idea con `WaitOnAddress`/`WakeByAddressSingle` (desde Windows 8), y macOS la usa por dentro de `os_unfair_lock`. En Linux, las versiones recientes añaden llamadas nuevas de la familia (`futex_waitv`), pero glibc sigue usando el `futex(2)` clásico.

## `pthread_mutex` y `threading.Lock` por dentro

`pthread_mutex_lock` de glibc, para el tipo de *mutex* por defecto, hace exactamente lo de arriba: un CAS de 0 a 1 en el campo `__lock` del `pthread_mutex_t` y, si falla, `__lll_lock_wait`, que pone un 2 y llama a `FUTEX_WAIT`. Puedes verlo con `strace`. Un programa que bloquea y desbloquea 100.000 veces un `pthread_mutex_t` por hilo, con uno y con cuatro hilos:

```bash
strace -f -c -e trace=futex ./mutex 1
strace -f -c -e trace=futex ./mutex 4
```

```text
% time     seconds  usecs/call     calls    errors syscall
------ ----------- ----------- --------- --------- ----------------
  0,00    0,000000           0         1           futex
…
% time     seconds  usecs/call     calls    errors syscall
------ ----------- ----------- --------- --------- ----------------
100,00    0,013025          11      1103       368 futex
```

(Salida recortada.) Con un hilo hay **una** llamada, y no es del *mutex*: es `pthread_join`, que espera a que el hilo termine durmiendo en un futex sobre su identificador. Con cuatro, 1.103 llamadas, de las que 368 «fallan»: son `EAGAIN` de hilos que iban a dormir cuando el cerrojo ya no valía 2. `strace` frena mucho el programa, así que estos números enseñan el mecanismo, no miden.

En **CPython 3.13 y posteriores**, `threading.Lock` lleva dentro un `PyMutex`: **un byte** con dos bits, «cogido» y «hay hilos aparcados». La vía rápida es un CAS sobre ese byte. Si está ocupado, el hilo se **aparca** en una tabla global de 257 colas indexada por la dirección del cerrojo (el *parking lot*) y duerme en un semáforo POSIX, que glibc implementa con un futex. Según `Python/lock.c`, si un hilo lleva más de 1 ms esperando, quien suelta el cerrojo se lo **entrega** directamente, para que no le quiten siempre el turno. Es detalle de implementación: la documentación solo garantiza la exclusión mutua.

## El coste de la contención

Un cerrojo libre cuesta poco; uno disputado, mucho. Este programa reparte 8 millones de incrementos entre 1 y 16 hilos de tres formas: un `pthread_mutex` compartido, un contador atómico compartido, y un contador **local** por hilo que se suma al final con un solo bloqueo:

```c
// cc: -pthread
#include <pthread.h>
#include <stdatomic.h>
#include <stdio.h>
#include <time.h>

#define TOTAL 8000000

static pthread_mutex_t m = PTHREAD_MUTEX_INITIALIZER;
static atomic_long atomico;
static long contador;
static int hilos, modo;   // modo 0: mutex, 1: atómico, 2: local y suma

static void *trabaja(void *arg) {
    (void)arg;
    long mio = 0;
    for (int i = 0; i < TOTAL / hilos; i++) {
        if (modo == 0) {
            pthread_mutex_lock(&m);
            contador++;
            pthread_mutex_unlock(&m);
        } else if (modo == 1) {
            atomic_fetch_add(&atomico, 1);
        } else {
            mio++;
        }
    }
    pthread_mutex_lock(&m);                  // un bloqueo por hilo, no por vuelta
    contador += mio;
    pthread_mutex_unlock(&m);
    return NULL;
}

static double mide(int n, int como) {
    pthread_t h[16];
    struct timespec t0, t1;
    hilos = n, modo = como, contador = 0;
    atomic_store(&atomico, 0);
    timespec_get(&t0, TIME_UTC);
    for (int i = 0; i < n; i++) pthread_create(&h[i], NULL, trabaja, NULL);
    for (int i = 0; i < n; i++) pthread_join(h[i], NULL);
    timespec_get(&t1, TIME_UTC);
    return (t1.tv_sec - t0.tv_sec) * 1e3 + (t1.tv_nsec - t0.tv_nsec) / 1e6;
}

int main(void) {
    int errores = 0;
    printf("hilos   mutex  atómico  local+suma  (ms)\n");
    for (int n = 1; n <= 16; n *= 2) {
        double t[3];
        for (int como = 0; como < 3; como++) {
            t[como] = mide(n, como);
            errores += contador + atomic_load(&atomico) != TOTAL;
        }
        printf("%5d %7.0f %8.0f %11.0f\n", n, t[0], t[1], t[2]);
    }
    return errores;   // 0 si los tres métodos dan el total exacto
}
```

En mi máquina (8 núcleos, 16 hilos, `-O0`):

```text
hilos   mutex  atómico  local+suma  (ms)
    1      42       11          11
    2     112       75           6
    4     115       72           3
    8     163       68           2
   16     227      154           2
```

Con un hilo, el *mutex* cuesta unos 5 ns por bloqueo y desbloqueo: dos atómicos, nada de kernel. Con **dos** hilos, el mismo trabajo tarda casi el triple aunque haya el doble de núcleos: las líneas de caché del cerrojo y del contador rebotan entre núcleos y parte de los bloqueos acaba en el futex. Un cerrojo disputado **serializa** el trabajo y le suma la coordinación: la ley de Amdahl (*Cómo funciona un ordenador*, capítulo 20) en su peor forma. El atómico sufre el mismo rebote, aunque nunca duerme, y la tercera columna escala porque **no comparte nada** mientras trabaja. En Python 3.14, un `with cerrojo:` libre añade unos 65 ns a una vuelta de bucle de 38 ns.

## Granularidad: uno grande o muchos pequeños

La decisión de diseño más importante con cerrojos es **cuánto protege cada uno**.

- **Grano grueso**: un cerrojo para todo. Fácil de razonar, pero lo serializa todo. El GIL es eso, y Linux tuvo el suyo, el *Big Kernel Lock*, desde la 2.0 (1996) hasta que lo eliminó del todo en la 2.6.39 (2011).
- **Grano fino**: un cerrojo por estructura, cubeta o fila. Más paralelismo, más coste por operación y el riesgo de coger dos en distinto orden y bloquearse (capítulo 15).
- **No compartir**: datos por hilo que se combinan al final, como la tercera columna, los contadores por CPU del kernel o los *workers* de gunicorn.

Un término medio es repartir el estado en **fragmentos** (*lock striping*): 16 diccionarios con su cerrojo, y `hash(clave) % 16` elige fragmento. Lo global (un total coherente) obliga a coger los 16, siempre en el mismo orden. Regla práctica: empieza grueso, mide y afina donde la contención se vea en el perfil.

Dos reglas valen para cualquier granularidad. **La sección crítica tiene que ser corta**: nada de E/S, peticiones HTTP ni consultas a la base de datos con un cerrojo cogido, porque cada milisegundo dentro es un milisegundo en que los demás esperan. Y **el cerrojo protege un invariante, no una variable**: si «el saldo es la suma del historial» tiene que cumplirse, las dos escrituras van en la misma sección crítica.

## Resumen

- Una **condición de carrera** es un resultado que depende del intercalado; `x += 1` son tres pasos, y de los 20 intercalados de dos hilos solo 2 son correctos.
- El **GIL** no protege tus invariantes: basta una llamada a una función de Python entre leer y escribir para perder actualizaciones, y sin GIL se pierden siempre.
- Una **sección crítica** necesita exclusión mutua, progreso y espera acotada.
- **Desactivar interrupciones** solo sirve en un núcleo y en modo kernel.
- Con **instrucciones atómicas** se construye un **spinlock**: bueno dentro del kernel, con la expulsión desactivada; malo en espacio de usuario.
- El **futex** guarda el cerrojo en memoria de usuario y solo entra en el kernel con contención (`FUTEX_WAIT` duerme si el valor no ha cambiado; `FUTEX_WAKE` despierta). Así funcionan `pthread_mutex` y, vía semáforos, el `PyMutex` de `threading.Lock`.
- La **contención** serializa y encarece: un *mutex* libre cuesta nanosegundos; con varios hilos disputándolo, el trabajo total va más lento que con uno.
- **Granularidad**: grueso es simple y lento, fino es rápido y arriesgado, no compartir es lo que mejor escala.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. En el <i>mutex</i> de tres estados, ¿qué fallaría si <code>FUTEX_WAIT</code> no comprobara el valor antes de dormir?</summary>

Un **despertar perdido**. A ve el cerrojo ocupado y decide dormir; antes de que lo haga, B suelta y llama a `FUTEX_WAKE`, pero la cola está vacía y el aviso se pierde. Luego A se duerme, y nadie lo despertará hasta que otro hilo suelte el cerrojo, quizá nunca.

Con la comprobación, el kernel mira si `*dir` sigue valiendo 2 con la cola bloqueada y solo entonces duerme al hilo; como B ya lo puso a 0, A vuelve con `EAGAIN` y reintenta. Es la idea de las variables de condición (capítulo 14): comprobar y dormir tienen que ser una sola operación.
</details>

<details class="ej" markdown="1">
<summary>2. Arregla la versión de Python con <code>mas_uno</code> para que dé siempre 4.000.000.</summary>

```python
cerrojo = threading.Lock()

def suma_segura():
    global contador
    for _ in range(N):
        with cerrojo:
            contador = mas_uno(contador)

contador = 0
hilos = [threading.Thread(target=suma_segura) for _ in range(4)]
for h in hilos:
    h.start()
for h in hilos:
    h.join()
print(contador)  # => 4000000
```

Leer, llamar y escribir quedan en la misma sección crítica: ningún hilo lee un valor que otro esté a punto de sobrescribir. Si el GIL cambia de hilo a mitad de la sección, el nuevo hilo se encuentra el cerrojo cogido y se duerme hasta que el primero lo suelte. En mi máquina, con 3.14, pasa de 0,23 s a 0,42 s.
</details>

<details class="ej" markdown="1">
<summary>3. Un endpoint de FastAPI guarda en un diccionario global las sesiones activas, protegido por un <code>threading.Lock</code>. Con carga, el p99 de latencia se dispara. Al revisar el código ves que, dentro del <code>with cerrojo:</code>, se consulta Redis para refrescar la sesión. ¿Qué pasa y cómo lo arreglas?</summary>

La sección crítica incluye una **E/S de red** de, digamos, 1 ms. Mientras un hilo espera a Redis, los demás se duermen en el futex del cerrojo: las peticiones hacen fila y cada una suma la latencia de las que tenía delante.

El arreglo: sacar la E/S del cerrojo. Lee lo que necesites con el cerrojo cogido, suéltalo, consulta Redis y vuelve a cogerlo solo para escribir (comprobando, si importa, que la sesión no ha cambiado entretanto, al estilo de un CAS). Y con varios *workers*, cada proceso tiene su propio diccionario: ese estado debería vivir en Redis.
</details>
