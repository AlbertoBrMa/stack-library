# Restricciones como diseño

Casi toda aplicación valida sus datos antes de guardarlos: el formulario exige un email, el servicio comprueba que el total no es negativo, el ORM rechaza un valor vacío. Eso está bien, pero no basta. Otro proceso escribe en la misma tabla, un script de migración se salta la capa de validación, dos peticiones llegan a la vez y las dos creen que el email está libre. Una **restricción** es una regla que la base de datos aplica siempre, a cualquier escritura, sin importar quién la haga. Si no está en la base, en la práctica no está.

En este capítulo vas a ver las cinco restricciones que SQL ofrece (`NOT NULL`, `PRIMARY KEY`, `UNIQUE`, `CHECK` y `FOREIGN KEY`), qué garantiza exactamente cada una, dónde se comportan de forma sorprendente (sobre todo con `NULL`, que enlaza con el capítulo 3) y cómo se usan para diseñar un esquema que no deje entrar datos imposibles. Cada ejemplo viene con el error que devuelve PostgreSQL, identificado por su código SQLSTATE, para que puedas reconocerlo en una aplicación.

## El esquema del capítulo

Una tienda con clientes y pedidos. Las definiciones llevan las restricciones en línea, que es la forma más legible de escribirlas:

```sql
CREATE TABLE clientes (
  id int PRIMARY KEY,
  email text NOT NULL UNIQUE,
  pais text NOT NULL CHECK (pais ~ '^[A-Z]{2}$')
);

CREATE TABLE pedidos (
  id int PRIMARY KEY,
  cliente_id int NOT NULL REFERENCES clientes (id),
  total numeric(10, 2) NOT NULL CHECK (total >= 0),
  estado text NOT NULL DEFAULT 'pendiente'
    CHECK (estado IN ('pendiente', 'pagado', 'enviado', 'cancelado')),
  referencia text UNIQUE
);

INSERT INTO clientes VALUES
  (1, 'ana@ejemplo.es', 'ES'),
  (2, 'luis@ejemplo.pt', 'PT');
INSERT INTO pedidos (id, cliente_id, total) VALUES
  (10, 1, 120.50),
  (11, 2, 40.00);

SELECT id, cliente_id, total, estado FROM pedidos ORDER BY id;
-- => 10 | 1 | 120.50 | pendiente
-- => 11 | 2 | 40.00 | pendiente
```

Fíjate en que `estado` tiene valor por omisión: la restricción `CHECK` se aplica también al valor por omisión, así que un `DEFAULT` que no cumpla la lista sería un error de diseño que la base encontraría al primer `INSERT`.

## NOT NULL: la restricción más simple

`NOT NULL` dice que la columna no admite `NULL`. Es la única restricción que se aplica columna a columna sin mirar nada más, y su error es `23502` (`not_null_violation`):

```sql
-- error: SQLSTATE 23502
INSERT INTO pedidos (id, cliente_id, total) VALUES (12, NULL, 9.90);
```

Hay una trampa que se repite en todo el capítulo: `NULL` no es un valor, es la ausencia de uno, y las restricciones que comparan valores lo tratan con la lógica de tres valores del capítulo 3. Si una restricción `CHECK` da `NULL` como resultado, la fila se acepta. Por eso las columnas que deben tener valor llevan `NOT NULL` además de cualquier `CHECK`: esa restricción es la que impide la ausencia de datos. Compruébalo con una tabla auxiliar:

```sql
CREATE TABLE medidas (valor int CHECK (valor > 0));
INSERT INTO medidas VALUES (NULL);
SELECT valor FROM medidas ORDER BY valor;
-- => NULL
```

`NULL > 0` es `NULL`, no es falso, y `CHECK` solo rechaza las filas que dan **falso**. Si quieres que el `NULL` también cuente como error, hay que añadir `NOT NULL` o escribir la condición de otra manera, por ejemplo `CHECK (valor IS NOT NULL AND valor > 0)`. Si la columna debe tener valor, la respuesta correcta es `NOT NULL` y, después, el `CHECK`.

## PRIMARY KEY: identidad

La clave primaria dice dos cosas a la vez: los valores de la columna (o combinación de columnas) son **únicos** y **no nulos**. Una tabla tiene como máximo una. Su papel no es solo técnico: define qué significa "una fila" en esa tabla, y es el objetivo natural de las claves foráneas que apuntan a ella.

Por dentro es un `UNIQUE` más `NOT NULL`, así que sus errores son `23505` para duplicados y `23502` para vacíos. El diseño debería hacer que la clave no cambie nunca: un identificador que se reasigna rompe todo lo que apunta a él.

## UNIQUE: unicidad con excepciones

`UNIQUE` garantiza que no hay dos filas con el mismo valor en la columna (o combinación). El error es `23505` (`unique_violation`):

```sql
-- error: SQLSTATE 23505
INSERT INTO clientes VALUES (3, 'ana@ejemplo.es', 'FR');
```

La excepción sorprendente es `NULL`. Dos valores `NULL` nunca son iguales entre sí, así que `UNIQUE` los admite todos: la columna `referencia` del esquema puede tener muchos `NULL` a la vez, porque cada uno es "distinto" del resto:

```sql
INSERT INTO pedidos (id, cliente_id, total, referencia) VALUES
  (13, 1, 5.00, NULL),
  (14, 2, 6.00, NULL);
SELECT id FROM pedidos WHERE referencia IS NULL ORDER BY id;
-- => 10
-- => 11
-- => 13
-- => 14
```

Los pedidos 10 y 11 tampoco tienen `referencia`, así que aparecen los cuatro.

Si quieres que `NULL` cuente como un valor más, y que solo pueda haber uno, PostgreSQL 15 introdujo `NULLS NOT DISTINCT`. Desde entonces la restricción trata los `NULL` como iguales:

```sql
CREATE TABLE codigos (codigo text UNIQUE NULLS NOT DISTINCT);
INSERT INTO codigos VALUES (NULL);
-- error: SQLSTATE 23505
INSERT INTO codigos VALUES (NULL);
```

Antes de la 15 había que resolverlo con un índice parcial (`CREATE UNIQUE INDEX ... WHERE codigo IS NOT NULL`) o con una columna auxiliar. Ambas soluciones siguen siendo válidas si el servidor es más antiguo.

Otra variante útil es la de una expresión: la unicidad no tiene que ser sobre la columna tal cual, sino sobre un valor derivado. Un email que se compara sin distinguir mayúsculas se garantiza con un índice único sobre `lower(email)`. Lo verás en el ejercicio 3.

## CHECK: reglas sobre una fila

`CHECK` admite cualquier expresión booleana sobre las columnas de la **misma fila**. Es la restricción para reglas de dominio: un importe no negativo, un estado de una lista cerrada, un formato. Su error es `23514` (`check_violation`):

```sql
-- error: SQLSTATE 23514
INSERT INTO pedidos (id, cliente_id, total) VALUES (15, 1, -3.00);
```

Un `CHECK` no puede mirar otras filas ni otras tablas. Si la regla dice "el total de los pedidos de un cliente no puede pasar de 1000", hay que resolverla con un disparador (capítulo 16) o con un diseño distinto, porque ninguna expresión de `CHECK` ve el resto de la tabla. Esa frontera es importante: lo que se puede expresar en una fila es barato y se aplica siempre; lo que depende de un conjunto requiere otra herramienta.

Como viste en la sección de `NULL`, un `CHECK` que da `NULL` pasa. Por eso `pais` tiene además `NOT NULL`.

## FOREIGN KEY: integridad entre tablas

Una clave foránea garantiza que el valor de una columna existe como clave en otra tabla. Es la restricción que más sentido da al diseño relacional: `pedidos.cliente_id` solo puede apuntar a un cliente que exista. El error de insertar un pedido sin cliente es `23503` (`foreign_key_violation`):

```sql
-- error: SQLSTATE 23503
INSERT INTO pedidos (id, cliente_id, total) VALUES (16, 99, 1.00);
```

La clave foránea también controla el borrado del padre. Por defecto (`NO ACTION`), no puedes borrar un cliente que tiene pedidos. El error es el mismo `23503`:

```sql
-- error: SQLSTATE 23503
DELETE FROM clientes WHERE id = 1;
```

La cláusula `ON DELETE` decide qué pasa con los hijos. Con `CASCADE` se borran con el padre; con `SET NULL`, su columna se pone a `NULL` (que tiene que ser admisible); con `RESTRICT`, el borrado se rechaza aunque la comprobación fuera diferida. Para ver el efecto, una tabla de líneas de pedido que se borra en cascada:

```sql
CREATE TABLE lineas (
  pedido_id int NOT NULL REFERENCES pedidos (id) ON DELETE CASCADE,
  numero int NOT NULL,
  descripcion text NOT NULL,
  PRIMARY KEY (pedido_id, numero)
);
INSERT INTO lineas VALUES (10, 1, 'Libro'), (10, 2, 'Marcapáginas');
DELETE FROM pedidos WHERE id = 10;
SELECT pedido_id, numero FROM lineas ORDER BY pedido_id, numero;
```

La última consulta no devuelve ninguna fila: las dos líneas del pedido 10 desaparecieron con él. Como no hay filas que anotar, el bloque no lleva `-- =>`; el comprobador no compara consultas vacías, pero sí exige que la sentencia termine bien.

La regla de `NULL` vuelve a aparecer aquí: si `cliente_id` admite `NULL`, un pedido sin cliente es legal para la clave foránea, porque la comprobación se hace solo cuando el valor no es nulo (es el comportamiento de `MATCH SIMPLE`, el por defecto). Si el pedido debe tener siempre cliente, la respuesta es `NOT NULL`, no confiar en que la clave lo impida.

## Diferidas y no validadas

Dos opciones de diseño cambian el momento en que se comprueba una restricción.

La primera es `DEFERRABLE INITIALLY DEFERRED`. Una clave foránea diferida se comprueba al confirmar la transacción, no al escribir la fila. Es útil cuando dos tablas se referencian entre sí, o cuando un proceso inserta primero el hijo y después el padre:

```sql
CREATE TABLE padres (id int PRIMARY KEY);
CREATE TABLE hijos (
  id int PRIMARY KEY,
  padre_id int NOT NULL REFERENCES padres (id) DEFERRABLE INITIALLY DEFERRED
);
BEGIN;
INSERT INTO hijos VALUES (1, 10);
INSERT INTO padres VALUES (10);
COMMIT;
SELECT h.id, p.id FROM hijos h JOIN padres p ON p.id = h.padre_id ORDER BY h.id;
-- => 1 | 10
```

Sin `DEFERRABLE`, el `INSERT` en `hijos` fallaría antes de que existiera el padre.

La segunda es añadir una restricción sin revisar los datos existentes. `NOT VALID` aplica la regla a las filas nuevas y a las que se modifiquen, y deja en paz las antiguas; `VALIDATE CONSTRAINT` las comprueba después, cuando sea oportuno. Es el camino para añadir una regla a una tabla grande en producción sin bloquearla durante una comprobación larga, y es el primer paso de la estrategia de cambios de esquema que aparece en *Bases de datos relacionales por dentro* (capítulo 23):

```sql
CREATE TABLE facturas (id int PRIMARY KEY, importe numeric(10, 2));
INSERT INTO facturas VALUES (1, 50.00), (2, -8.00);
ALTER TABLE facturas ADD CONSTRAINT importe_positivo CHECK (importe > 0) NOT VALID;
-- error: SQLSTATE 23514
INSERT INTO facturas VALUES (3, 0.00);
-- error: SQLSTATE 23514
ALTER TABLE facturas VALIDATE CONSTRAINT importe_positivo;
```

El `ALTER TABLE` con `NOT VALID` funciona, porque la fila de importe `-8.00` ya existía. La validación falla con el mismo `23514`, y el dato malo sigue ahí hasta que se corrija.

## Diseñar con restricciones

Las restricciones son documentación que el servidor hace cumplir. Un buen diseño las usa para decir lo que la tabla significa:

- **Dominios cerrados**, como `estado`, en vez de texto libre que la aplicación interpreta. Si mañana aparece un estado nuevo, el `CHECK` se cambia en un sitio y el error se ve en la migración, no en un informe que dice "pendiente " con un espacio.
- **Relaciones obligatorias**: `NOT NULL` más clave foránea. Un pedido sin cliente no es un caso raro que haya que manejar; es un dato imposible.
- **Claves naturales o artificiales**: una clave artificial (`id`) es estable y barata de referenciar; una natural (un email, un código de producto) es significativa, pero cambia. Lo habitual es clave artificial con `UNIQUE` sobre la natural, como en `clientes`.
- **Restricciones en la fila, no en la aplicación**: si la regla es de la tabla, debe estar en la tabla. Un `CHECK` que solo vive en el servicio se salta con cualquier otro cliente de la base.

El coste de las restricciones es real pero pequeño: cada `UNIQUE` y cada clave primaria crean un índice, y cada clave foránea hace una búsqueda en la tabla padre por cada inserción. Los índices los trata *Bases de datos relacionales por dentro* (capítulos 6 y 7); aquí basta con saber que no son gratis y que ese coste merece la pena frente a un dato corrupto.

## Resumen

- `NOT NULL` rechaza el valor vacío con `23502`; es la restricción que impide la ausencia de datos, no un `CHECK`.
- `CHECK` aplica una expresión a la **misma fila** y rechaza con `23514` solo cuando el resultado es falso; `NULL` pasa.
- `PRIMARY KEY` es `UNIQUE` más `NOT NULL`; una por tabla, y la clave que referencian las foráneas.
- `UNIQUE` admite varios `NULL` por defecto; `NULLS NOT DISTINCT` (PostgreSQL 15 y posteriores) cambia eso. Los duplicados dan `23505`.
- `FOREIGN KEY` rechaza con `23503` tanto el hijo sin padre como el borrado de un padre con hijos, salvo que `ON DELETE` diga otra cosa.
- `DEFERRABLE` retrasa la comprobación hasta el `COMMIT`; `NOT VALID` añade una regla sin revisar las filas existentes, y `VALIDATE CONSTRAINT` las revisa después.
- La restricción vive en la tabla porque es la única frontera que todas las escrituras atraviesan.

## Ejercicios

1. **Comprensión.** Una columna `descuento` tiene `CHECK (descuento BETWEEN 0 AND 100)` y no tiene `NOT NULL`. Di si se pueden insertar estas filas y por qué: `(1, NULL)`, `(2, 101)` y `(3, 100)`.

   <details class="ej" markdown="1">
   <summary>Solución</summary>

   Se pueden insertar `(1, NULL)` y `(3, 100)`, y no `(2, 101)`. `NULL BETWEEN 0 AND 100` da `NULL`, y `CHECK` solo rechaza el falso, así que la fila entra. `100` está en el rango (la comparación es inclusiva), y `101` da falso y se rechaza con `23514`. Si quieres que el descuento sea obligatorio, la columna necesita `NOT NULL` además del `CHECK`.

   ```sql
   CREATE TABLE descuentos (id int PRIMARY KEY, descuento int CHECK (descuento BETWEEN 0 AND 100));
   INSERT INTO descuentos VALUES (1, NULL), (3, 100);
   -- error: SQLSTATE 23514
   INSERT INTO descuentos VALUES (2, 101);
   SELECT id, descuento FROM descuentos ORDER BY id;
   -- => 1 | NULL
   -- => 3 | 100
   ```

   </details>

2. **Práctico.** Diseña la tabla `reservas` (id, sala, inicio, fin) con estas reglas: `fin` debe ser posterior a `inicio`, ambas fechas son obligatorias y `sala` es obligatoria. Comprueba que una reserva con fin anterior al inicio falla con `23514`.

   <details class="ej" markdown="1">
   <summary>Solución</summary>

   Las tres restricciones de columna son `NOT NULL`, y la de fechas es un `CHECK` sobre la misma fila. La comparación `fin > inicio` cubre el caso en que alguna fecha es nula (da `NULL` y pasaría), por eso los `NOT NULL` no son opcionales.

   ```sql
   CREATE TABLE reservas (
     id int PRIMARY KEY,
     sala text NOT NULL,
     inicio timestamptz NOT NULL,
     fin timestamptz NOT NULL,
     CHECK (fin > inicio)
   );
   INSERT INTO reservas VALUES (1, 'A1', '2026-05-02 10:00+00', '2026-05-02 12:00+00');
   -- error: SQLSTATE 23514
   INSERT INTO reservas VALUES (2, 'A1', '2026-05-02 12:00+00', '2026-05-02 11:00+00');
   SELECT id, sala FROM reservas ORDER BY id;
   -- => 1 | A1
   ```

   </details>

3. **Caso real.** Los emails de los clientes deben ser únicos sin distinguir mayúsculas: `Ana@Ejemplo.es` y `ana@ejemplo.es` son la misma persona. Crea el índice adecuado sobre `clientes` y demuestra que el segundo insert da `23505`.

   <details class="ej" markdown="1">
   <summary>Solución</summary>

   Una restricción `UNIQUE` sobre la columna no basta, porque compara los valores tal cual. Un índice único sobre `lower(email)` compara la versión en minúsculas, y así `Ana@Ejemplo.es` y `ana@ejemplo.es` chocan. Se crea con `CREATE UNIQUE INDEX`, y no como restricción de tabla, porque la expresión no puede ir en `UNIQUE`.

   ```sql
   CREATE UNIQUE INDEX clientes_email_sin_mayusculas ON clientes (lower(email));
   -- error: SQLSTATE 23505
   INSERT INTO clientes VALUES (4, 'ANA@EJEMPLO.ES', 'ES');
   SELECT count(*) AS total FROM clientes WHERE lower(email) = 'ana@ejemplo.es';
   -- => 1
   ```

   Si la tabla ya tuviera duplicados que solo difieren en mayúsculas, la creación del índice fallaría con `23505` y habría que resolverlos antes. Esa es la razón de hacer la restricción pronto, cuando la tabla todavía está limpia.

   </details>
