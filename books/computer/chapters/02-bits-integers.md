# Bits y números enteros

En Python escribes `edad = 42` y no piensas más. Pero en la memoria solo hay bits, y alguien decidió qué bits significan 42, cuáles −42 y qué pasa cuando un número no cabe. Esas decisiones explican fallos reales: un identificador que deja de caber en una columna `INTEGER`, un contador que pasa de 255 a 0, un −1 que aparece como 4.294.967.295 en otro lenguaje o un fichero binario que se lee «al revés».

En este capítulo vas a ver por qué los ordenadores usan binario, cómo se escriben los números en base 2 y 16, cómo se representan los enteros sin signo y con signo (el **complemento a dos**), qué pasa al desbordarlos y al cambiarlos de tamaño, y en qué orden se guardan sus bytes. Por el camino aprenderás lo justo de C para leer y ejecutar los ejemplos del resto del libro.

## Por qué binario

Un circuito representa información con voltajes, y los voltajes reales tienen ruido: varían con la temperatura, las interferencias y la fabricación de cada transistor. Distinguir diez niveles cercanos (un dígito decimal) de forma fiable, miles de millones de veces por segundo, es muy difícil. Distinguir **dos**, «bajo» y «alto», con un margen amplio entre ellos, es fácil: el ruido tendría que ser enorme para confundirlos. Dos estados encajan además con el transistor usado como interruptor (capítulo 6) y con la lógica: verdadero o falso. Por eso cada pieza de información es un **bit** (*binary digit*), 0 o 1. El binario no es más «natural» para los números; es más fiable para la física.

## Bits, bytes y palabras

Los bits se agrupan:

- Un **byte** son 8 bits: 2⁸ = 256 combinaciones. Es la unidad mínima que tiene dirección en la memoria: la dirección 1000 es un byte, la 1001 el siguiente. Para leer un bit, pides su byte y lo extraes (capítulo 5).
- Una **palabra** es el tamaño con el que la CPU trabaja de forma natural: el de sus registros. En x86-64 y ARM64 son 64 bits (8 bytes).
- Con **n bits** hay **2ⁿ** combinaciones distintas. Esta fórmula aparece en todas partes: 8 bits dan 256 valores; 16, 65.536; 32, unos 4.300 millones; 64, unos 1,8·10¹⁹.

## Bases 2, 10 y 16

En base 10, cada posición vale diez veces la anterior: 472 = 4·100 + 7·10 + 2·1. En base 2 cada posición vale **el doble**: 1, 2, 4, 8, 16… Así, `101010` en binario es 32 + 8 + 2 = 42.

De decimal a binario a mano: divide entre 2 y apunta los restos; leídos de abajo arriba, son los bits:

```text
42 / 2 = 21  resto 0   <- bit de menor peso
21 / 2 = 10  resto 1
10 / 2 =  5  resto 0
 5 / 2 =  2  resto 1
 2 / 2 =  1  resto 0
 1 / 2 =  0  resto 1   <- bit de mayor peso
                   42 = 101010
```

El binario es largo y fácil de equivocar, así que se usa la **base 16** (hexadecimal), con dígitos 0–9 y a–f (a = 10, … f = 15). **Cada dígito hexadecimal son exactamente 4 bits**: `1010 1111` es `af`, y un byte son siempre dos dígitos (`00` a `ff`). Por eso los volcados de memoria, los colores CSS y los *hashes* se escriben en hexadecimal.

Python tiene todo lo necesario para convertir. Los prefijos `0b`, `0o` y `0x` marcan binario, octal y hexadecimal:

```python
print(bin(42), oct(42), hex(42))  # => 0b101010 0o52 0x2a
print(0b101010, 0x2a, 0xff)  # => 42 42 255
print(int("101010", 2), int("ff", 16))  # => 42 255
print(format(42, "08b"), format(255, "02x"))  # => 00101010 ff
print((2**64 - 1).bit_length())  # => 64
```

`format(n, "08b")` rellena con ceros hasta 8 cifras; `bit_length()` dice cuántos bits hacen falta.

## Lo justo de C para este libro

Para ver qué hace de verdad la máquina, muchos ejemplos del libro están en **C**, el lenguaje de 1972 en el que están escritos los sistemas operativos, CPython y casi todas las bibliotecas nativas. Sus tipos son tamaños de registros y bytes de memoria, y no hay intérprete que te proteja: justo lo que necesitamos. Un programa completo:

```c
#include <stdio.h>

int main(void) {
    int edad = 42;
    printf("Tengo %d años\n", edad);  // => Tengo 42 años
    return 0;
}
```

Línea a línea:

- `#include <stdio.h>` incluye las **declaraciones** de la biblioteca de entrada y salida, donde está `printf`.
- `int main(void)` define la función `main`, por donde empieza el programa: devuelve un `int` y no recibe argumentos (`void`). El cuerpo va entre llaves; cada sentencia termina en punto y coma.
- `int edad = 42;` declara una variable: en C, cada variable tiene un **tipo fijo**, que dice cuántos bytes ocupa y cómo se interpretan.
- `printf` imprime con un **formato**: cada `%` es un hueco que se rellena con los argumentos siguientes, en orden. `\n` es el salto de línea; `printf` no lo añade solo.
- `return 0;` devuelve el código de salida al sistema operativo: 0 significa «todo bien».
- `// =>` es un comentario (todo lo que va tras `//` hasta el final de la línea). En este libro, `printf(...);  // => salida` indica la línea exacta que imprime, igual que `# =>` en Python.

C es un lenguaje **compilado**: no se ejecuta el texto, sino que un compilador (GCC o Clang) lo traduce antes a código máquina y produce un ejecutable. Si guardas el programa en `edad.c`:

```bash
gcc -std=c17 -Wall -Wextra -O0 edad.c -o edad   # compila
./edad                                         # ejecuta
```

`-std=c17` elige la versión del lenguaje, `-Wall -Wextra` activa los avisos (déjalos siempre), `-O0` desactiva las optimizaciones y `-o edad` da nombre al ejecutable. Con `clang` funciona igual; los ejemplos del libro se han compilado con los dos y con `-Werror`, que convierte cada aviso en error.

Los **formatos de `printf`** más usados: `%d` (`int`), `%u` (`unsigned`), `%x` (sin signo en hexadecimal; `%02x` rellena a dos cifras), `%ld` (`long`), `%zu` (`size_t`, lo que devuelve `sizeof`), `%c` (carácter), `%s` (cadena), `%g` (decimales) y `%p` (dirección).

Los **tipos enteros** clásicos de C son `char`, `short`, `int`, `long` y `long long`, y cada uno tiene su versión `unsigned`. El estándar de C solo fija tamaños **mínimos** (un `int` tiene al menos 16 bits, un `long` al menos 32), y el tamaño real lo decide la plataforma. Por eso existe `<stdint.h>`, con tipos de tamaño exacto: `int8_t`, `int16_t`, `int32_t`, `int64_t` y sus versiones sin signo `uint8_t`… `uint64_t`. El operador **`sizeof`** dice cuántos bytes ocupa un tipo o una variable:

```c
#include <stdint.h>
#include <stdio.h>

int main(void) {
    printf("%zu %zu %zu %zu\n", sizeof(char), sizeof(short), sizeof(int), sizeof(long));  // => 1 2 4 8
    printf("%zu %zu\n", sizeof(uint8_t), sizeof(int64_t));  // => 1 8
    return 0;
}
```

Son los tamaños de Linux y macOS en 64 bits; en Windows, `long` ocupa 4 bytes. Si un tamaño importa, usa `<stdint.h>`. Cada construcción nueva de C se explicará cuando aparezca; los punteros tienen su propio capítulo (el 13).

## Enteros sin signo

La interpretación más sencilla de n bits es como número **sin signo**: el binario de toda la vida, de 0 a 2ⁿ − 1. Un `uint8_t` va de 0 a 255; un `uint32_t`, de 0 a 4.294.967.295.

¿Qué pasa si te pasas? El registro tiene un número fijo de bits, y el bit que sobra por arriba simplemente se pierde. 255 es `11111111`; al sumarle 1 sale `1 00000000`, que en 8 bits es `00000000`. El resultado es el número **módulo 2ⁿ**, como un cuentakilómetros que vuelve a cero. En C, para los tipos sin signo esto es una **garantía del estándar**: la aritmética sin signo es siempre módulo 2ⁿ.

```c
#include <stdint.h>
#include <stdio.h>

int main(void) {
    uint8_t b = 255;
    b = b + 1;
    printf("%d\n", b);  // => 0
    unsigned int u = 0;
    u = u - 1;
    printf("%u\n", u);  // => 4294967295
    return 0;
}
```

El segundo caso es traicionero: restar 1 a 0 da el sin signo más grande. Es un bug clásico en bucles que cuentan hacia atrás con una variable sin signo, cuya condición `i >= 0` es siempre cierta.

## Enteros con signo: el complemento a dos

¿Cómo representar números negativos con bits? Se probaron tres ideas, y conviene verlas para entender por qué ganó la tercera.

**Signo y magnitud**: el bit de la izquierda es el signo y el resto, el valor. Tiene dos ceros (+0 y −0) y la suma normal falla: 1 + (−1) = `0001` + `1001` = `1010`, que sería −2.

**Complemento a uno**: el negativo se obtiene invirtiendo todos los bits. Sigue habiendo dos ceros (`0000` y `1111`) y la suma necesita un arreglo.

**Complemento a dos**: el negativo de x es «invierte todos los bits y suma 1». Con 4 bits, −1 es `1111`, −2 es `1110` y −8 es `1000`. La mejor forma de verlo es que **el bit de mayor peso vale negativo**: en 4 bits, las posiciones valen −8, 4, 2 y 1. Así, `1110` = −8 + 4 + 2 = −2.

```text
bits   sin signo   complemento a dos
0000       0             0
0001       1             1
0111       7             7      <- el mayor positivo
1000       8            -8      <- el más negativo
1001       9            -7
1110      14            -2
1111      15            -1
```

Por qué gana: **la suma es exactamente la misma que sin signo**. 1 + (−1) = `0001` + `1111` = `1 0000`; se pierde el acarreo y queda `0000`. El mismo circuito sumador (capítulo 6) sirve para con signo y sin signo, y restar es sumar el complemento a dos. Además hay un solo cero, y el signo se lee en el bit de mayor peso. Por eso todas las CPU actuales usan complemento a dos, y C23 lo ha hecho obligatorio (C17 todavía permitía las otras dos representaciones, aunque ningún compilador moderno las use).

El precio es una asimetría: con n bits, el rango va de −2ⁿ⁻¹ a 2ⁿ⁻¹ − 1. En 8 bits, de −128 a 127; en 32 bits, de −2.147.483.648 a 2.147.483.647. El más negativo no tiene opuesto: −(−128) no cabe en 8 bits.

En Python puedes ver el patrón de bits de un negativo con una **máscara** (capítulo 5): `& 0xFF` se queda con los 8 bits bajos. Y `int.from_bytes` interpreta bytes con o sin signo:

```python
print(format(-2 & 0xFF, "08b"))  # => 11111110
print((~5 + 1) & 0xFF, -5 & 0xFF)  # => 251 251
print(int.from_bytes(b"\xfe", "big"), int.from_bytes(b"\xfe", "big", signed=True))  # => 254 -2
```

Los mismos bits, `11111110`, son 254 sin signo y −2 con signo. La memoria no guarda el tipo: lo pone quien lee.

## El desbordamiento con signo

Con los enteros sin signo, pasarse del rango es módulo 2ⁿ. Con los **enteros con signo**, el estándar de C dice algo muy distinto: desbordarlos es **comportamiento indefinido** (*undefined behavior*, UB). No significa «da un número raro», sino que el estándar no impone **nada** sobre lo que hace el programa, y el compilador puede suponer que nunca ocurre y optimizar en consecuencia.

Mira esta función, que pregunta si `x + 1` es mayor que `x`:

```c
// solo-compilar
#include <limits.h>
#include <stdio.h>

int cabe_uno_mas(int x) {
    int y = x + 1;
    return y > x;
}

int main(void) {
    printf("%d\n", cabe_uno_mas(INT_MAX));
    return 0;
}
```

`INT_MAX`, de `<limits.h>`, es el `int` más grande: 2.147.483.647. Sumarle 1 desborda, y por tanto es UB; el bloque no anota su salida porque depende del compilador y de las opciones. Guardado como `ub.c`, en mi máquina:

```text
$ gcc -O0 ub.c -o ub && ./ub
0
$ gcc -O2 ub.c -o ub && ./ub
1
```

Con `-O0`, la CPU suma, el resultado da la vuelta a −2.147.483.648 y la comparación da falso. Con `-O2`, el compilador razona «el desbordamiento con signo no puede ocurrir, luego `x + 1 > x` siempre es cierto» y la función queda en `return 1`. Clang 23 hace lo mismo. El equivocado es el programa. El *sanitizer* de comportamiento indefinido añade comprobaciones que lo detectan:

```text
$ gcc -O0 -fsanitize=undefined ub.c -o ub && ./ub
ub.c:5:9: runtime error: signed integer overflow: 2147483647 + 1
cannot be represented in type 'int'
0
```

Otros lenguajes eligen otras reglas: Java y Go garantizan que el desbordamiento da la vuelta; Rust lo detecta en modo de depuración y da la vuelta en producción; en JavaScript los números son de coma flotante (capítulo 3) y pierden precisión por encima de 2⁵³.

## Cambiar de tamaño: extensión de signo y truncado

Constantemente se convierten enteros de un tamaño a otro (un byte leído de un fichero a un `int`, un `int64` de la base de datos a un `int32`). Hay dos operaciones:

**Ampliar** (de menos bits a más) debe conservar el valor. Para un sin signo, se rellena con ceros por la izquierda. Para un con signo hay que copiar el bit de signo en todos los bits nuevos: es la **extensión de signo**. −2 en 8 bits es `11111110`; en 32 bits, `11111111 11111111 11111111 11111110` (`fffffffe`), que sigue siendo −2. Si rellenaras con ceros, te saldría 254.

**Reducir** (de más bits a menos) se queda con los bits bajos y tira el resto: es el **truncado**. Si el valor cabía, no cambia; si no, el resultado es el valor módulo 2ⁿ: 300 en 8 bits es 300 − 256 = 44.

```c
#include <stdint.h>
#include <stdio.h>

int main(void) {
    int8_t pequeno = -2;
    int32_t grande = pequeno;
    printf("%d %x\n", grande, (uint32_t)grande);  // => -2 fffffffe
    uint8_t byte = 0xfe;
    int32_t ampliado = byte;
    printf("%d\n", ampliado);  // => 254
    int32_t trescientos = 300;
    printf("%d\n", (uint8_t)trescientos);  // => 44
    printf("%d\n", (int8_t)200);  // => -56
    return 0;
}
```

`(uint32_t)grande` es una **conversión explícita** (*cast*): el tipo entre paréntesis pide convertir el valor a ese tipo; convertir a sin signo es, por el estándar, módulo 2ⁿ. El último caso tiene matiz: convertir a un tipo **con signo** un valor que no cabe es, en C17, **definido por la implementación** (cada compilador debe documentar qué hace). GCC y Clang documentan que se reduce módulo 2ⁿ, de modo que 200 queda como `11001000`, que con signo es −56. No es UB, pero tampoco es portable: no cuentes con ello en código que deba funcionar con cualquier compilador.

## Python, `ctypes`, `struct` y las bases de datos

Los enteros de Python **no se desbordan**: un `int` crece todo lo que haga falta, porque internamente es una lista de «dígitos» de 30 bits (si lo has leído, *Python por dentro*, capítulo 5). `2**100` funciona sin más. Es una comodidad enorme, pero el problema aparece en la frontera: en cuanto el número sale de Python hacia algo con tamaño fijo, vuelven las reglas de este capítulo.

`ctypes` (para hablar con bibliotecas de C) convierte en silencio, con truncado módulo 2ⁿ; `struct` (para leer y escribir formatos binarios) comprueba el rango y lanza un error; `int.to_bytes` también:

```python
import ctypes
import struct

print(ctypes.c_int32(2**31).value, ctypes.c_uint8(256).value)  # => -2147483648 0
try:
    struct.pack("<i", 2**31)
except struct.error as e:
    print(e)  # => 'i' format requires -2147483648 <= number <= 2147483647
try:
    (300).to_bytes(1, "big")
except OverflowError as e:
    print(e)  # => int too big to convert
```

En `struct`, `b`, `h`, `i` y `q` son 8, 16, 32 y 64 bits con signo; en mayúscula, sin signo.

Lo mismo con las bases de datos. En PostgreSQL, `INTEGER` es un entero con signo de 32 bits (máximo 2.147.483.647). Una clave `SERIAL` (que es `INTEGER`) en una tabla con mucho volumen puede llegar a ese límite, y entonces los `INSERT` fallan. Pasar a `BIGINT` una tabla grande es una migración costosa; por eso se recomienda `BIGINT` para las claves desde el principio.

## El orden de los bytes: *endianness*

Un entero de 32 bits ocupa 4 bytes en memoria, en 4 direcciones consecutivas. ¿En qué orden? Hay dos convenios:

- **Big endian** (el extremo mayor primero): el byte más significativo va en la dirección más baja. Es como escribimos los números: 0x12345678 se guarda `12 34 56 78`.
- **Little endian** (el extremo menor primero): el byte menos significativo va primero: `78 56 34 12`.

x86-64 es *little endian*, y ARM64 también en la práctica (admite los dos modos, pero los sistemas operativos habituales usan *little endian*). *Big endian* sobrevive en algunas arquitecturas (IBM z) y en los **protocolos de red**: las cabeceras de IP, TCP y UDP van en *big endian*, que por eso se llama también **orden de red**.

```python
import sys

print(struct.pack("<I", 0x12345678).hex(" "))  # => 78 56 34 12
print(struct.pack(">I", 0x12345678).hex(" "))  # => 12 34 56 78
print(struct.pack("!H", 443).hex(" "))  # => 01 bb
print(sys.byteorder)  # => little
```

En `struct`, `<` es *little endian*, `>` *big endian* y `!` el orden de red (igual que `>`). Sin prefijo, `struct` usa el orden **y el alineamiento** de la máquina, que casi nunca es lo que quieres para un formato de fichero. En C puedes ver los bytes de un entero copiándolo byte a byte a un array con `memcpy` (de `<string.h>`):

```c
#include <stdint.h>
#include <stdio.h>
#include <string.h>

int main(void) {
    uint32_t n = 0x12345678;
    unsigned char b[4];
    memcpy(b, &n, sizeof n);
    printf("%02x %02x %02x %02x\n", b[0], b[1], b[2], b[3]);  // => 78 56 34 12
    return 0;
}
```

`unsigned char b[4]` declara un **array** de 4 bytes, y `b[0]` es el primero. `memcpy(destino, origen, n)` copia `n` bytes; el `&` delante de `n` significa «la dirección de `n`» (lo verás a fondo en el capítulo 13). La salida es la de una máquina *little endian*; en una *big endian* sería `12 34 56 78`.

Te afecta al leer o escribir **formatos binarios**: PNG y los protocolos de red son *big endian*; WAV o ZIP, *little endian*. Todo formato binario serio especifica su orden, y en tu código debes escribirlo de forma explícita (`<` o `>`). JSON o CSV no tienen este problema: escriben dígitos, no bytes.

## Resumen

- Se usa binario porque distinguir dos niveles de voltaje es fiable frente al ruido. Con n bits hay 2ⁿ combinaciones.
- Un byte son 8 bits y es la unidad con dirección; la palabra de x86-64 y ARM64 es de 64 bits. Cada dígito hexadecimal son 4 bits.
- Sin signo, n bits van de 0 a 2ⁿ − 1 y la aritmética es módulo 2ⁿ (garantizado en C).
- **Complemento a dos**: el bit de mayor peso vale −2ⁿ⁻¹. La suma es la misma que sin signo, hay un solo cero y el rango es asimétrico (−128 a 127 en 8 bits).
- En C, desbordar un entero con signo es **comportamiento indefinido**: el compilador puede suponer que no ocurre. `-fsanitize=undefined` lo detecta.
- Ampliar un con signo exige **extensión de signo**; reducir **trunca**.
- Los `int` de Python no se desbordan, pero en la frontera (`ctypes`, `struct`, `INTEGER` de 32 bits) vuelven los límites.
- x86-64 y ARM64 son *little endian*; la red es *big endian*. En formatos binarios, especifica siempre el orden.
- En C: `#include`, `main`, `printf`, `<stdint.h>` y `sizeof`.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Cuánto vale <code>10000001</code> como entero sin signo de 8 bits? ¿Y en complemento a dos? ¿Cuál es su opuesto en 8 bits?</summary>

Sin signo: 128 + 1 = 129. En complemento a dos, el bit de mayor peso vale −128: −128 + 1 = −127. Su opuesto (+127) se calcula invirtiendo los bits y sumando 1: `01111110` + 1 = `01111111`, que es 127. Compruébalo en Python:

```python
print(int("10000001", 2), int.from_bytes(bytes([0b10000001]), "big", signed=True))  # => 129 -127
print(format((~0b10000001 + 1) & 0xFF, "08b"))  # => 01111111
```

Fíjate: 129 − 256 = −127. Con el bit alto a 1, el valor con signo es el sin signo menos 2ⁿ.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe una función de Python que reciba un entero y un número de bits y devuelva el valor que tendría en un entero con signo de ese tamaño en C (con GCC), sin usar <code>ctypes</code>.</summary>

Hay que hacer lo mismo que el hardware: quedarse con los n bits bajos (módulo 2ⁿ) y, si el bit de mayor peso está a 1, interpretarlo como negativo restando 2ⁿ:

```python
def a_con_signo(valor, bits):
    sin_signo = valor % (1 << bits)        # módulo 2**bits: truncado
    if sin_signo >= 1 << (bits - 1):       # bit de signo a 1
        return sin_signo - (1 << bits)
    return sin_signo

print(a_con_signo(200, 8), a_con_signo(2**31, 32), a_con_signo(-1, 16))  # => -56 -2147483648 -1
print(a_con_signo(2**31, 32) == ctypes.c_int32(2**31).value)  # => True
```

`1 << bits` es 2 elevado a `bits` (capítulo 5). El `%` de Python devuelve un resultado no negativo con divisor positivo: `-1 % 65536` es 65535, el patrón `1111…1`.
</details>

<details class="ej" markdown="1">
<summary>3. Un servicio en Go envía a tu API un identificador como entero sin signo de 32 bits en un formato binario. Tu código lo lee con <code>struct.unpack("&lt;i", datos)</code> y, para algunos clientes, el identificador sale negativo. ¿Qué pasa y cómo lo arreglas?</summary>

`i` es un entero **con signo** de 32 bits. Mientras el identificador sea menor que 2³¹, los bits significan lo mismo con y sin signo; a partir de 2.147.483.648 el bit de mayor peso está a 1 y, leído como complemento a dos, sale negativo (el valor real menos 2³²). El formato correcto es `I` (sin signo):

```python
datos = struct.pack("<I", 3_000_000_000)
print(struct.unpack("<i", datos)[0], struct.unpack("<I", datos)[0])  # => -1294967296 3000000000
```

Y en PostgreSQL no hay enteros sin signo: un `uint32` no cabe en `INTEGER`; necesitas `BIGINT`. En cada frontera entre sistemas hay que comprobar tamaño y signo en los dos lados.
</details>
