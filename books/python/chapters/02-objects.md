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

### Objetos de tamaño fijo y variable

Hay dos familias de objetos. Los de **tamaño fijo** (un `float`, una instancia de tu clase) ocupan siempre lo mismo. Los de **tamaño variable** (una tupla, un `int`, un `bytes`) añaden a la cabecera un tercer campo, `ob_size`, con el número de elementos, y detrás van los elementos. En C, el primero es `PyObject` y el segundo, `PyVarObject`. Cada tipo declara las dos medidas: `__basicsize__` (la parte fija) y `__itemsize__` (lo que ocupa cada elemento).

```python
import sys

print(object.__basicsize__)  # => 16
print(tuple.__itemsize__)  # => 8
print(int.__itemsize__)  # => 4
print(sys.getsizeof((1, 2, 3)) - sys.getsizeof(()))  # => 24
```

Una tupla añade 8 bytes por elemento: un puntero a cada uno. Un `int` añade 4 bytes por "dígito" interno (capítulo 5). Y `object()` a secas ocupa 16 bytes: la cabecera y nada más.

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

CPython crea al arrancar una caché de **enteros pequeños** y la reutiliza siempre, porque se usan muchísimo (índices, contadores…). Hasta la 3.14 va del **-5 al 256**; en la 3.15 el límite superior ha subido a **1024** (en mis pruebas con la 3.15.2, `int("1024") is int("1024")` da `True` y con 1025 da `False`). Pedir un `256` te da siempre el mismo objeto. Un `100000` creado en tiempo de ejecución es un objeto nuevo cada vez. Que el rango haya cambiado de una versión a otra es la mejor prueba de que no debes depender de él.

Y para complicarlo más, el compilador puede reutilizar constantes iguales dentro del mismo bloque de código, así que `a = 100000; b = 100000; a is b` puede dar `True` en un script y `False` en la consola. **Nada de esto es una garantía del lenguaje.** Por eso la regla es firme: nunca uses `is` para comparar números ni cadenas.

## Inmortales

Desde Python 3.12 (PEP 683), algunos objetos son **inmortales**: `None`, `True`, `False`, los enteros pequeños y otros objetos básicos. Su contador de referencias está fijado en un valor especial y nunca se destruyen.

Ojo, porque la ventaja no es ahorrar trabajo: `Py_INCREF` sigue ejecutándose y tiene que comprobar si el objeto es inmortal antes de tocar nada (el PEP 683 lo describe como prácticamente neutro en velocidad). La ventaja es que **no se escribe en la memoria del objeto**. Eso importa en dos sitios:

- **Servidores con procesos hijos** (Gunicorn o Uvicorn con varios *workers*). Tras un `fork`, padre e hijo comparten la memoria hasta que alguien escribe en ella (*copy-on-write*). Con un contador normal, solo con *usar* `None` en el hijo se escribía en su página de memoria y el sistema tenía que copiarla.
- **Varios hilos a la vez**, sobre todo en la compilación sin GIL: si mil hilos usan `None`, no se pelean por actualizar el mismo contador.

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

## Cómo encuentra Python el método de un operador

Has visto que un objeto lleva un puntero a su tipo. Ese puntero es lo que decide qué hace `a + b`. En C, cada tipo es una estructura `PyTypeObject` con una lista de **ranuras** (*slots*): punteros a las funciones que implementan cada operación. Hay una para la suma (`nb_add`), otra para la comparación (`tp_richcompare`), otra para obtener la longitud (`sq_length`/`mp_length`), otra para el hash… El bytecode `BINARY_OP (+)` no busca ningún método por nombre: mira la ranura `nb_add` del tipo de cada operando.

En los tipos de C, como `int`, la ranura apunta directamente a una función en C, y lo que ves desde Python como `int.__add__` es un envoltorio alrededor de ella. En tus clases ocurre al revés: cuando defines `__add__`, CPython rellena la ranura con una función genérica que llama a tu método.

```python
print(type(int.__add__).__name__)  # => wrapper_descriptor
```

Esto tiene una consecuencia que sorprende: el método se busca **en el tipo**, no en la instancia. Si asignas `__add__` a un objeto concreto, el operador `+` lo ignora.

### `__add__`, `NotImplemented` y `__radd__`

Para `a + b`, el algoritmo es:

1. Llama a `type(a).__add__(a, b)`.
2. Si devuelve el valor especial `NotImplemented` ("no sé sumar con eso"), prueba el **reflejado**: `type(b).__radd__(b, a)`.
3. Si también devuelve `NotImplemented`, lanza `TypeError`.

(Hay una excepción: si el tipo de `b` es subclase del de `a` y redefine el método reflejado, se prueba primero el de `b`, para que una subclase pueda tomar el control.)

```python
class Metros:
    def __init__(self, valor):
        self.valor = valor

    def __add__(self, otro):
        if isinstance(otro, Metros):
            return Metros(self.valor + otro.valor)
        if isinstance(otro, (int, float)):
            return Metros(self.valor + otro)
        return NotImplemented

    def __radd__(self, otro):
        return self.__add__(otro)

print((Metros(2) + 3).valor)  # => 5
print((3).__add__(Metros(2)))  # => NotImplemented
print((3 + Metros(2)).valor)  # => 5
print(sum([Metros(1), Metros(2)]).valor)  # => 3
```

`3 + Metros(2)` funciona porque `int.__add__` devuelve `NotImplemented` y Python prueba `Metros.__radd__`. Y `sum()` funciona por lo mismo: empieza sumando `0 + Metros(1)`. Y aquí tienes la búsqueda en el tipo:

```python
m = Metros(1)
m.__add__ = lambda otro: "soy de la instancia"
print((m + 1).valor)  # => 2
```

Tres reglas que salen de aquí:

- **Devuelve `NotImplemented`, no lances `TypeError`**, cuando no sepas operar con el otro tipo. Así le das al otro operando la oportunidad de responder. (Y no lo confundas con `NotImplementedError`, que es una excepción para métodos abstractos.)
- `==` sigue la misma idea con `__eq__`: si los dos lados devuelven `NotImplemented`, Python acaba comparando **identidades**. Por eso dos instancias de una clase sin `__eq__` solo son iguales si son el mismo objeto.
- El mensaje `unsupported operand type(s) for +: 'Metros' and 'str'` significa exactamente eso: los dos lados devolvieron `NotImplemented`.

Volverás a las ranuras en el capítulo 12, con los descriptores y la búsqueda de atributos.

## Resumen

- Todo objeto tiene identidad (`id`), tipo (`type`) y valor.
- En CPython, cada objeto empieza con un contador de referencias y un puntero a su tipo; por eso ocupan bastante más que en C.
- `is` compara identidad; `==` compara valor. Usa `is` solo con `None`, `True`, `False` y centinelas.
- La caché de enteros pequeños (-5..256 hasta la 3.14, -5..1024 en la 3.15) y la reutilización de constantes son detalles de implementación: no dependas de ellos.
- Los inmortales (3.12+) no se destruyen nunca; su ventaja es que no se escribe en su memoria, lo que ayuda tras un `fork` y con muchos hilos.
- Las funciones y las clases también son objetos.
- Los operadores se resuelven mirando las ranuras del **tipo**: `__add__`, y si devuelve `NotImplemented`, el `__radd__` del otro operando.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Qué imprime <code>[] is []</code>? ¿Y <code>() is ()</code>?</summary>

`[] is []` da `False`: cada `[]` crea una lista nueva. `() is ()` da `True` en CPython porque la tupla vacía es única (como es inmutable, no hace falta crear más). Además, `() is ()` provoca un `SyntaxWarning` (`"is" with 'tuple' literal. Did you mean "=="?`), igual que `x is 1` o `x is "hola"`: el compilador avisa cuando usas `is` con un literal **constante**, porque casi siempre es un error. Con `[] is []` no avisa (una lista no es una constante), aunque el resultado sea igual de inútil.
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

<details class="ej" markdown="1">
<summary>4. Tu clase <code>Importe</code> define <code>__eq__</code> y lanza <code>TypeError</code> si el otro objeto no es un <code>Importe</code>. Un test hace <code>Importe(5) in [None, Importe(5)]</code> y revienta. ¿Por qué? Corrígelo.</summary>

`in` sobre una lista compara con `==` elemento a elemento, y el primero es `None`: tu `__eq__` recibe `None` y lanza la excepción. Lo mismo pasaría al buscar en una lista mixta o al comparar con `== None` en código ajeno. La solución es devolver `NotImplemented`: Python prueba entonces el `__eq__` de `None`, que tampoco sabe comparar, y acaba comparando identidades, que da `False` sin error.

```python
class Importe:
    def __init__(self, centimos):
        self.centimos = centimos

    def __eq__(self, otro):
        if not isinstance(otro, Importe):
            return NotImplemented
        return self.centimos == otro.centimos

print(Importe(5) in [None, Importe(5)])  # => True
print(Importe(5) == None)  # => False
```

Cuando revises código generado por IA, este es un patrón que conviene buscar: `raise TypeError` (o `return False`) en `__eq__` y `__add__` en lugar de `return NotImplemented`.
</details>
