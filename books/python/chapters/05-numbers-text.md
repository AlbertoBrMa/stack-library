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

Pydantic y SQLAlchemy entienden `Decimal` directamente si declaras el campo con ese tipo.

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

Si abres un fichero de texto sin indicar `encoding`, Python usa una codificación por defecto. Hasta la 3.14, esa codificación dependía de la configuración regional del sistema: UTF-8 en Linux y macOS, pero normalmente `cp1252` en Windows. El mismo código leía bien un fichero en tu portátil con Linux y mal en el servidor Windows de un cliente. **Desde Python 3.15, el modo UTF-8 está activado por defecto (PEP 686)**, así que UTF-8 es la codificación por defecto en todas partes.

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

## Resumen

- Los enteros de Python no desbordan; por dentro son arrays de dígitos de 30 bits. La conversión a texto está limitada a 4300 cifras por seguridad.
- `//` y `%` redondean hacia menos infinito, a diferencia de C, Java o JavaScript.
- Los floats son binarios (IEEE 754): 0,1 no es exacto. Compara con `math.isclose`, nunca con `==`.
- Para dinero, usa enteros en céntimos o `Decimal` creado desde texto, con redondeo explícito.
- `str` es texto Unicode y `bytes` son bytes; UTF-8 es la codificación entre ambos. Decodifica al entrar y codifica al salir.
- Indica siempre `encoding=` al abrir ficheros (aunque desde la 3.15 UTF-8 sea el valor por defecto), y normaliza a NFC el texto que vas a comparar.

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
