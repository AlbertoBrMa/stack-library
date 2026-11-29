# De la clase al esquema

En el capítulo 1 viste el recorrido completo de un modelo: clase, core schema, validador en Rust. La última etapa es de Rust y es rápida; las dos primeras son Python, se ejecutan **al importar tu módulo** y son donde viven casi todas las sorpresas: el error de "clase no completamente definida", el modelo que funciona en un fichero y falla al moverlo a otro, el arranque lento de una aplicación con cientos de modelos, o un `Field` que parece no hacer caso.

Este capítulo abre esa parte de Python. Vas a seguir lo que hace `ModelMetaclass` al ejecutarse la sentencia `class`, cómo se recogen los campos en `FieldInfo`, cómo `GenerateSchema` traduce cada tipo a un trozo de esquema, cómo lee Pydantic las anotaciones en Python 3.14 con `annotationlib`, qué pasa con las referencias adelantadas, qué hacen `model_rebuild` y `defer_build`, y cuánto cuesta todo esto. Todo lo que se cita bajo `pydantic._internal` es detalle de implementación de la 2.14: sirve para entender, no para usarlo en tu código.

## Lo que pasa al ejecutar `class Usuario(BaseModel)`

Una sentencia `class` llama a la metaclase de la clase base (capítulo 12 de *Python por dentro*). La de `BaseModel` es `ModelMetaclass`, en `pydantic/_internal/_model_construction.py`, que hereda de `ABCMeta`:

```python
from typing import Annotated, ClassVar
from pydantic import BaseModel, Field, PrivateAttr

print(type(BaseModel).__name__, type(BaseModel).__mro__[1].__name__)  # => ModelMetaclass ABCMeta
```

Su `__new__` es largo, pero tiene un orden muy claro. Para cualquier subclase de `BaseModel`:

1. **`__prepare__`** devuelve un `_ModelNamespaceDict`, un `dict` que avisa si en el cuerpo de la clase sobrescribes un validador decorado con otro atributo del mismo nombre.
2. **`_collect_bases_data`** reúne de las bases los nombres de campos, las variables de clase y los atributos privados heredados.
3. **`ConfigWrapper.for_model`** combina el `model_config` de las bases con el tuyo y con los argumentos de la sentencia `class` (`class M(BaseModel, frozen=True)`).
4. **`inspect_namespace`** revisa el cuerpo de la clase *antes* de crearla: detecta atributos privados (los que empiezan por `_`), atributos sin anotar que parecen campos (error) y nombres prohibidos.
5. **`type.__new__`** crea por fin el objeto clase.
6. **`DecoratorInfos.build`** recoge los `@field_validator`, `@model_validator`, `@field_serializer`, `@computed_field`… de la clase y de sus bases.
7. **`set_model_fields`** llama a `collect_model_fields` (en `_fields.py`), que lee las anotaciones y crea un `FieldInfo` por campo. Se guardan en `__pydantic_fields__`, que es lo que devuelve `model_fields`.
8. Si la configuración tiene `defer_build=True`, coloca **validadores de mentira** (`set_model_mocks`) y termina. Si no, llama a **`complete_model_class`**: genera el core schema, lo limpia, crea `SchemaValidator` y `SchemaSerializer`, y marca `__pydantic_complete__ = True`.
9. Si el modelo es `frozen`, le pone un `__hash__`; al final llama a `__pydantic_init_subclass__`, un `__init_subclass__` que se ejecuta cuando `model_fields` ya existe (el `__init_subclass__` normal lo llama `type.__new__` en el paso 5, demasiado pronto).

Fíjate en el paso 8: generar el esquema y compilar el validador ocurre **dentro de la sentencia `class`**. Cuando Python termina de leer tu modelo, el validador de Rust ya existe.

Mira el efecto de los pasos 4 y 7 sobre una clase con un poco de todo:

```python
class Producto(BaseModel):
    nombre: str
    precio: Annotated[float, Field(gt=0)]
    stock: int = Field(default=0, ge=0)
    iva: ClassVar[float] = 0.21
    _cache: dict = PrivateAttr(default_factory=dict)

print(list(Producto.model_fields))  # => ['nombre', 'precio', 'stock']
print(Producto.__class_vars__)  # => {'iva'}
print(list(Producto.__private_attributes__))  # => ['_cache']
print("stock" in Producto.__dict__, "iva" in Producto.__dict__)  # => False True
```

La última línea sorprende. Has escrito `stock = Field(...)` en el cuerpo de la clase, pero el atributo ya no está en `Producto.__dict__`: `collect_model_fields` lo **borra** (`delattr(cls, ann_name)`) después de guardarlo en el `FieldInfo`. El comentario del código da la razón: así un campo con valor por defecto se comporta igual que uno sin él, y nadie lee por error el `FieldInfo` como si fuera el valor. En una instancia, `p.stock` se encuentra en el `__dict__` de la instancia, que rellena el validador de Rust. `iva`, en cambio, es una variable de clase normal (`ClassVar`) y se queda en la clase.

## `model_fields` y `FieldInfo`

`FieldInfo` (en `pydantic/fields.py`) es la ficha de un campo: el tipo, el valor por defecto o la factoría, el alias, la descripción, si está congelado y una lista `metadata` con las restricciones. Da igual cómo declares el campo: `Annotated[float, Field(gt=0)]` y `float = Field(gt=0)` producen la misma ficha, y la restricción acaba en `metadata` como un objeto de `annotated_types`:

```python
campos = Producto.model_fields
print(campos["precio"])  # => annotation=float required=True metadata=[Gt(gt=0)]
print(campos["stock"].metadata, campos["stock"].default)  # => [Ge(ge=0)] 0
print(campos["precio"].is_required(), campos["stock"].is_required())  # => True False
```

`Field()` es solo una función que devuelve un `FieldInfo`. Cuando hay varios (uno en el `Annotated` y otro asignado, o varios `Annotated` anidados), `FieldInfo.merge_field_infos` los combina: el último gana en cada atributo y las restricciones se acumulan.

Las subclases no vuelven a evaluar las anotaciones heredadas. `collect_model_fields` toma la ficha de la base y hace una **copia** (`_copy()`), para que modificar la de la hija no estropee la del padre:

```python
class ProductoColor(Producto):
    color: str = "rojo"

print(list(ProductoColor.model_fields))  # => ['nombre', 'precio', 'stock', 'color']
print(ProductoColor.model_fields["precio"] is Producto.model_fields["precio"])  # => False
```

`model_fields` es la API pública para inspeccionar campos (la usan FastAPI y pydantic-settings); no uses `__pydantic_fields__` ni los atributos con guion bajo de `FieldInfo`. Y léela desde la clase: desde la 2.11, `p.model_fields` en una instancia emite `PydanticDeprecatedSince211`; usa `type(p).model_fields`.

## `GenerateSchema`: de tipos a diccionarios

`complete_model_class` crea un `GenerateSchema` (en `_generate_schema.py`) y llama a `generate_schema(cls)`. Esa clase es un traductor recursivo de tipos de Python a core schema, y su método de entrada decide por casos:

1. Si el tipo es "simple" (`int`, `str`, `datetime`, `UUID`, `Decimal`…), busca en `_handlers`, un diccionario de clase que asocia cada tipo con su esquema: `int` con `core_schema.int_schema()`, `datetime.date` con `date_schema()`, etc. Es una búsqueda en un `dict`, lo más rápido posible.
2. Si el tipo tiene un método `__get_pydantic_core_schema__`, le pregunta a él (así se integran `BaseModel` y tus tipos propios, capítulo 4).
3. Si no, `_generate_schema_inner` mira el origen del tipo: uniones, `Annotated`, `Literal`, referencias adelantadas, modelos.
4. Lo que queda va a `match_type`, una larga serie de `if` que cubre `TypedDict`, `Enum`, `NamedTuple`, dataclasses, `NewType`, `TypeVar`, alias de tipo (`type X = ...`) y los genéricos (`list[int]`, `dict[str, X]`…) a través de `_match_generic_type`. Si nada encaja, `_unknown_type_schema` lanza el famoso `PydanticSchemaGenerationError` que te sugiere `arbitrary_types_allowed=True`.

Para un modelo, `_model_schema` genera un `model_fields_schema` con un `model_field` por campo (`_generate_md_field_schema`), añade los validadores de campo y de modelo como nodos que envuelven a los demás, y lo mete todo en un `model_schema` que guarda la clase (`'cls'`), si tiene `__init__` propio, si tiene `model_post_init` y la configuración del núcleo.

Las restricciones de `metadata` se aplican en `_apply_annotations`. Las que el núcleo conoce (`gt`, `max_length`, `pattern`, `min_length`…) se **funden** en el esquema del tipo, porque Rust las comprueba de forma nativa. Lo ves con `TypeAdapter`, que usa el mismo generador:

```python
from annotated_types import Gt
from pydantic import TypeAdapter

print(TypeAdapter(Annotated[int, Gt(3)]).core_schema)  # => {'type': 'int', 'gt': 3}
print(TypeAdapter(Annotated[list[int], Field(min_length=1)]).core_schema)  # => {'type': 'list', 'items_schema': {'type': 'int'}, 'min_length': 1, 'metadata': {}}
```

No hay un nodo "comprobar que es mayor que 3": el `gt` es un parámetro del validador de enteros. Por eso declarar restricciones con `Field` o `annotated_types` es más rápido que comprobarlas en un validador tuyo, que se traduce en un nodo de función que cruza a Python (capítulo 1). Cuando el validador del tipo no admite esa restricción (por ejemplo, un `Gt` sobre una tupla), `apply_known_metadata` (en `_known_annotated_metadata.py`) la envuelve en un nodo `function-after` que llama a una función de Python, `greater_than_validator`: funciona, pero ya no es nativa.

### Modelos anidados y definiciones

¿Y un campo cuyo tipo es otro modelo? `_model_schema` empieza mirando si la clase ya tiene un `__pydantic_core_schema__` completo y, si lo tiene, **lo reutiliza** en lugar de regenerarlo. Además, cada modelo lleva una referencia única (`'ref'`, con el nombre y un número interno). Al terminar, `clean_schema` recorre el esquema completo (desde la 2.14 esa pasada, `gather_schemas_for_cleaning`, la hace Rust) y decide: si un modelo aparece **una sola vez**, se copia en su sitio; si aparece varias veces, o es **recursivo**, se deja en una lista `definitions` y en cada uso se pone un `definition-ref` que apunta a ella:

```python
class Nodo(BaseModel):
    valor: int
    hijos: list[Nodo] = []

esquema = Nodo.__pydantic_core_schema__
print(esquema["type"], esquema["schema"]["type"])  # => definitions definition-ref
print(Nodo.model_validate({"valor": 1, "hijos": [{"valor": 2}]}))  # => valor=1 hijos=[Nodo(valor=2, hijos=[])]
```

Así se representan los tipos recursivos sin un diccionario infinito. (Fíjate en `list[Nodo]` dentro de la propia `Nodo`, sin comillas: es la siguiente sección.)

## Anotaciones con `annotationlib` y referencias adelantadas

Para crear los `FieldInfo`, Pydantic necesita **evaluar** las anotaciones: convertir el texto `list[Nodo]` en el objeto `list[Nodo]`. Desde Python 3.14 las anotaciones son perezosas (PEP 649 y 749, capítulo 13 de *Python por dentro*): el compilador guarda una función `__annotate__` en lugar del diccionario, y nada se evalúa hasta que alguien lo pide. Eso permite escribir `hijos: list[Nodo]` dentro de `Nodo` sin comillas ni `from __future__ import annotations`.

Pero Pydantic lo pide **enseguida**, dentro de la sentencia `class`, y en ese momento `Nodo` todavía no existe como nombre. ¿Cómo no falla? Mira `pydantic/_internal/_typing_extra.py`:

- `safe_get_annotations` llama, en 3.14 o superior, a `annotationlib.get_annotations(cls, format=Format.FORWARDREF)`. Ese formato devuelve los objetos que se pueden evaluar y un `ForwardRef` para los nombres que aún no existen, sin lanzar `NameError`.
- `get_model_type_hints` recorre el MRO, y para cada anotación llama a `try_eval_type`, que intenta evaluarla con los espacios de nombres del módulo y del marco donde se definió la clase. Devuelve una pareja `(tipo, evaluado)`: si salta `NameError`, devuelve `(ForwardRef(...), False)` en lugar de propagar la excepción.
- `collect_model_fields` crea igualmente el `FieldInfo` con el `ForwardRef` como anotación y lo marca como incompleto (`_complete = False`).

En el caso de `Nodo`, la referencia a sí mismo se resuelve después, durante la generación del esquema, porque `GenerateSchema` ya tiene la clase a mano. El caso interesante es una referencia a algo que **se define más abajo**:

```python
import annotationlib
from pydantic import PydanticUserError

class Pedido(BaseModel):
    cliente: Cliente
    total: float

print(Pedido.__pydantic_complete__)  # => False
print(type(Pedido.__pydantic_validator__).__name__)  # => MockValSer
print(annotationlib.get_annotations(Pedido, format=annotationlib.Format.STRING))  # => {'cliente': 'Cliente', 'total': 'float'}
```

La clase se ha creado, pero no está completa: en lugar de un `SchemaValidator` tiene un `MockValSer` (de `_mock_val_ser.py`), un objeto que se hace pasar por el validador. Lo que hace al usarlo depende de si el nombre ya existe:

```python
try:
    Pedido(cliente={"nombre": "Ana"}, total=3)
except PydanticUserError as e:
    print(e.code)  # => class-not-fully-defined

class Cliente(BaseModel):
    nombre: str

print(Pedido(cliente={"nombre": "Ana"}, total=3))  # => cliente=Cliente(nombre='Ana') total=3.0
print(Pedido.__pydantic_complete__)  # => True
```

Al acceder a cualquier método del validador falso (aquí, `validate_python` desde `__init__`), `MockValSer` llama a `model_rebuild(raise_errors=False)`. La primera vez `Cliente` no existe y lanza el `PydanticUserError` con el código `class-not-fully-defined` y el mensaje que ya conoces ("define `Cliente`, then call `Pedido.model_rebuild()`"). La segunda vez el nombre ya está en el módulo, la reconstrucción funciona, el falso se sustituye por el validador de verdad y la creación sigue como si nada. Por eso, en la práctica, casi nunca necesitas llamar a `model_rebuild()` a mano cuando todo está en el mismo módulo.

## `model_rebuild`, espacios de nombres y `defer_build`

¿Dónde busca Pydantic los nombres al reconstruir? En dos sitios: los **globales del módulo** de la clase y el **espacio de nombres del marco** donde se definió, que `ModelMetaclass` captura al crearla (`__pydantic_parent_namespace__`, guardado con referencias débiles cuando puede, para no mantener vivos objetos). Por eso funciona también un modelo definido dentro de una función que se refiere a otro definido después en la misma función.

Falla cuando el nombre no está en ninguno: una importación bajo `if TYPE_CHECKING:` (no existe en ejecución) o una importación circular entre `pedidos.py` y `clientes.py`. El patrón habitual: importar el otro módulo al final, o en un módulo que importe los dos, y llamar ahí a `model_rebuild()`.

`model_rebuild()` (en `pydantic/main.py`) toma un bloqueo global, combina el espacio de nombres de quien la llama con el que se guardó al crear la clase y vuelve a llamar a `complete_model_class`. Devuelve `None` si el modelo ya estaba completo, `True` si lo ha completado y `False` si sigue faltando algo y le pediste `raise_errors=False`. Con `force=True` reconstruye aunque esté completo, sin reutilizar validadores ya compilados.

```python
class Linea(BaseModel):
    importe: Moneda

print(Linea.model_rebuild(raise_errors=False))  # => False
try:
    Linea.model_rebuild()
except Exception as e:
    print(type(e).__name__, e.code)  # => PydanticUndefinedAnnotation undefined-annotation

Moneda = float
print(Linea.model_rebuild(), Linea.model_rebuild())  # => True None
```

### `defer_build`: no construir hasta que haga falta

Si una aplicación define cientos de modelos y en una ejecución concreta (un script, un test, un worker de una cola que solo procesa un tipo de mensaje) usa unos pocos, construirlos todos al importar es trabajo tirado. `ConfigDict(defer_build=True)` le dice a `ModelMetaclass` que se salte `complete_model_class` y deje directamente los validadores falsos. La construcción se hace la primera vez que alguien usa el validador, el serializador o el esquema. Desde la 2.10 la opción ya no es experimental y sirve también para `TypeAdapter` y dataclasses, pero **por defecto sigue siendo `False`**.

Lo ves con `__pydantic_on_complete__`, un gancho de clase (2.12) que Pydantic llama justo cuando un modelo queda completo:

```python
from pydantic import ConfigDict

class Perezoso(BaseModel):
    model_config = ConfigDict(defer_build=True)

    @classmethod
    def __pydantic_on_complete__(cls):
        print("construido:", cls.__name__)

class Factura(Perezoso):
    numero: int

print(Factura.__pydantic_complete__, list(Factura.model_fields))  # => False ['numero']
f = Factura(numero="7")
print(f.numero, Factura.__pydantic_complete__)  # => 7 True
```

La creación de `f` imprime `construido: Factura`. `model_fields` ya estaba disponible: los campos se recogen siempre (paso 7); lo que se aplaza es el paso 8. El precio: el primer uso es más lento y los errores de esquema aparecen en mitad de una petición en lugar de al arrancar. En un servidor con tráfico inmediato conviene pagar al arrancar; en tests, CLIs o *serverless* suele compensar. Con FastAPI apenas ahorra, porque construye sus propios adaptadores al registrar las rutas (capítulo 8).

## El coste de construir un modelo

Junta todo lo anterior: recoger campos, evaluar anotaciones, recorrer tipos en Python, limpiar el esquema y compilarlo en Rust. ¿Cuánto es eso comparado con validar?

```python
import time
import timeit
from pydantic import create_model

campos = {f"c{i}": (int | None, Field(default=None, ge=0)) for i in range(40)}
create_model("Calentamiento", **campos)

inicio = time.perf_counter()
Grande = create_model("Grande", **campos)
construir = time.perf_counter() - inicio

datos = {f"c{i}": str(i) for i in range(40)}
validar = min(timeit.repeat(lambda: Grande.model_validate(datos), number=200, repeat=3)) / 200
print(construir > 20 * validar)  # => True
```

`create_model` construye la clase de forma dinámica, como si hubieras escrito los 40 campos a mano. En mis pruebas (3.14 y 3.15, en un portátil), construir ese modelo cuesta alrededor de 1 ms y validar un diccionario de 40 cadenas unos 3 µs: construir equivale a unas 300 validaciones. La primera construcción del proceso es bastante más lenta (unos 10 ms), porque calienta cachés e importaciones internas; por eso el ejemplo hace un `create_model` de calentamiento. Con un `TypeAdapter(dict[str, list[datetime]])` la proporción fue de unos 20 µs para construir frente a 0,3 µs para validar.

Consecuencias: con muchos modelos, una parte importante del arranque es Pydantic (se ve con `python -X importtime`, capítulo 8); y **nunca** construyas modelos ni `TypeAdapter` en una función que se llama en cada petición. Créalos una vez, a nivel de módulo (tercer ejercicio).

## Las cachés de la 2.11 en adelante

La 2.11 (marzo de 2025) se dedicó casi entera a reducir el coste de construcción: según su anuncio, hasta el doble de rápida; con los modelos de la API de Kubernetes como referencia, de 2,77 s a 1,52 s y de 1,413 GB a 311 MB de memoria. Las piezas siguen en la 2.14:

- **Reutilizar el esquema de modelos ya construidos.** Es el `cls.__dict__.get('__pydantic_core_schema__')` del principio de `_model_schema` que viste antes: un modelo anidado ya completo no se vuelve a generar.
- **Reutilizar validadores y serializadores ya compilados.** `complete_model_class` crea el `SchemaValidator` con `_use_prebuilt=True`. Cuando Rust, al compilar un esquema, encuentra un nodo `model` cuya clase ya tiene un validador de verdad, lo reutiliza en lugar de compilarlo otra vez (el comentario en `pydantic/plugin/_schema_validator.py` remite a `prebuilt.rs` en pydantic-core). Es el motivo de que `model_rebuild(force=True)` lo desactive: no quiere reaprovechar validadores que pueden estar obsoletos.
- **No validar el core schema.** Antes, el núcleo comprobaba que el diccionario generado fuera correcto antes de compilarlo; como lo genera el propio Pydantic, esa comprobación se quitó del camino normal.
- **Memorizar `__setattr__`.** Asignar un atributo (`p.stock = 3`) tiene que decidir qué hacer: campo normal, atributo privado, `validate_assignment`, modelo congelado… `BaseModel.__setattr__` calcula esa decisión la primera vez por nombre de atributo y la guarda en `__pydantic_setattr_handlers__`:

```python
p = Producto(nombre="lápiz", precio=1)
print(Producto.__pydantic_setattr_handlers__)  # => {}
p.stock = 3
print(list(Producto.__pydantic_setattr_handlers__))  # => ['stock']
```

La 2.14 movió además a Rust el recorrido de limpieza del esquema. Nada de esto es API: es el motivo de que actualizar Pydantic suela acelerar el arranque sin tocar tu código.

## Resumen

- `ModelMetaclass.__new__` recoge bases y configuración, revisa el cuerpo de la clase, crea la clase, recoge decoradores y campos y, salvo `defer_build`, genera el esquema y compila validador y serializador **dentro de la sentencia `class`**.
- Cada campo es un `FieldInfo` (en `model_fields`) con el tipo, el valor por defecto y las restricciones en `metadata`. Los valores asignados en el cuerpo se borran de la clase. Las subclases copian las fichas heredadas.
- `GenerateSchema` traduce tipos a core schema: `_handlers` para tipos simples, `__get_pydantic_core_schema__`, `_generate_schema_inner` y `match_type`. Las restricciones conocidas se funden en el esquema del tipo y se comprueban en Rust.
- Los modelos usados varias veces o recursivos van en `definitions` con `definition-ref`; los usados una vez se copian en su sitio.
- En 3.14+ Pydantic lee las anotaciones con `annotationlib` en formato `FORWARDREF`; lo que no se puede evaluar queda como `ForwardRef` y el modelo, incompleto, con un `MockValSer` que intenta reconstruirse en el primer uso.
- `model_rebuild()` completa el modelo cuando los nombres existen; `defer_build=True` aplaza la construcción al primer uso.
- Construir cuesta del orden de cientos de validaciones: crea modelos y `TypeAdapter` una vez, nunca por petición. La 2.11 redujo ese coste con cachés que siguen en la 2.14.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Explica por qué este código imprime <code>False</code> y luego funciona sin que nadie llame a <code>model_rebuild()</code>: se define <code>class A(BaseModel): b: B</code>, se imprime <code>A.__pydantic_complete__</code>, se define <code>class B(BaseModel): x: int</code> y se crea <code>A(b={"x": 1})</code>.</summary>

Al ejecutarse `class A`, `ModelMetaclass` evalúa las anotaciones con `annotationlib` en formato `FORWARDREF`. `B` no existe todavía, así que `try_eval_type` devuelve un `ForwardRef` marcado como no evaluado, el `FieldInfo` de `b` queda incompleto y `complete_model_class` no puede generar el esquema. En lugar de fallar, coloca un `MockValSer` como `__pydantic_validator__` y deja `__pydantic_complete__ = False`.

Cuando se crea `A(b={"x": 1})`, `BaseModel.__init__` llama a `validate_python` sobre el validador falso. `MockValSer` intercepta el acceso y llama a `A.model_rebuild(raise_errors=False)`. Ahora `B` sí está en los globales del módulo, la anotación se evalúa, se genera el esquema, se compila el validador de verdad y se sustituye el falso. La validación continúa con él.

```python
class A(BaseModel):
    b: B

completo_antes = A.__pydantic_complete__

class B(BaseModel):
    x: int

print(completo_antes, A(b={"x": 1}))  # => False b=B(x=1)
```
</details>

<details class="ej" markdown="1">
<summary>2. Escribe una función <code>describir(modelo)</code> que, usando solo API pública, devuelva una lista de tuplas <code>(nombre, obligatorio, restricciones)</code>, donde restricciones es la lista de nombres de clase de los objetos de <code>metadata</code>. Pruébala con <code>Producto</code>.</summary>

`model_fields` da los `FieldInfo` en orden de declaración; `is_required()` dice si es obligatorio y `metadata` guarda las restricciones como objetos de `annotated_types` (`Gt`, `Ge`, `MaxLen`…):

```python
def describir(modelo):
    return [
        (nombre, info.is_required(), [type(m).__name__ for m in info.metadata])
        for nombre, info in modelo.model_fields.items()
    ]

print(describir(Producto))  # => [('nombre', True, []), ('precio', True, ['Gt']), ('stock', False, ['Ge'])]
```

Es la base de cualquier herramienta genérica sobre modelos: un generador de formularios, un exportador de documentación o una comprobación en los tests de que todos los campos de dinero tienen `ge=0`. Usa `type(instancia).model_fields` si partes de una instancia, nunca `instancia.model_fields` (obsoleto desde la 2.11).
</details>

<details class="ej" markdown="1">
<summary>3. En una API de FastAPI, un endpoint recibe un parámetro <code>formato</code> y, según su valor, hace <code>TypeAdapter(list[ItemCSV])</code> o <code>TypeAdapter(list[ItemJSON])</code> dentro de la función para validar el cuerpo. Con poco tráfico va bien; con carga, el uso de CPU es mucho mayor del esperado. ¿Qué está pasando y cómo lo arreglas?</summary>

Cada llamada al endpoint construye un `TypeAdapter` nuevo: genera el core schema de `list[ItemCSV]` en Python y lo compila en Rust. Aunque el esquema de `ItemCSV` se reutiliza porque el modelo ya está completo, el envoltorio de la lista, la limpieza del esquema y la compilación del validador se repiten en cada petición. En mis pruebas, construir un `TypeAdapter` sencillo cuesta del orden de 50 veces más que validar con él una entrada pequeña; con carga, la CPU se va en construir validadores que se tiran a la basura.

La solución es construirlos una sola vez, a nivel de módulo, y elegir en el endpoint:

```py
ADAPTADORES = {
    "csv": TypeAdapter(list[ItemCSV]),
    "json": TypeAdapter(list[ItemJSON]),
}

@app.post("/importar")
async def importar(formato: Literal["csv", "json"], request: Request):
    items = ADAPTADORES[formato].validate_json(await request.body())
    ...
```

Así cada petición solo paga la validación. Al revisar código generado por IA, busca `TypeAdapter(...)` o `create_model(...)` dentro de funciones que se ejecutan muchas veces: `create_model` es aún peor, porque cada llamada crea una clase nueva que queda en memoria mientras algo la referencie.
</details>
