# Entornos y paquetes

"En mi máquina funciona." Si has trabajado en equipo, has oído (o dicho) esa frase. Casi siempre la causa es la misma: el código es idéntico, pero el **entorno** no. Otra versión de Python, otra versión de una dependencia o un paquete que alguien instaló a mano y nadie apuntó. Este capítulo explica cómo encuentra Python los paquetes, qué es de verdad un entorno virtual y qué hacen `pip`, `uv` y `pyproject.toml`.

## Dónde busca Python los paquetes

En el capítulo 17 viste que `import` recorre las carpetas de `sys.path`. Al arrancar, Python construye esa lista más o menos así:

1. La carpeta del script que ejecutas (o la actual, en la consola).
2. Las rutas de la variable de entorno `PYTHONPATH`, si existe.
3. La **biblioteca estándar** (`os`, `json`, `asyncio`…), que viene con el propio Python.
4. La carpeta **`site-packages`**: donde se instalan los paquetes de terceros. La añade un módulo especial, `site`, que se importa automáticamente al arrancar.

```python
import sys
import site

print(any("site-packages" in p for p in sys.path))  # => True
print(isinstance(site.getsitepackages(), list))  # => True
```

Así que "instalar un paquete" no es nada mágico: es **copiar sus archivos en `site-packages`**, para que `import` los encuentre.

El problema aparece cuando solo hay un `site-packages` para todo. Tu proyecto A necesita `pydantic` 1 y tu proyecto B, `pydantic` 2. En el mismo `site-packages` solo cabe una versión. Instalar una rompe el otro proyecto.

## Qué es un entorno virtual

Un **entorno virtual** (*venv*) es la solución: **un `site-packages` propio para cada proyecto**. Y es mucho más simple de lo que parece. Un venv es solo una carpeta con:

```text
.venv/
├── pyvenv.cfg             ← dice qué Python "base" se usa
├── bin/                   ← en Windows, Scripts/
│   ├── python             ← enlace (o copia) al intérprete base
│   ├── pip
│   └── activate
└── lib/python3.14/
    └── site-packages/     ← aquí van los paquetes de ESTE proyecto
```

No hay una copia de Python entera. Cuando ejecutas `.venv/bin/python`, el intérprete arranca, ve que hay un `pyvenv.cfg` al lado (o una carpeta por encima) y, en lugar de usar el `site-packages` global, usa el del venv. La biblioteca estándar sigue viniendo del Python base.

Puedes comprobarlo creando un venv desde Python y preguntándole a su intérprete:

```python
import subprocess
import tempfile
import venv
from pathlib import Path

with tempfile.TemporaryDirectory() as carpeta:
    venv.create(carpeta, with_pip=False)
    print((Path(carpeta) / "pyvenv.cfg").exists())  # => True
    python_venv = Path(carpeta) / "bin" / "python"
    salida = subprocess.run(
        [str(python_venv), "-c", "import sys; print(sys.prefix != sys.base_prefix)"],
        capture_output=True, text=True,
    ).stdout.strip()
    print(salida)  # => True
```

Dentro de un venv, `sys.prefix` apunta al venv y `sys.base_prefix`, al Python original. Así sabe tu código si está en un entorno virtual. (En Windows, el intérprete está en `Scripts\python.exe` en lugar de `bin/python`.)

## Qué hace `activate`

`source .venv/bin/activate` **no hace nada mágico**. Solo:

- pone `.venv/bin` al principio de la variable `PATH`, para que al escribir `python` o `pip` se encuentren primero los del venv,
- cambia el *prompt* de la terminal para que veas el nombre del entorno,
- define la variable `VIRTUAL_ENV`.

Por eso puedes usar un venv **sin activarlo**: basta con llamar a su intérprete directamente (`.venv/bin/python app.py`). Es lo que hacen los IDE, los Dockerfiles bien escritos y herramientas como `uv run`.

El error clásico que esto explica: instalas un paquete con `pip install x`, pero al ejecutar te sale `ModuleNotFoundError`. Casi siempre, el `pip` y el `python` que usaste son de entornos distintos. La forma segura de instalar es **`python -m pip install x`**: así el `pip` que se ejecuta es el del mismo Python que vas a usar.

## Qué hace `pip install`

Cuando ejecutas `pip install fastapi`:

1. **Resuelve dependencias.** Consulta el índice de paquetes (PyPI) y averigua qué necesita FastAPI (Starlette, Pydantic…), qué necesitan esas (Pydantic necesita `pydantic-core`, `typing-extensions`…), y busca un conjunto de versiones que sean compatibles entre sí. Esas son las dependencias **transitivas**: no las pediste tú, pero las necesitas.
2. **Descarga** un archivo por paquete. Lo normal es una **wheel** (`.whl`): un zip con los archivos ya listos para copiar. Si no hay wheel para tu sistema, descarga el código fuente (*sdist*) y lo **compila**, lo que puede requerir un compilador de C.
3. **Instala**: descomprime cada wheel en `site-packages` y deja una carpeta `nombre-versión.dist-info` con los metadatos (versión, dependencias, la lista de archivos instalados para poder desinstalarlo). Si el paquete tiene comandos (como `uvicorn` o `pytest`), crea pequeños ejecutables en `bin/`.

Desde tu código puedes consultar esos metadatos con `importlib.metadata`:

```py
from importlib.metadata import version, requires

print(version("pydantic"))   # la versión instalada, por ejemplo '2.14.4'
print(requires("pydantic"))  # ['annotated-types>=0.6.0', 'pydantic-core==…', 'typing-extensions>=…', …]
```

Las wheels con código compilado (NumPy, Pydantic, `cryptography`…) son específicas de un sistema operativo, una arquitectura y una versión de Python. Su nombre lo dice, con tres **etiquetas** al final: versión de Python, ABI y plataforma.

| Nombre (final) | Para qué sirve |
|---|---|
| `…-py3-none-any.whl` | Python puro: vale para cualquier versión 3 y cualquier sistema |
| `…-cp314-cp314-manylinux_2_17_x86_64.whl` | CPython 3.14, Linux de 64 bits (glibc 2.17 o posterior) |
| `…-cp314-cp314t-…whl` | CPython 3.14 **sin GIL** (capítulo 20): necesita su propia wheel |
| `…-cp312-abi3-…whl` | **ABI estable**: compilada una vez, sirve para la 3.12 y todas las posteriores |
| `…-cp315-abi3.abi3t-…whl` | ABI estable válida con y sin GIL, nueva en la 3.15 (PEP 803) |

pip elige la wheel más específica que encaje con tu intérprete. Por eso, cuando sale una versión nueva de Python, a veces un paquete "no se instala" durante unas semanas: todavía no han publicado la wheel para esa versión, y pip intenta compilarlo desde el código fuente. Las bibliotecas que publican `abi3` no tienen ese problema, y con `abi3.abi3t` (3.15) una sola wheel cubre también las versiones sin GIL de la 3.15 en adelante.

## Qué deja instalado un paquete

Mira dentro de la carpeta `.dist-info` de un paquete instalado. Es texto plano, y `importlib.metadata` la lee por ti:

```python
from importlib.metadata import distribution

dist = distribution("pytest")
print(dist.metadata["Name"])  # => pytest
scripts = {ep.name for ep in dist.entry_points if ep.group == "console_scripts"}
print("pytest" in scripts)  # => True
nombres = {f.name for f in dist.files}
print({"METADATA", "RECORD", "WHEEL", "entry_points.txt"} <= nombres)  # => True
```

- `METADATA`: nombre, versión, dependencias (`Requires-Dist`), versión de Python necesaria.
- `RECORD`: la lista de **todos** los archivos instalados, con su hash y su tamaño. `pip uninstall` la usa para saber qué borrar, y por eso desinstalar a mano borrando carpetas deja basura.
- `WHEEL` e `INSTALLER`: con qué se construyó y quién lo instaló (`pip`, `uv`).
- `entry_points.txt`: los **puntos de entrada**, un registro de "nombres que apuntan a funciones" que otros programas pueden consultar.

Los puntos de entrada explican dos cosas que parecen magia. El grupo `console_scripts` dice, por ejemplo, `pytest = _pytest.config:_console_main`; al instalar, pip genera en `bin/` un pequeño script `pytest` que importa ese módulo y llama a esa función con el Python del entorno. Y el grupo `pytest11` es el que usa pytest para descubrir plugins: instalar `pytest-asyncio` basta para activarlo porque deja ahí una entrada, y pytest recorre el grupo al arrancar (capítulo 19).

## "externally-managed-environment"

Si en Ubuntu, Debian o con el Python de Homebrew haces `pip install algo` fuera de un venv, verás un error como `error: externally-managed-environment`. No es un fallo: el sistema operativo usa su propio Python para herramientas internas, y si instalas paquetes en él con pip podrías romperlas. El mensaje te está diciendo exactamente lo que este capítulo recomienda: **usa un entorno virtual**.

## Versiones: rangos y fijaciones

Hay dos tipos de listas de dependencias, y confundirlas es la otra gran causa del "en mi máquina funciona":

- **Lo que tu proyecto necesita**, con **rangos**: `fastapi>=0.115`, `pydantic>=2,<3`. Dice qué versiones son compatibles con tu código.
- **Lo que hay instalado exactamente**, con **versiones fijas** de todo, incluidas las transitivas: `fastapi==X.Y.Z`, `starlette==X.Y.Z`, `pydantic-core==X.Y.Z`… Esto es un **lockfile** (archivo de bloqueo).

Si solo guardas los rangos, cada `pip install` puede instalar versiones distintas según el día: tu compañero instala hoy y le entra una versión nueva de Starlette que tú no tienes. Con un lockfile, todos (y el servidor de producción) instalan **exactamente** lo mismo.

El método tradicional era `pip freeze > requirements.txt`, que vuelca las versiones exactas de todo lo instalado. Funciona, pero mezcla tus dependencias con las transitivas, no distingue las de desarrollo y no tiene hashes de seguridad. Las herramientas modernas generan lockfiles mejores.

Durante años, cada herramienta tuvo su formato de lockfile (`poetry.lock`, `uv.lock`, `pdm.lock`…), incompatibles entre sí. La PEP 751 (2025) definió uno estándar, **`pylock.toml`**: versiones exactas, URL y hashes de cada archivo, y marcadores para saber qué instalar en cada sistema. En las versiones actuales, uv lo genera a partir de su propio lockfile (`uv export --format pylock.toml`) y pip ya sabe instalarlo (`pip install -r pylock.toml`) y crearlo (`pip lock`), ambas cosas marcadas como experimentales en pip 26. Lo práctico hoy: trabaja con el lockfile de tu herramienta y exporta `pylock.toml` cuando otra herramienta (un escáner de seguridad, un despliegue que solo tiene pip) lo necesite.

## `pyproject.toml`

`pyproject.toml` es el archivo estándar para describir un proyecto de Python. Lo leen pip, uv, Poetry, las herramientas de construcción y casi todas las de desarrollo:

```toml
[project]
name = "tienda-api"
version = "0.1.0"
requires-python = ">=3.13"
dependencies = [
    "fastapi>=0.115",
    "sqlalchemy>=2.0",
]

[dependency-groups]
dev = [
    "pytest>=8",
    "ruff",
]

[tool.pytest]
testpaths = ["tests"]
strict = true

[tool.ruff]
line-length = 100
```

- `[project]`: el nombre, la versión, la versión de Python que necesitas y las dependencias **con rangos**.
- `[dependency-groups]` (PEP 735): dependencias que solo hacen falta para desarrollar (tests, linters). **Ojo**: no se excluyen solas. uv instala el grupo `dev` por defecto, porque asume que estás desarrollando; en producción hay que pedirlo explícitamente (`uv sync --no-dev`). pip, desde la 25.1, los instala solo si se lo pides (`pip install --group dev`).
- `[tool.…]`: la configuración de cada herramienta, en un único archivo en lugar de diez archivos sueltos. pytest 9 lee su tabla `[tool.pytest]` con tipos TOML de verdad (listas, booleanos); la forma antigua, `[tool.pytest.ini_options]`, sigue funcionando.

Las versiones exactas no van aquí, sino en el lockfile.

## Construir un paquete: sdist, wheel y backend

¿Quién convierte tu carpeta en una wheel? Ni pip ni uv: lo hace un **backend de construcción**, que declaras en `pyproject.toml`:

```toml
[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"
```

Es la interfaz de la PEP 517: el *frontend* (pip, uv, `python -m build`) crea un entorno aislado, instala lo que pide `requires` y llama a funciones con nombres fijos del backend (`build_wheel`, `build_sdist`…). Así cualquier frontend funciona con cualquier backend: `setuptools`, `hatchling`, `flit-core`, `pdm-backend`, `maturin` (extensiones en Rust) o `uv_build` (el que pone `uv init --package`).

De ahí salen dos formatos:

- **sdist** (`.tar.gz`): el código fuente más los metadatos. Para instalarlo hay que **construirlo**, es decir, ejecutar el backend en tu máquina: puede necesitar un compilador y **ejecuta código del paquete** (por ejemplo, un `setup.py`) durante la instalación.
- **wheel** (`.whl`): el resultado ya construido. Instalarlo es descomprimir y copiar; **no ejecuta nada** del paquete.

Esa diferencia importa en seguridad y en CI: con `pip install --only-binary :all:` (o `uv pip install --no-build`) te aseguras de que nada se compila ni se ejecuta al instalar.

Una aplicación que solo despliegas (una API) no necesita `[build-system]`: no la vas a publicar como paquete. uv la trata entonces como proyecto "no empaquetado" e instala solo sus dependencias. Lo necesitas si es una biblioteca, si quieres comandos propios (`[project.scripts]`) o si otros proyectos la van a instalar.

## uv

**uv** es un gestor de proyectos y paquetes escrito en Rust. Sustituye a la vez a `pip`, `venv`, `pip-tools` y `pyenv`, y es muchísimo más rápido (instala en segundos lo que pip tarda minutos). Por debajo hace exactamente lo que has visto en este capítulo: crea un venv, resuelve dependencias, descarga wheels y las copia en `site-packages`. El flujo de trabajo:

```bash
uv init tienda-api          # crea pyproject.toml, .python-version, etc.
cd tienda-api
uv add fastapi sqlalchemy   # añade a [project.dependencies] e instala
uv add --dev pytest         # añade al grupo de desarrollo
uv run pytest               # ejecuta dentro del entorno, sin activarlo
uv sync                     # deja el .venv exactamente como dice uv.lock
```

- `uv add` modifica `pyproject.toml` (los rangos) **y** actualiza `uv.lock` (las versiones exactas de todo, con hashes, válidas para todos los sistemas operativos).
- `uv sync` hace que tu `.venv` coincida **exactamente** con el lockfile: instala lo que falta y **quita lo que sobra**. Es lo que ejecutas tras hacer `git pull`. En CI y en el Dockerfile, añade `--locked` (falla si `uv.lock` no está al día con `pyproject.toml`, en lugar de regenerarlo en silencio) y, en la imagen de producción, `--no-dev`: `uv sync --locked --no-dev`.
- `uv run` sincroniza el entorno si hace falta y ejecuta el comando con el Python del venv.
- El archivo `.python-version` fija la versión de Python del proyecto, y uv la descarga si no la tienes.

Sube a git `pyproject.toml`, `uv.lock` y `.python-version`. **No subas `.venv`**: se regenera con `uv sync`.

## Herramientas y scripts sueltos: `uvx` y la PEP 723

No todo es un proyecto. Para las **herramientas de línea de comandos** (`ruff`, `httpie`, `pre-commit`) no quieres instalarlas en el venv de cada proyecto ni en el Python del sistema. uv les da a cada una su propio entorno:

```bash
uvx ruff check .            # entorno temporal en caché: ejecuta y listo
uv tool install httpie      # entorno permanente propio y el comando "http" en el PATH
```

Es lo mismo que hacía `pipx`: un venv por herramienta y un enlace a su `console_scripts`.

Para **scripts sueltos**, la PEP 723 permite declarar las dependencias dentro del propio archivo, en un comentario con formato TOML:

```py
# /// script
# requires-python = ">=3.13"
# dependencies = ["httpx>=0.28"]
# ///
import httpx

print(httpx.get("https://example.com").status_code)
```

`uv run informe.py` lee ese bloque, crea (o reutiliza) un entorno con esas dependencias y ejecuta el script. Es la forma limpia de compartir un script de mantenimiento sin un `requirements.txt` aparte. pip también lo entiende (`pip install --requirements-from-script informe.py`).

## Instalaciones editables

Cuando desarrollas tu propio paquete, quieres que `import mi_paquete` use el código que estás editando, no una copia. Eso es una instalación **editable** (`pip install -e .`; uv lo hace por defecto con tu propio proyecto cuando tiene `[build-system]`). Según la PEP 660, el backend decide cómo hacerlo, y hay dos mecanismos:

- Un archivo `.pth` en `site-packages` con la ruta de tu código. Al arrancar, el módulo `site` lee cada `.pth` y añade sus líneas a `sys.path`.
- Un finder propio en `sys.meta_path` (capítulo 17), que sabe dónde está cada módulo de tu paquete sin tocar `sys.path`.

Los cambios se ven al momento, sin reinstalar (salvo si cambias los metadatos, como las dependencias o los `console_scripts`). Un detalle de la 3.15: los `.pth` también podían ejecutar código con líneas que empiezan por `import`; la PEP 829 añade los archivos `.start` para eso y marca esas líneas como obsoletas. Las líneas con rutas no cambian.

## Lista de comprobación para "en mi máquina funciona"

Cuando algo funciona en un sitio y en otro no, revisa en este orden:

1. **¿Misma versión de Python?** `python --version` en los dos sitios. Fíjala con `requires-python` y `.python-version`.
2. **¿Se está usando el entorno que crees?** Ejecuta `python -c "import sys; print(sys.executable)"`.
3. **¿Mismas versiones de paquetes?** Compara `pip freeze` (o `uv pip list`) de los dos sitios. La solución definitiva es un lockfile y `uv sync`.
4. **¿Variables de entorno distintas?** Configuración, `PYTHONPATH`, credenciales…
5. **¿Sistema operativo distinto?** Rutas, mayúsculas en nombres de archivo (macOS y Windows no las distinguen, Linux sí), saltos de línea, codificación (capítulo 5).

## Resumen

- Los paquetes de terceros viven en `site-packages`, que el módulo `site` añade a `sys.path` al arrancar.
- Un venv es una carpeta con un `pyvenv.cfg` y su propio `site-packages`; `activate` solo cambia el `PATH`.
- Usa `python -m pip` (o `uv`) para instalar en el mismo Python que vas a ejecutar.
- `pip install` resuelve dependencias, descarga wheels (o compila) y las descomprime en `site-packages`. Las etiquetas del nombre de la wheel dicen para qué Python, ABI y plataforma sirve.
- `.dist-info` guarda los metadatos, `RECORD` (lo que hay que borrar al desinstalar) y los puntos de entrada, de donde salen los comandos de `bin/` y los plugins de pytest.
- Un backend PEP 517 construye las sdist y las wheels; instalar una sdist ejecuta código, instalar una wheel no.
- Rangos en `pyproject.toml`, versiones exactas en un lockfile (`uv.lock`, o el estándar `pylock.toml`). `uv sync --locked --no-dev` deja producción idéntica al lockfile y sin herramientas de desarrollo.
- `uvx` y `uv tool` aíslan las herramientas; la PEP 723 pone las dependencias de un script dentro del propio script.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Haces <code>pip install requests</code>, pero <code>python app.py</code> da <code>ModuleNotFoundError: No module named 'requests'</code>. ¿Cómo averiguas qué pasa?</summary>

Compara qué Python usa cada comando. `pip --version` te dice a qué Python pertenece ese pip (y su `site-packages`). `python -c "import sys; print(sys.executable)"` te dice qué intérprete ejecuta tu código. Si no coinciden (por ejemplo, el pip es el del sistema y el python es el del venv, o al revés), instalaste en otro sitio. Solución: `python -m pip install requests`, o mejor, `uv add requests`.
</details>

<details class="ej" markdown="1">
<summary>2. Tu <code>requirements.txt</code> tiene <code>fastapi</code> sin versión. El despliegue de hoy falla con un error que no tenías ayer, sin haber tocado el código. ¿Qué ha podido pasar?</summary>

Sin versión fija, cada instalación coge la última versión disponible de FastAPI y de todas sus dependencias transitivas. Si ayer salió una versión nueva de alguna con un cambio incompatible, el despliegue de hoy la instala. La solución es tener un lockfile (`uv.lock`, un `pylock.toml` o al menos un `requirements.txt` generado con `pip freeze` o `uv pip compile`), instalar con `uv sync --locked` para que el despliegue falle si el lockfile no está al día, y usar rangos razonables en `pyproject.toml`.

Ya que revisas el despliegue: si la imagen de producción lleva pytest y ruff, estás instalando también el grupo `dev`; añade `--no-dev`.
</details>

<details class="ej" markdown="1">
<summary>3. Escribe un script que diga si se está ejecutando dentro de un entorno virtual y dónde está su <code>site-packages</code>.</summary>

```python
import sys
import sysconfig

def info_entorno():
    en_venv = sys.prefix != sys.base_prefix
    return {
        "venv": en_venv,
        "python": sys.executable,
        "site_packages": sysconfig.get_paths()["purelib"],
    }

info = info_entorno()
print(sorted(info))  # => ['python', 'site_packages', 'venv']
print(isinstance(info["venv"], bool))  # => True
```

`sysconfig.get_paths()["purelib"]` devuelve el `site-packages` del entorno en el que se ejecuta el script.
</details>
