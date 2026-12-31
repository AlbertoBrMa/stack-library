# PROYECTO: informe de pedidos

Los capítulos 4 a 6 te dieron las herramientas para cruzar tablas: joins, semijoins y subconsultas. Lo que casi nunca se enseña es combinarlas en una sola consulta de informe, la que un jefe de tienda pide el lunes: «¿cuántos pedidos pagados tuvimos cada mes y en cada país, cuánto ingresamos y cuál fue el ticket medio?». Parece una agregación sencilla, y con datos reales se rompe de tres maneras: el join multiplica pedidos, los pedidos sin líneas desaparecen en silencio y los cancelados se cuelan en los totales. Este proyecto consiste en escribir ese informe sin ayuda y comprobarlo contra un cálculo independiente.

Repasa los capítulos 4 (joins y `ON` frente a `WHERE`), 5 (semijoins y antijoins) y 6 (subconsultas escalares y `LATERAL`). Los capítulos 8 y 9 te darán `GROUP BY` con `FILTER` y funciones de ventana: aquí puedes usar solo `GROUP BY` y agregados normales.

!!! nota "Cómo hacer este proyecto"
    Hazlo **sin IA**. Cada etapa tiene pistas plegadas: ábrelas solo si llevas más de 15 minutos atascado. La solución completa está al final, también plegada. Puedes preguntar dudas de conceptos con el botón *Preguntar* de cada sección, pero escribe tú la consulta. Solo necesitas SQL estándar y lo de PostgreSQL que aparece en los capítulos 4 a 6.

## Qué vas a construir

Una vista llamada `informe`, que es una consulta guardada con nombre. Consultada sin filtros, devuelve una fila por mes y país con este aspecto:

```py
# SELECT * FROM informe ORDER BY mes, pais;
#
#  mes        | pais | pedidos | clientes | ingresos | ticket_medio
# ------------+------+---------+----------+----------+--------------
#  2026-01-01 | ES   |      11 |        8 |  1227.50 |        111.59
#  2026-01-01 | FR   |      15 |        8 |  1382.50 |         92.17
#  ...
```

Las columnas son `mes` (el primer día del mes del pedido), `pais` (el del cliente), `pedidos` (pedidos pagados distintos), `clientes` (clientes distintos), `ingresos` (suma de cantidad por precio de las líneas) y `ticket_medio` (ingresos entre pedidos, con dos decimales). Solo cuentan los pedidos con `estado = 'pagado'`.

## Los datos

Los datos son sintéticos y deterministas: cuarenta clientes en tres países, diez productos, 120 pedidos entre el 1 de enero y el 31 de marzo de 2026, de los que diez están cancelados, y 225 líneas. Siete pedidos no tienen ninguna línea (los que tienen `id` múltiplo de 17): son una trampa a propósito, porque un join simple los hace desaparecer.

Copia el bloque tal cual. Crea las tablas en el esquema de la consulta, así que no necesitas `CREATE SCHEMA`.

```sql
CREATE TABLE clientes (id integer PRIMARY KEY, pais text NOT NULL);
INSERT INTO clientes SELECT i, (ARRAY['ES', 'PT', 'FR'])[1 + i % 3] FROM generate_series(1, 40) AS i;

CREATE TABLE productos (id integer PRIMARY KEY, precio numeric(10, 2) NOT NULL);
INSERT INTO productos SELECT i, 5 + i * 2.5 FROM generate_series(1, 10) AS i;

CREATE TABLE pedidos (
    id         integer PRIMARY KEY,
    cliente_id integer NOT NULL REFERENCES clientes (id),
    fecha      date NOT NULL,
    estado     text NOT NULL CHECK (estado IN ('pagado', 'cancelado'))
);
INSERT INTO pedidos
SELECT i, 1 + (i * 13) % 40, date '2026-01-01' + (i * 7) % 90,
       CASE WHEN i % 11 = 0 THEN 'cancelado' ELSE 'pagado' END
FROM generate_series(1, 120) AS i;

CREATE TABLE lineas (
    pedido_id   integer NOT NULL REFERENCES pedidos (id),
    producto_id integer NOT NULL REFERENCES productos (id),
    cantidad    integer NOT NULL CHECK (cantidad > 0),
    PRIMARY KEY (pedido_id, producto_id)
);
INSERT INTO lineas
SELECT p.id, 1 + (p.id * 7 + k * 3) % 10, 1 + (p.id + k) % 4
FROM pedidos p
CROSS JOIN generate_series(0, p.id % 3) AS k
WHERE p.id % 17 <> 0;
```

## Las pruebas

Las pruebas son consultas con su resultado esperado. Antes de escribir el informe, comprueba que los datos son los que dice el libro: si estos números no salen, el problema está en la copia y no en tu consulta.

```sql
SELECT estado, count(*) FROM pedidos GROUP BY estado ORDER BY estado;
-- => cancelado | 10
-- => pagado | 110

SELECT count(*) FROM pedidos p WHERE NOT EXISTS (SELECT 1 FROM lineas l WHERE l.pedido_id = p.id)
ORDER BY 1;
-- => 7

SELECT count(*) FROM lineas ORDER BY 1;
-- => 225
```

Las pruebas del informe en sí (las filas de la vista) están al final, en la solución, porque dependen de la vista que vas a crear. Si quieres comprobarlas antes, escribe tu consulta, ejecútala y compara a mano con la tabla del principio: son nueve filas, con el ticket medio redondeado a dos decimales.

## Etapa 1: los pedidos pagados por mes y país

Empieza sin líneas: quieres contar pedidos. Une `pedidos` con `clientes` para tener el país, filtra los pagados y agrupa por mes y país. Usa `count(*)` por ahora. Comprueba que salen nueve grupos (tres meses por tres países) y que el total de pedidos suma 110.

<details class="ej" markdown="1">
<summary>Pista: el mes y el `GROUP BY`</summary>

`date_trunc('month', p.fecha)` devuelve el primer instante del mes. Para que la columna sea una fecha y no una marca de tiempo, pon `::date` después. Como tienes dos columnas en el `GROUP BY` (el mes y el país), puedes repetir las expresiones o usar sus números de posición (`GROUP BY 1, 2`); lo segundo es más corto, pero hace más difícil leer la consulta cuando cambia el `SELECT`.
</details>

<details class="ej" markdown="1">
<summary>Pista: por qué `count(*)` ya no te vale</summary>

Cuando añadas las líneas en la etapa 2, cada pedido aparecerá una vez por cada línea que tenga. Un pedido con tres líneas contará tres veces. Ahora mismo no hay líneas, así que el número es correcto, pero tu consulta tiene que estar preparada para el siguiente paso.
</details>

## Etapa 2: incluir las líneas sin perder pedidos

Ahora une `lineas` y `productos`. Hay dos decisiones que tomar. La primera: el `JOIN` con `lineas` tiene que ser un `LEFT JOIN`, porque los siete pedidos sin líneas tienen que seguir contando. La segunda: el número de pedidos ha de contar **pedidos distintos** (`count(DISTINCT p.id)`) y el de clientes, **clientes distintos**. Comprueba que la suma de pedidos sigue siendo 110.

<details class="ej" markdown="1">
<summary>Pista: el `WHERE` sobre una tabla unida con `LEFT JOIN`</summary>

Si añades un filtro sobre `lineas` o `productos` en el `WHERE` (por ejemplo, `WHERE pr.precio > 0`), las filas sin líneas tienen esas columnas a `NULL`, y el filtro las elimina. Es lo mismo que vimos en el capítulo 4 con `ON` y `WHERE`. Aquí no necesitas ningún filtro sobre las líneas.
</details>

<details class="ej" markdown="1">
<summary>Pista: `count(DISTINCT ...)` no es un `count` más caro de lo necesario</summary>

Un pedido con tres líneas aparece tres veces en el `FROM` unido. `count(DISTINCT p.id)` cuenta cada pedido una vez, independientemente de cuántas filas tenga. Eso es justo lo que quieres aquí. La alternativa es agregar primero los pedidos en una subconsulta, pero para un informe de este tamaño la versión con `DISTINCT` es más clara.
</details>

## Etapa 3: ingresos y ticket medio

Los ingresos son la suma de `cantidad * precio` sobre las líneas. El ticket medio es `ingresos / pedidos`. Dos detalles: el mes sin líneas tiene `sum` igual a `NULL` (y tiene que valer 0), y el ticket medio tiene que redondearse a dos decimales. La suma de los ingresos de todos los grupos debe ser el total de las líneas de pedidos pagados (lo comprobarás en la solución).

<details class="ej" markdown="1">
<summary>Pista: `NULL` que tiene que valer cero</summary>

`sum` sobre cero filas, o sobre filas que son todas `NULL`, devuelve `NULL`, no `0`. `coalesce(expresión, 0)` lo arregla. Ten cuidado: si repites la suma en dos columnas (`ingresos` y `ticket_medio`), escribe el `coalesce` las dos veces o calcula primero los ingresos en una subconsulta. Repetir una expresión compleja no hace daño, pero es fácil que se desincronice si la cambias en un sitio solo.
</details>

<details class="ej" markdown="1">
<summary>Pista: dividir entre pedidos</summary>

`ingresos / pedidos` divide un `numeric` entre un `bigint`, así que el resultado es `numeric` con muchos decimales. `round(..., 2)` lo deja en dos. No dividas entre cero: en este informe cada grupo tiene al menos un pedido pagado, así que `pedidos` nunca vale 0. En un informe con filtros más libres, ese supuesto no se cumpliría, y tendrías que tenerlo en cuenta.
</details>

## Etapa 4: guardarlo como vista

Envuelve la consulta en `CREATE VIEW informe AS ...`. Una vista no guarda datos, guarda la consulta: cada vez que la lees, PostgreSQL la vuelve a calcular. Comprueba que `SELECT * FROM informe ORDER BY mes, pais` devuelve nueve filas.

<details class="ej" markdown="1">
<summary>Pista: el nombre de las columnas y el `GROUP BY`</summary>

PostgreSQL permite usar en el `GROUP BY` el alias de una columna del `SELECT` (`GROUP BY mes, pais`), y es más legible que repetir la expresión. Si lo haces, el alias tiene que ser exactamente el que usas en el `SELECT`. Las columnas de la vista toman los nombres de sus alias: si quieres que se llamen `pedidos` y `clientes`, pon esos nombres.
</details>

<details class="ej" markdown="1">
<summary>Pista: qué ves al consultar la vista</summary>

La vista no tiene un orden propio. Cuando la consultes, pon `ORDER BY` para que el resultado sea siempre el mismo. Sin él, PostgreSQL puede devolver las filas en cualquier orden, y el comprobador del libro lo rechazaría.
</details>

## Para ir más allá

- Añade una columna `cancelados` con el número de pedidos cancelados de cada grupo. Un camino es otra consulta y un `JOIN`; el otro, usar `count(*) FILTER (WHERE ...)`, que verás en el capítulo 8. Piensa si necesitas `DISTINCT` aquí y por qué.
- Haz una versión que devuelva un único total por país (sin mes), con los mismos cálculos. ¿Qué cambia en el ticket medio si lo calculas como media de los tickets mensuales, y qué cambia si lo calculas como ingresos totales entre pedidos totales?
- Escribe la misma consulta sin `GROUP BY`, con subconsultas correlacionadas (capítulo 6), para cada uno de los nueve grupos. Comprueba que el resultado es el mismo y pregúntate cuál es más fácil de mantener cuando se añade un cuarto indicador.

## Solución

<details class="ej" markdown="1">
<summary>Solución completa</summary>

La vista hace los tres pasos a la vez: filtra los pagados, une con clientes, pedidos y líneas con `LEFT JOIN` para no perder pedidos, cuenta los distintos y suma los ingresos con `coalesce` para los grupos sin líneas.

```sql
CREATE VIEW informe AS
SELECT date_trunc('month', p.fecha)::date AS mes,
       cl.pais,
       count(DISTINCT p.id) AS pedidos,
       count(DISTINCT p.cliente_id) AS clientes,
       coalesce(sum(l.cantidad * pr.precio), 0) AS ingresos,
       round(coalesce(sum(l.cantidad * pr.precio), 0) / count(DISTINCT p.id), 2) AS ticket_medio
FROM pedidos p
JOIN clientes cl ON cl.id = p.cliente_id
LEFT JOIN lineas l ON l.pedido_id = p.id
LEFT JOIN productos pr ON pr.id = l.producto_id
WHERE p.estado = 'pagado'
GROUP BY mes, cl.pais;

SELECT * FROM informe ORDER BY mes, pais;
-- => 2026-01-01 | ES | 11 | 8 | 1227.50 | 111.59
-- => 2026-01-01 | FR | 15 | 8 | 1382.50 | 92.17
-- => 2026-01-01 | PT | 17 | 9 | 1087.50 | 63.97
-- => 2026-02-01 | ES | 11 | 8 | 947.50 | 86.14
-- => 2026-02-01 | FR | 11 | 5 | 1012.50 | 92.05
-- => 2026-02-01 | PT | 11 | 7 | 947.50 | 86.14
-- => 2026-03-01 | ES | 14 | 9 | 1347.50 | 96.25
-- => 2026-03-01 | FR | 11 | 6 | 910.00 | 82.73
-- => 2026-03-01 | PT | 9 | 5 | 720.00 | 80.00

SELECT count(*) FROM informe ORDER BY 1;
-- => 9

SELECT sum(pedidos) FROM informe ORDER BY 1;
-- => 110

SELECT (SELECT sum(ingresos) FROM informe) = (
           SELECT sum(l.cantidad * pr.precio)
           FROM lineas l
           JOIN productos pr ON pr.id = l.producto_id
           JOIN pedidos p ON p.id = l.pedido_id
           WHERE p.estado = 'pagado'
       ) ORDER BY 1;
-- => t
```

Las tres últimas comprobaciones son independientes de la vista: la suma de pedidos y la de ingresos se calculan de otra manera, y la igualdad confirma que la vista no pierde ni duplica dinero.

</details>

### Detalles que merece la pena mirar

- **El `count(*)` que estaba mal.** Si cuentas con `count(*)` en la versión de la etapa 2, los pedidos con varias líneas se cuentan varias veces, y el total de pedidos deja de ser 110. El síntoma es que la suma de `pedidos` supera el número real de pedidos pagados, y no hay ningún error que avise. Por eso las pruebas comparan el total de pedidos y no solo la forma de la tabla.
- **Dónde va el filtro de estado.** `WHERE p.estado = 'pagado'` filtra pedidos antes de agregar, y es correcto. Un filtro sobre `pr.precio` o `l.cantidad` en el mismo `WHERE` eliminaría los siete pedidos sin líneas, porque sus columnas son `NULL`. Este es el error más frecuente de los informes con `LEFT JOIN`.
- **El `NULL` de `sum`.** `sum` no devuelve cero cuando no hay filas: devuelve `NULL`. Sin `coalesce`, un mes sin líneas saldría con ingresos vacíos y el ticket medio con `NULL`, y en la aplicación podría parecer un error.
- **`date_trunc` sobre fechas.** `date_trunc('month', fecha)` devuelve una marca de tiempo; el `::date` la convierte en la fecha de inicio de mes. Sin él, la columna `mes` se vería como `2026-01-01 00:00:00`, y el `ORDER BY` seguiría funcionando, pero la comparación con otras fechas no.
- **Redondeo.** `round(numeric, 2)` redondea la mitad hacia arriba cuando el resultado es exacto en decimal. Si cambias el tipo a `float`, el resultado puede cambiar en la última cifra; por eso las columnas de dinero son `numeric`.

## Resumen

- Un informe cruza varias tablas: el `LEFT JOIN` conserva los pedidos sin líneas, y el filtro de estado va en el `WHERE` sobre la tabla principal, no sobre las que se unen con `LEFT`.
- `count(DISTINCT ...)` cuenta entidades y no filas de un join que las multiplica.
- `sum` devuelve `NULL` sobre un grupo vacío: `coalesce` lo convierte en cero.
- Una vista guarda la consulta, no los datos. Pon siempre `ORDER BY` en las consultas que quieras comprobar.
- Antes de dar un informe por bueno, compara sus totales con un cálculo independiente: si no cuadran, hay un join que multiplica o un filtro que elimina.

## Ejercicios

El proyecto ya es el ejercicio. Para comprobar que has entendido el porqué, responde a estas tres preguntas antes de ejecutar nada.

1. Si cambias el `LEFT JOIN` de `lineas` por un `JOIN` interno, ¿qué pedidos dejan de contar y por qué?
2. Si quitas `DISTINCT` de `count(p.id)` pero dejas el resto igual, ¿qué columna se desvía del total de pedidos?
3. Un compañero propone calcular `ticket_medio` como `avg(l.cantidad * pr.precio)` sobre las líneas. ¿Da lo mismo que `ingresos / pedidos`? Explica por qué.

<details class="ej" markdown="1">
<summary>Solución</summary>

1. Un `JOIN` interno elimina las filas de `pedidos` que no tienen ninguna línea, porque no hay pareja en `lineas`. Esos pedidos (los que tienen un `id` múltiplo de 17 en estos datos) dejan de contar en `pedidos` y en `clientes`, y sus ingresos eran cero de todas formas, así que el total de ingresos no cambia; cambian el número de pedidos y el de clientes. Por eso el informe tiene que usar `LEFT JOIN`: para contar pedidos, no solo dinero.
2. `count(p.id)` cuenta filas del join, no pedidos. Un pedido aparece una vez por cada línea que tenga, así que la columna `pedidos` sube por encima del número real de pedidos del grupo. Se nota en cuanto comparas la suma de la columna con los 110 pedidos pagados.
3. No. `avg` sobre las líneas da el precio medio por línea, no por pedido: un pedido con tres líneas pesa tres veces. El ticket medio es el total de ingresos dividido entre los pedidos distintos, como en la solución. Un caso sencillo lo muestra: dos pedidos, uno con una línea de 10 y otro con tres líneas de 10, dan un `avg` de 10 pero un ticket medio de 20.

</details>
