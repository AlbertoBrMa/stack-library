# Reservar memoria

En el capítulo 9 viste que el kernel reparte memoria en páginas de 4 KiB y por VMA enteras: un `mmap` de 100 bytes te da una página, y cada llamada al sistema cuesta del orden de cien nanosegundos o más. Pero tu programa pide memoria de otra manera: miles de trozos de 24, 100 o 2 000 bytes por segundo, que libera en cualquier orden. Entre esas dos escalas hay una pieza de espacio de usuario que casi nunca miras: el **asignador de memoria**, `malloc` y `free`.

En Linux, el asignador por defecto es el de glibc. Vas a ver de dónde saca la memoria, cómo la trocea, por qué la memoria de un proceso no baja tras liberar (el servidor Python que «no suelta» RAM), qué ofrecen jemalloc, mimalloc o tcmalloc y qué errores detecta glibc. Es la base del proyecto del capítulo 12, tu propio `malloc`.

## Las dos fuentes: `brk` y `mmap`

Un proceso solo puede obtener memoria nueva del kernel de dos formas:

- **`brk`/`sbrk`**: mueven el ***program break***, el final de la VMA `[heap]` que viste en `/proc/<pid>/maps`. Subirlo amplía el *heap*; bajarlo lo encoge. Es una única zona contigua: solo se puede devolver memoria **por el final**.
- **`mmap` anónimo**: crea una VMA nueva en cualquier sitio, que se devuelve entera con `munmap`, sin importar lo que haya alrededor.

`brk` ya no es POSIX (se retiró en 2001), pero Linux la mantiene y glibc la usa para el *heap* principal. Las dos trabajan en páginas y cruzan al kernel: `malloc` les pide trozos grandes y los reparte.

Puedes verlo con `strace` (capítulo 2). Este programa reserva 1 000 bloques de 100 bytes, luego 1 MiB, y lo libera; los `write` marcan cada fase:

```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

int main(void) {
    write(1, "-- 1000 x 100 bytes\n", 20);
    for (int i = 0; i < 1000; i++) memset(malloc(100), 1, 100);   // se pierden: da igual
    write(1, "-- 1 MiB\n", 9);
    char *grande = malloc(1 << 20);
    write(1, "-- free 1 MiB\n", 14);
    free(grande);
    write(1, "-- fin\n", 7);
    return 0;
}
```

```bash
strace -o traza.txt -e trace=brk,mmap,munmap,write ./reservas > /dev/null
```

```text
write(1, "-- 1000 x 100 bytes\n", 20)   = 20
brk(NULL)                               = 0x55e92aec1000
brk(0x55e92aee2000)                     = 0x55e92aee2000
write(1, "-- 1 MiB\n", 9)               = 9
mmap(NULL, 1052672, PROT_READ|PROT_WRITE, MAP_PRIVATE|MAP_ANONYMOUS, -1, 0) = 0x7f75f085d000
write(1, "-- free 1 MiB\n", 14)         = 14
munmap(0x7f75f085d000, 1052672)         = 0
write(1, "-- fin\n", 7)                 = 7
```

(He quitado las llamadas del arranque, que son del cargador dinámico.) Mil `malloc` pequeños costaron **dos** llamadas: `brk(NULL)` para saber dónde acaba el *heap* y otra que lo sube 0x21000 bytes, 132 KiB de una vez, aunque solo se necesitaban unos 110. El megabyte, en cambio, fue directo a `mmap` (con 4 KiB de más para la cabecera y el redondeo a páginas), y su `free` es un `munmap` inmediato.

## Un *chunk*: la cabecera escondida

glibc reparte el *heap* en ***chunks*** (trozos). Cada uno lleva delante una cabecera de 8 bytes con su tamaño, y el puntero que te devuelve `malloc` apunta justo **después**. Los tamaños son múltiplos de 16 (la alineación que garantiza `malloc` en x86-64, suficiente para cualquier tipo, incluidos `long double` e instrucciones SSE), así que los 3 bits bajos del tamaño siempre valdrían 0, y glibc los usa como indicadores:

![Diagrama de un chunk de glibc. Arriba, la cabecera de 8 bytes: los bits 63 a 3 guardan el tamaño del chunk, y los tres bits bajos son indicadores: A en el bit 2, M en el bit 1 y P en el bit 0. Debajo de la cabecera van tus datos. Una flecha marcada «malloc devuelve» apunta justo al final de la cabecera, donde empiezan los datos. Leyenda: P, el chunk anterior está en uso; M, viene de mmap; A, no es de la arena principal.](figures/10-malloc-chunk.svg "Un chunk de glibc: la cabecera va delante del puntero que te dan")

Es un **detalle de implementación de glibc**, nada que garantice C ni POSIX; pero mirarlo enseña mucho. Leer `((size_t *)p)[-1]` es leer la cabecera:

```c
#define _GNU_SOURCE              // malloc_usable_size es una extensión de glibc
#include <malloc.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

static size_t cabecera(void *p) { return ((size_t *)p)[-1]; }   // solo glibc

int main(void) {
    char *a = malloc(1), *b = malloc(24), *c = malloc(25);
    printf("útiles: %zu %zu %zu\n", malloc_usable_size(a),
           malloc_usable_size(b), malloc_usable_size(c));        // => útiles: 24 24 40
    printf("cabeceras: %#zx %#zx\n", cabecera(a), cabecera(c));  // => cabeceras: 0x21 0x31
    printf("distancia a-b: %td\n", b - a);                       // => distancia a-b: 32
    printf("alineado a 16: %d\n", (uintptr_t)c % 16 == 0);       // => alineado a 16: 1

    free(b);
    char *d = malloc(20);        // mismo tamaño de chunk que b
    printf("reutiliza b: %d\n", d == b);                         // => reutiliza b: 1
    free(a); free(c); free(d);
    return 0;
}
```

Léelo así:

- El chunk más pequeño mide **32 bytes**: 8 de cabecera, 24 útiles. Pedir 1 byte o 24 cuesta lo mismo; pedir 25 salta al chunk de 48 (0x30), con 40 útiles. Es **fragmentación interna**: memoria reservada que nadie usa.
- `0x21` es 32 con el bit P a 1 (el chunk de delante está ocupado); `0x31`, 48 con P.
- ¿Cómo caben 24 bytes útiles en un chunk de 32 con 8 de cabecera? Porque el campo que hay al principio del chunk **siguiente** (el tamaño del anterior, que solo se usa si el anterior está libre) lo puede ocupar el anterior mientras está en uso.
- `a` y `b` están pegados: cada `malloc` corta el siguiente trozo del final del *heap* (el ***top chunk***).
- Tras `free(b)`, un `malloc` del mismo tamaño devuelve **la misma dirección**. Ahí está la *tcache*, que verás ahora. Por eso un *use-after-free* es tan peligroso: la memoria liberada se reutiliza enseguida para otra cosa.

## Bins, *tcache* y arenas

Un chunk liberado no vuelve al kernel: va a una lista de libres para reutilizarlo. glibc usa varias capas:

1. **tcache** (*thread cache*, desde glibc 2.26): una caché **por hilo**, sin cerrojos. Tiene una lista por cada tamaño de chunk hasta 1 032 bytes útiles, y en cada lista guarda unos pocos chunks (16 por defecto según el manual de glibc; en versiones antiguas eran 7). `free` mete el chunk al principio de su lista y `malloc` lo saca de ahí: una pila, por eso `d == b`.
2. **Los *bins* de la arena**: cuando la tcache de ese tamaño está llena o vacía, se recurre a listas compartidas, protegidas por un cerrojo: una lista de chunks recién liberados sin ordenar (*unsorted*), listas por tamaño exacto para los pequeños y listas por rangos de tamaño para los grandes.
3. **Fusión**: al liberar un chunk que no va a la tcache, glibc mira sus vecinos en memoria (el bit P del siguiente dice si el anterior está libre) y los **fusiona** en uno mayor. Si el resultado toca el *top chunk*, se une a él.
4. **El *top chunk***: si nada sirve, se corta del final del *heap*, y si no queda, se sube con `brk`.

Los punteros de esas listas se guardan **dentro** de los propios chunks libres, donde estaban tus datos: escribir en memoria liberada corrompe el asignador, que es justo lo que buscan los ataques de *heap*.

### Arenas: un *heap* por grupo de hilos

Con un solo *heap* y un solo cerrojo, los hilos que reservan a la vez se pelearían por él (capítulo 13). glibc crea **arenas**: *heaps* independientes, cada uno con sus *bins* y su cerrojo. La principal usa `brk`; las demás son zonas de `mmap` (reservadas en bloques de 64 MiB en 64 bits). Un hilo usa una arena; si está ocupada, prueba otra o crea una nueva, hasta un máximo que glibc calcula a partir del número de núcleos (en 64 bits, 8 por núcleo, según su código fuente). La cabecera lo delata con el bit A:

```c
// cc: -pthread
#define _GNU_SOURCE
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>

static size_t cabecera(void *p) { return ((size_t *)p)[-1]; }

static void *reservar(void *arg) {
    (void)arg;
    return malloc(100);          // primera reserva de este hilo
}

int main(void) {
    void *del_main = malloc(100);
    pthread_t hilo;
    void *del_hilo;
    pthread_create(&hilo, NULL, reservar, NULL);
    pthread_join(hilo, &del_hilo);
    printf("main: arena principal %d\n", (cabecera(del_main) & 4) == 0);  // => main: arena principal 1
    printf("hilo: arena principal %d\n", (cabecera(del_hilo) & 4) == 0);  // => hilo: arena principal 0
    free(del_main);
    free(del_hilo);              // se puede liberar desde cualquier hilo
    return 0;
}
```

Las arenas reducen la contención, pero cada una retiene su propia memoria libre. Un servidor con decenas de hilos (un *threadpool* grande, un servidor Java o Ruby, un programa Python con muchos hilos que reservan fuera de pymalloc) puede acabar con decenas de arenas medio vacías y un RSS muy por encima de lo que usa. El remedio conocido es limitar su número con la variable de entorno `MALLOC_ARENA_MAX=2` (o el *tunable* `glibc.malloc.arena_max`): algo más de contención a cambio de mucha menos memoria. Es habitual verlo en los Dockerfile de aplicaciones Ruby y Java.

## El umbral de `mmap`

Los bloques grandes no se cortan del *heap*: van directos a `mmap`, como el megabyte del `strace`. El límite es `M_MMAP_THRESHOLD`, que según el manual de glibc empieza en **128 KiB** y es **dinámico**: la página `mallopt(3)` explica que, cuando liberas un bloque de `mmap` mayor que el umbral actual (y de hasta 32 MiB en 64 bits), el umbral sube hasta su tamaño. La idea: si un programa reserva y libera bloques de 200 KiB una y otra vez, pagar un `mmap`, sus fallos de página y un `munmap` cada vez es caro; mejor servirlos desde el *heap*. Fijar el parámetro a mano (con `mallopt` o la variable `MALLOC_MMAP_THRESHOLD_`) desactiva el ajuste.

El bit M de la cabecera lo enseña:

```c
#include <stdio.h>
#include <stdlib.h>

static size_t cabecera(void *p) { return ((size_t *)p)[-1]; }

int main(void) {
    char *g = malloc(200 * 1024);
    printf("primera vez, de mmap: %d\n", (cabecera(g) & 2) != 0);   // => primera vez, de mmap: 1
    free(g);                     // libera un bloque de mmap de 200 KiB: el umbral sube
    g = malloc(200 * 1024);
    printf("segunda vez, de mmap: %d\n", (cabecera(g) & 2) != 0);   // => segunda vez, de mmap: 0
    free(g);
    return 0;
}
```

La segunda reserva del mismo tamaño ya sale del *heap*. Ventajas e inconvenientes de cada camino, según `mallopt(3)`: lo que viene de `mmap` siempre se puede devolver al sistema por separado, pero se redondea a páginas, el kernel tiene que poner a cero cada página y la memoria liberada no se reutiliza; lo que viene del *heap* se reutiliza, pero solo se devuelve si queda libre por el final.

## Por qué la memoria no baja tras `free`

Ahí está la queja de siempre: «he liberado todo y el proceso sigue ocupando 200 MiB». Este ejemplo en Python reserva 100 000 objetos `bytes` de unos 2 000 bytes (más de 512 bytes: van directos a `malloc`, sin pasar por pymalloc), se queda con uno de cada cien y libera el resto:

```python
import ctypes, os

def rss_mib():
    with open("/proc/self/statm") as f:          # segundo campo: páginas residentes
        return int(f.read().split()[1]) * os.sysconf("SC_PAGE_SIZE") / 2**20

libc = ctypes.CDLL(None)
r0 = rss_mib()
bloques = [bytes(2000) + bytes([i % 256]) for i in range(100_000)]   # ~200 MiB
r1 = rss_mib()
supervivientes = bloques[::100]                  # 1 000 bloques repartidos por el heap
del bloques
r2 = rss_mib()
libc.malloc_trim(0)                              # extensión de glibc
r3 = rss_mib()
print(r1 - r0 > 150, r2 - r0 > 150, r3 - r0 < 50)  # => True True True
del supervivientes
```

En mi máquina, en MiB por encima del punto de partida: 196 tras reservar, **195** tras liberar el 99 % y 8 tras `malloc_trim`. Los 1 000 supervivientes están repartidos por todo el *heap*, uno cada 200 KiB. Los huecos entre ellos se fusionan en chunks libres enormes, pero el *heap* de `brk` solo encoge por el final, y el final está ocupado. Esto es **fragmentación externa**: hay mucha memoria libre, pero partida en trozos que no se pueden devolver ni, a veces, aprovechar para una petición grande.

`free` solo recorta el *heap* automáticamente cuando el chunk libre del final supera `M_TRIM_THRESHOLD` (128 KiB al principio; con el umbral dinámico, el doble del umbral de `mmap`). `malloc_trim(0)` va más allá: recorre los chunks libres **de en medio** y le dice al kernel con `madvise(MADV_DONTNEED)` que puede quitarles los marcos. La VMA sigue igual (las direcciones siguen siendo del *heap*), pero las páginas dejan de contar en el RSS y, si se vuelven a tocar, llegan a ceros con un fallo menor (capítulo 9).

Consecuencia para un servidor Python: un pico (una petición que carga un CSV enorme) puede dejar el RSS alto **para siempre**, aunque los objetos ya no existan. No es una fuga: es memoria libre dentro del proceso, que se reutilizará. Para distinguirlo, mira si el RSS **se estabiliza** tras el pico, y compáralo con lo que dice `tracemalloc`: si lo asignado por Python baja y el RSS no, es fragmentación.

## pymalloc encima de `malloc`

Python añade su propia capa para los objetos de hasta 512 bytes, que son la inmensa mayoría (enteros, tuplas pequeñas, cadenas cortas, *frames*): **pymalloc**, con arenas de 1 MiB en 64 bits, divididas en *pools* de un único tamaño de bloque (*Python por dentro*, capítulo 6). Funciona igual que un asignador de C, un nivel más arriba, y tiene el mismo problema: una arena de pymalloc solo vuelve al sistema cuando **todos** sus bloques están libres. Un objeto pequeño superviviente retiene su arena entera.

Así quedan las capas de un programa Python:

![Diagrama de bloques de las capas de asignadores de un programa Python. Los objetos de hasta 512 bytes van a pymalloc (arenas de 1 MiB), y pymalloc pide memoria al malloc de glibc. Los objetos de más de 512 bytes y las extensiones en C (numpy, drivers…) van directamente al malloc de glibc (tcache, bins, arenas). El malloc de glibc pide memoria al kernel (capítulo 9) con brk y mmap.](figures/10-python-allocators.svg "Las capas de asignadores de un programa Python")

`PYTHONMALLOC=malloc` se salta pymalloc, útil para depurar con Valgrind o AddressSanitizer.

## Asignadores alternativos

El de glibc es un buen asignador de propósito general, pero no el único. Los tres más conocidos, todos de código abierto:

| Asignador | Origen | Idea principal |
|---|---|---|
| **jemalloc** | FreeBSD, luego Meta | arenas por núcleo, clases de tamaño fijas, purga diferida de páginas; muy usado por Redis |
| **tcmalloc** | Google | caché por hilo (o por CPU) y bloques agrupados por tamaño en páginas |
| **mimalloc** | Microsoft | listas libres por página, muy compacto y rápido; lo usa CPython en su versión *free-threaded* |

En común: agrupan los bloques **por clase de tamaño** en páginas dedicadas (como pymalloc) en vez de mezclar tamaños en un *heap* único, lo que reduce la fragmentación externa en cargas con muchos hilos, y devuelven memoria al kernel de forma más activa, con `madvise` sobre las páginas que quedan vacías.

No hace falta recompilar para probarlos: como `malloc` y `free` se resuelven al cargar el programa (*Cómo funciona un ordenador*, capítulo 15), `LD_PRELOAD` puede sustituirlos:

```bash
LD_PRELOAD=/usr/lib/libjemalloc.so.2 python fragmentacion.py
```

Un aviso: con el ejemplo de fragmentación de arriba (sin `malloc_trim`, esperando 12 segundos), ni jemalloc 5.4 ni tcmalloc 2.19 devolvieron la memoria en mi máquina. jemalloc purga de forma diferida cuando el programa sigue reservando (o con su hilo de fondo, `background_thread`), y mi proceso estaba quieto. Mide con tu carga real antes de cambiar.

## Errores de memoria: lo que detecta glibc y lo que no

Los errores de *Cómo funciona un ordenador* (capítulo 13), como el *use-after-free* o el desbordamiento, son comportamiento indefinido, y ahora sabes por qué son tan dañinos: corrompen las cabeceras y las listas del asignador, y el fallo aparece mucho después, en otro `malloc`. glibc hace algunas comprobaciones baratas en cada operación. Un doble `free` se detecta, porque el chunk ya está en la tcache:

```c
// código-salida: -6
#include <stdio.h>
#include <stdlib.h>
#include <sys/resource.h>

void liberar(void *p) { free(p); }   // en otra función, para que GCC no lo vea al compilar

int main(void) {
    setrlimit(RLIMIT_CORE, &(struct rlimit){0, 0});   // sin volcado de memoria
    char *p = malloc(32);
    liberar(p);
    liberar(p);                      // doble free: glibc lo detecta y aborta
    puts("no llega");
    return 0;
}
```

La directiva `// código-salida: -6` le dice al comprobador del libro que el programa debe morir por la señal 6, SIGABRT. En la terminal, compilado como `doble`:

```bash
LC_ALL=C bash -c './doble; echo "exit: $?"'
```

```text
free(): double free detected in tcache 2
bash: line 1: 653285 Aborted                    (core dumped) ./doble
exit: 134
```

134 es 128 + 6, la convención de la shell para «muerto por la señal 6». El «core dumped» engaña un poco: en mi máquina los volcados van por una tubería a `systemd-coredump`, que respeta el límite `RLIMIT_CORE` a 0 que puso el programa (con `setrlimit`, de POSIX) y no guarda nada (`coredumpctl list` lo muestra con `COREFILE none`).

Pero glibc solo pilla lo que deja una cabecera incoherente. Un byte de más dentro del espacio útil o una lectura de memoria liberada pasan inadvertidos. Para eso está **AddressSanitizer** (`-fsanitize=address`), que rodea cada bloque de zonas prohibidas, retrasa la reutilización de lo liberado y lo detecta en el acto.

## Resumen

- El kernel da memoria en páginas, con **`brk`** (mueve el final del *heap*; solo devuelve por el final) y **`mmap`** (VMA independientes). `malloc` reparte esos bloques grandes en trozos.
- En glibc, cada bloque es un **chunk** con una cabecera de 8 bytes delante: el tamaño (múltiplo de 16) y tres bits, P, M y A. El mínimo es 32 bytes, con 24 útiles.
- Los chunks libres se reutilizan desde la **tcache** (por hilo, sin cerrojos, una pila por tamaño), los **bins** de la arena y el ***top chunk***; al liberar, los vecinos libres se **fusionan**.
- Hay una **arena** principal (con `brk`) y otras con `mmap` para los hilos; `MALLOC_ARENA_MAX` las limita cuando hay muchos hilos y el RSS se dispara.
- Los bloques grandes van a `mmap` según **`M_MMAP_THRESHOLD`** (128 KiB al principio, sube dinámicamente cuando liberas bloques grandes).
- La memoria no baja tras `free` por la **fragmentación externa**: el *heap* solo encoge por el final. `malloc_trim(0)` devuelve los huecos con `madvise`. Un RSS alto y estable tras un pico no es una fuga.
- Python pone **pymalloc** encima para los objetos de hasta 512 bytes. **jemalloc**, **tcmalloc** y **mimalloc** se prueban con `LD_PRELOAD`.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Cuánta memoria real ocupan un millón de <code>malloc(10)</code> en glibc? ¿Y un millón de <code>malloc(100)</code>? ¿Qué porcentaje se desperdicia en cada caso?</summary>

Un `malloc(10)` usa el chunk mínimo, de 32 bytes (24 útiles). Un `malloc(100)` necesita 100 + 8 de cabecera = 108, redondeado a múltiplo de 16: 112 bytes.

```python
def coste(pedido, chunk, n=1_000_000):
    """MiB ocupados y porcentaje desperdiciado."""
    return n * chunk // 2**20, round(100 * (chunk - pedido) / chunk)

print(coste(10, 32))  # => (30, 69)
print(coste(100, 112))  # => (106, 11)
```

Con bloques de 10 bytes, el 69 % de la memoria es cabecera y relleno. Por eso pymalloc no lleva cabecera por bloque: todos los bloques de un *pool* miden lo mismo y el tamaño se apunta una vez, en la cabecera del *pool*.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe un programa en C que reserve 1 000 bloques de 4 000 bytes, libere todos menos el último y compare el <i>program break</i> (<code>sbrk(0)</code>) antes y después. Repite liberando también el último. ¿Qué cambia y por qué?</summary>

```c
#define _DEFAULT_SOURCE          // sbrk no es C estándar (ni ya POSIX)
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>

int main(void) {
    char *v[1000];
    for (int i = 0; i < 1000; i++) v[i] = malloc(4000);
    char *antes = sbrk(0);
    for (int i = 0; i < 999; i++) free(v[i]);
    char *sin_el_ultimo = sbrk(0);
    free(v[999]);
    char *con_el_ultimo = sbrk(0);
    // printf reserva su buffer con malloc: se llama al final para no estorbar
    printf("sin el último: %d\n", sin_el_ultimo == antes);     // => sin el último: 1
    printf("con el último: %d\n", con_el_ultimo < antes);      // => con el último: 1
    return 0;
}
```

Mientras el último bloque sigue vivo, el chunk libre que forman los otros 999 al fusionarse no toca el final del *heap*, y el *break* no se mueve. Al liberar el último, todo se fusiona con el *top chunk*; como supera el umbral de recorte (128 KiB), `free` llama a `brk` para bajar el final. Los bloques son de 4 000 bytes, más de lo que guarda la tcache, para que cada `free` vaya directo a la arena: con bloques de 1 KiB, que pasan por la tcache, en mi glibc 2.44 el *heap* no llegaba a recortarse, y es un comportamiento que cambia entre versiones. Ojo con un detalle del programa: el primer `printf` reserva con `malloc` el *buffer* de `stdout`, y si lo llamas entre medias, ese *buffer* se coloca al final del *heap* y es él quien impide recortarlo.
</details>

<details class="ej" markdown="1">
<summary>3. Un servicio FastAPI con 4 <i>workers</i> de uvicorn y un <i>threadpool</i> para los <i>endpoints</i> síncronos pasa de 300 MiB a 1,5 GiB de RSS por <i>worker</i> después de un informe mensual que procesa un millón de filas, y no vuelve a bajar. <code>tracemalloc</code> dice que Python tiene asignados 120 MiB. ¿Fuga o no? ¿Qué harías?</summary>

Lo más probable es que no sea una fuga: Python ha liberado los objetos, pero la memoria se queda dentro del proceso por tres causas:

1. **Fragmentación del *heap* de glibc**: los objetos grandes (filas, *strings* de más de 512 bytes, *buffers* del driver) se liberaron, pero quedan supervivientes repartidos que impiden recortar el *heap*.
2. **Arenas de glibc**: el *threadpool* tiene decenas de hilos (40 por defecto en AnyIO), y cada uno pudo crear o usar su propia arena, que retiene su memoria libre.
3. **Arenas de pymalloc** que no se han vaciado del todo.

Para confirmarlo: el RSS no debe seguir creciendo en la siguiente ejecución del informe.

Qué hacer, por orden: procesar el informe en *streaming* (cursor del servidor y respuesta por partes) para que nunca haya un millón de filas en memoria; arrancar con `MALLOC_ARENA_MAX=2`; llamar a `malloc_trim(0)` con `ctypes` al terminar la tarea; o mover el informe a un proceso aparte (una tarea en segundo plano en otro *worker*) que muere al acabar y devuelve toda su memoria.
</details>
