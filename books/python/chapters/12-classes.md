# Clases por dentro

Las clases de Python son mucho menos "mágicas" de lo que parecen. Una clase es un objeto con un diccionario, una instancia es otro objeto con otro diccionario, y casi todo lo demás sale de una sola regla: cómo se busca un atributo. Cuando la entiendas, `self`, `@property`, la herencia y hasta Pydantic tendrán sentido.

## Qué pasa al ejecutar `class`

Igual que `def`, `class` es una instrucción que se ejecuta. CPython hace esto:

1. Ejecuta el **cuerpo de la clase** como si fuera un bloque de código normal, guardando todo lo que se define (atributos y funciones) en un diccionario nuevo.
2. Llama a la **metaclase** (por defecto, `type`) con tres cosas: el nombre, las clases base y ese diccionario.
3. `type` crea el objeto clase y lo asigna al nombre.

Puedes crear una clase llamando a `type` directamente, sin la palabra `class`:

```python
def saluda(self):
    return f"Hola, soy {self.nombre}"

Persona = type("Persona", (), {"especie": "humana", "saluda": saluda})

p = Persona()
p.nombre = "Ana"
print(p.saluda())  # => Hola, soy Ana
print(Persona.especie)  # => humana
```

Es exactamente lo que hace `class` por debajo.

## Atributos de clase y de instancia

Hay dos diccionarios en juego:

- `Clase.__dict__`: lo definido en el cuerpo de la clase. Lo **comparten** todas las instancias.
- `obj.__dict__`: lo asignado a `self.algo`. Es **propio** de cada instancia.

```python
class Contador:
    total_creados = 0  # atributo de clase
    def __init__(self, nombre):
        self.nombre = nombre  # atributo de instancia
        Contador.total_creados += 1

a = Contador("a")
b = Contador("b")
print(a.__dict__)  # => {'nombre': 'a'}
print(Contador.total_creados)  # => 2
print(a.total_creados)  # => 2
```

`a.total_creados` funciona aunque `a` no tenga ese atributo: Python no lo encuentra en la instancia y lo busca en la clase.

Esto produce un bug clásico con atributos de clase mutables:

```python
class Carrito:
    productos = []  # ¡compartido por TODOS los carritos!
    def añade(self, p):
        self.productos.append(p)

c1 = Carrito()
c2 = Carrito()
c1.añade("pan")
print(c2.productos)  # => ['pan']
```

`self.productos.append(...)` no asigna nada a la instancia: lee `productos` (lo encuentra en la clase) y modifica esa lista compartida. Es el mismo error que el argumento por defecto mutable. Los atributos mutables por instancia se crean en `__init__`.

En cambio, **asignar** con `self.x = …` siempre escribe en el diccionario de la instancia, y a partir de ahí "tapa" al de la clase:

```python
class Config:
    debug = False

c = Config()
c.debug = True
print(c.debug, Config.debug)  # => True False
```

## Qué es `self` de verdad

Un método no es más que una función guardada en la clase. Cuando escribes `obj.metodo(5)`, Python lo convierte en `Clase.metodo(obj, 5)`. `self` no es una palabra reservada: es el nombre convencional del primer parámetro, que recibe la instancia.

```python
class Saludo:
    def hola(self, nombre):
        return f"Hola, {nombre}"

s = Saludo()
print(s.hola("Ana") == Saludo.hola(s, "Ana"))  # => True
```

¿Cómo sabe Python que tiene que meter `s` como primer argumento? Gracias a los **descriptores**.

## Descriptores: la pieza que lo explica todo

Un **descriptor** es un objeto que, guardado como atributo de una **clase**, controla qué pasa cuando accedes a ese atributo a través de una instancia. Lo hace implementando alguno de estos métodos:

- `__get__(self, instancia, propietario)`: al leer.
- `__set__(self, instancia, valor)`: al asignar.
- `__delete__(self, instancia)`: al borrar.

**Las funciones son descriptores.** Tienen un `__get__` que, cuando se accede a ellas desde una instancia, devuelve un **método enlazado** (*bound method*): un pequeño objeto que guarda la función y la instancia, y que al llamarlo mete la instancia como primer argumento.

```python
class Saludo:
    def hola(self):
        return "hola"

s = Saludo()
funcion = Saludo.__dict__["hola"]
enlazado = funcion.__get__(s, Saludo)
print(type(funcion).__name__, type(enlazado).__name__)  # => function method
print(enlazado.__self__ is s)  # => True
```

`s.hola` hace exactamente eso por dentro. Ahí está toda la "magia" de `self`.

## `@property`, `@staticmethod` y `@classmethod`

Los tres son descriptores que vienen de serie:

- `property` llama a una función cuando lees el atributo, de modo que parece un atributo pero es un cálculo. Con `.setter` controla también la asignación.
- `staticmethod` devuelve la función tal cual, sin meter `self`.
- `classmethod` mete **la clase** como primer argumento, en lugar de la instancia. Se usa mucho para constructores alternativos.

```python
class Temperatura:
    def __init__(self, celsius):
        self.celsius = celsius

    @property
    def fahrenheit(self):
        return self.celsius * 9 / 5 + 32

    @fahrenheit.setter
    def fahrenheit(self, valor):
        self.celsius = (valor - 32) * 5 / 9

    @classmethod
    def desde_fahrenheit(cls, f):
        return cls((f - 32) * 5 / 9)

    @staticmethod
    def es_valida(celsius):
        return celsius >= -273.15

t = Temperatura(100)
print(t.fahrenheit)  # => 212.0
t.fahrenheit = 32
print(t.celsius)  # => 0.0
print(Temperatura.desde_fahrenheit(212).celsius)  # => 100.0
print(Temperatura.es_valida(-300))  # => False
```

## El orden de búsqueda de un atributo

Ahora podemos dar la regla completa. Cuando escribes `obj.x`, Python (en `object.__getattribute__`) hace:

1. Busca `x` en la **clase** (y sus bases). Si lo encuentra y es un **descriptor de datos** (tiene `__set__` o `__delete__`, como `property`), llama a su `__get__` y termina.
2. Si no, busca `x` en el **diccionario de la instancia**. Si está, lo devuelve.
3. Si no, y lo encontró en la clase en el paso 1: si es un descriptor sin `__set__` (como una función), llama a su `__get__`; si es un valor normal, lo devuelve.
4. Si no está en ningún sitio, llama a `__getattr__` si la clase lo define. Si no, `AttributeError`.

Esto explica cosas que parecen raras:

- Una `property` no se puede tapar asignando en la instancia (el paso 1 va antes que el 2).
- Un método sí se puede tapar asignando en la instancia (el paso 2 va antes que el 3).

```python
class Ejemplo:
    @property
    def p(self):
        return "property"
    def m(self):
        return "método"

e = Ejemplo()
e.__dict__["p"] = "tapado"
e.__dict__["m"] = lambda: "tapado"
print(e.p)  # => property
print(e.m())  # => tapado
```

Puedes escribir tus propios descriptores. Así es como los ORM (SQLAlchemy, Django) hacen que `usuario.email` lea de una columna y valide al asignar:

```python
class Positivo:
    def __set_name__(self, propietario, nombre):
        self.nombre = "_" + nombre
    def __get__(self, instancia, propietario):
        if instancia is None:
            return self
        return getattr(instancia, self.nombre)
    def __set__(self, instancia, valor):
        if valor <= 0:
            raise ValueError("debe ser positivo")
        setattr(instancia, self.nombre, valor)

class Producto:
    precio = Positivo()
    stock = Positivo()
    def __init__(self, precio, stock):
        self.precio = precio
        self.stock = stock

p = Producto(10, 5)
try:
    p.precio = -1
except ValueError as e:
    print(e)  # => debe ser positivo
```

`__set_name__` (desde la 3.6) le dice al descriptor con qué nombre se guardó en la clase.

## Herencia y MRO

Cuando una clase hereda de otras, la búsqueda del paso 1 recorre las clases en un orden fijo: el **MRO** (*Method Resolution Order*), que puedes consultar en `Clase.__mro__`. Con herencia múltiple, Python lo calcula con el algoritmo **C3**, que garantiza dos cosas: una clase aparece antes que sus bases, y se respeta el orden en que escribiste las bases.

```python
class Base:
    def hola(self):
        return "Base"

class A(Base):
    def hola(self):
        return "A > " + super().hola()

class B(Base):
    def hola(self):
        return "B > " + super().hola()

class C(A, B):
    def hola(self):
        return "C > " + super().hola()

print([k.__name__ for k in C.__mro__])  # => ['C', 'A', 'B', 'Base', 'object']
print(C().hola())  # => C > A > B > Base
```

Fíjate: `super()` dentro de `A` llamó a `B`, no a `Base`. **`super()` no significa "mi clase padre"**, sino "la siguiente clase en el MRO del objeto real". Por eso, en jerarquías con herencia múltiple, todas las clases deben llamar a `super()` de forma cooperativa.

## Métodos especiales

Los métodos con doble guion bajo (*dunder*) son los ganchos que usa Python para las operaciones del lenguaje. Cuando escribes `len(x)`, Python llama a `type(x).__len__(x)`; `a + b` llama a `__add__`; `for` llama a `__iter__`; `with` llama a `__enter__` y `__exit__`.

```python
class Dinero:
    def __init__(self, centimos):
        self.centimos = centimos
    def __add__(self, otro):
        return Dinero(self.centimos + otro.centimos)
    def __eq__(self, otro):
        return isinstance(otro, Dinero) and self.centimos == otro.centimos
    def __repr__(self):
        return f"Dinero({self.centimos / 100:.2f} €)"
    def __bool__(self):
        return self.centimos != 0

total = Dinero(1050) + Dinero(250)
print(total)  # => Dinero(13.00 €)
print(total == Dinero(1300))  # => True
print(bool(Dinero(0)))  # => False
```

Python busca estos métodos **en la clase, no en la instancia**, por rendimiento. Asignar `obj.__len__ = …` no hace que `len(obj)` funcione.

Usa `__repr__` siempre: es lo que ves al depurar y en los logs. Una buena regla es que devuelva algo que parezca el código para crear el objeto.

## Dataclasses

La mayoría de clases que escribes en un backend son "bolsas de datos". `@dataclass` genera el código repetitivo:

```python
from dataclasses import dataclass, field

@dataclass(frozen=True, slots=True)
class Pedido:
    id: int
    cliente: str
    lineas: tuple = field(default_factory=tuple)

p = Pedido(1, "Ana")
print(p)  # => Pedido(id=1, cliente='Ana', lineas=())
print(p == Pedido(1, "Ana"))  # => True
print(hash(p) == hash(Pedido(1, "Ana")))  # => True
```

- `frozen=True`: inmutable (asignar lanza un error) y, por tanto, hashable.
- `slots=True`: usa `__slots__` (capítulo 6), así que ocupa menos y es algo más rápida.

Pydantic hace algo parecido, pero además **valida y convierte** los tipos al crear el objeto, usando las mismas anotaciones.

## Metaclases e `__init_subclass__`

Una **metaclase** es la clase de una clase: igual que una instancia la crea su clase, una clase la crea su metaclase (por defecto, `type`). Sirven para intervenir en la creación de clases. Es una herramienta avanzada que casi nunca necesitas escribir, pero que está detrás de Pydantic, SQLAlchemy o Django: cuando escribes `class Usuario(BaseModel):`, la metaclase de `BaseModel` lee tus anotaciones y construye el validador.

Para el caso más común, "hacer algo cada vez que alguien hereda de mi clase", hay una forma mucho más sencilla: `__init_subclass__`.

```python
class Plugin:
    registro = {}
    def __init_subclass__(cls, nombre, **kwargs):
        super().__init_subclass__(**kwargs)
        Plugin.registro[nombre] = cls

class ExportarCSV(Plugin, nombre="csv"):
    pass

class ExportarJSON(Plugin, nombre="json"):
    pass

print(sorted(Plugin.registro))  # => ['csv', 'json']
```

## Resumen

- `class` ejecuta el cuerpo, guarda el resultado en un diccionario y llama a `type` para crear la clase.
- Los atributos de clase se comparten; los de instancia (asignados a `self`) son propios.
- Las funciones son descriptores: al accederlas desde una instancia devuelven un método enlazado; eso es `self`.
- Orden de búsqueda: descriptores de datos de la clase → instancia → resto de la clase → `__getattr__`.
- `super()` sigue el MRO del objeto, no "el padre".
- Los métodos especiales se buscan en la clase.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué este código no imprime lo que esperas?</summary>

```py
class Usuario:
    permisos = set()

ana = Usuario()
luis = Usuario()
ana.permisos.add("admin")
print(luis.permisos)  # {'admin'}
```

`permisos` es un atributo de clase compartido; `add` modifica ese único conjunto. La solución es crearlo en `__init__`: `self.permisos = set()`.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe una clase <code>Rango</code> que funcione con <code>len()</code>, <code>in</code> y en un <code>for</code>.</summary>

```python
class Rango:
    def __init__(self, inicio, fin):
        self.inicio, self.fin = inicio, fin
    def __len__(self):
        return max(0, self.fin - self.inicio)
    def __contains__(self, x):
        return self.inicio <= x < self.fin
    def __iter__(self):
        actual = self.inicio
        while actual < self.fin:
            yield actual
            actual += 1

r = Rango(3, 6)
print(len(r), 4 in r, list(r))  # => 3 True [3, 4, 5]
```

`__iter__` usa `yield`, que verás en el siguiente capítulo.
</details>

<details class="ej" markdown="1">
<summary>3. Haz una propiedad <code>email</code> que guarde siempre el email en minúsculas y rechace valores sin <code>@</code>.</summary>

```python
class Cuenta:
    def __init__(self, email):
        self.email = email  # pasa por el setter

    @property
    def email(self):
        return self._email

    @email.setter
    def email(self, valor):
        if "@" not in valor:
            raise ValueError("email no válido")
        self._email = valor.lower()

c = Cuenta("ANA@Mail.com")
print(c.email)  # => ana@mail.com
```
</details>
