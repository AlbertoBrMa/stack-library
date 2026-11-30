# La caché por dentro

En el capítulo 11 mediste los escalones de la jerarquía y viste que el orden de acceso puede cambiar el tiempo en un factor de sesenta. Faltaba la pregunta de fondo: ¿qué hace exactamente la caché? Cuando la CPU pide la dirección `0x7ffd12345678`, ¿cómo sabe la L1, en un par de ciclos, si tiene ese dato y dónde?

En este capítulo abrimos la caché: cómo se trocea una dirección, qué significa «asociativa de 8 vías», a quién se expulsa, qué pasa al escribir y por qué falla un acceso. Vas a simular una caché en Python y a medir en C un efecto que sorprende: recorrer una matriz por columnas puede ser ocho veces más lento si su anchura es una potencia de dos.

## La línea de caché: la unidad de todo

Una caché no guarda bytes sueltos, sino **líneas**: bloques de 64 bytes alineados (que empiezan en una dirección múltiplo de 64). Cuando lees un byte que no está, la caché trae de la memoria la línea entera que lo contiene. Hay dos razones:

- **Localidad espacial** (capítulo 11): si lees un byte, probablemente leas los de al lado.
- **Coste fijo**: cada lectura de DRAM tiene una latencia alta, pero una vez abierta la fila, los bytes siguientes salen casi gratis. Traer 64 bytes cuesta poco más que traer 8.

Cada línea guardada va acompañada de metadatos: de qué dirección es copia (la **etiqueta** o *tag*), si es válida y si se ha modificado.

64 bytes es el tamaño de línea de los x86-64 actuales y de la mayoría de los ARM, pero no lo garantiza ninguna norma: los Apple M1 a M4 usan líneas de 128 bytes en algunos niveles.

## Dónde se guarda cada línea: tag, índice y desplazamiento

El diseño más sencillo es la **correspondencia directa** (*direct-mapped*): cada línea de memoria solo puede ir a **un** sitio de la caché. Una caché de 32 KiB con líneas de 64 bytes tiene 512 huecos; la línea número `n` de la memoria va al hueco `n % 512`. Para saber si el dato está, basta mirar un hueco y comparar su etiqueta.

Como todo son potencias de dos, el cálculo no necesita divisiones: se cortan bits de la dirección (capítulo 5).

```text
  dirección:  |          tag           |  índice  | desplaz. |
              |   lo que sobra         | elige el | byte en  |
              |   (se guarda y compara)| hueco    | la línea |
                                         log2(huecos)   6 bits
```

- **Desplazamiento**: los 6 bits bajos (2⁶ = 64) dicen qué byte de la línea quieres.
- **Índice**: los bits siguientes eligen el hueco (o el conjunto, ahora lo verás).
- **Tag**: el resto. Muchas líneas de memoria comparten índice; el tag dice cuál de ellas está guardada ahí.

En hardware, mirar un hueco es un decodificador que activa una fila de SRAM (capítulo 7) y un comparador de tags, todo en paralelo.

## Conjuntos y vías: la caché asociativa

La correspondencia directa tiene un problema: si tu programa alterna entre dos direcciones con el mismo índice (por ejemplo, separadas exactamente 32 KiB), cada una expulsa a la otra, aunque el resto de la caché esté vacía. Son los **fallos de conflicto**.

La solución es dejar que cada línea pueda ir a **varios** sitios. En una caché **asociativa por conjuntos de *k* vías**, los huecos se agrupan en conjuntos de *k*; el índice elige el conjunto, y la línea puede ocupar cualquiera de sus *k* vías. Al buscar, se comparan los *k* tags del conjunto a la vez (*k* comparadores en paralelo). Los dos extremos:

- **1 vía** es la correspondencia directa.
- **Totalmente asociativa**: un único conjunto, cualquier línea en cualquier sitio. No hay conflictos, pero hay que comparar con todos los tags a la vez, lo que solo es viable en estructuras pequeñas, como algunas TLB (capítulo 14).

Linux expone la geometría real de tus cachés en `/sys/devices/system/cpu/cpu0/cache/index*/` (ficheros `size`, `ways_of_associativity`, `number_of_sets`). En mi Ryzen 7 7800X3D:

```text
L1 Data 32K: 8 vías, 64 conjuntos
L1 Instruction 32K: 8 vías, 64 conjuntos
L2 Unified 1024K: 8 vías, 2048 conjuntos
L3 Unified 98304K: 16 vías, 98304 conjuntos
```

Las cuentas cuadran: 64 conjuntos × 8 vías × 64 bytes = 32 KiB. Dos detalles que merecen comentario:

- En la L1, cada vía mide 64 × 64 = **4096 bytes, el tamaño de una página** (capítulo 14). No es casualidad: así, el índice y el desplazamiento (12 bits) caen dentro de la parte de la dirección que no cambia al traducir de virtual a física, y la L1 puede empezar a buscar el conjunto mientras la TLB traduce el resto. Es una razón por la que las L1 crecen añadiendo vías y no conjuntos.
- La L3 tiene 98 304 conjuntos, que **no es potencia de dos**. La L3 se reparte en trozos (*slices*) y la dirección elige trozo con una función de mezcla de bits; según la información pública de AMD, sin detallar la función. Lo que te cuento de índices como «bits de la dirección» vale tal cual para la L1 y la L2.

Puedes trocear una dirección con la geometría de la L1 en Python. Esta clase es también el simulador que usarás después:

```python
from collections import OrderedDict

class Cache:
    def __init__(self, tam, vias, linea=64):
        self.linea, self.vias = linea, vias
        self.n_conjuntos = tam // (linea * vias)
        self.conjuntos = [OrderedDict() for _ in range(self.n_conjuntos)]
        self.aciertos = self.fallos = 0

    def partes(self, direccion):
        numero_linea, desplazamiento = divmod(direccion, self.linea)
        tag, indice = divmod(numero_linea, self.n_conjuntos)
        return tag, indice, desplazamiento

    def acceder(self, direccion):
        tag, indice, _ = self.partes(direccion)
        conjunto = self.conjuntos[indice]      # sus tags, del más antiguo al más reciente
        if tag in conjunto:
            self.aciertos += 1
            conjunto.move_to_end(tag)          # ahora es el más reciente
        else:
            self.fallos += 1
            if len(conjunto) == self.vias:
                conjunto.popitem(last=False)   # expulsa el que lleva más sin usarse
            conjunto[tag] = True

l1 = Cache(32 * 1024, vias=8)
print(l1.n_conjuntos)  # => 64
print([hex(x) for x in l1.partes(0x7ffd_1234_5678)])  # => ['0x7ffd12345', '0x19', '0x38']
```

Cada conjunto es un `OrderedDict`, un diccionario que recuerda el orden: sus claves son los tags, de la línea usada hace más tiempo a la más reciente. `divmod` hace la división y el resto a la vez: con potencias de dos, equivale a cortar bits. El byte `0x7ffd12345678` está en el desplazamiento 0x38 (56) de su línea, que va al conjunto 0x19 (25), con tag `0x7ffd12345`.

## Reemplazo: a quién se echa

Cuando llega una línea y su conjunto está lleno, hay que expulsar a una. La política ideal sería echar la que más tarde se vaya a usar, pero eso exige conocer el futuro. La aproximación clásica es **LRU** (*least recently used*): expulsar la que lleva más tiempo sin usarse, apostando por la localidad temporal. Es lo que hace el simulador: `move_to_end` en cada acierto y `popitem(last=False)` para expulsar.

LRU exacto con 8 o 16 vías es caro en hardware (hay que mantener el orden completo en cada acceso), así que los procesadores usan aproximaciones: **pseudo-LRU** en árbol (unos pocos bits por conjunto que señalan «la mitad menos reciente») o políticas que predicen qué líneas no se reutilizarán, como las de la familia RRIP. AMD e Intel no documentan con detalle la de cada nivel, y es un detalle de microarquitectura que cambia entre generaciones. Para razonar, LRU es un buen modelo; para cifras exactas, mide.

## Escrituras: write-back y write-allocate

Leer es fácil. ¿Y escribir? Hay dos decisiones:

1. **¿Cuándo llega la escritura a la memoria?** Con ***write-through***, cada escritura va a la caché y a la memoria. Con ***write-back***, solo a la caché: la línea se marca como **sucia** (*dirty*) y se escribe en memoria cuando se expulsa. *Write-back* ahorra muchísimo tráfico: un contador que incrementas un millón de veces baja a la RAM una vez.
2. **¿Qué pasa si escribes en una línea que no está?** Con ***write-allocate***, se trae la línea a la caché y se escribe en ella; sin él, se escribe directamente en memoria.

En x86-64, la memoria normal usa el tipo de memoria que la arquitectura llama *write-back* (WB), con *write-allocate*: escribir un byte en una línea ausente obliga a leer primero los otros 63 de la memoria. Por eso escribir un array enorme consume también ancho de banda de lectura; `memset` y `memcpy` de la biblioteca de C lo esquivan en bloques grandes con escrituras especiales (*non-temporal*) que no leen la línea.

## Las tres causas de un fallo

Los fallos de caché se clasifican en tres tipos (las «tres C», una clasificación de Mark Hill de finales de los ochenta):

- **Obligatorios** (*compulsory*): la primera vez que tocas una línea, no puede estar. Solo los reduce el *prefetching* o usar menos memoria.
- **De capacidad**: los datos que usas a la vez no caben en la caché. Ni siquiera una totalmente asociativa los evitaría.
- **De conflicto**: cabrían, pero demasiadas líneas compiten por el mismo conjunto. Desaparecen con más asociatividad.

El simulador distingue los tres si comparas configuraciones. Prueba tres patrones de acceso sobre una caché de 32 KiB:

```python
def simular(vias, direcciones, tam=32 * 1024):
    cache = Cache(tam, vias)
    for d in direcciones:
        cache.acceder(d)
    return cache.aciertos, cache.fallos

secuencial = [4 * i for i in range(4096)]                 # 16 KiB de int, en orden
print(simular(1, secuencial), simular(8, secuencial))  # => (3840, 256) (3840, 256)

A, B = 0x10000, 0x10000 + 32 * 1024                       # dos arrays a 32 KiB
alterno = [d for i in range(1024) for d in (A + 4 * i, B + 4 * i)]
print(simular(1, alterno), simular(8, alterno))  # => (0, 2048) (1920, 128)
```

El recorrido secuencial falla una vez por línea (256 líneas de 64 bytes en 16 KiB) y acierta las otras 15 lecturas de cada una: 93,75 % de aciertos con cualquier asociatividad. Son fallos **obligatorios**.

El patrón alterno es lo que hace `c[i] = a[i] + b[i]` cuando `a` y `b` están separados una potencia de dos. Con correspondencia directa, `A + 4*i` y `B + 4*i` caen siempre en el mismo hueco y se expulsan mutuamente: **ningún acierto**. Con 8 vías conviven en el mismo conjunto y solo quedan los 128 fallos obligatorios (64 líneas de cada array). Los 1 920 fallos de diferencia eran **de conflicto**.

## Filas frente a columnas, medido

En C, una matriz `n × n` se guarda **por filas** (*row-major*): la fila 0 entera, luego la fila 1… El elemento `(i, j)` está en `m[i * n + j]`. Recorrerla por filas es leer memoria seguida; recorrerla por columnas es saltar `n * 4` bytes en cada acceso.

```c
// cc: -O1
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

static double segundos(void) {
    struct timespec t;
    timespec_get(&t, TIME_UTC);
    return t.tv_sec + t.tv_nsec / 1e9;
}

static double por_filas(int *m, int n) {
    double t0 = segundos();
    long suma = 0;
    for (int i = 0; i < n; i++)
        for (int j = 0; j < n; j++)
            suma += m[i * n + j];      // fila i, columna j
    double t = segundos() - t0;
    return suma == 42 ? -1 : t * 1000;
}

static double por_columnas(int *m, int n) {
    double t0 = segundos();
    long suma = 0;
    for (int j = 0; j < n; j++)
        for (int i = 0; i < n; i++)
            suma += m[i * n + j];
    double t = segundos() - t0;
    return suma == 42 ? -1 : t * 1000;
}

int main(void) {
    int tamanos[] = {4096, 4100};
    for (int k = 0; k < 2; k++) {
        int n = tamanos[k];
        int *m = malloc((size_t)n * n * sizeof(int));
        for (long i = 0; i < (long)n * n; i++) m[i] = (int)(i & 7);
        printf("n = %d: filas %6.1f ms, columnas %6.1f ms\n",
               n, por_filas(m, n), por_columnas(m, n));
        free(m);
    }
    return 0;
}
```

Las funciones reciben la matriz como `int *m` (un puntero a su primer elemento, capítulo 13). El `suma == 42 ? -1 : …` (operador ternario: «si… entonces… si no…») solo sirve para que la suma se use y el compilador no borre el bucle. `(size_t)n` convierte `n` antes de multiplicar, para que `n * n * 4` no desborde un `int`. Compilo con `-O1` porque con `-O3` GCC podría intercambiar los bucles por su cuenta.

En mi máquina (Ryzen 7 7800X3D, GCC 16):

```text
n = 4096: filas    4.0 ms, columnas   90.7 ms
n = 4100: filas    4.1 ms, columnas   11.3 ms
```

Por filas, unos 4 ms para 64 MiB en los dos casos. Por columnas hay dos sorpresas:

1. **Con `n = 4100`, las columnas son «solo» menos de tres veces más lentas.** Cada acceso salta a otra línea, pero al bajar una columna entera has tocado 4 100 líneas (unos 256 KiB), que caben en la L2. Al pasar a la columna siguiente, `j + 1`, esas líneas siguen ahí: los 16 enteros de cada línea se aprovechan, aunque en 16 pasadas distintas.
2. **Con `n = 4096`, son veinte veces más lentas.** Una fila mide 4096 × 4 = 16 KiB, potencia de dos. La dirección de `(i, j)` cambia en 16 KiB al bajar una fila, así que los bits de índice de la L1 y de buena parte de la L2 **no cambian**: toda la columna compite por unos pocos conjuntos. En la L2 (2048 conjuntos de 64 bytes = 128 KiB por vía) solo hay 128 KiB / 16 KiB = 8 conjuntos distintos para toda la columna, con 8 vías cada uno: caben 64 de sus 4 096 líneas. Al volver para `j + 1`, ya no queda ninguna. Son fallos de **conflicto**: la L2 está casi vacía.

El simulador lo confirma con la geometría de la L2 (1 MiB, 8 vías), sobre 1 024 filas y 32 columnas recorridas por columnas:

```python
def por_columnas(fila_bytes, filas=1024, columnas=32):
    return [i * fila_bytes + 4 * j for j in range(columnas) for i in range(filas)]

l2 = 1024 * 1024
print(simular(8, por_columnas(4096), tam=l2))  # => (0, 32768)
print(simular(8, por_columnas(4100), tam=l2))  # => (29760, 3008)
```

Con filas de 4 096 bytes, **todos** los accesos fallan. Con 4 100, solo fallan los obligatorios (cada fila toca dos o tres líneas, porque ya no empiezan alineadas).

La consecuencia práctica es conocida en computación numérica: evita las dimensiones que sean potencias de dos exactas en matrices grandes que vas a recorrer por columnas, o **rellena** cada fila con unos bytes de más (*padding*). Las bibliotecas de álgebra lineal (BLAS) y NumPy con sus *strides* lidian con esto por ti. Y la regla más general: recorre los datos en el orden en que están guardados.

## *Prefetching*: el hardware se adelanta

En el capítulo 11, la misma lista recorrida en el orden de la memoria pasó de 73 ns a 1,2 ns por nodo. Eso no lo explica la caché sola (con 256 MiB, cada nodo era una línea que ya no estaba en caché): lo explica el ***prefetcher***, un circuito que observa las direcciones que fallan y, si ve un patrón, pide las líneas siguientes antes de que las pidas tú.

Los *prefetchers* reconocen patrones sencillos: recorridos secuenciales hacia delante o hacia atrás (*stream*) y pasos constantes (*stride*: una de cada cuatro líneas, por ejemplo). La guía de optimización de AMD para Zen 4 describe varios, en la L1 y en la L2, sin dar sus parámetros exactos. Lo que no pueden adivinar es una dirección que depende de un dato que aún no has leído: una lista enlazada dispersa, un árbol, una tabla hash. Ahí cada fallo se paga entero.

Por eso el acceso secuencial es tan valioso: convierte los fallos obligatorios en aciertos. (Existe también el *prefetching* por software, `__builtin_prefetch` en GCC, pero rara vez gana al hardware.)

## Estructuras amigables con la caché

Una tabla de clientes en memoria (saldo, id y nombre: 64 bytes por cliente) se puede organizar de dos formas:

- **Array de estructuras** (AoS): un array de `struct cliente`. Lo natural en C, en un ORM o en una lista de objetos de Python.
- **Estructura de arrays** (SoA): un array con los saldos, otro con los ids, otro con los nombres. Como guardan las columnas Pandas, Polars o una base de datos columnar.

```c
// cc: -O2
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

struct cliente {               // 64 bytes: una línea por cliente
    long saldo;                // en céntimos (capítulo 3)
    long id;
    char nombre[48];
};

static double segundos(void) {
    struct timespec t;
    timespec_get(&t, TIME_UTC);
    return t.tv_sec + t.tv_nsec / 1e9;
}

int main(void) {
    const size_t n = 4 * 1024 * 1024;              // 4 Mi clientes
    struct cliente *aos = malloc(n * sizeof(struct cliente));  // 256 MiB
    long *saldos = malloc(n * sizeof(long));                   // 32 MiB
    for (size_t i = 0; i < n; i++) aos[i].saldo = saldos[i] = 1;
    for (int rep = 0; rep < 3; rep++) {
        double t0 = segundos();
        long s1 = 0, s2 = 0;
        for (size_t i = 0; i < n; i++) s1 += aos[i].saldo;
        double t1 = segundos();
        for (size_t i = 0; i < n; i++) s2 += saldos[i];
        double t2 = segundos();
        printf("estructuras: %5.1f ms   columna: %5.1f ms   (%ld %ld)\n",
               (t1 - t0) * 1000, (t2 - t1) * 1000, s1, s2);
    }
    free(aos);
    free(saldos);
    return 0;
}
```

`aos[i].saldo` es el campo `saldo` del cliente `i` (con un punto, porque `aos[i]` es la `struct` misma, no un puntero a ella). En mi máquina:

```text
estructuras:   6.1 ms   columna:   0.6 ms   (4194304 4194304)
estructuras:   4.9 ms   columna:   0.7 ms   (4194304 4194304)
estructuras:   4.8 ms   columna:   0.6 ms   (4194304 4194304)
```

Unas **ocho veces** más rápido con la columna. La cuenta sale sola: con AoS, cada línea de 64 bytes trae un saldo útil y 56 bytes que no necesitas; con SoA, trae ocho saldos. Hay que mover 256 MiB frente a 32 MiB (que además caben en la L3 de esta máquina). Con `-O2` el compilador también puede usar instrucciones vectoriales sobre la columna contigua (capítulo 19), cosa que los saldos salteados dificultan.

No es una regla absoluta: si cada operación usa **todos** los campos de un cliente (mostrar su ficha), AoS es mejor, porque todo llega en una línea. Es la decisión que separa las bases de datos por filas (PostgreSQL) de las columnares (DuckDB, ClickHouse).

## Resumen

- La caché guarda **líneas** de 64 bytes con su **tag**. Una dirección se trocea en tag, índice (qué conjunto) y desplazamiento (qué byte de la línea).
- **Correspondencia directa**: un sitio por línea, rápida pero con conflictos. **Asociativa por conjuntos de *k* vías**: *k* sitios por línea. **Totalmente asociativa**: cualquier sitio, solo en estructuras pequeñas.
- En el Ryzen 7 7800X3D (leído en `/sys`): L1d de 8 vías y 64 conjuntos, L2 de 8 vías y 2 048 conjuntos, L3 de 16 vías. Cada vía de la L1 mide una página.
- Reemplazo: **LRU** como modelo; en hardware, aproximaciones no documentadas en detalle.
- Escrituras en x86-64: ***write-back*** con ***write-allocate***.
- Fallos **obligatorios**, **de capacidad** y **de conflicto**.
- Recorrer una matriz de 4096 × 4096 por columnas fue veinte veces más lento que por filas; con 4100 columnas, menos de tres veces. Las potencias de dos concentran los accesos en pocos conjuntos.
- El ***prefetcher*** adivina recorridos secuenciales y con paso constante, no punteros.
- Para agregar un campo de muchos registros, **estructura de arrays** (columnas) le gana a **array de estructuras**: medido, ocho veces.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Con la L1 del Ryzen (32 KiB, 8 vías, líneas de 64 bytes), ¿cuántos bits de una dirección son desplazamiento, cuántos índice y a qué conjunto va la dirección <code>0x1000</code>? ¿Y la <code>0x2040</code>?</summary>

Desplazamiento: 64 bytes = 2⁶, **6 bits**. Conjuntos: 32 KiB / (64 × 8) = 64 = 2⁶, **6 bits** de índice. El resto es tag.

`0x1000` = 4096: número de línea 4096 / 64 = 64; conjunto 64 % 64 = **0**, tag 1, desplazamiento 0. `0x2040` = 8256: línea 129; conjunto 129 % 64 = **1**, tag 2, desplazamiento 0. Con el simulador:

```python
print(l1.partes(0x1000), l1.partes(0x2040))  # => (1, 0, 0) (2, 1, 0)
```

Fíjate en que `0x0000`, `0x1000`, `0x2000`… (múltiplos de 4 KiB) van todas al conjunto 0. Si tu programa usa a la vez más de 8 direcciones separadas por múltiplos de 4 KiB (por ejemplo, el mismo campo en nueve páginas distintas), tendrá fallos de conflicto en la L1 aunque esté casi vacía.
</details>

<details class="ej" markdown="1">
<summary>2. Usa el simulador para clasificar los fallos de un patrón: cuenta los obligatorios (líneas distintas), los de capacidad (los que tendría una caché totalmente asociativa del mismo tamaño, menos los obligatorios) y los de conflicto (el resto). Pruébalo con el recorrido por columnas de 4 096 bytes sobre la L2.</summary>

```python
def tres_c(vias, direcciones, tam):
    obligatorios = len({d // 64 for d in direcciones})
    _, fallos_total_asoc = simular(tam // 64, direcciones, tam)
    _, fallos = simular(vias, direcciones, tam)
    return obligatorios, fallos_total_asoc - obligatorios, fallos - fallos_total_asoc

print(tres_c(8, por_columnas(4096), l2))  # => (2048, 0, 30720)
```

Una caché totalmente asociativa es la misma clase con un solo conjunto (`vias = tam // 64`). Resultado: 2 048 obligatorios (1 024 filas × 2 líneas de 32 enteros), **ninguno** de capacidad (los datos, 128 KiB, caben de sobra en 1 MiB) y 30 720 de conflicto. Todo el problema de las potencias de dos es de conflicto: más memoria no lo arregla, otra disposición sí.
</details>

<details class="ej" markdown="1">
<summary>3. Un servicio en Python guarda en memoria un millón de pedidos como objetos con 20 atributos, y un endpoint calcula cada pocos segundos el importe total de los pendientes. Va lento. Explica el problema con lo que sabes de líneas de caché y propón una reorganización.</summary>

Es un array de estructuras en su peor versión: cada pedido es un objeto en el *heap* con su diccionario (o sus *slots*), y cada atributo es otro objeto. Para leer dos campos (`estado` e `importe`) por pedido, Python sigue varios punteros a líneas distintas y arrastra los otros 18 atributos que comparten esas líneas. Al recorrer el millón, casi todas son fallos, y el *prefetcher* no ayuda porque las direcciones dependen de punteros.

Reorganización por columnas: guarda, junto a los objetos o en su lugar, arrays contiguos con lo que se agrega (importes en céntimos y un array de booleanos `pendiente`, por ejemplo con NumPy). El total es un recorrido secuencial de pocos MB: `importes[pendiente].sum()` es un bucle de C. Y si los datos están en una base de datos, que sume ella con `SELECT sum(importe) … WHERE estado = 'pendiente'`.
</details>
