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

En esencia, es lo que hace `class` por debajo. La instrucción `class` hace unas cuantas cosas más que verás al final del capítulo: elige la metaclase mirando las bases, le pide el diccionario vacío con `__prepare__`, añade `__module__`, `__qualname__` y (desde la 3.13) `__firstlineno__` y `__static_attributes__`, y después de crear la clase avisa a los descriptores con `__set_name__` y a la clase padre con `__init_subclass__`.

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

Desde la clase (`Saludo.hola`), `__get__` recibe `instancia=None` y devuelve la función tal cual; por eso `Saludo.hola(s)` necesita que le pases `s` a mano. Y como el método enlazado se crea en cada acceso, `s.hola is s.hola` da `False`: son dos objetos distintos que envuelven la misma función y la misma instancia. (CPython evita crearlo cuando llamas directamente a `s.hola()`, como optimización, pero eso no cambia el comportamiento.)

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

### `__getattribute__` frente a `__getattr__`

Los dos nombres se parecen y hacen cosas muy distintas:

- `__getattribute__` es **todo el algoritmo** anterior. Se llama en **cada** acceso a un atributo. Sobrescribirlo es posible, pero cualquier `self.algo` dentro de él vuelve a llamarlo (recursión infinita si no usas `object.__getattribute__(self, ...)`) y ralentiza todos los accesos. Casi nunca es lo que quieres.
- `__getattr__` es el **plan B**: solo se llama cuando la búsqueda normal falla con `AttributeError`. Es el sitio correcto para atributos "virtuales":

```python
class Ajustes:
    def __init__(self, valores):
        self.valores = valores

    def __getattr__(self, nombre):
        try:
            return self.valores[nombre]
        except KeyError:
            raise AttributeError(nombre) from None

a = Ajustes({"puerto": 8000})
print(a.puerto, hasattr(a, "host"))  # => 8000 False
```

`self.valores` no pasa por `__getattr__` porque existe en el diccionario de la instancia. Y es importante lanzar `AttributeError` (no `KeyError`): es lo que esperan `hasattr`, `getattr(obj, n, defecto)` y `copy`. Así funcionan los objetos de configuración, los proxys y los clientes de API que generan métodos al vuelo.

### Descriptores propios

Puedes escribir tus propios descriptores. Así es como SQLAlchemy hace que `usuario.email` lea el valor de la columna y apunte el cambio al asignar (sus columnas mapeadas son descriptores de datos, `InstrumentedAttribute`). Django también usa descriptores, pero para las relaciones y los campos diferidos; sus campos normales viven en el `__dict__` de la instancia y se validan aparte, con `full_clean()`. Un descriptor que valida al asignar:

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

`__set_name__` (desde la 3.6) le dice al descriptor con qué nombre se guardó en la clase. Lo llama `type` justo después de crear la clase, una vez por cada atributo que lo tenga; sin él, `Positivo()` no sabría si está guardando el precio o el stock. El `if instancia is None: return self` hace que `Producto.precio` (desde la clase) devuelva el descriptor, que es lo que esperan la introspección y la documentación.

### `__slots__` también son descriptores

En el capítulo 6 viste que `__slots__` ahorra memoria quitando el `__dict__` de cada instancia. ¿Cómo encuentra entonces Python `p.x`? Con descriptores: por cada nombre de `__slots__`, `type` crea en la clase un **descriptor de datos** (`member_descriptor`) que sabe en qué posición fija del objeto está el valor:

```python
class Punto:
    __slots__ = ("x", "y")

p = Punto()
p.x = 1
descriptor = Punto.__dict__["x"]
print(type(descriptor).__name__, hasattr(descriptor, "__set__"))  # => member_descriptor True
print(descriptor.__get__(p, Punto))  # => 1
```

Es el paso 1 del algoritmo: un descriptor de datos en la clase. Por eso un atributo con slot no se puede "tapar" (no hay `__dict__` donde taparlo), y por eso asignar un atributo que no está en `__slots__` da `AttributeError`: no hay descriptor ni diccionario donde guardarlo.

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

C3 no siempre encuentra un orden. Si pides algo contradictorio, la clase ni siquiera llega a crearse:

```python
class Modelo:
    pass

class ModeloConFechas(Modelo):
    pass

try:
    class Pedido(Modelo, ModeloConFechas):  # Modelo antes que su hija: imposible
        pass
except TypeError as e:
    print(type(e).__name__)  # => TypeError
```

El mensaje es "*Cannot create a consistent method resolution order (MRO)*". La solución es poner las clases más específicas primero: `class Pedido(ModeloConFechas, Modelo)`, o simplemente `class Pedido(ModeloConFechas)`. Lo verás al combinar *mixins* con modelos de Pydantic o SQLAlchemy.

## Métodos especiales

Los métodos con doble guion bajo (*dunder*) son los ganchos que usa Python para las operaciones del lenguaje. Cuando escribes `len(x)`, Python llama a `type(x).__len__(x)`; `a + b` llama a `__add__`; `for` llama a `__iter__`; `with` llama a `__enter__` y `__exit__`.

```python
class Dinero:
    def __init__(self, centimos):
        self.centimos = centimos

    def __add__(self, otro):
        if not isinstance(otro, Dinero):
            return NotImplemented  # "no sé sumarme con eso"
        return Dinero(self.centimos + otro.centimos)

    def __radd__(self, otro):
        if otro == 0:  # sum() empieza sumando 0 + primer elemento
            return self
        return NotImplemented

    def __eq__(self, otro):
        if not isinstance(otro, Dinero):
            return NotImplemented
        return self.centimos == otro.centimos

    def __hash__(self):
        return hash(self.centimos)

    def __repr__(self):
        return f"Dinero({self.centimos / 100:.2f} €)"

    def __bool__(self):
        return self.centimos != 0

total = Dinero(1050) + Dinero(250)
print(total)  # => Dinero(13.00 €)
print(total == Dinero(1300))  # => True
print(bool(Dinero(0)))  # => False
print(sum([Dinero(100), Dinero(250)]))  # => Dinero(3.50 €)
print(len({Dinero(100), Dinero(100)}))  # => 1
```

Tres detalles de este ejemplo que separan una clase "que funciona en la demo" de una correcta:

- **`NotImplemented`** (no confundir con la excepción `NotImplementedError`) es un valor especial que le dice al intérprete "este operando no sabe hacerlo; prueba con el otro". Para `a + b`, Python llama a `a.__add__(b)`; si devuelve `NotImplemented`, prueba `b.__radd__(a)`; si también, lanza `TypeError`. Con `return False` o lanzando tú el error, cortas esa negociación.
- **`__radd__`** es la versión "reflejada": se usa cuando el objeto está a la derecha. `sum()` empieza con `0 + primero`, así que sin `__radd__` no podrías sumar una lista de `Dinero`.
- **`__eq__` y `__hash__` van juntos.** Si defines `__eq__` y no `__hash__`, Python pone `__hash__ = None` en la clase y los objetos dejan de poder usarse en conjuntos o como claves de diccionario. La regla (capítulo 8): objetos iguales deben tener el mismo hash. Y solo deberías definir `__hash__` si lo que usas para compararlos no cambia mientras el objeto esté dentro de un conjunto o diccionario.

Python busca estos métodos **en la clase, no en la instancia**. Asignar `obj.__len__ = …` no hace que `len(obj)` funcione. Hay dos motivos: rendimiento (el intérprete guarda punteros directos a estos métodos en la estructura del tipo) y corrección: `__repr__` y `__hash__` existen tanto en tus instancias como en la propia clase (que también es un objeto), y si `repr(Dinero)` buscara en el diccionario de `Dinero`, encontraría el método pensado para las instancias.

Usa `__repr__` siempre: es lo que ves al depurar y en los logs. Una buena regla es que devuelva algo que parezca el código para crear el objeto.

## Crear un objeto: `__new__` y `__init__`

Cuando escribes `Dinero(100)`, estás **llamando a la clase**. Como una clase es un objeto cuya clase es `type`, eso ejecuta `type.__call__`, que hace dos pasos:

1. `obj = Dinero.__new__(Dinero, 100)`: **crea** el objeto vacío. Lo hereda casi siempre de `object.__new__`, que reserva la memoria.
2. Si `obj` es una instancia de `Dinero`, llama a `obj.__init__(100)`: lo **inicializa**, rellenando atributos.

`__init__` no crea nada: recibe un objeto ya existente (`self`). Por eso no devuelve nada. Sobrescribir `__new__` solo hace falta cuando quieres controlar **qué objeto** se devuelve. Por ejemplo, para reutilizar instancias:

```python
class Moneda:
    _creadas = {}

    def __new__(cls, codigo):
        if codigo not in cls._creadas:
            cls._creadas[codigo] = super().__new__(cls)
        return cls._creadas[codigo]

    def __init__(self, codigo):
        self.codigo = codigo

print(Moneda("EUR") is Moneda("EUR"))  # => True
```

Ojo: `__init__` se ejecuta **en cada** llamada, aunque el objeto sea reutilizado. Los otros usos típicos de `__new__` son subclases de tipos inmutables (`class Codigo(str)`: el valor hay que fijarlo al crear, porque después ya no se puede cambiar) y las metaclases.

## Dataclasses

La mayoría de clases que escribes en un backend son "bolsas de datos". `@dataclass` genera el código repetitivo:

```python
from dataclasses import dataclass, field

@dataclass(frozen=True, slots=True)
class Pedido:
    id: int
    cliente: str
    etiquetas: tuple = ()

p = Pedido(1, "Ana")
print(p)  # => Pedido(id=1, cliente='Ana', etiquetas=())
print(p == Pedido(1, "Ana"))  # => True
print(hash(p) == hash(Pedido(1, "Ana")))  # => True
```

- `frozen=True`: inmutable (asignar lanza un error) y, por tanto, hashable.
- `slots=True`: usa `__slots__` (capítulo 6), así que ocupa menos y es algo más rápida.
- `etiquetas: tuple = ()`: una tupla es inmutable, así que puede ser un valor por defecto compartido sin peligro.

Para un valor por defecto **mutable** necesitas `field(default_factory=list)`, que llama a `list()` en cada objeto nuevo. Si te olvidas, la dataclass no te deja caer en la trampa del capítulo 4:

```python
from dataclasses import dataclass, field

try:
    @dataclass
    class Carrito:
        productos: list = []
except ValueError as e:
    print(e)  # => mutable default <class 'list'> for field productos is not allowed: use default_factory

@dataclass
class Carrito:
    productos: list = field(default_factory=list)

print(Carrito().productos is Carrito().productos)  # => False
```

### Cómo genera los métodos

`@dataclass` no usa magia de ejecución: **escribe código fuente**. Lee las anotaciones de la clase (en orden, incluidas las de las clases base dataclass), construye el texto de `__init__`, `__repr__`, `__eq__`… como si los hubieras tecleado tú, y lo compila con `exec`. Se nota en que esos métodos no tienen archivo:

```python
print(Pedido.__init__.__code__.co_filename)  # => <string>
```

Algunas consecuencias de este diseño:

- Los métodos generados son tan rápidos como los escritos a mano: no recorren los campos en cada llamada, porque ya están "desenrollados" en el código.
- Lo que no puede ir en el `__init__` generado va en `__post_init__`, que el `__init__` llama al final (validaciones, campos calculados).
- Un campo sin valor por defecto no puede ir detrás de uno con valor por defecto (sería un `def __init__(self, a=0, b)`, que es inválido), salvo con `kw_only=True`, que los vuelve parámetros solo con nombre (capítulo 11).
- Con `eq=True` (lo normal) y sin `frozen`, pone `__hash__ = None`, por la regla de `__eq__` y `__hash__` que viste antes.
- `slots=True` no puede añadir `__slots__` a una clase ya creada, así que crea **una clase nueva** y la devuelve en lugar de la original.

```python
from dataclasses import dataclass

@dataclass(kw_only=True)
class Alta:
    rol: str = "lector"
    email: str
    def __post_init__(self):
        self.email = self.email.lower()

print(Alta(email="Ana@Mail.com"))  # => Alta(rol='lector', email='ana@mail.com')
```

Pydantic hace algo parecido, pero además **valida y convierte** los tipos al crear el objeto, usando las mismas anotaciones, y en lugar de generar Python construye un validador en Rust (capítulo 16).

## Metaclases e `__init_subclass__`

Una **metaclase** es la clase de una clase: igual que una instancia la crea su clase, una clase la crea su metaclase (por defecto, `type`). Sirven para intervenir en la creación de clases. Es una herramienta avanzada que casi nunca necesitas escribir, pero que está detrás de Pydantic, SQLAlchemy o Django: cuando escribes `class Usuario(BaseModel):`, la metaclase de `BaseModel` (`ModelMetaclass`) lee tus anotaciones y construye el validador.

Con todo lo visto, este es el recorrido completo de una instrucción `class Hija(Base, metaclass=M):`

1. Python elige la metaclase: la indicada o la de las bases (si hay varias, la más derivada).
2. Llama a `M.__prepare__(nombre, bases)`, que devuelve el objeto donde se guardará el cuerpo (normalmente un `dict` vacío).
3. Ejecuta el cuerpo de la clase en ese objeto.
4. Llama a `M(nombre, bases, espacio)`, es decir, a `M.__new__` y `M.__init__`, como con cualquier otra clase.
5. Dentro de `type.__new__`, llama a `__set_name__` de cada atributo que lo tenga y después a `__init_subclass__` de la clase padre.

Una metaclase mínima pero real: detectar métodos definidos dos veces en el mismo cuerpo, un error que pasa desapercibido (el segundo `def` tapa al primero sin avisar) y que aparece al copiar y pegar, por ejemplo con dos tests con el mismo nombre, donde uno no se ejecuta nunca. `__prepare__` devuelve un diccionario que vigila cada asignación del cuerpo:

```python
class SinRepetidos(dict):
    def __setitem__(self, clave, valor):
        if clave in self and callable(valor) and not clave.startswith("__"):
            raise TypeError(f"{clave} está definido dos veces")
        super().__setitem__(clave, valor)

class MetaEstricta(type):
    @classmethod
    def __prepare__(mcs, nombre, bases, **kwargs):
        return SinRepetidos()

    def __new__(mcs, nombre, bases, espacio, **kwargs):
        return super().__new__(mcs, nombre, bases, dict(espacio))

class Base(metaclass=MetaEstricta):
    pass

try:
    class TestPedidos(Base):
        def test_crear(self): ...
        def test_crear(self): ...
except TypeError as e:
    print(e)  # => test_crear está definido dos veces

print(type(Base).__name__)  # => MetaEstricta
```

`TestPedidos` no declara metaclase, pero hereda la de `Base`: las metaclases se heredan, y por eso basta con heredar de `BaseModel` para que Pydantic intervenga. (Una versión de producción tendría que permitir los casos legítimos, como `@property` seguido de `@x.setter`, que redefine el mismo nombre a propósito.)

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

La regla práctica: `__init_subclass__` para reaccionar a cada subclase, `__set_name__` para que un descriptor sepa cómo se llama, un decorador de clase (como `@dataclass`) para transformar una clase concreta, y una metaclase solo cuando necesitas controlar el propio cuerpo de la clase (`__prepare__`) o el tipo de la clase.

## Resumen

- `class` ejecuta el cuerpo, guarda el resultado en un diccionario y llama a `type` para crear la clase.
- Los atributos de clase se comparten; los de instancia (asignados a `self`) son propios.
- Las funciones son descriptores: al accederlas desde una instancia devuelven un método enlazado; eso es `self`.
- Orden de búsqueda: descriptores de datos de la clase → instancia → resto de la clase → `__getattr__`.
- `__getattr__` es el plan B cuando la búsqueda falla; `__getattribute__` es la búsqueda entera.
- `__slots__` funciona con descriptores de datos (`member_descriptor`) en la clase.
- `super()` sigue el MRO del objeto, no "el padre"; si C3 no encuentra un orden, la clase no se crea.
- Los métodos especiales se buscan en la clase. Los operadores devuelven `NotImplemented` para dejar probar al otro operando; `__eq__` sin `__hash__` deja el objeto sin hash.
- `Clase(...)` llama a `__new__` (crea) y luego a `__init__` (inicializa).
- `@dataclass` genera código fuente y lo compila con `exec`; los valores por defecto mutables van con `default_factory`.
- Una metaclase controla la creación de la clase, incluido el diccionario del cuerpo (`__prepare__`); para casi todo basta `__init_subclass__`.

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

`__iter__` usa `yield`, que verás en el capítulo 14.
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
