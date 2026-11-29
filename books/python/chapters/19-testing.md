# Testing por dentro

pytest parece magia: escribes una función que empieza por `test_`, pides `db` como parámetro y aparece una base de datos; escribes un `assert` simple y, cuando falla, te enseña los valores de cada lado. En este capítulo vas a ver que no hay magia, sino piezas que ya conoces (imports, `inspect.signature`, generadores, `setattr`), y vas a ver qué merece la pena probar.

## `assert` y por qué no vale para validar

`assert condicion, "mensaje"` lanza `AssertionError` si la condición es falsa. Es la base de los tests con pytest. Pero tiene una particularidad que conviene conocer: **si ejecutas Python con la opción `-O` (optimizar), todos los `assert` desaparecen.** El compilador ni siquiera los genera.

```python
import subprocess
import sys

codigo = "assert 1 == 2, 'esto falla'\nprint('ejecutado sin errores')"
normal = subprocess.run([sys.executable, "-c", codigo], capture_output=True, text=True)
optimizado = subprocess.run([sys.executable, "-O", "-c", codigo], capture_output=True, text=True)

print("AssertionError" in normal.stderr)  # => True
print(optimizado.stdout.strip())  # => ejecutado sin errores
```

Por eso **nunca uses `assert` para validar datos o permisos en el código de tu aplicación**: `assert usuario.es_admin` desaparecería en producción si alguien ejecuta con `-O`. Para eso, `if` y `raise`. Los `assert` son para tests y para comprobaciones internas que "no deberían fallar nunca".

## Cómo descubre pytest tus tests

Cuando ejecutas `pytest`, hace algo parecido a esto:

1. **Busca archivos** `test_*.py` o `*_test.py` a partir de la carpeta actual (o de las rutas configuradas en `pyproject.toml`).
2. **Los importa** como módulos. Ojo: importar ejecuta el código de nivel superior (capítulo 17). Si un archivo de test se conecta a una base de datos al importarse, lo hará aunque no ejecutes ese test.
3. Dentro de cada módulo, **recoge** las funciones que empiezan por `test` y los métodos `test*` de las clases que empiezan por `Test`.
4. **Ejecuta** cada test, resolviendo antes sus fixtures, y anota el resultado.

### `rootdir` y el modo de importación

Antes de nada, pytest decide el **`rootdir`**: normalmente, la carpeta del archivo de configuración (`pyproject.toml` con `[tool.pytest]`, `pytest.ini`…). Los identificadores de los tests (`tests/test_api.py::test_alta`) y la caché `.pytest_cache` se calculan desde ahí.

El paso 2 tiene miga, porque un archivo de test no pertenece a ningún paquete instalado. Con el modo por defecto, `--import-mode=prepend`, pytest busca la primera carpeta hacia arriba que no tenga `__init__.py` y la **mete al principio de `sys.path`** (capítulo 17) antes de importar el test. Dos consecuencias que verás en proyectos reales:

- Tus tests pueden importar tu código **aunque no esté instalado**, solo porque está junto a ellos. Todo pasa en local y en producción falla un import. Es el clásico "en los tests funciona".
- Dos archivos `tests/usuarios/test_api.py` y `tests/pedidos/test_api.py` sin `__init__.py` chocan: los dos se llamarían `test_api` en `sys.modules`.

La documentación de pytest recomienda para proyectos nuevos `--import-mode=importlib`, que importa cada test sin tocar `sys.path`, junto con instalar tu proyecto en el entorno (uv lo hace solo, capítulo 18) o declarar dónde está el código con `pythonpath = ["src"]` en la configuración.

### `conftest.py` y los hooks

Cada carpeta puede tener un `conftest.py`. pytest lo importa antes que los tests de esa carpeta, y lo que define (fixtures y *hooks*) vale para esa carpeta y todas las de debajo. Así, la fixture `db` de `tests/conftest.py` está disponible en todo `tests/`, y una de `tests/api/conftest.py` puede sobrescribirla solo para la API.

Los **hooks** son la otra mitad. pytest es un conjunto de plugins (la recolección, la captura de salida y la reescritura de `assert` son plugins internos) unidos con **pluggy**: cada fase llama a un hook con nombre fijo (`pytest_collection_modifyitems`, `pytest_runtest_setup`…) y pluggy ejecuta todas sus implementaciones. Tu `conftest.py` es un plugin más:

```py
# tests/conftest.py
def pytest_collection_modifyitems(config, items):
    # los tests marcados como "lento" se ejecutan al final
    items.sort(key=lambda item: item.get_closest_marker("lento") is not None)
```

Los plugins instalados (`pytest-asyncio`, `pytest-cov`…) se registran igual, a través del grupo de puntos de entrada `pytest11` que viste en el capítulo 18.

## La reescritura de `assert`

Con un `assert` normal, si `assert total == 30` falla, solo sabes que falló. pytest, en cambio, te dice `assert 25 == 30` y te enseña de dónde salió cada valor. ¿Cómo, si Python no guarda esa información?

pytest instala un **gancho de importación** (un *import hook*, una pieza del sistema de imports del capítulo 17) que intercepta la carga de tus archivos de test. Antes de compilarlos, **reescribe el AST** (capítulo 1): cada `assert` se transforma en código que guarda los valores intermedios en variables y, si la condición falla, construye un mensaje detallado con ellas. Por eso esa magia solo funciona en los archivos de test, en los `conftest.py` y en los plugins, y no en el resto de tu código. Si tienes un módulo de ayudantes con `assert` (por ejemplo, `tests/ayudantes.py` con `def comprueba_respuesta(r): assert r.status_code == 200`), sus fallos saldrán sin detalles hasta que lo registres con `pytest.register_assert_rewrite("tests.ayudantes")` en el `conftest.py`, antes de importarlo. El código reescrito se guarda en `__pycache__` con un nombre propio de pytest, para no tener que reescribirlo en cada ejecución.

## `pytest.raises`: comprobar que algo falla

Que una función lance la excepción correcta es comportamiento, y también se prueba:

```python
import pytest

def retirar(saldo, importe):
    if importe > saldo:
        raise ValueError(f"saldo insuficiente: {saldo} < {importe}")
    return saldo - importe

with pytest.raises(ValueError, match="insuficiente") as info:
    retirar(10, 50)
print(info.type.__name__)  # => ValueError
print(info.value.args[0])  # => saldo insuficiente: 10 < 50
```

`match` es una expresión regular que se busca en `str(excepcion)`. Por dentro, `pytest.raises` es un gestor de contexto (capítulo 15) cuyo `__exit__` decide qué hacer. En miniatura:

```python
class Espera:
    def __init__(self, tipo):
        self.tipo, self.valor = tipo, None

    def __enter__(self):
        return self

    def __exit__(self, tipo, valor, traza):
        if tipo is None:
            raise AssertionError(f"no se lanzó {self.tipo.__name__}")
        if not issubclass(tipo, self.tipo):
            return False  # otra excepción: que siga su camino
        self.valor = valor
        return True  # la esperada: se suprime

with Espera(ZeroDivisionError) as e:
    1 / 0
print(type(e.valor).__name__)  # => ZeroDivisionError
```

De ahí sale una trampa: las líneas que van **después** de la que lanza, dentro del `with`, no se ejecutan nunca. Pon en el bloque solo la llamada que debe fallar y las comprobaciones, fuera.

## Fixtures: inyección de dependencias por nombre

Una **fixture** es una función que prepara algo que un test necesita (datos, un cliente HTTP, una base de datos de prueba) y, si hace falta, lo limpia después.

```py
import pytest

@pytest.fixture
def carrito():
    return {"productos": [], "total": 0}

def test_carrito_vacio(carrito):  # pytest ve el parámetro "carrito"
    assert carrito["total"] == 0
```

El mecanismo es sencillo y ya lo conoces del capítulo 13: pytest lee la firma del test con `inspect.signature`, ve un parámetro llamado `carrito`, busca una fixture registrada con ese nombre (en el mismo archivo, en los `conftest.py` de la carpeta y las superiores, o en plugins), la ejecuta y le pasa el resultado. Si esa fixture a su vez tiene parámetros, resuelve también esos, recursivamente.

Las fixtures con `yield` funcionan igual que `@contextmanager` (capítulo 15): lo que va antes del `yield` es la preparación; lo que va después, la limpieza, que se ejecuta aunque el test falle.

```py
@pytest.fixture
def db():
    conexion = crear_bd_de_prueba()
    yield conexion          # el test se ejecuta aquí
    conexion.borrar_todo()  # limpieza, pase lo que pase
```

Y el parámetro `scope` decide cuánto vive el resultado: `"function"` (por defecto, una vez por test), `"class"`, `"module"`, `"package"` y `"session"` (una sola vez para toda la ejecución, útil para cosas caras como arrancar una base de datos en Docker).

### Las fixtures que trae pytest

Antes de escribir una fixture, mira si ya existe (`pytest --fixtures` las lista todas). Las que más usarás:

```py
def test_exporta_csv(tmp_path, monkeypatch, capsys, caplog):
    monkeypatch.setenv("APP_ENTORNO", "test")      # se deshace al terminar el test
    ruta = tmp_path / "pedidos.csv"                  # carpeta nueva y vacía para este test
    exportar(ruta)
    assert ruta.read_text().startswith("id,")
    assert "exportados" in capsys.readouterr().out   # lo que imprimió por pantalla
    assert "pedido sin cliente" in caplog.text       # lo que registró con logging
```

Son fixtures normales con limpieza: `monkeypatch` restaura los valores originales al terminar y `capsys` cambia `sys.stdout` por un búfer durante el test.

## Un sistema de fixtures en 30 líneas

Para que veas que no hay magia, aquí tienes un sistema de fixtures funcional, con dependencias entre fixtures, fixtures con `yield` y limpieza en orden inverso:

```python
import inspect

_fixtures = {}

def fixture(func):
    _fixtures[func.__name__] = func
    return func

def ejecutar_test(test):
    cache, limpiezas = {}, []

    def resolver(nombre):
        if nombre in cache:
            return cache[nombre]
        func = _fixtures[nombre]
        args = {p: resolver(p) for p in inspect.signature(func).parameters}
        resultado = func(**args)
        if inspect.isgenerator(resultado):  # fixture con yield
            gen = resultado
            resultado = next(gen)          # ejecuta hasta el yield
            limpiezas.append(gen)
        cache[nombre] = resultado
        return resultado

    try:
        args = {p: resolver(p) for p in inspect.signature(test).parameters}
        test(**args)
        return "OK"
    except AssertionError:
        return "FALLO"
    finally:
        for gen in reversed(limpiezas):  # limpia en orden inverso
            next(gen, None)

registro = []

@fixture
def bd():
    registro.append("abrir bd")
    yield {"usuarios": []}
    registro.append("cerrar bd")

@fixture
def usuario(bd):
    bd["usuarios"].append("ana")
    return "ana"

def test_usuario_guardado(usuario, bd):
    assert usuario in bd["usuarios"]

print(ejecutar_test(test_usuario_guardado))  # => OK
print(registro)  # => ['abrir bd', 'cerrar bd']
```

`usuario` depende de `bd`, y el test pide los dos: gracias a la caché, `bd` se crea una sola vez y ambos reciben el mismo objeto. pytest es mucho más completo (scopes, parametrización, informes, plugins), pero el corazón es este.

## Parametrizar

Para probar la misma lógica con muchos datos, no copies el test: parametrízalo.

```py
import pytest

@pytest.mark.parametrize("precio, esperado", [
    (100, 121.0),
    (0, 0.0),
    (19.99, 24.19),
])
def test_precio_con_iva(precio, esperado):
    assert precio_con_iva(precio) == esperado
```

pytest genera un test independiente por cada tupla, con su propio resultado. Si falla el tercero, sabes exactamente con qué datos. Por dentro, `parametrize` es solo una marca que guarda los datos en la función; en la recolección, pytest la lee y crea un elemento por combinación (`test_precio_con_iva[100-121.0]`…).

`parametrize` necesita los datos **antes** de ejecutar nada. Cuando salen del propio test (las filas de una respuesta, por ejemplo), pytest 9 trae integrados los **subtests**: pides la fixture `subtests` y, en el bucle, cada bloque `with subtests.test(id=p["id"]):` informa de su resultado por separado, sin que un fallo detenga los demás.

Y si activas `strict = true` en la configuración (pytest 9), un marcador mal escrito (`@pytest.mark.lentto`) o una opción desconocida en `[tool.pytest]` dejan de ser un aviso y pasan a ser un error: lo que quieres en un proyecto con CI.

## Mocks: objetos que lo aceptan todo

Un **mock** es un objeto falso que sustituye a una dependencia real (un cliente de una API de pagos, un servicio de email) y **registra cómo lo usaste**. El de la biblioteca estándar es `unittest.mock.Mock`:

```python
from unittest.mock import Mock

pasarela = Mock()
pasarela.cobrar.return_value = {"estado": "ok", "id": "pago_1"}

resultado = pasarela.cobrar(importe=1999, moneda="EUR")
print(resultado["estado"])  # => ok
pasarela.cobrar.assert_called_once_with(importe=1999, moneda="EUR")
print(pasarela.cobrar.call_count)  # => 1
```

¿Cómo funciona `pasarela.cobrar` si nunca lo definiste? `Mock` implementa `__getattr__` (capítulo 12): cualquier atributo que pidas que no exista se crea al vuelo como otro `Mock`, y cada llamada queda apuntada en `call_args_list`. Con `side_effect` puedes hacer que lance una excepción o que devuelva valores distintos en cada llamada:

```python
from unittest.mock import Mock

api = Mock()
api.consultar.side_effect = [TimeoutError("lento"), {"stock": 5}]

try:
    api.consultar("A1")
except TimeoutError:
    print("primer intento: timeout")  # => primer intento: timeout
print(api.consultar("A1"))  # => {'stock': 5}
```

Es perfecto para probar tu lógica de reintentos sin una API real lenta o caída.

## El peligro de los mocks: `spec`

Que un `Mock` acepte cualquier atributo es cómodo y peligroso a la vez. Si en tu código escribes mal un método, el mock lo acepta igual, y el test pasa mientras el código real fallaría:

```python
from unittest.mock import Mock, create_autospec

class Pasarela:
    def cobrar(self, importe: int, moneda: str) -> dict:
        ...

suelto = Mock()
suelto.cobar(100, "EUR")  # errata: el test no se entera
print("pasa sin error")  # => pasa sin error

estricto = create_autospec(Pasarela, instance=True)
try:
    estricto.cobar(100, "EUR")
except AttributeError:
    print("errata detectada")  # => errata detectada
try:
    estricto.cobrar(100)  # falta un argumento
except TypeError:
    print("firma incorrecta detectada")  # => firma incorrecta detectada
```

`create_autospec` (o `Mock(spec=Pasarela)`, o `patch(..., autospec=True)`) crea un mock que solo acepta los atributos que existen en la clase real y, en el caso de `autospec`, comprueba también la firma de cada llamada. **Usa siempre mocks con especificación.**

## Mocks de código asíncrono: `AsyncMock`

En una API con FastAPI, lo que sustituyes suele ser asíncrono: un `httpx.AsyncClient`, una sesión asíncrona de base de datos. Un `Mock` normal no sirve: llamarlo devuelve otro `Mock`, que no se puede esperar con `await`. `AsyncMock` devuelve una corrutina que, al esperarla, da su `return_value`, y con especificación se elige solo:

```python
import asyncio
from unittest.mock import Mock, create_autospec

class ClienteClima:
    async def temperatura(self, ciudad: str) -> float: ...

async def aviso_calor(cliente, ciudad):
    grados = await cliente.temperatura(ciudad)
    return "calor" if grados >= 35 else "normal"

cliente = create_autospec(ClienteClima, instance=True)
cliente.temperatura.return_value = 38.0
print(type(cliente.temperatura).__name__)  # => AsyncMock
print(asyncio.run(aviso_calor(cliente, "Sevilla")))  # => calor
cliente.temperatura.assert_awaited_once_with("Sevilla")

try:
    asyncio.run(aviso_calor(Mock(), "Sevilla"))
except TypeError:
    print("un Mock normal no se puede esperar")  # => un Mock normal no se puede esperar
```

`autospec` ve que `temperatura` es una función `async def` y crea un `AsyncMock`; `patch` hace lo mismo cuando el objetivo es asíncrono. Fíjate en `assert_awaited_once_with`: comprueba que se **esperó**, no solo que se llamó. Un `cliente.temperatura(ciudad)` sin `await` crea la corrutina y no la ejecuta nunca (capítulo 21); `assert_called_once_with` pasaría igual, y `assert_awaited_once_with`, no.

## `patch`: sustituir y restaurar

`unittest.mock.patch` reemplaza un atributo de un módulo u objeto **durante un bloque** y lo restaura al salir. Por dentro es un gestor de contexto (capítulo 15) que hace `getattr` para guardar el valor original, `setattr` para poner el mock, y vuelve a hacer `setattr` con el original en `__exit__`. (Con un matiz: si el atributo no estaba en el propio objeto, sino que lo heredaba de su clase, al salir hace `delattr` para que vuelva a verse el heredado.)

Recuerda la regla del capítulo 17: **se parchea donde se usa, no donde se define.** Aquí lo vemos con dos módulos creados a mano:

```python
import sys
import types
from unittest.mock import patch

# módulo "emails" con la función real
emails = types.ModuleType("emails")
def enviar(destino, texto):
    raise RuntimeError("¡enviando un email de verdad!")
emails.enviar = enviar
sys.modules["emails"] = emails

# módulo "registro" que hace: from emails import enviar
registro = types.ModuleType("registro")
exec(
    "from emails import enviar\n"
    "def alta(email):\n"
    "    enviar(email, 'Bienvenido')\n"
    "    return 'ok'\n",
    registro.__dict__,
)
sys.modules["registro"] = registro

with patch("emails.enviar"):  # parchea el sitio equivocado
    try:
        registro.alta("ana@mail.com")
    except RuntimeError:
        print("se envió de verdad")  # => se envió de verdad

with patch("registro.enviar") as falso:  # donde se usa
    print(registro.alta("ana@mail.com"))  # => ok
    falso.assert_called_once_with("ana@mail.com", "Bienvenido")

print(registro.enviar is enviar)  # => True
```

El último `print` muestra que, al salir del `with`, `patch` dejó todo como estaba. pytest ofrece algo equivalente con la fixture `monkeypatch` (`monkeypatch.setattr(...)`), que deshace los cambios al terminar cada test.

En FastAPI, en lugar de parchear, se suele usar `app.dependency_overrides[obtener_bd] = obtener_bd_falsa`: un diccionario que FastAPI consulta antes de llamar a cada dependencia de `Depends()`. Es inyección de dependencias en lugar de parcheo, y es más limpio.

## Qué merece la pena probar

Un test cuesta escribirlo y mantenerlo. Algunas reglas para que compense:

- **Prueba comportamiento, no implementación.** "Si el carrito supera 50 €, el envío es gratis" es un buen test. "La función llama a `_calcular_envio` con estos argumentos" es un test frágil: se rompe al refactorizar aunque todo siga funcionando.
- **Prioriza la lógica de negocio y los casos límite**: importes cero, listas vacías, fechas en cambio de año, el usuario sin permisos, el texto con tildes (capítulo 5).
- **Mockea solo las fronteras**: red, email, pagos, reloj (`datetime.now()`), aleatoriedad. No mockees tu propio código: si necesitas muchos mocks para probar una función, suele ser señal de que esa función hace demasiadas cosas.
- **Prueba la API de punta a punta** con el `TestClient` de FastAPI y una base de datos de prueba real (SQLite en memoria o PostgreSQL en Docker). Detecta errores que los tests unitarios con mocks no ven: una consulta SQL mal escrita, un modelo de respuesta que filtra un campo.
- **Cada bug, un test.** Cuando arregles un bug, escribe primero el test que lo reproduce. Así no vuelve.
- **No pruebes las bibliotecas**: no hace falta comprobar que Pydantic valida un `int`; sí que tu modelo tiene las restricciones que tu negocio exige.

Y una advertencia muy relevante si trabajas con código generado por IA: **un test que pasa no demuestra nada si no lo has visto fallar.** Los tests generados a veces comprueban lo que el código hace, no lo que debería hacer. Rompe a propósito el código (cambia un `>` por un `>=`) y comprueba que algún test se pone en rojo.

## Ejecutar pytest desde Python

Por último, para cerrar el círculo: pytest es una biblioteca más, y se puede lanzar desde código. Así comprobamos que todo lo anterior encaja con el pytest real (necesitas tenerlo instalado):

```python
import tempfile
from pathlib import Path
import pytest

test = '''
import pytest

@pytest.fixture
def carrito():
    yield {"total": 0}

@pytest.mark.parametrize("importe", [10, 20])
def test_suma(carrito, importe):
    carrito["total"] += importe
    assert carrito["total"] == importe  # cada test recibe un carrito nuevo

def test_integradas(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("APP_ENTORNO", "test")
    (tmp_path / "datos.txt").write_text("hola")
    print("leído:", (tmp_path / "datos.txt").read_text())
    assert capsys.readouterr().out == "leído: hola\\n"
    with pytest.raises(KeyError):
        {}["falta"]
'''

with tempfile.TemporaryDirectory() as carpeta:
    ruta = Path(carpeta) / "test_carrito.py"
    ruta.write_text(test)
    codigo = pytest.main(["-q", "-p", "no:cacheprovider", str(ruta)])
print(codigo == pytest.ExitCode.OK)  # => True
```

Fíjate en el comentario del `assert`: como la fixture tiene `scope="function"` (el valor por defecto), cada uno de los dos tests parametrizados recibe un carrito nuevo. Si la fixture fuera de `scope="module"`, el segundo test vería el total del primero y fallaría. Estado compartido entre tests: otra fuente clásica de tests que pasan o fallan según el orden. El segundo test usa tres fixtures integradas y `pytest.raises`; ninguna necesita importarse, porque las registra el propio pytest como plugins.

## Resumen

- `assert` desaparece con `python -O`: úsalo en tests, nunca para validar en producción.
- pytest descubre los tests importando los archivos `test_*.py` y reescribe sus `assert` con un gancho de importación para dar mensajes detallados.
- El modo de importación por defecto (`prepend`) toca `sys.path` y puede ocultar errores de import; `importlib` es lo recomendado para proyectos nuevos.
- pytest es un conjunto de plugins unidos por hooks de pluggy; `conftest.py` es un plugin local cuyas fixtures valen para su carpeta y las de debajo.
- `pytest.raises` es un gestor de contexto que suprime la excepción esperada; `match` comprueba el mensaje.
- Las fixtures se inyectan por nombre leyendo la firma del test; las de `yield` funcionan como gestores de contexto. `tmp_path`, `monkeypatch`, `capsys` y `caplog` vienen de serie.
- `Mock` crea atributos al vuelo y registra las llamadas; usa siempre `spec` o `autospec`, que además elige `AsyncMock` para lo asíncrono.
- pytest 9 integra los subtests y la opción `strict`.
- `patch` sustituye un atributo y lo restaura al salir; se parchea donde se usa el nombre.
- Prueba comportamiento y casos límite, mockea solo las fronteras y comprueba que tus tests pueden fallar.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Este endpoint comprueba permisos con <code>assert usuario.rol == "admin"</code>. ¿Qué problema tiene?</summary>

Si la aplicación se ejecuta con `python -O` (o con la variable de entorno `PYTHONOPTIMIZE`), el `assert` desaparece y cualquier usuario pasa la comprobación. Además, aunque no desaparezca, lanza `AssertionError`, que FastAPI convertiría en un error 500 en lugar de un 403. Lo correcto es `if usuario.rol != "admin": raise HTTPException(status_code=403)`.
</details>

<details class="ej" markdown="1">
<summary>2. Amplía el mini sistema de fixtures para que admita fixtures de "sesión": que se creen una sola vez aunque se ejecuten varios tests.</summary>

Una forma sencilla es que el decorador acepte un `scope` y que las fixtures de sesión guarden su resultado en una caché global, fuera de `ejecutar_test`:

```python
import inspect

_fixtures, _sesion = {}, {}

def fixture(scope="function"):
    def decorador(func):
        func.scope = scope
        _fixtures[func.__name__] = func
        return func
    return decorador

def ejecutar_test(test):
    cache = {}
    def resolver(nombre):
        func = _fixtures[nombre]
        almacen = _sesion if func.scope == "session" else cache
        if nombre not in almacen:
            args = {p: resolver(p) for p in inspect.signature(func).parameters}
            almacen[nombre] = func(**args)
        return almacen[nombre]
    args = {p: resolver(p) for p in inspect.signature(test).parameters}
    test(**args)

creaciones = []

@fixture(scope="session")
def servidor():
    creaciones.append("arranco servidor")
    return "servidor"

def test_a(servidor): pass
def test_b(servidor): pass

ejecutar_test(test_a)
ejecutar_test(test_b)
print(creaciones)  # => ['arranco servidor']
```

(Para simplificar, esta versión no gestiona fixtures con `yield`; en pytest, la limpieza de las de sesión se hace al terminar todos los tests.)
</details>

<details class="ej" markdown="1">
<summary>3. Tienes <code>def caducado(token)</code> que compara <code>token.expira</code> con <code>datetime.now()</code>. ¿Cómo lo pruebas sin depender de la hora real?</summary>

La opción más limpia es no llamar a `datetime.now()` dentro de la función, sino recibir el "ahora" como parámetro (con valor por defecto). Así el test controla el tiempo sin mocks:

```python
from datetime import datetime, timedelta

def caducado(expira, ahora=None):
    ahora = ahora or datetime.now()
    return ahora >= expira

limite = datetime(2026, 1, 1, 12, 0)
print(caducado(limite, ahora=limite - timedelta(seconds=1)))  # => False
print(caducado(limite, ahora=limite))  # => True
```

Si no puedes cambiar la firma, parchea el `datetime` **del módulo donde se usa** (`patch("tokens.datetime")`), o usa una biblioteca como `time-machine` o `freezegun`. Fíjate en el segundo caso: probar justo el límite (`>=` frente a `>`) es exactamente el tipo de caso límite que más bugs encuentra.
</details>
