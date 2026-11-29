# Módulos e imports

`import` parece la instrucción más aburrida de Python, hasta que te encuentras con un import circular, un test que no consigue "mockear" una función o un archivo llamado `random.py` que rompe todo el proyecto. Todos esos problemas tienen la misma explicación: cómo funciona el sistema de importación.

## Qué es un módulo

Un **módulo** es un objeto (de tipo `module`) con su propio espacio de nombres: un diccionario con todo lo que se definió en el archivo. Cuando haces `import json`, obtienes ese objeto y lo asignas al nombre `json`:

```python
import json

print(type(json).__name__)  # => module
print("dumps" in json.__dict__)  # => True
print(json.__name__)  # => json
```

Un **paquete** es un módulo que puede contener otros módulos: una carpeta, normalmente con un archivo `__init__.py`. Cuando importas `app.servicios.pagos`, Python importa primero `app`, luego `app.servicios` y luego `app.servicios.pagos`, ejecutando el `__init__.py` de cada nivel.

## Los pasos de `import x`

Cuando CPython ejecuta `import x`:

1. **Mira en `sys.modules`**, un diccionario con todos los módulos ya importados. Si `x` está, lo usa y no hace nada más.
2. Si no está, **lo busca**: recorre una lista de *finders* que miran en los módulos integrados, en los módulos congelados y en las carpetas de `sys.path`, en ese orden.
3. Cuando lo encuentra, **crea un objeto módulo vacío y lo mete en `sys.modules`**, antes de ejecutar nada.
4. **Ejecuta el código del módulo** de arriba abajo dentro del espacio de nombres de ese objeto (compilándolo antes, o usando el `.pyc` de `__pycache__`).
5. **Asigna** el módulo al nombre `x` en el espacio de nombres de quien lo importó.

Los pasos 1 y 3 explican dos cosas importantes.

**Un módulo se ejecuta solo una vez**, por mucho que lo importes desde veinte sitios. Por eso un módulo funciona como un *singleton* natural: una variable a nivel de módulo (una configuración, un cliente de base de datos) es la misma para todos los que la importan.

```python
import sys
import json
import json as otra_vez

print(json is otra_vez)  # => True
print(sys.modules["json"] is json)  # => True
```

**Los imports circulares** se entienden con el paso 3: el módulo está en `sys.modules` **antes** de terminar de ejecutarse. Lo vemos más abajo.

## `sys.path` y el peligro de tapar módulos

`sys.path` es la lista de carpetas donde se buscan los módulos, en orden. La **primera** entrada es la carpeta del script que ejecutas (o la carpeta actual, en la consola). Después van las rutas de la biblioteca estándar y la de `site-packages`, donde `pip` instala los paquetes (lo verás a fondo en el capítulo 18).

```py
import sys
for ruta in sys.path:
    print(ruta)
```

Como la carpeta de tu script va primero, si creas un archivo llamado `random.py`, `json.py` o `requests.py` en tu proyecto, **tapará** al módulo real. Cualquier `import random`, incluido el de otras bibliotecas, cargará el tuyo. Es un error muy común en principiantes y muy desconcertante. Desde la 3.13, si luego falla un atributo, el mensaje te da la pista: `module 'random' has no attribute 'randint' (consider renaming '…/random.py' since it has the same name as the standard library module named 'random'…)`.

Si ejecutas con `python -m paquete.modulo`, la primera entrada es la carpeta actual en lugar de la del script. Y con la opción `-P` (o la variable `PYTHONSAFEPATH`, desde la 3.11) Python no añade ninguna de las dos: es una buena defensa en scripts de sistema y contenedores.

## `import x` frente a `from x import y`

Las dos formas cargan el módulo entero (el paso 4 es el mismo). La diferencia está en el paso 5, en **qué nombre se crea y a qué apunta**:

- `import config` crea el nombre `config`, que apunta al **módulo**. Cada vez que escribes `config.DEBUG`, se busca `DEBUG` en el módulo **en ese momento**.
- `from config import DEBUG` crea el nombre `DEBUG` en tu módulo, que apunta al **objeto** que `config.DEBUG` tenía en el momento del import. Es una asignación normal (capítulo 3): si luego alguien reasigna `config.DEBUG`, tu `DEBUG` sigue apuntando al objeto viejo.

```python
import types
import sys

config = types.ModuleType("config")
config.DEBUG = False
sys.modules["config"] = config

from config import DEBUG
import config as cfg

cfg.DEBUG = True  # alguien cambia la configuración
print(DEBUG)  # => False
print(cfg.DEBUG)  # => True
```

Esto explica un problema clásico en los tests con `unittest.mock.patch`: **hay que parchear el nombre donde se usa, no donde se define**. Si `servicio.py` hace `from email_utils import enviar`, el nombre que usa `servicio` es `servicio.enviar`. Parchear `email_utils.enviar` no le afecta, porque `servicio` ya tiene su propia referencia al objeto original. Lo correcto es `patch("servicio.enviar")`. Lo verás funcionando en el capítulo 19.

## Imports circulares

Supón que `modelos.py` importa `servicios.py` y `servicios.py` importa `modelos.py`:

```py
# modelos.py
from servicios import calcula_precio
class Producto: ...

# servicios.py
from modelos import Producto
def calcula_precio(p): ...
```

Si ejecutas `import modelos`, pasa esto:

1. Python crea el módulo `modelos` vacío, lo mete en `sys.modules` y empieza a ejecutarlo.
2. Primera línea: `from servicios import calcula_precio`. Crea `servicios` vacío y empieza a ejecutarlo.
3. Primera línea de `servicios`: `from modelos import Producto`. `modelos` **ya está en `sys.modules`**, así que no lo vuelve a ejecutar… pero está a medio hacer: todavía no ha llegado a la línea `class Producto`.
4. `ImportError: cannot import name 'Producto' from partially initialized module 'modelos' (most likely due to a circular import)`.

El mensaje de error lo dice claro: *partially initialized module*. Las soluciones, de mejor a peor:

1. **Reorganizar**: casi siempre un import circular indica que dos módulos están demasiado acoplados. Mueve lo compartido a un tercer módulo del que dependan los dos.
2. **Importar el módulo y no el nombre** (`import modelos` y luego `modelos.Producto` dentro de la función): el acceso al atributo ocurre más tarde, cuando el módulo ya terminó de cargarse.
3. **Importar dentro de la función** que lo necesita.
4. Si el import solo hace falta para las anotaciones de tipo, ponerlo dentro de `if TYPE_CHECKING:`.

## Importar ejecuta código

Como importar ejecuta el módulo, **todo lo que esté a nivel superior se ejecuta al importar**: conexiones a base de datos, lecturas de ficheros, llamadas de red… Por eso es mala práctica hacer trabajo pesado o con efectos secundarios a nivel de módulo. Hace que importar sea lento, que los tests sean difíciles (importar el módulo ya intenta conectarse a la base de datos) y que el orden de los imports importe.

Lo correcto es poner ese trabajo en funciones que se llaman explícitamente (en FastAPI, en el `lifespan` de la aplicación) y, para scripts, usar `if __name__ == "__main__":` (capítulo 1).

## `python -m` y el módulo que se importa dos veces

El archivo que ejecutas no se registra con su nombre, sino como `__main__`. Si `tareas.py` se ejecuta con `python tareas.py` (o `python -m tareas`) y otro módulo hace `import tareas`, en `sys.modules` acaban **dos** módulos distintos con el mismo código: `__main__` y `tareas`. Se ejecuta dos veces, y sus variables globales, sus clases y sus excepciones están duplicadas:

```py
# tareas.py
class ErrorTarea(Exception): ...

if __name__ == "__main__":
    import worker          # worker.py hace "from tareas import ErrorTarea"
    worker.lanza()         # lanza tareas.ErrorTarea…
    # …y un "except ErrorTarea" aquí no la captura: es __main__.ErrorTarea, otra clase
```

Regla práctica: el módulo que ejecutas como programa debe ser pequeño, un punto de entrada que importa el resto y no es importado por nadie. Es lo que hace `uvicorn app.main:app`: importa tu módulo con su nombre real, sin ejecutarlo como `__main__`.

## El import por dentro: finders, loaders y specs

Los pasos de `import x` que viste antes los hace una maquinaria escrita casi toda en Python (`importlib`), y puedes engancharte a ella. Las piezas:

- **`sys.meta_path`**: la lista de *finders*. Python les pregunta en orden "¿sabes dónde está el módulo `x`?". De serie hay tres: `BuiltinImporter` (módulos compilados dentro del intérprete, como `sys`), `FrozenImporter` (módulos congelados, como los de arranque) y `PathFinder` (el que recorre `sys.path`).
- Un finder responde con un **`ModuleSpec`**: la ficha del módulo (nombre, de dónde sale, qué *loader* lo carga, si es un paquete).
- El **loader** crea el objeto módulo y ejecuta su código (`exec_module`).

```python
import json
import sys

nombres = {getattr(f, "__name__", type(f).__name__) for f in sys.meta_path}
print({"BuiltinImporter", "FrozenImporter", "PathFinder"} <= nombres)  # => True

spec = json.__spec__
print(spec.name)  # => json
print(spec.origin.endswith("__init__.py"))  # => True
print(spec.submodule_search_locations is not None)  # => True
```

`json` es un paquete (tiene `submodule_search_locations`) y su código sale de `json/__init__.py`. Uso `<=` sobre un conjunto porque algunas herramientas añaden sus propios finders a `sys.meta_path`.

Para ver que no hay magia, aquí tienes un finder que sirve módulos desde un diccionario en memoria. Es, en pequeño, lo que hacen pytest para reescribir los `assert` (capítulo 19) o las instalaciones editables (capítulo 18):

```python
import importlib.abc
import importlib.util
import sys

FUENTES = {"saludos": "def hola(nombre):\n    return f'hola, {nombre}'\n"}

class FinderEnMemoria(importlib.abc.MetaPathFinder, importlib.abc.Loader):
    def find_spec(self, nombre, ruta, objetivo=None):
        if nombre not in FUENTES:
            return None  # no es mío: que pruebe el siguiente finder
        return importlib.util.spec_from_loader(nombre, self)

    def create_module(self, spec):
        return None  # None: crea un módulo normal

    def exec_module(self, modulo):
        exec(FUENTES[modulo.__name__], modulo.__dict__)

sys.meta_path.insert(0, FinderEnMemoria())
import saludos

print(saludos.hola("Ana"))  # => hola, Ana
print(type(saludos.__spec__.loader).__name__)  # => FinderEnMemoria
sys.meta_path.pop(0)
```

### Los `.pyc` y cuándo se invalidan

`PathFinder` encuentra `modelos.py`, pero el loader no siempre lo compila: mira antes en `__pycache__/modelos.cpython-314.pyc` (el nombre lleva la versión, porque el bytecode cambia entre versiones). La cabecera del `.pyc` guarda un número mágico de la versión y la **fecha de modificación y el tamaño** del `.py` del que salió. Si no coinciden con los del `.py` actual, recompila. Por eso un `.pyc` nunca "se queda viejo" al editar, pero sí puede pasar si copias ficheros conservando fechas raras; para esos casos existen los `.pyc` basados en hash (PEP 552).

```python
import importlib.util

ruta = importlib.util.cache_from_source("app/modelos.py")
print(ruta.startswith("app/__pycache__/modelos.cpython-"))  # => True
print(len(importlib.util.MAGIC_NUMBER))  # => 4
```

### Paquetes sin `__init__.py`

Si una carpeta no tiene `__init__.py`, `PathFinder` la acepta igualmente como **paquete de espacio de nombres** (PEP 420): un paquete sin código propio cuyas partes pueden estar repartidas en varias carpetas de `sys.path`. Así distintos paquetes instalados pueden aportar módulos a un mismo `empresa.*`. La contrapartida: si olvidas el `__init__.py`, todo parece funcionar, pero algunas herramientas (descubrimiento de tests, empaquetado, análisis de tipos) se comportan distinto. En tu propio código, pon siempre `__init__.py`.

### `__getattr__` de módulo (PEP 562)

Un módulo puede definir una función `__getattr__(nombre)`, que se llama cuando no encuentra un atributo, igual que en las clases (capítulo 12). Se usa para cargar cosas pesadas solo cuando se piden o para avisar de nombres obsoletos sin romper a quien los usa:

```python
import sys
import types
import warnings

ajustes = types.ModuleType("ajustes")
exec(
    "import warnings\n"
    "TIMEOUT = 30\n"
    "def __getattr__(nombre):\n"
    "    if nombre == 'TIEMPO_MAXIMO':  # nombre antiguo\n"
    "        warnings.warn('usa TIMEOUT', DeprecationWarning, stacklevel=2)\n"
    "        return TIMEOUT\n"
    "    raise AttributeError(nombre)\n",
    ajustes.__dict__,
)
sys.modules["ajustes"] = ajustes

with warnings.catch_warnings(record=True) as avisos:
    warnings.simplefilter("always")
    valor = ajustes.TIEMPO_MAXIMO
print(valor)  # => 30
print(avisos[0].category.__name__)  # => DeprecationWarning
```

## Imports perezosos (3.15)

Python 3.15 añade los **imports perezosos explícitos** (PEP 810). Con la palabra `lazy`, el módulo no se carga en el momento del import: el nombre queda ligado a un objeto intermediario (`types.LazyImportType`) y el import de verdad ocurre la primera vez que usas el nombre:

```py
lazy import json
lazy from pathlib import Path

def exporta(datos):
    return json.dumps(datos)  # json se carga aquí, la primera vez
```

Es muy útil en herramientas de línea de comandos y aplicaciones con muchos módulos, donde cada comando solo usa una parte: el arranque se vuelve mucho más rápido. Detalles que conviene saber (comprobados con la 3.15):

- Solo se permite en el nivel superior del módulo. Dentro de una función, de una clase o de un bloque `try` es un `SyntaxError` (`lazy import not allowed inside functions`). Tampoco vale con `from x import *`.
- **Los errores también se retrasan.** `lazy import no_existe` no falla al importar, sino al primer uso, con el `ModuleNotFoundError` de siempre. En una API, eso puede convertir un fallo de arranque en un fallo en la primera petición que use ese módulo.
- Si tu código tiene que funcionar también en versiones anteriores, define `__lazy_modules__ = ["json", "pathlib"]` al principio del módulo: la 3.15 trata esos imports normales como perezosos y las versiones anteriores ignoran la variable.
- Con `-X lazy_imports=all` (o `PYTHON_LAZY_IMPORTS=all`) se vuelven perezosos todos los imports del programa; sirve para medir cuánto ganarías.

Antes de la 3.15, los trucos equivalentes son importar dentro de la función o el `__getattr__` de módulo que acabas de ver.

## Paquetes: `__init__.py` e imports relativos

El `__init__.py` de un paquete se ejecuta al importar el paquete. Se suele usar para exponer una API cómoda:

```py
# app/servicios/__init__.py
from .pagos import cobrar
from .emails import enviar

__all__ = ["cobrar", "enviar"]
```

Así, quien use el paquete escribe `from app.servicios import cobrar` sin conocer la estructura interna. El `.` es un **import relativo**: "desde este mismo paquete". `..` sube un nivel. Los imports relativos solo funcionan dentro de paquetes; por eso, si ejecutas un archivo de un paquete directamente con `python app/servicios/pagos.py`, fallan. La forma correcta es `python -m app.servicios.pagos` desde la raíz del proyecto, que ejecuta el módulo como parte de su paquete.

`__all__` define qué se importa con `from paquete import *` (que, de todos modos, deberías evitar fuera de la consola).

## Resumen

- Un módulo es un objeto con un espacio de nombres; se ejecuta una sola vez y queda en `sys.modules`.
- `sys.path` empieza por la carpeta de tu script: no llames a tus archivos como módulos existentes.
- `from x import y` copia la referencia en el momento del import; parchea en los tests donde se usa el nombre.
- Los imports circulares fallan porque el módulo está registrado antes de terminar de ejecutarse.
- El script que ejecutas es `__main__`: si alguien lo importa con su nombre, existe dos veces.
- Los finders de `sys.meta_path` devuelven un `ModuleSpec` y el loader ejecuta el código; puedes añadir tus propios finders.
- Los `.pyc` se recompilan cuando cambian la fecha o el tamaño del `.py`; una carpeta sin `__init__.py` es un paquete de espacio de nombres.
- No hagas trabajo pesado a nivel de módulo; usa `lazy import` (3.15, con los errores retrasados al primer uso), `__getattr__` de módulo o imports dentro de funciones para retrasar cargas.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Tu test hace <code>patch("pagos.stripe_client.cobrar")</code> pero se sigue llamando a Stripe de verdad. <code>servicio.py</code> tiene <code>from pagos.stripe_client import cobrar</code>. ¿Por qué?</summary>

`servicio` tiene su propio nombre `cobrar`, que apunta a la función original desde el momento en que se importó. El patch reemplaza el atributo en `pagos.stripe_client`, pero `servicio.cobrar` sigue apuntando a la función real. Hay que parchear `servicio.cobrar`.
</details>

<details class="ej" markdown="1">
<summary>2. ¿Cuántas veces se imprime "cargando" si tres módulos distintos hacen <code>import utils</code> y <code>utils.py</code> tiene un <code>print("cargando")</code> suelto?</summary>

Una. La primera importación ejecuta el módulo y lo guarda en `sys.modules`; las otras dos lo encuentran allí. (Salvo que lo ejecutes también como script: `python utils.py` lo carga como `__main__`, y un `import utils` posterior lo cargaría otra vez con el nombre `utils`, como viste en la sección de `python -m`.)

Con la 3.15 hay un caso más: si los tres hicieran `lazy import utils`, "cargando" se imprimiría también una sola vez, pero no al importar, sino la primera vez que alguno usara `utils.algo`.
</details>

<details class="ej" markdown="1">
<summary>3. Comprueba que un módulo creado a mano se comporta como uno importado.</summary>

```python
import sys
import types

mod = types.ModuleType("contador")
exec("valor = 0\ndef suma():\n    global valor\n    valor += 1", mod.__dict__)
sys.modules["contador"] = mod

import contador
contador.suma()
contador.suma()
print(contador.valor)  # => 2
```

Esto es, a grandes rasgos, lo que hace el sistema de importación: crear un módulo, ejecutar su código en su diccionario y registrarlo. La diferencia con el finder de la sección "El import por dentro" es que aquí te saltas la búsqueda: metes el módulo directamente en `sys.modules`, que es el paso 1, y `import` ya no pregunta a ningún finder.
</details>
