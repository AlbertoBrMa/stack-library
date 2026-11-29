# La Session: unidad de trabajo y mapa de identidad

En *FastAPI por dentro* (capítulo 23) usaste la `Session` como una caja: una por petición, `add`, `commit`, cerrar. Funciona hasta que algo no cuadra: un `SELECT` que escribe antes de tiempo, un `DetachedInstanceError` al serializar la respuesta, un `refresh` que se come un cambio o una consulta que devuelve datos viejos.

Todo eso sale de dos patrones clásicos. La **unidad de trabajo** (*unit of work*) acumula los cambios y los escribe juntos, en el orden correcto, en el *flush*. El **mapa de identidad** (*identity map*) garantiza que, dentro de una sesión, cada fila sea un único objeto Python. Los vas a ver con `orm/session.py`, `unitofwork.py` e `identity.py` delante, junto con lo que los une: los estados de un objeto, el *autoflush* (incondicional en la 2.1) y la expiración.

## Los cinco estados de un objeto

Un objeto mapeado está siempre en uno de cinco estados, y casi todo el comportamiento de la sesión depende de cuál. Viven en el `InstanceState` del capítulo 14 y se consultan con `inspect(obj)`. Son propiedades calculadas a partir de dos datos: la *identity key* (`key`, que no es `None` cuando el objeto tiene fila en la base de datos) y si está asociado a una sesión (`_attached`, que mira `session_id`):

| Estado | `key` | ¿En una sesión? | Significado |
|---|---|---|---|
| *transient* | `None` | no | objeto nuevo, la sesión no lo conoce |
| *pending* | `None` | sí | añadido con `add`, aún sin `INSERT` |
| *persistent* | sí | sí | tiene fila y está en el mapa de identidad |
| *deleted* | sí | sí | borrado en un *flush*, pendiente de `commit` |
| *detached* | sí | no | tuvo fila, pero la sesión se cerró o lo soltó |

Míralos pasar:

```python
from sqlalchemy import create_engine, event, inspect, select, text
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

class Base(DeclarativeBase):
    pass

class Cliente(Base):
    __tablename__ = "clientes"
    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str]
    saldo: Mapped[int] = mapped_column(default=0)

engine = create_engine("sqlite:///capitulo15.db")  # fichero: conexiones independientes
Base.metadata.create_all(engine)

sql = []

@event.listens_for(engine, "before_cursor_execute")
def capturar(conn, cursor, statement, params, context, executemany):
    sql.append(" ".join(statement.split()))

def estado(obj):
    st = inspect(obj)
    for nombre in ("transient", "pending", "persistent", "deleted", "detached"):
        if getattr(st, nombre):
            return nombre

s = Session(engine)
c = Cliente(nombre="Ana")
print(estado(c))  # => transient
s.add(c)
print(estado(c), c.id)  # => pending None
s.flush()
print(estado(c), c.id)  # => persistent 1
s.delete(c)
print(estado(c))  # => persistent
s.flush()
print(estado(c))  # => deleted
s.commit()
print(estado(c))  # => detached
s.close()
```

Dos cosas que no son obvias. `s.delete(c)` no cambia el estado: solo apunta el objeto en `session._deleted`; el estado *deleted* llega con el *flush* que emite el `DELETE`. Y *deleted* es un estado de tránsito: tras el `commit`, el objeto pasa a *detached*; si en su lugar haces `rollback`, vuelve a *persistent*, porque la fila sigue ahí.

Por dentro, la sesión los guarda en `_new` y `_deleted` (con referencias fuertes) y en `identity_map`; `session.new`, `session.dirty` y `session.deleted` son vistas de esas estructuras.

## El mapa de identidad

Dentro de una sesión, una fila es **un solo objeto**. La clave es la *identity key*, `(clase, (clave primaria,), token)`, y el mapa es un `_WeakInstanceDict` (en `orm/identity.py`) que asocia cada clave con el `InstanceState`:

```python
with Session(engine) as s:
    s.add_all([Cliente(nombre="Ana", saldo=10), Cliente(nombre="Bea", saldo=20)])
    s.commit()

with Session(engine) as s:
    sql.clear()
    a = s.get(Cliente, 1)
    a2 = s.get(Cliente, 1)
    print(a is a2, len(sql))  # => True 1
    a3 = s.scalars(select(Cliente).where(Cliente.nombre == "Ana")).one()
    print(a is a3, len(sql))  # => True 2
    print(list(s.identity_map.keys()))  # => [(<class '__main__.Cliente'>, (1,), None)]
```

`Session.get` mira primero el mapa (`_identity_lookup`): si el objeto está y no ha expirado, lo devuelve **sin SQL**. Eso incluye las opciones de carga: `s.get(Autor, 1, options=[selectinload(Autor.libros)])` sobre un objeto que ya está en el mapa no carga la relación; un `select()` con las mismas opciones, sí (lo verás en el ejercicio 3 del capítulo 20). Una consulta, en cambio, siempre va a la base de datos, porque la sesión no puede saber qué filas cumplen el `WHERE` sin preguntar. Pero al construir los resultados, el cargador (`loading.py`) busca cada fila en el mapa y, si el objeto ya existe, **devuelve ese objeto sin tocar sus atributos**. Eso tiene una consecuencia que sorprende:

```python
with Session(engine) as s:
    a = s.get(Cliente, 1)
    with engine.begin() as otra:  # otra conexión cambia la fila
        otra.execute(text("UPDATE clientes SET saldo = 99 WHERE id = 1"))
    a = s.scalars(select(Cliente).where(Cliente.id == 1)).one()
    print(a.saldo)  # => 10
    opciones = {"populate_existing": True}
    a = s.scalars(select(Cliente).where(Cliente.id == 1).execution_options(**opciones)).one()
    print(a.saldo)  # => 99
```

La consulta trajo el 99, pero el objeto siguió diciendo 10. No es un descuido: si el objeto tuviera cambios sin guardar, sobrescribirlo con la fila los borraría en silencio. La regla es que **la sesión confía en lo que ya tiene** hasta que lo expiras (lo verás en una sección propia) o pides `populate_existing`. Esto importa sobre todo con bloqueos: en el capítulo 16 verás que un `SELECT ... FOR UPDATE` sobre un objeto ya cargado devuelve el objeto viejo si no lo combinas con `populate_existing`.

El mapa es **débil**: guarda referencias débiles a los objetos sin cambios, de modo que, si tu código deja de usarlos, el recolector los libera y salen del mapa. Los objetos modificados, en cambio, se guardan con una referencia fuerte (`_strong_obj`, que pone `InstanceState._modified_event`) hasta el *flush*, para que los cambios no se pierdan:

```python
import gc

with Session(engine) as s:
    s.get(Cliente, 1)  # no guardamos la referencia
    gc.collect()
    print(len(s.identity_map))  # => 0
    b = s.get(Cliente, 2)
    b.saldo = 0
    del b
    gc.collect()
    print(len(s.identity_map), len(s.dirty))  # => 1 1
    s.commit()
    gc.collect()
    print(len(s.identity_map))  # => 0
```

Por eso una sesión que recorre un millón de filas sin modificarlas no acumula un millón de objetos, siempre que no los guardes tú en una lista. El mapa no es una caché entre peticiones: muere con la sesión, y una sesión por petición (capítulo 23 de *FastAPI por dentro*) significa un mapa por petición.

Por la misma razón, una sesión es de **un solo hilo** (o una sola petición, o una sola tarea de asyncio). El mapa de identidad, la lista de objetos sucios y la transacción en curso son estructuras normales de Python sin ningún cerrojo: dos hilos que hacen `add` y `flush` sobre la misma sesión pueden ordenar mal el SQL, perder cambios o intercalar sentencias en la misma conexión. La documentación de SQLAlchemy lo dice sin rodeos: la `Session` no es segura entre hilos. Lo que sí se comparte es el `sessionmaker` y el engine; cada hilo o petición abre su propia sesión.

## El *flush*: de los cambios al SQL

El *flush* convierte lo apuntado en SQL. Es `Session._flush`, y su esquema es este:

1. Junta los estados: `_new` (*pending*), los modificados del mapa (`_dirty_states`) y `_deleted`. Si no hay nada, termina sin tocar la base de datos.
2. Lanza el evento `before_flush` (puedes añadir o cambiar objetos ahí) y vuelve a calcular los modificados.
3. Crea un `UOWTransaction` (en `orm/unitofwork.py`) y registra cada estado con `register_object`, marcando si es un borrado.
4. Abre una **subtransacción** sobre la transacción de la sesión y ejecuta `flush_context.execute()`.
5. Si todo va bien, `finalize_flush_changes` pasa los nuevos a *persistent* y los borrados a *deleted*, y limpia la historia de los atributos (`_commit_all_states`). Si algo falla, deshace la subtransacción y relanza la excepción.

El paso interesante es el 4. `execute` no recorre los objetos de uno en uno: genera **acciones** por mapper y las ordena con un **orden topológico** (`sqlalchemy.util.topological.sort`) según sus dependencias. Hay `_SaveUpdateAll(mapper)` (todos los INSERT/UPDATE de una clase), `_DeleteAll(mapper)` y `_ProcessAll(...)` para cada relación, que copia claves foráneas de padres a hijos. Las dependencias salen de dos reglas:

- **Dentro de un mapper**, guardar va antes que borrar (`_per_mapper_flush_actions` añade la arista `(saves, deletes)`).
- **Entre mappers**, las relaciones dicen quién depende de quién: el padre se inserta antes que el hijo (el hijo necesita su clave primaria) y el hijo se borra antes que el padre (por la clave foránea).

```python
from sqlalchemy import ForeignKey
from sqlalchemy.orm import relationship

class Autor(Base):
    __tablename__ = "autores"
    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str]
    libros: Mapped[list["Libro"]] = relationship(back_populates="autor")

class Libro(Base):
    __tablename__ = "libros"
    id: Mapped[int] = mapped_column(primary_key=True)
    titulo: Mapped[str]
    autor_id: Mapped[int] = mapped_column(ForeignKey("autores.id"))
    autor: Mapped[Autor] = relationship(back_populates="libros")

Base.metadata.create_all(engine)

with Session(engine) as s:
    autora = Autor(nombre="Le Guin")
    terramar = Libro(titulo="Terramar", autor=autora)
    s.add(terramar)  # solo el libro: la autora entra en cascada
    sql.clear()
    s.flush()
    print(sql)  # => ['INSERT INTO autores (nombre) VALUES (?)', 'INSERT INTO libros (titulo, autor_id) VALUES (?, ?)']
    autora.nombre = "Ursula K. Le Guin"
    s.add(Libro(titulo="Los desposeídos", autor=autora))
    s.delete(terramar)
    sql.clear()
    s.flush()
    print([x.split()[0] for x in sql])  # => ['UPDATE', 'INSERT', 'DELETE']
```

Añadiste primero el libro, pero el SQL inserta primero la autora: el orden no es el de tus llamadas, sino el del grafo. En el segundo *flush*, el `UPDATE` de `autores` y el `INSERT` de `libros` (guardados) van antes que el `DELETE` (borrados). Si inspeccionas las acciones ordenadas con un evento `after_flush`, en mis pruebas con la 2.1.9 salen así (las clases con `_` son internas y pueden cambiar):

```text
_SaveUpdateAll(Mapper[Autor(autores)])
_ProcessAll(_OneToManyDP(Autor.libros), isdelete=True)
_ProcessAll(_ManyToOneDP(Libro.autor), isdelete=True)
_ProcessAll(_OneToManyDP(Autor.libros), isdelete=False)
_ProcessAll(_ManyToOneDP(Libro.autor), isdelete=False)
_SaveUpdateAll(Mapper[Libro(libros)])
_DeleteAll(Mapper[Libro(libros)])
_DeleteAll(Mapper[Autor(autores)])
```

Dentro de cada `_SaveUpdateAll`, `persistence._sort_states` ordena los objetos: los nuevos por orden de `add` (`insert_order`) y los existentes por clave primaria, un orden estable que reduce interbloqueos (capítulo 16). Si hay un ciclo (una tabla que se apunta a sí misma, por ejemplo), `find_cycles` lo detecta y parte esas acciones en acciones por objeto (`_SaveUpdateState`). Más en el capítulo 17.

Y si un `INSERT` del paso 4 falla (una restricción `UNIQUE`, por ejemplo), se deshace **toda** la transacción, no solo el *flush*, y la sesión lanza `PendingRollbackError` hasta que llames a `rollback()`. El capítulo 16 cuenta por qué y cómo aislar un fallo con un *savepoint*.

## Autoflush: incondicional en la 2.1

Si el *flush* esperara al `commit`, una consulta en la misma transacción no vería tus cambios: añades un cliente, los cuentas y sale uno menos. Por eso la sesión hace *autoflush* antes de ejecutar una consulta (`Session._autoflush`, si `autoflush` es `True`, que es lo normal, y no hay otro *flush* en marcha).

Lo que cambió en la 2.1 es **cuándo**. En la 2.0, la sesión decidía si la sentencia era «del ORM» y solo entonces hacía *autoflush*; un `session.execute(text(...))` o un `select` de Core sobre una `Table` podían no verlo. En la 2.1 el *autoflush* es **incondicional** (issue #9809): en `_execute_internal`, si la sentencia no es del ORM, se llama a `self._autoflush()` igualmente. Compruébalo:

```python
with Session(engine) as s:
    s.add(Cliente(nombre="Carla"))
    sql.clear()
    n = s.scalar(text("SELECT count(*) FROM clientes"))
    print(n, [x.split()[0] for x in sql])  # => 3 ['INSERT', 'SELECT']
    s.rollback()

with Session(engine) as s:
    s.add(Cliente(nombre="Carla"))
    sql.clear()
    n = s.connection().execute(text("SELECT count(*) FROM clientes")).scalar()
    print(n, [x.split()[0] for x in sql])  # => 2 ['SELECT']
    s.rollback()
```

Por la sesión, el `text()` vio a Carla, porque antes del `SELECT` hubo un `INSERT`. Por `s.connection()`, que te da la `Connection` de Core de la transacción, no hay *autoflush*: la sesión no interviene y el recuento no la incluye.

El *autoflush* tiene un lado molesto: escribe en la base de datos en momentos que no ves. El caso típico es construir un objeto en varios pasos y, a mitad, hacer una consulta para rellenar un campo:

```python
from sqlalchemy.exc import IntegrityError

with Session(engine) as s:
    nuevo = Cliente()          # aún sin nombre (NOT NULL)
    s.add(nuevo)
    try:
        maximo = s.scalar(select(Cliente.saldo).order_by(Cliente.saldo.desc()))
    except IntegrityError as e:
        print(type(e.orig).__name__, "consider using a session.no_autoflush" in str(e))  # => IntegrityError True
    s.rollback()

with Session(engine) as s:
    nuevo = Cliente()
    s.add(nuevo)
    with s.no_autoflush:
        maximo = s.scalar(select(Cliente.saldo).order_by(Cliente.saldo.desc()))
    nuevo.nombre = "Dani"
    nuevo.saldo = maximo + 1
    s.commit()
    print(nuevo.saldo)  # => 100
```

La consulta disparó un *flush* de un objeto a medias y la restricción `NOT NULL` saltó. El propio mensaje de error lo dice: `_autoflush` añade la nota «consider using a session.no_autoflush block». `no_autoflush` es un gestor de contexto que pone `autoflush = False` y lo restaura al salir. La alternativa, a menudo mejor, es hacer las consultas **antes** de `add`: un objeto *transient* no se vacía en ningún *flush*.

Con la 2.1 hay un caso nuevo que revisar al migrar: código que ejecutaba SQL de Core o `text()` por la sesión *contando* con que no hubiera *autoflush*. Ahora lo hay, y puede adelantar errores de integridad o cambiar resultados.

## Expiración: `expire_on_commit`, `expire` y `refresh`

Tras un `commit`, otras transacciones pueden cambiar las filas que tenías cargadas. Para no servirte datos viejos, `commit()` **expira** por defecto todos los objetos de la sesión (`expire_on_commit=True`): vacía sus `__dict__` y apunta los atributos en `expired_attributes`. El siguiente acceso lanza un `SELECT`:

```python
with Session(engine) as s:
    bea = s.get(Cliente, 2)
    s.commit()
    print(sorted(bea.__dict__))  # => ['_sa_instance_state']
    sql.clear()
    print(bea.nombre, len(sql))  # => Bea 1
```

El mecanismo es el de los descriptores del capítulo 14: `nombre` no está en `__dict__`, así que `InstrumentedAttribute.__get__` llama a `impl.get`, que encuentra el atributo en `expired_attributes` y llama al cargador de atributos expirados (`load_scalar_attributes`). Ese cargador trae **todos** los atributos expirados del objeto en un solo `SELECT`, no uno por atributo.

Ese `SELECT` necesita una sesión. Si el objeto ya está *detached*, no hay a quién pedírselo:

```python
from sqlalchemy.orm.exc import DetachedInstanceError

with Session(engine) as s:
    dani = s.scalars(select(Cliente).where(Cliente.nombre == "Dani")).one()
    s.commit()
try:
    dani.nombre
except DetachedInstanceError as e:
    print("is not bound to a Session" in str(e))  # => True
```

Es el error clásico de FastAPI: el endpoint hace `commit`, la dependencia cierra la sesión y la serialización de la respuesta lee atributos expirados de un objeto *detached*. Hay tres salidas, y conviene elegir a propósito:

- **Convertir a DTO antes de cerrar**: validar el objeto con un modelo Pydantic (capítulo 24) dentro de la sesión. Es lo más robusto.
- **`refresh(obj)` tras el `commit`**, con la sesión aún abierta: recarga los atributos con un `SELECT` explícito.
- **`expire_on_commit=False`** en el `sessionmaker`: los objetos conservan sus valores tras el `commit`. Es razonable con una sesión por petición, pero aceptas que son los valores que tenía Python: lo que cambie un *trigger* no estará.

`expire` y `refresh` son las versiones manuales. `s.expire(obj)` o `s.expire(obj, ["saldo"])` marcan atributos como expirados sin consultar nada; `s.refresh(obj)` expira y recarga en el acto. Ojo con `refresh`: **descarta los cambios pendientes** del objeto, no los vacía antes:

```python
with Session(engine) as s:
    ana = s.get(Cliente, 1)
    ana.nombre = "Ana María"
    sql.clear()
    s.refresh(ana)
    print(ana.nombre, [x.split()[0] for x in sql])  # => Ana ['SELECT']
```

No hubo `UPDATE`: el cambio se perdió. Si quieres guardar y luego leer lo que generó la base de datos, primero `flush()` y después `refresh()`. Para los `server_default` de un `INSERT` ni eso hace falta: el mapper tiene `eager_defaults="auto"` por defecto y, si el dialecto admite `RETURNING` (PostgreSQL, SQLite moderno), los trae en el mismo `INSERT`.

## `merge`: copiar estado sobre el mapa de identidad

A veces tienes un objeto que no pertenece a tu sesión: uno *detached* de otra sesión, uno que reconstruiste desde una caché o uno que creaste a mano con una clave primaria. `add` no sirve si otra sesión aún lo tiene (`InvalidRequestError: Object ... is already attached to session ...`) y, si el mapa ya tiene un objeto con esa identidad, tendrías dos objetos para una fila. `merge` resuelve eso **copiando el estado** sobre el objeto que corresponde en tu sesión:

```python
from sqlalchemy.orm.attributes import instance_state

datos = Cliente(id=1, nombre="Ana López")  # transient, solo id y nombre
with Session(engine) as s:
    sql.clear()
    fusionado = s.merge(datos)
    print(fusionado is datos, estado(datos), estado(fusionado))  # => False transient persistent
    print(fusionado.nombre, fusionado.saldo)  # => Ana López 99
    print(instance_state(fusionado).attrs.nombre.history.deleted)  # => ['Ana']
    s.commit()
    print([x.split()[0] for x in sql])  # => ['SELECT', 'UPDATE']
```

Por dentro, `Session._merge` calcula la *identity key* del objeto que le pasas, la busca en el mapa y, si no está, hace `get` (el `SELECT`). Si la fila no existe, crea un objeto nuevo *pending*. Después copia, atributo por atributo, **solo los que están cargados en el origen**: `saldo` no estaba en el `__dict__` de `datos`, así que conserva el 99 de la base de datos. La copia pasa por los descriptores, así que deja historia y produce un `UPDATE` normal. Y `merge` devuelve el objeto de la sesión: el que pasaste sigue igual que estaba. Un error frecuente es seguir usando la variable original y extrañarse de que no se guarde nada.

Dos variantes:

- `merge(obj, load=False)` no consulta la base de datos: confía en que el objeto ya trae el estado correcto. Sirve para rehidratar objetos de una caché, y exige que el objeto no tenga cambios pendientes.
- `merge_all([...])`, nuevo en la 2.1, hace lo mismo con una colección (y `delete_all`, su pareja para borrar).

¿Sirve `merge` para un `PUT` en una API? Tienta, pero copia cualquier atributo cargado, incluidos los que el cliente no debería tocar (asignación masiva), y las relaciones entran en cascada (capítulo 17). Es más claro cargar con `get`, comprobar permisos y asignar los campos validados por Pydantic (`model_dump(exclude_unset=True)`; capítulo 24).

## Resumen

- La `Session` combina **unidad de trabajo** (acumula cambios y los escribe juntos en el *flush*) y **mapa de identidad** (una fila, un objeto por sesión).
- Estados: *transient*, *pending*, *persistent*, *deleted* y *detached*, calculados a partir de la *identity key* y de la pertenencia a una sesión. `delete` solo apunta; el estado *deleted* llega con el *flush*.
- `get` mira el mapa antes de ir a la base de datos; una consulta siempre va, pero **no sobrescribe** los objetos que ya están en el mapa salvo con `populate_existing`.
- El mapa es débil para los objetos sin cambios y fuerte para los modificados, hasta el *flush*.
- El *flush* crea un `UOWTransaction` con acciones por mapper y las ordena topológicamente: padres antes que hijos, guardados antes que borrados, nuevos en orden de `add` y existentes por clave primaria.
- En la 2.1 el *autoflush* es **incondicional**: también antes de `text()` y del SQL de Core que pasa por la sesión. `session.connection().execute(...)` no lo hace. `no_autoflush` lo suspende.
- `commit` expira los objetos; el siguiente acceso hace un `SELECT`, y si el objeto está *detached*, lanza `DetachedInstanceError`. `refresh` descarta cambios pendientes.
- `merge` copia el estado cargado sobre el objeto de la sesión y devuelve ese objeto, no el tuyo.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Explica por qué este código imprime `100` dos veces aunque otro proceso haya cambiado el saldo a 50 entre las dos líneas: `c = s.get(Cliente, 1); print(c.saldo); ...; print(s.get(Cliente, 1).saldo)`. ¿Y si la segunda línea fuera `s.scalars(select(Cliente).where(Cliente.id == 1)).one().saldo`?</summary>

`Session.get` mira primero el mapa de identidad (`_identity_lookup`): el objeto con clave `(Cliente, (1,), None)` está ahí, cargado y sin expirar, así que lo devuelve sin ejecutar SQL. El 50 nunca llega a Python.

Con `select`, la fila llega con `saldo = 50`, pero el cargador encuentra el objeto en el mapa y, sin `populate_existing`, no toca sus atributos: sigue saliendo 100.

Para ver el 50: `s.expire(c)` o `s.refresh(c)`, `populate_existing=True`, o una transacción nueva (tras `commit` o `rollback` los objetos expiran). Y según el nivel de aislamiento (capítulo 16), la propia base de datos puede seguir dándote el 100 dentro de la misma transacción.
</details>

<details class="ej" markdown="1">
<summary>2. Una función guarda en una caché el `Cliente` que cargó una petición anterior. En la petición siguiente, una sesión nueva carga el mismo cliente con `get` y después alguien hace `s.add(cacheado)` «para guardar los cambios». ¿Qué pasa y por qué? Compruébalo y arréglalo.</summary>

El objeto de la caché está *detached*: tiene *identity key*, pero ya no pertenece a ninguna sesión. `add` intenta volver a ligarlo a `s2`, y ahí choca con el mapa de identidad: `s2` ya tiene **otro** objeto para esa misma clave, el que devolvió `get`. Aceptar el segundo rompería la garantía de una fila, un objeto, así que la sesión se niega:

```python
from sqlalchemy.exc import InvalidRequestError

with Session(engine) as s1:
    nuevo = Cliente(nombre="Caché", saldo=10)
    s1.add(nuevo)
    s1.commit()
    s1.refresh(nuevo)  # carga las columnas antes de cerrar
cacheado = nuevo
print(estado(cacheado))  # => detached

with Session(engine) as s2:
    actual = s2.get(Cliente, cacheado.id)
    try:
        s2.add(cacheado)
    except InvalidRequestError as e:
        print("already present in this session" in str(e))  # => True
    cacheado.saldo = 99
    fusionado = s2.merge(cacheado)
    print(fusionado is actual, cacheado in s2, estado(cacheado))  # => True False detached
    print(actual.saldo, list(s2.dirty) == [actual])  # => 99 True
    s2.rollback()
```

`merge` hace lo que `add` no puede: busca la clave en el mapa, encuentra `actual` y **copia** sobre él el estado cargado de `cacheado`. Devuelve `actual`, que queda sucio y saldrá en el próximo *flush*; tu objeto sigue *detached* y fuera de la sesión. Si `s2` no hubiera cargado antes ese cliente, `add` habría funcionado (el objeto pasaría de *detached* a *persistent*), y por eso el fallo aparece «solo a veces»: depende de si algo en la petición tocó esa fila antes.

El arreglo de fondo es no cachear entidades entre sesiones: guarda en la caché un DTO o la clave primaria y carga la entidad en la sesión de la petición. Si de verdad tienes un objeto de otra sesión, usa siempre `merge` y sigue trabajando con lo que devuelve, nunca con el original. En código generado por IA, un `lru_cache` sobre una función que devuelve entidades es la forma más habitual de llegar a este error.
</details>

<details class="ej" markdown="1">
<summary>3. Un endpoint de FastAPI actualiza un pedido, hace `commit` y devuelve el objeto ORM con `response_model=PedidoOut`. Falla con `DetachedInstanceError`. Alguien lo «arregla» con `expire_on_commit=False` y ahora la respuesta trae un `total` viejo: lo recalcula un *trigger* de PostgreSQL. ¿Qué pasa y cómo lo dejas bien?</summary>

Son dos síntomas de la expiración:

- **`DetachedInstanceError`**: tras el `commit`, el pedido está expirado. Si la sesión se cierra antes de que FastAPI serialice la respuesta (por ejemplo, con `Depends(..., scope="function")`, capítulo 13 de *FastAPI por dentro*), la serialización lee un atributo expirado de un objeto *detached*.
- **`total` viejo**: con `expire_on_commit=False`, el objeto conserva lo que tenía Python. El *trigger* cambió la fila en el `UPDATE`, pero nadie la volvió a leer.

La solución robusta es no devolver el objeto ORM después de cerrar nada:

```py
@app.patch("/pedidos/{pedido_id}", response_model=PedidoOut)
def cambiar(pedido_id: int, datos: PedidoIn, s: SesionDep):
    pedido = s.get_one(Pedido, pedido_id)
    pedido.estado = datos.estado
    s.commit()
    s.refresh(pedido)                       # relee total (y todo lo demás)
    return PedidoOut.model_validate(pedido)  # DTO con la sesión abierta
```

`refresh` después del `commit` recarga todas las columnas, incluidas las que cambió el *trigger*, y la conversión a `PedidoOut` ocurre mientras la sesión vive. Más barato: marcar la columna con `server_onupdate=FetchedValue()` y `eager_defaults=True` en el mapper, para que el propio `UPDATE` la traiga con `RETURNING`.
</details>
