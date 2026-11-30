# Módulos

Cada `import` pone en marcha una maquinaria que casi nunca miras: localizar un fichero, analizarlo sin ejecutarlo, conectar sus variables con las de otros módulos y, solo al final, ejecutarlo todo en un orden concreto. Cuando algo falla (un `undefined` en un import circular, un `ERR_REQUIRE_ASYNC_MODULE`, una librería que va con `import` pero no con `require`), la causa está en esa maquinaria.

Al terminar este capítulo sabrás cómo funcionan los módulos ECMAScript (ESM) según la especificación, en qué se diferencian de CommonJS, cómo conviven en Node y en qué orden se ejecuta un grafo de módulos, incluso con ciclos y `await` en el nivel superior.

## Antes de los módulos: scripts, IIFE, CommonJS y AMD

JavaScript nació sin módulos. Cada `<script>` se ejecutaba en el **ámbito global**: un `var total` de un fichero era `window.total` y lo podía pisar cualquier otro. El orden de los `<script>` era el único sistema de dependencias. La primera defensa fue la **IIFE** (*Immediately Invoked Function Expression*): envolver el fichero en una función que se llama al momento, para que sus variables vivan en su ámbito (capítulo 6) y solo salga lo que se cuelga de un global:

```javascript
var MiLib = (function () {
  var privado = 0; // nadie lo ve desde fuera
  function incrementar() {
    privado++;
    return privado;
  }
  return { incrementar: incrementar };
})();
```

Las dependencias seguían siendo implícitas. Hacia 2009 llegaron dos soluciones opuestas: **CommonJS** (Node), donde `require()` es una función **síncrona** que lee el fichero, lo ejecuta y devuelve su `module.exports` (perfecto con el disco al lado, inviable en un navegador, donde cada fichero es una petición de red), y **AMD** (RequireJS), asíncrono y pensado para el navegador, pero incómodo de escribir.

ES2015 estandarizó los **módulos ECMAScript**, con `import` y `export` como **sintaxis**, no como funciones. Esa diferencia permite todo lo demás: que el motor conozca las dependencias sin ejecutar nada, que un *bundler* elimine el código que no usas (*tree shaking*, capítulo 23) y que las importaciones sean enlaces vivos y no copias.

## Qué es un módulo ESM

Un módulo ESM es un fichero que el *host* carga como módulo (`<script type="module">`, un `.mjs`, o un `.js` en un paquete con `"type": "module"`). Frente a un script clásico:

- **Siempre en modo estricto**, sin necesidad de `"use strict"`.
- **Ámbito propio**: sus declaraciones no van al objeto global.
- **`this` vale `undefined`** en el nivel superior.
- **Se evalúa una sola vez**: el *host* guarda un **mapa de módulos** por URL resuelta, e importar el mismo fichero desde diez sitios da la misma instancia.
- `import` y `export` solo van en el nivel superior, con especificadores literales: las dependencias salen del análisis sintáctico.

```js
console.log(this); // => undefined
console.log(typeof globalThis.secreto); // => undefined
const secreto = 42;
console.log(secreto); // => 42
```

El mapa de módulos es el equivalente de `sys.modules` en Python (capítulo 17 de *Python por dentro*), pero la clave es la URL resuelta: `./a.mjs` y `./a.mjs?v=2` son dos módulos con dos estados.

## Las tres fases: construcción, enlace y evaluación

Cuando ejecutas `node principal.mjs`, nada de tu código corre hasta que el grafo entero está listo. La especificación separa el trabajo en tres fases.

1. **Construcción**. El *host* lee el punto de entrada, lo analiza y crea un **Source Text Module Record**: el código analizado, los especificadores que importa (`[[RequestedModules]]`), sus entradas de importación y exportación, y un estado (`new`, `unlinked`, `linking`, `linked`, `evaluating`, `evaluating-async`, `evaluated`). Luego resuelve cada especificador, lo lee y repite hasta tener el grafo. Resolver y cargar es trabajo del *host* (por eso Node y el navegador resuelven `"react"` de forma distinta); el registro y las fases siguientes son del lenguaje.
2. **Enlace** (`Link()`). Para cada módulo se crea su **Module Environment Record** (capítulo 6) y cada `import` se conecta con la variable que exporta el otro módulo: no se copia ningún valor, es un **enlace indirecto**. Si importas un nombre que nadie exporta, el `SyntaxError` salta aquí, antes de ejecutar nada. También se inicializan las declaraciones de función; `let`, `const` y `class` quedan en la zona muerta temporal (TDZ).
3. **Evaluación** (`Evaluate()`). Se ejecuta cada módulo en **profundidad, dependencias primero**, en el orden de sus `import`.

Para verlo, prepara tres ficheros que apuntan en un *array* global cuándo se ejecutan:

```js
// archivo: orden/hoja.mjs
globalThis.orden ??= [];
globalThis.orden.push("hoja");
export const valor = 42;
```

```js
// archivo: orden/medio.mjs
import { valor } from "./hoja.mjs";

globalThis.orden.push("medio");
export const doble = valor * 2;
```

```js
console.log(globalThis.orden.join(" → ")); // => hoja → medio
import { doble } from "./orden/medio.mjs";

globalThis.orden.push("principal");
console.log(globalThis.orden.join(" → ")); // => hoja → medio → principal
console.log(doble); // => 84
```

Fíjate en la primera línea: el `console.log` está **antes** del `import` y aun así ya ve `hoja` y `medio`. Los `import` no se ejecutan donde están escritos; se resuelven en la construcción y el enlace, y el cuerpo solo corre cuando sus dependencias ya se han evaluado. Por eso el navegador puede descargar todo el grafo en paralelo antes de ejecutar nada, y Vite o Rollup pueden conocerlo leyendo solo la sintaxis.

## *Live bindings*: importas una variable, no un valor

Como el enlace conecta variables y no copia valores, si el módulo que exporta cambia su variable, quien la importa ve el cambio. Es lo que la especificación llama un *binding* indirecto y la comunidad, *live binding*:

```js
// archivo: contador.mjs
export let cuenta = 0;

export function incrementar() {
  cuenta++;
}
```

```js
import { cuenta, incrementar } from "./contador.mjs";
import * as ns from "./contador.mjs";

console.log(cuenta); // => 0
incrementar();
console.log(cuenta); // => 1
console.log(ns.cuenta); // => 1

try {
  cuenta = 10;
} catch (error) {
  console.log(error.name); // => TypeError
}
try {
  ns.cuenta = 10;
} catch (error) {
  console.log(error.name); // => TypeError
}
console.log(Object.getPrototypeOf(ns)); // => null
```

El enlace es **de solo lectura desde fuera**: solo el módulo dueño puede reasignar `cuenta`. Intentarlo desde quien importa lanza `TypeError` (el mensaje exacto cambia entre Node 24 y 26). El objeto `ns` de `import * as` es un **objeto exótico de espacio de nombres** (*module namespace object*): sin prototipo, no extensible, con una propiedad por exportación que siempre lee el valor actual.

En CommonJS es distinto. `module.exports` es un objeto corriente, y si desestructuras sus propiedades al importar, te quedas con una **copia** del valor en ese momento:

```js
// archivo: contador.cjs
let cuenta = 0;

module.exports = {
  cuenta,
  incrementar() {
    cuenta++;
  },
  leer() {
    return cuenta;
  },
};
```

```js
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const { cuenta, incrementar, leer } = require("./contador.cjs");

incrementar();
console.log(cuenta); // => 0
console.log(leer()); // => 1
```

Es lo que pasa en Python con `from contador import cuenta` (capítulo 17 de *Python por dentro*): el nombre local apunta al objeto que había al importar. ESM es el caso raro: sus imports son alias de la variable original.

## Ciclos y la zona muerta temporal

Los imports circulares son legales en ESM. El recorrido en profundidad marca cada módulo como `evaluating` al entrar; si vuelve a encontrarlo, no lo evalúa otra vez y sigue. La consecuencia es que, en un ciclo, uno de los dos módulos se ejecuta **antes** de que el otro haya inicializado sus variables.

```js
// archivo: ciclo/a.mjs
import { b } from "./b.mjs";

export const a = "valor de a";
export function saludaA() {
  return "hola desde a";
}
globalThis.registro.push(`a ve b = ${b}`);
```

```js
// archivo: ciclo/b.mjs
import { a, saludaA } from "./a.mjs";

globalThis.registro ??= [];
globalThis.registro.push(saludaA());
try {
  globalThis.registro.push(a);
} catch (error) {
  globalThis.registro.push(error.name);
}
export const b = "valor de b";
```

```js
import "./ciclo/a.mjs";

console.log(globalThis.registro); // => [ 'hola desde a', 'ReferenceError', 'a ve b = valor de b' ]
```

El orden es: el principal pide `a`; `a` pide `b`; `b` pide `a`, que ya está `evaluating`, así que `b` se ejecuta primero. En ese momento:

- `saludaA` **funciona**, porque las declaraciones de función se inicializan en la fase de enlace.
- `a` lanza `ReferenceError`: el enlace existe, pero la variable está en la TDZ porque el `const` de `a.mjs` todavía no se ha ejecutado.

En Python, el mismo ciclo da un módulo «parcialmente inicializado» y un `ImportError` o `AttributeError`. En CommonJS es peor: `require` devuelve el `module.exports` a medio construir y lees `undefined` sin error.

La receta es la misma en los tres lenguajes: saca lo compartido a un tercer módulo, o usa lo importado solo dentro de funciones que se llamen después de cargarlo todo. En React, un «Element type is invalid» tras mover ficheros suele ser un ciclo entre un `index.js` que reexporta todo y un componente que importa de ese mismo `index.js`.

## `import()` dinámico

La sintaxis estática no deja importar algo solo cuando se necesita. Para eso existe `import(especificador)` (ES2020), que parece una función pero es una forma sintáctica especial: acepta cualquier expresión, se puede usar en cualquier sitio (también desde CommonJS) y devuelve una **promesa del objeto de espacio de nombres**.

```js
// archivo: pesado.mjs
globalThis.cargado = true;

export default function grafica() {
  return "gráfica lista";
}
```

```js
console.log(globalThis.cargado); // => undefined
const modulo = await import("./pesado.mjs");
console.log(globalThis.cargado); // => true
console.log(modulo.default()); // => gráfica lista

const otraVez = await import("./pesado.mjs");
console.log(otraVez === modulo); // => true
console.log(Object.prototype.toString.call(modulo)); // => [object Module]

try {
  await import("./no-existe.mjs");
} catch (error) {
  console.log(error.code); // => ERR_MODULE_NOT_FOUND
}
```

Por dentro, `import()` lanza las tres fases para ese subgrafo y resuelve la promesa al terminar la evaluación; el mapa de módulos hace que la segunda llamada devuelva el mismo objeto.

Es la base del *code splitting* (capítulo 23): con `React.lazy(() => import("./Grafica.jsx"))`, Vite saca `Grafica` a un fichero aparte que solo se descarga al renderizarla. Si el especificador es una variable, el *bundler* no sabe qué cargar, así que exige patrones reconocibles (``import(`./locales/${idioma}.js`)``).

## `await` en el nivel superior

Desde ES2022, un módulo puede usar `await` fuera de una función. Eso lo hace **asíncrono** (`[[HasTLA]]`): su evaluación devuelve una promesa, y solo los módulos que dependen de él esperan a que se cumpla.

```js
// archivo: tla/config.mjs
globalThis.pasos ??= [];
globalThis.pasos.push("config empieza");
await new Promise((resolve) => setTimeout(resolve, 10));
globalThis.pasos.push("config termina");
export const config = { puerto: 8000 };
```

```js
// archivo: tla/otro.mjs
globalThis.pasos ??= [];
globalThis.pasos.push("otro");
```

```js
import { config } from "./tla/config.mjs";
import "./tla/otro.mjs";

globalThis.pasos.push("principal");
console.log(globalThis.pasos.join(" → ")); // => config empieza → otro → config termina → principal
console.log(config.puerto); // => 8000
```

`config.mjs` empieza, se suspende en su `await`, y la evaluación sigue con `otro.mjs`, que no depende de él. El principal depende de los dos, así que espera. Dos consecuencias:

- Un `await` lento en un módulo muy importado (`await conectarBaseDeDatos()`) retrasa el arranque de todo lo que cuelga de él.
- Un módulo con `await` en el nivel superior **no se puede cargar con `require()`**, que es síncrono y no puede esperar una promesa.

En Python no hay equivalente: un `await` fuera de `async def` es un error, porque alguien tiene que arrancar el bucle con `asyncio.run()`. En JavaScript el bucle de eventos ya está corriendo (capítulo 14).

## `import.meta`

`import.meta` es un objeto propio de cada módulo; la especificación garantiza que existe, pero el contenido lo pone el *host*. En Node:

```js
import { dirname } from "node:path";

console.log(import.meta.url.startsWith("file://")); // => true
console.log(import.meta.filename.endsWith(".mjs")); // => true
console.log(import.meta.dirname === dirname(import.meta.filename)); // => true

const url = import.meta.resolve("./contador.mjs");
console.log(url === new URL("./contador.mjs", import.meta.url).href); // => true
console.log(import.meta.resolve("node:fs")); // => node:fs
```

- `filename` y `dirname` sustituyen a `__filename` y `__dirname`, que no existen en ESM. Son estables desde Node 24.
- `resolve(especificador)` aplica la resolución de Node y devuelve la URL **sin cargar el módulo**. En el navegador también existe y aplica los *import maps*.
- `import.meta.main` (desde Node 24.2) dice si el módulo es el punto de entrada, como `if __name__ == "__main__"`. En Node 24 y 26 aún está marcado como «desarrollo temprano».

En Vite verás `import.meta.env` e `import.meta.hot`: no son de Node ni del lenguaje, los inyecta Vite al transformar tu código.

## CommonJS por dentro

CommonJS no es un mecanismo del lenguaje sino una convención de Node, y su implementación cabe en pocas líneas. `require(ruta)` hace esto:

1. Resuelve la ruta a un nombre de fichero absoluto.
2. Si está en `require.cache`, devuelve su `module.exports` sin ejecutar nada.
3. Si no, crea un objeto `module` con `exports = {}`, lo guarda en la caché **antes** de ejecutarlo (por eso los ciclos devuelven objetos a medio construir) y ejecuta el código del fichero **envuelto en una función**:

```javascript
(function (exports, require, module, __filename, __dirname) {
  // aquí va el contenido del fichero
});
```

4. Devuelve `module.exports`.

Ese envoltorio explica todas las «variables mágicas» de CommonJS: son parámetros. Lo puedes comprobar:

```js
// archivo: interno.cjs
const { basename } = require("node:path");

module.exports = {
  parametros: arguments.length,
  thisEsExports: this === module.exports,
  nombre: basename(__filename),
};
```

```js
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const info = require("./interno.cjs");
console.log(info); // => { parametros: 5, thisEsExports: true, nombre: 'interno.cjs' }

const ruta = require.resolve("./interno.cjs");
console.log(ruta in require.cache); // => true
console.log(require("./interno.cjs") === info); // => true
delete require.cache[ruta];
console.log(require("./interno.cjs") === info); // => false
```

Borrar de `require.cache` obliga a reejecutar el fichero. En ESM el mapa de módulos no se puede vaciar.

La trampa clásica: `exports` es un parámetro que apunta al mismo objeto que `module.exports`. Si lo reasignas, cambias tu variable local, no lo que se exporta:

```js
// archivo: trampa.cjs
exports.a = 1;
exports = { b: 2 };
```

```js
import trampa from "./trampa.cjs";

console.log(trampa); // => { a: 1 }
```

Por eso, para exportar un único valor, se escribe `module.exports = …`.

## Interoperabilidad en Node

Node decide el formato de cada fichero así:

- `.mjs` es siempre ESM y `.cjs`, siempre CommonJS.
- `.js` sigue el campo `"type"` del `package.json` más cercano: `"module"` o `"commonjs"`.
- Si no hay `"type"`, Node intenta CommonJS y, si ve sintaxis de ESM, lo vuelve a analizar como ESM (detección activada por defecto desde Node 22.7). Cuesta un segundo análisis y Node avisa con `MODULE_TYPELESS_PACKAGE_JSON`. Declara siempre el tipo.

### ESM importa CommonJS

Desde ESM puedes importar un `.cjs`: el `default` es su `module.exports`. Para los nombres, Node no puede ejecutar el fichero durante el enlace, así que analiza su texto (`cjs-module-lexer`) buscando patrones como `exports.x = …`. Si no lo reconoce, el nombre no existe:

```js
// archivo: utilidades.cjs
exports.suma = (a, b) => a + b;
exports.PI = 3.14;
```

```js
// archivo: calculado.cjs
function crear() {
  return { x: 1 };
}
module.exports = crear();
```

```js
import utilidades, { suma } from "./utilidades.cjs";

console.log(suma(2, 3)); // => 5
console.log(utilidades.PI); // => 3.14

const calculado = await import("./calculado.cjs");
console.log("x" in calculado); // => false
console.log(calculado.default.x); // => 1
```

Un `import { x } from "./calculado.cjs"` fallaría en el enlace con un `SyntaxError`.

### CommonJS carga ESM: `require(esm)`

Durante años, `require()` de un ESM lanzaba `ERR_REQUIRE_ESM`. Hoy puede cargar ESM **síncrono**: está activado sin opciones desde Node 22.12 y es estable desde Node 24.15 y 25.4, así que funciona sin avisos en las dos versiones de este libro. Devuelve el objeto de espacio de nombres.

```js
// archivo: moderno.mjs
export const formato = "esm";
export default function saludo() {
  return "hola";
}
```

```js
// archivo: espera.mjs
await Promise.resolve();
export const listo = true;
```

```js
// archivo: legado.cjs
const moderno = require("./moderno.mjs");

let error = null;
try {
  require("./espera.mjs");
} catch (e) {
  error = e.code;
}
module.exports = { formato: moderno.formato, saludo: moderno.default(), error };
```

```js
import legado from "./legado.cjs";

console.log(legado); // => { formato: 'esm', saludo: 'hola', error: 'ERR_REQUIRE_ASYNC_MODULE' }
```

Si el grafo del ESM tiene algún `await` de nivel superior, `require` no puede esperar y lanza `ERR_REQUIRE_ASYNC_MODULE`. En ese caso, usa `await import()`.

## `exports` condicionales en `package.json`

El campo `exports` del `package.json` declara la interfaz pública de un paquete. Sirve para:

- **Encapsular**: otra ruta interna da `ERR_PACKAGE_PATH_NOT_EXPORTED`.
- **Elegir fichero según quién importa**: con condiciones como `"import"`, `"require"`, `"node"`, `"browser"`, `"development"` o `"types"` (la usa TypeScript). Node recorre las claves **en el orden en que están escritas** y se queda con la primera que encaja, así que `"default"` va siempre al final.

Crea un paquete a mano en `node_modules` con dos entradas:

```js
// archivo: node_modules/mi-lib/dist/index.mjs
export const formato = "esm";
```

```js
// archivo: node_modules/mi-lib/dist/index.cjs
exports.formato = "cjs";
```

Y su `package.json`, escrito desde un script (además, un `datos.json` para la sección siguiente):

```js
import { writeFileSync } from "node:fs";

const paquete = {
  name: "mi-lib",
  exports: {
    ".": {
      import: "./dist/index.mjs",
      require: "./dist/index.cjs",
    },
  },
};
writeFileSync("node_modules/mi-lib/package.json", JSON.stringify(paquete, null, 2));
writeFileSync("datos.json", JSON.stringify({ version: 3 }));
console.log("paquete listo"); // => paquete listo
```

```js
import { formato } from "mi-lib";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
console.log(formato); // => esm
console.log(require("mi-lib").formato); // => cjs

try {
  await import("mi-lib/dist/index.mjs");
} catch (error) {
  console.log(error.code); // => ERR_PACKAGE_PATH_NOT_EXPORTED
}
```

El mismo paquete da dos ficheros según lo pida `import` o `require`. Es cómodo, pero crea el **riesgo del paquete dual** (*dual package hazard*): si una parte de la aplicación carga la versión ESM y otra la CommonJS, hay **dos instancias** con dos estados (un `instanceof` que falla entre ellas, dos contextos de React). Con `require(esm)`, muchas librerías publican ya solo ESM.

El campo hermano `imports` define alias privados que empiezan por `#` (`"#config": "./src/config.mjs"`), válidos solo dentro del paquete.

## Importar JSON: los atributos de importación

En la web, el tipo lo decide la cabecera `Content-Type`, no la extensión: si un servidor devolviera JavaScript donde esperabas JSON, un `import` ingenuo lo **ejecutaría**. Los **atributos de importación** (ES2025) obligan a declarar qué esperas:

```js
import datos from "./datos.json" with { type: "json" };

console.log(datos); // => { version: 3 }

try {
  await import("./datos.json");
} catch (error) {
  console.log(error.code); // => ERR_IMPORT_ATTRIBUTE_MISSING
}
```

Un módulo JSON solo exporta `default`. La sintaxis antigua `assert { type: "json" }` ya no la admite V8.

## Resumen

- ESM convirtió los módulos en **sintaxis**: el grafo se analiza sin ejecutarlo. Es estricto, con ámbito propio, `this` `undefined` y una evaluación por URL.
- Tres fases: **construcción** (leer y analizar el grafo), **enlace** (crear entornos y conectar imports con exports) y **evaluación** (dependencias primero).
- Los imports son **enlaces vivos** de solo lectura; desestructurar `require` copia valores.
- En un ciclo, las funciones declaradas ya funcionan; `let`/`const` están en la TDZ.
- `import()` devuelve una promesa del espacio de nombres. El `await` de nivel superior retrasa solo a quienes dependen del módulo.
- CommonJS es una función envoltorio con cinco parámetros y una caché. Reasignar `exports` no exporta nada.
- `.mjs`/`.cjs`/`"type"` deciden el formato. `require()` carga ESM síncrono (estable en 24.15 y 26); con `await` de nivel superior, `ERR_REQUIRE_ASYNC_MODULE`.
- `exports` en `package.json` encapsula y elige fichero por condiciones, en orden. Para JSON, `with { type: "json" }`.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. En un ciclo entre <code>a.mjs</code> y <code>b.mjs</code>, ¿por qué una función exportada con <code>export function</code> se puede llamar antes de que su módulo se ejecute, pero una exportada con <code>export const f = () =&gt; …</code> no?</summary>

Porque se inicializan en fases distintas. En el **enlace**, al crear el Module Environment Record, la especificación crea los objetos función de las **declaraciones** de función (el *hoisting* del capítulo 6): en cuanto el enlace termina, la función es válida, aunque su módulo no haya ejecutado ninguna línea.

`export const f = () => …` es una declaración léxica: el enlace crea el *binding* **sin inicializar** (TDZ), y solo se inicializa cuando la evaluación llega a esa línea. Si el otro módulo del ciclo se ejecuta antes y lee `f`, obtiene un `ReferenceError`. Mejor que depender de esta diferencia es romper el ciclo.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe un módulo <code>config.mjs</code> que exporte <code>let modo = "dev"</code> y una función <code>activarProduccion()</code>, y comprueba desde otro módulo que el cambio se ve con un import con nombre y no con una copia hecha al importar.</summary>

```js
// archivo: ejercicio/config.mjs
export let modo = "dev";

export function activarProduccion() {
  modo = "prod";
}
```

```js
import { modo, activarProduccion } from "./ejercicio/config.mjs";

const copia = modo;
activarProduccion();
console.log(modo); // => prod
console.log(copia); // => dev
```

`modo` es un enlace vivo a la variable de `config.mjs`, así que tras la llamada lee `"prod"`. `copia` guardó el valor de ese instante, igual que `const { modo } = require(…)` en CommonJS.
</details>

<details class="ej" markdown="1">
<summary>3. Un compañero publica una librería con <code>"exports": { ".": { "default": "./index.cjs", "import": "./index.mjs" } }</code> y se queja de que desde ESM siempre se carga la versión CommonJS. ¿Qué pasa y cómo se arregla? ¿Qué problema puede aparecer después?</summary>

Node evalúa las condiciones **en el orden en que están escritas** en el objeto y elige la primera que encaja. `"default"` encaja siempre, así que, al ir primera, gana tanto para `import` como para `require`: la condición `"import"` nunca se llega a mirar. El arreglo es ponerla al final:

```json
{
  "exports": {
    ".": {
      "import": "./index.mjs",
      "require": "./index.cjs",
      "default": "./index.mjs"
    }
  }
}
```

Lo que puede aparecer después es el **riesgo del paquete dual**: si la aplicación la importa desde ESM y una dependencia con `require`, habrá dos instancias con estado separado. Si la librería tiene estado, lo más sencillo es publicar solo ESM síncrono (Node 24 y 26 lo cargan también con `require()`) o que la versión ESM sea una fachada que reexporta la CommonJS.
</details>
