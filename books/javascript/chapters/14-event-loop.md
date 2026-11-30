# El bucle de eventos por dentro

JavaScript ejecuta tu código en un solo hilo y, aun así, una página atiende clics mientras descarga datos y un servidor de Node atiende miles de conexiones. La pieza que lo hace posible es el **bucle de eventos**: una cola de trabajo pendiente y un ciclo que la va vaciando. Casi todos los misterios de la asincronía (por qué una promesa va antes que un `setTimeout(0)`, por qué un bucle largo congela la interfaz) se resuelven sabiendo qué colas hay, quién mete cosas en ellas y cuándo se vacían.

Al terminar sabrás qué pone la especificación ECMAScript y qué pone el *host* (el navegador o Node), cómo es el bucle del navegador según la especificación HTML (tareas, microtareas y renderizado), cuáles son las fases del bucle de Node y en qué se diferencia todo esto del bucle de asyncio que conoces de Python (capítulo 21 de *Python por dentro*). Las promesas por dentro son el capítulo 15; aquí son solo la forma más corta de crear una microtarea.

## Un hilo, una pila y ejecución hasta el final

El motor tiene una **pila de llamadas** (la *execution context stack* de la especificación): cada llamada apila un contexto de ejecución y cada `return` lo desapila. Hay una pila por hilo, así que en cada instante se ejecuta una sola cosa.

La consecuencia más importante es la **ejecución hasta el final** (*run-to-completion*): cuando el bucle de eventos empieza a ejecutar un trozo de trabajo (un *callback* de un temporizador, el manejador de un clic), nada lo interrumpe hasta que la pila vuelve a quedar vacía. Un temporizador que vence a mitad no "salta": espera su turno.

```js
const orden = [];
const inicio = performance.now();

setTimeout(() => {
  orden.push("timeout");
  console.log(performance.now() - inicio >= 50); // => true
  console.log(orden.join(" → ")); // => bucle terminado → timeout
}, 0);

while (performance.now() - inicio < 50) {} // 50 ms de CPU sin soltar el hilo
orden.push("bucle terminado");
```

El temporizador de 0 ms vence enseguida, pero su *callback* no puede ejecutarse hasta que termine el bucle: la pila está ocupada. Es la ventaja de la multitarea cooperativa de asyncio (entre dos puntos de espera nadie te interrumpe, así que no necesitas *locks*) y su riesgo: si un trozo de trabajo no termina, **nadie más avanza**. Ni clics ni repintado en el navegador; ni respuestas en un servidor de Node.

Un solo hilo para tu código no significa un proceso de un solo hilo: el navegador hace la red en otros hilos, Node usa un *pool* de hilos de libuv para ficheros y parte de `crypto`, y el recolector de V8 marca en paralelo (capítulo 5). Lo único es el hilo que ejecuta JavaScript; para tener varios hacen falta *workers* (capítulo 17).

## Qué pone ECMAScript y qué pone el *host*

La especificación ECMAScript **no define un bucle de eventos**. Ni `setTimeout` ni `setImmediate` son parte del lenguaje (capítulo 1). Lo que sí define son los **jobs**: trabajos que hay que ejecutar más tarde, cuando la pila esté vacía. Las promesas crean *jobs* para sus reacciones (capítulo 15) llamando a la operación abstracta `HostEnqueuePromiseJob`, y la especificación solo exige dos cosas al *host*: que los ejecute en el orden en que se encolaron y que no ejecute uno mientras haya código en la pila.

Todo lo demás lo decide el *host*: el navegador implementa los *jobs* como **microtareas** dentro del bucle que define la especificación HTML de WHATWG, y Node usa la cola de microtareas de V8 junto a un bucle construido sobre **libuv**, una biblioteca en C. Por eso hay dos niveles de garantía: el orden de las reacciones de promesas lo garantiza ECMAScript y es igual en todas partes; el orden entre un temporizador y un `setImmediate`, o cuándo se repinta una página, depende del *host* (y, como verás, de la versión de Node).

## El bucle del navegador según HTML

La especificación HTML describe el bucle con dos tipos de cola:

- **Colas de tareas** (*task queues*). Una **tarea** es una unidad de trabajo completa: ejecutar un `<script>`, despachar un evento de clic, el *callback* de un `setTimeout`, un mensaje de `postMessage`, la respuesta de una petición de red. Hay **varias** colas (por fuente: eventos de usuario, red, temporizadores…), y el navegador elige de cuál sacar en cada vuelta, con un criterio que la especificación no fija.
- **Una cola de microtareas**. Las microtareas son las reacciones de promesas, los *callbacks* de `queueMicrotask` y los de `MutationObserver`.

Simplificando el modelo de procesamiento, cada vuelta del bucle hace esto:

1. Elegir una cola de tareas y ejecutar **una** tarea, la primera que se pueda ejecutar.
2. Hacer un **punto de control de microtareas** (*microtask checkpoint*): ejecutar microtareas **mientras la cola no esté vacía**. Las microtareas que se encolen durante el punto de control se ejecutan en ese mismo punto de control.
3. Si es momento de pintar (hay una **oportunidad de renderizado**), actualizar el renderizado: ejecutar los *callbacks* de `requestAnimationFrame`, recalcular estilos y *layout*, y pintar.

El paso 2 tiene una regla menos conocida: el punto de control también se hace cada vez que la pila se vacía tras ejecutar un *callback*, aunque sea dentro de una misma tarea. Si un clic real del usuario (no `el.click()`, que despacha el evento de forma síncrona) dispara dos manejadores, las microtareas del primero se ejecutan antes que el segundo.

Así, dos temporizadores con una microtarea cada uno se intercalan. En Node ocurre lo mismo desde la versión 11, que empezó a vaciar las microtareas después de **cada** temporizador (antes, tras todos los de la fase):

```js
const orden = [];
setTimeout(() => {
  orden.push("tarea 1");
  Promise.resolve().then(() => orden.push("microtarea 1"));
}, 0);
setTimeout(() => {
  orden.push("tarea 2");
  Promise.resolve().then(() => orden.push("microtarea 2"));
}, 0);
setTimeout(() => {
  console.log(orden.join(" → ")); // => tarea 1 → microtarea 1 → tarea 2 → microtarea 2
}, 10);
```

## Las microtareas se vacían enteras

Como el punto de control ejecuta microtareas **hasta que la cola queda vacía**, una microtarea que encola otra no cede el turno: la nueva se ejecuta antes que cualquier tarea. Mil microtareas encadenadas pasan antes que un temporizador que ya había vencido.

```js
let microtareas = 0;
setTimeout(() => {
  console.log(`timeout tras ${microtareas} microtareas`); // => timeout tras 1000 microtareas
}, 0);

function otra() {
  microtareas++;
  if (microtareas < 1000) queueMicrotask(otra);
}
queueMicrotask(otra);
```

Si en lugar de mil fueran infinitas, el temporizador no llegaría nunca y, en el navegador, la página no volvería a pintarse: es el **hambre** (*starvation*) de tareas. Un bucle de promesas que no esperan nada real bloquea igual que un `while`. Para ceder el hilo de verdad hay que salir a la cola de **tareas** (`setTimeout`, `MessageChannel`, `scheduler.yield` en Chrome; capítulo 21), no a la de microtareas.

`queueMicrotask(fn)` encola una microtarea sin crear una promesa (es global en el navegador y en Node). Una diferencia con `Promise.resolve().then(fn)`: si `fn` lanza, con `queueMicrotask` es una **excepción sin capturar** (en Node, `uncaughtException`, que termina el proceso), mientras que en el `then` es una **promesa rechazada** (capítulo 12).

## El renderizado y `requestAnimationFrame`

En el navegador, pintar no es una tarea más que compita en igualdad: ocurre entre tareas, cuando hay una oportunidad de renderizado. La especificación no fija la frecuencia; en la práctica la marca la pantalla (unos 16,7 ms por fotograma a 60 Hz) y el navegador puede bajarla, por ejemplo en pestañas ocultas.

`requestAnimationFrame(fn)` programa `fn` para la siguiente actualización del renderizado, justo **antes** de recalcular estilos y pintar. Es el sitio para mover cosas en una animación: `setTimeout(fn, 16)` no está sincronizado con la pantalla y produce saltos.

```javascript
// En un navegador
const caja = document.querySelector("#caja");
caja.style.transform = "translateX(0px)";
caja.style.transform = "translateX(100px)";
// Solo se pinta 100px: los estilos se aplican en la fase de renderizado,
// no en cada asignación. Mientras tu código corre, nadie pinta.

function paso(t) {
  caja.style.transform = `translateX(${(t / 10) % 300}px)`;
  requestAnimationFrame(paso); // una vez por fotograma
}
requestAnimationFrame(paso);
```

Si una tarea tarda más que un fotograma, ese fotograma se pierde; la API Long Tasks llama **tarea larga** a la que pasa de 50 ms. Un `JSON.parse` enorme o un filtrado de 100 000 filas congelan la página igual que el `while` del primer ejemplo; React trocea su renderizado concurrente para devolver el control al bucle entre trozos, y ejecuta `useEffect` normalmente después del pintado (`useLayoutEffect`, antes); su planificador queda para el libro previsto *React por dentro*.

## El bucle de Node: fases

Node ejecuta tu módulo principal y luego entra en el bucle de libuv, que da vueltas mientras haya algo pendiente. Cada vuelta recorre unas **fases**, cada una con su cola de *callbacks*:

```text
   ┌──────────────────────────┐
┌─►│ timers                   │  setTimeout, setInterval vencidos
│  ├──────────────────────────┤
│  │ pending callbacks        │  algunos callbacks de E/S aplazados (errores de TCP…)
│  ├──────────────────────────┤
│  │ idle, prepare            │  uso interno
│  ├──────────────────────────┤
│  │ poll                     │  esperar E/S y ejecutar sus callbacks
│  ├──────────────────────────┤
│  │ check                    │  setImmediate
│  ├──────────────────────────┤
│  │ close callbacks          │  socket.on("close"), etc.
│  └────────────┬─────────────┘
└───────────────┘
```

En la fase **poll** el proceso duerme hasta que el sistema operativo (`epoll` en Linux, `kqueue` en macOS) avisa de datos en algún *socket* o vence el próximo temporizador. Es el `selector.select()` de asyncio.

Un detalle que ha cambiado: según la documentación de Node, **desde libuv 1.45.0 (Node 20)** los temporizadores se ejecutan **después** de la fase *poll* en cada vuelta, y no antes como en versiones anteriores; para no romper nada, libuv sigue ejecutando los temporizadores una vez antes de entrar en el bucle. Node 24 y Node 26 usan libuv 1.52.1 en mis pruebas (`process.versions.uv`), así que los dos se comportan así.

Entre *callback* y *callback* (no entre fases, sino tras **cada** *callback*), Node vacía dos colas que no son de libuv: la de `process.nextTick` y la de microtareas de V8.

## `setImmediate` frente a `setTimeout(0)`

`setImmediate(fn)` ejecuta `fn` en la próxima fase *check*; `setTimeout(fn, 0)`, en la fase de temporizadores, cuando haya pasado al menos 1 ms. ¿Cuál va antes?

- **Desde el módulo principal**, depende de si al llegar a los temporizadores ya ha pasado 1 ms. La documentación de Node lo dice: el orden "no es determinista". En mis pruebas con Node 26, de 6 ejecuciones, 5 daban `immediate` primero. Por eso no lleva salida anotada.
- **Desde un *callback* de E/S**, `setImmediate` va **siempre** antes: el *callback* se ejecuta en la fase *poll*, la siguiente es *check* y los temporizadores tienen que esperar a otra vuelta.

```js
import { readFile } from "node:fs";

const orden = [];
readFile(import.meta.filename, () => {
  // estamos en la fase poll
  setTimeout(() => orden.push("timeout"), 0);
  setImmediate(() => orden.push("immediate"));
  process.nextTick(() => orden.push("nextTick"));
  Promise.resolve().then(() => orden.push("then"));
});

setTimeout(() => {
  console.log(orden.join(" → ")); // => nextTick → then → immediate → timeout
}, 50);
```

Este orden sí es estable: primero las dos colas que se vacían tras cada *callback* (`nextTick` y luego las microtareas), después la fase *check* y, en la vuelta siguiente, el temporizador. El nombre engaña: `setImmediate` es menos inmediato que `nextTick`.

## `process.nextTick` frente a las microtareas

`process.nextTick(fn)` es anterior a las promesas en Node y tiene su propia cola, que Node vacía **antes** que la de microtareas cada vez que termina un *callback*. Un `nextTick` encolado desde otro también va antes que las promesas: Node vacía la cola de `nextTick` entera, incluidos los nuevos, antes de pasar a las microtareas:

```js
const orden = [];
setImmediate(() => {
  process.nextTick(() => {
    orden.push("tick 1");
    process.nextTick(() => orden.push("tick 2"));
  });
  Promise.resolve().then(() => orden.push("then"));
});
setTimeout(() => {
  console.log(orden.join(" → ")); // => tick 1 → tick 2 → then
}, 20);
```

Pero hay una trampa: **en el nivel superior de un módulo ESM, el orden se invierte**. Un módulo ESM se evalúa dentro de la maquinaria de promesas del cargador de módulos (capítulo 10): cuando termina su código síncrono, V8 sigue vaciando su cola de microtareas antes de devolver el control a Node, que es quien procesa la cola de `nextTick`. En CommonJS, el módulo se ejecuta de forma síncrona y la regla normal se cumple. Este bloque ejecuta el mismo código como CommonJS y como ESM:

```js
import { execFileSync } from "node:child_process";

const codigo = `
  const orden = [];
  process.nextTick(() => orden.push("nextTick"));
  Promise.resolve().then(() => orden.push("then"));
  setTimeout(() => console.log(orden.join(" → ")), 5);
`;
const ejecutar = (tipo) =>
  execFileSync(process.execPath, [`--input-type=${tipo}`, "-e", codigo], { encoding: "utf8" }).trim();

console.log(ejecutar("commonjs")); // => nextTick → then
console.log(ejecutar("module")); // => then → nextTick
```

La documentación de Node recomienda usar `queueMicrotask` en lugar de `process.nextTick` en código nuevo, salvo que necesites expresamente lo de `nextTick`: ejecutar algo antes de cualquier promesa. Como las microtareas, una cadena infinita de `nextTick` mata de hambre a todo lo demás, incluida la E/S.

## Por qué `setTimeout(0)` no tarda 0

El retraso de un temporizador es un **mínimo**: el *callback* se ejecuta en la primera vuelta en la que haya vencido y el hilo esté libre. Además, cada entorno impone sus mínimos:

- **Node**: un retraso menor que 1 (o mayor que 2 147 483 647) se convierte en **1 ms**. Por eso `setTimeout(f, 0)` y `setTimeout(g, 1)` son el mismo temporizador y se ejecutan en el orden en que se crearon.
- **Navegador**: la especificación HTML lleva la cuenta del **nivel de anidamiento** (un temporizador creado desde el *callback* de otro tiene un nivel más) y dice que, si el nivel pasa de 5 y el retraso es menor que 4, el retraso se sube a **4 ms**. Además, permite esperar "un tiempo adicional definido por la implementación" para ahorrar energía, y los navegadores lo aplican en pestañas en segundo plano.

```js
const orden = [];
setTimeout(() => orden.push("1 ms"), 1);
setTimeout(() => orden.push("0 ms"), 0); // en Node, 0 se convierte en 1
setTimeout(() => orden.push("2 ms"), 2);

const inicio = performance.now();
let vueltas = 0;
function anidado() {
  if (++vueltas < 10) return setTimeout(anidado, 0);
  console.log(performance.now() - inicio > 5); // => true
}
setTimeout(anidado, 0);

setTimeout(() => {
  console.log(orden.join(" → ")); // => 1 ms → 0 ms → 2 ms
}, 30);
```

Diez temporizadores de 0 ms encadenados tardan en Node unos 10 ms (en mis pruebas, entre 9,9 y 11 ms): cada uno cuesta al menos una vuelta del bucle y el mínimo de 1 ms. Node no aplica el mínimo de 4 ms por anidamiento; un navegador, a partir del quinto, sí. Para "en cuanto puedas", en Node usa `setImmediate`; en el navegador, `MessageChannel` o `scheduler.yield` donde exista (capítulo 21).

## Cuándo termina un proceso de Node

En Python, el bucle de asyncio no existe hasta que lo arrancas con `asyncio.run()`. En Node está siempre ahí, y el proceso termina cuando **no queda nada pendiente** que pueda generar trabajo: temporizadores, *sockets* abiertos o peticiones en el *pool* de hilos. Por eso un servidor HTTP no termina nunca. Cada uno de esos *handles* mantiene vivo el proceso mientras tenga una **referencia**; con `unref()` deja de contar, aunque sigue funcionando si el proceso vive por otra razón. Es lo habitual en tareas periódicas como enviar métricas.

```js
const metricas = setInterval(() => {}, 1000);
console.log(metricas.hasRef()); // => true
metricas.unref();
console.log(metricas.hasRef()); // => false
// El proceso termina aquí, sin esperar al intervalo.
```

Una promesa pendiente **no** mantiene vivo el proceso: no es un *handle* de libuv. Si esperas en el nivel superior una promesa que nadie va a resolver, Node termina con el código de salida 13 y el aviso "unsettled top-level await" (capítulo 10).

## Comparación con el bucle de asyncio

El bucle de asyncio (capítulo 21 de *Python por dentro*) tiene piezas parecidas, pero no iguales:

| | asyncio | Navegador | Node |
|---|---|---|---|
| Quién lo arranca | tú, con `asyncio.run()` | siempre existe | siempre existe |
| Cola de trabajo listo | `_ready` (`call_soon`) | colas de tareas | fases de libuv |
| Temporizadores | montículo `_scheduled` | colas de tareas | fase *timers* |
| Espera de E/S | `selectors` | interno | fase *poll* (libuv) |
| Cola prioritaria | no hay | microtareas | `nextTick` y microtareas |

La gran diferencia es la última fila. En asyncio, cuando un *future* se resuelve, sus *callbacks* (por ejemplo, "reanuda esta tarea") se encolan con `call_soon` en la **misma cola** que todo lo demás, detrás de lo que ya estaba listo. En JavaScript, las reacciones de las promesas van a una cola **prioritaria** que se vacía entera antes de la siguiente tarea. Eso hace el orden muy predecible, pero también explica el hambre de tareas, que en asyncio no se da así.

El bloqueo, en cambio, es igual en los dos mundos: una función síncrona lenta en un `async def` de FastAPI congela Uvicorn como un `JSON.parse` gigante congela Node.

## Resumen

- JavaScript ejecuta tu código en un solo hilo, con una sola pila y **hasta el final**: nada interrumpe un *callback* en marcha. Lo que no termina bloquea todo. Un `await` de algo ya resuelto no cede el hilo a otras tareas.
- ECMAScript solo define los *jobs* (como las reacciones de promesas) y su orden. El bucle de eventos lo pone el *host*: HTML en el navegador, libuv en Node.
- En el navegador, cada vuelta ejecuta **una tarea**, vacía **todas** las microtareas y, si toca, **renderiza** (`requestAnimationFrame`, estilos, *layout*, pintado).
- Las microtareas encoladas durante el vaciado van en el mismo vaciado: una cadena infinita mata de hambre a las tareas.
- El bucle de Node tiene fases (*timers*, *pending*, *poll*, *check*, *close*); desde Node 20 los temporizadores se ejecutan tras *poll*. Tras cada *callback*, Node vacía la cola de `nextTick` y luego la de microtareas.
- `setImmediate` frente a `setTimeout(0)`: orden no determinista desde el módulo principal; desde un *callback* de E/S, `setImmediate` primero.
- En el nivel superior de un módulo ESM, las promesas se ejecutan antes que `process.nextTick`; en CommonJS, al revés. En código nuevo, `queueMicrotask`.
- `setTimeout(0)` tarda al menos 1 ms en Node y, en el navegador, 4 ms tras cinco niveles de anidamiento, más lo que añada el navegador en segundo plano.
- Node termina cuando no quedan *handles* con referencia (`unref()`); una promesa pendiente no lo mantiene vivo.
- Frente a asyncio: allí todo va a una sola cola (`call_soon`) y el bucle se arranca a mano; aquí las promesas tienen cola prioritaria.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Predice el orden de <code>A</code> a <code>F</code> en un módulo ESM de Node</summary>

```js
const orden = [];
setTimeout(() => orden.push("A"), 0);
queueMicrotask(() => {
  orden.push("B");
  queueMicrotask(() => orden.push("C"));
});
Promise.resolve().then(() => orden.push("D"));
orden.push("E");
setTimeout(() => {
  Promise.resolve().then(() => orden.push("F"));
}, 0);
setTimeout(() => {
  console.log(orden.join(" ")); // => E B D C A F
}, 20);
```

`E` es código síncrono: va primero. Después se vacía la cola de microtareas en orden de llegada: `B` y `D` estaban encoladas, y `C` la encola `B` durante el vaciado, así que va detrás de `D` pero en el mismo vaciado. Después vienen las tareas: el primer temporizador apunta `A` y el segundo encola `F`, que se ejecuta al terminar ese *callback*, antes que el temporizador que imprime. En un navegador el orden sería el mismo.
</details>

<details class="ej" markdown="1">
<summary>2. Trocea un cálculo largo para no bloquear el bucle</summary>

Suma los números del 1 al 3 000 000 por trozos de 100 000, cediendo el hilo entre trozos, y comprueba que un temporizador programado al principio se ejecuta **antes** de que termine la suma.

```js
const orden = [];
setTimeout(() => orden.push("temporizador"), 0);

function sumarPorTrozos(n, trozo) {
  return new Promise((resolver) => {
    let total = 0;
    let i = 1;
    function paso() {
      const fin = Math.min(i + trozo, n + 1);
      for (; i < fin; i++) total += i;
      if (i <= n) setImmediate(paso); // cede el hilo: vuelve a la cola de tareas
      else resolver(total);
    }
    paso();
  });
}

const total = await sumarPorTrozos(3_000_000, 100_000);
orden.push("suma terminada");
console.log(total); // => 4500001500000
console.log(orden.join(" → ")); // => temporizador → suma terminada
```

La clave es programar cada trozo como **tarea** (`setImmediate`; en el navegador, `setTimeout` o `scheduler.yield`): con `queueMicrotask(paso)`, todos los trozos irían en el mismo vaciado de microtareas y el temporizador esperaría al final. Trocear alarga un poco el tiempo total, pero el bucle atiende lo demás entre trozos.
</details>

<details class="ej" markdown="1">
<summary>3. El indicador de carga que nunca aparece</summary>

En una aplicación React, al pulsar "Exportar" se ejecuta este manejador. El indicador "Exportando…" no se ve nunca, aunque el `setCargando(true)` está antes del cálculo. ¿Por qué? ¿Cómo lo arreglarías?

```javascript
async function alExportar() {
  setCargando(true);
  const csv = generarCsv(filas); // 800 ms de CPU, síncrono
  descargar(csv);
  setCargando(false);
}
```

`setCargando(true)` no pinta nada: pide un renderizado para más tarde, y el navegador solo pinta entre tareas. La tarea del clic sigue ocupada 800 ms y, al terminar, `setCargando(false)` ya ha deshecho el cambio: React agrupa los dos `setState` y el usuario ve la página congelada. Que sea `async` no cambia nada: no hay ningún `await` antes del cálculo.

Para arreglarlo hay que devolver el control al bucle **antes** de calcular, de forma que haya una oportunidad de renderizado: por ejemplo, `await new Promise((r) => setTimeout(r, 0))` justo después de `setCargando(true)` (una promesa ya resuelta no basta: sería una microtarea). Mejor aún, saca `generarCsv` a un *Web Worker* (capítulo 17) y el hilo principal quedará libre. Es el mismo diagnóstico que el de un `async def` de FastAPI que hace trabajo de CPU.
</details>
