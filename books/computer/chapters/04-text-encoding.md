# Texto: de ASCII a UTF-8

Abres un CSV que te ha mandado un cliente y donde ponía «José» pone «JosÃ©». Un nombre con un emoji pasa la validación de longitud de tu API pero revienta la columna de la base de datos. Dos cadenas que se ven idénticas, «café» y «café», no son iguales para `==`. Todos estos fallos tienen la misma raíz: el texto, para el ordenador, son números, y hay varias formas de convertir caracteres en números y números en bytes.

En este capítulo vas a ver esa historia en orden: ASCII, el caos de las páginas de códigos, Unicode y sus codificaciones (UTF-32, UTF-16 y, sobre todo, **UTF-8**, byte a byte). Con eso entenderás el *mojibake* y cómo arreglarlo, el BOM, la normalización, la diferencia entre caracteres, puntos de código y bytes, y cómo guardan el texto C, Python y JavaScript.

## Un carácter es un número

La memoria solo guarda bits, así que para guardar texto hay que acordar un número para cada carácter. El acuerdo fundacional es **ASCII** (1963): 128 caracteres numerados del 0 al 127, que caben en 7 bits. Incluye las letras inglesas, los dígitos, la puntuación y 33 caracteres de control (salto de línea, tabulador…):

```text
  0-31   controles: 9 = tabulador, 10 = salto de línea (\n),
         13 = retorno de carro (\r)
  32     espacio
  48-57  '0' a '9'
  65-90  'A' a 'Z'
  97-122 'a' a 'z'
  127    DEL
```

El diseño tiene detalles útiles: los dígitos empiezan en 48 (`ord("7") - ord("0")` da 7) y una minúscula es su mayúscula más 32, un solo bit de diferencia (capítulo 5). En Python, `ord` da el número de un carácter y `chr` el carácter de un número:

```python
print(ord("A"), ord("a"), ord("0"), ord("\n"))  # => 65 97 48 10
print(chr(72) + chr(105), ord("a") - ord("A"))  # => Hi 32
```

En C, un carácter entre comillas simples **es** un número: `'A'` vale 65, y el tipo `char` es simplemente un entero de un byte. El formato `%c` de `printf` imprime un número como carácter:

```c
#include <stdio.h>

int main(void) {
    printf("%d %c\n", 'A', 66);  // => 65 B
    return 0;
}
```

## Las páginas de códigos y el caos

ASCII solo cubre el inglés. Pero un byte tiene 8 bits, y los valores del 128 al 255 quedaban libres. Cada región los llenó a su manera, con **páginas de códigos** distintas: **ISO-8859-1** (Latin-1) puso las letras de Europa occidental (é = 233, ñ = 241); ISO-8859-5, el cirílico; Windows inventó **Windows-1252**, casi igual que Latin-1 pero que usa la zona 128–159 (que Latin-1 dedica a controles) para «€», comillas tipográficas y otros símbolos. Para el japonés o el chino hicieron falta codificaciones de varios bytes (Shift JIS, GB2312).

El problema: **un fichero no dice en qué codificación está**. El byte 233 es «é» en Latin-1, «щ» en ISO-8859-5 y media letra en Shift JIS. Si quien lee no usa la misma codificación que quien escribió, sale basura. Y no había forma de mezclar en un mismo documento, por ejemplo, griego y ruso.

```python
print("€".encode("cp1252"))  # => b'\x80'
try:
    "€".encode("latin-1")
except UnicodeEncodeError as e:
    print(e.reason)  # => ordinal not in range(256)
```

## Unicode: un número para cada carácter

**Unicode** (desde 1991) resolvió la primera mitad del problema: un único catálogo con **un número para cada carácter** de todos los sistemas de escritura, más símbolos y emojis. Ese número se llama **punto de código** y se escribe `U+` seguido del hexadecimal: «A» es U+0041, «é» es U+00E9, «€» es U+20AC y «😀» es U+1F600.

El espacio va de U+0000 a U+10FFFF: 1.114.112 puntos de código, de los que hoy hay más de 150.000 asignados. Se divide en 17 **planos** de 65.536. El plano 0, el **plano multilingüe básico** (BMP), contiene casi todos los sistemas de escritura vivos; los emojis y muchos caracteres históricos o poco frecuentes están en el plano 1 y siguientes. Los primeros 256 puntos de código coinciden con Latin-1, y los primeros 128, con ASCII.

```python
print(hex(ord("é")), hex(ord("€")), hex(ord("😀")))  # => 0xe9 0x20ac 0x1f600
print(ord("😀") >> 16)  # => 1
print("\u00e9" == "é", "\U0001F600" == "😀")  # => True True
```

`>> 16` divide entre 65.536 (capítulo 5): el número de plano. Fíjate en lo que Unicode **no** dice: cómo se guardan esos números en bytes. Un punto de código puede necesitar hasta 21 bits. De eso se encargan las **codificaciones**.

## UTF-32 y UTF-16

La codificación más sencilla es **UTF-32**: cada punto de código en 4 bytes, tal cual. Es fácil (el carácter n está en el byte 4n), pero un texto en inglés ocupa cuatro veces más que en ASCII. Casi nadie la usa para guardar o transmitir texto.

**UTF-16** usa unidades de 2 bytes. Los puntos de código del BMP (hasta U+FFFF) van en una unidad. Los demás no caben, y se parten en dos unidades, un **par sustituto** (*surrogate pair*), usando un rango del BMP reservado para eso (U+D800–U+DFFF, que no son caracteres):

```text
v     = punto de código - 0x10000        (20 bits)
alto  = 0xD800 + (10 bits altos de v)
bajo  = 0xDC00 + (10 bits bajos de v)
```

```python
v = ord("😀") - 0x10000
print(hex(0xD800 + (v >> 10)), hex(0xDC00 + (v & 0x3FF)))  # => 0xd83d 0xde00
print("😀".encode("utf-16-be").hex())  # => d83dde00
print(len("é😀".encode("utf-32-le")), len("é😀".encode("utf-16-le")))  # => 8 6
```

UTF-16 es la codificación interna de Windows, Java y JavaScript, porque se diseñaron cuando Unicode creía que 65.536 caracteres bastarían (y UTF-16 era UCS-2: siempre 2 bytes). Cuando el catálogo creció, se añadieron los sustitutos, y la consecuencia llega hasta hoy: en esos lenguajes, la «longitud» de una cadena cuenta unidades de 16 bits, no caracteres. Además, UTF-16 tiene dos órdenes de bytes posibles, `-le` y `-be` (capítulo 2).

## UTF-8 byte a byte

**UTF-8** (Ken Thompson y Rob Pike, 1992) es hoy la codificación de la web, de Linux, de macOS, de JSON y del código fuente de casi todo. Usa de 1 a 4 bytes por punto de código, según su tamaño:

```text
puntos de código      bytes
U+0000  - U+007F      0xxxxxxx
U+0080  - U+07FF      110xxxxx 10xxxxxx
U+0800  - U+FFFF      1110xxxx 10xxxxxx 10xxxxxx
U+10000 - U+10FFFF    11110xxx 10xxxxxx 10xxxxxx 10xxxxxx
```

Las `x` son los bits del punto de código, repartidos de izquierda a derecha. «é» es U+00E9 = `000 1110 1001` en 11 bits: va en dos bytes, `110 00011` y `10 101001`, es decir, `c3 a9`. Puedes programarlo en unas líneas:

```python
def utf8(c):
    cp = ord(c)
    if cp < 0x80:
        return bytes([cp])
    if cp < 0x800:
        return bytes([0xC0 | cp >> 6, 0x80 | cp & 0x3F])
    if cp < 0x10000:
        return bytes([0xE0 | cp >> 12, 0x80 | cp >> 6 & 0x3F, 0x80 | cp & 0x3F])
    return bytes([0xF0 | cp >> 18, 0x80 | cp >> 12 & 0x3F,
                  0x80 | cp >> 6 & 0x3F, 0x80 | cp & 0x3F])

print(utf8("é").hex(" "), utf8("€").hex(" "), utf8("😀").hex(" "))  # => c3 a9 e2 82 ac f0 9f 98 80
print(all(utf8(c) == c.encode() for c in "Añ€😀z\u07ff\uffff"))  # => True
```

`| ` combina bits y `& 0x3F` se queda con los 6 bits de abajo (capítulo 5). El diseño tiene propiedades excelentes:

- **Compatible con ASCII**: un texto ASCII es UTF-8 válido, byte a byte. Todo el software antiguo que trataba con ASCII (compiladores, *shells*, protocolos como HTTP) funciona con UTF-8 sin cambios.
- **Ningún byte de un carácter multibyte es ASCII**: todos tienen el bit alto a 1. Buscar `/` o `\n` en un texto UTF-8 byte a byte nunca da un falso positivo dentro de otro carácter.
- **Se autosincroniza**: los bytes de continuación empiezan siempre por `10`, y los de inicio no. Si empiezas a leer por la mitad o se corrompe un byte, saltas como mucho tres bytes hasta el siguiente inicio de carácter.
- No tiene orden de bytes, y ordenar por bytes da el orden por puntos de código.

El precio: el carácter n-ésimo ya no está en una posición fija; hay que recorrer el texto desde el principio para encontrarlo.

```python
datos = "añ😀".encode()
inicios = [i for i, b in enumerate(datos) if b & 0xC0 != 0x80]
print(datos.hex(" "), inicios)  # => 61 c3 b1 f0 9f 98 80 [0, 1, 3]
```

## *Mojibake*: reproducirlo y arreglarlo

El *mojibake* (del japonés, «caracteres transformados») es texto decodificado con una codificación distinta de la usada al codificarlo. El caso más común en España: UTF-8 leído como Windows-1252 (o Latin-1). «é» en UTF-8 son los bytes `c3 a9`; en Windows-1252, `c3` es «Ã» y `a9` es «©»:

```python
print("José".encode("utf-8").decode("cp1252"))  # => JosÃ©
print("niño".encode("utf-8").decode("cp1252"))  # => niÃ±o
```

Reconocer el patrón es media solución: si ves «Ã» seguido de otro símbolo donde debería haber una letra con tilde, es UTF-8 leído como Latin-1 o Windows-1252. Si el daño no ha ido a más, se arregla deshaciendo el error: volver a codificar con la codificación equivocada (recuperas los bytes originales) y decodificar con la buena:

```python
roto = "JosÃ©"
print(roto.encode("cp1252").decode("utf-8"))  # => José
print("é".encode().decode("cp1252").encode().decode("cp1252"))  # => ÃƒÂ©
```

La segunda línea es el *mojibake* doble: el texto roto se guardó otra vez como UTF-8 y se volvió a leer mal. Cada pasada lo empeora; hay que deshacerlas en orden (la biblioteca `ftfy` automatiza estos arreglos). El error contrario, leer como UTF-8 algo que está en Latin-1, no produce basura sino una excepción, porque `e9` suelto no es UTF-8 válido:

```python
try:
    b"caf\xe9".decode("utf-8")
except UnicodeDecodeError as e:
    print(e)  # => 'utf-8' codec can't decode byte 0xe9 in position 3: unexpected end of data
```

La regla práctica: **decodifica en la entrada, codifica en la salida, y declara siempre la codificación**. En Python, abre los ficheros con `open(ruta, encoding="utf-8")`: sin `encoding`, Python usa la codificación por defecto del sistema, que en Linux y macOS es UTF-8 pero en Windows ha sido históricamente la página de códigos local (el modo UTF-8 de Python, PEP 686, la cambia a UTF-8 por defecto desde Python 3.15). En HTTP, la cabecera `Content-Type: text/html; charset=utf-8`; en HTML, `<meta charset="utf-8">`; en la base de datos, la codificación del servidor y de la conexión.

## El BOM

El **BOM** (*byte order mark*) es el carácter U+FEFF colocado al principio de un fichero. En UTF-16 sirve para algo: según aparezca como `fe ff` o `ff fe`, indica el orden de los bytes. En UTF-8 no hace falta (no hay orden de bytes), pero algunos programas lo escriben igualmente como firma de «esto es UTF-8»: son los bytes `ef bb bf`. Excel, por ejemplo, lo usa para reconocer un CSV en UTF-8; sin él, en muchas configuraciones lo abre como Windows-1252 y aparece el *mojibake*.

El problema es el contrario: si lees un fichero con BOM como UTF-8 normal, el U+FEFF se queda pegado al principio del primer campo, es invisible y hace que `cabecera == "id"` falle. El códec `utf-8-sig` lo quita al leer (y lo pone al escribir):

```python
con_bom = b"\xef\xbb\xbfid,nombre"
print(con_bom.decode("utf-8")[0] == "\ufeff", len(con_bom.decode("utf-8")))  # => True 10
print(con_bom.decode("utf-8-sig")[:2])  # => id
```

Si generas un CSV para que alguien lo abra con Excel, escríbelo con `encoding="utf-8-sig"`; si lees ficheros de origen desconocido, lee con `utf-8-sig`, que funciona con y sin BOM.

## Normalización

Algunos caracteres se pueden escribir de dos maneras en Unicode. «é» existe como un único punto de código (U+00E9, «e con acento agudo») y también como «e» (U+0065) seguida de un **carácter combinante**, el acento agudo (U+0301), que se dibuja encima de la letra anterior. Se ven igual, pero son cadenas distintas:

```python
import unicodedata

compuesta = "é"
descompuesta = "e\u0301"
print(compuesta == descompuesta, len(compuesta), len(descompuesta))  # => False 1 2
nfc = unicodedata.normalize("NFC", descompuesta)
print(nfc == compuesta, len(unicodedata.normalize("NFD", compuesta)))  # => True 2
```

Unicode define **formas normales**: NFC compone todo lo que puede (la forma habitual en la web y en Windows) y NFD descompone (el sistema de ficheros de macOS ha usado formas descompuestas en los nombres de fichero). Si comparas, buscas o usas como clave texto que viene de fuentes distintas (un formulario web, un nombre de fichero de un Mac, un teclado de móvil), **normaliza antes**, normalmente a NFC. Si no, un usuario «José» puede registrarse dos veces o no encontrarse en una búsqueda. Las formas de compatibilidad (NFKC, NFKD) además convierten «ﬁ» en «fi» o «²» en «2»: útiles para buscar, pero pierden información.

## Caracteres, puntos de código, grafemas y bytes

«¿Cuántos caracteres tiene este texto?» tiene al menos cuatro respuestas:

- **Bytes**: lo que ocupa codificado. Depende de la codificación.
- **Unidades de código**: bytes en UTF-8, unidades de 16 bits en UTF-16. Es lo que cuenta `length` en JavaScript y Java.
- **Puntos de código**: lo que cuenta `len()` en Python.
- **Grafemas** (*grapheme clusters*): lo que una persona llama «un carácter», lo que se borra con una pulsación de retroceso.

Un grafema puede tener varios puntos de código: una letra con acento combinante, una bandera (dos «indicadores regionales»: 🇪 + 🇸) o un emoji compuesto con el **ZWJ** (*zero width joiner*, U+200D), que pega varios emojis en uno: 👩‍💻 es «mujer» + ZWJ + «portátil».

```python
for texto in ("hola", "é", "👩‍💻", "🇪🇸"):
    print(texto, len(texto), len(texto.encode()), len(texto.encode("utf-16-le")) // 2)
```

```text
hola 4 4 4
é 1 2 1
👩‍💻 3 11 5
🇪🇸 2 8 4
```

Las columnas son puntos de código (`len`), bytes en UTF-8 y unidades de UTF-16 (lo que daría `.length` en JavaScript). Ninguna da 1 para el emoji de la programadora. La biblioteca estándar de Python no segmentaba grafemas hasta la 3.15, que añade `unicodedata.iter_graphemes` (en mis pruebas con la 3.15 da 3 grafemas para `"👩‍💻🇪🇸e\u0301"`); en versiones anteriores, el paquete `regex` lo hace con `\X`:

```py
import unicodedata  # Python 3.15 o posterior
print([str(g) for g in unicodedata.iter_graphemes("👩‍💻🇪🇸e\u0301")])
```

Las consecuencias para tu trabajo:

- **Límites de longitud**: en PostgreSQL, `VARCHAR(n)` cuenta caracteres (puntos de código); un `max_length=20` de Pydantic, también. Pero muchos límites externos cuentan bytes: cabeceras HTTP, claves de Redis, campos de protocolos binarios, índices (en PostgreSQL, una entrada de un índice B-tree tiene un tamaño máximo en bytes). Un nombre de 20 caracteres con emojis puede ocupar 80 bytes.
- **MySQL**: su `utf8` histórico (`utf8mb3`) solo admite hasta 3 bytes por carácter, así que no guarda emojis. Usa `utf8mb4`.
- **Truncar** texto cortando bytes puede partir un carácter UTF-8 por la mitad (y dejar una secuencia inválida), y cortando puntos de código puede separar un acento de su letra o romper un emoji compuesto.
- **Invertir** una cadena con `[::-1]` invierte puntos de código, y con ellos los acentos combinantes y los emojis compuestos.

## Cadenas en C

C no tiene un tipo cadena. Una cadena es un **array de `char`** (bytes) terminado en un byte a cero, `'\0'`, que marca el final. `"hola"` ocupa 5 bytes: los cuatro caracteres y el terminador. `strlen` (de `<string.h>`) cuenta bytes hasta el primer `'\0'`, así que no sabe nada de caracteres:

```c
#include <stdio.h>
#include <string.h>

int main(void) {
    const char *palabra = "café";
    printf("%zu %zu\n", strlen(palabra), sizeof("café"));  // => 5 6
    printf("%02x %02x\n", (unsigned char)palabra[3], (unsigned char)palabra[4]);  // => c3 a9
    char texto[] = "hola";
    texto[2] = '\0';
    printf("%s %zu\n", texto, strlen(texto));  // => ho 2
    return 0;
}
```

`const char *palabra` es un puntero a caracteres que no se van a modificar (los punteros, en el capítulo 13; aquí basta con saber que `palabra[3]` es el cuarto byte). GCC y Clang leen el fuente como UTF-8 y guardan la cadena en UTF-8, así que «é» son dos bytes y `strlen` da 5. Al poner un `'\0'` en medio, la cadena «termina» ahí para todas las funciones de C, aunque los bytes siguientes sigan en memoria.

Consecuencias: calcular la longitud exige recorrer la cadena entera y, sobre todo, si se pierde el terminador o se escribe más allá del final del array, las funciones de C siguen leyendo o escribiendo memoria ajena: es el origen de los **desbordamientos de búfer**, la familia de vulnerabilidades más famosa de la historia (capítulos 13 y 17). También explica por qué un byte nulo dentro de un texto puede truncarlo al pasar a una biblioteca de C, y por qué PostgreSQL no admite el carácter U+0000 en columnas de texto.

## Cómo guardan el texto Python y JavaScript

Un `str` de Python es una secuencia de **puntos de código**, y por eso `len` los cuenta y `s[i]` es inmediato. Por dentro, desde Python 3.3 (PEP 393), CPython usa una representación **flexible**: mira el punto de código más alto de la cadena y elige 1, 2 o 4 bytes por carácter para toda ella. Si todo cabe en Latin-1, 1 byte; si llega al BMP, 2; si hay algún emoji, 4 (si has leído *Python por dentro*, capítulo 5, lo verás con detalle). Puedes medirlo con lo que crece una cadena al añadir caracteres:

```python
import sys

for c in "aéā😀":
    print(c, (sys.getsizeof(c * 200) - sys.getsizeof(c * 100)) // 100)
```

```text
a 1
é 1
ā 2
😀 4
```

Un solo emoji en un texto largo multiplica por cuatro su memoria (detalle de implementación de CPython). Al escribir en un fichero o en un *socket*, el `str` se codifica (normalmente en UTF-8) a `bytes`, otro tipo distinto: Python 3 separa estrictamente texto y bytes, y te obliga a decidir la codificación en la frontera.

JavaScript guarda las cadenas como secuencias de **unidades UTF-16**. `"😀".length` es 2, `"😀"[0]` es medio par sustituto, y `"😀".split("")` lo rompe; `[..."😀"]` y `for…of` recorren por puntos de código, e `Intl.Segmenter` por grafemas (*JavaScript por dentro*, capítulo 3). V8 usa además por dentro un truco parecido al de CPython: guarda en 1 byte por carácter las cadenas que caben en Latin-1. Si tu *frontend* en JavaScript y tu *backend* en Python aplican el mismo límite de longitud, no cuentan lo mismo: un emoji fuera del BMP son 2 para JavaScript y 1 para Python.

## Resumen

- Un carácter es un número. ASCII usa 7 bits; las páginas de códigos (Latin-1, Windows-1252…) usaban el octavo bit de formas incompatibles.
- Unicode asigna un **punto de código** (U+0000 a U+10FFFF, en 17 planos) a cada carácter; las codificaciones deciden los bytes.
- UTF-32: 4 bytes fijos. UTF-16: 2 o 4 bytes (pares sustitutos fuera del BMP); es la de Java, Windows y JavaScript.
- **UTF-8**: 1 a 4 bytes, compatible con ASCII, sin orden de bytes y autosincronizable. Es la codificación por defecto de casi todo.
- *Mojibake* «Ã©» = UTF-8 leído como Windows-1252; se arregla con `.encode("cp1252").decode("utf-8")`. Declara siempre la codificación.
- El BOM `ef bb bf` en UTF-8: Excel lo quiere; tu código debe tolerarlo (`utf-8-sig`).
- Normaliza (NFC) antes de comparar o usar texto como clave.
- Bytes, unidades de código, puntos de código y grafemas son longitudes distintas; los límites de una API o una base de datos pueden contar cualquiera de ellas.
- En C, una cadena es un array de bytes terminado en `'\0'`; `strlen` cuenta bytes.
- CPython guarda 1, 2 o 4 bytes por punto de código (PEP 393); JavaScript usa UTF-16.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Codifica a mano en UTF-8 la letra «ñ» (U+00F1) y comprueba el resultado. ¿Cuántos bytes ocuparía en UTF-16 y en UTF-32?</summary>

U+00F1 = 241 = `000 1111 0001` en 11 bits (está entre U+0080 y U+07FF, así que van dos bytes). Los 5 bits altos, `00011`, van tras `110`: `11000011` = `c3`. Los 6 bajos, `110001`, tras `10`: `10110001` = `b1`. En UTF-16 está en el BMP: una unidad, 2 bytes. En UTF-32, 4 bytes.

```python
print("ñ".encode().hex(" "), utf8("ñ").hex(" "))  # => c3 b1 c3 b1
print(len("ñ".encode("utf-16-le")), len("ñ".encode("utf-32-le")))  # => 2 4
```
</details>

<details class="ej" markdown="1">
<summary>2. Escribe una función que trunque un texto a un máximo de bytes en UTF-8 sin partir ningún carácter.</summary>

Codifica, corta y, si el corte cae en medio de un carácter, retrocede hasta un byte de inicio. Gracias a la autosincronización basta con mirar si el byte en la posición del corte es de continuación (`10xxxxxx`):

```python
def trunca_bytes(texto, maximo):
    datos = texto.encode()
    if len(datos) <= maximo:
        return texto
    corte = maximo
    while corte > 0 and datos[corte] & 0xC0 == 0x80:
        corte -= 1
    return datos[:corte].decode()

print(trunca_bytes("año 2026", 2), trunca_bytes("año 2026", 3))  # => a añ
print(trunca_bytes("😀😀", 5) == "😀")  # => True
```

`datos[corte]` es el primer byte que se quedaría **fuera**; si es de continuación, el carácter empieza antes y hay que retroceder. Ten en cuenta que esto respeta los puntos de código, no los grafemas: puede separar un acento combinante o romper un emoji con ZWJ. Para eso, segmenta por grafemas.
</details>

<details class="ej" markdown="1">
<summary>3. Tu API registra usuarios por correo electrónico. Un mismo usuario se ha registrado dos veces, como «josé@ejemplo.es» desde la web y desde la aplicación del móvil, y la restricción <code>UNIQUE</code> de la base de datos no lo ha impedido. ¿Qué ha podido pasar y cómo lo evitas?</summary>

Lo más probable es que las dos cadenas estén en formas normales distintas: una con «é» compuesto (U+00E9) y otra con «e» + acento combinante (U+0301). Se ven iguales, pero son cadenas distintas byte a byte, y para la base de datos son dos valores diferentes. Puede pasar también con mayúsculas y minúsculas o con espacios invisibles.

La solución es **normalizar en la entrada**, antes de validar y guardar: `unicodedata.normalize("NFC", correo)` (y, según tus reglas, `casefold()` y `strip()`). Normaliza también al buscar, para comparar siempre en la misma forma. En PostgreSQL puedes reforzarlo con una restricción que lo compruebe (`CHECK (correo IS NFC NORMALIZED)`) o con un índice único sobre `normalize(correo, NFC)`.
</details>
