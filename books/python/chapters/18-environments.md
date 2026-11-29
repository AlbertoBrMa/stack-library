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

Las wheels con código compilado (NumPy, Pydantic, `cryptography`…) son específicas de un sistema operativo, una arquitectura y una versión de Python. Su nombre lo dice: `pydantic_core-…-cp314-cp314-manylinux_2_17_x86_64.whl` es para CPython 3.14 en Linux de 64 bits. Por eso, cuando sale una versión nueva de Python, a veces un paquete "no se instala" durante unas semanas: todavía no han publicado la wheel para esa versión, y pip intenta compilarlo desde el código fuente.

## "externally-managed-environment"

Si en Ubuntu, Debian o con el Python de Homebrew haces `pip install algo` fuera de un venv, verás un error como `error: externally-managed-environment`. No es un fallo: el sistema operativo usa su propio Python para herramientas internas, y si instalas paquetes en él con pip podrías romperlas. El mensaje te está diciendo exactamente lo que este capítulo recomienda: **usa un entorno virtual**.

## Versiones: rangos y fijaciones

Hay dos tipos de listas de dependencias, y confundirlas es la otra gran causa del "en mi máquina funciona":

- **Lo que tu proyecto necesita**, con **rangos**: `fastapi>=0.115`, `pydantic>=2,<3`. Dice qué versiones son compatibles con tu código.
- **Lo que hay instalado exactamente**, con **versiones fijas** de todo, incluidas las transitivas: `fastapi==X.Y.Z`, `starlette==X.Y.Z`, `pydantic-core==X.Y.Z`… Esto es un **lockfile** (archivo de bloqueo).

Si solo guardas los rangos, cada `pip install` puede instalar versiones distintas según el día: tu compañero instala hoy y le entra una versión nueva de Starlette que tú no tienes. Con un lockfile, todos (y el servidor de producción) instalan **exactamente** lo mismo.

El método tradicional era `pip freeze > requirements.txt`, que vuelca las versiones exactas de todo lo instalado. Funciona, pero mezcla tus dependencias con las transitivas, no distingue las de desarrollo y no tiene hashes de seguridad. Las herramientas modernas generan lockfiles mejores.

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

[tool.pytest.ini_options]
testpaths = ["tests"]

[tool.ruff]
line-length = 100
```

- `[project]`: el nombre, la versión, la versión de Python que necesitas y las dependencias **con rangos**.
- `[dependency-groups]`: dependencias que solo hacen falta para desarrollar (tests, linters). No se instalan en producción.
- `[tool.…]`: la configuración de cada herramienta, en un único archivo en lugar de diez archivos sueltos.

Las versiones exactas no van aquí, sino en el lockfile.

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
- `uv sync` hace que tu `.venv` coincida **exactamente** con el lockfile: instala lo que falta y **quita lo que sobra**. Es lo que ejecutas tras hacer `git pull`, y lo que ejecutaría tu pipeline de CI o tu Dockerfile.
- `uv run` sincroniza el entorno si hace falta y ejecuta el comando con el Python del venv.
- El archivo `.python-version` fija la versión de Python del proyecto, y uv la descarga si no la tienes.

Sube a git `pyproject.toml`, `uv.lock` y `.python-version`. **No subas `.venv`**: se regenera con `uv sync`.

## Instalaciones editables

Cuando desarrollas tu propio paquete, quieres que `import mi_paquete` use el código que estás editando, no una copia. Eso es una instalación **editable** (`pip install -e .`; uv lo hace por defecto con tu propio proyecto). En lugar de copiar los archivos a `site-packages`, deja allí un pequeño archivo `.pth` (o un mecanismo equivalente) que añade la carpeta de tu código a `sys.path`. Los cambios se ven al momento, sin reinstalar.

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
- `pip install` resuelve dependencias, descarga wheels (o compila) y las descomprime en `site-packages`.
- Rangos en `pyproject.toml`, versiones exactas en un lockfile. `uv sync` deja el entorno idéntico al lockfile.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Haces <code>pip install requests</code>, pero <code>python app.py</code> da <code>ModuleNotFoundError: No module named 'requests'</code>. ¿Cómo averiguas qué pasa?</summary>

Compara qué Python usa cada comando. `pip --version` te dice a qué Python pertenece ese pip (y su `site-packages`). `python -c "import sys; print(sys.executable)"` te dice qué intérprete ejecuta tu código. Si no coinciden (por ejemplo, el pip es el del sistema y el python es el del venv, o al revés), instalaste en otro sitio. Solución: `python -m pip install requests`, o mejor, `uv add requests`.
</details>

<details class="ej" markdown="1">
<summary>2. Tu <code>requirements.txt</code> tiene <code>fastapi</code> sin versión. El despliegue de hoy falla con un error que no tenías ayer, sin haber tocado el código. ¿Qué ha podido pasar?</summary>

Sin versión fija, cada instalación coge la última versión disponible de FastAPI y de todas sus dependencias transitivas. Si ayer salió una versión nueva de alguna con un cambio incompatible, el despliegue de hoy la instala. La solución es tener un lockfile (`uv.lock`, o al menos un `requirements.txt` generado con `pip freeze` o `uv pip compile`) y usar rangos razonables en `pyproject.toml`.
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
