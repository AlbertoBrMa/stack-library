# Qué es JavaScript hoy

Escribes JavaScript todos los días: componentes de React, un `fetch` a tu API de FastAPI, un script de Vite. Pero si te preguntan qué parte de eso es «JavaScript» y qué parte es del navegador, de Node o de React, la frontera se difumina. ¿`setTimeout` es del lenguaje? ¿Y `console.log`? ¿Por qué `Map.prototype.getOrInsert` funciona en un Node y en otro no, si los dos son «JavaScript moderno»? ¿Quién decide qué entra en el lenguaje y cómo se sabe qué hace exactamente `[1, 2, 3].at(-1)`?

Este capítulo dibuja el mapa que usa el resto del libro: la diferencia entre **el lenguaje** (ECMAScript), **el motor** que lo ejecuta (V8, SpiderMonkey, JavaScriptCore) y **el entorno** que lo rodea (el navegador, Node, Deno, Bun). Verás cómo trabaja el TC39, qué trae ECMAScript 2026 y cómo leer la especificación, que citaremos a menudo. Terminamos con el modo estricto y los módulos.

El libro sigue ese mismo orden, de abajo arriba. La primera parte enseña cómo se ejecuta JavaScript: el motor V8, los valores, los objetos y la memoria. La segunda abre el lenguaje (ámbitos, `this`, prototipos, iteradores, módulos, metaprogramación y errores) y la tercera, la asincronía, del bucle de eventos a los *workers*. La cuarta baja al trabajo diario: colecciones, texto, rendimiento, seguridad y lo que hacen las herramientas con tu código. Cada parte termina con un proyecto para hacer sin IA, y cada capítulo distingue lo que **garantiza la especificación** de lo que es **detalle de implementación** de V8.

## Lenguaje, motor y entorno

En *Python por dentro* (capítulo 1) separamos el **lenguaje Python**, definido por su documentación de referencia, de **CPython**, el programa en C que lo ejecuta. En JavaScript la separación es todavía más clara, porque hay tres piezas y cada una la hace gente distinta:

1. **El lenguaje: ECMAScript.** Es una especificación, la ECMA-262, que publica cada año la organización Ecma International. Define la sintaxis, los tipos, los objetos predefinidos (`Array`, `Promise`, `Map`, `JSON`, `Math`…) y qué tiene que pasar exactamente al ejecutar cada construcción. Nada de pantallas, redes ni ficheros. «JavaScript» es, en la práctica, el nombre comercial de ECMAScript (la marca la tiene Oracle, herencia de Sun).
2. **El motor.** Es el programa que lee el código y lo ejecuta cumpliendo la especificación: **V8** (Chrome, Edge, Node, Deno), **SpiderMonkey** (Firefox) y **JavaScriptCore** (Safari y Bun). Hay otros, como Hermes (React Native) o QuickJS.
3. **El entorno o *host*.** Es el programa que empotra el motor y le da acceso al mundo: el navegador añade el DOM, `fetch`, `localStorage` y los temporizadores; Node añade `process`, el sistema de ficheros y los módulos `node:*`. El *host* también decide **cuándo** se ejecuta tu código: el bucle de eventos es suyo, no del motor (capítulo 14).

La consecuencia práctica es que, cuando algo «no funciona en JavaScript», la primera pregunta es en cuál de las tres capas está. Un `TypeError` al leer una propiedad de `undefined` es del lenguaje. Que `window` no exista en Node es del entorno. Que un bucle vaya más lento al cambiar el tipo de un argumento es del motor (capítulo 2).

## Qué pone el lenguaje y qué pone el *host*

`setTimeout`, `fetch` y `console` no son JavaScript: la especificación de ECMAScript no los menciona. `setTimeout` y `fetch` están definidos en estándares de WHATWG (la especificación HTML y la de Fetch), y Node los implementa por compatibilidad. `console` tiene su propia especificación en WHATWG (Console Standard).

Lo puedes comprobar sin salir de Node. El módulo `node:vm` crea un **contexto** nuevo: un objeto global recién hecho, con los objetos predefinidos de ECMAScript, pero sin nada de lo que Node añade al suyo:

```js
import vm from "node:vm";

const contexto = vm.createContext({});
const enContexto = (codigo) => vm.runInContext(codigo, contexto);

console.log(enContexto("typeof Array")); // => function
console.log(enContexto("typeof Promise")); // => function
console.log(enContexto("typeof setTimeout")); // => undefined
console.log(enContexto("typeof fetch")); // => undefined
console.log(enContexto("typeof queueMicrotask")); // => undefined
console.log(enContexto("typeof process")); // => undefined
console.log(enContexto("typeof console")); // => object
console.log(enContexto("typeof Intl")); // => object
console.log(typeof setTimeout, typeof process); // => function object
```

Dos casos merecen una aclaración. En el contexto vacío **sí** existe `console`, aunque no sea de ECMAScript: V8 trae su propia implementación de la API de consola y la instala en cada contexto (dentro de `vm` no imprime nada a menos que la conectes tú). Y también existe `Intl`, que no está en la ECMA-262 sino en una especificación hermana, la **ECMA-402**, que el motor implementa junto al lenguaje (capítulo 20).

La frontera no es solo una lista de nombres. La especificación deja **huecos** que tiene que rellenar el *host*, y los llama *host hooks*: operaciones como `HostEnqueuePromiseJob` (dónde se encolan las reacciones de una promesa), `HostLoadImportedModule` (cómo se encuentra el fichero de un `import`) o `HostPromiseRejectionTracker` (qué hacer con una promesa rechazada que nadie captura). Por eso el orden entre una promesa y un `setTimeout` lo garantiza HTML, no ECMAScript; por eso `import "./x.js"` resuelve rutas distintas en el navegador y en Node, y por eso Node mata el proceso ante un rechazo sin capturar mientras el navegador solo escribe un aviso en la consola (capítulo 12).

Cuando revises código, también el generado por una IA, esta distinción te ahorra errores: un componente que usa `process.env` en el navegador, un script de Node que confía en `window`, o una librería «universal» que llama a `setImmediate`, que existe en Node y no en los navegadores.

## Los motores y los entornos

Los tres grandes motores implementan la misma especificación, pero por dentro son muy distintos. Todos empiezan interpretando un bytecode y compilan a código máquina lo que se ejecuta mucho (un JIT por niveles), pero cada uno con sus piezas: en V8 son Ignition, Sparkplug, Maglev y TurboFan (capítulo 2); en SpiderMonkey, un intérprete, el *Baseline* y WarpMonkey; en JavaScriptCore, LLInt, Baseline, DFG y FTL. Las *hidden classes* (capítulo 4) se llaman *maps* en V8, *shapes* en SpiderMonkey y *structures* en JavaScriptCore.

Los entornos que te vas a encontrar:

| Entorno | Motor | Para qué |
|---|---|---|
| Chrome, Edge, Opera | V8 | Navegador |
| Firefox | SpiderMonkey | Navegador |
| Safari | JavaScriptCore | Navegador |
| Node | V8 | Servidor, herramientas (Vite, ESLint, tu *bundler*) |
| Deno | V8 | Servidor, con permisos y TypeScript de serie |
| Bun | JavaScriptCore | Servidor y herramientas, centrado en la velocidad |

Este libro usa **Node 26** (con V8 14.6) como referencia y comprueba los ejemplos también con **Node 24** (V8 13.6), las dos versiones LTS actuales. Cada versión de Node fija una de V8 (`process.versions.v8`), y eso responde a «¿qué JavaScript tengo?». En el navegador no tienes esa garantía: el código lo ejecuta el navegador del usuario, con la versión que tenga. De ahí que Vite tenga una opción `build.target` y que existan los *polyfills* (capítulo 23).

## El TC39 y cómo entra algo en el lenguaje

El lenguaje lo decide el **TC39**, el comité técnico 39 de Ecma. Lo forman los fabricantes de navegadores, otras empresas y expertos invitados; decide por consenso y trabaja en público, en GitHub (`github.com/tc39`).

Cada novedad es una **propuesta** que avanza por fases (*stages*):

- **Fase 0**: una idea.
- **Fase 1**: el problema merece estudio; hay un responsable (*champion*).
- **Fase 2**: hay borrador de especificación; los detalles aún pueden cambiar.
- **Fase 2.7** (añadida en 2024): diseño aprobado; faltan los tests.
- **Fase 3**: hay tests en *test262*, la batería oficial, y se recomienda implementarla.
- **Fase 4**: terminada, con dos implementaciones que pasan los tests. Entra en la siguiente edición.

El borrador vivo está en `tc39.es/ecma262`; cada mes de junio, la Asamblea General de Ecma aprueba una **edición** con lo que esté en fase 4 a principios de año. **ECMAScript 2026**, la 17.ª edición, se aprobó en junio de 2026. Según la tabla oficial de propuestas terminadas de TC39, incluye:

| Propuesta | Qué añade | Node 24 | Node 26 |
|---|---|---|---|
| `Error.isError` | Saber si algo es un error de verdad (capítulo 12) | sí | sí |
| `Array.fromAsync` | `Array.from` para iterables asíncronos | sí | sí |
| Acceso al texto fuente en `JSON.parse` | `JSON.rawJSON` y el texto original en el *reviver* (capítulo 19) | sí | sí |
| *Upsert* | `Map.prototype.getOrInsert` y `getOrInsertComputed` | no | sí |
| *Iterator sequencing* | `Iterator.concat` (capítulo 9) | no | sí |
| Base64 en `Uint8Array` | `Uint8Array.fromBase64`, `toBase64`, *hex* (capítulo 19) | no | sí |
| `Math.sumPrecise` | Suma sin pérdida de precisión intermedia | no | no |

La última fila es una buena lección: **que algo esté en el estándar no significa que tu motor lo tenga**. `Math.sumPrecise` está en ES2026 y, sin embargo, no existe en Node 24 ni en Node 26 (V8 no lo ha activado todavía). Al revés también pasa: `Temporal`, la nueva API de fechas, está en fase 4 pero la tabla de TC39 la sitúa en **ES2027**, y aun así Node 26 ya la trae activada (Node 24 no). Lo mismo ocurre con la gestión explícita de recursos (`using`, capítulo 12), prevista para ES2027.

```js
console.log(typeof Error.isError, typeof JSON.rawJSON); // => function function
console.log(typeof Math.sumPrecise); // => undefined
```

La regla práctica: antes de usar algo nuevo, comprueba en qué fase está y si tu motor lo trae (`node -p "typeof Map.prototype.getOrInsert"`, o las tablas de compatibilidad de MDN). Hazlo también con las API recientes que te proponga una IA: mezclan con facilidad propuestas en fase 2 con funciones disponibles.

Frente a Python, donde CPython es la implementación de referencia, en JavaScript **la especificación es la referencia** y ningún motor manda: por eso se exigen dos implementaciones para la fase 4.

## Cómo leer la especificación

La especificación no es una guía de uso: es un programa escrito en pseudocódigo. Asusta al principio, pero con cuatro convenciones se lee bien, y te da respuestas que ningún tutorial te da con certeza.

**Operaciones abstractas.** Son funciones internas de la especificación, que JavaScript no expone: `ToBoolean`, `ToNumber`, `ToPrimitive`, `Get`, `Call`, `LengthOfArrayLike`… Se escriben con nombre propio y argumentos, y otras partes las llaman. Cuando decimos «el `if` llama a `ToBoolean` sobre la condición», hablamos de una de ellas.

**Ranuras internas** (*internal slots*) y **métodos internos**, entre dobles corchetes: `[[Prototype]]` es el prototipo de un objeto, `[[Get]]` el método interno que lee una propiedad, `[[Call]]` lo que tiene un objeto para poder llamarse como función. No son propiedades: no puedes leerlas con `obj["[[Prototype]]"]`. Algunas tienen una puerta de acceso (`Object.getPrototypeOf`), otras no.

***Completion records*.** Cada paso de la especificación devuelve un registro con un tipo (`normal`, `return`, `throw`, `break` o `continue`) y un valor. Una excepción no es un mecanismo aparte: es un *completion record* de tipo `throw` que se propaga hacia arriba. Esto explica cosas que parecen magia, como que un `return` dentro de `finally` se trague una excepción (capítulo 12).

**Los signos `?` y `!`.** Como casi cualquier paso puede lanzar una excepción, la especificación tiene dos abreviaturas:

- `? Operación(x)` significa «llama a la operación; si devuelve un *completion* anormal (una excepción), devuélvelo tal cual; si no, quédate con el valor». Es el `?` de Rust o un `raise` implícito.
- `! Operación(x)` significa «llama a la operación; **no puede** fallar aquí, y si fallase sería un error de la especificación».

Con eso, mira cómo define la especificación `ToBoolean(argument)`, la operación que usa cualquier `if`, `!`, `&&` o `||`:

1. Si *argument* es un booleano, devuelve *argument*.
2. Si *argument* es `undefined`, `null`, `+0`, `-0`, `NaN`, `0n` o la cadena vacía, devuelve `false`.
3. NOTA: este paso se sustituye en la sección B.3.6.1.
4. Devuelve `true`.

No hay ni un `?`: `ToBoolean` nunca lanza ni ejecuta tu código. Y la lista de valores falsos es **cerrada**: todo lo demás es verdadero, incluidos `[]`, `{}`, `" "` y un objeto `new Boolean(false)`. Python, en cambio, pregunta al objeto (`__bool__` o `__len__`), así que una lista vacía es falsa. En JavaScript un objeto no puede decidir si es falso. Bueno, casi: la nota del paso 3 remite al anexo B, que describe la ranura `[[IsHTMLDDA]]`, una excepción que solo tiene `document.all` en los navegadores, falso por compatibilidad con páginas de los noventa.

```js
console.log(Boolean(0n), Boolean(-0), Boolean("")); // => false false false
console.log(Boolean([]), Boolean({}), Boolean(" ")); // => true true true
console.log(Boolean(new Boolean(false))); // => true
```

### Un ejemplo de principio a fin: `Array.prototype.at`

`at` llegó en ES2022 y es corta, así que se puede seguir entera. La especificación dice, para `Array.prototype.at(index)`:

1. Sea *O* el resultado de `? ToObject(this value)`.
2. Sea *len* el resultado de `? LengthOfArrayLike(O)`.
3. Sea *relativeIndex* el resultado de `? ToIntegerOrInfinity(index)`.
4. Si *relativeIndex* ≥ 0, sea *k* = *relativeIndex*.
5. Si no, sea *k* = *len* + *relativeIndex*.
6. Si *k* < 0 o *k* ≥ *len*, devuelve `undefined`.
7. Devuelve `? Get(O, ! ToString(𝔽(k)))`.

Cada línea tiene consecuencias observables:

- **Paso 1:** `ToObject` lanza `TypeError` con `null` y `undefined`, y convierte una cadena en su objeto envoltorio. Por eso `at` funciona sobre una cadena con `call`.
- **Paso 2:** lee la propiedad `length` (con `Get`, así que ejecuta un *getter* si lo hay) y la convierte en un entero entre 0 y 2⁵³ − 1. Es un método **genérico**: sirve cualquier objeto con `length`.
- **Paso 3:** `ToIntegerOrInfinity` convierte el índice a número y **trunca** los decimales: `NaN` pasa a 0, `1.7` a 1 y `"-1"` a −1. Y ocurre **después** de leer `length`.
- **Paso 6:** fuera de rango devuelve `undefined`, no lanza.
- **Paso 7:** el `!` de `ToString` dice que convertir un entero a cadena no puede fallar; el `?` de `Get` dice que leer la propiedad sí (un *getter* podría lanzar).

Lo podemos comprobar todo, incluido el orden de los pasos 2 y 3, con un objeto que apunta cada vez que se le consulta algo:

```js
const pasos = [];
const parecidoArray = {
  get length() { pasos.push("lee length"); return 3; },
  get 2() { pasos.push("lee 2"); return "c"; },
};
const indice = { valueOf() { pasos.push("convierte índice"); return -1; } };

console.log(Array.prototype.at.call(parecidoArray, indice)); // => c
console.log(pasos.join(" → ")); // => lee length → convierte índice → lee 2
```

```js
const xs = [10, 20, 30];
console.log(xs.at(1.7), xs.at("-1"), xs.at(NaN), xs.at(5)); // => 20 30 10 undefined
console.log(Array.prototype.at.call("hola", -1)); // => a

try {
  Array.prototype.at.call(null, 0);
} catch (error) {
  console.log(error.name); // => TypeError
}
```

La especificación no habla de memoria ni de si `at` es más lenta que `xs[xs.length - 1]`: eso es cosa del motor, que puede tomar atajos para los *arrays* normales siempre que el resultado observable sea el de esos siete pasos. Esta es la distinción que vamos a mantener todo el libro: **lo que garantiza la especificación** frente a **lo que hace V8 para ir rápido**.

Ante una duda concreta («¿`sort` es estable?»), busca la operación en `tc39.es/ecma262`, donde cada operación enlaza a su definición; MDN enlaza a la sección exacta al final de cada página.

## El modo estricto

JavaScript nació en 1995 con decisiones que hoy se consideran errores: asignar a una variable no declarada creaba una global, los fallos al escribir en propiedades de solo lectura se ignoraban en silencio y `this` se convertía en el objeto global en una llamada simple. Como la web no se puede romper (hay páginas de hace veinte años que siguen funcionando), ES5 (2009) no cambió esas reglas: añadió una **variante** del lenguaje que se activa voluntariamente, el **modo estricto**.

Se activa con la directiva `"use strict"` al principio de un script o de una función. Es una cadena suelta, sin efecto en motores antiguos: así se activa sin romper nada. La especificación llama a estas cadenas iniciales *directive prologue*, y por eso existen otras directivas que no son del lenguaje, como `"use client"` y `"use server"` de los React Server Components: el motor las ignora y el *bundler* las lee.

Las diferencias principales:

- Asignar a un nombre no declarado lanza `ReferenceError` en vez de crear una global.
- Escribir en una propiedad no escribible, o añadirla a un objeto congelado, lanza `TypeError` en vez de no hacer nada.
- En una llamada simple (`f()`), `this` es `undefined`, no el objeto global (capítulo 7).
- Se prohíben `with`, los literales octales `017` y los parámetros repetidos, y `eval` no puede crear variables en el ámbito que lo llama (capítulo 22).

Los bloques de este libro son **módulos**, y los módulos son siempre estrictos. Para ver el modo descuidado (*sloppy mode*) usamos otra vez `vm`, que ejecuta el código como un *script* clásico:

```js
import vm from "node:vm";

try {
  noDeclarada = 5;
} catch (error) {
  console.log(error.name); // => ReferenceError
}
console.log(vm.runInNewContext("otra = 5; typeof otra")); // => number

const congelado = Object.freeze({ a: 1 });
try {
  congelado.a = 2;
} catch (error) {
  console.log(error.name); // => TypeError
}
console.log(vm.runInNewContext("const c = Object.freeze({ a: 1 }); c.a = 2; c.a")); // => 1

console.log((function () { return this; })()); // => undefined
console.log(vm.runInNewContext("(function () { return typeof this; })()")); // => object
```

El modo descuidado no se ha ido: es el que obtienes en una etiqueta `<script>` normal o en un fichero CommonJS sin directiva. Las clases (capítulo 8) son también siempre estrictas.

## Scripts y módulos

La otra gran división es entre **scripts** y **módulos** (ESM, de *ECMAScript modules*). Hasta ES2015 solo había scripts: todos compartían el ámbito global, y el orden de las etiquetas `<script>` decidía qué existía cuándo. Los módulos, que veremos a fondo en el capítulo 10, cambian varias cosas a la vez:

- Cada módulo tiene **su propio ámbito**: un `var` o una función del nivel superior no se convierten en propiedades de `globalThis`, como pasa en un script.
- Son **estrictos** siempre, sin directiva.
- `this` en el nivel superior es `undefined`.
- Se cargan en tres fases (construcción, enlace y evaluación), así que todos los `import` estáticos se resuelven **antes** de ejecutar una sola línea.
- Admiten `await` en el nivel superior e `import.meta`.

```js
var configuracion = { modo: "prueba" };

console.log(this); // => undefined
console.log("configuracion" in globalThis); // => false
console.log(typeof import.meta.url); // => string
console.log(import.meta.url.startsWith("file://")); // => true

const respuesta = await Promise.resolve(42);
console.log(respuesta); // => 42
```

Una cosa que confunde a menudo: **el mismo texto se comporta distinto según cómo se cargue**. En Node, un `.mjs` es siempre un módulo y un `.cjs` siempre CommonJS; un `.js` depende del campo `"type"` del `package.json` más cercano (y, desde Node 22.7, Node detecta la sintaxis ESM si no hay `"type"`). En el navegador manda el atributo: `<script type="module">`. Si una línea con `await` en el nivel superior falla con `SyntaxError`, el problema no es la línea: es que el fichero se ha cargado como script.

## Resumen

- **ECMAScript** (ECMA-262) define el lenguaje; **los motores** (V8, SpiderMonkey, JavaScriptCore) lo ejecutan; **el *host*** (navegador, Node, Deno, Bun) da acceso al mundo y gobierna el bucle de eventos.
- `setTimeout`, `fetch`, `queueMicrotask` y `process` no son del lenguaje. `console` tampoco, aunque V8 lo traiga; `Intl` es la ECMA-402.
- Los *host hooks* son los huecos que rellena el entorno: cola de promesas, resolución de `import`, rechazos sin capturar.
- El TC39 avanza las propuestas por las fases 0, 1, 2, 2.7, 3 y 4. ES2026 es la 17.ª edición.
- Estar en el estándar no garantiza estar en tu motor (`Math.sumPrecise`), ni al revés (`Temporal`, en Node 26 antes de ES2027).
- Claves para leer la especificación: operaciones abstractas, ranuras `[[...]]`, *completion records*, `?` (propaga la excepción) y `!` (no puede fallar).
- `ToBoolean` tiene una lista cerrada de valores falsos: un objeto nunca es falso (salvo `document.all`).
- El modo estricto convierte errores silenciosos en excepciones. Módulos y clases son siempre estrictos.
- Que un fichero sea módulo o script depende de cómo se cargue.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Clasifica cada nombre según quién lo define: <code>Promise</code>, <code>setTimeout</code>, <code>Intl.NumberFormat</code>, <code>document</code>, <code>queueMicrotask</code>, <code>JSON</code>, <code>Buffer</code>.</summary>

- `Promise` y `JSON`: ECMAScript (ECMA-262). Existen en cualquier motor, también en un contexto vacío de `vm`.
- `Intl.NumberFormat`: ECMA-402, la especificación de internacionalización. La implementa el motor, no el *host*.
- `setTimeout` y `queueMicrotask`: la especificación HTML (WHATWG). Node los implementa por compatibilidad, pero no los da el motor.
- `document`: el DOM, solo en el navegador.
- `Buffer`: exclusivo de Node.

</details>

<details class="ej" markdown="1">
<summary>2. Sin ejecutarlo, deduce de los pasos de la especificación qué devuelve <code>Array.prototype.at.call({ length: "2", 0: "a", 1: "b" }, -0.9)</code> y luego compruébalo.</summary>

- Paso 2: `LengthOfArrayLike` lee `length` y aplica `ToLength`, que convierte `"2"` en el número 2.
- Paso 3: `ToIntegerOrInfinity(-0.9)` trunca hacia cero y da 0.
- Paso 4: 0 ≥ 0, así que *k* = 0.
- Paso 7: lee la propiedad `"0"` y devuelve `"a"`.

```js
const objeto = { length: "2", 0: "a", 1: "b" };
console.log(Array.prototype.at.call(objeto, -0.9)); // => a
console.log(Array.prototype.at.call(objeto, -1.1)); // => b
```

Con `-1.1` el truncado da −1, así que *k* = 2 + (−1) = 1 y devuelve `"b"`. Si creías que `at` redondea, habrías dicho `"b"` en el primer caso.
</details>

<details class="ej" markdown="1">
<summary>3. Una IA te genera un módulo de utilidades para tu proyecto de Vite que usa <code>Map.prototype.getOrInsertComputed</code> para una caché y lo pruebas con Node 26 sin problemas. ¿Qué compruebas antes de subirlo?</summary>

Tres cosas, una por capa:

1. **El estándar:** `getOrInsertComputed` es la propuesta *Upsert*, de ES2026. Es lenguaje estable.
2. **El motor de quien lo ejecuta:** en Node 24 (V8 13.6) no existe, y en los navegadores depende de la versión. En un servidor con Node 24 o en un navegador antiguo fallará con `TypeError`.
3. **Las herramientas:** Vite transpila la sintaxis según `build.target`, pero **no** añade métodos a los objetos predefinidos. Para eso hace falta un *polyfill* (capítulo 23) o la alternativa a mano:

```js
function obtenerOCalcular(mapa, clave, calcular) {
  if (!mapa.has(clave)) mapa.set(clave, calcular(clave));
  return mapa.get(clave);
}

const cache = new Map();
console.log(obtenerOCalcular(cache, "a", (k) => k.toUpperCase())); // => A
console.log(obtenerOCalcular(cache, "a", () => "otro")); // => A
```

Lo que funciona en tu Node no dice nada del entorno donde se ejecutará el código.
</details>
