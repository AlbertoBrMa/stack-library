# Cargar datos

Una consulta del ORM no termina cuando vuelve el `SELECT`: cada relación puede necesitar más SQL, ahora, más tarde o nunca. Lo decide la **estrategia de carga** de cada relación, y elegir mal es la causa más común de APIs lentas con SQLAlchemy. En el capítulo 23 de *FastAPI por dentro* viste el síntoma clásico, el N+1 al serializar una relación perezosa, y sus dos arreglos, `selectinload` y `joinedload`.

Aquí bajas un nivel: qué hace por dentro cada estrategia y cuántas consultas emite, cuándo un muchos a uno perezoso **no** va a la base de datos, cómo aprovechar tu propio JOIN (`contains_eager`) y su trampa, cómo convertir las cargas perezosas en errores (`raiseload`), cómo devuelve resultados la API 2.x y cómo paginar sin que la página 5.000 tarde un minuto.

## El banco de pruebas

Cinco autores con tres libros cada uno, y una reseña por libro. Las consultas se cuentan con el mismo gestor de contexto del capítulo 17, que escucha `before_cursor_execute`:

```python
from contextlib import contextmanager
from sqlalchemy import ForeignKey, create_engine, event, func, select, tuple_
from sqlalchemy.orm import (
    DeclarativeBase, Mapped, Session, contains_eager, immediateload, joinedload,
    mapped_column, raiseload, relationship, selectinload, subqueryload,
)

@contextmanager
def capturar(engine):
    sentencias = []
    def anotar(conn, cursor, statement, params, context, executemany):
        sentencias.append(" ".join(statement.split()))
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
    libros: Mapped[list["Libro"]] = relationship(back_populates="autor", order_by="Libro.id")

class Libro(Base):
    __tablename__ = "libros"
    id: Mapped[int] = mapped_column(primary_key=True)
    titulo: Mapped[str]
    anio: Mapped[int]
    autor_id: Mapped[int] = mapped_column(ForeignKey("autores.id"))
    autor: Mapped[Autor] = relationship(back_populates="libros")
    resenas: Mapped[list["Resena"]] = relationship(back_populates="libro")

class Resena(Base):
    __tablename__ = "resenas"
    id: Mapped[int] = mapped_column(primary_key=True)
    nota: Mapped[int]
    libro_id: Mapped[int] = mapped_column(ForeignKey("libros.id"))
    libro: Mapped[Libro] = relationship(back_populates="resenas")

engine = create_engine("sqlite://")
Base.metadata.create_all(engine)
with Session(engine) as s:
    for a in range(1, 6):
        libros = [Libro(titulo=f"L{a}-{i}", anio=2000 + (3 * a + i) % 7, resenas=[Resena(nota=i + 1)])
                  for i in range(3)]
        s.add(Autor(id=a, nombre=f"autor{a}", libros=libros))
    s.commit()

def consultas(funcion):
    with Session(engine) as s, capturar(engine) as sql:
        funcion(s)
    return sql
```

`consultas` abre una sesión nueva (mapa de identidad vacío) y devuelve el SQL emitido.

## `lazy="select"`: el cargador perezoso por dentro

Es la estrategia por defecto. Al cargar un `Autor`, `libros` no está en el `__dict__` de la instancia. Al leerlo, el descriptor (`InstrumentedAttribute`, capítulo 14) no encuentra valor y llama a `_LazyLoader._load_for_state`, en `sqlalchemy/orm/strategies.py`, que construye el `WHERE` con los pares de sincronización (capítulo 17) y lanza una consulta **para ese objeto**:

```python
sql = consultas(lambda s: [len(a.libros) for a in s.scalars(select(Autor))])
print(len(sql))  # => 6
print(sql[1])  # => SELECT libros.id, libros.titulo, libros.anio, libros.autor_id FROM libros WHERE ? = libros.autor_id ORDER BY libros.id
```

Uno más cinco: el N+1. Ahora el muchos a uno, leyendo el autor de los quince libros:

```python
sql = consultas(lambda s: [l.autor.nombre for l in s.scalars(select(Libro))])
print(len(sql))  # => 6
print(sql[1])  # => SELECT autores.id, autores.nombre FROM autores WHERE autores.id = ?
```

Cinco consultas de autores, no quince. Es la optimización **`use_get`**: si la condición es "clave primaria del destino = mi clave foránea", cargar la relación equivale a `session.get(Autor, libro.autor_id)`, y `_LazyLoader` busca antes en el mapa de identidad (`session._identity_lookup`). El segundo libro de `autor1` lo encuentra allí; con los autores ya en la sesión, no habría ninguna consulta. Un N+1 muchos a uno cuesta, como mucho, "distintos + 1".

Sin sesión no hay carga: leer una relación no cargada de un objeto separado lanza `DetachedInstanceError` (*"Parent instance … is not bound to a Session; lazy load operation of attribute 'libros' cannot proceed"*). En async, la carga implícita no puede hacer `await` y falla con `MissingGreenlet` (capítulo 20).

## `selectinload`: una consulta por relación, con `IN`

`selectinload` espera a que llegue el resultado principal, reúne las claves de todos los padres y lanza **una** consulta más con `IN`:

```python
sql = consultas(lambda s: [len(a.libros) for a in s.scalars(select(Autor).options(selectinload(Autor.libros)))])
print(len(sql))  # => 2
print(sql[1])  # => SELECT libros.autor_id, libros.id, libros.titulo, libros.anio FROM libros WHERE libros.autor_id IN (?, ?, ?, ?, ?) ORDER BY libros.id
```

La segunda consulta **no** toca `autores`: `libros.autor_id` ya contiene la clave del padre. Es la optimización *omit_join*, que decide `_SelectInLoader.__init__` y que la 2.1 extiende a muchos a muchos no autorreferenciales (consulta la tabla intermedia sin unir con el padre). `libros.autor_id` va primero para repartir cada fila a su autor.

El `IN` no crece sin límite: `_SelectInLoader` trocea las claves de 500 en 500 (`_chunksize = 500`), y la 2.1 añade el parámetro `chunksize`:

```python
opcion = selectinload(Autor.libros, chunksize=2)
sql = consultas(lambda s: [len(a.libros) for a in s.scalars(select(Autor).options(opcion))])
print(len(sql))  # => 4
print([x.split("IN ")[1].split(")")[0] + ")" for x in sql[1:]])  # => ['(?, ?)', '(?, ?)', '(?)']
```

Cinco autores en trozos de dos: tres consultas. Se baja si la base de datos limita los parámetros o el `IN` gigante da un mal plan; se sube para cargar decenas de miles de padres con menos viajes. Lo normal es dejar 500.

Las opciones se encadenan. Cada `selectinload` añade una consulta (por trozo): el total depende de la **profundidad**, no de las filas:

```python
opcion = selectinload(Autor.libros).selectinload(Libro.resenas)
sql = consultas(lambda s: [len(l.resenas) for a in s.scalars(select(Autor).options(opcion)) for l in a.libros])
print(len(sql))  # => 3
print(sql[2].count("?"))  # => 15
```

En un muchos a uno, `selectinload` reúne los `autor_id` y consulta `autores.id IN (...)`, sin pedir los que ya están en la sesión.

## `joinedload`: todo en una consulta

`joinedload` añade un `LEFT OUTER JOIN` a la consulta principal con un **alias anónimo** de la tabla relacionada:

```python
sql = consultas(lambda s: s.scalars(select(Autor).options(joinedload(Autor.libros))).unique().all())
print(sql)  # => ['SELECT autores.id, autores.nombre, libros_1.id AS id_1, libros_1.titulo, libros_1.anio, libros_1.autor_id FROM autores LEFT OUTER JOIN libros AS libros_1 ON autores.id = libros_1.autor_id ORDER BY libros_1.id']
```

Una consulta, pero cada autor se repite en tantas filas como libros tiene. Como el resultado contendría el mismo `Autor` tres veces, el ORM exige `.unique()` con colecciones cargadas por JOIN (si no, `InvalidRequestError`: *"The unique() method must be invoked on this Result…"*).

El alias `libros_1` es deliberado: `joinedload` no cambia **qué** devuelve la consulta, solo **qué trae de más**. Un `where(Libro.titulo == ...)` habla de `libros`, no de `libros_1`, y no afecta a la carga. Para filtrar por la relación necesitas un JOIN explícito (y `contains_eager`, más abajo, si quieres aprovecharlo).

Por la misma regla, un `limit(2)` no puede cortar en dos **filas** (un autor con dos de sus tres libros): el ORM mete la consulta original en una subconsulta y hace el JOIN fuera (`_should_nest_selectable` y `_compound_eager_statement`, en `sqlalchemy/orm/context.py`):

```python
paginada = select(Autor).options(joinedload(Autor.libros)).order_by(Autor.id).limit(2)
sql = consultas(lambda s: s.scalars(paginada).unique().all())
print(sql[0].split(" LEFT")[0])  # => SELECT anon_1.id, anon_1.nombre, libros_1.id AS id_1, libros_1.titulo, libros_1.anio, libros_1.autor_id FROM (SELECT autores.id AS id, autores.nombre AS nombre FROM autores ORDER BY autores.id LIMIT ? OFFSET ?) AS anon_1
```

Correcto, pero es otra consulta, con otro plan. Igual con `DISTINCT` y `GROUP BY`.

`joinedload` brilla en **muchos a uno**: no multiplica filas y ahorra una consulta; con la FK `NOT NULL`, `innerjoin=True` usa un `JOIN` normal. Para **colecciones** suele ganar `selectinload`: no repite el padre por cada hijo (con tres colecciones unidas, el producto cartesiano se dispara), no interfiere con `LIMIT` y funciona con `yield_per`.

## `subqueryload` e `immediateload`

Las otras dos estrategias de carga ansiosa son menos frecuentes:

```python
pocos = select(Autor).where(Autor.id < 3)
sql = consultas(lambda s: [len(a.libros) for a in s.scalars(pocos.options(subqueryload(Autor.libros)))])
print(len(sql))  # => 2
print("FROM (SELECT autores.id AS autores_id FROM autores WHERE autores.id < ?) AS anon_1" in sql[1])  # => True
```

`subqueryload` **repite la consulta original** como subconsulta y hace JOIN con ella: la ejecuta dos veces (cara si es compleja) y no funciona con `yield_per`. La documentación actual la presenta como heredada, superada por `selectinload`.

`immediateload` lanza la consulta perezosa de siempre al cargar cada objeto: sigue siendo N+1, solo que anticipado.

## `contains_eager`: aprovechar tu propio JOIN

A veces ya tienes el JOIN porque filtras por la relación: "autores con sus libros desde 2004". `contains_eager` le dice al ORM que rellene `Autor.libros` con las columnas de `Libro` que ya van en la consulta:

```python
recientes = (
    select(Autor).join(Autor.libros).where(Libro.anio >= 2004)
    .options(contains_eager(Autor.libros)).order_by(Autor.id)
)
with Session(engine) as s, capturar(engine) as sql:
    autores = s.scalars(recientes).unique().all()
    resumen = {a.nombre: [l.titulo for l in a.libros] for a in autores}
print(len(sql))  # => 1
print(resumen)  # => {'autor1': ['L1-1', 'L1-2'], 'autor2': ['L2-0'], 'autor3': ['L3-2'], 'autor4': ['L4-0', 'L4-1']}
```

Una consulta, y `autor1.libros` tiene **dos** libros, no tres: la colección refleja el filtro. Es lo que querías aquí, pero el objeto se queda así en el mapa de identidad, y una consulta posterior con `selectinload` **no** lo arregla, porque el ORM no sobrescribe atributos ya cargados (capítulo 15). Hace falta `populate_existing`:

```python
with Session(engine) as s:
    autor1 = s.scalars(recientes).unique().first()
    otra_vez = select(Autor).where(Autor.id == 1).options(selectinload(Autor.libros))
    print(len(s.scalars(otra_vez).one().libros))  # => 2
    refrescada = otra_vez.execution_options(populate_existing=True)
    print(len(s.scalars(refrescada).one().libros))  # => 3
```

Es un bug realista: un paso de la petición carga autores filtrados para un informe y otro, con la misma sesión, calcula `len(autor.libros)`. El número sale mal sin nada raro en el log. Usa `contains_eager` con filtro en sesiones cortas, o `populate_existing` después.

## `raiseload`: que el N+1 sea un error

Contar consultas en los tests detecta el N+1 (ejercicio 2 del capítulo 23 de *FastAPI por dentro*). `raiseload` lo impide en el momento: una carga perezosa en una relación marcada así lanza una excepción en vez de ir a la base de datos.

```python
from sqlalchemy.exc import InvalidRequestError

with Session(engine) as s:
    autor = s.scalars(select(Autor).options(raiseload("*"))).first()
    try:
        autor.libros
    except InvalidRequestError as e:
        print(e)  # => 'Autor.libros' is not available due to lazy='raise'
```

`raiseload("*")` se aplica a **todas** las relaciones sin otra opción en la consulta. En una API se combina con lo que sí quieres: `options(selectinload(Autor.libros), raiseload("*"))`. Si alguien añade `editorial` al modelo de respuesta de Pydantic sin su opción de carga, falla el primer test en lugar de multiplicarse las consultas en producción. Por dentro, `_LazyLoader` comprueba `_raise_always` antes de emitir SQL y llama a `_invoke_raise_load`. Más estricto aún es `relationship(lazy="raise")` en el modelo, que obliga a cada consulta a decir lo que carga.

Con `sql_only=True` (o `lazy="raise_on_sql"`) solo protesta si hiciera falta **SQL**: un muchos a uno con el destino en el mapa de identidad (`use_get`) se resuelve sin error:

```python
with Session(engine) as s:
    autores = s.scalars(select(Autor)).all()  # guardados en una variable: ver abajo
    con_red = select(Libro).options(raiseload(Libro.autor, sql_only=True))
    libro = s.scalars(con_red).first()
    with capturar(engine) as sql:
        nombre = libro.autor.nombre
    print(nombre, len(sql))  # => autor1 0
```

La variable `autores` no sobra. El mapa de identidad guarda referencias **débiles** (capítulo 15): si descartas la lista, los autores se recolectan, `use_get` no los encuentra y `raiseload` salta. Lo mismo existe para columnas: `defer(Libro.titulo, raiseload=True)` o `load_only(..., raiseload=True)` convierten en error la carga perezosa de una columna diferida.

Un cambio de la 2.1: si un objeto se carga por dos caminos en la misma consulta (de nivel superior y a través de `Libro.autor`), sus opciones de carga ya no dependen de qué camino procese el ORM el último: gana siempre el **menos profundo**.

## Resultados en el estilo 2.x

En el estilo 2.x, `Session.execute()` devuelve un `Result` de **filas** (`Row`), como en Core (capítulo 12), y las entidades son columnas de esa fila:

```python
with Session(engine) as s:
    fila = s.execute(select(Autor).where(Autor.id == 1)).one()
    print(type(fila).__name__, fila._fields, fila[0].nombre)  # => Row ('Autor',) autor1
    por_autor = select(Autor.nombre, func.count(Libro.id)).join(Autor.libros).group_by(Autor.id).limit(2)
    print(s.execute(por_autor).all())  # => [('autor1', 3), ('autor2', 3)]
    print(s.scalars(select(Autor.nombre).where(Autor.id < 3)).all())  # => ['autor1', 'autor2']
    print(s.scalar(select(func.count()).select_from(Libro)))  # => 15
    print(s.scalars(select(Autor).where(Autor.id == 99)).one_or_none())  # => None
    print(s.execute(select(Autor.id, Autor.nombre).limit(1)).mappings().all())  # => [{'id': 1, 'nombre': 'autor1'}]
```

- `execute()` devuelve filas; `scalars()` devuelve la primera columna de cada una, que es lo que quieres casi siempre que seleccionas una entidad; `scalar()` devuelve el primer valor de la primera fila.
- `.all()`, `.first()`, `.one()` (exactamente una o excepción: `NoResultFound`, `MultipleResultsFound`), `.one_or_none()`, `.mappings()` (diccionarios), `.partitions()` y `.unique()` son métodos de `Result`.
- `session.get(Autor, 1)` busca primero en el mapa de identidad y solo consulta si no está. Admite `options=[selectinload(...)]`, pero si el objeto ya estaba en la sesión las opciones **no se aplican** (no hay consulta en la que aplicarlas); un `select()` con las mismas opciones sí completa lo que falta (ejercicio 3 del capítulo 20).

En la 2.1, `Row` y `Result` son genéricos por columna: `s.execute(select(Autor.nombre, func.count(...)))` se tipa como `Result[str, int]`, y el *type checker* sabe qué hay en cada posición. Y el ORM procesa internamente las filas como tuplas simples, sin construir objetos `Row`, lo que según el changelog acelera la carga de entidades entre un 3 % y un 16 %.

## Paginar: `OFFSET` frente a *keyset*

La paginación con `OFFSET` es la que escribe casi todo el mundo, asistentes de código incluidos:

```py
pagina = select(Libro).order_by(Libro.anio, Libro.id).limit(20).offset(20 * numero)
```

Tiene dos problemas. Para darte la página 5.000, la base de datos produce y descarta las 100.000 filas anteriores: el coste crece con la página. Y si entre la página 3 y la 4 alguien inserta un libro que cae antes, las filas se desplazan y el cliente **ve repetida** una (o se salta una si se borra).

La paginación *keyset* (o por cursor) pide "las siguientes a la última que viste". El cursor son los valores del `ORDER BY` de la última fila, que debe ser **único** (de ahí el `id` como desempate), y la comparación de tuplas `(anio, id) > (?, ?)` expresa "después de esta posición":

```python
def pagina_keyset(s, despues_de=None, tamano=4):
    q = select(Libro).order_by(Libro.anio, Libro.id).limit(tamano)
    if despues_de is not None:
        q = q.where(tuple_(Libro.anio, Libro.id) > despues_de)
    return s.scalars(q).all()

def pagina_offset(s, numero, tamano=4):
    return s.scalars(select(Libro).order_by(Libro.anio, Libro.id).offset(numero * tamano).limit(tamano)).all()

with Session(engine) as s:
    paginas, cursor = [], None
    while libros := pagina_keyset(s, cursor):
        paginas.append([l.id for l in libros])
        cursor = (libros[-1].anio, libros[-1].id)
    print(paginas)  # => [[5, 12, 6, 13], [7, 14, 1, 8], [15, 2, 9, 3], [10, 4, 11]]
    print(paginas == [[l.id for l in pagina_offset(s, n)] for n in range(4)])  # => True
    with capturar(engine) as sql:
        pagina_keyset(s, (2002, 8))
print(sql[0].split(" WHERE ")[1])  # => (libros.anio, libros.id) > (?, ?) ORDER BY libros.anio, libros.id LIMIT ? OFFSET ?
```

(El `OFFSET ?` vale 0: el dialecto de SQLite siempre lo escribe con `LIMIT`.) Con un índice sobre `(anio, id)`, cada página cuesta lo mismo, y las inserciones no desplazan nada: el cursor apunta a un valor, no a una posición. A cambio, no puedes saltar a "la página 37", y el cursor viaja al cliente (en una API, como `next_cursor` codificado). La comparación de tuplas funciona en PostgreSQL, MySQL y SQLite (desde la 3.15); si no, se escribe `anio > :a OR (anio = :a AND id > :i)`.

Para **recorrer** una tabla entera (una exportación), `yield_per` trae las filas por lotes, y `selectinload` carga las relaciones lote a lote:

```python
with Session(engine) as s, capturar(engine) as sql:
    total = sum(len(a.libros) for a in s.scalars(
        select(Autor).options(selectinload(Autor.libros)).execution_options(yield_per=2)))
print(total, len(sql))  # => 15 4
```

Una consulta de autores servida en lotes de dos, y una de libros por lote. Con `joinedload` sobre una colección no se puede (*"Can't use yield_per with eager loaders that require uniquing or row buffering"*): el ORM necesita todas las filas de un padre antes de entregarlo. En PostgreSQL, `yield_per` usa además un cursor de servidor, y la memoria no crece con la tabla.

## Resumen

- `lazy="select"` (por defecto) lanza una consulta por objeto al leer la relación. En **muchos a uno**, `use_get` consulta primero el mapa de identidad: un N+1 de libros → autor cuesta "autores distintos + 1".
- `selectinload`: una consulta extra por relación, con `IN` sobre las claves de los padres, sin volver a unir con el padre (*omit_join*). Trocea de 500 en 500; la 2.1 añade `chunksize`. Las consultas crecen con la **profundidad**, no con las filas.
- `joinedload`: un `LEFT OUTER JOIN` con alias anónimo, que no altera qué devuelve la consulta. Exige `.unique()` con colecciones, se envuelve en una subconsulta con `LIMIT` y es ideal en muchos a uno (`innerjoin=True` si la FK es `NOT NULL`).
- `subqueryload` repite la consulta original; `immediateload` es N+1 anticipado. Casi siempre, `selectinload` es mejor.
- `contains_eager` rellena la relación con tu propio JOIN. Si filtras, la colección queda incompleta en el mapa de identidad; `populate_existing` la corrige.
- `raiseload("*")` (o `lazy="raise"`) convierte cualquier carga perezosa no prevista en un error; `sql_only=True` solo si hiciera falta SQL.
- `execute()` da filas, `scalars()` entidades; `.unique()`, `.one()`, `.one_or_none()`, `.mappings()`. En 2.1, `Row` y `Result` están tipados por columna.
- Pagina por *keyset* (`tuple_(...) > cursor`, con un orden único) cuando el volumen es grande o los datos cambian; recorre tablas enteras con `yield_per` + `selectinload`.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Una consulta carga 200 libros, y una plantilla lee <code>libro.autor.nombre</code> para cada uno. El log muestra 31 consultas. ¿Por qué no son 201? ¿Y por qué <code>selectinload(Libro.autor)</code> las reduce a 2, pero <code>joinedload(Libro.autor)</code> a 1?</summary>

`Libro.autor` es muchos a uno y su condición es "clave primaria de `autores` = `libros.autor_id`", así que `_LazyLoader` usa `use_get`: antes de consultar, busca el autor en el mapa de identidad. Solo emite SQL la primera vez que aparece cada autor: 31 consultas significa 30 autores distintos más la consulta de libros. `selectinload` reúne los `autor_id` de los 200 libros (sin repetidos, y sin los que ya estén en la sesión) y lanza una sola consulta `autores.id IN (...)`: dos en total. `joinedload` mete los autores en la consulta de libros con un JOIN; como cada libro tiene como mucho un autor, no multiplica filas, y todo llega en una consulta. Para muchos a uno, `joinedload` (con `innerjoin=True` si la FK es `NOT NULL`) es la opción natural.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe una consulta que cargue los autores con sus libros y las reseñas de cada libro, que falle si alguien accede a cualquier otra relación, y comprueba con <code>capturar</code> cuántas consultas emite.</summary>

```python
consulta = select(Autor).options(
    selectinload(Autor.libros).selectinload(Libro.resenas),
    raiseload("*"),
)
with Session(engine) as s, capturar(engine) as sql:
    autores = s.scalars(consulta).all()
    notas = sum(r.nota for a in autores for l in a.libros for r in l.resenas)
    try:
        autores[0].libros[0].resenas[0].libro
        print("sin error")
    except InvalidRequestError:
        print("raiseload ha saltado")  # => raiseload ha saltado
print(notas, len(sql))  # => 30 3
```

Tres consultas: autores, libros (`IN` con 5 claves) y reseñas (`IN` con 15), independientemente del número de filas. `raiseload("*")` se aplica a las relaciones **sin opción propia** de cada entidad cargada, y llega también a las entidades cargadas por `selectinload`: `Resena.libro` no tiene opción, así que leerlo lanza el error aunque, en realidad, ese libro ya esté en el mapa de identidad. Si quieres permitir esos muchos a uno resueltos sin SQL, usa `raiseload("*", sql_only=True)`.
</details>

<details class="ej" markdown="1">
<summary>3. Un endpoint de FastAPI devuelve <code>/libros?pagina=N</code> con <code>offset(N * 50)</code>. Con 3 millones de filas, las páginas altas tardan segundos, y una app móvil con scroll infinito muestra libros repetidos. Diseña el cambio de API y la consulta.</summary>

Los dos síntomas vienen del `OFFSET`: la base de datos genera y descarta `N * 50` filas en cada petición (el coste crece con `N`), y las inserciones durante el scroll desplazan las filas de página, de modo que la siguiente repite el último libro que ya se mostró.

Cambia el contrato a un cursor: la respuesta incluye `next_cursor`, que codifica los valores del orden de la última fila (por ejemplo, `base64("2024|123456")` para `(anio, id)`), y la petición siguiente envía `?cursor=...`. La consulta es la de `pagina_keyset`: `order_by(Libro.anio, Libro.id)`, `where(tuple_(Libro.anio, Libro.id) > (anio, id))` y `limit(50)`. Valida el cursor al decodificarlo (es una entrada del usuario: un modelo de Pydantic con los dos campos tipados encaja bien) y crea un índice sobre `(anio, id)` con su migración de Alembic, para que cada página sea un recorrido corto del índice. Si el cliente necesita "ir a la página 37", la paginación por cursor no lo da; en un scroll infinito no hace falta. Comprueba que no te dejas el desempate `id`: con solo `anio`, los libros del mismo año en el límite entre páginas se perderían o duplicarían.
</details>
