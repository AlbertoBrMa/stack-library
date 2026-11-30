# Escribir datos

En Django, escribir parece trivial: cambias un atributo y llamas a `save()`. Esa comodidad del *active record* esconde las trampas que viste con la `Session` de SQLAlchemy (capítulo 16 de *SQLAlchemy y Pydantic*), con otra forma: `producto.stock -= 1; producto.save()` pierde ventas con dos peticiones a la vez, un receptor de `post_save` envía correos aunque la transacción acabe en `rollback`, y un `bulk_create` no dispara las señales de las que depende otra parte del proyecto.

Este capítulo baja a lo que hacen `save()`, las señales, `update()`, `bulk_create` y `bulk_update`; a cómo `F()` evita la actualización perdida; a la mecánica de `transaction.atomic` (*savepoints*, `on_commit`, `ATOMIC_REQUESTS`) y `select_for_update`, y a cómo se borra: el `Collector` de Python frente al nuevo `DB_CASCADE` de la 6.1. Lo que solo funciona en PostgreSQL lo he ejecutado a mano contra un PostgreSQL 18.7 con psycopg 3, y la salida es la real.

## El banco de pruebas

Productos con stock, pedidos con líneas, y una vista para probar `ATOMIC_REQUESTS` con el cliente de pruebas:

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
    DATABASES={"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:",
                           "ATOMIC_REQUESTS": True}},
    ROOT_URLCONF=__name__,
    MIDDLEWARE=[],
)
django.setup()

from django.db import IntegrityError, connection, models, transaction
from django.db.models import F
from django.db.models.signals import post_save, pre_save
from django.test.utils import CaptureQueriesContext

class Producto(models.Model):
    nombre = models.CharField(max_length=50, unique=True)
    stock = models.IntegerField(default=0)
    class Meta:
        app_label = "tienda"

with connection.schema_editor() as e:
    e.create_model(Producto)

def sql(operacion):
    with CaptureQueriesContext(connection) as q:
        operacion()
    return [c["sql"] for c in q]
```

`sql()` devuelve las sentencias que ejecuta una operación; la usarás todo el capítulo.

## `save()` por dentro

`Model.save()` (en `django/db/models/base.py`) es más corto de lo que parece. Calcula qué campos hay que escribir y delega en `save_base`, que envía `pre_save`, llama a `_save_table` y envía `post_save`. `_save_table` decide entre `UPDATE` e `INSERT` con una regla simple:

- Si la instancia es nueva (`_state.adding`) y la clave primaria se genera sola, hace `INSERT` directamente.
- Si tiene clave primaria, **prueba primero un `UPDATE`**; si no actualiza ninguna fila, hace `INSERT`.

```python
p = Producto(nombre="lapiz", stock=5)
print(sql(p.save))
p.stock = 7
print(sql(p.save))
print(sql(lambda: p.save(update_fields=["stock"])))
print(len(sql(Producto(id=50, nombre="goma").save)))  # => 2
```

```text
['INSERT INTO "tienda_producto" ("nombre", "stock") VALUES (\'lapiz\', 5) RETURNING "tienda_producto"."id"']
['UPDATE "tienda_producto" SET "nombre" = \'lapiz\', "stock" = 7 WHERE "tienda_producto"."id" = 1']
['UPDATE "tienda_producto" SET "stock" = 7 WHERE "tienda_producto"."id" = 1']
```

Tres cosas que conviene grabarse:

1. **`save()` escribe todas las columnas**, no las que cambiaste. Django no lleva la cuenta de atributos modificados como la unidad de trabajo de SQLAlchemy (capítulo 15 de *SQLAlchemy y Pydantic*). Si otro proceso cambió `nombre` entre tu lectura y tu `save()`, lo pisas. `update_fields` limita el `UPDATE` a lo que nombras.
2. **Con la clave primaria puesta a mano**, el `save()` cuesta dos sentencias: un `UPDATE` que no encuentra nada y el `INSERT`. Para crear, `Producto.objects.create(...)` o `save(force_insert=True)`.
3. **No abre transacción** para un modelo sin herencia: una sola sentencia ya es atómica. Usa `mark_for_rollback_on_error`, que solo marca la transacción exterior como fallida si la hay. Con herencia multitabla, sí envuelve en `atomic`.

Y si `update_fields` apunta a una fila que ya no existe, en la 6.1 el `UPDATE` no toca nada y `save` lanza `Producto.NotUpdated` en lugar de insertar en silencio:

```python
fantasma = Producto(id=999, nombre="x")
fantasma._state.adding = False
try:
    fantasma.save(update_fields=["nombre"])
except Producto.NotUpdated as e:
    print(e)  # => Save with update_fields did not affect any rows.
```

## Las señales y sus trampas

`pre_save`, `post_save`, `pre_delete`, `post_delete` y `m2m_changed` son el sistema de *hooks* del ORM: un `Signal` con una lista de receptores que `send()` llama **uno detrás de otro, en el mismo hilo y en la misma transacción** que el `save()`. No hay cola, ni asincronía, ni aislamiento:

```python
eventos = []

def anotar(sender, instance, created, **kwargs):
    eventos.append((instance.nombre, created))

post_save.connect(anotar, sender=Producto)
Producto.objects.create(nombre="regla")
Producto.objects.bulk_create([Producto(nombre="clip"), Producto(nombre="cinta")])
Producto.objects.filter(nombre="regla").update(stock=3)
print(eventos)  # => [('regla', True)]
```

Un solo evento. `bulk_create`, `bulk_update` y `QuerySet.update()` **no llaman a `save()`** ni envían `pre_save`/`post_save`: un contador, un índice de búsqueda o una caché mantenidos con señales se desincronizan con cualquier escritura en bloque. Es la trampa número uno al revisar código.

La segunda trampa es el momento: un receptor de `post_save` que envía un correo o encola una tarea lo hace **antes** del `COMMIT`, aunque luego haya `rollback` (la solución, `on_commit`, la verás enseguida). La tercera: hacen el flujo invisible. Para lógica del dominio, una función de servicio explícita se lee y se prueba mejor; deja las señales para desacoplar apps que no se conocen, como hace `contrib`.

## Escribir en bloque: `update()`, `bulk_create` y `bulk_update`

Cuando escribes muchas filas, ir instancia a instancia cuesta una sentencia por fila. Los tres métodos en bloque generan una sola sentencia (o una por lote):

```python
productos = Producto.objects.bulk_create([Producto(nombre=f"p{i}") for i in range(3)])
print([p.pk is not None for p in productos])  # => [True, True, True]
for p in productos:
    p.stock = 10 * p.pk
for sentencia in sql(lambda: Producto.objects.bulk_update(productos, ["stock"])):
    print(sentencia[:100])
print(Producto.objects.filter(nombre__startswith="p").update(stock=F("stock") - 1))  # => 3
```

```text
BEGIN
UPDATE "tienda_producto" SET "stock" = CASE WHEN ("tienda_producto"."id" = 54) THEN 540 WHEN ("tiend
COMMIT
```

- **`bulk_create`** hace un `INSERT` con varias filas en `VALUES`. En PostgreSQL, SQLite y MariaDB rellena las claves primarias con `RETURNING`; en MySQL, no. `batch_size` parte en lotes, y `update_conflicts=True` con `unique_fields` y `update_fields` lo convierte en un *upsert* (`ON CONFLICT ... DO UPDATE`).
- **`bulk_update`** construye un `CASE WHEN id = ... THEN ...` por campo. Es una sola sentencia, pero crece con cada fila y la base de datos la evalúa fila a fila: con miles de objetos, lotes (`batch_size`) o una tabla temporal y un `UPDATE ... FROM`.
- **`QuerySet.update()`** es un `UPDATE ... WHERE` directo y devuelve el número de filas afectadas. Es la herramienta de la siguiente sección.

Ninguno llama a `save()`, ninguno envía señales y ninguno ejecuta la validación de los modelos (`full_clean`, capítulo 16).

## `F()` contra la actualización perdida

Dos peticiones cargan el mismo producto con stock 10 y venden una unidad cada una. Con *active record*, el código natural es «leer, modificar, escribir», y la segunda escritura pisa la primera:

```python
Producto.objects.create(nombre="cuaderno", stock=10)
a = Producto.objects.get(nombre="cuaderno")   # petición 1
b = Producto.objects.get(nombre="cuaderno")   # petición 2
a.stock -= 1; a.save()
b.stock -= 1; b.save()
print(Producto.objects.get(nombre="cuaderno").stock)  # => 9
```

Se vendieron dos y el stock bajó uno. El `UPDATE` de `b` lleva `SET stock = 9`, un valor calculado en Python a partir de una lectura vieja. La solución es que el cálculo lo haga la base de datos: `F("stock")` es una referencia a la columna (capítulo 9) y `F("stock") - 1` se compila como `"stock" - 1` dentro del `UPDATE`:

```python
a = Producto.objects.get(nombre="cuaderno")
b = Producto.objects.get(nombre="cuaderno")
a.stock = F("stock") - 1; a.save()
b.stock = F("stock") - 1; b.save()
print(a.stock, b.stock)  # => 8 7
```

Cada `UPDATE` resta sobre el valor que hay en ese momento en la fila. Fíjate en que `a.stock` ya es un número y no la expresión: desde Django 6.0, los campos asignados con expresiones se recuperan tras el `save()` con `RETURNING` (lo viste en `_save_table`, que añade esos campos a `returning_fields`). En versiones anteriores, `a.stock` seguía siendo un `CombinedExpression` hasta llamar a `refresh_from_db()`.

Para «vender solo si hay stock», la comprobación tiene que ir **en la misma sentencia**: un `update()` condicional, que devuelve cuántas filas tocó.

```python
def vender(nombre, unidades):
    return Producto.objects.filter(nombre=nombre, stock__gte=unidades).update(stock=F("stock") - unidades) == 1

print(vender("cuaderno", 5), vender("cuaderno", 5))  # => True False
print(Producto.objects.get(nombre="cuaderno").stock)  # => 2
```

Es atómico sin transacción ni bloqueo explícito: el motor evalúa el `WHERE` sobre la fila que está actualizando. Cuando la regla no cabe en una sentencia, necesitas `select_for_update` dentro de una transacción.

## `transaction.atomic` por dentro

Por defecto, Django trabaja en **autocommit**: cada sentencia es su propia transacción. `atomic` agrupa sentencias. Es una clase, `Atomic` (en `django/db/transaction.py`), que funciona como gestor de contexto y como decorador, y cuyo estado vive en la **conexión**:

- Al entrar en el bloque más externo, desactiva el autocommit (`set_autocommit(False)`; en el registro de consultas aparece como `BEGIN`) y marca `connection.in_atomic_block`.
- Al entrar en un bloque anidado, crea un *savepoint* y apila su id en `connection.savepoint_ids`.
- Al salir sin excepción: `COMMIT` o `RELEASE SAVEPOINT`. Con excepción: `ROLLBACK` o `ROLLBACK TO SAVEPOINT`, y la excepción sigue su camino.

```python
def anidado():
    with transaction.atomic():
        Producto.objects.create(nombre="tijeras")
        try:
            with transaction.atomic():
                Producto.objects.create(nombre="lapiz")   # ya existe
        except IntegrityError:
            pass

print([s.split('"')[0].strip() for s in sql(anidado)])
```

```text
['BEGIN', 'INSERT INTO', 'SAVEPOINT', 'INSERT INTO', 'ROLLBACK TO SAVEPOINT', 'RELEASE SAVEPOINT', 'COMMIT']
```

El `INSERT` duplicado se deshace hasta el *savepoint* y las tijeras se confirman. Ahora el error típico: capturar la excepción **sin** el `atomic` interior.

```python
from django.db.transaction import TransactionManagementError

try:
    with transaction.atomic():
        try:
            Producto.objects.create(nombre="lapiz")
        except IntegrityError:
            pass                                  # «ya existe, no pasa nada»
        Producto.objects.count()
except TransactionManagementError as e:
    print(str(e)[:58])  # => An error occurred in the current transaction. You can't ex
    print(repr(e.__cause__))  # => IntegrityError('UNIQUE constraint failed: tienda_producto.nombre')
```

Cuando la sentencia falla dentro de un bloque, `mark_for_rollback_on_error` pone `connection.needs_rollback = True`. Sin *savepoint* al que volver, la transacción ya no es fiable (en PostgreSQL está abortada en el servidor), así que Django se niega a ejecutar nada hasta salir del bloque, y al salir hace `ROLLBACK`. Si vas a capturar un error de base de datos y seguir, envuelve **solo** esa sentencia en su propio `atomic`.

Tres opciones de `atomic` que merece la pena conocer:

- `atomic(savepoint=False)` en un bloque anidado no crea *savepoint*: si falla, marca toda la transacción para `rollback`. Más barato, sin vuelta atrás parcial.
- `atomic(durable=True)` garantiza que el bloque es el más externo, y lanza `RuntimeError` si no; útil en funciones que **deben** confirmar al salir, como un cobro.
- `transaction.set_rollback(True)` fuerza el `rollback` al salir sin lanzar excepción. Y para *savepoints* manuales, en la 6.1 `transaction.savepoint()` está obsoleto en favor de `savepoint_create()`.

## `on_commit`: efectos que esperan al `COMMIT`

`transaction.on_commit(func)` apunta `func` en `connection.run_on_commit` junto con los *savepoints* activos en ese momento. Si un *savepoint* se deshace, Django descarta las funciones registradas dentro; al hacer `COMMIT` del bloque externo, `run_and_clear_commit_hooks` las ejecuta en orden. Sin transacción, se ejecuta al momento.

```python
avisos = []

with transaction.atomic():
    transaction.on_commit(lambda: avisos.append("pedido 1"))
    try:
        with transaction.atomic():
            transaction.on_commit(lambda: avisos.append("pedido 2"))
            raise ValueError("pago rechazado")
    except ValueError:
        pass
    print(avisos)  # => []
print(avisos)  # => ['pedido 1']
```

Es la herramienta para correos, tareas (capítulo 23) y cualquier efecto fuera de la base de datos. Si una función falla, las siguientes no se ejecutan, salvo con `robust=True`, que registra el error y sigue. En los tests con `TestCase` no hay `COMMIT` real: para eso existe `captureOnCommitCallbacks` (capítulo 25).

## `ATOMIC_REQUESTS`: una transacción por vista

Con `"ATOMIC_REQUESTS": True` en la base de datos, `BaseHandler.make_view_atomic` envuelve cada vista en `transaction.atomic(using=alias)`. Si la vista lanza una excepción, todo lo que escribió se deshace:

```python
from django.http import HttpResponse
from django.test import Client
from django.urls import path

def comprar(request):
    Producto.objects.create(nombre="pedido-a-medias")
    raise RuntimeError("falla el cobro")

urlpatterns = [path("comprar/", comprar)]
respuesta = Client(raise_request_exception=False).post("/comprar/")
print(respuesta.status_code, Producto.objects.filter(nombre="pedido-a-medias").exists())  # => 500 False
```

Es cómodo, pero conviene saber sus límites, que se leen en el propio `make_view_atomic`:

- Envuelve **solo la vista**: el middleware y el *streaming* de la respuesta van fuera de la transacción.
- La transacción dura toda la vista, incluidas las llamadas lentas a otros servicios, y los bloqueos se mantienen hasta el final.
- Con una vista async lanza `RuntimeError("You cannot use ATOMIC_REQUESTS with async views.")`: las transacciones del ORM son síncronas (capítulo 6).
- `@transaction.non_atomic_requests` excluye una vista concreta.

Muchos equipos prefieren `atomic` explícito donde hace falta, como la sesión por dependencia de FastAPI (capítulo 13 de *FastAPI por dentro*).

## `select_for_update` y aislamiento (PostgreSQL)

Cuando la regla no cabe en un `update()` condicional, bloqueas las filas con `select_for_update()` (`SELECT ... FOR UPDATE`, con `nowait`, `skip_locked` y `of`), los conceptos del capítulo 16 de *SQLAlchemy y Pydantic*. Primero, una trampa para tus tests: SQLite no tiene `FOR UPDATE` (`features.has_select_for_update` es `False`) y Django **ignora** la llamada sin avisar, incluso fuera de una transacción:

```python
print(connection.features.has_select_for_update)  # => False
print("FOR UPDATE" in str(Producto.objects.select_for_update().query))  # => False
print(Producto.objects.select_for_update().get(nombre="lapiz").stock)  # => 7
```

En PostgreSQL, la misma última línea fuera de `atomic` falla, porque el bloqueo se soltaría al terminar la sentencia. Lo comprobé con este código contra PostgreSQL 18.7 (`Cuenta` con `db_table = "c11_cuenta"`; dos hilos, cada uno con su conexión):

```py
try:
    Cuenta.objects.select_for_update().first()
except TransactionManagementError as ex:
    print("FUERA:", ex)

# Un hilo bloquea la cuenta dentro de atomic() y espera; mientras, en este:
try:
    with transaction.atomic():
        Cuenta.objects.select_for_update(nowait=True).get(pk=ana.pk)
except DatabaseError as ex:
    print("NOWAIT:", type(ex).__name__, ex)
with transaction.atomic():
    print("SKIP:", list(Cuenta.objects.select_for_update(skip_locked=True).filter(pk=ana.pk)))
```

```text
FUERA: select_for_update cannot be used outside of a transaction.
NOWAIT: OperationalError could not obtain lock on row in relation "c11_cuenta"
SKIP: []
```

Y la actualización perdida, con dos hilos que leen la cuenta (saldo 100), esperan en una barrera y retiran 10 y 20 con `saldo -= importe; save()`, este es el saldo final en mis ejecuciones:

```text
sin select_for_update: 90      (u 80, según qué hilo guarde el último)
con select_for_update: 70
```

Con el bloqueo, el segundo hilo espera en su `SELECT ... FOR UPDATE` hasta el `COMMIT` del primero y lee el saldo nuevo. Mantén estas transacciones cortas: cada petición que espera ocupa un *worker* y una conexión.

El nivel de aislamiento se configura por conexión en `OPTIONS`. Con psycopg 3, `"isolation_level": IsolationLevel.SERIALIZABLE` (de `psycopg`); el *backend* lo aplica en `get_new_connection`. En mis pruebas, el mismo par de retiradas sin bloqueo en una conexión `SERIALIZABLE`:

```text
['OperationalError: could not serialize access due to concurrent update / psycopg.errors.SerializationFailure', 'ok'] 90
```

Una transacción gana y la otra falla en lugar de pisarla. El precio es que tu código tiene que **reintentar** la transacción entera ante ese error. Django no trae un ayudante para ello: es un bucle con `atomic()` dentro, que repite la lectura.

## Borrar: el `Collector` y `DB_CASCADE`

`on_delete` en una `ForeignKey` decide qué pasa con las filas que apuntan a lo que borras. Las opciones clásicas (`CASCADE`, `PROTECT`, `RESTRICT`, `SET_NULL`, `SET_DEFAULT`, `SET(...)`, `DO_NOTHING`) son **funciones de Python** que ejecuta el `Collector` de `django/db/models/deletion.py`. En la base de datos, la clave ajena se crea sin acción de borrado. `obj.delete()` hace esto:

1. `Collector.collect` recorre las relaciones inversas y llama a la función `on_delete` de cada una. `CASCADE` vuelve a llamar a `collect` con los hijos, que se cargan con un `SELECT`.
2. Si un modelo no tiene receptores de `pre_delete`/`post_delete` ni más cascadas, `can_fast_delete` lo borra con un `DELETE ... WHERE` sin cargarlo.
3. `Collector.delete` abre una transacción, envía `pre_delete` por cada objeto, borra por lotes y envía `post_delete`.

Django 6.1 añade la otra opción: `DB_CASCADE`, `DB_SET_NULL` y `DB_SET_DEFAULT`, que se escriben en la propia clave ajena (`ON DELETE CASCADE`) y que el `Collector` se salta (están en `SKIP_COLLECTION`). Compara las dos en SQLite:

```python
from django.db.models.signals import pre_delete

class Pedido(models.Model):
    class Meta:
        app_label = "tienda"

class Linea(models.Model):
    pedido = models.ForeignKey(Pedido, on_delete=models.CASCADE)
    class Meta:
        app_label = "tienda"

class Ticket(models.Model):
    class Meta:
        app_label = "tienda"

class LineaTicket(models.Model):
    ticket = models.ForeignKey(Ticket, on_delete=models.DB_CASCADE)
    class Meta:
        app_label = "tienda"

with connection.schema_editor() as e:
    for m in (Pedido, Linea, Ticket, LineaTicket):
        e.create_model(m)

borrados = []
pre_delete.connect(lambda sender, instance, **kw: borrados.append(sender.__name__), weak=False)

pedido, ticket = Pedido.objects.create(), Ticket.objects.create()
Linea.objects.bulk_create([Linea(pedido=pedido) for _ in range(3)])
LineaTicket.objects.bulk_create([LineaTicket(ticket=ticket) for _ in range(3)])

print(len(sql(pedido.delete)), borrados)  # => 5 ['Linea', 'Linea', 'Linea', 'Pedido']
borrados.clear()
print(ticket.delete(), borrados)  # => (1, {'tienda.Ticket': 1}) ['Ticket']
print(LineaTicket.objects.count())  # => 0
```

Con `CASCADE`, Django hace un `SELECT` de las líneas (las necesita como objetos porque hay un receptor de `pre_delete`), abre la transacción, envía una señal por cada objeto, empezando por los hijos, y lanza un `DELETE` por tabla: cinco sentencias contando `BEGIN` y `COMMIT`. Con `DB_CASCADE` solo hay un `DELETE` del ticket; las líneas las borra el motor. Fíjate en el recuento que devuelve `delete()`: no incluye las líneas, porque Django ni se enteró. En PostgreSQL, la restricción queda así (salida real de `schema_editor(collect_sql=True)`):

```text
ALTER TABLE "c11_movimiento" ADD CONSTRAINT "c11_movimiento_cuenta_id_5cb660f3_fk_c11_cuenta_id" FOREIGN KEY ("cuenta_id") REFERENCES "c11_cuenta" ("id") ON DELETE CASCADE DEFERRABLE INITIALLY DEFERRED;
```

`DB_CASCADE` es mucho más rápido con muchos hijos, no carga nada en memoria y funciona aunque se borre con SQL desde otro servicio. A cambio, **no hay señales ni `delete()` de los hijos**: si borrar una línea tenía que borrar un fichero, deja de pasar. Django impide mezclar los dos mundos en una cadena: si un modelo usa variantes de base de datos y otro que apunta a él usa las de Python, `check` da el error `fields.E323`. Y cambiar a una variante `DB_` sí toca el esquema: su migración (capítulo 13) reescribe la clave ajena, mientras que cambiar entre variantes de Python no ejecuta SQL (`on_delete` está en `non_db_attrs` del campo).

## Resumen

- `save()` escribe todas las columnas (o solo `update_fields`), prueba `UPDATE` antes de `INSERT` si hay clave primaria y no abre transacción para una sola tabla.
- Las señales se ejecutan en el mismo hilo y la misma transacción; `update()`, `bulk_create` y `bulk_update` no las envían. Para efectos externos, `transaction.on_commit`.
- `bulk_create` hace un `INSERT` multi-fila (con `RETURNING` y *upsert* opcional); `bulk_update`, un `CASE WHEN`; `update()`, un `UPDATE ... WHERE` que devuelve las filas afectadas.
- «Leer, modificar, `save()`» pierde actualizaciones. `F()` deja el cálculo a la base de datos, y un `update()` con la condición en el `filter` es atómico. Desde la 6.0, el valor se refresca con `RETURNING`.
- `atomic` desactiva el autocommit en el bloque externo y usa *savepoints* en los anidados; tras un error capturado sin *savepoint*, la transacción queda marcada (`needs_rollback`) y Django lanza `TransactionManagementError`.
- `ATOMIC_REQUESTS` envuelve solo la vista y no admite vistas async.
- `select_for_update` exige transacción en PostgreSQL y SQLite lo ignora sin avisar; `SERIALIZABLE` obliga a reintentar.
- `CASCADE` y compañía se ejecutan en Python (`Collector`, con señales); `DB_CASCADE` (6.1) lo hace el motor: más rápido, sin señales y sin contar los hijos.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un receptor de <code>post_save</code> de <code>Producto</code> recalcula un total en otra tabla. Alguien optimiza una importación cambiando un bucle de <code>save()</code> por <code>bulk_create</code>. ¿Qué se rompe y qué opciones hay?</summary>

`bulk_create` no llama a `save()` ni envía `post_save` (lo dice su propio *docstring* en `query.py`), así que el total deja de actualizarse para los productos importados y nadie recibe un error. Opciones, de mejor a peor:

- Recalcular el total **después** de la importación con una consulta de agregación (capítulo 9), en la misma función. Explícito y barato.
- Sacar la lógica a una función de servicio que llamen el `save()` normal y la importación.
- Enviar la señal a mano por cada objeto: funciona, pero vuelve al coste de N llamadas y mantiene el flujo oculto.

</details>

<details class="ej" markdown="1">
<summary>2. Escribe <code>transferir(origen, destino, importe)</code> que mueva stock entre dos productos sin actualizaciones perdidas, que falle con <code>ValueError</code> si el origen no tiene suficiente y que no deje nada a medias.</summary>

Las dos escrituras van en un `atomic`; la del origen es un `update()` condicional que, si no toca ninguna fila, lanza la excepción y deshace el bloque:

```python
def transferir(origen, destino, importe):
    with transaction.atomic():
        if not Producto.objects.filter(nombre=origen, stock__gte=importe).update(stock=F("stock") - importe):
            raise ValueError(f"stock insuficiente en {origen}")
        Producto.objects.filter(nombre=destino).update(stock=F("stock") + importe)

transferir("lapiz", "regla", 5)
try:
    transferir("lapiz", "regla", 5)
except ValueError as e:
    print(e)  # => stock insuficiente en lapiz
print(list(Producto.objects.filter(nombre__in=["lapiz", "regla"]).order_by("nombre").values_list("stock", flat=True)))  # => [2, 8]
```

No hace falta `select_for_update`: cada `UPDATE` evalúa la condición sobre la fila al escribir. Va primero el origen, que es el que puede fallar.
</details>

<details class="ej" markdown="1">
<summary>3. Una vista crea un pedido y, en un receptor de <code>post_save</code>, encola una tarea que envía la factura leyendo el pedido de la base de datos. En producción, a veces el <em>worker</em> dice que el pedido no existe y a veces envía facturas de pedidos que luego fallaron. Explica las dos cosas y arréglalo.</summary>

El receptor se ejecuta dentro de la transacción de la vista, antes del `COMMIT`. Un *worker* rápido consulta el pedido cuando aún no es visible para otras conexiones («no existe»); y si la vista falla después, la transacción se deshace pero la tarea ya está en la cola.

El arreglo es encolar en `on_commit`, pasando solo el id (los argumentos de las tareas deben ser serializables, capítulo 23):

```py
def al_crear_pedido(sender, instance, created, **kwargs):
    if created:
        transaction.on_commit(lambda: enviar_factura.enqueue(pedido_id=instance.pk))
```

Con `rollback`, la función se descarta; con `COMMIT`, se ejecuta cuando el pedido ya es visible. Mejor aún, encola de forma explícita en la función que crea el pedido.
</details>
