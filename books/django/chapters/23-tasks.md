# Tareas en segundo plano

Un usuario se registra y tu aplicación tiene que enviarle un correo, generar una miniatura de su foto y avisar a un CRM. Nada de eso cambia la respuesta, y cualquiera de las tres cosas puede tardar segundos o fallar. Lo sensato es responder ya y hacer el trabajo **fuera** de la petición. En FastAPI conociste `BackgroundTasks`, que ejecuta la función en el mismo proceso justo después de enviar la respuesta (capítulo 22 de *FastAPI por dentro*), y viste sus límites: si el proceso muere, la tarea se pierde. Durante veinte años, la respuesta de Django a este problema fue "instala Celery". Desde la 6.0 hay algo en el propio framework: `django.tasks`.

Pero **Django no ejecuta tus tareas en segundo plano**: define cómo se declara, se encola y se consulta una tarea, y deja la ejecución a un *backend*. Los dos que trae son para desarrollo y tests. Vas a leer su código (menos de 700 líneas), ver por qué encolar dentro de una transacción es un bug esperando a ocurrir, escribir un *backend* con su *worker* para ver qué falta y saber qué usar en producción.

## El arranque del capítulo

Los ejemplos van en un solo script. Además de la base de datos, configuramos `TASKS`, que elige los *backends* de tareas con la misma forma que `DATABASES`: un alias por *backend*.

```python
import sys, types
import django
from django.apps import AppConfig
from django.conf import settings

class TiendaConfig(AppConfig):
    name = "tienda"
    label = "tienda"
    path = "."  # la app no tiene paquete en disco

modulo = types.ModuleType("tienda"); modulo.__path__ = []
apps_mod = types.ModuleType("tienda.apps"); apps_mod.TiendaConfig = TiendaConfig
sys.modules["tienda"] = modulo; sys.modules["tienda.apps"] = apps_mod

settings.configure(
    DEBUG=True,
    SECRET_KEY="solo-para-ejemplos",
    ALLOWED_HOSTS=["testserver"],
    INSTALLED_APPS=["django.contrib.contenttypes", "django.contrib.auth", "tienda.apps.TiendaConfig"],
    DATABASES={"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}},
    ROOT_URLCONF=__name__,
    MIDDLEWARE=[],
    TASKS={
        "default": {"BACKEND": "django.tasks.backends.immediate.ImmediateBackend"},
        "pruebas": {
            "BACKEND": "django.tasks.backends.dummy.DummyBackend",
            "QUEUES": ["default", "correo"],
        },
    },
)
django.setup()
```

Si no defines `TASKS`, el valor por defecto (`django/conf/global_settings.py`) es el alias `default` con `ImmediateBackend`.

## Una tarea es un objeto, no una función

Se declara con el decorador `@task`:

```python
from django.tasks import task, Task

@task
def calcular_total(precios, iva=21):
    return round(sum(precios) * (1 + iva / 100), 2)

print(type(calcular_total).__name__)  # => Task
print(calcular_total.name, calcular_total.queue_name, calcular_total.priority)  # => calcular_total default 0
print(calcular_total.module_path)  # => __main__.calcular_total
```

El decorador devuelve una instancia de `Task` (`django/tasks/base.py`), una *dataclass* congelada con `func`, `priority`, `backend`, `queue_name`, `run_after` y `takes_context`. Y lo que más sorprende: ya no puedes llamarla.

```python
try:
    calcular_total([10, 20])
except TypeError as e:
    print(e)  # => 'Task' object is not callable

print(calcular_total.call([10, 20]))  # => 36.3
```

Es deliberado: obliga a elegir entre ejecutar ahora (`call()`, o `acall()`) y encolar (`enqueue()`). Una llamada directa por costumbre, típica del código generado por IA, falla en vez de ejecutarse en silencio dentro de la petición.

El decorador hace una cosa más que conviene conocer. Mira el final de `Task`:

```py
# django/tasks/base.py (simplificado)
@dataclass(frozen=True, slots=True, kw_only=True)
class Task:
    ...
    def __post_init__(self):
        self.get_backend().validate_task(self)

    def get_backend(self):
        from . import task_backends
        return task_backends[self.backend]
```

**La tarea se valida contra su *backend* al definirse**, es decir, al importar el módulo de tareas. Si pides algo que el *backend* no admite, el error salta en el arranque y no la primera vez que alguien se registra en producción:

```python
from django.tasks.exceptions import InvalidTask

def fabrica():
    @task
    def interna():
        pass

for intento in (fabrica, lambda: task(priority=500)(calcular_total.func),
                lambda: task(queue_name="informes", backend="pruebas")(calcular_total.func)):
    try:
        intento()
    except InvalidTask as e:
        print(e)
```

```text
Task function must be defined at a module level.
priority must be a whole number between -100 and 100.
Queue 'informes' is not valid for backend.
```

Las reglas salen de `BaseTaskBackend.validate_task` (`django/tasks/backends/base.py`): función de nivel de módulo (un *worker* en otro proceso tiene que importarla por su `module_path`), prioridad de −100 a 100 y cola incluida en `QUEUES` (sin `QUEUES`, solo existe `"default"`).

## Encolar y el `TaskResult`

`enqueue()` recibe los argumentos de la función y devuelve un `TaskResult`, otra *dataclass* congelada con el estado de esa ejecución concreta:

```python
resultado = calcular_total.enqueue([10, 20], iva=10)

print(resultado.status)  # => SUCCESSFUL
print(resultado.return_value)  # => 33.0
print(resultado.args, resultado.kwargs)  # => [[10, 20]] {'iva': 10}
print(resultado.backend, resultado.attempts, len(resultado.id))  # => default 1 32
print(resultado.finished_at >= resultado.started_at >= resultado.enqueued_at)  # => True
```

`status` es un `TaskResultStatus`, unos `TextChoices` con cuatro valores: `READY` (encolada o lista para reintentarse), `RUNNING`, `FAILED` y `SUCCESSFUL`. `id` es una cadena aleatoria de 32 caracteres (`get_random_string(32)`) y `attempts` es el número de *workers* que la han tocado (`len(worker_ids)`).

Fíjate en `args`: le pasaste una tupla de argumentos con una lista dentro y guarda una lista de listas. En `TaskResult.__post_init__` los argumentos pasan por `django.utils.json.normalize_json`, que convierte tuplas en listas, `bytes` en `str` y **rechaza todo lo que no sea JSON**:

```python
from datetime import date

@task
def informe(desde):
    return f"informe desde {desde}"

try:
    informe.enqueue(date(2026, 11, 1))
except TypeError as e:
    print(e)  # => Unsupported type: <class 'datetime.date'>

print(informe.enqueue(date(2026, 11, 1).isoformat()).return_value)  # => informe desde 2026-11-01
```

Es la regla más importante del diseño: **los argumentos tienen que sobrevivir a `json.dumps`**, porque un *backend* real los guardará y otro proceso los leerá. Nada de instancias de modelos: pasa el `id` y recarga el objeto dentro de la tarea, que así además estará actualizado. El valor de retorno se normaliza igual.

### Cuando la tarea falla

Con `ImmediateBackend`, una excepción dentro de la tarea **no** sale de `enqueue()`:

```python
@task
def dividir(a, b):
    return a / b

r = dividir.enqueue(1, 0)
print(r.status, r.is_finished)  # => FAILED True
print(r.errors[0].exception_class)  # => <class 'ZeroDivisionError'>
print(r.errors[0].traceback.splitlines()[-1])  # => ZeroDivisionError: division by zero
try:
    r.return_value
except ValueError as e:
    print(e)  # => Task failed
```

`_execute_task` captura cualquier `BaseException` (salvo `KeyboardInterrupt`), guarda un `TaskError` con la ruta de la clase y el *traceback*, marca `FAILED` y envía la señal `task_finished`, cuyo receptor por defecto lo registra con nivel `ERROR` en el *logger* `django.tasks`. Imita a un *worker* real, donde el error ocurre en otro proceso. La pega: una tarea rota no hará fallar el test del endpoint que la encola. Mira `status` o escucha la señal (más abajo).

`return_value` lanza `ValueError` si la tarea no terminó bien, para distinguir "devolvió `None`" de "no hay valor".

## Los dos *backends* de Django por dentro

Los *backends* se resuelven igual que las conexiones a la base de datos o las cachés: `django.tasks.task_backends` es un `TaskBackendHandler`, subclase de `BaseConnectionHandler` (`django/utils/connection.py`), que crea una instancia por alias la primera vez que se pide y la guarda en un `asgiref.local.Local`, es decir, **una instancia por hilo** (capítulo 12). `default_task_backend` es un `ConnectionProxy` al alias `"default"`.

`ImmediateBackend` es el de por defecto. Su `enqueue()` construye el `TaskResult` en `READY` y llama a `_execute_task`, que lo pasa a `RUNNING`, ejecuta la función **en el mismo hilo, dentro de `enqueue()`**, y termina en `SUCCESSFUL` o `FAILED`. Como `TaskResult` es inmutable, el *backend* cambia sus campos con `object.__setattr__`, el truco habitual para modificar una *dataclass* congelada. Sirve para ir añadiendo tareas antes de tener infraestructura, sabiendo que la petición espera a cada una.

`DummyBackend` es el contrario: **no ejecuta nada**. Guarda el resultado en `self.results`, en `READY` para siempre. Sirve para comprobar en un test qué se encoló y con qué argumentos:

```python
from django.tasks import task_backends

dummy = task_backends["pruebas"]
r = calcular_total.using(backend="pruebas", priority=5).enqueue([1, 2])

print(r.status, r.task.priority)  # => READY 5
print(len(dummy.results), dummy.results[0].args)  # => 1 [[1, 2]]
print(calcular_total.get_backend() is task_backends["default"])  # => True
dummy.clear()
```

`using()` no modifica la tarea (es inmutable): devuelve una copia con `dataclasses.replace` y los campos cambiados. Así encolas la misma tarea con otra prioridad, otra cola, otro *backend* o una hora de inicio.

Cada *backend* declara lo que admite con cuatro atributos de clase, y `validate_task` los usa para rechazar lo que no puede cumplir:

| Atributo | `ImmediateBackend` | `DummyBackend` |
|---|---|---|
| `supports_defer` (admite `run_after`) | No | Sí |
| `supports_async_task` (funciones `async def`) | Sí | Sí |
| `supports_get_result` (consultar resultados desde otro hilo o proceso) | No | No |
| `supports_priority` | Sí | Sí |

Dos cosas de esa tabla te pueden morder. La primera, `run_after`: no se puede fijar en el decorador (`@task(run_after=...)` lanza `TypeError` y te remite a `using()`), y con `ImmediateBackend` ni siquiera eso:

```python
from datetime import timedelta
from django.utils import timezone

manana = timezone.now() + timedelta(days=1)
try:
    calcular_total.using(run_after=manana)
except InvalidTask as e:
    print(e)  # => Backend does not support run_after.

r = calcular_total.using(run_after=manana, backend="pruebas").enqueue([5])
print(r.task.run_after == manana)  # => True
```

La segunda: `priority` y `run_after` son **peticiones al *backend***, no garantías del framework. `ImmediateBackend` admite prioridades, pero ejecuta cada tarea al encolarla, así que no ordenan nada; `DummyBackend` guarda `run_after` y nada más. En el código de Django, `run_after` es "el momento más temprano en que se ejecutará"; el resto lo decide el *backend* de producción.

Ninguno de los dos admite `get_result` desde otro hilo o proceso, porque sus resultados viven en memoria (`ImmediateBackend.get_result` lanza `NotImplementedError`). Con un *backend* de base de datos, guardas el `id` del resultado y lo consultas más tarde con `tarea.get_result(id)`.

## El contexto de la tarea, async y las señales

Con `takes_context=True`, la tarea recibe como primer argumento (obligatoriamente llamado `context`) un `TaskContext` con el `TaskResult` en curso y el número de intento. Es lo que necesitas para registrar el `id` en los logs o para cambiar de estrategia en un reintento:

```python
@task(takes_context=True)
def sincronizar_crm(context, cliente_id):
    return f"cliente {cliente_id}, intento {context.attempt}, id {len(context.task_result.id)} car."

print(sincronizar_crm.enqueue(7).return_value)  # => cliente 7, intento 1, id 32 car.
```

Las funciones `async def` también pueden ser tareas si el *backend* lo admite. `Task.call()` las ejecuta con `async_to_sync` y `Task.acall()` ejecuta las síncronas con `sync_to_async` (capítulo 6). Para encolar desde una vista async existe `aenqueue()`, que por defecto es `enqueue()` envuelto en `sync_to_async(..., thread_sensitive=True)`:

```python
import asyncio

@task
async def ping(n):
    await asyncio.sleep(0)
    return n * 2

async def vista_async():
    r = await ping.aenqueue(21)
    return r.status, r.return_value

print(asyncio.run(vista_async()))  # => (TaskResultStatus.SUCCESSFUL, 42)
```

Por último, `django/tasks/signals.py` define tres señales, `task_enqueued`, `task_started` y `task_finished`, que reciben el `TaskResult` como argumento `task_result`. Django conecta a ellas sus propios receptores de *logging*. Tú puedes usarlas para métricas o, en tests, para que una tarea fallida no pase desapercibida:

```python
from django.tasks.signals import task_finished

fallidas = []

def vigilar(sender, task_result, **kwargs):
    if task_result.status == "FAILED":
        fallidas.append(task_result.task.name)

task_finished.connect(vigilar)
dividir.enqueue(1, 0); dividir.enqueue(4, 2)
task_finished.disconnect(vigilar)
print(fallidas)  # => ['dividir']
```

`TaskResultStatus` es un `TextChoices`, así que compararlo con la cadena `"FAILED"` funciona.

## Encolar dentro de una transacción: `on_commit`

Este es el bug que más vas a ver con cualquier sistema de colas, sea `django.tasks` o Celery. Una vista crea un pedido dentro de una transacción (con `ATOMIC_REQUESTS` o `transaction.atomic`, capítulo 11) y encola el envío del correo de confirmación:

```python
from django.db import connection, models, transaction

class Pedido(models.Model):
    email = models.EmailField()

    class Meta:
        app_label = "tienda"

with connection.schema_editor() as editor:
    editor.create_model(Pedido)

correos = []

@task
def confirmar_pedido(pedido_id):
    pedido = Pedido.objects.filter(id=pedido_id).first()
    correos.append(pedido.email if pedido else f"pedido {pedido_id} no existe")

def crear_pedido_mal(email, fallar=False):
    with transaction.atomic():
        pedido = Pedido.objects.create(email=email)
        confirmar_pedido.enqueue(pedido.id)
        if fallar:
            raise ValueError("el pago no se ha podido cobrar")

crear_pedido_mal("ana@ejemplo.com")
try:
    crear_pedido_mal("beto@ejemplo.com", fallar=True)
except ValueError:
    pass
print(correos, Pedido.objects.count())  # => ['ana@ejemplo.com', 'beto@ejemplo.com'] 1
```

Beto ha recibido la confirmación de un pedido que no existe: la transacción se deshizo, pero la tarea ya se había ejecutado. Con un *worker* real es peor y aleatorio: la tarea corre en otro proceso, con otra conexión, y si arranca **antes** del `COMMIT` no ve el pedido (aislamiento, capítulo 16 de *SQLAlchemy y Pydantic*), aunque la transacción acabe bien. En los tests todo pasa; en producción, bajo carga, falla de vez en cuando.

La solución es encolar **cuando la transacción se confirme**, con `transaction.on_commit` (capítulo 11). Recibe una función sin argumentos, así que se combina con `functools.partial`, como hace la documentación:

```python
from functools import partial

correos.clear()

def crear_pedido(email, fallar=False):
    with transaction.atomic():
        pedido = Pedido.objects.create(email=email)
        transaction.on_commit(partial(confirmar_pedido.enqueue, pedido.id))
        if fallar:
            raise ValueError("el pago no se ha podido cobrar")

crear_pedido("carla@ejemplo.com")
try:
    crear_pedido("dani@ejemplo.com", fallar=True)
except ValueError:
    pass
print(correos)  # => ['carla@ejemplo.com']
```

Con *rollback*, las funciones de `on_commit` se descartan; sin transacción abierta, se ejecutan al momento. Django **no** lo hace por ti: `enqueue()` encola en el acto. Y en un `TestCase`, cuya transacción nunca se confirma (capítulo 25), necesitas `self.captureOnCommitCallbacks(execute=True)`.

Queda un hueco: si el proceso muere entre el `COMMIT` y el `enqueue()`, la tarea nunca se encola. Cuando eso no es aceptable (pagos, facturación), la técnica es el *outbox*: guardar la tarea en una tabla **dentro de la misma transacción**. Un *backend* que guarde las tareas en la base de datos de Django te lo da casi gratis.

## Qué le falta a Django: un *backend* con *worker*

Para entender qué hace un *backend* de producción, nada mejor que escribir uno de juguete. Basta con heredar de `BaseTaskBackend` e implementar `enqueue()`. Este guarda las tareas en memoria y tiene un método `trabajar()` que hace de *worker*: elige la siguiente tarea respetando `run_after` y la prioridad, la ejecuta y guarda el resultado.

```python
from dataclasses import replace
from django.tasks import TaskResult, TaskResultStatus
from django.tasks.backends.base import BaseTaskBackend
from django.utils.crypto import get_random_string

class ColaEnMemoria(BaseTaskBackend):
    supports_defer = True
    supports_priority = True
    supports_get_result = True

    def __init__(self, alias, params):
        super().__init__(alias, params)
        self.pendientes, self.resultados = [], {}

    def enqueue(self, task, args, kwargs):
        self.validate_task(task)
        r = TaskResult(task=task, id=get_random_string(32), status=TaskResultStatus.READY,
                       enqueued_at=timezone.now(), started_at=None, finished_at=None,
                       last_attempted_at=None, args=args, kwargs=kwargs,
                       backend=self.alias, errors=[], worker_ids=[])
        self.pendientes.append(r.id)
        self.resultados[r.id] = r
        return r

    def get_result(self, result_id):
        return self.resultados[result_id]

    def trabajar(self, ahora):
        listas = [self.resultados[i] for i in self.pendientes
                  if (self.resultados[i].task.run_after or ahora) <= ahora]
        if not listas:
            return None
        r = max(listas, key=lambda r: r.task.priority)  # max() se queda con la primera en caso de empate
        self.pendientes.remove(r.id)
        valor = r.task.call(*r.args, **r.kwargs)
        hecho = replace(r, status=TaskResultStatus.SUCCESSFUL, worker_ids=["w1"],
                        started_at=ahora, finished_at=timezone.now())
        object.__setattr__(hecho, "_return_value", valor)
        self.resultados[r.id] = hecho
        return r
```

Se registra en `TASKS` como cualquier otro (aquí con `override_settings`, que dispara la señal `setting_changed`; el receptor `clear_tasks_handlers` de `django/tasks/signals.py` reinicia el *handler* para que lea la configuración nueva):

```python
from django.test import override_settings

@task
def tarea(nombre):
    return nombre.upper()

with override_settings(TASKS={"default": {"BACKEND": "__main__.ColaEnMemoria"}}):
    cola = task_backends["default"]
    ahora = timezone.now()
    r1 = tarea.enqueue("normal")
    r2 = tarea.using(priority=10).enqueue("urgente")
    r3 = tarea.using(run_after=ahora + timedelta(hours=1)).enqueue("luego")
    print(r1.status)  # => READY
    orden = [cola.trabajar(ahora).args[0] for _ in range(2)]
    print(orden, cola.trabajar(ahora))  # => ['urgente', 'normal'] None
    cola.trabajar(ahora + timedelta(hours=2))
    print(tarea.get_result(r3.id).return_value)  # => LUEGO
    print(r1.status, tarea.get_result(r1.id).status)  # => READY SUCCESSFUL
```

La última línea muestra que un `TaskResult` es una foto: `r1` sigue diciendo `READY` aunque la tarea ya se ejecutó. Para verlo actualizado hay que pedirlo otra vez (`get_result`) o llamar a `r1.refresh()`, que copia los campos de `TASK_REFRESH_ATTRS` desde el *backend*.

Compara el juguete con producción y tendrás la lista de lo que Django deja a terceros: **persistencia** (que la cola sobreviva a un reinicio), **procesos *worker*** que se puedan escalar, que **dos *workers* no cojan la misma tarea** (con PostgreSQL, `SELECT … FOR UPDATE SKIP LOCKED`, capítulo 16 de *SQLAlchemy y Pydantic*), **reintentos y tareas periódicas** (`django.tasks` cuenta los intentos, pero no define una política) y **limpieza y monitorización**.

### *Backends* de terceros

La documentación de Django no recomienda ninguno: remite a la página del ecosistema. El proyecto de referencia es `django-tasks`, de Jake Howard (autor también de `django.tasks`), que hoy es el *backport* para versiones anteriores. Desde su versión 0.12, los *backends* de producción son paquetes aparte: `django-tasks-db` (guarda las tareas en tu base de datos y trae el comando `db_worker`) y `django-tasks-rq` (sobre RQ y Redis). No están instalados en el entorno del libro; el ejemplo no está ejecutado:

```py
# settings.py (con django-tasks-db instalado; consulta su README antes de copiarlo)
INSTALLED_APPS = [..., "django_tasks_db"]
TASKS = {"default": {"BACKEND": "django_tasks_db.DatabaseBackend"}}
```

```bash
python manage.py migrate      # crea la tabla de tareas
python manage.py db_worker    # el proceso que las ejecuta; en producción, uno o varios
```

Tu código no cambia: ese es el valor de `django.tasks`, una API común sobre la que compiten los *backends*, como `DATABASES` para los motores de base de datos.

## Celery, la alternativa de siempre

Celery (no instalado en el entorno del libro: el ejemplo no está ejecutado) es el sistema de colas más usado con Django desde hace más de una década: *brokers* (RabbitMQ, Redis), reintentos con *backoff*, tareas periódicas (`celery beat`), cadenas de tareas y monitorización (Flower). La forma de una tarea es muy parecida:

```py
# tienda/tasks.py con Celery
from celery import shared_task

@shared_task(bind=True, autoretry_for=(ConnectionError,), retry_backoff=True, max_retries=5)
def confirmar_pedido(self, pedido_id):
    pedido = Pedido.objects.get(id=pedido_id)
    enviar_correo(pedido.email)

# en la vista, igual que antes:
transaction.on_commit(lambda: confirmar_pedido.delay(pedido.id))
```

Celery trae todo (*worker*, *broker*, reintentos, planificador), mientras que `django.tasks` es solo la interfaz. Una tarea de Celery sigue siendo invocable (`confirmar_pedido(1)` la ejecuta en línea), justo el despiste que el `Task` de Django impide, y su API no es intercambiable con la de Django. Las reglas de diseño, en cambio, son las mismas: argumentos JSON, `on_commit` y tareas **idempotentes**, que se puedan repetir sin daño, porque los reintentos y las entregas "al menos una vez" las repetirán.

Para necesidades modestas (correos, miniaturas, avisos), `django.tasks` con un *backend* de base de datos evita montar Redis y mete la tarea en tu transacción. Para flujos complejos, mucho volumen o planificación avanzada, Celery sigue siendo la opción madura. Y si vienes de FastAPI: `BackgroundTasks` se parece a `ImmediateBackend` ejecutado tras la respuesta, sin persistencia.

## Resumen

- `django.tasks` (6.0) define tareas, colas y resultados, pero **no ejecuta nada en segundo plano**: eso es trabajo del *backend*. `ImmediateBackend` (por defecto) ejecuta en línea dentro de `enqueue()`, y `DummyBackend` solo guarda; los dos son para desarrollo y tests.
- `@task` devuelve un `Task` inmutable que no se puede llamar: `call()` ejecuta ahora y `enqueue()`/`aenqueue()` encolan. `using()` crea una copia con otra prioridad, cola, *backend* o `run_after`.
- Las tareas se validan contra su *backend* al definirse: función de nivel de módulo, prioridad entre −100 y 100, cola existente y capacidades (`supports_defer`, `supports_priority`…).
- Argumentos y valor de retorno tienen que ser JSON (`normalize_json`): pasa ids, no instancias de modelos.
- `TaskResult` es una foto con `status`, `return_value`, `errors` y `attempts`. Una tarea que falla no lanza en `enqueue()`: queda en `FAILED` y se registra en el *logger* `django.tasks`.
- Encola con `transaction.on_commit(partial(tarea.enqueue, …))` para no ejecutar tareas de transacciones que se deshacen o que aún no son visibles.
- En producción necesitas un *backend* con persistencia y *workers* (por ejemplo, `django-tasks-db` o `django-tasks-rq`), o Celery si necesitas más.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un compañero escribe <code>@task(run_after=timezone.now() + timedelta(hours=1))</code> para enviar un recordatorio una hora después. ¿Qué pasa y por qué esa idea sería un error aunque funcionara?</summary>

El decorador lanza `TypeError` en cuanto se importa el módulo: `task()` comprueba si `run_after` está entre sus `**kwargs` y te remite a `.using(run_after=...)`. Y aunque se pudiera, sería un bug: el decorador se ejecuta **una vez**, al importar el módulo, así que `timezone.now()` se evaluaría en el arranque del proceso y todas las tareas encoladas horas después tendrían una fecha ya pasada. Por eso `run_after` es un valor de cada encolado y no de la definición:

```py
recordatorio.using(run_after=timezone.now() + timedelta(hours=1)).enqueue(cita.id)
```

Además, con el `ImmediateBackend` por defecto esa línea lanza `InvalidTask`, porque no admite `run_after` (`supports_defer = False`). Necesitas un *backend* que lo admita.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe un test que compruebe que una vista encola una tarea con los argumentos correctos, sin ejecutarla.</summary>

Cambia el *backend* por defecto a `DummyBackend` con `override_settings` y mira `results`. Como `DummyBackend` no ejecuta nada, la tarea no tiene efectos y el test solo comprueba el contrato "se encoló con estos argumentos":

```python
@task
def avisar(usuario_id, canal="email"):
    raise RuntimeError("no debería ejecutarse en este test")

def vista_registro(usuario_id):
    avisar.enqueue(usuario_id, canal="sms")
    return "creado"

with override_settings(TASKS={"default": {"BACKEND": "django.tasks.backends.dummy.DummyBackend"}}):
    from django.tasks import default_task_backend
    print(vista_registro(42))  # => creado
    encoladas = [(r.task.name, r.args, r.kwargs) for r in default_task_backend.results]
    print(encoladas)  # => [('avisar', [42], {'canal': 'sms'})]
```

Funciona aunque `avisar` se definiera con otro *backend* activo: `Task.get_backend()` resuelve el alias en cada `enqueue()`, y `override_settings` reinicia el *handler* mediante la señal `setting_changed`.
</details>

<details class="ej" markdown="1">
<summary>3. Revisas un PR generado por IA: <code>generar_factura.enqueue(pedido)</code> dentro de <code>with transaction.atomic():</code>, justo después de crear el pedido. Enumera los problemas.</summary>

1. **Pasa la instancia del modelo.** `normalize_json` lanza `TypeError`. Hay que pasar `pedido.id` y recargarlo dentro de la tarea (un diccionario con los datos sería una copia que se queda vieja).
2. **Encola dentro de la transacción.** Con *rollback*, la factura sale para un pedido inexistente; con un *worker* real, la tarea puede ejecutarse antes del `COMMIT`. Usa `transaction.on_commit(partial(generar_factura.enqueue, pedido.id))`.
3. **Idempotencia.** Si el *backend* reintenta, la factura no puede generarse dos veces: una restricción `UNIQUE` sobre el pedido en la tabla de facturas lo garantiza mejor que confiar en una única ejecución.
4. **¿Qué *backend* hay en producción?** Si el proyecto no configura `TASKS`, es `ImmediateBackend`: la factura se genera dentro de la petición, y si falla, el error solo queda en el *log*.
</details>
