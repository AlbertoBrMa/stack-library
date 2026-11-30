# Proyecto final: un mini *bundler*

En este proyecto vas a construir un *bundler* pequeño, sin dependencias: lee un punto de entrada, encuentra sus `import` y `export`, resuelve las rutas, construye el grafo de módulos (y detecta los ciclos), envuelve cada módulo en una función con su propio objeto de exportaciones y genera un único fichero que se ejecuta sin ningún `import`. Es la estrategia de webpack (capítulo 23), y repasa a la vez los módulos por dentro (capítulo 10: las tres fases de ESM, el orden de evaluación, los *live bindings*), los ámbitos y las *closures* (capítulo 6), los *getters* (capítulo 4) y las expresiones regulares (capítulo 20).

Al terminar sabrás por qué un módulo importado desde dos sitios se evalúa una sola vez, qué es el *runtime* del principio de un *bundle* de webpack y por qué ninguna herramienta seria analiza el código con expresiones regulares (tú sí lo harás, y verás dónde falla).

!!! nota "Cómo hacer este proyecto"
    Hazlo **sin IA**. Las pistas de cada etapa están plegadas; ábrelas solo si te atascas. La solución completa está al final. Las pruebas reciben las cinco funciones que vas a escribir (`analizar`, `resolver`, `construirGrafo`, `encontrarCiclo` y `empaquetar`) y las comprueban sobre el proyecto de ejemplo de la sección siguiente.

## Qué vas a construir

```javascript
import { writeFileSync } from "node:fs";

analizar('import x, { a as b } from "./m.mjs";\nexport const k = 1;');
// { importaciones: [{ desde: "./m.mjs", defecto: "x", espacio: null,
//                     nombres: [{ importado: "a", local: "b" }] }],
//   exportaciones: ["k"] }

resolver("/app/src/main.mjs", "./lib/util.mjs");  // "/app/src/lib/util.mjs"
resolver("/app/src/main.mjs", "react");           // Error: solo rutas relativas

const grafo = construirGrafo("src/main.mjs");     // { entrada, modulos: Map(ruta → módulo) }
encontrarCiclo(grafo);                            // null, o [a, b, c, a]

const codigo = empaquetar("src/main.mjs");        // un único script, sin import ni export
writeFileSync("dist/app.js", codigo);             // node dist/app.js: mismo resultado que el original
```

## El proyecto de ejemplo

Es el que empaquetarán las pruebas: un punto de entrada y cinco módulos en `lib/`. Cubre las formas de `import` y `export` que vas a admitir, un módulo importado desde dos sitios (`formato.mjs`), un módulo que solo se importa por su efecto (`registro.mjs`) y una cadena con la palabra `import` dentro que no debe confundir al analizador. Cada módulo escribe su nombre al evaluarse, para que las pruebas comprueben el orden.

```js
// archivo: proyecto/main.mjs
import saludar, { VERSION } from "./lib/saludo.mjs";
import * as mates from "./lib/mates.mjs";
import { siguiente as nuevoId } from "./lib/ids.mjs";
import "./lib/registro.mjs";

console.log("main");
const aviso = "import falso from './no-existe.mjs'";
export const resultado = `${saludar("Ana")} v${VERSION}: ${mates.doble(21)}`;
export const ids = [nuevoId(), nuevoId()];
export { aviso, mates as utilidades };
export default function principal() {
  return resultado.toUpperCase();
}
```

```js
// archivo: proyecto/lib/saludo.mjs
import { formatear } from "./formato.mjs";

console.log("saludo");
export const VERSION = "1.0";
export default function saludar(nombre) {
  return formatear(`hola, ${nombre}`);
}
```

```js
// archivo: proyecto/lib/formato.mjs
console.log("formato");
export function formatear(texto) {
  return texto[0].toUpperCase() + texto.slice(1);
}
```

```js
// archivo: proyecto/lib/mates.mjs
import { formatear } from "./formato.mjs";

console.log("mates");
export const doble = (n) => n * 2;
export class Vector {
  constructor(x, y) {
    this.x = x;
    this.y = y;
  }
}
export const nombre = formatear("mates");
```

```js
// archivo: proyecto/lib/ids.mjs
console.log("ids");
let ultimo = 0;
export function siguiente() {
  ultimo += 1;
  return ultimo;
}
```

```js
// archivo: proyecto/lib/registro.mjs
console.log("registro");
globalThis.registrados = [...(globalThis.registrados ?? []), "registro"];
```

Si ejecutas `node proyecto/main.mjs`, verás `formato`, `saludo`, `mates`, `ids`, `registro` y `main`, en ese orden: cada módulo se evalúa después de sus dependencias, en el orden en que aparecen los `import`, y `formato.mjs` solo una vez aunque lo importen dos (capítulo 10). Tu paquete tiene que reproducir exactamente eso.

## Las pruebas

Las pruebas ejecutan el paquete con `node:vm` en un contexto nuevo, con su propio objeto global y un `console` falso que guarda lo que se imprime. Así comprueban dos cosas a la vez: que el código generado es autosuficiente (en ese contexto no existen ni `import` ni `require` ni el sistema de ficheros) y que los módulos se evalúan en el orden de ESM.

```js
// archivo: pruebas.mjs
import assert from "node:assert/strict";
import { mkdirSync, rmSync, writeFileSync } from "node:fs";
import { basename, join } from "node:path";
import vm from "node:vm";

export function comprobar({ analizar, resolver, construirGrafo, encontrarCiclo, empaquetar }) {
  const raiz = join(import.meta.dirname, "proyecto");
  const entrada = join(raiz, "main.mjs");
  const nombres = (rutas) => rutas.map((ruta) => basename(ruta));

  // Etapa 1: analizar imports y exports
  const a = analizar(
    [
      'import x, { a, b as c } from "./uno.mjs";',
      "import * as ns from './dos.mjs';",
      'import "./tres.mjs";',
      'const texto = "import falso from \'./no.mjs\'";',
      "export const k = 1;",
      "export function f() {}",
      "export class C {}",
      "const d = 2, e = 3;",
      "export { d, e as ee };",
      "export default 42;",
    ].join("\n"),
  );
  assert.deepEqual(a.importaciones, [
    { desde: "./uno.mjs", defecto: "x", espacio: null, nombres: [{ importado: "a", local: "a" }, { importado: "b", local: "c" }] },
    { desde: "./dos.mjs", defecto: null, espacio: "ns", nombres: [] },
    { desde: "./tres.mjs", defecto: null, espacio: null, nombres: [] },
  ]);
  assert.deepEqual(a.exportaciones, ["k", "f", "C", "d", "ee", "default"]);
  assert.deepEqual(analizar("const nada = 1;"), { importaciones: [], exportaciones: [] });

  // Etapa 2: resolver especificadores
  assert.equal(resolver(entrada, "./lib/saludo.mjs"), join(raiz, "lib", "saludo.mjs"));
  assert.equal(resolver(join(raiz, "lib", "saludo.mjs"), "../main.mjs"), entrada);
  assert.throws(() => resolver(entrada, "react"), /react/, "solo rutas relativas");
  assert.throws(() => resolver(entrada, "./no-existe.mjs"), /no-existe\.mjs/);

  // Etapa 3: el grafo de módulos
  const grafo = construirGrafo(entrada);
  assert.equal(grafo.entrada, entrada);
  assert.deepEqual(nombres([...grafo.modulos.keys()]), ["main.mjs", "saludo.mjs", "formato.mjs", "mates.mjs", "ids.mjs", "registro.mjs"]);
  const main = grafo.modulos.get(entrada);
  assert.equal(main.dependencias.get("./lib/mates.mjs"), join(raiz, "lib", "mates.mjs"));
  assert.equal(main.analisis.exportaciones.length, 5);
  assert.equal(encontrarCiclo(grafo), null);

  const dirCiclo = join(import.meta.dirname, "ciclo");
  rmSync(dirCiclo, { recursive: true, force: true });
  mkdirSync(dirCiclo);
  writeFileSync(join(dirCiclo, "a.mjs"), 'import { b } from "./b.mjs";\nexport const a = 1;\n');
  writeFileSync(join(dirCiclo, "b.mjs"), 'import { c } from "./c.mjs";\nexport const b = 2;\n');
  writeFileSync(join(dirCiclo, "c.mjs"), 'import { a } from "./a.mjs";\nexport const c = 3;\n');
  const grafoCiclo = construirGrafo(join(dirCiclo, "a.mjs"));
  assert.equal(grafoCiclo.modulos.size, 3, "un ciclo no es un bucle infinito");
  assert.deepEqual(nombres(encontrarCiclo(grafoCiclo)), ["a.mjs", "b.mjs", "c.mjs", "a.mjs"]);

  // Etapas 4 y 5: envolver cada módulo y generar el paquete
  const codigo = empaquetar(entrada);
  assert.equal(typeof codigo, "string");
  assert.ok(!/^\s*(import|export)\b/m.test(codigo), "el paquete no puede tener import ni export");
  assert.throws(() => empaquetar(join(dirCiclo, "a.mjs")), /a\.mjs → b\.mjs → c\.mjs → a\.mjs/);

  const salida = [];
  const contexto = vm.createContext({ console: { log: (texto) => salida.push(texto) } });
  const m = vm.runInContext(codigo, contexto);
  assert.deepEqual(salida, ["formato", "saludo", "mates", "ids", "registro", "main"], "orden de evaluación de ESM");
  assert.equal(m.resultado, "Hola, Ana v1.0: 42");
  assert.deepEqual([...m.ids], [1, 2]);
  assert.equal(m.default(), "HOLA, ANA V1.0: 42");
  assert.equal(m.aviso, "import falso from './no-existe.mjs'", "el texto de una cadena no se toca");
  assert.deepEqual(Object.keys(m).sort(), ["aviso", "default", "ids", "resultado", "utilidades"]);
  assert.deepEqual(Object.keys(m.utilidades).sort(), ["Vector", "doble", "nombre"]);
  assert.equal(new m.utilidades.Vector(1, 2).y, 2);
  assert.deepEqual([...contexto.registrados], ["registro"], "los efectos secundarios se ejecutan");
  rmSync(dirCiclo, { recursive: true, force: true });
  return "todas las pruebas superadas";
}
```

Los objetos creados en el contexto de `vm` son de otro reino (*realm*, capítulo 8), con su propio `Array.prototype`, y `assert.deepEqual` compara prototipos: por eso se copian con `[...m.ids]`.

## Etapa 1: encontrar los import y export

Escribe `analizar(codigo)`, que devuelve `{ importaciones, exportaciones }` sin ejecutar nada. Vas a admitir un subconjunto de ESM: cada declaración ocupa una sola línea **y empieza al principio de la línea**:

- `import x from "…"`, `import { a, b as c } from "…"`, `import * as ns from "…"`, sus combinaciones (`import x, { a } from "…"`) e `import "…"`. Cada importación es `{ desde, defecto, espacio, nombres }`, con `null` o `[]` en lo que no tenga.
- `export const|let|var|function|class nombre…`, `export { a, b as c }` y `export default …`. Las exportaciones son la lista de nombres exportados, en orden.

<details class="ej" markdown="1">
<summary>Pista: ¿cómo distingo un <code>import</code> real de uno dentro de una cadena?</summary>

Con el ancla `^` y la bandera `m` de las expresiones regulares (capítulo 20), que hace que `^` encaje al principio de **cada línea**. Una declaración `import` está en el nivel superior del módulo y, en el subconjunto que admites, empieza la línea; la cadena de `main.mjs` empieza por `const aviso =`. No es infalible (una plantilla de varias líneas te engañaría): por eso los *bundlers* reales usan un AST (capítulo 23).
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿cómo parto la cláusula <code>x, { a, b as c }</code>?</summary>

Primero saca lo que hay entre llaves y pártelo por comas; cada parte es `nombre` o `nombre as alias` (`split(/\s+as\s+/)` con un valor por defecto en la desestructuración resuelve las dos). Lo que queda fuera de las llaves, partido también por comas, es el nombre por defecto o un `* as ns`. Escribe la función de "lista con alias" aparte: te servirá también para `export { d, e as ee }`, donde el nombre que cuenta es el alias.
</details>

## Etapa 2: resolver rutas

Escribe `resolver(desde, especificador)`, que convierte el especificador de un `import` en una ruta absoluta relativa al **fichero que importa**, no al directorio actual. Solo admitirás especificadores relativos (`./` y `../`): los demás (`react`, `node:fs`) lanzan un error con el especificador en el mensaje, igual que si el fichero no existe.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué relativo al fichero que importa?</summary>

Porque en ESM el especificador se resuelve contra la URL del módulo que lo contiene (`import.meta.url`). `path.resolve(path.dirname(desde), especificador)` hace eso con rutas del sistema de ficheros.
</details>

## Etapa 3: el grafo de módulos y los ciclos

Escribe `construirGrafo(entrada)`, que devuelve `{ entrada, modulos }`: `entrada` es la ruta absoluta y `modulos` un `Map` de ruta absoluta a `{ codigo, analisis, dependencias }`, donde `dependencias` es otro `Map` de especificador a ruta resuelta. Los módulos tienen que aparecer **en orden de descubrimiento**, recorriendo en profundidad: primero el punto de entrada, luego su primera dependencia y las de esta, y así. Cada módulo aparece una vez aunque lo importen varios, y un ciclo no puede colgar el programa.

Escribe también `encontrarCiclo(grafo)`, que devuelve `null` o el primer ciclo que encuentre desde la entrada, como una lista de rutas que empieza y acaba en el mismo módulo.

<details class="ej" markdown="1">
<summary>Pista: ¿cómo evito un bucle infinito con <code>a → b → c → a</code>?</summary>

Registra el módulo en el `Map` **antes** de visitar sus dependencias. Cuando la recursión vuelva a llegar a `a`, ya estará en el mapa y no lo visitarás otra vez. Es lo que hace `require` en CommonJS (capítulo 10): el módulo entra en `require.cache` antes de ejecutarse.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿cómo encuentro el ciclo en sí?</summary>

Con una búsqueda en profundidad que lleve la **pila del camino actual**: si al visitar un módulo ya está en la pila, has cerrado un ciclo, y el ciclo es el trozo de la pila desde ese módulo hasta el final, más el propio módulo. Cuando termines con un módulo, sácalo de la pila y apúntalo como "terminado" para no volver a recorrerlo: un módulo al que se llega por dos caminos (`formato.mjs`) no es un ciclo, y sin esa distinción lo confundirías con uno.
</details>

## Etapa 4: envolver cada módulo

Cada módulo se convierte en una función `function (__exports, __require) { … }`. Dentro:

- Cada `import` se sustituye por una llamada a `__require(id)` (el `id` es la posición del módulo en el grafo) y constantes con los nombres importados: el nombre por defecto es la propiedad `default`, un `* as ns` es el objeto entero.
- Cada `export` desaparece del código, pero el nombre exportado se define en `__exports` como un ***getter*** enumerable que devuelve la variable local. `export default expresión` se convierte en `const __defecto = expresión`.
- Las llamadas a `__require` van al principio de la función, en el orden de los `import`, para que las dependencias se evalúen antes que el cuerpo.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué un getter y no <code>__exports.nombre = nombre</code>?</summary>

Por dos razones. La primera: en ESM, la exportación es un *live binding*, una referencia a la variable, no una copia (capítulo 10). Con `__exports.contador = contador` copias el valor del momento; con un *getter* que devuelve la variable, cada lectura ve el valor actual. La segunda: los *getters* se pueden definir **al principio** de la función, antes de que exista la variable, porque solo la leen cuando alguien los llama. Si alguien lee una exportación `const` antes de que se inicialice, obtendrá un `ReferenceError` por la TDZ (capítulo 6), igual que en ESM. Webpack genera lo mismo: `__webpack_require__.d(exports, { nombre: () => nombre })`.
</details>

<details class="ej" markdown="1">
<summary>Pista: y en el lado del <code>import</code>, ¿se mantiene el live binding?</summary>

No del todo, y es la limitación principal de este diseño. `const siguiente = __m0.siguiente` copia el valor en el momento de importar. Para funciones y clases da igual (no cambian), pero si un módulo exporta un `let` que luego modifica, tu copia no verá el cambio. Los *bundlers* reales reescriben **cada uso** del nombre por `__m0.siguiente`, y para eso necesitan un AST con análisis de ámbitos. En el proyecto de ejemplo no hay ningún `let` exportado que cambie.
</details>

## Etapa 5: generar el paquete y ejecutarlo

Escribe `empaquetar(entrada)`, que construye el grafo, lanza un error si hay un ciclo (con los nombres de fichero unidos por ` → ` en el mensaje) y devuelve el código de un único *script* con:

- un objeto `modulos` con una función por módulo, de `id` a función;
- un *runtime* mínimo: una función `__require(id)` con una caché, que crea el objeto de exportaciones, lo guarda en la caché, ejecuta la función del módulo y devuelve las exportaciones;
- todo dentro de una IIFE que devuelve `__require(0)`, las exportaciones del punto de entrada.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué la caché se rellena antes de ejecutar el módulo?</summary>

Por lo mismo que en la etapa 3: si se rellenara después, un módulo que importa a otro que lo importa a él volvería a ejecutarse en bucle. Con la caché rellena antes, la segunda llamada a `__require` devuelve el objeto de exportaciones aunque esté a medio construir. Tú rechazas los ciclos (con *imports* copiados darían `undefined` sin avisar), pero la caché también garantiza que `formato.mjs` se evalúa una sola vez.
</details>

<details class="ej" markdown="1">
<summary>Pista: el resultado de <code>vm.runInContext</code> es el valor de la última expresión</summary>

`vm.runInContext(codigo, contexto)` devuelve el valor de la última sentencia de expresión del *script*, como la consola de Node. Si tu código es `(() => { …; return __require(0); })();`, ese valor es el objeto de exportaciones del punto de entrada. Pon `"use strict"` dentro de la IIFE: los módulos ESM se ejecutan siempre en modo estricto (capítulo 1) y tu paquete tiene que comportarse igual.
</details>

## Para ir más allá

- **Especificadores desnudos**: resuelve `import x from "paquete"` buscando `node_modules/paquete/package.json` hacia arriba desde el fichero que importa y leyendo su campo `exports` (con la condición `"import"`) o, si no existe, `main`. Es el algoritmo que describe la documentación de Node para ESM.
- ***Live bindings* de verdad**: en vez de `const nombre = __m0.nombre`, reescribe cada uso de `nombre` en el cuerpo por `__m0.nombre`. Con expresiones regulares tocarás también propiedades y cadenas con el mismo nombre.
- **Ciclos permitidos**: con *live bindings*, admite ciclos como ESM, donde funcionan si nadie lee una exportación antes de que se inicialice.
- ***Code splitting***: trata `import("./x.mjs")` como un punto de corte, genera un segundo fichero con ese subgrafo y sustituye la llamada por una carga del fichero (`vm.runInContext` del segundo paquete dentro de una promesa).
- ***Tree shaking***: marca, desde el punto de entrada, qué exportaciones se importan de verdad, y no generes los *getters* (ni las declaraciones, si no tienen efectos) de las demás. Te encontrarás con el problema de `sideEffects` del capítulo 23.
- ***Source maps***: genera un mapa con el codificador VLQ del capítulo 23.

## Solución

<details class="ej" markdown="1">
<summary>Solución completa</summary>

```js
import { existsSync, readFileSync } from "node:fs";
import { basename, dirname, resolve as resolverRuta } from "node:path";
import { comprobar } from "./pruebas.mjs";

const IMPORT = /^import\s+(?:(.+?)\s+from\s+)?(["'])(.+?)\2\s*;?[ \t]*$/gm;
const EXPORT_DECLARACION = /^export\s+((?:async\s+)?function\*?|class|const|let|var)\s+([\w$]+)/gm;
const EXPORT_LISTA = /^export\s*\{([^}]*)\}\s*;?[ \t]*$/gm;
const EXPORT_DEFECTO = /^export\s+default\s+/gm;
const EXPORT = /^export\s+(?:(default)\s|(?:(?:async\s+)?function\*?|class|const|let|var)\s+([\w$]+)|\{([^}]*)\})/gm;

function analizarClausula(clausula) {
  const resultado = { defecto: null, espacio: null, nombres: [] };
  if (clausula === undefined) return resultado;
  const llaves = clausula.match(/\{([^}]*)\}/);
  if (llaves) resultado.nombres = analizarLista(llaves[1]).map(([importado, local]) => ({ importado, local }));
  const resto = clausula.replace(/\{[^}]*\}/, "").split(",").map((parte) => parte.trim()).filter(Boolean);
  for (const parte of resto) {
    const espacio = parte.match(/^\*\s+as\s+([\w$]+)$/);
    if (espacio) resultado.espacio = espacio[1];
    else resultado.defecto = parte;
  }
  return resultado;
}

// "a, b as c" → [["a", "a"], ["b", "c"]]
function analizarLista(lista) {
  return lista
    .split(",")
    .map((parte) => parte.trim())
    .filter(Boolean)
    .map((parte) => {
      const [original, alias = original] = parte.split(/\s+as\s+/);
      return [original, alias];
    });
}

function analizar(codigo) {
  const importaciones = [...codigo.matchAll(IMPORT)].map(([, clausula, , desde]) => ({
    desde,
    ...analizarClausula(clausula),
  }));
  const exportaciones = [];
  for (const [, defecto, nombre, lista] of codigo.matchAll(EXPORT)) {
    if (defecto) exportaciones.push("default");
    else if (nombre) exportaciones.push(nombre);
    else exportaciones.push(...analizarLista(lista).map(([, alias]) => alias));
  }
  return { importaciones, exportaciones };
}

function resolver(desde, especificador) {
  if (!especificador.startsWith("./") && !especificador.startsWith("../")) {
    throw new Error(`solo se admiten rutas relativas: "${especificador}" en ${desde}`);
  }
  const ruta = resolverRuta(dirname(desde), especificador);
  if (!existsSync(ruta)) throw new Error(`no existe ${especificador} (importado desde ${desde})`);
  return ruta;
}

function construirGrafo(entrada) {
  const modulos = new Map();
  const visitar = (ruta) => {
    if (modulos.has(ruta)) return;
    const codigo = readFileSync(ruta, "utf8");
    const modulo = { codigo, analisis: analizar(codigo), dependencias: new Map() };
    modulos.set(ruta, modulo); // antes de las dependencias: así un ciclo no es infinito
    for (const { desde } of modulo.analisis.importaciones) {
      const destino = resolver(ruta, desde);
      modulo.dependencias.set(desde, destino);
      visitar(destino);
    }
  };
  const ruta = resolverRuta(entrada);
  visitar(ruta);
  return { entrada: ruta, modulos };
}

function encontrarCiclo({ entrada, modulos }) {
  const camino = [];
  const terminados = new Set();
  const buscar = (ruta) => {
    const posicion = camino.indexOf(ruta);
    if (posicion !== -1) return [...camino.slice(posicion), ruta];
    if (terminados.has(ruta)) return null;
    camino.push(ruta);
    for (const destino of modulos.get(ruta).dependencias.values()) {
      const ciclo = buscar(destino);
      if (ciclo) return ciclo;
    }
    camino.pop();
    terminados.add(ruta);
    return null;
  };
  return buscar(entrada);
}

function transformar(modulo, ids) {
  const cabecera = [];
  const getters = [];
  modulo.analisis.importaciones.forEach(({ desde, defecto, espacio, nombres }, i) => {
    const variable = `__m${i}`;
    cabecera.push(`const ${variable} = __require(${ids.get(modulo.dependencias.get(desde))});`);
    if (defecto) cabecera.push(`const ${defecto} = ${variable}.default;`);
    if (espacio) cabecera.push(`const ${espacio} = ${variable};`);
    for (const { importado, local } of nombres) cabecera.push(`const ${local} = ${variable}.${importado};`);
  });
  const cuerpo = modulo.codigo
    .replace(IMPORT, "")
    .replace(EXPORT_DECLARACION, (_, tipo, nombre) => {
      getters.push([nombre, nombre]);
      return `${tipo} ${nombre}`;
    })
    .replace(EXPORT_LISTA, (_, lista) => {
      for (const [original, alias] of analizarLista(lista)) getters.push([alias, original]);
      return "";
    })
    .replace(EXPORT_DEFECTO, () => {
      getters.push(["default", "__defecto"]);
      return "const __defecto = ";
    });
  const exportar = getters.map(
    ([nombre, local]) => `Object.defineProperty(__exports, ${JSON.stringify(nombre)}, { enumerable: true, get: () => ${local} });`,
  );
  return [...exportar, ...cabecera, cuerpo].join("\n");
}

function empaquetar(entrada) {
  const grafo = construirGrafo(entrada);
  const ciclo = encontrarCiclo(grafo);
  if (ciclo) throw new Error(`ciclo de importaciones: ${ciclo.map((ruta) => basename(ruta)).join(" → ")}`);
  const ids = new Map([...grafo.modulos.keys()].map((ruta, id) => [ruta, id]));
  const funciones = [...grafo.modulos].map(
    ([ruta, modulo]) => `  // ${basename(ruta)}\n  ${ids.get(ruta)}: function (__exports, __require) {\n${transformar(modulo, ids)}\n  },`,
  );
  return `(() => {
"use strict";
const modulos = {
${funciones.join("\n")}
};
const cache = new Map();
function __require(id) {
  if (cache.has(id)) return cache.get(id);
  const exports = {};
  cache.set(id, exports);
  modulos[id](exports, __require);
  return exports;
}
return __require(0);
})();
`;
}

console.log(comprobar({ analizar, resolver, construirGrafo, encontrarCiclo, empaquetar })); // => todas las pruebas superadas
```

Detalles que merece la pena mirar:

- **`construirGrafo` registra antes de recorrer.** `modulos.set(ruta, modulo)` va antes del bucle de dependencias. Eso evita el bucle infinito con los ciclos y deja los módulos en orden de descubrimiento, que es justo el orden de los `id`: el punto de entrada es el 0.
- **`encontrarCiclo` distingue "en el camino" de "terminado".** `formato.mjs` se alcanza por dos caminos, pero cuando lo visitas por segunda vez ya está en `terminados`, no en `camino`, así que no es un ciclo.
- **El orden de evaluación sale solo.** Cada función de módulo empieza con sus `__require` en el orden de los `import`, y `__require` ejecuta el módulo pedido antes de devolver. El resultado es un recorrido en postorden del grafo, que es el orden que define la especificación de ESM para la fase de evaluación: por eso `formato` sale antes que `saludo`, y `main` el último.
- **Los *getters* van antes que todo.** Están definidos antes de los `__require`, así que, si hubiera ciclos, el módulo que importa a medias ya vería las exportaciones (aunque leerlas antes de tiempo diese el error de la TDZ). Es el mismo orden que usa webpack.
- **`export default` pierde el nombre en el ámbito.** `export default function principal() {}` se convierte en `const __defecto = function principal() {}`: la función conserva su `name`, pero ya no se "eleva" (*hoisting*) como una declaración. En ESM real, `principal` existiría desde el principio del módulo.
- **Las exportaciones del paquete no son un *namespace* de ESM.** El objeto de `import * as ns` en ESM es un *module namespace object*: no tiene prototipo, sus claves están ordenadas alfabéticamente, es inmutable y tiene `Symbol.toStringTag` igual a `"Module"`. El tuyo es un objeto normal con *getters*. Por eso las pruebas ordenan las claves antes de comparar.
- **Lo que no admite el analizador**: `export * from`, `export { x } from "…"` (que tu expresión regular confundiría con un `export { x }` local), `export const a = 1, b = 2` (solo verías `a`), imports en varias líneas, `import()` dinámico y cualquier cosa que aparezca en una plantilla de varias líneas. Cada uno de esos casos es un argumento para usar un AST, y todos los *bundlers* reales lo hacen.
</details>
