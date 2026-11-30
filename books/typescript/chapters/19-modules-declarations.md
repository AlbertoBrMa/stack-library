# Módulos y declaraciones

Casi todos los errores raros de TypeScript en un proyecto real no salen de tu código, sino de la frontera con el código de otros: «Could not find a declaration file for module», un tipo que en tu editor existe y en CI no, dos clases con el mismo nombre que «no son compatibles», un `import` que compila y revienta al ejecutar. Detrás de todos está la misma pregunta: **cuando escribes `import … from "x"`, ¿qué fichero lee tsc para saber los tipos, y es el mismo que cargará Node o tu *bundler*?**

En este capítulo vas a ver cómo resuelve tsc un `import`, qué son los `.d.ts` y de dónde salen, cómo funcionan `@types` y la opción `types`, cómo se importa CommonJS desde ESM, el problema de los paquetes duales, cómo ampliar tipos ajenos y por qué `verbatimModuleSyntax` te obliga a escribir `import type`. Todos los ejemplos montan paquetes falsos en `node_modules/` y los comprueban con tsc y con Node de verdad.

## Cómo resuelve tsc un `import`

El *program* de tsc (capítulo 2) empieza por tus ficheros y, por cada `import`, tiene que encontrar otro fichero: un `.ts` tuyo o una **declaración** (`.d.ts`) de un paquete. Cómo lo busca depende de `moduleResolution`, y la idea de las opciones modernas es **imitar a quien ejecutará el código**:

- `nodenext` (y `node16`, que hoy es casi igual) imita a Node. Cada fichero es ESM o CommonJS según su extensión (`.mts` y `.cts` lo fuerzan) o, para `.ts`, según el campo `type` del `package.json` más cercano, igual que Node con `.js`, `.mjs` y `.cjs` (*JavaScript por dentro*, capítulo 10). En un fichero ESM, las rutas relativas llevan extensión, porque Node la exige.
- `bundler` imita a Vite, esbuild o webpack: lee `exports` de los paquetes, pero permite rutas relativas sin extensión. Va con `module: preserve` (o `esnext`).

```ts
// archivo: lib/dinero.ts
export type Moneda = "EUR" | "USD";
export const simbolo = (m: Moneda): string => (m === "EUR" ? "€" : "$");
```

```ts
// solo-tipos
import { simbolo } from "./lib/dinero"; // error: TS2835
```

```ts
// tsc: --module preserve --moduleResolution bundler
// solo-tipos
import { simbolo } from "./lib/dinero";
console.log(simbolo("USD"));
```

El error TS2835 de `nodenext` dice «Relative import paths need explicit file extensions in ECMAScript imports when '--moduleResolution' is 'node16' or 'nodenext'» y sugiere la extensión. Con `bundler`, el mismo `import` compila. Ninguno de los dos se ejecuta aquí: Node no encuentra `./lib/dinero` sin extensión, que es justo lo que `nodenext` predecía. La regla: elige `nodenext` si Node ejecuta tu código (un backend, una CLI, una librería) y `bundler` si lo empaqueta una herramienta (una app de Vite y React). La `node10` de toda la vida, que no entiende `exports`, está deprecada en la 6 y eliminada en la 7.

Cuando no sabes por qué tsc ha elegido un fichero, `tsc --traceResolution` cuenta paso a paso qué ha mirado. Es la primera herramienta para cualquier error de este capítulo.

## `exports` y la condición `types`

Un paquete moderno declara en `package.json` qué puede importarse con el campo `exports`, y para cada subruta puede dar **condiciones**: qué fichero usar si lo importa ESM (`import`), si lo carga `require` (`require`) o por defecto (`default`). TypeScript añade una condición propia, `types`, que solo mira él. Las condiciones se recorren **en orden** y gana la primera que encaja, así que `types` va siempre la primera dentro de cada rama.

```ts
// archivo: node_modules/contador/package.json
{
  "name": "contador",
  "exports": {
    ".": {
      "import": { "types": "./index.d.mts", "default": "./index.mjs" },
      "require": { "types": "./index.d.cts", "default": "./index.cjs" }
    }
  }
}
```

```ts
// archivo: node_modules/contador/index.mjs
export class Contador { #n = 0; sumar() { return ++this.#n; } }
export const formato = "esm";
```

```ts
// archivo: node_modules/contador/index.cjs
class Contador { #n = 0; sumar() { return ++this.#n; } }
module.exports = { Contador, formato: "cjs" };
```

```ts
// archivo: node_modules/contador/index.d.mts
export declare class Contador { #private; sumar(): number }
export declare const formato: "esm";
```

```ts
// archivo: node_modules/contador/index.d.cts
declare class Contador { #private; sumar(): number }
declare const formato: "cjs";
export { Contador, formato };
```

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

import { Contador, formato } from "contador";
ok<Igual<typeof formato, "esm">>();
console.log(formato, new Contador().sumar()); // => esm 1
```

Como el bloque es ESM, tsc entra por la rama `import`, encuentra `types` y lee `index.d.mts`: `formato` es `"esm"`, que es lo que Node carga también. `exports` además **cierra** el paquete: lo que no está listado no se puede importar.

```ts
// solo-tipos
import { Contador } from "contador/index.mjs"; // error: TS2307
```

tsc da TS2307 («Cannot find module») y Node daría `ERR_PACKAGE_PATH_NOT_EXPORTED`. Si un paquete tiene `exports` pero no da la condición `types`, tsc busca un `.d.ts` junto al fichero JavaScript elegido (`index.mjs` → `index.d.mts`). Los campos `main` y `types` de siempre solo se usan cuando no hay `exports`. Y un `package.json` también puede tener `imports`: alias privados que empiezan por `#` (`"#config": "./config/index.ts"`), que Node y tsc resuelven igual que `exports`; es la forma estándar de evitar `../../..` sin los `paths` de tsconfig, que Node no entiende.

## Los `.d.ts`: tipos sin código

Un fichero de declaraciones solo tiene tipos: firmas con `declare`, interfaces, alias. No genera JavaScript; describe JavaScript que existe en otro sitio. Salen de tres fuentes:

1. **Generados por tsc** con `declaration: true` al compilar una librería escrita en TypeScript (capítulo 4). Es lo mejor: los tipos no pueden desincronizarse del código.
2. **Escritos a mano** por el autor de una librería en JavaScript, dentro del propio paquete.
3. **Escritos por la comunidad** en DefinitelyTyped y publicados como `@types/nombre` (siguiente sección).

Si un paquete no tiene ninguno, con `strict` (en concreto, `noImplicitAny`) importar de él es un error:

```ts
// archivo: node_modules/sin-tipos/package.json
{ "name": "sin-tipos", "type": "module", "exports": "./index.js" }
```

```ts
// archivo: node_modules/sin-tipos/index.js
export function slug(s) { return s.toLowerCase().replaceAll(" ", "-"); }
```

```ts
import { slug } from "sin-tipos"; // error: TS7016
console.log(slug("Hola Mundo")); // => hola-mundo
```

```ts
// tsc: --noImplicitAny false
import { slug } from "sin-tipos";
const n: number = slug("Hola Mundo");
console.log(typeof n); // => string
```

Sin `noImplicitAny`, el módulo entero es `any` y el compilador acepta guardar una cadena en un `number`. Por eso existe el error: te avisa de que ahí no hay tipos. La solución es declarar el módulo en un `.d.ts` tuyo con `declare module "nombre"`. Fíjate en que ese fichero **no** tiene `import` ni `export` en el nivel superior: es un *script*, y sus declaraciones son **ambientales** (globales). Un `tsconfig.json` lo incluiría por `include`; aquí lo añado con una directiva `/// <reference path>`:

```ts
// archivo: tipos/sin-tipos.d.ts
declare module "sin-tipos" {
  export function slug(texto: string): string;
}
```

```ts
/// <reference path="./tipos/sin-tipos.d.ts" />
import { slug } from "sin-tipos";
const n: number = slug("Hola Mundo"); // error: TS2322
console.log(slug("Hola Mundo")); // => hola-mundo
```

Es la misma idea que los ficheros `.pyi` de Python (*Python por dentro*, capítulo 13): tipos separados del código que mypy lee en su lugar. Y comparte su debilidad: nadie comprueba que el `.d.ts` diga la verdad. Si `slug` devolviera un número, tsc no lo sabría nunca.

## `@types`, DefinitelyTyped y la opción `types`

DefinitelyTyped es un repositorio con declaraciones de miles de paquetes JavaScript, publicadas en npm bajo el *scope* `@types` (`@types/node`, `@types/react`, `@types/express`). Es el equivalente de *typeshed* para Python. Cuando importas `"express"` y el paquete no trae tipos, tsc busca también `node_modules/@types/express`.

Hay dos formas de que un `@types` entre en el *program*:

- **Por un `import`** del paquete correspondiente: siempre funciona.
- **Como tipos globales**, sin `import`: `@types/node` declara `process`, `Buffer` o `require`; los de Jest o Vitest, `describe` e `it`. Eso lo controla la opción `types`.

```ts
// archivo: node_modules/@types/falso/index.d.ts
declare var GLOBAL_FALSO: string;
```

```ts
console.log(typeof GLOBAL_FALSO); // error: TS2304
```

```ts
// tsc: --types node,falso
console.log(typeof GLOBAL_FALSO); // => undefined
```

Durante años, tsc cargaba **todos** los paquetes de `node_modules/@types` si no ponías `types`. En mis pruebas con la 6.0.3 y la 7.0.2, sin `types` no carga ninguno: `GLOBAL_FALSO` da TS2304 también sin la opción. Es uno de los cambios de valores por defecto de la 6 (capítulo 3). Si tras migrar desaparecen `describe` o `process`, añade `"types": ["node", "vitest/globals"]` a tu tsconfig. Recuerda que esta declaración es mentira en ejecución: `GLOBAL_FALSO` no existe, y el tipo no lo crea.

Un último mecanismo de los `package.json`, `typesVersions`, permite publicar distintos `.d.ts` según la versión de TypeScript del usuario (`{ ">=5.0": { "*": ["ts5/*"] } }`). Lo comprobé con un paquete falso: la 6.0.3 y la 7.0.2 lo respetan y cada una elige la entrada que encaja con su versión (`--traceResolution` dice «has a 'typesVersions' entry '>=7.0' that matches compiler version '7.0.2'»). Úsalo con cuidado al publicar: una entrada `>=6.0` también la cogerá la 7.

## CommonJS desde ESM: `export =` y sus trampas

Muchos paquetes siguen siendo CommonJS y exportan **un solo valor** con `module.exports = algo`. Sus declaraciones lo expresan con `export =`, una sintaxis exclusiva de los `.d.ts` para CommonJS. Y una función con propiedades se describe con una función y un `namespace` del mismo nombre que se fusionan (*declaration merging*, capítulo 10):

```ts
// archivo: node_modules/viejo/package.json
{ "name": "viejo", "main": "./index.js", "types": "./index.d.ts" }
```

```ts
// archivo: node_modules/viejo/index.js
function sumar(a, b) { return a + b; }
sumar.version = "1.0";
module.exports = sumar;
```

```ts
// archivo: node_modules/viejo/index.d.ts
declare function sumar(a: number, b: number): number;
declare namespace sumar { const version: string; }
export = sumar;
```

```ts
import sumar from "viejo";
console.log(sumar(2, 3), sumar.version); // => 5 1.0

const modulo = await import("viejo");
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};
ok<Igual<typeof modulo.version, string>>();
console.log(Object.keys(modulo)); // => [ 'default', 'module.exports' ]
console.log(typeof modulo.version); // => undefined
```

Desde ESM, Node expone `module.exports` como exportación `default`, y `import sumar from "viejo"` funciona en los dos mundos. Pero fíjate en la segunda mitad: **tsc cree que `version` es una exportación con nombre** y Node no la ofrece. Node descubre las exportaciones con nombre de un módulo CommonJS analizando su código con un *lexer* (`cjs-module-lexer`) que reconoce patrones como `exports.x = …` o `module.exports = { x }`, pero no `sumar.version = …`. Un `import { version } from "viejo"` compila sin error y falla al cargar con «Named export 'version' not found». La salida segura con paquetes CommonJS es importar el `default` y leer las propiedades de él.

La otra sintaxis de CommonJS, `import sumar = require("viejo")`, es legal con `nodenext` incluso en ficheros ESM (tsc la emite con `createRequire`), pero no se puede borrar sin más: con `erasableSyntaxOnly` da TS1294, y Node, al quitar tipos, la rechaza con `ERR_UNSUPPORTED_TYPESCRIPT_SYNTAX`. En código nuevo, no la necesitas.

## Paquetes duales y los tipos dobles

`contador`, el paquete de antes, es **dual**: publica la misma clase como ESM (`index.mjs`) y como CommonJS (`index.cjs`). Si en una aplicación una parte lo importa con `import` y otra (o una dependencia) con `require`, Node carga **los dos ficheros**, y tienes dos clases `Contador` distintas. Es el *dual package hazard*: un `instanceof` falla, un estado en el módulo (una caché, un registro) se duplica.

Y como cada rama tiene su `.d.ts`, TypeScript **ve lo mismo**: dos declaraciones distintas. Con miembros `#privados`, que se comparan de forma nominal (capítulo 5), no son compatibles. Puedes pedir los tipos de la rama CommonJS desde un fichero ESM con el atributo `resolution-mode` (estable desde la 5.3):

```ts
import { createRequire } from "node:module";
import { Contador } from "contador";
import type { Contador as ContadorCjs } from "contador" with { "resolution-mode": "require" };

const require = createRequire(import.meta.url);
const cjs = require("contador");
console.log(cjs.formato, new Contador() instanceof cjs.Contador); // => cjs false

function usar(c: ContadorCjs): number { return c.sumar(); }
usar(new Contador()); // error: TS2345
```

El error en la llamada es TS2345 en la 6 y en la 7. Si en lugar de pasarlo como argumento lo asignas (`const c: ContadorCjs = new Contador()`), la 6.0.3 da TS2322 y la 7.0.2 da un código más específico, TS2719, con un mensaje más útil:

```text
error TS2719: Type '…/node_modules/contador/index").Contador' is not assignable to type '…/node_modules/contador/index").Contador'. Two different types with this name exist, but they are unrelated.
  Property '#private' in type 'Contador' refers to a different member that cannot be accessed from within type 'Contador'.
```

Si ves «Two different types with this name exist» con dos rutas casi iguales, sospecha de un paquete duplicado: dos versiones en `node_modules` o las dos ramas de un paquete dual. `npm ls nombre` lo confirma. La solución está en el paquete (que la rama CommonJS reexporte la ESM con `require(esm)`, disponible sin opciones desde Node 22.12, o publicar solo ESM) o en tu aplicación (cargarlo siempre por el mismo camino).

## Ampliar tipos ajenos

A veces el tipo de una librería es correcto pero incompleto **para tu aplicación**: un *middleware* de autenticación añade `usuario` a la petición, o un *script* de analítica cuelga algo de `window`. Gracias al *declaration merging* de las interfaces, puedes añadir campos sin tocar la librería:

```ts
// archivo: node_modules/mini-express/package.json
{ "name": "mini-express", "type": "module", "exports": { ".": { "types": "./index.d.ts", "default": "./index.js" } } }
```

```ts
// archivo: node_modules/mini-express/index.d.ts
export interface Request { url: string; headers: Record<string, string> }
export type Middleware = (req: Request) => void;
export declare function ejecutar(req: Request, ...pasos: Middleware[]): Request;
```

```ts
// archivo: node_modules/mini-express/index.js
export function ejecutar(req, ...pasos) { for (const paso of pasos) paso(req); return req; }
```

```ts
import { ejecutar, type Middleware } from "mini-express";

declare module "mini-express" {
  interface Request {
    usuario?: { id: number; rol: "admin" | "lector" };
  }
}

declare global {
  interface Window { analytics?: { track(evento: string): void } }
  var configApp: { modo: "dev" | "prod" } | undefined;
}

const autenticar: Middleware = (req) => {
  if (req.headers.authorization === "Bearer secreto") req.usuario = { id: 1, rol: "admin" };
};
const req = ejecutar({ url: "/", headers: { authorization: "Bearer secreto" } }, autenticar);
globalThis.configApp = { modo: "dev" };
console.log(req.usuario?.rol, configApp?.modo); // => admin dev
```

- **`declare module "mini-express"`** dentro de un **módulo** (un fichero con `import` o `export`) es una **ampliación** (*module augmentation*): se fusiona con el módulo real en lugar de sustituirlo. En un *script* sería una declaración ambiental nueva, como la de `sin-tipos`. Así añade Express `req.user` con Passport, o Fastify sus decoradores.
- **`declare global`** amplía el ámbito global desde un módulo: `Window` (para `window.analytics`) o, con `var`, propiedades de `globalThis`. Tiene que ser `var`: `let` y `const` no crean propiedades del objeto global (*JavaScript por dentro*, capítulo 6).

Ojo con lo que prometes: la ampliación es global para todo el programa. `usuario?` (opcional) es honesto, porque no todas las peticiones pasan por `autenticar`; un `usuario` obligatorio sería mentir a todas las rutas sin autenticación.

## `import type` y `verbatimModuleSyntax`

Cuando Node, esbuild o Babel borran los tipos de un fichero, lo hacen **sin mirar los demás** (capítulo 4). Si escribes `import { Moneda, simbolo } from "./lib/dinero.ts"`, ¿cómo saben que `Moneda` es un tipo y hay que quitarlo? No pueden. Si lo dejan, Node falla al cargar: «does not provide an export named 'Moneda'». `verbatimModuleSyntax` resuelve el problema obligándote a marcarlo: lo que lleva `type` se borra entero y lo demás se queda **tal cual** (*verbatim*).

```ts
// solo-tipos
import { Moneda, simbolo } from "./lib/dinero.ts"; // error: TS1484
```

```ts
import { simbolo, type Moneda } from "./lib/dinero.ts";
import type * as Dinero from "./lib/dinero.ts";

const m: Moneda = "EUR";
const otra: Dinero.Moneda = "USD";
console.log(simbolo(m), simbolo(otra)); // => € $
```

TS1484 dice «'Moneda' is a type and must be imported using a type-only import when 'verbatimModuleSyntax' is enabled». El primer bloque no se ejecuta porque Node fallaría exactamente como predice el error. La regla tiene una consecuencia más: `import type` también garantiza que un `import` usado solo por sus tipos **no carga el módulo** en ejecución. Con un paquete pesado que solo usas como tipo (el cliente de base de datos en un fichero de modelos), eso evita ejecutar su código, y en el frontend evita meterlo en el *bundle*.

## Resumen

- `moduleResolution` decide qué fichero lee tsc por cada `import`: `nodenext` imita a Node (ESM o CJS por extensión y `type`, extensiones obligatorias) y `bundler` a Vite o esbuild. `--traceResolution` explica cada decisión.
- `exports` cierra el paquete y elige fichero por condiciones en orden; `types` va la primera. `imports` da alias `#` que Node y tsc entienden.
- Los `.d.ts` son tipos sin código: generados, escritos a mano o de DefinitelyTyped (`@types`). Nadie comprueba que digan la verdad.
- Sin tipos, un paquete da TS7016; arréglalo con `declare module "x"` en un `.d.ts` sin `import`/`export`.
- En mis pruebas, la 6 y la 7 no cargan los `@types` globales si no los listas en `types`.
- `export =` describe `module.exports`; desde ESM, importa el `default`: tsc acepta exportaciones con nombre que Node no detecta.
- Un paquete dual puede cargarse dos veces y dar dos tipos incompatibles («Two different types with this name exist», TS2719 en la 7).
- `declare module` en un módulo amplía; `declare global` amplía lo global. Promete solo lo que sea cierto en todas partes.
- Con `verbatimModuleSyntax`, los tipos se importan con `import type` o `type`, para que borrar tipos fichero a fichero funcione.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Tu librería publica <code>"exports": { ".": { "import": "./dist/index.mjs", "types": "./dist/tipos.d.ts" } }</code>, y en <code>dist/</code> quedó un <code>index.d.mts</code> de una versión antigua. ¿Qué tipos ve el usuario?</summary>

Los antiguos. Las condiciones se evalúan **en orden**: para un `import` desde ESM gana `import`, y tsc busca un `.d.mts` junto a `./dist/index.mjs`. Como lo encuentra, `tipos.d.ts` no se mira nunca:

```ts
// archivo: node_modules/mala/package.json
{ "name": "mala", "exports": { ".": { "import": "./dist/index.mjs", "types": "./dist/tipos.d.ts" } } }
```

```ts
// archivo: node_modules/mala/dist/index.mjs
export const version = "2.0";
```

```ts
// archivo: node_modules/mala/dist/index.d.mts
export declare const version: number;
```

```ts
// archivo: node_modules/mala/dist/tipos.d.ts
export declare const version: string;
```

```ts
import { version } from "mala";
const n: number = version;
console.log(typeof n); // => string
```

Sin el `index.d.mts` sobrante, tsc sí habría llegado a `tipos.d.ts`: `--traceResolution` muestra «Failed to resolve under condition 'import'» y prueba la siguiente condición. Es una tolerancia de tsc que Node no tiene, y por eso el fallo depende de qué ficheros haya en `dist/`. La solución es poner `types` la primera, o anidarla en cada rama como en `contador`. Herramientas como «Are the types wrong?» (`@arethetypeswrong/cli`) comprueban estas combinaciones antes de publicar.
</details>

<details class="ej" markdown="1">
<summary>2. Declara los tipos de un paquete sin tipos, <code>colores</code>, que exporta <code>mezclar(a, b)</code> y una constante <code>PALETA</code></summary>

Un `.d.ts` ambiental (sin `import` ni `export` en el nivel superior) con `declare module`:

```ts
// archivo: node_modules/colores/package.json
{ "name": "colores", "type": "module", "exports": "./index.js" }
```

```ts
// archivo: node_modules/colores/index.js
export const PALETA = ["rojo", "azul"];
export function mezclar(a, b) { return `${a}+${b}`; }
```

```ts
// archivo: tipos/colores.d.ts
declare module "colores" {
  export type Color = "rojo" | "azul";
  export const PALETA: readonly Color[];
  export function mezclar(a: Color, b: Color): string;
}
```

```ts
/// <reference path="./tipos/colores.d.ts" />
import { mezclar, PALETA, type Color } from "colores";
const [a, b] = PALETA as readonly [Color, Color];
console.log(mezclar(a, b)); // => rojo+azul
mezclar("rojo", "verde"); // error: TS2345
```

En un proyecto, el fichero iría en una carpeta incluida por `include` (por ejemplo, `src/types/colores.d.ts`) en lugar de la directiva `reference`. Y si la librería es pública, considera mandar las declaraciones a DefinitelyTyped o, mejor, al propio paquete.
</details>

<details class="ej" markdown="1">
<summary>3. Una IA te propone, para tipar <code>req.user</code> en Express, escribir <code>(req as any).user</code> en cada ruta. ¿Qué harías en su lugar?</summary>

Una ampliación del módulo, en un solo sitio y opcional, porque solo existe tras el *middleware* de autenticación. En los tipos actuales de Express (`@types/express`), `Request` se amplía a través del espacio de nombres global `Express`, que está pensado para eso:

```typescript
// src/types/express.d.ts
import type { Usuario } from "../modelos/usuario.ts";

declare global {
  namespace Express {
    interface Request {
      user?: Usuario;
    }
  }
}
```

No lo puedo comprobar aquí porque `@types/express` no está instalado, pero es el mismo mecanismo que `mini-express` en este capítulo. Ventajas frente a `as any`: un solo sitio que revisar, el resto del objeto `req` sigue comprobado y el compilador te obliga a tratar el caso sin usuario (`req.user?.id`). Si quieres que las rutas protegidas tengan `user` obligatorio, crea un tipo `RequestAutenticado = Request & { user: Usuario }` y un *middleware* que lo compruebe en ejecución: la promesa la respalda código, no una aserción.
</details>
