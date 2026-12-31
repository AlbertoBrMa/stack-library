# Escrituras idiomáticas

Escribir datos parece sencillo hasta que hay concurrencia. El código típico busca una fila; si no está, la inserta; si está, la actualiza. Dos peticiones simultáneas ven ambas que no existe, las dos insertan, y una recibe un error de clave duplicada, o peor, se pierde una actualización. El problema es de diseño: la comprobación y la escritura son dos sentencias separadas, y entre ellas cabe cualquier cosa.

Este capítulo trata las escrituras que PostgreSQL resuelve en **una sola sentencia**, sin ventana entre la lectura y la escritura: `INSERT ... ON CONFLICT` (el *upsert*), `RETURNING`, las CTE de escritura y `MERGE`. Sobre cada una verás qué versiones la soportan, qué devuelve y cuándo no conviene. Los ejemplos usan un catálogo de productos y su stock.

## El esquema del capítulo

```sql
CREATE TABLE productos (
  sku text PRIMARY KEY,
  nombre text NOT NULL,
  precio numeric(10, 2) NOT NULL CHECK (precio >= 0)
);

CREATE TABLE stock (
  sku text PRIMARY KEY REFERENCES productos (sku),
  unidades int NOT NULL CHECK (unidades >= 0)
);

INSERT INTO productos VALUES
  ('LIB-01', 'Libro de SQL', 25.00),
  ('CAB-02', 'Cable USB', 4.50),
  ('BOL-03', 'Bolsa de tela', 3.00);

INSERT INTO stock VALUES ('LIB-01', 10), ('CAB-02', 40);
```

La clave primaria de `stock` es `sku`, así que cada producto tiene como máximo una fila de stock. `ON CONFLICT` necesita un índice único sobre la columna por la que decide si hay conflicto.

## INSERT ... ON CONFLICT: insertar o actualizar en una sentencia

Sin `ON CONFLICT`, un `INSERT` que repite una clave falla con `23505`. Con la cláusula, si la clave ya existe, la sentencia hace otra cosa, y todo ocurre dentro de ella, con las comprobaciones del índice.

La primera forma es `DO NOTHING`, que ignora la fila conflictiva. Sirve para escrituras idempotentes, donde volver a ejecutar la misma carga no debe duplicar nada:

```sql
INSERT INTO stock (sku, unidades) VALUES ('LIB-01', 99)
ON CONFLICT (sku) DO NOTHING;
SELECT unidades FROM stock WHERE sku = 'LIB-01' ORDER BY sku;
-- => 10
```

El `LIB-01` ya tenía 10 unidades, así que la inserción se descartó y el valor 99 no se guardó. La segunda forma, `DO UPDATE`, convierte el conflicto en una actualización. Dentro de ella, la pseudotabla `excluded` contiene la fila que se intentó insertar, y el nombre de la tabla (aquí `stock`) contiene la fila existente:

```sql
INSERT INTO stock (sku, unidades) VALUES ('LIB-01', 5)
ON CONFLICT (sku) DO UPDATE SET unidades = stock.unidades + excluded.unidades
RETURNING sku, unidades;
-- => LIB-01 | 15
```

Así se suma una entrada de mercancía al stock sin leer antes el valor. Si dos almacenes registran entradas a la vez, ninguna suma se pierde, porque cada `UPDATE` opera sobre la fila tal como está en ese momento.

Además de la clave, la actualización puede tener su propia condición. Con `WHERE`, solo se actualiza si se cumple, y si no, la fila queda como estaba. Aquí actualizamos el nombre y el precio del cable solo cuando el precio ha cambiado:

```sql
INSERT INTO productos VALUES ('CAB-02', 'Cable USB-C', 3.90)
ON CONFLICT (sku) DO UPDATE
  SET nombre = excluded.nombre, precio = excluded.precio
  WHERE productos.precio <> excluded.precio
RETURNING sku, precio;
-- => CAB-02 | 3.90
```

Si repites la misma sentencia, la condición ya no se cumple, no hay actualización y `RETURNING` no devuelve ninguna fila. Por eso, para saber si algo cambió, mira lo que devuelve `RETURNING`, no el número de filas que dijiste enviar:

```sql
INSERT INTO productos VALUES ('CAB-02', 'Cable USB-C', 3.90)
ON CONFLICT (sku) DO UPDATE
  SET nombre = excluded.nombre, precio = excluded.precio
  WHERE productos.precio <> excluded.precio
RETURNING sku;
```

Un detalle que da muchos problemas: `ON CONFLICT` solo se puede usar con una restricción o índice único real. Si la clave de tu tabla no tiene índice único sobre esas columnas, la sentencia falla antes de empezar. Y si la tabla tiene varias restricciones únicas, `ON CONFLICT (columna)` elige solo la que nombras; cualquier otro conflicto sigue dando `23505`.

## RETURNING: lo que se acaba de escribir

`RETURNING` devuelve filas desde `INSERT`, `UPDATE`, `DELETE` y `MERGE`, con los valores definitivos: los generados por la base, los que aplicó un `DEFAULT` o un disparador, los que cambiaron en la actualización. Así no hay que hacer un `SELECT` después y arriesgarse a que otra sesión haya cambiado la fila entre medias.

El caso típico son los identificadores generados. Una columna `GENERATED ALWAYS AS IDENTITY` la asigna la base, y `RETURNING` la devuelve sin consultas extra:

```sql
CREATE TABLE pedidos (
  id int GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  sku text NOT NULL REFERENCES productos (sku),
  cantidad int NOT NULL CHECK (cantidad > 0)
);

INSERT INTO pedidos (sku, cantidad) VALUES ('LIB-01', 2) RETURNING id, sku;
-- => 1 | LIB-01
```

Con `UPDATE` o `DELETE`, `RETURNING` devuelve las filas afectadas. No dependas del orden en que llegan varias filas; si lo necesitas, consúltalo con `ORDER BY`.

## CTE de escritura: encadenar pasos

Una CTE puede contener una escritura. Así, una sola sentencia puede insertar en una tabla y usar lo insertado para actualizar otra, con las dos escrituras atómicas:

```sql
WITH nuevo AS (
  INSERT INTO pedidos (sku, cantidad) VALUES ('CAB-02', 3)
  RETURNING sku, cantidad
)
UPDATE stock s
SET unidades = s.unidades - nuevo.cantidad
FROM nuevo
WHERE s.sku = nuevo.sku
RETURNING s.sku, s.unidades;
-- => CAB-02 | 37
```

Si la actualización de `stock` fallara (por ejemplo, por violar `CHECK (unidades >= 0)`), el pedido tampoco quedaría insertado. Es el patrón para «registrar y descontar» sin transacción explícita; el capítulo 15 muestra cuándo sí hace falta una. Las escrituras de una CTE se ejecutan a la vez y no ven los efectos de las otras sobre las tablas que modifican: el `UPDATE` depende solo del `RETURNING` de la CTE, que es lo único que comparten.

## MERGE: sincronizar dos tablas

Cuando tienes una tabla de origen completa (un inventario contado, una importación de catálogo) y quieres que el destino quede igual, `MERGE` es la sentencia adecuada. Existe desde PostgreSQL 15; antes había que escribir un `UPDATE` seguido de un `INSERT`.

Compara cada fila del origen con el destino, y decide por cláusula qué hacer: `WHEN MATCHED` actualiza o borra las filas que coinciden; `WHEN NOT MATCHED` inserta las que no existen en el destino. Para un inventario recién contado:

```sql
CREATE TABLE recuento (sku text PRIMARY KEY, unidades int NOT NULL);
INSERT INTO recuento VALUES ('LIB-01', 12), ('CAB-02', 30), ('BOL-03', 7);

MERGE INTO stock s
USING recuento r ON s.sku = r.sku
WHEN MATCHED THEN
  UPDATE SET unidades = r.unidades
WHEN NOT MATCHED THEN
  INSERT (sku, unidades) VALUES (r.sku, r.unidades);

SELECT sku, unidades FROM stock ORDER BY sku;
-- => BOL-03 | 7
-- => CAB-02 | 30
-- => LIB-01 | 12
```

`BOL-03` no estaba en `stock`, así que se insertó. `LIB-01` y `CAB-02` estaban y se actualizaron con la cifra contada. Si el destino tuviera filas que no aparecen en el origen, `WHEN NOT MATCHED BY SOURCE` (desde PostgreSQL 17) permite borrarlas o ponerlas a cero, lo que completa la sincronización.

Hay una restricción que conviene conocer: si varias filas del origen coinciden con la misma fila del destino, `MERGE` falla. La sentencia no sabe cuál aplicar y no adivina. El error es `21000`:

```sql
-- error: SQLSTATE 21000
MERGE INTO stock s
USING (VALUES ('CAB-02', 1), ('CAB-02', 2)) AS r(sku, unidades) ON s.sku = r.sku
WHEN MATCHED THEN UPDATE SET unidades = r.unidades;
```

Eso obliga a deduplicar el origen antes, con `DISTINCT ON` o una agregación. Es una buena costumbre: el origen de un `MERGE` debe tener una fila por clave.

`RETURNING` en `MERGE` llegó en PostgreSQL 17, con `merge_action()`, que dice qué cláusula se aplicó a cada fila. Desde PostgreSQL 18, `RETURNING` admite también `old` y `new`. Dentro de una CTE, la salida de un `MERGE` se puede ordenar (lo he comprobado en PostgreSQL 18 y 19):

```sql
WITH cambios AS (
  MERGE INTO stock s
  USING (VALUES ('CAB-02', 35), ('BOL-03', 4)) AS r(sku, unidades) ON s.sku = r.sku
  WHEN MATCHED THEN UPDATE SET unidades = r.unidades
  WHEN NOT MATCHED THEN INSERT (sku, unidades) VALUES (r.sku, r.unidades)
  RETURNING merge_action() AS accion, r.sku, old.unidades AS antes, new.unidades AS despues
)
SELECT accion, sku, antes, despues FROM cambios ORDER BY sku;
-- => UPDATE | BOL-03 | 7 | 4
-- => UPDATE | CAB-02 | 30 | 35
```

## MERGE frente a ON CONFLICT

Resuelven parecido, pero no son intercambiables:

- **`INSERT ... ON CONFLICT`** trabaja fila a fila sobre una clave única. Es la herramienta para *insertar o actualizar un registro* que llega de la aplicación, con garantías claras frente a otra sesión que inserta la misma clave.
- **`MERGE`** compara conjuntos: el origen entero contra el destino entero. Es la herramienta para *sincronizar* una tabla con una fuente completa, y puede borrar lo que ya no está en el origen, algo que `ON CONFLICT` no hace.

La documentación de `MERGE` advierte que, con escrituras concurrentes, rigen las reglas de aislamiento habituales, y sugiere `INSERT ... ON CONFLICT` si una inserción concurrente debe convertirse en actualización. Si tu caso es un *upsert* sobre una clave, usa `ON CONFLICT`; si es una sincronización de conjuntos, `MERGE`, pensando en qué pasa si otra sesión escribe a la vez.

## Lo que no es idiomático

Tres patrones que aparecen mucho y conviene evitar:

- **Leer, comprobar y escribir** en la aplicación: deja una ventana entre el `SELECT` y el `INSERT` que las sesiones concurrentes aprovechan. Sustitúyelo por `ON CONFLICT` o por una restricción y deja que la base decida.
- **`RETURNING` ignorado**: insertar y luego consultar por una clave que se generó en el servidor es dos viajes y una carrera. Pide lo que necesitas en la misma sentencia.
- **Actualizar todo el documento para cambiar un campo**: si solo cambia un valor, actualiza solo ese valor (`SET unidades = unidades - 1`). Así la operación se compone con las de otras sesiones en vez de pisarlas.

El ORM hace muchas de estas cosas por ti, pero conviene saber qué SQL genera, sobre todo cuando hace un `SELECT` seguido de un `INSERT` (véase *SQLAlchemy y Pydantic*).

## Resumen

- `INSERT ... ON CONFLICT` resuelve la clave duplicada en la propia sentencia: `DO NOTHING` ignora, `DO UPDATE` actualiza con la fila propuesta en `excluded`, y `WHERE` limita la actualización.
- Necesita un índice único sobre las columnas del conflicto. Un `RETURNING` vacío indica que no hubo cambios.
- `RETURNING` devuelve los valores definitivos (identidades, defaults, cambios) de `INSERT`, `UPDATE`, `DELETE` y `MERGE`, sin consultas adicionales.
- Una CTE de escritura encadena inserciones y actualizaciones en una sola sentencia atómica.
- `MERGE` existe desde PostgreSQL 15; `WHEN NOT MATCHED BY SOURCE` y `RETURNING` con `merge_action()` desde la 17; `old` y `new` en `RETURNING` desde la 18.
- `MERGE` falla con `21000` si varias filas del origen coinciden con la misma del destino; el origen debe tener una fila por clave.
- Para un *upsert* sobre una clave, `ON CONFLICT`; para sincronizar conjuntos, `MERGE`. No son intercambiables.

## Ejercicios

1. **Comprensión.** Sin ejecutarla, di qué devuelve esta sentencia si `LIB-01` ya tiene 10 unidades en `stock`, y qué queda almacenado:

   ```sql
   INSERT INTO stock (sku, unidades) VALUES ('LIB-01', 7)
   ON CONFLICT (sku) DO UPDATE SET unidades = excluded.unidades
   WHERE excluded.unidades > stock.unidades
   RETURNING unidades;
   ```

   <details class="ej" markdown="1">
   <summary>Solución</summary>

   No devuelve ninguna fila y no cambia nada. Hay conflicto con `LIB-01`, pero la condición `7 > 10` es falsa, así que no hay actualización ni fila de `RETURNING`. La sentencia no falla: por eso conviene mirar lo que devuelve `RETURNING`.

   ```sql
   INSERT INTO stock (sku, unidades) VALUES ('LIB-01', 7)
   ON CONFLICT (sku) DO UPDATE SET unidades = excluded.unidades
   WHERE excluded.unidades > stock.unidades
   RETURNING unidades;
   SELECT unidades FROM stock WHERE sku = 'LIB-01' ORDER BY sku;
   -- => 10
   ```

   </details>

2. **Práctico.** Crea una tabla `visitas (pagina text PRIMARY KEY, total int NOT NULL DEFAULT 0)`. Escribe una sentencia que, cada vez que se visita una página, sume 1 a su contador (creándola si no existe) y devuelva el nuevo total. Ejecútala dos veces sobre `/inicio` y comprueba que el total final es 2.

   <details class="ej" markdown="1">
   <summary>Solución</summary>

   Un `INSERT` con `ON CONFLICT` que, si la página ya existe, suma en lugar de fallar. La primera visita crea la fila con `total = 1`; la segunda suma, y `RETURNING` devuelve el total nuevo sin una consulta extra.

   ```sql
   CREATE TABLE visitas (
     pagina text PRIMARY KEY,
     total int NOT NULL DEFAULT 0
   );

   INSERT INTO visitas (pagina, total) VALUES ('/inicio', 1)
   ON CONFLICT (pagina) DO UPDATE SET total = visitas.total + excluded.total
   RETURNING total;
   -- => 1

   INSERT INTO visitas (pagina, total) VALUES ('/inicio', 1)
   ON CONFLICT (pagina) DO UPDATE SET total = visitas.total + excluded.total
   RETURNING total;
   -- => 2
   ```

   La suma se hace en la base, no leyendo el total en la aplicación: con dos peticiones simultáneas, leer y escribir dejaría una visita sin contar.

   </details>

3. **Caso real.** Un proveedor envía su catálogo cada noche como una tabla completa. Escribe la sincronización de `productos` con `MERGE` para que: actualice nombre y precio cuando cambien, inserte los productos nuevos y, para los que han desaparecido del catálogo, no haga nada (no los borres, porque tienen pedidos). Usa `catalogo` (`sku`, `nombre`, `precio`) como origen, con `CAB-02` con precio 3.90 y un producto nuevo `MOC-04`, y comprueba el resultado final.

   <details class="ej" markdown="1">
   <summary>Solución</summary>

   `WHEN MATCHED` actualiza solo si algo ha cambiado, y `WHEN NOT MATCHED` inserta. Sin `NOT MATCHED BY SOURCE`, los productos que faltan en el catálogo quedan como están. El origen tiene una fila por `sku`, así que no hay riesgo de `21000`.

   ```sql
   CREATE TABLE catalogo (sku text PRIMARY KEY, nombre text NOT NULL, precio numeric(10, 2) NOT NULL);
   INSERT INTO catalogo VALUES
     ('CAB-02', 'Cable USB-C', 3.90),
     ('MOC-04', 'Mochila', 18.00);

   MERGE INTO productos p
   USING catalogo c ON p.sku = c.sku
   WHEN MATCHED AND (p.nombre, p.precio) IS DISTINCT FROM (c.nombre, c.precio) THEN
     UPDATE SET nombre = c.nombre, precio = c.precio
   WHEN NOT MATCHED THEN
     INSERT (sku, nombre, precio) VALUES (c.sku, c.nombre, c.precio);

   SELECT sku, nombre, precio FROM productos ORDER BY sku;
   -- => BOL-03 | Bolsa de tela | 3.00
   -- => CAB-02 | Cable USB-C | 3.90
   -- => LIB-01 | Libro de SQL | 25.00
   -- => MOC-04 | Mochila | 18.00
   ```

   `IS DISTINCT FROM` compara tuplas sin que los `NULL` estropeen la comparación (capítulo 3). `BOL-03` y `LIB-01` no están en el catálogo, así que quedan intactos. `stock` no se toca: no tiene que ver con el catálogo.

   </details>
