# jsonb: datos semiestructurados

Un evento de una tienda llega con campos que cambian de un tipo a otro: una compra tiene importe y etiquetas, una devolución tiene motivo, un clic no tiene nada de eso. Guardarlo todo en una columna `jsonb` parece la solución natural, y PostgreSQL lo permite con buena calidad: puedes consultar dentro del documento, indexarlo y modificarlo sin reescribir la aplicación. El problema es que `jsonb` hace que la base deje de vigilar la forma de los datos, y ese coste aparece meses después, cuando una clave cambia de nombre o un importe llega como texto.

En este capítulo vas a usar los operadores de `jsonb` para extraer, filtrar y modificar documentos; a distinguir los que devuelven `jsonb` de los que devuelven texto, porque confundirlos es la fuente de la mayoría de errores; a ver cómo un `NULL` de SQL y un `null` de JSON no son lo mismo; y a decidir cuándo conviene sacar un campo a una columna propia. Los ejemplos usan una tabla de eventos pequeña, con datos escritos a mano para que cada resultado se pueda predecir.

## Dos tipos JSON: json y jsonb

PostgreSQL tiene dos tipos para JSON. `json` guarda el texto tal cual lo recibió, con espacios, orden de claves y duplicados incluidos. `jsonb` lo guarda ya analizado, en un formato binario: elimina los espacios, no conserva el orden de las claves y, si una clave aparece dos veces, se queda con la última. El resultado se nota en cuanto lo imprimes:

```sql
SELECT '{"a":1,"a":2}'::json::text AS como_json, '{"a":1,"a":2}'::jsonb::text AS como_jsonb
ORDER BY 1;
-- => {"a":1,"a":2} | {"a": 2}
```

Casi siempre quieres `jsonb`: se puede indexar, comparar y modificar con operadores propios. `json` sirve cuando necesitas conservar el texto exacto, por ejemplo para firmar un documento o reenviarlo sin tocar. Si la entrada no es JSON válido, el error es `22P02`:

```sql
-- error: SQLSTATE 22P02
SELECT '{'::jsonb;
```

## Una tabla de eventos

Para todo el capítulo, la misma tabla. La columna `datos` es `jsonb` y tiene una restricción que dice lo mínimo que siempre es cierto: que el documento es un objeto y no un array ni un número.

```sql
CREATE TABLE eventos (
  id int PRIMARY KEY,
  datos jsonb NOT NULL CHECK (jsonb_typeof(datos) = 'object')
);

INSERT INTO eventos VALUES
  (1, '{"tipo": "compra", "importe": 25.5, "etiquetas": ["web", "oferta"], "cliente": {"id": 7}}'),
  (2, '{"tipo": "devolucion", "importe": 10, "etiquetas": ["tienda"]}'),
  (3, '{"tipo": "compra", "importe": null, "cliente": {"id": 9}}');
```

Esta restricción es una `CHECK` como las del capítulo 12, y se aplica a cada escritura. No valida el contenido de las claves: un documento con `"importe": "veinticinco"` pasa. Lo que `jsonb` no garantiza es la forma interna, y ese es el trabajo del diseño (más abajo lo verás).

## Extraer: `->` frente a `->>`

Hay cuatro operadores para sacar un valor, y los dos primeros son los que más se usan:

- `->` devuelve el valor como **`jsonb`**, así que sigue siendo JSON y puedes encadenarlo.
- `->>` devuelve el valor como **`text`**, listo para compararlo o convertirlo.
- `#>` y `#>>` hacen lo mismo con una ruta de claves, dada como array (`'{cliente,id}'`).

```sql
SELECT id, datos->>'tipo' AS tipo, datos->'cliente'->>'id' AS cliente
FROM eventos ORDER BY id;
-- => 1 | compra | 7
-- => 2 | devolucion | NULL
-- => 3 | compra | 9
```

En el evento 2 no hay `cliente`, así que el valor sale `NULL`. Eso es un `NULL` de SQL, y `->>` lo devuelve cuando la clave no existe. Pero también lo devuelve cuando la clave existe con valor JSON `null`, y ahí está la trampa del evento 3:

```sql
SELECT id, datos->'importe' AS como_jsonb, datos->>'importe' AS como_texto
FROM eventos WHERE id IN (1, 3) ORDER BY id;
-- => 1 | 25.5 | 25.5
-- => 3 | null | NULL
```

El evento 3 tiene `"importe": null`. Con `->` ves `null` como texto JSON, que es un valor distinto de la ausencia; con `->>` ves `NULL` de SQL, y ya no puedes distinguir "no hay importe" de "el importe es nulo". Si esa diferencia importa en tu aplicación, decídelo en el diseño, no en la consulta. Para comprobar si una clave existe, el operador `?` pregunta justo eso y no mira el valor:

```sql
SELECT id FROM eventos WHERE datos ? 'importe' ORDER BY id;
-- => 1
-- => 2
-- => 3
```

El evento 3 aparece, porque la clave existe aunque su valor sea `null`.

## Comparar y filtrar: `@>`

El operador de contención `@>` pregunta si el documento de la izquierda contiene al de la derecha, en el sentido de que todas las claves y valores del segundo aparecen en el primero. Es la forma natural de filtrar por "forma":

```sql
SELECT id FROM eventos WHERE datos @> '{"tipo": "compra"}' ORDER BY id;
-- => 1
-- => 3
```

Funciona también con arrays: `'["web"]'` está contenido en el array de etiquetas del evento 1, y `datos @> '{"etiquetas": ["web"]}'` lo encuentra. Para comprobar un elemento de un array, `?` sirve sobre el array directamente:

```sql
SELECT id FROM eventos WHERE datos->'etiquetas' ? 'oferta' ORDER BY id;
-- => 1
```

Para recorrer un array, `jsonb_array_elements_text` devuelve una fila por elemento, como texto. Es la forma de hacer un `JOIN` con los elementos de un documento:

```sql
SELECT e.id, t.etiqueta
FROM eventos e
CROSS JOIN LATERAL jsonb_array_elements_text(e.datos->'etiquetas') AS t(etiqueta)
ORDER BY e.id, t.etiqueta;
-- => 1 | oferta
-- => 1 | web
-- => 2 | tienda
```

El evento 3 no tiene etiquetas, así que `jsonb_array_elements_text` no le genera ninguna fila y no aparece. Es la misma sorpresa que con `CROSS JOIN` sobre una tabla vacía: si quieres que aparezca igualmente, `LEFT JOIN LATERAL ... ON true`. Lo de `LATERAL` está en el capítulo 6.

Para consultas más complejas, las rutas de SQL/JSON (`jsonb_path_exists`, `jsonb_path_query`) permiten expresiones como «algún elemento del array es `oferta`»:

```sql
SELECT id, jsonb_path_exists(datos, '$.etiquetas[*] ? (@ == "oferta")') AS tiene_oferta
FROM eventos ORDER BY id;
-- => 1 | t
-- => 2 | f
-- => 3 | f
```

## Modificar sin reescribir

Un valor `jsonb` no se modifica en su sitio: cada operación devuelve un documento nuevo, y la fila se actualiza con él. Por eso los operadores se usan dentro de un `UPDATE` o un `SELECT`, y el resultado tiene que volver a guardarse.

- `||` mezcla dos objetos, y las claves de la derecha ganan:
- `-` quita una clave de nivel superior;
- `#-` quita una ruta;
- `jsonb_set` cambia el valor de una ruta, y crea la clave si no existe.

```sql
SELECT
  '{"a": 1}'::jsonb || '{"a": 9, "b": 2}'::jsonb AS mezcla,
  '{"a": 1, "b": 2}'::jsonb - 'a' AS sin_a,
  '{"a": {"b": 1, "c": 2}}'::jsonb #- '{a,b}' AS sin_ab,
  jsonb_set('{"a": 1}'::jsonb, '{importe}', '30'::jsonb) AS con_importe
ORDER BY 1;
-- => {"a": 9, "b": 2} | {"b": 2} | {"a": {"c": 2}} | {"a": 1, "importe": 30}
```

Un `UPDATE` típico cambia una clave y deja el resto como estaba:

```sql
UPDATE eventos
SET datos = jsonb_set(datos, '{importe}', '30'::jsonb)
WHERE id = 2;
SELECT datos->>'importe' FROM eventos WHERE id = 2 ORDER BY id;
-- => 30
```

Fíjate en que el tipo del valor es `jsonb` (`'30'::jsonb`), no texto. Si escribes `'"30"'` guardas una cadena, y la consulta que suma importes deja de funcionar sin avisar.

## Números, orden y duplicados

`jsonb` trata los números por su valor, no por cómo se escriben: `'1'::jsonb = '1.0'::jsonb` es verdadero. Las claves se ordenan internamente por longitud y después por bytes, por eso al imprimirlo aparecen en un orden que no es el de la inserción. Y las claves duplicadas se resuelven con la última, como ya viste al principio. No dependas de ningún orden de claves en tu aplicación ni en tus consultas.

Los números se guardan internamente como `numeric`, así que no pierdes precisión al escribirlos. El riesgo está al leerlos: si conviertes a `float` (`::float8`) un importe con decimales, el resultado es aproximado. Para dinero, lee con `->>` y convierte siempre a `numeric`:

```sql
SELECT sum((datos->>'importe')::numeric) AS total
FROM eventos WHERE datos->>'tipo' = 'compra' ORDER BY total;
-- => 25.5
```

La suma ignora el evento 3, porque su importe es `NULL` de SQL, y `sum` descarta los nulos.

## Columnas generadas: sacar lo que más se consulta

Un documento que se consulta siempre por el mismo campo ya es una columna que se ha escondido dentro de un `jsonb`. PostgreSQL permite convertirla en una columna **generada**, que se calcula a partir del documento y se guarda como cualquier otra columna. Así puedes darle índice y tipo, sin cambiar la manera de escribir los datos:

```sql
CREATE TABLE eventos_v2 (
  id int PRIMARY KEY,
  datos jsonb NOT NULL,
  tipo text GENERATED ALWAYS AS (datos->>'tipo') STORED
);
CREATE INDEX ON eventos_v2 (tipo);
INSERT INTO eventos_v2 (id, datos) SELECT id, datos FROM eventos;
SELECT id, tipo FROM eventos_v2 WHERE tipo = 'compra' ORDER BY id;
-- => 1 | compra
-- => 3 | compra
```

Las columnas generadas se mantienen solas: cada `UPDATE` de `datos` recalcula `tipo`, y no hay forma de que queden desincronizadas. Es el punto medio entre el documento libre y la tabla rígida, y es el que recomiendo para los campos que aparecen en casi todas las consultas.

## Cuándo no usar jsonb

`jsonb` es útil cuando la forma de los datos cambia o no se conoce de antemano: metadatos de un proveedor externo, configuraciones por cliente, respuestas de una API que quieres conservar tal cual. Es mala idea para lo que en realidad es relacional. Tres razones concretas:

- **Las claves foráneas no llegan dentro del documento.** Si `cliente.id` apunta a una tabla `clientes`, una restricción `FOREIGN KEY` no puede verlo. Esa garantía se pierde, y el capítulo 12 mostró lo que vale.
- **Las restricciones son pobres.** Solo puedes expresar reglas sobre el documento completo con `CHECK`; no hay `UNIQUE` sobre una clave interna ni `NOT NULL` por campo, salvo con expresiones y con índices sobre ellas.
- **Cada cambio reescribe el documento.** Actualizar una clave crea un valor nuevo del documento y una versión nueva de la fila (capítulo 16 de *Bases de datos relacionales por dentro*). Con documentos grandes, eso cuesta, y el planificador no tiene estadísticas de lo que hay dentro del documento, salvo que crees índices sobre expresiones.

La regla que uso es esta: si un campo es una propiedad de la entidad, que siempre existe, que se consulta y que tiene un tipo claro, va a una columna. Si es un detalle variable de la entidad que se guarda y se devuelve tal cual, va a `jsonb`. Y si te encuentras consultando `jsonb` con `->>` y convirtiendo en cada consulta, es señal de que la columna debería existir.

## Resumen

- `json` conserva el texto tal cual; `jsonb` lo analiza, quita espacios, no conserva el orden de las claves y se queda con la última de las duplicadas. Casi siempre quieres `jsonb`.
- `->` devuelve `jsonb`; `->>` devuelve `text`. Un `null` de JSON se ve como `null` con `->` y como `NULL` de SQL con `->>`.
- `?` comprueba si existe una clave aunque su valor sea `null`; `@>` filtra por contención, también en arrays.
- `jsonb_array_elements_text` convierte un array en filas; con `CROSS JOIN LATERAL`, las filas sin array desaparecen.
- Modificar un `jsonb` es devolver un valor nuevo: `||`, `-`, `#-` y `jsonb_set`, y guardarlo con `UPDATE`.
- Convierte a `numeric` los importes que lees de un documento.
- Las columnas generadas (`GENERATED ALWAYS AS ... STORED`) sacan del documento los campos que más se consultan, con índice y tipo.
- No uses `jsonb` para datos relacionales: pierdes claves foráneas, restricciones por campo y estadísticas finas.

## Ejercicios

1. **Comprensión.** Sin ejecutar, predice el resultado de estas dos consultas sobre `eventos` y explica la diferencia:

   ```sql
   SELECT id FROM eventos WHERE datos->'importe' IS NULL ORDER BY id;
   SELECT id FROM eventos WHERE datos ? 'importe' ORDER BY id;
   ```

   <details class="ej" markdown="1">
   <summary>Solución</summary>

   `datos->'importe'` devuelve `jsonb`, que nunca es `NULL` de SQL cuando la clave existe. Para el evento 1 es `25.5`, para el 2 es `10` y para el 3 es el valor JSON `null`, que es un `jsonb` con contenido. Por eso `IS NULL` no encuentra ninguna fila, y la primera consulta no devuelve nada. La segunda, con `?`, devuelve los tres eventos porque las tres tienen la clave `importe`.

   ```sql
   SELECT id FROM eventos WHERE datos->'importe' IS NULL ORDER BY id;
   SELECT id FROM eventos WHERE datos ? 'importe' ORDER BY id;
   -- => 1
   -- => 2
   -- => 3
   ```

   La primera consulta no lleva anotación porque no devuelve filas. La lección es la de la sección de extraer: un `null` de JSON no es un `NULL` de SQL, y para saber si una clave existe conviene `?`, no comparar con `NULL`.

   </details>

2. **Práctico.** Escribe una consulta que devuelva, por cada etiqueta, cuántos eventos la tienen. Debe devolver `oferta | 1`, `tienda | 1` y `web | 1`, ordenadas por etiqueta.

   <details class="ej" markdown="1">
   <summary>Solución</summary>

   Se expande el array con `jsonb_array_elements_text` como en el capítulo, y después se agrupa por etiqueta. Como el evento 3 no tiene etiquetas, no entra en el recuento.

   ```sql
   SELECT t.etiqueta, count(*) AS eventos
   FROM eventos e
   CROSS JOIN LATERAL jsonb_array_elements_text(e.datos->'etiquetas') AS t(etiqueta)
   GROUP BY t.etiqueta
   ORDER BY t.etiqueta;
   -- => oferta | 1
   -- => tienda | 1
   -- => web | 1
   ```

   </details>

3. **Caso real.** Un proveedor envía el importe como texto en algunos eventos (`"importe": "12.40"`) y como número en otros. Escribe una consulta que sume los importes de las compras sin fallar con ninguno de los dos formatos. Usa esta fila adicional para probarla: `(4, '{"tipo": "compra", "importe": "12.40"}')`.

   <details class="ej" markdown="1">
   <summary>Solución</summary>

   El problema es que `datos->'importe'` puede ser un número o una cadena, y un cast directo a `numeric` falla con el texto entre comillas. Pero `->>` devuelve siempre texto, con o sin comillas en el documento, así que basta con leer con `->>` y convertir. El resultado es 25.5 + 12.40, es decir, 37.90.

   ```sql
   INSERT INTO eventos VALUES (4, '{"tipo": "compra", "importe": "12.40"}');
   SELECT sum((datos->>'importe')::numeric) AS total
   FROM eventos WHERE datos->>'tipo' = 'compra';
   -- => 37.90
   ```

   La solución es correcta para este caso, pero deja la conversión en cada consulta. Lo sensato es normalizar el formato en la escritura (con una restricción o en la aplicación), o sacar `importe` a una columna generada con `numeric`, que es lo que el capítulo propone para los campos que se consultan siempre.

   </details>
