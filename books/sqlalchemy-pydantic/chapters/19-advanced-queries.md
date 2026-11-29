# Consultas avanzadas

Con `select(Modelo).where(...)` y las opciones de carga del capítulo 18 cubres la mayoría de los endpoints. El resto (informes, rankings, árboles, importaciones masivas, sincronizaciones) es donde la gente abandona el ORM por un `text()` o, peor, donde un bucle de Python hace en diez mil viajes lo que la base de datos hace en uno. SQLAlchemy expresa todo eso con el árbol de expresiones del capítulo 12.

Vas a escribir joins, subconsultas, CTE recursivas, funciones de ventana, escrituras en bloque y *upserts*, ver su SQL en SQLite y en PostgreSQL, entender cómo agrupa SQLAlchemy los `INSERT` (*insertmanyvalues*) y por qué no igual en todas las bases de datos, y terminar con las propiedades híbridas.

## El esquema de trabajo

Autores, libros con precio y categorías en árbol, y el capturador de SQL de los capítulos anteriores:

```python
from contextlib import contextmanager
from decimal import Decimal
from sqlalchemy import (
    ForeignKey, Numeric, create_engine, delete, event, exists, func, insert, literal, select, update,
)
from sqlalchemy.dialects import postgresql
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, aliased, mapped_column, relationship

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

def pg(stmt):
    return " ".join(str(stmt.compile(dialect=postgresql.dialect())).split())

class Base(DeclarativeBase):
    pass

class Autor(Base):
    __tablename__ = "autores"
    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(unique=True)
    libros: Mapped[list["Libro"]] = relationship(back_populates="autor")

class Libro(Base):
    __tablename__ = "libros"
    id: Mapped[int] = mapped_column(primary_key=True)
    titulo: Mapped[str]
    anio: Mapped[int]
    precio: Mapped[Decimal] = mapped_column(Numeric(8, 2))
    autor_id: Mapped[int] = mapped_column(ForeignKey("autores.id"))
    autor: Mapped[Autor] = relationship(back_populates="libros")

class Categoria(Base):
    __tablename__ = "categorias"
    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str]
    padre_id: Mapped[int | None] = mapped_column(ForeignKey("categorias.id"))

engine = create_engine("sqlite://")
Base.metadata.create_all(engine)
s = Session(engine)
s.add_all([Autor(id=1, nombre="Ana"), Autor(id=2, nombre="Luis"), Autor(id=3, nombre="Marta")])
s.add_all([
    Libro(id=1, titulo="Raíces", anio=2019, precio=Decimal("18.00"), autor_id=1),
    Libro(id=2, titulo="Ramas", anio=2021, precio=Decimal("21.50"), autor_id=1),
    Libro(id=3, titulo="Hojas", anio=2024, precio=Decimal("24.00"), autor_id=1),
    Libro(id=4, titulo="Puertos", anio=2020, precio=Decimal("15.00"), autor_id=2),
    Libro(id=5, titulo="Faros", anio=2023, precio=Decimal("19.90"), autor_id=2),
])
s.add_all([
    Categoria(id=1, nombre="Informática", padre_id=None),
    Categoria(id=2, nombre="Bases de datos", padre_id=1),
    Categoria(id=3, nombre="PostgreSQL", padre_id=2),
    Categoria(id=4, nombre="SQLite", padre_id=2),
    Categoria(id=5, nombre="Redes", padre_id=1),
])
s.commit()
```

`pg()` compila con el dialecto de PostgreSQL sin conectarse a nada. (Además, ejecuté a mano las consultas de lectura del capítulo contra PostgreSQL 18, con los mismos resultados.)

## Joins: por relación, por condición y con alias

`join()` acepta una relación, y entonces la condición sale de los pares de sincronización (capítulo 17), o una entidad y una condición explícita:

```python
por_relacion = select(Autor.nombre, Libro.titulo).join(Autor.libros).where(Libro.anio >= 2023)
print(s.execute(por_relacion.order_by(Libro.id)).all())  # => [('Ana', 'Hojas'), ('Luis', 'Faros')]

con_condicion = select(Autor.nombre, func.count(Libro.id)).outerjoin(Libro, Libro.autor_id == Autor.id)
print(s.execute(con_condicion.group_by(Autor.id).order_by(Autor.id)).all())  # => [('Ana', 3), ('Luis', 2), ('Marta', 0)]
```

Columnas sueltas devuelven filas, sin pasar por el mapa de identidad: lo más barato para informes. `outerjoin` hace aparecer a Marta con 0 libros, y por eso se cuenta `count(Libro.id)`: su fila tiene `libros` a `NULL`, y `count(*)` la contaría como 1.

Una tabla dos veces en la misma consulta necesita un alias, `aliased()`. Por ejemplo, cada libro con los posteriores del mismo autor:

```python
posterior = aliased(Libro, name="posterior")
pares = (
    select(Libro.titulo, posterior.titulo)
    .join(posterior, (posterior.autor_id == Libro.autor_id) & (posterior.anio > Libro.anio))
    .order_by(Libro.id, posterior.id)
)
print(s.execute(pares).all())  # => [('Raíces', 'Ramas'), ('Raíces', 'Hojas'), ('Ramas', 'Hojas'), ('Puertos', 'Faros')]
```

`aliased(Libro)` es un `AliasedClass`: se comporta como la clase (`posterior.titulo`, `posterior.autor`…) pero apunta a `libros AS posterior`, y las entidades que devuelve son `Libro` normales.

## Subconsultas: escalares, en el FROM y `EXISTS`

Tres formas de usar una subconsulta, tres métodos:

```python
n_libros = (
    select(func.count(Libro.id)).where(Libro.autor_id == Autor.id).correlate(Autor).scalar_subquery()
)
q = select(Autor.nombre, n_libros.label("n")).order_by(Autor.id)
print(s.execute(q).all())  # => [('Ana', 3), ('Luis', 2), ('Marta', 0)]
print(pg(q))  # => SELECT autores.nombre, (SELECT count(libros.id) AS count_1 FROM libros WHERE libros.autor_id = autores.id) AS n FROM autores ORDER BY autores.id
```

`scalar_subquery()` convierte un `SELECT` de un valor en una **expresión** utilizable como columna o en un `WHERE`. Como menciona `Autor.id`, en vez de añadir `autores` a su FROM, se **correlaciona** con la consulta exterior: un recuento por autor. Es automático; `.correlate(Autor)` lo hace explícito por si la subconsulta se reutiliza en otro contexto.

`subquery()` va en el FROM, con sus columnas en `.c`:

```python
medias = (
    select(Libro.autor_id, func.avg(Libro.precio).label("media"))
    .group_by(Libro.autor_id)
    .subquery("medias")
)
caros = (
    select(Libro.titulo)
    .join(medias, medias.c.autor_id == Libro.autor_id)
    .where(Libro.precio > medias.c.media)
    .order_by(Libro.id)
)
print(s.scalars(caros).all())  # => ['Ramas', 'Hojas', 'Faros']
```

Libros más caros que la media de su autor. Y para "autores con algún libro anterior a 2020" basta `EXISTS`, que se corta en la primera coincidencia; las relaciones lo generan con `any()` (y `has()` en muchos a uno):

```python
con_antiguos = select(Autor.nombre).where(Autor.libros.any(Libro.anio < 2020))
print(s.scalars(con_antiguos).all())  # => ['Ana']
print(pg(con_antiguos))  # => SELECT autores.nombre FROM autores WHERE EXISTS (SELECT 1 FROM libros WHERE autores.id = libros.autor_id AND libros.anio < %(anio_1)s::INTEGER)
sin_libros = select(Autor.nombre).where(~exists().where(Libro.autor_id == Autor.id))
print(s.scalars(sin_libros).all())  # => ['Marta']
```

Al revisar código: `select(Autor).join(Autor.libros).where(Libro.anio < 2020)` también filtra, pero devuelve **un autor por cada libro** que cumple, y acaba pidiendo un `distinct()`. `EXISTS` no duplica.

## CTE: subconsultas con nombre y recursión

Una CTE (`WITH nombre AS (...)`) es una subconsulta con nombre; sin recursión, `.cte()` sustituye a `.subquery()` y gana legibilidad. Lo insustituible es la **CTE recursiva**, que recorre jerarquías de profundidad desconocida (categorías, comentarios anidados, organigramas): un caso base y un paso que une la tabla con la propia CTE, con `UNION ALL`, repetido hasta que no salen filas nuevas:

```python
base = select(Categoria.id, Categoria.nombre, literal(0).label("nivel")).where(Categoria.padre_id.is_(None))
arbol = base.cte("arbol", recursive=True)
hija = aliased(Categoria)
arbol = arbol.union_all(
    select(hija.id, hija.nombre, arbol.c.nivel + 1).join(arbol, hija.padre_id == arbol.c.id)
)
filas = s.execute(select(arbol.c.nombre, arbol.c.nivel).order_by(arbol.c.nivel, arbol.c.id)).all()
print(filas)  # => [('Informática', 0), ('Bases de datos', 1), ('Redes', 1), ('PostgreSQL', 2), ('SQLite', 2)]
print(pg(select(arbol.c.nombre)).split(" SELECT arbol.nombre")[0])  # => WITH RECURSIVE arbol(id, nombre, nivel) AS (SELECT categorias.id AS id, categorias.nombre AS nombre, %(param_1)s::INTEGER AS nivel FROM categorias WHERE categorias.padre_id IS NULL UNION ALL SELECT categorias_1.id AS id, categorias_1.nombre AS nombre, arbol.nivel + %(nivel_1)s::INTEGER AS anon_1 FROM categorias AS categorias_1 JOIN arbol ON categorias_1.padre_id = arbol.id)
```

`base.cte(..., recursive=True)` crea la CTE con el caso base, cuyas columnas (`arbol.c.id`) ya sirven en el paso recursivo; el alias `hija` (que se compila como `categorias_1`) separa la tabla del paso de la del caso base. Si los datos tienen un ciclo por error, la recursión no termina: protégete con un `WHERE nivel < 20` o con la cláusula `CYCLE` de PostgreSQL 14+.

## Funciones de ventana

Un agregado con `GROUP BY` colapsa las filas. Una **función de ventana** calcula sobre un grupo **sin colapsarlas**: cada libro conserva su fila y sabe su posición entre los de su autor o el acumulado. Cualquier función se convierte en una con `.over()`:

```python
puesto = func.row_number().over(partition_by=Libro.autor_id, order_by=Libro.anio.desc()).label("puesto")
acumulado = func.sum(Libro.precio).over(partition_by=Libro.autor_id, order_by=Libro.anio).label("acumulado")
q = select(Libro.titulo, puesto, acumulado).order_by(Libro.autor_id, Libro.anio)
print([(t, p, str(a)) for t, p, a in s.execute(q)])  # => [('Raíces', 3, '18.00'), ('Ramas', 2, '39.50'), ('Hojas', 1, '63.50'), ('Puertos', 2, '15.00'), ('Faros', 1, '34.90')]
```

`partition_by` define los grupos y `order_by` el orden en cada uno. `row_number()` numera; `rank()` y `dense_rank()`, con empates; `sum()` con `order_by` acumula, porque el marco por defecto va del principio de la partición a la fila actual; `lag()`/`lead()` dan la fila anterior o siguiente.

El caso estrella es "los N primeros de cada grupo". No puedes filtrar por `puesto` en el mismo `WHERE`, porque la ventana se calcula **después** del `WHERE`: va en una subconsulta:

```python
ranking = select(Libro.id, puesto).subquery()
recientes = (
    select(Libro.titulo)
    .join(ranking, ranking.c.id == Libro.id)
    .where(ranking.c.puesto <= 2)
    .order_by(Libro.autor_id, Libro.anio.desc())
)
print(s.scalars(recientes).all())  # => ['Hojas', 'Ramas', 'Faros', 'Puertos']
```

Con `select(Libro)` en lugar de `Libro.titulo`, se combina con las opciones de carga del capítulo 18. Para "el primero de cada grupo", PostgreSQL tiene `DISTINCT ON`, que la 2.1 escribe con la extensión `distinct_on()` (`select().distinct(columna)` queda obsoleto):

```python
from sqlalchemy.dialects.postgresql import distinct_on

ultimo = select(Libro.autor_id, Libro.titulo).ext(distinct_on(Libro.autor_id)).order_by(Libro.autor_id, Libro.anio.desc())
print(pg(ultimo))  # => SELECT DISTINCT ON (libros.autor_id) libros.autor_id, libros.titulo FROM libros ORDER BY libros.autor_id, libros.anio DESC
```

## Escribir en bloque: el bulk del ORM 2.x

`session.add(Libro(**fila))` en un bucle crea un objeto por fila, con estado, identidad y eventos: para importar diez mil filas que no vas a tocar, sobra casi todo. En el estilo 2.x, la escritura en bloque es `Session.execute()` con un `insert()` **y una lista de diccionarios**:

```python
filas = [
    {"titulo": f"Serie {i}", "anio": 2025, "precio": Decimal("9.99"), "autor_id": 3}
    for i in range(1, 6)
]
with capturar(engine) as sql:
    s.execute(insert(Libro), filas)
print(sql)  # => ['INSERT INTO libros (titulo, anio, precio, autor_id) VALUES (?, ?, ?, ?)']
```

Una sentencia con el `executemany` del driver y ningún objeto. El ORM traduce atributos a columnas, aplica los `default` de Python y, con herencia (capítulo 14), reparte cada fila entre sus tablas (`_bulk_insert`, en `sqlalchemy/orm/bulk_persistence.py`).

Para recibir las claves, `RETURNING`. Como `executemany` no devuelve filas, *insertmanyvalues* reescribe la sentencia como `INSERT ... VALUES (...), (...) RETURNING ...`, en lotes de `insertmanyvalues_page_size` filas (1.000 por defecto):

```python
with capturar(engine) as sql:
    ids = s.scalars(insert(Libro).returning(Libro.id), filas[:3]).all()
print(ids)  # => [11, 12, 13]
print(sql)  # => ['INSERT INTO libros (titulo, anio, precio, autor_id) VALUES (?, ?, ?, ?), (?, ?, ?, ?), (?, ?, ?, ?) RETURNING id']
```

Con `returning(Libro)` recibes entidades ya en la sesión. Pero ni SQLite ni PostgreSQL prometen que `RETURNING` devuelva las filas **en el orden** de los `VALUES`. Si necesitas emparejarlas con tus entradas, pide `sort_by_parameter_order=True`, y SQLAlchemy cambia de estrategia según el dialecto:

```python
with capturar(engine) as sql:
    nuevos = s.scalars(insert(Libro).returning(Libro, sort_by_parameter_order=True), filas[:3]).all()
print([l.titulo for l in nuevos])  # => ['Serie 1', 'Serie 2', 'Serie 3']
print(len(sql), sql[0])  # => 3 INSERT INTO libros (titulo, anio, precio, autor_id) VALUES (?, ?, ?, ?) RETURNING id, titulo, anio, precio, autor_id
```

En SQLite, tres sentencias de una fila: no hay forma fiable de ordenar ese `RETURNING`. Lo mismo le pasa al *flush*, que necesita saber qué `id` es de cada objeto (ejercicio 1).

PostgreSQL declara un **centinela implícito** (`insertmanyvalues_implicit_sentinel`, en `dialects/postgresql/base.py`): SQLAlchemy numera las filas y reescribe la sentencia como `INSERT ... SELECT ... FROM (VALUES ...) ORDER BY sen_counter RETURNING ...`. Lo comprobé a mano con PostgreSQL 18 y psycopg 3 e `insertmanyvalues_page_size=3`: un `flush` de cinco autores emite dos sentencias, de 3 y 2 filas:

```sql
INSERT INTO c19_autores (nombre)
SELECT p0::VARCHAR FROM (VALUES (%(nombre__0)s::VARCHAR, 0), (%(nombre__1)s::VARCHAR, 1),
                                (%(nombre__2)s::VARCHAR, 2)) AS imp_sen(p0, sen_counter)
ORDER BY sen_counter RETURNING c19_autores.id, c19_autores.id AS id__1
```

La secuencia asigna las claves en el orden de `sen_counter`, y la columna repetida (`id AS id__1`) sirve para casar filas y parámetros. En la 2.1, una función de servidor monótona como `uuidv7()` de PostgreSQL 18 puede hacer de centinela con `monotonic=True`.

### UPDATE y DELETE en bloque

Hay dos formas de `UPDATE` en bloque. Con una **lista de diccionarios con la clave primaria**, un `UPDATE ... WHERE id = ?` por fila, en un `executemany`:

```python
with capturar(engine) as sql:
    s.execute(update(Libro), [{"id": 4, "precio": Decimal("14.00")}, {"id": 5, "precio": Decimal("18.90")}])
print(sql)  # => ['UPDATE libros SET precio=? WHERE libros.id = ?']
```

Con un **`WHERE`**, una sola sentencia. El problema es que los objetos ya cargados en la sesión no se enteran del cambio; de eso se encarga `synchronize_session`:

```python
raices = s.get(Libro, 1)
print(raices.precio)  # => 18.00
with capturar(engine) as sql:
    s.execute(update(Libro).where(Libro.anio < 2021).values(precio=Libro.precio * 2))
print(raices.precio, sql)  # => 36.00 ['UPDATE libros SET precio=(libros.precio * ?) WHERE libros.anio < ?']
with capturar(engine) as sql:
    s.execute(
        update(Libro).where(Libro.anio < 2021).values(precio=Libro.precio + 1)
        .execution_options(synchronize_session="fetch")
    )
print(raices.precio, sql)  # => 37.00 ['UPDATE libros SET precio=(libros.precio + ?) WHERE libros.anio < ? RETURNING id']
```

- `"evaluate"` (lo que elige `"auto"`, el defecto, cuando puede) evalúa el `WHERE` y el `SET` en Python sobre los objetos de la sesión; si no sabe, `"auto"` pasa a `"fetch"`.
- `"fetch"` pregunta qué filas ha tocado (con `RETURNING`, o un `SELECT` previo donde no existe) y las actualiza en la sesión.
- `False` no sincroniza: correcto si esos objetos no están cargados o vas a cerrar la sesión.

`delete()` funciona igual, y ambas aceptan `.returning()` (PostgreSQL, SQLite 3.35+):

```python
borrados = s.execute(delete(Libro).where(Libro.autor_id == 3).returning(Libro.titulo)).scalars().all()
print(len(borrados), borrados[0])  # => 11 Serie 1
```

Ninguna dispara eventos por objeto (`before_delete`…) ni las cascadas del capítulo 17: un `delete()` en bloque de autores no borra sus libros salvo con `ON DELETE CASCADE` en la base de datos. Tenlo en cuenta al sustituir un bucle de `session.delete()`.

## *Upserts*: insertar o actualizar en una sentencia

"Si existe, actualízalo; si no, créalo" con `SELECT` y luego `INSERT` tiene una carrera: dos peticiones ven a la vez que no existe (capítulo 16). `INSERT ... ON CONFLICT` lo resuelve de forma atómica. No es estándar, así que el constructor es del dialecto (`sqlalchemy.dialects.sqlite.insert`, `sqlalchemy.dialects.postgresql.insert`), con la misma API:

```python
from sqlalchemy.dialects.sqlite import insert as sqlite_insert

stmt = sqlite_insert(Autor).values([{"nombre": "Ana"}, {"nombre": "Nora"}])
stmt = stmt.on_conflict_do_update(
    index_elements=[Autor.nombre],
    set_={"nombre": stmt.excluded.nombre + " (rev.)"},
)
print(s.execute(stmt.returning(Autor.id, Autor.nombre)).all())  # => [(1, 'Ana (rev.)'), (4, 'Nora')]
```

`index_elements` indica la restricción única del conflicto; `stmt.excluded` es la fila que **se intentó** insertar. `on_conflict_do_nothing()` ignora las filas en conflicto. En PostgreSQL:

```python
from sqlalchemy.dialects.postgresql import insert as pg_insert

stmt = pg_insert(Autor).values([{"nombre": "Ana"}, {"nombre": "Nora"}])
stmt = stmt.on_conflict_do_update(index_elements=[Autor.nombre], set_={"nombre": stmt.excluded.nombre + "!"})
print(pg(stmt.returning(Autor.id)))  # => INSERT INTO autores (nombre) VALUES (%(nombre_m0)s::VARCHAR), (%(nombre_m1)s::VARCHAR) ON CONFLICT (nombre) DO UPDATE SET nombre = (excluded.nombre || %(nombre_1)s::VARCHAR) RETURNING autores.id
```

Ejecutada a mano en PostgreSQL 18, con Ana (id 1) y otros cuatro autores ya en la tabla:

```py
print(session.execute(stmt.returning(Autor.id, Autor.nombre)).all())
# [(1, 'Ana!'), (7, 'Nuevo')]
```

¿Por qué 7 y no 6? PostgreSQL **consume un valor de la secuencia** por cada fila que intenta insertar, también la que acaba en conflicto: tras un *upsert* habrá huecos en los `id`.

Con `returning(Autor)` obtienes entidades, pero las que ya estaban en la sesión no se sobrescriben sin `populate_existing=True` (capítulo 18). Y desde la 2.0.47, si el `SET` usa parámetros enlazados en vez de `excluded.<columna>`, *insertmanyvalues* envía las filas de una en una.

## Propiedades híbridas: una regla, dos mundos

El precio con IVA (el 4 % de los libros en España) lo quieres en Python y en SQL, para filtrar y ordenar; escrito dos veces, acabará divergiendo. `hybrid_property` es un descriptor (capítulo 12 de *Python por dentro*) que actúa distinto desde la **instancia** y desde la **clase**:

```python
from sqlalchemy.ext.hybrid import hybrid_property

class LibroConIva(Libro):
    @hybrid_property
    def precio_con_iva(self) -> Decimal:
        return (self.precio * Decimal("1.04")).quantize(Decimal("0.01"))

    @precio_con_iva.inplace.expression
    @classmethod
    def _precio_con_iva_sql(cls):
        return func.round(cls.precio * Decimal("1.04"), 2)

hojas = s.get(LibroConIva, 3)
print(hojas.precio_con_iva)  # => 24.96
print(pg(select(LibroConIva.titulo).where(LibroConIva.precio_con_iva > 20)))  # => SELECT libros.titulo FROM libros WHERE round(libros.precio * %(precio_1)s, %(round_1)s::INTEGER) > %(round_2)s::INTEGER
print(s.scalars(select(LibroConIva.titulo).where(LibroConIva.precio_con_iva > 20)).all())  # => ['Raíces', 'Ramas', 'Hojas', 'Puertos']
```

Desde la instancia, `__get__` llama a la función con `self` y da un `Decimal`; desde la clase, llama a la `expression` con `cls`, y como `cls.precio` es un `InstrumentedAttribute`, sale una expresión SQL. Con una sola fórmula válida en ambos mundos bastaría el primer método; aquí hacen falta dos porque `quantize` no existe en SQL. `.inplace` modifica la propiedad en sitio, para que los *type checkers* no vean dos funciones con el mismo nombre. (`LibroConIva` es una subclase sin tabla propia, herencia de tabla única del capítulo 14, solo para no reescribir el modelo.)

Una híbrida admite *setter*, `update_expression` para el `SET` de un `UPDATE` en bloque y, en la 2.1, `bulk_dml` para rellenar filas de un `insert()` en bloque. Si la regla necesita otras tablas, una `column_property` con subconsulta escalar (como `n_libros`) suele ser más clara.

## Resumen

- `join()` acepta una relación o una condición; `outerjoin()` conserva las filas sin pareja (cuenta con `count(columna)`, no con `count(*)`). Una tabla dos veces en la misma consulta necesita `aliased()`.
- Subconsultas: `scalar_subquery()` para una expresión (correlacionada con la consulta exterior), `subquery()` para el FROM (columnas en `.c`) y `exists()`/`any()`/`has()` para "existe alguna fila", sin duplicar resultados.
- `.cte()` da subconsultas con nombre; `cte(recursive=True)` + `union_all` recorre jerarquías. Cuidado con los ciclos en los datos.
- `.over(partition_by=..., order_by=...)` convierte una función en función de ventana; para filtrar por su resultado, envuélvela en una subconsulta. En PostgreSQL, `distinct_on()` (2.1) para "el primero de cada grupo".
- `session.execute(insert(Modelo), lista_de_dicts)` es el bulk del ORM 2.x. Con `RETURNING`, *insertmanyvalues* agrupa filas en lotes; con orden garantizado (`sort_by_parameter_order`, o el *flush*), PostgreSQL usa un centinela y sigue agrupando, SQLite va fila a fila.
- `update()` con lista de diccionarios con clave primaria es un `executemany`; con `WHERE`, una sentencia, sincronizada con la sesión según `synchronize_session` (`auto`/`evaluate`/`fetch`/`False`). No disparan eventos por objeto ni cascadas del ORM.
- *Upsert* atómico con el `insert` del dialecto y `on_conflict_do_update`/`on_conflict_do_nothing`; `excluded` es la fila propuesta. En PostgreSQL, cada intento consume un valor de secuencia.
- `hybrid_property` escribe una regla una vez para instancia y clase; si el SQL difiere, `.inplace.expression`.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Comprueba cuántas sentencias emite en SQLite un <code>flush</code> de cuatro libros nuevos añadidos con <code>add_all</code>, y explica la diferencia con <code>session.execute(insert(Libro), filas)</code>. ¿Qué cambiaría en PostgreSQL?</summary>

```python
with Session(engine) as s2, capturar(engine) as sql:
    s2.add_all([Libro(titulo=f"Lote {i}", anio=2026, precio=Decimal("5"), autor_id=2) for i in range(4)])
    s2.flush()
    print(len(sql))  # => 4
    print(sql[0])  # => INSERT INTO libros (titulo, anio, precio, autor_id) VALUES (?, ?, ?, ?) RETURNING id
    s2.rollback()
```

Cuatro sentencias de una fila. El *flush* necesita asignar a cada objeto **su** `id`, así que exige un `RETURNING` ordenado, y SQLite, sin centinela implícito, cae a una fila por sentencia. `session.execute(insert(Libro), filas)` no necesita las claves: un `executemany` sin `RETURNING`. En PostgreSQL, el *flush* agrupa las cuatro filas con el centinela `sen_counter` y la diferencia es mucho menor: mide el rendimiento de las cargas masivas en la base de datos de producción, no en SQLite.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe una consulta que devuelva, para cada autor que tenga libros, su nombre, su número de libros y el título de su libro más caro, en una sola sentencia y sin <code>DISTINCT ON</code>.</summary>

```python
puesto_precio = func.row_number().over(partition_by=Libro.autor_id, order_by=Libro.precio.desc()).label("p")
total = func.count().over(partition_by=Libro.autor_id).label("total")
por_libro = select(Libro.autor_id, Libro.titulo, puesto_precio, total).subquery()
q = (
    select(Autor.nombre, por_libro.c.total, por_libro.c.titulo)
    .join(por_libro, por_libro.c.autor_id == Autor.id)
    .where(por_libro.c.p == 1)
    .order_by(Autor.id)
)
print(s.execute(q).all())  # => [('Ana', 3, 'Hojas'), ('Luis', 2, 'Faros')]
```

Dos ventanas sobre la misma partición: `row_number()` por precio descendente marca con 1 el más caro, y `count()` sin `order_by` cuenta la partición entera (con `order_by` sería acumulado). Van en una subconsulta porque no se filtra por una ventana en su propio `WHERE`; fuera se toma la fila 1 y el nombre del autor. Los autores sin libros no salen por el JOIN interno; con `outerjoin` y `p == 1` en el `ON`, saldrían con `None`.
</details>

<details class="ej" markdown="1">
<summary>3. Un proceso nocturno sincroniza 200.000 productos desde un ERP: para cada uno hace <code>session.get()</code>, y si no existe, <code>session.add()</code>; si existe, asigna los campos. Tarda 40 minutos y, cuando lo lanzan dos veces a la vez, falla con violaciones de unicidad. Rediséñalo.</summary>

Hasta 200.000 `SELECT` (uno por `get`), 200.000 objetos con estado e historia y su *flush*. Y "comprobar y luego insertar" no es atómico: dos ejecuciones ven el producto como inexistente, lo insertan las dos y la segunda choca con la restricción única.

Delega en la base de datos con un *upsert* en bloque: lee el ERP por lotes de, por ejemplo, 5.000 filas, valídalas en la frontera (un `TypeAdapter(list[ProductoERP])`, capítulo 24) y ejecuta por lote `pg_insert(Producto).values(lote).on_conflict_do_update(index_elements=[Producto.sku], set_={c: stmt.excluded[c] for c in ("nombre", "precio", "stock")})`, con `excluded` en el `SET` para que *insertmanyvalues* siga agrupando. Sin objetos en la sesión no hay nada que sincronizar, y `ON CONFLICT` hace que dos ejecuciones concurrentes no se pisen (gana la última escritura). Haz `commit` por lote para no mantener abierta una transacción gigante.
</details>
