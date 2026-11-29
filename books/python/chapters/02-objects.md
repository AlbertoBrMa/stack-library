# Todo es un objeto

En Python, un número, una cadena, una función, una clase o un módulo son **objetos**. No es una frase bonita: es literalmente cómo está construido CPython. Entender qué es un objeto por dentro hace que la memoria, la mutabilidad y la recolección de basura dejen de parecer magia.

## Identidad, tipo y valor

Todo objeto tiene tres cosas:

- **Identidad**: qué objeto es. No cambia nunca mientras el objeto existe. La obtienes con `id()`.
- **Tipo**: qué clase de objeto es y, por tanto, qué operaciones admite. Lo obtienes con `type()`. Tampoco cambia (salvo trucos que no deberías usar).
- **Valor**: su contenido. En algunos objetos puede cambiar (los **mutables**, como las listas); en otros no (los **inmutables**, como los enteros o las cadenas).

```python
numeros = [1, 2, 3]
print(type(numeros))  # => <class 'list'>

antes = id(numeros)
numeros.append(4)  # cambia el valor...
print(id(numeros) == antes)  # => True
```

La lista cambió de valor, pero sigue siendo **el mismo objeto**.

## Qué es un objeto en memoria

En CPython, cada objeto es un bloque de memoria que empieza con una cabecera común, definida en C como `PyObject`. En una compilación normal de 64 bits tiene dos campos:

- `ob_refcnt`: cuántas referencias apuntan a este objeto (capítulo 7).
- `ob_type`: un puntero al objeto **tipo** (por ejemplo, a `int` o a `list`).

Detrás de esa cabecera va lo específico de cada tipo: un `float` guarda un `double` de C; una lista guarda cuántos elementos tiene y un puntero a un array de punteros a sus elementos.

Por eso un número en Python ocupa mucho más que en C. Un `int` de C ocupa 4 u 8 bytes; un `int` de Python lleva cabecera, tamaño y dígitos:

```python
import sys

print(sys.getsizeof(1.5))  # => 24
print(sys.getsizeof(1) >= 28)  # => True
```

Un `float` ocupa 24 bytes: 8 del contador de referencias, 8 del puntero al tipo y 8 del `double`. Esto tiene una consecuencia práctica enorme: **una lista de un millón de números no son 8 MB**, sino 8 MB de punteros más el tamaño de cada objeto número. Por eso existen `array` y NumPy, que guardan los números "en crudo", sin envolverlos en objetos.

!!! nota "Free-threaded"
    En la compilación sin GIL (capítulo 20) la cabecera es más grande, porque el contador de referencias se divide en uno local al hilo y otro compartido. Los tamaños concretos cambian; la idea no.

## `id()` y la dirección de memoria

En CPython, `id(obj)` devuelve la dirección de memoria del objeto. Esto es un detalle de implementación: el lenguaje solo garantiza que el número es único **entre objetos que existen a la vez**.

Ese matiz importa. Cuando un objeto se destruye, su memoria se reutiliza, y un objeto nuevo puede acabar con el mismo `id`:

```py
print(id([1, 2]) == id([3, 4]))  # suele dar True
```

Aquí se crea la primera lista, se calcula su `id`, se destruye (nadie la referencia), y la segunda lista se crea en el mismo hueco. No guardes un `id()` para identificar algo más tarde: si el objeto murió, ese número no significa nada.

## `is` frente a `==`

- `a == b` pregunta: **¿tienen el mismo valor?** Llama a `a.__eq__(b)`, que cada tipo define a su manera.
- `a is b` pregunta: **¿son el mismo objeto?** Compara identidades. No se puede redefinir.

```python
a = [1, 2, 3]
b = [1, 2, 3]
c = a

print(a == b)  # => True
print(a is b)  # => False
print(a is c)  # => True
```

**Regla práctica:** usa `is` solo para comparar con *singletons*, objetos de los que existe una única instancia: `None`, `True`, `False` y valores centinela propios. Para todo lo demás, `==`.

```python
def busca(clave, datos):
    valor = datos.get(clave)
    if valor is None:  # correcto: None es único
        return "no encontrado"
    return valor

print(busca("x", {"x": 0}))  # => 0
```

Fíjate en que `if not valor:` habría sido un error aquí: `0` es "falso" y habría devuelto "no encontrado".

## La trampa de los enteros pequeños

Esto confunde a todo el mundo alguna vez:

```python
a = 256
b = 256
print(a is b)  # => True

x = int("100000")
y = int("100000")
print(x is y)  # => False
print(x == y)  # => True
```

CPython crea al arrancar los enteros del **-5 al 256** y los reutiliza siempre, porque se usan muchísimo (índices, contadores…). Pedir un `256` te da siempre el mismo objeto. Un `100000` creado en tiempo de ejecución es un objeto nuevo cada vez. (El rango exacto de esta caché ha crecido en versiones recientes: en mis pruebas con la 3.15, `int("1000")` ya devuelve siempre el mismo objeto. Otra prueba de que no debes depender de ello.)

Y para complicarlo más, el compilador puede reutilizar constantes iguales dentro del mismo bloque de código, así que `a = 100000; b = 100000; a is b` puede dar `True` en un script y `False` en la consola. **Nada de esto es una garantía del lenguaje.** Por eso la regla es firme: nunca uses `is` para comparar números ni cadenas.

## Inmortales

Desde Python 3.12 (PEP 683), algunos objetos son **inmortales**: `None`, `True`, `False`, los enteros pequeños y otros objetos básicos. Su contador de referencias está fijado en un valor especial y nunca se destruyen. Ahorra trabajo (no hay que actualizar su contador) y es clave para la versión sin GIL.

```python
import sys

print(sys.getrefcount(None) > 1_000_000)  # => True
```

No es que haya millones de referencias a `None`: es el valor marcador de "inmortal".

## Los tipos también son objetos

`int`, `list` o tu clase `Usuario` son objetos, de tipo `type`. Y las funciones son objetos de tipo `function`, con atributos que puedes consultar:

```python
def saluda():
    """Devuelve un saludo."""
    return "hola"

print(type(saluda).__name__)  # => function
print(saluda.__doc__)  # => Devuelve un saludo.
print(type(int))  # => <class 'type'>
print(type(type))  # => <class 'type'>
```

Como las funciones son objetos, puedes guardarlas en variables, meterlas en listas o pasarlas como argumentos. Es la base de los decoradores (capítulo 11) y de cosas que usas a diario en FastAPI, como pasar una función a `Depends()`.

```python
def mayusculas(s):
    return s.upper()

def invertir(s):
    return s[::-1]

transformaciones = [mayusculas, invertir]
texto = "python"
for t in transformaciones:
    texto = t(texto)
print(texto)  # => NOHTYP
```

## Resumen

- Todo objeto tiene identidad (`id`), tipo (`type`) y valor.
- En CPython, cada objeto empieza con un contador de referencias y un puntero a su tipo; por eso ocupan bastante más que en C.
- `is` compara identidad; `==` compara valor. Usa `is` solo con `None`, `True`, `False` y centinelas.
- La caché de enteros pequeños y la reutilización de constantes son detalles de implementación: no dependas de ellos.
- Las funciones y las clases también son objetos.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Qué imprime <code>[] is []</code>? ¿Y <code>() is ()</code>?</summary>

`[] is []` da `False`: cada `[]` crea una lista nueva. `() is ()` da `True` en CPython porque la tupla vacía es única (como es inmutable, no hace falta crear más). Python te avisará con un `SyntaxWarning` si escribes `is` con un literal, precisamente porque casi siempre es un error.
</details>

<details class="ej" markdown="1">
<summary>2. ¿Por qué ocupa más memoria <code>list(range(1_000_000))</code> que <code>array.array("q", range(1_000_000))</code>?</summary>

La lista guarda un millón de punteros (8 MB) y cada puntero apunta a un objeto `int` aparte, de unos 28 bytes. El `array` guarda los números directamente, 8 bytes cada uno, sin cabeceras de objeto. Compruébalo con `sys.getsizeof`, teniendo en cuenta que en la lista solo mide el array de punteros, no los enteros.

```python
import array
import sys

lista = list(range(1_000_000))
arr = array.array("q", range(1_000_000))
total_lista = sys.getsizeof(lista) + sum(sys.getsizeof(n) for n in lista)
print(total_lista > 3 * sys.getsizeof(arr))  # => True
```
</details>

<details class="ej" markdown="1">
<summary>3. Escribe una función que use un objeto centinela propio para distinguir "no me pasaron el argumento" de "me pasaron None".</summary>

```python
_FALTA = object()

def configura(timeout=_FALTA):
    if timeout is _FALTA:
        return "usar valor por defecto"
    if timeout is None:
        return "sin límite"
    return f"{timeout} s"

print(configura())  # => usar valor por defecto
print(configura(None))  # => sin límite
print(configura(5))  # => 5 s
```

`object()` crea un objeto único que nadie más puede tener, así que `is` es la comparación correcta. Desde Python 3.15 existe además el tipo integrado `sentinel` (PEP 661): `_FALTA = sentinel("_FALTA")` hace lo mismo, pero con una representación legible al imprimirlo o depurar.
</details>
