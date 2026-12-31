# Qué es el modelo relacional

Usas SQL a diario, probablemente a través de un ORM que escribe las consultas por ti. Pero cada `SELECT` que ejecutas se apoya en una idea muy anterior al lenguaje: en 1970, Edgar F. Codd propuso guardar los datos como **relaciones** y consultarlas con operaciones matemáticas sobre conjuntos. SQL es la implementación más conocida de esa idea, y el lenguaje se parece a ella en casi todo, aunque no en todo. Si entiendes qué es una relación, sabes qué devuelve cada consulta, y sabrás también los puntos donde SQL se aparta del modelo, que son justo los que producen los resultados sorprendentes de los capítulos siguientes.

En este capítulo vas a ver las piezas del modelo (relación, tupla, atributo, dominio y clave) con tablas pequeñas, y a comprobar en PostgreSQL qué garantiza cada una. Todos los ejemplos se ejecutan en un esquema propio de este capítulo; el comprobador lo crea y lo borra al final.

## Una relación es un conjunto de tuplas

Una **relación** es una tabla con nombre: tiene un conjunto fijo de columnas y, en cada momento, un conjunto de filas. A cada fila se la llama **tupla** y a cada columna, **atributo**. Creemos una relación de clientes y metamos tres filas:

```sql
CREATE TABLE clientes (
    id     integer PRIMARY KEY,
    nombre text    NOT NULL,
    ciudad text
);

INSERT INTO clientes (id, nombre, ciudad) VALUES
    (1, 'Ana', 'Madrid'),
    (2, 'Luis', 'Sevilla'),
    (3, 'Marta', NULL);

SELECT id, nombre, ciudad FROM clientes ORDER BY id;
-- => 1 | Ana | Madrid
-- => 2 | Luis | Sevilla
-- => 3 | Marta | NULL
```

Fíjate en el `ORDER BY`. En el modelo relacional, una relación es un **conjunto**: no tiene orden. Las tuplas están ahí y punto. Por eso una consulta sin `ORDER BY` no promete ninguna secuencia de filas, aunque en la práctica muchas veces salgan en el orden en que se insertaron. Ese orden es una operación aparte que convierte el conjunto en una lista, y la hace `ORDER BY`. Volveremos a esto en el capítulo 2, cuando veamos en qué momento se aplica cada cláusula.

En la práctica, PostgreSQL devuelve las filas en el orden que le convenga al plan de ejecución, y puede cambiar entre dos ejecuciones de la misma consulta si cambian los datos o las estadísticas. Un programa que dependa del orden sin decirlo con `ORDER BY` tiene un fallo que aparece algún día, no hoy.

## Atributos y dominios

Cada atributo tiene un **dominio**: el conjunto de valores admisibles. En SQL, el dominio se expresa con el tipo de la columna. Puedes preguntarle al catálogo del sistema qué atributos tiene una tabla y de qué tipo son:

```sql
SELECT column_name, data_type, is_nullable
FROM information_schema.columns
WHERE table_schema = current_schema() AND table_name = 'clientes'
ORDER BY ordinal_position;
-- => id | integer | NO
-- => nombre | text | NO
-- => ciudad | text | YES
```

`information_schema` es la vista estándar del catálogo; PostgreSQL también tiene sus propias tablas de catálogo (`pg_class`, `pg_attribute`), más completas pero menos portables. La columna `is_nullable` ya anticipa un punto del capítulo 3: `ciudad` admite el valor especial `NULL`, que no es un valor del dominio sino la marca de «no hay valor». Por eso `Marta` aparece sin ciudad en la consulta anterior, sin que eso cuente como una ciudad más.

El número de atributos de una relación se llama **grado**, y el número de tuplas, **cardinalidad**. `clientes` tiene grado 3 y cardinalidad 3, y lo puedes comprobar con `count(*)`:

```sql
SELECT count(*) AS filas FROM clientes ORDER BY filas;
-- => 3
```

## Claves: lo que identifica una tupla

Una relación necesita una forma de distinguir una tupla de otra. Una **superclave** es un conjunto de atributos cuyos valores no se repiten entre filas. Una **clave candidata** es una superclave mínima: si le quitas un atributo, deja de ser superclave. La **clave primaria** es la clave candidata que eliges como identificador principal de la relación. En SQL se declaran con `PRIMARY KEY` y `UNIQUE`, y el motor las hace cumplir:

```sql
-- error: SQLSTATE 23505
INSERT INTO clientes (id, nombre, ciudad) VALUES (1, 'Otra Ana', 'Valencia');

ALTER TABLE clientes ADD CONSTRAINT clientes_nombre_key UNIQUE (nombre);

-- error: SQLSTATE 23505
INSERT INTO clientes (id, nombre, ciudad) VALUES (4, 'Ana', 'Valencia');

-- error: SQLSTATE 23502
INSERT INTO clientes (id, nombre, ciudad) VALUES (5, NULL, 'Bilbao');
```

Los tres errores son tres garantías distintas. El primero es la clave primaria: no puede haber dos clientes con `id` 1. El segundo es la clave candidata `nombre`, declarada con `UNIQUE` después: el motor la aplica igual, aunque no sea la primaria. El tercero es `NOT NULL`, que la columna `nombre` tiene por haberla declarado así: una fila sin nombre no es una tupla válida del dominio que hemos definido. Los códigos `23505` (violación de unicidad) y `23502` (violación de `NOT NULL`) son los que tendrás que reconocer al programar, porque es lo que devuelve la base de datos cuando una restricción se rompe.

Una clave primaria implica `NOT NULL`: una tupla sin identificador no se puede localizar. Y en PostgreSQL, cada `PRIMARY KEY` y cada `UNIQUE` se implementa con un índice (el B-tree del capítulo 6 de *Bases de datos relacionales por dentro*), así que declarar una clave también crea la estructura que la hace barata de comprobar.

## Las tablas de SQL no son conjuntos: los duplicados

Aquí SQL se aparta del modelo. Una tabla de SQL puede tener dos filas idénticas si no hay una clave que lo impida. Lo vemos con una tabla de etiquetas de artículos, sin clave:

```sql
CREATE TABLE etiquetas (articulo_id integer, etiqueta text);

INSERT INTO etiquetas VALUES (1, 'oferta'), (1, 'oferta'), (2, 'nuevo');

SELECT articulo_id, etiqueta FROM etiquetas ORDER BY articulo_id, etiqueta;
-- => 1 | oferta
-- => 1 | oferta
-- => 2 | nuevo

SELECT DISTINCT articulo_id, etiqueta FROM etiquetas ORDER BY articulo_id, etiqueta;
-- => 1 | oferta
-- => 2 | nuevo
```

¿Por qué lo permite SQL? Porque en la práctica una fila repetida puede ser un dato real: dos ventas idénticas en el mismo segundo, dos lecturas del mismo sensor. Forzar el conjunto en todas las tablas sería incómodo. El precio es que, si quieres el comportamiento de conjunto, tienes que pedirlo: con `DISTINCT` en la consulta, o con una clave en la tabla.

La clave es la forma de decirle a la base de datos «aquí no quiero duplicados». Si intentas añadirla a una tabla que ya los tiene, falla:

```sql
-- error: SQLSTATE 23505
ALTER TABLE etiquetas ADD PRIMARY KEY (articulo_id, etiqueta);
```

Observa que la clave es **compuesta**: el par (`articulo_id`, `etiqueta`) identifica la tupla, aunque ninguno de los dos atributos lo haga por separado. Una tabla así es la forma natural de representar una relación de muchos a muchos.

## Lo que devuelve una consulta también es una relación

La última pieza del modelo es la que hace potente a SQL: el resultado de una consulta es también una relación. Por eso puedes usar una consulta como si fuera una tabla, en una subconsulta:

```sql
SELECT count(*) AS articulos_distintos
FROM (SELECT DISTINCT articulo_id FROM etiquetas) AS t ORDER BY articulos_distintos;
-- => 2
```

La subconsulta produce una relación de una columna, `t` la trata como una tabla más y `count(*)` la cuenta. Esta propiedad se llama **clausura**: las operaciones entran y salen de relaciones, así que se pueden componer sin fin. Todo el resto del libro usa esta idea: un `JOIN` toma dos relaciones y produce una, una agregación toma una y produce otra, y una CTE (capítulo 11) le da nombre a un paso intermedio.

Si vienes de un ORM, este es el punto en el que la abstracción se rompe. Un ORM te devuelve objetos, pero detrás hay filas de relaciones, con sus duplicados, sus `NULL` y su falta de orden. La correspondencia entre objetos y tablas está en el capítulo 10 de *SQLAlchemy y Pydantic*, y aquí tienes el lado que el ORM no dibuja.

## Resumen

- Una relación es un conjunto de tuplas con atributos de un dominio. El orden de las filas no es parte del modelo: lo pone `ORDER BY`.
- Cada atributo tiene un tipo (su dominio) y puede admitir `NULL` o no. `NULL` es la marca de «sin valor», no un valor más.
- La clave primaria y `UNIQUE` identifican las tuplas. Se comprueban siempre y producen errores con SQLSTATE `23505`; `NOT NULL` da `23502`.
- Las tablas de SQL admiten duplicados si no hay clave. `DISTINCT` en la consulta o una clave en la tabla los eliminan.
- El resultado de una consulta es una relación, y por eso se puede usar como una tabla en una subconsulta.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. La tabla <code>etiquetas</code> no tiene clave y admite dos filas idénticas. ¿Qué pasaría en un sistema de pedidos si la tabla de líneas de pedido tampoco tuviera clave? Piensa en dos pedidos iguales.</summary>

Si dos líneas de pedido son idénticas (mismo pedido, mismo artículo, misma cantidad), SQL las guarda como dos filas, y nada le dice a la base de datos que una de ellas sobra. Eso puede ser correcto (dos unidades pedidas en dos líneas) o un error de la aplicación que reenvió la misma petición dos veces. La clave hace la diferencia explícita: si la clave es (`pedido_id`, `numero_linea`), la base de datos te obliga a numerar las líneas, y una repetición accidental da un error `23505` en lugar de un cargo duplicado. Sin clave, el dato es ambiguo; con clave, la regla está escrita en el esquema.
</details>

<details class="ej" markdown="1">
<summary>2. Diseña la tabla <code>matriculas</code> para que un alumno no esté dos veces en la misma asignatura y el mismo curso. ¿Qué clave usas y por qué no sirve una clave de una sola columna?</summary>

La clave es compuesta: (`alumno_id`, `asignatura_id`, `curso`). Una sola columna no sirve: `alumno_id` se repite porque el alumno tiene muchas asignaturas, y `asignatura_id` se repite porque una asignatura tiene muchos alumnos. Ninguna columna sola identifica una matrícula; la combinación de las tres, sí. Se escribe así:

```sql
CREATE TABLE matriculas (
    alumno_id      integer NOT NULL,
    asignatura_id  integer NOT NULL,
    curso          text    NOT NULL,
    PRIMARY KEY (alumno_id, asignatura_id, curso)
);
```

Una segunda inserción de la misma terna falla con `23505`. Fíjate en que la clave compuesta también crea un índice por el orden de sus columnas: las consultas que filtran por `alumno_id` lo usan, pero las que filtran solo por `curso` necesitan otro índice (capítulo 7 de *Bases de datos relacionales por dentro*).
</details>

<details class="ej" markdown="1">
<summary>3. Tu API devuelve pedidos con un número de pedido que cada tienda numera desde 1. ¿Es ese número una clave válida para la tabla de pedidos de todas las tiendas? Propón una clave.</summary>

No, salvo que sea solo una tienda. Dos tiendas tienen un pedido número 1, y la columna `numero` admite repetidos entre tiendas: no es superclave. Una clave válida es (`tienda_id`, `numero`), que identifica el pedido dentro del sistema completo. Si además quieres un identificador que no dependa de la tienda para enlazar desde otras tablas, puedes usar una clave sustituta (`id` autoincremental) y dejar la compuesta como clave candidata con `UNIQUE`. La decisión tiene consecuencias en las claves foráneas del capítulo 12.
</details>
