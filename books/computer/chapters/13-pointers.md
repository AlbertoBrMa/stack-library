# Direcciones y punteros

Un *traceback* de Python que termina en `Segmentation fault (core dumped)`, sin más explicación, viene casi siempre de una extensión en C (un driver de base de datos, una librería de imágenes) que ha usado mal un **puntero**. Los punteros son la herramienta con la que C maneja la memoria directamente, y también la fuente de la mayoría de las vulnerabilidades graves del software de sistemas. Python, Java y JavaScript los esconden detrás de sus «referencias», pero por debajo están ahí.

En este capítulo vas a ver la memoria como la ve la CPU, un array enorme de bytes numerados, y a aprender los punteros de C desde cero. Después, la alineación, el mapa de memoria de un proceso, los errores de `malloc` y `free` y cómo cazarlos, qué es un *segmentation fault* y qué tiene que ver todo esto con `id()` en Python.

## La memoria es un array de bytes

Desde el punto de vista de un programa, la memoria es una fila larguísima de bytes, cada uno con un número: su **dirección**. La CPU no sabe nada de variables, listas u objetos; solo sabe leer y escribir bytes en direcciones (en la T16 del capítulo 10, `mem[dir]`). En x86-64, las direcciones son números de 64 bits, aunque en la práctica solo se usan 48 (el capítulo 14 explica por qué).

Una variable de C es un nombre para un trozo de esa fila. Un `int` ocupa 4 bytes consecutivos; su dirección es la del primero. Puedes ver esos bytes:

```c
#include <stdio.h>

int main(void) {
    int x = 0x12345678;
    unsigned char *b = (unsigned char *)&x;     // ver x como bytes sueltos
    printf("%zu bytes\n", sizeof x);  // => 4 bytes
    printf("%02x %02x %02x %02x\n", b[0], b[1], b[2], b[3]);  // => 78 56 34 12
    return 0;
}
```

Los bytes salen al revés porque x86-64 es *little endian*: el byte menos significativo va en la dirección más baja (capítulo 2). Todo lo demás de este capítulo son variaciones sobre esta idea: una dirección es un número, y lo que hay en ella son bytes que el programa interpreta con un tipo.

## Punteros desde cero: `&` y `*`

Un **puntero** es una variable cuyo valor es una dirección. Su tipo dice qué hay en esa dirección: `int *p` es «un puntero a `int`». Dos operadores lo hacen todo:

- **`&x`** («dirección de x») da la dirección donde vive `x`.
- **`*p`** («lo apuntado por p», *desreferenciar*) da el valor que hay en la dirección guardada en `p`. Se puede leer y escribir.

```c
#include <stdio.h>

int main(void) {
    int x = 42;
    int *p = &x;                 // p guarda la dirección de x
    printf("%d\n", *p);  // => 42
    *p = 7;                      // escribir a través del puntero
    printf("%d\n", x);  // => 7
    printf("%d\n", p == &x);  // => 1
    printf("%zu %zu\n", sizeof x, sizeof p);  // => 4 8
    return 0;
}
```

Tras `*p = 7`, `x` vale 7: `p` no es una copia de `x`, es un camino para llegar a ella. En C, `p == &x` es una comparación que vale 1 (verdadero) o 0. Y un puntero mide 8 bytes en x86-64, apunte a lo que apunte: es solo una dirección.

El asterisco tiene dos papeles que confunden al principio: en una **declaración** (`int *p`) dice «esto es un puntero»; en una **expresión** (`*p = 7`) significa «lo apuntado».

¿Para qué sirve? Para que una función modifique variables de quien la llama. En C, los argumentos se pasan **por valor**: la función recibe copias. Si le pasas direcciones, puede escribir en los originales:

```c
#include <stdio.h>

static void intercambiar(int *a, int *b) {
    int tmp = *a;
    *a = *b;
    *b = tmp;
}

int main(void) {
    int x = 1, y = 2;
    intercambiar(&x, &y);
    printf("%d %d\n", x, y);  // => 2 1
    return 0;
}
```

## Aritmética de punteros y arrays

Un array de C son elementos del mismo tipo, seguidos en memoria. Si `p` apunta a un elemento, `p + 1` apunta **al siguiente elemento**, no al byte siguiente: el compilador multiplica por el tamaño del tipo.

```c
#include <stdio.h>

int main(void) {
    int v[4] = {10, 20, 30, 40};
    int *p = v;                  // el nombre del array se convierte en &v[0]
    printf("%d %d %d\n", *p, *(p + 2), p[2]);  // => 10 30 30
    printf("%td\n", (char *)(p + 1) - (char *)p);  // => 4
    printf("%td\n", &v[3] - &v[0]);  // => 3
    printf("%zu\n", sizeof v);  // => 16
    return 0;
}
```

Cosas importantes que muestra:

- **`v[i]` es, por definición, `*(v + i)`**: el estándar de C define así el operador `[]`. Indexar un array es aritmética de punteros más una lectura. Es justo el modo de direccionamiento `[rdi+rax*4]` del capítulo 9.
- En casi todas las expresiones, el nombre de un array **se convierte** en un puntero a su primer elemento. Por eso `int *p = v` funciona.
- Restar dos punteros da la distancia en **elementos** (`%td` imprime ese tipo de resultado, `ptrdiff_t`). Convertidos a `char *` (bytes), la distancia entre `p` y `p + 1` es 4: el tamaño de un `int`.
- `sizeof v` da 16 (4 × 4) porque aquí `v` sigue siendo un array. Pero si pasas `v` a una función, lo que llega es un puntero: dentro, `sizeof` daría 8 y la función **no sabe cuántos elementos hay**. Por eso las funciones de C reciben el array y su longitud por separado.

Esa última consecuencia es la raíz de muchos problemas: C no comprueba los límites. `v[10]` compila y se ejecuta, y lee lo que haya 40 bytes después del principio de `v`. Es **comportamiento indefinido**: el estándar no dice qué pasa, y puede devolver basura, romper otra variable o colgar el programa.

`NULL` es el puntero nulo, una dirección que nunca es válida (en la práctica, 0). Se usa para decir «no apunta a nada», como `None`: el final de una lista enlazada, un `malloc` que ha fallado. Desreferenciar `NULL` es comportamiento indefinido; en Linux acaba en *segmentation fault*, como verás.

## `sizeof`, alineación y relleno

La CPU lee mejor cada dato **alineado**: un `int` de 4 bytes en una dirección múltiplo de 4, un `double` en una múltiplo de 8. Así, ningún dato queda partido entre dos líneas de caché (capítulo 12) ni entre dos páginas (capítulo 14). x86-64 tolera bien los accesos desalineados; otras arquitecturas los penalizan o los prohíben en ciertas instrucciones. Por eso la ABI System V de x86-64 (el contrato que siguen los compiladores en Linux) fija la alineación de cada tipo: 4 para `int`, 8 para `double`, `long` y punteros.

En un `struct`, el compilador respeta esas alineaciones metiendo bytes de **relleno** (*padding*) entre campos. El orden de los campos importa:

```c
#include <stdio.h>
#include <stddef.h>

struct mal  { char a; int b; char c; };
struct bien { int b; char a; char c; };
struct con_double { char a; double d; };

int main(void) {
    printf("%zu %zu %zu\n", offsetof(struct mal, a), offsetof(struct mal, b),
           offsetof(struct mal, c));  // => 0 4 8
    printf("%zu %zu\n", sizeof(struct mal), sizeof(struct bien));  // => 12 8
    printf("%zu %zu\n", offsetof(struct con_double, d), sizeof(struct con_double));  // => 8 16
    printf("%zu %zu\n", _Alignof(int), _Alignof(double));  // => 4 8
    return 0;
}
```

`offsetof(tipo, campo)` (de `<stddef.h>`) da la posición de un campo dentro del `struct`, y `_Alignof` (C11), la alineación de un tipo. El dibujo de `struct mal`:

```text
 byte:  0    1    2    3    4    5    6    7    8    9   10   11
      | a  | relleno (3)    |       b           | c  | relleno (3)  |
```

`b` necesita empezar en múltiplo de 4, así que tras `a` van 3 bytes de relleno. Y al final hay 3 más para que, en un array de `struct mal`, el `b` del siguiente elemento también quede alineado: el tamaño de un `struct` es múltiplo de su campo más exigente. Ordenando los campos de mayor a menor, `struct bien` ocupa 8 bytes en lugar de 12: un 33 % menos de memoria y de caché para un array de millones.

Es exactamente lo que pasa con las columnas de una tabla de PostgreSQL: cada fila alinea sus columnas, y reordenarlas puede ahorrar espacio (si lo has leído, *Bases de datos relacionales por dentro*, capítulo 2). Y es lo que imita el módulo `struct` de Python con su modo nativo: `struct.calcsize("cic")` da 9 (con el relleno tras el primer `char`, aunque sin el del final) y `struct.calcsize("<cic")`, 6, sin relleno.

## El mapa de un proceso

¿Dónde están las variables en esa fila de bytes? Un proceso tiene su memoria organizada en zonas:

- **Código** (`.text`): las instrucciones del programa, solo lectura y ejecución.
- **Datos**: variables globales, y los datos de solo lectura como los literales de texto.
- ***Heap*** (montón): lo que pides con `malloc`. Crece según lo necesitas.
- **Pila** (*stack*): variables locales y datos de las llamadas a función (capítulo 17).
- Además, las **bibliotecas compartidas** (libc) y otras zonas que el sistema mapea.

```c
#include <stdio.h>
#include <stdlib.h>

int global = 7;                  // datos globales
const char *texto = "hola";      // el literal vive en datos de solo lectura

int main(void) {
    int local = 5;               // en la pila
    int *dinamico = malloc(sizeof(int));   // en el heap
    printf("código (main):  %p\n", (void *)main);
    printf("literal:        %p\n", (void *)texto);
    printf("global:         %p\n", (void *)&global);
    printf("heap (malloc):  %p\n", (void *)dinamico);
    printf("pila (local):   %p\n", (void *)&local);
    free(dinamico);
    return 0;
}
```

`%p` imprime un puntero en hexadecimal; hay que convertirlo a `void *`, el «puntero a cualquier cosa» de C. (Convertir un puntero a función, como `main`, a `void *` no lo garantiza el estándar de C, pero POSIX sí y GCC y Clang lo aceptan.) Dos ejecuciones seguidas en mi máquina:

```text
código (main):  0x55ef4538f189
literal:        0x55ef45390004
global:         0x55ef45392030
heap (malloc):  0x55ef751d3010
pila (local):   0x7ffef11451bc

código (main):  0x559545f9d189
literal:        0x559545f9e004
global:         0x559545fa0030
heap (malloc):  0x55955cb2e010
pila (local):   0x7fff83cae9ec
```

El orden es el del dibujo clásico: código, datos y *heap* abajo (hacia `0x55…`), la pila arriba del todo (hacia `0x7ff…`), con un océano de direcciones libres entre medias. Pero las direcciones **cambian en cada ejecución**. Es **ASLR** (*address space layout randomization*): el sistema operativo coloca cada zona en una posición aleatoria al arrancar. Fíjate en que los tres últimos dígitos hexadecimales no cambian (`189`, `004`, `030`): se mueve página a página (4 KiB = `0x1000`), y dentro de cada zona las distancias se mantienen.

ASLR es una defensa: muchos ataques necesitan saber dónde está una función o un dato, y si cambia en cada ejecución, el atacante tiene que adivinarlo. Consecuencia: nunca dependas de una dirección concreta.

Linux te enseña el mapa completo de cualquier proceso en `/proc/<pid>/maps`. Este es el de `cat /proc/self/maps` (el propio `cat`), recortando columnas y líneas:

```text
55f53d8ba000-55f53d8c4000 r-xp   /usr/bin/cat         código
55f53d8c8000-55f53d8c9000 rw-p   /usr/bin/cat         datos
55f5688d9000-55f5688fa000 rw-p   [heap]
7f0a2b624000-7f0a2b7c1000 r-xp   /usr/lib/libc.so.6   código de libc
7f0a2b915000-7f0a2b947000 r-xp   /usr/lib/ld-linux-x86-64.so.2
7ffd8df3a000-7ffd8df5c000 rw-p   [stack]
```

Las letras son los **permisos** de cada zona: lectura (`r`), escritura (`w`), ejecución (`x`). El código se puede ejecutar pero no escribir; los datos, escribir pero no ejecutar. Los impone el hardware, página a página, como verás en el capítulo 14.

## `malloc`, `free` y sus errores

`malloc(n)` pide `n` bytes en el *heap* y devuelve un puntero a ellos (o `NULL` si no hay). `free(p)` los devuelve. Entre medias, la memoria es tuya; después, no. C no lleva la cuenta: es tu responsabilidad. Los errores típicos:

- **Fuga** (*leak*): pedir memoria y no liberarla nunca. El proceso crece sin parar; en un servidor que no se reinicia, acaba muriendo.
- **Uso después de liberar** (*use-after-free*): leer o escribir a través de un puntero cuya memoria ya se liberó. Esa memoria puede estar ya reutilizada por otro `malloc`.
- **Doble `free`**: liberar dos veces lo mismo. Corrompe las estructuras internas del asignador.
- **Desbordamiento de buffer** (*buffer overflow*): escribir más allá del final de lo reservado, pisando lo que haya detrás.

Todos son **comportamiento indefinido**, y lo peor es que a menudo *parecen* funcionar. Este programa lee un array después de liberarlo:

```c
// cc: -g -fsanitize=address
// solo-compilar
#include <stdio.h>
#include <stdlib.h>

static void liberar(int *p) {
    free(p);
}

int main(void) {
    int *v = malloc(4 * sizeof(int));
    for (int i = 0; i < 4; i++) v[i] = i * 10;
    liberar(v);
    printf("%d\n", v[2]);        // uso después de liberar: comportamiento indefinido
    return 0;
}
```

Compilado normalmente, en mi máquina imprimió `-1000371624` y terminó sin error. (Con el `free` en `main`, GCC 16 lo detecta al compilar: `pointer 'v' used after 'free'`; en una función aparte, como en el código real, ya no.) La directiva `// cc:` lo compila con **AddressSanitizer** (`-fsanitize=address`), una herramienta de GCC y Clang que vigila cada acceso a memoria. Así, el programa se detiene en el acto (recorto rutas y detalles):

```text
==373067==ERROR: AddressSanitizer: heap-use-after-free on address 0x7b462efe0018
READ of size 4 at 0x7b462efe0018 thread T0
    #0 0x562d617cd2c4 in main uaf.c:14

0x7b462efe0018 is located 8 bytes inside of 16-byte region [0x7b462efe0010,0x7b462efe0020)
freed by thread T0 here:
    #1 0x562d617cd1f0 in liberar uaf.c:7
    #2 0x562d617cd285 in main uaf.c:13

previously allocated by thread T0 here:
    #0 0x7f263078a5b1 in malloc (/usr/lib/libasan.so.8+0x18a5b1)
    #1 0x562d617cd205 in main uaf.c:11
==373067==ABORTING
```

Te dice qué acceso falló (leer 4 bytes, línea 14), dónde se liberó esa memoria (línea 7) y dónde se reservó (línea 11). Con un desbordamiento pasa igual: copiar `"Bartolomé"` (10 bytes en UTF-8 más el `'\0'`, capítulo 4) en un `malloc(8)` imprime el nombre tan tranquilo sin AddressSanitizer, y con él se detiene con `heap-buffer-overflow … 0 bytes after 8-byte region`.

¿Por qué son **vulnerabilidades** y no solo fallos? Porque un atacante que controla lo que se escribe fuera de límites puede pisar a propósito datos que el programa usará después: un puntero a función, una dirección de retorno (capítulo 17), la longitud de otro buffer. Un *use-after-free* deja que el atacante coloque sus datos en la memoria liberada y que el programa los trate como si fueran el objeto antiguo. Según los análisis que han publicado Microsoft y el proyecto Chromium, en torno al 70 % de sus vulnerabilidades de seguridad graves son de este tipo. Es la razón de fondo del empuje hacia lenguajes con seguridad de memoria, como Rust, y de herramientas como AddressSanitizer en los tests de cualquier proyecto en C o C++.

## Qué es un *segmentation fault*

Cuando un programa accede a una dirección que no pertenece a ninguna zona de su mapa, o lo hace sin permiso (escribir en el código, ejecutar datos), el hardware lo detecta y avisa al sistema operativo, que mata el proceso con la señal **SIGSEGV**: *segmentation fault*, «violación de segmento». El nombre viene de cuando la memoria se protegía por segmentos; hoy se protege por páginas (capítulo 14), pero el nombre se quedó.

El caso más típico es desreferenciar `NULL`:

```c
// solo-compilar
#include <stdio.h>

int main(void) {
    int *p = NULL;
    printf("antes\n");
    fflush(stdout);
    *p = 42;                     // escribir en la dirección 0
    printf("después\n");
    return 0;
}
```

`fflush(stdout)` fuerza a que «antes» salga ya (si no, podría quedarse en el buffer de salida y morir con el proceso). Al ejecutarlo:

```text
antes
bash: line 1: 373775 Segmentation fault         (core dumped) ./nulo
exit: 139
```

En un sistema en español, Bash dice «Violación de segmento (`core' generado)». El código de salida 139 es 128 + 11, y 11 es el número de SIGSEGV. La página que contiene la dirección 0 nunca está en el mapa de un proceso de Linux precisamente para que estos errores revienten en lugar de leer basura.

Si le pasa a un proceso de Python, el fallo está en una extensión en C o en `ctypes` mal usado: el código Python no puede tocar direcciones (ejercicio 3).

Ojo: que no haya *segfault* no significa que el acceso fuera correcto. Leer `v[10]` en un array de 4 casi nunca lo da, porque esa dirección suele seguir dentro de una zona válida. Solo revienta lo que cae fuera del mapa.

## Referencias de Python y Java frente a punteros

En Python, una variable es un nombre que **referencia** un objeto (si lo has leído, *Python por dentro*, capítulo 3). Por dentro, en CPython, esa referencia es exactamente un puntero de C a la estructura del objeto, y `id(obj)` devuelve su dirección. Es un **detalle de implementación**: el lenguaje solo garantiza que `id` es único mientras el objeto vive; PyPy, por ejemplo, devuelve otra cosa.

Con `ctypes` puedes leer la memoria en esa dirección. Todo objeto de CPython empieza con una cabecera: el contador de referencias (8 bytes) y un puntero a su tipo (8 bytes más). En la compilación normal de CPython (no en la *free-threaded*, que tiene otra cabecera), puedes comprobarlo:

```python
import ctypes
import sys

lista = [1, 2]
tipo = ctypes.c_void_p.from_address(id(lista) + 8).value     # 8 bytes tras el contador
print(tipo == id(list))  # => True

b = b"hola"
cabecera = sys.getsizeof(b"") - 1          # lo que ocupa un bytes vacío, sin su '\0'
print(ctypes.string_at(id(b) + cabecera, 4))  # => b'hola'
```

En la dirección `id(lista) + 8` está la dirección del objeto `list` (el tipo); y los bytes de un objeto `bytes` están dentro de él, tras una cabecera de 32 bytes. `ctypes` también crea arrays de C y hace aritmética de punteros:

```python
numeros = (ctypes.c_int32 * 4)(10, 20, 30, 40)      # int numeros[4] de C
base = ctypes.addressof(numeros)
print(ctypes.c_int32.from_address(base + 8).value)  # => 30
p = ctypes.cast(numeros, ctypes.POINTER(ctypes.c_int32))
print(p[3], ctypes.sizeof(numeros))  # => 40 16
```

Úsalo con mucho cuidado: `from_address` con una dirección equivocada, o con un objeto ya liberado, produce exactamente los errores de este capítulo, y el *segfault* será en tu proceso de Python.

¿Qué diferencia hay, entonces, entre una referencia y un puntero? Lo que **no puedes hacer** con ella:

- No hay aritmética: no puedes hacer `referencia + 1` para llegar al objeto de al lado.
- No puedes fabricar una a partir de un número (salvo con `ctypes`, que es salir del lenguaje).
- No puede quedar colgando: un objeto no se libera mientras haya referencias a él (el contador de CPython, el recolector de la JVM o de V8). No hay *use-after-free* ni doble `free`.
- Los accesos se comprueban: `lista[10]` lanza `IndexError` en lugar de leer basura.

Java funciona igual: en la JVM HotSpot una referencia es una dirección (a veces comprimida en 32 bits), con las mismas restricciones. Y el recolector puede **mover** objetos y actualizar todas las referencias, algo imposible con punteros de C, que son números que cualquiera puede haber copiado. Esa seguridad cuesta algo de rendimiento; a cambio, elimina toda una clase de vulnerabilidades.

## Resumen

- La memoria es un array de bytes numerados; una **dirección** es un número. Un tipo dice cómo interpretar los bytes.
- Un **puntero** guarda una dirección. `&x` da la dirección de `x`; `*p`, lo que hay en la dirección de `p`. En x86-64, un puntero mide 8 bytes.
- `p + 1` avanza un **elemento**, no un byte. `v[i]` es `*(v + i)`. Un array pasado a una función se convierte en puntero y pierde su longitud; C no comprueba límites.
- La ABI fija la **alineación** de cada tipo; los `struct` llevan **relleno**, y el orden de los campos cambia su tamaño (12 frente a 8 bytes en el ejemplo).
- Un proceso tiene código, datos, *heap* y pila, cada zona con sus permisos. **ASLR** las coloca en direcciones aleatorias en cada ejecución.
- Fugas, *use-after-free*, doble `free` y desbordamientos son comportamiento indefinido y la causa de la mayoría de las vulnerabilidades graves. **AddressSanitizer** (`-fsanitize=address`) los detecta en el acto.
- Un ***segmentation fault*** es un acceso a una dirección fuera del mapa del proceso o sin permiso; el SO mata el proceso con SIGSEGV (código de salida 139).
- Las referencias de Python y Java son punteros por dentro (`id()` es la dirección en CPython), sin aritmética, sin poder quedar colgando y con accesos comprobados.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Si <code>double *d</code> vale <code>0x1000</code>, ¿cuánto valen <code>d + 1</code> y <code>d + 3</code>? ¿Y <code>(char *)d + 3</code>? ¿Por qué <code>p[i]</code> y <code>i[p]</code> son lo mismo en C?</summary>

Un `double` mide 8 bytes, así que `d + 1` vale `0x1008` y `d + 3`, `0x1018` (24 bytes después). `(char *)d + 3` vale `0x1003`: al convertirlo a puntero a `char` (1 byte), la aritmética avanza bytes.

`p[i]` se define como `*(p + i)`, y la suma es conmutativa: `*(p + i)` es `*(i + p)`, que es `i[p]`. Compila y funciona, y es una curiosidad que demuestra que `[]` es pura aritmética de direcciones:

```c
#include <stdio.h>

int main(void) {
    double v[4] = {0.5, 1.5, 2.5, 3.5};
    double *d = v;
    printf("%td %td\n", (char *)(d + 1) - (char *)d, (char *)(d + 3) - (char *)d);  // => 8 24
    printf("%.1f %.1f\n", d[2], 2[d]);  // => 2.5 2.5
    return 0;
}
```

No lo escribas así en código real.
</details>

<details class="ej" markdown="1">
<summary>2. Reordena los campos de <code>struct pedido { char estado; double importe; int cantidad; char urgente; long id; }</code> para que ocupe lo mínimo. Calcula a mano el tamaño antes y después, y compruébalo.</summary>

A mano, en el orden original: `estado` en 0; `importe` necesita múltiplo de 8, va en 8 (7 de relleno); `cantidad` en 16; `urgente` en 20; `id` necesita múltiplo de 8, va en 24 (3 de relleno); termina en 32. Total: **32 bytes**, 10 de ellos de relleno.

Ordenado de mayor a menor alineación (`importe`, `id`, `cantidad`, `estado`, `urgente`): 0, 8, 16, 20, 21; termina en 22 y se redondea a múltiplo de 8: **24 bytes**.

```c
#include <stdio.h>

struct pedido   { char estado; double importe; int cantidad; char urgente; long id; };
struct pedido2  { double importe; long id; int cantidad; char estado; char urgente; };

int main(void) {
    printf("%zu %zu\n", sizeof(struct pedido), sizeof(struct pedido2));  // => 32 24
    return 0;
}
```

Un 25 % menos. En un array de 10 millones de pedidos son 80 MB, y un 25 % más de pedidos por línea de caché (capítulo 12).
</details>

<details class="ej" markdown="1">
<summary>3. Un servicio en Python que usa una librería de procesado de imágenes muere de vez en cuando con «Segmentation fault» y ningún <i>traceback</i>. ¿Qué te dice eso y cómo lo investigas?</summary>

Que el fallo está en código nativo: Python puro no puede acceder a direcciones inválidas (lanzaría una excepción). El proceso ha recibido SIGSEGV dentro de una extensión en C, en `ctypes` o en el propio intérprete. Pasos:

1. **Activa `faulthandler`** (`python -X faulthandler` o `PYTHONFAULTHANDLER=1`). Al recibir SIGSEGV imprime el *traceback* de Python de cada hilo: sabrás qué llamada a la librería lo provocó y con qué datos.
2. **Reprodúcelo** con esa entrada concreta (una imagen corrupta o enorme suele ser la causa: desbordamientos de buffer al decodificar formatos son un clásico).
3. **Actualiza la librería**: si es un fallo con una imagen maliciosa, probablemente sea una vulnerabilidad conocida y corregida.
4. Si eres tú quien mantiene la extensión, compílala con `-fsanitize=address` y ejecuta los tests: AddressSanitizer te dará la línea exacta.

Y procesa las imágenes de usuarios en un proceso aparte, para que un *segfault* no tumbe el servidor.
</details>
