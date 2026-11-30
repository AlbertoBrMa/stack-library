# Las fronteras del programa

Dentro de tu código, el compilador comprueba que cada valor encaja con su tipo porque ve de dónde sale. Pero un programa real recibe datos que no ha creado él: la respuesta de un *backend* FastAPI, lo que guardaste ayer en `localStorage`, una variable de entorno, un mensaje de otra pestaña. En esas **fronteras**, el compilador no ve nada: el dato llega en ejecución, cuando los tipos ya se han borrado (capítulo 1). Si en la frontera escribes un tipo, no lo estás comprobando: lo estás **afirmando**.

Este capítulo trata de esos puntos. Vas a ver dónde entra `any` en un programa sin que lo escribas, por qué `unknown` es el tipo correcto para lo que viene de fuera, cómo validar en ejecución (a mano y con un validador que deduce el tipo), la idea de *parsear en lugar de validar*, qué te dan los tipos generados desde el OpenAPI de FastAPI y qué no, y los datos que JSON no sabe transportar: fechas, `BigInt` y números grandes.

## Dónde entra `any` sin que lo escribas

Puedes prohibir `any` en tu código con una regla de *lint* (capítulo 22) y aun así tenerlo por todas partes, porque lo devuelven las propias declaraciones de la plataforma:

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

const datos = JSON.parse('{"id": 1}');
ok<Igual<typeof datos, any>>();

const respuesta = await fetch('data:application/json,{"id": 1}');
const cuerpo = await respuesta.json();
ok<Igual<typeof cuerpo, any>>();

ok<Igual<MessageEvent["data"], any>>();
ok<Igual<ReturnType<Storage["getItem"]>, string | null>>();
ok<Igual<typeof process.env.DATABASE_URL, string | undefined>>();
Promise.reject(new Error("x")).catch((motivo) => { ok<Igual<typeof motivo, any>>(); });
console.log(cuerpo); // => { id: 1 }
```

`JSON.parse` devuelve `any` en `lib.es5.d.ts`, `Response.json()` devuelve `Promise<any>` en `lib.dom.d.ts` y el `data` de un `MessageEvent` (lo que llega por `postMessage`, un *worker* o un WebSocket) es `any`. Son decisiones de antes de que existiera `unknown` (3.0), y cambiarlas rompería millones de líneas. `localStorage` y `process.env` son más honestos: dicen que puede no haber nada (`null`, `undefined`), aunque no dicen nada de la forma del texto. Y el motivo de un `.catch` de una promesa también es `any`, a diferencia de la variable de un `catch` síncrono, que verás al final.

Con `any`, cualquier tipo que pongas se acepta sin comprobar nada:

```ts
interface Usuario { id: number; nombre: string }

async function cargarUsuario(): Promise<Usuario> {
  const respuesta = await fetch('data:application/json,{"id": 1, "nombre": null}');
  return respuesta.json();
}

const usuario = await cargarUsuario();
try {
  console.log(usuario.nombre.toUpperCase());
} catch (error) {
  console.log(error instanceof TypeError); // => true
}
```

`cargarUsuario` compila: `Promise<any>` es asignable a `Promise<Usuario>`. El `null` viaja con tipo `string` hasta que alguien llama a un método, lejos del origen. Es el bug más repetido en un *frontend* React: el tipo de la respuesta está escrito a mano, el *backend* hace un campo opcional y el error sale en un componente tres niveles más abajo. En Python pasa lo mismo con un `dict` anotado como `TypedDict`; por eso FastAPI valida con Pydantic lo que entra, en lugar de fiarse de la anotación (libro *SQLAlchemy y Pydantic*, parte I).

## `unknown`: el tipo de lo que viene de fuera

`unknown` es el conjunto de todos los valores (capítulo 8), igual que `any`, pero con la regla contraria: con `any` puedes hacer cualquier cosa; con `unknown`, **nada** hasta que demuestres qué es. El *narrowing* del capítulo 7 es la forma de demostrarlo.

```ts
function leerJson(texto: string): unknown {
  return JSON.parse(texto);
}

const dato = leerJson('{"id": 1, "etiquetas": ["a"]}');
dato.id; // error: TS18046

if (typeof dato === "object" && dato !== null && "id" in dato && typeof dato.id === "number") {
  console.log(dato.id + 1); // => 2
}
```

TS18046 dice «'dato' is of type 'unknown'». La función `leerJson` es la primera herramienta, y la más barata: envolver cada fuente de `any` en una función que devuelva `unknown` convierte un agujero silencioso en un error que te obliga a comprobar. Lo mismo vale para `res.json() as Promise<unknown>` o para el `data` de los mensajes.

El `if` funciona: `"id" in dato` estrecha a `object & Record<"id", unknown>` (desde la 4.9) y `typeof dato.id`, la propiedad. Pero con diez campos anidados no escala.

## Predicados y funciones de aserción

Un **predicado de tipo** (capítulo 7) encapsula la comprobación y le dice al *checker* qué ha demostrado:

```ts
interface Usuario { id: number; nombre: string }

function esObjeto(x: unknown): x is Record<string, unknown> {
  return typeof x === "object" && x !== null && !Array.isArray(x);
}

function esUsuario(x: unknown): x is Usuario {
  return esObjeto(x) && typeof x.id === "number" && typeof x.nombre === "string";
}

function asegurarUsuario(x: unknown): asserts x is Usuario {
  if (!esUsuario(x)) throw new TypeError("respuesta sin forma de Usuario");
}

const bueno: unknown = { id: 1, nombre: "Ana" };
asegurarUsuario(bueno);
console.log(bueno.nombre.toUpperCase()); // => ANA

try {
  asegurarUsuario({ id: 1, nombre: null });
} catch (error) {
  console.log((error as TypeError).message); // => respuesta sin forma de Usuario
}

function esUsuarioMal(x: unknown): x is Usuario {
  return esObjeto(x) && "id" in x;
}
```

`esUsuario` estrecha dentro de un `if`; `asegurarUsuario` estrecha **todo lo que viene después** de la llamada y lanza si no se cumple. Para una respuesta de API, la segunda suele ser más cómoda: si los datos no tienen la forma esperada, no hay nada razonable que hacer más que fallar pronto y con un mensaje claro.

La última función es el problema de este enfoque: **compila**. El *checker* no comprueba que el cuerpo de un predicado demuestre lo que su tipo afirma; solo que devuelva un `boolean`. `esUsuarioMal` acepta cualquier objeto con `id` y le pone la etiqueta `Usuario`. Un predicado escrito a mano es una aserción `as` con mejor aspecto (capítulo 22), y se desincroniza en cuanto añades un campo a `Usuario` y olvidas la comprobación. La solución es no escribir el tipo y la comprobación por separado.

## Un validador del que sale el tipo

Si describes la forma de los datos **una vez**, como un valor que existe en ejecución, puedes sacar de él las dos cosas: la función que comprueba y, con el `typeof` de tipos y un tipo condicional, el tipo TypeScript. Es lo que construiste a fondo en el proyecto del capítulo 12 y lo que hacen Zod, Valibot o ArkType. La versión mínima cabe en unas líneas:

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

type Validador<T> = (x: unknown, ruta: string) => T;
type Infer<V> = V extends Validador<infer T> ? T : never;

const fallo = (ruta: string, esperado: string): never => {
  throw new TypeError(`${ruta}: se esperaba ${esperado}`);
};
const texto: Validador<string> = (x, ruta) => (typeof x === "string" ? x : fallo(ruta, "texto"));
const numero: Validador<number> = (x, ruta) => (typeof x === "number" ? x : fallo(ruta, "número"));
const lista = <T>(v: Validador<T>): Validador<T[]> => (x, ruta) =>
  Array.isArray(x) ? x.map((e, i) => v(e, `${ruta}[${i}]`)) : fallo(ruta, "lista");
const objeto = <F extends Record<string, Validador<unknown>>>(campos: F): Validador<{ [K in keyof F]: Infer<F[K]> }> =>
  (x, ruta) => {
    if (typeof x !== "object" || x === null) return fallo(ruta, "objeto");
    const fuente = x as Record<string, unknown>;
    const salida: Record<string, unknown> = {};
    for (const [clave, v] of Object.entries(campos)) salida[clave] = v(fuente[clave], `${ruta}.${clave}`);
    return salida as { [K in keyof F]: Infer<F[K]> };
  };

const Usuario = objeto({ id: numero, nombre: texto, roles: lista(texto) });
type Usuario = Infer<typeof Usuario>;
ok<Igual<Usuario, { id: number; nombre: string; roles: string[] }>>();

const u = Usuario(JSON.parse('{"id": 1, "nombre": "Ana", "roles": ["admin"], "extra": true}'), "usuario");
console.log(u); // => { id: 1, nombre: 'Ana', roles: [ 'admin' ] }
try {
  Usuario({ id: 1, nombre: "Eva", roles: ["admin", 7] }, "usuario");
} catch (error) {
  console.log((error as TypeError).message); // => usuario.roles[1]: se esperaba texto
}
```

Tres detalles importan:

- **Una sola fuente de verdad.** `type Usuario = Infer<typeof Usuario>`: el valor y el tipo comparten nombre (viven en espacios distintos, capítulo 10) y no pueden contradecirse. Si añades un campo al esquema, el tipo lo tiene; no hay predicado que olvidar.
- **Devuelve un valor nuevo**, no el de entrada. La propiedad `extra` ha desaparecido: lo que pasa la frontera es exactamente lo que el tipo describe. Es lo que hace Pydantic con `model_validate` y la opción por defecto `extra="ignore"`.
- **Errores con ruta**: `usuario.roles[1]` señala el dato exacto. Cuando una API cambia, esa ruta es la diferencia entre cinco minutos y una tarde.

Los dos `as` de `objeto` son la frontera interna del validador, como en el *router* del capítulo 18: la promesa la hace el tipo de `objeto` y la cumple el bucle. En una librería como Zod, esos `as` están dentro de la librería, revisados y probados, y tu código no tiene ninguno.

## Parsear en lugar de validar

Alexis King resumió la idea en un artículo de 2019, *Parse, don't validate*: una función que **valida** comprueba y devuelve `void` o `boolean`, y el resto del programa tiene que acordarse de que ese dato ya se comprobó. Una función que **parsea** devuelve un valor de un tipo **más preciso** que su entrada, y el tipo recuerda la comprobación por ti.

TypeScript es estructural (capítulo 5): un `string` comprobado como email y uno sin comprobar son el mismo tipo. Una marca (*brand*) los separa:

```ts
declare const marca: unique symbol;
type Email = string & { readonly [marca]: "Email" };

function parsearEmail(entrada: string): Email | null {
  const limpio = entrada.trim().toLowerCase();
  return /^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(limpio) ? (limpio as Email) : null;
}

function enviarBienvenida(destino: Email): string {
  return `Enviado a ${destino}`;
}

const email = parsearEmail("  Ana@Ejemplo.ES ");
console.log(email !== null && enviarBienvenida(email)); // => Enviado a ana@ejemplo.es
enviarBienvenida("sin-validar@ejemplo.es"); // error: TS2345
```

Ahora `enviarBienvenida` no puede recibir un texto sin pasar por `parsearEmail`, y la normalización (minúsculas, sin espacios) va incluida: no hay dos formas del mismo email circulando. El único `as` está en el parser, el único sitio que tiene derecho a fabricar un `Email`. La marca no existe en ejecución (es una propiedad de un símbolo que solo está en el tipo), así que no cuesta nada.

La consecuencia práctica es **dónde** validar: en la frontera, una vez, y convertir allí los datos a los tipos que usa tu aplicación. Un componente de React que recibe un `Usuario` no debería comprobar si `nombre` es `null`; debería poder confiar en que, si tiene un `Usuario`, es uno de verdad. Es la misma arquitectura que FastAPI: Pydantic en la entrada y la salida, y tipos de confianza dentro.

## Tipos generados desde el OpenAPI de FastAPI

FastAPI publica la descripción de tu API en `/openapi.json`, generada desde los modelos Pydantic y las anotaciones de las rutas (*FastAPI por dentro*, capítulo 16). Hay herramientas que convierten ese documento en tipos o en código TypeScript:

```bash
# Solo tipos: un .d.ts con las rutas, los parámetros y las respuestas
npx openapi-typescript http://localhost:8000/openapi.json -o src/api/esquema.d.ts

# Funciones cliente (y hooks de React Query si se configura), tipadas
npx orval --input http://localhost:8000/openapi.json --output src/api/cliente.ts
```

openapi-typescript genera un único fichero de tipos sin código: una interfaz `paths` con una propiedad por ruta y método, y una `components` con los esquemas de Pydantic. De forma resumida (los nombres exactos dependen de la versión), algo con esta forma:

```typescript
export interface paths {
  "/users/{user_id}": {
    get: {
      parameters: { path: { user_id: number } };
      responses: {
        200: { content: { "application/json": components["schemas"]["Usuario"] } };
        422: { content: { "application/json": components["schemas"]["HTTPValidationError"] } };
      };
    };
  };
}
export interface components {
  schemas: {
    Usuario: { id: number; nombre: string; email?: string | null };
  };
}
```

Un cliente como openapi-fetch usa esos tipos para que `cliente.GET("/users/{user_id}", { params: { path: { user_id: 1 } } })` tenga la respuesta tipada; orval, en cambio, genera una función por operación. Es un avance enorme respecto a escribir las interfaces a mano: los tipos siguen al *backend* y el `422` de validación de FastAPI aparece como una respuesta posible.

Pero **siguen siendo tipos**: describen lo que el *backend* decía cuando generaste el fichero. Nada comprueba en ejecución que la respuesta real encaje, y hay muchas formas de que no lo haga: un despliegue del *backend* antes que el del *frontend*, un fichero generado que nadie regeneró, un *proxy* que devuelve HTML con un 502, un modelo de respuesta con `Any` en Python. Por eso conviene:

- **regenerar en CI** y fallar si el fichero cambia sin que nadie lo haya subido;
- **validar en la frontera** las respuestas críticas, generando también validadores (orval y otras herramientas pueden generar esquemas de Zod desde el mismo OpenAPI) o escribiendo los tuyos;
- **tratar los errores** como respuestas tipadas, no como excepciones genéricas.

El capítulo 24 construye ese cliente de extremo a extremo, con el esquema y el validador saliendo del mismo objeto.

## Fechas, `BigInt` y números grandes

JSON tiene cadenas, números, booleanos, `null`, listas y objetos. Nada más. Todo lo demás se transforma al salir y **no vuelve** al entrar:

```ts
const enviado = { creado: new Date(Date.UTC(2026, 10, 30)), saldo: 12345678901234567890 };
const recibido = JSON.parse(JSON.stringify(enviado));
console.log(recibido); // => { creado: '2026-11-30T00:00:00.000Z', saldo: 12345678901234567000 }

try {
  JSON.stringify({ id: 1n });
} catch (error) {
  console.log(error instanceof TypeError); // => true
}

const reviver = (clave: string, valor: unknown): unknown =>
  clave === "creado" && typeof valor === "string" ? new Date(valor) : valor;
const conFecha = JSON.parse('{"creado": "2026-11-30T00:00:00.000Z"}', reviver);
console.log(conFecha.creado instanceof Date); // => true
```

- **Fechas.** Un `Date` se serializa como texto ISO (con `toJSON`) y vuelve como `string`. Si tu interfaz dice `creado: Date`, mientes: llamarás a `.getTime()` sobre una cadena. Pydantic hace lo mismo con `datetime`. Conviértelo en la frontera (con un *reviver* o en tu validador) o mantén el tipo como `string`.
- **Números grandes.** Un número JSON se convierte en un `number` de JavaScript, un `double` con 53 bits de mantisa (*JavaScript por dentro*, capítulo 3). Un `int` de Python mayor que `Number.MAX_SAFE_INTEGER` (2⁵³ − 1), como un identificador de 64 bits de Twitter o de una base de datos, **pierde precisión sin avisar**: `…890` llega como `…000`. La solución habitual es que el *backend* los mande como texto. Pydantic v2 ya lo hace con `Decimal`, que serializa como cadena en modo JSON.
- **`BigInt`.** `JSON.stringify` lanza `TypeError` con un `bigint`: hay que convertirlo antes (con `toString` o un método `toJSON` propio).

ES2026 añadió *JSON.parse source text access* (*JavaScript por dentro*, capítulo 19): el *reviver* recibe un tercer argumento con el texto original del valor, y con él recuperas los dígitos exactos. Funciona en Node 24 y 26, pero la biblioteca de TypeScript 6 y 7 aún no declara ese parámetro (un *reviver* de tres parámetros da TS2345), así que hay que describirlo tú:

```ts
type ReviverConFuente = (this: unknown, clave: string, valor: unknown, contexto: { source?: string }) => unknown;
const parsear = JSON.parse as (texto: string, reviver: ReviverConFuente) => unknown;

const exacto = parsear('{"id": 12345678901234567890}', (clave, valor, contexto) =>
  clave === "id" && contexto.source !== undefined ? BigInt(contexto.source) : valor);
console.log(exacto); // => { id: 12345678901234567890n }
```

Ese `as` es una declaración de algo que el compilador no sabe, como un `.d.ts` escrito a mano (capítulo 19): compruébalo en los entornos donde vaya a ejecutarse antes de confiar en él.

## Errores en `catch`

El valor de un `throw` también cruza una frontera: cualquier código puede lanzar cualquier cosa, no solo un `Error` (*JavaScript por dentro*, capítulo 12). Por eso, con `useUnknownInCatchVariables` (incluido en `strict`), la variable de un `catch` es `unknown`:

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

function mensaje(error: unknown): string {
  if (Error.isError(error)) return error.message;
  if (typeof error === "string") return error;
  return `error desconocido: ${JSON.stringify(error)}`;
}

try {
  throw { codigo: 503 };
} catch (error) {
  ok<Igual<typeof error, unknown>>();
  console.log(mensaje(error)); // => error desconocido: {"codigo":503}
}
console.log(mensaje(new TypeError("sin red"))); // => sin red
```

`Error.isError` (ES2026; está en Node 24 y 26 y en la `lib` `esnext` de la 6 y la 7) es más fiable que `instanceof Error` cuando el error viene de otro *realm* (un `iframe`, un `vm` de Node). Recuerda la asimetría de la primera sección: en `promesa.catch((motivo) => …)` el motivo sigue siendo `any`. Si usas `.catch`, anótalo tú: `.catch((motivo: unknown) => …)`.

## Resumen

- En las fronteras (red, almacenamiento, entorno, mensajes, `throw`) los tipos no se comprueban: se afirman. `JSON.parse`, `Response.json()` y `MessageEvent.data` devuelven `any`.
- `unknown` obliga a demostrar la forma antes de usarla; envuelve cada fuente de `any` en una función que devuelva `unknown`.
- Los predicados de tipo y las funciones de aserción encapsulan la comprobación, pero el *checker* no verifica que digan la verdad.
- Un validador del que sale el tipo (`Infer<typeof esquema>`) da una sola fuente de verdad, devuelve un valor limpio y errores con ruta. Es lo que hacen Zod, Valibot, ArkType o el del capítulo 12, y Pydantic en Python.
- Parsea en lugar de validar: convierte en la frontera a tipos más precisos (con marcas si hace falta) y confía en ellos dentro.
- Los tipos generados desde el OpenAPI de FastAPI son mucho mejores que los escritos a mano, pero siguen sin comprobar nada en ejecución.
- JSON no transporta fechas (vuelven como texto), ni `BigInt` (lanza), ni enteros por encima de 2⁵³ − 1 (pierden precisión).
- La variable de `catch` es `unknown`; el motivo de `.catch` es `any`.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué este código compila, si <code>res.json()</code> podría devolver cualquier cosa?</summary>

```typescript
async function cargar(): Promise<Pedido[]> {
  const res = await fetch("/api/pedidos");
  return res.json();
}
```

Porque `res.json()` devuelve `Promise<any>`, y `any` es asignable a todo (capítulo 8): el *checker* no compara nada. Si la API devuelve `{ "detail": "Not authenticated" }` con un 401, `cargar` devolverá ese objeto con tipo `Pedido[]`, y el error saldrá en el primer `.map`. Además, el código ni siquiera mira `res.ok`. Una versión honesta comprueba el estado y valida:

```ts
interface Pedido { id: number; total: number }

function esPedidos(x: unknown): x is Pedido[] {
  return Array.isArray(x) && x.every((p) => typeof p?.id === "number" && typeof p?.total === "number");
}

async function cargar(url: string): Promise<Pedido[]> {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  const cuerpo: unknown = await res.json();
  if (!esPedidos(cuerpo)) throw new TypeError("respuesta inesperada");
  return cuerpo;
}

const pedidos = await cargar('data:application/json,[{"id":1,"total":30}]');
console.log(pedidos); // => [ { id: 1, total: 30 } ]
const error = await cargar('data:application/json,{"detail":"Not authenticated"}').catch((e: unknown) => e);
console.log(Error.isError(error) && error.message); // => respuesta inesperada
```

Anotar `cuerpo` como `unknown` es lo que activa el error si te saltas la comprobación: con eso, `return cuerpo` sin el predicado ya no compilaría.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe <code>leerEntorno()</code>: valida las variables de entorno al arrancar y devuelve un objeto tipado</summary>

`process.env.PUERTO` es `string | undefined`, y si lo usas sin comprobar, un despliegue sin la variable falla en la primera petición, no al arrancar. Valídalas todas a la vez, al principio, y devuelve un objeto con los tipos ya convertidos: es lo que hace `pydantic-settings` en Python (libro *SQLAlchemy y Pydantic*, capítulo 7).

```ts
interface Config { puerto: number; databaseUrl: string; depuracion: boolean }

function leerEntorno(env: Record<string, string | undefined>): Config {
  const errores: string[] = [];
  const puerto = Number(env.PUERTO ?? "8000");
  if (!Number.isInteger(puerto) || puerto <= 0) errores.push("PUERTO no es un entero positivo");
  const databaseUrl = env.DATABASE_URL;
  if (databaseUrl === undefined || databaseUrl === "") errores.push("falta DATABASE_URL");
  if (errores.length > 0 || databaseUrl === undefined) throw new Error(errores.join("; "));
  return { puerto, databaseUrl, depuracion: env.DEPURACION === "1" };
}

console.log(leerEntorno({ DATABASE_URL: "pg://db" })); // => { puerto: 8000, databaseUrl: 'pg://db', depuracion: false }
try {
  leerEntorno({ PUERTO: "ochenta" });
} catch (error) {
  console.log((error as Error).message); // => PUERTO no es un entero positivo; falta DATABASE_URL
}
```

Recibe `env` como argumento en lugar de leer `process.env` directamente: así se prueba sin tocar el entorno real. Y acumula todos los errores antes de lanzar, para que un despliegue mal configurado diga todo lo que falta de una vez. El `databaseUrl === undefined` repetido en el `if` está para el *checker*: el *narrowing* no puede saber que `errores.length > 0` cubre ese caso.
</details>

<details class="ej" markdown="1">
<summary>3. Tu API FastAPI devuelve <code>{"id": 9007199254740993, "creado": "2026-11-30T10:00:00Z"}</code> y la interfaz del <em>frontend</em> dice <code>{ id: number; creado: Date }</code>. ¿Qué dos bugs hay?</summary>

El primero: `9007199254740993` es mayor que `Number.MAX_SAFE_INTEGER` y `JSON.parse` lo convierte en el `double` más cercano, `9007199254740992`. Si luego pides `/pedidos/9007199254740992`, pides **otro** pedido. El segundo: `creado` llega como texto, así que `pedido.creado.getTime()` lanza un `TypeError`, aunque el tipo diga `Date`.

```ts
const pedido = JSON.parse('{"id": 9007199254740993, "creado": "2026-11-30T10:00:00Z"}');
console.log(pedido.id); // => 9007199254740992
console.log(typeof pedido.creado); // => string
```

Arreglos: que el *backend* serialice los identificadores grandes como texto (en Pydantic, un campo `str` o un serializador propio) y que el *frontend* los trate como `string`; y convertir las fechas en la frontera, en el validador, o tipar `creado: string` y convertir donde se use. Lo que no arregla nada es cambiar la interfaz: el problema no está en los tipos, sino en los datos que cruzan.
</details>
