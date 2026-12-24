# Proyecto: un `malloc` de juguete

En el capítulo 10 abriste el `malloc` de glibc: *chunks* con cabecera, listas de bloques libres, fusión de vecinos, regiones pedidas al kernel. Ahora vas a escribir uno. Es pequeño (unas 150 líneas de C), pero tiene todas las piezas de verdad: pide memoria al kernel con `mmap`, la trocea en bloques con cabecera, reutiliza lo liberado con una lista de libres, divide los bloques grandes, fusiona los vecinos libres y pide otra región cuando no queda sitio. Al terminar sabrás por qué un *use-after-free* corrompe un asignador, qué es la fragmentación por dentro y qué hace glibc mejor que tú.

Repasa antes el capítulo 9 (`mmap` y páginas), el 10 (cabeceras, *bins*, fusión) y, de *Cómo funciona un ordenador*, el capítulo 13 (punteros, aritmética de punteros y alineación). Es el primer proyecto en C del libro: te bastan los punteros, `struct`, los operadores de bits y `memcpy`.

!!! nota "Cómo hacer este proyecto"
    Hazlo **sin IA**. Cada etapa tiene pistas plegadas: ábrelas solo si te atascas más de 15 minutos. La solución completa está al final, también plegada. Puedes preguntar dudas de conceptos con el botón de cada sección, pero escribe tú el código. Compila siempre con `-g -fsanitize=address,undefined` mientras desarrollas: un fallo de punteros en un asignador no avisa, solo corrompe.

## Qué vas a construir

Un asignador con la interfaz de `malloc`, `free` y `realloc`, en un fichero `mimalloc.c` (nada que ver con el mimalloc de Microsoft del capítulo 10: el nombre es solo «mi malloc»). Su especificación, que las pruebas comprueban al pie de la letra:

- **Regiones.** La memoria se pide al kernel con `mmap` anónimo en **regiones** de `MI_REGION` bytes (1 MiB). Si una petición no cabe en una región normal, se pide una región mayor, redondeada a páginas de 4 KiB. Las regiones no se devuelven nunca (eso queda para «Para ir más allá»).
- **Bloques.** Cada región se parte en bloques contiguos. Cada bloque empieza por una **cabecera** de `MI_CABECERA` = 16 bytes y sigue con sus **bytes útiles**, siempre múltiplo de 16 (16 como mínimo). El puntero que devuelve `mi_malloc` apunta justo detrás de la cabecera, y siempre está alineado a 16.
- **Fin de región.** Cada región termina con una cabecera más, sin bytes útiles y marcada como ocupada, que señala el final. Una región nueva tiene, por tanto, un solo bloque libre de `MI_REGION - 2 * MI_CABECERA` bytes útiles.
- **Reservar.** `mi_malloc(n)` redondea `n` a múltiplo de 16 y recorre la **lista de libres** desde el principio hasta el primer bloque en que quepa (*first-fit*). Si sobra sitio para otro bloque (una cabecera y al menos 16 bytes útiles), lo **divide**: el bloque reservado se queda al principio y el resto, libre, detrás. Si ningún bloque sirve, pide una región nueva. `mi_malloc(0)` devuelve `NULL`.
- **Liberar.** `mi_free(p)` marca el bloque como libre y lo **fusiona** con el bloque de después y con el de antes si están libres. El bloque resultante se inserta **al principio** de la lista de libres. `mi_free(NULL)` no hace nada.
- **Cambiar de tamaño.** `mi_realloc(p, n)` se comporta como `realloc`: con `p == NULL` es `mi_malloc(n)`; con `n == 0` libera y devuelve `NULL`; si `n` cabe en los bytes útiles de `p`, devuelve `p`; si no, reserva otro bloque, copia y libera el viejo.

Así queda una región después de unas cuantas operaciones:

![Diagrama de una región de 1 MiB pedida con mmap, partida en bloques contiguos de izquierda a derecha: cabecera de 16 bytes, datos ocupados, cabecera de 16, un bloque libre pequeño, cabecera de 16, un bloque libre grande y la cabecera de fin de 16 bytes. Una flecha marcada «mi_malloc devuelve esto» apunta al principio de los datos, justo después de la primera cabecera. Una flecha de doble sentido une los dos bloques libres: es la lista de libres, cuyos enlaces van dentro de los propios bloques libres.](figures/12-malloc-region.svg "Una región después de unas cuantas operaciones")

La interfaz va en `mimalloc.h`. Además de las tres funciones, declara cuatro de inspección que usan las pruebas, como haría un depurador del asignador:

```c
// archivo: mimalloc.h
#ifndef MIMALLOC_H
#define MIMALLOC_H
#include <stddef.h>

#define MI_REGION (1024 * 1024)   // tamaño normal de una región pedida con mmap
#define MI_CABECERA 16            // bytes de cabecera delante de cada bloque
#define MI_ALINEACION 16          // alineación de los punteros devueltos

void *mi_malloc(size_t n);
void mi_free(void *p);
void *mi_realloc(void *p, size_t n);

// Para las pruebas: lo que haría un depurador del asignador.
size_t mi_tamano(const void *p);  // bytes útiles del bloque de p
size_t mi_regiones(void);         // regiones pedidas con mmap hasta ahora
size_t mi_num_libres(void);       // bloques en la lista de libres
size_t mi_libre_total(void);      // suma de los bytes útiles de los bloques libres

#endif
```

Un uso típico, y lo que diría con una implementación correcta:

```text
char *a = mi_malloc(1);       // 16 útiles, en una región nueva: mi_regiones() == 1
char *b = mi_malloc(100);     // 112 útiles, justo detrás: b == a + 32
mi_free(a);                   // un bloque libre más al principio de la región
char *c = mi_malloc(10);      // first-fit: reutiliza el hueco de a, c == a
```

## Las pruebas

Las pruebas van en `pruebas.c` y definen `const char *comprobar(void)`, que ejecuta las etapas en orden y devuelve `"todas las pruebas superadas"`. Como en C no hay excepciones, cada comprobación es un `assert`: si falla, el programa se detiene y te dice el fichero, la línea y la condición. Las etapas comparten el estado del asignador (no hay forma de «reiniciarlo»), así que cada una mide **diferencias** respecto a lo que dejó la anterior, y `comprobar` debe llamarse antes de cualquier otra reserva con `mi_malloc`.

Para ejecutarlas, escribe un `main.c` que llame a `comprobar` (como el del final de la solución) y compila los tres ficheros juntos:

```bash
gcc -std=c17 -Wall -Wextra -g -fsanitize=address,undefined main.c mimalloc.c pruebas.c -o pruebas
./pruebas
```

```c
// archivo: pruebas.c
#include <assert.h>
#include <stdint.h>
#include <string.h>
#include "mimalloc.h"

#define MAX_VIVOS 64
static void *vivos[MAX_VIVOS];    // bloques de las etapas 1 a 4, para liberarlos al final
static int num_vivos;

static void *guardar(void *p) {
    assert(num_vivos < MAX_VIVOS);
    vivos[num_vivos++] = p;
    return p;
}

static int alineado(const void *p) { return (uintptr_t)p % MI_ALINEACION == 0; }

static void etapa1(void) {        // reservar de una región, dividiendo
    assert(mi_regiones() == 0 && mi_num_libres() == 0);
    assert(mi_malloc(0) == NULL);
    char *a = guardar(mi_malloc(1));
    assert(a != NULL && alineado(a));
    assert(mi_regiones() == 1 && mi_tamano(a) == 16);
    char *b = guardar(mi_malloc(100));
    assert(alineado(b) && mi_tamano(b) == 112);
    assert(b == a + 16 + MI_CABECERA);
    assert(mi_num_libres() == 1);
    assert(mi_libre_total() == MI_REGION - 2 * MI_CABECERA
                               - (16 + MI_CABECERA) - (112 + MI_CABECERA));
    memset(a, 'a', 16);
    memset(b, 'b', 112);
    assert(a[15] == 'a' && b[0] == 'b');
}

static void etapa2(void) {        // liberar y reutilizar (first-fit)
    mi_free(NULL);
    char *c = guardar(mi_malloc(64));
    char *d = mi_malloc(64);
    char *e = guardar(mi_malloc(64));
    size_t n = mi_num_libres();
    mi_free(d);
    assert(mi_num_libres() == n + 1);
    char *f = mi_malloc(50);          // 64 útiles: el hueco de d, entero
    assert(f == d && mi_num_libres() == n);
    mi_free(f);
    char *g = guardar(mi_malloc(16)); // el hueco se divide: 16 + cabecera + 32
    assert(g == d && mi_tamano(g) == 16);
    assert(mi_num_libres() == n + 1);
    (void)c; (void)e;
}

static void etapa3(void) {        // fusionar vecinos libres
    char *x = mi_malloc(200), *y = mi_malloc(200), *z = mi_malloc(200);
    char *tapon = mi_malloc(16);
    assert(y == x + 208 + MI_CABECERA && z == y + 208 + MI_CABECERA);
    size_t n = mi_num_libres();
    mi_free(y);
    assert(mi_num_libres() == n + 1);
    mi_free(x);                        // x se une con y
    assert(mi_num_libres() == n + 1);
    mi_free(z);                        // x+y se une con z
    assert(mi_num_libres() == n + 1);
    char *w = guardar(mi_malloc(3 * 208 + 2 * MI_CABECERA));
    assert(w == x && mi_num_libres() == n);
    size_t total = mi_libre_total();
    mi_free(tapon);                    // se une con el bloque libre del final
    assert(mi_num_libres() == n && mi_libre_total() == total + 16 + MI_CABECERA);
}

static void etapa4(void) {        // más regiones y bloques grandes
    size_t r = mi_regiones();
    char *grande = guardar(mi_malloc(MI_REGION));
    assert(grande != NULL && alineado(grande) && mi_tamano(grande) >= MI_REGION);
    assert(mi_regiones() == r + 1);
    memset(grande, 'G', MI_REGION);
    int vueltas = 0;
    while (mi_regiones() == r + 1) {   // llenar hasta que haga falta otra región
        char *p = guardar(mi_malloc(64 * 1024));
        assert(p != NULL && ++vueltas <= 20);
        memset(p, 'p', 64 * 1024);
    }
    assert(mi_regiones() == r + 2 && vueltas >= 15);
    assert(grande[MI_REGION - 1] == 'G');
}

static void etapa5(void) {        // mi_realloc
    char *p = mi_realloc(NULL, 10);
    assert(p != NULL);
    strcpy(p, "hola");
    char *q = mi_realloc(p, 12);       // cabe en sus 16 bytes útiles
    assert(q == p);
    char *r = mi_realloc(q, 1000);
    assert(r != NULL && alineado(r) && mi_tamano(r) >= 1000);
    assert(strcmp(r, "hola") == 0);
    assert(mi_realloc(r, 0) == NULL);  // equivale a liberar
}

static uint32_t semilla = 12345;
static uint32_t azar(void) {      // xorshift32: la misma secuencia en cualquier máquina
    semilla ^= semilla << 13;
    semilla ^= semilla >> 17;
    semilla ^= semilla << 5;
    return semilla;
}

#define N 2000
static unsigned char *ptr[N];
static size_t tam[N];

static int intacto(int k) {
    for (size_t i = 0; i < tam[k]; i++)
        if (ptr[k][i] != (unsigned char)k) return 0;
    return 1;
}

static void etapa6(void) {        // estrés: miles de operaciones al azar
    for (int i = 0; i < 50000; i++) {
        int k = azar() % N;
        if (ptr[k] != NULL && azar() % 8 == 0) {          // cambiar de tamaño
            size_t nuevo = 1 + azar() % 3000;
            size_t comun = nuevo < tam[k] ? nuevo : tam[k];
            assert(intacto(k));
            ptr[k] = mi_realloc(ptr[k], nuevo);
            for (size_t j = 0; j < comun; j++) assert(ptr[k][j] == (unsigned char)k);
            tam[k] = nuevo;
            memset(ptr[k], k, nuevo);
        } else if (ptr[k] != NULL) {                    // liberar
            assert(intacto(k));
            mi_free(ptr[k]);
            ptr[k] = NULL;
        } else {                                       // reservar
            tam[k] = azar() % 50 == 0 ? 1 + azar() % 200000 : 1 + azar() % 2000;
            ptr[k] = mi_malloc(tam[k]);
            assert(ptr[k] != NULL && alineado(ptr[k]) && mi_tamano(ptr[k]) >= tam[k]);
            memset(ptr[k], k, tam[k]);
        }
    }
    for (int k = 0; k < N; k++) {      // ningún bloque vivo se solapa con otro
        if (ptr[k] == NULL) continue;
        assert(intacto(k));
        for (int m = k + 1; m < N; m++)
            if (ptr[m] != NULL)
                assert(ptr[k] + tam[k] <= ptr[m] || ptr[m] + tam[m] <= ptr[k]);
    }
    assert(mi_regiones() <= 24);       // sin reutilizar harían falta más de 70
    for (int k = 0; k < N; k++) mi_free(ptr[k]);
    for (int i = 0; i < num_vivos; i++) mi_free(vivos[i]);
    assert(mi_num_libres() == mi_regiones());   // todo fusionado: un bloque por región
}

const char *comprobar(void) {
    etapa1();
    etapa2();
    etapa3();
    etapa4();
    etapa5();
    etapa6();
    return "todas las pruebas superadas";
}
```

Fíjate en cómo comprueba cada etapa lo que no se ve desde fuera: `mi_num_libres` y `mi_libre_total` delatan si has dividido o fusionado; las direcciones (`b == a + 16 + MI_CABECERA`) delatan dónde has colocado cada bloque; y el estrés final rellena cada bloque con un byte distinto, de modo que cualquier solapamiento entre dos bloques vivos estropea el contenido de uno de ellos.

## Etapa 1: la primera región y la cabecera

Empieza por las estructuras. Una cabecera de 16 bytes da para dos `size_t`, y con eso tienes que saber el tamaño del bloque, si está libre y (para la etapa 3) dónde empieza el bloque anterior. Después escribe `mi_malloc` sin `mi_free`: la primera llamada crea una región con `mmap` (con su bloque libre y su cabecera de fin), y cada reserva corta el principio del bloque libre. Implementa también `mi_tamano`, `mi_regiones`, `mi_num_libres` y `mi_libre_total`.

<details class="ej" markdown="1">
<summary>Pista: dónde guardar «libre u ocupado»</summary>

Los bytes útiles son siempre múltiplo de 16, así que sus 4 bits bajos valen 0. Igual que glibc con sus bits P, M y A (capítulo 10), puedes guardar ahí banderas: el bit 0 para «ocupado» y, más adelante, otro para «primer bloque de la región». Para leer el tamaño, borra las banderas con una máscara (`info & ~(size_t)15`); para cambiarlo, consérvalas (`nuevo | (info & 15)`). Así la cabecera queda en dos campos: el tamaño con banderas y el tamaño del bloque anterior.
</details>

<details class="ej" markdown="1">
<summary>Pista: aritmética de punteros con cabeceras</summary>

Trabaja con `char *` para moverte por bytes (*Cómo funciona un ordenador*, capítulo 13): los datos de un bloque están en `(char *)c + MI_CABECERA`, y la cabecera de un puntero `p` de usuario, en `(char *)p - MI_CABECERA`. El bloque siguiente empieza donde terminan los datos del actual: `(char *)c + MI_CABECERA + util(c)`. Escribe estas cuentas una sola vez, en funciones pequeñas (`datos`, `cab`, `siguiente`), y no vuelvas a escribirlas a mano: es donde se cuelan los errores de 16 bytes. Como `mmap` devuelve memoria alineada a página y todo mide múltiplos de 16, cualquier dirección de datos queda alineada a 16 sin hacer nada más.
</details>

## Etapa 2: liberar y reutilizar

Ahora `mi_free` (de momento, sin fusionar) y la **lista de libres**. Un bloque liberado va al principio de la lista; `mi_malloc` recorre la lista y se queda con el primero en que quepa la petición. Si sobra sitio para una cabecera y 16 bytes útiles, divide el bloque. La prueba reserva tres bloques de 64 bytes, libera el del medio y comprueba que una petición de 50 bytes reutiliza exactamente ese hueco, y que una de 16 lo parte en dos.

<details class="ej" markdown="1">
<summary>Pista: la lista de libres no necesita memoria aparte</summary>

¿Dónde guardas los punteros de la lista? En el propio bloque libre: sus bytes útiles no los está usando nadie, y como mínimo hay 16, justo lo que ocupan dos punteros. Define un `struct enlaces { cabecera *sig, *ant; }` y colócalo al principio de los datos del bloque libre. Es lo mismo que hace glibc, y es la razón por la que escribir en memoria ya liberada destroza un asignador: estás pisando sus punteros. Una lista **doble** (con `ant`) te permite quitar un bloque de en medio en tiempo constante, que vas a necesitar al fusionar.
</details>

<details class="ej" markdown="1">
<summary>Pista: el orden al dividir</summary>

Quita el bloque de la lista **antes** de dividirlo, porque al dividir cambias su tamaño y escribes una cabecera nueva en medio. Luego: ajusta el tamaño del bloque reservado, escribe la cabecera del resto justo detrás, márcalo libre e insértalo en la lista. Comprueba la condición con cuidado: el resto necesita sitio para su cabecera **y** para 16 bytes útiles; si no, entrega el bloque entero (es fragmentación interna, como el chunk de 32 bytes de glibc para un `malloc(1)`).
</details>

## Etapa 3: fusionar vecinos

Sin fusión, la memoria se va partiendo en trozos cada vez más pequeños hasta que ninguno sirve (fragmentación externa). Al liberar, mira el bloque de después y el de antes: si están libres, quítalos de la lista y únelos con el tuyo. La prueba libera tres bloques seguidos en orden «medio, izquierda, derecha» y comprueba que siempre queda un único hueco, que luego reutiliza una petición del tamaño exacto de los tres más dos cabeceras.

<details class="ej" markdown="1">
<summary>Pista: el bloque de antes</summary>

El de después es fácil: `siguiente(c)`. El de antes no se puede calcular solo con tu cabecera, salvo que guardes en ella el **tamaño del bloque anterior** (es el campo `prev_size` de glibc). Con él, el anterior empieza en `(char *)c - c->previo - MI_CABECERA`. Eso te obliga a mantener ese campo al día: cada vez que cambies el tamaño de un bloque (al dividir o al fusionar), actualiza el `previo` del bloque que viene detrás. Hazlo en una sola función, `fijar_util(c, u)`, y úsala siempre.
</details>

<details class="ej" markdown="1">
<summary>Pista: los bordes de la región</summary>

El primer bloque de una región no tiene anterior: si calculas uno, caerás fuera de la región (o, peor, en otra). Márcalo con una bandera, «primero», y consúltala antes de mirar atrás. Por el otro lado, la cabecera de fin está marcada como ocupada, así que nunca intentarás fusionar con lo que hay después de la región. Ojo al fusionar con el anterior: el bloque que sobrevive es el anterior, que conserva **su** bandera de «primero» si la tenía.
</details>

## Etapa 4: más regiones y bloques grandes

Cuando ningún bloque libre sirve, pide otra región e inténtalo de nuevo. Si la petición no cabe en una región normal, la región será del tamaño necesario (los bytes útiles más dos cabeceras, redondeado a 4 KiB). La prueba reserva 1 MiB (que no cabe en una región de 1 MiB con sus cabeceras) y luego bloques de 64 KiB hasta llenar la primera región y forzar una tercera.

<details class="ej" markdown="1">
<summary>Pista: reintentar sin repetir código</summary>

Envuelve la búsqueda en un bucle de dos intentos: busca en la lista; si no hay nada, crea la región (que inserta su bloque libre al principio de la lista) y vuelve a buscar, que ahora seguro encuentra ese bloque. Si `mmap` falla (devuelve `MAP_FAILED`, no `NULL`), `mi_malloc` debe devolver `NULL`, como `malloc`. Y protégete de los desbordamientos: redondear `n` cerca de `SIZE_MAX` da la vuelta y produce un tamaño pequeño; rechaza las peticiones absurdas antes de redondear.
</details>

## Etapa 5: `mi_realloc`

Con lo anterior, `mi_realloc` es casi gratis. La prueba comprueba los tres casos especiales y que el contenido se conserva al crecer.

<details class="ej" markdown="1">
<summary>Pista: qué copiar y en qué orden</summary>

Si hay que mover el bloque, reserva el nuevo **antes** de liberar el viejo: si la reserva falla, `realloc` debe devolver `NULL` y dejar el bloque original intacto (por eso en C se escribe `q = realloc(p, n); if (q) p = q;` y no `p = realloc(p, n)`). Copia los bytes útiles del viejo, que son menos que los del nuevo porque estás creciendo. Y no liberes antes de copiar: en tu asignador, `mi_free` puede fusionar y escribir enlaces justo encima de los datos que querías copiar.
</details>

## Etapa 6: el estrés

La última etapa hace 50 000 operaciones al azar sobre 2 000 punteros: reservar (de 1 a 2 000 bytes, y a veces hasta 200 000), liberar y cambiar de tamaño. Usa un generador *xorshift* propio con semilla fija, para que la secuencia sea la misma en cualquier máquina (`rand` de la biblioteca de C no lo garantiza). Cada bloque se rellena con un byte que identifica su posición, y antes de liberarlo se comprueba que nadie lo ha pisado. Al final comprueba que ningún par de bloques vivos se solapa, que no se han pedido más de 24 regiones (sin reutilizar memoria harían falta más de 70: se reservan unos 72 MiB en total, con un máximo de unos 4 MiB vivos a la vez), y que tras liberarlo todo, la fusión deja exactamente un bloque libre por región.

<details class="ej" markdown="1">
<summary>Pista: si el estrés falla y las etapas no</summary>

Un fallo aquí casi siempre es un `previo` desactualizado o un bloque que está dos veces en la lista (o que está en la lista y ocupado a la vez). Dos herramientas: AddressSanitizer no ve tus errores dentro de una región (para él, toda la región es memoria válida de `mmap`), así que escribe una función de depuración que recorra cada región bloque a bloque comprobando que el `previo` de cada uno coincide con el tamaño del anterior, que no hay dos libres seguidos (se habrían fusionado) y que el número de libres coincide con la longitud de la lista. Llámala tras cada operación mientras depuras y quítala después.
</details>

## Para ir más allá

- **Devolver memoria al kernel.** Cuando una región queda con un único bloque libre que la ocupa entera, quítalo de la lista y haz `munmap`. Para eso necesitas saber dónde empieza y cuánto mide cada región: guárdalo en una cabecera de región. Piensa en la histéresis: si devuelves la última región y la siguiente reserva la vuelve a pedir, pagarás `mmap` en bucle (el problema que resuelve el umbral dinámico de glibc).
- **`mi_realloc` en el sitio.** Si el bloque de después está libre y la suma alcanza, crece sin copiar. Si encoges mucho, divide y devuelve el resto a la lista.
- **Listas por tamaño.** Sustituye la lista única por varias, una por rango de tamaños (16, 32, 48… hasta 512, y luego potencias de dos). Mide con el estrés cuánto baja el tiempo de `mi_malloc`.
- **Varios hilos.** Protege el asignador con un `pthread_mutex_t` (capítulo 13) y mide la contención con 8 hilos. Después prueba una caché por hilo con `_Thread_local`, como la tcache.
- **Sustituir a `malloc`.** Renombra las funciones a `malloc`, `free`, `realloc` y `calloc`, compílalo como biblioteca dinámica (`-shared -fPIC`) y cárgalo con `LD_PRELOAD` en `ls` o en `python3` (capítulo 10). Tendrás que garantizar la alineación de 16, que `calloc` devuelve ceros y que funciona con varios hilos.

## Solución

<details class="ej" markdown="1">
<summary>Ver una solución completa (intenta antes hacerlo tú)</summary>

```c
// archivo: mimalloc.c
#define _DEFAULT_SOURCE           // MAP_ANONYMOUS no es C estándar
#include "mimalloc.h"
#include <stdint.h>
#include <string.h>
#include <sys/mman.h>

// Cada bloque empieza por esta cabecera de 16 bytes; los datos van detrás.
typedef struct cabecera {
    size_t previo;    // bytes útiles del bloque anterior en memoria
    size_t info;      // bytes útiles (múltiplo de 16) | OCUPADO | PRIMERO
} cabecera;

// Un bloque libre guarda los enlaces de la lista en su propio espacio útil.
typedef struct enlaces {
    cabecera *sig, *ant;
} enlaces;

enum { OCUPADO = 1, PRIMERO = 2, BANDERAS = 15, PAGINA = 4096 };

static cabecera *libres;          // lista doble de bloques libres
static size_t regiones;

static size_t redondear(size_t n, size_t m) { return (n + m - 1) / m * m; }
static size_t util(const cabecera *c) { return c->info & ~(size_t)BANDERAS; }
static char *datos(cabecera *c) { return (char *)c + MI_CABECERA; }
static cabecera *cab(const void *p) { return (cabecera *)((char *)p - MI_CABECERA); }
static enlaces *enl(cabecera *c) { return (enlaces *)datos(c); }
static cabecera *siguiente(cabecera *c) { return (cabecera *)(datos(c) + util(c)); }

static cabecera *anterior(cabecera *c) {
    if (c->info & PRIMERO) return NULL;
    return (cabecera *)((char *)c - c->previo - MI_CABECERA);
}

static void fijar_util(cabecera *c, size_t u) {     // conserva las banderas
    c->info = u | (c->info & BANDERAS);
    siguiente(c)->previo = u;
}

static void insertar(cabecera *c) {                 // al principio de la lista
    enl(c)->ant = NULL;
    enl(c)->sig = libres;
    if (libres) enl(libres)->ant = c;
    libres = c;
}

static void quitar(cabecera *c) {
    if (enl(c)->ant) enl(enl(c)->ant)->sig = enl(c)->sig;
    else libres = enl(c)->sig;
    if (enl(c)->sig) enl(enl(c)->sig)->ant = enl(c)->ant;
}

static int nueva_region(size_t u) {
    size_t total = redondear(u + 2 * MI_CABECERA, PAGINA);
    if (total < MI_REGION) total = MI_REGION;
    char *r = mmap(NULL, total, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    if (r == MAP_FAILED) return 0;
    cabecera *primero = (cabecera *)r;
    primero->previo = 0;
    primero->info = (total - 2 * MI_CABECERA) | PRIMERO;
    cabecera *fin = siguiente(primero);               // epílogo: ocupado, 0 útiles
    fin->previo = util(primero);
    fin->info = OCUPADO;
    insertar(primero);
    regiones++;
    return 1;
}

static void dividir(cabecera *c, size_t u) {        // c ya no está en la lista
    if (util(c) < u + MI_CABECERA + MI_ALINEACION) return;   // el resto no daría un bloque
    size_t resto_util = util(c) - u - MI_CABECERA;
    fijar_util(c, u);
    cabecera *resto = siguiente(c);
    resto->info = 0;                                  // libre, sin banderas
    fijar_util(resto, resto_util);                    // también el previo del siguiente
    insertar(resto);
}

void *mi_malloc(size_t n) {
    if (n == 0 || n > SIZE_MAX / 2) return NULL;
    size_t u = redondear(n, MI_ALINEACION);
    for (int intento = 0; intento < 2; intento++) {
        for (cabecera *c = libres; c != NULL; c = enl(c)->sig) {
            if (util(c) >= u) {                       // first-fit
                quitar(c);
                dividir(c, u);
                c->info |= OCUPADO;
                return datos(c);
            }
        }
        if (!nueva_region(u)) return NULL;
    }
    return NULL;                                      // no debería llegar aquí
}

void mi_free(void *p) {
    if (p == NULL) return;
    cabecera *c = cab(p);
    c->info &= ~(size_t)OCUPADO;
    cabecera *sig = siguiente(c);
    if (!(sig->info & OCUPADO)) {                     // fusionar con el de después
        quitar(sig);
        fijar_util(c, util(c) + MI_CABECERA + util(sig));
    }
    cabecera *ant = anterior(c);
    if (ant != NULL && !(ant->info & OCUPADO)) {      // y con el de antes
        quitar(ant);
        fijar_util(ant, util(ant) + MI_CABECERA + util(c));
        c = ant;
    }
    insertar(c);
}

void *mi_realloc(void *p, size_t n) {
    if (p == NULL) return mi_malloc(n);
    if (n == 0) {
        mi_free(p);
        return NULL;
    }
    if (n <= util(cab(p))) return p;                  // ya cabe
    void *nuevo = mi_malloc(n);
    if (nuevo == NULL) return NULL;                   // p sigue siendo válido
    memcpy(nuevo, p, util(cab(p)));
    mi_free(p);
    return nuevo;
}

size_t mi_tamano(const void *p) { return util(cab(p)); }
size_t mi_regiones(void) { return regiones; }

size_t mi_num_libres(void) {
    size_t n = 0;
    for (cabecera *c = libres; c != NULL; c = enl(c)->sig) n++;
    return n;
}

size_t mi_libre_total(void) {
    size_t total = 0;
    for (cabecera *c = libres; c != NULL; c = enl(c)->sig) total += util(c);
    return total;
}
```

Y el programa principal, que compila `mimalloc.c` y `pruebas.c` junto con él:

```c
// con: mimalloc.c pruebas.c
#include <stdio.h>

const char *comprobar(void);

int main(void) {
    printf("%s\n", comprobar());  // => todas las pruebas superadas
    return 0;
}
```

Detalles que merece la pena mirar:

- Todo el acceso a la memoria pasa por seis funciones de una línea (`util`, `datos`, `cab`, `enl`, `siguiente`, `anterior`). En un asignador, la aritmética de punteros repartida por el código es la mayor fuente de errores; concentrada, se revisa de un vistazo.
- `fijar_util` es el único sitio que cambia un tamaño, y siempre actualiza el `previo` del bloque siguiente. Es el **invariante** del que depende la fusión hacia atrás. La cabecera de fin existe, en parte, para que `siguiente` siempre tenga una cabecera donde escribir ese `previo`.
- `dividir` escribe `resto->info = 0` antes de `fijar_util`, porque `fijar_util` conserva las banderas y ahí había bytes de datos viejos.
- Al fusionar con el anterior, el bloque que sobrevive es `ant`, con su bandera `PRIMERO` intacta, y es el que se inserta en la lista.
- `mi_malloc` rechaza tamaños por encima de `SIZE_MAX / 2`: sin eso, `redondear` desbordaría y un `mi_malloc(SIZE_MAX)` devolvería un bloque de 16 bytes, un clásico de vulnerabilidad.
- Los bloques libres no ocupan memoria extra: los enlaces viven en sus bytes útiles. Por eso el bloque mínimo tiene 16 bytes útiles, y por eso un *use-after-free* que escriba en los primeros 16 bytes rompe la lista: el siguiente `mi_malloc` seguirá un puntero basura.

Qué hace glibc distinto (capítulo 10):

- **Cabeceras de 8 bytes**, no 16: el campo «tamaño del anterior» solo hace falta cuando el anterior está libre, así que mientras está ocupado lo usan sus datos. Por eso un `malloc(24)` cabe en un chunk de 32.
- **Muchas listas** (*tcache* por hilo, *bins* por tamaño exacto y por rangos) en vez de una: encontrar un bloque es casi siempre O(1), y no un recorrido de la lista como tu *first-fit*. Los *bins* grandes están ordenados por tamaño, lo que aproxima el *best-fit*, que fragmenta menos.
- **Arenas** para varios hilos, con un cerrojo cada una, y la *tcache* sin cerrojos.
- **Bloques grandes directos a `mmap`**, con un umbral dinámico, y recorte del *heap* con `brk` y `malloc_trim`: devuelve memoria al kernel, cosa que tu asignador no hace.
- **Comprobaciones de seguridad** baratas en cada operación (doble `free`, punteros desalineados, tamaños incoherentes) y los punteros de la *tcache* cifrados con la dirección donde se guardan (*safe-linking*, desde glibc 2.32), para dificultar los ataques que sobrescriben la lista.
</details>
