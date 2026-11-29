# Nombres, no cajas

Si aprendiste a programar con la imagen de "una variable es una caja donde guardas un valor", este capítulo te pide que la tires. En Python esa imagen es incorrecta y es la causa de muchísimos bugs. La imagen correcta es: **una variable es una etiqueta pegada a un objeto**.

## Asignar es pegar una etiqueta

```python
a = [1, 2, 3]
b = a
b.append(4)
print(a)  # => [1, 2, 3, 4]
```

Con la imagen de la caja, `b = a` copiaría el contenido de una caja a otra y `a` no cambiaría. Pero no hay cajas. Lo que pasa es:

1. `[1, 2, 3]` crea un objeto lista en memoria.
2. `a = ...` pega la etiqueta `a` a ese objeto.
3. `b = a` pega **otra** etiqueta, `b`, **al mismo objeto**.
4. `b.append(4)` modifica el objeto. Como `a` está pegada a él, ves el cambio por las dos.

**La asignación en Python nunca copia datos.** Solo hace que un nombre apunte a un objeto. Cuando dos nombres apuntan al mismo objeto, se dice que hay **aliasing**.

## Reasignar no es modificar

Esta es la distinción más importante del capítulo:

```python
a = [1, 2, 3]
b = a

b = b + [4]  # crea una lista NUEVA y mueve la etiqueta b
print(a)  # => [1, 2, 3]
print(b)  # => [1, 2, 3, 4]
```

- `b.append(4)` **modifica** el objeto al que apunta `b`.
- `b = b + [4]` **crea** un objeto nuevo y despega la etiqueta `b` para pegarla en él. El objeto viejo, y la etiqueta `a`, siguen igual.

Cuando leas código, pregúntate en cada línea: ¿esto cambia un objeto o mueve una etiqueta? Un `=` con un nombre suelto a la izquierda siempre mueve una etiqueta. Un método como `.append()`, `.update()` o una asignación a un elemento (`lista[0] = …`, `obj.attr = …`) modifica un objeto.

## Con inmutables no se nota

```python
x = 10
y = x
y += 1
print(x)  # => 10
```

Aquí no hay sorpresa, pero no porque `y = x` haya copiado nada. `y` y `x` apuntan al mismo `10`. Lo que pasa es que los enteros son inmutables: `y += 1` no puede modificar el `10`, así que obtiene un `11` (en CPython, el de la caché de enteros pequeños del capítulo 2; con un número grande sería un objeto nuevo) y mueve la etiqueta `y`. Con objetos inmutables, el aliasing es invisible. Con mutables (listas, diccionarios, conjuntos, la mayoría de objetos de tus clases), no.

## Paso de argumentos: ni por valor ni por referencia

Una pregunta clásica de entrevista: "¿Python pasa los argumentos por valor o por referencia?". La respuesta correcta es **ninguna de las dos**. A veces se llama *paso por asignación* o *call by sharing*: el parámetro es un nombre nuevo, local a la función, pegado al **mismo objeto** que le pasaste.

```python
def agrega(lista):
    lista.append("nuevo")  # modifica el objeto compartido

def reemplaza(lista):
    lista = ["otra"]  # mueve la etiqueta local; fuera no se entera

datos = ["a"]
agrega(datos)
print(datos)  # => ['a', 'nuevo']
reemplaza(datos)
print(datos)  # => ['a', 'nuevo']
```

- No es paso por valor: si lo fuera, `agrega` trabajaría con una copia y `datos` no cambiaría.
- No es paso por referencia: si lo fuera, `reemplaza` cambiaría también el `datos` de fuera.

Consecuencia práctica, muy común en APIs: **si una función recibe un diccionario o una lista y la modifica, el que la llamó ve el cambio**. Por eso es buena práctica que una función, o bien modifique y no devuelva nada (como `list.sort()`), o bien no modifique y devuelva algo nuevo (como `sorted()`). Mezclar las dos cosas confunde.

```python
def normaliza(usuario):
    # versión segura: no toca el original
    return {**usuario, "email": usuario["email"].lower()}

original = {"nombre": "Ana", "email": "ANA@MAIL.COM"}
limpio = normaliza(original)
print(original["email"])  # => ANA@MAIL.COM
print(limpio["email"])  # => ana@mail.com
```

## Las listas guardan referencias, no objetos

Una lista no contiene sus elementos: contiene **referencias** a ellos. Esto produce uno de los bugs más famosos de Python:

```python
tablero = [[0] * 3] * 3
tablero[0][0] = 1
print(tablero)  # => [[1, 0, 0], [1, 0, 0], [1, 0, 0]]
```

`[0] * 3` crea una lista. `[...] * 3` crea una lista con **tres referencias a esa misma lista**. Modificas una fila y "cambian" las tres, porque son la misma. La forma correcta crea una lista nueva en cada vuelta:

```python
tablero = [[0] * 3 for _ in range(3)]
tablero[0][0] = 1
print(tablero)  # => [[1, 0, 0], [0, 0, 0], [0, 0, 0]]
```

¿Y por qué `[0] * 3` sí funciona? Porque las tres referencias apuntan al mismo `0`, pero el `0` es inmutable: al hacer `fila[1] = 5` no modificas el `0`, pones otra referencia en esa posición.

## Desempaquetado y asignación múltiple

`a, b = b, a` intercambia dos variables sin variable temporal. Funciona porque primero se evalúa **todo** el lado derecho (se crea la tupla `(b, a)` con los objetos actuales) y después se reparten las etiquetas:

```python
a, b = 1, 2
a, b = b, a
print(a, b)  # => 2 1

primero, *resto = [10, 20, 30, 40]
print(primero, resto)  # => 10 [20, 30, 40]
```

Ojo con la asignación encadenada: `a = b = []` pega las dos etiquetas a **la misma** lista. Si luego haces `a.append(1)`, `b` también lo verá.

```python
a = b = []
a.append(1)
print(b)  # => [1]
```

## `del` borra nombres, no objetos

`del x` no destruye el objeto: despega la etiqueta `x`. El objeto solo se destruye cuando no le queda ninguna referencia (capítulo 7).

```python
a = [1, 2, 3]
b = a
del a
print(b)  # => [1, 2, 3]
```

`del lista[0]` es distinto: ahí sí modificas el objeto lista, quitándole una referencia a su primer elemento.

## Todo lo que pega etiquetas

El `=` no es la única forma de pegar una etiqueta. En Python, **muchas instrucciones son asignaciones disfrazadas**, y conviene reconocerlas porque todas siguen las mismas reglas: no copian nada y, si el nombre ya existía, lo mueven.

- `def f(): ...` crea un objeto función y le pega la etiqueta `f`. `class C: ...`, igual con una clase.
- `import json` crea (o recupera) el objeto módulo y le pega la etiqueta `json`; `import json as j` le pega `j`.
- `for x in datos:` pega `x` a cada elemento, uno tras otro. Al terminar, `x` sigue pegada al último.
- `with open(...) as f:` y `except Error as e:` pegan `f` y `e`.
- `(n := len(texto))`, el operador morsa (3.8+), pega `n` dentro de una expresión.
- Al llamar a una función, cada parámetro se pega a su argumento.

```python
for i in range(3):
    pass
print(i)  # => 2

def saluda():
    return "hola"

hola = saluda
print(hola.__name__)  # => saluda

if (n := len("hola")) > 3:
    print(n)  # => 4
```

Fíjate en `hola.__name__`: la función se sigue llamando `saluda`. El nombre que guarda el objeto (`__name__`) y las etiquetas que le pegas son cosas distintas. Un objeto puede tener muchas etiquetas o ninguna (los elementos de una lista no tienen nombre), y no sabe cuáles tiene.

Hay una excepción curiosa: la etiqueta de `except ... as e` **se borra sola** al salir del bloque, para evitar un ciclo de referencias entre la excepción y el marco (capítulo 7):

```python
try:
    1 / 0
except ZeroDivisionError as e:
    mensaje = str(e)
print(mensaje)  # => division by zero
print("e" in globals())  # => False
```

Si necesitas la excepción después, pégala a otro nombre dentro del bloque (`error = e`).

## Dónde viven las etiquetas

Una etiqueta no flota en el aire: vive en un **espacio de nombres**, y CPython los implementa de dos formas distintas.

- **En un módulo**, los nombres globales son las claves de un diccionario: `globals()` o `modulo.__dict__`. Pegar una etiqueta es, literalmente, `diccionario["nombre"] = objeto`.
- **En una instancia**, los atributos son también un espacio de nombres (`obj.__dict__`, aunque CPython lo guarda de forma más compacta, como verás en el capítulo 6). `obj.attr = valor` pega la etiqueta `attr` en el espacio de nombres de `obj`.
- **En una función**, las variables locales **no** están en un diccionario: el compilador decide qué nombres son locales y les asigna una posición en un array del marco. Es lo que lee `LOAD_FAST` (capítulo 1).

Esa diferencia se nota con `locals()`. Desde la 3.13 (PEP 667), dentro de una función devuelve **una instantánea nueva** en cada llamada: un diccionario construido a partir del array, que no está conectado con las variables.

```python
def foto():
    x = 1
    vista = locals()
    vista["x"] = 99  # cambia la foto, no la variable
    return x, locals() is locals()

print(foto())  # => (1, False)
```

Antes de la 3.13 el comportamiento era confuso y dependía del caso (por ejemplo, `locals()` devolvía siempre el mismo diccionario y podía "deshacer" cambios). Ahora está definido: en una función, `locals()` es solo una foto. Las herramientas que de verdad necesitan cambiar variables de una función en marcha, como un depurador, usan `frame.f_locals`, que desde la 3.13 es un objeto especial (`FrameLocalsProxy`) que escribe en el marco. Lo verás con detalle en el capítulo 10.

## Resumen

- Una variable es un nombre que apunta a un objeto. Asignar nunca copia.
- `nombre = …` mueve una etiqueta; `obj.metodo()`, `obj[i] = …` y `obj.attr = …` modifican un objeto.
- Las funciones reciben referencias a los mismos objetos: si los modifican, se nota fuera.
- Las listas guardan referencias; `[x] * n` repite la misma referencia `n` veces.
- `del` borra nombres; los objetos mueren cuando nadie los referencia.
- `def`, `class`, `import`, `for`, `with ... as`, `except ... as` y `:=` también pegan etiquetas. La de `except ... as e` se borra al salir del bloque.
- Los nombres de un módulo y los atributos viven en espacios de nombres tipo diccionario; los locales de una función, en un array del marco. Por eso, desde la 3.13, `locals()` en una función es solo una foto.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Qué imprime este código y por qué?</summary>

```python
def añade_y_reasigna(l):
    l.append(1)
    l = [99]
    l.append(2)

x = []
añade_y_reasigna(x)
print(x)  # => [1]
```

`l.append(1)` modifica la lista compartida. `l = [99]` mueve la etiqueta local a una lista nueva, y a partir de ahí todo afecta solo a esa lista nueva, que desaparece al terminar la función.
</details>

<details class="ej" markdown="1">
<summary>2. En una API recibes un diccionario de configuración y lo pasas a tres funciones. Una de ellas hace <code>config["debug"] = True</code>. ¿Qué problema puede haber y cómo lo evitas?</summary>

Las otras dos funciones, y quien te pasó el diccionario, verán `debug = True` aunque no lo esperen, porque es el mismo objeto. Soluciones: que la función trabaje con una copia (`config = dict(config)` o `{**config, "debug": True}`), o usar estructuras inmutables (por ejemplo, un `dataclass(frozen=True)` o, desde la 3.15, `frozendict`) para que sea imposible modificarlas por accidente.

Ojo con un matiz: un `frozendict` impide cambiar **qué** valores tiene, pero si uno de ellos es una lista, la lista sigue siendo modificable (lo mismo que una tupla con una lista dentro, capítulo 4). Y no es una subclase de `dict`: el código que comprueba `isinstance(config, dict)` lo rechazará; usa `collections.abc.Mapping` en esas comprobaciones.

```py
config = frozendict(debug=False, hosts=["a"])
config["debug"] = True       # TypeError
config["hosts"].append("b")  # funciona: la lista no está congelada
```
</details>

<details class="ej" markdown="1">
<summary>3. Crea una matriz 3×3 de listas vacías en la que cada celda sea una lista independiente.</summary>

```python
matriz = [[[] for _ in range(3)] for _ in range(3)]
matriz[0][0].append("x")
print(matriz[1][1])  # => []
print(matriz[0][0])  # => ['x']
```
</details>

<details class="ej" markdown="1">
<summary>4. Revisas un script generado por IA que, dentro de una función, crea variables <code>campo_0</code>, <code>campo_1</code>… con <code>locals()[f"campo_{i}"] = valor</code> y luego las lee con <code>locals()[...]</code>. Parece funcionar en una prueba. ¿Qué problema tiene?</summary>

En una función, `locals()` devuelve una foto nueva en cada llamada (3.13+): lo que escribes en una foto no está en la siguiente, así que la lectura falla con `KeyError`. Si "parecía funcionar", probablemente la prueba se hizo a nivel de módulo, donde `locals()` es el diccionario real de globales, o con una versión anterior a la 3.13. En cualquier caso, crear nombres dinámicamente es casi siempre un error de diseño: si los nombres se calculan, lo que quieres es un diccionario (o una lista).

```python
def con_locals(valores):
    for i, v in enumerate(valores):
        locals()[f"campo_{i}"] = v
    return "campo_0" in locals()

def con_dict(valores):
    campos = {f"campo_{i}": v for i, v in enumerate(valores)}
    return campos["campo_0"]

print(con_locals(["a", "b"]))  # => False
print(con_dict(["a", "b"]))  # => a
```
</details>
