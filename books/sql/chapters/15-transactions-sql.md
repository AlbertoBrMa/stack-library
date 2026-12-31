# Transacciones desde SQL

Un ORM abre una transacción por ti, la confirma al final de la petición y, si algo falla, la deshace. Mientras todo va bien, nadie se lo pregunta. El problema llega cuando dos peticiones tocan los mismos datos a la vez, o cuando una operación de negocio necesita varias sentencias que deben salir juntas o no salir. Entonces hay que saber qué hace la base de datos con `BEGIN`, `COMMIT` y `ROLLBACK`, y qué pasa cuando una sentencia falla a mitad.

Este capítulo trata de las transacciones escritas directamente en SQL: cómo se delimitan, qué pasa dentro cuando algo falla, cómo deshacer solo una parte, y cómo evitar el error más habitual de las aplicaciones con dinero, que es leer un valor, calcular en el programa y escribir el resultado. El aislamiento y los bloqueos en profundidad (qué ve cada transacción de las demás y cuándo espera una a otra) están en los capítulos 15 a 18 de *Bases de datos relacionales por dentro*; aquí solo los usamos. Si quieres ver cómo lo mismo aparece en un ORM, el capítulo 16 de *SQLAlchemy y Pydantic* muestra el `Session` que hace estos `BEGIN` y `COMMIT` por ti.

## Autocommit: cada sentencia es una transacción

Sin `BEGIN`, PostgreSQL trata cada sentencia como una transacción propia que se confirma al terminar. Es lo que hace `psql` por defecto y lo que hace el comprobador de este libro. Así que un `UPDATE` que cambia cien filas es atómico por sí mismo: o cambian las cien, o ninguna.

El problema aparece con dos sentencias que tienen que ir juntas. Una transferencia de 30 € de Ana a Bea son dos `UPDATE`. Si el primero sale bien y el segundo falla, el dinero desaparece. Por eso se agrupan:

```sql
CREATE TABLE cuentas (
    id int PRIMARY KEY,
    titular text NOT NULL,
    saldo numeric(10,2) NOT NULL CHECK (saldo >= 0)
);
INSERT INTO cuentas VALUES (1, 'Ana', 100.00), (2, 'Bea', 50.00);
SELECT count(*) FROM cuentas ORDER BY 1;
-- => 2
```

`numeric(10,2)` guarda importes exactos. Un `float` no sirve para dinero: `0.1 + 0.2` no es `0.3` en binario, y el error se acumula. Como la columna es `numeric`, la salida conserva los dos decimales.

Ahora la transferencia, en una sola transacción:

```sql
BEGIN;
UPDATE cuentas SET saldo = saldo - 30 WHERE id = 1;
UPDATE cuentas SET saldo = saldo + 30 WHERE id = 2;
COMMIT;

SELECT id, saldo FROM cuentas ORDER BY id;
-- => 1 | 70.00
-- => 2 | 80.00
```

Entre `BEGIN` y `COMMIT` nadie más ve los cambios a medio camino. Cuando `COMMIT` termina, los dos están hechos.

## Qué pasa cuando falla una sentencia

La restricción `CHECK (saldo >= 0)` es la pieza que hace de guardia. Intentemos sacar 500 € de una cuenta con 70:

```sql
BEGIN;
-- error: SQLSTATE 23514
UPDATE cuentas SET saldo = saldo - 500 WHERE id = 1;
-- error: SQLSTATE 25P02
SELECT saldo FROM cuentas WHERE id = 1;
ROLLBACK;
```

El primer `UPDATE` viola el `CHECK` y falla con el código `23514` (*check_violation*). La parte que quizá no esperabas es la segunda: el `SELECT`, que no tiene nada de malo, también falla, con `25P02` (*in_failed_sql_transaction*). En PostgreSQL, una transacción con un error queda **abortada**: todas las sentencias siguientes se rechazan hasta que se ejecute `ROLLBACK` (o `COMMIT`, que en ese caso se convierte en un `ROLLBACK`). Es una decisión de diseño: el motor no sabe si el código de la aplicación va a reaccionar al error, así que no sigue ejecutando sobre un estado que puede ser incoherente.

Esto tiene una consecuencia práctica. Si tu aplicación captura el error de una sentencia y sigue usando la misma conexión dentro de la misma transacción, todo lo siguiente falla con `25P02`, y el mensaje de error se parece a un fallo distinto del real. La regla es sencilla: después de un error, o haces `ROLLBACK`, o `ROLLBACK TO SAVEPOINT` (lo siguiente).

## Savepoints: deshacer solo una parte

Un `SAVEPOINT` marca un punto dentro de la transacción al que se puede volver sin abandonarla entera. Sirve para probar algo arriesgado, descartarlo si falla y seguir con lo demás:

```sql
BEGIN;
UPDATE cuentas SET saldo = saldo - 10 WHERE id = 1;
SAVEPOINT intento;
-- error: SQLSTATE 23514
UPDATE cuentas SET saldo = saldo - 1000 WHERE id = 1;
ROLLBACK TO SAVEPOINT intento;
COMMIT;

SELECT id, saldo FROM cuentas ORDER BY id;
-- => 1 | 60.00
-- => 2 | 80.00
```

El descuento de 10 € se conserva porque es anterior al `SAVEPOINT`. El intento de 1000 € se deshace, y la transacción sigue sana hasta el `COMMIT`. Los savepoints tienen coste (el motor tiene que llevar la cuenta de los cambios desde cada punto), así que no son para usarlos en un bucle de miles de filas: son para decisiones concretas dentro de una operación.

## El error clásico: leer, calcular y escribir

Esta es la trampa que más dinero ha costado en aplicaciones reales. El código hace esto:

```text
saldo = SELECT saldo FROM cuentas WHERE id = 1      -- lee 60.00
saldo = saldo - 20                                  -- calcula en el programa: 40.00
UPDATE cuentas SET saldo = 40.00 WHERE id = 1       -- escribe el valor calculado
```

Con una sola conexión funciona. Con dos conexiones que hacen lo mismo a la vez, las dos leen 60 €, las dos restan 20 y las dos escriben 40 €: se han retirado 40 € y el saldo solo ha bajado 20. Es una *actualización perdida* (*lost update*). Ninguna sentencia es incorrecta por sí sola; el fallo está en la separación entre leer y escribir.

La solución más simple es no leer en el programa: dejar que la base de datos haga la aritmética en la propia sentencia, con la condición dentro del `WHERE`:

```sql
UPDATE cuentas SET saldo = saldo - 20
WHERE id = 1 AND saldo >= 20
RETURNING saldo;
-- => 40.00
```

Ahora la lectura y la escritura son una sola operación, y el motor la protege (dos sentencias así sobre la misma fila se ponen en fila: la segunda espera al `COMMIT` de la primera y vuelve a evaluar la condición con el valor ya cambiado). Si el `WHERE` no encuentra fila, la sentencia no devuelve nada, y el programa lo sabe porque no llega ninguna fila. `RETURNING` te devuelve el valor nuevo sin una segunda consulta.

Cuando la lógica es demasiado compleja para una sola sentencia, la herramienta es bloquear la fila al leerla con `SELECT ... FOR UPDATE`:

```sql
BEGIN;
SELECT id, saldo FROM cuentas WHERE id = 1 ORDER BY id FOR UPDATE;
-- => 1 | 40.00
COMMIT;
```

`FOR UPDATE` dice: «voy a modificar esta fila; las demás transacciones que quieran también bloquearla o modificarla, esperen a mi `COMMIT`». Con dos conexiones, la segunda que ejecute el mismo `SELECT ... FOR UPDATE` se queda esperando hasta que la primera termina. Como el comprobador de este libro usa una sola conexión, no puede mostrar la espera: la comprobé a mano con dos sesiones. Lo que sí muestra el ejemplo es la sintaxis y el valor leído. El porqué de la espera (qué bloquea exactamente y cuándo se libera) está en el capítulo 18 de *Bases de datos relacionales por dentro*.

## Restricciones diferidas

Las restricciones se comprueban al ejecutar cada sentencia. Eso a veces molesta. Pensemos en una lista de prioridades con `orden` único, en la que quieres invertir el orden de tres filas con un solo `UPDATE`:

```sql
CREATE TABLE prioridades_rigidas (
    id int PRIMARY KEY,
    orden int NOT NULL UNIQUE
);
INSERT INTO prioridades_rigidas VALUES (1, 1), (2, 2), (3, 3);
-- error: SQLSTATE 23505
UPDATE prioridades_rigidas SET orden = 4 - orden;
```

PostgreSQL comprueba la unicidad fila a fila. Cuando pone la fila 1 a `orden = 3`, la fila 3 todavía tiene `orden = 3`, y falla. La solución es declarar la restricción como diferible, para que se compruebe al `COMMIT`:

```sql
CREATE TABLE prioridades (
    id int PRIMARY KEY,
    orden int NOT NULL,
    UNIQUE (orden) DEFERRABLE INITIALLY DEFERRED
);
INSERT INTO prioridades VALUES (1, 1), (2, 2), (3, 3);

BEGIN;
UPDATE prioridades SET orden = 4 - orden;
COMMIT;

SELECT id, orden FROM prioridades ORDER BY id;
-- => 1 | 3
-- => 2 | 2
-- => 3 | 1
```

`DEFERRABLE INITIALLY DEFERRED` sirve para `UNIQUE`, `PRIMARY KEY`, `EXCLUDE` y las claves foráneas. No sirve para `NOT NULL` ni para `CHECK`: esas se comprueban siempre sentencia a sentencia. Es un detalle que conviene recordar al diseñar, porque no puedes diferir un `CHECK` para «arreglarlo luego en la misma transacción».

## Transaccional, también el DDL

En PostgreSQL, las sentencias de definición (`CREATE TABLE`, `ALTER TABLE`, `DROP`) son transaccionales, igual que los `INSERT`. Otros motores hacen un `COMMIT` implícito al crear una tabla. Aquí, si la transacción se deshace, el cambio de esquema desaparece:

```sql
BEGIN;
CREATE TABLE temporal (x int);
ROLLBACK;
-- error: SQLSTATE 42P01
SELECT x FROM temporal;
```

Esto permite migraciones que son «todo o nada» y, sobre todo, que un fallo a mitad de un script de migración no deje la base a medio camino. Ojo: no todo es transaccional. Algunas operaciones, como crear un índice con `CONCURRENTLY`, no pueden ir dentro de un bloque `BEGIN`; el cambio de esquema sin parada se trata en *Bases de datos relacionales por dentro*.

## Transacciones de solo lectura y niveles

Una transacción puede declararse de solo lectura. Sirve para informes que no deben tocar nada, y para que un error de programación no escriba por accidente:

```sql
BEGIN READ ONLY;
-- error: SQLSTATE 25006
INSERT INTO cuentas VALUES (3, 'Cy', 0);
ROLLBACK;
```

El nivel de aislamiento (lo que una transacción puede ver de las demás mientras corre) tiene un valor por defecto que puedes consultar. En PostgreSQL es *read committed*: cada sentencia ve los datos confirmados en el momento en que empieza.

```sql
SHOW default_transaction_isolation;
-- => read committed
```

Qué significa exactamente *read committed*, cuándo una lectura repetida da otro resultado y cuándo conviene *repeatable read* o *serializable* es materia de los capítulos 16 a 18 de *Bases de datos relacionales por dentro*. Aquí basta con saber que el valor existe y que cambiarlo por transacción se hace con `BEGIN ISOLATION LEVEL …`.

## Resumen

- Sin `BEGIN`, cada sentencia es una transacción; para agrupar varias, delimítalas con `BEGIN` y `COMMIT`.
- Si una sentencia falla dentro de una transacción, esta queda abortada y todo lo siguiente falla con `25P02` hasta `ROLLBACK`.
- `SAVEPOINT` y `ROLLBACK TO SAVEPOINT` deshacen solo una parte, para decisiones concretas dentro de una operación.
- Leer un valor, calcularlo en el programa y escribirlo produce actualizaciones perdidas. Es mejor hacer la aritmética en el `UPDATE` con la condición en el `WHERE` y usar `RETURNING`.
- `SELECT ... FOR UPDATE` bloquea las filas leídas hasta el `COMMIT`; el detalle del bloqueo está en *Bases de datos relacionales por dentro*.
- `UNIQUE`, `PRIMARY KEY`, `EXCLUDE` y las claves foráneas se pueden diferir; `NOT NULL` y `CHECK` no.
- El DDL de PostgreSQL es transaccional: un `CREATE` deshecho no deja rastro.
- El nivel por defecto en PostgreSQL es *read committed*.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Explica qué pasa con la transferencia si el segundo `UPDATE` falla</summary>

Sin `BEGIN` y `COMMIT`, el primer `UPDATE` se confirmaría solo: Ana perdería 30 € y Bea no los recibiría. Dentro de una transacción, el fallo del segundo `UPDATE` deja la transacción abortada, y el `ROLLBACK` deshace también el primero. El dinero no se pierde porque la unidad de trabajo es la transacción, no la sentencia.

</details>

<details class="ej" markdown="1">
<summary>2. Reescribe un retiro «leer y luego escribir» como una sola sentencia</summary>

El retiro de 20 € de la cuenta 2 (que tiene 80 €) quedaría así:

```sql
UPDATE cuentas SET saldo = saldo - 20
WHERE id = 2 AND saldo >= 20
RETURNING saldo;
```

La resta y la comprobación del saldo ocurren en la misma sentencia, sobre la fila ya bloqueada por el motor. Si el `WHERE` no encuentra fila, la sentencia no devuelve nada y la aplicación sabe que el retiro no se hizo. La condición viaja con la resta, así que no hay ventana entre comprobar y escribir.

</details>

<details class="ej" markdown="1">
<summary>3. ¿Por qué `SAVEPOINT` no sirve para deshacer un `COMMIT` anterior?</summary>

Un `SAVEPOINT` es un punto dentro de la transacción en curso. Una vez que `COMMIT` termina, la transacción ya no existe y sus cambios están confirmados; no hay savepoint al que volver. Si necesitas deshacer algo confirmado, tienes que escribir una operación compensatoria (un `UPDATE` que devuelva el dinero, con su propio registro), no un `ROLLBACK`. Por eso las operaciones de dinero suelen ser registros de movimientos que se añaden, no filas que se modifican.

</details>
