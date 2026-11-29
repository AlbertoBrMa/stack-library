# Rendimiento y trampas

Pydantic v2 valida en Rust, y eso lleva a pensar que el rendimiento "ya está resuelto". Casi siempre lo está, en la validación en sí. Los problemas de rendimiento reales con Pydantic vienen de otro sitio: de construir esquemas donde no toca (un `TypeAdapter` o un `create_model` dentro de una función que se llama mil veces por segundo), de hacer dos veces lo que Pydantic sabe hacer en una (`json.loads` y luego validar, `model_dump` y luego `json.dumps`) o de cargar cientos de modelos al arrancar un proceso que vive dos segundos.

En este capítulo vas a separar los dos costes de Pydantic, el de **construir** un validador y el de **usarlo**, y a medir cada patrón con código. Las mediciones comparan siempre dos variantes en la misma máquina y comprueban solo cuál gana (los tiempos absolutos dependen de tu ordenador); las proporciones que cito son de mis pruebas con CPython 3.14 y 3.15 y Pydantic 2.14. La segunda mitad recoge las trampas que más aparecen al revisar código generado por IA, muchas heredadas de Pydantic v1.

## Medir sin engañarte

Antes de medir, tres reglas que evitan la mayoría de conclusiones falsas:

- **Repite y quédate con el mínimo.** `timeit.repeat` ejecuta la medición varias veces; el mínimo es la mejor estimación del coste real, porque el ruido (otros procesos, el recolector de basura) solo suma tiempo, nunca lo resta.
- **Calienta antes.** La primera llamada puede incluir trabajo único: construir un validador aplazado, importar un módulo, rellenar cachés. Si no la separas, mides el arranque, no el régimen normal.
- **Compara, no midas en abstracto.** "0,5 µs" no dice nada; "40 veces más lento que la alternativa" sí. Mide siempre las dos variantes con los mismos datos.

Esta es la función que usarás en todo el capítulo:

```python
import json
import timeit
from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, ValidationError, create_model, field_validator

def medir(funcion, veces=200, repeticiones=5):
    """Segundos por llamada: el mínimo de varias tandas."""
    funcion()  # calentamiento
    return min(timeit.repeat(funcion, number=veces, repeat=repeticiones)) / veces
```

Para ver **dónde** se va el tiempo en una aplicación de verdad, el capítulo 22 de *Python por dentro* explica `cProfile` y los perfiladores por muestreo. Con Pydantic hay una particularidad: para `cProfile`, toda la validación es una sola llamada opaca a `validate_python` (el código Rust no tiene marcos de Python). Si quieres ver dentro, `py-spy record --native` muestrea también la pila nativa. En la práctica rara vez hace falta: si `validate_python` sale arriba en el perfil, lo que cuenta es cuántas veces se llama y con qué datos, no qué hace por dentro.

## Dos costes: construir y validar

Recuerda el recorrido del capítulo 2: al ejecutarse la instrucción `class Pedido(BaseModel)`, `ModelMetaclass` recoge los campos, `GenerateSchema` produce el *core schema* y pydantic-core lo compila en un `SchemaValidator` (y un `SchemaSerializer`). Todo eso ocurre **una vez**, al definir la clase. Validar es después recorrer ese validador ya compilado.

El capítulo 2 midió la proporción: construir un modelo de cuarenta campos equivale a unas trescientas validaciones. No es un problema mientras la clase se defina una sola vez, a nivel de módulo. Lo es cuando el código construye esquemas en el camino caliente, que es justo lo que hacen los dos patrones de las secciones siguientes. Estos son los modelos que usarás en el resto del capítulo:

```python
class Linea(BaseModel):
    producto: str
    cantidad: int
    precio: float

class Pedido(BaseModel):
    id: int
    cliente: str
    creado: datetime
    lineas: list[Linea]

datos = {"id": 1, "cliente": "ana", "creado": "2026-11-29T10:00:00",
         "lineas": [{"producto": "té", "cantidad": 2, "precio": 3.5}]}
```

Si tu aplicación arrancaba lenta con la 2.10, actualizar ya ayuda: la 2.11 recortó mucho el coste de construcción con sus cachés (capítulo 2).

Para saber cuánto pesan tus modelos al arrancar, la herramienta es `-X importtime`, que desglosa el tiempo de cada `import`:

```bash
python -X importtime -c "import app.esquemas" 2>&1 | sort -t'|' -k2 -n | tail -5
```

## `defer_build`: pagar al primer uso

Si tienes cientos de modelos y un proceso que solo usa unos pocos (una CLI, una función *serverless*, un worker que procesa un tipo de mensaje), construirlos todos al importar es tirar el tiempo de arranque. `ConfigDict(defer_build=True)` aplaza la construcción del validador hasta el primer uso; el capítulo 2 explica cómo (validadores de relleno que completan el modelo la primera vez que alguien los toca). ¿Cuánto ahorra al definir? Una prueba con cincuenta modelos de veinte campos:

```python
import time

def definir_modelos(config):
    inicio = time.perf_counter()
    for i in range(50):
        campos = {f"c{j}": (int | str | None, None) for j in range(20)}
        create_model(f"M{i}", __config__=config, fecha=(datetime, ...), **campos)
    return time.perf_counter() - inicio

inmediato = min(definir_modelos(ConfigDict()) for _ in range(3))
aplazado = min(definir_modelos(ConfigDict(defer_build=True)) for _ in range(3))
print(aplazado < inmediato)  # => True
```

En mis pruebas, la mitad de tiempo. No es más porque recoger los campos y crear los `FieldInfo` se sigue haciendo al definir la clase; lo que se aplaza es generar el core schema y compilarlo. Y no es gratis: el coste se mueve a la primera validación, que en un servidor web es la primera petición de cada endpoint. Por eso `defer_build` sigue siendo `False` por defecto (la 2.10 lo declaró estable, también para `TypeAdapter` y dataclasses, pero no cambió el valor por defecto).

En una API con FastAPI ahorra poco, por un detalle que vale la pena conocer. FastAPI crea su propio `TypeAdapter` para el cuerpo y la respuesta de cada ruta al registrarla (capítulo 10 de *FastAPI por dentro*), y ese adaptador genera el esquema del modelo dentro del suyo, sin completar el modelo:

```python
import warnings
from fastapi import FastAPI

class EntradaAplazada(BaseModel):
    model_config = ConfigDict(defer_build=True)
    nombre: str

app = FastAPI()

with warnings.catch_warnings():
    warnings.simplefilter("ignore")  # FastAPI 0.165 emite un aviso interno inofensivo
    @app.post("/entradas")
    def crear(entrada: EntradaAplazada) -> EntradaAplazada:
        return entrada

print(EntradaAplazada.__pydantic_complete__)  # => False
```

La construcción se ha hecho igualmente (dentro de FastAPI), al arrancar, y si después tu código llama a `EntradaAplazada.model_validate(...)`, el modelo se construye **otra vez**. En una API, deja `defer_build` desactivado y asume el coste al arrancar, que es cuando debe pagarse.

## Reutiliza el `TypeAdapter`

`TypeAdapter` (capítulo 3) es la forma de validar tipos que no son modelos: `list[Pedido]`, `dict[str, int]`, una unión. Su constructor hace lo mismo que la instrucción `class`: genera el core schema y lo compila. Por eso esto es un error de rendimiento clásico:

```python
class Item(BaseModel):
    id: int
    nombre: str

lote = [{"id": 1, "nombre": "a"}]
ADAPTADOR = TypeAdapter(list[Item])

def validar_creando(datos):
    return TypeAdapter(list[Item]).validate_python(datos)  # construye en cada llamada

def validar_reutilizando(datos):
    return ADAPTADOR.validate_python(datos)

creando = medir(lambda: validar_creando(lote))
reutilizando = medir(lambda: validar_reutilizando(lote), veces=5000)
print(creando > 10 * reutilizando)  # => True
```

En mis pruebas, unas cuarenta veces más lento. El esquema de `Item` sí se reutiliza (un `TypeAdapter(Item)` usa directamente el validador de la clase), pero el de la lista que lo envuelve se genera y compila de nuevo cada vez:

```python
print(TypeAdapter(Item).validator is Item.__pydantic_validator__)  # => True
```

La regla: crea los `TypeAdapter` a nivel de módulo, como las clases. Si el tipo depende de un parámetro, cachea la fábrica con `functools.cache`, igual que harías con una expresión regular compilada.

`create_model` dentro de una función es la versión exagerada del mismo error: genera una clase entera, con su validador y su serializador, en cada llamada. Aparece en código que "valida columnas dinámicas" construyendo un modelo por petición:

```python
fijo = create_model("Fijo", x=(int, ...), y=(str, ...))
crear_y_validar = medir(lambda: create_model("Dinamico", x=(int, ...), y=(str, ...))(x=1, y="a"), veces=50)
solo_validar = medir(lambda: fijo(x=1, y="a"), veces=5000)
print(crear_y_validar > 50 * solo_validar)  # => True
```

Si el conjunto de "formas" posibles es finito, cachea los modelos por su clave (`dict` de forma a modelo). Si no lo es, probablemente no necesitas un modelo: un `TypeAdapter(dict[str, int | str])` creado una vez valida igual de bien.

## JSON: una pasada en vez de dos

Cuando los datos llegan como texto JSON, hay dos caminos:

- `json.loads(texto)` y luego `validate_python(...)`: el módulo `json` crea un árbol de `dict`, `list` y `str` de Python, y Pydantic lo recorre después.
- `validate_json(texto)`: pydantic-core analiza el JSON con jiter (su parser en Rust) y valida **mientras lo lee**, sin construir el árbol intermedio (capítulo 3).

```python
pedidos = TypeAdapter(list[Pedido])
texto = json.dumps([datos] * 50)

en_dos_pasos = medir(lambda: pedidos.validate_python(json.loads(texto)))
directo = medir(lambda: pedidos.validate_json(texto))
print(directo < en_dos_pasos)  # => True
```

En mis pruebas, el camino en dos pasos tarda en torno a 1,5 veces más. No es un orden de magnitud, pero es gratis: `model_validate_json` y `validate_json` aceptan `str` y `bytes`, así que puedes pasar el cuerpo de la petición tal cual.

Al serializar pasa lo mismo, al revés: `model_dump_json()` escribe el JSON directamente desde el `SchemaSerializer` en Rust, y `json.dumps(modelo.model_dump(mode="json"))` construye antes los `dict` de Python; el capítulo 5 lo mide (entre dos y tres veces más lento). Y el patrón que genera la IA a menudo ni siquiera funciona, porque olvida el `mode="json"`:

```python
pedido = Pedido.model_validate(datos)
try:
    json.dumps(pedido.model_dump())
except TypeError as e:
    print(e)  # => Object of type datetime is not JSON serializable
```

`model_dump()` en modo Python devuelve un `datetime`, que el módulo `json` no sabe escribir. El "arreglo" típico, `json.dumps(..., default=str)`, produce fechas con espacio en vez de `T` y deja de ser compatible con lo que espera el cliente.

## Dónde se va el tiempo al validar

Si ya construyes una vez y validas con el método adecuado, lo que queda es el coste de la propia validación. Tres factores pesan:

**Validadores en Python.** Una restricción declarada (`Field(gt=0)`, `max_length`) se comprueba en Rust. Un `field_validator` es una llamada a una función de Python por cada valor: cruza la frontera Rust → Python, crea los argumentos y vuelve.

```python
class ConRestriccion(BaseModel):
    x: int = Field(gt=0, lt=1000)

class ConValidador(BaseModel):
    x: int

    @field_validator("x")
    @classmethod
    def rango(cls, valor):
        if not 0 < valor < 1000:
            raise ValueError("fuera de rango")
        return valor

numeros = [{"x": i % 999 + 1} for i in range(1000)]
ta_restriccion = TypeAdapter(list[ConRestriccion])
ta_validador = TypeAdapter(list[ConValidador])
proporcion = medir(lambda: ta_validador.validate_python(numeros), veces=50) / medir(
    lambda: ta_restriccion.validate_python(numeros), veces=50)
print(f"validador en Python / restricción: {proporcion:.2f}")
```

En mis pruebas, la versión con validador en Python tardó entre un 15 y un 20 % más: menos de lo que mucha gente espera, porque crear la instancia del modelo cuesta más que la llamada. La diferencia crece con validadores *wrap* o con lógica pesada. La conclusión práctica: usa restricciones declarativas cuando existan (también son las que aparecen en el JSON Schema), y deja los validadores para lo que no se puede declarar. Y nunca hagas entrada/salida en un validador (consultar la base de datos para comprobar que un email no existe): se ejecuta en cada validación, también en tests y al leer de caché.

**Crear instancias.** Un `BaseModel` es un objeto de Python con `__dict__`, `__pydantic_fields_set__` y demás; crearlo cuesta. Si solo necesitas datos validados que vas a pasar a otra capa (por ejemplo, para insertarlos en bloque con SQLAlchemy, capítulo 19), un `TypedDict` validado con `TypeAdapter` devuelve `dict` simples y es bastante más rápido. Lo verás medido en el proyecto del capítulo 9.

**Uniones.** Una unión sin discriminador prueba las opciones una a una (con el modo *smart* del capítulo 4); con un discriminador, salta directa a la correcta. En uniones de muchos modelos, la diferencia es grande.

¿Y `model_construct()`? Crea la instancia **sin validar**, y se suele recomendar "para ir más rápido". El capítulo 6 muestra que, con un modelo pequeño, es más lento que validar: `model_construct` es Python que recorre los campos uno a uno, y la validación recorre los mismos campos en Rust. El caso en que sí gana es otro:

```python
con_lineas = {**datos, "lineas": [datos["lineas"][0]] * 100}
validar_anidado = medir(lambda: Pedido.model_validate(con_lineas), veces=500)
construir_anidado = medir(lambda: Pedido.model_construct(**con_lineas), veces=500)
print(construir_anidado * 5 < validar_anidado)  # => True
```

Con cien líneas anidadas, en mis pruebas `model_construct` ganó por más de veinte veces, pero solo porque no entra en la lista: la deja tal cual. Y ahí está el problema, porque "sin validar" significa también "sin convertir": los anidados se quedan como `dict` y las fechas, como texto.

```python
roto = Pedido.model_construct(creado="ayer", lineas=[{"cantidad": -5}])
print(type(roto.lineas[0]).__name__, roto.creado)  # => dict ayer
```

Úsalo solo con datos que ya sabes válidos y con la forma exacta, por ejemplo al reconstruir un objeto desde tu propia caché serializada (capítulo 6). Con datos externos, nunca.

## Trampas típicas en código generado por IA

Los modelos de lenguaje han visto mucho más código de Pydantic v1 que de v2, y mezclan ambos. Estas son las trampas que más aparecen al revisar código generado, todas comprobadas con la 2.14.

**`Optional` no significa "con valor por defecto".** En v1, `x: Optional[int]` era opcional y valía `None` si no venía. En v2 solo significa "admite `None`": sigue siendo obligatorio.

```python
class Filtro(BaseModel):
    limite: int | None

try:
    Filtro()
except ValidationError as e:
    print(e.errors()[0]["type"])  # => missing
```

Si quieres que pueda faltar, `limite: int | None = None`.

**La API de v1 sigue ahí, pero obsoleta.** `.dict()`, `.json()`, `parse_obj()`, `class Config:` con `orm_mode` funcionan con avisos de obsolescencia que nadie lee y desaparecerán en v3 (que, según el anuncio de octubre de 2026, elimina también `pydantic.v1`):

```python
import warnings

with warnings.catch_warnings(record=True) as avisos:
    warnings.simplefilter("always")
    Item(id=1, nombre="a").dict()
print(type(avisos[0].message).__name__)  # => PydanticDeprecatedSince20
```

Ejecuta los tests con `-W error::pydantic.warnings.PydanticDeprecatedSince20` (o la opción `filterwarnings` de pytest) para que estos usos fallen en vez de avisar.

**Un valor por defecto que se calcula una sola vez.** `creado: datetime = datetime.now()` evalúa `now()` al definir la clase; todas las instancias comparten esa fecha. Lo correcto es `default_factory`:

```python
class Evento(BaseModel):
    mal: datetime = datetime.now()
    bien: datetime = Field(default_factory=datetime.now)

a = Evento()
time.sleep(0.01)
b = Evento()
print(a.mal == b.mal, a.bien == b.bien)  # => True False
```

**Los campos desconocidos se ignoran en silencio.** Por defecto `extra="ignore"`: si un cliente envía `"emial"` en vez de `"email"`, el campo opcional se queda vacío y nadie se entera. En los modelos de **entrada** de una API, `extra="forbid"` convierte la errata en un 422 con el nombre del campo.

```python
class Alta(BaseModel):
    nombre: str
    email: str | None = None

print(Alta.model_validate({"nombre": "ana", "emial": "ana@x.es"}))  # => nombre='ana' email=None
```

**Una instancia ya validada no se revalida.** Si modificas un modelo sin `validate_assignment` y lo pasas a otro, Pydantic lo acepta tal cual, porque `revalidate_instances` vale `"never"` por defecto: confía en que una instancia es válida.

```python
class LineaPositiva(BaseModel):
    cantidad: int = Field(gt=0)

class Carrito(BaseModel):
    lineas: list[LineaPositiva]

linea = LineaPositiva(cantidad=1)
linea.cantidad = -3
print(Carrito(lineas=[linea]).lineas[0].cantidad)  # => -3
```

Las soluciones, de más a menos recomendable: modelos inmutables (`frozen=True`), `validate_assignment=True` en los que se modifican, o `revalidate_instances="always"` en la clase **de la instancia** (`LineaPositiva`, no `Carrito`). Esta última es la más cara: revalida en cada anidamiento.

**Más trampas de rendimiento**, ya vistas en este capítulo: `TypeAdapter` o `create_model` dentro de funciones, `json.loads` + `model_validate` en vez de `model_validate_json`, `json.dumps(model_dump())` en vez de `model_dump_json()`, y `model_construct` "para ir más rápido" con datos de fuera (que, además, puede ser más lento). A esa lista se suma una que verás en el capítulo 24: validar un objeto del ORM con `from_attributes=True` puede disparar una consulta por cada relación perezosa que lea.

## Resumen

- Pydantic tiene dos costes: **construir** el validador (al definir la clase o crear un `TypeAdapter`) y **usarlo**. Construir cuesta cientos de validaciones (capítulo 2); hazlo una vez, a nivel de módulo.
- `defer_build=True` aplaza la construcción al primer uso: ahorra arranque en CLIs y procesos cortos, no en una API, donde FastAPI construye sus propios adaptadores al registrar las rutas.
- `TypeAdapter(...)` o `create_model(...)` en el camino caliente es el error de rendimiento más caro y más frecuente.
- `model_validate_json`/`validate_json` y `model_dump_json` evitan el árbol intermedio de Python: más rápidos y sin errores de fechas.
- Las restricciones declarativas se comprueban en Rust; los validadores en Python cuestan una llamada por valor. Nada de entrada/salida en un validador.
- `model_construct` no valida ni convierte, y no siempre es más rápido (es Python): solo para datos propios ya válidos.
- Mide comparando dos variantes, con calentamiento y el mínimo de varias repeticiones.
- En código generado por IA, revisa: `Optional` sin `= None`, API de v1, `datetime.now()` como valor por defecto, `extra="ignore"` en modelos de entrada e instancias mutadas que no se revalidan.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un compañero dice: «Pydantic está en Rust, así que crear un <code>TypeAdapter</code> en cada petición da igual». ¿Qué parte de su razonamiento es correcta y cuál no?</summary>

Es cierto que la validación ocurre en Rust y es rápida. Pero el constructor de `TypeAdapter` no valida: **genera** el core schema en Python (`GenerateSchema` recorre el tipo, sus anotaciones y sus metadatos) y luego pide a pydantic-core que lo compile en un `SchemaValidator`. Ese trabajo es el mismo que se hace al definir una clase, y es decenas de veces más caro que validar un objeto pequeño; en las pruebas del capítulo, unas cuarenta veces.

Solo se ahorra una parte: si el tipo es un modelo, su validador ya existe y se reutiliza (`TypeAdapter(Item).validator is Item.__pydantic_validator__`). Pero cualquier envoltorio (`list[Item]`, `Item | None`) obliga a construir uno nuevo. Solución: el adaptador a nivel de módulo, o una fábrica con `functools.cache` si el tipo depende de un parámetro.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe una función <code>adaptador(tipo)</code> cacheada y comprueba con <code>medir</code> que validar con ella es mucho más rápido que crear un <code>TypeAdapter</code> en cada llamada.</summary>

```python
from functools import cache

@cache
def adaptador(tipo):
    return TypeAdapter(tipo)

def validar_cacheado(datos):
    return adaptador(list[Item]).validate_python(datos)

cacheado = medir(lambda: validar_cacheado(lote), veces=5000)
print(validar_cacheado(lote)[0].nombre, creando > 10 * cacheado)  # => a True
print(adaptador(list[Item]) is adaptador(list[Item]))  # => True
```

`functools.cache` usa el argumento como clave de un diccionario. Funciona porque `list[Item]` es *hashable* y dos escrituras iguales son iguales (`list[Item] == list[Item]`), así que la segunda llamada encuentra el adaptador ya construido. El coste que queda es una búsqueda en un diccionario, despreciable frente a validar. Cuidado con tipos que no sean *hashables* (por ejemplo, `Annotated` con metadatos que no lo sean): ahí la caché lanzaría `TypeError`, y lo mejor es volver a la constante a nivel de módulo.
</details>

<details class="ej" markdown="1">
<summary>3. Revisas un endpoint generado por IA: lee <code>await request.body()</code>, hace <code>json.loads</code>, valida con <code>Pedido(**datos)</code> y responde con <code>JSONResponse(json.loads(pedido.json()))</code>. Enumera los problemas y reescríbelo.</summary>

Problemas:

- `pedido.json()` es API de v1: funciona con un aviso de obsolescencia y desaparecerá en v3.
- Serializa a texto, lo vuelve a convertir en `dict` con `json.loads` y `JSONResponse` lo serializa otra vez: tres pasadas para producir un JSON.
- Nadie captura el `ValidationError`: un cuerpo inválido produce un 500 en vez de un 422. Y si el JSON es una lista, `Pedido(**datos)` ni siquiera llega a validar: lanza un `TypeError`.
- `json.loads` + `Pedido(**datos)` son dos pasadas donde basta una.
- Y se salta FastAPI: con un parámetro `pedido: Pedido`, FastAPI valida el cuerpo, documenta el esquema en OpenAPI y devuelve el 422 (capítulos 9 y 10 de *FastAPI por dentro*).

Versión corregida, si de verdad necesitas el cuerpo en crudo:

```py
@app.post("/pedidos")
async def crear(request: Request) -> Response:
    try:
        pedido = Pedido.model_validate_json(await request.body())
    except ValidationError as e:
        raise RequestValidationError(e.errors()) from e
    return Response(pedido.model_dump_json(), media_type="application/json")
```

Y la idiomática, que es la que deberías usar casi siempre: `def crear(pedido: Pedido) -> Pedido: return pedido`.
</details>
