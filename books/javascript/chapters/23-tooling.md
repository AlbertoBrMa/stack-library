# Lo que hacen las herramientas con tu código

El JavaScript que escribes casi nunca es el que se ejecuta. Entre tu editor y el navegador hay un transpilador que quita los tipos y el JSX, un *bundler* que junta cientos de módulos en unos pocos ficheros, un minificador que renombra tus variables a una letra y un *source map* que permite al depurador deshacer todo lo anterior. Con Vite, todo eso pasa al guardar, y no lo ves.

Este capítulo abre esa caja: qué hace un transpilador paso a paso (con uno pequeño escrito a mano), en qué se diferencia de un *polyfill*, cómo construye un *bundler* el grafo de módulos, por qué el *tree shaking* depende de ESM y de `sideEffects`, qué hay dentro de un *source map*, qué hace Vite en desarrollo frente a producción y cómo ejecuta Node tus ficheros `.ts`. En el capítulo siguiente construirás tu propio *bundler*.

## Por qué tu código no llega tal cual

Hay tres problemas, y cada herramienta resuelve uno:

1. **Sintaxis que el destino no entiende.** Ningún navegador entiende JSX ni anotaciones de tipos, y uno antiguo tampoco `??`. Lo resuelve un **transpilador**: traduce código fuente a código fuente.
2. **Muchos módulos.** Aunque los navegadores cargan ESM nativo, pedir cada módulo por separado es una cascada de peticiones: el navegador solo descubre los `import` de un módulo al descargarlo. Lo resuelve un ***bundler***, que junta los módulos en pocos ficheros.
3. **Tamaño.** Cada byte se descarga, se analiza y se compila en cada visita. Lo resuelven el ***tree shaking*** (quitar lo que no se usa) y el **minificador**.

Los **source maps** son el puente de vuelta.

## Un transpilador por dentro: texto, AST, texto

Babel, SWC, esbuild y Oxc trabajan igual en lo esencial, y como el *parser* de V8 (capítulo 2):

1. **Análisis léxico**: el texto se parte en *tokens*.
2. **Análisis sintáctico**: los *tokens* se organizan en un **AST** (árbol de sintaxis abstracta) según la gramática, con sus precedencias y asociatividades.
3. **Transformación**: se recorre el árbol y se sustituyen nodos. Un *plugin* de Babel es eso: una función que se llama por cada nodo de un tipo (un *visitor*).
4. **Generación**: el árbol se vuelve a escribir como texto, y opcionalmente se genera el *source map*.

Este transpilador minúsculo entiende sumas, productos y potencias, y convierte `**` (ES2016) en `Math.pow`, como haría uno para un navegador anterior a 2016:

```js
const tokenizar = (codigo) => codigo.match(/\*\*|\d+|\w+|[+*]/g);

function analizar(tokens) {
  let i = 0;
  const primario = () => {
    const t = tokens[i++];
    return /^\d/.test(t) ? { tipo: "Numero", valor: Number(t) } : { tipo: "Nombre", nombre: t };
  };
  const potencia = () => {
    const base = primario();
    if (tokens[i] !== "**") return base;
    i++;
    return { tipo: "Binaria", op: "**", izq: base, der: potencia() }; // asocia por la derecha
  };
  const binaria = (siguiente, op) => () => {
    let izq = siguiente();
    while (tokens[i] === op) {
      i++;
      izq = { tipo: "Binaria", op, izq, der: siguiente() };
    }
    return izq;
  };
  return binaria(binaria(potencia, "*"), "+")();
}

function transformar(nodo) {
  if (nodo.tipo !== "Binaria") return nodo;
  const izq = transformar(nodo.izq), der = transformar(nodo.der);
  if (nodo.op === "**") return { tipo: "Llamada", funcion: "Math.pow", args: [izq, der] };
  return { ...nodo, izq, der };
}

function generar(nodo) {
  switch (nodo.tipo) {
    case "Numero": return String(nodo.valor);
    case "Nombre": return nodo.nombre;
    case "Llamada": return `${nodo.funcion}(${nodo.args.map(generar).join(", ")})`;
    case "Binaria": return `(${generar(nodo.izq)} ${nodo.op} ${generar(nodo.der)})`;
  }
}

const ast = analizar(tokenizar("2 * x ** 2 ** y + 1"));
console.log(ast.op, ast.izq.op, ast.izq.der.op); // => + * **
const salida = generar(transformar(ast));
console.log(salida); // => ((2 * Math.pow(x, Math.pow(2, y))) + 1)

const evaluar = new Function("x", "y", `return ${salida};`);
console.log(evaluar(3, 2) === 2 * 3 ** 2 ** 2 + 1); // => true
```

El árbol resuelve lo que no resolvería una sustitución de texto: `x ** 2 ** y` es `x ** (2 ** y)`, y el `2 *` multiplica el resultado de la potencia. Una expresión regular que buscara `a ** b` fallaría en los dos casos; por eso ninguna herramienta seria transforma código con expresiones regulares. Los AST reales usan el formato ESTree (`BinaryExpression`, `CallExpression`, `Identifier`…), que puedes explorar en astexplorer.net.

## Babel, SWC, esbuild y Oxc

Hacen lo mismo con distinto equilibrio entre flexibilidad y velocidad:

| Herramienta | Escrita en | Uso principal |
|---|---|---|
| **Babel** | JavaScript | Transformaciones a medida con *plugins*, el React Compiler. Babel 8 salió en junio de 2026: solo ESM y sin compilar a ES5 por defecto. |
| **SWC** | Rust | Transpilador de Next.js, `@vitejs/plugin-react-swc`. |
| **esbuild** | Go | Transpilar y empaquetar muy rápido; fue la pieza de desarrollo de Vite hasta la versión 7. |
| **Oxc** | Rust | *Parser*, transformador, minificador y *linter* (`oxlint`); desde Vite 8 (marzo de 2026), el que transforma y minifica en Vite. |

Las nativas son mucho más rápidas (también porque usan varios hilos); a cambio, un *plugin* de Babel es JavaScript y uno de SWC, Rust o WebAssembly.

Ninguna **comprueba tipos**. Quitar anotaciones es una transformación local, fichero a fichero; comprobar tipos exige `tsc` y conocer todo el programa. Por eso Vite sirve código con errores de tipos sin quejarse (ese otro mundo es el del libro previsto *TypeScript por dentro*).

## La eliminación de tipos de Node

Node ejecuta ficheros `.ts` sin compilarlos: **sustituye las anotaciones por espacios** y ejecuta lo que queda. Como cada carácter de tipo se convierte en un espacio, líneas y columnas no cambian y los errores apuntan al sitio correcto sin *source maps*. Lo ves con `stripTypeScriptTypes` de `node:module` (experimental: imprime un aviso en la salida de errores):

```js
import { stripTypeScriptTypes } from "node:module";

const fuente = "const n: number = 1;\ninterface Punto { x: number }\nlet p = n as unknown;";
const js = stripTypeScriptTypes(fuente);
console.log(JSON.stringify(js)); // => "const n         = 1;\n                             \nlet p = n           ;"
console.log(js.length === fuente.length); // => true

try {
  stripTypeScriptTypes("enum Color { Rojo, Verde }");
} catch (error) {
  console.log(error.code); // => ERR_UNSUPPORTED_TYPESCRIPT_SYNTAX
}
```

Solo funciona con la sintaxis **borrable**. `enum`, los `namespace` con valores, las propiedades de parámetro (`constructor(private x: number)`) y `import x = require()` generan JavaScript, así que Node los rechaza; tampoco admite `.tsx`. La opción `erasableSyntaxOnly` de TypeScript 5.8 avisa de esas construcciones. Node no lee `tsconfig.json` y exige la extensión en los `import`:

```js
// archivo: saludo.ts
export interface Usuario {
  nombre: string;
}

export function saludo(u: Usuario): string {
  return `Hola, ${u.nombre}`;
}

export function dondeEstoy(): string {
  return new Error().stack!.split("\n")[1];
}
```

```js
import { readFileSync } from "node:fs";
import { saludo, dondeEstoy } from "./saludo.ts";

console.log(saludo({ nombre: "Ana" })); // => Hola, Ana
const linea = readFileSync("saludo.ts", "utf8").split("\n").findIndex((l) => l.includes("new Error()")) + 1;
console.log(dondeEstoy().includes(`saludo.ts:${linea}:`)); // => true
```

La traza apunta a la línea real del `new Error()` en el `.ts`, sin *source map*. El estado en las versiones de referencia:

| | Node 24.22 | Node 26.13 |
|---|---|---|
| Ejecutar `.ts`/`.mts`/`.cts` sin opciones | sí (estable desde la 24.12) | sí |
| `--no-strip-types` para desactivarlo | sí | sí |
| `--experimental-transform-types` (admite `enum`…) | sí, experimental | eliminada en la 26.0 |
| `.ts` dentro de `node_modules` | no | no |

Si necesitas `enum` o JSX en Node 26, usa una herramienta como `tsx` (que transpila con esbuild) o compila antes.

## Transpilar no es lo mismo que poner *polyfills*

Un transpilador traduce **sintaxis**. Las funciones nuevas (`Array.prototype.findLast`, `Object.groupBy`, `Promise.withResolvers`) no se traducen: hay que **añadirlas** en tiempo de ejecución si faltan. Eso es un ***polyfill***.

La traducción tiene que conservar la semántica exacta. `a ?? b` evalúa `a` una sola vez y solo descarta `null` y `undefined`, así que no vale `a || b` ni repetir `a`:

```js
let llamadas = 0;
const leer = () => (llamadas++, 0);

const moderno = leer() ?? 10;

// Lo que genera un transpilador para un navegador sin ?? (más o menos):
let _tmp;
const traducido = (_tmp = leer()) !== null && _tmp !== void 0 ? _tmp : 10;

console.log(moderno, traducido, llamadas); // => 0 0 2
console.log(leer() || 10); // => 10
```

Un *polyfill* comprueba si la función existe y, si no, la define. Simplificado, el de `Array.prototype.at` (ES2022):

```js
if (!Object.hasOwn(Array.prototype, "at")) {
  Object.defineProperty(Array.prototype, "at", {
    value(indice) {
      const n = Math.trunc(indice) || 0;
      const i = n < 0 ? this.length + n : n;
      return i < 0 || i >= this.length ? undefined : this[i];
    },
    writable: true,
    configurable: true,
  });
}
console.log([1, 2, 3].at(-1)); // => 3
console.log(Object.getOwnPropertyDescriptor(Array.prototype, "at").enumerable); // => false
```

Un buen *polyfill* no pisa la versión nativa y define el método **no enumerable**, como los nativos. La librería de referencia es **core-js**, y `@babel/preset-env` con `useBuiltIns: "usage"` añade solo los que tu código usa para los navegadores que declares con Browserslist.

Vite, por defecto, ni transpila a ES5 ni añade *polyfills*: apunta a los navegadores *Baseline Widely Available* (en Vite 8, Chrome 111, Firefox 114 y Safari 16.4). Para más, existe `@vitejs/plugin-legacy`.

## El *bundler* y el grafo de módulos

Un *bundler* parte de los **puntos de entrada** y sigue los `import` para construir el **grafo de módulos**. Es la fase de construcción de ESM (capítulo 10), hecha en tu máquina:

1. Lee el módulo, lo analiza y saca sus `import` y `export`.
2. **Resuelve** cada especificador: `./util.js` es relativo; `react` se busca en `node_modules` según los `exports` de su `package.json` y las condiciones (`"browser"`, `"import"`, `"development"`…).
3. Aplica las transformaciones (TypeScript, JSX, CSS…): aquí entran los *plugins*.
4. Repite con cada dependencia sin visitar dos veces el mismo módulo (hay ciclos).
5. Genera los ficheros de salida (*chunks*).

Para generar hay dos estrategias. **Webpack** (y Rspack, su reimplementación en Rust) envuelve cada módulo en una función y añade un *runtime* con un registro de módulos y su propio `require`: lo harás en el capítulo 24. **Rollup**, Rolldown (su sucesor en Rust) y esbuild hacen ***scope hoisting***: concatenan los módulos en un solo ámbito, renombrando lo que choca, y las llamadas entre módulos son llamadas normales. Es posible porque `import` y `export` son estáticos.

A finales de 2026, Vite 8 usa **Rolldown** como único *bundler* (antes, esbuild en desarrollo y Rollup en producción); webpack 5 sigue muy instalado por los proyectos existentes, con Rspack 2 como sustituto compatible; Next.js usa Turbopack.

## *Tree shaking*: por qué depende de ESM y de `sideEffects`

El *tree shaking* elimina lo que nadie usa. Con ESM, el *bundler* sabe qué nombres importa cada módulo y descarta los `export` sin usar. Con CommonJS no: `require` admite cadenas calculadas y `module.exports` cambia en cualquier momento.

Pero quitar un `export` no basta para quitar un **módulo**: un módulo puede hacer cosas al evaluarse.

```js
// archivo: registro.mjs
export const registrados = [];
export function registrar(nombre) {
  registrados.push(nombre);
}
```

```js
// archivo: plugin-fechas.mjs
import { registrar } from "./registro.mjs";
registrar("fechas"); // efecto secundario al evaluar el módulo
export function formatear(fecha) {
  return fecha.toISOString().slice(0, 10);
}
```

```js
import "./plugin-fechas.mjs";
import { registrados } from "./registro.mjs";

console.log(registrados); // => [ 'fechas' ]
```

`import "./plugin-fechas.mjs"` no importa ningún nombre, pero quitarlo cambiaría el programa. El *bundler* solo puede quitar un módulo si demuestra que no tiene **efectos secundarios**, y es difícil: una llamada en el nivel superior, una asignación a algo global o leer una propiedad (que puede ser un *getter*) cuentan. Por eso el autor de una librería le da pistas:

```json
{
  "name": "mi-libreria",
  "type": "module",
  "sideEffects": ["*.css", "./src/polyfills.js"]
}
```

`"sideEffects": false` promete que **ningún** módulo del paquete tiene efectos al importarse (aquí, salvo los CSS y un fichero). Si la promesa es falsa, el *bundler* borra código necesario y el fallo solo aparece en producción. La otra pista es `/*#__PURE__*/` delante de una llamada: "si no se usa el resultado, bórrala". Los compiladores de JSX la ponen delante de cada `jsx(...)`:

```javascript
export const Boton = /*#__PURE__*/ crearComponente("Boton");
```

Por eso los *barrel files* (un `index.js` que reexporta todo con `export * from`) engordan tanto los *bundles* cuando el paquete no declara `sideEffects`.

## *Code splitting* con `import()`

`import()` (capítulo 10) es un punto de corte natural: lo que solo se carga al llamarlo puede ir en otro *chunk*. Es lo que usa `React.lazy` para cargar una ruta al visitarla.

```js
// archivo: graficos.mjs
console.log("evaluando graficos.mjs");
export function dibujar(datos) {
  return datos.map((n) => "#".repeat(n)).join("|");
}
```

```js
const orden = [];
const original = console.log;
console.log = (...args) => orden.push(args.join(" "));

orden.push("inicio");
async function alAbrirInforme() {
  const { dibujar } = await import("./graficos.mjs");
  return dibujar([1, 3]);
}
orden.push("antes del clic");
orden.push(await alAbrirInforme());

console.log = original;
console.log(orden.join(" → ")); // => inicio → antes del clic → evaluando graficos.mjs → #|###
```

El módulo no se evalúa hasta la llamada. El *bundler* pone `graficos.mjs` y lo que solo él importa en otro fichero, reescribe el `import()` para cargarlo y saca a un *chunk* común lo que comparten varios. El especificador tiene que ser un literal (o un patrón como `` `./idiomas/${codigo}.js` ``, que Vite expande): con una variable arbitraria no puede saber qué empaquetar.

## Minificación

Un minificador reescribe el AST para que ocupe menos sin cambiar lo que hace: quita espacios y comentarios, renombra las variables locales (las globales y las propiedades no), pliega constantes y elimina código inalcanzable:

```javascript
// Antes
function precioFinal(precio, conIva) {
  const IVA = 0.21;
  if (conIva === true) {
    return precio * (1 + IVA);
  }
  return precio;
}

// Después (una salida típica)
function precioFinal(n,r){return!0===r?1.21*n:n}
```

El renombrado es seguro gracias al ámbito léxico (capítulo 6): el minificador sabe qué referencias apuntan a cada variable. Un `eval` directo (capítulo 22) se lo impide en todo su alcance.

## Source maps por dentro

Un *source map* es un JSON que dice, para cada trozo del código generado, de qué fichero, línea y columna del original viene. TC39 estandarizó el formato como **ECMA-426**. Sus campos son `version` (3), `sources`, `sourcesContent` (opcional: el código original), `names` y `mappings`.

`mappings` es lo interesante: los grupos separados por `;` son las líneas generadas, y cada segmento separado por `,` tiene 1, 4 o 5 números: columna generada, índice de la fuente, línea y columna originales y, opcionalmente, índice en `names`. Cada número es **relativo** al anterior del mismo campo (la columna generada se reinicia en cada línea) y se escribe en **VLQ en base64**: 5 bits de valor por carácter, un sexto bit de "sigue" y el bit más bajo del primer dígito para el signo. Este bloque codifica el mapa de una minificación de dos líneas a una y lo comprueba con el decodificador de Node (`SourceMap` de `node:module`, que cuenta desde 0):

```js
import { SourceMap } from "node:module";

const BASE64 = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";

function vlq(numero) {
  let valor = numero < 0 ? (-numero << 1) | 1 : numero << 1; // el bit más bajo es el signo
  let texto = "";
  do {
    let digito = valor & 0b11111;
    valor >>>= 5;
    if (valor > 0) digito |= 0b100000; // bit de continuación
    texto += BASE64[digito];
  } while (valor > 0);
  return texto;
}

console.log([0, 1, -1, 16, 1000].map(vlq)); // => [ 'A', 'C', 'D', 'gB', 'w+B' ]

// Original:  línea 0 "const a = 1;"   línea 1 "foo(a);"
// Generado:  línea 0 "const a=1;foo(a);"
// Cada tramo: [columna generada, línea original, columna original]
const tramos = [[0, 0, 0], [6, 0, 6], [8, 0, 10], [10, 1, 0], [14, 1, 4]];

let previo = [0, 0, 0];
const mappings = tramos
  .map(([col, linea, colOrig]) => {
    const segmento = vlq(col - previo[0]) + vlq(0) + vlq(linea - previo[1]) + vlq(colOrig - previo[2]);
    previo = [col, linea, colOrig];
    return segmento;
  })
  .join(",");
console.log(mappings); // => AAAA,MAAM,EAAI,EACV,IAAI

const mapa = new SourceMap({ version: 3, sources: ["entrada.js"], names: [], mappings });
const { originalLine, originalColumn } = mapa.findEntry(0, 14);
console.log(originalLine, originalColumn); // => 1 4
```

La `a` de la columna 14 del minificado es la de `foo(a)`, línea 1, columna 4. Así traduce el depurador cada posición de una traza.

El fichero generado enlaza su mapa con un comentario final `//# sourceMappingURL=app.min.js.map`. Las herramientas del navegador lo descargan solo al abrirlas, y en Node, `--enable-source-maps` hace que las trazas lo usen. Si publicas los `.map` con `sourcesContent`, cualquiera lee tu código original.

## Vite en desarrollo y en producción

**En desarrollo (`vite dev`)**, Vite no empaqueta tu código. Sirve cada fichero como módulo ESM nativo y deja que el navegador construya el grafo. Cuando el navegador pide `/src/App.tsx`, Vite lo transforma en ese momento (con Oxc en Vite 8), así que arranca al instante: solo transforma lo que se pide. Las dependencias de `node_modules` sí se **preempaquetan** una vez (con Rolldown en Vite 8, con esbuild antes) para convertir CommonJS en ESM y evitar que una librería suponga cientos de peticiones. Al guardar, el **HMR** reemplaza solo ese módulo y `@vitejs/plugin-react` (con Oxc desde su versión 6) conserva el estado de los componentes.

**En producción (`vite build`)**, Vite empaqueta con Rolldown: grafo completo, *tree shaking*, *code splitting* por cada `import()`, minificación con Oxc (CSS con Lightning CSS), nombres de fichero con *hash* del contenido para cachearlos para siempre y *source maps* si los activas.

Consecuencias:

- **Lo que funciona en desarrollo puede fallar en producción**, porque pasa por otro camino: un `sideEffects: false` falso, otro orden entre CSS y JS, una dependencia CommonJS interpretada de otra forma. Prueba con `vite build && vite preview` antes de publicar.
- **`import.meta.env.VITE_ALGO` se sustituye por su valor literal** al construir: queda escrito en el *bundle*. Por eso solo se exponen las variables con prefijo `VITE_`, y nunca debe haber un secreto en ellas (capítulo 22). `import.meta.env.DEV` pasa a ser `false` y el minificador elimina las ramas de desarrollo.

## Resumen

- Un transpilador hace texto → *tokens* → AST → transformación → texto; el AST lleva la gramática.
- Babel (JavaScript), SWC y Oxc (Rust) y esbuild (Go) cambian flexibilidad por velocidad. Ninguno comprueba tipos.
- Node ejecuta `.ts` sustituyendo los tipos por espacios (estable en 24.12+ y 26), solo con sintaxis borrable; Node 26 eliminó `--experimental-transform-types`.
- Transpilar traduce sintaxis con su semántica exacta; un *polyfill* añade funciones que faltan, sin pisar las nativas y no enumerables.
- Un *bundler* construye el grafo desde los puntos de entrada y lo empaqueta con *runtime* de módulos (webpack) o *scope hoisting* (Rollup, Rolldown). Vite 8 usa Rolldown.
- El *tree shaking* necesita ESM y saber qué módulos no tienen efectos (`sideEffects`, `/*#__PURE__*/`). `import()` marca el *code splitting*.
- Un *source map* (ECMA-426) mapea posiciones con números relativos en VLQ base64.
- Vite en desarrollo sirve ESM transformando bajo demanda; en producción empaqueta, minifica y sustituye `import.meta.env` por literales.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué un <em>bundler</em> puede quitar un <code>export</code> sin usar, pero no siempre el módulo entero?</summary>

Con ESM, los nombres importados se conocen sin ejecutar nada, así que el *bundler* sabe qué `export` no usa nadie y puede borrarlo. Pero el módulo puede hacer cosas al evaluarse (registrar un *plugin*, parchear un prototipo, insertar CSS), y eso ocurre con un simple `import "./modulo.js"`. Para borrar el módulo tiene que demostrar que su evaluación no tiene efectos, y solo puede en casos sencillos. `"sideEffects": false` es la promesa del autor que le permite hacerlo sin demostrarlo; si es falsa, el programa se rompe en producción y no en desarrollo, donde no hay *tree shaking*.
</details>

<details class="ej" markdown="1">
<summary>2. Añade al transpilador un plegado de constantes: <code>2 ** 3 * x</code> debe quedar como <code>(8 * x)</code></summary>

Es otra transformación del AST: si, después de transformar los hijos, los dos son números, el nodo se sustituye por un `Numero` con el resultado. Hacerlo después de los hijos es lo que permite que el plegado suba por el árbol:

```js
const OPERACIONES = { "+": (a, b) => a + b, "*": (a, b) => a * b, "**": (a, b) => a ** b };

function plegar(nodo) {
  if (nodo.tipo !== "Binaria") return nodo;
  const izq = plegar(nodo.izq), der = plegar(nodo.der);
  if (izq.tipo === "Numero" && der.tipo === "Numero") {
    return { tipo: "Numero", valor: OPERACIONES[nodo.op](izq.valor, der.valor) };
  }
  return { ...nodo, izq, der };
}

// AST de "2 ** 3 * x", escrito a mano para no repetir el analizador
const ast = {
  tipo: "Binaria", op: "*",
  izq: { tipo: "Binaria", op: "**", izq: { tipo: "Numero", valor: 2 }, der: { tipo: "Numero", valor: 3 } },
  der: { tipo: "Nombre", nombre: "x" },
};
const plegado = plegar(ast);
console.log(plegado.izq); // => { tipo: 'Numero', valor: 8 }
console.log(plegado.der.nombre); // => x
```

Con el generador de la sección queda `(8 * x)`. Un minificador real no pliega si el resultado ocupa más que la expresión.
</details>

<details class="ej" markdown="1">
<summary>3. En producción, tu servicio de errores muestra <code>TypeError at a (index-4f9c2.js:1:48213)</code>. ¿Cómo lo conviertes en una línea de tu código?</summary>

Necesitas el *source map* de **esa** construcción (el *hash* cambia en cada versión). Activa `build.sourcemap` en Vite y sube los `.map` al servicio de errores en el mismo paso del CI que publica; con `sourcemap: "hidden"` se generan sin el comentario `sourceMappingURL`, así que no los expones. El servicio decodifica `mappings` como en el ejemplo de VLQ: en la línea generada 0, busca el segmento con la mayor columna menor o igual que 48213 y obtiene fichero, línea, columna y, con `names`, el nombre original de la función.
</details>
