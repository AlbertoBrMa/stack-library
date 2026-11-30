# Proyecto: un cliente de API tipado de extremo a extremo

En este proyecto vas a construir, sin dependencias, un cliente HTTP que lee un esquema **OpenAPI** (el `/openapi.json` de FastAPI, capítulo 16 de *FastAPI por dentro*) y deduce de él, **en el nivel de tipos**, rutas, métodos, parámetros, cuerpos y respuestas. Con `cliente.get("/users/{id}", { params: { id: 1 } })`, el compilador sabe que la respuesta es un `Usuario`; en ejecución, el cliente arma la URL, llama a un `fetch` inyectado y **valida** la respuesta con el mismo esquema, porque los tipos no viajan por la red (capítulo 20).

Repasa los capítulos 11 a 16 (genéricos, tipos derivados, condicionales, *template literal types* y límites del *checker*) y el validador del capítulo 12.

!!! nota "Cómo hacer este proyecto"
    Hazlo **sin IA**; las pistas están plegadas y la solución, al final. Escribe un `solucion.ts` junto a `pruebas.ts`: las pruebas importan **los tipos** de `./solucion.ts` y reciben **las funciones** (`comprobar({ armarUrl, validar, crearCliente })`). Pasa `tsc --noEmit` (pruebas de tipos) y ejecuta con `node` (las de ejecución, que se paran en el primer `assert` que falle).

## Qué vas a construir

```typescript
const api = {
  paths: {
    "/users/{id}": {
      get: {
        parameters: [{ name: "id", in: "path", required: true, schema: { type: "integer" } }],
        responses: { "200": { content: { "application/json": { schema: { $ref: "#/components/schemas/Usuario" } } } } },
      },
    },
  },
  components: {
    schemas: {
      Usuario: { type: "object", properties: { id: { type: "integer" }, nombre: { type: "string" } }, required: ["id", "nombre"] },
    },
  },
} as const;

const cliente = crearCliente(api, { base: "https://api.ejemplo.es", fetch });
const r = await cliente.get("/users/{id}", { params: { id: 1 } });
if (r.ok) r.data.nombre;   // string: el tipo sale del esquema
else r.error;              // error HTTP, o la respuesta no cumplía el esquema

cliente.get("/users/{id}");                           // error: falta params
cliente.get("/users/{id}", { params: { id: "1" } });  // error: id es number
```

Es la idea de **openapi-typescript** (que genera un `.d.ts` desde `openapi.json`) y **openapi-fetch** (un cliente genérico sobre él), sin generador: el objeto `as const` es la fuente de los tipos y el validador.

## La idea: un mismo objeto, dos mundos

Escrito `as const` (capítulo 6), el **tipo** del esquema conserva cada literal: `"integer"`, `"#/components/schemas/Usuario"`, la tupla de `required`. Eso permite dos lecturas del mismo dato. **En tipos**, un condicional recursivo, `TipoDe<S>`, recorre el esquema y produce el tipo que describe. **En ejecución**, una función, `validar`, recorre el mismo objeto y comprueba un valor contra él. Si las dos lecturas coinciden, un valor que pasa `validar` tiene de verdad el tipo `TipoDe<S>`: la garantía que el capítulo 20 pedía en las fronteras, sin escribir el tipo dos veces.

## Las pruebas

El esquema imita lo que FastAPI genera: un `enum` (`Rol`), un `Optional[str]` (que FastAPI escribe como `anyOf` con `{"type": "null"}`), parámetros de ruta y de *query*, un cuerpo, un 201 al crear y un 204 sin contenido al borrar. Las pruebas de tipos usan el ayudante `Igual` del capítulo 6 y `@ts-expect-error` (capítulo 22), que aquí es la herramienta correcta: tsc falla con TS2578 si lo que no debía compilar compila. Esas llamadas están en una función que nunca se ejecuta.

```ts
// archivo: pruebas.ts
import assert from "node:assert/strict";
import type * as S from "./solucion.ts";

type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

const id = { name: "id", in: "path", required: true, schema: { type: "integer" } } as const;
const ref = <N extends string>(n: N) => ({ $ref: `#/components/schemas/${n}` }) as const;
const json = <const E>(schema: E) => ({ content: { "application/json": { schema } } }) as const;
const api = {
  paths: {
    "/users": {
      get: {
        parameters: [
          { name: "limite", in: "query", required: false, schema: { type: "integer" } },
          { name: "rol", in: "query", required: false, schema: ref("Rol") },
        ],
        responses: { "200": json({ type: "array", items: ref("Usuario") }) },
      },
      post: { requestBody: json(ref("UsuarioNuevo")), responses: { "201": json(ref("Usuario")), "422": {} } },
    },
    "/users/{id}": {
      get: { parameters: [id], responses: { "200": json(ref("Usuario")), "404": {} } },
      delete: { parameters: [id], responses: { "204": {} } },
    },
  },
  components: {
    schemas: {
      Rol: { type: "string", enum: ["admin", "editor"] },
      Usuario: {
        type: "object",
        properties: {
          id: { type: "integer" },
          nombre: { type: "string" },
          email: { anyOf: [{ type: "string" }, { type: "null" }] },
          rol: ref("Rol"),
          etiquetas: { type: "array", items: { type: "string" } },
        },
        required: ["id", "nombre", "rol"],
      },
      UsuarioNuevo: { type: "object", properties: { nombre: { type: "string" }, rol: ref("Rol") }, required: ["nombre"] },
    },
  },
} as const;

type Api = typeof api;
type Esq = Api["components"]["schemas"];
type Rol = "admin" | "editor";
type Usuario = { id: number; nombre: string; rol: Rol; email?: string | null; etiquetas?: string[] };
type Piezas = { armarUrl: typeof S.armarUrl; validar: typeof S.validar; crearCliente: typeof S.crearCliente };

export async function comprobar({ armarUrl, validar, crearCliente }: Piezas): Promise<string> {
  // Etapa 1: del esquema JSON al tipo (falla al compilar)
  ok<Igual<S.TipoDe<{ type: "integer" }>, number>>();
  ok<Igual<S.TipoDe<{ type: "array"; items: { type: "boolean" } }>, boolean[]>>();
  ok<Igual<S.TipoDe<Esq["Rol"], Esq>, Rol>>();
  ok<Igual<S.TipoDe<{ anyOf: [{ type: "string" }, { type: "null" }] }>, string | null>>();
  ok<Igual<S.TipoDe<{ $ref: "#/components/schemas/Usuario" }, Esq>, Usuario>>();

  // Etapa 2: rutas, opciones y respuestas (falla al compilar)
  ok<Igual<S.Rutas<Api>, "/users" | "/users/{id}">>();
  ok<Igual<S.Rutas<Api, "delete">, "/users/{id}">>();
  ok<Igual<S.Opciones<Api, "/users/{id}", "get">, { params: { id: number } }>>();
  ok<Igual<S.Opciones<Api, "/users", "get">, { query?: { limite?: number; rol?: Rol } }>>();
  ok<Igual<S.Opciones<Api, "/users", "post">, { body: { nombre: string; rol?: Rol } }>>();
  ok<Igual<S.Datos<Api, "/users", "get">, Usuario[]>>();
  ok<Igual<S.Datos<Api, "/users/{id}", "delete">, undefined>>();

  // Etapa 3: armar la URL
  assert.equal(armarUrl("https://a.es/", "/users/{id}", { id: 7 }), "https://a.es/users/7", "sin barras dobles");
  assert.equal(armarUrl("https://a.es", "/b/{x}", { x: "a b/c" }), "https://a.es/b/a%20b%2Fc", "se codifica");
  assert.equal(armarUrl("https://a.es", "/b", {}, { q: undefined, t: ["x", "y"] }), "https://a.es/b?t=x&t=y");
  assert.throws(() => armarUrl("https://a.es", "/users/{id}"), /id/, "falta un parámetro de ruta");

  // Etapa 4: validar en ejecución
  const esquemas = api.components.schemas;
  const usuario = ref("Usuario");
  assert.deepEqual(validar(usuario, { id: 1, nombre: "Ana", rol: "admin", email: null, extra: 1 }, esquemas), []);
  assert.deepEqual(validar(usuario, { id: 1.5, rol: "jefe" }, esquemas), [
    { ruta: ["id"], mensaje: "se esperaba integer, llegó number" },
    { ruta: ["nombre"], mensaje: "falta el campo" },
    { ruta: ["rol"], mensaje: "se esperaba uno de: admin, editor" },
  ]);
  const lista = { type: "array", items: usuario } as const;
  assert.deepEqual(validar(lista, [{ id: 1, nombre: "Ana", rol: "admin", etiquetas: ["a", 2] }], esquemas), [
    { ruta: [0, "etiquetas", 1], mensaje: "se esperaba string, llegó number" },
  ]);
  assert.deepEqual(validar(lista, {}, esquemas), [{ ruta: [], mensaje: "se esperaba array, llegó object" }]);
  assert.deepEqual(validar({ anyOf: [{ type: "null" }] }, 3), [{ ruta: [], mensaje: "no cumple ninguna de las opciones de anyOf" }]);
  assert.deepEqual(validar(ref("Nada"), 1), [{ ruta: [], mensaje: "referencia desconocida: #/components/schemas/Nada" }]);

  // Etapa 5: el cliente, con un fetch falso
  const enviadas: string[] = [];
  const respuestas: Record<string, { status: number; cuerpo?: unknown }> = {
    "GET https://a.es/users/1": { status: 200, cuerpo: { id: 1, nombre: "Ana", rol: "admin" } },
    "GET https://a.es/users/2": { status: 200, cuerpo: { id: "2", nombre: "Eva", rol: "editor" } },
    "GET https://a.es/users?rol=editor": { status: 200, cuerpo: [{ id: 2, nombre: "Eva", rol: "editor" }] },
    "POST https://a.es/users": { status: 201, cuerpo: { id: 3, nombre: "Leo", rol: "editor" } },
    "DELETE https://a.es/users/3": { status: 204 },
  };
  const fetchFalso: S.FetchFalso = async (url, init) => {
    enviadas.push(`${init.method} ${url} ${init.headers["content-type"] ?? "-"} ${init.body ?? "-"}`);
    const r = respuestas[`${init.method} ${url}`] ?? { status: 404, cuerpo: { detail: "Not Found" } };
    return { status: r.status, json: async () => r.cuerpo };
  };
  const cliente = crearCliente(api, { base: "https://a.es", fetch: fetchFalso });

  const uno = await cliente.get("/users/{id}", { params: { id: 1 } });
  ok<Igual<typeof uno, S.Resultado<Usuario>>>();
  assert.deepEqual(uno, { ok: true, status: 200, data: { id: 1, nombre: "Ana", rol: "admin" } });
  const varios = await cliente.get("/users", { query: { rol: "editor" } });
  assert.equal(varios.ok && varios.data[0]?.nombre, "Eva");
  const todos = await cliente.get("/users");
  assert.deepEqual(todos, { ok: false, status: 404, error: { tipo: "http", cuerpo: { detail: "Not Found" } } });
  const creado = await cliente.post("/users", { body: { nombre: "Leo" } });
  assert.equal(creado.ok && creado.data.id, 3);
  assert.equal(enviadas.at(-1), 'POST https://a.es/users application/json {"nombre":"Leo"}');
  const borrado = await cliente.delete("/users/{id}", { params: { id: 3 } });
  assert.deepEqual(borrado, { ok: true, status: 204, data: undefined }, "un 204 no tiene cuerpo");
  const mal = await cliente.get("/users/{id}", { params: { id: 2 } });
  assert.deepEqual(mal, {
    ok: false,
    status: 200,
    error: { tipo: "validacion", problemas: [{ ruta: ["id"], mensaje: "se esperaba integer, llegó string" }] },
  }, "una respuesta que no cumple el esquema no se da por buena");

  const soloTipos = () => {
    // @ts-expect-error: la ruta no existe
    void cliente.get("/pedidos");
    // @ts-expect-error: falta params
    void cliente.get("/users/{id}");
    // @ts-expect-error: id es number
    void cliente.get("/users/{id}", { params: { id: "1" } });
    // @ts-expect-error: no hay DELETE /users
    void cliente.delete("/users");
    // @ts-expect-error: falta nombre en el cuerpo
    void cliente.post("/users", { body: { rol: "admin" } });
  };
  void soloTipos;
  return "todas las pruebas superadas";
}
```

`comprobar` es `async` porque el cliente lo es: la solución la llama con `await` antes del `console.log`. Los ayudantes `ref` y `json` solo acortan el esquema: con `as const` en el retorno y el modificador `const` en el parámetro de tipo (capítulo 11), conservan los literales.

## Etapa 1: del esquema JSON al tipo

Escribe `TipoDe<S, C = {}>`, donde `S` es un esquema y `C` el mapa de `components.schemas`: `"string"` da `string`; `"integer"` y `"number"`, `number`; `"boolean"`, `boolean`; `"null"`, `null`; `enum`, la unión de sus valores; `array`, `TipoDe<items>[]`; `anyOf`, la unión de sus opciones; `$ref`, el esquema referenciado; `object`, las propiedades de `required` obligatorias y el resto opcionales, sin `readonly`. Cualquier otra cosa, `unknown`.

<details class="ej" markdown="1">
<summary>Pista: el orden de las ramas, <code>anyOf</code> y <code>$ref</code></summary>

`TipoDe` es una cadena de condicionales: gana la primera rama que encaja, así que `enum` va antes que `type`. Para `anyOf`, `S extends { anyOf: readonly (infer V)[] }` saca la unión de las opciones y `TipoDe<V, C>` se **distribuye** sobre ella (capítulo 14); el `readonly` hace falta porque `as const` produce tuplas `readonly`. Para `$ref`, un *template literal type* con `infer` (capítulo 15) separa el nombre y `TipoDe<C[N], C>` sigue; pasar `C` en cada llamada es lo que permite resolver un `$ref` anidado.
</details>

<details class="ej" markdown="1">
<summary>Pista: obligatorias y opcionales</summary>

Dos *mapped types* con remapeo (capítulo 13), `as K extends R ? K : never` y `as K extends R ? never : K` con `?`, donde `R` es la unión de `required`, y `-readonly` en los dos. Su intersección no es idéntica para `Igual` a un objeto plano: aplánala con `Simplificar<T> = { [K in keyof T]: T[K] } & {}` (capítulo 17).
</details>

## Etapa 2: rutas, opciones y respuestas

- `Rutas<A, M = Metodo>`: las rutas de `A["paths"]` que tienen el método `M`.
- `Opciones<A, R, M>`: `params` con los parámetros `in: "path"`, `query` con los `in: "query"` y `body` con el esquema de `requestBody`. Cada clave aparece solo si hay algo que poner, y es opcional si todo lo de dentro lo es.
- `Datos<A, R, M>`: el tipo del contenido JSON de la respuesta `2xx`, o `undefined` si no tiene contenido.

<details class="ej" markdown="1">
<summary>Pista: de una tupla de parámetros a un objeto</summary>

Saca la unión de `parameters` con `infer P` y filtra con `Extract<P, { in: "path" }>`. Un *mapped type* puede recorrer **una unión de objetos** si remapea las claves: `[P in Ps as P extends { name: infer N extends string } ? N : never]`. Para las respuestas, `` Extract<keyof Rs, `2${string}`> `` se queda con los códigos de éxito.
</details>

<details class="ej" markdown="1">
<summary>Pista: claves que aparecen o no</summary>

Un ayudante `Campo<"params", T>` que devuelva `{}` si `T` es `never` o no tiene claves (`[keyof T] extends [never]`), `{ params?: T }` si `{}` es asignable a `T` y `{ params: T }` en otro caso. Y para que el segundo argumento del cliente sea opcional solo cuando no hay nada obligatorio, una tupla (capítulo 9): `{} extends O ? [opciones?: O] : [opciones: O]`.
</details>

## Etapa 3: armar la URL

`armarUrl(base, ruta, params = {}, query = {})` sustituye cada `{nombre}` por su valor con `encodeURIComponent` (o lanza un error que lo nombre si falta), añade la *query* con `URLSearchParams` omitiendo `undefined` y `null` y repitiendo la clave con los arrays (así lee FastAPI un `list[str]`), y junta `base` y ruta sin dobles barras. Codificar no es opcional: un `/` o un `?` dentro de un `id` cambiaría la ruta, como un SQL concatenado.

## Etapa 4: validar en ejecución

`validar(esquema, valor, componentes = {}, ruta = [])` devuelve la lista de problemas `{ ruta, mensaje }`, vacía si el valor es válido, con los mensajes de las pruebas. Las propiedades de más se aceptan, como en OpenAPI (y en Pydantic sin `extra="forbid"`).

<details class="ej" markdown="1">
<summary>Pista: los tipos del validador</summary>

En ejecución no hay `TipoDe`: el esquema es un valor. Define un tipo laxo `EsquemaJson` con todo opcional y `readonly` (`type?: string`, `properties?`, `required?`, `items?`, `enum?`, `anyOf?`, `$ref?`); un esquema `as const` es asignable a él. El valor entra como `unknown` y se estrecha con `typeof`, `Array.isArray` y `Number.isInteger` (capítulo 7). Para leer un objeto sin `as`, `new Map<string, unknown>(Object.entries(valor))`.
</details>

## Etapa 5: el cliente

`crearCliente(api, { base, fetch })` devuelve un objeto con `get`, `post`, `put`, `patch` y `delete`, que reciben la ruta y las opciones y devuelven un `Resultado<T>`: `{ ok: true; status; data: T }` o `{ ok: false; status; error }`, con un error `{ tipo: "http"; cuerpo }` o `{ tipo: "validacion"; problemas }`. En ejecución arma la URL, llama al `fetch` inyectado y, con un `2xx` que declara contenido, **valida** el JSON; un 204 da `data: undefined`; otro estado, un error `"http"`.

<details class="ej" markdown="1">
<summary>Pista: el tipo del cliente frente a la implementación</summary>

El tipo es un *mapped type* sobre los métodos con una función genérica en cada uno, `<R extends Rutas<A, M>>(ruta: R, ...opciones: …) => Promise<Resultado<Datos<A, R, M>>>`: `R` se infiere del literal y las opciones se tipan por contexto. La implementación trabaja con el esquema laxo y `Resultado<unknown>`, y el *checker* no puede demostrar que cumple una firma con condicionales sobre un `A` cualquiera (capítulo 14). Ahí, y solo ahí, hace falta una aserción, respaldada por las pruebas. Declara `crearCliente<const A extends ApiLaxa>`: `const` infiere los literales si pasan el esquema directamente (capítulo 11).
</details>

## Para ir más allá

- **Esquemas recursivos**: un `Categoria` con `hijas: Categoria[]` hace que `TipoDe` no termine (TS2589, capítulo 16). Resuelve antes los componentes en un `type Modelos = { [N in keyof C]: … }` con nombre.
- **`format: "date-time"`** convertido en `Date` al validar, como Pydantic: tendrás que separar el tipo de entrada del de salida, como `z.input` y `z.output` en Zod.
- **Desde el `openapi.json` real**: importar un `.json` da tipos ensanchados, no literales; un *script* que lo lea y escriba un `api.ts` con `as const` lo resuelve.

## Solución

<details class="ej" markdown="1">
<summary>Ver una solución completa (intenta antes hacerlo tú)</summary>

```ts
// archivo: solucion.ts
export type Metodo = "get" | "post" | "put" | "patch" | "delete";
export type Simplificar<T> = { [K in keyof T]: T[K] } & {};

// Etapa 1: del esquema JSON al tipo
export type TipoDe<S, C = {}> =
  S extends { $ref: `#/components/schemas/${infer N}` } ? (N extends keyof C ? TipoDe<C[N], C> : unknown)
  : S extends { anyOf: readonly (infer V)[] } ? TipoDe<V, C>
  : S extends { enum: readonly (infer E)[] } ? E
  : S extends { type: "string" } ? string
  : S extends { type: "integer" | "number" } ? number
  : S extends { type: "boolean" } ? boolean
  : S extends { type: "null" } ? null
  : S extends { type: "array"; items: infer I } ? TipoDe<I, C>[]
  : S extends { type: "object" } ? Objeto<S, C>
  : unknown;

type Propiedades<S> = S extends { properties: infer P } ? P : {};
type Requeridas<S> = S extends { required: readonly (infer R)[] } ? R : never;
type Objeto<S, C, P = Propiedades<S>, R = Requeridas<S>> = Simplificar<
  { -readonly [K in keyof P as K extends R ? K : never]: TipoDe<P[K], C> } &
  { -readonly [K in keyof P as K extends R ? never : K]?: TipoDe<P[K], C> }
>;

// Etapa 2: rutas, opciones y respuestas
type Caminos<A> = A extends { paths: infer P } ? P : {};
type Componentes<A> = A extends { components: { schemas: infer E } } ? E : {};
type Operacion<A, R, M> = R extends keyof Caminos<A>
  ? M extends keyof Caminos<A>[R] ? Caminos<A>[R][M] : never
  : never;

export type Rutas<A, M extends Metodo = Metodo> = {
  [R in keyof Caminos<A>]: M extends keyof Caminos<A>[R] ? R : never;
}[keyof Caminos<A>] & string;

type ParametrosEn<Op, Donde> = Op extends { parameters: readonly (infer P)[] } ? Extract<P, { in: Donde }> : never;
type NombreSi<P, Obligatorio> = P extends { name: infer N extends string }
  ? (P extends { required: true } ? true : false) extends Obligatorio ? N : never
  : never;
type EsquemaDe<P, C> = P extends { schema: infer E } ? TipoDe<E, C> : unknown;
type ObjetoParametros<Ps, C> = Simplificar<
  { [P in Ps as NombreSi<P, true>]: EsquemaDe<P, C> } &
  { [P in Ps as NombreSi<P, false>]?: EsquemaDe<P, C> }
>;
type Cuerpo<Op, C> = Op extends { requestBody: { content: { "application/json": { schema: infer E } } } }
  ? TipoDe<E, C>
  : never;

type Campo<K extends string, T> = [T] extends [never] ? {}
  : [keyof T] extends [never] ? {}
  : {} extends T ? { [_ in K]?: T }
  : { [_ in K]: T };

export type Opciones<A, R, M, Op = Operacion<A, R, M>, C = Componentes<A>> = Simplificar<
  Campo<"params", ObjetoParametros<ParametrosEn<Op, "path">, C>> &
  Campo<"query", ObjetoParametros<ParametrosEn<Op, "query">, C>> &
  Campo<"body", Cuerpo<Op, C>>
>;

type Exitos<Op> = Op extends { responses: infer Rs } ? Rs[Extract<keyof Rs, `2${string}`>] : never;
type Contenido<X, C> = X extends { content: { "application/json": { schema: infer E } } } ? TipoDe<E, C> : undefined;
export type Datos<A, R, M> = Contenido<Exitos<Operacion<A, R, M>>, Componentes<A>>;

// Etapa 4 (tipos de ejecución)
export type EsquemaJson = {
  readonly type?: string;
  readonly properties?: { readonly [clave: string]: EsquemaJson };
  readonly required?: readonly string[];
  readonly items?: EsquemaJson;
  readonly enum?: readonly unknown[];
  readonly anyOf?: readonly EsquemaJson[];
  readonly $ref?: string;
};
type Contenidos = { readonly [tipo: string]: { readonly schema: EsquemaJson } };
type OperacionLaxa = {
  readonly responses: { readonly [estado: string]: { readonly description?: string; readonly content?: Contenidos } };
};
type Esquemas = { readonly [nombre: string]: EsquemaJson };
export type ApiLaxa = {
  readonly paths: { readonly [ruta: string]: { readonly [M in Metodo]?: OperacionLaxa } };
  readonly components?: { readonly schemas?: Esquemas };
};
export type Problema = { ruta: (string | number)[]; mensaje: string };

// Etapa 5 (tipos del cliente)
export type ErrorApi = { tipo: "http"; cuerpo: unknown } | { tipo: "validacion"; problemas: Problema[] };
export type Resultado<T> = { ok: true; status: number; data: T } | { ok: false; status: number; error: ErrorApi };
type Argumentos<O> = {} extends O ? [opciones?: O] : [opciones: O];
export type Cliente<A> = {
  [M in Metodo]: <R extends Rutas<A, M>>(ruta: R, ...opciones: Argumentos<Opciones<A, R, M>>) => Promise<Resultado<Datos<A, R, M>>>;
};
export type FetchFalso = (
  url: string,
  init: { method: string; headers: Record<string, string>; body?: string },
) => Promise<{ status: number; json(): Promise<unknown> }>;

// Etapa 3: armar la URL
export function armarUrl(base: string, ruta: string, params: Record<string, unknown> = {}, query: Record<string, unknown> = {}): string {
  const camino = ruta.replace(/\{([^}]+)\}/g, (_, nombre: string) => {
    const valor = params[nombre];
    if (valor === undefined || valor === null) throw new Error(`Falta el parámetro de ruta "${nombre}"`);
    return encodeURIComponent(String(valor));
  });
  const busqueda = new URLSearchParams();
  for (const [clave, valor] of Object.entries(query)) {
    if (valor === undefined || valor === null) continue;
    const valores: unknown[] = Array.isArray(valor) ? valor : [valor];
    for (const v of valores) busqueda.append(clave, String(v));
  }
  const texto = busqueda.toString();
  return base.replace(/\/+$/, "") + camino + (texto === "" ? "" : `?${texto}`);
}

// Etapa 4: validar en ejecución
const primitivos: Record<string, (v: unknown) => boolean> = {
  string: (v) => typeof v === "string",
  integer: (v) => Number.isInteger(v),
  number: (v) => typeof v === "number" && Number.isFinite(v),
  boolean: (v) => typeof v === "boolean",
  null: (v) => v === null,
};
const describir = (v: unknown) => (v === null ? "null" : Array.isArray(v) ? "array" : typeof v);
type Ruta = (string | number)[];
const fallo = (ruta: Ruta, esperado: string, v: unknown): Problema[] => [
  { ruta, mensaje: `se esperaba ${esperado}, llegó ${describir(v)}` },
];

export function validar(esquema: EsquemaJson, valor: unknown, componentes: Esquemas = {}, ruta: Ruta = []): Problema[] {
  if (esquema.$ref !== undefined) {
    const destino = componentes[esquema.$ref.replace("#/components/schemas/", "")];
    if (destino === undefined) return [{ ruta, mensaje: `referencia desconocida: ${esquema.$ref}` }];
    return validar(destino, valor, componentes, ruta);
  }
  if (esquema.anyOf !== undefined) {
    const alguna = esquema.anyOf.some((opcion) => validar(opcion, valor, componentes, ruta).length === 0);
    return alguna ? [] : [{ ruta, mensaje: "no cumple ninguna de las opciones de anyOf" }];
  }
  if (esquema.enum !== undefined) {
    return esquema.enum.includes(valor) ? [] : [{ ruta, mensaje: `se esperaba uno de: ${esquema.enum.join(", ")}` }];
  }
  const tipo = esquema.type ?? "";
  const primitivo = primitivos[tipo];
  if (primitivo !== undefined) return primitivo(valor) ? [] : fallo(ruta, tipo, valor);
  if (tipo === "array") {
    if (!Array.isArray(valor)) return fallo(ruta, "array", valor);
    const items = esquema.items;
    return items === undefined ? [] : valor.flatMap((v: unknown, i) => validar(items, v, componentes, [...ruta, i]));
  }
  if (tipo !== "object") return [];
  if (typeof valor !== "object" || valor === null || Array.isArray(valor)) return fallo(ruta, "object", valor);
  const campos = new Map<string, unknown>(Object.entries(valor));
  return Object.entries(esquema.properties ?? {}).flatMap(([clave, sub]): Problema[] => {
    if (campos.has(clave)) return validar(sub, campos.get(clave), componentes, [...ruta, clave]);
    return esquema.required?.includes(clave) ? [{ ruta: [...ruta, clave], mensaje: "falta el campo" }] : [];
  });
}

// Etapa 5: el cliente
type OpcionesLaxas = { params?: Record<string, unknown>; query?: Record<string, unknown>; body?: unknown };

export function crearCliente<const A extends ApiLaxa>(api: A, config: { base: string; fetch: FetchFalso }): Cliente<A> {
  const esquema: ApiLaxa = api;
  const componentes = esquema.components?.schemas ?? {};

  const llamar = (metodo: Metodo) => async (ruta: string, opciones: OpcionesLaxas = {}): Promise<Resultado<unknown>> => {
    const operacion = esquema.paths[ruta]?.[metodo];
    if (operacion === undefined) throw new Error(`${metodo.toUpperCase()} ${ruta} no está en el esquema`);
    const headers: Record<string, string> = { accept: "application/json" };
    const init: Parameters<FetchFalso>[1] = { method: metodo.toUpperCase(), headers };
    if (opciones.body !== undefined) {
      headers["content-type"] = "application/json";
      init.body = JSON.stringify(opciones.body);
    }
    const respuesta = await config.fetch(armarUrl(config.base, ruta, opciones.params, opciones.query), init);
    const { status } = respuesta;
    if (status < 200 || status > 299) {
      const cuerpo = await respuesta.json().catch(() => undefined);
      return { ok: false, status, error: { tipo: "http", cuerpo } };
    }
    const declarado = operacion.responses[String(status)]?.content?.["application/json"]?.schema;
    if (declarado === undefined) return { ok: true, status, data: undefined };
    const datos = await respuesta.json();
    const problemas = validar(declarado, datos, componentes);
    if (problemas.length > 0) return { ok: false, status, error: { tipo: "validacion", problemas } };
    return { ok: true, status, data: datos };
  };

  const cliente = { get: llamar("get"), post: llamar("post"), put: llamar("put"), patch: llamar("patch"), delete: llamar("delete") };
  // La única aserción: la implementación usa el esquema laxo; las firmas, el exacto.
  return cliente as Cliente<A>;
}
```

```ts
import { comprobar } from "./pruebas.ts";
import { armarUrl, crearCliente, validar } from "./solucion.ts";

const resultado = await comprobar({ armarUrl, validar, crearCliente });
console.log(resultado); // => todas las pruebas superadas
```

Detalles que merece la pena mirar:

- **El esquema es la única fuente de verdad.** No hay ninguna interfaz `Usuario` escrita a mano: sale de `TipoDe` al compilar y de `validar` al ejecutar. Si el backend cambia el modelo y regeneras el esquema, los usos incorrectos dejan de compilar y las respuestas viejas dejan de validar. Zod y Pydantic hacen lo mismo al revés: el validador es la fuente y el tipo se deduce.
- **Una sola aserción, justificada.** `cliente as Cliente<A>` es la frontera entre las firmas (condicionales que el *checker* no evalúa para un `A` genérico) y la ejecución (funciones que reciben `string`). Es la pregunta del capítulo 22: quien la escribe sabe que `llamar` hace con el esquema laxo lo que `Datos` hace con el exacto, y las pruebas lo respaldan. No necesita `as unknown`: los tipos son comparables.
- **Las pruebas de tipos fallan en `tsc`.** Si `TipoDe` diera `email?: string` en lugar de `string | null`, ningún `assert` lo vería; lo ve `Igual`. Y si el cliente aceptara `ruta: string`, fallarían los `@ts-expect-error` con TS2578: un test de tipos comprueba también lo que **no** debe compilar.
- **El coste del *checker*.** Cada llamada instancia `Opciones` y `Datos`, que recorren el esquema. Con un `openapi.json` de cientos de rutas, mide (capítulos 16 y 23): por eso openapi-typescript genera tipos ya resueltos.
- **La validación no es opcional.** Sin ella, el `id: "2"` de la última prueba llegaría como `data` con tipo `Usuario`: el `as` disfrazado del capítulo 22, escondido en una librería.
</details>
