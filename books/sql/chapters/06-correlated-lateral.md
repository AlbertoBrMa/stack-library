# Subconsultas correlacionadas y LATERAL

«El último pedido de cada cliente» parece una consulta de dos líneas y casi siempre sale mal a la primera. Se devuelven clientes duplicados, o pedidos que no son los últimos, o se pierde a los clientes sin pedidos, y el resultado sigue pareciendo razonable. El fallo viene de no tener clara una idea: una subconsulta puede depender de la fila que la rodea, y entonces se evalúa **por cada fila**, o puede necesitar las tablas de su mismo `FROM`, que solo funciona si la marcas con `LATERAL`.

En este capítulo vas a escribir subconsultas que miran hacia fuera (correlacionadas), entender cuándo una subconsulta escalar puede fallar en tiempo de ejecución, y usar `LATERAL` para lo que una subconsulta normal no puede hacer: devolver varias columnas o varias filas por cada fila de fuera. Todo se prueba con datos pequeños y explícitos, para que puedas comprobar cada resultado a mano.

## Los datos del capítulo

Seis clientes (uno sin pedidos) y nueve pedidos. Dos pedidos del cliente 1 caen el mismo día, 1 de marzo: ese empate es a propósito, porque el «último» necesita un desempate.

```sql
CREATE TABLE clientes (
    id        integer PRIMARY KEY,
    nombre    text NOT NULL,
    pais      text NOT NULL,
    intereses text[] NOT NULL
);

CREATE TABLE pedidos (
    id         integer PRIMARY KEY,
    cliente_id integer NOT NULL REFERENCES clientes (id),
    fecha      date NOT NULL,
    total      numeric(10, 2) NOT NULL
);

INSERT INTO clientes VALUES
    (1, 'Ana',   'ES', '{libros,viajes}'),
    (2, 'Luis',  'PT', '{música}'),
    (3, 'Marta', 'ES', '{viajes}'),
    (4, 'Iván',  'FR', '{}'),
    (5, 'Sara',  'ES', '{música,libros}'),
    (6, 'Pablo', 'PT', '{viajes,música}');

INSERT INTO pedidos VALUES
    (1, 1, '2026-01-05', 120.00),
    (2, 1, '2026-02-10',  40.00),
    (3, 1, '2026-03-01',  75.50),
    (4, 2, '2026-01-20',  30.00),
    (5, 2, '2026-01-25',  30.00),
    (6, 3, '2026-02-14', 200.00),
    (7, 3, '2026-03-03',  10.00),
    (8, 4, '2026-03-05',  15.00),
    (9, 1, '2026-03-01',   9.99);
```

Sara y Pablo no tienen ningún pedido. Son el caso que cualquier consulta sobre «el último de cada cliente» tiene que resolver, y por eso están aquí.

## Subconsulta correlacionada: se mira hacia fuera

Una subconsulta es **correlacionada** cuando usa una columna de una tabla de la consulta exterior. Por cada fila exterior, la subconsulta se evalúa con los valores de esa fila. Piensa en la pregunta «pedidos que superan la media de **su** cliente»:

```sql
SELECT p.id, p.cliente_id, p.total
FROM pedidos p
WHERE p.total > (
    SELECT avg(x.total)
    FROM pedidos x
    WHERE x.cliente_id = p.cliente_id   -- p es de la consulta de fuera
)
ORDER BY p.id;
-- => 1 | 1 | 120.00
-- => 3 | 1 | 75.50
-- => 6 | 3 | 200.00
```

La media del cliente 1 es (120 + 40 + 75,50 + 9,99) / 4 = 61,37, así que entran el 120 y el 75,50. El cliente 3 tiene 200 y 10, media 105. Luis tiene dos pedidos de 30, que no superan su propia media, e Iván tiene uno solo, que siempre es igual a su media.

Conceptualmente, la subconsulta se ejecuta una vez por cada fila de `pedidos`. PostgreSQL no tiene por qué hacerlo así: el planificador puede convertirla en un join con un agregado, y el resultado es el mismo. Tú escribes **qué** significa la pregunta, no **cómo** se recorre. Cómo elige el planificador entre esas formas está en el capítulo 12 de *Bases de datos relacionales por dentro*.

La subconsulta correlacionada es la forma más directa de hacer preguntas por grupos sin reagrupar la consulta entera. Úsala cuando la pregunta es «para esta fila, cuánto vale X», no cuando necesitas una tabla nueva con resúmenes.

## Subconsulta escalar: una fila y una columna

Una subconsulta en la lista de `SELECT` (o en un `WHERE` con `=`) es **escalar**: tiene que devolver como mucho una fila y exactamente una columna. Si devuelve cero filas, el valor es `NULL`. Si devuelve dos, falla en tiempo de ejecución:

```sql
SELECT c.nombre,
       (SELECT max(p.fecha) FROM pedidos p WHERE p.cliente_id = c.id) AS ultima_compra
FROM clientes c
ORDER BY c.id;
-- => Ana | 2026-03-01
-- => Luis | 2026-01-25
-- => Marta | 2026-03-03
-- => Iván | 2026-03-05
-- => Sara | NULL
-- => Pablo | NULL
```

Aquí `max` es un agregado sin `GROUP BY`, así que siempre devuelve exactamente una fila, aunque el cliente no tenga pedidos: en ese caso devuelve `NULL`. Por eso esta forma es segura. La trampa aparece cuando quitas el agregado:

```sql
-- error: SQLSTATE 21000
SELECT c.nombre,
       (SELECT p.id FROM pedidos p WHERE p.cliente_id = c.id) AS algun_pedido
FROM clientes c;
```

El cliente 1 tiene tres pedidos, así que la subconsulta devuelve tres filas y PostgreSQL aborta con `21000` (*cardinality violation*). Lo importante es que el error aparece con los datos, no con la consulta: si mañana el cliente 4 tiene un segundo pedido, la consulta que hoy funciona empieza a fallar. Si quieres «un pedido cualquiera», tienes que decirlo: `LIMIT 1` con un orden, y eso es justo lo que hace `LATERAL` más abajo.

## El problema de «el último»

Volvamos a la pregunta del principio: el último pedido de cada cliente. Una respuesta habitual con subconsulta escalar es esta:

```sql
SELECT p.*
FROM pedidos p
WHERE p.fecha = (
    SELECT max(x.fecha) FROM pedidos x WHERE x.cliente_id = p.cliente_id
)
ORDER BY p.id;
-- => 3 | 1 | 2026-03-01 | 75.50
-- => 5 | 2 | 2026-01-25 | 30.00
-- => 7 | 3 | 2026-03-03 | 10.00
-- => 8 | 4 | 2026-03-05 | 15.00
-- => 9 | 1 | 2026-03-01 | 9.99
```

Devuelve dos pedidos del cliente 1, porque el máximo de la fecha es el mismo para los dos. Es la respuesta correcta a la pregunta «los pedidos de la fecha más reciente», y es la incorrecta a «el último pedido». Hace falta un **desempate**: la hora, o el número de pedido, o lo que signifique «último» en tu dominio. Con `ORDER BY ... LIMIT 1` el desempate es explícito, y para eso sirve `LATERAL`.

## LATERAL: una subconsulta que puede mirar a su izquierda

Una subconsulta en `FROM` no puede referirse a otras tablas del mismo `FROM` salvo que la marques con `LATERAL`. Sin esa palabra, cada subconsulta se evalúa de forma independiente. Esto falla:

```sql
-- error: SQLSTATE 42P01
SELECT c.nombre, u.id
FROM clientes c,
     (SELECT p.id FROM pedidos p WHERE p.cliente_id = c.id LIMIT 1) u;
```

El mensaje dice `invalid reference to FROM-clause entry for table "c"`: la tabla `c` existe, pero no se puede referenciar desde esa posición. Con `LATERAL` la misma subconsulta puede usar `c`, y se evalúa **una vez por cada fila de `clientes`**, como un bucle:

```sql
SELECT c.nombre, u.id AS pedido, u.fecha, u.total
FROM clientes c
LEFT JOIN LATERAL (
    SELECT p.id, p.fecha, p.total
    FROM pedidos p
    WHERE p.cliente_id = c.id
    ORDER BY p.fecha DESC, p.id DESC   -- el desempate: a igual fecha, gana el id mayor
    LIMIT 1
) u ON true
ORDER BY c.id;
-- => Ana | 9 | 2026-03-01 | 9.99
-- => Luis | 5 | 2026-01-25 | 30.00
-- => Marta | 7 | 2026-03-03 | 10.00
-- => Iván | 8 | 2026-03-05 | 15.00
-- => Sara | NULL | NULL | NULL
-- => Pablo | NULL | NULL | NULL
```

Hay tres detalles que merece la pena leer despacio:

- **`LEFT JOIN ... ON true`**: sin `LEFT`, Sara y Pablo desaparecerían, porque la subconsulta no devuelve filas para ellos. Es la misma idea que en el capítulo 4: el `LEFT` conserva la fila de fuera aunque el lado derecho esté vacío.
- **El desempate** `p.id DESC` decide el resultado del cliente 1. Sin él, dos pedidos empatados pueden salir en cualquier orden, y la consulta devuelve a veces uno y a veces otro.
- **`LIMIT 1` dentro de la subconsulta**: es lo que convierte «el primero según un orden» en una fila por cliente. Sin `LATERAL`, ese `LIMIT` no podría depender de `c.id`.

Si lo que buscas es solo un pedido por cliente, PostgreSQL tiene también `DISTINCT ON (cliente_id)` con `ORDER BY cliente_id, fecha DESC, id DESC`. Es más corto, pero solo sirve para «una fila por grupo» y no te deja traer más columnas de la tabla de fuera ni controlar el `LEFT` tan fácilmente. `LATERAL` es la forma general.

## LATERAL con funciones que devuelven filas

`LATERAL` también sirve para llamar a una función que devuelve varias filas usando valores de la fila de fuera. Como en el ejemplo anterior, la función puede usar columnas de `clientes`. `unnest` convierte el array de intereses en filas:

```sql
SELECT c.nombre, i.interes
FROM clientes c
CROSS JOIN LATERAL unnest(c.intereses) AS i(interes)
ORDER BY c.id, i.interes;
-- => Ana | libros
-- => Ana | viajes
-- => Luis | música
-- => Marta | viajes
-- => Sara | libros
-- => Sara | música
-- => Pablo | música
-- => Pablo | viajes
```

Iván tiene un array vacío, así que `unnest` no devuelve filas y el `CROSS JOIN` lo elimina. Si quisieras conservarlo, usarías `LEFT JOIN LATERAL ... ON true`, exactamente como antes. Las funciones de tabla no necesitan la palabra `LATERAL` (PostgreSQL la acepta, pero es opcional para ellas): sus argumentos pueden mencionar columnas de los `FROM` anteriores de todas formas. Para subconsultas sí es obligatoria.

## Cuándo usar cada cosa

- Un **valor** por fila, que siempre existe (un agregado): subconsulta escalar en el `SELECT`.
- Un **valor** por fila, que puede no existir o que hay que elegir con un orden: `LATERAL` con `LIMIT`, para no depender de un agregado.
- Una **condición** («que exista un pedido así»): no hace falta correlacionar nada más, y eso es `EXISTS`, que verás en el capítulo 5.
- Varias columnas o varias filas por fila de fuera: `LATERAL`.

Hay una advertencia que sirve para todo el libro: una subconsulta correlacionada puede parecer correcta con los datos de prueba y romperse con los datos de producción. Un agregado no falla con dos filas; una escalar sin agregado, sí. Un `LIMIT` sin desempate no falla, pero elige al azar. Comprueba la consulta con un caso en el que haya empates, un cliente sin filas y un cliente con muchas.

## Resumen

- Una subconsulta **correlacionada** usa columnas de la consulta de fuera y se evalúa por cada fila; el planificador puede reescribirla, pero el significado es ese.
- Una subconsulta **escalar** devuelve como mucho una fila y una columna. Con un agregado siempre devuelve una fila (`NULL` si no hay datos); sin él, puede fallar con `21000` cuando los datos cambian.
- «El último» necesita un **desempate** explícito. Sin él, un empate devuelve varias filas o una elegida al azar.
- Una subconsulta en `FROM` solo puede referirse a los `FROM` anteriores si está precedida de `LATERAL`; sin ella, el error es `42P01`.
- Con `LATERAL ... LIMIT 1` y `LEFT JOIN ... ON true` obtienes la fila más reciente de cada cliente, también para los clientes sin filas.
- Para funciones que devuelven filas, como `unnest`, `LATERAL` es opcional, pero sus argumentos pueden usar columnas de la izquierda.

## Ejercicios

1. **Comprensión.** Sin ejecutar la consulta, di cuántas filas devuelve y cuáles:

   ```sql
   SELECT c.nombre, count(p.id) AS pedidos
   FROM clientes c
   LEFT JOIN LATERAL (
       SELECT p.id FROM pedidos p WHERE p.cliente_id = c.id AND p.total > 50
   ) p ON true
   ORDER BY c.id;
   ```

   <details class="ej" markdown="1">
   <summary>Solución</summary>

   Devuelve seis filas, una por cliente, porque el `LEFT JOIN` conserva a todos. Ana tiene dos pedidos de más de 50 (los de 120 y 75,50), Luis ninguno, Marta uno (el de 200), Iván ninguno, Sara ninguno y Pablo ninguno. El `count` cuenta solo los `id` que no son `NULL`, así que los clientes sin pedidos salen con `0`, no con `NULL`. Si hubieras puesto `count(*)`, Luis aparecería con `1`, porque la fila `NULL` de la izquierda también se cuenta. Esta diferencia reaparece en el capítulo 8.

   ```sql
   SELECT c.nombre, count(p.id) AS pedidos
   FROM clientes c
   LEFT JOIN LATERAL (
       SELECT p.id FROM pedidos p WHERE p.cliente_id = c.id AND p.total > 50
   ) p ON true
   ORDER BY c.id;
   -- => Ana | 2
   -- => Luis | 0
   -- => Marta | 1
   -- => Iván | 0
   -- => Sara | 0
   -- => Pablo | 0
   ```

   </details>

2. **Práctico.** Escribe una consulta que devuelva, para cada cliente, sus dos pedidos más recientes (fecha descendente y, en empate, id descendente). Los clientes con menos de dos pedidos deben aparecer con los que tengan.

   <details class="ej" markdown="1">
   <summary>Solución</summary>

   Basta cambiar `LIMIT 1` por `LIMIT 2` y dejar el orden con su desempate. Como hay un `LEFT JOIN`, el cliente sin pedidos aparece con `NULL`. Para que el resultado sea fácil de leer, lo ordenamos por cliente y, dentro del cliente, por el orden de la subconsulta.

   ```sql
   SELECT c.nombre, u.id AS pedido, u.fecha
   FROM clientes c
   LEFT JOIN LATERAL (
       SELECT p.id, p.fecha
       FROM pedidos p
       WHERE p.cliente_id = c.id
       ORDER BY p.fecha DESC, p.id DESC
       LIMIT 2
   ) u ON true
   ORDER BY c.id, u.fecha DESC, u.id DESC;
   -- => Ana | 9 | 2026-03-01
   -- => Ana | 3 | 2026-03-01
   -- => Luis | 5 | 2026-01-25
   -- => Luis | 4 | 2026-01-20
   -- => Marta | 7 | 2026-03-03
   -- => Marta | 6 | 2026-02-14
   -- => Iván | 8 | 2026-03-05
   -- => Sara | NULL | NULL
   -- => Pablo | NULL | NULL
   ```

   Ana tiene tres pedidos, así que sale con los dos más recientes: el 9 y el 3, que empatan en fecha y se ordenan por id. El pedido 1 de enero no aparece. Iván tiene solo uno.

   </details>

3. **Caso real.** Una tienda quiere la lista de clientes «en riesgo»: los que tienen pedidos, pero cuyo último pedido es anterior al 1 de febrero de 2026. Escribe la consulta y explica por qué no puedes usar `WHERE p.fecha < ...` directamente sobre el join.

   <details class="ej" markdown="1">
   <summary>Solución</summary>

   Con un join normal, `WHERE p.fecha < '2026-02-01'` filtraría **pedidos** antes de agrupar, y un cliente cuyo último pedido es de marzo seguiría apareciendo si tuviera otro antiguo. Lo que se quiere es filtrar por el **último** pedido de cada cliente, así que primero calculamos ese último con `LATERAL` y luego comparamos.

   ```sql
   SELECT c.nombre, u.fecha AS ultimo_pedido
   FROM clientes c
   JOIN LATERAL (
       SELECT p.fecha
       FROM pedidos p
       WHERE p.cliente_id = c.id
       ORDER BY p.fecha DESC, p.id DESC
       LIMIT 1
   ) u ON true
   WHERE u.fecha < '2026-02-01'
   ORDER BY c.id;
   -- => Luis | 2026-01-25
   ```

   Luis tiene dos pedidos, ambos en enero, así que su último es el 25 de enero. Ana, con pedidos en febrero y marzo, no sale. Pablo y Sara no aparecen porque no tienen pedidos: el `JOIN` (sin `LEFT`) los elimina, lo que es lo correcto para «clientes con pedidos en riesgo». Si quisieras contar también a los que no han comprado nunca, cambiarías el `JOIN` por `LEFT JOIN` y el `WHERE` por `WHERE u.fecha IS NULL OR u.fecha < '2026-02-01'`.

   </details>
