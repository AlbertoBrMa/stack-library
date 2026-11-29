# pydantic-settings por dentro

En el capítulo 25 de *FastAPI por dentro* viste el uso habitual: una clase `Settings` que hereda de `BaseSettings`, un `env_prefix`, un `.env` para desarrollo y una función `get_settings()` con `lru_cache`. Con eso se arranca un proyecto. El problema llega después, con preguntas que la documentación básica no responde: ¿por qué una variable del `.env` que no tiene nada que ver con mi aplicación hace fallar el arranque? ¿Por qué al cambiar `BD__POOL_SIZE` se pierde la URL que tenía el valor por defecto? ¿Cómo leo un secreto de Vault, o del `pyproject.toml`, sin parchear nada? ¿Quién gana cuando un valor aparece en tres sitios?

Todas se responden con la misma idea: `BaseSettings` es un `BaseModel` normal (capítulos 2 y 3) al que, antes de validar, se le prepara un diccionario de entrada juntando lo que devuelven varias **fuentes**. Vas a ver ese mecanismo en el código de `pydantic_settings` 2.16: qué es una fuente, cómo se ordenan y fusionan, el `.env`, los secretos, la línea de órdenes, las fuentes propias y la caché.

## Qué pasa al llamar a `Settings()`

`BaseSettings.__init__` (en `pydantic_settings/main.py`) no valida nada por sí mismo. Hace tres cosas y luego llama al `__init__` de `BaseModel`:

1. `_settings_init_sources()` lee la configuración (`model_config` y los argumentos con guion bajo, como `_env_file`), crea las fuentes predefinidas y llama al gancho `settings_customise_sources()`, que decide cuáles se usan y en qué orden. Detrás de todas añade siempre una `DefaultSettingsSource`.
2. `_settings_build_values()` llama a cada fuente, que devuelve un `dict`, y los fusiona.
3. El `dict` resultante se pasa a `BaseModel.__init__`, que valida con el `SchemaValidator` de siempre.

Puedes ver las fuentes sin crear la instancia. El método es interno (empieza por `_`), así que úsalo solo para curiosear:

```python
import os
from pydantic import BaseModel, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict

class BD(BaseModel):
    url: str = "sqlite://"
    pool_size: int = 5

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="LIBRO7_", env_nested_delimiter="__")
    debug: bool = False
    bd: BD = BD()

fuentes, _ = Settings._settings_init_sources()
print([type(f).__name__ for f in fuentes])  # => ['InitSettingsSource', 'EnvSettingsSource', 'DotEnvSettingsSource', 'SecretsSettingsSource', 'DefaultSettingsSource']
```

El orden de la tupla es la prioridad: **gana la primera fuente que aporte un valor**. Por eso los argumentos de `Settings(debug=True)` pisan al entorno, el entorno pisa al `.env` y el `.env` pisa a los secretos. La fusión está en `_settings_build_values`:

```py
state = {}
for source in sources:
    source_state = source()
    state = deep_update(source_state, state)   # lo acumulado (más prioritario) pisa a lo nuevo
```

Fíjate en el orden de los argumentos de `deep_update` (una utilidad de `pydantic._internal._utils`): lo nuevo es la base y lo acumulado se aplica encima. Y es una fusión **profunda**: si dos fuentes aportan un `dict` para el mismo campo, se mezclan clave a clave en lugar de sustituirse.

```python
os.environ["LIBRO7_BD__POOL_SIZE"] = "20"
s = Settings(bd={"url": "postgresql://localhost/app"})
print(s.bd)  # => url='postgresql://localhost/app' pool_size=20
```

`url` viene de los argumentos y `pool_size` del entorno: dos fuentes, un solo modelo anidado. Ojo en los tests: pasar `bd={...}` no sustituye toda la configuración de la base de datos; el entorno de la máquina se cuela en los campos que no mencionas.

Hay dos diferencias de configuración con un `BaseModel` normal que explican muchos sustos. `BaseSettings` define `extra="forbid"` y `validate_default=True` en su `model_config`:

```python
print(Settings.model_config["extra"], Settings.model_config["validate_default"])  # => forbid True
```

`validate_default=True` hace que un valor por defecto mal escrito (`puerto: int = "ochenta"`) falle al arrancar, no al usarse. `extra="forbid"` lo verás en acción con el `.env`.

## Una fuente es un callable que devuelve un dict

Todas las fuentes heredan de `PydanticBaseSettingsSource` (`pydantic_settings/sources/base.py`). El contrato es pequeño:

- `__init__(settings_cls)`: recibe la clase de configuración y guarda su `model_config` en `self.config`.
- `get_field_value(field, field_name)`: abstracto; devuelve `(valor, clave, es_complejo)` para un campo.
- `prepare_field_value(...)`: si el campo es "complejo" (una lista, un dict, un modelo), decodifica el texto como JSON.
- `__call__()`: abstracto; devuelve el `dict` con lo que esta fuente sabe.

Las fuentes de tipo entorno (`EnvSettingsSource`, `DotEnvSettingsSource`, `SecretsSettingsSource`) comparten un `__call__` en `PydanticBaseEnvSettingsSource` que recorre `settings_cls.model_fields`, pide el valor de cada campo y **omite los que valen `None`**. Por eso una fuente nunca "borra" un valor: o lo aporta, o no dice nada. Puedes llamar a una fuente directamente y ver su `dict`, que es la mejor forma de depurar:

```python
from pydantic_settings import EnvSettingsSource

os.environ["LIBRO7_DEBUG"] = "on"
print(EnvSettingsSource(Settings)())  # => {'debug': 'on', 'bd': {'pool_size': '20'}}
```

La fuente devuelve **texto** (`'on'`, `'20'`); convertirlo es trabajo del validador, con el modo laxo del capítulo 3.

Trampa frecuente en código generado por IA: una lista en una variable de entorno se decodifica como JSON, no por comas. Con `https://a.com,https://b.com` la fuente falla **antes** de validar, con un `SettingsError` (subclase de `ValueError`), no con un `ValidationError`:

```python
from typing import Annotated
from pydantic import field_validator
from pydantic_settings import NoDecode, SettingsError

os.environ["LIBRO7_ORIGENES"] = "https://a.com,https://b.com"

class ConLista(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="LIBRO7_")
    origenes: list[str] = []

try:
    ConLista()
except SettingsError as e:
    print(e, "|", type(e.__cause__).__name__)  # => error parsing value for field "origenes" from source "EnvSettingsSource" | JSONDecodeError
```

La solución documentada es marcar el campo con `NoDecode` para que la fuente entregue el texto tal cual, y partirlo tú en un validador *before* (capítulo 4):

```python
class ConListaComas(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="LIBRO7_")
    origenes: Annotated[list[str], NoDecode] = []

    @field_validator("origenes", mode="before")
    @classmethod
    def partir(cls, valor):
        return valor.split(",") if isinstance(valor, str) else valor

print(ConListaComas().origenes)  # => ['https://a.com', 'https://b.com']
```

Con `enable_decoding=False` en `model_config` desactivas la decodificación JSON en toda la clase; `ForceDecode` la reactiva campo a campo.

## Anidados: el delimitador y el valor por defecto que se pierde

Con `env_nested_delimiter="__"`, `EnvSettingsSource.explode_env_vars()` busca las variables que empiezan por el nombre del campo más el delimitador (`LIBRO7_BD__`), parte el resto por `__` y va construyendo un `dict` anidado. Si además existe la variable "entera" (`LIBRO7_BD` con un JSON), primero decodifica el JSON y luego le fusiona encima las variables explotadas. `env_nested_max_split` limita el número de cortes, para cuando los nombres de los campos contienen el propio delimitador.

Ahora la trampa. El campo `bd` tiene como valor por defecto un `BD(...)` concreto, y en producción solo cambias el tamaño del pool:

```python
class ConDefecto(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="LIBRO7_", env_nested_delimiter="__")
    bd: BD = BD(url="postgresql://prod/app")

print(ConDefecto().bd)  # => url='sqlite://' pool_size=20
```

La URL de producción ha desaparecido. La fuente de entorno aporta `{"bd": {"pool_size": "20"}}`, y al validar ese `dict` contra `BD`, Pydantic usa los valores por defecto **de los campos de `BD`** (`sqlite://`), no los de la instancia que pusiste como valor por defecto de `bd`: un `dict` de entrada y un objeto por defecto no se mezclan. Por eso existe la opción `nested_model_default_partial_update`: con ella, `DefaultSettingsSource` convierte el objeto por defecto en un `dict` (`model_dump()`) y lo añade como última fuente, de modo que la fusión profunda lo completa:

```python
class ConDefectoParcial(ConDefecto):
    model_config = SettingsConfigDict(nested_model_default_partial_update=True)

print(ConDefectoParcial().bd)  # => url='postgresql://prod/app' pool_size=20
```

Está desactivada por defecto. Si tu configuración usa modelos anidados con valores por defecto "de verdad", actívala o, mejor, pon los valores en los campos del modelo anidado y no en una instancia.

## dotenv: el mismo parser con otra entrada

`DotEnvSettingsSource` hereda de `EnvSettingsSource` y solo cambia de dónde salen las variables: `_load_env_vars()` lee los ficheros con `dotenv_values` (de python-dotenv) en vez de usar `os.environ`. Por eso los nombres, el prefijo, el delimitador y la decodificación JSON funcionan igual. Pero su `__call__` añade algo más: las líneas del `.env` que **no** corresponden a ningún campo también se devuelven, por si el modelo admite campos extra. Y como `BaseSettings` prohíbe los extra:

```python
from pathlib import Path

Path(".env").write_text("LIBRO7_DEBUG=true\nOTRA_HERRAMIENTA_TOKEN=abc\n")

class ConDotenv(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="LIBRO7_", env_file=".env")
    debug: bool = False

try:
    ConDotenv()
except ValidationError as e:
    print(e.errors()[0]["type"], e.errors()[0]["loc"])  # => extra_forbidden ('otra_herramienta_token',)
```

Es un fallo clásico al compartir el `.env` con Docker Compose u otras herramientas: la variable ni siquiera lleva el prefijo y rompe el arranque. Salidas: `extra="ignore"`, o `dotenv_filtering="only_existing"` para que la fuente devuelva solo campos conocidos. El entorno real gana al `.env`, porque `EnvSettingsSource` va antes:

```python
class ConDotenvTolerante(ConDotenv):
    model_config = SettingsConfigDict(extra="ignore")

print(ConDotenvTolerante().debug)  # => True
os.environ["LIBRO7_DEBUG"] = "false"
print(ConDotenvTolerante().debug)  # => False
print(ConDotenvTolerante(_env_file=None).debug)  # => False
```

Más detalles: `env_file` admite una tupla de rutas y **la última gana** (`dotenv_vars.update(...)`), útil para `(".env", ".env.local")`; si el fichero no existe no hay aviso, así que un `.env` mal nombrado falla en silencio; `env_file_depth` (2.16) lo busca también en los directorios padre; y `_env_file=None` lo desactiva, muy útil en tests.

## Secretos en ficheros: `secrets_dir`

Docker Swarm y Kubernetes no entregan los secretos como variables de entorno (que se filtran en `docker inspect`, en volcados de `/proc` o en logs de error), sino como **ficheros**: uno por secreto, típicamente en `/run/secrets/`. `SecretsSettingsSource` lee ese formato. Para cada campo busca en `secrets_dir` un fichero llamado como la variable de entorno (prefijo más nombre, sin distinguir mayúsculas por defecto), lee su contenido en UTF-8 y le quita los espacios y saltos de línea de los extremos (`.strip()`), que es lo que suele sobrar al crear el fichero con `echo`.

```python
import warnings
from pydantic import SecretStr

Path("secretos").mkdir(exist_ok=True)
Path("secretos/libro7_jwt_secret").write_text("s3cr3t\n")

class ConSecretos(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="LIBRO7_", secrets_dir="secretos")
    jwt_secret: SecretStr

print(repr(ConSecretos().jwt_secret.get_secret_value()))  # => 's3cr3t'
```

Al ir la última en la tupla, una variable de entorno con el mismo nombre gana al fichero. En la práctica es lo que quieres: en desarrollo, `LIBRO7_JWT_SECRET` en el entorno; en producción, el fichero montado.

Dos comportamientos de seguridad que merece la pena conocer:

- Si `secrets_dir` no existe, la fuente emite un `UserWarning` y no aporta nada. No es un error: el mismo código sirve en tu portátil, donde no hay `/run/secrets`.
- Desde las versiones recientes, un fichero que **resuelve fuera** del directorio (un enlace simbólico a `/etc/passwd`, por ejemplo) se ignora con un aviso. La comprobación está en `get_field_value`: `resolved_secrets_path not in resolved_path.parents`.

```python
Path("fuera.txt").write_text("no deberías leerme")
os.symlink(Path("fuera.txt").resolve(), "secretos/libro7_bd_password")

class ConEnlace(ConSecretos):
    bd_password: str = "sin-definir"

with warnings.catch_warnings(record=True) as avisos:
    warnings.simplefilter("always")
    print(ConEnlace().bd_password)  # => sin-definir
print("resolves outside" in str(avisos[0].message))  # => True
```

`secrets_dir` admite varios directorios (el último gana). Para secretos en subcarpetas existe `NestedSecretsSettingsSource`, y hay fuentes para AWS Secrets Manager, Parameter Store (SSM), Google Secret Manager y Azure Key Vault (con sus extras); ninguna viene activada: se añaden en `settings_customise_sources`, como verás ahora.

## pyproject y TOML: fuentes que no vienen activadas

pydantic-settings trae fuentes para JSON, YAML, TOML y `pyproject.toml`, pero ninguna está en la tupla por defecto. Si pones su configuración en `model_config` sin añadir la fuente, no se lee nada; desde hace unas versiones, al menos avisa. La comprobación es `_settings_warn_unused_config_keys()`, que mira si hay una instancia de la fuente correspondiente en la tupla final:

```python
Path("pyproject.toml").write_text(
    '[project]\nname = "miapp"\n\n[tool.miapp]\nworkers = 4\nlog_level = "debug"\n'
)

class SoloConfig(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="LIBRO7_", pyproject_toml_table_header=("tool", "miapp"))
    workers: int = 1
    log_level: str = "info"

with warnings.catch_warnings(record=True) as avisos:
    warnings.simplefilter("always")
    print(SoloConfig().workers)  # => 1
print("will be ignored" in str(avisos[0].message))  # => True
```

Para usarla, sobrescribe `settings_customise_sources`. Recibe las cuatro fuentes ya construidas y devuelve la tupla que quieras: puedes reordenarlas, quitar alguna o añadir otras. La posición decide la prioridad:

```python
from pydantic_settings import PyprojectTomlConfigSettingsSource

class ConPyproject(SoloConfig):
    @classmethod
    def settings_customise_sources(cls, settings_cls, init_settings, env_settings,
                                   dotenv_settings, file_secret_settings):
        return (init_settings, env_settings, PyprojectTomlConfigSettingsSource(settings_cls))

os.environ["LIBRO7_WORKERS"] = "8"
print(ConPyproject())  # => workers=8 log_level='debug'
```

`workers` viene del entorno, que va antes; `log_level`, del `pyproject.toml`. Esta clase ha quitado el `.env` y los secretos: lo que no devuelves no se consulta. `PyprojectTomlConfigSettingsSource` lee por defecto `[tool.pydantic-settings]` y, por dentro, es una `InitSettingsSource`: entrega valores ya con tipo (el `4` de TOML es un `int`), no texto. La 2.13 añadió la fusión profunda entre varios ficheros y la 2.15, `toml_table_header` para un TOML cualquiera.

## Una fuente propia

Escribir una fuente es implementar el contrato de antes. Imagina que en producción los valores vienen de un almacén de claves (Vault, Consul, una tabla de la base de datos); aquí lo simula un `dict`:

```python
from typing import Any
from pydantic.fields import FieldInfo
from pydantic_settings import PydanticBaseSettingsSource

ALMACEN = {"miapp/workers": "16", "miapp/log_level": "warning"}

class AlmacenSource(PydanticBaseSettingsSource):
    def get_field_value(self, field: FieldInfo, field_name: str) -> tuple[Any, str, bool]:
        return ALMACEN.get(f"miapp/{field_name}"), field_name, False

    def __call__(self) -> dict[str, Any]:
        print("ya resuelto:", self.current_state)
        datos = {}
        for nombre, campo in self.settings_cls.model_fields.items():
            valor, clave, _ = self.get_field_value(campo, nombre)
            if valor is not None:
                datos[clave] = valor
        return datos

class ConAlmacen(SoloConfig):
    @classmethod
    def settings_customise_sources(cls, settings_cls, init_settings, env_settings,
                                   dotenv_settings, file_secret_settings):
        return (init_settings, env_settings, AlmacenSource(settings_cls))

print(ConAlmacen())
```

```text
ya resuelto: {'workers': '8'}
workers=8 log_level='warning'
```

`current_state` es el `dict` acumulado por las fuentes de **más** prioridad. Sirve para no pedir a un servicio remoto lo que ya está resuelto y para leer valores que configuran la propia fuente (la dirección del almacén, el token). `settings_sources_data` da el resultado de cada fuente por separado.

`_settings_build_values` también acepta una simple función sin argumentos que devuelva un `dict` (solo llama a `_set_current_state` si la fuente es una `PydanticBaseSettingsSource`), aunque el comprobador de tipos se quejará: para algo serio, hereda de la clase base.

Cuando no sabes de dónde sale un valor, activa el registro de depuración. Lo controla la variable `PYDANTIC_SETTINGS_DEBUG` y escribe en el logger `pydantic_settings` con nivel `DEBUG`:

```python
import io, logging

os.environ["PYDANTIC_SETTINGS_DEBUG"] = "1"
salida = io.StringIO()
registro = logging.getLogger("pydantic_settings")
registro.addHandler(logging.StreamHandler(salida))
registro.setLevel(logging.DEBUG)
ConAlmacen(log_level="critical")
print(salida.getvalue())
del os.environ["PYDANTIC_SETTINGS_DEBUG"]
```

```text
ya resuelto: {'workers': '8', 'log_level': 'critical'}
Resolving settings for 'ConAlmacen' (sources in priority order, highest first):
  InitSettingsSource: {'log_level': 'critical'}
  EnvSettingsSource: {'workers': '8'}
  AlmacenSource: {'workers': '16', 'log_level': 'warning'}
  DefaultSettingsSource: {}
```

El propio código avisa: ese registro puede incluir secretos. Úsalo en tu máquina, nunca en producción.

## La línea de órdenes

La CLI es una fuente más, `CliSettingsSource` (en `sources/providers/cli.py`, el módulo más grande del paquete), construida sobre `argparse`. Se activa con `cli_parse_args`: `True` lee `sys.argv[1:]`, y una lista de cadenas sirve para probarla. `_settings_init_sources` la coloca **delante de todas**: lo que se pasa en la línea de órdenes gana incluso a las variables de entorno.

```python
class Herramienta(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="LIBRO7_", cli_kebab_case=True,
                                      cli_exit_on_error=False, cli_prog_name="miapp")
    debug: bool = False
    max_conexiones: int = 10
    bd: BD = BD()

os.environ["LIBRO7_MAX_CONEXIONES"] = "50"
h = Herramienta(_cli_parse_args=["--debug", "true", "--bd.pool-size", "3"])
print(h.debug, h.max_conexiones, h.bd.pool_size)  # => True 50 3
print(Herramienta(_cli_parse_args=["--max-conexiones=99"]).max_conexiones)  # => 99
```

Los modelos anidados se exponen con puntos (`--bd.pool-size`) y también como JSON (`--bd '{"url": ...}'`); `cli_kebab_case` convierte los guiones bajos en guiones. Un argumento desconocido es un error de `argparse`; con `cli_exit_on_error=False` se convierte en `SettingsError` en vez de terminar el proceso, que es lo que quieres en un test:

```python
try:
    Herramienta(_cli_parse_args=["--colour", "rojo"])
except SettingsError as e:
    print(e)  # => error parsing CLI: unrecognized arguments: --colour rojo
```

La ayuda (`--help`) se genera a partir de los campos, con sus tipos y valores por defecto. Para herramientas con subórdenes, `CliApp.run(Modelo, cli_args=...)` crea la instancia y llama a su método `cli_cmd()`; los campos anotados con `CliSubCommand[...]` se convierten en subórdenes y `CliPositionalArg[...]` en argumentos posicionales:

```python
from pydantic_settings import CliApp, CliPositionalArg, CliSubCommand

class Migrar(BaseModel):
    revision: CliPositionalArg[str]

    def cli_cmd(self):
        print("migrando a", self.revision)

class Gestion(BaseSettings, cli_exit_on_error=False):
    migrar: CliSubCommand[Migrar]

    def cli_cmd(self):
        CliApp.run_subcommand(self)

CliApp.run(Gestion, cli_args=["migrar", "head"])
```

```text
migrando a head
```

Compensa frente a Typer cuando la herramienta es sobre todo **configuración** (un worker, un script de mantenimiento que usa la misma `Settings` que la API): validación, entorno, `.env` y CLI en una sola clase.

## La caché: `settings_cached()`

Crear una `Settings` no es gratis: lee `os.environ` entero, abre ficheros y, si hay fuentes remotas, hace llamadas de red. Por eso se cachea. El patrón clásico es `lru_cache` sobre una función (capítulo 25 de *FastAPI por dentro*). La 2.16 añade una caché propia:

```python
class Ajustes(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="LIBRO7_")
    workers: int = 1

class AjustesWorker(Ajustes):
    pass

os.environ["LIBRO7_WORKERS"] = "2"
a = Ajustes.settings_cached()
os.environ["LIBRO7_WORKERS"] = "3"
print(Ajustes.settings_cached() is a, Ajustes.settings_cached().workers)  # => True 2
print(AjustesWorker.settings_cached().workers)  # => 3
Ajustes.settings_clear_cache()
print(Ajustes.settings_cached().workers)  # => 3
```

Por dentro es un `WeakKeyDictionary` de clase a instancia (`_settings_cache` en `main.py`), con un candado global para consultar el diccionario y **un candado por clase** para construir. Así, una fuente lenta de una clase no bloquea a las demás, y aunque veinte hilos pidan la configuración a la vez, solo uno la construye:

```python
import threading

construcciones = 0

class Contada(BaseSettings):
    x: int = 0

    def __init__(self, **datos):
        global construcciones
        construcciones += 1
        super().__init__(**datos)

hilos = [threading.Thread(target=Contada.settings_cached) for _ in range(20)]
for hilo in hilos:
    hilo.start()
for hilo in hilos:
    hilo.join()
print(construcciones)  # => 1
```

Cada subclase tiene su propia entrada: `settings_clear_cache()` en la clase padre no limpia la de las hijas. En los tests, limpia la caché de la clase exacta que uses (en una fixture con `yield`), o mejor, no uses la caché en los tests y pasa la configuración por `dependency_overrides`, como en el capítulo 24 de *FastAPI por dentro*.

Un último detalle que la caché vuelve peligroso: la instancia cacheada es un objeto compartido por todo el proceso, y `BaseSettings` es mutable. Un test que hace `Ajustes.settings_cached().workers = 99` lo cambia para todos los demás. Si la configuración no debe cambiar en caliente, declara `frozen=True` en `model_config` (capítulo 6) y cualquier asignación lanzará un `ValidationError`.

## Resumen

- `BaseSettings` es un `BaseModel` que, antes de validar, junta los `dict` de varias **fuentes**. El orden lo da `settings_customise_sources()`: argumentos, entorno, `.env`, secretos y, siempre al final, los valores por defecto. Gana la primera fuente que aporte un valor.
- Las fuentes se fusionan con `deep_update`: los modelos anidados se mezclan campo a campo entre fuentes.
- Una fuente devuelve un `dict` de texto; convierte el validador. Listas y modelos se decodifican como JSON salvo con `NoDecode`.
- Un modelo anidado que recibe un `dict` usa los valores por defecto de sus campos, no los de la instancia por defecto (salvo con `nested_model_default_partial_update=True`).
- `BaseSettings` prohíbe los extra: una variable ajena en el `.env` rompe el arranque.
- `secrets_dir` lee un fichero por secreto, con `strip()`, e ignora los enlaces que salen del directorio.
- TOML, `pyproject.toml`, JSON, YAML y nubes se añaden a mano en `settings_customise_sources`. `PYDANTIC_SETTINGS_DEBUG=1` muestra qué aportó cada fuente.
- La CLI es la fuente más prioritaria. `settings_cached()` construye una instancia por clase, segura entre hilos.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Una clase tiene <code>env_prefix="APP_"</code>, <code>env_file=".env"</code> y <code>secrets_dir="/run/secrets"</code>. El campo <code>token</code> aparece en el entorno, en el <code>.env</code> y en <code>/run/secrets/app_token</code>, y además se llama <code>Settings(token="x")</code>. ¿Qué valor gana? ¿Y si se quita el argumento? Explica en qué línea del código se decide.</summary>

Con el argumento gana `"x"`: `InitSettingsSource` es la primera de la tupla que devuelve `settings_customise_sources()`. Sin él, gana el entorno, luego el `.env`, luego el fichero de secretos.

Se decide en `_settings_build_values`, en `state = deep_update(source_state, state)`: lo ya acumulado se aplica **encima** de lo que trae la fuente nueva, así que una fuente posterior solo rellena huecos. Si el valor fuera un `dict`, las claves se mezclarían.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe una fuente <code>JsonEnvSource</code> que lea toda la configuración de una única variable de entorno con un JSON (por ejemplo, <code>APP_CONFIG='{"workers": 4}'</code>), como hacen algunas plataformas. Debe tener menos prioridad que las variables sueltas y más que el <code>.env</code>.</summary>

```python
import json

class JsonEnvSource(PydanticBaseSettingsSource):
    def __init__(self, settings_cls, variable):
        super().__init__(settings_cls)
        self.variable = variable

    def get_field_value(self, field, field_name):
        return None, field_name, False  # no se usa: leemos todo de una vez

    def __call__(self):
        texto = os.environ.get(self.variable)
        if not texto:
            return {}
        datos = json.loads(texto)
        return {k: v for k, v in datos.items() if k in self.settings_cls.model_fields}

class ConJson(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="EJ7_")
    workers: int = 1
    log_level: str = "info"

    @classmethod
    def settings_customise_sources(cls, settings_cls, init_settings, env_settings,
                                   dotenv_settings, file_secret_settings):
        return (init_settings, env_settings, JsonEnvSource(settings_cls, "EJ7_CONFIG"),
                dotenv_settings, file_secret_settings)

os.environ["EJ7_CONFIG"] = '{"workers": 4, "log_level": "debug", "otra": 1}'
os.environ["EJ7_LOG_LEVEL"] = "error"
print(ConJson())  # => workers=4 log_level='error'
```

La posición en la tupla da la prioridad pedida: `EJ7_LOG_LEVEL` gana porque `env_settings` va antes. Filtrar por `model_fields` evita que una clave ajena (`otra`) choque con el `extra="forbid"` de `BaseSettings`. Y como `json.loads` ya entrega tipos (`4` es un `int`), el validador no tiene nada que convertir, igual que con la fuente de TOML.
</details>

<details class="ej" markdown="1">
<summary>3. En producción, tras desplegar, la API conecta con <code>sqlite://</code> en lugar de con PostgreSQL. La clase tiene <code>bd: BD = BD(url="postgresql://...")</code> y el equipo de sistemas acaba de añadir <code>APP_BD__POOL_SIZE=30</code>. ¿Qué ha pasado y cómo lo arreglarías para que no vuelva a ocurrir?</summary>

Antes no había ninguna variable para `bd`, así que se usaba la instancia por defecto con la URL de PostgreSQL. Al añadir `APP_BD__POOL_SIZE`, la fuente de entorno aporta `{"bd": {"pool_size": "30"}}`. Pydantic valida ese `dict` contra `BD` y rellena `url` con el valor por defecto **del campo** de `BD` (`sqlite://`), no con el de la instancia: la URL de producción se pierde sin ningún error.

Arreglos posibles, de más a menos recomendable:

- Que la URL no tenga valor por defecto (`url: str` obligatorio) y venga siempre de la configuración. Un despliegue sin ella falla al arrancar, que es lo que quieres (capítulo 14 de *FastAPI por dentro*).
- Poner los valores por defecto en los campos de `BD`, o activar `nested_model_default_partial_update=True`.

Y un test con solo `APP_BD__POOL_SIZE` que compruebe la URL.
</details>
