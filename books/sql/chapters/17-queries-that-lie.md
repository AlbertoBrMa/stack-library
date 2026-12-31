# Consultas que no hacen lo que parece

Una consulta puede ser sintácticamente correcta, devolver filas y aun así estar mal. Ningún error aparece, ningún log avisa, y el informe llega a dirección con una cifra que nadie puede comprobar a ojo. Es el tipo de fallo más caro de un sistema de datos, porque no se ve.

Este capítulo recoge las trampas que aparecen una y otra vez, con su causa y su arreglo. No son rarezas de PostgreSQL: casi todas vienen de tres cosas que ya viste en el libro. La primera, que un `JOIN` multiplica filas (capítulo 4). La segunda, que `NULL` no es un valor (capítulo 3). La tercera, que SQL trabaja con conjuntos y no garantiza ningún orden salvo el que pidas. Las trampas de zona horaria y de división por cero son propias de PostgreSQL, y las citaremos con su comportamiento real.

Todas las cifras de este capítulo salen de datos sintéticos fijos. Y una advertencia sobre las zonas horarias: el comprobador fija la sesión en UTC; en tu `psql` puede que no. Por eso los ejemplos que dependen de la zona lo dicen explícitamente.

## Los datos

Clientes, pedidos y pagos, con un cliente sin pedidos y un pedido sin pagos:

```sql
CREATE TABLE clientes (
    id int PRIMARY KEY,
    nombre text NOT NULL
);
CREATE TABLE pedidos (
    id int PRIMARY KEY,
    cliente_id int NOT NULL REFERENCES clientes (id),
    creado timestamptz NOT NULL,
    total numeric(10,2) NOT NULL
);
CREATE TABLE pagos (
    id int PRIMARY KEY,
    pedido_id int NOT NULL REFERENCES pedidos (id),
    importe numeric(10,2) NOT NULL
);

INSERT INTO clientes VALUES (1, 'Ana'), (2, 'Bea'), (3, 'Carlos');
INSERT INTO pedidos VALUES
    (1, 1, '2026-01-31 23:30:00+00', 40.00),
    (2, 1, '2026-01-31 10:00:00+00', 20.00),
    (3, 2, '2026-02-01 09:00:00+00', 15.00),
    (4, 2, '2026-01-15 12:00:00+00', 25.00);
INSERT INTO pagos VALUES
    (1, 1, 20.00),
    (2, 1, 20.00),
    (3, 2, 20.00),
    (4, 3, 15.00);
```

El pedido 1 tiene dos pagos (un pago parcial y el resto), el pedido 4 no tiene ninguno, y Carlos no tiene pedidos.

## Duplicados silenciosos por un join

El informe más pedido: cuánto ha comprado cada cliente. La consulta que escribe casi todo el mundo primero es esta:

```sql
SELECT c.nombre, sum(p.total) AS total
FROM clientes c
JOIN pedidos p ON p.cliente_id = c.id
JOIN pagos g ON g.pedido_id = p.id
GROUP BY c.nombre
ORDER BY c.nombre;
-- => Ana | 100.00
-- => Bea | 15.00
```

Ana ha comprado 60 € (40 y 20), pero la consulta dice 100. El pedido 1 aparece dos veces, una por cada pago, y su total se suma dos veces. El pedido 4 de Bea desaparece porque no tiene pagos, y el `JOIN` interno lo descarta sin avisar. Dos errores en la misma consulta, y ningún mensaje.

La regla que evita esto: **antes de unir una tabla de muchos, agrega esa tabla hasta una fila por clave**. Así el join no puede multiplicar:

```sql
SELECT p.id, p.total, coalesce(pg.pagado, 0.00) AS pagado
FROM pedidos p
LEFT JOIN (
    SELECT pedido_id, sum(importe) AS pagado
    FROM pagos
    GROUP BY pedido_id
) pg ON pg.pedido_id = p.id
ORDER BY p.id;
-- => 1 | 40.00 | 40.00
-- => 2 | 20.00 | 20.00
-- => 3 | 15.00 | 15.00
-- => 4 | 25.00 | 0.00
```

La subconsulta tiene una fila por pedido, así que el `LEFT JOIN` no puede duplicar nada, y el `LEFT` deja el pedido 4 aunque no tenga pagos (con `coalesce` su pagado es cero). Para el total por cliente, basta con agregar después:

```sql
SELECT c.nombre, coalesce(sum(p.total), 0.00) AS total
FROM clientes c
LEFT JOIN pedidos p ON p.cliente_id = c.id
GROUP BY c.nombre
ORDER BY c.nombre;
-- => Ana | 60.00
-- => Bea | 40.00
-- => Carlos | 0.00
```

Carlos aparece con cero, que es lo que dice la realidad. El `coalesce` es necesario porque la suma de un grupo sin filas es `NULL`, no cero.

Otra forma de multiplicar sin querer es olvidar la condición del `JOIN`. Con la sintaxis antigua de comas, el motor hace el producto cartesiano sin quejarse:

```sql
SELECT count(*) FROM pedidos p, clientes c
ORDER BY 1;
-- => 12
```

Doce, que son cuatro pedidos por tres clientes. Con `JOIN ... ON` la omisión del `ON` es un error de sintaxis; con comas, no. Por eso conviene escribir siempre `JOIN` explícito.

## NULL en los agregados

Los agregados ignoran los `NULL`, y eso cambia los números en silencio. `count(*)` cuenta filas; `count(columna)` cuenta valores no nulos:

```sql
CREATE TABLE valoraciones (
    id int PRIMARY KEY,
    nota int
);
INSERT INTO valoraciones VALUES (1, 5), (2, NULL), (3, 3);

SELECT count(*), count(nota), round(avg(nota), 2) FROM valoraciones
ORDER BY 1;
-- => 3 | 2 | 4.00
```

La media es 4, no 8/3: la valoración sin nota no entra en el denominador. Si quieres tratarla como un cero, tienes que decirlo con `coalesce(nota, 0)`; si quieres excluirla, no hace falta hacer nada. Lo que no debes hacer es decidirlo sin pensar. El capítulo 3 explica por qué `NULL` se comporta así.

## Zonas horarias: el día que cambia según dónde mires

Un `timestamptz` guarda un instante. Cuando lo conviertes a fecha, la fecha depende de la zona de la sesión. Con la sesión en UTC, este pedido es del 31 de enero:

```sql
CREATE TABLE ventas (
    id int PRIMARY KEY,
    ts timestamptz NOT NULL,
    importe numeric(10,2) NOT NULL
);
INSERT INTO ventas VALUES
    (1, '2026-01-31 23:30:00+00', 10.00),
    (2, '2026-01-31 10:00:00+00', 5.00),
    (3, '2026-02-01 08:00:00+00', 7.00);

SELECT ts::date AS dia_sesion, sum(importe) AS total
FROM ventas
GROUP BY 1
ORDER BY 1;
-- => 2026-01-31 | 15.00
-- => 2026-02-01 | 7.00
```

Pero para una tienda de Madrid, esa venta de las 23:30 UTC ocurrió a las 00:30 del 1 de febrero. Para decir a qué día pertenece, convierte explícitamente a la zona que te importa:

```sql
SELECT (ts AT TIME ZONE 'Europe/Madrid')::date AS dia_madrid, sum(importe) AS total
FROM ventas
GROUP BY 1
ORDER BY 1;
-- => 2026-01-31 | 5.00
-- => 2026-02-01 | 17.00
```

Esta consulta da el mismo resultado en cualquier sesión, porque la zona está escrita en la consulta. La anterior, no. Dos reglas sencillas: guarda siempre `timestamptz` (un `timestamp` sin zona guarda la hora de pared y no sabe a qué instante corresponde), y convierte a la zona de negocio dentro de la consulta, no en la conexión de cada cliente.

## Un rango de fechas que pierde el último día

`BETWEEN` es inclusivo por los dos extremos, y eso es correcto para números. Con marcas de tiempo, el extremo final es una hora exacta, y `'2026-01-31'` significa `2026-01-31 00:00:00`:

```sql
SELECT id FROM pedidos
WHERE creado BETWEEN '2026-01-01' AND '2026-01-31'
ORDER BY id;
-- => 4
```

Solo sale el pedido 4 (del 15 de enero). Los pedidos 1 y 2 son del 31 de enero, pero a las 23:30 y a las 10:00, y ambas horas son posteriores a las 00:00. El arreglo es un rango semiabierto, con el inicio incluido y el final excluido:

```sql
SELECT id FROM pedidos
WHERE creado >= '2026-01-01' AND creado < '2026-02-01'
ORDER BY id;
-- => 1
-- => 2
-- => 4
```

Esta forma es la que hay que usar siempre con fechas y horas. Se lee como «desde el primer instante del mes hasta el primero del siguiente, sin incluirlo».

## Aritmética: enteros, flotantes y redondeo

La división entre enteros trunca:

```sql
SELECT 7 / 2 AS entero, 7 / 2.0 AS decimal, round(2.5::float8) AS flotante, round(2.5::numeric) AS numerico
ORDER BY 1;
-- => 3 | 3.5000000000000000 | 2 | 3
```

Tres sorpresas en una fila. `7 / 2` da 3, porque los dos operandos son enteros. Basta con que uno sea decimal (`7 / 2.0`) para obtener 3,5; PostgreSQL muestra los decimales de `numeric` con su escala completa, por eso aparecen los ceros. Y `round` se comporta distinto según el tipo: sobre `double precision` redondea la mitad hacia el número par, y sobre `numeric` la aleja de cero. Por eso `round(2.5::float8)` da 2 y `round(2.5::numeric)` da 3. Para dinero, la respuesta es siempre `numeric`, y el redondeo que quieres (el bancario o el comercial) se elige a propósito.

El mismo motivo explica por qué no se debe guardar dinero en `float`:

```sql
SELECT 0.1::float8 + 0.2::float8 = 0.3::float8 AS igual
FROM generate_series(1, 1)
ORDER BY 1;
-- => f
```

Ninguno de los dos números tiene una representación exacta en binario, así que la suma no da exactamente 0,3. Con `numeric` la comparación da cierto.

## División por cero

Dividir entre cero es un error, y el error aborta toda la sentencia:

```sql
CREATE TABLE stock (
    producto text PRIMARY KEY,
    unidades int NOT NULL,
    pedidas int NOT NULL
);
INSERT INTO stock VALUES ('café', 10, 5), ('leche', 0, 0), ('pan', 4, 2);

-- error: SQLSTATE 22012
SELECT producto, unidades / pedidas AS ratio FROM stock ORDER BY producto;
```

Un producto sin pedidos rompe el informe completo. La salida habitual es convertir el divisor cero en `NULL`, porque dividir entre `NULL` da `NULL` y un `NULL` en un informe se lee como «no aplica»:

```sql
SELECT producto, unidades / NULLIF(pedidas, 0) AS ratio
FROM stock
ORDER BY producto;
-- => café | 2
-- => leche | NULL
-- => pan | 2
```

`NULLIF(pedidas, 0)` devuelve `NULL` cuando `pedidas` vale cero y el propio valor en otro caso. Un `CASE WHEN pedidas = 0 THEN NULL ELSE unidades / pedidas END` hace lo mismo y es más explícito, aunque más largo.

## Orden no determinista

SQL no garantiza ningún orden de filas que no pidas con `ORDER BY`. Lo que ves hoy con `LIMIT 1` puede cambiar mañana, tras un `VACUUM`, un cambio de plan o una actualización de la versión. Y con un `ORDER BY` incompleto (cuando hay empates), el orden entre las filas empatadas también es indefinido:

```sql
SELECT id, cliente_id FROM pedidos
ORDER BY cliente_id
LIMIT 1;
```

Los pedidos 1 y 2 son del mismo cliente, así que `ORDER BY cliente_id LIMIT 1` puede devolver cualquiera de los dos. La versión determinista añade un desempate único:

```sql
SELECT id, cliente_id FROM pedidos
ORDER BY cliente_id, id
LIMIT 1;
-- => 1 | 1
```

Con `DISTINCT ON` pasa lo mismo, y es una trampa frecuente: devuelve una fila por grupo, pero cuál depende del orden. Para tomar el último pedido de cada cliente, el `ORDER BY` debe empezar por las columnas del `DISTINCT ON` y seguir por el criterio de desempate:

```sql
SELECT DISTINCT ON (cliente_id) id, cliente_id, creado
FROM pedidos
ORDER BY cliente_id, creado DESC;
-- => 1 | 1 | 2026-01-31 23:30:00+00
-- => 3 | 2 | 2026-02-01 09:00:00+00
```

El comprobador de este libro no deja pasar una consulta con filas comprobadas sin `ORDER BY`, por esa misma razón. En tu código, la regla es la misma: si el orden importa, pídelo.

## Resumen

- Un `JOIN` contra una tabla de muchos filas multiplica las del otro lado. Agrega antes de unir, o usa `EXISTS`.
- Un `JOIN` interno descarta en silencio las filas sin pareja. Si necesitas todas, usa `LEFT JOIN` y trata el `NULL` con `coalesce`.
- Las comas en el `FROM` sin condición hacen un producto cartesiano sin error. Escribe `JOIN ... ON`.
- `count(columna)` y `avg` ignoran los `NULL`; decide tú qué significan.
- Un `timestamptz` se convierte a fecha según la zona de la sesión. Para el día de negocio, convierte a la zona explícitamente en la consulta.
- Para un rango de fechas, usa `>=` y `<` con el final excluido, no `BETWEEN`.
- `7 / 2` da 3; `round` cambia de comportamiento entre `float8` y `numeric`; el dinero va en `numeric`.
- Una división por cero aborta la sentencia. `NULLIF(divisor, 0)` lo convierte en `NULL`.
- Sin `ORDER BY` completo, ni el orden de las filas ni el de los empates está garantizado. `DISTINCT ON` necesita el mismo cuidado.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Calcula el pagado de cada cliente sin duplicar pedidos</summary>

Si unes `clientes`, `pedidos` y `pagos` y sumas `p.total`, cada pedido se cuenta una vez por cada pago que tenga: el mismo fallo del principio del capítulo. La salida correcta agrega los pagos por cliente en una subconsulta, que tiene una fila por cliente, y la une después. Así cada total se calcula sobre una tabla con una fila por la clave de unión:

```sql
SELECT c.nombre,
       coalesce(sum(p.total), 0.00) AS total_pedidos,
       coalesce(g.pagado, 0.00) AS pagado
FROM clientes c
LEFT JOIN pedidos p ON p.cliente_id = c.id
LEFT JOIN (
    SELECT p2.cliente_id, sum(g2.importe) AS pagado
    FROM pagos g2
    JOIN pedidos p2 ON p2.id = g2.pedido_id
    GROUP BY p2.cliente_id
) g ON g.cliente_id = c.id
GROUP BY c.nombre, g.pagado
ORDER BY c.nombre;
```

La subconsulta `g` tiene una fila por cliente, así que unirla no multiplica los pedidos. Pruébala con los datos del capítulo: Ana debería salir con 60,00 y 60,00 (si fueras a hacer lo mismo sin subconsulta, el pedido 1 contaría dos veces). Lo que importa de la solución no es la sintaxis, sino la regla: cada agregado debe calcularse sobre una tabla con una fila por la clave por la que agrupas.

</details>

<details class="ej" markdown="1">
<summary>2. ¿Qué devuelve el `BETWEEN` de un pedido a las 23:30 del último día del mes?</summary>

`BETWEEN '2026-01-01' AND '2026-01-31'` compara contra `2026-01-31 00:00:00`. Un pedido a las 23:30 de ese día es posterior, así que queda fuera. Es el fallo del apartado de rangos. Para incluir todo el mes de enero, usa `creado >= '2026-01-01' AND creado < '2026-02-01'`. La regla general: con marcas de tiempo, el extremo superior de un rango debe ser el inicio del periodo siguiente y no debe incluirse.

</details>

<details class="ej" markdown="1">
<summary>3. ¿Por qué `ORDER BY cliente_id LIMIT 1` no basta para «el primer pedido de cada cliente»?</summary>

Porque `LIMIT 1` corta la lista después de ordenarla, y si hay empates en `cliente_id`, el orden entre ellos no está definido. Aunque hoy salga siempre el mismo, nada lo garantiza. Además, `LIMIT 1` sin filtro devuelve un solo pedido de toda la tabla, no uno por cliente. Para uno por cliente se usa `DISTINCT ON (cliente_id)` o una ventana (capítulo 9), con un `ORDER BY` que empiece por `cliente_id` y siga por un criterio de desempate único, como `creado, id`.

</details>
