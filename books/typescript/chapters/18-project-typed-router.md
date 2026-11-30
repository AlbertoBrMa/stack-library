# Proyecto: un router tipado

En este proyecto vas a construir, sin dependencias, un pequeño *router* HTTP cuyos tipos salen **del propio texto de la ruta**. Escribes `router.get("/users/:id/posts/:postId", (req) => …)` y, sin declarar nada más, `req.params` es `{ id: string; postId: string }`. Lo mismo para los parámetros opcionales (`:id?`), el comodín (`*`), la *query* declarada con un pequeño esquema y un generador de URLs que no te deja olvidar un parámetro. Es la idea que usan Hono, Elysia o el *router* de TanStack. Repasa los *template literal types* (capítulo 15), los *mapped types* con remapeo (capítulo 13), los condicionales con `infer` (capítulo 14) y `Simplify` (capítulo 17).

Al terminar entenderás cómo convierte el *checker* una cadena en un objeto, por qué hace falta aplanar las intersecciones para comparar tipos, y dónde se separan las dos mitades de un proyecto así: los tipos prometen, pero el código de ejecución tiene que cumplir esa promesa por su cuenta.

!!! nota "Cómo hacer este proyecto"
    Hazlo **sin IA**. Las pistas de cada etapa están plegadas; ábrelas solo si te atascas. La solución completa está al final. Trabaja en un `router.ts` junto a `pruebas.ts`. Las pruebas importan de `./router.ts` lo que exportas, así que empieza con un esqueleto que exporte todos los nombres (abajo tienes uno) y ve rellenándolo. Comprueba los tipos con `tsc --noEmit` (con la configuración para Node del capítulo 3) y ejecuta con Node un fichero que haga `console.log(comprobar())`.

## Qué vas a construir

```typescript
const router = crearRouter()
  .get("/users/:id/posts/:postId", (req) => `post ${req.params.postId} de ${req.params.id}`)
  .get("/docs/:seccion?", (req) => req.params.seccion ?? "índice")   // seccion?: string
  .get("/archivos/*", (req) => req.params["*"])                       // "a/b.txt"
  .get("/buscar", { query: { q: "string", pagina: "number?" } }, (req) =>
    `${req.query.q}, página ${req.query.pagina ?? 1}`)                // q: string; pagina?: number
  .post("/users", () => "creado");

router.manejar("GET", "/users/7/posts/3");  // { estado: 200, cuerpo: "post 3 de 7" }
router.manejar("GET", "/buscar?pagina=2");  // { estado: 400, error: "falta q" }
router.manejar("DELETE", "/users");         // { estado: 404 }

url("/users/:id/posts/:postId", { id: "7", postId: "3" }); // "/users/7/posts/3"
url("/users/:id");                                        // error de tipos: falta { id }
```

Un `req.params.postid` o un `url("/users/:id", { userId: "7" })` son errores de compilación, no un `undefined` en producción.

## Las dos mitades

Un *router* tipado son **dos programas que tienen que estar de acuerdo**:

- En el nivel de **tipos**, `ParamsDe<"/users/:id">` trocea la cadena con *template literal types* y fabrica `{ id: string }`. Esto ocurre en el *checker*, en tu editor, y desaparece al ejecutar.
- En **ejecución**, `manejar` trocea la URL real, la compara con el patrón y construye el objeto `params` de verdad.

Nada conecta automáticamente las dos mitades. Si el tipo dice que `:id?` es opcional pero tu código de ejecución exige el segmento, el compilador no se queja: es el mismo hueco entre tipos y realidad del capítulo 20, aquí dentro de tu propia librería. Por eso las pruebas comprueban las dos cosas: tsc falla si un tipo no es el esperado, y los `assert` fallan si la ejecución no cumple lo que el tipo promete.

## Las pruebas

Las pruebas de tipos no se pueden pasar como argumento a una función, como en el proyecto del capítulo 12 de *JavaScript por dentro*: los tipos no existen en ejecución. Así que `pruebas.ts` **importa** de `./router.ts` los tipos (`ParamsDe`, `QueryDe`) y las funciones (`crearRouter`, `url`) y los comprueba con el ayudante `Igual` del capítulo 6. Si un tipo no coincide, tsc da un error TS2344 en la línea de esa prueba; las comprobaciones de ejecución (`assert`) van por etapas y se paran en el primer fallo. Como Node borra los tipos sin comprobarlos, puedes ejecutar las pruebas de ejecución aunque las de tipos aún fallen.

```ts
// archivo: pruebas.ts
import assert from "node:assert/strict";
import { crearRouter, url, type ParamsDe, type QueryDe } from "./router.ts";

type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

export function comprobar(): string {
  // Etapa 1: ParamsDe (solo tipos)
  ok<Igual<ParamsDe<"/users/:id/posts/:postId">, { id: string; postId: string }>>();
  ok<Igual<ParamsDe<"/acerca">, {}>>();
  ok<Igual<ParamsDe<"/:a">, { a: string }>>();
  ok<Igual<{} extends ParamsDe<"/users/:id"> ? true : false, false>>();

  // Etapa 2: rutas con parámetros obligatorios
  const r = crearRouter()
    .get("/users/:id/posts/:postId", (req) => {
      ok<Igual<typeof req.params, { id: string; postId: string }>>();
      return `${req.params.id}-${req.params.postId}`;
    })
    .get("/users/:id", (req) => `usuario ${req.params.id}`)
    .post("/users", () => "creado");
  assert.deepEqual(r.manejar("GET", "/users/7/posts/3"), { estado: 200, cuerpo: "7-3" });
  assert.deepEqual(r.manejar("GET", "/users/7"), { estado: 200, cuerpo: "usuario 7" });
  assert.deepEqual(r.manejar("GET", "/users/7/"), { estado: 200, cuerpo: "usuario 7" }, "barra final");
  assert.deepEqual(r.manejar("GET", "/users/Ana%20Gil"), { estado: 200, cuerpo: "usuario Ana Gil" }, "decodifica");
  assert.deepEqual(r.manejar("GET", "/users"), { estado: 404 }, "faltan segmentos");
  assert.deepEqual(r.manejar("GET", "/users/7/posts/3/x"), { estado: 404 }, "sobran segmentos");
  assert.deepEqual(r.manejar("POST", "/users"), { estado: 200, cuerpo: "creado" });
  assert.deepEqual(r.manejar("POST", "/users/7"), { estado: 404 }, "el método cuenta");

  // Etapa 3: opcionales y comodín
  ok<Igual<ParamsDe<"/docs/:seccion?">, { seccion?: string }>>();
  ok<Igual<ParamsDe<"/archivos/*">, { "*": string }>>();
  const r3 = crearRouter()
    .get("/docs/:seccion?", (req) => req.params.seccion ?? "índice")
    .get("/archivos/*", (req) => req.params["*"]);
  assert.deepEqual(r3.manejar("GET", "/docs"), { estado: 200, cuerpo: "índice" });
  assert.deepEqual(r3.manejar("GET", "/docs/tipos"), { estado: 200, cuerpo: "tipos" });
  assert.deepEqual(r3.manejar("GET", "/archivos/a/b%20c.txt"), { estado: 200, cuerpo: "a/b c.txt" });
  assert.deepEqual(r3.manejar("GET", "/archivos"), { estado: 200, cuerpo: "" }, "comodín vacío");

  // Etapa 4: query con esquema
  ok<Igual<QueryDe<{ q: "string"; pagina: "number?"; todo: "boolean" }>, { q: string; pagina?: number; todo: boolean }>>();
  const r4 = crearRouter().get("/buscar", { query: { q: "string", pagina: "number?" } }, (req) => {
    ok<Igual<typeof req.query, { q: string; pagina?: number }>>();
    return [req.query.q, req.query.pagina];
  });
  assert.deepEqual(r4.manejar("GET", "/buscar?q=ts&pagina=3"), { estado: 200, cuerpo: ["ts", 3] });
  assert.deepEqual(r4.manejar("GET", "/buscar?q=ts"), { estado: 200, cuerpo: ["ts", undefined] });
  assert.deepEqual(r4.manejar("GET", "/buscar?pagina=3"), { estado: 400, error: "falta q" });
  assert.deepEqual(r4.manejar("GET", "/buscar?q=ts&pagina=dos"), { estado: 400, error: "pagina no es un número" });

  // Etapa 5: url tipado
  ok<Igual<Parameters<typeof url<"/users/:id">>[1], { id: string }>>();
  ok<Igual<Parameters<typeof url<"/acerca">>["length"], 1>>();
  assert.equal(url("/users/:id/posts/:postId", { id: "7", postId: "3" }), "/users/7/posts/3");
  assert.equal(url("/users/:id", { id: "Ana Gil" }), "/users/Ana%20Gil");
  assert.equal(url("/docs/:seccion?", {}), "/docs");
  assert.equal(url("/archivos/*", { "*": "a/b.txt" }), "/archivos/a/b.txt");
  assert.equal(url("/acerca"), "/acerca");
  return "todas las pruebas superadas";
}
```

Un esqueleto para empezar, que compila con errores solo en las pruebas de tipos:

```typescript
export type ParamsDe<P extends string> = unknown;
export type Esquema = Record<string, "string" | "number" | "boolean" | "string?" | "number?" | "boolean?">;
export type QueryDe<E extends Esquema> = unknown;
export interface Peticion<P, Q> { params: P; query: Q }
export type Respuesta = { estado: 200; cuerpo: unknown } | { estado: 400; error: string } | { estado: 404 };
export interface Router { /* get, post, manejar */ }
export function crearRouter(): Router { throw new Error("por hacer"); }
export function url<P extends string>(patron: P, ...args: unknown[]): string { throw new Error("por hacer"); }
```

## Etapa 1: `ParamsDe`, de la cadena al objeto

`ParamsDe<P>` recibe el patrón y devuelve un objeto con una propiedad `string` por cada segmento que empiece por `:`. Para `"/acerca"` es `{}`. Los segmentos opcionales y el comodín llegan en la etapa 3, pero conviene que tu diseño ya los prevea.

<details class="ej" markdown="1">
<summary>Pista: trocear y luego construir</summary>

Divide el problema en dos tipos. Primero, `Segmentos<P>`: una **unión** con los trozos entre barras, con recursión sobre `` `${infer A}/${infer B}` `` (capítulo 15). `Segmentos<"/users/:id">` es `"" | "users" | ":id"`. Después, un *mapped type* que recorre esa unión y se queda con los nombres: `` S extends `:${infer N}` ? N : never ``. Una unión de nombres se convierte en objeto con `{ [K in Nombres]: string }`. Es más sencillo que construir el objeto durante la recursión, como hace la versión ingenua con intersecciones encadenadas.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿por qué la prueba de <code>{}</code> con <code>extends</code>?</summary>

`ok<Igual<{} extends ParamsDe<"/users/:id"> ? true : false, false>>()` comprueba que el objeto vacío **no** es asignable a los parámetros: es decir, que `id` es obligatorio. Es la forma de escribir una prueba negativa sin que el fichero de pruebas tenga un error a propósito. Si tu `ParamsDe` devuelve `Record<string, string>`, esa prueba falla: un `Record` de claves `string` acepta `{}`.
</details>

## Etapa 2: `crearRouter`, `get`, `post` y `manejar`

`crearRouter()` devuelve un objeto con:

- `get(patron, manejador)` y `post(patron, manejador)`: registran una ruta y devuelven el propio *router*, para encadenar. El manejador recibe `req` con `params` (tipado con `ParamsDe<typeof patron>`) y `query` (de momento, `{}`), y devuelve lo que quiera.
- `manejar(metodo, url)`: busca la **primera** ruta registrada con ese método cuyo patrón encaje con el camino de la URL y devuelve `{ estado: 200, cuerpo }` con lo que devuelva su manejador, o `{ estado: 404 }`.

Un segmento literal debe coincidir exactamente; uno con `:` captura el trozo, decodificado con `decodeURIComponent`. Las barras finales o repetidas no cuentan, y una URL con más o menos segmentos que el patrón no encaja.

<details class="ej" markdown="1">
<summary>Pista: ¿cómo consigo que <code>P</code> sea el literal y no <code>string</code>?</summary>

Haz `get` genérica: `get<P extends string>(patron: P, manejador: (req: Peticion<ParamsDe<P>, {}>) => unknown): Router`. La restricción `extends string` hace que el *checker* infiera el **literal** `"/users/:id"` en lugar de ensancharlo a `string` (capítulo 11): un parámetro de tipo restringido a un primitivo conserva los literales. Y como `P` se infiere del primer argumento antes de tipar el *callback*, `req` recibe su tipo por tipado contextual (capítulo 6) sin que lo anotes.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿cómo tipo la implementación?</summary>

Separa la **interfaz pública** (`Router`, genérica y precisa) de la **implementación**, que guarda las rutas en un array con tipos amplios: el patrón ya troceado, el método y un manejador que recibe `Record<string, string>`. El *checker* no puede seguir el rastro de un `P` distinto por cada ruta guardada en el mismo array, y no hace falta: la promesa la hace la interfaz y la cumple el algoritmo de coincidencia. Esa frontera necesitará algún `as`; mantenlo en un solo sitio. Para leer el camino, `new URL(url, "http://local")` te da `pathname` y `searchParams` sin escribir tu propio *parser*.
</details>

## Etapa 3: opcionales y comodín

- `:nombre?` es opcional: en el tipo, `nombre?: string`; en ejecución, si falta el segmento, la propiedad no aparece.
- `*` (solo como último segmento) captura **el resto** del camino, con sus barras: `req.params["*"]` es `"a/b c.txt"`, y vale `""` si no queda nada.

<details class="ej" markdown="1">
<summary>Pista: dos <em>mapped types</em> y una intersección</summary>

Un *mapped type* no puede decidir por clave si poner `?`: el modificador va en la cabecera y se aplica a todas. Así que construye dos objetos, uno con las claves obligatorias y otro con las opcionales (`{ [K in Opcionales]?: string }`), e intersécalos. Y como `Igual` distingue `{ a: string } & { b?: string }` de `{ a: string; b?: string }` (capítulo 17), aplana el resultado con `Simplify`. Ojo con el orden de las condiciones: `":id?"` también encaja con `` `:${infer N}` `` (con `N = "id?"`), así que comprueba primero el caso con `?`.
</details>

## Etapa 4: *query* con esquema

`get` admite un segundo argumento opcional, `{ query: esquema }`, donde el esquema asocia cada clave con `"string"`, `"number"` o `"boolean"`, con `?` al final si es opcional. En los tipos, `req.query` es `QueryDe<typeof esquema>`; en ejecución, `manejar` lee la *query* de la URL, convierte cada valor y responde `{ estado: 400, error }` si falta uno obligatorio (`"falta q"`) o no se puede convertir (`"pagina no es un número"`). Un número es cualquier texto no vacío que `Number` no convierta en `NaN`; un booleano, `"true"` o `"false"`.

<details class="ej" markdown="1">
<summary>Pista: sobrecargas y literales</summary>

Declara `get` con **dos sobrecargas** en la interfaz (capítulo 9): una con `(patron, manejador)` y otra con `(patron, opciones, manejador)`, genérica también en `E extends Esquema`. La restricción con uniones de literales hace que `{ q: "string" }` se infiera como `{ q: "string" }` y no como `{ q: string }`. Para el tipo, `` E[K] extends `${infer T extends keyof Tipos}?` `` extrae el nombre base con una restricción en `infer` (capítulo 14), y un mapa `{ string: string; number: number; boolean: boolean }` traduce el nombre al tipo.
</details>

<details class="ej" markdown="1">
<summary>Pista: esto es un validador, no un <em>cast</em></summary>

La *query* llega como texto. Si el tipo dice `pagina?: number` y tu código pone `"dos"` en `req.query.pagina`, el manejador recibirá una cadena con tipo `number`, y el fallo saldrá lejos de aquí. Es exactamente lo que hacen FastAPI con los parámetros anotados (devuelve un 422) o el validador del capítulo 12: el tipo solo es verdad si la ejecución lo comprueba. No dejes ningún camino en el que un valor sin convertir llegue al manejador.
</details>

## Etapa 5: `url` tipado

`url(patron, params)` construye la URL a partir del patrón, codificando cada parámetro con `encodeURIComponent` (salvo el comodín, que conserva sus barras) y omitiendo los opcionales que no se pasen. Si el patrón no tiene parámetros, `url("/acerca")` se llama **sin** segundo argumento; si los tiene, el segundo argumento es obligatorio.

<details class="ej" markdown="1">
<summary>Pista: un parámetro <em>rest</em> con una tupla condicional</summary>

Un parámetro opcional (`params?: ParamsDe<P>`) no basta: permitiría olvidarlo. Usa un *rest* cuyo tipo sea una tupla calculada (capítulo 9): `...args: keyof ParamsDe<P> extends never ? [] : [params: ParamsDe<P>]`. Si no hay claves, la tupla es vacía y no admite argumento; si las hay, exige uno. La prueba `Parameters<typeof url<"/acerca">>["length"]` usa una **expresión de instanciación** (`typeof url<"/acerca">`, desde la 4.7) para ver la firma concreta. Un detalle: para `"/docs/:seccion?"`, `keyof` no es `never`, así que hay que pasar `{}`; es aceptable, y evita una tercera rama.
</details>

## Para ir más allá

- **Patrones con restricción**, como en Hono: `:id{[0-9]+}`. En el tipo, quita la parte entre llaves; en ejecución, compila la expresión regular una vez al registrar la ruta.
- **Tipar la respuesta**: guarda en el tipo de `Router` un registro acumulado de rutas (`Router<Rutas>` que devuelve `Router<Rutas & { "GET /users/:id": R }>` en cada `get`) y escribe un cliente `llamar("GET /users/:id", { id })` que conozca `R`. Es la idea de `hc`, el cliente de Hono, y del capítulo 24.
- **Un árbol en lugar de una lista**: con muchas rutas, recorrerlas todas en cada petición es lento. Los *routers* serios usan un *radix tree* (find-my-way en Fastify) o compilan todas las rutas a una única expresión regular (el `RegExpRouter` de Hono).

## Cómo lo hacen Hono y tRPC

**Hono** hace lo mismo que este proyecto. En su `src/types.ts`, `ParamKeys<Path>` trocea el patrón con la misma recursión sobre `` `${infer Component}/${infer Rest}` `` y `ParamKey<Component>` extrae el nombre (quitando el patrón entre llaves). La diferencia es cómo construye el objeto: `ParamKeyToRecord` produce un `Record` por clave, y una utilidad `UnionToIntersection` los une; los opcionales salen como `string | undefined`, no como propiedad con `?`. Es otra forma válida de resolver el problema de la etapa 3, con la contrapartida de que el editor enseña una intersección.

**tRPC** no tiene rutas con texto: un *router* es un objeto de procedimientos (`usuario.porId`), y cada procedimiento declara su entrada con un validador (Zod, Valibot…). El cliente importa **solo el tipo** del *router* del servidor (`import type { AppRouter }`) y con un `Proxy` convierte `cliente.usuario.porId.query({ id })` en una petición HTTP. No hay que analizar cadenas en el nivel de tipos porque las rutas ya son claves de un objeto. Ambos dependen de que servidor y cliente compartan código TypeScript; con un backend FastAPI, el contrato es el OpenAPI y el camino es el del capítulo 24.

## Solución

<details class="ej" markdown="1">
<summary>Ver una solución completa (intenta antes hacerlo tú)</summary>

```ts
// archivo: router.ts
type Simplify<T> = { [K in keyof T]: T[K] } & {};

type Segmentos<P extends string> = P extends `${infer A}/${infer B}` ? A | Segmentos<B> : P;
type Obligatorio<S> = S extends `:${string}?` ? never : S extends `:${infer N}` ? N : S extends "*" ? "*" : never;
type Opcional<S> = S extends `:${infer N}?` ? N : never;

export type ParamsDe<P extends string> = Simplify<
  { [K in Obligatorio<Segmentos<P>>]: string } & { [K in Opcional<Segmentos<P>>]?: string }
>;

type Tipos = { string: string; number: number; boolean: boolean };
export type Esquema = Record<string, keyof Tipos | `${keyof Tipos}?`>;

export type QueryDe<E extends Esquema> = Simplify<
  { [K in keyof E as E[K] extends keyof Tipos ? K : never]: Tipos[E[K] & keyof Tipos] } &
  { [K in keyof E as E[K] extends `${string}?` ? K : never]?: E[K] extends `${infer T extends keyof Tipos}?` ? Tipos[T] : never }
>;

export interface Peticion<P, Q> { params: P; query: Q }
export type Respuesta = { estado: 200; cuerpo: unknown } | { estado: 400; error: string } | { estado: 404 };
type Metodo = "GET" | "POST";

export interface Router {
  get<P extends string>(patron: P, manejador: (req: Peticion<ParamsDe<P>, {}>) => unknown): Router;
  get<P extends string, E extends Esquema>(
    patron: P, opciones: { query: E }, manejador: (req: Peticion<ParamsDe<P>, QueryDe<E>>) => unknown,
  ): Router;
  post<P extends string>(patron: P, manejador: (req: Peticion<ParamsDe<P>, {}>) => unknown): Router;
  manejar(metodo: Metodo, url: string): Respuesta;
}

type Manejador = (req: Peticion<Record<string, string>, Record<string, unknown>>) => unknown;
interface Ruta { metodo: Metodo; segmentos: string[]; esquema: Esquema; manejador: Manejador }

const partir = (camino: string): string[] => camino.split("/").filter((s) => s !== "");

function coincidir(patron: string[], camino: string[]): Record<string, string> | null {
  const params: Record<string, string> = {};
  for (const [i, seg] of patron.entries()) {
    if (seg === "*") {
      params["*"] = camino.slice(i).map(decodeURIComponent).join("/");
      return params;
    }
    const trozo = camino[i];
    if (seg.startsWith(":")) {
      const opcional = seg.endsWith("?");
      if (trozo === undefined && opcional) continue;
      if (trozo === undefined) return null;
      params[seg.slice(1, opcional ? -1 : undefined)] = decodeURIComponent(trozo);
    } else if (seg !== trozo) {
      return null;
    }
  }
  return camino.length <= patron.length ? params : null;
}

function leerQuery(esquema: Esquema, busqueda: URLSearchParams): Record<string, unknown> | string {
  const query: Record<string, unknown> = {};
  for (const [clave, tipo] of Object.entries(esquema)) {
    const texto = busqueda.get(clave);
    if (texto === null) {
      if (tipo.endsWith("?")) continue;
      return `falta ${clave}`;
    }
    const base = tipo.replace("?", "");
    if (base === "number") {
      const n = Number(texto);
      if (texto.trim() === "" || Number.isNaN(n)) return `${clave} no es un número`;
      query[clave] = n;
    } else if (base === "boolean") {
      if (texto !== "true" && texto !== "false") return `${clave} no es un booleano`;
      query[clave] = texto === "true";
    } else {
      query[clave] = texto;
    }
  }
  return query;
}

export function crearRouter(): Router {
  const rutas: Ruta[] = [];
  const anadir = (metodo: Metodo, patron: string, resto: unknown[]): Router => {
    const [opciones, manejador] = resto.length === 2 ? resto : [{}, resto[0]];
    const esquema = (opciones as { query?: Esquema }).query ?? {};
    rutas.push({ metodo, segmentos: partir(patron), esquema, manejador: manejador as Manejador });
    return router;
  };
  const router: Router = {
    get: (patron: string, ...resto: unknown[]) => anadir("GET", patron, resto),
    post: (patron: string, ...resto: unknown[]) => anadir("POST", patron, resto),
    manejar(metodo, url) {
      const { pathname, searchParams } = new URL(url, "http://local");
      for (const ruta of rutas) {
        if (ruta.metodo !== metodo) continue;
        const params = coincidir(ruta.segmentos, partir(pathname));
        if (params === null) continue;
        const query = leerQuery(ruta.esquema, searchParams);
        if (typeof query === "string") return { estado: 400, error: query };
        return { estado: 200, cuerpo: ruta.manejador({ params, query }) };
      }
      return { estado: 404 };
    },
  };
  return router;
}

type ArgsUrl<P extends string> = keyof ParamsDe<P> extends never ? [] : [params: ParamsDe<P>];

export function url<P extends string>(patron: P, ...args: ArgsUrl<P>): string {
  const params: Record<string, string | undefined> = args[0] ?? {};
  const trozos = partir(patron).flatMap((seg) => {
    if (seg === "*") return [params["*"] ?? ""];
    if (!seg.startsWith(":")) return [seg];
    const valor = params[seg.replace(/^:|\?$/g, "")];
    return valor === undefined ? [] : [encodeURIComponent(valor)];
  });
  return "/" + trozos.join("/");
}
```

```ts
import { comprobar } from "./pruebas.ts";
import { crearRouter, url } from "./router.ts";

const router = crearRouter()
  .get("/users/:id/posts/:postId", (req) => `post ${req.params.postId} de ${req.params.id}`)
  .get("/buscar", { query: { q: "string", pagina: "number?" } }, (req) => `${req.query.q}, página ${req.query.pagina ?? 1}`);

console.log(router.manejar("GET", "/users/7/posts/3")); // => { estado: 200, cuerpo: 'post 3 de 7' }
console.log(router.manejar("GET", "/buscar?q=tipos")); // => { estado: 200, cuerpo: 'tipos, página 1' }
url("/users/:id"); // error: TS2554
const postid = crearRouter().get("/p/:postId", (req) => req.params.postid); // error: TS2551
console.log(comprobar()); // => todas las pruebas superadas
```

Detalles que merece la pena mirar:

- **`Obligatorio` comprueba primero el `?`**: `":id?"` encaja también con `` `:${infer N}` ``, y sin ese orden tendrías una propiedad llamada `"id?"`.
- **Sin `const` en `E`**: un `const E extends Esquema` también conserva los literales, pero además los hace `readonly`, y como los *mapped types* homomórficos copian modificadores (capítulo 17), `req.query` saldría con propiedades `readonly` y la prueba de tipos fallaría. La restricción con literales ya basta para que no se ensanchen.
- **Los `as` están juntos**, en `anadir`: es la frontera entre la interfaz precisa y el almacenamiento amplio. Revísalos como revisarías cualquier aserción (capítulo 22): aquí son seguros porque `coincidir` y `leerQuery` construyen exactamente lo que `ParamsDe` y `QueryDe` describen, y las pruebas lo comprueban.
- **El error de `postid`** es TS2551 («Property 'postid' does not exist… Did you mean 'postId'?»): el *checker* sugiere la propiedad parecida porque el tipo es un objeto concreto, no un `Record<string, string>`. Con un `Record`, no habría error y tendrías un `undefined` en ejecución.
- **`new URL(url, base)`** decodifica la *query* por ti (`searchParams.get` devuelve el valor ya decodificado), pero no el camino: por eso `decodeURIComponent` va en `coincidir`, segmento a segmento, **después** de partir por `/`. Si decodificaras antes, un `%2F` dentro de un parámetro se convertiría en un separador.
</details>
