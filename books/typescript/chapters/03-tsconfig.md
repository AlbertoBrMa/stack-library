# tsconfig por dentro

El mismo fichero `.ts` puede compilar sin errores en un proyecto y dar veinte en otro. La diferencia está en `tsconfig.json`: qué se comprueba, qué JavaScript se da por supuesto, cómo se buscan los módulos y qué sintaxis se admite. Casi siempre lo heredas de una plantilla y no lo miras hasta que algo raro pasa: un `import` que falla en Node pero no en Vite, un `undefined` que el compilador no vio venir, un «deprecated» al actualizar.

Vas a ver qué hace cada opción importante, comprobándolo con el compilador, qué quitó la 7 y qué cambió la 6, y terminarás con tres configuraciones recomendadas (Node, Vite con React y una librería). Los ejemplos del libro se comprueban con `--strict --module nodenext --verbatimModuleSyntax --erasableSyntaxOnly` y alguna opción más; un bloque que empieza por `// tsc:` añade o desactiva opciones para enseñar su efecto.

## Cómo se lee un tsconfig.json

`tsc -p .` (o `tsc` sin argumentos) busca `tsconfig.json` en el directorio, lo lee y construye el *program* (capítulo 2). El fichero tiene dos partes:

- **`compilerOptions`**: cómo comprobar y cómo emitir.
- **Qué ficheros**: `files` (lista explícita), `include` (patrones, por defecto `**/*`) y `exclude` (patrones que se quitan de `include`; no impide que un fichero entre si otro lo importa).

Con **`extends`** heredas de otro fichero (tuyo o de un paquete como `@tsconfig/node24`) y sobrescribes lo que quieras. Las opciones se fusionan una a una; `files`, `include` y `exclude` se sustituyen enteros. Para ver la configuración resultante, `--showConfig`:

```json
{
  "extends": "./tsconfig.base.json",
  "compilerOptions": {
    "noUncheckedIndexedAccess": false,
    "noEmit": true
  }
}
```

```text
$ tsc -p . --showConfig
{
    "compilerOptions": {
        "noEmit": true,
        "noUncheckedIndexedAccess": false,
        "strict": true,
        "target": "es2022",
        "types": []
    },
    "files": [
        "./src/a.ts"
    ],
    "include": [
        "src"
    ]
}
```

(Salida de la 7; la 6 da lo mismo en otro orden.) Un cambio de la 6 que sorprende: `tsc src/a.ts` con un `tsconfig.json` en el directorio es ahora un error (TS5112, «tsconfig.json is present but will not be loaded if files are specified on commandline»). Antes se ignoraba el `tsconfig.json` en silencio; si es lo que quieres, añade `--ignoreConfig`.

## Qué activa `strict`

`strict` es un interruptor que activa una familia de opciones. Desde la 6 está **activado por defecto**, y en la 6 y la 7 la familia es esta (en `tsc --help --all`, cada una dice «default: `true`, unless `strict` is `false`»):

| Opción | Qué comprueba |
|---|---|
| `noImplicitAny` | Error si algo queda `any` porque no se pudo inferir (un parámetro sin tipo) |
| `noImplicitThis` | Error si `this` queda `any` en una función |
| `strictNullChecks` | `null` y `undefined` son tipos propios, no asignables a todo |
| `strictFunctionTypes` | Los parámetros de funciones se comparan de forma contravariante |
| `strictBindCallApply` | `bind`, `call` y `apply` comprueban los argumentos |
| `strictPropertyInitialization` | Las propiedades de clase deben inicializarse en el constructor |
| `strictBuiltinIteratorReturn` | Los iteradores nativos devuelven `undefined`, no `any`, al terminar |
| `useUnknownInCatchVariables` | La variable de `catch` es `unknown`, no `any` |

`alwaysStrict` (emitir `"use strict"` y analizar como modo estricto de JavaScript) era parte de la familia; en la 6 pasó a estar siempre activo (ponerlo a `false` está deprecado en la 6 y eliminado en la 7). Puedes desactivar una opción concreta sin renunciar al resto: `"strict": true, "strictPropertyInitialization": false`.

Este bloque reúne un error de casi cada una:

```ts
// solo-tipos
function doble(x) { // error: TS7006
  return x * 2;
}

function longitud(s: string | null) {
  return s.length; // error: TS18047
}

class Contador {
  valor: number; // error: TS2564
}

try {
  JSON.parse("{");
} catch (e) {
  console.log(e.message); // error: TS18046
}

function nombre() {
  return this.nombre; // error: TS2683
}

function sumar(a: number, b: number) {
  return a + b;
}
sumar.call(null, 1, "2"); // error: TS2345
```

Por orden: `x` sería `any` implícito; `s` puede ser `null` («'s' is possibly 'null'»); `valor` nunca se asigna; `e` es `unknown` y no puedes leer `.message` sin comprobar antes qué es; `this` no tiene tipo en una función suelta; y `call` comprueba los argumentos como una llamada normal.

`strictNullChecks` es la que más cambia el lenguaje (el ejercicio 1 enseña qué pasa sin ella). `strictFunctionTypes` merece su propia explicación, porque es la que hace que los tipos de función se comparen bien. Un manejador que solo sabe tratar clics no puede ocupar el lugar de uno que recibe clics **o** teclas:

```ts
type Manejador = (e: MouseEvent | KeyboardEvent) => void;
const soloRaton = (e: MouseEvent): void => console.log(e.clientX);

const m: Manejador = soloRaton; // error: TS2322

interface ConMetodo {
  manejar(e: MouseEvent | KeyboardEvent): void;
}
const objeto: ConMetodo = { manejar: soloRaton }; // aceptado: sintaxis de método
console.log(typeof m, typeof objeto.manejar); // => function function
```

Quien llame a `m` puede pasarle un `KeyboardEvent`, que no tiene `clientX`, y el compilador lo rechaza. Pero la misma asignación pasa si el miembro se declara con **sintaxis de método** (`manejar(e): void`) y no como propiedad (`manejar: (e) => void`): los métodos siguen siendo bivariantes, a propósito, para que `Array<Perro>` sea asignable a `Array<Animal>` (capítulo 9).

Un detalle de este error que cambia entre versiones: la línea más profunda del mensaje dice `Type 'MouseEvent | KeyboardEvent' is not assignable…` en la 6 y `Type 'KeyboardEvent | MouseEvent'…` en la 7. Es el orden estable de las uniones que la 7 necesita para comprobar en paralelo (capítulo 2): no cambia el tipo, solo cómo se escribe.

`strictBuiltinIteratorReturn` (añadida en la 5.6) es la más reciente: el valor de un iterador nativo terminado es `undefined`, y con la opción el tipo lo dice:

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

const resultado = [1, 2].values().next();
if (resultado.done) {
  ok<Igual<typeof resultado.value, undefined>>(); // sin la opción, sería any
}
console.log(resultado.value); // => 1
```

(`Igual` es el ayudante que presenta el capítulo 6: compila solo si los dos tipos son idénticos.)

## Más allá de `strict`

Algunas opciones no están en `strict` porque romperían demasiado código existente, pero en un proyecto nuevo conviene activarlas. Las más útiles, en un bloque:

```ts
// tsc: --noUncheckedIndexedAccess --exactOptionalPropertyTypes --noImplicitOverride --noFallthroughCasesInSwitch --noPropertyAccessFromIndexSignature
const nombres = ["ana", "luis"];
const primero = nombres[0];
console.log(primero.toUpperCase()); // error: TS18048

interface Opciones {
  timeout?: number;
}
const opciones: Opciones = { timeout: undefined }; // error: TS2375

class Base {
  saludar(): string {
    return "hola";
  }
}
class Hija extends Base {
  saludar(): string { // error: TS4114
    return "buenas";
  }
}

function nivel(n: number): string {
  switch (n) {
    case 1: // error: TS7029
      console.log("uno");
    case 2:
      return "pocos";
    default:
      return "muchos";
  }
}

const cabeceras: Record<string, string> = { host: "example.com" };
console.log(cabeceras.host); // error: TS4111
console.log(opciones, new Hija().saludar(), nivel(3), cabeceras["host"]); // => { timeout: undefined } buenas muchos example.com
```

- **`noUncheckedIndexedAccess`**: leer por índice de un array o de un `Record<string, T>` da `T | undefined`. Sin ella, `nombres[5]` es `string` (un agujero del capítulo 22). A veces molesta, pero caza fallos reales.
- **`exactOptionalPropertyTypes`**: `timeout?: number` significa «puede no estar», no «puede ser `undefined`». Importa en `"timeout" in opciones` o en un `{ ...defecto, ...opciones }`, donde un `undefined` explícito pisa el valor por defecto (capítulo 5).
- **`noImplicitOverride`**: sobrescribir obliga a escribir `override`; si alguien renombra el método de la base, la hija deja de sobrescribirlo y el compilador lo detecta (capítulo 10).
- **`noFallthroughCasesInSwitch`**: un `case` que no termina en `return`, `break` o `throw` y cae en el siguiente es un error.
- **`noPropertyAccessFromIndexSignature`**: las claves que vienen de una firma de índice se leen con corchetes (`cabeceras["host"]`), para que se note que pueden no existir; las propiedades declaradas, con punto.

Del mismo estilo son `noImplicitReturns` y `noUnusedLocals`/`noUnusedParameters` (estas, mejor en el *linter*).

## `target` y `lib`: qué JavaScript existe

`target` dice para qué versión de JavaScript se emite: si es anterior a la sintaxis que usas, `tsc` la transforma (capítulo 4). Desde la 6, por defecto es `es2025`, y lo mínimo, `es2015`.

`lib` dice qué **declaraciones** de la librería estándar existen: qué métodos tiene `Array`, si hay `document`. Si no lo pones, se deduce de `target` (más el DOM). Sirve para describir el entorno real; un servidor, por ejemplo, no tiene `document`:

```ts
// tsc: --lib es2022
const ultimo = [1, 2, 3].findLast((n: number) => n < 3); // error: TS2550
const hayDom = typeof document !== "undefined"; // error: TS2584
console.log(ultimo, hayDom); // => 2 false
```

`findLast` es de ES2023: con `lib: es2022` no existe para el compilador («Property 'findLast' does not exist on type 'number[]'. Do you need to change your target library?»), aunque Node lo ejecute. Al revés es más peligroso: **`lib` no añade *polyfills***. Si declaras `esnext` y el código corre en un navegador antiguo, el compilador te deja usar `toSorted` y el navegador fallará.

## `module` y `moduleResolution`: cómo se encuentran los `import`

Aquí están casi todos los problemas de configuración reales, porque hay varios mundos con reglas distintas (*JavaScript por dentro*, capítulo 10): Node con ESM, Node con CommonJS y los *bundlers*. Dos opciones lo controlan:

- **`module`**: qué sistema de módulos se emite y con qué reglas de interoperabilidad. Los valores modernos: `nodenext` (o fijos: `node16`, `node18`, `node20`), `esnext` y `preserve`.
- **`moduleResolution`**: cómo un especificador (`"./util.js"`, `"react"`) se convierte en un fichero. Quedan `nodenext` y `node16`, que imitan a Node, y `bundler`. Por defecto, `nodenext` si `module` lo es, y si no, `bundler`.

Con **`nodenext`**, el compilador aplica las reglas de Node al pie de la letra:

- Cada fichero es ESM o CommonJS según su extensión (`.mts`/`.cts`) o, para `.ts`, según el campo `type` del `package.json` más cercano.
- En ESM, los `import` relativos **necesitan extensión**: la del fichero de salida (`./util.js`) o, si ejecutas los `.ts` directamente, la del fuente (`./util.ts`, con `allowImportingTsExtensions` o `rewriteRelativeImportExtensions`).
- Los paquetes se resuelven con el campo `exports` de su `package.json`, con las condiciones `types`, `import` (o `require`) y `node`.

```ts
// archivo: lib/suma.ts
export function suma(a: number, b: number): number {
  return a + b;
}
```

```ts
// solo-tipos
import { suma } from "./lib/suma"; // error: TS2835
console.log(suma(1, 2));
```

El error TS2835 dice «Relative import paths need explicit file extensions in ECMAScript imports when '--moduleResolution' is 'node16' or 'nodenext'. Did you mean './lib/suma.js'?». Es el mismo error que daría Node en ejecución (`ERR_MODULE_NOT_FOUND`), solo que antes.

Con **`bundler`**, las reglas son las de Vite, esbuild o webpack: los `import` relativos pueden ir sin extensión, se prueban `.ts`, `.tsx`, `.d.ts` y `index`, y `exports` se lee con las condiciones `import` y `types` (sin `node`). El mismo `import` compila:

```ts
// tsc: --module preserve --moduleResolution bundler
// solo-tipos
import { suma } from "./lib/suma";
console.log(suma(1, 2));
```

Sin ejecutar, porque Node no lo encontraría: es justo la diferencia. **Elige según quién ejecuta el código**: si lo carga Node (servidor, CLI, scripts), `nodenext`; si pasa por un *bundler* (React con Vite), `module: preserve` con `bundler`. Con `bundler` en un proyecto de Node, el compilador acepta `import` que fallarán en ejecución.

`--traceResolution` enseña el orden de búsqueda; para un paquete `fechas` con `exports`, con `nodenext` (resumido):

```text
Resolving in ESM mode with conditions 'import', 'types', 'node'.
Loading module 'fechas' from 'node_modules' folder, target file types: TypeScript, JavaScript, Declaration, JSON.
Found 'package.json' at './node_modules/fechas/package.json'.
Entering conditional exports.
Matched 'exports' condition 'types'.
Using 'exports' subpath '.' with target './dist/index.d.ts'.
File './node_modules/fechas/dist/index.d.ts' exists - use it as a name resolution result.
```

Con `bundler`, las condiciones son solo `'import', 'types'`. El capítulo 19 entra a fondo en `exports` y los paquetes duales.

## `verbatimModuleSyntax`, `isolatedModules` y `erasableSyntaxOnly`

Mucho código TypeScript lo transpilan herramientas que miran **un fichero cada vez** y sin *checker* (esbuild, SWC, Babel, Node). Para borrar los tipos sin ver los demás ficheros, cada uno tiene que dejar claro qué es tipo y qué es valor. Estas opciones prohíben lo que no se puede resolver así (capítulo 4):

- **`isolatedModules`**: error en lo que un transpilador de un solo fichero no puede compilar bien, como reexportar un tipo sin `type` o usar un `const enum` de otro fichero.
- **`verbatimModuleSyntax`** (5.0): más simple y más estricta. Lo que lleva `type` se borra; lo demás se queda **tal cual**. Por eso exige `import type` (o `import { type X }`) para todo lo que sea solo tipo. Implica las comprobaciones de `isolatedModules`.
- **`erasableSyntaxOnly`** (5.8): prohíbe la sintaxis de TypeScript que genera código (`enum`, `namespace` con código, *parameter properties*, `import x = require()`). Es la que garantiza que Node puede ejecutar tus `.ts` borrando tipos.

```ts
// archivo: lib/tipos.ts
export interface Usuario {
  id: number;
}
export const VERSION = 1;
```

```ts
// solo-tipos
import { Usuario, VERSION } from "./lib/tipos.ts"; // error: TS1484
export { Usuario } from "./lib/tipos.ts"; // error: TS1205

enum Color { // error: TS1294
  Rojo,
}
console.log(VERSION, Color.Rojo);
```

```ts
import { type Usuario, VERSION } from "./lib/tipos.ts";
export type { Usuario } from "./lib/tipos.ts";

const Color = { Rojo: 0 } as const;
const u: Usuario = { id: VERSION };
console.log(u, Color.Rojo); // => { id: 1 } 0
```

En el primero, el `import` de `Usuario` sin `type` se quedaría en el JavaScript y Node no encontraría esa exportación («'Usuario' is a type and must be imported using a type-only import when 'verbatimModuleSyntax' is enabled»); la reexportación, igual; y el `enum` no se puede borrar («This syntax is not allowed when 'erasableSyntaxOnly' is enabled»). El segundo es la versión correcta, con un objeto `as const` en lugar del `enum`.

## `types`, `skipLibCheck`, `rootDir` y compañía

- **`types`**: qué paquetes de `@types` se cargan sin importarlos. Desde la 6, **por defecto es `[]`** (antes, todo `node_modules/@types`, incluido el `describe` de Jest en tu código de producción). En un proyecto de Node hay que pedir `"types": ["node"]` o `process` no existe (TS2591: «Cannot find name 'process'. Do you need to install type definitions for node?…»). `["*"]` recupera lo antiguo.
- **`skipLibCheck`**: no comprobar los `.d.ts`. Ahorra tiempo y evita errores en tipos de terceros que no puedes arreglar; tu **uso** de esos tipos sí se comprueba.
- **`rootDir`** y **`outDir`**: de dónde salen y adónde van los `.js`. Desde la 6, `rootDir` por defecto es el directorio del `tsconfig.json`, no «el directorio común de los fuentes»; si tus fuentes están en `src` y emites a `dist`, sin `rootDir` obtienes un error (TS5011: «The common source directory of 'tsconfig.json' is './src'. The 'rootDir' setting must be explicitly set to this or another path to adjust your output's file layout»).
- **`noUncheckedSideEffectImports`**: desde la 6 está activo por defecto. Un `import "./estilos.css"` que no se resuelve a ningún fichero conocido es un error (TS2882: «Cannot find module or type declarations for side-effect import of './estilos.css'»). En Vite lo resuelven los tipos de `vite/client`, o un `declare module "*.css";` en un `.d.ts`.

## Lo que la 6 deprecó y la 7 quitó

La 6 es la versión de transición: depreca lo que la 7 elimina y cambia varios valores por defecto. Sus deprecaciones son errores (TS5107 y TS5101: «Option 'target=ES5' is deprecated and will stop functioning in TypeScript 7.0») que se silencian con `"ignoreDeprecations": "6.0"`. En la 7 no hay forma de silenciarlos; con el mismo `tsconfig.json` antiguo dice:

```text
tsconfig.json(3,15): error TS5108: Option 'target=ES5' has been removed. Please remove it from your configuration.
tsconfig.json(4,25): error TS5108: Option 'moduleResolution=node10' has been removed. Please remove it from your configuration.
tsconfig.json(6,5): error TS5102: Option 'baseUrl' has been removed. Please remove it from your configuration.
  Use '"paths": {"*": ["./*"]}' instead.
```

He comprobado que la 7.0 rechaza y la 6.0 depreca: `target: es5`, `downlevelIteration`, `moduleResolution: node10` y `classic`, `module: amd`, `umd`, `system` y `none`, `baseUrl`, `outFile`, `esModuleInterop: false` y `alwaysStrict: false`. La migración razonable: subir a la 6, arreglar todo **sin** `ignoreDeprecations` y pasar a la 7.

Y los valores por defecto que cambiaron en la 6 (y mantiene la 7): `strict: true`, `module: esnext`, `target: es2025`, `types: []`, `rootDir` en el directorio del `tsconfig.json`, `noUncheckedSideEffectImports: true`, `libReplacement: false` y `esModuleInterop` siempre activo. Si un proyecto «se rompe» al actualizar sin haber cambiado una línea, mira primero esta lista.

## Tres configuraciones recomendadas

Estas tres compilan con la 7 y con la 6 (probadas con un proyecto mínimo de cada tipo).

**Un servicio de Node** que ejecuta los `.ts` directamente en desarrollo y compila a `dist` para producción:

```json
{
  "compilerOptions": {
    "target": "es2024",
    "module": "nodenext",
    "types": ["node"],
    "rootDir": "src",
    "outDir": "dist",
    "erasableSyntaxOnly": true,
    "verbatimModuleSyntax": true,
    "rewriteRelativeImportExtensions": true,
    "noUncheckedIndexedAccess": true,
    "exactOptionalPropertyTypes": true,
    "noImplicitOverride": true,
    "skipLibCheck": true
  },
  "include": ["src"]
}
```

`nodenext` porque lo ejecuta Node; `erasableSyntaxOnly` para que `node src/main.ts` funcione; `rewriteRelativeImportExtensions` para escribir `import "./util.ts"` y que el `dist/main.js` emitido diga `./util.js` (comprobado). `target`, el de la versión de Node más antigua donde despliegas.

**Una aplicación de React con Vite**, donde `tsc` solo comprueba y Vite (con esbuild) transpila:

```json
{
  "compilerOptions": {
    "target": "es2022",
    "lib": ["es2023", "dom", "dom.iterable"],
    "module": "preserve",
    "moduleResolution": "bundler",
    "jsx": "react-jsx",
    "noEmit": true,
    "allowImportingTsExtensions": true,
    "verbatimModuleSyntax": true,
    "noUncheckedIndexedAccess": true,
    "noFallthroughCasesInSwitch": true,
    "skipLibCheck": true,
    "types": ["vite/client"]
  },
  "include": ["src"]
}
```

`bundler` y `preserve` porque los `import` los resuelve Vite; `noEmit` porque `tsc` solo comprueba; `dom` porque corre en el navegador; `jsx: react-jsx` para el *runtime* automático de JSX (capítulo 21); `vite/client` para `import.meta.env` y los `import` de CSS (en mi prueba, sin Vite instalado, lo sustituí por un `declare module "*.css"`).

**Una librería publicada en npm**, que la consumirán proyectos con cualquiera de las dos configuraciones anteriores:

```json
{
  "compilerOptions": {
    "target": "es2022",
    "module": "nodenext",
    "rootDir": "src",
    "outDir": "dist",
    "declaration": true,
    "declarationMap": true,
    "sourceMap": true,
    "isolatedDeclarations": true,
    "verbatimModuleSyntax": true,
    "skipLibCheck": true,
    "types": []
  },
  "include": ["src"]
}
```

`nodenext` aunque la consuman *bundlers*: lo que resuelve en Node resuelve en un *bundler*, pero no al revés. `declaration` y `declarationMap` generan los `.d.ts` y permiten saltar a tu fuente con «ir a la definición»; `isolatedDeclarations` obliga a anotar lo exportado para generar los `.d.ts` fichero a fichero (capítulo 4). El `exports` del `package.json` apuntará con la condición `types` a `dist/index.d.ts` (capítulo 19).

## Resumen

- `extends` hereda opción a opción; `--showConfig` enseña el resultado.
- `strict` (activado por defecto desde la 6) agrupa `noImplicitAny`, `noImplicitThis`, `strictNullChecks`, `strictFunctionTypes`, `strictBindCallApply`, `strictPropertyInitialization`, `strictBuiltinIteratorReturn` y `useUnknownInCatchVariables`. `alwaysStrict` ya no se puede desactivar.
- Fuera de `strict` merecen la pena `noUncheckedIndexedAccess`, `exactOptionalPropertyTypes`, `noImplicitOverride` y `noFallthroughCasesInSwitch`.
- `target` decide qué sintaxis se transforma; `lib` qué declaraciones existen. `lib` no añade *polyfills*.
- `moduleResolution: nodenext` imita a Node (extensiones obligatorias en ESM, `exports` con condición `node`); `bundler` imita a Vite y compañía. Elige según quién ejecuta el código.
- `verbatimModuleSyntax` exige `import type` para los tipos; `erasableSyntaxOnly` prohíbe `enum`, `namespace` con código y *parameter properties*. Las dos hacen el código transpilable fichero a fichero.
- La 6 cambió valores por defecto (`types: []`, `rootDir`, `noUncheckedSideEffectImports`…) y depreca lo que la 7 elimina (`target: es5`, `node10`, `baseUrl`, `outFile`, módulos AMD/UMD/System…).

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un proyecto tiene <code>"strict": true, "strictNullChecks": false</code>. ¿Está en modo estricto? ¿Qué errores dejará pasar?</summary>

Tiene activadas todas las opciones de la familia `strict` **menos** `strictNullChecks`, porque las opciones individuales mandan sobre el interruptor. Y es justo la más importante: sin ella, `null` y `undefined` son asignables a cualquier tipo, así que el compilador no distingue `string` de «`string` o nada». Dejará pasar cualquier acceso a una propiedad de algo que puede ser `null`: el resultado de `document.querySelector`, un `Map.get`, un `find` que no encuentra nada, un campo opcional de una respuesta de la API.

```ts
// tsc: --strictNullChecks false
const usuarios = [{ id: 1, nombre: "Ana" }];
const encontrado = usuarios.find((u) => u.id === 2); // para el compilador, { id; nombre }
try {
  console.log(encontrado.nombre);
} catch (e) {
  console.log(e instanceof TypeError); // => true
}
```

Con `strictNullChecks`, `encontrado` sería `{ id: number; nombre: string } | undefined` y el `console.log` daría error. Activarla en un proyecto grande saca cientos de errores; lo habitual es ir arreglando por carpetas, con `@ts-expect-error` temporales (capítulo 22).
</details>

<details class="ej" markdown="1">
<summary>2. Escribe una función <code>primeroOr(lista, defecto)</code> que compile con <code>noUncheckedIndexedAccess</code> y devuelva el primer elemento o el valor por defecto.</summary>

Con la opción, `lista[0]` es `T | undefined`, así que hay que tratar el caso de que no exista. El operador `??` lo hace en una línea y el compilador estrecha el tipo a `T`.

```ts
// tsc: --noUncheckedIndexedAccess
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

function primeroOr<T>(lista: readonly T[], defecto: T): T {
  const primero = lista[0];
  ok<Igual<typeof primero, T | undefined>>();
  return primero ?? defecto;
}

console.log(primeroOr([3, 4], 0), primeroOr([], "vacío")); // => 3 vacío
```

Un matiz: si `T` puede incluir `undefined` (una lista de `number | undefined`), `??` no distingue «no hay primer elemento» de «el primer elemento es `undefined`». Si esa diferencia importa, comprueba `lista.length > 0` en lugar de mirar el valor.
</details>

<details class="ej" markdown="1">
<summary>3. Tu <em>frontend</em> con Vite usa <code>moduleResolution: bundler</code> y compartes una carpeta <code>shared/</code> de tipos y utilidades con un pequeño servidor de Node que la importa. En Vite todo funciona; en Node, <code>ERR_MODULE_NOT_FOUND</code>. ¿Qué pasa y cómo lo organizas?</summary>

Con `bundler`, el compilador acepta `import { x } from "./fechas"` sin extensión, porque Vite la resuelve. Node no: en ESM exige la ruta exacta. El compilador no avisa porque aplica las reglas del *bundler*.

La solución es comprobar `shared/` con las reglas **más estrictas**, las de Node: su propio `tsconfig.json` con `module: nodenext` y los `import` con extensión (`./fechas.ts` o `./fechas.js`). Vite entiende las dos formas, así que el *frontend* sigue funcionando. Con *project references* (capítulo 23), cada parte se comprueba con su configuración y `tsc -b` las compila en orden.
</details>
