# Observabilidad y rendimiento

Cuando una API va lenta en producción, la pregunta "¿por qué?" casi nunca se responde mirando el código. Hace falta saber **qué** petición fue lenta, **dónde** se fue el tiempo (¿la base de datos?, ¿una API externa?, ¿la serialización?, ¿esperando a que el bucle de eventos quedara libre?) y **si** es un caso aislado o le pasa al 5 % de los usuarios. Eso es la observabilidad: que el sistema cuente lo que hace sin que tengas que adivinarlo.

En este capítulo vas a ver la integración nativa de OpenTelemetry que FastAPI trae desde la 0.142, cómo escribir logs estructurados que se puedan cruzar con las trazas, cómo medir latencias sin engañarte con medias y cuáles son los cuellos de botella que aparecen una y otra vez en APIs con FastAPI. Todos los ejemplos se ejecutan sin red: las trazas van a un exportador en memoria del SDK de OpenTelemetry, que viene con `fastapi[standard]`.

## Logs, métricas y trazas

Cada señal responde a una pregunta distinta:

- **Métricas**: números agregados en el tiempo. ¿Cuántas peticiones por segundo? ¿Qué latencia tiene el percentil 99? ¿Cuántos 5xx? Son baratas, se guardan mucho tiempo y sirven para las alertas. No explican un caso concreto.
- **Trazas**: el recorrido de **una** petición, dividido en *spans* (tramos con inicio, fin, atributos y un padre). Responden a "¿dónde se fue el tiempo de esta petición?".
- **Logs**: eventos sueltos con contexto ("cobro rechazado", "token caducado"). Responden a "¿qué pasó exactamente?".

El valor aparece cuando están conectadas: una alerta de latencia (métrica) te lleva a las trazas lentas de ese minuto, y desde una traza saltas a los logs de esa misma petición. Para eso todas tienen que compartir identificadores, y de eso se encarga OpenTelemetry, el estándar abierto que entienden casi todas las herramientas (Grafana, Datadog, Honeycomb, Jaeger…).

## OpenTelemetry nativo en FastAPI

Antes de la 0.142, instrumentar FastAPI significaba instalar `opentelemetry-instrumentation-fastapi`, que envuelve la app en un middleware ASGI. Ese middleware solo ve la petición desde fuera: sabe cuánto tardó, pero no cuánto fue resolver dependencias y cuánto serializar. Desde la 0.142, FastAPI lo hace él mismo, y como lo hace desde dentro, puede abrir spans para cada fase.

El paquete `opentelemetry-api` es una dependencia **obligatoria** de FastAPI (es solo la interfaz, sin implementación). El SDK, que es quien graba y exporta, viene con `fastapi[standard]`. La configuración se pasa con `FastAPI(telemetry={...})`, un `TypedDict` (`TelemetryConfig`, en `fastapi/telemetry/_api.py`) con estas claves:

| Clave | Qué hace | Por defecto |
|---|---|---|
| `tracing` | Spans de peticiones HTTP y conexiones WebSocket | `True` |
| `metrics` | Métricas de peticiones HTTP | `True` |
| `logs` | Logs de fallos de validación y excepciones no capturadas | `True` |
| `operation_spans` | Spans de dependencias, endpoint, serialización y tareas en segundo plano | `True` |
| `exclude` | Función que recibe el `scope` ASGI; si devuelve `True`, esa petición no se instrumenta | `None` |
| `auto_configure` | Añadir exportadores OTLP a partir de las variables `OTEL_*` | `False`, salvo que `FASTAPI_OTEL_AUTO_CONFIGURE=true` |
| `tracer_provider`, `meter_provider`, `logger_provider` | Proveedores propios en lugar de los globales | `None` (usa los globales) |

Si no configuras nada, todo está "activado" pero no cuesta casi nada: antes de cada petición, FastAPI comprueba si los proveedores globales siguen siendo los de relleno que trae la API (`ProxyTracerProvider` y compañía) y, si es así, no crea ni un span. La telemetría solo empieza a grabarse cuando alguien configura un proveedor de verdad: tú en código, otra librería, o FastAPI con `auto_configure`.

Para ver qué se graba, configura un `TracerProvider` del SDK con un exportador en memoria y pásalo en `telemetry`:

```python
from fastapi import BackgroundTasks, Depends, FastAPI
from fastapi.testclient import TestClient
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

exportador = InMemorySpanExporter()
proveedor = TracerProvider()
proveedor.add_span_processor(SimpleSpanProcessor(exportador))
tracer = proveedor.get_tracer("tienda")


def get_db():
    yield "conexión"


def avisar_almacen(pedido_id: int):
    pass


app = FastAPI(telemetry={"tracer_provider": proveedor,
                         "exclude": lambda scope: scope["path"] == "/salud"})


@app.get("/pedidos/{pedido_id}")
def leer_pedido(pedido_id: int, tareas: BackgroundTasks, db: str = Depends(get_db)):
    with tracer.start_as_current_span("calcular_precio") as span:
        span.set_attribute("pedido.id", pedido_id)
    tareas.add_task(avisar_almacen, pedido_id)
    return {"id": pedido_id}


@app.get("/salud")
def salud():
    return {"estado": "ok"}


cliente = TestClient(app)
cliente.get("/pedidos/7")
cliente.get("/salud")

spans = exportador.get_finished_spans()
por_id = {s.context.span_id: s for s in spans}
for s in sorted(spans, key=lambda s: s.start_time):
    padre = por_id[s.parent.span_id].name if s.parent else "-"
    print(f"{s.name:24} padre: {padre}")
```

```text
GET /pedidos/{pedido_id} padre: -
fastapi.dependencies     padre: GET /pedidos/{pedido_id}
fastapi.endpoint         padre: GET /pedidos/{pedido_id}
calcular_precio          padre: fastapi.endpoint
fastapi.serialization    padre: GET /pedidos/{pedido_id}
fastapi.background_task  padre: GET /pedidos/{pedido_id}
```

Fíjate en varias cosas:

- El span raíz se llama `GET /pedidos/{pedido_id}`, con la **plantilla** de la ruta, no con `/pedidos/7`. Es deliberado: si cada id generara un nombre distinto, tendrías millones de "operaciones" distintas y ninguna estadística útil (es el problema de la **cardinalidad**). FastAPI lo renombra en cuanto el router elige la ruta (`_route_selected`).
- Los spans de operación (`fastapi.dependencies`, `fastapi.endpoint`, `fastapi.serialization`, `fastapi.background_task`) salen de `with _operation(...)` repartidos por `fastapi/routing.py`. Llevan el atributo `code.function.name` con el endpoint.
- Tu span `calcular_precio` cuelga de `fastapi.endpoint` aunque el endpoint es `def` y se ejecuta en un hilo del pool: el contexto de OpenTelemetry vive en `contextvars`, y AnyIO los copia al hilo (capítulo 4).
- `/salud` no aparece: lo ha filtrado `exclude`. Los health checks (capítulo 26) llegan cada pocos segundos y solo meterían ruido.

```python
raiz = next(s for s in spans if s.parent is None)
print(raiz.kind.name, raiz.attributes["http.route"], raiz.attributes["http.response.status_code"])  # => SERVER /pedidos/{pedido_id} 200
print(len({s.context.trace_id for s in spans}))  # => 1
print(any(s.name.startswith("GET /salud") for s in spans))  # => False
```

Todos los spans comparten el mismo `trace_id`: así sabe la herramienta que forman una sola petición. Si tu API llama a otra con un cliente instrumentado, ese id viaja en la cabecera `traceparent` y la traza continúa en el otro servicio.

### Métricas y logs

Con un `MeterProvider`, FastAPI registra dos instrumentos con los nombres de las convenciones semánticas de OpenTelemetry: `http.server.request.duration` (un histograma, en segundos) y `http.server.active_requests`. Los atributos incluyen `http.route`, de nuevo con la plantilla:

```python
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import InMemoryMetricReader

lector = InMemoryMetricReader()
app_metricas = FastAPI(telemetry={"meter_provider": MeterProvider(metric_readers=[lector])})


@app_metricas.get("/items/{item_id}")
async def leer_item(item_id: int):
    return {"item_id": item_id}


cliente_m = TestClient(app_metricas)
cliente_m.get("/items/1")
cliente_m.get("/items/no-es-un-numero")

metricas = lector.get_metrics_data().resource_metrics[0].scope_metrics[0].metrics
print(sorted(m.name for m in metricas))  # => ['http.server.active_requests', 'http.server.request.duration']
duracion = next(m for m in metricas if m.name == "http.server.request.duration")
print(sorted(p.attributes["http.response.status_code"] for p in duracion.data.data_points))  # => [200, 422]
```

Con un `LoggerProvider`, FastAPI emite un log `WARN` (`fastapi.validation.failed`) por cada fallo de validación, con la ruta y el número de errores pero sin los datos inválidos, que podrían ser sensibles, y uno `ERROR` (`http.server.request.exception`) por cada excepción no capturada, con su traceback.

### Exportar de verdad

En producción, en lugar del exportador en memoria, los datos se envían por OTLP a un colector o a tu proveedor. La forma más corta, desde la 0.143, son variables de entorno:

```bash
export FASTAPI_OTEL_AUTO_CONFIGURE=true
export OTEL_SERVICE_NAME=api-pedidos
export OTEL_EXPORTER_OTLP_ENDPOINT=https://colector.example.com
```

Por dentro (`fastapi/telemetry/_runtime.py`), FastAPI envuelve el lifespan: al recibir `lifespan.startup` crea los exportadores OTLP (solo admite el protocolo `http/protobuf`) y, al apagarse, vacía lo pendiente con `force_flush`. Dos consecuencias: la configuración se hace **en cada worker** (capítulo 26), y si un SIGKILL corta el apagado se pierden las últimas trazas. Si otra librería ya exporta, deja `auto_configure` desactivado para no duplicar datos. Y si en el middleware ASGI de la pila encuentra el `OpenTelemetryMiddleware` de la instrumentación antigua, FastAPI desactiva su propio tracing, sus métricas y sus logs para no grabar todo dos veces.

## Logging estructurado

Un log como `Cobro iniciado para el pedido 7` es fácil de leer y difícil de consultar. Cuando tienes 20 réplicas escribiendo miles de líneas por segundo, lo que necesitas es poder filtrar "todos los logs de esta petición" o "los cobros de más de 1000 €". La solución es escribir cada línea como un JSON con campos fijos, y añadir a todas dos identificadores: el de la petición y el de la traza.

No hace falta ninguna librería: basta un `Formatter` del módulo `logging` y una `ContextVar` (capítulo 21 de *Python por dentro*) que un middleware ASGI puro (capítulo 18) rellena al empezar cada petición. Usamos ASGI puro y no `BaseHTTPMiddleware` para que la variable de contexto llegue sin sorpresas al endpoint:

```python
import contextvars
import io
import json
import logging
import time
import uuid

from opentelemetry import trace

id_peticion = contextvars.ContextVar("id_peticion", default=None)


class FormatoJSON(logging.Formatter):
    def format(self, registro):
        datos = {"nivel": registro.levelname, "mensaje": registro.getMessage(),
                 "id_peticion": id_peticion.get()}
        contexto = trace.get_current_span().get_span_context()
        if contexto.is_valid:
            datos["trace_id"] = format(contexto.trace_id, "032x")
        datos.update(getattr(registro, "campos", {}))
        if registro.exc_info:
            datos["excepcion"] = self.formatException(registro.exc_info)
        return json.dumps(datos, ensure_ascii=False)


class IdPeticionMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        recibido = dict(scope["headers"]).get(b"x-request-id", b"").decode("latin-1")
        valor = recibido[:64] if recibido.isalnum() else uuid.uuid4().hex
        token = id_peticion.set(valor)
        inicio, estado = time.perf_counter(), 500

        async def send_con_id(mensaje):
            nonlocal estado
            if mensaje["type"] == "http.response.start":
                estado = mensaje["status"]
                mensaje["headers"] = [*mensaje.get("headers", []), (b"x-request-id", valor.encode())]
            await send(mensaje)

        try:
            await self.app(scope, receive, send_con_id)
        finally:
            ms = (time.perf_counter() - inicio) * 1000
            log.info("petición", extra={"campos": {"ruta": scope["path"], "estado": estado, "ms": round(ms, 1)}})
            id_peticion.reset(token)


salida = io.StringIO()  # en producción, sys.stdout
manejador = logging.StreamHandler(salida)
manejador.setFormatter(FormatoJSON())
log = logging.getLogger("tienda")
log.addHandler(manejador)
log.setLevel(logging.INFO)
log.propagate = False

app_logs = FastAPI(telemetry={"tracer_provider": proveedor})
app_logs.add_middleware(IdPeticionMiddleware)


@app_logs.get("/pagar")
def pagar():
    log.info("cobro iniciado", extra={"campos": {"importe": 30}})
    return {"ok": True}


exportador.clear()
r = TestClient(app_logs).get("/pagar", headers={"X-Request-ID": "abc123"})
print(r.headers["x-request-id"])  # => abc123
lineas = [json.loads(linea) for linea in salida.getvalue().splitlines()]
print(lineas[0]["mensaje"], lineas[0]["importe"], lineas[0]["id_peticion"])  # => cobro iniciado 30 abc123
print(lineas[1]["ruta"], lineas[1]["estado"])  # => /pagar 200
traza = format(exportador.get_finished_spans()[-1].context.trace_id, "032x")
print(all(linea["trace_id"] == traza for linea in lineas))  # => True
```

Detalles que importan:

- El `X-Request-ID` que llega del cliente se acepta solo si es alfanumérico y se recorta: es una entrada no confiable que acaba en tus logs. Si no viene, se genera uno. Devolverlo en la respuesta permite que alguien de soporte busque "la petición `abc123`".
- El middleware queda **dentro** del span de la petición, porque FastAPI abre ese span en `FastAPI.__call__`, antes de toda la pila de middleware. Por eso la línea "petición" también lleva el `trace_id`.
- La línea final con ruta, estado y milisegundos es un log de acceso hecho por ti. El de Uvicorn se escribe desde el servidor, fuera de la app, sin tus campos; con esto puedes desactivarlo (`--no-access-log`).
- `log.exception(...)` dentro de un `except` añade el traceback como un campo más, en una sola línea: imprescindible para que el recolector no parta un traceback en 30 líneas sueltas.

## Medir latencias: percentiles, no medias

La media es la peor forma de resumir latencias. Imagina 100 peticiones, 97 de 10 ms y 3 de 900 ms (por ejemplo, las que esperaron una conexión libre del pool):

```python
import statistics

latencias = [10.0] * 97 + [900.0] * 3
percentiles = statistics.quantiles(latencias, n=100, method="inclusive")
print(round(statistics.mean(latencias), 1))  # => 36.7
print(statistics.median(latencias), percentiles[94], percentiles[98])  # => 10.0 10.0 900.0
```

La media dice 36,7 ms, un número que no ha vivido ninguna petición. La mediana (p50) dice que lo típico son 10 ms, y el p99 dice que una de cada cien tarda casi un segundo. Si cada página hace 10 peticiones a tu API, ese 1 % se convierte en que alrededor de una de cada diez páginas va lenta. Por eso se vigilan p50, p95 y p99, y por eso el histograma `http.server.request.duration` guarda la distribución, no solo la suma.

Otro matiz importante: **dónde** mides. El tiempo que mide un middleware empieza cuando la app recibe la petición. Si el bucle de eventos estaba bloqueado, la petición pudo esperar mucho antes de llegar ahí, y ese tiempo no aparece en tus métricas, pero sí en las del balanceador. Si el balanceador ve 800 ms y tu app 20 ms, la diferencia es cola: bucle bloqueado, workers saturados o `--limit-concurrency`.

## Los cuellos de botella típicos, vistos desde producción

Los cuellos de botella de una API con FastAPI son casi siempre los mismos cuatro, y cada uno tiene su capítulo: el bucle de eventos bloqueado (capítulo 4), la serialización sin tipo de retorno (capítulo 11), el pool de conexiones agotado y el N+1 (capítulo 23). Allí está el mecanismo y cómo reproducirlo. Aquí interesa otra pregunta: cuando pasa en producción, con tráfico real y sin un depurador, **¿qué señal te lo dice?** Cada uno deja una huella distinta en las métricas y en las trazas, y saber leerla es lo que separa "la API va lenta" de "esta ruta bloquea el bucle".

## Cuello de botella 1: el bucle de eventos bloqueado

Una llamada bloqueante (`requests.get`, un driver síncrono, `time.sleep`, un cálculo largo) dentro de un `async def` para el bucle entero del worker (capítulo 4, donde lo mides con peticiones simultáneas y con el modo *debug* de asyncio). Es el más traicionero de detectar en producción, porque **no aparece donde lo buscas**:

- En las trazas, el span de la ruta culpable dura lo que dura el bloqueo, y nada más. Las peticiones que llegan durante el bloqueo ni siquiera han entrado en `FastAPI.__call__`: su span raíz empieza tarde y parece rápido.
- En `http.server.request.duration` pasa lo mismo: la espera ocurre antes de que la app mida nada. Lo que sí la ve es el balanceador (la diferencia entre su latencia y la tuya, sección anterior).
- La pista más clara en las trazas es la contraria: spans de rutas que no hacen nada pesado (un `/salud`, un `GET` trivial) con duraciones de cientos de milisegundos de vez en cuando, siempre a la vez que una ruta concreta.

Como la espera no se ve desde dentro de una petición, se mide **desde dentro del bucle**. Una tarea que duerme un intervalo fijo y anota cuánto tarda de más en despertar te da el *retraso del bucle* (*event loop lag*): si alguien lo bloquea 150 ms, la tarea despierta 150 ms tarde. Con un histograma de OpenTelemetry, ese retraso se convierte en una métrica más:

```python
import asyncio

lector_bucle = InMemoryMetricReader()
medidor = MeterProvider(metric_readers=[lector_bucle]).get_meter("tienda")
retraso_bucle = medidor.create_histogram("app.event_loop.lag", unit="s")


async def vigilar_bucle(intervalo=0.02, vueltas=10):
    for _ in range(vueltas):  # en producción, while True, lanzada en el lifespan
        inicio = time.perf_counter()
        await asyncio.sleep(intervalo)
        retraso_bucle.record(time.perf_counter() - inicio - intervalo)


async def endpoint_que_bloquea():
    await asyncio.sleep(0.05)
    time.sleep(0.15)  # el error: E/S síncrona dentro de async def


async def simular():
    await asyncio.gather(vigilar_bucle(), endpoint_que_bloquea())


asyncio.run(simular())
punto = lector_bucle.get_metrics_data().resource_metrics[0].scope_metrics[0].metrics[0].data.data_points[0]
print(punto.count, punto.max > 0.1)  # => 10 True
```

En condiciones normales el retraso son décimas de milisegundo; un pico por encima de 100 ms significa que algo ha tenido el bucle parado ese tiempo. En producción, la tarea se lanza en el lifespan (capítulo 14) con un intervalo de, por ejemplo, medio segundo, y se cancela al apagar. Una alerta sobre el p99 de `app.event_loop.lag` avisa del problema antes que los usuarios; para saber **qué** código bloquea, el siguiente paso es el perfilador por muestreo del final del capítulo.

## Cuello de botella 2: la serialización

Desde la 0.130, si el endpoint declara un tipo de retorno o `response_model` de Pydantic **y** no hay ni un `response_class` explícito ni una `default_response_class` en la app o el router, FastAPI genera los bytes JSON directamente con `TypeAdapter.dump_json`, en Rust. En cualquier otro caso pasa por Python: `dump_python(mode="json")` y el `render` de la clase, o `jsonable_encoder` y `json.dumps` si no hay modelo. La diferencia, medida en el capítulo 11, es de un orden de magnitud en listas grandes.

En una traza se ve sin necesidad de medir nada: es el span `fastapi.serialization`. En una ruta sana es una fracción pequeña del total; si en un listado se lleva la mitad del tiempo de la petición, mira si la ruta tiene tipo de retorno y si alguien puso una clase de respuesta "por si acaso". Y si además debajo de `fastapi.serialization` aparecen consultas a la base de datos, la validación de la respuesta está leyendo relaciones perezosas del ORM: es el N+1 de la sección siguiente, disfrazado.

## Cuello de botella 3: la base de datos

**El pool agotado.** El pool de SQLAlchemy presta un número limitado de conexiones (capítulo 23; el cálculo por workers, capítulo 26). Cuando todas están prestadas, la siguiente petición espera hasta `pool_timeout` y después falla. Desde fuera parece que "la API se cuelga a ratos". En las trazas tiene una forma característica: un span de endpoint largo con un **hueco** al principio, sin ninguna consulta dentro, seguido de una consulta rápida. El tiempo se fue esperando la conexión, no ejecutando SQL. Como métrica, publica el estado del pool: `motor.pool.checkedout()` (conexiones prestadas) frente a `pool_size + max_overflow`. Si la curva de prestadas toca el techo a la vez que sube el p99, ya tienes la causa; queda averiguar quién retiene las conexiones (casi siempre, una llamada lenta a otra API con la sesión abierta).

**N+1.** Recorrer una lista y tocar una relación perezosa en cada elemento lanza una consulta por elemento (capítulo 23, donde también lo cuentas en los tests). En producción lo detectas porque cada consulta es un span: la integración de OpenTelemetry para SQLAlchemy (`opentelemetry-instrumentation-sqlalchemy`, paquete aparte) los crea por ti. Para ver qué hace por dentro, basta con dos eventos de SQLAlchemy que abren y cierran un span alrededor de cada sentencia:

```python
from sqlalchemy import ForeignKey, create_engine, event, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, relationship
from sqlalchemy.pool import StaticPool


class Base(DeclarativeBase):
    pass


class Autor(Base):
    __tablename__ = "autores"
    id: Mapped[int] = mapped_column(primary_key=True)
    libros: Mapped[list["Libro"]] = relationship()


class Libro(Base):
    __tablename__ = "libros"
    id: Mapped[int] = mapped_column(primary_key=True)
    autor_id: Mapped[int] = mapped_column(ForeignKey("autores.id"))


bd = create_engine("sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False})
Base.metadata.create_all(bd)
with Session(bd) as sesion:
    sesion.add_all([Autor(libros=[Libro(), Libro()]) for _ in range(10)])
    sesion.commit()


@event.listens_for(bd, "before_cursor_execute")
def abrir_span(conn, cursor, sentencia, parametros, contexto, executemany):
    contexto._span = tracer.start_span(sentencia.split()[0], attributes={"db.query.text": sentencia})


@event.listens_for(bd, "after_cursor_execute")
def cerrar_span(conn, cursor, sentencia, parametros, contexto, executemany):
    contexto._span.end()


app_bd = FastAPI(telemetry={"tracer_provider": proveedor})


@app_bd.get("/autores")
def listar_autores():
    with Session(bd) as sesion:
        return [{"id": a.id, "libros": len(a.libros)} for a in sesion.scalars(select(Autor))]


exportador.clear()
TestClient(app_bd).get("/autores")
spans = exportador.get_finished_spans()
por_id = {s.context.span_id: s for s in spans}
consultas = [s for s in spans if s.name == "SELECT"]
print(len(consultas), {por_id[s.parent.span_id].name for s in consultas})  # => 11 {'fastapi.endpoint'}
```

`tracer.start_span` (no `start_as_current_span`) crea un span hijo del span actual sin cambiar el contexto, que es lo que hace falta cuando el inicio y el fin están en dos funciones distintas. El contexto de ejecución de SQLAlchemy (`contexto`) es el mismo objeto en los dos eventos, así que sirve para llevar el span de uno a otro. Y aunque el endpoint es `def` y se ejecuta en un hilo, las consultas cuelgan de `fastapi.endpoint` porque AnyIO copia los `contextvars` al hilo.

En la herramienta de trazas, un N+1 es inconfundible: una escalera de once spans `SELECT` casi idénticos, uno detrás de otro, bajo el mismo padre. Ninguno es lento por sí solo, así que no aparece en la lista de "consultas lentas" de la base de datos; lo que delata el problema es el **número** de spans por petición. Algunas herramientas permiten alertar sobre eso directamente, y si no, un contador propio de consultas por ruta lo convierte en métrica.

## Perfilar

Cuando las trazas te dicen que el tiempo se va **dentro** del endpoint pero no en una consulta, toca perfilar (capítulo 22 de *Python por dentro*). Para una petición concreta en local, `cProfile` alrededor de una llamada a la app basta. Con `ASGITransport` de httpx2 (capítulo 24) todo ocurre en el hilo principal:

```python
import cProfile
import pstats

import httpx2

app_perfil = FastAPI()


def calcular_informe():
    return sum(i * i for i in range(300_000))


@app_perfil.get("/informe")
async def informe():
    return {"total": calcular_informe()}


async def una_peticion():
    transporte = httpx2.ASGITransport(app=app_perfil)
    async with httpx2.AsyncClient(transport=transporte, base_url="http://test") as c:
        return await c.get("/informe")


with cProfile.Profile() as perfil:
    asyncio.run(una_peticion())

funciones = {nombre for (_, _, nombre) in pstats.Stats(perfil).stats}
print("calcular_informe" in funciones)  # => True
```

En un informe real usarías `pstats.Stats(perfil).sort_stats("cumulative").print_stats(15)`. Verás mucho ruido de asyncio, Starlette y FastAPI; busca tus funciones. Un detalle curioso del código de FastAPI: `run_endpoint_function` es una función de nivel superior en `fastapi/routing.py` y no una interna, y un comentario explica que es para facilitar el perfilado de los endpoints.

En producción, `cProfile` frena demasiado. Usa un perfilador por **muestreo**, que se engancha al proceso sin reiniciarlo: `py-spy` (paquete aparte) o, con Python 3.15, el de la biblioteca estándar:

```bash
# Python 3.15: 30 segundos de muestras de un worker, como flame graph
python -m profiling.sampling attach --duration 30 --flamegraph -o perfil.html 12345

# Antes de la 3.15
py-spy record --pid 12345 --duration 30 -o perfil.svg
```

El `12345` es el PID de un **worker**, no del supervisor de Uvicorn, que no ejecuta tu código (capítulo 26). La opción `--async-aware` del perfilador de la 3.15 reconstruye las pilas de las tareas de asyncio, útil para ver qué corrutinas están esperando.

## Resumen

- Métricas para alertar, trazas para localizar el tiempo de una petición, logs para el detalle; conectadas por `trace_id`.
- `FastAPI(telemetry={...})` (0.142) graba trazas, métricas y logs con OpenTelemetry. Claves: `tracing`, `metrics`, `logs`, `operation_spans`, `exclude`, `auto_configure` y los tres proveedores. Sin proveedor configurado, no graba nada.
- El span raíz usa la plantilla de la ruta; debajo, `fastapi.dependencies`, `fastapi.endpoint`, `fastapi.serialization` y `fastapi.background_task`. Las métricas son `http.server.request.duration` y `http.server.active_requests`.
- `FASTAPI_OTEL_AUTO_CONFIGURE=true` (0.143) más las variables `OTEL_*` configura OTLP en el arranque de cada worker.
- Logs en JSON con un `Formatter`, un id de petición en una `ContextVar` rellenada por un middleware ASGI puro y el `trace_id` del span actual.
- Vigila percentiles (p50, p95, p99), no medias. La cola antes de la app no se ve desde dentro.
- Cuellos de botella típicos: bloqueo del bucle en `async def` (no se ve en las trazas; mide el retraso del bucle), serialización sin camino rápido (span `fastapi.serialization` grande), pool agotado (hueco sin consultas al principio del endpoint) y N+1 (escalera de spans `SELECT`).
- Perfila en local con `cProfile`; en producción, por muestreo (`py-spy`, `profiling.sampling` en la 3.15) sobre un worker.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Tu dashboard muestra una latencia media estable de 40 ms, pero los usuarios se quejan de que la app "a veces se queda pensando". ¿Qué mirarías y por qué?</summary>

La media mezcla las peticiones rápidas con las lentas y esconde la cola: 97 peticiones de 10 ms y 3 de 900 ms dan una media de unos 37 ms. Mira los percentiles altos (p95, p99) de `http.server.request.duration`, por ruta: probablemente una ruta concreta tiene un p99 de cientos de milisegundos.

Después compara con la latencia que mide el balanceador. Si el balanceador ve mucho más que la app, el tiempo se pierde antes de que la petición llegue a FastAPI: un bucle de eventos bloqueado o workers saturados. Si coinciden, abre las trazas más lentas de esa ruta y mira qué span se lleva el tiempo: una consulta, una llamada externa o el propio endpoint.
</details>

<details class="ej" markdown="1">
<summary>2. La ruta <code>/informe</code> tarda unos 50 ms y el endpoint no hace casi nada. Usa el exportador en memoria para averiguar qué span de operación se lleva el tiempo</summary>

Haz una petición, recoge sus spans y quédate con el de operación (`fastapi.*`) que más dura. `start_time` y `end_time` están en nanosegundos:

```python
async def cliente_externo():
    await asyncio.sleep(0.05)  # simula una llamada lenta a otra API
    return "datos"


app_informe = FastAPI(telemetry={"tracer_provider": proveedor})


@app_informe.get("/informe")
async def informe(datos: str = Depends(cliente_externo)):
    return {"datos": datos}


exportador.clear()
TestClient(app_informe).get("/informe")
spans = exportador.get_finished_spans()
raiz = next(s for s in spans if s.parent is None)
operaciones = [s for s in spans if s.name.startswith("fastapi.")]
lento = max(operaciones, key=lambda s: s.end_time - s.start_time)
print(lento.name, lento.attributes["code.function.name"].endswith("informe"))  # => fastapi.dependencies True
print((lento.end_time - lento.start_time) / (raiz.end_time - raiz.start_time) > 0.8)  # => True
```

El tiempo se va resolviendo dependencias, no en el endpoint ni en la serialización. Fíjate en el límite de la instrumentación nativa: `fastapi.dependencies` es **un solo span para todo el árbol** de dependencias de la ruta, y su `code.function.name` es el endpoint, no la dependencia lenta. Si la ruta tiene cinco dependencias, sabes que una de ellas tarda, pero no cuál. El siguiente paso es abrir un span propio dentro de las dependencias sospechosas (`with tracer.start_as_current_span("cliente_externo"):`) o instrumentar el cliente HTTP, para que la llamada externa aparezca como hijo con su propia duración. Es el mismo razonamiento que con la base de datos: la telemetría de FastAPI te dice en qué fase está el problema; tus spans, en qué línea.
</details>

<details class="ej" markdown="1">
<summary>3. Has activado la telemetría nativa y tu factura del proveedor de observabilidad se ha triplicado. La mitad de los spans son de <code>/salud</code> y <code>/metrics</code>. ¿Qué cambias?</summary>

Primero, excluye esas rutas: `FastAPI(telemetry={"exclude": lambda scope: scope["path"] in {"/salud", "/metrics"}})`. La función recibe el `scope` ASGI, así que puedes usar cualquier dato de la petición, pero que sea barata: se ejecuta en cada petición.

Segundo, decide si necesitas los spans de operación. Con `"operation_spans": False` cada petición genera un solo span en lugar de cuatro o cinco. Pierdes el desglose entre dependencias, endpoint y serialización, pero conservas la duración total y el estado.

Tercero, el muestreo, que no es cosa de FastAPI sino del `TracerProvider`: por ejemplo, `TracerProvider(sampler=ParentBased(TraceIdRatioBased(0.1)))`, de `opentelemetry.sdk.trace.sampling`, guarda una de cada diez trazas. Las métricas no se ven afectadas por el muestreo, así que tus percentiles siguen siendo exactos. Y, según la documentación de FastAPI, los logs de excepciones se graban aunque la traza no se muestree.
</details>
