# *Template literal types*

Una parte enorme de cualquier aplicación son **cadenas con estructura**: rutas como `"/users/:id"`, claves de configuración como `"db.pool.max"`, eventos como `"onChange"`, clases de CSS como `"btn-primary"`, nombres de columnas en `snake_case` que el frontend quiere en `camelCase`. Para el compilador clásico todas eran `string`, y cualquier errata se descubría en ejecución.

Desde la 4.1, TypeScript puede **calcular con cadenas en el nivel de tipos**: construirlas con la misma sintaxis de las plantillas de JavaScript, transformarlas con `Uppercase` o `Capitalize`, y desmontarlas con `infer`. Al terminar este capítulo sabrás cómo combina el *checker* las uniones dentro de una plantilla (y dónde está el límite que da TS2590), cómo empareja un patrón con `infer`, cómo se implementan los intrínsecos y en qué se diferencian la 6 y la 7, y escribirás un `get(obj, "a.b.c")` con la ruta y el resultado tipados. Usaremos el ayudante `Igual` del capítulo 6.

## Plantillas en el nivel de tipos

Un *template literal type* se escribe como una plantilla de JavaScript (capítulo 3 de *JavaScript por dentro*), pero entre los `${}` van **tipos**, no valores:

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

type Version = 2;
type Prefijo = `/api/v${Version}`;
ok<Igual<Prefijo, "/api/v2">>();

type Medida = `${number}px`;
const ancho: Medida = "12.5px";
const alto: Medida = "doce px"; // error: TS2322
const raro: Medida = "0x1Fpx";

type Id = `usr_${string}`;
function cargar(id: Id) {
  return id.slice(4);
}
console.log(cargar("usr_42")); // => 42
cargar("42"); // error: TS2345
```

Con literales dentro (`2`), el resultado es otro literal: `"/api/v2"`. Con tipos amplios (`number`, `string`, `bigint`, `boolean`…) el resultado es un **patrón**: `` `${number}px` `` es el conjunto de cadenas que terminan en `px` y cuyo principio es un número. El *checker* comprueba la pertenencia de verdad: para `${number}`, la función `isValidNumberString` (así se llama en la 6) acepta un texto si no está vacío y `+texto` es un número finito. Por eso `"12.5px"` vale y `"doce px"` no, pero también vale `"0x1Fpx"`: el patrón dice «lo que JavaScript convierte en número», no «lo que un humano llamaría número».

Estos patrones son útiles para **identificadores con prefijo** (`usr_…`, `ord_…`, como los de Stripe) que no quieres mezclar: es una forma ligera de los tipos nominales del capítulo 5, aunque solo protege los literales que escribes en el código; un `string` que llega del servidor no encaja en `Id` sin validarlo antes (capítulo 20).

## El producto cartesiano

Cuando dentro de la plantilla hay **uniones**, el resultado es la unión de todas las combinaciones:

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

type Variante = "primario" | "secundario";
type Tam = "s" | "m" | "l";
type Clase = `btn-${Variante}-${Tam}`;

ok<Igual<Clase, "btn-primario-s" | "btn-primario-m" | "btn-primario-l" | "btn-secundario-s" | "btn-secundario-m" | "btn-secundario-l">>();

type Digito = "0" | "1" | "2" | "3" | "4" | "5" | "6" | "7" | "8" | "9";
type Pin = `${Digito}${Digito}${Digito}${Digito}`;
const pin: Pin = "0420";
type Codigo = `${Digito}${Digito}${Digito}${Digito}${Digito}`; // error: TS2590
```

Es la distributividad del capítulo 14 llevada a cadenas: `getTemplateLiteralType` (en la 6 y en la 7) busca el primer miembro que sea una unión, aplica la plantilla a cada uno de sus miembros y repite. Dos variantes y tres tamaños dan seis clases; cuatro dígitos dan 10.000 cadenas, y el *checker* crea un tipo literal para cada una.

Cinco dígitos serían 100.000, y ahí el *checker* se niega: «Expression produces a union type that is too complex to represent» (TS2590). Antes de construir el producto, llama a `checkCrossProductUnion`, que multiplica los tamaños de las uniones y falla si el resultado es **100.000 o más**. La comprobación es idéntica en las dos versiones: `if (size >= 100000)` en `checker.ts` de la 6 y `if size >= 100_000` en `internal/checker/checker.go` de la 7. Es un **detalle de implementación** (el manual no da la cifra), pensado para que el compilador no se quede sin memoria; el capítulo 16 cuenta los demás límites de este tipo.

La consecuencia práctica: los *template literal types* sirven para conjuntos pequeños y cerrados (variantes de un componente, eventos, prefijos), o para patrones abiertos con `${string}` y `${number}`, que no se expanden. Para «cualquier código postal de cinco dígitos» usa `` `${number}` `` y valida en ejecución.

## Los intrínsecos: `Uppercase`, `Lowercase`, `Capitalize` y `Uncapitalize`

Para transformar cadenas, la librería estándar declara cuatro tipos con una palabra que no verás en ningún otro sitio:

```typescript
type Uppercase<S extends string> = intrinsic;
type Lowercase<S extends string> = intrinsic;
type Capitalize<S extends string> = intrinsic;
type Uncapitalize<S extends string> = intrinsic;
```

`intrinsic` significa «esto lo implementa el compilador»: no hay forma de escribir `Uppercase` con tipos condicionales, porque habría que listar cada letra de Unicode. Cuando el *checker* encuentra uno con un literal, llama a `applyStringMapping`, que en la 6 es literalmente `str.toUpperCase()` de JavaScript, y en la 7 una función de Go (`stringutil.ToUpperJS`) escrita para dar el mismo resultado que JavaScript:

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

ok<Igual<Uppercase<"straße">, "STRASSE">>();
ok<Igual<Capitalize<"ñandú">, "Ñandú">>();
ok<Igual<Uncapitalize<"HTTPError">, "hTTPError">>();
ok<Igual<Uppercase<"a" | "b">, "A" | "B">>();
ok<Igual<Capitalize<`id_${string}`>, `Id_${string}`>>();

const grito: Uppercase<string> = "HOLA";
const susurro: Uppercase<string> = "hola"; // error: TS2322
console.log("straße".toUpperCase()); // => STRASSE
```

Fíjate en que `"ß"` se convierte en `"SS"`, igual que en ejecución: el tipo calcula lo mismo que el método. Con una unión, el intrínseco se distribuye. Con un patrón como `` `id_${string}` ``, transforma la parte literal y deja el hueco. Y con `string` a secas, `Uppercase<string>` no se queda en `string`: es un tipo propio, «cadenas que no cambian al pasarlas a mayúsculas», que el *checker* comprueba aplicando la transformación al literal y viendo si sale igual.

Hay una diferencia real entre las versiones con caracteres fuera del plano básico de Unicode (los que en UTF-16 ocupan dos unidades, como los emojis o el alfabeto Deseret). La 6 hace `str.charAt(0).toUpperCase()`, que solo ve la primera unidad UTF-16; la 7 decodifica el carácter completo. En mis pruebas con 6.0.3 y 7.0.2:

```typescript
type A = Capitalize<"𐐨abc">;
// TypeScript 7.0: "𐐀abc"   (el carácter completo pasa a mayúscula)
// TypeScript 6.0: "𐐨abc"   (charAt(0) es medio carácter: no cambia)

type B<S> = S extends `${infer Primero}${infer Resto}` ? [Primero, Resto] : never;
type C = B<"𐐨b">;
// TypeScript 7.0: ["𐐨", "b"]
// TypeScript 6.0: ["\uD801", "\uDC28b"]   (parte el par sustituto)
```

Lo dejo sin comprobar porque las dos versiones dan resultados distintos. Es un caso raro, pero ilustra algo general: la 7 es una reimplementación, y los rincones que dependían de cómo JavaScript representa las cadenas (UTF-16) han tenido que rehacerse en Go, que usa UTF-8. El equipo los ha alineado en casi todo; aquí la 7 da el resultado que probablemente esperabas.

## Desmontar cadenas con `infer`

La operación inversa a construir es **desmontar**: con `infer` dentro de una plantilla (capítulo 14) puedes capturar trozos de una cadena. Para escribir patrones que funcionen hay que saber **cómo empareja** el *checker*:

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

type Partir<S> = S extends `${infer A}.${infer B}` ? [A, B] : never;
ok<Igual<Partir<"a.b.c">, ["a", "b.c"]>>();
ok<Igual<Partir<".b">, ["", "b"]>>();
ok<Igual<Partir<"abc">, never>>();

type Caracteres<S> = S extends `${infer A}${infer B}` ? [A, B] : never;
ok<Igual<Caracteres<"abc">, ["a", "bc"]>>();

type Separar<S extends string, D extends string> = S extends `${infer A}${D}${infer B}` ? [A, ...Separar<B, D>] : [S];
ok<Igual<Separar<"users/42/posts", "/">, ["users", "42", "posts"]>>();

type Recortar<S extends string> = S extends ` ${infer R}` ? Recortar<R> : S extends `${infer R} ` ? Recortar<R> : S;
ok<Igual<Recortar<"  hola  ">, "hola">>();

type Camel<S extends string> = S extends `${infer A}_${infer B}` ? `${A}${Camel<Capitalize<B>>}` : S;
ok<Igual<Camel<"created_at_utc">, "createdAtUtc">>();
```

Las reglas, que salen del código de `inferFromLiteralPartsToTemplateLiteral` en las dos versiones:

- El *checker* recorre el texto de izquierda a derecha. Cada `infer` seguido de un texto fijo (el `.` de `Partir`) captura **lo mínimo**: hasta la **primera** aparición de ese texto. Por eso `"a.b.c"` se parte en `"a"` y `"b.c"`, no en `"a.b"` y `"c"`.
- El **último** `infer` se queda con **todo lo que sobra**.
- Dos `infer` **seguidos**, sin texto entre ellos, hacen que el primero capture **un solo carácter** (una unidad UTF-16 en la 6, un carácter completo en la 7). Es la forma de recorrer una cadena letra a letra.
- Un `infer` puede capturar la cadena vacía (`".b"` da `["", "b"]`). Si el texto fijo no aparece, no encaja.

Con estas reglas y recursión salen las utilidades típicas: `Separar` (un `split` en tipos), `Recortar` (un `trim`) y `Camel`, que convierte los nombres en `snake_case` de una API de FastAPI y Pydantic al `camelCase` del frontend. Para hacerlo también en ejecución tendrás que escribir la función equivalente: el tipo solo describe el resultado.

## Claves remapeadas con plantillas

Juntando plantillas, intrínsecos y el remapeo con `as` de los *mapped types* (capítulo 13) obtienes uno de los patrones más usados: derivar nombres de **manejadores de eventos** o de *setters* a partir de las claves de un modelo.

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

type Formulario = { nombre: string; edad: number; acepta: boolean };

type Manejadores<T> = { [K in keyof T & string as `on${Capitalize<K>}Change`]: (valor: T[K]) => void };
ok<Igual<keyof Manejadores<Formulario>, "onNombreChange" | "onEdadChange" | "onAceptaChange">>();

type Evento = `${keyof Formulario & string}:cambiado`;
ok<Igual<Evento, "nombre:cambiado" | "edad:cambiado" | "acepta:cambiado">>();

function crearManejadores<T extends object>(registro: string[]): Manejadores<T> {
  return new Proxy({}, {
    get: (_, clave) => (valor: unknown) => registro.push(`${String(clave)}=${String(valor)}`),
  }) as Manejadores<T>;
}

const log: string[] = [];
const m = crearManejadores<Formulario>(log);
m.onEdadChange(31);
m.onAceptaChange(true);
console.log(log); // => [ 'onEdadChange=31', 'onAceptaChange=true' ]
m.onEdadChange("31"); // error: TS2345
m.onEdadChnage(31); // error: TS2551
```

El `Proxy` (capítulo 11 de *JavaScript por dentro*) acepta cualquier clave en ejecución; el tipo `Manejadores<Formulario>` es lo que pone orden: solo deja llamar a manejadores que existen y con el tipo de valor que corresponde. Para la errata, el *checker* incluso sugiere el nombre correcto (TS2551, «Property 'onEdadChnage' does not exist on type 'Manejadores<Formulario>'. Did you mean 'onEdadChange'?»). Es lo mismo que hacen las librerías de formularios y de estado de React para tipar `register("email")` o `setNombre`: el capítulo 21 vuelve sobre ello.

## Rutas de objeto anidadas: `get(obj, "a.b.c")`

El ejemplo que reúne todo el capítulo: una función `get` que lee una propiedad anidada a partir de una ruta con puntos, como `lodash.get`, pero en la que el compilador conoce las rutas válidas **y** el tipo del resultado. Es lo que querrías para leer una configuración o los mensajes de traducción de una aplicación.

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

type Rutas<T> = T extends readonly unknown[]
  ? never
  : T extends object
    ? { [K in keyof T & string]: K | `${K}.${Rutas<T[K]>}` }[keyof T & string]
    : never;

type ValorEn<T, P extends string> = P extends `${infer K}.${infer Resto}`
  ? K extends keyof T ? ValorEn<T[K], Resto> : never
  : P extends keyof T ? T[P] : never;

const config = {
  db: { host: "localhost", puerto: 5432, pool: { min: 1, max: 10 } },
  debug: false,
};
type Config = typeof config;

ok<Igual<Rutas<Config>, "db" | "db.host" | "db.puerto" | "db.pool" | "db.pool.min" | "db.pool.max" | "debug">>();
ok<Igual<ValorEn<Config, "db.pool">, { min: number; max: number }>>();

function get<T, P extends Rutas<T>>(obj: T, ruta: P): ValorEn<T, P> {
  let actual: unknown = obj;
  for (const parte of ruta.split(".")) actual = (actual as Record<string, unknown>)[parte];
  return actual as ValorEn<T, P>;
}

const max = get(config, "db.pool.max");
ok<Igual<typeof max, number>>();
console.log(max + 1); // => 11
get(config, "db.pool.maxx"); // error: TS2345
```

Cómo funciona cada pieza:

- **`Rutas<T>`** es un *mapped type* que, para cada clave `K`, produce `K` o `` `${K}.${…}` `` con las rutas del valor, y luego se indexa con `[keyof T & string]` para quedarse con la unión (el patrón de `ClavesDeTipo` del capítulo 14). La recursión se corta en los valores que no son objetos (dan `never`, y `` `db.host.${never}` `` es `never`: una plantilla con `never` dentro se vacía) y en los arrays, para no generar rutas con `length` o `push`.
- **`ValorEn<T, P>`** desmonta la ruta con `infer`: el primer segmento hasta el punto (la regla de «lo mínimo») y el resto, y baja un nivel por cada punto.
- **`get`** tiene dos genéricos: `P` se infiere del literal que pasas, y su restricción `Rutas<T>` hace que una errata sea un error (TS2345) con la lista de rutas válidas en el mensaje. El retorno vuelve a necesitar un `as`, porque `ValorEn<T, P>` es un condicional aplazado dentro de la función (capítulo 14).

Hay un detalle visible en ese mensaje de error que cambia entre versiones: el **orden** de la unión. La 7 imprime `"db" | "db.host" | "db.pool" | "db.pool.max" | …`, ordenado, y la 6 en el orden en que creó los tipos (`"db" | "debug" | "db.host" | …`). En la 6 el orden de una unión depende del identificador interno de cada tipo, que depende del orden en que el *checker* los fue creando; en la 7, que comprueba ficheros en paralelo con varios *checkers* (capítulo 2), los mensajes tienen que ser deterministas, y en mis pruebas las uniones de literales salen ordenadas. No dependas del orden de una unión.

Este `Rutas<T>` tiene un coste. Con una configuración grande y profunda, la unión de rutas crece con cada nivel, y el *checker* repite el trabajo en cada llamada. Con objetos de cientos de claves o muy anidados puedes encontrarte con TS2589 o con un editor lento; el capítulo 16 enseña a medirlo y a limitar la profundidad.

## Comparación con Python

Python tiene `Literal["admin", "editor"]` para conjuntos cerrados de cadenas, pero no tiene plantillas ni operaciones sobre literales en el sistema de tipos: no puedes expresar «cadenas que empiezan por `usr_`» ni derivar `onNombreChange` de `nombre`. Lo más cercano es `LiteralString` (PEP 675, Python 3.11), que distingue cadenas escritas en el código de las que vienen de fuera para evitar inyecciones SQL, una idea distinta. Las transformaciones de nombres (`snake_case` a `camelCase`) se hacen en ejecución, por ejemplo con el `alias_generator` de Pydantic (libro *SQLAlchemy y Pydantic*, capítulo 6).

## Resumen

- `` `prefijo-${T}` `` construye cadenas en el nivel de tipos: con literales da literales; con `string` o `number` da **patrones** que el *checker* comprueba (`` `${number}px` ``).
- Con uniones dentro, el resultado es el **producto cartesiano**. `checkCrossProductUnion` corta en **100.000** combinaciones con TS2590, con la misma cifra en la 6 y en la 7 (detalle de implementación).
- `Uppercase`, `Lowercase`, `Capitalize` y `Uncapitalize` son **intrínsecos**: los implementa el compilador con la semántica de `toUpperCase` de JavaScript. Con caracteres fuera del plano básico, la 6 y la 7 difieren.
- `infer` dentro de una plantilla **empareja de izquierda a derecha**: cada hueco seguido de texto captura hasta la primera aparición; el último se lleva el resto; dos huecos seguidos capturan un carácter.
- Con recursión salen `split`, `trim` o `camelCase` en tipos; con remapeo de claves, nombres como `onNombreChange`.
- `Rutas<T>` y `ValorEn<T, P>` permiten un `get(obj, "a.b.c")` tipado, a cambio de coste en el *checker*.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Qué da <code>Partir&lt;"v1.2.3"&gt;</code> con <code>type Partir&lt;S&gt; = S extends &#96;${infer A}.${infer B}.${infer C}&#96; ? [A, B, C] : never</code>? ¿Y con <code>"v1..3"</code>?</summary>

El *checker* busca la primera aparición de cada texto fijo, de izquierda a derecha: `A` captura hasta el primer punto (`"v1"`), `B` hasta el siguiente (`"2"`) y `C`, el último, se lleva el resto (`"3"`). Con `"v1..3"`, el segundo punto está justo después del primero, así que `B` captura la cadena vacía.

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

type Partir<S> = S extends `${infer A}.${infer B}.${infer C}` ? [A, B, C] : never;
ok<Igual<Partir<"v1.2.3">, ["v1", "2", "3"]>>();
ok<Igual<Partir<"v1..3">, ["v1", "", "3"]>>();
ok<Igual<Partir<"1.2.3.4">, ["1", "2", "3.4"]>>();
```

Si necesitas que cada parte no esté vacía o sea un número, añade restricciones (``infer B extends `${number}` ``) o una comprobación posterior.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe <code>SnakeACamel&lt;T&gt;</code>, que convierta las claves de un objeto de <code>snake_case</code> a <code>camelCase</code>, y la función <code>aCamel</code> que lo haga en ejecución.</summary>

Es un *mapped type* con remapeo de claves que aplica el `Camel` de la sección de `infer`. En ejecución hay que hacer la misma transformación con una expresión regular; el `as` del final es inevitable, porque `Object.fromEntries` devuelve `{ [k: string]: T }`.

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

type Camel<S extends string> = S extends `${infer A}_${infer B}` ? `${A}${Camel<Capitalize<B>>}` : S;
type SnakeACamel<T> = { [K in keyof T as K extends string ? Camel<K> : K]: T[K] };

function aCamel<T extends Record<string, unknown>>(obj: T): SnakeACamel<T> {
  const entradas = Object.entries(obj).map(([k, v]) => [k.replace(/_(\w)/g, (_, c: string) => c.toUpperCase()), v]);
  return Object.fromEntries(entradas) as SnakeACamel<T>;
}

const fila = { user_id: 7, created_at: "2026-11-30", is_admin: false };
const u = aCamel(fila);
ok<Igual<typeof u, { userId: number; createdAt: string; isAdmin: boolean }>>();
console.log(u.createdAt); // => 2026-11-30
```

Fíjate en que el tipo y la función tienen que coincidir y nada lo garantiza: si la expresión regular tratara distinto un caso (`__doble`), el tipo mentiría. Por eso conviene probar las dos cosas juntas, como aquí.
</details>

<details class="ej" markdown="1">
<summary>3. Tu equipo tipa las claves de traducción (<code>t("pedido.estado.enviado")</code>) con un <code>Rutas&lt;typeof mensajes&gt;</code> sobre un JSON de 3.000 claves, y el editor se ha vuelto lento. ¿Qué opciones tienes?</summary>

El coste está en recalcular una unión de miles de cadenas (y compararla) en cada llamada a `t`. Opciones, de menor a mayor cambio:

- **Calcular la unión una vez** con un alias exportado (`export type ClaveMensaje = Rutas<typeof mensajes>`) y usarlo como tipo del parámetro, en lugar de un genérico `P extends Rutas<T>` que el *checker* instancia por llamada.
- **Limitar la profundidad** de `Rutas` con un contador (un parámetro de tupla que crece en cada nivel, capítulo 16) o cortar en las hojas que sabes que son cadenas.
- **Generar el tipo** con un *script* en el *build* (una unión literal escrita en un `.d.ts`), de forma que el *checker* no la calcule: es lo que hacen varias librerías de i18n.

```ts
const mensajes = { pedido: { estado: { enviado: "Enviado", pendiente: "Pendiente" } }, saludo: "Hola" } as const;

type Hojas<T> = { [K in keyof T & string]: T[K] extends string ? K : `${K}.${Hojas<T[K]>}` }[keyof T & string];
export type ClaveMensaje = Hojas<typeof mensajes>;

function t(clave: ClaveMensaje): string {
  return clave.split(".").reduce<any>((o, k) => o[k], mensajes);
}
console.log(t("pedido.estado.enviado")); // => Enviado
t("pedido.estado"); // error: TS2345
```

`Hojas` solo genera las rutas que acaban en un texto (no `"pedido"` ni `"pedido.estado"`), que son las únicas válidas para `t`, y además produce una unión más pequeña. Medir antes y después con `--extendedDiagnostics` (capítulo 16) te dirá cuál de las opciones compensa.
</details>
