# Proyecto final: una capa de datos completa

Este proyecto junta el libro entero. Vas a construir la capa de datos de una pequeña tienda: productos con stock y pedidos con líneas, con todo lo que una capa así tiene en un proyecto real. Modelos de SQLAlchemy con restricciones con nombre, repositorios que esconden las consultas, una unidad de trabajo que decide dónde empieza y acaba cada transacción, DTOs de Pydantic que separan el contrato de las entidades, una migración de Alembic generada y aplicada desde Python y, encima de todo, una API de FastAPI que lo usa. El dominio es pequeño a propósito, para que el esfuerzo vaya a las decisiones: quién hace `commit`, qué se carga y cuándo, qué pasa si un pedido falla a medias y cómo se comprueba que el esquema migrado coincide con los modelos.

Repasa antes estos capítulos: configuración y `from_attributes` (capítulo 6), metadatos y convenciones de nombres (capítulo 13), el mapeo declarativo (capítulo 14), la sesión como unidad de trabajo (capítulo 15), transacciones y concurrencia (capítulo 16), relaciones y cargas (capítulos 17 y 18), consultas avanzadas (capítulo 19), Alembic (capítulo 22), tests con base de datos (capítulo 23), Pydantic con SQLAlchemy (capítulo 24) y rendimiento (capítulo 25).

!!! nota "Cómo hacer este proyecto"
    Hazlo **sin IA**. Pide ayuda solo para entender conceptos (con el botón de cada sección), no para escribir el código. Es el proyecto más parecido a tu trabajo diario: si escribes tú cada pieza, sabrás defender en una revisión por qué el repositorio no hace `commit` o por qué la relación es `lazy="raise"`. Las pistas están plegadas y la solución, al final.

## Qué vas a construir

Un módulo (por ejemplo, `tienda.py`) con estas piezas, que las pruebas usan por su nombre:

| Etapa | Piezas |
|---|---|
| 1. Modelos | `Base`, `Producto`, `Pedido`, `LineaPedido` y `crear_motor(url)` |
| 2. Repositorios | `RepositorioProductos(sesion)` y `RepositorioPedidos(sesion)` |
| 3. Unidad de trabajo | `UnidadDeTrabajo(fabrica_sesiones)`, `realizar_pedido(...)`, `ProductoNoEncontrado`, `StockInsuficiente` |
| 4. DTOs | `ProductoNuevo`, `ProductoLeido`, `PedidoNuevo`, `PedidoLeido` |
| 5. Migraciones | `configurar_alembic(directorio, url)`, `generar_migracion(cfg, mensaje)`, `aplicar_migraciones(cfg)` |
| 6. API | `crear_app(url)` |

Al terminar, se usa así:

```py
import tienda

cfg = tienda.configurar_alembic("migraciones", "sqlite:///tienda.db")
tienda.generar_migracion(cfg, "esquema inicial")   # escribe migraciones/versions/<rev>_esquema_inicial.py
tienda.aplicar_migraciones(cfg)                     # crea las tablas en tienda.db

app = tienda.crear_app("sqlite:///tienda.db")      # luego: fastapi run main.py
```

Y la API:

```text
$ curl -X POST localhost:8000/productos -H 'Content-Type: application/json' \
       -d '{"sku": "LIB-1", "nombre": "Libro", "precio_centimos": 2500, "stock": 3}'
{"sku":"LIB-1","nombre":"Libro","precio_centimos":2500,"stock":3}                ← 201

$ curl -X POST localhost:8000/pedidos -H 'Content-Type: application/json' \
       -d '{"cliente": "eva@example.com", "articulos": {"LIB-1": 2}}'
{"id":1,"cliente":"eva@example.com","estado":"pendiente",
 "lineas":[{"producto_id":1,"cantidad":2,"precio_centimos":2500,"subtotal":5000}],
 "total":5000}                                                                     ← 201
```

| Método y ruta | Qué hace | Respuestas |
|---|---|---|
| `POST /productos` | Crea un producto (`ProductoNuevo`) | 201, 409 si el SKU existe, 422 |
| `GET /productos/{sku}` | Un producto | 200, 404 |
| `POST /pedidos` | Crea un pedido y descuenta el stock (`PedidoNuevo`) | 201, 404 si un producto no existe, 409 sin stock, 422 |
| `GET /pedidos/{id}` | Un pedido con sus líneas y su total | 200, 404 |

## Las pruebas

`comprobar` recibe **el módulo** con tu capa de datos (`comprobar(tienda)`) y la recorre etapa por etapa. Trabaja en el directorio actual: en la etapa 5 crea la carpeta `migraciones/` y el fichero `tienda.db`, así que ejecútala en una carpeta vacía. Para contar sentencias escucha `after_cursor_execute` en la **clase** `Engine`, que afecta a todos los motores, también al que crea tu API (capítulo 25):

```python
import sqlite3
from pathlib import Path

from alembic import command
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import Engine, event, inspect
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker


def comprobar(capa):
    def _contar_sentencias():
        sentencias = []

        def contar(conn, cursor, sql, parametros, contexto, executemany):
            sentencias.append(sql)

        event.listen(Engine, "after_cursor_execute", contar)
        return sentencias, lambda: event.remove(Engine, "after_cursor_execute", contar)

    # Etapa 1: modelos
    motor = capa.crear_motor("sqlite://")
    capa.Base.metadata.create_all(motor)
    info = inspect(motor)
    assert set(info.get_table_names()) == {"productos", "pedidos", "lineas_pedido"}
    assert {i["name"] for i in info.get_indexes("lineas_pedido")} >= {
        "ix_lineas_pedido_pedido_id", "ix_lineas_pedido_producto_id"}, "indexa las claves ajenas"
    assert [u["name"] for u in info.get_unique_constraints("productos")] == ["uq_productos_sku"]
    assert "ck_productos_stock_no_negativo" in {c["name"] for c in info.get_check_constraints("productos")}
    Fabrica = sessionmaker(motor, expire_on_commit=False)
    with Fabrica() as s:
        s.add(capa.Producto(sku="NEG-1", nombre="Negativo", precio_centimos=100, stock=-1))
        try:
            s.flush()
            raise AssertionError("stock negativo aceptado")
        except IntegrityError:
            s.rollback()
        s.add(capa.Pedido(cliente="ana@example.com", lineas=[
            capa.LineaPedido(producto_id=999, cantidad=1, precio_centimos=100)]))
        try:
            s.flush()
            raise AssertionError("clave ajena no comprobada: ¿PRAGMA foreign_keys?")
        except IntegrityError:
            s.rollback()

    # Etapa 2: repositorios
    with Fabrica() as s:
        productos = capa.RepositorioProductos(s)
        for i in range(5):
            productos.agregar(capa.Producto(sku=f"SKU-{i}", nombre=f"Producto {i}", precio_centimos=100 * (i + 1), stock=10))
        s.rollback()
    with Fabrica() as s:
        assert capa.RepositorioProductos(s).por_sku("SKU-0") is None, "los repositorios no hacen commit"
    with Fabrica() as s:
        productos = capa.RepositorioProductos(s)
        for i in range(5):
            productos.agregar(capa.Producto(sku=f"SKU-{i}", nombre=f"Producto {i}", precio_centimos=100 * (i + 1), stock=10))
        s.commit()
        assert productos.por_sku("SKU-3").precio_centimos == 400
        assert productos.por_sku("NO-EXISTE") is None
        pagina = productos.listar(limite=2)
        assert [p.sku for p in pagina] == ["SKU-0", "SKU-1"]
        siguiente = productos.listar(limite=2, despues_de=pagina[-1].id)
        assert [p.sku for p in siguiente] == ["SKU-2", "SKU-3"]
        sku0 = productos.por_sku("SKU-0")
        pedidos = capa.RepositorioPedidos(s)
        pedido = capa.Pedido(cliente="ana@example.com", lineas=[
            capa.LineaPedido(producto_id=sku0.id, cantidad=2, precio_centimos=100)])
        pedidos.agregar(pedido)
        s.commit()
        id_pedido = pedido.id
    sentencias, parar = _contar_sentencias()
    try:
        with Fabrica() as s:
            cargado = capa.RepositorioPedidos(s).obtener(id_pedido)
            de_ana = capa.RepositorioPedidos(s).de_cliente("ana@example.com")
    finally:
        parar()
    assert [l.cantidad for l in cargado.lineas] == [2], "obtener() carga las líneas"
    assert len(sentencias) <= 4, f"{len(sentencias)} sentencias: ¿N+1?"
    assert [p.id for p in de_ana] == [id_pedido]
    with Fabrica() as s:
        assert capa.RepositorioPedidos(s).obtener(12345) is None

    # Etapa 3: unidad de trabajo y servicio
    uow = lambda: capa.UnidadDeTrabajo(Fabrica)
    with uow() as u:
        u.productos.agregar(capa.Producto(sku="SIN-CONFIRMAR", nombre="x", precio_centimos=1, stock=1))
    with uow() as u:
        assert u.productos.por_sku("SIN-CONFIRMAR") is None, "sin confirmar() no se guarda nada"
    try:
        with uow() as u:
            u.productos.agregar(capa.Producto(sku="CON-ERROR", nombre="x", precio_centimos=1, stock=1))
            u.confirmar()
            u.productos.agregar(capa.Producto(sku="CON-ERROR-2", nombre="x", precio_centimos=1, stock=1))
            raise RuntimeError("falla a mitad")
    except RuntimeError:
        pass
    with uow() as u:
        assert u.productos.por_sku("CON-ERROR") is not None
        assert u.productos.por_sku("CON-ERROR-2") is None
    id_nuevo = capa.realizar_pedido(uow, "beto@example.com", {"SKU-1": 3, "SKU-2": 1})
    with uow() as u:
        assert u.productos.por_sku("SKU-1").stock == 7 and u.productos.por_sku("SKU-2").stock == 9
        nuevo = u.pedidos.obtener(id_nuevo)
        assert [(l.cantidad, l.precio_centimos) for l in nuevo.lineas] == [(3, 200), (1, 300)]
    for articulos, excepcion in (({"SKU-1": 1, "SKU-2": 50}, capa.StockInsuficiente),
                                 ({"SKU-1": 1, "NO-EXISTE": 1}, capa.ProductoNoEncontrado)):
        try:
            capa.realizar_pedido(uow, "beto@example.com", articulos)
            raise AssertionError(f"debía lanzar {excepcion.__name__}")
        except excepcion:
            pass
    with uow() as u:
        assert u.productos.por_sku("SKU-1").stock == 7, "un pedido fallido no toca el stock"
        assert len(u.pedidos.de_cliente("beto@example.com")) == 1


    # Etapa 4: DTOs
    with uow() as u:
        leido = capa.PedidoLeido.model_validate(u.pedidos.obtener(id_nuevo))
    assert leido.model_dump() == {
        "id": id_nuevo, "cliente": "beto@example.com", "estado": "pendiente",
        "lineas": [{"producto_id": 2, "cantidad": 3, "precio_centimos": 200, "subtotal": 600},
                   {"producto_id": 3, "cantidad": 1, "precio_centimos": 300, "subtotal": 300}],
        "total": 900}
    with Fabrica() as s:
        try:
            capa.PedidoLeido.model_validate(s.get(capa.Pedido, id_nuevo))
            raise AssertionError("las líneas no deben cargarse en silencio al validar")
        except ValidationError as e:
            assert e.errors()[0]["type"] == "get_attribute_error"
    assert capa.ProductoLeido.model_validate(capa.Producto(sku="A-1", nombre="a", precio_centimos=1, stock=0)).sku == "A-1"
    for malo in ({"sku": "mal sku", "nombre": "x", "precio_centimos": 1},
                 {"sku": "OK-1", "nombre": "x", "precio_centimos": -5},
                 {"sku": "OK-1", "nombre": "x", "precio_centimos": 1, "id": 7}):
        try:
            capa.ProductoNuevo.model_validate(malo)
            raise AssertionError(f"aceptado: {malo}")
        except ValidationError:
            pass
    assert capa.ProductoNuevo(sku="OK-1", nombre="x", precio_centimos=1).stock == 0
    for malo in ({"cliente": "no-es-email", "articulos": {"SKU-1": 1}},
                 {"cliente": "ana@example.com", "articulos": {}},
                 {"cliente": "ana@example.com", "articulos": {"SKU-1": 0}}):
        try:
            capa.PedidoNuevo.model_validate(malo)
            raise AssertionError(f"aceptado: {malo}")
        except ValidationError:
            pass
    motor.dispose()

    # Etapa 5: migración con Alembic
    url = "sqlite:///tienda.db"
    Path("tienda.db").unlink(missing_ok=True)
    cfg = capa.configurar_alembic("migraciones", url)
    revision = capa.generar_migracion(cfg, "esquema inicial")
    fichero = next(Path("migraciones/versions").glob(f"{revision}_*.py")).read_text()
    assert "op.create_table('productos'" in fichero and "def downgrade" in fichero
    capa.aplicar_migraciones(cfg)
    with sqlite3.connect("tienda.db") as bd:
        tablas = {f[0] for f in bd.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
        assert tablas == {"alembic_version", "productos", "pedidos", "lineas_pedido"}
        assert bd.execute("SELECT version_num FROM alembic_version").fetchone()[0] == revision
    command.check(cfg)  # lanza AutogenerateDiffsDetected si modelos y base de datos difieren
    command.downgrade(cfg, "base")
    with sqlite3.connect("tienda.db") as bd:
        assert {f[0] for f in bd.execute("SELECT name FROM sqlite_master WHERE type = 'table'")} == {"alembic_version"}
    capa.aplicar_migraciones(cfg)

    # Etapa 6: la API
    with TestClient(capa.crear_app(url)) as c:
        r = c.post("/productos", json={"sku": "LIB-1", "nombre": "Libro", "precio_centimos": 2500, "stock": 3})
        assert r.status_code == 201, r.text
        assert r.json() == {"sku": "LIB-1", "nombre": "Libro", "precio_centimos": 2500, "stock": 3}
        assert c.post("/productos", json={"sku": "LIB-1", "nombre": "Otro", "precio_centimos": 1}).status_code == 409
        assert c.post("/productos", json={"sku": "LIB-2", "nombre": "x", "precio_centimos": 1, "id": 9}).status_code == 422
        assert c.get("/productos/LIB-1").json()["stock"] == 3
        assert c.get("/productos/NADA").status_code == 404
        r = c.post("/pedidos", json={"cliente": "eva@example.com", "articulos": {"LIB-1": 2}})
        assert r.status_code == 201, r.text
        assert r.json()["total"] == 5000 and r.json()["lineas"][0]["subtotal"] == 5000
        id_api = r.json()["id"]
        assert c.post("/pedidos", json={"cliente": "eva@example.com", "articulos": {"LIB-1": 2}}).status_code == 409
        assert c.post("/pedidos", json={"cliente": "eva@example.com", "articulos": {"NADA": 1}}).status_code == 404
        assert c.get("/productos/LIB-1").json()["stock"] == 1
        sentencias, parar = _contar_sentencias()
        try:
            r = c.get(f"/pedidos/{id_api}")
        finally:
            parar()
        assert r.status_code == 200 and r.json()["total"] == 5000
        assert len(sentencias) <= 3, f"{len(sentencias)} sentencias para leer un pedido"
        assert c.get("/pedidos/999").status_code == 404
    with sqlite3.connect("tienda.db") as bd:
        assert bd.execute("SELECT stock FROM productos WHERE sku = 'LIB-1'").fetchone()[0] == 1, "la API usa el fichero migrado"
    return "todas las pruebas superadas"
```

## Etapa 1: los modelos y el motor

Las tablas, sus columnas y sus restricciones:

- **`productos`** (`Producto`): `id`, `sku` (`String(20)`, único), `nombre` (`String(100)`), `precio_centimos` y `stock` (0 por defecto), con un `CHECK` llamado `stock_no_negativo` que impide `stock < 0`.
- **`pedidos`** (`Pedido`): `id`, `cliente` (`String(320)`, indexado), `estado` (`"pendiente"` por defecto) y la relación `lineas`, ordenada por id, con cascada `all, delete-orphan` y **`lazy="raise"`**.
- **`lineas_pedido`** (`LineaPedido`): `id`, `pedido_id` y `producto_id` (claves ajenas **indexadas**), `cantidad` (con un `CHECK` `cantidad_positiva`) y `precio_centimos`, el precio en el momento de la compra.
- Los nombres de índices y restricciones los pone una **convención de nombres** en el `MetaData` de `Base`: las pruebas esperan `uq_productos_sku`, `ck_productos_stock_no_negativo` e `ix_lineas_pedido_pedido_id`.
- `crear_motor(url)` crea el motor y, si es SQLite, activa la comprobación de claves ajenas.

Todo en céntimos y enteros: nada de `float` para dinero (capítulo 5 de *Python por dentro*).

<details class="ej" markdown="1">
<summary>Pista: ¿por qué una convención de nombres?</summary>

Sin ella, la base de datos inventa los nombres de las restricciones (PostgreSQL usa su propio esquema; SQLite a veces ni les pone nombre), y Alembic necesita el nombre para borrarlas o cambiarlas en una migración futura (capítulos 13 y 22). Se declara una vez: `class Base(DeclarativeBase): metadata = MetaData(naming_convention={...})`, con claves `ix`, `uq`, `ck`, `fk` y `pk` y plantillas como `"uq_%(table_name)s_%(column_0_name)s"`. Para los `CHECK`, la plantilla `"ck_%(table_name)s_%(constraint_name)s"` usa el `name` que tú le das a la restricción.
</details>

<details class="ej" markdown="1">
<summary>Pista: la prueba de la clave ajena no falla aunque el producto 999 no existe</summary>

SQLite no comprueba las claves ajenas salvo que cada conexión ejecute `PRAGMA foreign_keys = ON`. Es un ajuste por conexión, así que el sitio es el evento `connect` del motor (capítulo 11), que se dispara cada vez que el pool abre una conexión DBAPI nueva. Y `ForeignKey` no crea un índice (capítulo 25): pon `index=True` en las dos claves ajenas de `lineas_pedido`.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿por qué <code>lazy="raise"</code> en <code>Pedido.lineas</code>?</summary>

Las líneas casi siempre se necesitan con el pedido, y una carga perezosa olvidada es un N+1 en un listado (capítulo 18) o una consulta escondida dentro de la validación de Pydantic (capítulo 24). Con `lazy="raise"`, acceder a `pedido.lineas` sin haberlas cargado lanza una excepción en lugar de una consulta: obliga a que cada consulta diga lo que carga (`selectinload`) y convierte un problema de rendimiento silencioso en un error que salta en los tests. Añadir líneas a un pedido **nuevo** (transitorio) sigue funcionando, porque no hay nada que cargar.
</details>

## Etapa 2: los repositorios

Un repositorio recibe una sesión y ofrece operaciones con nombre de negocio. **No hace `commit` nunca**: la transacción no es suya.

- `RepositorioProductos(sesion)`: `agregar(producto)`, `por_sku(sku)` (devuelve el producto o `None`), `listar(limite=20, despues_de=None)` (paginación por clave: los productos con `id > despues_de`, ordenados por id) y `descontar_stock(producto_id, cantidad)`, que devuelve `True` si había stock suficiente y lo ha descontado.
- `RepositorioPedidos(sesion)`: `agregar(pedido)`, `obtener(pedido_id)` (con sus líneas ya cargadas, o `None`) y `de_cliente(cliente)` (sus pedidos por id, con líneas).

<details class="ej" markdown="1">
<summary>Pista: ¿para qué un repositorio si ya tengo la sesión?</summary>

La sesión ya es un repositorio genérico con mapa de identidad (capítulo 15); lo que añade el tuyo es **un sitio** para cada consulta. "Un pedido con sus líneas" se escribe una vez, con su `selectinload`, y nadie puede olvidarlo en otro endpoint. También es el punto donde se sustituye la base de datos por una lista en memoria en los tests de la lógica de negocio. Lo que no debe hacer es esconder la transacción: si `agregar` hiciera `commit`, dos operaciones que deben ir juntas (descontar stock y crear el pedido) dejarían de ser atómicas.
</details>

<details class="ej" markdown="1">
<summary>Pista: <code>descontar_stock</code> sin actualizaciones perdidas</summary>

Leer el producto, restar en Python (`producto.stock -= cantidad`) y guardar tiene la carrera clásica del capítulo 16: dos pedidos leen `stock = 1`, los dos restan y los dos guardan 0. Haz que lo decida la base de datos con una sola sentencia: `update(Producto).where(Producto.id == producto_id, Producto.stock >= cantidad).values(stock=Producto.stock - cantidad)`, ejecutada con `sesion.execute`. Si `rowcount` es 1, había stock; si es 0, no. La condición y la resta van en la misma sentencia, así que no hay hueco entre leer y escribir. El `CHECK` de la etapa 1 queda como segunda red de seguridad.
</details>

<details class="ej" markdown="1">
<summary>Pista: <code>obtener</code> con las líneas cargadas</summary>

Una consulta con `select(Pedido).where(Pedido.id == pedido_id).options(selectinload(Pedido.lineas))`: dos sentencias, el pedido y sus líneas. ¿Por qué no `sesion.get(Pedido, pedido_id, options=[...])`, que también admite opciones? Porque `get` mira primero el mapa de identidad (capítulo 15): si el pedido ya estaba en la sesión, lo devuelve **sin lanzar SQL** y la opción no se aplica, así que las líneas siguen sin cargar y `lazy="raise"` salta. Lo he comprobado con la 2.1.9. Un `select` sí se ejecuta siempre, y `selectinload` rellena la colección aunque el objeto ya estuviera en la sesión.
</details>

## Etapa 3: la unidad de trabajo y el servicio

`UnidadDeTrabajo(fabrica_sesiones)` es un gestor de contexto:

- Al entrar, abre una sesión y crea `self.productos` y `self.pedidos` sobre ella.
- `confirmar()` hace `commit`.
- Al salir, **deshace todo lo no confirmado** (haya excepción o no) y cierra la sesión. Si hubo excepción, se propaga.

Encima, el servicio `realizar_pedido(nueva_uow, cliente, articulos)`, donde `nueva_uow` es una función que devuelve una unidad de trabajo nueva y `articulos` un diccionario `{sku: cantidad}`. En **una** unidad de trabajo: busca cada producto (`ProductoNoEncontrado` si no existe), descuenta el stock (`StockInsuficiente` si no hay), crea el pedido con sus líneas copiando el precio actual, confirma y devuelve el id del pedido. Si algo falla, no queda nada: ni pedido ni stock descontado.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué <code>rollback</code> también cuando no hay excepción?</summary>

Porque el código que olvida `confirmar()` debe fallar de forma visible y segura: no guardar nada. Si la salida hiciera `commit` automático, cualquier escritura a medias de una función que salió por un `return` temprano acabaría en la base de datos. Hacer `commit` es una decisión explícita del caso de uso; deshacer, lo que pasa por defecto. Un `rollback` sin nada pendiente no cuesta nada, y `close()` en un `finally` garantiza que la conexión vuelve al pool aunque el propio `rollback` falle (capítulos 15 y 25).
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿por qué el servicio recibe una función y no una unidad de trabajo?</summary>

Porque la transacción es del caso de uso: `realizar_pedido` decide cuándo empieza y cuándo se confirma, y quien lo llama solo decide **contra qué** base de datos. Pasar una fábrica (`lambda: UnidadDeTrabajo(fabrica)`) permite usar la misma función desde la API, desde un script o desde un test con otra base de datos, y llamarla varias veces. Es la misma idea que inyectar un `sessionmaker` en lugar de una sesión (capítulo 23 de *FastAPI por dentro*).
</details>

## Etapa 4: los DTOs

Los modelos de Pydantic que forman el contrato (capítulo 24):

- `ProductoNuevo` (entrada): `sku` con el patrón `^[A-Z0-9-]{3,20}$`, `nombre` (1–100 caracteres), `precio_centimos` (≥ 0) y `stock` (≥ 0, 0 por defecto). **Rechaza campos de más.**
- `ProductoLeido` (salida, `from_attributes`): `sku`, `nombre`, `precio_centimos` y `stock`; sin `id`.
- `PedidoNuevo` (entrada): `cliente` (un email) y `articulos` (`dict[str, PositiveInt]` con al menos un elemento). Rechaza campos de más.
- `PedidoLeido` (salida, `from_attributes`): `id`, `cliente`, `estado`, `lineas` (lista de un `LineaLeida` con `producto_id`, `cantidad`, `precio_centimos` y un campo calculado `subtotal`) y un campo calculado `total`.

<details class="ej" markdown="1">
<summary>Pista: la prueba de validar un pedido sin líneas cargadas</summary>

`from_attributes` lee los atributos con `getattr`, uno a uno (capítulo 24). Con un pedido obtenido con `sesion.get` a secas, leer `lineas` lanza el error de `lazy="raise"`, y Pydantic lo envuelve en un `ValidationError` de tipo `get_attribute_error`. Es exactamente lo que se busca: sin `lazy="raise"`, la validación lanzaría una consulta escondida por cada pedido, y en un listado sería un N+1 que nadie ve en el código del endpoint.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿por qué <code>extra="forbid"</code> en la entrada?</summary>

Es la defensa contra la asignación masiva (capítulo 24). La API construye el producto con `Producto(**datos.model_dump())`; si `ProductoNuevo` ignorase en silencio un `"id": 9` o un `"stock_reservado"`, hoy no pasaría nada, pero el día que alguien añada ese campo al DTO sin pensarlo, el cliente podrá escribirlo. Con `forbid`, la petición falla con 422 y el contrato queda explícito. `total` y `subtotal` son `computed_field`: salen en `model_dump()` y en el JSON Schema de salida, pero no se aceptan como entrada.
</details>

## Etapa 5: la migración con Alembic

Tres funciones, sin `alembic.ini` ni línea de comandos:

- `configurar_alembic(directorio, url)` devuelve un `alembic.config.Config` con `script_location` y `sqlalchemy.url`, y prepara el directorio si no existe: `versions/`, un `env.py` propio y la plantilla `script.py.mako`.
- `generar_migracion(cfg, mensaje)` ejecuta la autogeneración y devuelve el identificador de la revisión.
- `aplicar_migraciones(cfg)` aplica hasta `head`.

Las pruebas comprueban el fichero generado, las tablas creadas, la versión en `alembic_version`, que `command.check` no encuentra diferencias entre modelos y base de datos, y que el `downgrade` deja la base de datos vacía.

<details class="ej" markdown="1">
<summary>Pista: ¿cómo llega el <code>MetaData</code> al <code>env.py</code>?</summary>

`env.py` es un script que Alembic ejecuta en cada comando (capítulo 22), y normalmente importa tus modelos (`from tienda.modelos import Base`). Aquí el módulo puede no ser importable por su nombre (en las pruebas se ejecuta como `__main__`), así que usa el diccionario `Config.attributes`, pensado para pasar objetos de Python al `env.py`: `cfg.attributes["target_metadata"] = Base.metadata` en tu función, y `context.config.attributes["target_metadata"]` dentro del `env.py`. El `env.py` crea un motor con la URL de la configuración, abre una conexión y llama a `context.configure(connection=..., target_metadata=...)` y a `context.run_migrations()` dentro de `context.begin_transaction()`.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿de dónde saco <code>script.py.mako</code> sin <code>alembic init</code>?</summary>

`command.init` necesita un fichero `alembic.ini` donde escribir. Puedes crearlo tú, pero no hace falta: la plantilla de las revisiones está en el directorio de plantillas del paquete, `Path(cfg.get_template_directory(), "generic", "script.py.mako")`. Cópiala a tu directorio y crea `versions/`. Con eso y tu `env.py`, Alembic tiene todo lo que necesita.
</details>

<details class="ej" markdown="1">
<summary>Pista: <code>render_as_batch</code></summary>

SQLite no admite casi ningún `ALTER TABLE` (ni cambiar el tipo de una columna, ni añadir restricciones a una tabla existente). Con `render_as_batch=True` en `context.configure`, Alembic genera las operaciones dentro de `op.batch_alter_table(...)`, que en SQLite recrea la tabla y copia los datos, y en PostgreSQL emite los `ALTER` normales. Para esta primera migración da igual (son `CREATE TABLE`), pero sin él la segunda migración que cambie una columna fallará en SQLite.
</details>

## Etapa 6: la API

`crear_app(url)` devuelve una app de FastAPI cuyo lifespan crea el motor con `crear_motor(url)` y una fábrica de sesiones con `expire_on_commit=False`. **No crea las tablas**: la base de datos ya está migrada. Los endpoints usan la capa de datos, no la sesión directamente.

<details class="ej" markdown="1">
<summary>Pista: una dependencia que entrega la unidad de trabajo</summary>

Una dependencia con `yield` (capítulo 13 de *FastAPI por dentro*) que abre `UnidadDeTrabajo(request.app.state.fabrica_sesiones)` y la entrega al endpoint. A diferencia de la sesión por petición de ese libro, **no hace `commit` al final**: el endpoint llama a `confirmar()` cuando su caso de uso termina bien, y la salida de la unidad de trabajo deshace lo demás. Así un `GET` nunca escribe por accidente.
</details>

<details class="ej" markdown="1">
<summary>Pista: el 409 del SKU duplicado</summary>

Como en el registro de usuarios del proyecto de *FastAPI por dentro*, no consultes antes "¿existe este SKU?" (hay carrera entre la consulta y la inserción): deja que la restricción `UNIQUE` decida y convierte el `IntegrityError` de `confirmar()` en un `HTTPException(409)`. Las excepciones de dominio del servicio se traducen igual: `ProductoNoEncontrado` a 404 y `StockInsuficiente` a 409. El servicio no sabe nada de HTTP.
</details>

## Para ir más allá

- Pasa la capa a asyncio (capítulo 20): `AsyncSession`, una `UnidadDeTrabajo` con `__aenter__`/`__aexit__` y `aiosqlite`. ¿Qué pasa con `lazy="raise"` en async, donde una carga perezosa sería un `MissingGreenlet`?
- Escribe un `RepositorioProductosEnMemoria` con la misma interfaz y prueba `realizar_pedido` sin base de datos. ¿Qué no puedes comprobar así? (Pista: la atomicidad de `descontar_stock`.)
- Añade una segunda migración que cree una columna `actualizado_en` y rellene los datos existentes (migración de datos, capítulo 22). Pruébala con un test de migraciones como los del capítulo 23.
- Lanza las pruebas contra PostgreSQL con `pytest` y la fixture de transacción externa del capítulo 23, y pon en marcha dos pedidos concurrentes del último producto en stock para comprobar que solo uno lo consigue.
- Añade `GET /pedidos?cliente=...&despues_de=...` con paginación por clave y un presupuesto de consultas (ejercicio 2 del capítulo 23) en su test.
- Mide con el medidor del capítulo 25 cuántas sentencias lanza `POST /pedidos` con 10 artículos, y redúcelas cargando todos los productos con un solo `select ... where(Producto.sku.in_(...))`.

## Solución

<details class="ej" markdown="1">
<summary>Ver la solución completa (intenta antes hacerlo tú)</summary>

```python
import sys
from argparse import Namespace
from collections.abc import Callable
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

from alembic import command
from alembic.config import Config
from fastapi import Depends, FastAPI, HTTPException, Request, status
from pydantic import BaseModel, ConfigDict, EmailStr, Field, PositiveInt, computed_field
from sqlalchemy import (CheckConstraint, Engine, ForeignKey, MetaData, String, create_engine,
                        event, select, update)
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import (DeclarativeBase, Mapped, Session, mapped_column, relationship,
                            selectinload, sessionmaker)

# --- Etapa 1: modelos ---

CONVENCION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=CONVENCION)


class Producto(Base):
    __tablename__ = "productos"
    __table_args__ = (CheckConstraint("stock >= 0", name="stock_no_negativo"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    sku: Mapped[str] = mapped_column(String(20), unique=True)
    nombre: Mapped[str] = mapped_column(String(100))
    precio_centimos: Mapped[int]
    stock: Mapped[int] = mapped_column(default=0)


class Pedido(Base):
    __tablename__ = "pedidos"

    id: Mapped[int] = mapped_column(primary_key=True)
    cliente: Mapped[str] = mapped_column(String(320), index=True)
    estado: Mapped[str] = mapped_column(String(20), default="pendiente")
    lineas: Mapped[list["LineaPedido"]] = relationship(
        cascade="all, delete-orphan", order_by="LineaPedido.id", lazy="raise")


class LineaPedido(Base):
    __tablename__ = "lineas_pedido"
    __table_args__ = (CheckConstraint("cantidad > 0", name="cantidad_positiva"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    pedido_id: Mapped[int] = mapped_column(ForeignKey("pedidos.id", ondelete="CASCADE"), index=True)
    producto_id: Mapped[int] = mapped_column(ForeignKey("productos.id"), index=True)
    cantidad: Mapped[int]
    precio_centimos: Mapped[int]  # el precio en el momento de la compra


def crear_motor(url: str) -> Engine:
    motor = create_engine(url)
    if motor.dialect.name == "sqlite":
        @event.listens_for(motor, "connect")
        def _claves_ajenas(dbapi_conexion, registro):
            dbapi_conexion.execute("PRAGMA foreign_keys = ON")
    return motor


# --- Etapa 2: repositorios ---

class RepositorioProductos:
    def __init__(self, sesion: Session):
        self.sesion = sesion

    def agregar(self, producto: Producto) -> None:
        self.sesion.add(producto)

    def por_sku(self, sku: str) -> Producto | None:
        return self.sesion.scalar(select(Producto).where(Producto.sku == sku))

    def listar(self, limite: int = 20, despues_de: int | None = None) -> list[Producto]:
        consulta = select(Producto).order_by(Producto.id).limit(limite)
        if despues_de is not None:
            consulta = consulta.where(Producto.id > despues_de)
        return list(self.sesion.scalars(consulta))

    def descontar_stock(self, producto_id: int, cantidad: int) -> bool:
        resultado = self.sesion.execute(
            update(Producto)
            .where(Producto.id == producto_id, Producto.stock >= cantidad)
            .values(stock=Producto.stock - cantidad))
        return resultado.rowcount == 1


class RepositorioPedidos:
    def __init__(self, sesion: Session):
        self.sesion = sesion

    def agregar(self, pedido: Pedido) -> None:
        self.sesion.add(pedido)

    def obtener(self, pedido_id: int) -> Pedido | None:
        consulta = select(Pedido).where(Pedido.id == pedido_id).options(selectinload(Pedido.lineas))
        return self.sesion.scalar(consulta)

    def de_cliente(self, cliente: str) -> list[Pedido]:
        consulta = (select(Pedido).where(Pedido.cliente == cliente)
                    .options(selectinload(Pedido.lineas)).order_by(Pedido.id))
        return list(self.sesion.scalars(consulta))


# --- Etapa 3: unidad de trabajo y servicio ---

class UnidadDeTrabajo:
    def __init__(self, fabrica_sesiones: sessionmaker[Session]):
        self.fabrica_sesiones = fabrica_sesiones

    def __enter__(self):
        self.sesion = self.fabrica_sesiones()
        self.productos = RepositorioProductos(self.sesion)
        self.pedidos = RepositorioPedidos(self.sesion)
        return self

    def __exit__(self, tipo, valor, traza):
        try:
            self.sesion.rollback()  # deshace lo no confirmado (no hace nada si no hay nada)
        finally:
            self.sesion.close()

    def confirmar(self) -> None:
        self.sesion.commit()


class ProductoNoEncontrado(Exception):
    pass


class StockInsuficiente(Exception):
    pass


def realizar_pedido(nueva_uow: Callable[[], UnidadDeTrabajo], cliente: str,
                    articulos: dict[str, int]) -> int:
    with nueva_uow() as uow:
        pedido = Pedido(cliente=cliente)
        for sku, cantidad in articulos.items():
            producto = uow.productos.por_sku(sku)
            if producto is None:
                raise ProductoNoEncontrado(sku)
            if not uow.productos.descontar_stock(producto.id, cantidad):
                raise StockInsuficiente(sku)
            pedido.lineas.append(LineaPedido(producto_id=producto.id, cantidad=cantidad,
                                             precio_centimos=producto.precio_centimos))
        uow.pedidos.agregar(pedido)
        uow.confirmar()
        return pedido.id


# --- Etapa 4: DTOs ---

class ProductoNuevo(BaseModel):
    model_config = ConfigDict(extra="forbid")
    sku: str = Field(pattern=r"^[A-Z0-9-]{3,20}$")
    nombre: str = Field(min_length=1, max_length=100)
    precio_centimos: int = Field(ge=0)
    stock: int = Field(default=0, ge=0)


class ProductoLeido(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    sku: str
    nombre: str
    precio_centimos: int
    stock: int


class PedidoNuevo(BaseModel):
    model_config = ConfigDict(extra="forbid")
    cliente: EmailStr
    articulos: dict[str, PositiveInt] = Field(min_length=1)


class LineaLeida(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    producto_id: int
    cantidad: int
    precio_centimos: int

    @computed_field
    @property
    def subtotal(self) -> int:
        return self.cantidad * self.precio_centimos


class PedidoLeido(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    cliente: str
    estado: str
    lineas: list[LineaLeida]

    @computed_field
    @property
    def total(self) -> int:
        return sum(linea.subtotal for linea in self.lineas)


# --- Etapa 5: migraciones ---

ENV_PY = '''\
from alembic import context
from sqlalchemy import create_engine

config = context.config
motor = create_engine(config.get_main_option("sqlalchemy.url"))
with motor.connect() as conexion:
    context.configure(
        connection=conexion,
        target_metadata=config.attributes["target_metadata"],
        render_as_batch=True,  # SQLite no sabe hacer casi ningún ALTER TABLE
    )
    with context.begin_transaction():
        context.run_migrations()
motor.dispose()
'''


def configurar_alembic(directorio: str, url: str) -> Config:
    cfg = Config(cmd_opts=Namespace(quiet=True))  # sin los mensajes de Alembic en la consola
    cfg.set_main_option("script_location", directorio)
    cfg.set_main_option("sqlalchemy.url", url)
    cfg.attributes["target_metadata"] = Base.metadata
    raiz = Path(directorio)
    if not (raiz / "env.py").exists():
        (raiz / "versions").mkdir(parents=True, exist_ok=True)
        (raiz / "env.py").write_text(ENV_PY, encoding="utf-8")
        plantilla = Path(cfg.get_template_directory(), "generic", "script.py.mako")
        (raiz / "script.py.mako").write_text(plantilla.read_text(encoding="utf-8"), encoding="utf-8")
    return cfg


def generar_migracion(cfg: Config, mensaje: str) -> str:
    script = command.revision(cfg, message=mensaje, autogenerate=True)
    return script.revision


def aplicar_migraciones(cfg: Config, destino: str = "head") -> None:
    command.upgrade(cfg, destino)


# --- Etapa 6: la API ---

def get_uow(request: Request):
    with UnidadDeTrabajo(request.app.state.fabrica_sesiones) as uow:
        yield uow


UowDep = Annotated[UnidadDeTrabajo, Depends(get_uow)]


def crear_app(url: str) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        motor = crear_motor(url)
        app.state.fabrica_sesiones = sessionmaker(motor, expire_on_commit=False)
        yield
        motor.dispose()

    app = FastAPI(title="Tienda", lifespan=lifespan)

    @app.post("/productos", status_code=201)
    def crear_producto(datos: ProductoNuevo, uow: UowDep) -> ProductoLeido:
        producto = Producto(**datos.model_dump())
        uow.productos.agregar(producto)
        try:
            uow.confirmar()
        except IntegrityError:
            raise HTTPException(status.HTTP_409_CONFLICT, "Ese SKU ya existe") from None
        return ProductoLeido.model_validate(producto)

    @app.get("/productos/{sku}")
    def leer_producto(sku: str, uow: UowDep) -> ProductoLeido:
        producto = uow.productos.por_sku(sku)
        if producto is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Producto no encontrado")
        return ProductoLeido.model_validate(producto)

    @app.post("/pedidos", status_code=201)
    def crear_pedido(datos: PedidoNuevo, request: Request) -> PedidoLeido:
        fabrica = request.app.state.fabrica_sesiones
        try:
            pedido_id = realizar_pedido(lambda: UnidadDeTrabajo(fabrica), datos.cliente, datos.articulos)
        except ProductoNoEncontrado as e:
            raise HTTPException(status.HTTP_404_NOT_FOUND, f"No existe el producto {e}") from None
        except StockInsuficiente as e:
            raise HTTPException(status.HTTP_409_CONFLICT, f"No hay stock de {e}") from None
        with UnidadDeTrabajo(fabrica) as uow:
            return PedidoLeido.model_validate(uow.pedidos.obtener(pedido_id))

    @app.get("/pedidos/{pedido_id}")
    def leer_pedido(pedido_id: int, uow: UowDep) -> PedidoLeido:
        pedido = uow.pedidos.obtener(pedido_id)
        if pedido is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Pedido no encontrado")
        return PedidoLeido.model_validate(pedido)

    return app


print(comprobar(sys.modules[__name__]))  # => todas las pruebas superadas
```

Detalles que merece la pena mirar:

- **La transacción es del caso de uso.** Los repositorios nunca confirman; `realizar_pedido` confirma una vez, al final, y la unidad de trabajo deshace todo lo demás al salir. Por eso un pedido con un artículo sin stock no deja el stock del primero descontado: las dos sentencias `UPDATE` estaban en la misma transacción y el `rollback` las deshace juntas.
- **El stock lo decide la base de datos.** `descontar_stock` es un único `UPDATE ... WHERE stock >= :cantidad`, así que dos pedidos simultáneos no pueden vender la misma unidad (capítulo 16). El `CHECK` de `stock_no_negativo` es la segunda línea de defensa, por si otro código escribe el stock sin pasar por el repositorio.
- **`lazy="raise"` más `selectinload` en el repositorio.** Cada consulta de pedidos declara lo que carga, y `GET /pedidos/{id}` lanza exactamente dos sentencias. La prueba de la etapa 4 demuestra lo que se evita: validar un pedido sin líneas cargadas falla, en lugar de consultar a escondidas.
- **El precio se copia en la línea.** `LineaPedido.precio_centimos` guarda el precio del momento: si el producto cambia de precio mañana, los pedidos de ayer no cambian de total. Es una decisión de modelo de datos que la IA suele saltarse (calculando el total con el precio actual del producto).
- **Tres modelos para un producto.** `Producto` es la tabla, `ProductoNuevo` lo que se acepta (sin `id`, con `extra="forbid"`) y `ProductoLeido` lo que se devuelve. `total` y `subtotal` se calculan en el DTO, no en la base de datos ni en el endpoint.
- **El esquema lo crea Alembic, no `create_all`.** La app arranca contra una base de datos migrada, y `command.check` en las pruebas garantiza que modelos y migraciones no se separan: si añades una columna al modelo y olvidas la migración, falla con `AutogenerateDiffsDetected`. Es la prueba más barata que puedes añadir a un proyecto con Alembic.
- **`env.py` recibe el `MetaData` por `Config.attributes`.** Es lo que permite manejar Alembic desde Python, en tests o en el arranque de una herramienta. En un proyecto normal, el `env.py` importaría tus modelos y además funcionaría desde la línea de comandos; este solo funciona desde Python y no tiene modo *offline* (capítulo 22).
- **Las claves ajenas de SQLite se activan en `connect`.** Sin el `PRAGMA`, la prueba de la línea con el producto 999 pasaría y tu base de datos aceptaría basura que PostgreSQL rechazaría: una diferencia entre entornos que en el capítulo 23 se veía como argumento para probar contra PostgreSQL.
- **Lo que esta solución no resuelve.** `POST /pedidos` lanza dos sentencias por artículo (buscar y descontar); con muchos artículos, una búsqueda con `in_` y un `UPDATE` por producto lo reducirían. Y en PostgreSQL, el orden en que se actualizan los productos importa: dos pedidos que tocan los mismos productos en orden distinto pueden bloquearse mutuamente; ordenar los SKU antes de recorrerlos evita ese *deadlock*.
</details>
