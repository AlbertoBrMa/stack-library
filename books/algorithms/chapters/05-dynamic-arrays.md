# Arrays dinámicos y coste amortizado

`lista.append(x)` es probablemente la operación que más veces ejecutas al día sin pensarla. Y sin embargo esconde una contradicción: un array tiene que estar **seguido** en memoria para que `lista[i]` sea instantáneo, pero no sabes de antemano cuántos elementos vas a meter. ¿Cómo puede crecer sin límite algo que tiene que ocupar un bloque contiguo, y hacerlo sin que cada `append` cueste tanto como copiarlo todo?

La respuesta es el **array dinámico**, la estructura que hay detrás de `list` en Python, `ArrayList` en Java, `std::vector` en C++ o los arrays de JavaScript. En este capítulo lo construyes en Python y en C, cuentas las copias que hace con cada política de crecimiento y aprendes la herramienta que hace falta para analizarlo: el **coste amortizado**, con sus dos métodos clásicos (el agregado y el del banquero). Al final miras la regla exacta con la que crece `list` en CPython, en su código fuente, y por qué también **encoge** con cuidado.

## La memoria contigua: por qué `a[i]` es O(1)

Un array es un bloque de memoria con elementos del mismo tamaño puestos uno detrás de otro. Si el primero está en la dirección `base` y cada uno ocupa `t` bytes, el elemento `i` está en `base + i × t`. Leerlo es una multiplicación, una suma y un acceso a memoria, da igual que `i` valga 3 o 3 millones: **O(1)**, en la notación del capítulo 2.

En C lo puedes comprobar con aritmética de punteros (capítulo 13 de *Cómo funciona un ordenador*):

```c
#include <stdio.h>

int main(void) {
    int a[8] = {10, 11, 12, 13, 14, 15, 16, 17};
    char *base = (char *)a;                                  // dirección del primer byte
    printf("%td\n", (char *)&a[3] - base);                   // => 12
    printf("%d\n", *(int *)(base + 3 * sizeof(int)));         // => 13
    printf("%zu\n", sizeof a);                                // => 32
    return 0;
}
```

`a[3]` empieza 12 bytes después del principio (3 × 4 bytes de un `int`), y leer en `base + 3 × 4` da 13. El array entero ocupa 32 bytes, ni uno más: no guarda su longitud ni nada que diga dónde acaba.

Esa contigüidad es lo que lo hace rápido también en la práctica, no solo en la teoría: los elementos vecinos comparten línea de caché y el *prefetcher* adivina el siguiente (capítulo 3). Pero tiene un precio: **no se puede alargar en su sitio**. Justo detrás del bloque puede haber otro objeto (capítulo 10 de *Sistemas operativos*), así que para hacer sitio a un elemento más, en general, hay que pedir un bloque mayor en otra parte y **copiar** allí todo lo que había.

Un array dinámico es un array normal con dos números al lado: cuántos elementos tiene (`len`) y cuántos caben en el bloque reservado (`cap`, la capacidad). Los huecos entre `len` y `cap` están reservados pero vacíos: son el margen para los próximos `append`.

![Diagrama de un array dinámico. A la izquierda, una cabecera con tres campos: datos, que es un puntero; len igual a 5, y cap igual a 8. Una flecha va desde el campo datos hasta el principio de un bloque de 8 casillas contiguas, numeradas de 0 a 7. Las casillas 0 a 4 están ocupadas, con los valores 7, 3, 9, 4 y 1, y destacadas; las casillas 5, 6 y 7 están vacías y en gris, marcadas como reservadas sin usar. Debajo, un corchete bajo las 5 primeras dice «len: ocupados», otro bajo las 8 dice «cap: reservados», y las tres últimas llevan el rótulo «huecos libres».](figures/05-dynamic-array-layout.svg "Un array dinámico: un bloque contiguo con huecos de reserva y dos contadores")

## Crecer de uno en uno: el error cuadrático

La política más ingenua es reservar justo lo necesario: cuando el bloque está lleno, pedir uno con **un** hueco más y copiar. Para medir su coste no hace falta un cronómetro: basta contar cuántos elementos se copian. Esta función simula `n` llamadas a `append` con una política de crecimiento cualquiera (una función que recibe la capacidad actual y devuelve la nueva):

```python
def copias_creciendo(n, nueva_capacidad):
    """Elementos copiados al hacer n append con esa política de crecimiento."""
    capacidad = longitud = copias = 0
    for _ in range(n):
        if longitud == capacidad:                  # lleno: bloque nuevo y copiar
            capacidad = nueva_capacidad(capacidad)
            copias += longitud
        longitud += 1
    return copias

de_uno = lambda c: c + 1
print(copias_creciendo(1000, de_uno))  # => 499500
print(1000 * 999 // 2)  # => 499500
```

Mil `append`, casi medio millón de copias. Al meter el elemento `k` (contando desde 0) hay que copiar los `k` anteriores, así que el total es 0 + 1 + 2 + … + 999. Esa suma tiene una fórmula que conviene saber de memoria, la de la **suma de los primeros enteros**:

0 + 1 + 2 + … + (n − 1) = n(n − 1) / 2

La forma de verlo: escribe la suma dos veces, una al derecho y otra al revés, y suma columna a columna. Cada columna da n − 1 (0 + 999, 1 + 998…) y hay n columnas, así que el doble de la suma es n(n − 1). Con n = 1000 sale 499 500, como cuenta el programa. Es **Θ(n²)**: el coste total crece con el cuadrado de los elementos, y cada `append` cuesta de media n/2.

¿Y si en lugar de uno reservas cien de golpe? Mejora la constante, pero no el crecimiento:

```python
de_cien = lambda c: c + 100
print(copias_creciendo(10_000, de_cien))  # => 495000
print(copias_creciendo(20_000, de_cien))  # => 1990000
```

Duplicar los elementos multiplica las copias por cuatro: sigue siendo cuadrático. Ahora se copia cada 100 `append`, pero cada copia mueve 100, 200, 300… elementos: el total es 100 × (1 + 2 + … + 199) ≈ n²/200. Cualquier crecimiento en una **cantidad fija** k acaba en unas n²/(2k) copias. Con n grande, ninguna k te salva.

## Duplicar: la serie geométrica

La solución es crecer en **proporción** al tamaño. Si cada vez que se llena duplicas la capacidad:

```python
doblar = lambda c: max(1, 2 * c)
print(copias_creciendo(1000, doblar))  # => 1023
print(copias_creciendo(1025, doblar))  # => 2047
print(copias_creciendo(1_000_000, doblar))  # => 1048575
```

Un millón de `append`, algo más de un millón de copias: **una por elemento**, más o menos, en vez de medio millón por elemento. Las capacidades van 1, 2, 4, 8…, y en cada crecimiento se copia lo que había: 1 + 2 + 4 + … + 512 = 1023 para llegar a mil. Esta es la otra suma que hay que saber, la de una **serie geométrica** de razón 2:

1 + 2 + 4 + … + 2^k = 2^(k+1) − 1

Se ve en binario (capítulo 2 de *Cómo funciona un ordenador*): 1 + 2 + 4 + 8 es 1111 en binario, uno menos que 10000, que es 16. La consecuencia es que **la suma de todas las copias anteriores es menor que la última capacidad**. Cuando el array tiene n elementos, su capacidad es menor que 2n, así que se han copiado menos de 2n elementos en total. La segunda línea enseña el peor momento: con 1025 elementos se acaba de copiar el bloque de 1024 y la cuenta salta a 2047, casi 2n.

![Gráfica del número de copias por elemento frente al número de append, de 1 a 1000, con cuatro políticas. Crecer de 16 en 16 da una recta que sube sin parar y se sale de la gráfica hacia n igual a 300. Duplicar da una sierra que oscila entre 1 y 2 copias por elemento. Multiplicar por 1,5 da una sierra entre 2 y 3, aproximadamente. La regla de CPython, que crece en torno a un octavo, da una sierra que sube despacio y, a partir de n igual a 100, queda entre unas 4 y 8 copias por elemento. Las tres políticas proporcionales se quedan acotadas; la de cantidad fija no.](figures/05-growth-copies.svg "Copias por elemento: crecer en una cantidad fija no se acota; crecer en proporción, sí")

## Coste amortizado: el método agregado

Con la política de duplicar, la mayoría de los `append` cuestan 1 (escribir el elemento), pero de vez en cuando uno cuesta n + 1 (copiar todo y escribir). ¿Cuánto cuesta un `append`, entonces? El peor caso de **una** operación es O(n), y sería verdad decirlo, pero engaña: nunca pagas O(n) dos veces seguidas.

El **análisis amortizado** responde a otra pregunta: en el peor caso, ¿cuánto cuesta una **secuencia** de m operaciones, dividido entre m? No es un promedio sobre entradas aleatorias, como el caso medio del capítulo 2: es una garantía sobre **cualquier** secuencia, sin probabilidades. Si m `append` seguidos, empezando con el array vacío, cuestan como mucho 3m pasos, el coste amortizado de `append` es 3, aunque alguno suelto cueste un millón.

El **método agregado** es la forma directa: sumar el coste total de la secuencia y dividir. Para n `append` con duplicación, el total es n escrituras más menos de 2n copias: menos de 3n. Coste amortizado menor que 3, O(1). Lo puedes comprobar contando, con el peor cociente que aparece a lo largo de toda la secuencia:

```python
def peor_media(n_max, nueva_capacidad):
    """El mayor coste total / operaciones en cualquier prefijo de n_max append."""
    capacidad = longitud = coste = 0
    peor = 0.0
    for n in range(1, n_max + 1):
        if longitud == capacidad:
            capacidad = nueva_capacidad(capacidad)
            coste += longitud                     # copias
        longitud += 1
        coste += 1                                # escribir el elemento
        peor = max(peor, coste / n)
    return peor

print(peor_media(100_000, doblar) < 3)  # => True
print(round(peor_media(100_000, doblar), 4))  # => 3.0
print(round(peor_media(100_000, de_cien)))  # => 501
```

Con duplicación, el cociente se acerca a 3 sin llegar nunca (justo después de copiar 2^k elementos vale 3 × 2^k / (2^k + 1)). Con crecimientos de 100 en 100, a los 100 000 `append` ya se paga una media de 501 pasos por operación, y sigue subiendo con n.

## El método del banquero

El método agregado funciona cuando todas las operaciones son iguales. Cuando se mezclan varias (meter, sacar, buscar), hace falta algo más fino. El **método del banquero** (o de las cuentas) asigna a cada operación un **cobro** fijo, quizá mayor que su coste real; lo que sobra se guarda como crédito «pegado» a la estructura, y las operaciones caras se pagan con ese crédito. Si el saldo **nunca** se vuelve negativo, la suma de los cobros es una cota superior del coste real, y el cobro es un coste amortizado válido.

Para el array que duplica, cobra **3 monedas** por `append`:

- 1 paga la escritura del propio elemento.
- 2 se quedan guardadas «encima» del elemento recién metido.

Justo después de duplicar de c a 2c, el array tiene c elementos y ningún crédito (se acaba de gastar). Hasta el siguiente crecimiento entran otros c elementos, cada uno con 2 monedas: 2c monedas en total, exactamente lo que cuesta copiar los 2c elementos al bloque de 4c. Cada elemento paga su propia copia y la de un elemento antiguo que ya había gastado sus monedas.

![Dos filas de casillas que ilustran el método del banquero. Arriba, un array de capacidad 8 lleno: las casillas 0 a 3 no tienen monedas porque se copiaron en el último crecimiento; las casillas 4 a 7 tienen dos monedas cada una, ocho en total. Una flecha hacia abajo dice: duplicar a 16 cuesta 8 copias, pagadas con las 8 monedas. Abajo, el array de capacidad 16: las casillas 0 a 7 se han copiado y no tienen monedas; la casilla 8 acaba de entrar con sus dos monedas; las casillas 9 a 15 están vacías.](figures/05-banker-coins.svg "El método del banquero: cada append deja dos monedas que pagan la próxima copia")

El invariante «el saldo nunca es negativo» (los invariantes son del capítulo 4) se puede vigilar en una simulación:

```python
def saldo_minimo(n, cobro):
    """Saldo más bajo al cobrar `cobro` monedas por append y pagar 1 por paso."""
    capacidad = longitud = saldo = minimo = 0
    for _ in range(n):
        saldo += cobro
        if longitud == capacidad:
            saldo -= longitud                     # pagar las copias
            capacidad = max(1, 2 * capacidad)
        saldo -= 1                                # pagar la escritura
        longitud += 1
        minimo = min(minimo, saldo)
    return minimo

print(saldo_minimo(100_000, 3))  # => 0
print(saldo_minimo(100_000, 2))  # => -65534
```

Con 3 monedas el saldo no baja de cero: el coste amortizado de `append` es como mucho 3. Con 2 no llega: la cuenta entra en números rojos y crece la deuda en cada crecimiento. La simulación no demuestra nada para todos los n (eso lo hace el argumento de las monedas), pero es la forma de pillar un argumento equivocado antes de creértelo.

Hay un tercer método, el **del potencial**, que en lugar de monedas sueltas define una función Φ del estado de la estructura (aquí, Φ = 2·len − cap) y cobra el coste real más la variación de Φ. Es el mismo razonamiento con más álgebra, útil para estructuras más complicadas; no lo necesitarás en este libro.

## El factor de crecimiento: memoria frente a copias

Nada obliga a duplicar. Con un factor f cualquiera mayor que 1, las capacidades anteriores a la final, n, son n/f, n/f², n/f³…, y su suma es otra serie geométrica: n/(f − 1). Es decir, unas **1/(f − 1) copias por elemento**:

```python
def factor(f):
    return lambda c: max(c + 1, int(c * f))

por_elemento = [round(copias_creciendo(10**6, factor(f)) / 10**6, 2) for f in (2, 1.5, 1.125)]
print(por_elemento)  # => [1.05, 2.1, 8.68]
```

Con un millón de `append`, duplicar copia 1,05 veces cada elemento; 1,5, unas 2, y 1,125, algo más de 8 (el redondeo a enteros de `int(c * f)` lo empeora un poco en las capacidades pequeñas). A cambio, el factor decide cuánta memoria se queda reservada sin usar: justo después de crecer, sobra una fracción (f − 1)/f del bloque. Con f = 2, la mitad; con 1,5, un tercio; con 1,125, un noveno.

| Factor | Copias por elemento (≈ 1/(f − 1)) | Hueco máximo tras crecer |
|---|---|---|
| 2 | 1 | 50 % |
| 1,5 | 2 | 33 % |
| 1,125 | 8 | 11 % |

Hay un argumento más sutil a favor de los factores pequeños. Con f = 2, el bloque nuevo es siempre mayor que la suma de **todos** los bloques que liberaste antes (por la serie geométrica: 1 + 2 + … + 2^(k−1) < 2^k), así que, aunque estuvieran juntos, nunca podrías reutilizarlos para el siguiente. Con f por debajo de la razón áurea (≈ 1,618), la suma de los bloques liberados acaba alcanzando al siguiente. En la práctica pesa menos de lo que parece, porque el asignador de memoria mezcla bloques de muchos tamaños y orígenes (capítulo 10 de *Sistemas operativos*), pero es la razón por la que se ven implementaciones con 1,5.

## El array dinámico en C

En C no hay `list`: el array dinámico se escribe a mano, y así se ve todo lo que Python esconde. `realloc` pide un bloque del tamaño nuevo, copia el contenido si tiene que moverlo y libera el viejo:

```c
#include <stdio.h>
#include <stdlib.h>

typedef struct {
    int *datos;
    size_t len, cap;
} Vec;

static size_t crecimientos = 0, a_copiar = 0;

static void vec_push(Vec *v, int x) {
    if (v->len == v->cap) {                           // lleno: duplicar
        size_t nueva = v->cap ? 2 * v->cap : 4;
        int *p = realloc(v->datos, nueva * sizeof *p);
        if (p == NULL) {
            perror("realloc");
            exit(1);
        }
        crecimientos++;
        a_copiar += v->len;                           // lo que habría que mover
        v->datos = p;
        v->cap = nueva;
    }
    v->datos[v->len++] = x;
}

int main(void) {
    Vec v = {0};
    for (int i = 0; i < 1000000; i++) vec_push(&v, i);
    printf("len %zu cap %zu\n", v.len, v.cap);                     // => len 1000000 cap 1048576
    printf("%zu crecimientos, %zu a copiar\n", crecimientos, a_copiar);  // => 19 crecimientos, 1048572 a copiar
    printf("v[123456] = %d\n", v.datos[123456]);                   // => v[123456] = 123456
    free(v.datos);
    return 0;
}
```

Diecinueve crecimientos para un millón de elementos (de 4 a 4 × 2¹⁸ = 1 048 576) y, como mucho, un millón de elementos copiados: el comportamiento que predijo la serie geométrica.

«Como mucho», porque `realloc` puede hacer menos de lo que le pides. Si justo detrás del bloque hay espacio libre, lo alarga sin moverlo. Y en Linux con glibc, los bloques grandes se sirven con `mmap` (capítulo 10 de *Sistemas operativos*) y `realloc` los agranda con la llamada al sistema `mremap`, que mueve **páginas** cambiando la tabla de páginas, sin copiar bytes. En la máquina del autor, metiendo 10 millones de `int` (mejor de cinco repeticiones, con la máquina cargada, así que valen los órdenes de magnitud):

```text
duplicando la capacidad:      ~5 ms
creciendo de 4096 en 4096:    ~14 ms   (2442 realloc, todos con mremap según strace)
con la capacidad reservada:   ~3 ms
```

Crecer en una cantidad fija tendría que ser cientos de veces más lento, y aquí es solo unas tres veces: `mremap` esconde casi todo el coste cuadrático. No te fíes: el modelo de copias es el que vale en cuanto cambias de asignador, de sistema operativo o de tamaño de bloque (los pequeños sí se copian), y es el que vale siempre en un lenguaje que copia por su cuenta. Lo que sí enseña la medida es lo barato que es reservar de antemano cuando sabes el tamaño.

!!! nota "Punteros que se quedan colgando"
    Como crecer puede mover el bloque, cualquier puntero a un elemento deja de ser válido tras un `push`. `int *p = &v.datos[0]; vec_push(&v, 7); *p = 1;` es comportamiento indefinido si `realloc` movió los datos: escribes en memoria liberada. Es el mismo error que en C++ se llama invalidación de iteradores, y en Rust el compilador lo impide (no te deja tener una referencia a un elemento mientras modificas el vector). En Python no puede pasar, porque nunca tienes un puntero al interior de una lista.

## Cómo crece `list` en CPython

En el capítulo 8 de *Python por dentro* viste que una lista cambia de tamaño en saltos cada vez más espaciados. Aquí va la regla exacta. Está en `py_list_resize`, en `Objects/listobject.c`, idéntica en 3.14 y 3.15:

```text
new_allocated = (newsize + (newsize >> 3) + 6) & ~3
if newsize - Py_SIZE(self) > new_allocated - newsize:
    new_allocated = (newsize + 3) & ~3
```

Es decir: la capacidad nueva es el tamaño pedido más un octavo (`>> 3` divide entre 8 sin decimales, capítulo 5 de *Cómo funciona un ordenador*) más 6, redondeado hacia abajo a múltiplo de 4 (`& ~3` borra los dos bits bajos). Un factor de **1,125**, más un margen fijo que importa en las listas pequeñas. La segunda regla es para cuando se crece de golpe (un `extend` grande): si lo que se añade es más que el margen que se reservaría, no se reserva margen, solo se redondea a múltiplo de 4.

La puedes reproducir en Python y compararla con la de verdad. `sys.getsizeof` de una lista incluye 8 bytes por hueco reservado (detalle de CPython en 64 bits), así que la capacidad sale de restar el tamaño de una lista vacía:

```python
import sys

def capacidad_cpython(nueva, actual, reservada):
    """La regla de list_resize al crecer (Objects/listobject.c, 3.14 y 3.15)."""
    if nueva <= reservada:
        return reservada
    propuesta = (nueva + (nueva >> 3) + 6) & ~3
    if nueva - actual > propuesta - nueva:
        propuesta = (nueva + 3) & ~3
    return propuesta

def reservada(lista):
    return (sys.getsizeof(lista) - sys.getsizeof([])) // 8

lista, simulada, coinciden = [], 0, True
for i in range(10_000):
    simulada = capacidad_cpython(len(lista) + 1, len(lista), simulada)
    lista.append(i)
    coinciden = coinciden and reservada(lista) == simulada
print(coinciden)  # => True

pequeña = [1, 2, 3]
pequeña.extend(range(100))
print(reservada(pequeña), capacidad_cpython(103, 3, 3))  # => 104 104
```

Diez mil `append` y la simulación acierta la capacidad en todos. El `extend` de cien elementos sobre una lista de tres deja 104 huecos, no 121: la segunda regla.

¿Por qué un factor tan pequeño, si copia unas 8 veces cada elemento? Porque en Python **copiar punteros es lo de menos**. Cada `append` pasa por el intérprete, que cuesta decenas de nanosegundos; mover 8 bytes con `memcpy`, una fracción de nanosegundo. Y `PyMem_Realloc` acaba en el `realloc` del sistema para los bloques grandes, con el `mremap` de antes. Ahorrar memoria en millones de listas pesa más que unas copias que casi no se notan. Mide un millón de enteros en la máquina del autor (mejor de siete repeticiones con `timeit`):

```text
bucle con append:           ~23 ms
comprensión:                ~20 ms
[None] * n y asignar:       ~22 ms
list(range(n)):             ~15 ms
```

Reservar de antemano (`[None] * n`) apenas gana al `append`: lo que cuesta es el bucle de Python, no el crecimiento. `list(range(n))` gana porque no ejecuta ni una instrucción de bytecode por elemento y, además, conoce la longitud y reserva justo lo necesario, sin margen:

```python
print(reservada(list(range(1000))))  # => 1000
print(reservada([x for x in range(1000)]))  # => 1100
```

La comprensión no sabe cuántos elementos va a producir (podría tener un `if`), así que hace `append` y crece por la regla: acaba con 100 huecos de sobra.

## Encoger sin oscilar

Un array que solo crece desperdicia memoria cuando se vacía. Pero encoger tiene una trampa. Imagina la política simétrica a duplicar: crecer al doble cuando se llena y **encoger a la mitad en cuanto cabe en la mitad**. Ahora alterna `append` y `pop` justo en la frontera:

```python
def copias_oscilando(n, repeticiones, encoger_en):
    """Copias al llenar hasta n (potencia de 2) y luego alternar append/pop."""
    capacidad, longitud, copias = n, n, 0
    for _ in range(repeticiones):
        if longitud == capacidad:                         # append con el array lleno
            capacidad *= 2
            copias += longitud
        longitud += 1
        longitud -= 1                                     # pop
        if longitud <= capacidad * encoger_en:
            capacidad //= 2
            copias += longitud
    return copias

print(copias_oscilando(1024, 1000, encoger_en=1 / 2))  # => 2048000
print(copias_oscilando(1024, 1000, encoger_en=1 / 4))  # => 1024
```

Con la mitad como umbral, cada pareja `append`/`pop` copia el array entero dos veces: 2 048 copias por pareja, coste amortizado O(n). Es el **thrashing**, la oscilación de una política sin margen. La solución clásica es dejar un hueco entre los dos umbrales (**histéresis**): crecer al llenarse, encoger a la mitad solo cuando queda **un cuarto**. Tras encoger, el array está medio lleno y hacen falta muchas operaciones para llegar a cualquiera de los dos umbrales; esas operaciones pagan la siguiente copia con el método del banquero, y el coste amortizado vuelve a ser O(1).

CPython hace algo parecido. El camino rápido de `list_resize` no toca la memoria mientras `newsize >= allocated >> 1`, y cuando la lista baja de la mitad de su capacidad pide la de la regla de crecimiento (unos 9/8 del tamaño), que deja margen por los dos lados. Desde hace poco, además, no encoge nunca una lista con 32 huecos o menos (el comentario cita gh-158592: el `realloc` cuesta más que la memoria que devuelve):

```python
grande = list(range(1000))
while len(grande) > 500:
    grande.pop()
print(len(grande), reservada(grande))  # => 500 1000
grande.pop()
print(len(grande), reservada(grande))  # => 499 564
```

Con 500 elementos sigue reservando 1000; al bajar a 499 (menos de la mitad) encoge a 564 = (499 + 62 + 6) redondeado a múltiplo de 4. Entre 282 y 564 elementos no volverá a cambiar.

## Resumen

- Un array es un bloque contiguo: `a[i]` está en `base + i × tamaño` y se lee en O(1). No se puede alargar en su sitio, así que crecer es reservar otro bloque y copiar.
- Crecer en una cantidad fija k cuesta unas n²/(2k) copias: cuadrático para cualquier k. Crecer en proporción (factor f) cuesta unas n/(f − 1) copias en total: O(1) amortizado por `append`.
- El **coste amortizado** es el coste de la peor secuencia de m operaciones dividido entre m: una garantía sin probabilidades. Se calcula sumando el total (método agregado) o cobrando de más a las operaciones baratas para pagar las caras sin que el saldo sea nunca negativo (método del banquero).
- El factor de crecimiento equilibra copias y memoria: 2 copia una vez por elemento y desperdicia hasta la mitad; 1,125 copia unas 8 veces y desperdicia como mucho un noveno.
- `list` crece con `(n + n/8 + 6) & ~3` (CPython 3.14 y 3.15); en Python el coste dominante es el intérprete, no las copias. `realloc` de glibc agranda los bloques grandes con `mremap`, sin copiar bytes.
- Para encoger hace falta histéresis (encoger a la mitad cuando queda un cuarto, o algo parecido): sin ella, alternar `append` y `pop` en la frontera cuesta O(n) por operación.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un compañero dice que <code>append</code> es O(n) «porque a veces copia toda la lista». ¿Tiene razón? ¿Y si dijera que es O(1) «de media»?</summary>

Las dos frases son imprecisas de formas distintas. El coste de **un** `append` concreto, en el peor caso, sí es O(n): es el que dispara el crecimiento. Pero eso no describe bien lo que pagas en un programa, porque esas operaciones caras están espaciadas geométricamente: tras copiar n elementos, hacen falta del orden de n `append` baratos hasta la siguiente copia.

«O(1) de media» sugiere un promedio sobre entradas o sobre el azar, como el caso medio de una tabla hash (capítulo 7), donde un caso desafortunado puede ser lento siempre. El coste amortizado es más fuerte: **cualquier** secuencia de m `append` sobre una lista vacía cuesta O(m) en total, sin depender de suerte ninguna. La frase correcta es «`append` es O(1) amortizado y O(n) en el peor caso de una operación suelta». La distinción importa cuando una sola operación lenta es un problema: en un sistema de tiempo real o en el bucle de un videojuego, el `append` que copia un millón de elementos se nota como un tirón, aunque la media sea perfecta.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe una pila con un array de tamaño fijo que crezca al doble al llenarse y encoja a la mitad cuando quede un cuarto. Cuenta las copias en una secuencia que alterna push y pop en la frontera.</summary>

La pila guarda los elementos en una lista de Python de longitud fija (`[None] * capacidad`) que hace de bloque de memoria; los «huecos» son las posiciones a `None`. Para contar el trabajo, cada redimensionado suma los elementos que mueve:

```python
class PilaArray:
    def __init__(self):
        self.bloque, self.n, self.copias = [None] * 4, 0, 0

    def _redimensionar(self, capacidad):
        nuevo = [None] * capacidad
        for i in range(self.n):
            nuevo[i] = self.bloque[i]
        self.copias += self.n
        self.bloque = nuevo

    def push(self, x):
        if self.n == len(self.bloque):
            self._redimensionar(2 * len(self.bloque))
        self.bloque[self.n] = x
        self.n += 1

    def pop(self):
        self.n -= 1
        x, self.bloque[self.n] = self.bloque[self.n], None
        if len(self.bloque) > 4 and self.n <= len(self.bloque) // 4:
            self._redimensionar(len(self.bloque) // 2)
        return x

pila = PilaArray()
for i in range(1024):
    pila.push(i)
copias_llenado = pila.copias
for i in range(10_000):
    pila.push(i)
    pila.pop()
print(copias_llenado, pila.copias - copias_llenado)  # => 1020 1024
print(len(pila.bloque), pila.pop())  # => 2048 1023
```

Llenar hasta 1024 copia 4 + 8 + … + 512 = 1020 elementos. Las 10 000 parejas siguientes copian 1024 en total: el primer `push` duplica a 2048 y a partir de ahí ninguna operación cruza un umbral (para encoger haría falta bajar a 512). Con el umbral en la mitad, cada pareja habría copiado unos 2048 elementos: más de 20 millones en total. Fíjate en que `pop` pone el hueco a `None`: si no, la pila seguiría sujetando el objeto y el recolector no podría liberarlo (capítulo 7 de *Python por dentro*).
</details>

<details class="ej" markdown="1">
<summary>3. Un script de informes construye un DataFrame de pandas con <code>df = pd.concat([df, fila])</code> dentro de un bucle de 50 000 filas, y tarda varios minutos. ¿Qué pasa y cómo lo arreglas?</summary>

Un DataFrame guarda cada columna en un array de NumPy de tamaño fijo, que **no** reserva margen: `concat` crea un DataFrame nuevo y copia los datos de los dos. Dentro del bucle, añadir la fila k copia las k anteriores: es la política de «crecer de uno en uno» del capítulo, Θ(n²). Con 50 000 filas son unos 1 250 millones de copias de filas:

```python
print(copias_creciendo(50_000, de_uno))  # => 1249975000
```

La solución es acumular en una estructura que sí crece con coste amortizado O(1), una lista de Python, y construir el DataFrame **una vez** al final:

```py
filas = []
for registro in registros:
    filas.append(procesar(registro))     # O(1) amortizado
df = pd.DataFrame(filas)                 # una sola construcción, O(n)
```

El mismo patrón aparece con `bytes`: `datos += trozo` en un bucle crea un objeto nuevo cada vez, porque `bytes` es inmutable. Usa `bytearray` (un array dinámico de bytes que reserva margen, como `list`) o junta los trozos en una lista y haz `b"".join(trozos)` al final. Cuando revises código generado por IA, busca justo esto: una estructura inmutable o de tamaño fijo que se «hace crecer» dentro de un bucle.
</details>
