# Semijoins y antijoins: EXISTS, NOT EXISTS, IN

Muchas preguntas no piden datos de la otra tabla, sino una comprobación sobre ella: «¿qué clientes tienen algún pedido?», «¿cuáles no tienen ninguno?». Podrías responderlas con un `JOIN`, pero entonces el join multiplica filas (un cliente con dos pedidos sale dos veces) y tienes que deshacer la multiplicación con `DISTINCT`. Las respuestas idiomáticas son otras: `EXISTS` e `IN` para «sí», `NOT EXISTS` para «no», y el `LEFT JOIN ... IS NULL` como alternativa al «no». En la jerga de bases de datos se llaman *semijoin* (un join que solo conserva filas de un lado, sin repetirlas) y *antijoin* (el complementario: conserva las filas que no tienen pareja).

En este capítulo vas a escribir cada una de estas formas, a ver que `EXISTS` no duplica filas mientras un `JOIN` sí, y a enfrentarte a la trampa de `NOT IN` cuando la subconsulta contiene nulos, que es el error más caro de este capítulo y uno de los más comunes en producción. El plan que el planificador elige para cada forma (semi-join y anti-join en el sentido de ejecución) está en el capítulo 12 de *Bases de datos relacionales por dentro*; aquí importa qué devuelve cada una.

## Los datos

Los mismos clientes y pedidos del capítulo anterior, con el pedido 14 sin cliente identificado. Pedro no tiene pedidos.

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

## El join duplica; el semijoin no

Empecemos por la consulta que no quieres. «Clientes con algún pedido», escrita con `JOIN`:

```sql
SELECT c.nombre
FROM clientes c
JOIN pedidos p ON p.cliente_id = c.id
ORDER BY c.nombre, p.id;
-- => Ana
-- => Ana
-- => Luis
-- => Marta
```

Ana aparece dos veces, porque tiene dos pedidos. El `JOIN` te da una fila por pareja, y la pregunta era por clientes. Para recuperarlos tendrías que añadir `DISTINCT`, que funciona, pero obliga a la base de datos a construir y deduplicar un conjunto que no necesitabas.

La forma directa es `EXISTS`: para cada cliente, pregunta si existe **al menos una** fila de pedidos que cumpla la condición. Cada cliente aparece como mucho una vez, porque la subconsulta no devuelve nada al resultado; solo responde sí o no:

```sql
SELECT c.nombre
FROM clientes c
WHERE EXISTS (SELECT 1 FROM pedidos p WHERE p.cliente_id = c.id)
ORDER BY c.nombre;
-- => Ana
-- => Luis
-- => Marta
```

La subconsulta usa `c.id` de la consulta externa: es una subconsulta **correlacionada**, que se evalúa para cada cliente. El `SELECT 1` es una convención; lo que importa es que exista una fila. El capítulo 6 trata las subconsultas correlacionadas con detalle, y aquí basta con que veas que el `WHERE` de la subconsulta conecta las dos tablas.

`IN` expresa lo mismo de otra forma:

```sql
SELECT c.nombre
FROM clientes c
WHERE c.id IN (SELECT cliente_id FROM pedidos)
ORDER BY c.nombre;
-- => Ana
-- => Luis
-- => Marta
```

Las dos formas dan el mismo resultado aquí. En general `EXISTS` es más fácil de extender (le puedes añadir condiciones, como en el siguiente ejemplo) y no se ve afectado por los nulos de la subconsulta, como verás en la trampa de más abajo.

## Una condición en el semijoin

El `EXISTS` admite cualquier condición sobre la tabla de la subconsulta. Para los clientes con algún pedido de más de 50 euros, basta con añadirla dentro:

```sql
SELECT c.nombre
FROM clientes c
WHERE EXISTS (
    SELECT 1 FROM pedidos p
    WHERE p.cliente_id = c.id AND p.total > 50
)
ORDER BY c.nombre;
-- => Ana
-- => Marta
```

Compara con el capítulo anterior: la respuesta es la misma que habría dado un `JOIN` con `DISTINCT`, pero la consulta expresa la intención. Ana aparece una vez aunque tenga dos pedidos, y Luis no aparece porque su único pedido es de 40 euros.

## El antijoin: NOT EXISTS

«Clientes sin ningún pedido» es la negación del semijoin, y se escribe con `NOT EXISTS`:

```sql
SELECT c.nombre
FROM clientes c
WHERE NOT EXISTS (SELECT 1 FROM pedidos p WHERE p.cliente_id = c.id)
ORDER BY c.nombre;
-- => Pedro
```

Hay otra forma de expresar lo mismo, con el `LEFT JOIN` que viste en el capítulo 4. Un cliente sin pedidos aparece en el join externo con las columnas de `pedidos` a `NULL`, y el filtro `IS NULL` selecciona esas filas:

```sql
SELECT c.nombre
FROM clientes c
LEFT JOIN pedidos p ON p.cliente_id = c.id
WHERE p.id IS NULL
ORDER BY c.nombre;
-- => Pedro
```

Es importante que el filtro sea sobre una columna que **nunca** es nula cuando hay pareja, como la clave primaria `p.id`. Si filtraras por `p.total IS NULL`, un pedido con total nulo se confundiría con la ausencia de pedido. Las dos formas, `NOT EXISTS` y `LEFT JOIN ... IS NULL`, son equivalentes en este caso, y el planificador suele ejecutarlas como un antijoin (capítulo 12 de *Bases de datos relacionales por dentro*). Usa `NOT EXISTS` cuando la intención es «no hay ninguna», porque se lee así; usa el `LEFT JOIN` cuando ya necesitas las columnas de la derecha en otro sitio.

## La trampa de NOT IN

Ahora la forma que parece natural y que no lo es. «Clientes que no están en la lista de pedidos», escrito con `NOT IN`:

```sql
SELECT count(*) AS n
FROM clientes c
WHERE c.id NOT IN (SELECT cliente_id FROM pedidos)
ORDER BY n;
-- => 0
```

Cero. Pedro no tiene pedidos, y debería aparecer. La causa es el pedido 14, cuyo `cliente_id` es `NULL`. La subconsulta devuelve los valores `1, 1, 2, 3, NULL`, y `c.id NOT IN (...)` equivale a una cadena de `<>` unidos con `AND`: `c.id <> 1 AND c.id <> 1 AND c.id <> 2 AND c.id <> 3 AND c.id <> NULL`. Para Pedro (id 4), todas las comparaciones dan verdadero salvo la última, que es desconocida. Un `AND` con un desconocido y el resto verdadero da desconocido, y el `WHERE` no deja pasar la fila. Lo mismo ocurre con todos los clientes, porque la lista siempre contiene ese nulo.

Este comportamiento viene de la lógica de tres valores del capítulo 3, y su efecto es que `NOT IN` puede cambiar de respuesta en silencio cuando alguien inserta un nulo en la tabla de la subconsulta. Un informe que funciona hoy puede devolver cero filas mañana, sin ningún error.

Hay tres arreglos. El primero es excluir los nulos en la subconsulta:

```sql
SELECT c.nombre
FROM clientes c
WHERE c.id NOT IN (SELECT cliente_id FROM pedidos WHERE cliente_id IS NOT NULL)
ORDER BY c.nombre;
-- => Pedro
```

Funciona, pero depende de que te acuerdes de ese filtro en cada consulta que use `NOT IN`. El segundo es `NOT EXISTS`, que no se ve afectado por los nulos, porque su resultado es siempre verdadero o falso:

```sql
SELECT c.nombre
FROM clientes c
WHERE NOT EXISTS (SELECT 1 FROM pedidos p WHERE p.cliente_id = c.id)
ORDER BY c.nombre;
-- => Pedro
```

El tercero es el `LEFT JOIN ... IS NULL` de antes, que tampoco depende de los nulos de la subconsulta. Mi recomendación es `NOT EXISTS` como forma por defecto para «no hay ninguno», y reservar `NOT IN` para listas de valores escritos a mano (`WHERE estado NOT IN ('baja', 'impagado')`), donde no puede aparecer un nulo.

## Un antijoin con más de una condición

Una pregunta que se escribe mal muy a menudo es «clientes sin ningún pedido de más de 50 euros». La tentación es repetir el `NOT EXISTS` con la condición, que es correcto:

```sql
SELECT c.nombre
FROM clientes c
WHERE NOT EXISTS (
    SELECT 1 FROM pedidos p WHERE p.cliente_id = c.id AND p.total > 50
)
ORDER BY c.nombre;
-- => Luis
-- => Pedro
```

Luis tiene un pedido de 40 euros, que no cumple la condición, así que el `NOT EXISTS` lo deja pasar. Lo que no puedes hacer es poner el `p.total > 50` en un `WHERE` después de un `LEFT JOIN`, porque los clientes sin pedido tienen `p.total` nulo y el filtro los descartaría junto a los que tienen pedidos baratos: el antijoin se convierte en otra cosa. Con `NOT EXISTS` la condición vive dentro de la subconsulta y no toca a la consulta externa.

## Resumen

- `EXISTS` e `IN` son semijoins: un cliente aparece una vez aunque tenga muchos pedidos. Un `JOIN` multiplica filas; si luego necesitas deshacerlo con `DISTINCT`, probablemente quieras un `EXISTS`.
- `NOT EXISTS` es el antijoin para «no hay ninguno». La condición sobre la otra tabla va dentro de la subconsulta.
- `LEFT JOIN ... IS NULL` es otra forma de antijoin. Filtra por una columna que nunca es nula cuando hay pareja (la clave primaria).
- `NOT IN` con una subconsulta que puede devolver `NULL` no devuelve filas. Es el error más caro de este capítulo: un nulo nuevo lo rompe sin aviso.
- Para «no está en la lista», usa `NOT EXISTS`. Reserva `NOT IN` para listas escritas a mano sin nulos.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Explica con tus palabras por qué <code>WHERE c.id NOT IN (SELECT cliente_id FROM pedidos)</code> devuelve cero filas, aunque haya clientes sin pedidos, y qué cambiaría si el pedido 14 tuviera un cliente.</summary>

La subconsulta devuelve `1, 1, 2, 3` y además un `NULL`. `NOT IN` evalúa `id <> valor` para cada valor de la lista y los combina con `AND`. Para un cliente sin pedidos (Pedro, id 4), las comparaciones con 1, 2 y 3 son verdaderas, pero la comparación con `NULL` es desconocida. Verdadero y desconocido dan desconocido, y el `WHERE` descarta la fila.

Si el pedido 14 tuviera un cliente (por ejemplo, el 4), el `NULL` desaparecería y la subconsulta devolvería `1, 1, 2, 3, 4`. Pedro quedaría emparejado y no aparecería en la lista de «sin pedidos», que sería vacía, pero esto es correcto: ya no es un cliente sin pedidos. El error de fondo es que la respuesta dependía de un dato que no tenía que ver con la pregunta.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe la consulta «clientes que tienen pedidos, y cuántos» sin <code>JOIN</code> y sin <code>DISTINCT</code>. ¿Puedes obtener también el número de pedidos con un semijoin?</summary>

Con un semijoin no puedes obtener el número de pedidos, porque `EXISTS` no devuelve columnas de la otra tabla ni cuenta sus filas. Para el número necesitas un join o una subconsulta escalar que cuente. Esta es una subconsulta correlacionada que cuenta, sin join externo y sin `DISTINCT`:

```sql
SELECT c.nombre,
       (SELECT count(*) FROM pedidos p WHERE p.cliente_id = c.id) AS n
FROM clientes c
WHERE EXISTS (SELECT 1 FROM pedidos p WHERE p.cliente_id = c.id)
ORDER BY c.nombre;
-- => Ana | 2
-- => Luis | 1
-- => Marta | 1
```

El `EXISTS` filtra a los clientes con pedidos (el semijoin), y la subconsulta del `SELECT` cuenta. Son dos subconsultas correlacionadas sobre la misma tabla, y cada una cumple su papel: una decide qué filas entran y la otra calcula un valor para cada una.
</details>

<details class="ej" markdown="1">
<summary>3. En un sistema de facturación, quieres los clientes «sin pedidos en los últimos 90 días». Un colega propone <code>LEFT JOIN pedidos p ON p.cliente_id = c.id WHERE p.fecha &gt;= ... IS NULL</code>. ¿Qué error tiene y cómo se escribe bien?</summary>

El error es poner la condición de fecha en el `WHERE` después del `LEFT JOIN`. Un cliente que tiene un pedido antiguo y otro reciente produce dos filas en el join; el `WHERE` descarta las que no cumplen la fecha, y el cliente puede quedar con una fila que sí la cumple, o perderla por completo. Es decir, la consulta no responde «¿tiene algún pedido reciente?», sino «¿qué filas de pedidos son recientes?», y eso cambia el resultado. La forma correcta es un `NOT EXISTS` con la condición dentro de la subconsulta, que se pregunta por cada cliente si tiene algún pedido reciente:

```py
# Fragmento de diseño: fecha no existe en las tablas de este capítulo.
SELECT c.nombre
FROM clientes c
WHERE NOT EXISTS (
    SELECT 1 FROM pedidos p
    WHERE p.cliente_id = c.id AND p.fecha >= current_date - 90
)
ORDER BY c.nombre;
```

La condición de fecha va dentro de la subconsulta, y el antijoin se lee como la regla de negocio: el cliente entra si no existe un pedido reciente suyo.
</details>
