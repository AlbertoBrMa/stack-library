# Patrones con funciones de ventana

El capítulo 9 explicó qué es una ventana y qué filas entran en ella. Este capítulo recoge los patrones que de verdad aparecen en un informe o en una API: el mejor (o los dos mejores) de cada grupo, la variación respecto a la fila anterior, los huecos en una serie de medidas y la primera y la última de cada grupo. Casi todos tienen la misma forma. Calculas un valor con una ventana en una **subconsulta** y filtras fuera, porque, como vimos, una función de ventana no puede ir en el `WHERE`.

Los datos son los del capítulo 9 (las ventas) y una tabla nueva de lecturas de dos sensores, con un hueco en el sensor A. Repasa el capítulo 9 antes de seguir, sobre todo el apartado de rankings.

## Los datos del capítulo

Las ventas son las mismas nueve filas del capítulo 9. Las lecturas son siete medidas de dos sensores, tomadas cada minuto salvo el minuto 4 del sensor A, que se perdió.

```sql
CREATE TABLE ventas (
    id       integer PRIMARY KEY,
    vendedor text NOT NULL,
    fecha    date NOT NULL,
    importe  numeric(10, 2) NOT NULL
);

INSERT INTO ventas VALUES
    (1, 'Ana',   '2026-01-10', 100.00),
    (2, 'Ana',   '2026-01-12',  50.00),
    (3, 'Luis',  '2026-01-15', 200.00),
    (4, 'Luis',  '2026-02-01',  80.00),
    (5, 'Marta', '2026-02-03', 120.00),
    (6, 'Marta', '2026-02-03',  30.00),
    (7, 'Marta', '2026-02-20',  60.00),
    (8, 'Iván',  '2026-03-01',  95.00),
    (9, 'Ana',   '2026-03-02',  70.00);

CREATE TABLE lecturas (
    sensor text NOT NULL,
    minuto integer NOT NULL,
    valor  numeric(4, 1) NOT NULL,
    PRIMARY KEY (sensor, minuto)
);

INSERT INTO lecturas VALUES
    ('A', 1, 20.0),
    ('A', 2, 20.5),
    ('A', 3, 22.0),
    ('A', 5, 21.0),
    ('B', 1, 18.0),
    ('B', 2, 18.0),
    ('B', 3, 17.5);
```

## Patrón 1: el mejor de cada grupo (top-N)

«Las dos ventas más grandes de cada vendedor» se escribe con `row_number` en una subconsulta y un filtro fuera. El desempate por `id` hace que el resultado sea siempre el mismo:

```sql
SELECT vendedor, id, importe, pos
FROM (
    SELECT vendedor, id, importe,
           row_number() OVER (PARTITION BY vendedor ORDER BY importe DESC, id) AS pos
    FROM ventas
) r
WHERE pos <= 2
ORDER BY vendedor, pos;
-- => Ana | 1 | 100.00 | 1
-- => Ana | 9 | 70.00 | 2
-- => Iván | 8 | 95.00 | 1
-- => Luis | 3 | 200.00 | 1
-- => Luis | 4 | 80.00 | 2
-- => Marta | 5 | 120.00 | 1
-- => Marta | 7 | 60.00 | 2
```

Hay tres decisiones en esta consulta, y las tres importan:

- **`row_number` en lugar de `rank`** para el corte. Con `rank`, si dos ventas empataran en el segundo puesto, las dos saldrían y `pos <= 2` devolvería tres filas. Si quieres «todos los empatados en el top 2», usa `rank` o `dense_rank` y acepta filas extra. Si quieres exactamente dos, usa `row_number`.
- **El desempate `id`** en el `ORDER BY` de la ventana. Sin él, dos ventas con el mismo importe podrían intercambiarse entre ejecuciones, y el informe cambiaría sin que nadie tocara los datos.
- **El filtro fuera de la subconsulta.** Dentro, `pos` todavía no existe para el `WHERE`. Este es el patrón que aparece en todas las consultas de top-N, y el que el capítulo 11 volverá a usar con CTE.

Cuando el top-N se hace por fila de otra tabla (por ejemplo, los dos últimos pedidos de cada cliente), el capítulo 6 ofrecía `LATERAL` con `LIMIT`. Las dos formas dan el mismo resultado; cuál es más rápida depende del volumen de datos y de los índices, y eso se mide con planes de ejecución (capítulo 12 de *Bases de datos relacionales por dentro*).

## Patrón 2: variación respecto a la fila anterior (`LAG` y `LEAD`)

`lag(columna)` devuelve el valor de la fila anterior en la partición, y `lead(columna)` el de la siguiente. Son la forma directa de calcular diferencias, cambios y «lo que pasó antes»:

```sql
SELECT sensor, minuto, valor,
       valor - lag(valor) OVER w AS cambio,
       minuto - lag(minuto) OVER w AS separacion
FROM lecturas
WINDOW w AS (PARTITION BY sensor ORDER BY minuto)
ORDER BY sensor, minuto;
-- => A | 1 | 20.0 | NULL | NULL
-- => A | 2 | 20.5 | 0.5 | 1
-- => A | 3 | 22.0 | 1.5 | 1
-- => A | 5 | 21.0 | -1.0 | 2
-- => B | 1 | 18.0 | NULL | NULL
-- => B | 2 | 18.0 | 0.0 | 1
-- => B | 3 | 17.5 | -0.5 | 1
```

La cláusula `WINDOW w AS (...)` da nombre a una ventana y la reutilizas en varias columnas: evita repetir la definición, y es la forma que conviene cuando tienes más de una función de ventana con la misma partición.

El primer valor de cada sensor es `NULL`, porque no hay fila anterior. Es lo correcto: no sabes cuánto cambió, y un cero sería mentira. Si necesitas un valor por defecto, `lag(valor, 1, 0)` lo pone en el segundo argumento; `lag(valor, 2)` mira dos filas atrás. Y la columna `separacion` te dice algo que `cambio` no: el sensor A tiene un hueco de dos minutos entre el 3 y el 5. Esa es la razón de calcular las dos cosas juntas.

Con `lead` el sentido es el contrario, y es útil para «cuándo llegó lo siguiente». Y en una consulta a la que le quites `ORDER BY` dentro de `OVER`, `lag` y `lead` pierden su sentido: sin orden, la fila anterior no está definida.

## Patrón 3: encontrar los huecos

Un hueco es una fila cuya `separacion` es mayor que uno. No puedes filtrar la separación en el mismo `SELECT` donde se calcula, así que el patrón es el mismo que en el patrón 1: subconsulta y filtro fuera.

```sql
SELECT sensor, antes, despues
FROM (
    SELECT sensor,
           lag(minuto) OVER w AS antes,
           minuto AS despues
    FROM lecturas
    WINDOW w AS (PARTITION BY sensor ORDER BY minuto)
) x
WHERE despues - antes > 1
ORDER BY sensor, despues;
-- => A | 3 | 5
```

La primera lectura de cada sensor tiene `antes` a `NULL`, y la comparación `NULL > 1` no es verdadera, así que no sale: el primer valor de una serie nunca es un hueco. Es una trampa típica en los controles de calidad de datos: una serie que empieza en el minuto 1 no tiene hueco inicial, y la consulta no lo debe marcar.

## Patrón 4: primera y última de cada grupo

`first_value` y `last_value` dan el primer y el último valor de la ventana. Recuerda el capítulo 9: con el marco por defecto, `last_value` devuelve la fila actual, así que hay que pedir el marco completo:

```sql
SELECT DISTINCT vendedor,
       first_value(id) OVER w AS primera,
       last_value(id) OVER w AS ultima
FROM ventas
WINDOW w AS (PARTITION BY vendedor ORDER BY fecha, id
             ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING)
ORDER BY vendedor;
-- => Ana | 1 | 9
-- => Iván | 8 | 8
-- => Luis | 3 | 4
-- => Marta | 5 | 7
```

`DISTINCT` se aplica después de las ventanas, así que colapsa las filas repetidas de cada vendedor en una. Es una forma de resumir sin `GROUP BY`, cuando necesitas valores de la fila y no solo agregados. Con `GROUP BY` obtendrías la fecha de la primera y la última venta con `min(fecha)` y `max(fecha)`, pero no su `id`: para eso haría falta otra consulta. La ventana lo da en una sola pasada.

## Resumen

- Para filtrar por el resultado de una ventana (top-N, huecos, duplicados), calcúlala en una subconsulta o CTE y filtra fuera.
- `row_number` da exactamente N filas por grupo; `rank` y `dense_rank` incluyen empates. Siempre con un desempate en el `ORDER BY` de la ventana.
- `lag` y `lead` dan la fila anterior y siguiente dentro de la partición; la primera (o la última) es `NULL` y no debe contar como dato.
- `WINDOW w AS (...)` reutiliza una misma definición de ventana en varias columnas.
- `first_value` y `last_value` necesitan el marco completo (`UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING`) para devolver el primero y el último de la partición.

## Ejercicios

1. **Comprensión.** Sin ejecutar nada, di qué filas devuelve esta consulta sobre `ventas` y por qué cambiaría si `row_number` fuera `rank`:

   ```sql
   SELECT vendedor, id, importe
   FROM (
       SELECT vendedor, id, importe,
              row_number() OVER (PARTITION BY vendedor ORDER BY importe) AS pos
       FROM ventas
   ) r
   WHERE pos = 1;
   ```

   <details class="ej" markdown="1">
   <summary>Solución</summary>

   Devuelve la venta **más pequeña** de cada vendedor, porque el orden es ascendente. Ana tiene 50 (id 2), Luis 80 (id 4), Marta 30 (id 6) e Iván 95 (id 8). Con `rank` en lugar de `row_number`, el resultado sería el mismo mientras no haya empates en el mínimo. Si lo hubiera, `rank` devolvería las dos filas empatadas en el puesto 1, y esta consulta, con `pos = 1`, daría más de una fila por vendedor. Por eso `row_number` garantiza un resultado por grupo, y `rank` solo si quieres todos los empates.

   ```sql
   SELECT vendedor, id, importe
   FROM (
       SELECT vendedor, id, importe,
              row_number() OVER (PARTITION BY vendedor ORDER BY importe, id) AS pos
       FROM ventas
   ) r
   WHERE pos = 1
   ORDER BY vendedor;
   -- => Ana | 2 | 50.00
   -- => Iván | 8 | 95.00
   -- => Luis | 4 | 80.00
   -- => Marta | 6 | 30.00
   ```

   He añadido `id` al `ORDER BY` de la ventana para que el desempate sea determinista, como en el patrón 1.

   </details>

2. **Práctico.** Escribe una consulta que devuelva las lecturas en las que el valor sube respecto a la lectura anterior del mismo sensor. Usa `lag` y un filtro fuera.

   <details class="ej" markdown="1">
   <summary>Solución</summary>

   Calculas el cambio con `lag` en una subconsulta y filtras los positivos. La primera lectura de cada sensor tiene cambio `NULL`, y `NULL > 0` no es verdadero, así que no sale.

   ```sql
   SELECT sensor, minuto, valor, cambio
   FROM (
       SELECT sensor, minuto, valor,
              valor - lag(valor) OVER (PARTITION BY sensor ORDER BY minuto) AS cambio
       FROM lecturas
   ) x
   WHERE cambio > 0
   ORDER BY sensor, minuto;
   -- => A | 2 | 20.5 | 0.5
   -- => A | 3 | 22.0 | 1.5
   ```

   El sensor A sube en los minutos 2 y 3. El sensor B no sube nunca: en el minuto 2 se mantiene en 18.0 y en el minuto 3 baja a 17.5. El minuto 5 del sensor A baja de 22.0 a 21.0, así que tampoco sale.

   </details>

3. **Caso real.** Para cada vendedor, calcula la diferencia entre su venta más grande y la segunda más grande. Los vendedores con una sola venta deben salir con `NULL`. Pista: el `lead` de la venta más grande, con el orden descendente, es la segunda.

   <details class="ej" markdown="1">
   <summary>Solución</summary>

   Ordenas por importe descendente dentro de cada vendedor, y con `lead(importe)` tienes en la fila del primero el importe del segundo. Filtras la fila de posición uno y restas. Iván tiene una sola venta: su `lead` es `NULL`, y la diferencia también.

   ```sql
   SELECT vendedor, importe AS mayor, siguiente, importe - siguiente AS diferencia
   FROM (
       SELECT vendedor, importe,
              lead(importe) OVER (PARTITION BY vendedor ORDER BY importe DESC, id) AS siguiente,
              row_number() OVER (PARTITION BY vendedor ORDER BY importe DESC, id) AS pos
       FROM ventas
   ) r
   WHERE pos = 1
   ORDER BY vendedor;
   -- => Ana | 100.00 | 70.00 | 30.00
   -- => Iván | 95.00 | NULL | NULL
   -- => Luis | 200.00 | 80.00 | 120.00
   -- => Marta | 120.00 | 60.00 | 60.00
   ```

   La combinación de `lead` y `row_number` con la misma ventana aparece a menudo: el primero da el valor de la fila siguiente y el segundo selecciona la fila de referencia. Si necesitaras también el vendedor de la segunda venta, bastaría con devolver `id` en el `lead`.

   </details>
