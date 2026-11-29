# Proyecto: un ORM de juguete

En este proyecto vas a construir un ORM mínimo sobre `sqlite3`, sin SQLAlchemy: clases que se mapean a tablas, una sesión que acumula cambios y los escribe en bloque, un mapa de identidad que garantiza un solo objeto por fila y una relación uno a muchos que se carga la primera vez que la lees. Son las cuatro ideas de la parte III: el mapeo con descriptores (capítulo 14), la unidad de trabajo y el mapa de identidad (capítulo 15), y la carga perezosa (capítulos 17 y 18). Para el mapeo vas a usar descriptores, `__set_name__` e `__init_subclass__` (capítulo 12 de *Python por dentro*), y para hablar con la base de datos, la DBAPI de `sqlite3` a pelo (capítulo 10).

Al terminar, el `Session` de SQLAlchemy dejará de ser una caja negra: verás por qué un `commit` sin cambios no ejecuta nada, por qué dos consultas devuelven el mismo objeto, por qué un `UPDATE` solo lleva las columnas que tocaste y por qué una relación perezosa puede hacer N+1 consultas.

!!! nota "Cómo hacer este proyecto"
    Hazlo **sin IA**. Las pistas de cada etapa están plegadas; ábrelas solo si te atascas. La solución completa está al final. Los modelos de las pruebas se definen dentro de `comprobar`, así que tu código solo tiene que ofrecer las cinco piezas que recibe: `Modelo`, `Columna`, `UnoAMuchos`, `Sesion` y `crear_tablas`.

## Qué vas a construir

```py
import sqlite3

class Autor(Modelo):
    __tabla__ = "autores"
    id = Columna(int, clave=True)
    nombre = Columna(str)
    pais = Columna(str, nulo=True)
    libros = UnoAMuchos("Libro", "autor_id")

class Libro(Modelo):
    __tabla__ = "libros"
    id = Columna(int, clave=True)
    titulo = Columna(str)
    autor_id = Columna(int)

conn = sqlite3.connect("biblioteca.db")
crear_tablas(conn, Autor, Libro)          # CREATE TABLE IF NOT EXISTS ...

s = Sesion(conn)
ana = Autor(nombre="Ana")                 # valida tipos: Autor(nombre=7) -> TypeError
s.add(ana)                                # no ejecuta nada todavía
s.flush()                                 # INSERT INTO autores ...; ana.id == 1
s.add(Libro(titulo="Redes", autor_id=ana.id))
s.commit()                                # INSERT del libro y COMMIT

ana.pais = "ES"
s.commit()                                # UPDATE autores SET pais = 'ES' WHERE id = 1
s.commit()                                # sin cambios: ni una sentencia

s2 = Sesion(conn)
a = s2.get(Autor, 1)                      # SELECT ... WHERE id = 1
a is s2.get(Autor, 1)                     # True, y sin otro SELECT: mapa de identidad
a.libros                                  # SELECT ... FROM libros WHERE autor_id = 1, solo la primera vez
s2.consultar(Libro, autor_id=1)           # [Libro(...)]: los mismos objetos que a.libros
```

## Las pruebas

Las pruebas cuentan las sentencias que llegan a SQLite con `Connection.set_trace_callback`, una función de `sqlite3` que recibe cada sentencia ya ejecutada con los parámetros sustituidos. Así comprueban no solo qué devuelve tu ORM, sino **cuántas consultas hace**, que es lo que de verdad distingue un ORM bueno de uno ingenuo.

```python
def comprobar(Modelo, Columna, UnoAMuchos, Sesion, crear_tablas):
    import os
    import sqlite3
    import tempfile

    class Autor(Modelo):
        __tabla__ = "autores"
        id = Columna(int, clave=True)
        nombre = Columna(str)
        pais = Columna(str, nulo=True)
        libros = UnoAMuchos("Libro", "autor_id")

    class Libro(Modelo):
        __tabla__ = "libros"
        id = Columna(int, clave=True)
        titulo = Columna(str)
        autor_id = Columna(int)

    sentencias = []

    def conectar(ruta):
        conn = sqlite3.connect(ruta)
        def anotar(sql):
            if sql.split(None, 1)[0].upper() in ("SELECT", "INSERT", "UPDATE", "DELETE"):
                sentencias.append(sql)
        conn.set_trace_callback(anotar)
        return conn

    def desde(marca, tipo=None):
        nuevas = sentencias[marca:]
        if tipo is not None:
            nuevas = [s for s in nuevas if s.split(None, 1)[0].upper() == tipo]
        return nuevas

    # Etapa 1: columnas con descriptores
    assert list(Autor._columnas) == ["id", "nombre", "pais"], Autor._columnas
    assert Autor._clave == "id" and Libro._tabla == "libros"
    a = Autor(nombre="Ana")
    assert a.id is None and a.pais is None and a.nombre == "Ana"
    for malos in ({"nombre": 7}, {}, {"nombre": "Ana", "edad": 30}, {"nombre": "Ana", "id": True}):
        try:
            Autor(**malos)
            raise AssertionError(f"debería fallar: {malos}")
        except TypeError:
            pass
    try:
        a.nombre = None
        raise AssertionError("nombre no admite None")
    except TypeError:
        pass
    assert a.nombre == "Ana", "un valor inválido no debe quedarse guardado"
    assert isinstance(Autor.nombre, Columna), "en la clase, el descriptor se devuelve a sí mismo"

    ruta = os.path.join(tempfile.mkdtemp(), "orm.db")
    conn = conectar(ruta)
    crear_tablas(conn, Autor, Libro)
    columnas = [fila[1] for fila in conn.execute("PRAGMA table_info(autores)")]
    assert columnas == ["id", "nombre", "pais"], columnas

    # Etapa 2 y 3: unidad de trabajo (add, flush, commit)
    s = Sesion(conn)
    ana = Autor(nombre="Ana")
    s.add(ana)
    s.add(ana)
    marca = len(sentencias)
    assert desde(marca) == [] and ana.id is None, "add no ejecuta SQL"
    s.flush()
    assert len(desde(marca, "INSERT")) == 1 and ana.id == 1
    marca = len(sentencias)
    s.flush()
    assert desde(marca) == [], "un segundo flush sin cambios no hace nada"
    s.add(Libro(titulo="Redes", autor_id=ana.id))
    s.add(Libro(titulo="Pools", autor_id=ana.id))
    s.commit()
    otra = sqlite3.connect(ruta)
    assert otra.execute("SELECT count(*) FROM libros").fetchone()[0] == 2, "commit confirma"

    marca = len(sentencias)
    ana.nombre = "Ana"
    s.commit()
    assert desde(marca, "UPDATE") == [], "asignar el mismo valor no ensucia el objeto"
    ana.pais = "ES"
    s.commit()
    updates = desde(marca, "UPDATE")
    assert len(updates) == 1 and "pais" in updates[0] and "nombre" not in updates[0], updates
    assert otra.execute("SELECT pais FROM autores").fetchone() == ("ES",)
    marca = len(sentencias)
    s.commit()
    assert desde(marca, "UPDATE") == [], "tras el flush, el objeto vuelve a estar limpio"

    # Etapa 4: mapa de identidad
    marca = len(sentencias)
    assert s.get(Autor, ana.id) is ana and desde(marca) == [], "lo insertado ya está en el mapa"
    s2 = Sesion(conectar(ruta))
    marca = len(sentencias)
    x = s2.get(Autor, 1)
    assert x is not ana and x.nombre == "Ana" and x.pais == "ES"
    assert s2.get(Autor, 1) is x
    assert len(desde(marca, "SELECT")) == 1, "la segunda vez no consulta"
    assert s2.get(Autor, 99) is None
    marca = len(sentencias)
    s2.commit()
    assert desde(marca, "UPDATE") == [], "cargar un objeto no lo ensucia"
    libros = s2.consultar(Libro, autor_id=1)
    assert [l.titulo for l in libros] == ["Redes", "Pools"]
    assert s2.consultar(Libro, autor_id=1)[0] is libros[0]
    assert s2.consultar(Libro, titulo="Nada") == []
    x.nombre = "Ana María"
    marca = len(sentencias)
    (y,) = s2.consultar(Autor)
    assert y is x and y.nombre == "Ana María", "gana el objeto que ya estaba en memoria"
    tipos = [t.split(None, 1)[0].upper() for t in desde(marca)]
    assert tipos == ["UPDATE", "SELECT"], f"consultar hace autoflush antes del SELECT: {tipos}"
    try:
        s2.consultar(Autor, edad=3)
        raise AssertionError("una columna que no existe es un error")
    except TypeError:
        pass

    # Etapa 5: carga perezosa de una relación uno a muchos
    s3 = Sesion(conectar(ruta))
    autor = s3.get(Autor, 1)
    marca = len(sentencias)
    hijos = autor.libros
    assert [l.titulo for l in hijos] == ["Redes", "Pools"]
    assert len(desde(marca, "SELECT")) == 1
    marca = len(sentencias)
    assert autor.libros is hijos and s3.get(Libro, hijos[0].id) is hijos[0]
    assert desde(marca) == [], "la relación ya cargada no vuelve a consultar"
    assert isinstance(Autor.libros, UnoAMuchos)
    try:
        Autor(nombre="Suelto").libros
        raise AssertionError("sin sesión no se puede cargar")
    except RuntimeError:
        pass
    return "todas las pruebas superadas"
```

## Etapa 1: columnas con descriptores

Crea `Columna(tipo, clave=False, nulo=False)` y la clase base `Modelo`:

- Cada `Columna` es un **descriptor de datos** que guarda el valor en el `__dict__` de la instancia y valida el tipo al asignar: `TypeError` si no coincide, o si es `None` en una columna que no lo admite. Un valor inválido no debe quedarse guardado. Ojo: `True` no es un `int` válido para tu ORM, aunque `isinstance(True, int)` sea `True`.
- En la clase, `Autor.nombre` devuelve el propio descriptor.
- Al definir una subclase, `Modelo` reúne sus columnas **en orden de definición** en `_columnas` (un diccionario nombre → `Columna`), localiza la clave en `_clave` y el nombre de la tabla en `_tabla` (el `__tabla__` de la clase o, si no lo hay, su nombre en minúsculas).
- `Modelo.__init__(**datos)` asigna cada columna (las que no vengan valen `None`) y rechaza nombres que no sean columnas.
- `crear_tablas(conn, *modelos)` crea las tablas. La clave es `INTEGER PRIMARY KEY` y no admite `None`... salvo antes del primer `INSERT`, que es cuando SQLite le da valor.

<details class="ej" markdown="1">
<summary>Pista: ¿cómo sabe la columna cómo se llama?</summary>

Con `__set_name__(self, propietario, nombre)`, que Python llama sobre cada atributo de la clase al terminar de ejecutar la sentencia `class` (capítulo 12 de *Python por dentro*). Es lo que hace `mapped_column` en SQLAlchemy cuando no le pasas el nombre de la columna. Guárdalo en `self.nombre` y úsalo como clave en `obj.__dict__`: como `Columna` tiene `__set__`, es un descriptor **de datos** y tiene prioridad sobre el `__dict__` de la instancia aunque compartan nombre.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿dónde reúno las columnas y en qué orden salen?</summary>

En `__init_subclass__`, que se ejecuta con la clase ya creada. `vars(cls)` es el espacio de nombres de la clase y conserva el orden en que escribiste los atributos (los diccionarios mantienen el orden de inserción). Filtra con `isinstance(valor, Columna)`; así `UnoAMuchos` (etapa 5) no se confunde con una columna. Si quieres que la herencia funcione, recorre `reversed(cls.__mro__)` y ve juntando las columnas de cada base.
</details>

## Etapa 2: saber qué ha cambiado

Para que el `UPDATE` lleve solo lo que tocaste, cada objeto necesita un conjunto de columnas **sucias**. Haz que `Columna.__set__` anote el nombre de la columna en ese conjunto cuando el valor cambia de verdad. No cuentan como cambios:

- la primera asignación (la del `__init__`),
- asignar el mismo valor que ya había (`ana.nombre = "Ana"` sobre `"Ana"`),
- ni los valores que pone el propio ORM: el `id` que devuelve el `INSERT` o los datos que lee de la base de datos.

<details class="ej" markdown="1">
<summary>Pista: ¿cómo distingo la primera asignación de un cambio?</summary>

Mira si el nombre ya estaba en `obj.__dict__` antes de escribir. Con un centinela (`_SIN_VALOR = object()`) distingues "no había nada" de "había `None`". Y para los valores que pone el ORM, no pases por el descriptor: escribe directamente en `obj.__dict__`. SQLAlchemy hace algo parecido: lo que carga de la base de datos se escribe en el diccionario del estado sin generar historial, mientras que tus asignaciones pasan por el `InstrumentedAttribute`, que registra el valor anterior (capítulo 14).
</details>

## Etapa 3: la unidad de trabajo

Crea `Sesion(conn)` con tres operaciones:

- `add(obj)`: apunta el objeto como pendiente. **No ejecuta SQL.** Añadir dos veces el mismo objeto no lo duplica.
- `flush()`: escribe en la base de datos todo lo pendiente, dentro de la transacción en curso, **sin confirmarla**. Primero los `INSERT` de los objetos nuevos, en el orden en que se añadieron, rellenando su `id` con el que asigna SQLite; luego un `UPDATE` por cada objeto con columnas sucias, con **solo esas columnas** en el `SET`. Después, todo queda limpio: un segundo `flush` sin cambios no ejecuta nada.
- `commit()`: `flush()` y después `conn.commit()`.

<details class="ej" markdown="1">
<summary>Pista: ¿cómo obtengo el id que asignó SQLite?</summary>

`cursor.lastrowid`, del cursor que devuelve `conn.execute(...)`. Funciona porque una columna `INTEGER PRIMARY KEY` en SQLite es un alias del `rowid`. Es lo que hace SQLAlchemy con SQLite al insertar una sola fila; con varias, en mis pruebas con la 2.1.9, usa `INSERT ... RETURNING id` (capítulo 19). No incluyas la clave en el `INSERT` si vale `None`.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿y la transacción? Yo no he escrito ningún <code>BEGIN</code></summary>

En su modo por defecto (el "heredado" de la DBAPI, `autocommit=LEGACY_TRANSACTION_CONTROL`), `sqlite3` abre una transacción él solo antes del primer `INSERT`, `UPDATE` o `DELETE` y la mantiene abierta hasta `commit()` o `rollback()`. Lo verás en la traza de la solución: un `BEGIN` que no escribiste. Es el mismo *autobegin* del capítulo 11, pero hecho por el driver.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿cómo monto el SQL sin abrir la puerta a una inyección?</summary>

Los **valores** van siempre como parámetros (`?`), nunca pegados en el texto (capítulo 12). Los **nombres** de tabla y columna no se pueden pasar como parámetros, así que tienen que salir de tus propios metadatos (`_tabla`, `_columnas`), nunca de datos del usuario. Por eso, cuando en la etapa 4 recibas filtros por nombre de columna, tendrás que comprobar que existen antes de meterlos en el SQL.
</details>

## Etapa 4: el mapa de identidad

Añade a la sesión un diccionario `(clase, clave) → objeto` y dos métodos de lectura:

- `get(cls, clave)`: si el objeto está en el mapa, lo devuelve **sin consultar**. Si no, lo lee con un `SELECT`, lo registra y lo devuelve (o `None` si no existe). Los objetos que insertaste con `flush` también entran en el mapa.
- `consultar(cls, **filtros)`: `SELECT` con un `WHERE` de igualdades (`autor_id=1`), ordenado por clave. Por cada fila, si ya hay un objeto con esa identidad en el mapa, devuelve **ese** objeto, sin sobrescribir sus cambios en memoria; si no, crea uno nuevo. Columnas desconocidas en los filtros, `TypeError`.
- Antes de cada `SELECT`, la sesión hace `flush()`: el **autoflush**, para que la consulta vea los cambios pendientes.

Los objetos que construyes a partir de una fila no pasan por `__init__` ni deben quedar sucios: si no, cada objeto leído generaría un `UPDATE` en el siguiente `commit`.

<details class="ej" markdown="1">
<summary>Pista: ¿cómo creo un objeto sin llamar a <code>__init__</code>?</summary>

`obj = cls.__new__(cls)` crea la instancia vacía (capítulo 12 de *Python por dentro*), y luego rellenas `obj.__dict__` con `zip(cls._columnas, fila)`. SQLAlchemy hace lo mismo: un objeto cargado de la base de datos **no** ejecuta tu `__init__`, y por eso no debes poner lógica de negocio en él esperando que se ejecute siempre (capítulo 14). Para ese caso existe el evento `load`.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿por qué no sobrescribo el objeto que ya estaba en el mapa con lo que viene de la base de datos?</summary>

Porque puede tener cambios que aún no has guardado, o que sí guardaste con `flush` pero no confirmaste. Si la consulta los machacara, perderías trabajo sin aviso. SQLAlchemy sigue la misma regla: las filas de una consulta no sobrescriben los atributos ya cargados de un objeto del mapa, salvo que lo pidas con `populate_existing` o que los atributos estén expirados (capítulo 15). Con el autoflush, además, la base de datos ya tiene tus cambios antes del `SELECT`, así que el filtro ve lo mismo que tienes en memoria.
</details>

## Etapa 5: carga perezosa de una relación uno a muchos

Crea `UnoAMuchos(destino, columna)`. `Autor.libros = UnoAMuchos("Libro", "autor_id")` significa "los `Libro` cuyo `autor_id` es mi clave". Al leer `autor.libros`:

- la primera vez, consulta los libros **a través de la sesión del autor** (para que el mapa de identidad y el autoflush se apliquen) y guarda la lista;
- las siguientes, devuelve la misma lista sin consultar;
- si el objeto no pertenece a ninguna sesión, lanza `RuntimeError` (el equivalente de `DetachedInstanceError` en SQLAlchemy).

El destino es una **cadena** porque `Libro` aún no existe cuando se define `Autor`: tendrás que resolverlo al cargar, no al definir la clase.

<details class="ej" markdown="1">
<summary>Pista: ¿cómo resuelvo el nombre <code>"Libro"</code>?</summary>

Con un registro de clases: en `__init_subclass__`, guarda cada modelo en un diccionario `nombre → clase` (`Modelo._registro`). Al cargar la relación, `Modelo._registro[self.destino]` ya tiene la clase, porque para entonces todo el módulo se ha ejecutado. Es exactamente lo que hace el `registry` de SQLAlchemy con `relationship("Libro")`, y por eso el error típico de un nombre mal escrito no sale al definir la clase sino al configurar los mappers, la primera vez que los usas.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿dónde guardo la lista para no volver a consultar?</summary>

En `obj.__dict__["libros"]`, y haz que `UnoAMuchos` sea un descriptor **sin** `__set__` (de no-datos). En el orden de búsqueda de atributos (capítulo 12 de *Python por dentro*), el `__dict__` de la instancia gana a los descriptores de no-datos: tras la primera carga, `autor.libros` ni siquiera llama a tu `__get__`. Es el mismo truco de `functools.cached_property`.
</details>

## Para ir más allá

- **`rollback()`**: deshaz la transacción y deja la sesión coherente. ¿Qué haces con los objetos pendientes, con los `id` que asignó un `flush` que ya no existe y con los valores en memoria que ya no coinciden con la base de datos? SQLAlchemy expira todos los objetos y devuelve los pendientes al estado *transient* (capítulo 15).
- **`expire_on_commit`**: tras `commit`, borra del `__dict__` las columnas de cada objeto y haz que `Columna.__get__` las recargue con un `SELECT` si faltan. Verás por qué en async eso provoca `MissingGreenlet` (capítulo 20).
- **`delete(obj)`** y un orden de flush correcto: `INSERT` de padres antes que de hijos y `DELETE` de hijos antes que de padres. Para eso, añade una relación `MuchosAUno` (`libro.autor = ana`) y ordena el flush topológicamente, como `sqlalchemy.orm.unitofwork` (capítulos 15 y 17). Así ya no hará falta el `flush()` intermedio para obtener `ana.id`.
- **Carga ansiosa**: una opción `consultar(Autor, cargar="libros")` que traiga los libros de todos los autores en **una** consulta con `WHERE autor_id IN (...)` y rellene cada `__dict__["libros"]`. Es `selectinload` (capítulo 18). Cuenta las sentencias con 100 autores, con y sin ella.
- **Mapa de identidad débil**: usa `weakref.WeakValueDictionary` para que los objetos sin cambios que ya no usas puedan liberarse. Es lo que hace SQLAlchemy (`_WeakInstanceDict`). ¿Qué pasa con un objeto sucio al que nadie hace referencia?
- **`executemany`**: agrupa los `INSERT` de una misma tabla en una sola llamada, como hace SQLAlchemy con *insertmanyvalues* (capítulo 19). ¿Cómo recuperas entonces los `id`?

## Solución

<details class="ej" markdown="1">
<summary>Ver una solución completa (intenta antes hacerlo tú)</summary>

```python
import sqlite3

_SIN_VALOR = object()
_TIPOS_SQL = {int: "INTEGER", str: "TEXT", float: "REAL", bytes: "BLOB"}


class Columna:
    """Descriptor de datos: valida el tipo y anota los cambios."""

    def __init__(self, tipo, *, clave=False, nulo=False):
        self.tipo, self.clave = tipo, clave
        self.nulo = nulo or clave  # la clave vale None hasta el INSERT

    def __set_name__(self, propietario, nombre):
        self.nombre = nombre

    def __get__(self, obj, propietario=None):
        if obj is None:
            return self
        return obj.__dict__.get(self.nombre)

    def __set__(self, obj, valor):
        if valor is None:
            if not self.nulo:
                raise TypeError(f"{self.nombre}: no admite None")
        elif not isinstance(valor, self.tipo) or (isinstance(valor, bool) and self.tipo is not bool):
            raise TypeError(f"{self.nombre}: se esperaba {self.tipo.__name__}")
        anterior = obj.__dict__.get(self.nombre, _SIN_VALOR)
        obj.__dict__[self.nombre] = valor
        if anterior is not _SIN_VALOR and anterior != valor:
            obj._sucios.add(self.nombre)

    def ddl(self):
        if self.clave:
            return f"{self.nombre} INTEGER PRIMARY KEY"
        return f"{self.nombre} {_TIPOS_SQL[self.tipo]}{'' if self.nulo else ' NOT NULL'}"


class UnoAMuchos:
    """Descriptor sin __set__: tras la primera carga, manda el __dict__ de la instancia."""

    def __init__(self, destino, columna):
        self.destino, self.columna = destino, columna

    def __set_name__(self, propietario, nombre):
        self.nombre = nombre

    def __get__(self, obj, propietario=None):
        if obj is None:
            return self
        if obj._sesion is None:
            raise RuntimeError(f"{type(obj).__name__}.{self.nombre}: el objeto no está en ninguna sesión")
        clase = Modelo._registro[self.destino]
        clave = getattr(obj, type(obj)._clave)
        hijos = obj._sesion.consultar(clase, **{self.columna: clave})
        obj.__dict__[self.nombre] = hijos
        return hijos


class Modelo:
    _registro = {}

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        columnas = {}
        for base in reversed(cls.__mro__):
            columnas |= {n: v for n, v in vars(base).items() if isinstance(v, Columna)}
        claves = [n for n, c in columnas.items() if c.clave]
        if len(claves) != 1:
            raise TypeError(f"{cls.__name__}: hace falta exactamente una columna clave")
        cls._columnas, cls._clave = columnas, claves[0]
        cls._tabla = cls.__dict__.get("__tabla__", cls.__name__.lower())
        Modelo._registro[cls.__name__] = cls

    def __init__(self, **datos):
        self._sucios, self._sesion = set(), None
        desconocidos = datos.keys() - self._columnas.keys()
        if desconocidos:
            raise TypeError(f"columnas desconocidas: {sorted(desconocidos)}")
        for nombre in self._columnas:
            setattr(self, nombre, datos.get(nombre))  # pasa por Columna.__set__

    @classmethod
    def _desde_fila(cls, fila, sesion):
        obj = cls.__new__(cls)  # sin __init__: los datos vienen de la base, ya son válidos
        obj.__dict__.update(zip(cls._columnas, fila))
        obj._sucios, obj._sesion = set(), sesion
        return obj

    def __repr__(self):
        campos = ", ".join(f"{n}={getattr(self, n)!r}" for n in self._columnas)
        return f"{type(self).__name__}({campos})"


def crear_tablas(conn, *modelos):
    for modelo in modelos:
        columnas = ", ".join(c.ddl() for c in modelo._columnas.values())
        conn.execute(f"CREATE TABLE IF NOT EXISTS {modelo._tabla} ({columnas})")


class Sesion:
    def __init__(self, conn):
        self.conn = conn
        self._mapa = {}    # (clase, clave) -> objeto: el mapa de identidad
        self._nuevos = []  # pendientes de INSERT, en el orden de add()

    def add(self, obj):
        if obj._sesion is self:
            return
        if obj._sesion is not None:
            raise RuntimeError("el objeto ya pertenece a otra sesión")
        obj._sesion = self
        self._nuevos.append(obj)

    def flush(self):
        nuevos, self._nuevos = self._nuevos, []
        for obj in nuevos:
            self._insertar(obj)
        for obj in self._mapa.values():
            if obj._sucios:
                self._actualizar(obj)

    def commit(self):
        self.flush()
        self.conn.commit()

    def _insertar(self, obj):
        cls = type(obj)
        nombres = [n for n in cls._columnas if n != cls._clave or getattr(obj, n) is not None]
        marcas = ", ".join("?" for _ in nombres)
        cursor = self.conn.execute(
            f"INSERT INTO {cls._tabla} ({', '.join(nombres)}) VALUES ({marcas})",
            [getattr(obj, n) for n in nombres],
        )
        if getattr(obj, cls._clave) is None:
            obj.__dict__[cls._clave] = cursor.lastrowid  # sin pasar por __set__: no es un cambio
        obj._sucios.clear()
        self._mapa[(cls, getattr(obj, cls._clave))] = obj

    def _actualizar(self, obj):
        cls = type(obj)
        nombres = sorted(obj._sucios)
        asignaciones = ", ".join(f"{n} = ?" for n in nombres)
        self.conn.execute(
            f"UPDATE {cls._tabla} SET {asignaciones} WHERE {cls._clave} = ?",
            [getattr(obj, n) for n in nombres] + [getattr(obj, cls._clave)],
        )
        obj._sucios.clear()

    def _registrar(self, cls, fila):
        clave = fila[list(cls._columnas).index(cls._clave)]
        obj = self._mapa.get((cls, clave))
        if obj is None:
            obj = self._mapa[(cls, clave)] = cls._desde_fila(fila, self)
        return obj  # si ya estaba, gana el objeto en memoria

    def get(self, cls, clave):
        if (cls, clave) in self._mapa:
            return self._mapa[(cls, clave)]
        filas = self.consultar(cls, **{cls._clave: clave})
        return filas[0] if filas else None

    def consultar(self, cls, **filtros):
        desconocidas = filtros.keys() - cls._columnas.keys()
        if desconocidas:
            raise TypeError(f"columnas desconocidas: {sorted(desconocidas)}")
        self.flush()  # autoflush: la consulta debe ver los cambios pendientes
        sql = f"SELECT {', '.join(cls._columnas)} FROM {cls._tabla}"
        if filtros:
            sql += " WHERE " + " AND ".join(f"{n} = ?" for n in filtros)
        sql += f" ORDER BY {cls._clave}"
        return [self._registrar(cls, fila) for fila in self.conn.execute(sql, list(filtros.values()))]


# Una sesión de ejemplo, con la traza de lo que llega a SQLite
conn = sqlite3.connect(":memory:")
traza = []
conn.set_trace_callback(traza.append)

class Tarea(Modelo):
    __tabla__ = "tareas"
    id = Columna(int, clave=True)
    texto = Columna(str)
    hecha = Columna(int)

crear_tablas(conn, Tarea)
s = Sesion(conn)
t = Tarea(texto="Leer el capítulo 15", hecha=0)
s.add(t)
s.commit()
t.hecha = 1
s.commit()
s.commit()  # sin cambios: no envía nada
print(traza[2])  # => INSERT INTO tareas (texto, hecha) VALUES ('Leer el capítulo 15', 0)
print(traza[5])  # => UPDATE tareas SET hecha = 1 WHERE id = 1
print([sql.strip() for sql in traza if sql.strip() in ("BEGIN", "COMMIT")])  # => ['BEGIN', 'COMMIT', 'BEGIN', 'COMMIT']
print(t)  # => Tarea(id=1, texto='Leer el capítulo 15', hecha=1)

print(comprobar(Modelo, Columna, UnoAMuchos, Sesion, crear_tablas))  # => todas las pruebas superadas
```

Detalles que merece la pena mirar:

- **Dos tipos de descriptor, a propósito.** `Columna` es de datos (tiene `__set__`): toda lectura y escritura pasa por ella, y así puede validar y anotar cambios. `UnoAMuchos` es de no-datos: tras la primera carga, el `__dict__` de la instancia gana y el acceso cuesta lo mismo que un atributo normal. SQLAlchemy usa un único tipo, `InstrumentedAttribute`, que es de datos y guarda los valores en el `__dict__` del objeto (`inspect(obj).dict is obj.__dict__` da `True`); su `__get__` mira primero el diccionario y solo si falta la clave llama al cargador.
- **El estado vive en el objeto.** Aquí son `_sucios` y `_sesion`; en SQLAlchemy, un `InstanceState` en `obj.__dict__["_sa_instance_state"]` (capítulo 14). En lugar de un conjunto de columnas sucias, SQLAlchemy guarda el **historial** de cada atributo (`inspect(obj).attrs.nombre.history`) y en el flush compara valor anterior y nuevo, lo que le permite, por ejemplo, saber qué elementos se añadieron o quitaron de una colección.
- **El flush no confirma.** `flush` envía SQL dentro de la transacción; `commit` la confirma. Por eso, tras un `flush`, otra conexión aún no ve los cambios, y un `rollback` los deshace. Es la diferencia del capítulo 15 que más confunde en código generado por IA, que a menudo llama a `commit` cuando solo necesitaba el `id` (`flush` basta).
- **Valores como parámetros, nombres desde los metadatos.** Todo valor va con `?`; los nombres de tabla y columna salen de `_tabla` y `_columnas`, y `consultar` rechaza filtros que no sean columnas antes de construir el SQL. La traza muestra los valores sustituidos porque `set_trace_callback` enseña la sentencia **expandida**, no porque viajen pegados en el texto.
- **El mapa de identidad da igualdad por identidad.** Dentro de una sesión, la misma fila es siempre el mismo objeto (`is`), así que un cambio hecho a través de `autor.libros[0]` se ve en `s.get(Libro, 1)`. Entre sesiones distintas, no: `x is not ana` en las pruebas. Por eso en una API cada petición tiene su sesión y los objetos no se comparten entre peticiones (capítulo 23 de *FastAPI por dentro*).
- **La carga perezosa es N+1 por diseño.** `for autor in s.consultar(Autor): autor.libros` hace una consulta por autor. No es un fallo de tu ORM: es lo que significa "perezoso". La solución es decidir de antemano qué cargar (en "Para ir más allá" tienes la versión de `selectinload`).
- **La lista de la relación se queda congelada.** Si añades un `Libro` con `autor_id=ana.id` después de leer `ana.libros`, la lista no lo incluye. SQLAlchemy lo resuelve con `back_populates` (capítulo 17), que mantiene los dos lados sincronizados en memoria, y con la expiración tras el `commit`.
- **El mapa de identidad no es una caché entre peticiones.** Vive lo que vive la sesión. Una sesión de larga duración con un mapa que solo crece es una fuga de memoria con datos cada vez más viejos; por eso SQLAlchemy usa referencias débiles y expira los objetos en cada `commit`.
</details>
