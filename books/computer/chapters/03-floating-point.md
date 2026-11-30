# Números reales: coma flotante

`0.1 + 0.2` da `0.30000000000000004`. Lo has visto en Python, en JavaScript y en cualquier lenguaje con números «con decimales», y probablemente lo has resuelto con un `round()` y has seguido. Pero ese 4 al final no es un bug: es la consecuencia directa de guardar números reales en 64 bits, y las mismas reglas explican por qué una suma de importes no cuadra, por qué un identificador grande cambia al pasar por JSON o por qué `NaN` no es igual a sí mismo.

En este capítulo vas a ver cómo se guarda un número real según el estándar **IEEE 754**, bit a bit, con Python y con C; por qué 0,1 no se puede representar exactamente; cómo funcionan el redondeo y la precisión; qué son los valores especiales (±0, ±∞, NaN); los errores típicos y cómo evitarlos, y qué hacer con el dinero.

## El problema: infinitos reales en bits finitos

Con 64 bits hay 2⁶⁴ patrones distintos. Para enteros basta (capítulo 2), pero entre 0 y 1 hay infinitos números reales, así que la mayoría **no se puede representar**: hay que elegir unos cuantos y redondear todo lo demás al más cercano. La pregunta es cuáles elegir.

La opción sencilla es la **coma fija**: un entero que se interpreta con un número fijo de decimales. Si guardas céntimos en un entero, 1999 significa 19,99 €. Es exacta y rápida, pero tiene un rango limitado: si reservas espacio para medir distancias atómicas, no te caben las astronómicas.

La **coma flotante** hace lo que la notación científica: guarda unas cuantas cifras significativas y, aparte, un exponente que dice dónde va la coma. 6,02·10²³ y 1,6·10⁻¹⁹ ocupan lo mismo. El precio es que la precisión es **relativa**: siempre tienes unas 15–17 cifras significativas, estés en la escala de los átomos o de las galaxias, pero la distancia entre dos números representables crece con su tamaño.

## IEEE 754: signo, exponente y mantisa

Desde 1985, casi todo el hardware sigue el estándar **IEEE 754**, que define formatos, redondeo y operaciones. Que `0.1 + 0.2` dé lo mismo en Python, JavaScript, Java y C, en un Ryzen y en un Mac con Apple Silicon, es una garantía de este estándar. Los dos formatos más usados son:

| Formato | Nombre en C | Bits | Signo | Exponente | Mantisa | Cifras decimales |
|---|---|---|---|---|---|---|
| *binary32* | `float` | 32 | 1 | 8 | 23 | unas 7 |
| *binary64* | `double` | 64 | 1 | 11 | 52 | unas 15–17 |

El `float` de Python y el `number` de JavaScript son *binary64* (en C, `double`). Un número normal se lee así:

```text
valor = (-1)^signo × 1,mantisa (en binario) × 2^(exponente - sesgo)

binary64:  | s | eeeeeeeeeee | mmmm...mmmm (52 bits) |
             1      11 bits
```

Tres ideas:

- **Signo**: 0 positivo, 1 negativo. Es signo y magnitud, no complemento a dos.
- **Exponente sesgado**: los 11 bits se guardan como un entero sin signo al que se le resta un **sesgo** de 1023 (127 en *binary32*). Así, 1023 significa 2⁰ y 1019 significa 2⁻⁴. Los valores 0 y 2047 están reservados para casos especiales.
- **Mantisa con bit implícito**: en binario, todo número normal empieza por `1,…` (igual que en notación científica decimal empieza por un dígito distinto de cero). Como ese 1 siempre está, **no se guarda**: los 52 bits son lo que va detrás de la coma, y la precisión real es de 53 bits.

Puedes ver los campos en Python reinterpretando los 8 bytes del `double` como un entero sin signo con `struct` (capítulo 2) y separándolos con desplazamientos y máscaras (capítulo 5; aquí basta con saber que `>> 52` descarta los 52 bits de abajo y `& 0x7ff` se queda con 11 bits):

```python
import struct

def campos(x):
    n = struct.unpack("<Q", struct.pack("<d", x))[0]
    return n >> 63, (n >> 52) & 0x7FF, n & ((1 << 52) - 1)

print(campos(1.0))  # => (0, 1023, 0)
print(campos(-2.5))  # => (1, 1024, 1125899906842624)
print(campos(0.1))  # => (0, 1019, 2702159776422298)
```

1,0 es `1,0 × 2⁰`: exponente 1023 y mantisa 0. −2,5 es `−1,01₂ × 2¹`: signo 1, exponente 1024 y la mantisa con el primer bit tras la coma a 0 y el segundo a 1, es decir, 2⁵⁰ = 1.125.899.906.842.624. Y 0,1 es aproximadamente `1,6 × 2⁻⁴`, con una mantisa que, como verás enseguida, no termina nunca.

En C se hace lo mismo copiando los bytes del `double` a un entero de 64 bits con `memcpy`. Es la forma correcta en C de reinterpretar bits; otras que verás por ahí (convertir punteros) son comportamiento indefinido.

```c
#include <stdint.h>
#include <stdio.h>
#include <string.h>

int main(void) {
    double x = 0.1;
    uint64_t bits;
    memcpy(&bits, &x, sizeof bits);
    printf("%016llx\n", (unsigned long long)bits);  // => 3fb999999999999a
    printf("%llu\n", (unsigned long long)((bits >> 52) & 0x7ff));  // => 1019
    printf("%zu %zu\n", sizeof(float), sizeof(double));  // => 4 8
    return 0;
}
```

`%llx` imprime un `unsigned long long` en hexadecimal; el *cast* a ese tipo asegura que el argumento coincide con el formato. Fíjate en el final del hexadecimal: `999999999999a`. La mantisa de 0,1 es un patrón `1001` que se repite, y el último dígito, `a` en lugar de `9`, es el **redondeo**.

## Por qué `0.1 + 0.2 != 0.3`

En base 10, 1/3 no tiene expresión finita: 0,3333… En base 2 pasa lo mismo con cualquier fracción cuyo denominador no sea una potencia de 2. 0,1 es 1/10, y 10 = 2 × 5: el 5 lo estropea. En binario, 0,1 es `0,0001100110011…`, con `0011` repitiéndose para siempre. Al cortarlo a 53 bits, el número guardado no es 0,1, sino el *binary64* más cercano. `Decimal` y `as_integer_ratio` enseñan su valor exacto:

```python
from decimal import Decimal

print(Decimal(0.1))  # => 0.1000000000000000055511151231257827021181583404541015625
print((0.1).as_integer_ratio())  # => (3602879701896397, 36028797018963968)
print(0.1 + 0.2, 0.1 + 0.2 == 0.3)  # => 0.30000000000000004 False
```

El denominador es 2⁵⁵: un *binary64* siempre es un entero por una potencia de 2. Lo que se guarda como «0.1» es un poco más que 0,1; lo que se guarda como «0.2», también; su suma exacta se redondea a otro *binary64*, que resulta ser uno distinto del más cercano a 0,3. La diferencia es de un solo paso, la distancia mínima entre dos *doubles* en esa zona.

¿Y por qué `print(0.1)` muestra `0.1` y no los 55 decimales? Porque Python (como JavaScript) imprime **la representación decimal más corta que, al leerla, vuelve a dar exactamente el mismo *double***. «0.1» basta para identificar ese número; «0.30000000000000004» es lo más corto que identifica el resultado de la suma, que no es el mismo *double* que «0.3». La pantalla te engaña de forma amable: el número guardado nunca fue 0,1.

Números como 0,5, 0,25 o 0,375 (fracciones con denominador potencia de 2) sí son exactos, y también los enteros hasta 2⁵³. Por eso `0.5 + 0.25 == 0.75` es `True`.

## Redondeo, épsilon y ulp

Cada operación de coma flotante (suma, resta, multiplicación, división, raíz cuadrada) está **correctamente redondeada**: IEEE 754 garantiza que el resultado es el valor exacto redondeado al representable más cercano. Si hay empate, el modo por defecto es **redondear al par**: se elige el que tiene el último bit a 0. Es la misma regla que usa `round()` de Python con los decimales, y por la misma razón: redondear siempre hacia arriba en los empates introduce un sesgo que se acumula.

```python
print(round(0.5), round(1.5), round(2.5))  # => 0 2 2
print(round(2.675, 2))  # => 2.67
```

`round(2.675, 2)` da 2,67 y no 2,68 por otra razón: 2,675 no existe en binario, y el *double* guardado es un poco menor (2,67499999…), así que no hay empate.

La distancia entre un *double* y el siguiente se llama **ulp** (*unit in the last place*). Entre 1 y 2 es 2⁻⁵², unos 2,2·10⁻¹⁶: es el **épsilon de máquina**. Pero la ulp crece con el número: los *doubles* son densos cerca de 0 y cada vez más separados al alejarse. Entre 2⁵³ y 2⁵⁴ el paso es 2, de modo que los impares ya no existen:

```python
import math
import sys

print(sys.float_info.epsilon == math.ulp(1.0) == 2**-52)  # => True
print(math.nextafter(1.0, 2.0))  # => 1.0000000000000002
print(math.ulp(1e16))  # => 2.0
print(2.0**53 + 1)  # => 9007199254740992.0
print(1e16 + 1 - 1e16)  # => 0.0
```

`2.0**53 + 1` se queda en 2⁵³ porque el siguiente *double* es 2⁵³ + 2, y el empate se resuelve al par. Por la misma razón `1e16 + 1` es `1e16`: el 1 se **absorbe**, es menor que media ulp. La precisión relativa es siempre la misma (unos 16 dígitos significativos), pero la absoluta depende de la escala.

En *binary32* (`float` de C), con 24 bits de precisión, todo esto llega mucho antes: 0,1 en *binary32* es 0,100000001…, y ya no es el mismo número que 0,1 en *binary64*:

```c
#include <stdio.h>

int main(void) {
    float f = 0.1f;
    double d = 0.1;
    printf("%.9g\n", f);  // => 0.100000001
    printf("%d\n", f == d);  // => 0
    printf("%.17g\n", 0.1 + 0.2);  // => 0.30000000000000004
    return 0;
}
```

El sufijo `f` hace que la constante sea `float`; sin él es `double`. `%.9g` pide 9 cifras significativas. Al comparar `f == d`, C convierte el `float` a `double` (exactamente) y compara dos números distintos. Este error es típico al mezclar datos de una GPU, de un modelo de aprendizaje automático o de un formato binario, que suelen usar `float` o formatos aún más pequeños (*binary16*, *bfloat16*), con código en Python, que usa `double`.

## Valores especiales: ±0, ±∞, NaN y subnormales

Los exponentes reservados (todo ceros y todo unos) codifican casos que una calculadora resolvería con un error, pero que IEEE 754 prefiere representar para que un cálculo largo pueda seguir:

| Exponente | Mantisa | Significado |
|---|---|---|
| todo 0 | 0 | ±0 (hay cero positivo y cero negativo) |
| todo 0 | distinta de 0 | número **subnormal** |
| todo 1 | 0 | ±∞ |
| todo 1 | distinta de 0 | NaN (*not a number*) |

- **±∞** sale al desbordar (`1e308 * 10`) o al dividir por cero en C. Se comporta como esperas: `∞ + 1 = ∞`, `1/∞ = 0`.
- **NaN** sale de operaciones sin sentido: `0/0`, `∞ − ∞`, `sqrt(-1)` en C. Se **propaga** (cualquier operación con NaN da NaN) y **no es igual a nada, ni a sí mismo**: `NaN == NaN` es falso y `NaN != NaN` es cierto. Es el estándar, no un capricho: «no es un número» no puede ser igual a otro «no es un número». Para detectarlo, usa `math.isnan`.
- **−0** existe porque el signo es un bit aparte. `-0.0 == 0.0` es cierto, pero `1/-0.0` es −∞ en C, y `math.copysign` lo distingue.
- Los **subnormales** rellenan el hueco entre el *double* normal más pequeño (unos 2,2·10⁻³⁰⁸) y el cero, renunciando al bit implícito y perdiendo precisión poco a poco. El más pequeño es 5·10⁻³²⁴. En muchas CPU, operar con subnormales es bastante más lento, un detalle que a veces aparece en código numérico.

```python
nan = float("nan")
print(nan == nan, nan != nan, math.isnan(nan))  # => False True True
print(sys.float_info.max * 2, -math.inf < -1e308)  # => inf True
print(-0.0 == 0.0, math.copysign(1, -0.0))  # => True -1.0
print(sys.float_info.min, 5e-324, 5e-324 / 2)  # => 2.2250738585072014e-308 5e-324 0.0
print(1 / math.inf)  # => 0.0
```

Python es algo más estricto que el estándar: `1 / 0.0` lanza `ZeroDivisionError` en lugar de devolver infinito, y `math.sqrt(-1)` lanza `ValueError`. En C, NumPy o JavaScript obtienes `inf` y `nan` sin error:

```c
#include <math.h>
#include <stdio.h>

int main(void) {
    double cero = 0.0;
    double inf = 1.0 / cero;
    double nan = cero / cero;
    printf("%g %g\n", inf, -inf);  // => inf -inf
    printf("%d %d\n", nan == nan, isnan(nan) != 0);  // => 0 1
    printf("%g %d\n", -cero, -cero == cero);  // => -0 1
    return 0;
}
```

`<math.h>` declara las funciones matemáticas (`sqrt`, `isnan`…); `isnan` devuelve un valor distinto de cero si su argumento es NaN. El peligro práctico de NaN es que **se cuela en silencio**: un NaN en una columna de pandas, en una media o en una función de pérdida contamina todos los cálculos que lo tocan, y como cualquier comparación con NaN es falsa, un `if x > umbral` no salta nunca. Y ordenar una lista con NaN da resultados sin sentido, porque NaN rompe la regla de que dos valores siempre se pueden comparar.

## Errores típicos y cómo evitarlos

**Comparar con `==`.** Dos cálculos que «deberían» dar lo mismo por caminos distintos suelen diferir en la última cifra. Compara con una tolerancia. `math.isclose` usa por defecto una tolerancia **relativa** de 10⁻⁹, que funciona a cualquier escala; para comparar con cero, añade una tolerancia absoluta (`abs_tol`), porque ninguna tolerancia relativa sirve cerca de 0:

```python
print(math.isclose(0.1 + 0.2, 0.3))  # => True
print(math.isclose(1e-20, 0.0), math.isclose(1e-20, 0.0, abs_tol=1e-12))  # => False True
```

**Sumar muchos números.** Cada suma redondea, y los errores se acumulan. Sumar 0,1 diez veces con un bucle no da 1:

```python
total = 0.0
for _ in range(10):
    total += 0.1
print(total, math.fsum([0.1] * 10))  # => 0.9999999999999999 1.0
print(sum([0.1] * 10))  # => 1.0
```

`math.fsum` lleva la cuenta exacta de los errores y devuelve el resultado correctamente redondeado. Y desde Python 3.12, `sum()` con *floats* usa también una suma compensada (algoritmo de Neumaier), por eso da 1,0; un bucle con `+=`, `functools.reduce` o una suma en otro lenguaje, no. El orden también importa: sumar primero los números pequeños pierde menos que sumarlos al final a un total grande, donde se absorben como el 1 de `1e16 + 1`.

**Restar números casi iguales.** Es la **cancelación catastrófica**. Si dos números tienen 16 cifras significativas y coinciden en las 15 primeras, su diferencia solo tiene una cifra significativa de verdad; el resto es el ruido del redondeo, que ahora se ve:

```python
x = (1 + 1e-15) - 1
print(x)  # => 1.1102230246251565e-15
print(round(abs(x - 1e-15) / 1e-15, 2))  # => 0.11
```

Un 11 % de error relativo en una sola resta. Pasa al calcular varianzas con la fórmula «media de los cuadrados menos cuadrado de la media», al restar marcas de tiempo grandes o en geometría. La solución es reformular la operación para no restar valores casi iguales (por ejemplo, `statistics.variance` usa un algoritmo estable).

## El dinero

Con todo lo anterior, la conclusión es clara: **no guardes dinero en `float`**. 0,10 € no existe en binario; sumar miles de importes acumula errores; y un total de 59,970000000000006 en una factura es inaceptable, aunque el error sea de una billonésima de céntimo. Las opciones, de más sencilla a más general:

**Céntimos en enteros** (coma fija, como al principio del capítulo): 19,99 € se guarda como 1999. Sumar y restar es exacto. Al multiplicar por un porcentaje (IVA, descuentos), decides tú cómo redondear, y eso es bueno: las reglas de redondeo del dinero las fija la normativa o el contrato, no el hardware.

**`Decimal`** de Python: coma flotante **en base 10**, implementada en software. 0,1 sí es exacto, y la precisión y el modo de redondeo son configurables:

```python
from decimal import ROUND_HALF_UP

print(Decimal("0.1") + Decimal("0.2"))  # => 0.3
print(Decimal("19.99") * 3)  # => 59.97
print(Decimal("2.675").quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))  # => 2.68
```

Créalos siempre **desde cadenas**: `Decimal(0.1)` copia fielmente el *double* con todos sus decimales, como viste antes.

**`NUMERIC`/`DECIMAL` en la base de datos**: en PostgreSQL, `NUMERIC(12, 2)` guarda decimales exactos, y los *drivers* de Python (psycopg) lo devuelven como `Decimal`. Nunca uses `REAL` o `DOUBLE PRECISION` para importes.

Lo mismo en la API: si recibes importes en JSON como números (`19.99`), al leerlos con `json.loads` se convierten en *float*. Puedes pedir `json.loads(texto, parse_float=Decimal)`, o mejor, acordar que los importes viajen como cadenas (`"19.99"`) o en céntimos enteros; Pydantic, por ejemplo, valida `Decimal` desde cadenas sin pasar por *float*.

## Python, JavaScript y los números grandes en JSON

El `float` de Python es un *binary64* de la CPU: CPython guarda el `double` de C tal cual dentro del objeto, y cada operación es una instrucción de coma flotante del procesador (si has leído *Python por dentro*, capítulo 5). En JavaScript, `number` es también *binary64*, pero con una diferencia enorme: **es el único tipo numérico** (aparte de `BigInt`). Los enteros de JavaScript son *doubles*, exactos solo hasta 2⁵³ − 1, el valor de `Number.MAX_SAFE_INTEGER` (*JavaScript por dentro*, capítulo 3).

Esto tiene una consecuencia muy concreta. JSON no limita el tamaño de los números, y Python serializa enteros de cualquier tamaño, pero un cliente en JavaScript que reciba `{"id": 9007199254740993}` lo leerá como 9007199254740992: otro identificador. Python solo sufre lo mismo si el número llega con decimales:

```python
import json

print(json.loads('{"id": 9007199254740993}'))  # => {'id': 9007199254740993}
print(json.loads('{"id": 9007199254740993.0}'))  # => {'id': 9007199254740992.0}
```

Por eso APIs con identificadores de 64 bits (los de X/Twitter o muchos sistemas con *snowflake IDs*) los envían también como cadenas. Si tu API en FastAPI devuelve claves `BIGINT` que pueden superar 2⁵³ y la consume un *frontend* en JavaScript, haz lo mismo.

## Resumen

- La coma flotante guarda cifras significativas y un exponente: precisión relativa constante, absoluta variable.
- IEEE 754 *binary64* (`double`, `float` de Python, `number` de JavaScript): 1 bit de signo, 11 de exponente con sesgo 1023 y 52 de mantisa con un 1 implícito (53 bits de precisión, unas 15–17 cifras).
- Solo las fracciones con denominador potencia de 2 son exactas: 0,1 no lo es, y por eso `0.1 + 0.2 != 0.3`.
- Cada operación se redondea correctamente, con empates al par. El épsilon es 2⁻⁵²; la ulp crece con el número; por encima de 2⁵³ no todos los enteros existen.
- Valores especiales: ±0, ±∞, NaN (que no es igual a nada, ni a sí mismo) y subnormales.
- Compara con `math.isclose`, suma con `math.fsum` (o `sum` desde 3.12) y evita restar números casi iguales.
- Dinero: céntimos en enteros, `Decimal` creado desde cadenas o `NUMERIC` en la base de datos. Nunca `float`.
- Enteros mayores que 2⁵³ en JSON: envíalos como cadenas si los lee JavaScript.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Cuáles de estos números son exactos en <code>binary64</code>: 0,75; 0,3; 1/1024; 2⁶⁰ + 1? Razónalo y compruébalo.</summary>

0,75 = 3/4 y 1/1024 = 2⁻¹⁰ tienen como denominador una potencia de 2: son exactos. 0,3 = 3/10 tiene un 5 en el denominador: no lo es. 2⁶⁰ + 1 es un entero, pero necesita 61 bits significativos y solo hay 53: se redondea a 2⁶⁰. `Decimal` lo comprueba, porque muestra el valor exacto guardado:

```python
print(Decimal(0.75) == Decimal("0.75"), Decimal(0.3) == Decimal("0.3"))  # => True False
print(Decimal(1 / 1024) == Decimal(1) / 1024, int(float(2**60 + 1)) == 2**60 + 1)  # => True False
```

`Decimal(x)` es el valor exacto del *double*; se compara con el decimal que querías guardar.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe una función que reciba un <code>float</code> y devuelva su exponente real (sin sesgo) y su mantisa como fracción entre 1 y 2, usando <code>struct</code>. Pruébala con 10,0.</summary>

Se reutiliza `campos`: el exponente real es el guardado menos 1023, y la mantisa es 1 (el bit implícito) más los 52 bits divididos por 2⁵²:

```python
def descompone(x):
    signo, exp, mant = campos(x)
    return (-1) ** signo, exp - 1023, 1 + mant / 2**52

print(descompone(10.0))  # => (1, 3, 1.25)
print(descompone(-0.375))  # => (-1, -2, 1.5)
```

10 = 1,25 × 2³ y −0,375 = −1,5 × 2⁻². No funciona con 0, subnormales, infinitos ni NaN, que usan los exponentes reservados. `math.frexp` hace algo parecido, pero con la mantisa entre 0,5 y 1.
</details>

<details class="ej" markdown="1">
<summary>3. Un informe suma con <code>float</code> los importes de un millón de pedidos y el total no cuadra por unos céntimos con el de la base de datos, que usa <code>NUMERIC</code>. ¿Por qué pasa y cómo lo arreglas sin cambiar la base de datos?</summary>

Cada importe convertido a *float* ya lleva un pequeño error de representación (casi ninguno es exacto en binario), y cada una del millón de sumas añade un redondeo. Además, a medida que el total crece, su ulp crece, y los importes pequeños se suman con menos precisión. La base de datos, con `NUMERIC`, suma en decimal exacto. Los errores individuales son minúsculos, pero un millón de ellos pueden llegar a céntimos.

La solución es no pasar nunca por *float*: lee los importes como `Decimal` (psycopg ya lo hace con `NUMERIC`) y súmalos así, o conviértelos a céntimos enteros. Si el informe lo calcula una herramienta que solo tiene *float*, pide la suma a la base de datos (`SELECT sum(importe)`) en lugar de sumar en el cliente. `math.fsum` reduciría el error de las sumas, pero no el de representación de cada importe.
</details>
