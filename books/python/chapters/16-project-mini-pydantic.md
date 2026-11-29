# Proyecto: un Pydantic de juguete

En este proyecto vas a construir una biblioteca de validación al estilo de Pydantic: declaras un modelo con anotaciones de tipo y tu biblioteca valida y convierte los datos al crear el objeto, y también al modificar sus atributos. Para hacerlo vas a usar casi todo lo de la parte III: `__init_subclass__` y descriptores (capítulo 12), anotaciones, `get_type_hints`, `get_origin`, `get_args` y `Annotated` (capítulo 13), y excepciones propias (capítulo 15).

!!! nota "Cómo hacer este proyecto"
    Hazlo **sin IA**. Las pistas de cada etapa están plegadas; ábrelas solo si te atascas. La solución completa está al final.

## Qué vas a construir

```py
from typing import Annotated

class Direccion(Modelo):
    calle: str
    cp: Annotated[str, Longitud(exacta=5)]

class Cliente(Modelo):
    nombre: Annotated[str, Longitud(minima=1)]
    edad: Annotated[int, Mayor(17)]
    email: str | None = None
    etiquetas: list[str] = []
    direccion: Direccion

c = Cliente(nombre="Ana", edad="34", direccion={"calle": "Mayor 1", "cp": "28013"})
print(c.edad)              # 34, convertido de "34" a int
print(c.direccion.cp)      # '28013', el dict se convirtió en Direccion
print(c.a_dict())          # {'nombre': 'Ana', 'edad': 34, 'email': None, 'etiquetas': [], 'direccion': {...}}

Cliente(nombre="", edad=10, direccion={"calle": "X"})
# ErrorValidacion con TRES errores, no solo el primero:
#   nombre: longitud mínima 1
#   edad: debe ser mayor que 17
#   direccion.cp: campo obligatorio

c.edad = 5                 # también valida al asignar: ErrorValidacion
```

## Las pruebas

```python
def comprobar(Modelo, ErrorValidacion, Mayor, Longitud):
    from typing import Annotated

    class Direccion(Modelo):
        calle: str
        cp: Annotated[str, Longitud(exacta=5)]

    class Cliente(Modelo):
        nombre: Annotated[str, Longitud(minima=1)]
        edad: Annotated[int, Mayor(17)]
        email: str | None = None
        etiquetas: list[str] = []
        direccion: Direccion

    # Etapa 1 y 2: campos, obligatorios, valores por defecto y conversión
    c = Cliente(nombre="Ana", edad="34", direccion={"calle": "Mayor 1", "cp": "28013"})
    assert c.edad == 34 and isinstance(c.edad, int)
    assert c.email is None and c.etiquetas == []
    otro = Cliente(nombre="Luis", edad=40, direccion=Direccion(calle="Sol 2", cp="28001"))
    otro.etiquetas.append("vip")
    assert c.etiquetas == [], "los valores por defecto mutables no se deben compartir"
    assert Cliente(nombre="Ana", edad=34.0, direccion=Direccion(calle="X", cp="28013")).edad == 34
    for malo in ({"edad": 34.5}, {"nombre": 7}, {"edad": True}):
        datos = {"nombre": "Ana", "edad": 34, "direccion": {"calle": "X", "cp": "28013"}} | malo
        try:
            Cliente(**datos)
            raise AssertionError(f"debería fallar: {malo}")
        except ErrorValidacion:
            pass

    class ClienteVip(Cliente):
        nivel: int = 1

    v = ClienteVip(nombre="Eva", edad=50, direccion={"calle": "X", "cp": "08001"})
    assert v.email is None and v.etiquetas == [] and v.nivel == 1, "los valores por defecto se heredan"

    # Etapa 3: tipos compuestos y modelos anidados
    assert isinstance(c.direccion, Direccion) and c.direccion.cp == "28013"
    c2 = Cliente(nombre="Eva", edad=30, etiquetas=("a", "b"), direccion={"calle": "X", "cp": "08001"})
    assert c2.etiquetas == ["a", "b"]

    # Etapa 4: restricciones y acumulación de errores
    try:
        Cliente(nombre="", edad=10, direccion={"calle": "X"})
        raise AssertionError("debería fallar")
    except ErrorValidacion as e:
        campos = sorted(campo for campo, _ in e.errores)
        assert campos == ["direccion.cp", "edad", "nombre"], campos
    try:
        Cliente(nombre="Ana", edad="treinta", direccion={"calle": "X", "cp": "28013"})
        raise AssertionError("debería fallar")
    except ErrorValidacion as e:
        assert e.errores[0][0] == "edad"

    # Etapa 5: validación al asignar, a_dict y repr
    try:
        c.edad = 5
        raise AssertionError("debería fallar")
    except ErrorValidacion:
        pass
    assert c.edad == 34, "un valor inválido no debe quedarse guardado"
    c.edad = "35"
    assert c.edad == 35
    assert c.a_dict()["direccion"] == {"calle": "Mayor 1", "cp": "28013"}
    assert repr(c).startswith("Cliente(nombre='Ana'")
    return "todas las pruebas superadas"
```

## Etapa 1: descubrir los campos

Crea una clase base `Modelo`. Cuando alguien herede de ella (`class Cliente(Modelo): ...`), tu clase tiene que averiguar qué campos tiene, de qué tipo es cada uno y si tiene valor por defecto.

<details class="ej" markdown="1">
<summary>Pista: ¿dónde engancho el código que se ejecuta al crear la subclase?</summary>

En `__init_subclass__(cls, **kwargs)` (capítulo 12): Python lo llama automáticamente cada vez que se define una subclase. Ahí, `typing.get_type_hints(cls, include_extras=True)` te da los tipos (con `include_extras` para no perder los `Annotated`), y `getattr(cls, nombre, _FALTA)` te dice si el campo tiene valor por defecto, buscándolo también en las clases base (el MRO del capítulo 12). No uses `cls.__dict__`, que solo ve lo definido en la propia clase y perdería los valores por defecto heredados. Guarda todo en un atributo de clase, por ejemplo `cls._campos`.
</details>

## Etapa 2: `__init__`, obligatorios, valores por defecto y conversión simple

`Modelo.__init__(self, **datos)` debe:

- Para cada campo: si viene en `datos`, validarlo y convertirlo; si no viene y tiene valor por defecto, usar el valor por defecto; si no, apuntar el error "campo obligatorio".
- Convertir tipos simples: `int("34")` funciona; `int("treinta")` debe convertirse en un error de validación, no en un `ValueError` suelto.
- Convertir **sin perder información**: `34.0` vale como `int`, pero `34.5` no (`int(34.5)` daría `34` en silencio). Un `str` solo acepta cadenas: `str(7)` o `str([1, 2])` "funcionan", y precisamente por eso no sirven para validar. Es lo que hace Pydantic en su modo flexible.
- Funcionar también con herencia: si `ClienteVip` hereda de `Cliente`, hereda sus campos **y sus valores por defecto**.
- No compartir valores por defecto mutables entre instancias (recuerda el capítulo 4).
- Rechazar campos que no existen en el modelo.

<details class="ej" markdown="1">
<summary>Pista: ¿cómo evito que <code>etiquetas: list[str] = []</code> sea la misma lista para todos?</summary>

Haz una copia del valor por defecto cada vez que lo uses: `copy.deepcopy(defecto)`. Es lo que hace Pydantic, y la razón por la que en Pydantic sí puedes escribir `= []` sin el problema del capítulo 4 (en las dataclasses, en cambio, necesitas `field(default_factory=list)`).
</details>

<details class="ej" markdown="1">
<summary>Pista: <code>bool("false")</code> da <code>True</code>. ¿Cómo convierto booleanos?</summary>

No uses `bool(valor)` con cadenas: cualquier cadena no vacía es verdadera. Trata `bool` como caso especial: acepta `True`/`False`, y las cadenas `"true"`, `"false"`, `"1"`, `"0"` (en minúsculas). Cualquier otra cosa, error. Y cuidado con el orden de las comprobaciones: `bool` es subclase de `int`, así que `isinstance(True, int)` es `True`.
</details>

## Etapa 3: tipos compuestos y modelos anidados

Haz que tu función de validación sea **recursiva** y entienda:

- `X | None` (y `Optional[X]`): `None` vale; cualquier otra cosa se valida como `X`.
- `list[X]`: acepta listas o tuplas y valida cada elemento como `X`. El resultado es siempre una lista.
- Un tipo que sea a su vez subclase de `Modelo`: si recibes un `dict`, crea el modelo con `Tipo(**valor)`; si ya es una instancia, úsala tal cual.

<details class="ej" markdown="1">
<summary>Pista: ¿cómo distingo cada caso?</summary>

Con `get_origin(tipo)` y `get_args(tipo)` (capítulo 13). Desde la 3.14, tanto `int | None` como `Optional[int]` dan `typing.Union`; hasta la 3.13, el primero daba `types.UnionType`. Si comparas con los dos (`origen in (Union, types.UnionType)`), tu código funciona en cualquier versión. Para `list[str]`, `get_origin` es `list` y `get_args` es `(str,)`. Para saber si un tipo es un modelo: `isinstance(tipo, type) and issubclass(tipo, Modelo)`.
</details>

<details class="ej" markdown="1">
<summary>Pista: los errores de un modelo anidado tienen que salir como <code>direccion.cp</code></summary>

Cuando validas un modelo anidado y lanza tu `ErrorValidacion`, captúralo y vuelve a apuntar sus errores con el nombre del campo delante: `(f"{campo}.{sub}", mensaje)`. Lo mismo para las listas: `etiquetas.2` para el tercer elemento.
</details>

## Etapa 4: restricciones con `Annotated` y acumulación de errores

Crea las clases de restricciones `Mayor(n)` y `Longitud(minima=None, maxima=None, exacta=None)`. Cada una tiene un método que recibe el valor ya convertido y devuelve un mensaje de error o `None`. En la validación, si el tipo es `Annotated[T, r1, r2…]`, valida como `T` y después aplica cada restricción.

Y lo más importante: `__init__` no debe parar en el primer error. Tiene que **acumular todos** y lanzar al final una única `ErrorValidacion` con la lista completa. Es una de las cosas que hacen que Pydantic (y una API hecha con FastAPI) sea agradable de usar.

<details class="ej" markdown="1">
<summary>Pista: ¿cómo detecto <code>Annotated</code>?</summary>

`get_origin(tipo) is Annotated`. Entonces `get_args(tipo)` devuelve `(T, r1, r2, …)`: el primero es el tipo y el resto, los metadatos.
</details>

## Etapa 5: validar también al asignar

Con lo anterior, `c.edad = 5` no valida nada. Para que valide, convierte cada campo en un **descriptor de datos** (capítulo 12): un objeto en la clase con `__get__` y `__set__`. `__set__` valida y, si todo va bien, guarda el valor en el `__dict__` de la instancia; si no, lanza `ErrorValidacion` sin modificar nada. Así, `__init__` puede limitarse a asignar los valores validados... o reutilizar el propio descriptor.

Añade también `a_dict()` (que convierta los modelos anidados en diccionarios, recursivamente) y un `__repr__` legible.

<details class="ej" markdown="1">
<summary>Pista: ¿dónde creo los descriptores?</summary>

En `__init_subclass__`, después de leer los tipos: para cada campo, `setattr(cls, nombre, Campo(nombre, tipo, defecto))`. Esto sustituye el valor por defecto que había en la clase (`etiquetas = []`) por el descriptor, así que guarda el valor por defecto dentro del descriptor. Y en una subclase, `getattr(cls, nombre)` te devolverá el `Campo` de la clase padre (su `__get__` con `instancia=None` devuelve el propio descriptor): saca el valor por defecto de él. Como es un descriptor **de datos**, tiene prioridad sobre el `__dict__` de la instancia en la búsqueda de atributos.
</details>

## Para ir más allá

- Permite referencias adelantadas: con la versión actual, `class Nodo(Modelo): hijos: list[Nodo] = []` falla con `NameError` (lo explica la solución). Resuelve los tipos **de forma perezosa**: en `__init_subclass__` guarda solo los nombres de los campos y sus valores por defecto, y llama a `get_type_hints` (y crea los descriptores) la primera vez que se instancie el modelo, o en un método `reconstruir()` como el `model_rebuild()` de Pydantic. Para descubrir los nombres sin evaluar los tipos te sirve `annotationlib.get_annotations(cls, format=annotationlib.Format.FORWARDREF)` (capítulo 13).
- Añade un modo estricto (`class Cliente(Modelo, estricto=True)`, leyendo el argumento en `__init_subclass__`) que no convierta `"34"` en `34`.
- Añade `Modelo.desde_json(texto)` y `a_json()` usando el módulo `json`, con `Decimal` y fechas.
- Genera un esquema JSON (como el que FastAPI usa para `/docs`) recorriendo los tipos: `{"type": "object", "properties": {...}, "required": [...]}`.
- Compara la velocidad de tu biblioteca con la de Pydantic creando 100 000 objetos. Pydantic valida con `pydantic-core`, escrito en Rust.

## Solución

<details class="ej" markdown="1">
<summary>Ver una solución completa (intenta antes hacerlo tú)</summary>

```python
import copy
import types
from typing import Annotated, Union, get_args, get_origin, get_type_hints

_FALTA = object()


class ErrorValidacion(Exception):
    def __init__(self, errores):
        self.errores = errores  # lista de (campo, mensaje)
        super().__init__("; ".join(f"{c}: {m}" for c, m in errores))


class Mayor:
    def __init__(self, minimo):
        self.minimo = minimo

    def comprobar(self, valor):
        if not valor > self.minimo:
            return f"debe ser mayor que {self.minimo}"


class Longitud:
    def __init__(self, minima=None, maxima=None, exacta=None):
        self.minima, self.maxima, self.exacta = minima, maxima, exacta

    def comprobar(self, valor):
        n = len(valor)
        if self.exacta is not None and n != self.exacta:
            return f"longitud exacta {self.exacta}"
        if self.minima is not None and n < self.minima:
            return f"longitud mínima {self.minima}"
        if self.maxima is not None and n > self.maxima:
            return f"longitud máxima {self.maxima}"


def _validar(tipo, valor, ruta):
    """Devuelve el valor convertido o lanza ErrorValidacion."""
    origen, args = get_origin(tipo), get_args(tipo)

    if origen is Annotated:
        base, *restricciones = args
        valor = _validar(base, valor, ruta)
        errores = [(ruta, m) for r in restricciones if (m := r.comprobar(valor))]
        if errores:
            raise ErrorValidacion(errores)
        return valor

    if origen in (Union, types.UnionType):
        if valor is None and type(None) in args:
            return None
        fallos = []
        for opcion in args:
            if opcion is type(None):
                continue
            try:
                return _validar(opcion, valor, ruta)
            except ErrorValidacion as e:
                fallos.extend(e.errores)
        raise ErrorValidacion(fallos or [(ruta, "no puede ser nulo")])

    if origen is list:
        if not isinstance(valor, (list, tuple)):
            raise ErrorValidacion([(ruta, "se esperaba una lista")])
        resultado, errores = [], []
        for i, elemento in enumerate(valor):
            try:
                resultado.append(_validar(args[0], elemento, f"{ruta}.{i}"))
            except ErrorValidacion as e:
                errores.extend(e.errores)
        if errores:
            raise ErrorValidacion(errores)
        return resultado

    if isinstance(tipo, type) and issubclass(tipo, Modelo):
        if isinstance(valor, tipo):
            return valor
        if not isinstance(valor, dict):
            raise ErrorValidacion([(ruta, f"se esperaba un objeto {tipo.__name__}")])
        try:
            return tipo(**valor)
        except ErrorValidacion as e:
            raise ErrorValidacion([(f"{ruta}.{c}", m) for c, m in e.errores])

    if tipo is bool:
        if isinstance(valor, bool):
            return valor
        if isinstance(valor, str) and valor.lower() in ("true", "1", "false", "0"):
            return valor.lower() in ("true", "1")
        raise ErrorValidacion([(ruta, "se esperaba un booleano")])

    if tipo is str:
        if isinstance(valor, str):
            return valor
        raise ErrorValidacion([(ruta, "se esperaba str")])

    if tipo in (int, float):
        error = ErrorValidacion([(ruta, f"se esperaba {tipo.__name__}")])
        if isinstance(valor, bool):
            raise error
        if tipo is int and isinstance(valor, float):
            if valor.is_integer():
                return int(valor)
            raise ErrorValidacion([(ruta, "se esperaba un entero, no un decimal")])
        if isinstance(valor, (int, float)):
            return tipo(valor)
        if isinstance(valor, str):
            try:
                return tipo(valor)
            except ValueError:
                raise error from None
        raise error

    if isinstance(valor, tipo):
        return valor
    raise ErrorValidacion([(ruta, f"se esperaba {tipo.__name__}")])


class Campo:
    """Descriptor de datos: valida al asignar."""

    def __init__(self, nombre, tipo, defecto):
        self.nombre, self.tipo, self.defecto = nombre, tipo, defecto

    def __get__(self, instancia, propietario):
        if instancia is None:
            return self
        return instancia.__dict__[self.nombre]

    def __set__(self, instancia, valor):
        instancia.__dict__[self.nombre] = _validar(self.tipo, valor, self.nombre)


class Modelo:
    _campos = {}

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        tipos = get_type_hints(cls, include_extras=True)
        campos = {}
        for nombre, tipo in tipos.items():
            if nombre.startswith("_"):
                continue
            defecto = getattr(cls, nombre, _FALTA)  # busca también en las bases
            if isinstance(defecto, Campo):  # el descriptor de un modelo padre
                defecto = defecto.defecto
            campos[nombre] = Campo(nombre, tipo, defecto)
            setattr(cls, nombre, campos[nombre])
        cls._campos = campos

    def __init__(self, **datos):
        errores = []
        for nombre in datos.keys() - self._campos.keys():
            errores.append((nombre, "campo desconocido"))
        for nombre, campo in self._campos.items():
            if nombre in datos:
                valor = datos[nombre]
            elif campo.defecto is not _FALTA:
                valor = copy.deepcopy(campo.defecto)
            else:
                errores.append((nombre, "campo obligatorio"))
                continue
            try:
                setattr(self, nombre, valor)  # pasa por Campo.__set__
            except ErrorValidacion as e:
                errores.extend(e.errores)
        if errores:
            raise ErrorValidacion(errores)

    def a_dict(self):
        def convertir(v):
            if isinstance(v, Modelo):
                return v.a_dict()
            if isinstance(v, list):
                return [convertir(x) for x in v]
            return v
        return {n: convertir(getattr(self, n)) for n in self._campos}

    def __repr__(self):
        args = ", ".join(f"{n}={getattr(self, n)!r}" for n in self._campos)
        return f"{type(self).__name__}({args})"

    def __eq__(self, otro):
        return type(self) is type(otro) and self.a_dict() == otro.a_dict()


class Producto(Modelo):
    nombre: str
    precio: Annotated[float, Mayor(0)]

try:
    Producto(nombre="teclado", precio="-3", color="rojo")
except ErrorValidacion as e:
    print(e)  # => color: campo desconocido; precio: debe ser mayor que 0

print(comprobar(Modelo, ErrorValidacion, Mayor, Longitud))  # => todas las pruebas superadas
```

Detalles que merece la pena mirar:

- `Campo` es un descriptor **de datos** (tiene `__set__`), así que `c.edad` siempre pasa por él, aunque el valor esté guardado en `c.__dict__` con el mismo nombre. Es el orden de búsqueda de atributos del capítulo 12.
- `__set__` valida **antes** de escribir: si falla, el valor anterior se queda intacto.
- `_validar` es recursiva y se apoya en `get_origin` y `get_args`, igual que el ejercicio `describe` del capítulo 13. Pydantic hace lo mismo, pero compila de antemano un "validador" por modelo (en Rust) para no recorrer los tipos en cada objeto.
- Para `X | None`, se prueban las opciones en orden y se acumulan los fallos. Pydantic tiene una estrategia más elaborada ("smart mode") para elegir la mejor opción de una unión.
- `isinstance(valor, bool)` se comprueba antes que `int`, porque `bool` hereda de `int`: sin esa comprobación, `True` se aceptaría como `1`.
- Las conversiones son deliberadamente estrechas. `int(34.9)` y `str([1, 2])` no fallan, y por eso son peligrosas en un validador: aceptarían datos incorrectos sin avisar. Pydantic 2 hace lo mismo que esta solución: rechaza `34.9` para un `int` (error `int_from_float`) y un número para un `str` (error `string_type`).
- `getattr(cls, nombre, _FALTA)` recorre el MRO, así que una subclase hereda los valores por defecto. Con `cls.__dict__.get(...)` solo verías los de la propia clase, y `ClienteVip` exigiría `email` y `etiquetas` como obligatorios.
- **Referencias adelantadas.** `get_type_hints` se llama dentro de `__init_subclass__`, es decir, mientras se ejecuta la instrucción `class`, **antes** de que el nombre de la clase exista en el módulo. Por eso `class Nodo(Modelo): hijos: list[Nodo] = []` falla con `NameError: name 'Nodo' is not defined`, también en la 3.14 y la 3.15: la evaluación diferida del capítulo 13 solo funciona si nadie pide las anotaciones antes de tiempo, y aquí las pedimos enseguida. Lo mismo pasa si un modelo usa otro que se define más abajo en el archivo. Pydantic lo resuelve así: si no puede resolver un tipo al crear la clase, deja el modelo "incompleto" y lo reconstruye más tarde (en el primer uso o con `model_rebuild()`). En "Para ir más allá" tienes cómo hacerlo.
- Usamos `__init_subclass__` y no una metaclase (como hace Pydantic con `ModelMetaclass`) porque para "hacer algo al crear cada subclase" es suficiente y mucho más sencillo (capítulo 12). Pydantic usa la metaclase porque necesita intervenir **antes** de que exista la clase, por ejemplo para revisar el espacio de nombres y separar los atributos privados, algo que `__init_subclass__`, que se ejecuta con la clase ya creada, no permite.
- `_FALTA = object()` es el truco clásico para un "no hay valor" distinto de `None` (que sí puede ser un valor por defecto legítimo). Desde la 3.15, el built-in `sentinel("_FALTA")` (PEP 661) hace lo mismo con un `repr` legible.
</details>
