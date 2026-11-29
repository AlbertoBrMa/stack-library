# Producción

En tu portátil, `fastapi dev` lo hace todo por ti: un proceso, recarga automática, sin proxy delante y sin nadie que mande señales de apagado. En producción hay un balanceador que reenvía las peticiones, un orquestador que arranca y mata contenedores y varios procesos que no comparten memoria. De ahí salen casi todos los bugs que "solo pasan en producción": la IP del cliente siempre es la del proxy, redirecciones a `http://` en una web con HTTPS, 502 esporádicos o peticiones cortadas en cada despliegue.

En este capítulo vas a ver qué hace `fastapi run` y qué le pasa a Uvicorn, cómo funcionan sus workers, cómo se fía de un proxy, qué tiempos de espera tiene y en qué orden se apaga. Todo lo que se afirma sobre opciones y valores por defecto está comprobado en el código de Uvicorn 0.55 (`uvicorn/config.py`, `uvicorn/main.py` y `uvicorn/server.py`) y de fastapi-cli 0.0.34.

## De `fastapi dev` a `fastapi run`

El problema que resuelve la CLI de FastAPI es pequeño: no tener que recordar la cadena de import ni las opciones de Uvicorn. Por dentro, `fastapi run` hace tres cosas:

1. Descubre la app: usa la ruta que le pases, el `entrypoint` de `[tool.fastapi]` en `pyproject.toml` (capítulo 1) o prueba `main.py`, `app.py`, `api.py` y sus equivalentes dentro de `app/`. Dentro del módulo busca una variable `app` o `api`.
2. Ajusta el `PYTHONPATH` para que ese módulo se pueda importar.
3. Llama a `uvicorn.run(...)` con la cadena de import y unas pocas opciones.

Las opciones de `fastapi run` (compruébalas tú con `fastapi run --help`) son estas: `--host` (por defecto `0.0.0.0`), `--port` (por defecto 8000, o la variable de entorno `PORT`), `--reload` (desactivada), `--workers`, `--root-path`, `--app`, `--entrypoint`, `--proxy-headers/--no-proxy-headers` (activadas) y `--forwarded-allow-ips`. `fastapi dev` es lo mismo con recarga y escuchando en `127.0.0.1`.

Fíjate en lo que **no** está: ni `--timeout-keep-alive`, ni `--timeout-graceful-shutdown`, ni `--limit-concurrency`. En fastapi-cli 0.0.34, `run` solo le pasa a `uvicorn.run` el host, el puerto, la recarga, los workers, el `root_path` y las dos opciones del proxy. Si necesitas ajustar tiempos de espera, lanza Uvicorn directamente. Estas dos órdenes son equivalentes, salvo por esos ajustes:

```bash
fastapi run app/main.py --workers 4 --forwarded-allow-ips 10.0.0.0/8

uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4 \
    --forwarded-allow-ips 10.0.0.0/8 \
    --timeout-keep-alive 75 --timeout-graceful-shutdown 20
```

Ojo con las variables de entorno: el CLI de Uvicorn lee cualquier opción de una variable `UVICORN_*` (usa `auto_envvar_prefix` de Click), pero `fastapi run` no pasa por ese CLI, así que con él no funcionan. Con los dos funcionan las que lee la propia clase `Config`: `WEB_CONCURRENCY` (workers, si no indicas `--workers`) y `FORWARDED_ALLOW_IPS`.

Puedes ver los valores por defecto creando un `Config` sin servidor:

```python
import uvicorn
from fastapi import FastAPI

app = FastAPI()
config = uvicorn.Config(app)
print(config.timeout_keep_alive)  # => 5
print(config.timeout_graceful_shutdown)  # => None
print(config.forwarded_allow_ips)  # => 127.0.0.1,::1
print(config.backlog, config.limit_concurrency)  # => 2048 None
```

## Workers: varios procesos, nada compartido

Un proceso de Python ejecuta Python en un solo núcleo a la vez (capítulo 20 de *Python por dentro*), así que para aprovechar una máquina de 8 núcleos con una API que gasta CPU (serializar, validar, hashear contraseñas) necesitas varios procesos. Eso es `--workers N`.

Con más de un worker, Uvicorn arranca un **supervisor** (`uvicorn/supervisors/multiprocess.py`):

- El proceso padre abre el socket y hace `bind` **una vez**.
- Crea N procesos hijos con el contexto `spawn` de `multiprocessing` (`uvicorn/_subprocess.py`). `spawn` arranca un intérprete limpio: cada hijo **importa tu módulo desde cero**, crea su propia app y ejecuta su propio lifespan.
- Todos los hijos aceptan conexiones del mismo socket heredado, y es el sistema operativo quien reparte cada conexión nueva a uno de ellos.
- El padre no atiende peticiones: comprueba cada poco que los hijos responden por una tubería (un *ping* con un plazo de `--timeout-worker-healthcheck`, 5 s por defecto) y vuelve a arrancar los que mueren o se cuelgan. Con `SIGHUP` reinicia todos uno a uno, y con `SIGTTIN`/`SIGTTOU` añade o quita uno.

La consecuencia más importante es que **los workers no comparten memoria**. Todo lo que guardes en una variable global, en `app.state` o en un `functools.cache` existe N veces, una por proceso:

```py
contador = 0  # cada worker tiene el suyo

@app.post("/visitas")
def visita():
    global contador
    contador += 1
    return {"visitas": contador}  # con 4 workers, cada petición ve un número distinto
```

Es el mismo problema del gestor de conexiones de WebSocket (capítulo 21) y de un limitador de peticiones en memoria: con varios workers (o varias réplicas) el estado compartido tiene que vivir fuera, en Redis o en la base de datos. Lo mismo vale para el lifespan: si abre un pool de conexiones, hay N pools.

Si has visto Gunicorn con `-k uvicorn.workers.UvicornWorker`, es la forma antigua de supervisar procesos; en la 0.55 ese módulo está obsoleto (remite al paquete `uvicorn-worker`) y el supervisor propio de Uvicorn basta.

## Cuántos workers usar

No hay un número mágico, pero sí un razonamiento:

- **Un worker async aguanta mucha E/S.** Si tu API pasa casi todo el tiempo esperando a la base de datos o a otras APIs con `await`, un solo proceso atiende cientos de peticiones a la vez. Más workers solo ayudan cuando hay CPU que repartir.
- **El tope razonable es un worker por núcleo** disponible para el contenedor. Más procesos que núcleos solo añaden cambios de contexto y memoria.
- **Cada worker multiplica la memoria** (la app, sus imports y sus cachés) y **las conexiones a la base de datos**.

Esto último es lo que más se olvida. El pool por defecto de SQLAlchemy (`QueuePool`) admite 5 conexiones fijas más 10 extra:

```python
import inspect
from sqlalchemy.pool import QueuePool

defecto = inspect.signature(QueuePool.__init__).parameters
print(defecto["pool_size"].default, defecto["max_overflow"].default)  # => 5 10


def conexiones_maximas(replicas, workers, pool_size=5, max_overflow=10):
    return replicas * workers * (pool_size + max_overflow)


print(conexiones_maximas(replicas=3, workers=4))  # => 180
```

Tres réplicas con cuatro workers cada una pueden abrir 180 conexiones, y PostgreSQL trae `max_connections = 100` por defecto. Cuando el tráfico sube, la base de datos empieza a rechazar conexiones mucho antes de que la CPU de tu API se despeine (lo verás en el capítulo 27).

En la práctica:

- **Con Kubernetes o un orquestador parecido**, lo habitual es **un worker por contenedor** y escalar con réplicas. El orquestador ya es tu supervisor: reinicia lo que muere y reparte la carga, y cada contenedor tiene límites de CPU y memoria fáciles de razonar.
- **En una máquina virtual o un contenedor único**, `--workers` igual al número de núcleos (o algo menos si comparte máquina con otras cosas).

No calcules el número con `os.process_cpu_count()`: respeta la afinidad de CPU, pero no la cuota de un contenedor (con `docker run --cpus=2` puede devolver los 16 núcleos de la máquina). Fíjalo con `--workers` o `WEB_CONCURRENCY`.

## Detrás de un proxy: X-Forwarded-For y X-Forwarded-Proto

En producción casi nunca hablas con el cliente directamente. Hay un proxy (Nginx, Traefik, el balanceador de tu nube) que termina el TLS y te reenvía la petición por HTTP. Para Uvicorn, el cliente que se conecta es el proxy, así que `request.client.host` sería siempre su IP y `request.url.scheme` siempre `http`.

El proxy lo compensa añadiendo cabeceras: `X-Forwarded-For` con la IP original (cada proxy de la cadena añade la suya al final) y `X-Forwarded-Proto` con el esquema original. Pero cualquiera puede enviar esas cabeceras, así que **solo hay que creerlas si vienen de un proxy de confianza**. De eso se encarga `ProxyHeadersMiddleware` (`uvicorn/middleware/proxy_headers.py`), que Uvicorn pone delante de tu app cuando `proxy_headers` está activado, que es lo normal:

1. Si la IP que se conecta **no** está en `forwarded_allow_ips`, no toca nada.
2. Si lo está, cambia `scope["scheme"]` según `X-Forwarded-Proto` y recorre `X-Forwarded-For` **de derecha a izquierda** saltándose las IP de confianza: la primera que no lo sea es el cliente real.

Es un middleware ASGI puro (capítulo 18), así que puedes probarlo sin servidor. `TestClient` permite elegir la dirección del "cliente" que se conecta:

```python
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient
from uvicorn.middleware.proxy_headers import ProxyHeadersMiddleware

app = FastAPI()


@app.get("/quien")
def quien(request: Request):
    return {"ip": request.client.host, "esquema": request.url.scheme}


envuelta = ProxyHeadersMiddleware(app, trusted_hosts="10.0.0.0/8")
cabeceras = {"X-Forwarded-For": "203.0.113.7, 10.0.0.9", "X-Forwarded-Proto": "https"}

desde_proxy = TestClient(envuelta, client=("10.0.0.5", 41000))
print(desde_proxy.get("/quien", headers=cabeceras).json())  # => {'ip': '203.0.113.7', 'esquema': 'https'}

desde_fuera = TestClient(envuelta, client=("198.51.100.1", 41000))
print(desde_fuera.get("/quien", headers=cabeceras).json())  # => {'ip': '198.51.100.1', 'esquema': 'http'}
```

El proxy `10.0.0.5` es de confianza y `10.0.0.9` (otro proxy intermedio) también, así que el cliente real es `203.0.113.7`. Desde fuera de la red, las mismas cabeceras se ignoran: así un atacante no puede hacerse pasar por otra IP para saltarse un límite de peticiones.

Por defecto, Uvicorn solo confía en `127.0.0.1` y `::1`. Eso funciona si Nginx está en la misma máquina, pero en Docker o Kubernetes el proxy tiene otra IP y las cabeceras se ignoran **sin ningún aviso**. Los síntomas son sutiles: los logs muestran la IP del balanceador y las redirecciones salen con `http://`. Por ejemplo, la redirección de `redirect_slashes` (capítulo 7):

```python
@app.get("/pedidos")
def pedidos():
    return []


def redireccion(confianza):
    cliente = TestClient(ProxyHeadersMiddleware(app, trusted_hosts=confianza),
                         client=("10.0.0.5", 41000), follow_redirects=False)
    return cliente.get("/pedidos/", headers={"X-Forwarded-Proto": "https"}).headers["location"]


print(redireccion("127.0.0.1,::1"))  # => http://testserver/pedidos
print(redireccion("10.0.0.0/8"))  # => https://testserver/pedidos
```

Con la confianza por defecto, el navegador recibe una redirección a `http://`, que en el mejor caso cuesta un salto extra y en el peor se bloquea como contenido mixto. La solución es `--forwarded-allow-ips` con la red de tus proxies. Existe el comodín `*` ("confía en todo"), aceptable solo si tu contenedor es inalcanzable salvo a través del proxy; si no, regalas a cualquiera la capacidad de falsear su IP.

## Detrás de un proxy: `--root-path`

Otro caso típico: el proxy publica tu API bajo un prefijo, `https://ejemplo.com/api/...`, y **quita** ese prefijo antes de reenviar, de modo que tu app sigue teniendo rutas `/pedidos`. La app funciona, pero no sabe que vive bajo `/api`, así que genera mal todo lo que lleva URL: la documentación de `/docs` pide `/openapi.json` en lugar de `/api/openapi.json`, `url_for` construye enlaces sin el prefijo y las redirecciones se salen de la API.

ASGI tiene un campo para esto: `scope["root_path"]` (capítulo 3). Con `--root-path /api`, Uvicorn (en `protocols/http/h11_impl.py` y `httptools_impl.py`) pone `root_path="/api"` y además **antepone** el prefijo a `scope["path"]`. Starlette lo quita al enrutar (`get_route_path` en `starlette/_utils.py`) y lo usa al construir URL. `TestClient` acepta el mismo parámetro; pide `/api/...` como lo vería Uvicorn:

```python
@app.get("/enlace")
def enlace(request: Request):
    return {"url": str(request.url_for("quien"))}


con_prefijo = TestClient(app, root_path="/api")
print(con_prefijo.get("/api/enlace").json())  # => {'url': 'http://testserver/api/quien'}
print(con_prefijo.get("/api/openapi.json").json()["servers"])  # => [{'url': '/api'}]
```

FastAPI también añade el prefijo a `servers` en el esquema OpenAPI (salvo con `root_path_in_servers=False`), para que `/docs` lance las peticiones de prueba a la URL correcta.

Dos avisos. Primero, `--root-path` presupone que **el proxy quita el prefijo**. Si el proxy reenvía `/api/pedidos` tal cual, Uvicorn construye `/api/api/pedidos` y obtienes 404; en ese caso no uses `--root-path` y pon el prefijo en tus routers. Segundo, `FastAPI(root_path=...)` está obsoleto desde la 0.146: es configuración del despliegue, no de la app, así que va en el servidor.

## Tiempos de espera y límites

Uvicorn tiene pocos tiempos de espera, y conviene saber cuáles **no** tiene:

- `--timeout-keep-alive` (5 s): cuánto mantiene abierta una conexión HTTP/1.1 sin peticiones (capítulo 2). Aquí está el origen de muchos 502 esporádicos. Los balanceadores reutilizan conexiones con el backend y tienen su propio tiempo de inactividad (en el de AWS, 60 s por defecto). Si Uvicorn cierra a los 5 s y el balanceador cree que la conexión sigue viva, a veces envía una petición justo cuando el servidor la cierra, y devuelve 502. La regla: **el keep-alive del servidor tiene que ser mayor que el del balanceador** (por ejemplo, 75 s frente a 60 s).
- `--timeout-graceful-shutdown` (sin límite): lo verás en la sección siguiente.
- `--limit-concurrency` (sin límite): con más conexiones o tareas abiertas que este número, Uvicorn responde 503 directamente. Sirve para fallar rápido en lugar de encolar peticiones que van a superar su plazo.
- `--limit-max-requests` (más `--limit-max-requests-jitter`, un margen aleatorio): el worker termina tras N peticiones y el supervisor arranca otro. Es un parche para fugas de memoria.

Lo que no hay es un **tiempo máximo por petición**. Si un endpoint espera para siempre a una API externa, Uvicorn no lo corta; normalmente lo hará el proxy (con un 504) mientras tu proceso sigue trabajando para nadie. Los plazos se ponen donde está la espera: en el cliente HTTP (`httpx` los tiene por defecto), en el pool de la base de datos (`pool_timeout`) o con `asyncio.timeout` alrededor de la llamada:

```python
import asyncio
from fastapi import HTTPException


async def api_lenta():
    await asyncio.sleep(1)
    return {"precio": 10}


@app.get("/precio")
async def precio():
    try:
        async with asyncio.timeout(0.05):
            return await api_lenta()
    except TimeoutError:
        raise HTTPException(504, "El proveedor de precios no responde") from None


print(TestClient(app).get("/precio").status_code)  # => 504
```

`asyncio.timeout` cancela la tarea en el siguiente `await` (capítulo 21 de *Python por dentro*), así que no sirve para código síncrono: un `time.sleep` o un bucle de CPU no se interrumpe.

## Apagado ordenado

Cada despliegue mata tus procesos. Docker y Kubernetes lo hacen igual: envían `SIGTERM`, esperan un plazo (10 s en `docker stop`, 30 s por defecto en Kubernetes) y después `SIGKILL`, que no se puede capturar. Lo que no termines en ese plazo se corta a medias.

Uvicorn captura `SIGTERM` y `SIGINT` (`Server.handle_exit`) y ejecuta `Server.shutdown`, en este orden:

1. **Deja de aceptar conexiones** (cierra el socket de escucha).
2. Pide a cada conexión que se cierre: las inactivas se cierran ya y las que tienen una petición en curso terminan de responder (con `Connection: close`).
3. **Espera** a que se cierren todas las conexiones y terminen las tareas pendientes, **como mucho** `--timeout-graceful-shutdown` segundos. Pasado el plazo, cancela lo que quede.
4. Envía el evento `lifespan.shutdown`: se ejecuta el código de tu lifespan después del `yield` (capítulo 14).

Un segundo `Ctrl+C` fuerza la salida sin esperar. Como el plazo por defecto es ilimitado, si una petición de streaming o un WebSocket no termina nunca, es el orquestador quien acaba con el `SIGKILL`, y el código de cierre de tu lifespan no llega a ejecutarse. Por eso conviene fijar `--timeout-graceful-shutdown` **por debajo** del plazo del orquestador, por ejemplo 20 s con los 30 de Kubernetes, para que quede margen para el lifespan.

Para que todo esto funcione, la señal tiene que llegar a Uvicorn. En Docker, el proceso principal del contenedor (PID 1) es lo que pongas en `CMD`. Con la forma de *shell* (`CMD fastapi run ...`), el PID 1 es `/bin/sh`, que no reenvía `SIGTERM`, y Docker acaba matándolo todo a los 10 s. Usa siempre la forma de *exec*, con corchetes.

## Health checks

El orquestador necesita saber dos cosas distintas, y mezclarlas causa caídas en cascada:

- **¿Está vivo?** (*liveness*): si no responde, hay que reiniciarlo. Tiene que ser trivial: no consultes la base de datos aquí, porque si la base de datos cae, el orquestador reiniciará todas tus réplicas en bucle sin arreglar nada.
- **¿Está listo?** (*readiness*): si no lo está, se le deja de enviar tráfico, pero no se reinicia. Aquí sí se comprueban las dependencias imprescindibles.

```python
from contextlib import asynccontextmanager
from fastapi.responses import JSONResponse
from sqlalchemy import create_engine, text
from sqlalchemy.pool import StaticPool


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.motor = create_engine("sqlite://", poolclass=StaticPool)
    yield
    app.state.motor.dispose()


app = FastAPI(lifespan=lifespan)


@app.get("/salud/viva")
def viva():
    return {"estado": "ok"}


@app.get("/salud/lista")
def lista(request: Request):
    try:
        with request.app.state.motor.connect() as conexion:
            conexion.execute(text("SELECT 1"))
    except Exception:
        return JSONResponse({"estado": "sin base de datos"}, status_code=503)
    return {"estado": "ok"}


with TestClient(app) as cliente:
    print(cliente.get("/salud/lista").json())  # => {'estado': 'ok'}
    app.state.motor.dispose()
    app.state.motor = create_engine("sqlite:////no/existe/bd.sqlite")
    print(cliente.get("/salud/lista").status_code)  # => 503
```

El motor va en `app.state` y no en el estado del lifespan que recomienda el capítulo 14 solo porque el ejemplo lo cambia desde fuera a mitad de la prueba, para simular la caída; en tu app, devuélvelo con `yield` y léelo de `request.state`. Los endpoints de salud son `def` a propósito: la comprobación usa un driver síncrono y así va al pool de hilos (capítulo 4). El `except Exception` está justificado: cualquier fallo de la base de datos significa "no estoy listo". Como el orquestador los llama cada pocos segundos, exclúyelos de los logs de acceso y de las trazas (capítulo 27).

## Docker

Juntando todo, un `Dockerfile` razonable:

```dockerfile
FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
RUN useradd --create-home api
USER api

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/salud/viva', timeout=2)"

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", \
     "--forwarded-allow-ips", "10.0.0.0/8", \
     "--timeout-keep-alive", "75", "--timeout-graceful-shutdown", "20"]
```

- Las dependencias se instalan **antes** de copiar el código, para que Docker reutilice esa capa mientras no cambie `requirements.txt`. `PYTHONUNBUFFERED=1` saca los logs al momento.
- Usuario sin privilegios: si alguien ejecuta código en tu proceso, no es root.
- El `HEALTHCHECK` usa Python porque la imagen `slim` no trae `curl` (en Kubernetes, las sondas van en el manifiesto).
- `CMD` en forma *exec* y sin `--workers`: un proceso por contenedor, con Uvicorn directo para poder fijar los tiempos de espera.

## Resumen

- `fastapi run` descubre la app y llama a `uvicorn.run` con host `0.0.0.0`, sin recarga y con pocas opciones. Para tiempos de espera y límites, usa `uvicorn` directamente.
- `--workers N` crea un supervisor que reparte un socket entre N procesos `spawn`. Cada worker importa la app y ejecuta su lifespan; no comparten memoria.
- Máximo un worker por núcleo; en Kubernetes, uno por contenedor y réplicas. Cada worker multiplica memoria y conexiones a la base de datos (`réplicas × workers × (pool_size + max_overflow)`).
- `ProxyHeadersMiddleware` solo cree `X-Forwarded-*` si la conexión viene de `--forwarded-allow-ips` (por defecto `127.0.0.1,::1`). Mal configurado, ves la IP del proxy y redirecciones a `http://`.
- `--root-path` es para cuando el proxy quita un prefijo: Starlette lo usa para enrutar y para construir URL, y FastAPI para `servers` en OpenAPI.
- El keep-alive del servidor debe superar el tiempo de inactividad del balanceador. Uvicorn no tiene plazo por petición: ponlo en las esperas.
- Con `SIGTERM`, Uvicorn deja de aceptar, termina lo que está en curso (hasta `--timeout-graceful-shutdown`) y luego ejecuta el cierre del lifespan. Fija ese plazo por debajo del del orquestador y usa `CMD` en forma *exec*.
- *Liveness* trivial, *readiness* con las dependencias.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Tras desplegar detrás de un balanceador, el límite de peticiones por IP bloquea a todos los usuarios a la vez. ¿Qué está pasando?</summary>

El limitador usa `request.client.host`, y ese valor es la IP del balanceador para todas las peticiones: todo el tráfico cuenta como un solo cliente. Uvicorn está ignorando `X-Forwarded-For` porque el balanceador no está en `forwarded_allow_ips`, que por defecto solo incluye `127.0.0.1` y `::1`, y no da ningún aviso cuando las ignora.

La solución es lanzar Uvicorn con `--forwarded-allow-ips` y la red del balanceador (o la variable `FORWARDED_ALLOW_IPS`). No uses `*` salvo que el contenedor solo sea accesible a través del balanceador: si no, cualquiera podría enviar un `X-Forwarded-For` falso con otra IP en cada petición y saltarse el límite. Y si tienes varios workers o réplicas, el contador del limitador tampoco puede estar en memoria.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe una dependencia que devuelva 503 si la app está "apagándose", y pruébala con TestClient</summary>

La idea: un indicador en `app.state` que el endpoint de *readiness* consulta. En un despliegue real lo activaría, por ejemplo, un endpoint interno que llama tu orquestador antes de parar el contenedor. Aquí lo activamos a mano:

```python
from typing import Annotated
from fastapi import Depends


def no_apagando(request: Request) -> None:
    if getattr(request.app.state, "apagando", False):
        raise HTTPException(503, "Apagándose")


app_ej = FastAPI()


@app_ej.get("/salud/lista", dependencies=[Depends(no_apagando)])
def lista_ej():
    return {"estado": "ok"}


cliente_ej = TestClient(app_ej)
print(cliente_ej.get("/salud/lista").status_code)  # => 200
app_ej.state.apagando = True
print(cliente_ej.get("/salud/lista").json())  # => {'detail': 'Apagándose'}
```

Aquí `app.state` sí encaja: es un indicador mutable que se cambia en tiempo de ejecución y tienen que ver todas las peticiones siguientes, mientras que el estado del lifespan (capítulo 14) se copia en cada petición y está pensado para recursos que se crean al arrancar. `getattr` con valor por defecto evita el `AttributeError` de `State` si nadie ha puesto el indicador. Ten en cuenta que, con `SIGTERM`, Uvicorn deja de aceptar conexiones nada más empezar el apagado, así que tu código no llega a ver ese momento: por eso el indicador tiene que activarse antes, desde fuera.
</details>

<details class="ej" markdown="1">
<summary>3. En cada despliegue, algunos usuarios ven exportaciones de CSV cortadas a medias. La exportación es un StreamingResponse que tarda hasta 2 minutos. ¿Qué cambiarías?</summary>

Durante el despliegue, Kubernetes envía `SIGTERM` y, a los 30 s, `SIGKILL`. Uvicorn deja de aceptar conexiones y espera a que terminen las que están en curso, pero una exportación de 2 minutos no termina a tiempo, y el `SIGKILL` la corta (y de paso impide que se ejecute el cierre del lifespan).

Opciones, de menos a más robustas:

- Subir `terminationGracePeriodSeconds` por encima de la duración máxima de una exportación y poner `--timeout-graceful-shutdown` un poco por debajo. Funciona, pero cada despliegue tarda minutos en retirar los contenedores viejos.
- Sacar la exportación de la petición: un endpoint que encola el trabajo (capítulo 22), un worker que genera el fichero y lo sube a un almacenamiento de objetos, y una URL de descarga. La petición HTTP dura milisegundos y el despliegue deja de importar.
- Si tiene que ser en streaming, que el cliente pueda reanudar (por ejemplo, paginando con un cursor) en lugar de depender de una conexión de 2 minutos.

La lección general: una petición HTTP que dura más que el plazo de apagado de tu orquestador se cortará tarde o temprano.
</details>
