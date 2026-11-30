# `async`/`await`

Con las promesas del capítulo anterior puedes escribir cualquier flujo asíncrono, pero leerlo cuesta: cada paso es un `.then`, los errores van por otro carril y un `if` en medio obliga a anidar. `async`/`await` (ES2017) deja escribir ese flujo como código secuencial, con `try/catch`, bucles y variables locales. No añade nada que las promesas no pudieran hacer: es una forma de pausar una función y reanudarla cuando una promesa se resuelve.

Vas a ver cómo se traduce a un generador más promesas, cuántas microtareas cuesta un `await`, por qué `return await` no es redundante, cómo V8 reconstruye las trazas de pila asíncronas y los tres fallos más comunes en código real (y en el que genera una IA): `await` en serie cuando se podía ir en paralelo, concurrencia sin límite y peticiones que nadie cancela. Al final, la comparación con `async def` de Python (capítulo 21 de *Python por dentro*).

## Qué es una función `async`

La especificación garantiza tres cosas de una función `async`:

1. **Siempre devuelve una promesa.** Si hace `return x`, la promesa se cumple con `x`; si lanza, se rechaza. Nunca lanza de forma síncrona hacia quien la llama.
2. **Empieza a ejecutarse en el acto**, de forma síncrona, hasta el primer `await`. No hay que «arrancarla».
3. En cada `await` **se suspende**, devuelve el control y se reanuda más tarde desde una microtarea.

```js
const orden = [];

async function tarea() {
  orden.push("antes del await");
  await null;
  orden.push("después del await");
  throw new Error("algo falló");
}

const p = tarea();
orden.push("tras llamar");
console.log(p instanceof Promise); // => true

p.catch((error) => {
  orden.push(`rechazo: ${error.message}`);
  console.log(orden.join(" | ")); // => antes del await | tras llamar | después del await | rechazo: algo falló
});
```

Lo que hay antes del primer `await` se ejecuta antes que `"tras llamar"`. Y el `throw` se convierte en un rechazo: si validas argumentos al principio de una función `async`, el error aparece donde alguien espere la promesa, no en la llamada.

## La traducción: un generador y un ejecutor

Antes de 2017, librerías como `co` conseguían esta sintaxis con generadores (capítulo 9): el generador hace `yield` de una promesa y un ejecutor le devuelve el valor con `next(valor)` o el error con `throw(error)`. `async`/`await` es esa idea metida en el lenguaje:

```js
function ejecutar(generadorFn, ...args) {
  return new Promise((resolver, rechazar) => {
    const gen = generadorFn(...args);
    function paso(metodo, valor) {
      let r;
      try {
        r = gen[metodo](valor);
      } catch (error) {
        rechazar(error);
        return;
      }
      if (r.done) {
        resolver(r.value);
        return;
      }
      Promise.resolve(r.value).then((v) => paso("next", v), (e) => paso("throw", e));
    }
    paso("next", undefined);
  });
}

const esperar = (ms, v) => new Promise((ok) => setTimeout(() => ok(v), ms));

function* sumarDespacio(a, b) {
  const x = yield esperar(5, a);
  try {
    yield Promise.reject(new Error("fallo a propósito"));
  } catch (error) {
    return `${x + b} (capturé: ${error.message})`;
  }
}

const resultado = await ejecutar(sumarDespacio, 2, 3);
console.log(resultado); // => 5 (capturé: fallo a propósito)
```

`await expr` es `yield expr`; la promesa de la función es la `new Promise` de `ejecutar`; el `try/catch` funciona porque el ejecutor llama a `gen.throw(error)`; y la primera parte se ejecuta en el acto porque `paso("next")` se llama sin esperar. Babel y TypeScript, al compilar para navegadores antiguos, hacían esto mismo: si ves `_asyncToGenerator` en un *bundle* viejo, ya sabes qué es.

En V8, la función usa las mismas instrucciones de bytecode que los generadores para suspender y reanudar (`SuspendGenerator` y `ResumeGenerator` en Node 24 y 26), y el marco suspendido se guarda en el *heap*.

## Qué hace `await` según la especificación

La operación abstracta `Await(value)` hace, resumida:

1. `promise = ? PromiseResolve(%Promise%, value)`: si `value` ya es una promesa nativa, la usa tal cual; si no, crea una promesa resuelta con `value`.
2. `PerformPromiseThen(promise, onFulfilled, onRejected)`: le cuelga dos reacciones internas, una que reanuda la función con el valor y otra que la reanuda lanzando el motivo.
3. Suspende el contexto de ejecución y devuelve el control.

Cuando la promesa se cumple, un `PromiseReactionJob` (capítulo 15) reanuda la función: **un `await` sobre una promesa ya cumplida cuesta una microtarea**. Hasta 2018 costaba tres, porque el paso 1 creaba siempre una promesa nueva y la resolvía con `value`. V8 propuso usar `PromiseResolve`, lo activó en V8 7.2 (Chrome 72, Node 12) y el cambio entró en la especificación: es la *await optimization* del blog de V8. Se ve con su experimento:

```js
const orden = [];
const p = Promise.resolve();

(async () => {
  await p;
  orden.push("tras await");
})();

p.then(() => orden.push("tick a")).then(() => orden.push("tick b"));

setTimeout(() => {
  console.log(orden.join(" → ")); // => tras await → tick a → tick b
}, 0);
```

La reacción del `await` se registró antes que la de `tick a` y se ejecuta en el mismo turno. En Node 10 salía `tick a → tick b → tras await`.

El atajo solo vale para **promesas nativas**: un *thenable* (un objeto con método `then`) hay que envolverlo, y eso añade un `PromiseResolveThenableJob`, una microtarea más. No se nota en rendimiento, pero explica por qué los ejemplos de orden de este libro (capítulos 14 y 15) dan un resultado exacto: la especificación fija los pasos y los tres motores la siguen.

## `return` frente a `return await`

Dentro de una función `async`, `return promesa` y `return await promesa` acaban con el mismo valor. Hay dos diferencias.

**Microtareas.** Con `return promesa`, la promesa implícita de la función se *resuelve con otra promesa*, y eso encola un `PromiseResolveThenableJob` y luego la reacción: dos microtareas. Con `return await promesa`, el `await` cuesta una y el `return` de un valor normal, ninguna. Si cuelgas un `.then` de cada versión, el de `return await` se ejecuta antes. Por eso la regla de ESLint `no-return-await` está obsoleta desde 2023.

**Errores.** Esta es la que muerde. Un `try/catch` solo captura lo que pasa mientras la función está dentro del `try`. Con `return promesa`, la función sale del `try` en el acto, y si la promesa se rechaza después, el `catch` no se entera:

```js
async function cargarUsuario() {
  throw new Error("BD caída");
}

async function sinAwait() {
  try {
    return cargarUsuario();
  } catch {
    return "valor por defecto";
  }
}

async function conAwait() {
  try {
    return await cargarUsuario();
  } catch {
    return "valor por defecto";
  }
}

const a = await sinAwait().catch((error) => `se escapó: ${error.message}`);
const b = await conAwait();
console.log(a); // => se escapó: BD caída
console.log(b); // => valor por defecto
```

Con `finally` y `using` (capítulo 12) pasa lo mismo: liberas el recurso antes de que la promesa termine de usarlo. Regla práctica: **dentro de un `try`, `return await` siempre**.

## Las trazas de pila asíncronas

`error.stack` (capítulo 12) es una foto de la pila cuando se creó el error. Con código asíncrono se queda corta: una función reanudada desde una microtarea no tiene debajo a quien la llamó, sino al bucle de microtareas. Antes de 2019, los errores de una API en Node acababan en `at process._tickCallback` y poco más.

V8 lo resolvió con las **trazas de pila asíncronas de coste cero** (*zero-cost async stack traces*, por defecto desde V8 7.3). Una función suspendida en un `await` continuará justo donde se suspendió, así que, al crear el error, V8 recorre la cadena de promesas que esperan («a la de `c` la espera `b`, a la de `b` la espera `a`») y añade un marco `at async …` por cada una. Mientras no haya errores, no cuesta nada.

```js
async function c() {
  await null;
  throw new Error("fallo");
}
async function b() { await c(); }
async function a() { await b(); }

try {
  await a();
} catch (error) {
  const marcos = error.stack.split("\n").slice(1).map((linea) => linea.trim().split(" (")[0]);
  console.log(marcos.slice(0, 3)); // => [ 'at c', 'at async b', 'at async a' ]
}
```

Funciona con `await` y `Promise.all`, pero **no con cadenas de `.then`**, donde el sitio en que se registra el *callback* no dice quién espera el resultado: otra razón para preferir `await` en el servidor. El formato de `stack` es detalle de implementación; SpiderMonkey y JavaScriptCore tienen el suyo.

## Secuencial frente a paralelo

El error de rendimiento más común es esperar en serie cosas independientes: tres `await` seguidos tardan la suma de los tres.

```js
const esperar = (ms, v) => new Promise((ok) => setTimeout(() => ok(v), ms));
const pedir = (nombre) => esperar(40, nombre);

let t = performance.now();
const u = await pedir("usuario");
const p = await pedir("pedidos");
const n = await pedir("avisos");
const enSerie = performance.now() - t;

t = performance.now();
const todos = await Promise.all([pedir("usuario"), pedir("pedidos"), pedir("avisos")]);
const enParalelo = performance.now() - t;

console.log(enSerie >= 115); // => true
console.log(enParalelo < 100, todos.length, u + p + n === todos.join("")); // => true 3 true
```

Lo que pone en marcha el trabajo es **llamar a la función**; `Promise.all` solo espera a la vez promesas que ya estaban en marcha. Podrías lanzar las tres, guardarlas en variables y luego hacer tres `await`, pero si la segunda se rechaza mientras esperas la primera, no tiene manejador: Node lo ve como un rechazo sin manejar y, desde Node 15, termina el proceso (capítulo 12). `Promise.all` cuelga sus manejadores de todas a la vez y no tiene el problema. Ningún combinador (capítulo 15) cancela a las perdedoras: siguen hasta el final.

Y `await` dentro de `forEach` no espera nada: `forEach` ignora la promesa de tu *callback*. En serie, `for…of` con `await`; en paralelo, `Promise.all(lista.map(async (x) => …))`.

## Limitar la concurrencia

`Promise.all(ids.map(cargar))` con 10 000 ids lanza 10 000 peticiones a la vez: la API remota responde 429 o el *pool* de la base de datos se agota. Hace falta un **límite**: como mucho N operaciones en vuelo. Lo más sencillo son N «trabajadores» que comparten un índice; como entre dos `await` no se ejecuta nadie más (capítulo 14), `siguiente++` no necesita cerrojo:

```js
async function mapConLimite(elementos, limite, fn) {
  const resultados = new Array(elementos.length);
  let siguiente = 0;
  async function trabajador() {
    while (siguiente < elementos.length) {
      const i = siguiente++;
      resultados[i] = await fn(elementos[i], i);
    }
  }
  const n = Math.min(limite, elementos.length);
  await Promise.all(Array.from({ length: n }, trabajador));
  return resultados;
}

const esperar = (ms) => new Promise((ok) => setTimeout(ok, ms));
let enVuelo = 0;
let maximo = 0;

const cuadrados = await mapConLimite([1, 2, 3, 4, 5, 6, 7, 8], 3, async (x) => {
  enVuelo++;
  maximo = Math.max(maximo, enVuelo);
  await esperar(5 + (x % 3) * 5);
  enVuelo--;
  return x * x;
});

console.log(cuadrados.join(" ")); // => 1 4 9 16 25 36 49 64
console.log(maximo); // => 3
```

Los resultados salen en el orden de la entrada porque cada trabajador escribe en su índice. Si `fn` lanza, `Promise.all` se rechaza, pero los demás trabajadores siguen; para que paren, compárteles una señal de cancelación (más abajo). En Python harías lo mismo con `asyncio.Semaphore` (capítulo 21 de *Python por dentro*).

## `for await` y los iteradores asíncronos

`for await (const x of fuente)` recorre un **iterador asíncrono**, cuyo `next()` devuelve una *promesa* de `{ value, done }` (capítulo 9). Lo fácil es crearlo con un generador asíncrono (`async function*`), que usa `await` y `yield` a la vez. Encaja con datos que llegan por partes: páginas de una API, líneas de un fichero.

```js
const esperar = (ms) => new Promise((ok) => setTimeout(ok, ms));

async function* paginas(total, porPagina) {
  for (let desde = 0; desde < total; desde += porPagina) {
    await esperar(2); // como si fuera una petición HTTP
    yield Array.from({ length: Math.min(porPagina, total - desde) }, (_, i) => desde + i);
  }
}

const vistos = [];
for await (const pagina of paginas(7, 3)) {
  vistos.push(pagina.length);
  if (vistos.length === 2) break; // cierra el generador: no pide la tercera página
}
console.log(vistos); // => [ 3, 3 ]

const todas = await Array.fromAsync(paginas(7, 3));
console.log(todas.flat().length); // => 7
```

Un `break`, un `return` o una excepción dentro de `for await` llaman a `return()` del iterador: el generador ejecuta sus `finally` (ahí se cierran las conexiones) y deja de pedir páginas. `Array.fromAsync` es ES2026 y ya está en Node 24 y 26. Los *iterator helpers* asíncronos siguen siendo una propuesta: no existen en ninguna de las dos.

## Cancelar: `AbortController` y `AbortSignal`

Una promesa no se puede cancelar: representa un resultado, y quien la tiene no controla el trabajo que lo produce. Hace falta otro canal, y la plataforma web estandarizó uno que hoy aceptan `fetch`, `addEventListener`, los temporizadores de Node, `fs` y casi cualquier API moderna. `AbortController` es el mando, que se queda quien quiere poder cancelar; su `signal` (un `AbortSignal`, con `aborted`, `reason`, `throwIfAborted()` y el evento `abort`) se pasa a quien hace el trabajo; y `abort(motivo)` marca la señal y avisa a los suscritos (sin motivo, `reason` es un `DOMException` de `name` `"AbortError"`). No son ECMAScript: los define la especificación DOM de WHATWG y Node los ofrece como globales. La cancelación es **cooperativa**: abortar no detiene nada; cada operación mira la señal y se rinde. Así se escribe una función que la respeta:

```js
function dormir(ms, { signal } = {}) {
  return new Promise((resolver, rechazar) => {
    signal?.throwIfAborted();
    const temporizador = setTimeout(() => {
      signal?.removeEventListener("abort", alAbortar);
      resolver();
    }, ms);
    function alAbortar() {
      clearTimeout(temporizador);
      rechazar(signal.reason);
    }
    signal?.addEventListener("abort", alAbortar, { once: true });
  });
}

const controlador = new AbortController();
setTimeout(() => controlador.abort(), 10);

const inicio = performance.now();
try {
  await dormir(10_000, { signal: controlador.signal });
} catch (error) {
  console.log(error.name); // => AbortError
}
console.log(performance.now() - inicio < 1000); // => true
```

Las tres partes importan: comprobar la señal al empezar, liberar el recurso al abortar y quitar el *listener* al terminar bien, para no acumularlos en una señal de larga vida (capítulo 5).

Dos fábricas cubren los casos de siempre. `AbortSignal.timeout(ms)` se aborta sola pasado ese tiempo, con un `DOMException` de `name` `"TimeoutError"` (así distingues un *timeout* de una cancelación del usuario). `AbortSignal.any([s1, s2])` se aborta cuando lo haga cualquiera, con el motivo de la primera (en Node desde la 20.3). Juntas expresan la política típica de un *backend*: «cancela si el cliente se va o si pasan 2 segundos».

```js
import { setTimeout as esperar } from "node:timers/promises";

const porUsuario = new AbortController();
const senal = AbortSignal.any([porUsuario.signal, AbortSignal.timeout(20)]);

try {
  await esperar(5000, "respuesta", { signal: senal }); // como un fetch lento
} catch (error) {
  console.log(senal.reason.name); // => TimeoutError
  console.log(error.name, "por", error.cause.name); // => AbortError por TimeoutError
}
```

Los temporizadores de Node envuelven el motivo en un `AbortError` y lo dejan en `cause`; `fetch` rechaza directamente con `signal.reason`. Para distinguir un *timeout*, mira `signal.reason`.

En React es el patrón para que una respuesta lenta no pise a una más reciente: el efecto crea un `AbortController`, pasa la señal a `fetch` y su limpieza llama a `abort()`. (Y por eso el *callback* de `useEffect` no puede ser `async`: debe devolver la limpieza, no una promesa.)

## *Timeouts* sin fugas

Si la operación no acepta una señal, el *timeout* se hace con `Promise.race` y un temporizador (en el ejercicio 2 del capítulo 12 está la misma idea con `DisposableStack` y un error propio):

```js
async function conTimeout(promesa, ms) {
  let temporizador;
  const limite = new Promise((_, rechazar) => {
    temporizador = setTimeout(() => rechazar(new Error(`más de ${ms} ms`)), ms);
  });
  try {
    return await Promise.race([promesa, limite]);
  } finally {
    clearTimeout(temporizador);
  }
}

const esperar = (ms, v) => new Promise((ok) => setTimeout(() => ok(v), ms));

const rapida = await conTimeout(esperar(5, "a tiempo"), 100);
console.log(rapida); // => a tiempo

const lenta = await conTimeout(esperar(200, "tarde"), 20).catch((error) => error.message);
console.log(lenta); // => más de 20 ms
```

El `finally` con `clearTimeout` evita la fuga clásica: sin él, cada llamada deja vivo un temporizador que, en Node, además mantiene despierto el proceso. Y el límite de la técnica: cuando gana el *timeout*, la operación lenta **sigue en marcha**; solo has dejado de esperarla. Para cancelar de verdad, tiene que aceptar una señal.

## Comparación con `async def` de Python

Las sintaxis se parecen tanto que es fácil llevarse los reflejos de un lenguaje al otro (capítulo 21 de *Python por dentro*):

| | Python (`asyncio`) | JavaScript |
|---|---|---|
| Llamar a la función | Crea una corrutina; no ejecuta nada | Ejecuta hasta el primer `await` |
| El bucle | Hay que arrancarlo: `asyncio.run(main())` | Lo trae el *host* y ya está girando |
| Olvidar el `await` | No se ejecuta (`never awaited`) | Se ejecuta, pero nadie mira el error |
| Cancelar | `task.cancel()` inyecta `CancelledError` | Señales cooperativas (`AbortSignal`) |
| Si un hermano falla | `TaskGroup` cancela al resto | `Promise.all` se rechaza; el resto sigue |

¿Por qué no hay `asyncio.run`? En Python, el bucle es una librería que tu programa arranca. JavaScript nació dentro de un navegador que **ya era** un bucle de eventos: ECMAScript ni siquiera lo define, solo pide al *host* una cola de trabajos (*jobs*) que se vacía tras cada tarea (capítulo 14). Node ejecuta tu *script* y luego entra en su bucle.

Olvidar el `await` es el bug que más verás al revisar código generado por IA: `guardarLog(evento)` sin `await` funciona casi siempre, pero si falla, el rechazo sin manejar tumba el proceso (`@typescript-eslint/no-floating-promises` lo detecta). Y la cancelación es la diferencia más profunda: en `asyncio`, el bucle controla cada tarea y puede despertarla con una excepción; en JavaScript, una promesa no sabe quién la produce, así que la cancelación viaja por un canal aparte.

## Resumen

- Una función `async` siempre devuelve una promesa, se ejecuta de forma síncrona hasta el primer `await` y convierte sus excepciones en rechazos.
- Es azúcar sobre un generador y un ejecutor. `await` sobre una promesa nativa cuesta una microtarea (*await optimization*, hoy en la especificación); sobre un *thenable*, dos.
- `return await` cuesta menos que `return promesa` y, dentro de `try`, es necesario para que `catch` y `finally` funcionen.
- V8 añade marcos `at async …` a `error.stack` siguiendo la cadena de `await`; con `.then` no puede.
- Llamar a la función pone en marcha el trabajo; `Promise.all` solo espera. Con listas grandes, limita la concurrencia con N trabajadores.
- Las promesas no se cancelan: se pasa un `AbortSignal` y cada operación coopera (`AbortSignal.timeout`, `AbortSignal.any`).
- A diferencia de Python, no hay que arrancar el bucle ni existe `task.cancel()`.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿En qué orden sale esto y por qué? <code>async function f() { log(1); await null; log(2); } f(); log(3);</code></summary>

Sale `1`, `3`, `2`. Llamar a `f()` ejecuta su cuerpo hasta el primer `await`: `1` sale en el acto. `await null` envuelve `null` en una promesa cumplida, le cuelga la reacción que reanudará `f` y suspende la función; el control vuelve al llamador, que registra `3`. Con la pila vacía, el motor ejecuta las microtareas, la reacción reanuda `f` y sale `2`.

```js
const salida = [];
const log = (x) => salida.push(x);
async function f() { log(1); await null; log(2); }
f();
log(3);
queueMicrotask(() => {
  console.log(salida.join(", ")); // => 1, 3, 2
});
```

En Python, el equivalente con `async def` no ejecutaría nada de `f` hasta que alguien la esperase o creara una tarea con ella.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe <code>reintentar(fn, { intentos, espera, signal })</code>: llama a <code>fn()</code> y, si falla, espera (el doble cada vez) y vuelve a probar; si se aborta la señal, para en el acto.</summary>

La espera entre intentos también tiene que respetar la señal; si no, abortar durante la espera no sirve hasta que termine. Por eso se usa `setTimeout` de `node:timers/promises`, que acepta `signal`.

```js
import { setTimeout as esperar } from "node:timers/promises";

async function reintentar(fn, { intentos = 3, espera = 10, signal } = {}) {
  for (let i = 1; ; i++) {
    signal?.throwIfAborted();
    try {
      return await fn();
    } catch (error) {
      if (i >= intentos || error?.name === "AbortError") throw error;
      await esperar(espera * 2 ** (i - 1), undefined, { signal });
    }
  }
}

let llamadas = 0;
const inestable = async () => {
  if (++llamadas < 3) throw new Error(`fallo ${llamadas}`);
  return "ok";
};
const r = await reintentar(inestable, { intentos: 5, espera: 2 });
console.log(r, llamadas); // => ok 3

const ctl = new AbortController();
setTimeout(() => ctl.abort(), 5);
const siempreFalla = async () => { throw new Error("caído"); };
const opciones = { intentos: 10, espera: 1000, signal: ctl.signal };
const abortado = await reintentar(siempreFalla, opciones).catch((err) => err.name);
console.log(abortado); // => AbortError
```

Mira el `return await fn()` dentro del `try`: con `return fn()`, el rechazo se escaparía del `catch` y no habría reintentos. Y un reintento nunca debe tragarse un `AbortError`.
</details>

<details class="ej" markdown="1">
<summary>3. Una IA te propone, para un endpoint que avisa a cada usuario: <code>usuarios.forEach(async (u) => { await enviarCorreo(u); }); res.json({ ok: true });</code>. ¿Qué falla y cómo lo reescribes?</summary>

Tres cosas, todas porque `forEach` ignora las promesas de su *callback*: **responde antes de enviar** (`ok: true` aunque fallen todos); deja **rechazos sin manejar**, que desde Node 15 terminan el proceso y se llevan por delante las peticiones de otros usuarios; y no tiene **límite de concurrencia** (20 000 usuarios, 20 000 conexiones SMTP a la vez).

La versión correcta usa `mapConLimite` con un límite (10, por ejemplo); dentro de cada paso, un `try/catch` que convierte el fallo en `{ id, ok: false }` y un `AbortSignal.timeout` por envío; y responde después de esperar el conjunto, con cuántos se enviaron y cuáles fallaron. Con miles de correos, mejor encolar el trabajo y responder `202 Accepted`, como con una cola de tareas en FastAPI o Django. Regla de fondo: cada promesa necesita a alguien que la espere o que capture su error.
</details>
