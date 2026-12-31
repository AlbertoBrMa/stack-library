# CTE recursivas

Hay preguntas que SQL no sabe responder con una sola consulta de tablas fijas: ¿quién depende de quién en todo el organigrama?, ¿qué piezas entran en un producto, aunque estén anidadas cinco niveles?, ¿a qué nodos se llega desde este otro en un grafo? La respuesta siempre tiene la misma forma: empezar por una fila y, a partir de ella, añadir filas que cuelgan de las anteriores, hasta que no quede ninguna que añadir. Eso es una **CTE recursiva**, y es la única manera que tiene SQL estándar de expresar un bucle sin salir del lenguaje.

En este capítulo vas a escribir CTE recursivas desde su definición, a leer su bucle paso a paso, a usarlas para recorrer jerarquías y grafos, a evitar que den vueltas para siempre (con `UNION`, con una columna de ruta y con la cláusula `CYCLE`) y a saber cuándo es mejor no usarlas. Las consultas se comprueban sobre un organigrama pequeño y un grafo de cuatro nodos, con datos escritos a mano para que cada resultado se pueda predecir antes de ejecutarlo.

## Una CTE es un nombre para una consulta

Una CTE (*common table expression*) es una consulta con nombre que se define con `WITH` y puede usarse después en la sentencia principal, como si fuera una tabla. Sirve para dar nombre a un paso intermedio y que la consulta se lea de arriba abajo:

```sql
CREATE TABLE empleados (
  id int PRIMARY KEY,
  nombre text NOT NULL,
  jefe_id int REFERENCES empleados (id)
);
INSERT INTO empleados VALUES
  (1, 'Marta', NULL),
  (2, 'Luis', 1),
  (3, 'Ana', 1),
  (4, 'Pablo', 2),
  (5, 'Sara', 2),
  (6, 'Iván', 3),
  (7, 'Lucía', 4);

WITH directos AS (
  SELECT id, nombre FROM empleados WHERE jefe_id = 1
)
SELECT nombre FROM directos ORDER BY nombre;
-- => Ana
-- => Luis
```

Una CTE no recursiva es solo una forma de escribir: desde PostgreSQL 12, si se usa una sola vez y no tiene efectos secundarios, el planificador la integra en la consulta principal, igual que una subconsulta. Con `MATERIALIZED` se le pide que calcule su resultado una sola vez y lo guarde, y con `NOT MATERIALIZED` que la integre aunque se use varias veces. Eso afecta al rendimiento, no al resultado, y es material del libro *Bases de datos relacionales por dentro*. Aquí lo que importa es el resultado.

Una CTE es **recursiva** cuando se refiere a sí misma. Esa es la única diferencia sintáctica: la palabra `RECURSIVE` después de `WITH` y una consulta en dos partes unidas por `UNION` o `UNION ALL`.

## La forma de una CTE recursiva

Toda CTE recursiva tiene dos partes:

1. El **término no recursivo**, la semilla: una consulta que no se refiere a la CTE y da las primeras filas.
2. El **término recursivo**, que sí se refiere a la CTE y produce filas nuevas a partir de las que ya hay.

```sql
WITH RECURSIVE numeros(n) AS (
  SELECT 1                       -- término no recursivo: la semilla
  UNION ALL
  SELECT n + 1 FROM numeros      -- término recursivo: se refiere a sí misma
  WHERE n < 5                    -- la condición que frena el bucle
)
SELECT n FROM numeros ORDER BY n;
-- => 1
-- => 2
-- => 3
-- => 4
-- => 5
```

Así se ejecuta, en orden. PostgreSQL mantiene una **tabla de trabajo** con las filas que se acaban de producir:

1. Ejecuta el término no recursivo y guarda sus filas en la tabla de trabajo y en el resultado.
2. Mientras la tabla de trabajo no esté vacía, ejecuta el término recursivo tomando como entrada *solo* las filas de la tabla de trabajo (no todas las acumuladas).
3. Las filas que produce pasan a ser la nueva tabla de trabajo, y se añaden al resultado.
4. Cuando una vuelta no produce filas, la tabla de trabajo está vacía y la consulta termina.

En el ejemplo, la vuelta 1 produce el 2 a partir del 1; la 2, el 3 a partir del 2; y así hasta el 5, donde `WHERE n < 5` no deja pasar ninguna fila y la tabla de trabajo se vacía. Esa última condición es la que **garantiza el final**. Si la quitas, el bucle no termina nunca: PostgreSQL seguirá generando números hasta que alguien cancele la consulta.

Fíjate en la última consecuencia del mecanismo: el término recursivo ve solo la vuelta anterior. Por eso una fila no puede "ver" a las que se generaron dos vueltas antes, y por eso el orden de las filas del resultado no está garantizado sin `ORDER BY`.

## Recorrer un organigrama

El caso típico son las jerarquías: un empleado tiene un jefe, que tiene otro jefe, y así hasta la dirección. Para bajar desde Marta por todo su equipo, la semilla es Marta y el paso recursivo es «los empleados cuyo jefe es alguien que ya tengo»:

```sql
WITH RECURSIVE equipo AS (
  SELECT id, nombre, 0 AS nivel, nombre::text AS ruta
  FROM empleados
  WHERE id = 1
  UNION ALL
  SELECT e.id, e.nombre, q.nivel + 1, q.ruta || ' > ' || e.nombre
  FROM empleados e
  JOIN equipo q ON e.jefe_id = q.id
)
SELECT nivel, nombre, ruta FROM equipo ORDER BY nivel, nombre;
-- => 0 | Marta | Marta
-- => 1 | Ana | Marta > Ana
-- => 1 | Luis | Marta > Luis
-- => 2 | Iván | Marta > Ana > Iván
-- => 2 | Pablo | Marta > Luis > Pablo
-- => 2 | Sara | Marta > Luis > Sara
-- => 3 | Lucía | Marta > Luis > Pablo > Lucía
```

Tres detalles que vale la pena copiar:

- La columna `nivel` se calcula en cada vuelta a partir de la anterior (`q.nivel + 1`). Así sabes a qué profundidad está cada fila sin tener que contarla después.
- La semilla fija el **tipo** de cada columna, y el término recursivo tiene que producir ese mismo tipo. Por eso `nombre::text` va en la semilla: así `ruta` es `text` desde el principio, y no depende de lo que el término recursivo devuelva en la primera vuelta.
- La ruta se construye concatenando. Es lo que después permitirá detectar ciclos, porque si conoces el camino que ya has recorrido, sabes si estás volviendo a un nodo visitado.

Si cambias `UNION ALL` por `UNION` en ese ejemplo, el resultado es el mismo, porque ninguna fila se repite. La diferencia aparece cuando puede haber filas repetidas, y ahí está el tema siguiente.

## UNION y UNION ALL en la recursión

En una CTE recursiva, `UNION` hace algo que `UNION ALL` no hace: descarta las filas que ya están en el resultado. La documentación lo dice de forma precisa: con `UNION` se descartan las filas del término recursivo que **duplican cualquier fila de resultado anterior**, no solo las repetidas de la misma vuelta. Eso convierte a `UNION` en un freno: si una vuelta vuelve a producir una fila que ya existe, esa fila no entra y, si no entra ninguna, el bucle termina.

Un grafo con un ciclo lo muestra. Tenemos cuatro nodos y las aristas `A → B`, `B → C`, `C → A` y `C → D`:

```sql
CREATE TABLE enlaces (
  origen text NOT NULL,
  destino text NOT NULL,
  PRIMARY KEY (origen, destino)
);
INSERT INTO enlaces VALUES
  ('A', 'B'), ('B', 'C'), ('C', 'A'), ('C', 'D');

WITH RECURSIVE alcance(nodo) AS (
  SELECT 'A'::text
  UNION
  SELECT e.destino
  FROM alcance a
  JOIN enlaces e ON e.origen = a.nodo
)
SELECT nodo FROM alcance ORDER BY nodo;
-- => A
-- => B
-- => C
-- => D
```

Desde `A` se llega a `B`, luego a `C`, luego de nuevo a `A`. Ese `A` ya está en el resultado, así que `UNION` lo descarta y la recursión termina. Con `UNION ALL` la misma consulta no termina: cada vuelta vuelve a producir `A`, `B`, `C` y `D`, y la tabla de trabajo nunca se vacía. Puedes comprobarlo cambiando la palabra clave y cancelando la consulta; no lo dejamos así en el libro porque el comprobador, con su límite de 30 segundos, daría error.

Hay una trampa que conviene conocer. `UNION` solo corta el ciclo si la fila entera se repite. En cuanto añades una columna que cambia en cada vuelta, como la profundidad o la ruta, las filas ya no son iguales y `UNION` deja de servir de freno:

```sql
WITH RECURSIVE alcance(nodo, nivel) AS (
  SELECT 'A'::text, 0
  UNION
  SELECT e.destino, a.nivel + 1
  FROM alcance a
  JOIN enlaces e ON e.origen = a.nodo
  WHERE a.nivel < 10
)
SELECT nivel, count(*) AS filas FROM alcance GROUP BY nivel ORDER BY nivel;
-- => 0 | 1
-- => 1 | 1
-- => 2 | 1
-- => 3 | 2
-- => 4 | 1
-- => 5 | 1
-- => 6 | 2
-- => 7 | 1
-- => 8 | 1
-- => 9 | 2
-- => 10 | 1
```

Aquí el `WHERE a.nivel < 10` es lo que frena el bucle, porque `UNION` ya no puede hacerlo: como `nivel` cambia en cada vuelta, cada fila es distinta de la anterior y nada se descarta. Sin ese límite, el ciclo daría vueltas para siempre. La salida muestra el patrón: en los niveles 3, 6 y 9 aparecen dos filas, `A` (que cierra el ciclo `A → B → C → A`) y `D` (que cuelga de `C`), y el ciclo se repite cada tres niveles. `UNION` sigue evitando que una misma pareja nodo-nivel aparezca dos veces, pero no puede cortar el crecimiento por sí solo.

La regla práctica es esta: **en un grafo, no confíes en `UNION` solo y no uses `UNION ALL` sin una forma de cortar el ciclo.**

## Cortar ciclos con una ruta

La solución clásica es guardar, en cada fila, el camino recorrido hasta ese nodo, y no extender una fila si el siguiente nodo ya está en el camino. Con un array de texto:

```sql
WITH RECURSIVE alcance(nodo, ruta) AS (
  SELECT 'A'::text, ARRAY['A']::text[]
  UNION ALL
  SELECT e.destino, a.ruta || e.destino::text
  FROM alcance a
  JOIN enlaces e ON e.origen = a.nodo
  WHERE NOT (e.destino = ANY (a.ruta))
)
SELECT nodo, array_to_string(ruta, ' > ') FROM alcance ORDER BY nodo;
-- => A | A
-- => B | A > B
-- => C | A > B > C
-- => D | A > B > C > D
```

Ahora `UNION ALL` sirve, porque la condición `WHERE NOT (e.destino = ANY (a.ruta))` impide que la recursión entre en un nodo que ya está en el camino. Las filas de `A` que vuelven por `C` no se generan. El resultado tiene una fila por nodo y, además, el camino por el que se llega a cada uno, que es información útil por sí misma (por ejemplo, para explicar por qué un permiso llega a un recurso).

Este patrón tiene un coste: la ruta crece con cada vuelta y ocupa memoria. Para grafos pequeños no importa; para un grafo grande, conviene reconsiderar el diseño.

## La cláusula CYCLE

Desde PostgreSQL 14, la sintaxis estándar `CYCLE` hace lo mismo con menos código. Le indicas la columna que identifica el nodo, el nombre de una columna booleana que marcará los ciclos y el nombre de la columna donde guardar la ruta:

```sql
WITH RECURSIVE alcance(nodo) AS (
  SELECT 'A'::text
  UNION ALL
  SELECT e.destino
  FROM alcance a
  JOIN enlaces e ON e.origen = a.nodo
)
CYCLE nodo SET es_ciclo USING ruta
SELECT nodo, es_ciclo FROM alcance ORDER BY nodo, es_ciclo;
-- => A | f
-- => A | t
-- => B | f
-- => C | f
-- => D | f
```

PostgreSQL añade la columna `ruta` (que no hemos seleccionado aquí) y, cuando una fila repite un nodo ya presente en su camino, la devuelve marcada con `es_ciclo = t` y no la amplía. Por eso aparece `A` dos veces: una vez como punto de partida (`f`) y otra al cerrar el ciclo (`t`). Si no quieres las filas del ciclo, filtra con `WHERE NOT es_ciclo` fuera de la CTE. La cláusula es, en esencia, la versión declarativa de la condición con `ANY` de la sección anterior.

Con la misma sintaxis hay una cláusula `SEARCH`, que controla el orden en que se devuelven las filas: `SEARCH DEPTH FIRST BY nodo SET orden` produce un orden de recorrido en profundidad, útil para imprimir un árbol con sangría sin depender de `ORDER BY` por nivel. Como con cualquier orden, hay que pedirlo explícitamente en la consulta exterior (`ORDER BY orden`).

## Cuándo no usar una CTE recursiva

Una CTE recursiva es la herramienta adecuada cuando el número de niveles **no se conoce de antemano**. Si sabes que una jerarquía tiene siempre tres niveles, dos joins son más claros y el planificador los trata mejor. Y si el recorrido crece sin control, por ejemplo sobre un grafo social con millones de aristas, la consulta puede tardar mucho o consumir mucha memoria; en ese caso, o bien se materializan los caminos en una tabla con un proceso aparte, o bien se usa la extensión de grafos de la base que corresponda. La decisión no es de sintaxis, es de volumen y de frecuencia.

## Resumen

- Una CTE recursiva tiene un término **no recursivo** (la semilla) y un término **recursivo** que se une a sí mismo con `UNION` o `UNION ALL`.
- PostgreSQL ejecuta la recursión como un bucle sobre una **tabla de trabajo** que contiene solo las filas de la vuelta anterior. La consulta termina cuando la tabla de trabajo queda vacía.
- Siempre hay que tener una condición que haga que la recursión se detenga (un límite de nivel, la ausencia de hijos, un nodo ya visitado).
- En grafos con ciclos, `UNION` corta la recursión solo si la fila entera se repite. Si la fila cambia en cada vuelta, necesitas una ruta (`ARRAY`) con `NOT ... = ANY(...)` o la cláusula `CYCLE` (PostgreSQL 14 y posteriores).
- La cláusula `SEARCH` (también desde la 14) controla el orden de las filas devueltas; sin `ORDER BY`, ese orden no está garantizado.
- Usa `numeric` para importes que se calculan en cada vuelta; `float` acumula errores de redondeo.
- No escribas la recursión para lo que es una agregación ni la dejes sin límite cuando el volumen puede crecer.

## Ejercicios

1. **Comprensión.** Sin ejecutarla, di qué devuelve esta consulta sobre la tabla `enlaces` de este capítulo y por qué:

   ```sql
   WITH RECURSIVE alcance(nodo) AS (
     SELECT 'B'::text
     UNION
     SELECT e.destino FROM alcance a JOIN enlaces e ON e.origen = a.nodo
   )
   SELECT nodo FROM alcance ORDER BY nodo;
   ```

   <details class="ej" markdown="1">
   <summary>Solución</summary>

   Devuelve `B`, `C`, `A` y `D`, cada uno una vez. Desde `B` se llega a `C`; desde `C`, a `A` y a `D`; desde `A`, a `B`, que ya está en el resultado y se descarta con `UNION`, así que la recursión termina. El `UNION` es lo que hace que el ciclo no se repita. La salida ordenada es `A`, `B`, `C`, `D`.

   ```sql
   WITH RECURSIVE alcance(nodo) AS (
     SELECT 'B'::text
     UNION
     SELECT e.destino FROM alcance a JOIN enlaces e ON e.origen = a.nodo
   )
   SELECT nodo FROM alcance ORDER BY nodo;
   -- => A
   -- => B
   -- => C
   -- => D
   ```

   </details>

2. **Práctico.** Escribe una consulta que devuelva, para Luis, todos sus subordinados con su nivel relativo a él (Luis, con nivel 0, es el punto de partida). Debe devolver a Luis, Pablo, Sara y Lucía.

   <details class="ej" markdown="1">
   <summary>Solución</summary>

   La semilla es Luis (`id = 2`) con nivel 0, y el paso recursivo baja por `jefe_id` como en el ejemplo del organigrama. Solo cambia el punto de partida.

   ```sql
   WITH RECURSIVE equipo AS (
     SELECT id, nombre, 0 AS nivel
     FROM empleados
     WHERE id = 2
     UNION ALL
     SELECT e.id, e.nombre, q.nivel + 1
     FROM empleados e
     JOIN equipo q ON e.jefe_id = q.id
   )
   SELECT nivel, nombre FROM equipo ORDER BY nivel, nombre;
   -- => 0 | Luis
   -- => 1 | Pablo
   -- => 1 | Sara
   -- => 2 | Lucía
   ```

   Lo importante es que el filtro inicial (`WHERE id = 2`) va en la semilla, no en la consulta exterior: así la recursión solo recorre la rama que interesa.

   </details>

3. **Caso real.** Una lista de materiales (BOM) es un grafo que se recorre hacia abajo: un producto tiene componentes, y cada componente, a su vez, tiene los suyos. Con la tabla siguiente, calcula cuántas unidades de cada pieza básica entran en un `kit` que contiene dos `mod`, donde cada `mod` lleva tres `tornillo` y un `cable`, y el `cable` lleva dos `tornillo`.

   ```sql
   CREATE TABLE composicion (
     padre text NOT NULL,
     hijo text NOT NULL,
     cantidad int NOT NULL CHECK (cantidad > 0),
     PRIMARY KEY (padre, hijo)
   );
   INSERT INTO composicion VALUES
     ('kit', 'mod', 2),
     ('mod', 'tornillo', 3),
     ('mod', 'cable', 1),
     ('cable', 'tornillo', 2);
   ```

   <details class="ej" markdown="1">
   <summary>Solución</summary>

   La semilla parte de `kit` con una unidad, así que sus hijos directos traen su `cantidad` tal cual (2 `mod`). Cada vuelta multiplica lo que trae el padre por la `cantidad` de cada hijo. Un `tornillo` aparece por dos caminos (directamente desde `mod`, con 2 × 3 = 6, y desde `cable`, con 2 × 1 × 2 = 4), así que el total sale de sumar las filas por pieza. Como `cable` tiene hijos, la consulta exterior solo deja las piezas que no son padre de nada.

   ```sql
   WITH RECURSIVE explosion(pieza, total) AS (
     SELECT hijo, cantidad
     FROM composicion
     WHERE padre = 'kit'
     UNION ALL
     SELECT c.hijo, e.total * c.cantidad
     FROM explosion e
     JOIN composicion c ON c.padre = e.pieza
   )
   SELECT pieza, sum(total) FROM explosion
   WHERE pieza NOT IN (SELECT padre FROM composicion)
   GROUP BY pieza ORDER BY pieza;
   -- => tornillo | 10
   ```

   El resultado es 10 tornillos: 6 directos desde los dos `mod` (2 × 3) y 4 a través de los 2 `cable` (2 × 1 × 2).

   </details>
