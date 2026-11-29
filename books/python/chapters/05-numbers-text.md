# Números y texto

Números y cadenas parecen lo más sencillo del lenguaje, y por eso nadie se para a estudiarlos. Pero detrás de ellos hay algunos de los bugs más caros que verás en producción: céntimos que desaparecen en una factura, un CSV que se lee con caracteres raros, un nombre con tilde que no coincide en una búsqueda. Este capítulo explica cómo los representa Python y qué hacer para que no te muerdan.

## Enteros sin límite

En C o en Java, un `int` ocupa un tamaño fijo (32 o 64 bits) y, si te pasas del máximo, el número **desborda**: da la vuelta y se vuelve negativo. En Python no existe ese problema. Los enteros tienen **precisión arbitraria**: crecen todo lo que haga falta.

```python
grande = 2 ** 100
print(grande)  # => 1267650600228229401496703205376
print(grande * grande > 10 ** 60)  # => True
```

Por dentro, CPython guarda un entero grande como un array de "dígitos" de 30 bits (en sistemas de 64 bits), igual que tú escribes un número largo con muchas cifras decimales. Por eso un entero grande ocupa más memoria y las operaciones con él son más lentas:

```python
import sys

print(sys.int_info.bits_per_digit)  # => 30
print(sys.getsizeof(1))  # => 28
print(sys.getsizeof(2 ** 100))  # => 40
```

Hay una excepción curiosa: **convertir un entero gigante a texto** (o al revés) está limitado por defecto a 4300 cifras. No es una limitación técnica, sino de seguridad: esa conversión es cuadrática, y un atacante podría enviar a tu API un número de un millón de cifras en un JSON para bloquear el servidor. Si de verdad lo necesitas, se cambia con `sys.set_int_max_str_digits()`.

```python
import sys

print(sys.get_int_max_str_digits())  # => 4300
try:
    str(10 ** 5000)
except ValueError:
    print("demasiadas cifras")  # => demasiadas cifras
```

## División entera y módulo con negativos

`//` es la **división entera** y `%` el **resto**. Con negativos, Python redondea **hacia abajo** (hacia menos infinito), no hacia cero como C, Java o JavaScript:

```python
print(7 // 2, 7 % 2)  # => 3 1
print(-7 // 2, -7 % 2)  # => -4 1
```

Python garantiza siempre que `(a // b) * b + a % b == a`, y que el resto tiene el mismo signo que el divisor. Es útil: `indice % len(lista)` siempre da una posición válida, aunque `indice` sea negativo. Pero si traduces código de otro lenguaje, aquí hay una diferencia silenciosa.

## Los floats son binarios

Esta es la línea más famosa de la programación:

```python
print(0.1 + 0.2)  # => 0.30000000000000004
print(0.1 + 0.2 == 0.3)  # => False
```

No es un bug de Python: pasa igual en JavaScript, Java, C y en tu procesador. Un `float` de Python es un número en **coma flotante binaria de 64 bits** (el estándar IEEE 754, "doble precisión"). Tiene 53 bits para las cifras significativas, que dan unas 15–17 cifras decimales de precisión.

El problema es que trabaja en **base 2**. Igual que 1/3 no se puede escribir exactamente en decimal (0,3333…), **0,1 no se puede escribir exactamente en binario**: es una secuencia infinita que se corta. Lo que se guarda es el número binario más cercano. Puedes ver el valor exacto que hay en memoria pasándolo a `Decimal`:

```python
from decimal import Decimal

print(Decimal(0.1))  # => 0.1000000000000000055511151231257827021181583404541015625
```

Cuando escribes `print(0.1)`, Python te enseña `0.1` porque muestra la representación **más corta** que, al volver a leerse, da exactamente el mismo float. Pero el valor guardado no es 0,1. Al sumar dos valores aproximados, el error asoma.

Otras consecuencias que conviene conocer:

```python
print(round(2.675, 2))  # => 2.67
print(round(2.5), round(3.5))  # => 2 4
print(float(2 ** 53) == float(2 ** 53 + 1))  # => True
```

- `round(2.675, 2)` da 2,67 y no 2,68 porque 2,675 se guarda como 2,67499999…
- `round()` usa el **redondeo del banquero**: los empates (x,5) van al número **par** más cercano. Reduce el sesgo al redondear muchos valores, pero sorprende.
- A partir de 2⁵³, los floats ya no pueden representar todos los enteros. Por eso un ID grande de una base de datos se corrompe si alguien lo convierte a float (o si viaja en un JSON que lee JavaScript, que solo tiene floats).

## Comparar floats

Nunca compares floats con `==` si vienen de cálculos. Usa una tolerancia:

```python
import math

print(math.isclose(0.1 + 0.2, 0.3))  # => True

total = 0.0
for _ in range(10):
    total += 0.1
print(total)  # => 0.9999999999999999
print(sum([0.1] * 10))  # => 1.0
```

Sumar a mano en un bucle acumula el error. `sum()`, desde Python 3.12, usa un algoritmo que compensa esos errores al sumar floats (y `math.fsum`, todavía más preciso, existe desde siempre), así que da 1,0. Pero no te confíes: el redondeo sigue ahí en cualquier otra operación. Y hay dos valores especiales: `inf` (infinito) y `nan` (*not a number*, por ejemplo, el resultado de `inf - inf`). `nan` es el único valor que **no es igual a sí mismo**, lo que puede romper comparaciones y búsquedas:

```python
nan = float("nan")
print(nan == nan)  # => False
print(math.isnan(nan))  # => True
```

## Dinero: `Decimal` o enteros

Con floats, el dinero se descuadra. Una suma de muchos importes acaba con céntimos de más o de menos, y una comparación de saldos falla. Hay dos soluciones correctas.

**1. Guardar céntimos como enteros.** Es la opción más simple y la que usan muchas pasarelas de pago (Stripe, por ejemplo, trabaja en la unidad más pequeña de la moneda). 1050 céntimos son 10,50 €. Los enteros son exactos.

**2. Usar `Decimal`.** Es aritmética **decimal** (en base 10) con la precisión que quieras. Representa 0,1 exactamente.

```python
from decimal import Decimal, ROUND_HALF_UP

precio = Decimal("19.99")
iva = Decimal("0.21")
total = precio * (1 + iva)
print(total)  # => 24.1879
print(total.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))  # => 24.19
print(Decimal("0.1") + Decimal("0.2") == Decimal("0.3"))  # => True
```

Tres reglas para usarlo bien:

- **Créalo desde texto**, no desde un float: `Decimal("0.1")`, no `Decimal(0.1)`, que copiaría el error del float (lo viste arriba).
- **Redondea explícitamente** con `quantize` y el modo de redondeo que exija tu negocio (`ROUND_HALF_UP` es el "redondeo escolar").
- **Mantenlo de punta a punta**: columna `NUMERIC` en la base de datos, `Decimal` en Python, y cuidado con el JSON. `json.loads` convierte los números con decimales a float, salvo que le digas otra cosa:

```python
import json
from decimal import Decimal

datos = json.loads('{"importe": 10.10}', parse_float=Decimal)
print(repr(datos["importe"]))  # => Decimal('10.10')
```

Pydantic y SQLAlchemy entienden `Decimal` directamente si declaras el campo con ese tipo. Ojo a la salida: Pydantic v2 serializa un `Decimal` a JSON como **cadena** (`"10.10"`), precisamente para no perder precisión. Tu frontend en JavaScript recibirá un texto, no un número, y tiene que estar preparado para ello.

```python
from decimal import Decimal
from pydantic import BaseModel

class Linea(BaseModel):
    importe: Decimal

print(Linea(importe=Decimal("10.10")).model_dump_json())  # => {"importe":"10.10"}
```

### El contexto de `Decimal`

`Decimal` no tiene precisión infinita: cada operación usa un **contexto** (por hilo, y por tarea en `asyncio`) que fija la precisión y el modo de redondeo por defecto. La precisión por defecto son 28 cifras significativas, y el redondeo por defecto es el del banquero (`ROUND_HALF_EVEN`), como el de `round()`. Por eso conviene pasar siempre `rounding=` a `quantize`:

```python
from decimal import Decimal, ROUND_HALF_UP, getcontext

print(getcontext().prec)  # => 28
print(Decimal(1) / Decimal(3))  # => 0.3333333333333333333333333333
print(Decimal("2.665").quantize(Decimal("0.01")))  # => 2.66
print(Decimal("2.665").quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))  # => 2.67
```

Y no mezcles tipos: `Decimal` se combina sin problema con `int`, pero con un `float` lanza `TypeError` (a propósito, para que el error del float no se cuele sin que te enteres):

```python
from decimal import Decimal

try:
    Decimal("19.99") * 1.21
except TypeError:
    print("Decimal y float no se mezclan")  # => Decimal y float no se mezclan
print(Decimal("19.99") * 2)  # => 39.98
```

Es un fallo típico al revisar código: alguien calcula el IVA con `precio * 1.21` sobre un `Decimal` y el endpoint revienta con un 500. La solución es `precio * Decimal("1.21")`.

## Texto: `str` es Unicode, `bytes` son bytes

Python 3 separa claramente dos tipos:

- `str`: una secuencia de **caracteres Unicode** (técnicamente, *puntos de código*). Es texto, sin pensar en cómo se guarda.
- `bytes`: una secuencia de **bytes** (números de 0 a 255). Es lo que hay de verdad en un fichero, en un socket o en una petición HTTP.

Para pasar de uno a otro hace falta una **codificación** (*encoding*): una regla que dice qué bytes corresponden a cada carácter. La que usa casi todo hoy es **UTF-8**.

```python
texto = "Año: 2026 €"
datos = texto.encode("utf-8")  # str -> bytes
print(datos)  # => b'A\xc3\xb1o: 2026 \xe2\x82\xac'
print(len(texto), len(datos))  # => 11 14
print(datos.decode("utf-8") == texto)  # => True
```

UTF-8 usa **un número variable de bytes** por carácter: 1 para los caracteres ASCII (letras inglesas, números, signos básicos), 2 para la `ñ` y las vocales con tilde, 3 para el `€` y 4 para los emoji. Por eso `len()` de un `str` y de sus `bytes` no coinciden, y por eso cortar un `bytes` por la mitad puede partir un carácter.

La regla de oro: **decodifica en cuanto el dato entra en tu programa, trabaja siempre con `str` y codifica justo antes de que salga.** Los frameworks como FastAPI ya lo hacen por ti con las peticiones y respuestas; donde más se nota es al leer ficheros y al hablar con sistemas externos.

## `bytes`, `bytearray` y `memoryview`

Cuando trabajas con datos binarios (un fichero subido, una imagen, el cuerpo de una petición, un protocolo de red), hay tres tipos que conviene distinguir:

- `bytes`: **inmutable**, como `str`. Indexarlo da un entero (`b"abc"[0]` es `97`), y cortarlo da otro `bytes`.
- `bytearray`: la versión **mutable**. Puedes cambiar bytes sueltos y añadir al final con `+=` o `extend` en tiempo amortizado constante, como una lista (capítulo 8). Es el tipo natural para ir acumulando un búfer.
- `memoryview`: una **vista** sobre la memoria de otro objeto (un `bytes`, un `bytearray`, un `array.array`…) **sin copiarla**. Cortar una vista da otra vista sobre los mismos bytes.

El problema que resuelve `memoryview` es la copia. Cortar un `bytes` copia los datos: `datos[1:]` de un millón de bytes reserva otro millón. Con una vista, el corte cuesta lo mismo sea cual sea el tamaño:

```python
import sys

grande = b"x" * 1_000_000
print(sys.getsizeof(grande[1:]) > 900_000)  # => True
print(sys.getsizeof(memoryview(grande)[1:]) < 300)  # => True
```

Y como la vista apunta a la memoria original, si el objeto de debajo es mutable, escribir en la vista lo modifica:

```python
datos = bytearray(b"hola mundo")
vista = memoryview(datos)
trozo = vista[5:]  # no copia: apunta a los mismos bytes
trozo[0] = ord("M")
print(datos)  # => bytearray(b'hola Mundo')
print(bytes(vista[:4]))  # => b'hola'
```

Dónde se usa en la práctica: en código que procesa ficheros grandes o protocolos a trozos (leer con `f.readinto(vista)` en un búfer reutilizado, enviar con `socket.send(vista[enviados:])` lo que falta sin copiar el resto), y por dentro de los servidores ASGI y de librerías como Starlette. Si lees código de red que hace `datos = datos[n:]` en un bucle sobre un `bytes` enorme, es una copia cuadrática esperando a aparecer en producción.

Una consecuencia: mientras exista una vista sobre un `bytearray`, no puedes cambiar su tamaño (daría `BufferError`), porque la vista apunta a una memoria que se movería. Libera las vistas con `vista.release()` o usándolas en un `with`.

## Errores de codificación y mojibake

Si decodificas unos bytes con una codificación distinta a la que se usó para crearlos, pasa una de dos cosas:

1. **Error**: los bytes no son válidos en esa codificación.
2. **Mojibake**: los bytes sí son válidos, pero significan otros caracteres. Es el famoso "CafÃ©" en lugar de "Café".

```python
utf8 = "Café".encode("utf-8")
print(utf8.decode("latin-1"))  # => CafÃ©

latin = "Café con leche".encode("latin-1")
try:
    latin.decode("utf-8")
except UnicodeDecodeError as e:
    print(e.reason)  # => invalid continuation byte
print(latin.decode("utf-8", errors="replace"))  # => Caf� con leche
```

Cuando veas `Ã©`, `Ã±` o `â‚¬`, ya sabes qué ha pasado: texto en UTF-8 leído como Latin-1 o como Windows-1252. El parámetro `errors` controla qué hacer con los bytes inválidos: `"strict"` (error, por defecto), `"replace"` (poner �) o `"ignore"` (descartarlos, que es peligroso porque pierdes datos sin enterarte).

## `open()` y la codificación por defecto

Si abres un fichero de texto sin indicar `encoding`, Python usa una codificación por defecto. Hasta la 3.14, esa codificación dependía de la configuración regional del sistema: UTF-8 en Linux y macOS, pero normalmente `cp1252` en Windows. El mismo código leía bien un fichero en tu portátil con Linux y mal en el servidor Windows de un cliente. **Desde Python 3.15, el modo UTF-8 está activado por defecto (PEP 686)**, así que UTF-8 es la codificación por defecto en todas partes, sea cual sea la configuración del sistema.

Tres detalles de ese cambio:

- Se puede volver al comportamiento antiguo con `PYTHONUTF8=0` o `python -X utf8=0`. Si ves eso en un `Dockerfile` o en un servicio, alguien depende de la codificación regional.
- Si de verdad quieres la codificación del sistema (por ejemplo, para leer un fichero que genera otro programa de Windows), pídela de forma explícita con `encoding="locale"` (3.10+).
- Si tu código todavía tiene que funcionar en la 3.14 o anteriores, `python -X warn_default_encoding` lanza un `EncodingWarning` en cada `open()` sin `encoding`. Es la forma rápida de encontrarlos todos.

Aun así, la recomendación sigue siendo **indicar siempre la codificación**: es explícito, funciona igual en cualquier versión y documenta lo que esperas.

```py
with open("clientes.csv", encoding="utf-8") as f:
    ...
```

Un caso habitual: los CSV exportados desde Excel suelen llevar al principio una marca invisible llamada **BOM** (`\ufeff`). Si lees con `"utf-8"`, el primer nombre de columna será `"\ufeffnombre"` en lugar de `"nombre"`, y `fila["nombre"]` fallará. La codificación `"utf-8-sig"` la elimina:

```python
datos = b"\xef\xbb\xbfnombre,edad\n"  # así empieza un CSV de Excel
print(datos.decode("utf-8").startswith("nombre"))  # => False
print(datos.decode("utf-8-sig").startswith("nombre"))  # => True
```

## Lo que ves no es lo que hay: normalización

En Unicode, algunos caracteres se pueden escribir de **varias formas**. La `é` puede ser un solo carácter (é compuesta) o dos: una `e` seguida de un acento que se combina con ella. En pantalla son idénticas. Para Python, no:

```python
import unicodedata

compuesta = "café"
combinada = "café"
print(compuesta, combinada)  # en pantalla, las dos se ven como «café»
print(compuesta == combinada, len(compuesta), len(combinada))  # => False 4 5

nfc = unicodedata.normalize("NFC", combinada)
print(nfc == compuesta)  # => True
```

Esto aparece en la vida real cuando los datos vienen de sitios distintos: macOS guarda los nombres de fichero de una forma y Windows de otra; un usuario escribe desde un móvil y otro desde un ordenador. Si comparas o usas como clave texto que escriben los usuarios (nombres, emails, búsquedas), **normalízalo a NFC al recibirlo**.

Más trampas del mismo estilo:

```python
print(len("👍🏽"), len("🇪🇸"))  # => 2 2
print("STRASSE".lower() == "straße".lower())  # => False
print("STRASSE".casefold() == "straße".casefold())  # => True
```

- Lo que una persona percibe como un carácter (un emoji con tono de piel, una bandera) pueden ser varios puntos de código. `len()` cuenta puntos de código, no "letras visibles". Ojo al limitar longitudes de campos.
- Para comparar sin mayúsculas, `casefold()` es más correcto que `lower()`: conoce reglas como que la `ß` alemana equivale a `ss`.

## t-strings: plantillas que no se convierten en texto

Las f-strings son cómodas, y por eso aparecen en sitios donde son peligrosas:

```py
cursor.execute(f"SELECT * FROM usuarios WHERE nombre = '{nombre}'")  # inyección SQL
```

El problema es de diseño: una f-string se evalúa **inmediatamente** y produce un `str`. Cuando llega a `execute`, ya no hay forma de saber qué partes escribiste tú y cuáles venían del usuario. Todo es texto.

Python 3.14 añade las **t-strings** (PEP 750). Se escriben igual, con `t` en lugar de `f`, pero **no producen un `str`**, sino un objeto `Template` que guarda por separado las partes fijas y los valores interpolados:

```python
from string.templatelib import Interpolation

nombre = "Ana'; DROP TABLE usuarios; --"
plantilla = t"SELECT * FROM usuarios WHERE nombre = {nombre}"
print(type(plantilla).__name__)  # => Template
print(plantilla.strings)  # => ('SELECT * FROM usuarios WHERE nombre = ', '')
print(plantilla.values)  # => ("Ana'; DROP TABLE usuarios; --",)
```

Al recorrer una plantilla obtienes, en orden, cadenas (las partes que escribiste) y objetos `Interpolation` (cada `{...}`, con su `value`, el texto de la `expression` y el `format_spec`). Con eso, quien recibe la plantilla decide qué hacer con cada valor. Por ejemplo, convertirla en una consulta parametrizada:

```python
from string.templatelib import Interpolation

def a_sql(plantilla):
    partes, parametros = [], []
    for item in plantilla:
        if isinstance(item, Interpolation):
            partes.append("?")
            parametros.append(item.value)
        else:
            partes.append(item)
    return "".join(partes), parametros

nombre = "Ana'; DROP TABLE usuarios; --"
sql, params = a_sql(t"SELECT * FROM usuarios WHERE nombre = {nombre}")
print(sql)  # => SELECT * FROM usuarios WHERE nombre = ?
```

O escapar HTML solo en los valores:

```python
import html
from string.templatelib import Interpolation

def a_html(plantilla):
    return "".join(
        html.escape(str(i.value)) if isinstance(i, Interpolation) else i
        for i in plantilla
    )

usuario = "<script>alert(1)</script>"
print(a_html(t"<p>Hola, {usuario}</p>"))  # => <p>Hola, &lt;script&gt;alert(1)&lt;/script&gt;</p>
```

Lo importante es lo que **no** hace: una t-string no tiene una conversión "segura" a texto por sí sola (`str(plantilla)` te da su `repr`, no el resultado). Necesita una función que la procese, y es esa función (de tu código o de una librería de base de datos o de plantillas) la que aporta la seguridad. Si un día ves código que hace `"".join(...)` con los valores sin escapar, ha vuelto a tener el problema de la f-string.

## Resumen

- Los enteros de Python no desbordan; por dentro son arrays de dígitos de 30 bits. La conversión a texto está limitada a 4300 cifras por seguridad.
- `//` y `%` redondean hacia menos infinito, a diferencia de C, Java o JavaScript.
- Los floats son binarios (IEEE 754): 0,1 no es exacto. Compara con `math.isclose`, nunca con `==`.
- Para dinero, usa enteros en céntimos o `Decimal` creado desde texto, con redondeo explícito. El contexto por defecto tiene 28 cifras y redondeo del banquero; `Decimal` y `float` no se mezclan; Pydantic lo serializa a JSON como cadena.
- `str` es texto Unicode y `bytes` son bytes; UTF-8 es la codificación entre ambos. Decodifica al entrar y codifica al salir.
- `bytes` es inmutable, `bytearray` es un búfer mutable y `memoryview` da vistas sin copiar: úsala para trocear datos binarios grandes.
- Indica siempre `encoding=` al abrir ficheros (aunque desde la 3.15 UTF-8 sea el valor por defecto), y normaliza a NFC el texto que vas a comparar.
- Las t-strings (3.14+) producen un `Template` con las partes fijas y los valores por separado, para que una función los trate (parametrizar SQL, escapar HTML) en lugar de pegarlos a ciegas como una f-string.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un carrito suma los precios <code>[19.99, 5.01, 0.10, 0.20]</code> con floats y compara el total con 25.30 para aplicar un descuento. ¿Qué puede fallar? Corrígelo.</summary>

La suma con floats puede dar 25,299999… o 25,300000…01, y la comparación con `==` (o incluso con `>=`) puede dar un resultado distinto del esperado. Con `Decimal` creado desde texto, el total es exacto:

```python
from decimal import Decimal

precios = ["19.99", "5.01", "0.10", "0.20"]
total = sum(Decimal(p) for p in precios)
print(total)  # => 25.30
print(total == Decimal("25.30"))  # => True
```

Fíjate en que los precios vienen como texto: si llegaran como floats, habría que convertirlos con `Decimal(str(precio))` para no arrastrar el error.
</details>

<details class="ej" markdown="1">
<summary>2. Un cliente te envía un CSV en el que los nombres salen como "MarÃ­a" y "PeÃ±a". ¿Qué ha pasado y cómo lo arreglas?</summary>

El fichero está en UTF-8, pero se ha leído como Latin-1 o como Windows-1252 (por ejemplo, abriéndolo sin `encoding` en un Windows con una versión anterior a la 3.15). La solución es leerlo con `encoding="utf-8"` (o `"utf-8-sig"` si viene de Excel). Si ya tienes texto estropeado guardado, a veces se puede recuperar deshaciendo el error:

```python
roto = "MarÃ­a PeÃ±a"
print(roto.encode("latin-1").decode("utf-8"))  # => María Peña
```

Esto solo funciona si el texto se estropeó exactamente así; lo correcto es arreglar la lectura.
</details>

<details class="ej" markdown="1">
<summary>3. Tu API de registro dice que el usuario "José" ya existe, pero en la base de datos solo ves un "José". ¿Qué puede estar pasando?</summary>

Seguramente hay dos "José" con formas Unicode distintas (é compuesta frente a e + acento combinado), y tu comprobación de duplicados compara sin normalizar, o la base de datos compara de una forma y tu código de otra. La solución es normalizar todo el texto de entrada a NFC (y, para nombres de usuario o emails, aplicar también `casefold()`) antes de guardarlo y antes de buscarlo:

```python
import unicodedata

def clave_usuario(nombre):
    return unicodedata.normalize("NFC", nombre).casefold()

print(clave_usuario("José") == clave_usuario("JOSÉ"))  # => True
```
</details>
