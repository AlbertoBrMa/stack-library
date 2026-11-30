# Del .ts al .js

Entre el `.ts` que escribes y lo que se ejecuta siempre hay una traducción. Puede hacerla `tsc`, Vite con esbuild o Node al vuelo, y no hacen exactamente lo mismo. Esas diferencias explican errores que parecen absurdos: un `enum` que funciona con `tsc` y rompe Node, un `import` de un tipo que revienta en un sitio y no en otro, un `const enum` que se comporta distinto según la herramienta.

Vas a ver qué hace el *emit* con el JavaScript que genera `tsc` de verdad (la 7.0 y la 6.0 dan la misma salida en todos los ejemplos), cómo borra los tipos Node, por qué existen `isolatedModules` y `erasableSyntaxOnly`, qué son los `.d.ts` y cómo funcionan los *source maps*.

## Borrar tipos: el caso normal

En el caso normal, `tsc` no traduce nada: **quita** lo que es de TypeScript y deja el resto. Este fichero, `api.ts`, nos servirá para todo el capítulo:

```ts
export interface Pedido {
  id: number;
  total: number;
}

export function totalConIva(p: Pedido, iva = 0.21) {
  return Math.round(p.total * (1 + iva) * 100) / 100;
}

const monedas = ["EUR", "USD"] as const;
export const monedaPorDefecto = monedas[0];
export const crear = (id: number): Pedido => ({ id, total: 100 });
console.log(totalConIva(crear(1)), monedaPorDefecto); // => 121 EUR
```

Con `target: esnext`, la 7 y la 6 emiten:

```javascript
export function totalConIva(p, iva = 0.21) {
    return Math.round(p.total * (1 + iva) * 100) / 100;
}
const monedas = ["EUR", "USD"];
export const monedaPorDefecto = monedas[0];
export const crear = (id) => ({ id, total: 100 });
console.log(totalConIva(crear(1)), monedaPorDefecto);
```

La interfaz ha desaparecido entera, igual que las anotaciones y el `as const`. El cuerpo de las funciones es el mismo texto, reformateado por el *printer* del compilador (sangría de cuatro espacios). Es lo que prometían los objetivos de diseño del capítulo 1: JavaScript limpio y reconocible, sin coste en ejecución.

Recuerda también lo que contaba el capítulo 2: `tsc` emite **aunque haya errores de tipos**, porque borrar una anotación no depende de que sea correcta. Si quieres que no escriba nada cuando hay errores, `noEmitOnError`. Un detalle que cambió en la 7: con `--noEmit` y errores, `tsc` termina con código de salida 1 en la 7.0 y con 2 en la 6.0 (en mis pruebas; con *emit*, las dos devuelven 2). Si tu CI comprueba el código exacto en lugar de «distinto de cero», revísalo al migrar.

## Adaptar la sintaxis a `target`

Si `target` es anterior a la sintaxis que usas, el *emitter* la reescribe con construcciones más antiguas (*downleveling*). Con este fichero:

```ts
export interface Config {
  puerto?: number;
  host?: { nombre: string };
}

export function puerto(c: Config): number {
  return c.puerto ?? 8000;
}

export const host = (c: Config) => c.host?.nombre;
console.log(puerto({}), host({ host: { nombre: "api" } })); // => 8000 api
```

con `target: es2019` (`??` y `?.` son de ES2020), `tsc` emite:

```javascript
export function puerto(c) {
    var _a;
    return (_a = c.puerto) !== null && _a !== void 0 ? _a : 8000;
}
export const host = (c) => { var _a; return (_a = c.host) === null || _a === void 0 ? void 0 : _a.nombre; };
```

Con `target: es2021` sale tal cual (`c.puerto ?? 8000`). Fíjate en dos detalles: la variable temporal `_a` evita evaluar `c.puerto` dos veces (podría ser un *getter* con efectos), y `void 0` es la forma segura de escribir `undefined` en el JavaScript antiguo, donde `undefined` se podía redefinir.

Cuando la traducción necesita una función auxiliar, `tsc` la escribe al principio de **cada** fichero que la use. Un campo privado `#valor` con `target: es2021` (son de ES2022) se convierte en un `WeakMap` más dos *helpers*, `__classPrivateFieldGet` y `__classPrivateFieldSet`, de unas diez líneas entre los dos, copiados en cada fichero. Para no repetirlos está `importHelpers`, que los importa del paquete `tslib`. La lección práctica: el `target` debe ser el del entorno más antiguo donde se ejecuta **de verdad** el código. Un `target` bajo innecesario hace el JavaScript más lento y más grande, y en un *frontend* con Vite ni siquiera se usa: allí transpila esbuild con su propio `build.target`.

`target` no añade *polyfills*: transforma **sintaxis** (`??`, `class`, `async`), no **API** (`Array.prototype.at`, `Object.groupBy`). Si usas una API que el entorno no tiene, el compilador solo lo detecta si `lib` describe bien ese entorno (capítulo 3).

## Lo que no es JavaScript: `enum`, `namespace` y *parameter properties*

Hay sintaxis de TypeScript que no se puede borrar porque **tiene significado en ejecución**. Son anteriores al principio de «no añadir nada en ejecución» del capítulo 1, y `tsc` las convierte en código:

```typescript
export enum Rol {
  Admin,
  Lector = "lector",
}

export const enum Direccion {
  Arriba = 1,
  Abajo,
}
export const d = Direccion.Abajo;

export namespace Fechas {
  export const formato = "dd/mm/aaaa";
}

export class Repositorio {
  constructor(private readonly url: string, public intentos = 3) {}
}
```

```javascript
export var Rol;
(function (Rol) {
    Rol[Rol["Admin"] = 0] = "Admin";
    Rol["Lector"] = "lector";
})(Rol || (Rol = {}));
export const d = 2 /* Direccion.Abajo */;
export var Fechas;
(function (Fechas) {
    Fechas.formato = "dd/mm/aaaa";
})(Fechas || (Fechas = {}));
export class Repositorio {
    url;
    intentos;
    constructor(url, intentos = 3) {
        this.url = url;
        this.intentos = intentos;
    }
}
```

(Este bloque no se puede comprobar con las opciones del libro, que incluyen `erasableSyntaxOnly`; lo he compilado a mano.) Cada pieza merece un comentario:

- **`enum`** se convierte en una función que se ejecuta al momento (una IIFE) y rellena un objeto. En los miembros numéricos hace una **asignación doble**: `Rol[Rol["Admin"] = 0] = "Admin"` guarda `Rol.Admin === 0` y `Rol[0] === "Admin"` (el *mapeo inverso*; los de cadena no lo tienen). Por eso `Object.keys(Rol)` devuelve `["0", "Admin", "Lector"]`.
- **`const enum`** no genera nada: cada uso se sustituye por su valor (`2 /* Direccion.Abajo */`). Para eso, `tsc` necesita saber cuánto vale `Direccion.Abajo` al compilar **este** fichero, aunque el `enum` esté declarado en otro. Guarda esa idea para la sección siguiente.
- **`namespace`** es otra IIFE que rellena un objeto: el patrón de módulos de antes de ESM.
- **Las *parameter properties*** declaran el campo y lo asignan. `private` y `readonly` desaparecen: en ejecución, `url` es un campo público normal (capítulo 10).

Hoy, la alternativa a `enum` es un objeto `as const` y un tipo derivado de él. Es JavaScript normal, se borra sin transformaciones y te da los mismos nombres en ejecución y en el nivel de tipos:

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

export const Rol = {
  Admin: "admin",
  Lector: "lector",
} as const;
export type Rol = (typeof Rol)[keyof typeof Rol];

ok<Igual<Rol, "admin" | "lector">>();
const r: Rol = Rol.Admin;
console.log(r, Object.keys(Rol)); // => admin [ 'Admin', 'Lector' ]
```

El valor `Rol` y el tipo `Rol` conviven con el mismo nombre porque viven en espacios distintos (valores y tipos), como el `typeof` doble del capítulo 1. El capítulo 13 explica `keyof` y el acceso indexado que usa la línea del tipo.

**Decoradores.** Hay dos sistemas. Los **antiguos** (`experimentalDecorators`), una propuesta que el estándar nunca adoptó, se traducen a llamadas a un *helper* `__decorate`; con `emitDecoratorMetadata` añaden metadatos de tipos, la única vez que `tsc` emite información de tipos en ejecución (la base de NestJS o TypeORM). Los **estándar** (TC39, desde TypeScript 5.0) son JavaScript: con `target: esnext`, `tsc` los deja tal cual, y con uno anterior los traduce con *helpers* como `__esDecorate`. En mis pruebas, Node 26 no los ejecuta ni en un `.ts` ni en el `.js` emitido (`SyntaxError: Invalid or unexpected token`): V8 aún no los implementa.

## El *type stripping* de Node

Desde la 23.6 (y en las 24 y 26, donde ya es estable), `node app.ts` funciona sin opciones. La documentación de Node lo explica en una frase: «Node.js will replace TypeScript syntax with whitespace, and no type checking is performed». Lo hace con Amaro, una librería del propio proyecto Node basada en el analizador de SWC compilado a WebAssembly (`process.versions.amaro` da `1.1.11` en Node 24 y 26). Y lo puedes ver con `stripTypeScriptTypes`, de `node:module`, la misma función que usa por dentro:

```ts
import { stripTypeScriptTypes } from "node:module";

const fuente = [
  'import type { X } from "./x.ts";',
  "class A { declare b: string; private c = 1; }",
  "const n = 1 satisfies number;",
].join("\n");
console.log(JSON.stringify(stripTypeScriptTypes(fuente))); // => "                                \nclass A {                            c = 1; }\nconst n = 1                 ;"

for (const codigo of ["enum E { A }", "class P { constructor(private x: number) {} }"]) {
  try {
    stripTypeScriptTypes(codigo);
  } catch (error) {
    console.log((error as { code?: string }).code); // => ERR_UNSUPPORTED_TYPESCRIPT_SYNTAX
  }
}
```

El `import type` entero, el campo con `declare`, el modificador `private` y el `satisfies` se han convertido en espacios; el `enum` y la *parameter property* dan `ERR_UNSUPPORTED_TYPESCRIPT_SYNTAX`, porque borrarlos cambiaría lo que hace el programa. La misma documentación lista lo que no admite: `enum`, `namespace` con código, *parameter properties* y alias de `import` (`import x = require(...)`), y aclara que los decoradores dan error de análisis.

Sustituir por espacios en lugar de reescribir tiene una ventaja concreta: cada carácter sigue en su línea y su columna, así que las trazas de error apuntan al sitio correcto del `.ts` sin *source maps* (la documentación lo dice: «source maps are unnecessary for correct line numbers in stack traces»). Y tiene límites que conviene conocer:

- **Node ignora `tsconfig.json`.** No transforma `paths`, no baja la sintaxis a otro `target`, no lee `jsx`.
- **No comprueba tipos.** Es borrar y ejecutar. La comprobación sigue siendo `tsc --noEmit` en el editor y en CI.
- **Los `import` necesitan extensión** (`./util.ts`), y **los tipos tienen que importarse con `type`**: sin él, Node trata el `import` como un valor y falla en ejecución al no encontrar la exportación.
- **No hay opción para transformar.** Node 24 tiene `--experimental-transform-types` para ejecutar `enum` y compañía; Node 26 la eliminó («bad option»).

esbuild, SWC y Babel (con su *preset* de TypeScript) hacen algo intermedio: borran tipos **y** transforman `enum`, `namespace` y *parameter properties* como `tsc`, pero tampoco comprueban tipos y también trabajan fichero a fichero. Escriben un JavaScript nuevo en lugar de rellenar con espacios, así que necesitan *source maps* para que las trazas apunten al `.ts`. Así funciona Vite: esbuild transpila cada fichero en milisegundos y la comprobación de tipos queda para `tsc --noEmit` (capítulo 23).

## Fichero a fichero: por qué existen `isolatedModules` y `erasableSyntaxOnly`

Todo lo anterior tiene una consecuencia: casi todas las herramientas que transpilan TypeScript, salvo `tsc`, **ven un fichero cada vez y no tienen *checker***. Para la mayor parte del código da igual, porque borrar una anotación no depende de otros ficheros. Pero hay dos casos en que sí depende.

**El primero: saber si lo que importas es un tipo.** Con este fichero:

```typescript
import { Usuario, VERSION } from "./tipos.js";

const u: Usuario = { id: VERSION };
console.log(u);
```

`tsc`, que tiene el program entero, sabe que `Usuario` es una interfaz y la quita del `import` (*import elision*):

```javascript
import { VERSION } from "./tipos.js";
const u = { id: VERSION };
console.log(u);
```

Un transpilador que solo ve este fichero no sabe si `Usuario` es un tipo o un valor. Si lo deja, el JavaScript importa algo que no existe y ESM falla al enlazar el módulo; si lo quita, puede quitar un valor. La salida es marcar los tipos en el propio `import`, y eso es lo que exige `verbatimModuleSyntax` (capítulo 3): lo que lleva `type` se borra y lo demás se queda **tal cual**. Con la opción activa, `tsc` emite exactamente eso, sin adivinar:

```typescript
import { type Usuario, VERSION } from "./tipos.js";
import { type Usuario as Otro } from "./tipos.js";
import type { Usuario as Tercero } from "./tipos.js";
```

```javascript
import { VERSION } from "./tipos.js";
import {} from "./tipos.js";
```

La segunda línea es coherente: el `import` sin `type` delante se conserva aunque quede vacío, porque importar un módulo puede tener efectos y la regla es no adivinar. (Sin `verbatimModuleSyntax`, `tsc` la quitaría.)

**El segundo: `const enum` entre ficheros.** Para sustituir `Nivel.Alto` por `2`, hay que leer el otro fichero:

```typescript
// nivel.ts
export const enum Nivel {
  Bajo = 1,
  Alto = 2,
}
// usa.ts
import { Nivel } from "./nivel.js";
console.log(Nivel.Alto);
```

Sin `isolatedModules`, `tsc` emite `console.log(2 /* Nivel.Alto */);` en `usa.js` y un `nivel.js` vacío (`export {};`). Con `isolatedModules`, se comporta como lo haría un transpilador de un solo fichero: no sustituye nada, conserva el `import` y emite el `enum` como uno normal en `nivel.js`. Las dos salidas funcionan por separado, pero mezclarlas (compilar una librería sin la opción y consumirla con esbuild) rompe: el consumidor importa `Nivel` de un `nivel.js` vacío. Por eso `isolatedModules` (y `verbatimModuleSyntax`, que la implica) da error en los casos donde el resultado dependería de otro fichero, como reexportar un tipo sin `export type`.

`erasableSyntaxOnly` va un paso más allá y prohíbe todo lo que necesita transformarse (`enum`, `namespace` con código, *parameter properties*, `import =`). Con ella, la salida de `tsc` (con `target: esnext`), la de esbuild y la de Node coinciden: todas son «el mismo texto sin los tipos».

## Los `.d.ts`: los tipos sin el código

Cuando publicas una librería, el JavaScript no basta: quien la use necesita los tipos. Con `declaration: true`, `tsc` genera junto a cada `.js` un **fichero de declaraciones** `.d.ts`, con las firmas sin los cuerpos. Para el `api.ts` del principio, la 7 y la 6 generan:

```typescript
export interface Pedido {
    id: number;
    total: number;
}
export declare function totalConIva(p: Pedido, iva?: number): number;
export declare const monedaPorDefecto: "EUR";
export declare const crear: (id: number) => Pedido;
```

`declare` significa «esto existe en ejecución, pero aquí no está su código». Fíjate en `iva?: number`: el valor por defecto se ha convertido en un parámetro opcional, y el tipo de retorno de `totalConIva`, que no estaba anotado, ha salido de la **inferencia**. También `monedaPorDefecto: "EUR"` es un tipo inferido a partir de `monedas[0]`. Para escribir estos tipos, `tsc` necesita el *checker* entero: generar `.d.ts` no es borrar, es calcular.

Ahí entra **`isolatedDeclarations`** (5.5): obliga a anotar todo lo exportado cuyo tipo no sea evidente, de forma que los `.d.ts` se puedan generar **fichero a fichero y sin *checker***, igual que el JavaScript. Ganan las herramientas (esbuild, oxc o el propio `tsc` pueden generar declaraciones en paralelo) y los monorepos grandes, donde los `.d.ts` de una librería se pueden escribir sin esperar a comprobar las que dependen de ella. Con la opción, el mismo fichero da estos errores, y aquí sí hay una diferencia entre versiones:

```text
-- TypeScript 7.0
api.ts(7,10): error TS9013: Expression type can't be inferred with --isolatedDeclarations.
api.ts(11,14): error TS9010: Variable must have an explicit type annotation with --isolatedDeclarations.

-- TypeScript 6.0
api.ts(6,17): error TS9007: Function must have an explicit return type annotation with --isolatedDeclarations.
api.ts(11,14): error TS9010: Variable must have an explicit type annotation with --isolatedDeclarations.
```

Las dos se quejan de lo mismo (el retorno de `totalConIva` y el tipo de `monedaPorDefecto`, que necesita mirar `monedas`), pero la 7 señala la expresión del `return` con TS9013 y la 6, el nombre de la función con TS9007. `crear` no da error porque su retorno está anotado (`: Pedido`). La solución, en las dos, es anotar: `function totalConIva(...): number` y `export const monedaPorDefecto: "EUR" = monedas[0]`.

`declarationMap` genera además un `.d.ts.map`, que permite al «ir a la definición» del editor de quien usa tu librería saltar a tu `.ts` en lugar de al `.d.ts`. El capítulo 19 trata los `.d.ts` escritos a mano, `declare module` y cómo se publican.

## *Source maps*

Cuando el JavaScript emitido no coincide carácter a carácter con el fuente, un error en ejecución apunta a una línea del `.js` que no es la que escribiste. Un ***source map*** es la tabla de correspondencias entre posiciones del `.js` y del `.ts`. Con `sourceMap: true`, `tsc` escribe un `api.js.map` y añade al final del `.js` el comentario que lo enlaza:

```javascript
console.log(totalConIva(crear(1)), monedaPorDefecto);
//# sourceMappingURL=api.js.map
```

```json
{"version":3,"file":"api.js","sourceRoot":"","sources":["../api.ts"],"names":[],"mappings":"AAKA,MAAM,UAAU,WAAW,CAAC,CAAS,EAAE,GAAG,GAAG,IAAI;IAC/C,..."}
```

`mappings` (que he recortado) codifica, línea a línea del `.js`, trozos de la forma «la columna X de esta línea viene de la línea Y, columna Z del fuente número N», en un formato compacto: cada número es relativo al anterior y se escribe en base 64 con longitud variable (VLQ). La primera entrada, `AAKA`, se lee como «columna 0 del `.js`, fuente 0, línea 5 del fuente (contando desde 0), columna 0»: la primera línea del `.js` (`export function totalConIva`) viene de la sexta del `.ts`, porque las cinco de la interfaz desaparecieron.

Los navegadores y Node (con `--enable-source-maps`) leen estos mapas para traducir las trazas de error. Con `inlineSourceMap` el mapa va dentro del propio `.js` en base 64, e `inlineSources` incluye también el texto del `.ts`, útil cuando el fuente no se despliega. Con el *type stripping* de Node no hacen falta, como has visto: las posiciones ya coinciden.

## Resumen

- En el caso normal, el *emit* **borra** los tipos y deja el resto del texto. `tsc` emite aunque haya errores de tipos (salvo `noEmitOnError`).
- `target` decide qué sintaxis se reescribe (`??`, `?.`, `#privado`…), a veces con *helpers* que `importHelpers` saca a `tslib`. No añade *polyfills*.
- `enum`, `namespace`, *parameter properties* y los decoradores antiguos generan código. `const enum` se sustituye por su valor, lo que exige leer otro fichero. La alternativa moderna a `enum` es un objeto `as const` con su tipo derivado.
- Node sustituye los tipos por espacios (Amaro, sobre SWC): conserva posiciones, ignora `tsconfig.json`, no comprueba tipos y rechaza la sintaxis que no se puede borrar. Node 26 eliminó `--experimental-transform-types`. Los decoradores estándar aún no se ejecutan.
- esbuild, SWC y Babel transpilan fichero a fichero sin *checker*. Por eso existen `isolatedModules`, `verbatimModuleSyntax` (los tipos se importan con `type`) y `erasableSyntaxOnly`.
- `declaration` genera los `.d.ts` con ayuda del *checker*; `isolatedDeclarations` obliga a anotar lo exportado para generarlos fichero a fichero. La 7 y la 6 dan códigos distintos (TS9013 frente a TS9007) para el mismo problema.
- Los *source maps* traducen posiciones del `.js` al `.ts`; el campo `mappings` usa VLQ en base 64.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué <code>Object.keys</code> de un <code>enum Estado { Activo, Inactivo }</code> devuelve cuatro claves y el de un <code>enum</code> con valores de cadena no?</summary>

Por el mapeo inverso. Para un miembro numérico, `tsc` emite `Estado[Estado["Activo"] = 0] = "Activo"`: la asignación interior guarda `Estado.Activo = 0` y devuelve `0`, y la exterior guarda `Estado[0] = "Activo"`. El objeto acaba con las claves `"0"`, `"1"`, `"Activo"` e `"Inactivo"`. Para miembros de cadena se emite solo `Estado["Activo"] = "activo"`, sin mapeo inverso: con cadenas no tendría sentido (una clave podría chocar con el nombre de otro miembro).

Se nota al iterar (un `<select>` construido con `Object.keys(Estado)` muestra opciones de más) y al validar (`Object.values(Estado).includes(x)` acepta `"Activo"`). Con un objeto `as const` no pasa.
</details>

<details class="ej" markdown="1">
<summary>2. Tu equipo quiere ejecutar el servidor con <code>node src/main.ts</code>. Usa <code>stripTypeScriptTypes</code> para escribir una función que diga si un fragmento de código se puede ejecutar así.</summary>

`stripTypeScriptTypes` lanza un error con código `ERR_UNSUPPORTED_TYPESCRIPT_SYNTAX` cuando encuentra sintaxis que no se puede borrar, y `SyntaxError` si el código no se puede analizar. Basta con capturarlo:

```ts
import { stripTypeScriptTypes } from "node:module";

function esBorrable(codigo: string): boolean {
  try {
    stripTypeScriptTypes(codigo);
    return true;
  } catch (error) {
    if ((error as { code?: string }).code === "ERR_UNSUPPORTED_TYPESCRIPT_SYNTAX") return false;
    throw error;
  }
}

console.log(esBorrable("const x: number = 1;")); // => true
console.log(esBorrable("namespace N { export const a = 1; }")); // => false
console.log(esBorrable("declare namespace N { const a: number; }")); // => true
console.log(esBorrable("import fs = require('node:fs');")); // => false
```

El tercer caso muestra el matiz de «`namespace` con código»: un `declare namespace` solo describe tipos y se borra entero. En un proyecto, `erasableSyntaxOnly` hace esta comprobación en todo el código, con errores en el editor (capítulo 3).
</details>

<details class="ej" markdown="1">
<summary>3. Una librería interna exporta un <code>export const enum Permiso { Leer = 1, Escribir = 2 }</code>. Funciona en los proyectos que compilan con <code>tsc</code>, pero en la aplicación de Vite <code>Permiso.Leer</code> es <code>undefined</code> en ejecución. ¿Qué ocurre y cómo lo arreglas?</summary>

La librería se compiló con `tsc` sin `isolatedModules`, así que su JavaScript **no contiene** el `enum`: `tsc` sustituyó cada uso interno por su valor y emitió el módulo vacío. Su `.d.ts` sí declara el `const enum`. En un proyecto que compila con `tsc`, el compilador lee el `.d.ts` y sustituye `Permiso.Leer` por `1` en el código del consumidor, y todo funciona. Vite transpila con esbuild fichero a fichero: no lee el `.d.ts` de la librería, deja `Permiso.Leer` como acceso a una propiedad y, en ejecución, el objeto importado no tiene esa propiedad.

Hay varias salidas, de mejor a peor:

- Cambiar el `const enum` de la librería por un objeto `as const` con su tipo derivado (como en este capítulo). Existe en ejecución y funciona con cualquier herramienta.
- Si debe seguir siendo un `enum`, que sea uno normal (sin `const`), o compilar la librería con `preserveConstEnums` para que el objeto se emita.
- Activar `isolatedModules` (o `verbatimModuleSyntax`) en el proyecto que consume para que el compilador avise del problema; en la librería, `erasableSyntaxOnly` lo habría evitado desde el principio.

La regla general para librerías: lo que exportas tiene que existir en el JavaScript que publicas, porque no sabes con qué herramienta lo consumirán.
</details>
