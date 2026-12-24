# Configuración y estructura de un proyecto

Un `main.py` de 200 líneas con la URL de la base de datos escrita a mano funciona, hasta que hay que desplegarlo en dos entornos, escribir tests que no toquen producción o repartir el trabajo entre tres personas. FastAPI no impone estructura, y las malas decisiones aparecen tarde: imports circulares, tests que necesitan variables de entorno mágicas o lógica de negocio repartida entre decoradores.

Este capítulo trata de las tres decisiones que más pesan: cómo se carga la configuración (pydantic-settings), cómo se reparte el código (routers por módulo y capas) y cómo evolucionas la API sin romper a tus clientes (versionado). El hilo conductor es el mismo de toda la parte III: **las dependencias son la frontera** entre FastAPI y tu código.

## pydantic-settings: la configuración es un modelo

El problema de `os.environ["DEBUG"]` es que todo llega como texto: `"false"` es una cadena no vacía, y por tanto verdadera; un puerto mal escrito explota en mitad de una petición, no al arrancar. pydantic-settings (incluido en `fastapi[standard]`) aplica a la configuración lo mismo que FastAPI aplica al cuerpo de una petición: declaras un modelo con tipos y Pydantic valida y convierte (capítulo 10).

```python
import os
from pydantic import BaseModel, SecretStr, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict

class BDConfig(BaseModel):
    url: str = "sqlite://"
    pool_size: int = 5

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="MIAPI_", env_nested_delimiter="__")
    debug: bool = False
    jwt_secret: SecretStr
    origenes_cors: list[str] = []
    bd: BDConfig = BDConfig()

os.environ.update({
    "MIAPI_JWT_SECRET": "s3cr3t",
    "MIAPI_DEBUG": "yes",
    "MIAPI_ORIGENES_CORS": '["https://app.example.com"]',
    "MIAPI_BD__POOL_SIZE": "20",
})
s = Settings()
print(s.debug, s.origenes_cors, s.bd.pool_size)  # => True ['https://app.example.com'] 20
print(s.jwt_secret)  # => **********
print(s.jwt_secret.get_secret_value())  # => s3cr3t
```

Lo que pasa por dentro:

- `BaseSettings` es un `BaseModel` cuyo `__init__` recoge valores de varias **fuentes** antes de validar. El orden está en `settings_customise_sources` (en `pydantic_settings/main.py`): argumentos de `__init__`, variables de entorno, fichero `.env` y directorio de secretos, y **gana la primera** que tenga el valor. Por eso `Settings(debug=False)` sobrescribe el entorno, lo que es útil en tests.
- El nombre de la variable es `env_prefix` + nombre del campo, **sin distinguir mayúsculas** por defecto (`case_sensitive=False`). Con `env_nested_delimiter="__"`, `MIAPI_BD__POOL_SIZE` llega a `bd.pool_size`.
- Los tipos complejos (`list[str]`, modelos) se leen como JSON. `"yes"`, `"1"`, `"true"` y `"on"` son `True` para un `bool`, con las mismas reglas que en el modo laxo de Pydantic.
- `SecretStr` se muestra como asteriscos en `print`, en `repr` y en `model_dump()`: el secreto no acaba en un log por accidente. Para usarlo, `get_secret_value()`.

Y lo más importante: si falta algo o un valor no es válido, **falla al construir el objeto**, con todos los errores juntos:

```python
del os.environ["MIAPI_JWT_SECRET"]
os.environ["MIAPI_BD__POOL_SIZE"] = "muchos"
try:
    Settings()
except ValidationError as e:
    print([(".".join(map(str, err["loc"])), err["type"]) for err in e.errors()])  # => [('jwt_secret', 'missing'), ('bd.pool_size', 'int_parsing')]
```

Si creas `Settings()` al arrancar (en el lifespan), un despliegue mal configurado no llega a recibir tráfico, porque si el arranque falla no se sirve nada (capítulo 14), en vez de descubrir de madrugada que `JWT_SECRET` estaba vacío.

El `.env` se activa con `SettingsConfigDict(env_file=".env")`, y el entorno real tiene prioridad sobre él: `.env` para desarrollo, entorno para producción. El `.env` nunca va al repositorio; un `.env.example` sin secretos, sí.

## `get_settings` como dependencia

La forma más directa de usar la configuración es crear `settings = Settings()` en `config.py` e importarla donde haga falta. Funciona, pero tiene dos problemas: se construye **al importar** (si falta una variable, ni siquiera puedes importar el módulo para escribir un test), y es un global que los tests no pueden cambiar sin parchear.

El patrón de la documentación de FastAPI es una función cacheada que se usa como dependencia:

```python
from functools import lru_cache
from typing import Annotated
from fastapi import APIRouter, Depends, FastAPI
from fastapi.testclient import TestClient

os.environ.update({"MIAPI_JWT_SECRET": "s3cr3t", "MIAPI_BD__POOL_SIZE": "5"})

@lru_cache
def get_settings() -> Settings:
    return Settings()

ConfigDep = Annotated[Settings, Depends(get_settings)]

router = APIRouter()

@router.get("/info")
def info(cfg: ConfigDep):
    return {"debug": cfg.debug, "pool": cfg.bd.pool_size}

app = FastAPI()
app.include_router(router)

with TestClient(app) as client:
    print(client.get("/info").json())  # => {'debug': True, 'pool': 5}
    app.dependency_overrides[get_settings] = lambda: Settings(debug=False)
    print(client.get("/info").json())  # => {'debug': False, 'pool': 5}
    app.dependency_overrides.clear()

print(get_settings() is get_settings())  # => True
```

`lru_cache` construye `Settings()` una sola vez por proceso, en vez de leer y validar el entorno en cada petición. Como el endpoint la recibe por `Depends`, el test la cambia con `dependency_overrides` (capítulo 24), sin tocar el entorno. Si un test cambia variables de entorno y llama a `get_settings()` directamente, vacía antes la caché con `get_settings.cache_clear()`. Fuera de una petición (el engine, el lifespan), llama a `get_settings()`: sigue siendo el mismo objeto.

¿Por qué `def` y no `async def`, si el capítulo 12 recomienda `async def` para las dependencias triviales? Porque `lru_cache` no sirve con una corrutina: sobre un `async def` cachearía el objeto corrutina de la primera llamada, y el segundo `await` fallaría. El coste de que una dependencia `def` vaya al pool de hilos es pequeño y aquí la función solo devuelve un objeto ya creado. Si quieres evitarlo del todo, crea `Settings()` en el lifespan y pásalo por el estado (capítulo 14).

## Routers por módulo

Un `APIRouter` es un mini registro de rutas con su propio prefijo, tags y dependencias (capítulo 7). Su papel en la estructura es que **un módulo puede declarar rutas sin conocer la app**. `main.py` es el único sitio que importa todos los routers y los une con `include_router`.

Hay dos formas de repartir carpetas. "Por tipo" (`routers/`, `models/`, `schemas/`, `services/`), que es la del tutorial "Bigger Applications" de FastAPI, va bien para proyectos pequeños. "Por dominio" escala mejor, porque todo lo de un tema cambia junto y está junto:

```text
app/
├── main.py              ← crea la app, lifespan, include_router de cada dominio
├── config.py            ← Settings y get_settings
├── db.py                ← engine, sesiones, get_db
├── libros/
│   ├── router.py        ← HTTP: rutas, códigos de estado, Depends
│   ├── esquemas.py      ← modelos Pydantic: el contrato
│   ├── servicio.py      ← reglas de negocio; no sabe nada de HTTP
│   ├── repositorio.py   ← consultas; no sabe nada de reglas
│   └── modelos.py       ← modelos del ORM
└── usuarios/
    └── …
tests/
├── conftest.py
└── libros/
    ├── test_servicio.py
    └── test_router.py
```

## Capas: router, servicio y repositorio

¿Por qué tres capas en vez de poner todo en el endpoint? Porque cada una cambia por un motivo distinto y se prueba de forma distinta:

- El **router** traduce HTTP a llamadas y resultados a HTTP: valida la entrada, elige el código de estado, convierte errores de dominio en `HTTPException`.
- El **servicio** contiene las reglas ("no se puede prestar un libro ya prestado"). No importa nada de FastAPI, así que se prueba con llamadas normales y se puede reutilizar desde una tarea de Celery o un script.
- El **repositorio** encapsula las consultas. Si mañana hay que añadir `selectinload` para quitar un N+1 (capítulo 23), se toca solo ahí.

Míralo en pequeño, con un repositorio en memoria para que sea ejecutable:

```python
from fastapi import HTTPException

# libros/repositorio.py
class RepoLibros:
    def __init__(self):
        self._libros = {1: {"id": 1, "titulo": "Dune", "prestado_a": None}}
    def obtener(self, libro_id):
        return self._libros.get(libro_id)
    def guardar(self, libro):
        self._libros[libro["id"]] = libro

# libros/servicio.py
class LibroNoEncontrado(Exception): ...
class LibroYaPrestado(Exception): ...

class ServicioLibros:
    def __init__(self, repo):
        self.repo = repo
    def prestar(self, libro_id, usuario):
        libro = self.repo.obtener(libro_id)
        if libro is None:
            raise LibroNoEncontrado(libro_id)
        if libro["prestado_a"] is not None:
            raise LibroYaPrestado(libro_id)
        libro = {**libro, "prestado_a": usuario}
        self.repo.guardar(libro)
        return libro

# libros/router.py
repo_global = RepoLibros()

def get_servicio() -> ServicioLibros:
    return ServicioLibros(repo_global)

libros = APIRouter(prefix="/libros", tags=["libros"])

@libros.post("/{libro_id}/prestamo")
def prestar(libro_id: int, usuario: str,
            servicio: Annotated[ServicioLibros, Depends(get_servicio)]):
    try:
        return servicio.prestar(libro_id, usuario)
    except LibroNoEncontrado:
        raise HTTPException(404, "Libro no encontrado")
    except LibroYaPrestado:
        raise HTTPException(409, "El libro ya está prestado")

app = FastAPI()
app.include_router(libros)
client = TestClient(app)
print(client.post("/libros/1/prestamo", params={"usuario": "ana"}).json())  # => {'id': 1, 'titulo': 'Dune', 'prestado_a': 'ana'}
print(client.post("/libros/1/prestamo", params={"usuario": "eva"}).status_code)  # => 409
print(client.post("/libros/9/prestamo", params={"usuario": "eva"}).status_code)  # => 404
```

El servicio lanza excepciones **de dominio**, no `HTTPException`: un `LibroYaPrestado` tiene sentido en un script; un 409, no. La traducción vive en el router, o en un manejador de excepciones global si se repite mucho (capítulo 17). Y el test del servicio no necesita ni FastAPI:

```python
servicio = ServicioLibros(RepoLibros())
servicio.prestar(1, "ana")
try:
    servicio.prestar(1, "eva")
except LibroYaPrestado:
    print("regla comprobada sin HTTP")  # => regla comprobada sin HTTP
```

Sin dogmas: para un CRUD sin reglas, un servicio que solo reenvía al repositorio es ceremonia; extráelo cuando aparezca la primera regla. Lo que sí merece la pena desde el principio es que el endpoint reciba sus colaboradores por `Depends`.

## Imports circulares

El error típico de un proyecto que crece es este: `main.py` crea la app y la configuración e importa los routers; un router necesita la configuración y hace `from main import settings`.

```python
import sys
import tempfile
import textwrap
from pathlib import Path

carpeta = Path(tempfile.mkdtemp())
(carpeta / "main.py").write_text(textwrap.dedent("""
    from fastapi import FastAPI
    from usuarios import router
    settings = {"debug": True}
    app = FastAPI()
    app.include_router(router)
"""))
(carpeta / "usuarios.py").write_text(textwrap.dedent("""
    from fastapi import APIRouter
    from main import settings
    router = APIRouter()
"""))
sys.path.insert(0, str(carpeta))
try:
    import main
except ImportError as e:
    print(str(e).split(" (/")[0])  # => cannot import name 'settings' from partially initialized module 'main' (most likely due to a circular import)
```

El mecanismo está en el capítulo 17 de *Python por dentro*: `import main` crea el módulo, lo registra en `sys.modules` **vacío** y empieza a ejecutarlo; en la segunda línea importa `usuarios`, que pide `settings` a un `main` que aún no ha llegado a definirlo. Mover el import "más abajo" lo arregla a veces y lo vuelve frágil siempre.

La solución de fondo es que las importaciones vayan **en una sola dirección**:

![Diagrama de dependencias entre módulos, donde cada flecha significa «importa a». En una columna, de arriba abajo: main importa libros.router, que importa libros.servicio, que importa libros.repositorio, que importa libros.modelos. A la derecha, main y libros.router importan también config. Una nota aclara que config, db y las dependencias no importan nada de la app.](figures/25-import-direction.svg "Las importaciones van en una sola dirección")

- **Nadie importa `main`.** Si un router necesita algo de la app, lo pide por `Depends` (la configuración) o por `request.state` (el estado que devolvió el lifespan con `yield`, capítulo 14).
- Lo compartido (configuración, sesión, usuario actual) vive en módulos hoja como `config.py`, `db.py` o `dependencias.py`, que no importan routers.
- Entre dominios, el servicio de uno puede usar el de otro, pero no en los dos sentidos. Si `libros` y `usuarios` se necesitan mutuamente, probablemente falta un tercer módulo.

Y si el ciclo viene solo de las anotaciones de tipo, `from __future__ import annotations` (o las anotaciones diferidas de Python 3.14) con un import bajo `if TYPE_CHECKING:` lo rompe sin cambiar nada en ejecución. Cuidado: con FastAPI, los tipos de los parámetros de un endpoint sí se evalúan al registrar la ruta, así que eso solo vale para servicios y repositorios.

## Dependencias como frontera

Fíjate en lo que tienen en común las soluciones anteriores: el router no construye nada. Recibe la configuración, la sesión y el servicio por `Depends`. Eso convierte el grafo de dependencias (capítulo 12) en la **frontera** entre FastAPI y tu código:

- Hacia fuera, FastAPI resuelve el grafo en cada petición, con su caché por petición y la limpieza de las dependencias con `yield`.
- Hacia dentro, servicios y repositorios son clases normales que reciben sus colaboradores en el constructor.

En un proyecto real, la fábrica del servicio encadena dependencias: `get_servicio(db: Annotated[Session, Depends(get_db)])` devuelve `ServicioLibros(RepoLibros(db))`. En tests, sustituyes la pieza del nivel que te interese: `get_db` para una base de datos de prueba, `get_servicio` para un servicio falso. Ni `mock.patch` ni variables de entorno.

## Versionado de la API

Cuando tienes clientes que no controlas (una app móvil que tarda semanas en actualizarse), un cambio incompatible, como renombrar un campo, no puede salir de golpe. Las estrategias habituales:

- **Prefijo en la ruta** (`/v1/…`, `/v2/…`): la más común y la más fácil de depurar, cachear y documentar.
- **Cabecera** (`Accept: application/vnd.miapi.v2+json` o `API-Version: 2`): URLs estables, pero invisible en un enlace, y FastAPI no la enruta por sí mismo: tendrías que resolverla en una dependencia.
- **No versionar**: solo cambios compatibles (añadir campos opcionales, nunca quitar). Es lo ideal si controlas todos los clientes.

Con prefijos, `include_router` hace casi todo (puedes incluso incluir el mismo router dos veces, con prefijos distintos, para las rutas que no cambian). Y `deprecated=True` marca todas sus rutas como obsoletas en OpenAPI (capítulo 16), sin cambiar su comportamiento:

```python
v1 = APIRouter()

@v1.get("/libros/{libro_id}")
def libro_v1(libro_id: int):
    return {"id": libro_id, "autor": "Frank Herbert"}

v2 = APIRouter()

@v2.get("/libros/{libro_id}")
def libro_v2(libro_id: int):
    return {"id": libro_id, "autor": {"nombre": "Frank Herbert"}}

app = FastAPI()
app.include_router(v1, prefix="/v1", deprecated=True)
app.include_router(v2, prefix="/v2")

client = TestClient(app)
print(client.get("/v1/libros/1").json())  # => {'id': 1, 'autor': 'Frank Herbert'}
print(client.get("/v2/libros/1").json())  # => {'id': 1, 'autor': {'nombre': 'Frank Herbert'}}
rutas = app.openapi()["paths"]
print({ruta: op["get"].get("deprecated", False) for ruta, op in rutas.items()})  # => {'/v1/libros/{libro_id}': True, '/v2/libros/{libro_id}': False}
```

La clave para que dos versiones no dupliquen la lógica: **versiona el contrato, no el dominio**. Los dos routers llaman al mismo servicio y solo cambian los esquemas de entrada y salida, que son lo que de verdad prometiste. Cuando una versión deja de usarse (mídelo con logs o métricas, capítulo 27), se borra su router y sus esquemas, y nada más.

## Resumen

- pydantic-settings valida la configuración como un modelo: tipos, `env_prefix`, `env_nested_delimiter`, `SecretStr`, y fallo al arrancar con todos los errores juntos. Fuentes por prioridad: argumentos, entorno, `.env` y secretos.
- `get_settings()` con `lru_cache` y `Depends`: un objeto por proceso, y sustituible en tests con `dependency_overrides`.
- Un `APIRouter` por dominio; solo `main.py` conoce todos los routers.
- Router (HTTP) → servicio (reglas, sin FastAPI) → repositorio (consultas). Errores de dominio en el servicio; su traducción a HTTP, en el router.
- Los imports circulares se evitan con una dirección única: nadie importa `main`, y lo compartido vive en módulos hoja. Las dependencias son la frontera entre FastAPI y tu código.
- Versiona con prefijos y `include_router`, marca lo viejo con `deprecated=True` y versiona el contrato, no la lógica.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Tienes <code>MIAPI_DEBUG=true</code> en el entorno y <code>MIAPI_DEBUG=false</code> en el <code>.env</code>, y en un test haces <code>Settings(debug=False)</code>. ¿Qué valor recibe <code>debug</code> en cada caso y por qué?</summary>

Sin argumentos, `Settings()` recibe `True`: en `settings_customise_sources`, el entorno va antes que el `.env`, y gana la primera fuente que tenga el valor. Así un despliegue puede sobrescribir lo que diga un `.env` olvidado en la imagen.

Con `Settings(debug=False)`, el valor es `False`: los argumentos de inicialización son la primera fuente.

Puedes comprobar la segunda parte sin ficheros:

```python
os.environ["MIAPI_DEBUG"] = "true"
print(Settings().debug, Settings(debug=False).debug)  # => True False
```

Para otro orden (que los secretos montados por Kubernetes ganen al entorno, por ejemplo), sobrescribe el método de clase `settings_customise_sources`.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe una prueba del endpoint de préstamo en la que el servicio lance <code>LibroYaPrestado</code> sin preparar ningún dato, solo sustituyendo una dependencia.</summary>

El router recibe el servicio por `Depends(get_servicio)`, así que basta con un servicio falso que siempre lance la excepción. El router no sabe que es falso: solo le importa la interfaz.

```python
class ServicioSiemprePrestado:
    def prestar(self, libro_id, usuario):
        raise LibroYaPrestado(libro_id)

app_prestamos = FastAPI()
app_prestamos.include_router(libros)
app_prestamos.dependency_overrides[get_servicio] = ServicioSiemprePrestado
with TestClient(app_prestamos) as c:
    r = c.post("/libros/123/prestamo", params={"usuario": "ana"})
print(r.status_code, r.json())  # => 409 {'detail': 'El libro ya está prestado'}
```

Fíjate en que el override es la **clase**: FastAPI la llama como a cualquier dependencia y su instancia es lo que recibe el endpoint. Este test comprueba solo la traducción de error de dominio a 409; la regla en sí ya la comprueba el test del servicio. Cada capa con su test.
</details>

<details class="ej" markdown="1">
<summary>3. Un compañero propone, para no tener <code>v1</code> y <code>v2</code> duplicados, un único endpoint con un parámetro <code>version: int = 1</code> en la query y un <code>if</code> dentro. ¿Qué problemas ves?</summary>

- **El contrato se vuelve borroso.** OpenAPI solo puede describir un modelo de respuesta por endpoint; tendrías que declarar una unión de las dos formas, y los clientes generados (capítulo 16) no sabrían cuál recibirán.
- **No puedes marcar una sola versión como obsoleta**, ni medir el tráfico por versión con algo tan simple como la ruta en los logs.
- **El `if` se reproduce.** Cada endpoint, cada validación y cada test acaba con ramas por versión, y borrar la `v1` exige tocar todo el código en vez de borrar un router.

La alternativa es la de este capítulo: dos routers finos con sus propios esquemas, que llaman al mismo servicio. La duplicación que queda (la firma de unos pocos endpoints) es justamente lo que cambia entre versiones, y desaparece entera el día que borras la `v1`.
</details>
