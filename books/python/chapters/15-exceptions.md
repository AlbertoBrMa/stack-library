# Excepciones y gestores de contexto

Un backend pasa la mitad de su vida gestionando cosas que fallan: peticiones mal formadas, bases de datos caídas, timeouts. Y la otra mitad abriendo y cerrando recursos: conexiones, ficheros, transacciones. Este capítulo trata de las dos cosas, porque en Python están muy unidas.

## Qué es una excepción

Una excepción es un **objeto**, instancia de una clase que hereda de `BaseException`. Cuando se lanza (`raise`), Python interrumpe el flujo normal y empieza a **deshacer la pila de llamadas**: sale de la función actual, luego de la que la llamó, y así sucesivamente, buscando un `try` con un `except` que encaje. Si llega arriba del todo sin encontrarlo, el programa termina e imprime el *traceback*: la lista de marcos que ha ido atravesando.

La jerarquía importa:

```python
print(issubclass(KeyError, LookupError))  # => True
print(issubclass(LookupError, Exception))  # => True
print(issubclass(KeyboardInterrupt, Exception))  # => False
```

- `Exception` es la base de los errores "normales".
- `KeyboardInterrupt` (Ctrl+C) y `SystemExit` (`sys.exit()`) heredan directamente de `BaseException`, para que un `except Exception:` no los capture y el programa se pueda parar.
- `GeneratorExit` (la que usa `close()` para cerrar un generador, capítulo 14) y `asyncio.CancelledError` (desde la 3.8; la que cancela una tarea, capítulo 21) también heredan directamente de `BaseException`, por el mismo motivo: son señales de control, no errores.

Por eso **nunca escribas `except:` a secas** (captura hasta Ctrl+C) y evita `except Exception:` salvo en el nivel más alto (por ejemplo, para registrar el error y devolver un 500). Y si alguna vez capturas `BaseException` (para registrar y relanzar), relanza siempre: tragarte un `CancelledError` deja una tarea que no se puede cancelar y rompe los timeouts.

## `try`, `except`, `else`, `finally`

El bloque completo tiene cuatro partes, y cada una tiene su papel:

```python
def divide(a, b):
    pasos = []
    try:
        resultado = a / b
    except ZeroDivisionError:
        pasos.append("except")
        resultado = None
    else:
        pasos.append("else")  # solo si NO hubo excepción
    finally:
        pasos.append("finally")  # SIEMPRE
    return resultado, pasos

print(divide(10, 2))  # => (5.0, ['else', 'finally'])
print(divide(1, 0))  # => (None, ['except', 'finally'])
```

- `else` sirve para dejar en el `try` **solo** la línea que puede fallar con la excepción que esperas. Si metes más código en el `try`, puedes capturar por accidente un error de otra línea.
- `finally` se ejecuta pase lo que pase: aunque haya un `return` dentro del `try`, aunque se lance otra excepción. Es para limpiar.

Desde la 3.14 (PEP 758), si capturas varios tipos y **no** usas `as`, puedes omitir los paréntesis: `except KeyError, ValueError:`. Con `as` siguen siendo obligatorios (`except (KeyError, ValueError) as e:`). En código que tenga que funcionar en versiones anteriores, deja los paréntesis.

### El nombre de la excepción desaparece al salir

Un detalle que conecta con el capítulo 10: al terminar un bloque `except ... as e`, Python **borra** el nombre `e`, como si hiciera `del e`. Lo hace porque la excepción guarda el traceback, el traceback guarda los marcos, y los marcos guardan sus variables locales, entre ellas `e`: sin el borrado, se formaría un ciclo de referencias que mantendría vivo todo eso hasta que pasara el recolector de ciclos (capítulo 7).

```python
def ultimo_error():
    error = None
    try:
        1 / 0
    except ZeroDivisionError as error:
        pass
    return error  # error ya no existe, ni siquiera el None de antes

try:
    ultimo_error()
except UnboundLocalError:
    print("error fue borrado")  # => error fue borrado
```

Si necesitas la excepción después del bloque, guárdala en otro nombre dentro del `except`: `fallo = e`.

## Encadenamiento: `raise ... from`

Cuando capturas una excepción y lanzas otra, Python guarda la original. Hay dos formas:

```python
class ErrorDeServicio(Exception):
    pass

def obtener_usuario(uid):
    datos = {}
    try:
        return datos[uid]
    except KeyError as e:
        raise ErrorDeServicio(f"usuario {uid} no existe") from e

try:
    obtener_usuario(7)
except ErrorDeServicio as e:
    print(e)  # => usuario 7 no existe
    print(type(e.__cause__).__name__)  # => KeyError
```

Con `from e`, el traceback dice "*The above exception was the direct cause of the following exception*": la causa queda documentada. Sin `from`, Python también la guarda (en `__context__`), pero el mensaje es "*During handling of the above exception, another exception occurred*", que sugiere un fallo accidental dentro del `except`. Si quieres **ocultar** la original a propósito, usa `from None`.

Este patrón (traducir errores de bajo nivel a errores de tu dominio) es muy útil en capas de servicio: tu API no debería saber que por debajo hay un `KeyError` o un `psycopg.OperationalError`.

## Añadir contexto: `add_note`

A veces no quieres cambiar el tipo de la excepción, solo añadirle información que tienes tú y no tenía quien la lanzó: qué fila del CSV se estaba importando, qué usuario hizo la petición. Desde la 3.11, cualquier excepción tiene `add_note()`:

```python
def importa_fila(numero, fila):
    try:
        return int(fila["edad"])
    except ValueError as e:
        e.add_note(f"importando la fila {numero} de clientes.csv")
        raise  # misma excepción, mismo tipo, con una nota más

try:
    importa_fila(42, {"edad": "treinta"})
except ValueError as e:
    print(e.__notes__)  # => ['importando la fila 42 de clientes.csv']
```

Las notas se guardan en la lista `__notes__` y el traceback las imprime debajo del mensaje. Frente a `raise OtroError(...) from e`, tiene la ventaja de que quien captura `ValueError` más arriba lo sigue capturando: no cambias el contrato, solo añades contexto. Es ideal en bucles de importación y procesos por lotes, donde el mensaje original ("invalid literal for int()") no dice qué dato lo provocó.

## Tus propias excepciones

Crea una jerarquía pequeña para tu aplicación. Permite capturar "cualquier error de mi app" o uno concreto:

```python
class ErrorApp(Exception):
    """Base de los errores de la aplicación."""

class NoEncontrado(ErrorApp):
    codigo_http = 404

class SinPermiso(ErrorApp):
    codigo_http = 403

def respuesta_para(error):
    if isinstance(error, ErrorApp):
        return error.codigo_http, str(error)
    return 500, "error interno"

print(respuesta_para(NoEncontrado("pedido 5")))  # => (404, 'pedido 5')
print(respuesta_para(ValueError("x")))  # => (500, 'error interno')
```

Es exactamente lo que hacen los *exception handlers* de FastAPI: registras una función para `ErrorApp` y conviertes cualquier error de dominio en la respuesta HTTP correcta en un solo sitio.

## ¿Son caras las excepciones?

Desde Python 3.11, los bloques `try` son de **coste cero** cuando no se lanza ninguna excepción: el compilador genera una tabla aparte que solo se consulta si algo falla. Lanzar y capturar sí cuesta (hay que crear el objeto, construir el traceback, buscar el manejador), pero no tanto como para evitarlas.

En Python se prefiere el estilo **EAFP** (*Easier to Ask Forgiveness than Permission*: intenta y captura) frente a **LBYL** (*Look Before You Leap*: comprueba antes):

```python
config = {"puerto": "8080"}

# LBYL
if "puerto" in config and config["puerto"].isdigit():
    puerto = int(config["puerto"])

# EAFP
try:
    puerto = int(config["puerto"])
except (KeyError, ValueError):
    puerto = 8000

print(puerto)  # => 8080
```

EAFP evita condiciones de carrera (entre comprobar y usar, algo puede cambiar, como un fichero que alguien borra) y suele ser más claro. Pero si el caso "fallido" es el habitual, comprobar antes puede ser más rápido.

## Grupos de excepciones

Desde la 3.11, cuando varias tareas fallan a la vez (por ejemplo, en un `asyncio.TaskGroup`), Python puede lanzar un `ExceptionGroup` que contiene varias. Se capturan con `except*`, que extrae las del tipo indicado:

```python
try:
    raise ExceptionGroup("fallos", [ValueError("a"), TypeError("b"), ValueError("c")])
except* ValueError as grupo:
    print(len(grupo.exceptions))  # => 2
except* TypeError as grupo:
    print(len(grupo.exceptions))  # => 1
```

Cada bloque `except*` recibe un `ExceptionGroup` con **solo** las excepciones de su tipo, y se pueden ejecutar varios bloques para un mismo grupo (aquí, los dos). Si queda alguna sin capturar, se relanza en un grupo con las que sobran.

Por dentro, `except*` se apoya en dos métodos del grupo que también puedes usar tú, por ejemplo al registrar errores:

```python
grupo = ExceptionGroup("fallos", [ValueError("a"), TypeError("b"), ValueError("c")])
valores, resto = grupo.split(ValueError)
print(len(valores.exceptions), [type(e).__name__ for e in resto.exceptions])  # => 2 ['TypeError']
print(grupo.subgroup(KeyError))  # => None
```

`split(tipo)` parte el grupo en dos (lo que encaja y lo que no; cualquiera puede ser `None`), y `subgroup(tipo)` devuelve solo la parte que encaja. Ambos aceptan también una función que decide para cada excepción, y respetan los grupos anidados. Lo verás en el capítulo 21 con `asyncio.TaskGroup`.

## El problema de los recursos

Abrir un recurso y olvidarse de cerrarlo (o no cerrarlo porque una excepción interrumpió el código) es una fuente clásica de problemas: ficheros bloqueados, conexiones agotadas en el pool, transacciones abiertas. La forma "manual" correcta es `try/finally`:

```py
f = open("datos.txt")
try:
    procesar(f)
finally:
    f.close()
```

Funciona, pero es fácil olvidarlo. Para eso existe `with`.

## Cómo funciona `with`

`with` usa un **gestor de contexto**: cualquier objeto con dos métodos:

- `__enter__(self)`: se llama al entrar. Lo que devuelva se asigna a la variable de `as`.
- `__exit__(self, tipo, valor, traceback)`: se llama al salir, haya excepción o no, **siempre que `__enter__` haya terminado bien**. Si hubo una excepción, recibe sus datos; si no, recibe tres `None`. Si devuelve un valor verdadero, la excepción se **suprime**.

Lo de "siempre que `__enter__` haya terminado bien" importa: si `__enter__` lanza una excepción, `__exit__` no se ejecuta, porque el recurso no llegó a "abrirse". Por eso un `__enter__` que adquiere varias cosas tiene que limpiar él mismo lo que ya adquirió si falla a mitad (o usar `ExitStack`, más abajo).

```python
class Transaccion:
    def __init__(self):
        self.log = []
    def __enter__(self):
        self.log.append("BEGIN")
        return self
    def __exit__(self, tipo, valor, tb):
        if tipo is None:
            self.log.append("COMMIT")
        else:
            self.log.append("ROLLBACK")
        return False  # no suprime: la excepción sigue subiendo

t = Transaccion()
with t:
    pass
print(t.log)  # => ['BEGIN', 'COMMIT']

t = Transaccion()
try:
    with t:
        raise ValueError("fallo a mitad")
except ValueError:
    pass
print(t.log)  # => ['BEGIN', 'ROLLBACK']
```

Así funcionan `with open(...)`, `with conexion.transaction():`, `with lock:` y `with session:` en SQLAlchemy. Un `with` es, en esencia, un `try/finally` empaquetado y reutilizable.

## `contextlib.contextmanager`

Escribir una clase con `__enter__` y `__exit__` es verboso. Con `@contextmanager` lo haces con un generador: lo que va antes del `yield` es la entrada, lo que va después es la salida.

```python
from contextlib import contextmanager
import time

@contextmanager
def cronometro(resultados, nombre):
    inicio = time.perf_counter()
    try:
        yield
    finally:
        resultados[nombre] = time.perf_counter() - inicio

tiempos = {}
with cronometro(tiempos, "consulta"):
    sum(range(10_000))
print("consulta" in tiempos)  # => True
```

El `try/finally` alrededor del `yield` es importante: si el bloque `with` lanza una excepción, esta se relanza **dentro del generador**, en el punto del `yield`. Sin `finally`, el código de limpieza no se ejecutaría.

Por dentro, `@contextmanager` crea un objeto con `__enter__` y `__exit__` que maneja tu generador con el protocolo del capítulo 14: `__enter__` llama a `next()` y devuelve lo que entregue el `yield`; `__exit__`, si no hubo excepción, vuelve a llamar a `next()` (y espera que el generador termine); si la hubo, la lanza dentro con `gen.throw(excepcion)`. Si tu generador la captura y no la relanza, `__exit__` devuelve `True` y la excepción queda suprimida. Por eso puedes escribir una transacción así:

```python
from contextlib import contextmanager

@contextmanager
def transaccion(log):
    log.append("BEGIN")
    try:
        yield
    except Exception:
        log.append("ROLLBACK")
        raise  # sin este raise, la excepción desaparecería
    else:
        log.append("COMMIT")

log = []
try:
    with transaccion(log):
        raise ValueError("fallo")
except ValueError:
    pass
print(log)  # => ['BEGIN', 'ROLLBACK']
```

El `raise` del `except` es la diferencia entre un gestor correcto y uno que se traga los errores en silencio, un fallo que aparece a menudo en código generado.

**Las dependencias de FastAPI con `yield` funcionan igual**: lo de antes del `yield` se ejecuta antes del endpoint (abrir la sesión de base de datos) y lo de después, al terminar (cerrarla). Ahora sabes exactamente por qué.

`contextlib` tiene más utilidades. `suppress` ignora una excepción concreta:

```python
from contextlib import suppress

d = {}
with suppress(KeyError):
    del d["no_existe"]
print("sigue")  # => sigue
```

## `ExitStack`: un número variable de recursos

¿Y si tienes que abrir una lista de ficheros, o una conexión por cada base de datos configurada, y no sabes cuántas hasta ejecutar? No puedes escribir un número variable de `with` anidados. `ExitStack` es un gestor de contexto que **apila** otros: cada `enter_context(cm)` llama a `cm.__enter__()` y apunta su `__exit__`; al salir del `with`, los cierra todos en orden inverso, aunque alguno falle:

```python
from contextlib import ExitStack

class Recurso:
    def __init__(self, nombre, log):
        self.nombre, self.log = nombre, log
    def __enter__(self):
        self.log.append(f"abre {self.nombre}")
        return self
    def __exit__(self, tipo, valor, tb):
        self.log.append(f"cierra {self.nombre}")

log = []
with ExitStack() as pila:
    recursos = [pila.enter_context(Recurso(n, log)) for n in ("a", "b", "c")]
print(log)  # => ['abre a', 'abre b', 'abre c', 'cierra c', 'cierra b', 'cierra a']
```

Y resuelve el problema de antes: si abrir el tercer recurso falla, los dos primeros, que ya están en la pila, se cierran igualmente. Además, `pila.callback(func, *args)` apunta cualquier función de limpieza, y `pila.pop_all()` traspasa los recursos a otra pila (útil para abrir varias cosas en un constructor y solo "quedártelas" si todas se abrieron bien).

## `async with`

Hay recursos cuya apertura o cierre necesitan esperar a la red: una conexión a la base de datos, un cliente HTTP, una sesión asíncrona de SQLAlchemy. `__enter__` y `__exit__` son síncronos y no pueden hacer `await`, así que existe la versión asíncrona del protocolo: `__aenter__` y `__aexit__`, que son corrutinas, y se usan con `async with` dentro de una función `async def`:

```python
import asyncio

class Conexion:
    async def __aenter__(self):
        await asyncio.sleep(0)  # aquí iría el handshake con la base de datos
        print("conectada")
        return self

    async def __aexit__(self, tipo, valor, tb):
        await asyncio.sleep(0)  # y aquí, devolver la conexión al pool
        print("cerrada")

async def main():
    async with Conexion():
        print("consulta")

asyncio.run(main())
```

Imprime `conectada`, `consulta` y `cerrada`. Las reglas son las mismas que con `with`, y `contextlib` tiene la pareja asíncrona de cada herramienta: `@asynccontextmanager` (con un generador asíncrono, capítulo 14; es lo que usas para el `lifespan` de FastAPI) y `AsyncExitStack`.

## Resumen

- Una excepción es un objeto que deshace la pila de llamadas hasta encontrar un `except` que encaje.
- Captura excepciones concretas; nunca `except:` a secas.
- `else` para el código que va si no hubo error; `finally` para limpiar siempre.
- `raise NuevoError(...) from e` traduce errores conservando la causa; `e.add_note(...)` añade contexto sin cambiar el tipo.
- El nombre de `except ... as e` se borra al salir del bloque.
- `GeneratorExit` y `CancelledError` heredan de `BaseException`: no te las tragues.
- `except*` reparte un `ExceptionGroup` con `split`/`subgroup`; desde la 3.14 puedes escribir `except A, B:` sin paréntesis si no usas `as`.
- `with` llama a `__enter__` y garantiza `__exit__` si `__enter__` terminó bien; `@contextmanager` lo crea a partir de un generador usando `next` y `throw`.
- `ExitStack` gestiona un número variable de recursos; `async with` usa `__aenter__` y `__aexit__`.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Qué problema tiene este código?</summary>

```py
try:
    usuario = repo.obtener(uid)
    enviar_email(usuario.email)
    registrar_evento(usuario)
except Exception:
    return {"error": "usuario no encontrado"}
```

Captura cualquier error de cualquiera de las tres líneas y lo presenta como "no encontrado". Si falla el servidor de correo, o hay un bug en `registrar_evento`, el mensaje miente y el error real desaparece. Lo correcto es dejar en el `try` solo `repo.obtener(uid)`, capturar la excepción concreta (`NoEncontrado`) y poner el resto en el `else` o después.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe con <code>@contextmanager</code> un gestor que cambie temporalmente una variable de entorno y la restaure al salir.</summary>

```python
import os
from contextlib import contextmanager

@contextmanager
def entorno(nombre, valor):
    anterior = os.environ.get(nombre)
    os.environ[nombre] = valor
    try:
        yield
    finally:
        if anterior is None:
            del os.environ[nombre]
        else:
            os.environ[nombre] = anterior

with entorno("MODO", "test"):
    print(os.environ["MODO"])  # => test
print("MODO" in os.environ)  # => False
```

Es muy útil en tests.
</details>

<details class="ej" markdown="1">
<summary>3. ¿Qué devuelve esta función?</summary>

```python
def f():
    try:
        return "try"
    finally:
        print("limpiando")

print(f())
```

Imprime `limpiando` y después `try`. El `finally` se ejecuta antes de que la función devuelva el valor. (Si el `finally` tuviera su propio `return`, ganaría ese y taparía al del `try`; Python avisa de ello con un `SyntaxWarning` desde la 3.14, porque casi siempre es un error.)
</details>
