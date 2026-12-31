# Vistas, funciones y disparadores

Hay tres formas de meter lógica dentro de la base de datos: una vista da nombre a una consulta, una función guarda un trozo de cálculo, y un disparador (*trigger*) hace algo automáticamente cuando cambian las filas. Las tres ahorran código repetido y las tres tienen la misma trampa: lo que escondes sigue ejecutándose, pero ya no se ve donde lo lees. El `SELECT` que parece leer una tabla puede estar calculando otra cosa; el `INSERT` que parece insertar una fila puede estar escribiendo también en otra tabla.

En este capítulo vas a ver qué es realmente una vista (y cuándo se puede escribir a través de ella), cómo escribir funciones mínimas en SQL y en PL/pgSQL, y cómo funciona un disparador con su *auditoría*. Al final, la regla que decide si todo esto merece la pena: la lógica que debe cumplirse siempre (integridad, auditoría) va en la base de datos; la lógica de negocio que cambia a menudo, en la aplicación. El diseño de restricciones, que es la forma más segura de meter reglas, está en el capítulo 12.

Los ejemplos de este capítulo usan la tabla `productos` de una cafetería. Todo corre en el esquema del capítulo, así que puedes copiarlos en `psql` tal cual.

## Vistas: una consulta con nombre

Una vista es una consulta guardada con un nombre. Cuando la usas en un `FROM`, PostgreSQL no lee una tabla llamada así: sustituye la vista por su definición y planifica la consulta resultante como si la hubieras escrito tú. Por eso una vista no es una copia de datos ni tiene coste de lectura propio.

```sql
CREATE TABLE productos (
    id int PRIMARY KEY,
    nombre text NOT NULL,
    precio numeric(10,2) NOT NULL CHECK (precio >= 0),
    activo boolean NOT NULL DEFAULT true
);
INSERT INTO productos VALUES
    (1, 'Café', 1.50, true),
    (2, 'Tostada', 2.20, true),
    (3, 'Zumo', 2.80, false);

CREATE VIEW productos_activos AS
    SELECT id, nombre, precio FROM productos WHERE activo;

SELECT id, nombre FROM productos_activos ORDER BY id;
-- => 1 | Café
-- => 2 | Tostada
```

La vista esconde la columna `activo` y el filtro. Eso es útil, pero también es lo que la hace peligrosa: quien lee `productos_activos` no sabe que hay un `WHERE` debajo a menos que lo mire. Si mañana cambias la definición de la vista, cambia todo lo que la usa, sin que nadie tenga que tocar su código.

### Vistas que también escriben

Una vista es **automáticamente actualizable** si cumple reglas estrictas: una sola tabla en el `FROM`, sin `GROUP BY`, sin `DISTINCT`, sin `LIMIT`, sin agregados, sin uniones ni funciones que devuelvan conjuntos en la lista de columnas. La vista de arriba cumple esas reglas, así que se puede insertar a través de ella. Lo que no está claro es qué pasa con una fila que no cumple el filtro de la vista: insertarla sin más la haría desaparecer de la vista justo después. `WITH CHECK OPTION` evita eso:

```sql
CREATE VIEW productos_activos_seguros AS
    SELECT id, nombre, precio, activo
    FROM productos
    WHERE activo
    WITH CHECK OPTION;

-- error: SQLSTATE 44000
INSERT INTO productos_activos_seguros VALUES (4, 'Bollo', 1.10, false);

INSERT INTO productos_activos_seguros VALUES (4, 'Bollo', 1.10, true);
SELECT count(*) FROM productos ORDER BY 1;
-- => 4
```

El primer `INSERT` se rechaza con `44000` (violación de `WITH CHECK OPTION`). Sin esa cláusula, habría entrado en la tabla y no se habría visto en la vista: un error silencioso. La documentación de `CREATE VIEW` añade que la opción `CASCADED` (la de por defecto) comprueba también las vistas de las que depende la tuya.

Para la seguridad hay otra opción a tener presente: `WITH (security_invoker = true)`. Por defecto, una vista accede a sus tablas con los permisos de **quien la creó**, no de quien la consulta. Eso permite dar acceso a datos filtrados sin dar acceso a la tabla, pero también puede abrir más de lo que pretendías si el dueño tiene permisos amplios. La documentación de la versión actual lo describe entre las opciones de `CREATE VIEW` (con las versiones de 15 a 19 cubiertas por esa página). No lo probé con roles en este libro, porque el comprobador usa un único usuario; si tus vistas dan acceso a datos sensibles, revisa los permisos con roles reales.

### Vistas materializadas: una foto guardada

Una vista materializada guarda el resultado de su consulta en disco. Es rápida de leer y no se actualiza sola: se refresca a mano con `REFRESH`.

```sql
CREATE MATERIALIZED VIEW precio_medio AS
    SELECT round(avg(precio), 2) AS media FROM productos;

SELECT media FROM precio_medio ORDER BY 1;
-- => 1.90

UPDATE productos SET precio = 5.00 WHERE id = 1;
SELECT media FROM precio_medio ORDER BY 1;
-- => 1.90

REFRESH MATERIALIZED VIEW precio_medio;
SELECT media FROM precio_medio ORDER BY 1;
-- => 2.78
```

Entre el `UPDATE` y el `REFRESH`, la vista sigue diciendo 1,90, aunque la tabla ya dice otra cosa. Es lo que se espera de una foto, pero es la fuente de errores más común con vistas materializadas: alguien consulta el resumen y no sabe de cuándo es. Si el refresco tarda y no debe bloquear las lecturas, `REFRESH MATERIALIZED VIEW CONCURRENTLY` lo hace sin bloqueo, a cambio de exigir un índice único sobre la vista.

## Funciones en SQL

Una función agrupa un cálculo con nombre. La versión más simple está escrita solo en SQL y tiene el cuerpo entre `$$`, para no tener que escapar las comillas simples:

```sql
CREATE FUNCTION importe_con_iva(precio numeric, tipo numeric DEFAULT 0.21)
RETURNS numeric
LANGUAGE sql
IMMUTABLE
AS $$
    SELECT round(precio * (1 + tipo), 2)
$$;

SELECT id, importe_con_iva(precio) FROM productos WHERE id <= 2 ORDER BY id;
-- => 1 | 6.05
-- => 2 | 2.66
```

La etiqueta `IMMUTABLE` promete algo al planificador: que con los mismos argumentos siempre devuelve lo mismo, sin leer tablas. Con esa promesa, PostgreSQL puede evaluarla una vez y reutilizar el resultado, o usarla en un índice. Es una promesa que el motor **no comprueba**: si una función marcada como `IMMUTABLE` lee una tabla que cambia, devolverá valores antiguos sin avisar. Usa `STABLE` si lee datos (dentro de una misma sentencia no cambia) y `VOLATILE` si además escribe o usa algo como `random()`, que es el valor por defecto.

Ojo con el redondeo: `round` sobre `numeric` redondea la mitad alejándose de cero (por ejemplo, 1,815 pasa a 1,82), mientras que sobre `double precision` redondea hacia el par. El capítulo 17 vuelve sobre esto.

## Funciones en PL/pgSQL

Cuando hace falta lógica (condiciones, variables, errores propios), se usa PL/pgSQL. Su aspecto es el de un bloque con `BEGIN`, `IF` y `END`, y se escribe igual que en otros lenguajes de procedimientos:

```sql
CREATE FUNCTION exigir_activo(p_id int)
RETURNS void
LANGUAGE plpgsql
AS $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM productos WHERE id = p_id AND activo) THEN
        RAISE EXCEPTION 'el producto % no está activo', p_id
            USING ERRCODE = 'invalid_parameter_value';
    END IF;
END;
$$;

-- error: SQLSTATE 22023
SELECT exigir_activo(3);
```

`RAISE EXCEPTION` lanza un error con el código que tú elijas. Aquí usa `22023` (*invalid_parameter_value*), que es el nombre de condición que PostgreSQL define para parámetros incorrectos. Sin `USING ERRCODE`, el error sería `P0001`. Dar un código estándar importa: la aplicación puede reaccionar al código, no al texto del mensaje, que cambia con el idioma y con las versiones.

## Disparadores: código que se ejecuta solo

Un disparador ejecuta una función cuando una fila se inserta, se modifica o se borra. El caso típico es la auditoría: queremos saber cada vez que cambia un precio, sin confiar en que todo el código de la aplicación se acuerde de registrarlo.

```sql
CREATE TABLE auditoria (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    tabla text NOT NULL,
    operacion text NOT NULL,
    id_fila int NOT NULL,
    precio_antes numeric(10,2),
    precio_despues numeric(10,2)
);

CREATE FUNCTION auditar_precio()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    INSERT INTO auditoria (tabla, operacion, id_fila, precio_antes, precio_despues)
    VALUES ('productos', TG_OP, NEW.id, OLD.precio, NEW.precio);
    RETURN NULL;  -- en un disparador AFTER el valor devuelto no se usa
END;
$$;

CREATE TRIGGER productos_auditar
    AFTER UPDATE OF precio ON productos
    FOR EACH ROW
    WHEN (OLD.precio IS DISTINCT FROM NEW.precio)
    EXECUTE FUNCTION auditar_precio();

UPDATE productos SET precio = 1.60 WHERE id = 1 RETURNING id, precio;
-- => 1 | 1.60

SELECT tabla, operacion, id_fila, precio_antes, precio_despues
FROM auditoria ORDER BY id;
-- => productos | UPDATE | 1 | 5.00 | 1.60
```

Hay que fijarse en varias cosas. `OLD` y `NEW` son la fila antes y después del cambio. La cláusula `WHEN` decide cuándo se llama (aquí, solo si el precio cambia de verdad; `IS DISTINCT FROM` trata bien los `NULL`). Y el `UPDATE` que lo dispara no sabe nada de la auditoría: su resultado es el mismo con o sin disparador. Ese es el valor del disparador y, a la vez, su riesgo: quien depura un `UPDATE` que tarda o que hace algo raro tiene que saber que hay un disparador en la tabla.

### Disparadores que cambian la fila

Un disparador `BEFORE` puede modificar la fila antes de que se escriba. Así que lo que devuelve `RETURNING` es lo que quedó guardado, no lo que enviaste:

```sql
CREATE FUNCTION normalizar_nombre()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    NEW.nombre := initcap(trim(NEW.nombre));
    RETURN NEW;
END;
$$;

CREATE TRIGGER productos_normalizar
    BEFORE INSERT OR UPDATE OF nombre ON productos
    FOR EACH ROW
    EXECUTE FUNCTION normalizar_nombre();

INSERT INTO productos (id, nombre, precio)
VALUES (5, '  bollo de mantequilla ', 2.00)
RETURNING nombre;
-- => Bollo De Mantequilla
```

El `INSERT` envió un nombre con espacios y en minúsculas; la fila que queda guardada tiene otro. Si el disparador devuelve `NULL` en vez de `NEW`, la fila no se escribe y la sentencia dice `INSERT 0 0`, sin error. Es un silencio que solo se nota leyendo el disparador.

### Un disparador se deshace con su transacción

Los disparadores forman parte de la transacción que los provoca. Si esta se deshace, también se deshacen las filas de auditoría que escribieron:

```sql
BEGIN;
UPDATE productos SET precio = 9.99 WHERE id = 2;
ROLLBACK;

SELECT count(*) FROM auditoria ORDER BY 1;
-- => 1
```

La auditoría solo registra lo que realmente se confirmó. Esto es una ventaja frente a registrar desde la aplicación: el registro no puede decir que algo cambió si no cambió. Lo que el disparador no puede hacer es registrar intentos fallidos, porque no existen como cambio. Si necesitas esa traza, va en otra tabla que la aplicación escribe en su propia transacción, y el capítulo 15 muestra cómo se deshace cada parte.

## Qué se gana y qué se esconde

Estas herramientas tienen un coste que se paga en legibilidad:

- **Vistas**: el `SELECT` no muestra el filtro ni las columnas ocultas. Documenta la vista donde la defines y evita vistas que apilan otras vistas, porque cada capa oculta más.
- **Funciones**: el planificador no optimiza el interior de una función PL/pgSQL junto con la consulta que la llama. Si la función se llama dentro de un `WHERE`, se ejecuta una vez por fila, y eso no se ve leyendo la consulta.
- **Disparadores**: un `INSERT` puede escribir en tres tablas. El código de la aplicación no lo dice. Y un disparador que llama a otra tabla con disparadores puede ser difícil de seguir.

La regla que sirve en la mayoría de los casos: pon en la base de datos lo que debe cumplirse siempre, sin excepciones (restricciones, auditoría, normalización mínima), y deja en la aplicación lo que cambia con el negocio. Un disparador que envía correos o llama a una API externa es una mala idea: si la transacción se deshace, el correo ya salió.

## Resumen

- Una vista es una consulta con nombre que se sustituye en el plan; no guarda datos. Es actualizable si es simple, y `WITH CHECK OPTION` evita que una escritura salga de la vista sin avisar.
- Una vista materializada guarda una foto que solo cambia con `REFRESH`.
- Las funciones SQL y PL/pgSQL agrupan cálculos. `IMMUTABLE`, `STABLE` y `VOLATILE` son promesas al planificador que el motor no comprueba.
- `RAISE EXCEPTION ... USING ERRCODE` lanza errores con código estándar, que la aplicación puede tratar.
- Un disparador `AFTER` registra cambios; un `BEFORE` puede modificar la fila que se escribe, y `RETURNING` muestra lo guardado.
- Los disparadores son parte de la transacción: si se deshace, se deshace su auditoría.
- Lo que la base de datos hace en silencio debe documentarse donde se usa.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Haz que `productos_activos` no deje cambiar `activo` a través de ella</summary>

Hay dos formas. La más directa es declarar la vista con `WITH CHECK OPTION` y un `WHERE activo`, como en `productos_activos_seguros`: así un `INSERT` o un `UPDATE` a través de la vista que deje la fila fuera del filtro falla con `44000`. Pero ojo: un `UPDATE` de `activo` a `false` sobre una fila que ya estaba en la vista sí sale del filtro, y `WITH CHECK OPTION` lo rechaza, que es lo que quieres. La otra forma es no exponer la columna `activo` en la vista. En ambos casos la regla vive en la base de datos y no depende de que cada consulta del código la recuerde.

</details>

<details class="ej" markdown="1">
<summary>2. ¿Qué pasa si `auditar_precio` falla?</summary>

Como el disparador es `AFTER` y se ejecuta dentro de la misma transacción que el `UPDATE`, si la inserción de la auditoría falla (por ejemplo, porque la tabla `auditoria` no existe), el error aborta la transacción entera y el `UPDATE` tampoco se confirma. Es lo que quieres en un registro de auditoría: no se cambia un precio sin dejar rastro. Si en cambio quisieras que el precio se cambiara aunque falle la auditoría, tendrías que capturar la excepción dentro de la función con un bloque `EXCEPTION`, y eso es una decisión de negocio que conviene escribir en voz alta.

</details>

<details class="ej" markdown="1">
<summary>3. ¿Por qué una función `IMMUTABLE` que lee `productos` puede dar resultados viejos?</summary>

Porque `IMMUTABLE` le dice al planificador que el resultado depende solo de los argumentos. Si la función lee `productos`, el planificador puede evaluarla una vez, guardar el resultado y reutilizarlo aunque la tabla haya cambiado, por ejemplo al usarla en un índice o en una consulta con muchas filas. PostgreSQL no comprueba esa promesa. La corrección es declararla `STABLE` (sin cambios dentro de una sentencia) o `VOLATILE` si escribe. Declarar `IMMUTABLE` una función que lee datos es mentir al motor, y el motor te cree.

</details>
