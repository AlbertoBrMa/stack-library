# Modelos y metaclase

Escribes `class Producto(models.Model)` con tres campos y, sin hacer nada más, la clase tiene una tabla `tienda_producto`, una clave primaria `id` que no declaraste, un `Producto.objects` con decenas de métodos, una excepción `Producto.DoesNotExist` propia y un registro en `apps` que el admin y las migraciones consultan. Ninguna de esas cosas está en tu código: las fabrica la metaclase de Django en el momento en que Python ejecuta la sentencia `class`.

En este capítulo abres esa caja con `django/db/models/base.py`, `options.py`, `manager.py` y `fields/` delante. Vas a ver qué hace `ModelBase.__new__` paso a paso, qué guarda `_meta`, por qué los campos dejan de ser campos y se convierten en descriptores, cómo funciona el protocolo `contribute_to_class` que lo une todo y qué es de verdad un *manager*. Al final lo comparas con el mapeo declarativo de SQLAlchemy, que resuelve el mismo problema con otra filosofía. Las metaclases y los descriptores como mecanismo de Python los tienes en el capítulo 12 de *Python por dentro*; aquí se dan por sabidos.

## Arrancar Django dentro de un script

Todos los ejemplos del capítulo se ejecutan en un solo script, sin proyecto en disco: una app `tienda` falsa, ajustes en memoria y SQLite en `:memory:`. El arranque (`settings.configure()` y `django.setup()`) lo explica el capítulo 2.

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
    INSTALLED_APPS=["django.contrib.contenttypes", "django.contrib.auth", "tienda.apps.TiendaConfig"],
    DATABASES={"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}},
)
django.setup()

from django.db import connection, models
from django.test.utils import CaptureQueriesContext
```

## Qué ocurre al ejecutar `class Producto(models.Model)`

Una sentencia `class` es una llamada: Python ejecuta el cuerpo, junta los nombres en un diccionario y llama a la metaclase con `(nombre, bases, atributos)`. La metaclase de `Model` es `ModelBase` (`class Model(AltersData, metaclass=ModelBase)` en `base.py`), así que cada modelo que defines pasa por `ModelBase.__new__`.

```python
class Producto(models.Model):
    nombre = models.CharField(max_length=100)
    precio = models.DecimalField(max_digits=8, decimal_places=2)

    class Meta:
        app_label = "tienda"
        ordering = ["nombre"]

print(type(Producto).__name__)  # => ModelBase
print(type(Producto.__dict__["nombre"]).__name__)  # => DeferredAttribute
print(hasattr(Producto, "Meta"))  # => False
print(Producto.__doc__)  # => Producto(id, nombre, precio)
```

Tres sorpresas en cuatro líneas. En la clase final, `nombre` ya no es el `CharField` que escribiste, sino un `DeferredAttribute`. La clase interna `Meta` ha desaparecido. Y hay un campo `id` que no declaraste, que hasta sale en el *docstring* generado.

El recorrido de `ModelBase.__new__` (unas 300 líneas en la 6.1), resumido:

1. **Si ningún padre es un modelo, crea una clase normal.** Así se crea el propio `Model`.
2. **Separa los atributos.** Los que tienen un método `contribute_to_class` (campos, *managers*) se apartan; el resto (métodos, propiedades, constantes) va tal cual a `type.__new__`, que crea la clase **sin campos**.
3. **Saca `Meta`** (`attrs.pop("Meta", None)`), busca la app del módulo (`apps.get_containing_app_config`) y añade `_meta = Options(meta, app_label)`. Sin app ni `app_label`, falla aquí con `RuntimeError`.
4. **Crea las excepciones** propias: `DoesNotExist`, `MultipleObjectsReturned` y `NotUpdated` (la que lanza `save(force_update=True)` si no actualiza ninguna fila), que heredan de las del modelo padre si lo hay.
5. **Añade los atributos apartados** con `add_to_class`. Aquí cada campo se registra en `_meta` y se sustituye por su descriptor.
6. **Resuelve la herencia**: copia los campos de los padres abstractos, crea el `<padre>_ptr` de la herencia multitabla y configura los *proxies*.
7. **Llama a `_prepare()`**, que crea la clave primaria si falta, añade `objects` si no hay *managers* y envía la señal `class_prepared`. Por último, **registra el modelo** con `apps.register_model()`.

Comprueba lo que dejó cada paso:

```python
from django.apps import apps

print(Producto._meta.label, Producto._meta.db_table)  # => tienda.Producto tienda_producto
print([f.name for f in Producto._meta.get_fields()])  # => ['id', 'nombre', 'precio']
pk = Producto._meta.pk
print(type(pk).__name__, pk.auto_created)  # => BigAutoField True
print([c.__name__ for c in Producto.DoesNotExist.__mro__[:3]])  # => ['DoesNotExist', 'ObjectDoesNotExist', 'Exception']
print(apps.get_model("tienda", "producto") is Producto)  # => True
```

El `id` es un `BigAutoField` porque, desde la 6.0, es el valor por defecto de `DEFAULT_AUTO_FIELD`; `Options._get_default_pk_class()` mira antes el `default_auto_field` del `AppConfig`. Y que cada modelo tenga su `DoesNotExist` te permite escribir `except Producto.DoesNotExist` sin tragarte el de otra consulta del mismo `try`.

## `contribute_to_class`: el protocolo que lo une todo

Python tiene su propio gancho para que un atributo sepa dónde lo han colocado: `__set_name__` (capítulo 12 de *Python por dentro*). Django es anterior y usa uno más potente, `contribute_to_class(cls, name)`: no solo informa, sino que deja que el objeto **modifique la clase**. `ModelBase.add_to_class(name, value)` llama a `value.contribute_to_class(cls, name)` si el valor lo tiene y, si no, hace un simple `setattr`. Esto es `Field.contribute_to_class` en `fields/__init__.py`, resumido:

```py
def contribute_to_class(self, cls, name, private_only=False):
    self.set_attributes_from_name(name)   # name, attname, column, verbose_name
    self.model = cls
    cls._meta.add_field(self, private=private_only)
    if self.column:
        setattr(cls, self.attname, self.descriptor_class(self))
    if self.choices is not None:
        ...  # añade get_<campo>_display()
```

Ahí está la sustitución: el campo va a `_meta` y su lugar en la clase lo ocupa un descriptor (`descriptor_class`, por defecto `DeferredAttribute`), que lo guarda en `self.field`.

Cualquier objeto puede participar en el protocolo. Este añade al modelo un método que devuelve el valor de un campo en mayúsculas:

```python
class Mayusculas:
    def __init__(self, campo):
        self.campo = campo

    def contribute_to_class(self, cls, name):
        campo = self.campo
        setattr(cls, name, lambda obj: getattr(obj, campo).upper())

class Etiqueta(models.Model):
    texto = models.CharField(max_length=30)
    gritar = Mayusculas("texto")

    class Meta:
        app_label = "tienda"

print(Etiqueta(texto="oferta").gritar())  # => OFERTA
print(type(Etiqueta.__dict__["gritar"]).__name__)  # => function
```

Así funcionan, por dentro, `GenericForeignKey`, `OrderWrt` (el `_order` de `order_with_respect_to`), los *managers* y la propia `Options`. El filtro `_has_contribute_to_class` exige además que el valor **no sea una clase**, para no llamar al método sin instancia.

!!! nota "El orden de los campos no es el del diccionario"
    `Options.add_field` inserta cada campo con `bisect.insort`, ordenado por su `creation_counter`, un contador global que crece con cada `Field` creado. Y un campo heredado de un modelo abstracto se copia con `copy.deepcopy`: cada hijo necesita su propio objeto campo, con su propio `model`.

## `Options`: lo que sabe `_meta`

`_meta` es una instancia de `django.db.models.options.Options`, la fuente de verdad sobre el modelo para el ORM, las migraciones, el admin, los formularios y DRF. `Options.contribute_to_class` hace tres cosas:

- Calcula los valores por defecto: `object_name` (`Producto`), `model_name` (`producto`), `verbose_name` (`producto`) y `db_table` (`<app_label>_<model_name>`, truncado a la longitud máxima de nombre de la base de datos).
- Copia de tu `class Meta` solo los nombres de una lista cerrada, `DEFAULT_NAMES` (`ordering`, `db_table`, `indexes`, `constraints`, `abstract`, `proxy`, `managed`…).
- Si queda algún atributo que no está en esa lista, lanza `TypeError`.

Eso te salva de erratas:

```python
try:
    class Malo(models.Model):
        class Meta:
            app_label = "tienda"
            orderig = ["id"]
except TypeError as e:
    print(e)  # => 'class Meta' got invalid attribute(s): orderig
```

Las listas de campos de `_meta` (`fields`, `concrete_fields`, `related_objects`…) son `cached_property`, y cada `add_field` las borra con `_expire_cache()`. La API pública documentada es pequeña: `get_field()` y `get_fields()`, más atributos como `pk`, `db_table` o `label`. El resto es interno, aunque mucho código de terceros lo usa.

```python
f = Producto._meta.get_field("precio")
print(type(f).__name__, f.max_digits, f.column, f.model is Producto)  # => DecimalField 8 precio True
print(Producto._meta.ordering)  # => ['nombre']
```

## Campos como descriptores: `DeferredAttribute`

Ya sabes que, en la clase, `Producto.nombre` es un `DeferredAttribute`. Mira dónde está el **valor** en una instancia:

```python
p = Producto(nombre="Té verde", precio="3.50")
print({k: v for k, v in vars(p).items() if k != "_state"})  # => {'id': None, 'nombre': 'Té verde', 'precio': '3.50'}
print(p._state.adding, p._state.db)  # => True None
```

Los valores viven en el `__dict__` de la instancia. `DeferredAttribute` define `__get__` pero **no** `__set__`: es un descriptor *de no-datos*, así que el `__dict__` gana y leer `p.nombre` ni siquiera pasa por él. Solo actúa cuando la clave **falta**. Es una decisión de rendimiento: leer un campo cargado cuesta lo mismo que leer cualquier atributo.

Fíjate en que `precio` sigue siendo la cadena `'3.50'`. Al contrario que Pydantic (capítulo 3 de *SQLAlchemy y Pydantic*), Django no convierte ni valida al asignar: convierte al guardar (`get_db_prep_value`) y valida solo con `full_clean()`, que `save()` no llama. El objeto en memoria no tiene por qué tener los tipos que tendrá al releerlo.

La clave falta cuando cargas la fila con `only()` o `defer()`. Entonces entra `DeferredAttribute.__get__`:

```python
with connection.schema_editor() as editor:
    editor.create_model(Producto)

Producto.objects.create(nombre="Té verde", precio="3.50")
p = Producto.objects.only("nombre").get(nombre="Té verde")
print(p.get_deferred_fields())  # => {'precio'}

with CaptureQueriesContext(connection) as ctx:
    print(p.precio)  # => 3.50
print(len(ctx.captured_queries))  # => 1
print(ctx.captured_queries[0]["sql"])  # => SELECT "tienda_producto"."id", "tienda_producto"."precio" FROM "tienda_producto" WHERE "tienda_producto"."id" = 1 LIMIT 21
```

El descriptor vio que `precio` no estaba en el `__dict__` y delegó en `instance._state.fetch_mode.fetch(self, instance)`. Con el modo por defecto, `FETCH_ONE`, eso acaba en `fetch_one`, que llama a `refresh_from_db(fields=["precio"])`: una consulta para un solo campo de un solo objeto. Si lo haces en un bucle de cien objetos, son cien consultas. Los *fetch modes* de la 6.1 (`FETCH_PEERS`, `FETCH_RAISE`) cambian justo esta línea, y los verás en el capítulo 10.

Ahora sí es un `Decimal`: lo que vuelve de la base de datos pasa por los conversores del *backend*. Si borras la clave a mano (`del p.nombre`), el descriptor vuelve a actuar en el siguiente acceso.

### Cómo se construye una instancia desde una fila

El ORM no llama a `Producto(**kwargs)`, sino a `Model.from_db(db, field_names, values)`: rellena con el centinela `DEFERRED` los campos no pedidos, llama a `cls(*values)` en orden posicional (más rápido) y marca `_state.adding = False` y `_state.db`. `Model.__init__` no escribe los `DEFERRED` en el `__dict__`, y ese hueco es lo que detecta el descriptor. `_state` (un `ModelState`) es el pequeño estado que Django guarda en cada objeto: base de datos de origen, si es nuevo y, en la 6.1, su *fetch mode* y sus "compañeros" del mismo QuerySet.

## Relaciones: `ForwardManyToOneDescriptor`

Una `ForeignKey` coloca **dos** atributos en la clase: el descriptor de la relación con el nombre del campo (`cliente`) y un `ForeignKeyDeferredAttribute` con el `attname` (`cliente_id`), que guarda la clave en bruto.

```python
class Cliente(models.Model):
    nombre = models.CharField(max_length=100)

    class Meta:
        app_label = "tienda"

class Pedido(models.Model):
    cliente = models.ForeignKey("Cliente", on_delete=models.CASCADE)
    cantidad = models.PositiveIntegerField(default=1)

    class Meta:
        app_label = "tienda"

print(type(Pedido.__dict__["cliente"]).__name__)  # => ForwardManyToOneDescriptor
print(type(Pedido.__dict__["cliente_id"]).__name__)  # => ForeignKeyDeferredAttribute
print(type(Cliente.__dict__["pedido_set"]).__name__)  # => ReverseManyToOneDescriptor
```

Escribiste `"Cliente"` como cadena: una relación puede apuntar a un modelo que aún no existe (más abajo, en otra app o `"self"`). `RelatedField.contribute_to_class` la programa con `lazy_related_operation`, que encola una función en el registro de apps para cuando ambos modelos estén registrados. Entonces la cadena se sustituye por la clase y `contribute_to_related_class` coloca en `Cliente` el descriptor inverso `pedido_set`. Por eso un modelo gana atributos que no declaró.

Al contrario que `DeferredAttribute`, `ForwardManyToOneDescriptor` tiene `__set__`: es un descriptor **de datos** y siempre gana al `__dict__`. Lo necesita porque asignar `pedido.cliente = ana` tiene que hacer más cosas: comprobar el tipo, copiar `ana.pk` en `cliente_id` y guardar `ana` en la caché.

```python
with connection.schema_editor() as editor:
    editor.create_model(Cliente)
    editor.create_model(Pedido)

ana = Cliente.objects.create(nombre="Ana")
bea = Cliente.objects.create(nombre="Bea")
Pedido.objects.create(cliente=ana, cantidad=2)

ped = Pedido.objects.get()
with CaptureQueriesContext(connection) as ctx:
    print(ped.cliente_id)  # => 1
    print(ped.cliente.nombre)  # => Ana
    print(ped.cliente.nombre)  # => Ana
print(len(ctx.captured_queries))  # => 1
print(ctx.captured_queries[0]["sql"])  # => SELECT "tienda_cliente"."id", "tienda_cliente"."nombre" FROM "tienda_cliente" WHERE "tienda_cliente"."id" = 1 LIMIT 21
print(ped._state.fields_cache)  # => {'cliente': <Cliente: Cliente object (1)>}
```

Leer `cliente_id` no cuesta nada: es una columna de la propia fila. El primer `ped.cliente` lanza un `SELECT`; el segundo sale de la caché, que vive en `ped._state.fields_cache` con el nombre del campo como clave (lo gestiona `FieldCacheMixin`). Por eso, en código que solo necesita el id (para un filtro, una URL o una respuesta JSON), `pedido.cliente_id` es mejor que `pedido.cliente.id`: el segundo puede costar una consulta.

La caché tiene que invalidarse cuando cambia la clave. De eso se encarga el `__set__` de `ForeignKeyDeferredAttribute`, que borra la entrada si el valor nuevo es distinto:

```python
ped.cliente_id = bea.pk
print("cliente" in ped._state.fields_cache)  # => False
print(ped.cliente.nombre)  # => Bea

try:
    ped.cliente = "Ana"
except ValueError as e:
    print(e)  # => Cannot assign "'Ana'": "Pedido.cliente" must be a "Cliente" instance.
```

!!! nota "Detalle de implementación"
    `fields_cache`, `_state.fetch_mode`, `ForeignKeyDeferredAttribute` o `lazy_related_operation` son internos de Django 6.1 y pueden cambiar sin aviso. La garantía documentada es el comportamiento: el objeto relacionado se carga la primera vez y se reutiliza, y `<campo>_id` da la clave sin consulta.

## Managers: la puerta de entrada a las consultas

En la clase, `Producto.objects` es un `ManagerDescriptor`; el *manager* de verdad está en `_meta.managers`. El descriptor existe para impedir que lo uses desde una instancia, porque las consultas son operaciones sobre la **tabla**, no sobre una fila:

```python
print(type(Producto.__dict__["objects"]).__name__)  # => ManagerDescriptor
try:
    p.objects
except AttributeError as e:
    print(e)  # => Manager isn't accessible via Producto instances
```

¿Y de dónde salen `filter`, `get` y el resto? Mira la jerarquía:

```python
print([c.__name__ for c in type(Producto.objects).__mro__])  # => ['Manager', 'BaseManagerFromQuerySet', 'BaseManager', 'object']
```

En `manager.py`, `Manager` es `class Manager(BaseManager.from_queryset(QuerySet))`. `from_queryset` crea una clase al vuelo con `type(...)`, y `_get_queryset_methods` le añade, por cada método público de `QuerySet`, uno que hace `getattr(self.get_queryset(), nombre)(*args, **kwargs)`. Así, `Producto.objects.filter(...)` es `Producto.objects.get_queryset().filter(...)`, con un QuerySet nuevo en cada llamada: el *manager* es una fábrica de QuerySets, sin estado. Los métodos con `queryset_only = True` no se copian; por eso no existe `Producto.objects.delete()`, que borraría la tabla entera.

Para añadir consultas propias, lo recomendable es escribirlas en un `QuerySet` y convertirlo con `as_manager()`, porque así se encadenan:

```python
from decimal import Decimal

class ProductoQuerySet(models.QuerySet):
    def baratos(self):
        return self.filter(precio__lt=Decimal("5"))

    def con_nombre(self, texto):
        return self.filter(nombre__icontains=texto)

class Articulo(models.Model):
    nombre = models.CharField(max_length=100)
    precio = models.DecimalField(max_digits=8, decimal_places=2)
    activo = models.BooleanField(default=True)

    objects = ProductoQuerySet.as_manager()

    class Meta:
        app_label = "tienda"

with connection.schema_editor() as editor:
    editor.create_model(Articulo)

Articulo.objects.create(nombre="Té verde", precio="3.50")
Articulo.objects.create(nombre="Té negro", precio="7.00")
Articulo.objects.create(nombre="Café", precio="2.00", activo=False)

print(Articulo.objects.baratos().con_nombre("té").count())  # => 1
print(type(Articulo.objects).__name__)  # => ManagerFromProductoQuerySet
```

La otra vía es sobrescribir `get_queryset()` para cambiar lo que devuelve **todo**, y aquí hay una trampa. Un modelo distingue dos *managers*:

- `_default_manager`: el primero que declaras (o el de `Meta.default_manager_name`). Lo usan el admin, `dumpdata`, los formularios y los *serializers*.
- `_base_manager`: un `Manager` sin filtros, salvo que pongas `Meta.base_manager_name`. Lo usa Django para **acceder a relaciones** (`ForwardManyToOneDescriptor.get_queryset`) y en `refresh_from_db`.

```python
class ActivosManager(models.Manager):
    def get_queryset(self):
        return super().get_queryset().filter(activo=True)

class Oferta(models.Model):
    articulo = models.ForeignKey(Articulo, on_delete=models.CASCADE)

    class Meta:
        app_label = "tienda"

Articulo.add_to_class("activos", ActivosManager())  # lo mismo que hace la metaclase

with connection.schema_editor() as editor:
    editor.create_model(Oferta)

cafe = Articulo.objects.get(nombre="Café")
Oferta.objects.create(articulo=cafe)

print(Articulo.activos.count(), Articulo.objects.count())  # => 2 3
print(Oferta.objects.get().articulo.nombre)  # => Café
```

El café está inactivo y `Articulo.activos` no lo ve, pero `oferta.articulo` sí lo devuelve. Es deliberado: si no, una clave ajena válida daría `DoesNotExist`. La consecuencia es que un *manager* que filtra (borrado lógico, multi-inquilino) **no es una barrera de seguridad**.

## Comparación con el mapeo declarativo de SQLAlchemy

En *SQLAlchemy y Pydantic* (capítulo 14) viste cómo `DeclarativeBase` mapea una clase con `Mapped[...]`. El problema es el mismo; el mecanismo se parece y la filosofía no.

| | Django | SQLAlchemy 2.x |
|---|---|---|
| Gancho de creación | metaclase `ModelBase` | `__init_subclass__` de `DeclarativeBase` |
| Metadatos | `Modelo._meta` (`Options`) | `Modelo.__mapper__` y `__table__` |
| Atributo en la clase | `DeferredAttribute` (no sirve para consultas) | `InstrumentedAttribute` (construye expresiones) |
| Atributo en la instancia | valor en `__dict__`, sin seguimiento | valor en `__dict__` y cambios en `InstanceState` |
| Patrón | *active record*: `obj.save()` | *data mapper* con unidad de trabajo: `session.add()` y `commit()` |
| Identidad | ninguna: dos consultas, dos objetos | mapa de identidad: una fila, un objeto por sesión |

En SQLAlchemy, `Cliente.nombre == "Ana"` es una expresión SQL; en Django, `Producto.nombre` es solo el descriptor, así que las consultas se escriben con cadenas (`nombre__icontains="té"`) y `F("nombre")` (capítulos 8 y 9). Ganas brevedad y pierdes ayuda del editor y del comprobador de tipos.

La última fila es la que más bugs produce cuando vienes de SQLAlchemy:

```python
a = Articulo.objects.get(nombre="Té verde")
b = Articulo.objects.get(nombre="Té verde")
print(a is b, a == b)  # => False True
a.precio = Decimal("4.00")
print(b.precio)  # => 3.50
```

Sin mapa de identidad, cada consulta crea objetos nuevos y `==` solo compara clase concreta y clave primaria (`Model.__eq__`). Si dos partes de una petición cargan "el mismo" pedido, lo modifican y lo guardan, gana la última, y `save()` escribe **todas** las columnas salvo que pases `update_fields`. Sin unidad de trabajo, cada `save()` es un `INSERT` o `UPDATE` inmediato. El capítulo 11 trata cómo protegerte con `update_fields`, `F()` y `select_for_update`.

## Qué mirar al revisar modelos (también los generados por IA)

Con lo que sabes ya de la metaclase, estos patrones saltan a la vista:

- **`self.objects` o `instancia.objects`** dentro de un método: falla siempre con `AttributeError`. Lo correcto es `type(self).objects` o `self.__class__._default_manager`.
- **Un *manager* que filtra usado como control de acceso.** Las relaciones usan `_base_manager` y se lo saltan.
- **`pedido.cliente.id` en un bucle**, cuando basta `pedido.cliente_id`: una consulta por iteración sin necesidad.
- **Confiar en el tipo de un campo recién asignado.** `Producto(precio="3.50").precio` es una cadena hasta que se guarda y se vuelve a leer; validar es `full_clean()`, no `save()`.
- **Opciones de `Meta` escritas fuera de `Meta`** (`ordering = [...]` en el cuerpo del modelo): se aceptan en silencio y no hacen nada.

## Resumen

- `class Modelo(models.Model)` llama a `ModelBase.__new__`, que crea la clase sin campos, le añade `_meta` y las excepciones propias y luego incorpora los campos uno a uno.
- Todo lo que tenga `contribute_to_class` (campos, *managers*, `Options`) se incorpora con `add_to_class`, que deja que el objeto modifique la clase; el resto pasa a `type.__new__` y recibe `__set_name__` como siempre.
- `_meta` (`Options`) es la fuente de verdad del modelo. Sus listas de campos son `cached_property` que se invalidan con `_expire_cache()`. Solo `get_field()` y `get_fields()` son API pública estable.
- `DeferredAttribute` es un descriptor de no-datos: el valor vive en el `__dict__` y el descriptor solo actúa cuando falta (campos diferidos), con una consulta según el *fetch mode*.
- Una `ForeignKey` coloca un descriptor de datos (`cliente`) y la columna en bruto (`cliente_id`). El objeto relacionado se cachea en `_state.fields_cache` y se invalida al cambiar la clave.
- Un *manager* es una fábrica de QuerySets: sus métodos se copian de `QuerySet` con `from_queryset`. Las relaciones usan `_base_manager`, así que un *manager* que filtra no protege nada.
- Frente a SQLAlchemy: *active record* sin sesión, sin mapa de identidad y sin unidad de trabajo; los atributos de clase no construyen expresiones.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué <code>DeferredAttribute</code> no define <code>__set__</code> y <code>ForwardManyToOneDescriptor</code> sí?</summary>

Un descriptor sin `__set__` (de no-datos) cede ante el `__dict__` de la instancia: si la clave está, Python devuelve el valor sin llamar al descriptor. Para un campo simple es lo ideal: leer un valor cargado cuesta lo mismo que leer un atributo normal, y asignar es escribir en el `__dict__`, sin lógica. El descriptor solo actúa cuando el valor falta, que es justo el caso del campo diferido.

`ForwardManyToOneDescriptor` necesita intervenir **siempre**, también al asignar: comprobar que el valor es una instancia del modelo correcto, copiar su clave primaria en `cliente_id`, decidir la base de datos con el *router* y guardar el objeto en `_state.fields_cache`. Y al leer necesita mirar la caché, que no está en el `__dict__` con ese nombre. Por eso es un descriptor de datos: `__set__` le da prioridad sobre el `__dict__` en las dos direcciones.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe un objeto <code>Contador</code> que, colocado en un modelo con <code>contribute_to_class</code>, añada un método de clase <code>total()</code> que devuelva <code>count()</code> del manager por defecto.</summary>

El objeto recibe la clase y el nombre, y coloca en la clase un `classmethod`. Usa `cls._default_manager` en lugar de `objects` para no depender del nombre del *manager*:

```python
class Contador:
    def contribute_to_class(self, cls, name):
        setattr(cls, name, classmethod(lambda klass: klass._default_manager.count()))

class Nota(models.Model):
    texto = models.CharField(max_length=50)
    total = Contador()

    class Meta:
        app_label = "tienda"

with connection.schema_editor() as editor:
    editor.create_model(Nota)

Nota.objects.create(texto="a")
Nota.objects.create(texto="b")
print(Nota.total())  # => 2
```

`ModelBase.__new__` aparta `total` y llama a su `contribute_to_class` antes de `_prepare()`, cuando `objects` aún no existe. No importa: la lambda busca el *manager* al llamarse, no al definirse.
</details>

<details class="ej" markdown="1">
<summary>3. En una app multi-inquilino, alguien propone un <code>TenantManager</code> como <em>manager</em> por defecto que filtra por el inquilino actual "para que nunca se filtren datos". ¿Qué le contestas?</summary>

Que ayuda a no olvidar el filtro, pero no es una garantía. El acceso a relaciones hacia delante (`factura.cliente`) y `refresh_from_db()` usan `_base_manager`, sin filtro salvo `Meta.base_manager_name`; cualquiera puede usar otro *manager* o SQL en bruto; y si el inquilino se guarda en una `ContextVar` que no está fijada (tareas, comandos, tests), el filtro se comporta de forma imprevisible.

Trátalo como una comodidad: comprueba el inquilino en vistas o permisos (en DRF, permisos por objeto, capítulo 20), escribe tests que intenten leer datos de otro inquilino y, si el riesgo lo justifica, usa la seguridad a nivel de fila (RLS) de PostgreSQL, que se aplica a cualquier consulta.
</details>
