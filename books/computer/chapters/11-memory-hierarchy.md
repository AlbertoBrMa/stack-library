# La jerarquía de memoria

En la T16 leer la memoria era gratis: `mem[PC]` es una lista de Python. En una máquina real no lo es. Un núcleo moderno ejecuta varias instrucciones por ciclo a 5 GHz, pero traer un dato de la RAM le cuesta cientos de ciclos. Si cada `LOAD` esperase a la RAM, tu procesador iría al ritmo de uno de los años noventa.

La solución es una **jerarquía**: varias memorias apiladas, cada una más pequeña y más rápida que la de debajo, que guardan copias de lo usado hace poco. En este capítulo vas a medir esos escalones con un programa en C, a entender por qué el truco funciona (la **localidad**) y a ver sus consecuencias: por qué una lista enlazada es lenta, por qué recorrer los mismos datos en otro orden puede costar cincuenta veces más y qué tiene que ver todo esto con una lista de Python.

## El problema: la CPU espera a la memoria

Durante décadas, los procesadores mejoraron mucho más deprisa que la memoria DRAM. La DRAM ganaba **capacidad** y **ancho de banda** (bytes por segundo), pero muy poca **latencia** (lo que tarda en llegar *un* dato desde que lo pides). En 1995, William Wulf y Sally McKee le pusieron nombre en un artículo corto, *Hitting the Memory Wall*: si la distancia sigue creciendo, el rendimiento acabará dependiendo solo de la memoria. Es el **muro de la memoria**.

Hay razones físicas: un bit de DRAM es un condensador diminuto (capítulo 7) y leerlo exige activar una fila entera de la matriz y reescribirla; además, la RAM está a centímetros del núcleo, tras un controlador y un bus. La SRAM (seis transistores por bit) es mucho más rápida, pero ocupa mucho más silicio y gasta más: no puedes tener 32 GiB de SRAM pegados al núcleo.

¿Cómo consigues que la memoria **parezca** a la vez grande como la DRAM y rápida como la SRAM? Con varias capas.

## La pirámide: de los registros a la red

Cada nivel guarda una parte de lo que guarda el de abajo:

```text
            registros         cientos de bytes
           ┌─────────┐
           │   L1    │        32 KiB por núcleo (datos)
          ┌┴─────────┴┐
          │    L2     │       1 MiB por núcleo
        ┌─┴───────────┴─┐
        │      L3       │     96 MiB compartida
      ┌─┴───────────────┴─┐
      │   RAM (DRAM)      │   30 GiB
    ┌─┴───────────────────┴─┐
    │  SSD / disco duro     │ terabytes
  ┌─┴───────────────────────┴─┐
  │  red (otra máquina)       │ sin límite práctico
  └───────────────────────────┘
```

Los tamaños son los de mi máquina, un AMD Ryzen 7 7800X3D (Zen 4); los tuyos salen con `lscpu --caches`. Algunos detalles:

- **L1**: dos cachés por núcleo, una de instrucciones (L1i) y otra de datos (L1d), de 32 KiB cada una.
- **L2**: unificada (instrucciones y datos) y privada de cada núcleo.
- **L3**: compartida por los ocho núcleos. Son 96 MiB porque este modelo lleva SRAM apilada encima del chip (la *3D V-Cache* de AMD); sin ella serían 32 MiB.
- **RAM, SSD y red** ya no son cachés del hardware: los gestionan el sistema operativo o tu programa (el SSD, en el capítulo 21).

Todas las cachés mueven los datos en bloques de **64 bytes**, las **líneas de caché**. Cuando lees un entero de 4 bytes, llega la línea entera que lo contiene. Esto es la clave de casi todo lo que viene; el capítulo 12 lo explica por dentro.

## Medir los escalones: perseguir punteros

La CPU es muy buena escondiendo la latencia: lee por adelantado y solapa muchas lecturas. Para verla «desnuda», cada lectura tiene que depender de la anterior y el orden tiene que ser imposible de adivinar.

La técnica se llama ***pointer chasing*** (perseguir punteros). Reservas un bloque de memoria, lo divides en trozos de 64 bytes y en cada trozo guardas **la dirección del siguiente que hay que visitar**, en un orden aleatorio que forma un único ciclo. Luego sigues la cadena millones de veces: no puedes leer el trozo siguiente hasta haber leído el actual, porque no sabes dónde está. El tiempo por salto es la latencia del nivel donde cabe el bloque. Repitiendo con bloques de 4 KiB, 8 KiB… hasta 256 MiB, aparecen los escalones.

```c
// cc: -O2
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <time.h>

struct linea {                 // una línea de caché entera: 64 bytes
    struct linea *sig;         // dónde está la siguiente
    char relleno[56];
};

static uint64_t semilla = 42;
static uint64_t aleatorio(void) {      // xorshift64: rápido y repetible
    semilla ^= semilla << 13;
    semilla ^= semilla >> 7;
    semilla ^= semilla << 17;
    return semilla;
}

static double segundos(void) {
    struct timespec t;
    timespec_get(&t, TIME_UTC);
    return t.tv_sec + t.tv_nsec / 1e9;
}

int main(void) {
    const size_t pasos = 1u << 21;     // 2 millones de saltos por tamaño
    for (size_t kib = 4; kib <= 256 * 1024; kib *= 2) {
        size_t n = kib * 1024 / sizeof(struct linea);
        struct linea *v = malloc(n * sizeof(struct linea));
        size_t *orden = malloc(n * sizeof(size_t));
        for (size_t i = 0; i < n; i++) orden[i] = i;
        for (size_t i = n - 1; i > 0; i--) {   // barajar (Fisher-Yates)
            size_t j = aleatorio() % (i + 1);
            size_t t = orden[i]; orden[i] = orden[j]; orden[j] = t;
        }
        for (size_t i = 0; i < n; i++)          // un solo ciclo con todas
            v[orden[i]].sig = &v[orden[(i + 1) % n]];
        struct linea *p = &v[orden[0]];
        for (size_t i = 0; i < n; i++) p = p->sig;   // calentar
        double t0 = segundos();
        for (size_t i = 0; i < pasos; i++) p = p->sig;
        double ns = (segundos() - t0) * 1e9 / pasos;
        printf("%8zu KiB  %6.1f ns%s\n", kib, ns, p ? "" : "!");
        free(orden);
        free(v);
    }
    return 0;
}
```

Lo básico de C está en el capítulo 2. Lo nuevo:

- **`struct linea { … };`** define un tipo compuesto, como una *dataclass* sin métodos. El array de 56 `char` (bytes) de relleno hace que cada `struct` mida exactamente 64 bytes.
- **`struct linea *sig`**: el asterisco declara un **puntero**, una variable que guarda una dirección de memoria. El capítulo 13 los explica desde cero. `&v[k]` es «la dirección del elemento `k`» y `p->sig` es «el campo `sig` de la `struct` a la que apunta `p`»: `p = p->sig` es «salta al siguiente».
- **`malloc(bytes)`** pide memoria (sin inicializar) y **`free`** la devuelve: en C nadie libera por ti.
- **`for (inicio; condición; avance)`** es el bucle de C: `for (size_t i = 0; i < n; i++)` equivale a `for i in range(n)`.
- **`static`** hace privada del fichero una función o variable global; `aleatorio` mezcla bits (capítulo 5) para dar números pseudoaleatorios.
- **`timespec_get`** (C11) da la hora en segundos y nanosegundos.
- **`// cc: -O2`** es una directiva del comprobador del libro: compila con optimización, para medir la memoria y no el código sin optimizar. El `printf` usa `p` (con un `"!"` que nunca sale) para que el compilador no elimine el bucle por inútil (capítulo 9).

En mi máquina (Ryzen 7 7800X3D, GCC 16, Linux):

```text
       4 KiB     1.0 ns
       8 KiB     0.9 ns
      16 KiB     0.9 ns
      32 KiB     1.0 ns
      64 KiB     3.3 ns
     128 KiB     3.2 ns
     256 KiB     3.2 ns
     512 KiB     4.0 ns
    1024 KiB     7.4 ns
    2048 KiB    10.0 ns
    4096 KiB    11.2 ns
    8192 KiB    11.8 ns
   16384 KiB    12.3 ns
   32768 KiB    12.5 ns
   65536 KiB    24.2 ns
  131072 KiB    67.0 ns
  262144 KiB    72.9 ns
```

| Bloque | Dónde cabe | Latencia medida | A ~5 GHz, en ciclos |
|---|---|---|---|
| hasta 32 KiB | L1d | ~1 ns | ~5 |
| 64–256 KiB | L2 | ~3,2 ns | ~16 |
| 2–32 MiB | L3 | ~10–12,5 ns | ~50–60 |
| 128–256 MiB | RAM | ~67–73 ns | ~350 |

Cada escalón está donde predice el tamaño de la caché. Las transiciones no son bruscas (512 KiB y 1 MiB quedan a medias) porque la caché también guarda otras cosas (la pila, el array `orden`, el código). El bloque de 64 MiB es curioso: debería caber en los 96 MiB de L3, pero cuesta el doble que 32 MiB y varía entre ejecuciones de 20 a 45 ns. Además de compartir la L3 con todo lo demás, con tantos saltos aleatorios entra en juego la traducción de direcciones virtuales, que tiene su propia caché, la TLB (capítulo 14).

Las cifras exactas cambian con el procesador, la frecuencia y la memoria. La **forma** no: escalones, y un factor de casi cien entre el primero y el último.

## Las latencias que todo programador debería conocer

Hay una tabla famosa con este nombre. Su origen es un artículo de Peter Norvig (*Teach Yourself Programming in Ten Years*, 2001); la popularizó Jeff Dean en sus charlas de Google hacia 2009–2010, y la versión más copiada es una recopilación de Jonas Bonér de 2012. Algunas filas, tal cual:

| Operación | Tiempo (tabla de ~2010) |
|---|---|
| Referencia a la caché L1 | 0,5 ns |
| Referencia a la caché L2 | 7 ns |
| Referencia a la memoria principal | 100 ns |
| Leer 4 KB al azar de un SSD | 150 µs |
| Leer 1 MB secuencial de memoria | 250 µs |
| Ida y vuelta dentro de un centro de datos | 500 µs |
| Búsqueda (*seek*) en disco duro | 10 ms |
| Paquete de California a Países Bajos y vuelta | 150 ms |

La L1 y la RAM apenas han cambiado (1 ns y ~70 ns medidos frente a 0,5 y 100: la latencia de la DRAM casi no mejora). Lo que más ha cambiado es el almacenamiento: un SSD NVMe actual lee 4 KiB al azar en decenas de microsegundos (capítulo 21). El paquete transatlántico sigue igual: la luz no se ha vuelto más rápida.

Si una lectura de L1 durase **un segundo**, una de RAM duraría más de un minuto; una lectura aleatoria de SSD, horas; una búsqueda en disco duro, meses. Por eso un bucle que lanza una consulta a la base de datos en cada vuelta (el problema N+1 de los ORM) es catastrófico aunque cada consulta «solo» tarde un milisegundo.

## Por qué funciona: localidad

Una caché de 32 KiB delante de 30 GiB de RAM parece ridícula. Funciona porque los programas reales no acceden a la memoria al azar. Tienen **localidad**:

- **Temporal**: lo que has usado hace poco, probablemente lo vuelvas a usar pronto. Las variables de un bucle, la cima de la pila, el código del propio bucle.
- **Espacial**: si has usado una dirección, probablemente uses pronto las de al lado. Recorrer un array, leer los campos de una estructura, ejecutar instrucciones consecutivas.

La jerarquía aprovecha las dos: guarda lo reciente arriba y trae líneas enteras de 64 bytes (si lees `a[0]` de un array de enteros de 4 bytes, de paso llegan `a[1]` a `a[15]`). Además, el hardware **adelanta lecturas** (*prefetching*): si detecta que recorres la memoria en orden, pide las líneas siguientes antes de que las necesites (capítulo 12).

El programa de antes **rompía** la localidad a propósito: cada salto va a una línea al azar y usa 8 de sus 64 bytes. El código normal está mucho más cerca del mejor caso, y casi siempre los datos salen de la L1 o la L2. Cuando no, el programa va lento sin que el código «parezca» lento.

## Latencia frente a ancho de banda

Son dos medidas distintas:

- **Latencia**: cuánto tarda en llegar *un* dato. Nanosegundos.
- **Ancho de banda**: cuántos bytes por segundo entrega el sistema cuando le pides muchos. GB/s.

En una autopista, la latencia es lo que tarda un coche de Madrid a Valencia; el ancho de banda, cuántos coches llegan por hora.

La DRAM tiene una latencia alta, pero si le pides muchas líneas a la vez (porque las direcciones se conocen de antemano), el controlador las solapa. Este programa suma en orden un array de 512 MiB, mucho mayor que la L3:

```c
// cc: -O2
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

static double segundos(void) {
    struct timespec t;
    timespec_get(&t, TIME_UTC);
    return t.tv_sec + t.tv_nsec / 1e9;
}

int main(void) {
    const size_t n = 64u * 1024 * 1024;          // 64 Mi long: 512 MiB
    long *a = malloc(n * sizeof(long));
    for (size_t i = 0; i < n; i++) a[i] = 1;
    for (int rep = 0; rep < 3; rep++) {          // la primera vuelta calienta
        double t0 = segundos();
        long suma = 0;
        for (size_t i = 0; i < n; i++) suma += a[i];
        double t = segundos() - t0;
        printf("%ld enteros en %.1f ms: %.1f GB/s\n", suma, t * 1000,
               n * sizeof(long) / t / 1e9);
    }
    free(a);
    return 0;
}
```

`long *a = malloc(…)` reserva el bloque y `a[i]` lo usa como un array de enteros de 8 bytes. En mi máquina:

```text
67108864 enteros en 12.4 ms: 43.4 GB/s
67108864 enteros en 10.1 ms: 53.2 GB/s
67108864 enteros en 10.5 ms: 51.3 GB/s
```

Unos 50 GB/s. Ahora la cuenta con la latencia aleatoria de antes: una línea de 64 bytes cada ~73 ns son menos de **0,9 GB/s**. La misma memoria, sesenta veces más rápida, solo por el orden: en secuencia, el *prefetcher* adivina las direcciones y hay decenas de lecturas en vuelo; al azar y con dependencias, hay una sola y se espera entera.

!!! nota "Garantía frente a detalle"
    Para el estándar de C, leer `a[i]` cuesta lo mismo esté donde esté. Las cifras son de la microarquitectura (Zen 4) y de la memoria instalada; en un Apple M4 o un ARM de servidor serán otras, pero los escalones y la ventaja del acceso secuencial existen en todos los procesadores modernos.

## Listas enlazadas frente a arrays

Una **lista enlazada** guarda cada elemento en un nodo con un puntero al siguiente; un **array**, los elementos uno detrás de otro. Los libros de algoritmos los comparan por complejidad (insertar en medio: O(1) frente a O(n)) y a menudo omiten lo que acabas de ver: recorrer una lista enlazada es *pointer chasing*. Si los nodos están dispersos, cada salto puede ser un viaje a la RAM.

El programa de *pointer chasing* es justo eso: una lista enlazada con los nodos dispersos al azar, y en RAM costaba ~73 ns por nodo. Haz la prueba contraria: comenta el bucle que baraja (el compilador avisará de que `aleatorio` ya no se usa). Ahora cada nodo apunta al que tiene al lado en memoria, y en mi máquina el bloque de 256 MiB baja de 72,9 ns a **1,2 ns por salto**, sesenta veces menos. Los mismos nodos, el mismo código: el *prefetcher* reconoce el recorrido en orden y trae las líneas antes de que las pidas. Y un array ni siquiera tiene que seguir punteros: la dirección de `a[i+1]` se calcula sin leer nada, y puedes leer varios elementos a la vez.

En la vida real, los nodos acaban dispersos: se reservan en momentos distintos y el asignador los pone donde hay hueco. Por eso muchos expertos en rendimiento recomiendan arrays (`Vec` en Rust, `ArrayList` en Java) salvo que una medida diga otra cosa. Los árboles tienen el mismo problema, y por eso las bases de datos usan **B-trees**, con nodos anchos de una página que hacen pocos saltos (si lo has leído, *Bases de datos relacionales por dentro*, capítulo 2, cuenta las páginas).

## Python: una lista es un array de punteros

Una `list` de CPython es un array contiguo… de **punteros** a objetos. Cada entero es un objeto aparte en el *heap*, con su cabecera (contador de referencias y tipo) y su valor; si lo has leído, *Python por dentro* lo cuenta en los capítulos 2 y 8. El módulo `array` guarda los números en bruto, seguidos, como un array de C:

```python
import sys
from array import array

N = 1_000_000
lista = list(range(1000, 1000 + N))
contiguo = array("q", lista)          # "q": entero con signo de 8 bytes

print(sys.getsizeof(lista) - sys.getsizeof([]))  # => 8000000
print(sys.getsizeof(1000))  # => 28
print(contiguo.itemsize, contiguo.buffer_info()[1] == N)  # => 8 True
```

La lista ocupa 8 bytes por elemento (el puntero) **más** 28 por cada objeto entero (detalle de CPython en 64 bits). El `array`, 8 bytes por elemento y nada más.

¿Se nota en la velocidad? Mide tres casos: una lista cuyos objetos se crearon en orden (y están casi seguidos en memoria), la **misma** lista barajada (los punteros apuntan ahora a sitios dispersos) y el `array`:

```python
import random
import time

def mide(funcion, datos, repeticiones=5):
    mejor = float("inf")
    for _ in range(repeticiones):
        t0 = time.perf_counter()
        funcion(datos)
        mejor = min(mejor, time.perf_counter() - t0)
    return mejor * 1000

enteros = [i * 1000 for i in range(2_000_000)]
barajados = enteros[:]
random.seed(1)
random.shuffle(barajados)
contiguos = array("q", enteros)

print(sum(enteros) == sum(barajados) == sum(contiguos))  # => True
print(f"lista en orden: {mide(sum, enteros):6.1f} ms")
print(f"lista barajada: {mide(sum, barajados):6.1f} ms")
print(f"array('q'):     {mide(sum, contiguos):6.1f} ms")
```

En mi máquina, con CPython 3.14:

```text
lista en orden:    6.1 ms
lista barajada:   29.2 ms
array('q'):       19.1 ms
```

Dos lecciones, y la segunda sorprende:

1. **Barajar la lista la hace casi cinco veces más lenta** sin cambiar ni un número. En orden, los objetos están seguidos y el *prefetcher* los trae a tiempo; barajada, cada elemento es un salto a otra línea. La localidad depende de dónde están los objetos, no de la lista.
2. **El `array` no gana a la lista ordenada**: `sum` tiene que crear un objeto `int` por cada número en bruto, y eso cuesta más de lo que se ahorra en caché. `array` sirve para guardar datos compactos, no para calcular.

NumPy, que no usamos en el libro, combina las dos cosas: datos contiguos y operaciones que son bucles en C sobre los bytes, **sin crear un objeto por elemento**:

```py
import numpy as np
a = np.arange(2_000_000, dtype=np.int64)
a.sum()     # un bucle de C sobre 16 MB contiguos: acceso secuencial perfecto
```

Por eso es mucho más rápido que `sum` sobre una lista, y por eso Pandas o Polars guardan las tablas **por columnas**: sumar una columna es recorrer un array (el capítulo 12 vuelve sobre esto).

## Resumen

- La CPU es mucho más rápida que la DRAM, y la latencia de la DRAM apenas mejora: es el **muro de la memoria**.
- La solución es una **jerarquía**: registros, L1, L2, L3, RAM, almacenamiento, red. En mi Ryzen 7 7800X3D, medido con *pointer chasing*: L1d ~1 ns, L2 ~3,2 ns, L3 ~12 ns, RAM ~70 ns.
- Las cachés mueven **líneas de 64 bytes**.
- Funciona por la **localidad temporal** y **espacial**, más el *prefetching* del hardware.
- **Latencia** no es **ancho de banda**: en orden, mi máquina lee ~50 GB/s de la RAM; saltando al azar, menos de 1 GB/s.
- Una **lista enlazada** con los nodos dispersos fue sesenta veces más lenta que con los nodos en orden.
- Una `list` de Python es un array de punteros; su velocidad depende de dónde estén los objetos. `array` ahorra memoria pero no acelera los cálculos en Python puro; NumPy sí.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. En la medida de <em>pointer chasing</em>, ¿qué latencia esperarías para un bloque de 48 KiB? ¿Y para 24 MiB?</summary>

48 KiB no cabe en la L1d (32 KiB) pero sí en la L2. La intuición dice: dos tercios del bloque caben en la L1, así que dos de cada tres saltos acertarán y la media rondará 1,7 ns. Pero el programa recorre **siempre el mismo ciclo** en el mismo orden. Con una política que expulsa lo que lleva más tiempo sin usarse (LRU, capítulo 12), un recorrido cíclico sobre más líneas de las que caben falla **siempre**: cuando vuelves a una línea, es justo la más antigua, y ya la han echado. Espera la latencia de la L2 casi entera. Medido en mi máquina: 3,2 ns con 48 KiB y 3,3 ns con 40 KiB, igual que con 64 KiB.

24 MiB está en la meseta de la L3: unos 12 ns (medido: 12,2 ns).

La lección: los aciertos no dependen solo de cuánto cabe, sino del **patrón de acceso** y de la política de reemplazo.
</details>

<details class="ej" markdown="1">
<summary>2. ¿Cuántas líneas de caché distintas trae un recorrido de un array de 1 000 000 de enteros de 4 bytes (alineado a 64) si lee todos los elementos, uno de cada 16 o uno de cada 32?</summary>

Cada línea de 64 bytes contiene 16 enteros. La línea del elemento `i` es `(i * 4) // 64`; basta contar las distintas:

```python
def lineas(n, paso, tam=4, linea=64):
    return len({(i * tam) // linea for i in range(0, n, paso)})

print(lineas(1_000_000, 1))  # => 62500
print(lineas(1_000_000, 16))  # => 62500
print(lineas(1_000_000, 32))  # => 31250
```

Leer todo y leer uno de cada 16 trae **las mismas** líneas: dieciséis veces menos sumas, pero la misma memoria movida. Solo con un paso mayor que la línea se ahorran lecturas de memoria. Si un bucle está limitado por la memoria, lo que cuesta es cada **línea** distinta que tocas, no cada elemento. El capítulo 12 lo mide.
</details>

<details class="ej" markdown="1">
<summary>3. Un endpoint de FastAPI carga 2 millones de filas como una lista de diccionarios y hace <code>sum(f["importe"] for f in filas)</code>. Tarda mucho y el proceso ocupa varios GB. ¿Qué pasa en la memoria y qué propones?</summary>

Cada fila es un `dict` en el *heap*, con su tabla hash, y cada valor es otro objeto. Para sumar `importe`, Python salta de la lista al diccionario, de este a su tabla y de ahí al objeto `float`: varios saltos por fila a sitios distintos, para leer 8 bytes útiles. Es *pointer chasing* con cientos de bytes de cabeceras por fila.

Alternativas, de menos a más cambio:

1. **Que calcule la base de datos**: `SELECT sum(importe) …`. Recorre sus páginas en orden y devuelve un número.
2. Si hace falta en Python, **guardar por columnas**: un array de NumPy o una columna de Polars/Pandas. Los importes quedan contiguos y la suma es un bucle de C secuencial.
3. Si solo necesitas la suma, **no materialices las filas**: recórrelas desde el cursor y acumula.

La idea general: mover menos datos o colocarlos mejor.
</details>
