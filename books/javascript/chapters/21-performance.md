# Rendimiento

En el capítulo 22 de *Python por dentro* la regla de oro era «no optimices lo que no has medido», y aquí sigue valiendo, pero con un problema añadido: en JavaScript, **medir es más difícil**. CPython ejecuta tu código siempre de la misma forma (con su intérprete especializado y, si lo activas, un JIT todavía experimental), así que un `timeit` es razonablemente fiable. V8, en cambio, cambia el código mientras lo mides: lo interpreta, observa los tipos que pasan, lo compila con hasta tres compiladores distintos, lo desoptimiza si te sales de lo previsto y elimina lo que no sirve. Un *microbenchmark* ingenuo puede medir cualquiera de esas fases, o nada.

En este capítulo vas a ver cómo medir de verdad, por qué engañan los *microbenchmarks*, qué código le gusta al JIT, cuánto pesa el recolector y cómo no bloquear el hilo principal (lo que en React el usuario nota como «va a tirones»). La especificación no habla de rendimiento: todo lo de V8 que veas aquí es **detalle de implementación**.

## El orden correcto

Antes de tocar nada, el mismo orden que en Python:

1. **Mide** dónde se va el tiempo con un perfilador, no con la intuición.
2. **Algoritmo y estructuras de datos**: un `array.includes` dentro de un bucle es O(n²); un `Set` lo deja en O(n) (capítulo 19).
3. **E/S y red**: en el *frontend*, cascadas de `fetch` que podrían ir en paralelo (capítulo 16), imágenes enormes, *bundles* gigantes (capítulo 23); en Node, consultas en bucle (el N+1 de siempre).
4. **El renderizado**: en React, componentes que se repintan sin necesidad, la causa más común de lentitud en el navegador.
5. Solo entonces, **código amigable para el JIT**, que es lo que este capítulo explica por dentro.

## Relojes: `performance.now()` y `process.hrtime.bigint()`

`Date.now()` no sirve para medir: tiene resolución de milisegundos y sigue al reloj del sistema, que puede saltar hacia atrás si NTP lo corrige. Para medir intervalos hay dos relojes **monótonos**:

```js
const inicio = performance.now();
let total = 0;
for (let i = 0; i < 1_000_000; i++) total += i;
const ms = performance.now() - inicio;
console.log(typeof ms, ms >= 0); // => number true

const t0 = process.hrtime.bigint();
JSON.stringify({ lista: Array.from({ length: 1000 }, (_, i) => i) });
const ns = process.hrtime.bigint() - t0;
console.log(typeof ns, ns > 0n); // => bigint true
```

`performance.now()` es de la especificación *High Resolution Time* (no de ECMAScript), existe en el navegador y en Node y da milisegundos con decimales. `process.hrtime.bigint()` es solo de Node y da nanosegundos. En el navegador, la resolución se **reduce a propósito** (unos 100 µs, o 5 µs con aislamiento entre orígenes) contra ataques como Spectre (capítulo 17). `performance.mark` y `performance.measure` dejan tus fases visibles en el panel *Performance* de Chrome.

## Perfilar: dónde se va el tiempo de verdad

Un cronómetro te dice cuánto; un **perfilador de muestreo** te dice dónde. V8 trae uno: cada cierto tiempo (por defecto, cada milisegundo más o menos) interrumpe el hilo y anota qué pila de llamadas se estaba ejecutando. Las funciones que aparecen en más muestras son las que más tiempo consumen. Es como `py-spy` en Python.

En Node, la forma más sencilla es arrancar con `--cpu-prof`, que escribe un fichero `.cpuprofile` al salir:

```bash
node --cpu-prof --cpu-prof-dir=perfiles servidor.mjs
# Abre el fichero en Chrome DevTools (pestaña Performance → Load profile)
# o en https://www.speedscope.app para ver el flame graph.
```

Con `node --inspect` y `chrome://inspect` tienes el perfilador de Chrome conectado al proceso. Y desde el propio código, el módulo `node:inspector` habla el mismo protocolo que DevTools:

```js
import { Session } from "node:inspector/promises";

function lenta() {
  let s = 0;
  for (let i = 0; i < 3e7; i++) s += Math.sqrt(i) % 7;
  return s;
}
function rapida() {
  let s = 0;
  for (let i = 0; i < 1e5; i++) s += i;
  return s;
}

const sesion = new Session();
sesion.connect();
await sesion.post("Profiler.enable");
await sesion.post("Profiler.start");
lenta();
rapida();
const { profile } = await sesion.post("Profiler.stop");
sesion.disconnect();

const nodos = new Map(profile.nodes.map((n) => [n.id, n.callFrame.functionName]));
const muestras = new Map();
for (const id of profile.samples) {
  const nombre = nodos.get(id) || "(anónima)";
  muestras.set(nombre, (muestras.get(nombre) ?? 0) + 1);
}
const masCara = [...muestras].sort((a, b) => b[1] - a[1])[0][0];
console.log(masCara); // => lenta
```

El perfil es un árbol de nodos (una función en una pila concreta) y una lista de muestras que apuntan a ellos: lo que el *flame graph* pinta como barras. En el navegador, el panel *Performance* graba además el diseño y la pintura, y marca en rojo las **tareas largas**.

## Por qué engañan los *microbenchmarks*

Un *microbenchmark* mide un trozo pequeño de código aislado. En V8 hay al menos cuatro trampas.

**El calentamiento.** Una función empieza en el intérprete Ignition; si se llama mucho, pasa por Sparkplug, Maglev y TurboFan (capítulo 2). Las primeras ejecuciones son mucho más lentas que las siguientes, así que medir una sola vez mide sobre todo el intérprete y la compilación:

```js
function distancia(a, b) {
  const dx = a.x - b.x;
  const dy = a.y - b.y;
  return Math.sqrt(dx * dx + dy * dy);
}
const p = { x: 1, y: 2 };
const q = { x: 4, y: 6 };

function lote() {
  const inicio = performance.now();
  let s = 0;
  for (let i = 0; i < 10_000; i++) s += distancia(p, q);
  return performance.now() - inicio;
}

const tiempos = Array.from({ length: 50 }, lote);
const primero = tiempos[0];
const mejorDelFinal = Math.min(...tiempos.slice(-10));
console.log(primero > mejorDelFinal * 5); // => true
```

En mis pruebas, el primer lote tarda entre 30 y 70 veces más que los últimos. Por eso las herramientas serias (`mitata`, `tinybench`, el `bench` de Vitest) calientan primero y repiten muchas veces, y conviene quedarse con la mediana o el mínimo.

**La eliminación de código muerto.** Si el resultado de un cálculo no se usa y el compilador puede demostrar que no tiene efectos, lo quita. Tu *benchmark* mide un bucle vacío:

```js
function sinUsar() {
  const inicio = performance.now();
  for (let i = 0; i < 3e7; i++) Math.sqrt(i);
  return performance.now() - inicio;
}
function usado() {
  const inicio = performance.now();
  let s = 0;
  for (let i = 0; i < 3e7; i++) s += Math.sqrt(i);
  globalThis.resultado = s;
  return performance.now() - inicio;
}
sinUsar();
usado();
console.log(usado() > sinUsar() * 2); // => true
```

En mis pruebas con Node 24 y 26, la versión que descarta el resultado es unas 8 veces más «rápida»: TurboFan ha borrado la raíz cuadrada. La solución es **consumir siempre el resultado** (sumarlo, guardarlo fuera, imprimirlo al final).

**OSR.** Si una función tiene un bucle muy largo, V8 no espera a la siguiente llamada para optimizarla: la compila mientras se ejecuta y **salta al código optimizado a mitad del bucle** (*on-stack replacement*; la traza de `--trace-osr` está en el capítulo 2). Un *benchmark* con un bucle gigante en una sola función mide código OSR, que quizá no se parezca al de tu aplicación, donde la función se llama muchas veces con bucles cortos.

**Los tipos del *benchmark* no son los de producción.** Si mides siempre con el mismo tipo de objeto, el JIT especializa para ese tipo; en tu aplicación llegan cinco formas distintas y el código es otro.

Conclusión: un *microbenchmark* compara dos alternativas en condiciones controladas, y solo vale si después **se nota en un perfil de la aplicación real**.

## Ver al JIT trabajar: optimizar y desoptimizar

El capítulo 2 explica el mecanismo con los intrínsecos de `--allow-natives-syntax` y las trazas de `--trace-opt` y `--trace-deopt`: los *feedback vectors* registran qué tipos han pasado por cada operación, el compilador especula con ellos y protege cada suposición con una **comprobación**; si un día llega otra cosa (un `"42"` donde siempre hubo `42`), el código optimizado se tira y la ejecución vuelve a un nivel inferior. Para medir rendimiento te quedas con dos ideas. Una desoptimización aislada no es grave; el problema es el **ciclo** de optimizar y desoptimizar una función caliente, tras el que V8 la deja en un nivel más bajo. Y los intrínsecos no son una API: no intentes leer los bits de `%GetOptimizationStatus`, cuyo significado **cambió entre V8 13.6 y 14.6** (en mis pruebas, el mismo estado da `1010001` en Node 24 y `101001` en Node 26); los `%ActiveTierIs…` son más estables.

## Código amigable para el JIT

Todo se resume en **dale al motor datos predecibles** (capítulo 4).

### Formas estables y monomorfismo

Cada objeto tiene una *hidden class* (un *map* en V8) que depende de **qué propiedades tiene y en qué orden se añadieron**, y cada lectura `o.x` lleva una caché en línea que recuerda las formas vistas: con una forma es **monomórfica** (una comparación y una lectura a desplazamiento fijo), con dos a cuatro es **polimórfica** y a partir de ahí es **megamórfica** y recurre a una tabla global (capítulo 4). Inicializar todas las propiedades en el constructor, siempre en el mismo orden, garantiza una sola forma. ¿Cuánto cuesta no hacerlo? Medido sin intrínsecos, leyendo `o.x` sobre objetos de 1 y de 20 formas:

```js
const crear = (formas) => Array.from({ length: 10_000 }, (_, i) => {
  const o = { x: i };
  o["p" + (i % formas)] = 0;
  return o;
});
const cuerpo = "let s = 0; for (let r = 0; r < 600; r++) for (let i = 0; i < objs.length; i++) s += objs[i].x; return s;";

function medir(formas) {
  const sumarX = new Function("objs", cuerpo);
  const objs = crear(formas);
  sumarX(objs);
  const tiempos = [];
  for (let k = 0; k < 3; k++) {
    const inicio = performance.now();
    sumarX(objs);
    tiempos.push(performance.now() - inicio);
  }
  return Math.min(...tiempos);
}

const mono = medir(1);
const mega = medir(20);
console.log(mega > mono * 2); // => true
```

Cada `new Function` compila una función independiente, con su propio *feedback*, para que las medidas no se contaminen. En mis pruebas, la versión megamórfica es entre 4 y 5 veces más lenta, pero fíjate en la escala: 6 millones de lecturas en unas decenas de milisegundos. Solo importa en código **muy caliente** (un *parser*, un *canvas*, una librería de estado); en un componente normal no lo notarás.

### Cambiar tipos, `delete` y los huecos

- **No cambies el tipo de una variable o propiedad** en código caliente: un campo que a veces es número y a veces cadena genera desoptimizaciones y operaciones genéricas. Si algo puede faltar, usa `null` siempre del mismo modo, no a veces `0` y a veces `""`.
- **`delete` pasa el objeto a modo diccionario**. Para «quitar» una propiedad de un objeto que se usa mucho, ponla a `undefined`; para un diccionario de verdad, usa `Map` (capítulo 19).
- **Los *arrays* sin huecos** y con un solo tipo de elemento usan los tipos de elementos rápidos (`PACKED_SMI_ELEMENTS`, `PACKED_DOUBLE_ELEMENTS`). Las transiciones son de ida: un *array* que tuvo un hueco o un decimal no vuelve atrás.
- **`arguments`** fue durante años un freno famoso. En el V8 actual, en modo estricto y en ESM (que siempre es estricto), se optimiza bien en los casos habituales; aun así, los parámetros *rest* (`...args`) son más claros y dan un *array* de verdad.

Lo de `delete` y lo de los *arrays* lo comprobaste con intrínsecos en el capítulo 4 (`%HasFastProperties`, `%HasHoleyElements`, `%HasSmiElements`). Todo ello es lo que debes buscar al revisar código caliente generado por una IA: propiedades condicionales en distinto orden, `delete` para limpiar campos, `new Array(n)` rellenado a saltos.

## Memoria y recolector: asignar menos

El recolector de V8 (Orinoco, capítulo 5) es muy bueno con objetos de vida corta, pero cada recolección cuesta tiempo, parte de él con el hilo principal parado. Crear millones de objetos que sobreviven un rato provoca muchas recolecciones; reutilizar memoria, muy pocas. Node expone cada pausa como una entrada de tipo `gc` del `PerformanceObserver`:

```js
import { PerformanceObserver } from "node:perf_hooks";

let recolecciones = 0;
const observador = new PerformanceObserver((lista) => {
  recolecciones += lista.getEntries().length;
});
observador.observe({ entryTypes: ["gc"] });
const pausa = () => new Promise((resolver) => setTimeout(resolver, 30));
const N = 1_000_000;

await pausa();
let antes = recolecciones;
const objetos = [];
for (let i = 0; i < N; i++) objetos.push({ x: i, y: i * 2 });
await pausa();
const conObjetos = recolecciones - antes;

antes = recolecciones;
const plano = new Float64Array(N * 2);
for (let i = 0; i < N; i++) {
  plano[2 * i] = i;
  plano[2 * i + 1] = i * 2;
}
await pausa();
const conTypedArray = recolecciones - antes;

console.log(conObjetos > conTypedArray); // => true
observador.disconnect();
```

Un millón de puntos como objetos provocan varias recolecciones (8 en mis pruebas); los mismos datos en un `Float64Array` (capítulo 19), ninguna: es un único bloque de memoria sin punteros que el recolector tenga que recorrer. En código que procesa muchos datos, la forma de los datos importa tanto como el algoritmo.

Un matiz: si un objeto no escapa de la función, TurboFan puede **eliminar la asignación** (*escape analysis*), así que un *benchmark* que crea objetos temporales y los descarta puede no asignar nada.

Reglas prácticas: reutiliza estructuras en bucles calientes; evita encadenar `map().filter().map()` sobre listas enormes (cada paso crea un *array* intermedio; los *iterator helpers* del capítulo 9 no); y vigila que la memoria no crezca sin parar (eso es una fuga, capítulo 5).

## El hilo principal: tareas largas y trocear el trabajo

En el navegador, JavaScript, el estilo, el diseño y la pintura comparten **un solo hilo** (capítulo 14): mientras una tarea se ejecuta, la página no responde. Una **tarea larga** es la que pasa de **50 ms**, y la métrica INP (*Interaction to Next Paint*) de las Core Web Vitals mide cuánto tarda la página en reaccionar. En Node, una tarea de 200 ms retrasa 200 ms todas las peticiones.

La solución es **trocear** y ceder el control entre trozos. En Node, ceder con `setImmediate` deja pasar a los temporizadores y la E/S. El ejemplo mide cuánto se retrasa un `setTimeout(0)` con el trabajo de golpe y troceado:

```js
import { setImmediate as ceder } from "node:timers/promises";

function trabajar(ms) {
  const fin = performance.now() + ms;
  while (performance.now() < fin);
}
function retrasoDeUnTemporizador() {
  const pedido = performance.now();
  return new Promise((resolver) => setTimeout(() => resolver(performance.now() - pedido), 0));
}

const medidaBloqueada = retrasoDeUnTemporizador();
trabajar(120);
const bloqueado = await medidaBloqueada;

const medidaTroceada = retrasoDeUnTemporizador();
for (let i = 0; i < 24; i++) {
  trabajar(5);
  await ceder();
}
const troceado = await medidaTroceada;

console.log(bloqueado >= 100, troceado < 50); // => true true
```

El mismo trabajo total (120 ms) retrasa el temporizador más de 100 ms si se hace de golpe y unos 10 ms troceado en pedazos de 5 ms. En el navegador, la herramienta pensada para esto es **`scheduler.yield()`**, que cede el hilo y continúa con prioridad sobre otras tareas del mismo nivel (a diferencia de `setTimeout(0)`, que te manda al final de la cola y sufre los mínimos de 4 ms del capítulo 14). Está en Chrome desde la 129 y en Firefox desde la 142, pero **no en Safari** ni en Node, así que hay que comprobarla:

```javascript
// Navegador
async function procesarTodo(elementos) {
  for (const [i, elemento] of elementos.entries()) {
    procesar(elemento);
    if (i % 100 === 0) {
      if (globalThis.scheduler?.yield) await scheduler.yield();
      else await new Promise((resolver) => setTimeout(resolver, 0));
    }
  }
}
```

React hace algo parecido: su planificador trabaja en porciones de pocos milisegundos y cede entre ellas, lo que permite que `startTransition` no congele la página. Si el trabajo es de CPU pura y largo, llévalo a un *worker* (capítulo 17).

## Resumen

- Mide primero y en este orden: algoritmo, E/S, renderizado y, al final, el JIT. La especificación no dice nada de rendimiento; todo lo de V8 es **detalle de implementación**.
- Mide intervalos con **`performance.now()`** o **`process.hrtime.bigint()`**, nunca con `Date.now()`. En el navegador, la resolución se reduce a propósito.
- Encuentra el código caro con un **perfilador de muestreo** (`--cpu-prof`, `--inspect`, `node:inspector`).
- Los ***microbenchmarks*** engañan por el **calentamiento**, la **eliminación de código muerto**, el **OSR** y los tipos sintéticos. Calienta, repite, consume el resultado y confirma en un perfil real.
- V8 **especula** con los tipos vistos y **desoptimiza** si fallan; `--trace-opt` y `--trace-deopt` lo muestran. Los bits de `%GetOptimizationStatus` cambian entre versiones.
- Código amigable para el JIT: **formas estables** (mismas propiedades, mismo orden), lecturas **monomórficas**, tipos que no cambian, sin `delete` y ***arrays* sin huecos**.
- Asignar menos reduce las pausas del **recolector**; el *escape analysis* puede hacer que un *benchmark* no asigne nada.
- Las **tareas largas** (más de 50 ms) congelan la página: trocea y cede (`setImmediate` en Node, **`scheduler.yield()`** en Chrome y Firefox) o usa un *worker*.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un compañero publica en el canal del equipo que «<code>for</code> es 10 veces más rápido que <code>forEach</code>», con un <i>benchmark</i> que ejecuta cada versión una vez sobre un <i>array</i> de 1000 números y no usa el resultado. ¿Qué le dirías?</summary>

Que su medida no demuestra nada. Ejecuta cada versión **una sola vez**, así que mide el intérprete y la compilación. **No usa el resultado**, así que el compilador puede eliminar trabajo. Y 1000 elementos tardan microsegundos: el ruido es del mismo orden que la medida.

Un *benchmark* serio calienta, repite alternando, consume el resultado y compara medianas; con eso, en V8 las dos suelen quedar cerca, porque TurboFan incorpora (*inline*) la *callback*. Y la pregunta importante es otra: ¿ese bucle aparece en un perfil? Si no, elige lo más legible.
</details>

<details class="ej" markdown="1">
<summary>2. Esta función crea objetos con formas distintas según los datos. Reescríbela para que todos tengan la misma forma y compruébalo con <code>%HaveSameMap</code>.</summary>

```javascript
function crearUsuario(datos) {
  const u = {};
  if (datos.admin) u.rol = "admin";
  u.nombre = datos.nombre;
  if (datos.email) u.email = datos.email;
  return u;
}
```

Según los datos, el objeto puede tener `rol` o no, `email` o no, y `nombre` en primera o segunda posición: hasta cuatro formas distintas, y cualquier código que lea `u.nombre` sobre una lista de usuarios se vuelve polimórfico. La solución es crear siempre todas las propiedades, en el mismo orden, con un valor «vacío» consistente:

```js
// node: --allow-natives-syntax
function crearUsuario(datos) {
  return {
    nombre: datos.nombre,
    rol: datos.admin ? "admin" : null,
    email: datos.email ?? null,
  };
}
const ana = crearUsuario({ nombre: "Ana", admin: true });
const luis = crearUsuario({ nombre: "Luis", email: "luis@ejemplo.com" });
console.log(%HaveSameMap(ana, luis)); // => true
console.log(ana.rol, luis.rol); // => admin null
```

También es mejor para quien lee el código: la forma está escrita en un solo sitio, como en una *dataclass* de Python.
</details>

<details class="ej" markdown="1">
<summary>3. Un usuario se queja de que al pegar un CSV de 50.000 filas en tu aplicación de React la página se congela unos segundos. El perfil de Chrome muestra una sola tarea de 3 s en <code>parsearCSV</code>. Propón dos soluciones y di cuándo elegir cada una.</summary>

El problema es una **tarea larga**: 3 s sin ceder el hilo, durante los que la página no pinta ni responde.

1. **Trocear y ceder.** Procesa las filas por lotes (por ejemplo, 1000) y cede entre lotes con `scheduler.yield()` (o `setTimeout(0)`). La página responde y puedes pintar una barra de progreso, a cambio de tardar algo más en total. Es lo sencillo si el *parser* es tuyo.
2. **Llevarlo a un *worker*** (capítulo 17). El *parser* corre en otro hilo y manda las filas con `postMessage`. Es lo correcto para trabajo de CPU largo que no necesita el DOM. Ojo: el resultado se copia con el clonado estructurado (capítulo 17), que para 50.000 objetos también cuesta; si puedes, devuelve *typed arrays* transferibles.

Mira también lo de alrededor: pintar 50.000 filas de golpe puede costar más que el *parser*; virtualiza la lista.
</details>
