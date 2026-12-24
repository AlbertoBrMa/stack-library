# Relaciones

En la base de datos, una relación es una columna con una clave foránea: `libros.autor_id` apunta a `autores.id`. En tu código quieres escribir `libro.autor = ana` o `ana.libros.append(libro)` y que, al hacer `commit`, salgan los `INSERT`, `UPDATE` y `DELETE` correctos en el orden correcto. `relationship()` traduce entre los dos mundos, y es la pieza que más sorpresas da: libros con `autor_id` a `NULL` al borrar al autor, `SELECT` que nadie ha pedido antes de un `DELETE`, dependencias circulares en el *flush*.

En este capítulo vas a ver qué guarda `relationship()`, cómo se sincronizan los dos lados, qué es una cascada, cuándo borra el ORM y cuándo la base de datos (`passive_deletes`), las relaciones muchos a muchos y en qué orden escribe la unidad de trabajo (capítulo 15). Cómo se *cargan* las relaciones es el tema del capítulo 18.

## Lo que guarda `relationship()`

Un autor tiene muchos libros y cada libro, como mucho, un autor. Para ver el SQL, usarás en todo el capítulo un gestor de contexto que escucha `before_cursor_execute` (como el contador del ejercicio 2 del capítulo 23 de *FastAPI por dentro*):

```python
from contextlib import contextmanager
from sqlalchemy import ForeignKey, create_engine, event, inspect, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, relationship

@contextmanager
def capturar(engine):
    sentencias = []
    def anotar(conn, cursor, statement, params, context, executemany):
        sql = " ".join(statement.split())
        sentencias.append(sql + (f"  [x{len(params)}]" if executemany else ""))
    event.listen(engine, "before_cursor_execute", anotar)
    try:
        yield sentencias
    finally:
        event.remove(engine, "before_cursor_execute", anotar)

class Base(DeclarativeBase):
    pass

class Autor(Base):
    __tablename__ = "autores"
    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str]
    libros: Mapped[list["Libro"]] = relationship(back_populates="autor")

class Libro(Base):
    __tablename__ = "libros"
    id: Mapped[int] = mapped_column(primary_key=True)
    titulo: Mapped[str]
    autor_id: Mapped[int | None] = mapped_column(ForeignKey("autores.id"))
    autor: Mapped[Autor | None] = relationship(back_populates=lambda: Autor.libros)

engine = create_engine("sqlite://")
Base.metadata.create_all(engine)
```

Fíjate en que `relationship()` no recibe ninguna columna. ¿Cómo sabe que `Autor.libros` se une por `autores.id = libros.autor_id`? Lo deduce cuando se configuran los mappers (capítulo 14): `RelationshipProperty`, en `sqlalchemy/orm/relationships.py`, busca las `ForeignKey` entre las dos tablas y construye un `_JoinCondition`. De ahí salen tres datos que gobiernan todo lo demás:

```python
rel = inspect(Autor).relationships["libros"]
print(rel.direction.name)  # => ONETOMANY
print(inspect(Libro).relationships["autor"].direction.name)  # => MANYTOONE
print([(str(a), str(b)) for a, b in rel.synchronize_pairs])  # => [('autores.id', 'libros.autor_id')]
```

- La **dirección** depende de dónde está la clave foránea: en la tabla destino, uno a muchos; en la propia, muchos a uno; con una tabla intermedia (`secondary`), muchos a muchos.
- Los **pares de sincronización** dicen qué copiar en qué columna: al hacer *flush*, el `id` del autor va al `autor_id` del libro (lo hace `sqlalchemy/orm/sync.py`).
- `uselist`, deducido de la anotación `Mapped[list[...]]`, decide si el atributo es colección o escalar.

Con dos claves foráneas entre las mismas tablas, la deducción es ambigua (`AmbiguousForeignKeysError`) y hay que indicar `foreign_keys=`, como verás al final.

El `lambda: Autor.libros` es nuevo en la 2.1: `back_populates` acepta el atributo o una función que lo devuelva, evaluada cuando ya existen las dos clases. A diferencia de un texto, tu editor o un *type checker* pueden comprobar que `Autor.libros` existe.

## `back_populates`: dos atributos que se escuchan

Con `back_populates`, los dos lados de la relación se mantienen coherentes **en memoria**, sin ninguna consulta:

```python
with capturar(engine) as sql:
    ana = Autor(nombre="Ana")
    terramar = Libro(titulo="Terramar")
    terramar.autor = ana
    print(terramar in ana.libros)  # => True
    print(type(ana.libros).__name__)  # => InstrumentedList
print(len(sql))  # => 0
```

Lo hacen unos *listeners* que instala `_backref_listeners` en `sqlalchemy/orm/attributes.py`. Asignar `terramar.autor` dispara un evento *set*, que el listener convierte en un *append* sobre `ana.libros` (y en un *remove* en la colección del autor anterior). Al revés, `ana.libros.append(x)` asigna `x.autor`. Unas marcas (*tokens*) evitan que el evento rebote sin fin entre los dos lados.

Sin `back_populates`, los atributos son independientes: `ana.libros` seguirá vacía hasta que algo la expire y la recargue. El SQL es el mismo; lo que falla es tu código, que lee un estado incoherente (ejercicio 1). `backref="libros"` sigue existiendo, pero la documentación prefiere `back_populates`, que deja los dos atributos a la vista y tipados.

Si la colección es de un objeto persistente y **no está cargada**, el listener no la carga para añadir un elemento: guarda el cambio como pendiente. Así, `libro.autor = autor_con_10000_libros` no dispara un `SELECT` de diez mil filas.

## Colecciones y la cascada `save-update`

`ana.libros` es una `InstrumentedList`: una subclase de `list` cuyas operaciones que modifican (`append`, `remove`, `extend`…) emiten eventos. Lo monta `sqlalchemy/orm/collections.py` según la anotación: `Mapped[list[X]]` o `Mapped[set[X]]`; para un diccionario, `collection_class=attribute_keyed_dict("nombre")`.

Esos eventos de colección alimentan la primera cascada. Mira qué pasa al añadir a la sesión **solo** el libro:

```python
with Session(engine) as s, capturar(engine) as sql:
    s.add(terramar)
    print(ana in s)  # => True
    s.commit()
print(sql)  # => ['INSERT INTO autores (nombre) VALUES (?)', 'INSERT INTO libros (titulo, autor_id) VALUES (?, ?)']
```

El autor ha entrado con el libro: es la cascada **`save-update`**. Y no solo en `add`: `_track_cascade_events`, en `sqlalchemy/orm/unitofwork.py`, escucha los *append* y *set* de cada relación, así que añadir un hijo a un objeto que ya está en la sesión lo mete en ella al momento. Y aunque añadiste el libro, primero va el `INSERT` del autor, que lo decide la unidad de trabajo (lo verás al final).

Una cascada es una regla sobre qué operaciones de la sesión se propagan por una relación. Por defecto, `"save-update, merge"`:

```python
from sqlalchemy.orm.util import CascadeOptions

print(rel.cascade)  # => CascadeOptions('merge,save-update')
print(CascadeOptions("all"))  # => CascadeOptions('delete,expunge,merge,refresh-expire,save-update')
```

`CascadeOptions` (interno, en `sqlalchemy/orm/util.py`) es un `frozenset` con banderas. `"all"` abrevia cinco opciones, pero **no** incluye `delete-orphan`. `merge`, `expunge` y `refresh-expire` propagan las operaciones de sesión del mismo nombre (capítulo 15); las que cambian el SQL son `delete` y `delete-orphan`.

## Borrar al padre: `UPDATE ... NULL` o `DELETE`

¿Qué pasa con los libros si borras al autor? Para compararlo, una función crea el esquema con la cascada que le pases, guarda un autor con dos libros y lo borra:

```python
def borrar_autor(cascade, passive_deletes=False, ondelete=None, cargar=False):
    class B(DeclarativeBase):
        pass

    class Autor(B):
        __tablename__ = "autores"
        id: Mapped[int] = mapped_column(primary_key=True)
        libros: Mapped[list["Libro"]] = relationship(
            back_populates="autor", cascade=cascade, passive_deletes=passive_deletes
        )

    class Libro(B):
        __tablename__ = "libros"
        id: Mapped[int] = mapped_column(primary_key=True)
        autor_id: Mapped[int | None] = mapped_column(ForeignKey("autores.id", ondelete=ondelete))
        autor: Mapped[Autor | None] = relationship(back_populates="libros")

    eng = create_engine("sqlite://")
    event.listen(eng, "connect", lambda dbapi_con, rec: dbapi_con.execute("PRAGMA foreign_keys=ON"))
    B.metadata.create_all(eng)
    with Session(eng) as s:
        s.add(Autor(id=1, libros=[Libro(id=1), Libro(id=2)]))
        s.commit()
    with Session(eng) as s, capturar(eng) as sql:
        autor = s.get(Autor, 1)
        if cargar:
            autor.libros
        s.delete(autor)
        s.commit()
    with eng.connect() as c:
        quedan = c.execute(select(Libro.id, Libro.autor_id)).all()
    return sql[1:], quedan   # sin el SELECT de s.get()

sql, quedan = borrar_autor("save-update, merge")
print(sql)  # => ['SELECT libros.id, libros.autor_id FROM libros WHERE ? = libros.autor_id', 'UPDATE libros SET autor_id=? WHERE libros.id = ?  [x2]', 'DELETE FROM autores WHERE autores.id = ?']
print(quedan)  # => [(1, None), (2, None)]
```

(El `PRAGMA` es porque SQLite no comprueba las claves foráneas si no se lo pides en cada conexión; PostgreSQL siempre lo hace.)

Con la cascada por defecto, el ORM **no borra los libros**: los carga y les pone `autor_id = NULL`. No has pedido borrar libros, y nadie puede apuntar a un autor que ya no existe. Lo decide `_OneToManyDP.presort_deletes`, en `sqlalchemy/orm/dependency.py`. Si la columna fuera `nullable=False`, ese `UPDATE` fallaría con un `IntegrityError` en mitad del *flush*, que es como se suele descubrir este comportamiento.

Con `delete`, los hijos se borran:

```python
sql, quedan = borrar_autor("all, delete-orphan")
print(sql[1:])  # => ['DELETE FROM libros WHERE libros.id = ?  [x2]', 'DELETE FROM autores WHERE autores.id = ?']
print(quedan)  # => []
```

El `SELECT` previo sigue ahí: para borrar un objeto, el ORM tiene que tenerlo en la sesión (y aplicar las cascadas *de los libros*). Los `DELETE` de libros van en un `executemany` y antes que el del autor, para no violar la clave foránea.

### `delete-orphan`: borrar al quitar de la colección

`delete` actúa cuando borras al padre. `delete-orphan` va más allá: un hijo que **deja de pertenecer** a su padre se borra, aunque el padre siga vivo. Es lo que quieres cuando el hijo no tiene sentido solo, como las líneas de un pedido.

En `_OneToManyDP.presort_saves`, el ORM mira la historia de cada colección modificada (capítulo 15): los hijos de `history.deleted` sin ningún padre (`hasparent(child) is False`) se borran si hay `delete-orphan`; si no, se les anula la FK. Mover un libro a otro autor no lo deja huérfano; quitarlo sin más, sí (ejercicio 2).

`delete-orphan` exige `delete` (si no, avisa) y que cada hijo tenga **un solo** padre: en el lado muchos a uno o en un muchos a muchos, el ORM exige `single_parent=True` al configurar.

## `passive_deletes`: dejar el trabajo a la base de datos

Si el autor tiene veinte mil libros, ese `SELECT` los carga todos en memoria para borrarlos fila a fila. La base de datos sabe hacerlo sola si la clave foránea tiene `ON DELETE CASCADE`, y `passive_deletes=True` le dice al ORM que confíe en ella:

```python
sql, quedan = borrar_autor("all, delete-orphan", passive_deletes=True, ondelete="CASCADE")
print(sql)  # => ['DELETE FROM autores WHERE autores.id = ?']
print(quedan)  # => []
```

Una sentencia, y los libros desaparecen igual. En el constructor de `_DependencyProcessor`, `passive_deletes` hace que la historia de la colección se pida con `PASSIVE_NO_INITIALIZE`: "dame lo que haya en memoria, sin lanzar SQL". Si la colección no estaba cargada, el ORM no ve hijos. Si lo estaba, los borra él, para no dejar en la sesión objetos que ya no existen:

```python
sql, quedan = borrar_autor("all, delete-orphan", passive_deletes=True, ondelete="CASCADE", cargar=True)
print(len(sql))  # => 3
print(sql[1])  # => DELETE FROM libros WHERE libros.id = ?  [x2]
```

`passive_deletes` sin `ondelete="CASCADE"` es un error típico, también en código generado por IA: el ORM ignora los hijos no cargados y la base de datos rechaza el `DELETE` del padre (o, en SQLite sin el `PRAGMA`, deja libros apuntando a la nada). Van juntos: `ondelete="CASCADE"` en `ForeignKey` (que es DDL, y por tanto migración de Alembic, capítulo 22) y `passive_deletes=True` en la relación.

`passive_deletes="all"` va más lejos: no anula la FK ni de los hijos cargados. Sirve cuando la base de datos tiene su propia lógica (`ON DELETE SET NULL`, un *trigger*). Sin ella, la FK protesta:

```python
from sqlalchemy.exc import IntegrityError

try:
    borrar_autor("save-update, merge", passive_deletes="all")
except IntegrityError as e:
    print(e.orig)  # => FOREIGN KEY constraint failed
```

## Muchos a muchos: la tabla `secondary`

Un libro tiene varias etiquetas y una etiqueta, varios libros. En SQL eso es una tabla intermedia con dos claves foráneas:

![Diagrama de tres tablas. libros tiene id (clave primaria, int) y titulo (text); etiquetas tiene id (clave primaria, int) y nombre (text). En medio, libro_etiqueta tiene libro_id y etiqueta_id (int), que forman juntas la clave primaria y son además claves foráneas: libro_id apunta a libros.id y etiqueta_id a etiquetas.id. Las líneas de relación llevan pata de gallo en el lado de libro_etiqueta (muchas filas) y doble raya en el de libros y etiquetas (una fila).](figures/17-many-to-many.svg "Muchos a muchos: cada fila de libro_etiqueta une un libro con una etiqueta")

En el ORM se declara como una `Table` de Core (capítulo 13), sin clase, y se pasa en `secondary`:

```python
from datetime import date
from sqlalchemy import Column, Table, func

class Base(DeclarativeBase):
    pass

libro_etiqueta = Table(
    "libro_etiqueta", Base.metadata,
    Column("libro_id", ForeignKey("libros.id"), primary_key=True),
    Column("etiqueta_id", ForeignKey("etiquetas.id"), primary_key=True),
)

class Libro(Base):
    __tablename__ = "libros"
    id: Mapped[int] = mapped_column(primary_key=True)
    titulo: Mapped[str]
    etiquetas: Mapped[list["Etiqueta"]] = relationship(secondary=libro_etiqueta, back_populates="libros")

class Etiqueta(Base):
    __tablename__ = "etiquetas"
    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(unique=True)
    libros: Mapped[list[Libro]] = relationship(secondary=libro_etiqueta, back_populates="etiquetas")

engine = create_engine("sqlite://")
Base.metadata.create_all(engine)
print(inspect(Libro).relationships["etiquetas"].direction.name)  # => MANYTOMANY
```

Las filas de `libro_etiqueta` no son objetos: nunca las añades ni las borras tú. Las escribe `_ManyToManyDP` a partir de la historia de la colección:

```python
s = Session(engine)
python, bd = Etiqueta(nombre="python"), Etiqueta(nombre="bd")
libro = Libro(titulo="SQLAlchemy por dentro", etiquetas=[python, bd])
s.add(libro)
with capturar(engine) as sql:
    s.flush()
print(sql[-1])  # => INSERT INTO libro_etiqueta (libro_id, etiqueta_id) VALUES (?, ?)  [x2]

with capturar(engine) as sql:
    libro.etiquetas.remove(bd)
    s.flush()
print(sql)  # => ['DELETE FROM libro_etiqueta WHERE libro_etiqueta.libro_id = ? AND libro_etiqueta.etiqueta_id = ?']
```

Las filas de asociación van tras los `INSERT` de etiquetas y libro, porque necesitan los dos `id`. Quitar la etiqueta de la colección borra la fila de asociación, no la etiqueta.

Al borrar el libro no hace falta cascada: `_ManyToManyDP.process_deletes` borra siempre sus filas de asociación (cargando antes la colección, salvo con `passive_deletes`):

```python
with capturar(engine) as sql:
    s.delete(libro)
    s.flush()
print(sql[-2:])  # => ['DELETE FROM libro_etiqueta WHERE libro_etiqueta.libro_id = ? AND libro_etiqueta.etiqueta_id = ?', 'DELETE FROM libros WHERE libros.id = ?']
print(s.scalar(select(func.count()).select_from(libro_etiqueta)))  # => 0
```

Las etiquetas sobreviven. `cascade="all, delete"` en un muchos a muchos es casi siempre un error: borrar un libro borraría la etiqueta `python` para todos los demás.

## Objetos de asociación: cuando la tabla intermedia tiene datos

Si la tabla intermedia necesita una columna más (la fecha de un préstamo, el rol en un proyecto), se convierte en una clase con dos relaciones muchos a uno: un **objeto de asociación**:

```python
from sqlalchemy.ext.associationproxy import AssociationProxy, association_proxy

class Socio(Base):
    __tablename__ = "socios"
    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str]
    prestamos: Mapped[list["Prestamo"]] = relationship(back_populates="socio")
    libros: AssociationProxy[list[Libro]] = association_proxy("prestamos", "libro")

class Prestamo(Base):
    __tablename__ = "prestamos"
    socio_id: Mapped[int] = mapped_column(ForeignKey("socios.id"), primary_key=True)
    libro_id: Mapped[int] = mapped_column(ForeignKey("libros.id"), primary_key=True)
    desde: Mapped[date]
    socio: Mapped[Socio] = relationship(back_populates="prestamos")
    libro: Mapped[Libro] = relationship()

Base.metadata.create_all(engine)
ana = Socio(nombre="Ana")
dune = Libro(titulo="Dune")
ana.prestamos.append(Prestamo(libro=dune, desde=date(2026, 11, 1)))
s.add(ana)
with capturar(engine) as sql:
    s.flush()
print([x.split(" (")[0] for x in sql])  # => ['INSERT INTO libros', 'INSERT INTO socios', 'INSERT INTO prestamos']
print([l.titulo for l in ana.libros])  # => ['Dune']
```

La fila intermedia es ahora un objeto con estado, cascadas y su propio `INSERT`, a costa de un salto más (`ana.prestamos[0].libro`). `association_proxy` es un descriptor (capítulo 12 de *Python por dentro*) que oculta ese salto al leer.

Si además declaras `Libro.socios` con `secondary="prestamos"`, dos relaciones escriben en la misma tabla y SQLAlchemy avisa (*"relationship '…' will copy column … which conflicts with relationship(s)"*): marca la de `secondary` con `viewonly=True`. Y la clave primaria `(socio_id, libro_id)` impide dos préstamos del mismo libro al mismo socio; si eso puede pasar, dale a `Prestamo` su propio `id`.

## El orden del flush cuando hay relaciones

El *flush* ordena las operaciones topológicamente (capítulo 15): un hijo no se inserta antes que su padre ni un padre se borra antes que sus hijos.

Cada `relationship` aporta un **procesador de dependencias** (`_OneToManyDP`, `_ManyToOneDP` o `_ManyToManyDP`, en `dependency.py`), que en `per_property_preprocessors` declara aristas: "guardar `Autor` antes de procesar `Autor.libros`, y eso antes de guardar `Libro`", al revés para borrar. `_per_mapper_flush_actions` añade que, en cada mapper, se guarda antes de borrar. `UOWTransaction.execute` ordena el grafo con `topological.sort` (`sqlalchemy/util/topological.py`). El grafo es de **mappers**: todos los autores van antes que todos los libros. Dentro de cada mapper, `_sort_states` (`persistence.py`) inserta en el orden de `add` (`insert_order`) y actualiza o borra por clave primaria, lo que permite agrupar los `INSERT` en lotes (capítulo 19).

### Ciclos y `post_update`

El grafo de mappers puede tener un ciclo. Imagina que, además de sus libros, un autor tiene un libro favorito: `autores.favorito_id` apunta a `libros` y `libros.autor_id` apunta a `autores`. Para insertar un autor nuevo y su libro favorito nuevo, cada fila necesita el `id` de la otra:

```python
from sqlalchemy.exc import CircularDependencyError

def autor_con_favorito(post_update):
    class B(DeclarativeBase):
        pass

    class Autor(B):
        __tablename__ = "autores"
        id: Mapped[int] = mapped_column(primary_key=True)
        favorito_id: Mapped[int | None] = mapped_column(ForeignKey("libros.id", use_alter=True))
        libros: Mapped[list["Libro"]] = relationship(back_populates="autor", foreign_keys="Libro.autor_id")
        favorito: Mapped["Libro | None"] = relationship(foreign_keys=favorito_id, post_update=post_update)

    class Libro(B):
        __tablename__ = "libros"
        id: Mapped[int] = mapped_column(primary_key=True)
        autor_id: Mapped[int | None] = mapped_column(ForeignKey("autores.id"))
        autor: Mapped[Autor | None] = relationship(back_populates="libros", foreign_keys=autor_id)

    eng = create_engine("sqlite://")
    B.metadata.create_all(eng)
    with Session(eng) as s, capturar(eng) as sql:
        autor = Autor()
        autor.favorito = Libro(autor=autor)
        s.add(autor)
        s.flush()
    return sql

try:
    autor_con_favorito(post_update=False)
except CircularDependencyError as e:
    print(str(e).split(" (")[0])  # => Circular dependency detected.

print(autor_con_favorito(post_update=True))  # => ['INSERT INTO autores (favorito_id) VALUES (?)', 'INSERT INTO libros (autor_id) VALUES (?)', 'UPDATE autores SET favorito_id=? WHERE autores.id = ?']
```

Ante un ciclo entre mappers, la unidad de trabajo baja al nivel de objetos (`per_state_flush_actions`, con las acciones `_SaveUpdateState` y `_ProcessState` que se ven en el mensaje completo). Si objeto a objeto sigue habiendo ciclo, lanza `CircularDependencyError`. `post_update=True` lo rompe como lo harías a mano: inserta el autor con `favorito_id` a `NULL`, luego el libro y al final un `UPDATE` (`_post_update`, en `persistence.py`). La columna tiene que admitir `NULL`.

Por el mismo ciclo, `create_all` no puede ordenar las tablas: `use_alter=True` crea esa FK después, con `ALTER TABLE` donde se admita. Y con dos FK entre las tablas, cada relación indica la suya con `foreign_keys=`.

## Resumen

- `relationship()` deduce de las `ForeignKey` la **dirección** (uno a muchos, muchos a uno, muchos a muchos) y los **pares de sincronización** que copian claves al hacer *flush*. Con dos FK entre las mismas tablas, hay que indicar `foreign_keys`.
- `back_populates` instala listeners de atributo que sincronizan los dos lados **en memoria**, sin SQL. En 2.1 acepta el atributo o un callable (`lambda: Autor.libros`), comprobable por un *type checker*.
- Las colecciones son `InstrumentedList`/conjuntos/diccionarios instrumentados que emiten eventos. La cascada por defecto es `"save-update, merge"`: añadir un objeto arrastra a la sesión lo que cuelga de él.
- Sin `delete`, borrar al padre **anula la FK** de los hijos (`UPDATE ... NULL`). Con `delete`, los carga y los borra antes que al padre. `delete-orphan` borra también los hijos que quitas de la colección.
- `passive_deletes=True` + `ForeignKey(ondelete="CASCADE")` evita cargar hijos: borra la base de datos. Una pieza sin la otra es un bug.
- Muchos a muchos: la tabla `secondary` la escribe el ORM (`_ManyToManyDP`); al borrar un extremo, sus filas de asociación se borran solas. Si la tabla intermedia tiene datos, usa un objeto de asociación y, si quieres, `association_proxy`.
- El *flush* ordena **mappers** con un orden topológico a partir de los procesadores de dependencias. Los ciclos se rompen con `post_update=True` (y `use_alter=True` para el DDL).

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Quitas <code>back_populates</code> de las dos relaciones de <code>Autor</code>/<code>Libro</code>. Haces <code>libro.autor = ana</code>, <code>session.flush()</code> y lees <code>len(ana.libros)</code>, con <code>ana</code> recién creada en la misma sesión. ¿Cuánto vale y por qué? ¿Cambia algo en la base de datos?</summary>

Vale 0. Sin `back_populates` no hay listeners entre los atributos: asignar `libro.autor` no toca `ana.libros`. Como `ana` es nueva, su colección se inicializa vacía en memoria, y el *flush* escribe pero no expira atributos. En la base de datos todo es correcto: el `_ManyToOneDP` de `Libro.autor` copia `ana.id` en `libro.autor_id`. La incoherencia dura hasta que la colección se expire (`session.expire(ana, ["libros"])`, un `commit` con `expire_on_commit=True`, un `refresh`). Pasa desapercibida en tests que usan una sesión nueva por consulta y aparece en el endpoint que crea y serializa en la misma sesión.
</details>

<details class="ej" markdown="1">
<summary>2. Con <code>cascade="all, delete-orphan"</code> en <code>Autor.libros</code>, comprueba con <code>capturar</code> qué SQL sale al (a) quitar un libro de la colección y (b) moverlo de un autor a otro con <code>otro.libros.append(libro)</code>.</summary>

```python
class B2(DeclarativeBase):
    pass

class Autor2(B2):
    __tablename__ = "autores"
    id: Mapped[int] = mapped_column(primary_key=True)
    libros: Mapped[list["Libro2"]] = relationship(back_populates="autor", cascade="all, delete-orphan")

class Libro2(B2):
    __tablename__ = "libros"
    id: Mapped[int] = mapped_column(primary_key=True)
    autor_id: Mapped[int | None] = mapped_column(ForeignKey("autores.id"))
    autor: Mapped[Autor2 | None] = relationship(back_populates="libros")

eng2 = create_engine("sqlite://")
B2.metadata.create_all(eng2)
with Session(eng2) as s2:
    a, b = Autor2(id=1), Autor2(id=2, libros=[])
    l1, l2 = Libro2(id=1), Libro2(id=2)
    a.libros = [l1, l2]
    s2.add_all([a, b])
    s2.flush()
    with capturar(eng2) as sql:
        a.libros.remove(l1)
        b.libros.append(l2)
        s2.flush()
    print(sql)  # => ['UPDATE libros SET autor_id=? WHERE libros.id = ?', 'DELETE FROM libros WHERE libros.id = ?']
    print(inspect(l1).deleted, l2.autor_id)  # => True 2
```

`l1` sale de la colección sin otro padre: `_OneToManyDP.presort_saves` lo encuentra en `history.deleted` con `hasparent(l1) is False` y lo borra. `l2` sale de la colección de `a` (lo quita el listener de `back_populates`) pero entra en la de `b`: tiene padre, así que solo cambia su `autor_id`. El `UPDATE` va antes del `DELETE` por la arista "guardar antes que borrar" de `_per_mapper_flush_actions`. El `libros=[]` de `b` no es decorativo: sin él, `b.libros.append` cargaría la colección con un `SELECT`, y el autoflush de esa carga (capítulo 15) emitiría el `DELETE` antes de tiempo.
</details>

<details class="ej" markdown="1">
<summary>3. En producción, borrar una organización desde el panel de administración tarda 40 s y a veces agota la memoria del worker. El modelo tiene <code>Organizacion.usuarios</code> y <code>Organizacion.eventos</code> con <code>cascade="all, delete-orphan"</code>, y hay millones de eventos. ¿Qué está pasando y cómo lo arreglas sin perder la garantía de que no quedan filas huérfanas?</summary>

Con `delete` y sin `passive_deletes`, el ORM carga **todas** las colecciones afectadas (el `SELECT ... WHERE ? = eventos.organizacion_id`), crea millones de objetos en la sesión y emite sus `DELETE`. Memoria y tiempo crecen con los hijos, y se repite un nivel más abajo si los hijos tienen sus propias cascadas.

Delega en la base de datos: `ForeignKey("organizaciones.id", ondelete="CASCADE")` en las dos tablas hijas (con su migración de Alembic) y `passive_deletes=True` en las dos relaciones. El ORM emite un único `DELETE FROM organizaciones` y la base de datos borra los hijos en la misma transacción; la garantía la da la propia clave foránea. Dos detalles: en PostgreSQL conviene un índice sobre la columna de la FK en la tabla hija, porque el `ON DELETE CASCADE` busca por ella; y la lógica Python que se ejecutara al borrar cada hijo (eventos `before_delete`, ficheros que limpiar) dejará de ejecutarse.
</details>
