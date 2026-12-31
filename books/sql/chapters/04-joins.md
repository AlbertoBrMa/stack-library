# Joins: el producto filtrado

Un `JOIN` es la operación que más consultas SQL escribe, y también la que más veces sale mal sin dar error. El motivo es que un join no es una operación nueva, sino una combinación de dos cosas que ya conoces: el producto cartesiano de dos relaciones (cada fila de una con cada fila de la otra) y un filtro que se queda con las parejas que cumplen una condición. Todo lo demás (`INNER`, `LEFT`, `RIGHT`, `FULL`, `CROSS`, la autocombinación) son variantes de cómo tratar las filas que no encuentran pareja.

En este capítulo vas a ver los tipos de join desde ese modelo, a escribir la condición en `ON` o en `WHERE` sabiendo qué cambia en cada caso, a contar sin perder filas con un `LEFT JOIN`, y a leer un join sobre la misma tabla. Sobre cómo PostgreSQL decide el algoritmo para ejecutar cada join (nested loop, hash o merge), el capítulo 12 de *Bases de datos relacionales por dentro* tiene el detalle; aquí nos interesa qué significa la consulta, no cómo se ejecuta.

## Un join es un producto filtrado

Creemos dos relaciones pequeñas: clientes y pedidos. Hay un cliente sin pedidos (Pedro), y un pedido sin cliente identificado (el número 14, de un comprador que no se registró).

```sql
CREATE TABLE clientes (
    id      integer PRIMARY KEY,
    nombre  text NOT NULL
);

CREATE TABLE pedidos (
    id          integer PRIMARY KEY,
    cliente_id  integer REFERENCES clientes (id),
    total       numeric(10,2) NOT NULL
);

INSERT INTO clientes (id, nombre) VALUES (1, 'Ana'), (2, 'Luis'), (3, 'Marta'), (4, 'Pedro');

INSERT INTO pedidos (id, cliente_id, total) VALUES
    (10, 1, 120.50),
    (11, 1,  15.25),
    (12, 2,  40.00),
    (13, 3,  89.90),
    (14, NULL, 9.99);
```

`REFERENCES` declara una clave foránea (la veremos en el capítulo 12): `pedidos.cliente_id` tiene que existir en `clientes`, o ser nulo. Por eso el pedido 14 puede no tener cliente.

El producto cartesiano de dos tablas tiene cuatro por cinco filas: veinte. Lo escribes con `CROSS JOIN`, o con una coma en el `FROM`:

```sql
SELECT count(*) AS parejas FROM clientes CROSS JOIN pedidos ORDER BY parejas;
-- => 20
```

Casi nunca quieres las veinte filas. Quieres las parejas en las que el pedido pertenece al cliente, y eso es el `JOIN` con una condición:

```sql
SELECT c.nombre, p.id AS pedido, p.total
FROM clientes c
JOIN pedidos p ON p.cliente_id = c.id
ORDER BY p.id;
-- => Ana | 10 | 120.50
-- => Ana | 11 | 15.25
-- => Luis | 12 | 40.00
-- => Marta | 13 | 89.90
```

Este es el `INNER JOIN`, que es lo que escribe `JOIN` sin más. Devuelve solo las parejas que cumplen la condición. Pedro, que no tiene pedidos, desaparece; el pedido 14, que no tiene cliente, también. Las dos filas que faltan son justo lo que los siguientes tipos de join sirven para rescatar.

Un detalle de sintaxis que evita errores: los alias (`c`, `p`) son obligatorios cuando una columna existe en las dos tablas. Si escribes `SELECT id FROM clientes c JOIN pedidos p ON ...`, la columna `id` es ambigua, y el motor lo dice:

```sql
-- error: SQLSTATE 42702
SELECT id FROM clientes c JOIN pedidos p ON p.cliente_id = c.id;
```

## ON frente a WHERE en un join interno

En un `INNER JOIN`, la condición puede ir en `ON` o en `WHERE`, y el resultado es el mismo. Las dos consultas siguientes son equivalentes:

```sql
SELECT c.nombre, p.id FROM clientes c JOIN pedidos p ON p.cliente_id = c.id ORDER BY p.id;
SELECT c.nombre, p.id FROM clientes c JOIN pedidos p ON true WHERE p.cliente_id = c.id ORDER BY p.id;
-- => Ana | 10
-- => Ana | 11
-- => Luis | 12
-- => Marta | 13
```

La segunda usa un `ON true` deliberadamente raro para mostrar que la condición se puede poner en cualquiera de los dos sitios. En un join interno, el planificador las trata igual. Pero la costumbre de escribir en `ON` las condiciones que relacionan las tablas y en `WHERE` las que filtran una sola tabla es la que te evita el error del siguiente apartado.

## LEFT JOIN: conservar las filas de la izquierda

Un `LEFT JOIN` devuelve todas las filas de la tabla de la izquierda. Las que no encuentran pareja aparecen una vez, con las columnas de la derecha a `NULL`:

```sql
SELECT c.nombre, p.id AS pedido
FROM clientes c
LEFT JOIN pedidos p ON p.cliente_id = c.id
ORDER BY c.id, p.id;
-- => Ana | 10
-- => Ana | 11
-- => Luis | 12
-- => Marta | 13
-- => Pedro | NULL
```

Pedro está en el resultado, con el pedido a `NULL`. Esa fila es la que un `INNER JOIN` no te daría, y es la base de casi todas las consultas de «todos los X y sus Y, aunque no tengan». El capítulo 5 usa la misma idea para buscar las filas que **no** tienen pareja.

El pedido 14 no aparece, porque el `LEFT JOIN` conserva la tabla de la izquierda, no la de la derecha. Para conservar también los pedidos sin cliente, tendrías que cambiar el orden de las tablas o usar `FULL JOIN`, que mantiene las filas no emparejadas de los dos lados.

## Dónde poner la condición en un LEFT JOIN

Esta es la trampa más cara del capítulo. Supón que quieres los clientes y, de cada uno, sus pedidos de más de 50 euros. Hay dos formas de escribirlo que parecen iguales, y no lo son:

```sql
SELECT c.nombre, p.id AS pedido
FROM clientes c
LEFT JOIN pedidos p ON p.cliente_id = c.id AND p.total > 50
ORDER BY c.id, p.id;
-- => Ana | 10
-- => Luis | NULL
-- => Marta | 13
-- => Pedro | NULL
```

```sql
SELECT c.nombre, p.id AS pedido
FROM clientes c
LEFT JOIN pedidos p ON p.cliente_id = c.id
WHERE p.total > 50
ORDER BY c.id, p.id;
-- => Ana | 10
-- => Marta | 13
```

En la primera, la condición `p.total > 50` forma parte del `ON`: decide qué pedidos se emparejan, y los clientes sin pedido que cumpla la condición se conservan con `NULL`. Luis y Pedro siguen en el resultado. En la segunda, la misma condición está en el `WHERE`, que se aplica **después** del join. Luis tiene un pedido de 40 euros, que no cumple, así que su fila desaparece; Pedro tiene `NULL` en `p.total`, y `NULL > 50` es desconocido. Las dos filas se pierden, y el `LEFT JOIN` se convierte en un `INNER JOIN` sin que lo hayas pedido.

La regla es esta: en un `LEFT JOIN`, los filtros de la tabla de la **derecha** van en el `ON` si quieres conservar las filas de la izquierda, y en el `WHERE` solo si de verdad quieres descartarlas. Si dudas, escribe el filtro en `ON` y cuenta las filas.

## Contar sin perder filas

Un caso habitual es contar los pedidos de cada cliente, incluidos los que no tienen ninguno. Con `LEFT JOIN` y `count` hay que contar la columna de la derecha, no `*`:

```sql
SELECT c.nombre, count(*) AS filas, count(p.id) AS pedidos
FROM clientes c
LEFT JOIN pedidos p ON p.cliente_id = c.id
GROUP BY c.nombre
ORDER BY c.nombre;
-- => Ana | 2 | 2
-- => Luis | 1 | 1
-- => Marta | 1 | 1
-- => Pedro | 1 | 0
```

Pedro tiene una fila (la del `LEFT JOIN` sin pareja), así que `count(*)` da 1. Pero `count(p.id)` cuenta solo los `id` no nulos, y da 0. Esta diferencia viene del capítulo 3 y te salvará de un «la cuenta me da 1 cuando debería ser 0». El `GROUP BY` que agrupa lo verás en detalle en el capítulo 8.

## Autocombinación: la misma tabla dos veces

Un join también puede combinar una tabla consigo misma, siempre que le pongas dos alias distintos. Es la forma de recorrer una jerarquía de un nivel. Una tabla de empleados con su jefe:

```sql
CREATE TABLE empleados (
    id       integer PRIMARY KEY,
    nombre   text NOT NULL,
    jefe_id  integer REFERENCES empleados (id)
);

INSERT INTO empleados (id, nombre, jefe_id) VALUES
    (1, 'Elena', NULL),
    (2, 'Raúl', 1),
    (3, 'Sofía', 1),
    (4, 'Tomás', 2);

SELECT e.nombre AS empleado, j.nombre AS jefe
FROM empleados e
LEFT JOIN empleados j ON j.id = e.jefe_id
ORDER BY e.id;
-- => Elena | NULL
-- => Raúl | Elena
-- => Sofía | Elena
-- => Tomás | Raúl
```

Elena no tiene jefe, así que su fila necesita `LEFT JOIN` para aparecer. Para recorrer más niveles, o toda la cadena, no basta con un join: necesitas una consulta recursiva, que es el tema del capítulo 11.

## Un join es una relación

Igual que en el capítulo 1, el resultado de un join es una relación, y puedes usarla como cualquier otra. Por eso puedes unir una consulta con joins a otra tabla, o agregar sobre ella, sin cambiar de herramienta. Lo que sí cambia al crecer el número de tablas es el número de formas de hacer las uniones: con tres o cuatro tablas, el orden en que escribes los joins no afecta al resultado de un `INNER JOIN`, pero sí a la legibilidad, y con un `LEFT JOIN` en medio el orden sí cambia lo que sale. Escribe los joins en el orden en que se lee la historia del dato, y comprueba con pocas filas qué sale.

## Resumen

- Un join es un producto cartesiano filtrado por la condición de `ON`. `CROSS JOIN` es el producto sin filtro.
- `INNER JOIN` devuelve solo las parejas que cumplen la condición. `LEFT JOIN` conserva todas las de la izquierda, con `NULL` a la derecha cuando no hay pareja.
- En un `LEFT JOIN`, los filtros de la tabla derecha van en `ON` para conservar filas, y en `WHERE` solo para descartarlas.
- Para contar filas emparejadas usa `count(columna_de_la_derecha)`; `count(*)` cuenta también la fila sin pareja.
- Una autocombinación necesita dos alias. Para jerarquías de más niveles, hace falta recursión (capítulo 11).
- Las columnas repetidas entre tablas se califican con el alias (`c.id`, `p.id`); la falta de calificación da `42702`.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Quieres la lista de todos los clientes con su número de pedidos y el total gastado, sin perder a los que no han comprado. ¿Qué tipo de join usas y qué función de agregado aplicas a la columna de pedidos?</summary>

```sql
SELECT c.nombre, count(p.id) AS pedidos, COALESCE(sum(p.total), 0) AS gastado
FROM clientes c
LEFT JOIN pedidos p ON p.cliente_id = c.id
GROUP BY c.nombre
ORDER BY c.nombre;
-- => Ana | 2 | 135.75
-- => Luis | 1 | 40.00
-- => Marta | 1 | 89.90
-- => Pedro | 0 | 0
```

Usas `LEFT JOIN` para que Pedro aparezca, y `count(p.id)` para que cuente cero cuando no hay pedido. Como `sum` devuelve `NULL` si todos los valores son nulos, `COALESCE` pone un cero para Pedro. El resultado de Ana, 135,75, es 120,50 más 15,25.
</details>

<details class="ej" markdown="1">
<summary>2. Un informe muestra los clientes con pedidos de más de 50 euros, y falta Luis aunque tiene un pedido de 40. ¿Qué está pasando si la consulta tiene el filtro en el <code>WHERE</code> de un <code>LEFT JOIN</code>? Escribe la versión correcta para que devuelva solo los clientes con algún pedido de más de 50.</summary>

Con `LEFT JOIN` y el filtro en `WHERE`, las filas sin pareja que cumplen se descartan, y las que tienen un pedido de 40 también. Pero en este caso, para pedir «clientes con algún pedido de más de 50» no quieres ni las filas sin pareja ni la fila de Luis con el pedido de 40: quieres un `INNER JOIN` con el filtro en `ON` o en `WHERE` (que es equivalente), o, si cada cliente tiene que aparecer una sola vez, un `EXISTS` (capítulo 5). Por ejemplo:

```sql
SELECT DISTINCT c.nombre
FROM clientes c
JOIN pedidos p ON p.cliente_id = c.id AND p.total > 50
ORDER BY c.nombre;
-- => Ana
-- => Marta
```

`DISTINCT` evita repetir un cliente que tenga varios pedidos caros. Sin él, el `JOIN` devuelve una fila por pedido, y esa multiplicación de filas es el origen de muchos resultados inflados. El capítulo 17 trata ese problema.
</details>

<details class="ej" markdown="1">
<summary>3. Con la tabla <code>empleados</code>, escribe una consulta que devuelva los empleados que tienen jefe y el nombre de su jefe, sin incluir a Elena. ¿Qué tipo de join usas y por qué?</summary>

```sql
SELECT e.nombre AS empleado, j.nombre AS jefe
FROM empleados e
JOIN empleados j ON j.id = e.jefe_id
ORDER BY e.id;
-- => Raúl | Elena
-- => Sofía | Elena
-- => Tomás | Raúl
```

Usas `INNER JOIN` porque quieres solo las filas que tienen jefe: el `JOIN` descarta a Elena, cuyo `jefe_id` es `NULL` y no encuentra pareja. Con `LEFT JOIN` habría aparecido con `NULL` en la columna del jefe. Es el mismo caso del capítulo, con la elección de tipo de join invertida según lo que pidas.
</details>
