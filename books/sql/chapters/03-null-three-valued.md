# NULL y la lógica de tres valores

En el capítulo 1 viste que `NULL` no es un valor del dominio sino la marca de «no hay valor». Esa marca tiene una consecuencia que muerde a casi todo el mundo: en SQL, una condición no es verdadera o falsa, sino **verdadera, falsa o desconocida**. Con `NULL` en juego, la comparación `descuento = NULL` no da falso, da desconocido, y un `WHERE` solo deja pasar las filas que dan verdadero. Eso explica consultas que devuelven menos filas de las que deberían, `NOT IN` que devuelve cero filas cuando no debería, y conteos que no cuadran.

En este capítulo vas a ver las tablas de verdad de SQL con las tres lógicas, por qué `= NULL` nunca funciona, cómo comprobarlo con `IS NULL` y `IS DISTINCT FROM`, qué hacen las funciones de agregado con `NULL`, la trampa de `NOT IN` y cómo se ordenan los nulos. Cuando un ORM traduce «sin valor» a `NULL` en la base de datos, estas reglas son las que aplican detrás.

## Tres valores de verdad

PostgreSQL usa tres valores lógicos: `true`, `false` y `NULL` (desconocido). Las tablas de los operadores siguen una regla simple: si el resultado no depende del valor desconocido, es el resultado; si depende, es desconocido. Lo vemos en una sola fila, sin tablas:

```sql
SELECT
    (NULL::boolean OR true)  AS a,
    (NULL::boolean AND false) AS b,
    (NULL::boolean AND true)  AS c,
    (NOT NULL::boolean)       AS d ORDER BY 1;
-- => t | f | NULL | NULL
```

`NULL OR true` es verdadero porque da igual cuál sea el valor desconocido: con un `true` en el `OR`, el resultado es `true`. Lo mismo ocurre con `NULL AND false`, que es falso. En cambio, `NULL AND true` depende de lo que valiera el `NULL`, así que es desconocido. Y `NOT NULL` sigue siendo desconocido. Fíjate en que `NULL::boolean` lleva el cast explícito: un `NULL` suelto no tiene tipo, y PostgreSQL necesita saber qué es para resolver los operadores.

Esta lógica se usa de forma implícita en cada `WHERE`, cada `CASE` y cada `JOIN ... ON`. La cláusula `WHERE` deja pasar una fila **solo si la condición es verdadera**. Desconocido equivale a no pasar.

## Por qué `= NULL` no sirve

Comparar con `NULL` da desconocido, siempre, incluso `NULL = NULL`. Creemos una tabla de clientes con un descuento que a veces no está fijado:

```sql
CREATE TABLE clientes (
    id         integer PRIMARY KEY,
    nombre     text         NOT NULL,
    descuento  numeric(4,2)
);

INSERT INTO clientes (id, nombre, descuento) VALUES
    (1, 'Ana',   0.10),
    (2, 'Luis',  NULL),
    (3, 'Marta', 0.00),
    (4, 'Pedro', 0.15);

SELECT count(*) FROM clientes WHERE descuento = NULL ORDER BY 1;
-- => 0

SELECT id, descuento = NULL AS igual, descuento IS NULL AS es_nulo
FROM clientes
ORDER BY id;
-- => 1 | NULL | f
-- => 2 | NULL | t
-- => 3 | NULL | f
-- => 4 | NULL | f
```

La consulta con `= NULL` no encuentra a Luis, que es el único cuyo descuento es nulo, y tampoco encuentra a nadie más. El operador `=` nunca devuelve verdadero si uno de los lados es `NULL`. Lo que sí funciona es el predicado `IS NULL`, que sí es una prueba de verdadero o falso: es `t` cuando el valor es nulo y `f` cuando no lo es. Por eso la columna `es_nulo` tiene solo `t` y `f`, pero `igual` tiene `NULL` en todas las filas.

Las mismas reglas afectan a `<>`, `<` y `>`. Si la condición depende de un valor nulo, la fila desaparece del resultado sin avisar. Esto es importante: una consulta como `WHERE descuento > 0.05` olvida a Luis en silencio.

```sql
SELECT count(*) FROM clientes WHERE descuento > 0.05 ORDER BY 1;
-- => 2

SELECT count(*) FROM clientes WHERE descuento > 0.05 OR descuento <= 0.05 ORDER BY 1;
-- => 3
```

Las dos condiciones son complementarias en cualquier fila con valor, y la segunda cuenta tres clientes, no cuatro. Luis no cumple ninguna de las dos, porque ambas dan desconocido. Si necesitas que los nulos entren en la cuenta, tienes que decirlo explícitamente con `IS NULL` o con `COALESCE`.

## IS DISTINCT FROM: la comparación que sí trata los nulos

Para comparar dos valores que pueden ser nulos y que `NULL` cuente como un valor más (como en «distinto de 0,10, incluido el que no tiene descuento»), existe `IS DISTINCT FROM`. Es la versión de `<>` que devuelve siempre verdadero o falso:

```sql
SELECT id FROM clientes WHERE descuento IS DISTINCT FROM 0.10 ORDER BY id;
-- => 2
-- => 3
-- => 4

SELECT id FROM clientes WHERE descuento <> 0.10 ORDER BY id;
-- => 3
-- => 4
```

Con `<>`, Luis desaparece. Con `IS DISTINCT FROM`, aparece, porque un valor desconocido es distinto de 0,10. Su versión opuesta, `IS NOT DISTINCT FROM`, es la igualdad que trata dos nulos como iguales. Es la comparación que necesitas en un `JOIN` o un `WHERE` donde las dos columnas pueden estar vacías y quieres que coincidan.

## Las funciones de agregado y los nulos

Los agregados ignoran los nulos, pero no todos del mismo modo. `count(*)` cuenta filas, mientras que `count(columna)` cuenta solo los valores no nulos. `sum` y `avg` ignoran los nulos; si todos son nulos, devuelven `NULL`, no cero:

```sql
SELECT count(*) AS filas, count(descuento) AS con_descuento, sum(descuento) AS suma
FROM clientes ORDER BY 1;
-- => 4 | 3 | 0.25
```

La consecuencia práctica es que `avg(descuento)` calcula la media de los tres descuentos fijados, no la de los cuatro clientes. Si quieres que un nulo cuente como cero, tienes que decirlo: `avg(COALESCE(descuento, 0))` divide entre cuatro. Ninguna de las dos es «la correcta» en general; lo correcto depende de lo que signifique el nulo en tu dominio. Un descuento sin fijar y un descuento de cero no son lo mismo, y tratarlos como iguales cambia el resultado.

`COALESCE` devuelve el primer argumento no nulo. Es la forma habitual de poner un valor por defecto en una consulta, pero conviene recordar que aplica el valor por defecto **después** de haber decidido qué filas entran.

## La trampa de NOT IN

Aquí es donde más errores aparecen. Supón que quieres los clientes que no están bloqueados, y la lista de bloqueados viene de otra tabla que contiene un `NULL` (por ejemplo, un registro de bloqueo sin cliente identificado):

```sql
CREATE TABLE bloqueados (cliente_id integer);
INSERT INTO bloqueados VALUES (2), (NULL);

SELECT count(*) FROM clientes WHERE id NOT IN (SELECT cliente_id FROM bloqueados) ORDER BY 1;
-- => 0
```

Cero filas, aunque Ana, Marta y Pedro no están bloqueados. La razón: `id NOT IN (2, NULL)` equivale a `id <> 2 AND id <> NULL`. Para Ana, la primera parte es verdadera y la segunda es desconocida; el `AND` de verdadero con desconocido da desconocido, y el `WHERE` no deja pasar la fila. Un solo `NULL` en la subconsulta basta para vaciar el resultado.

La forma correcta de expresar «no existe en la lista» es `NOT EXISTS`, que nunca produce desconocido porque su resultado es siempre verdadero o falso:

```sql
SELECT count(*)
FROM clientes c
WHERE NOT EXISTS (SELECT 1 FROM bloqueados b WHERE b.cliente_id = c.id) ORDER BY 1;
-- => 3
```

El capítulo 5 compara `NOT EXISTS`, `NOT IN` y `LEFT JOIN ... IS NULL` en detalle. Lo que debes retener ya: `NOT IN` con una subconsulta que puede contener nulos no hace lo que parece.

## Nulos en la ordenación

`ORDER BY` también tiene su propia convención para los nulos. En PostgreSQL, en orden ascendente los nulos van **al final**, y en descendente, **al principio**. Puedes cambiarlo con `NULLS FIRST` o `NULLS LAST`:

```sql
SELECT id, descuento FROM clientes ORDER BY descuento, id;
-- => 3 | 0.00
-- => 1 | 0.10
-- => 4 | 0.15
-- => 2 | NULL

SELECT id, descuento FROM clientes ORDER BY descuento DESC NULLS FIRST, id;
-- => 2 | NULL
-- => 4 | 0.15
-- => 1 | 0.10
-- => 3 | 0.00
```

Como los nulos se agrupan, `DISTINCT` y `GROUP BY` también los tratan como un valor más: dos nulos forman un único grupo, aunque `=` diga que no son iguales.

## UNIQUE y los nulos

Una última trampa, que conecta con las claves del capítulo 1. En el estándar y por defecto en PostgreSQL, una restricción `UNIQUE` permite varios nulos, porque un nulo no es igual a otro nulo. Lo comprobamos con un correo electrónico opcional:

```sql
CREATE TABLE contactos (id integer PRIMARY KEY, email text UNIQUE);
INSERT INTO contactos VALUES (1, NULL), (2, NULL);
SELECT count(*) FROM contactos ORDER BY 1;
-- => 2
```

Si quieres que a lo sumo haya un nulo, lo declaras con `NULLS NOT DISTINCT`. Esta cláusula existe desde PostgreSQL 15 (según las notas de la versión 15 de la documentación), y en versiones anteriores no está disponible:

```sql
CREATE TABLE contactos_unicos (id integer PRIMARY KEY, email text UNIQUE NULLS NOT DISTINCT);
INSERT INTO contactos_unicos VALUES (1, NULL);
-- error: SQLSTATE 23505
INSERT INTO contactos_unicos VALUES (2, NULL);
```

## Resumen

- Las condiciones dan verdadero, falso o desconocido. Un `WHERE` solo deja pasar el verdadero.
- `= NULL`, `<> NULL` y `< NULL` son siempre desconocidos. Usa `IS NULL` e `IS NOT NULL`.
- `IS DISTINCT FROM` y `IS NOT DISTINCT FROM` comparan tratando el nulo como un valor.
- `count(*)` cuenta filas; `count(columna)` y `sum` ignoran nulos. `COALESCE` pone un valor por defecto, pero decide tú qué significa el nulo.
- `NOT IN` con una subconsulta que puede devolver `NULL` no devuelve filas. Usa `NOT EXISTS`.
- En `ORDER BY`, los nulos van al final en ascendente y al principio en descendente, salvo que indiques `NULLS FIRST` o `NULLS LAST`.
- Un `UNIQUE` admite varios nulos; `UNIQUE NULLS NOT DISTINCT` (desde PostgreSQL 15) lo impide.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Escribe la consulta que devuelve los clientes cuyo descuento no es 0,10, incluidos los que no tienen descuento. ¿Por qué <code>descuento &lt;&gt; 0.10</code> no basta?</summary>

```sql
SELECT id, nombre FROM clientes WHERE descuento IS DISTINCT FROM 0.10 ORDER BY id;
-- => 2 | Luis
-- => 3 | Marta
-- => 4 | Pedro
```

`<>` devuelve desconocido cuando uno de los lados es nulo, y el `WHERE` descarta esas filas. Luis, cuyo descuento no está fijado, desaparecería sin error. `IS DISTINCT FROM` trata el nulo como un valor distinto de 0,10, así que la fila entra. La regla general es que, si una columna puede ser nula y quieres que el nulo cuente en la comparación, tienes que usar `IS DISTINCT FROM`.
</details>

<details class="ej" markdown="1">
<summary>2. Un informe dice que el descuento medio de los clientes es 0,083 y otro dice 0,0625. Explica de dónde sale cada cifra con los datos de este capítulo, y cuál usarías para «descuento medio por cliente».</summary>

Los datos son Ana 0,10, Luis nulo, Marta 0,00 y Pedro 0,15. `avg(descuento)` ignora el nulo y divide entre tres: (0,10 + 0 + 0,15) / 3 = 0,0833. Si el informe usa `avg(COALESCE(descuento, 0))`, el nulo cuenta como cero y divide entre cuatro: 0,25 / 4 = 0,0625. Ninguno está mal calculado; responden a preguntas distintas. Para «descuento medio por cliente» hay que decidir si un cliente sin descuento fijado tiene descuento cero (entonces, con `COALESCE`) o no tiene dato (entonces, `avg` sin más). Lo importante es que la decisión quede escrita en la consulta, no implícita en el agregado.
</details>

<details class="ej" markdown="1">
<summary>3. Un listado de clientes que no están en la tabla <code>bloqueados</code> aparece vacío en producción, pero en desarrollo tiene filas. ¿Qué diferencia puede haber entre los dos entornos y cómo lo reescribes?</summary>

La diferencia casi seguro es que en producción la tabla `bloqueados` tiene algún `NULL` en `cliente_id` (un registro de bloqueo sin cliente identificado) y en desarrollo no. Con un solo `NULL` en la subconsulta, `NOT IN` devuelve desconocido para todas las filas que no coincidan, y el resultado es vacío. La reescritura es:

```sql
SELECT c.id, c.nombre
FROM clientes c
WHERE NOT EXISTS (SELECT 1 FROM bloqueados b WHERE b.cliente_id = c.id)
ORDER BY c.id;
```

`NOT EXISTS` no se ve afectado por los nulos de la subconsulta, porque la condición de correlación es verdadera o falsa para cada fila. Una alternativa equivalente es filtrar los nulos en la subconsulta (`WHERE cliente_id IS NOT NULL`), pero `NOT EXISTS` tiene la ventaja de no depender de que te acuerdes de hacerlo.
</details>
