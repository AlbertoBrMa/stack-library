# GROUP BY, HAVING y FILTER

Agrupar parece lo más sencillo de SQL: pones una columna en `GROUP BY` y cuentas. Pero cada fila de salida de una consulta agregada representa a un **grupo** entero, y casi todos los errores de agregación vienen de olvidar esa frase. Una columna que no está en el `GROUP BY` ni dentro de un agregado no tiene un único valor que mostrar para ese grupo, y PostgreSQL se niega a inventarlo. Otras veces la consulta sí se ejecuta, pero cuenta cosas que no querías contar: los `NULL` de un agregado, las filas que un `WHERE` mal colocado ya ha eliminado, o los grupos que aparecen con un nombre `NULL` que no es un dato sino un grupo sin valor.

En este capítulo vas a ver qué hace `GROUP BY` en el orden lógico de SELECT (capítulo 2), cuándo filtrar con `WHERE` y cuándo con `HAVING`, qué columnas puedes pedir junto a un agregado y por qué, cómo `FILTER` evita reescribir una consulta con `CASE`, y qué pasa con los `NULL` y con las tablas vacías. Los datos son pequeños para que puedas comprobar cada número a mano.

## Los datos del capítulo

Diez ventas de tres vendedores, con una región que a veces es `NULL` (una venta registrada sin zona), una marca de devolución y una tabla pequeña de vendedores con su equipo.

```sql
CREATE TABLE vendedores (
    nombre text PRIMARY KEY,
    equipo text NOT NULL
);

INSERT INTO vendedores VALUES
    ('Ana', 'Costa'),
    ('Luis', 'Interior'),
    ('Marta', 'Costa'),
    ('Iván', 'Interior');

CREATE TABLE ventas (
    id       integer PRIMARY KEY,
    vendedor text NOT NULL REFERENCES vendedores (nombre),
    region   text,
    fecha    date NOT NULL,
    importe  numeric(10, 2) NOT NULL,
    devuelta boolean NOT NULL DEFAULT false
);

INSERT INTO ventas VALUES
    (1, 'Ana',   'Norte', '2026-01-10', 100.00, false),
    (2, 'Ana',   'Norte', '2026-01-12',  50.00, true),
    (3, 'Luis',  'Sur',   '2026-01-15', 200.00, false),
    (4, 'Luis',  'Sur',   '2026-02-01',  80.00, false),
    (5, 'Marta', 'Norte', '2026-02-03', 120.00, false),
    (6, 'Marta', 'Norte', '2026-02-09',  30.00, true),
    (7, 'Marta', NULL,    '2026-02-20',  60.00, false),
    (8, 'Iván',  'Sur',   '2026-03-01',  95.00, false),
    (9, 'Ana',   'Norte', '2026-03-02',  70.00, false),
    (10, 'Luis', 'Sur',   '2026-03-05',  40.00, true);
```

## Qué es un grupo

`GROUP BY` reparte las filas de entrada en grupos según el valor de una o varias expresiones. Después, cada agregado (`count`, `sum`, `avg`, `min`, `max`…) calcula **un valor por grupo**, y la consulta devuelve **una fila por grupo**:

```sql
SELECT region, count(*) AS ventas, sum(importe) AS total
FROM ventas
GROUP BY region
ORDER BY region;
-- => Norte | 5 | 370.00
-- => Sur | 4 | 415.00
-- => NULL | 1 | 60.00
```

Tres observaciones que valen para todo el capítulo:

- Las filas con `region` `NULL` forman **un grupo propio**. `GROUP BY` trata los `NULL` como iguales entre sí, al revés que `=` (capítulo 3). Aquí el grupo sale con la palabra `NULL`, que no es un texto: es el grupo de las ventas sin región.
- `count(*)` cuenta filas del grupo, incluidas las que tienen `NULL` en cualquier columna.
- En `ORDER BY`, `NULL` va al final por defecto en orden ascendente. No es un dato más del orden alfabético; es una regla de ordenación.

Los 370,00 de Norte son 100 + 50 + 120 + 30 + 70, y incluyen las dos devoluciones (`devuelta = true`), porque ni el `GROUP BY` ni `sum` las distinguen. Eso lo arreglaremos con `FILTER` más abajo.

## El orden lógico, otra vez

Un `WHERE` se evalúa **antes** de agrupar, y un `HAVING` **después**. Si la condición habla de filas, va en el `WHERE`; si habla de un agregado, va en el `HAVING`:

```sql
SELECT vendedor, count(*) AS ventas
FROM ventas
WHERE NOT devuelta
GROUP BY vendedor
HAVING count(*) >= 2
ORDER BY vendedor;
-- => Ana | 2
-- => Luis | 2
-- => Marta | 2
```

Primero, el `WHERE` quita las devoluciones: quedan siete filas. Después se agrupa por vendedor, y el `HAVING` se queda con los que tienen al menos dos ventas no devueltas. Iván tiene una sola venta y desaparece.

El error típico es poner un agregado en el `WHERE`. Aquí PostgreSQL no puede calcular `sum` antes de haber agrupado:

```sql
-- error: SQLSTATE 42803
SELECT vendedor FROM ventas WHERE sum(importe) > 100 GROUP BY vendedor;
```

Lo que buscabas es `HAVING sum(importe) > 100`. El error es útil: te dice que el agregado se evalúa en otro momento. Y el `WHERE` tiene una ventaja de rendimiento, porque reduce las filas antes de agrupar (capítulo 13 de *Bases de datos relacionales por dentro* explica cuánto cuesta cada paso).

## Lo que puedes pedir junto a un agregado

En un `SELECT` agregado, cada columna tiene que ser una de estas dos cosas: una columna del `GROUP BY` o un agregado. Cualquier otra no tiene un valor único para el grupo:

```sql
-- error: SQLSTATE 42803
SELECT region, vendedor, sum(importe) FROM ventas GROUP BY region;
```

En Norte hay tres vendedores distintos: ¿cuál mostrar? PostgreSQL no elige, y rechaza la consulta. La solución depende de lo que quieras: agrupar por las dos columnas, o usar un agregado que devuelva un valor concreto, como `min(vendedor)` o `string_agg`, que verás más abajo.

Hay una excepción importante. Si agrupas por la **clave primaria** de una tabla, PostgreSQL sabe que sus otras columnas dependen de esa clave (cada valor de la clave identifica una sola fila), y las permite sin agregarlas:

```sql
SELECT vd.nombre, vd.equipo, count(*) AS ventas
FROM vendedores vd
JOIN ventas v ON v.vendedor = vd.nombre
GROUP BY vd.nombre
ORDER BY vd.nombre;
-- => Ana | Costa | 3
-- => Iván | Interior | 1
-- => Luis | Interior | 3
-- => Marta | Costa | 3
```

`equipo` no está en el `GROUP BY`, pero como `nombre` es la clave de `vendedores`, cada grupo tiene un único equipo. Es una propiedad del esquema, no de la consulta: si `vendedores` no tuviera clave primaria en `nombre`, la misma consulta fallaría. Esto es una ventaja real del modelo relacional (capítulo 1 y capítulo 12 de *Bases de datos*), pero solo funciona si la clave existe y es la que agrupas.

## `FILTER`: contar solo lo que cumple una condición

Antes de `FILTER`, para contar solo las devoluciones había que meter un `CASE` dentro del agregado. `FILTER` lo dice directamente: el agregado solo recibe las filas que cumplen la condición.

```sql
SELECT vendedor,
       count(*) AS total,
       count(*) FILTER (WHERE devuelta) AS devueltas,
       sum(importe) FILTER (WHERE NOT devuelta) AS vendido
FROM ventas
GROUP BY vendedor
ORDER BY vendedor;
-- => Ana | 3 | 1 | 170.00
-- => Iván | 1 | 0 | 95.00
-- => Luis | 3 | 1 | 280.00
-- => Marta | 3 | 1 | 180.00
```

Son tres agregados distintos en la misma pasada sobre la tabla. El `count(*)` de Iván con `FILTER` sale `0`, no `NULL`: `count` nunca devuelve `NULL`, y eso es lo que hace bien la consulta. Con `sum` sí aparece `NULL` cuando ninguna fila cumple, por eso `sum(importe) FILTER (...)` tendría que ir con `coalesce` si el resultado va a usarse en una suma.

La forma equivalente con `CASE` es esta:

```sql
SELECT vendedor,
       count(*) AS total,
       count(CASE WHEN devuelta THEN 1 END) AS devueltas,
       sum(CASE WHEN NOT devuelta THEN importe END) AS vendido
FROM ventas
GROUP BY vendedor
ORDER BY vendedor;
-- => Ana | 3 | 1 | 170.00
-- => Iván | 1 | 0 | 95.00
-- => Luis | 3 | 1 | 280.00
-- => Marta | 3 | 1 | 180.00
```

Obtienes el mismo resultado. `FILTER` tiene la ventaja de que la intención está escrita en el lugar correcto, y es más fácil de leer cuando hay muchos indicadores. PostgreSQL lo documenta desde hace años y sirve también para las funciones de ventana (capítulo 9); los `CASE` son lo que hace cualquier SQL estándar y lo que tendrás que leer en código ajeno.

## `NULL` dentro de los agregados

Los agregados ignoran los `NULL` de su argumento, salvo `count(*)`, que cuenta filas. Y sobre cero filas, `sum`, `avg`, `min` y `max` devuelven `NULL`, mientras que `count` devuelve `0`:

```sql
SELECT count(*), count(region) FROM ventas ORDER BY 1;
-- => 10 | 9

SELECT count(*), count(region), sum(importe)
FROM ventas
WHERE importe > 1000
ORDER BY 1;
-- => 0 | 0 | NULL
```

La primera consulta muestra la diferencia: diez filas, pero solo nueve tienen región. La segunda, una tabla vacía para el filtro, muestra que `count` vale cero y `sum` vale `NULL`. Un informe que espera un total y recibe `NULL` puede romperse en la aplicación, y de ahí el `coalesce` del capítulo 7.

Hay una consecuencia que a menudo sorprende: un agregado sin `GROUP BY` siempre devuelve **una fila**, aunque la entrada esté vacía (la de arriba). Un `GROUP BY` sobre una entrada vacía, en cambio, devuelve cero filas.

## Cadenas y orden dentro del grupo

`string_agg` concatena los valores de un grupo, y acepta un `ORDER BY` propio. Sin él, el orden de los valores no está garantizado:

```sql
SELECT vendedor,
       string_agg(importe::text, ' + ' ORDER BY fecha) AS importes
FROM ventas
GROUP BY vendedor
ORDER BY vendedor;
-- => Ana | 100.00 + 50.00 + 70.00
-- => Iván | 95.00
-- => Luis | 200.00 + 80.00 + 40.00
-- => Marta | 120.00 + 30.00 + 60.00
```

Este es un agregado con orden propio, y es la forma de resolver el caso de `vendedor` y `region` del apartado anterior sin tener que agrupar por ellos.

## `ROLLUP` y el `NULL` que es un grupo

`ROLLUP` añade filas de subtotales. El problema es que el total general tiene `NULL` en la columna agrupada, igual que la venta sin región. Para distinguirlos, `GROUPING()` devuelve `1` en las filas de subtotal:

```sql
SELECT GROUPING(region) AS es_total, region, count(*) AS ventas
FROM ventas
GROUP BY ROLLUP (region)
ORDER BY GROUPING(region), region;
-- => 0 | Norte | 5
-- => 0 | Sur | 4
-- => 0 | NULL | 1
-- => 1 | NULL | 10
```

La fila de la venta sin región tiene `GROUPING` cero: es un grupo real. La última fila, con `GROUPING` uno, es el total general. Mirar solo la columna `region` no basta para distinguirlas, y esa es la razón de `GROUPING()`.

## Resumen

- `GROUP BY` produce una fila por grupo, y un agregado calcula un valor por grupo. Los `NULL` de la columna agrupada forman su propio grupo.
- `WHERE` filtra filas antes de agrupar; `HAVING` filtra grupos después. Un agregado en el `WHERE` falla con `42803`.
- Cada columna de un `SELECT` agregado debe estar en el `GROUP BY` o dentro de un agregado. Agrupar por una clave primaria permite las demás columnas de su tabla.
- `FILTER` aplica una condición a un solo agregado; es la forma clara de `CASE WHEN` dentro de `count` y `sum`.
- `count` nunca devuelve `NULL`, pero `sum`, `avg`, `min` y `max` sobre cero filas, sí. Un agregado sin `GROUP BY` siempre devuelve una fila.
- `string_agg(... ORDER BY ...)` fija el orden de los valores; `GROUPING()` distingue los subtotales de los `NULL` reales.

## Ejercicios

1. **Comprensión.** Sin ejecutar nada, di qué devuelve esta consulta y por qué no hay ninguna fila de Iván:

   ```sql
   SELECT vendedor, count(*) AS n
   FROM ventas
   WHERE NOT devuelta
   GROUP BY vendedor
   HAVING sum(importe) > 150
   ORDER BY vendedor;
   ```

   <details class="ej" markdown="1">
   <summary>Solución</summary>

   El `WHERE` deja las ventas no devueltas: Ana tiene 100 + 70 = 170, Luis 200 + 80 = 280, Marta 120 + 60 = 180 e Iván 95. El `HAVING` deja los grupos con más de 150: Ana, Luis y Marta. Iván tiene 95 y se queda fuera. El `count` cuenta sus ventas no devueltas, así que el resultado es Ana con 2, Luis con 2 y Marta con 2. Ojo: Marta tiene dos ventas no devueltas (120 y 60), no tres.

   ```sql
   SELECT vendedor, count(*) AS n
   FROM ventas
   WHERE NOT devuelta
   GROUP BY vendedor
   HAVING sum(importe) > 150
   ORDER BY vendedor;
   -- => Ana | 2
   -- => Luis | 2
   -- => Marta | 2
   ```

   </details>

2. **Práctico.** Escribe una consulta que devuelva, por región, el número de ventas, el número de devoluciones y el importe devuelto. Usa `FILTER`. Incluye la fila de la venta sin región.

   <details class="ej" markdown="1">
   <summary>Solución</summary>

   Agrupas por `region`, que puede ser `NULL`, y usas `FILTER` para las devoluciones. Como `count(*)` ya cuenta las ventas, las devoluciones son `count(*) FILTER (WHERE devuelta)`. El importe devuelto es `sum(importe) FILTER (WHERE devuelta)`, que sale `NULL` si no hay devoluciones en un grupo; aquí siempre hay al menos una en Norte y Sur, así que no hace falta `coalesce`.

   ```sql
   SELECT region,
          count(*) AS ventas,
          count(*) FILTER (WHERE devuelta) AS devoluciones,
          sum(importe) FILTER (WHERE devuelta) AS importe_devuelto
   FROM ventas
   GROUP BY region
   ORDER BY region;
   -- => Norte | 5 | 2 | 80.00
   -- => Sur | 4 | 1 | 40.00
   -- => NULL | 1 | 0 | NULL
   ```

   La fila `NULL` tiene `importe_devuelto` `NULL` porque ninguna de sus ventas está devuelta. Si el informe lo va a sumar, lo envolverías en `coalesce`. Y fíjate en que `devoluciones` sale `0` ahí, no `NULL`: `count` nunca devuelve `NULL`.

   </details>

3. **Caso real.** Un responsable quiere ver los equipos cuya proporción de devoluciones supera el 30 %. Escribe la consulta y explica por qué la proporción no puede ir en el `WHERE`.

   <details class="ej" markdown="1">
   <summary>Solución</summary>

   La proporción (devoluciones entre ventas) es un agregado, así que existe solo después de agrupar y va en el `HAVING`. Como `equipo` no es clave de `vendedores`, la agrupación tiene que ser por esa columna. En el `WHERE` no puede aparecer porque se evalúa antes de agrupar, igual que el error `42803` de arriba.

   ```sql
   SELECT vd.equipo,
          count(*) AS ventas,
          count(*) FILTER (WHERE v.devuelta) AS devoluciones
   FROM vendedores vd
   JOIN ventas v ON v.vendedor = vd.nombre
   GROUP BY vd.equipo
   HAVING count(*) FILTER (WHERE v.devuelta) * 1.0 / count(*) > 0.3
   ORDER BY vd.equipo;
   -- => Costa | 6 | 2
   ```

   Costa tiene seis ventas (las de Ana y Marta) y dos devueltas: 2/6, un 33 %, que supera el 30 %. Interior tiene cuatro (las de Luis e Iván) y una devuelta: 1/4, un 25 %, que no llega. Si quitas el `HAVING`, las dos filas aparecen, y así puedes comprobar las cifras de cada equipo antes de fiarte del filtro.

   </details>
