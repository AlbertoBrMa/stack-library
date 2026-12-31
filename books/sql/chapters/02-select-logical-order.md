# El orden lógico de SELECT

Escribes `SELECT` en un orden: primero la lista de columnas, luego `FROM`, luego `WHERE`, y así hasta `ORDER BY`. Pero el motor no lo evalúa en ese orden. Si le pides una columna con un alias definido en la misma lista de `SELECT`, a veces funciona y a veces no, y la regla que lo explica es el **orden lógico** de la consulta: el orden en que cada cláusula opera sobre el resultado de la anterior. Entenderlo te ahorra la mayoría de los errores de «la columna no existe» que aparecen al principio, y te explica por qué `ORDER BY` puede usar un alias que `WHERE` no admite.

En este capítulo vas a ver las cláusulas en su orden lógico, a comprobarlo con consultas que fallan a propósito, y a escribir las consultas de forma que lo respeten. El orden lógico no es el orden en que PostgreSQL ejecuta el plan: el planificador lo reordena siempre que el resultado sea el mismo (capítulo 10 de *Bases de datos relacionales por dentro*), pero el significado de la consulta sigue el orden lógico, y es con él con el que debes razonar.

## Las cláusulas, en orden

Para una consulta sencilla, el orden lógico es este:

1. `FROM` (y los `JOIN`): se construye la relación de partida, el producto de las tablas combinadas por sus condiciones.
2. `WHERE`: se descartan las filas que no cumplen la condición.
3. `GROUP BY`: las filas que quedan se agrupan.
4. `HAVING`: se descartan los grupos que no cumplen la condición.
5. `SELECT`: se calculan las expresiones de la lista de columnas (y las funciones de ventana, capítulo 9).
6. `DISTINCT`: se eliminan los duplicados del resultado.
7. `ORDER BY`: se ordenan las filas.
8. `LIMIT` y `OFFSET`: se recorta el resultado.

Cada paso recibe una relación y produce otra. Por eso `WHERE` no puede ver lo que `SELECT` aún no ha calculado: en el paso 2 esa columna todavía no existe. Y por eso `ORDER BY` sí puede ver los alias de `SELECT`: va después.

Los datos de este capítulo son un pequeño registro de pedidos:

```sql
CREATE TABLE pedidos (
    id       integer PRIMARY KEY,
    cliente  text          NOT NULL,
    total    numeric(10,2) NOT NULL,
    fecha    date          NOT NULL
);

INSERT INTO pedidos (id, cliente, total, fecha) VALUES
    (1, 'Ana',   120.50, '2026-01-10'),
    (2, 'Luis',   40.00, '2026-01-12'),
    (3, 'Ana',    15.25, '2026-02-01'),
    (4, 'Marta',  89.90, '2026-02-03'),
    (5, 'Luis',  220.00, '2026-02-07');
```

## El alias no existe en WHERE

Un alias de columna nace en el paso 5 (`SELECT`). Si lo usas en el paso 2 (`WHERE`), no existe todavía:

```sql
-- error: SQLSTATE 42703
SELECT total * 1.21 AS con_iva
FROM pedidos
WHERE con_iva > 100;
```

El error `42703` (columna inexistente) no es un fallo del motor: es la regla. Para filtrar por el valor calculado tienes dos opciones. La primera es repetir la expresión, que es lo más claro en una consulta sencilla:

```sql
SELECT id, total * 1.21 AS con_iva
FROM pedidos
WHERE total * 1.21 > 100
ORDER BY id;
-- => 1 | 145.8050
-- => 4 | 108.7790
-- => 5 | 266.2000
```

La segunda es envolver la consulta en una subconsulta, que convierte el resultado del paso 5 en una relación nueva que el `WHERE` externo sí ve:

```sql
SELECT id, con_iva
FROM (SELECT id, total * 1.21 AS con_iva FROM pedidos) AS t
WHERE con_iva > 100
ORDER BY id;
-- => 1 | 145.8050
-- => 4 | 108.7790
-- => 5 | 266.2000
```

Fíjate en los decimales: `total` es `numeric(10,2)` y `1.21` es un literal `numeric`, así que el producto tiene escala 4 (`145.8050`), y PostgreSQL no lo redondea por su cuenta. Es una decisión de tipos que verás muchas veces: para dinero conviene `numeric`, no `float`.

## El alias sí existe en ORDER BY

Como `ORDER BY` va después del `SELECT`, sí puede usar el alias. Ordenemos el total gastado por cliente:

```sql
SELECT cliente, sum(total) AS total_cliente
FROM pedidos
GROUP BY cliente
ORDER BY total_cliente DESC;
-- => Luis | 260.00
-- => Ana | 135.75
-- => Marta | 89.90
```

Ahora el mismo alias en `HAVING` falla, porque `HAVING` opera en el paso 4, antes del `SELECT`:

```sql
-- error: SQLSTATE 42703
SELECT cliente, sum(total) AS total_cliente
FROM pedidos
GROUP BY cliente
HAVING total_cliente > 100;
```

La regla es la misma: a la izquierda de cada alias, el alias no existe. `HAVING` tiene que repetir la expresión (`HAVING sum(total) > 100`), y en las consultas largas es habitual envolverla en una subconsulta o en una CTE, como verás en el capítulo 11.

## Agrupar obliga a pensar en grupos

El orden lógico explica otro error clásico. Si agrupas por `cliente`, cada grupo tiene muchas filas, y `SELECT` no puede devolver `id` como si cada grupo tuviera uno solo:

```sql
-- error: SQLSTATE 42803
SELECT cliente, id, sum(total)
FROM pedidos
GROUP BY cliente;
```

Aquí el motor se queja con `42803` (error de agrupación): la columna `id` no aparece en `GROUP BY` ni dentro de una función de agregado. Una columna de un grupo solo tiene un valor si la agrupas o si la agregas. El capítulo 8 trata este punto a fondo; por ahora basta con saber que es consecuencia directa del paso 3 anterior al `SELECT`.

## DISTINCT y LIMIT

`DISTINCT` opera en el paso 6, después de calcular las columnas. Por eso puede eliminar duplicados de expresiones que no existían en las tablas originales:

```sql
SELECT DISTINCT date_trunc('month', fecha) AS mes
FROM pedidos
ORDER BY mes;
-- => 2026-01-01 00:00:00+00
-- => 2026-02-01 00:00:00+00
```

`LIMIT` y `OFFSET` son el último paso, y por eso su resultado solo tiene sentido con un `ORDER BY` antes. Sin él, la base de datos te devuelve *algunas* cinco filas, no «las cinco primeras»:

```sql
SELECT id, total
FROM pedidos
ORDER BY total DESC
LIMIT 2;
-- => 5 | 220.00
-- => 1 | 120.50
```

Esta consulta es determinista porque los totales son distintos. Si dos pedidos tuvieran el mismo total, el orden entre ellos sería arbitrario, y la paginación de una API podría repetir o saltarse filas entre una página y la siguiente. La solución es añadir un desempate único, como `ORDER BY total DESC, id`, y es un patrón que vuelve en cuanto escribes una API paginada.

## Por qué importa el orden lógico al escribir

Cuando una consulta no hace lo que esperas, recorrer el orden lógico suele darte la respuesta en un minuto. Pregúntate: en qué paso se evalúa esta expresión, y qué columnas existen en ese paso. Si la respuesta es «en el `WHERE`, y la columna es un alias del `SELECT`», ya tienes el problema. Lo mismo ocurre con las funciones de ventana: se calculan en el paso 5, así que no pueden aparecer en `WHERE`, y para filtrar por ellas hay que envolver la consulta, como en el capítulo 9.

Hay una consecuencia práctica más. Como el `WHERE` se evalúa antes que el `GROUP BY` y el `SELECT`, filtrar lo antes posible reduce el trabajo de todas las cláusulas siguientes. Pero el planificador también lo hace por ti cuando puede demostrar que es equivalente, así que no pierdas tiempo en reordenar cláusulas a mano: escribe la condición donde pertenece lógicamente, y deja que el motor optimice.

## Resumen

- El orden lógico es `FROM` → `WHERE` → `GROUP BY` → `HAVING` → `SELECT` → `DISTINCT` → `ORDER BY` → `LIMIT`. Cada paso recibe una relación y produce otra.
- Un alias del `SELECT` no existe en `WHERE`, `GROUP BY` ni `HAVING` (`42703`). Sí existe en `ORDER BY`.
- Para filtrar por un valor calculado, repite la expresión o envuelve la consulta en una subconsulta.
- Agrupar significa que cada columna de `SELECT` debe estar en `GROUP BY` o dentro de un agregado (`42803`).
- `LIMIT` sin `ORDER BY` devuelve filas arbitrarias. Para paginar de forma estable, usa un desempate único.
- El planificador puede reordenar la ejecución, pero el significado de la consulta sigue el orden lógico.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Quieres los pedidos de más de 100 euros con IVA incluido (21 %) y una etiqueta «grande» si superan 200. Escribe la consulta sin repetir la expresión del IVA más de una vez y explica qué paso del orden lógico hace posible cada parte.</summary>

Hay que calcular el IVA en el `SELECT` y filtrar por él, así que el filtro necesita el valor calculado. Una forma es una subconsulta que calcula `con_iva` y filtra fuera:

```sql
SELECT id, con_iva, etiqueta
FROM (
    SELECT id, total * 1.21 AS con_iva,
           CASE WHEN total * 1.21 > 200 THEN 'grande' ELSE 'normal' END AS etiqueta
    FROM pedidos
) AS t
WHERE con_iva > 100
ORDER BY id;
-- => 1 | 145.8050 | normal
-- => 4 | 108.7790 | normal
-- => 5 | 266.2000 | grande
```

El `WHERE` externo ve `con_iva` porque opera sobre el resultado de la subconsulta, que ya ejecutó su `SELECT`. El `CASE` sí puede repetir `total * 1.21` porque está dentro del paso 5, donde `total` existe. Las filas que cumplen son 1, 4 y 5. Un `CASE` no puede usar `con_iva` en el mismo `SELECT` que lo define, y esa es la misma regla que el alias en `WHERE`.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe la consulta que devuelve la fecha del último pedido de cada cliente, ordenada por esa fecha descendente. ¿Dónde aparece `GROUP BY` y por qué no puedes añadir `id` al `SELECT`?</summary>

```sql
SELECT cliente, max(fecha) AS ultimo
FROM pedidos
GROUP BY cliente
ORDER BY ultimo DESC;
-- => Luis | 2026-02-07
-- => Marta | 2026-02-03
-- => Ana | 2026-02-01
```

El `GROUP BY` ocurre en el paso 3, así que las filas de cada cliente se agrupan antes de calcular nada. `max(fecha)` es un agregado y puede resumir el grupo a un valor. Si añades `id` al `SELECT`, tendrías un grupo con varios `id` y no habría un valor único que mostrar: el motor da `42803`, como vimos en el capítulo. Si de verdad quieres el `id` del último pedido, necesitas otra técnica (una función de ventana o `DISTINCT ON`, capítulo 10).

Hay que notar que el orden de las filas del resultado lo impone el `ORDER BY` del paso 7; el `GROUP BY` del paso 3 no garantiza ningún orden.
</details>

<details class="ej" markdown="1">
<summary>3. Un compañero escribe <code>SELECT id, total FROM pedidos ORDER BY total DESC LIMIT 10 OFFSET 10</code> para la página 2 de un listado, y a veces ve un pedido repetido en las páginas 1 y 2. ¿Qué pasa y cómo lo arreglas?</summary>

Con `ORDER BY total DESC` no hay desempate: si dos pedidos tienen el mismo total, el orden relativo entre ellos no está definido. Entre dos peticiones, PostgreSQL puede devolverlos en un orden distinto, y el pedido que cae justo en la frontera entre las páginas 1 y 2 aparece en las dos, o no aparece en ninguna. Con `OFFSET` el problema es doble: cada página vuelve a calcular la ordenación completa, y cualquier cambio en la tabla entre dos peticiones desplaza las filas.

Lo arreglas con una clave de ordenación total, que incluya una columna única:

```sql
SELECT id, total
FROM pedidos
ORDER BY total DESC, id
LIMIT 10 OFFSET 10;
```

Con `id` como desempate, el orden es único y las páginas son disjuntas. Para listados muy grandes conviene además la paginación por clave («dame los siguientes después de este `(total, id)`»), que no recorre las filas saltadas.
</details>
