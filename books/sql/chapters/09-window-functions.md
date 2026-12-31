# Funciones de ventana

Con `GROUP BY` cada grupo se convierte en una sola fila, y a veces eso es justo lo que no quieres. Si necesitas, junto a cada venta, el total de su vendedor, o su posición en el ranking, o el acumulado hasta esa fecha, el agregado clásico te obliga a volver a unir el resultado con la tabla original. Las **funciones de ventana** resuelven eso: calculan un valor para cada fila mirando un conjunto de filas relacionadas, la *ventana*, sin colapsar nada.

La parte difícil no es la sintaxis, que es `función(...) OVER (...)`. Es entender qué filas entran en la ventana, y en particular el **marco** (`ROWS` frente a `RANGE`): la pregunta «suma hasta hoy» tiene dos respuestas distintas cuando hay dos ventas el mismo día, y casi nadie lo nota hasta que un informe no cuadra. Este capítulo se centra en eso; los patrones habituales (rankings, top-N por grupo, `LAG` y `LEAD`) van en el capítulo 10.

## Los datos del capítulo

Nueve ventas de cuatro vendedores. Dos de ellas caen el mismo día, el 3 de febrero, a propósito: esa coincidencia es lo que hace visible la diferencia entre `ROWS` y `RANGE`.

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
```

## Una ventana no colapsa filas

`OVER` convierte un agregado en una función de ventana: la consulta devuelve las nueve filas, cada una con el valor del agregado calculado sobre su ventana. Para ver la diferencia con `GROUP BY`, pide el total de cada vendedor y el porcentaje que representa cada venta suya:

```sql
SELECT id, vendedor, importe,
       sum(importe) OVER (PARTITION BY vendedor) AS total_vendedor,
       round(100 * importe / sum(importe) OVER (PARTITION BY vendedor), 1) AS pct
FROM ventas
WHERE vendedor = 'Ana'
ORDER BY id;
-- => 1 | Ana | 100.00 | 220.00 | 45.5
-- => 2 | Ana | 50.00 | 220.00 | 22.7
-- => 9 | Ana | 70.00 | 220.00 | 31.8
```

`PARTITION BY vendedor` divide las filas en grupos, como `GROUP BY`, pero **sin reducirlas**: cada fila conserva su identidad y recibe el total de su grupo. El `WHERE` se evalúa antes que las ventanas, así que solo ves las ventas de Ana; si quisieras el porcentaje sobre todas las ventas, el filtro iría fuera. Esto es importante: una ventana se calcula **después** de `WHERE`, `GROUP BY` y `HAVING`, pero antes de `ORDER BY` y `LIMIT`. Por eso no puedes usar una función de ventana en el `WHERE`:

```sql
-- error: SQLSTATE 42P20
SELECT id FROM ventas WHERE row_number() OVER (ORDER BY fecha) = 1;
```

Si quieres filtrar por el resultado de una ventana, la solución es meterla en una subconsulta o en una CTE (capítulo 11) y filtrar fuera. Lo verás en el capítulo 10.

## El marco por defecto: `ROWS` frente a `RANGE`

`ORDER BY` dentro de `OVER` hace algo más que ordenar: define la ventana como **las filas hasta la actual**. Qué filas exactamente depende del marco. Si no escribes ninguno, PostgreSQL usa `RANGE UNBOUNDED PRECEDING`, que equivale a `RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW`: desde el principio de la partición hasta la fila actual, **y todas sus pares** (las filas con el mismo valor de `ORDER BY`).

Compara dos acumulados sobre las mismas ventas, uno con el marco por defecto y otro con `ROWS`:

```sql
SELECT id, fecha, importe,
       sum(importe) OVER (ORDER BY fecha) AS acumulado_range,
       sum(importe) OVER (ORDER BY fecha, id
                          ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS acumulado_rows
FROM ventas
ORDER BY fecha, id;
-- => 1 | 2026-01-10 | 100.00 | 100.00 | 100.00
-- => 2 | 2026-01-12 | 50.00 | 150.00 | 150.00
-- => 3 | 2026-01-15 | 200.00 | 350.00 | 350.00
-- => 4 | 2026-02-01 | 80.00 | 430.00 | 430.00
-- => 5 | 2026-02-03 | 120.00 | 580.00 | 550.00
-- => 6 | 2026-02-03 | 30.00 | 580.00 | 580.00
-- => 7 | 2026-02-20 | 60.00 | 640.00 | 640.00
-- => 8 | 2026-03-01 | 95.00 | 735.00 | 735.00
-- => 9 | 2026-03-02 | 70.00 | 805.00 | 805.00
```

Las filas 5 y 6 tienen la misma fecha, así que para `RANGE` son pares: las dos ven 580 (la suma de todo lo que va hasta el 3 de febrero, incluidas ambas). Con `ROWS`, la fila 5 solo suma hasta ella misma (550), y la 6 suma las dos (580). Ninguno de los dos está mal: responden a preguntas distintas. «¿Cuánto llevamos vendido a fecha de hoy?» es `RANGE`, porque todas las ventas del día cuentan para ese día. «¿Cuánto llevaba acumulado al cerrar esta venta, en el orden en que se registraron?» es `ROWS`, y necesitas un desempate único (`id`) para que el orden sea estable.

Hay un detalle más que sorprende: con `ORDER BY` y el marco por defecto, `last_value` no devuelve el último de la partición. Devuelve el último **del marco**, que acaba en la fila actual:

```sql
SELECT id, importe,
       last_value(importe) OVER (ORDER BY fecha, id) AS ultimo_hasta_aqui,
       last_value(importe) OVER (ORDER BY fecha, id
                                 ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING) AS ultimo_total
FROM ventas
WHERE vendedor = 'Luis'
ORDER BY id;
-- => 3 | 200.00 | 200.00 | 80.00
-- => 4 | 80.00 | 80.00 | 80.00
```

Para Luis, `ultimo_hasta_aqui` es el importe de la propia fila, y `ultimo_total` es el de la última venta de Luis. El marco explícito `UNBOUNDED FOLLOWING` es la forma de decir «todas las filas de la partición».

## Marcos con desplazamiento

`ROWS` cuenta filas: `ROWS BETWEEN 1 PRECEDING AND 1 FOLLOWING` es una ventana de tres filas, la anterior, la actual y la siguiente, sea cual sea su fecha. Es la media móvil clásica:

```sql
SELECT id, importe,
       round(avg(importe) OVER (ORDER BY id
                                ROWS BETWEEN 1 PRECEDING AND 1 FOLLOWING), 2) AS media_movil
FROM ventas
ORDER BY id
LIMIT 4;
-- => 1 | 100.00 | 75.00
-- => 2 | 50.00 | 116.67
-- => 3 | 200.00 | 110.00
-- => 4 | 80.00 | 133.33
```

Para la primera fila no hay anterior, así que la ventana tiene dos filas, y `avg` promedia dos. Los bordes siempre se comportan así: la ventana se recorta a lo que existe.

Con `RANGE` y un desplazamiento, la ventana se define por el **valor** de la columna de orden, no por el número de filas. Con fechas, el desplazamiento es un `interval`:

```sql
SELECT id, fecha, importe,
       sum(importe) OVER (ORDER BY fecha
                          RANGE BETWEEN INTERVAL '30 days' PRECEDING AND CURRENT ROW) AS ultimos_30_dias
FROM ventas
ORDER BY fecha, id;
-- => 1 | 2026-01-10 | 100.00 | 100.00
-- => 2 | 2026-01-12 | 50.00 | 150.00
-- => 3 | 2026-01-15 | 200.00 | 350.00
-- => 4 | 2026-02-01 | 80.00 | 430.00
-- => 5 | 2026-02-03 | 120.00 | 580.00
-- => 6 | 2026-02-03 | 30.00 | 580.00
-- => 7 | 2026-02-20 | 60.00 | 290.00
-- => 8 | 2026-03-01 | 95.00 | 385.00
-- => 9 | 2026-03-02 | 70.00 | 455.00
```

La venta 7 (20 de febrero) suma las ventas del 21 de enero al 20 de febrero: son el 1 de febrero (80), el 3 (120 y 30) y el 20 (60), 290 en total. La del 1 de enero y la del 12 de enero no entran. Con `ROWS BETWEEN 3 PRECEDING AND CURRENT ROW` obtendrías otra cosa: las tres filas anteriores, cualquiera que sea su fecha. Eso es lo que quieres cuando las filas son muestras equiespaciadas, y lo que no quieres cuando son eventos con fechas irregulares.

Hay un tercer modo, `GROUPS`, que cuenta grupos de pares en lugar de filas o valores. Es útil con ventas de la misma fecha; PostgreSQL lo admite (la documentación lo describe en la sección de expresiones de ventana), pero es poco frecuente y no lo usaremos más aquí.

## Rankings: `row_number`, `rank` y `dense_rank`

Las tres funciones numeran las filas de la partición según su `ORDER BY`, pero tratan los empates de forma distinta:

```sql
SELECT id, fecha,
       row_number() OVER (ORDER BY fecha, id) AS fila,
       rank()       OVER (ORDER BY fecha)     AS puesto,
       dense_rank() OVER (ORDER BY fecha)     AS puesto_denso
FROM ventas
ORDER BY fecha, id;
-- => 1 | 2026-01-10 | 1 | 1 | 1
-- => 2 | 2026-01-12 | 2 | 2 | 2
-- => 3 | 2026-01-15 | 3 | 3 | 3
-- => 4 | 2026-02-01 | 4 | 4 | 4
-- => 5 | 2026-02-03 | 5 | 5 | 5
-- => 6 | 2026-02-03 | 6 | 5 | 5
-- => 7 | 2026-02-20 | 7 | 7 | 6
-- => 8 | 2026-03-01 | 8 | 8 | 7
-- => 9 | 2026-03-02 | 9 | 9 | 8
```

`row_number` da un número distinto a cada fila; con empates, el número depende del desempate, así que hace falta `id` en el `ORDER BY`. `rank` da a los empates el mismo puesto y **salta** los siguientes (tras el 5 empatado, va el 7). `dense_rank` no salta: tras el 5 va el 6. Elige según lo que signifique tu ranking: una paginación necesita `row_number`; una clasificación deportiva, `rank`; un «tercer importe más alto distinto», `dense_rank`.

Los rankings son también la base del patrón top-N por grupo del capítulo 10. Y el error más común con ellos es el mismo que vimos antes: ordenar solo por la fecha y olvidar el desempate.

## Resumen

- Una función de ventana calcula un valor por fila sobre una ventana de filas relacionadas, sin reducir el número de filas, a diferencia de `GROUP BY`.
- `PARTITION BY` divide en grupos; `ORDER BY` dentro de `OVER` define el orden y, con él, el marco.
- Sin marco explícito, el marco es `RANGE UNBOUNDED PRECEDING`: incluye los pares de la fila actual. Con `ROWS` la ventana cuenta filas exactas, y para que sea estable necesita un desempate.
- `RANGE` con un desplazamiento (`INTERVAL '30 days' PRECEDING`) define la ventana por el valor de la columna de orden; `ROWS` la define por el número de filas.
- Una función de ventana no puede ir en `WHERE` (error `42P20`), y se evalúa antes de `ORDER BY` y `LIMIT`.
- `row_number`, `rank` y `dense_rank` difieren solo en los empates.

## Ejercicios

1. **Comprensión.** Sin ejecutar nada, di cuál es el valor de `acumulado` para la fila 6 en esta consulta, y por qué no coincide con la suma de las filas 1 a 6 en orden de `id`:

   ```sql
   SELECT id, sum(importe) OVER (ORDER BY fecha) AS acumulado
   FROM ventas
   ORDER BY id;
   ```

   <details class="ej" markdown="1">
   <summary>Solución</summary>

   Es 580. Con el marco por defecto, `RANGE UNBOUNDED PRECEDING`, la ventana de la fila 6 incluye todas las filas hasta su fecha y **todos sus pares**: las filas con fecha 3 de febrero son la 5 y la 6, así que la ventana es 100 + 50 + 200 + 80 + 120 + 30 = 580. Que coincida con la suma de las filas 1 a 6 por `id` es casualidad de estos datos. Lo que decide el resultado es `ORDER BY fecha` junto con el marco por defecto: el `id` no entra en el cálculo, solo en el orden de las filas que se muestran.

   ```sql
   SELECT id, sum(importe) OVER (ORDER BY fecha) AS acumulado
   FROM ventas
   ORDER BY id;
   -- => 1 | 100.00
   -- => 2 | 150.00
   -- => 3 | 350.00
   -- => 4 | 430.00
   -- => 5 | 580.00
   -- => 6 | 580.00
   -- => 7 | 640.00
   -- => 8 | 735.00
   -- => 9 | 805.00
   ```

   </details>

2. **Práctico.** Escribe una consulta que devuelva, para cada venta, el acumulado por vendedor ordenado por fecha y, en empate, por `id`. Usa `ROWS` para que cada venta sume solo hasta ella misma.

   <details class="ej" markdown="1">
   <summary>Solución</summary>

   Particionas por vendedor, ordenas por fecha y `id`, y limitas el marco a las filas anteriores y la actual. Ana tiene las ventas 1 (100), 2 (50) y 9 (70): su acumulado es 100, 150 y 220.

   ```sql
   SELECT vendedor, id, importe,
          sum(importe) OVER (PARTITION BY vendedor ORDER BY fecha, id
                             ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS acumulado
   FROM ventas
   ORDER BY vendedor, fecha, id;
   -- => Ana | 1 | 100.00 | 100.00
   -- => Ana | 2 | 50.00 | 150.00
   -- => Ana | 9 | 70.00 | 220.00
   -- => Iván | 8 | 95.00 | 95.00
   -- => Luis | 3 | 200.00 | 200.00
   -- => Luis | 4 | 80.00 | 280.00
   -- => Marta | 5 | 120.00 | 120.00
   -- => Marta | 6 | 30.00 | 150.00
   -- => Marta | 7 | 60.00 | 210.00
   ```

   Marta tiene dos ventas el mismo día (5 y 6): con `ROWS` y el desempate por `id`, la 5 acumula 120 y la 6 acumula 150. Con `RANGE` las dos verían 150.

   </details>

3. **Caso real.** Un controller quiere saber qué fracción del total de cada mes representa cada venta, y el total del mes en la misma fila. Escribe la consulta. Pista en la solución: la partición es por mes, no por vendedor, y la expresión del mes es la misma que usarías en `GROUP BY`.

   <details class="ej" markdown="1">
   <summary>Solución</summary>

   Particionas por el primer día del mes, con `date_trunc('month', fecha)`, y no pones `ORDER BY` dentro de `OVER`: sin orden, el marco es toda la partición, y el total del mes es igual para todas sus filas. Febrero tiene cuatro ventas (4, 5, 6 y 7: 80 + 120 + 30 + 60 = 290), marzo tiene dos (95 y 70, 165) y enero tiene tres (100 + 50 + 200 = 350).

   ```sql
   SELECT id, fecha, importe,
          sum(importe) OVER (PARTITION BY date_trunc('month', fecha)) AS total_mes,
          round(100 * importe / sum(importe) OVER (PARTITION BY date_trunc('month', fecha)), 1) AS pct_mes
   FROM ventas
   ORDER BY fecha, id;
   -- => 1 | 2026-01-10 | 100.00 | 350.00 | 28.6
   -- => 2 | 2026-01-12 | 50.00 | 350.00 | 14.3
   -- => 3 | 2026-01-15 | 200.00 | 350.00 | 57.1
   -- => 4 | 2026-02-01 | 80.00 | 290.00 | 27.6
   -- => 5 | 2026-02-03 | 120.00 | 290.00 | 41.4
   -- => 6 | 2026-02-03 | 30.00 | 290.00 | 10.3
   -- => 7 | 2026-02-20 | 60.00 | 290.00 | 20.7
   -- => 8 | 2026-03-01 | 95.00 | 165.00 | 57.6
   -- => 9 | 2026-03-02 | 70.00 | 165.00 | 42.4
   ```

   Comprueba una: la venta 4 es 80 de 290, un 27,6 %. Si hubieras puesto `ORDER BY fecha` dentro de `OVER`, el total de la columna `total_mes` sería un acumulado y cambiaría de fila en fila: un error silencioso que se ve al sumar la columna.

   </details>
