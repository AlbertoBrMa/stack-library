# Proyecto final: facturación

Una aplicación de facturación parece sencilla hasta que alguien pregunta por una factura de hace dos años que no cuadra. Hay números que no pueden repetirse, facturas que no pueden quedarse sin líneas, cobros que no pueden superar lo debido y totales que tienen que salir igual cada vez que se calculan. Ninguna de esas reglas es difícil de escribir en SQL. Lo difícil es que se cumplan siempre, también cuando la aplicación tiene un fallo, cuando dos peticiones llegan a la vez o cuando alguien ejecuta un `UPDATE` a mano un viernes por la tarde.

Este proyecto reúne lo que has visto en el libro: el modelo con sus claves y `CHECK`, la vista de totales con `LATERAL`, la numeración que no deja huecos gracias a una transacción (capítulo 15), el disparador que impide cobrar de más (capítulo 16) y las consultas de informe sin las trampas del capítulo 17. Al final, un conjunto de pruebas de integridad que tiene que pasar entero.

!!! nota "Cómo hacer este proyecto"
    Hazlo **sin IA**. Escribe el SQL tú, en `psql` o en la herramienta que uses, con el esquema `c18` o el tuyo. Cada etapa tiene pistas plegadas: ábrelas solo si llevas más de 15 minutos atascado. La solución completa está al final, también plegada. Las pruebas están escritas como una función; si tu esquema lo cumple, `comprobar()` devuelve `todas las pruebas superadas`.

## Qué vas a construir

Un modelo de facturación mínimo con cuatro tablas principales y una de series:

- `clientes` (NIF único), `productos` (con precio) y `series` (un contador de números por serie).
- `facturas`: cabecera con serie, número correlativo, cliente y fecha. El par (serie, número) es único.
- `lineas`: el detalle de cada factura. El precio se **copia** en la línea: si mañana cambia el catálogo, la factura antigua no cambia.
- `cobros`: pagos parciales o totales de una factura. Ningún cobro puede hacer que lo cobrado supere el total.
- La vista `facturas_totales`, con base imponible, IVA del 21 % y total por factura, redondeando cada línea.

El informe final que tiene que salir de tus consultas es el de lo pendiente de cobro por cliente. Con los datos sintéticos de la solución, da esto (salida real de PostgreSQL 19):

```text
 nombre  | pendiente
---------+-----------
 Ana     | 10.86
 Bea     | 20.24
 Carlos  | 15.16
 Dani    | 18.08
```

Las columnas son `nombre` y `pendiente`, y las filas van ordenadas por nombre. Eva aparece en el modelo, pero no tiene facturas, así que no sale.

## Las pruebas

Antes de construir nada, define la función que decide si tu modelo está bien. Cada comprobación es una consulta que tiene que dar cero infracciones, o un total que tiene que cuadrar a mano. Pégala en tu sesión tal cual; no hace falta que existan las tablas todavía, porque PL/pgSQL solo comprueba la sintaxis al crear la función:

```sql
CREATE FUNCTION comprobar() RETURNS text
LANGUAGE plpgsql
AS $$
DECLARE
    base1 numeric;
    iva1 numeric;
    total1 numeric;
BEGIN
    -- 1. Totales de la factura 1, calculados a mano: 5,60 + 5,13 de base
    SELECT base, iva, total INTO base1, iva1, total1
    FROM facturas_totales WHERE factura_id = 1;
    IF base1 IS DISTINCT FROM 10.73 OR iva1 IS DISTINCT FROM 2.25
       OR total1 IS DISTINCT FROM 12.98 THEN
        RAISE EXCEPTION 'prueba 1: totales de la factura 1 (% %, %)', base1, iva1, total1;
    END IF;

    -- 2. La numeración de cada serie no tiene huecos ni repetidos
    IF EXISTS (SELECT 1 FROM series s
               WHERE s.ultimo <> (SELECT count(*) FROM facturas f WHERE f.serie = s.serie)) THEN
        RAISE EXCEPTION 'prueba 2: la numeración de una serie no cuadra';
    END IF;

    -- 3. Ninguna factura se ha quedado sin líneas
    IF EXISTS (SELECT 1 FROM facturas f
               WHERE NOT EXISTS (SELECT 1 FROM lineas l WHERE l.factura_id = f.id)) THEN
        RAISE EXCEPTION 'prueba 3: hay facturas sin líneas';
    END IF;

    -- 4. Lo cobrado nunca supera el total de la factura
    IF EXISTS (SELECT 1 FROM facturas_totales t
               WHERE t.total < (SELECT coalesce(sum(c.importe), 0)
                                FROM cobros c WHERE c.factura_id = t.factura_id)) THEN
        RAISE EXCEPTION 'prueba 4: hay facturas cobradas por encima de su total';
    END IF;

    RETURN 'todas las pruebas superadas';
END;
$$;
```

Lo que no está en la función, y que también forma parte del proyecto, son los errores que tu modelo tiene que lanzar y el número que no se pierde al deshacer una transacción. Esos están en la solución como bloques con `-- error:`.

## Etapa 1: las tablas y sus reglas

Crea las seis tablas de la sección anterior. Cada regla de negocio que puedas expresar como restricción debe ir como restricción: `NOT NULL`, `CHECK` para cantidades positivas y precios no negativos, `UNIQUE` para el par (serie, número), claves foráneas y clave primaria compuesta para las líneas.

<details class="ej" markdown="1">
<summary>Pista: qué restricción es la del número</summary>

El número de factura se repite entre series, pero nunca dentro de una misma serie. Eso es una restricción `UNIQUE` sobre dos columnas, no sobre una. Y fíjate en que el `UNIQUE` protege contra duplicados aunque la aplicación tenga un fallo: no depende de que el código de numeración sea perfecto.

</details>

<details class="ej" markdown="1">
<summary>Pista: el precio de la línea</summary>

La línea tiene su propia columna `precio`, y no se lee del catálogo al calcular el total. Así una factura emitida conserva el precio con el que se emitió. Eso significa que la vista de totales usa `lineas.precio`, no `productos.precio`.

</details>

## Etapa 2: la vista de totales

Crea la vista `facturas_totales` con una fila por factura y las columnas `factura_id`, `base`, `iva` y `total`. El redondeo es por línea: cada línea se calcula como cantidad por precio por (1 menos descuento), redondeada a céntimos, y la base es la suma de esas líneas redondeadas. El IVA es el 21 % de la base, redondeado. Una factura sin líneas debe aparecer con base cero, no desaparecer.

<details class="ej" markdown="1">
<summary>Pista: una subconsulta por factura</summary>

Un `LATERAL` en el `FROM` te deja calcular la base de cada factura en su propia subconsulta, y `coalesce` con `sum` te da el cero cuando no hay líneas. El capítulo 6 explica por qué `LATERAL` es la herramienta natural aquí. Como la base ya está calculada, el IVA y el total se obtienen de ella sin repetir la fórmula.

</details>

<details class="ej" markdown="1">
<summary>Pista: la prueba 1 ya te dice el resultado correcto</summary>

Calcula a mano la factura 1: dos líneas, una de 2 unidades de 2,80 € y otra de 3 unidades de 1,90 € con un 10 % de descuento. Si tu vista da otra cosa, el fallo está en el redondeo o en el descuento, no en la prueba.

</details>

## Etapa 3: numeración sin huecos

Escribe una función `emitir_factura(serie, cliente, fecha)` que devuelva el identificador de la factura nueva. Tiene que incrementar el contador de la serie y usar ese valor como número. Si la serie no existe, debe lanzar un error con un código estándar de parámetro incorrecto.

<details class="ej" markdown="1">
<summary>Pista: el contador también es una fila</summary>

El contador de la serie vive en la tabla `series`. Un `UPDATE ... RETURNING` incrementa y lee el valor nuevo en una sola sentencia, así que dos llamadas a la vez no pueden coger el mismo número: la segunda espera al `COMMIT` de la primera. Y como todo está en una transacción, si la factura falla y se deshace, el contador vuelve atrás. Eso es lo que hace que no haya huecos, y lo comprobarás en la solución con un `ROLLBACK`.

</details>

<details class="ej" markdown="1">
<summary>Pista: `RETURNING ... INTO`</summary>

En PL/pgSQL, `RETURNING columna INTO variable` guarda el valor devuelto en una variable. Si el `UPDATE` no encuentra fila, la variable queda en `NULL`, y eso es lo que tienes que comprobar para lanzar el error.

</details>

## Etapa 4: que no se cobre de más

Escribe un disparador `BEFORE INSERT` sobre `cobros` que compare lo ya cobrado más el importe nuevo con el total de la factura, y que lance un error de violación de `CHECK` si lo supera.

<details class="ej" markdown="1">
<summary>Pista: por qué `BEFORE` y no `AFTER`</summary>

Con `BEFORE` el error se lanza antes de escribir la fila, así que nunca llega a existir un cobro inválido. Con `AFTER` tendrías que borrar la fila después. La decisión es la misma que en el capítulo 16: lo que debe cumplirse siempre va en la base de datos, y el error debe tener un código estándar para que la aplicación pueda reaccionar a él.

</details>

<details class="ej" markdown="1">
<summary>Pista: lo que este disparador no garantiza</summary>

Dos cobros que llegan a la vez pueden leer ambos el mismo total cobrado y pasar los dos. Lo comprobé con dos sesiones contra este mismo disparador sobre una factura de 10 €: dos cobros de 8 € se confirmaron los dos, y el total cobrado fue de 16 €. El disparador no bloquea nada. Si quieres garantizarlo, bloquea la factura antes de comprobar, con `SELECT ... FOR UPDATE` (capítulo 15). Como el comprobador de este libro usa una sola conexión, no puede mostrar esa carrera; lo dejo como ampliación.

</details>

## Etapa 5: los informes

Escribe dos consultas de informe y comprueba sus resultados a mano con los datos de la solución:

- **Pendiente por cliente**: para cada cliente con algo pendiente de cobro, la suma de lo que le falta por pagar en todas sus facturas. Ordena por nombre.
- **Ventas por mes**: la base imponible sumada por mes de emisión, con el mes en formato `AAAA-MM`.

<details class="ej" markdown="1">
<summary>Pista: el peligro de los joins</summary>

Si unes `facturas` con `facturas_totales` y con `cobros` en la misma consulta, cada cobro multiplica las filas de su factura. Agrega los cobros por factura en una subconsulta antes de unirlos, igual que en el capítulo 17. La vista `facturas_totales` ya tiene una fila por factura, así que no hace falta agregarla.

</details>

<details class="ej" markdown="1">
<summary>Pista: lo que no tiene cobros</summary>

Una factura sin cobros tiene que contar como pendiente por su total completo. Eso exige un `LEFT JOIN` a la subconsulta de cobros y un `coalesce` del importe cobrado a cero. Si olvidas el `coalesce`, las facturas sin cobros desaparecen del informe.

</details>

## Para ir más allá

- **Anulaciones**: una factura anulada no debe contar en el pendiente ni en las ventas. Añade una vista que solo vea las facturas emitidas y úsala en los informes.
- **Rectificativas**: en lugar de borrar o modificar una factura emitida, se emite otra con importes negativos que la anula. Piensa qué restricción impide modificar las líneas de una factura que ya tiene cobros.
- **Concurrencia**: resuelve la carrera de los cobros con `SELECT ... FOR UPDATE` sobre la factura dentro del disparador, y repite con dos sesiones la prueba de la etapa 4 para ver que el segundo cobro espera o falla.
- **Tests con esquemas**: convierte la función `comprobar()` en una tabla de resultados, con una fila por prueba, en lugar de un único `RAISE`.

## Solución

Esta es una solución completa. Léela después de intentarlo tú, y compara sobre todo las decisiones: qué restricción usaste para el número, cómo copiaste el precio y cómo garantizaste que el contador no tiene huecos.

<details class="ej" markdown="1">
<summary>Ver la solución completa</summary>

Primero, las tablas con sus restricciones:

```sql
CREATE TABLE clientes (
    id int PRIMARY KEY,
    nif text NOT NULL UNIQUE,
    nombre text NOT NULL
);
INSERT INTO clientes VALUES
    (1, '00000001A', 'Ana'), (2, '00000002B', 'Bea'), (3, '00000003C', 'Carlos'),
    (4, '00000004D', 'Dani'), (5, '00000005E', 'Eva');

CREATE TABLE productos (
    id int PRIMARY KEY,
    nombre text NOT NULL,
    precio numeric(10,2) NOT NULL CHECK (precio >= 0)
);
INSERT INTO productos VALUES
    (1, 'Café', 1.50), (2, 'Tostada', 2.20), (3, 'Zumo', 2.80), (4, 'Bollería', 1.90);

CREATE TABLE series (
    serie text PRIMARY KEY,
    ultimo int NOT NULL DEFAULT 0 CHECK (ultimo >= 0)
);
INSERT INTO series VALUES ('F', 0), ('R', 0);

CREATE TABLE facturas (
    id int GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    serie text NOT NULL REFERENCES series (serie),
    numero int NOT NULL CHECK (numero > 0),
    cliente_id int NOT NULL REFERENCES clientes (id),
    fecha date NOT NULL,
    estado text NOT NULL DEFAULT 'emitida' CHECK (estado IN ('emitida', 'anulada')),
    UNIQUE (serie, numero)
);

CREATE TABLE lineas (
    factura_id int NOT NULL REFERENCES facturas (id),
    linea int NOT NULL CHECK (linea > 0),
    producto_id int NOT NULL REFERENCES productos (id),
    cantidad int NOT NULL CHECK (cantidad > 0),
    precio numeric(10,2) NOT NULL CHECK (precio >= 0),
    descuento numeric(5,2) NOT NULL DEFAULT 0 CHECK (descuento BETWEEN 0 AND 100),
    PRIMARY KEY (factura_id, linea)
);

CREATE TABLE cobros (
    id int GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    factura_id int NOT NULL REFERENCES facturas (id),
    fecha date NOT NULL,
    importe numeric(10,2) NOT NULL CHECK (importe > 0)
);
```

La vista de totales, con el redondeo por línea:

```sql
CREATE VIEW facturas_totales AS
SELECT f.id AS factura_id,
       b.base,
       round(b.base * 0.21, 2) AS iva,
       b.base + round(b.base * 0.21, 2) AS total
FROM facturas f
CROSS JOIN LATERAL (
    SELECT coalesce(sum(round(l.cantidad * l.precio * (1 - l.descuento / 100), 2)), 0.00) AS base
    FROM lineas l
    WHERE l.factura_id = f.id
) b;
```

La numeración: el `UPDATE` incrementa y la inserción usa el valor nuevo, todo en la misma transacción:

```sql
CREATE FUNCTION emitir_factura(p_serie text, p_cliente int, p_fecha date)
RETURNS int
LANGUAGE plpgsql
AS $$
DECLARE
    n int;
    id_nueva int;
BEGIN
    UPDATE series SET ultimo = ultimo + 1
    WHERE serie = p_serie
    RETURNING ultimo INTO n;

    IF n IS NULL THEN
        RAISE EXCEPTION 'la serie % no existe', p_serie
            USING ERRCODE = 'invalid_parameter_value';
    END IF;

    INSERT INTO facturas (serie, numero, cliente_id, fecha)
    VALUES (p_serie, n, p_cliente, p_fecha)
    RETURNING id INTO id_nueva;

    RETURN id_nueva;
END;
$$;
```

El disparador que impide cobrar de más:

```sql
CREATE FUNCTION comprobar_cobro()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    total_factura numeric;
    ya_cobrado numeric;
BEGIN
    SELECT total INTO total_factura
    FROM facturas_totales WHERE factura_id = NEW.factura_id;

    SELECT coalesce(sum(importe), 0) INTO ya_cobrado
    FROM cobros WHERE factura_id = NEW.factura_id;

    IF ya_cobrado + NEW.importe > total_factura THEN
        RAISE EXCEPTION 'el cobro supera lo pendiente de la factura %', NEW.factura_id
            USING ERRCODE = 'check_violation';
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER cobros_no_superan_el_total
    BEFORE INSERT ON cobros
    FOR EACH ROW
    EXECUTE FUNCTION comprobar_cobro();
```

Los datos sintéticos, sin `random()`: ocho facturas en dos series, con líneas que salen de fórmulas de los índices. Después, los cobros: la mitad del total en las facturas 1 a 4, y el resto de la factura 1 para dejarla pagada.

```sql
DO $$
DECLARE
    f int;
    i int;
    j int;
BEGIN
    FOR i IN 1..8 LOOP
        f := emitir_factura(CASE WHEN i <= 6 THEN 'F' ELSE 'R' END,
                            (i % 4) + 1, DATE '2026-01-01' + i * 7);
        FOR j IN 1..(i % 3) + 1 LOOP
            INSERT INTO lineas (factura_id, linea, producto_id, cantidad, precio, descuento)
            SELECT f, j, p.id, (i * j) % 4 + 1, p.precio,
                   CASE WHEN j = 2 THEN 10 ELSE 0 END
            FROM productos p
            WHERE p.id = (i + j) % 4 + 1;
        END LOOP;
    END LOOP;
END;
$$;

INSERT INTO cobros (factura_id, fecha, importe)
SELECT t.factura_id, DATE '2026-02-10', round(t.total / 2, 2)
FROM facturas_totales t
WHERE t.factura_id <= 4;

INSERT INTO cobros (factura_id, fecha, importe)
SELECT t.factura_id, DATE '2026-02-20', t.total - round(t.total / 2, 2)
FROM facturas_totales t
WHERE t.factura_id = 1;
```

Las pruebas de integridad y los errores que el modelo tiene que lanzar. Cada `-- error:` exige el código de su restricción:

```sql
-- error: SQLSTATE 23514
INSERT INTO cobros (factura_id, fecha, importe) VALUES (1, DATE '2026-03-01', 0.01);

-- error: SQLSTATE 22023
SELECT emitir_factura('X', 1, DATE '2026-03-01');

-- error: SQLSTATE 23505
INSERT INTO facturas (serie, numero, cliente_id, fecha) VALUES ('F', 1, 1, DATE '2026-03-01');

-- error: SQLSTATE 23503
DELETE FROM clientes WHERE id = 1;

-- error: SQLSTATE 23514
INSERT INTO lineas (factura_id, linea, producto_id, cantidad, precio) VALUES (1, 9, 1, 0, 1.50);

BEGIN;
SELECT emitir_factura('F', 1, DATE '2026-03-01');
ROLLBACK;

SELECT ultimo FROM series WHERE serie = 'F' ORDER BY 1;
-- => 6
```

Las consultas de informe, con las filas que tienen que salir:

```sql
SELECT c.nombre, sum(t.total - coalesce(k.cobrado, 0.00)) AS pendiente
FROM clientes c
JOIN facturas f ON f.cliente_id = c.id
JOIN facturas_totales t ON t.factura_id = f.id
LEFT JOIN (
    SELECT factura_id, sum(importe) AS cobrado
    FROM cobros
    GROUP BY factura_id
) k ON k.factura_id = f.id
GROUP BY c.nombre
HAVING sum(t.total - coalesce(k.cobrado, 0.00)) > 0
ORDER BY c.nombre;
-- => Ana | 10.86
-- => Bea | 20.24
-- => Carlos | 15.16
-- => Dani | 18.08

SELECT to_char(f.fecha, 'YYYY-MM') AS mes, sum(t.base) AS base
FROM facturas f
JOIN facturas_totales t ON t.factura_id = f.id
GROUP BY 1
ORDER BY 1;
-- => 2026-01 | 35.10
-- => 2026-02 | 40.99

SELECT c.nombre
FROM clientes c
WHERE NOT EXISTS (SELECT 1 FROM facturas f WHERE f.cliente_id = c.id)
ORDER BY c.nombre;
-- => Eva
```

Por último, las pruebas. Si todo está bien, devuelven el texto de éxito:

```sql
SELECT comprobar() ORDER BY 1;
-- => todas las pruebas superadas
```

</details>

## Detalles que merece la pena mirar

- El número de factura vive en la base de datos. Lo que lo garantiza es `UNIQUE (serie, numero)`, y lo que lo hace correlativo sin huecos es que el contador se incrementa en la misma transacción que la inserción.
- El precio de la línea se copia; por eso la vista de totales no necesita tocar el catálogo, y las facturas antiguas no cambian cuando cambia un precio.
- El disparador de cobros es la única parte del modelo que lee otra tabla para decidir. Por eso es la que tiene una carrera (ver «Para ir más allá»), y la que habría que proteger con un bloqueo.
- Las pruebas están escritas como consultas que deben dar cero, o como totales que hay que calcular a mano. Un modelo que pasa las pruebas no está demostrado correcto, pero uno que no las pasa tiene un fallo.
