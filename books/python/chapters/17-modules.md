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

Como la carpeta de tu script va primero, si creas un archivo llamado `random.py`, `json.py` o `requests.py` en tu proyecto, **tapará** al módulo real. Cualquier `import random`, incluido el de otras bibliotecas, cargará el tuyo. Es un error muy común en principiantes y muy desconcertante. Las versiones recientes de Python intentan avisarte en el mensaje de error cuando sospechan que pasa esto.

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

Lo correcto es poner ese trabajo en funciones que se llaman explícitamente (por ejemplo, en el evento de arranque de tu aplicación) y, para scripts, usar `if __name__ == "__main__":` (capítulo 1).

## Imports perezosos (3.15)

Python 3.15 añade los **imports perezosos explícitos** (PEP 810). Con la palabra `lazy`, el módulo no se carga en el momento del import, sino la primera vez que usas el nombre:

```py
lazy import json

def exporta(datos):
    return json.dumps(datos)  # json se carga aquí, la primera vez
```

Es muy útil en herramientas de línea de comandos y aplicaciones con muchos módulos, donde cada comando solo usa una parte: el arranque se vuelve mucho más rápido. Antes de la 3.15, el truco equivalente era importar dentro de la función.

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
- No hagas trabajo pesado a nivel de módulo; usa `lazy import` (3.15) o imports dentro de funciones para retrasar cargas.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Tu test hace <code>patch("pagos.stripe_client.cobrar")</code> pero se sigue llamando a Stripe de verdad. <code>servicio.py</code> tiene <code>from pagos.stripe_client import cobrar</code>. ¿Por qué?</summary>

`servicio` tiene su propio nombre `cobrar`, que apunta a la función original desde el momento en que se importó. El patch reemplaza el atributo en `pagos.stripe_client`, pero `servicio.cobrar` sigue apuntando a la función real. Hay que parchear `servicio.cobrar`.
</details>

<details class="ej" markdown="1">
<summary>2. ¿Cuántas veces se imprime "cargando" si tres módulos distintos hacen <code>import utils</code> y <code>utils.py</code> tiene un <code>print("cargando")</code> suelto?</summary>

Una. La primera importación ejecuta el módulo y lo guarda en `sys.modules`; las otras dos lo encuentran allí. (Salvo que lo ejecutes también como script: `python utils.py` lo carga como `__main__`, y un `import utils` posterior lo cargaría otra vez con el nombre `utils`.)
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

Esto es, a grandes rasgos, lo que hace el sistema de importación: crear un módulo, ejecutar su código en su diccionario y registrarlo.
</details>
