# Concurrencia real

Todo lo que has visto en esta parte ocurre en un solo hilo: el bucle de eventos (capítulo 14) reparte el tiempo y `async`/`await` (capítulo 16) hace que esperar no bloquee. Basta mientras el trabajo sea **esperar**. Si es **calcular** (redimensionar imágenes, comprimir, analizar un CSV de 200 MB), un solo hilo no da más de sí: mientras calcula, no atiende nada más.

Para eso existen los *workers*: hilos de verdad, con su propio motor y su propio bucle. Vas a ver por qué JavaScript los diseñó **sin memoria compartida por defecto**, qué copia el clonado estructurado de `postMessage`, cómo transferir sin copiar, y qué pasa cuando sí compartes memoria con `SharedArrayBuffer`: carreras de datos, `Atomics` y un cerrojo hecho a mano. También por qué el navegador exige cabeceras especiales para eso (Spectre), cuándo compensa un *worker* y cómo se compara con el GIL y los procesos de Python (capítulo 20 de *Python por dentro*).

## Un hilo no basta

Un cálculo de 50 ms es una tarea de 50 ms durante la cual no se ejecuta ningún temporizador, no se atiende ninguna petición y, en el navegador, no se pinta la página.

```js
const inicio = performance.now();
let retraso;
setTimeout(() => { retraso = performance.now() - inicio; }, 0);

// 50 ms de cálculo en el hilo principal
const fin = inicio + 50;
let vueltas = 0;
while (performance.now() < fin) vueltas++;

setTimeout(() => {
  console.log(retraso >= 49); // => true
}, 5);
```

El temporizador de 0 ms tardó al menos 50. En un servidor, **todas** las peticiones en curso esperan; en el navegador, la interfaz se congela. Trocear el trabajo y ceder entre trozos (capítulo 21) solo reparte el retraso: para calcular **a la vez** que lo demás, hace falta otro hilo.

## Un *isolate* por hilo

Los lenguajes con hilos tradicionales (Java, C++, Python sin GIL) comparten todo el *heap*: cualquier objeto es accesible desde cualquier hilo, y protegerlo es cosa tuya. JavaScript eligió lo contrario. Un *worker* es un entorno de ejecución **completo y separado**:

- En V8, cada *worker* tiene su propio ***isolate***: su *heap*, su recolector (capítulo 5), su JIT y sus globales. Un objeto del hilo principal **no existe** para el *worker*.
- Cada *worker* tiene su propio bucle de eventos y su cola de microtareas.
- Se comunican **por mensajes**: `postMessage` copia (o transfiere) el dato y el otro lado lo recibe como evento `message`.

En la especificación son *agents*, cada uno con su pila y su cola de trabajos, que solo pueden compartir memoria mediante `SharedArrayBuffer`.

La consecuencia: **no hay condiciones de carrera sobre objetos de JavaScript**, y dentro de cada hilo sigue valiendo lo del capítulo 14. Por eso V8 no necesita un GIL: el de CPython protege un *heap* compartido por varios hilos (capítulo 20 de *Python por dentro*), y aquí no hay nada compartido que proteger. El precio: cada mensaje cuesta una copia, y arrancar un *worker* es crear un motor entero (en mis pruebas con Node 24 y 26, de 7 a 15 ms).

## *Workers* en Node: `worker_threads`

En Node, los *workers* están en `node:worker_threads`. El código del *worker* es otro módulo; aquí, uno que calcula Fibonacci a lo bruto (la versión exponencial, para que tarde):

```js
// archivo: fib-worker.mjs
import { parentPort } from "node:worker_threads";

function fib(n) {
  return n < 2 ? n : fib(n - 1) + fib(n - 2);
}

parentPort.on("message", (n) => {
  parentPort.postMessage({ n, resultado: fib(n) });
});
```

El hilo principal lo crea con `new Worker(url)`, le manda mensajes y escucha las respuestas. Mientras el *worker* calcula, el principal sigue libre, y lo demuestra un `setInterval` que no deja de latir:

```js
import { Worker } from "node:worker_threads";

const worker = new Worker(new URL("./fib-worker.mjs", import.meta.url));

let latidos = 0;
const latido = setInterval(() => latidos++, 1);

function pedir(n) {
  return new Promise((resolver, rechazar) => {
    worker.once("message", resolver);
    worker.once("error", rechazar);
    worker.postMessage(n);
  });
}

const { n, resultado } = await pedir(30);
clearInterval(latido);
await worker.terminate();

console.log(n, resultado); // => 30 832040
console.log(latidos > 0); // => true
```

Lo que importa de la API:

- `workerData` (opción del constructor) llega clonada al *worker*: sirve para la configuración. Con `eval: true`, el primer argumento es código fuente en vez de una ruta.
- Un error no capturado en el *worker* llega como evento `error` y luego el *worker* termina (`exit`). Si nadie escucha `error`, se convierte en una excepción no capturada del proceso principal.
- Un *worker* con *listeners* activos mantiene vivo el proceso: `terminate()` lo para y `unref()` deja salir al proceso aunque siga.

Node ya usaba hilos, pero no para tu JavaScript: `fs`, `crypto.pbkdf2` o `zlib` trabajan en el *pool* de libuv (4 hilos por defecto), terreno del libro previsto *Node.js por dentro*.

## Web Workers en el navegador

En el navegador, la misma idea se llama Web Worker y la define la especificación HTML, con eventos del DOM en vez de `EventEmitter`:

```javascript
// main.js
const worker = new Worker(new URL("./trabajo.js", import.meta.url), { type: "module" });
worker.postMessage({ pixeles, ancho, alto });
worker.onmessage = (evento) => pintar(evento.data);

// trabajo.js
self.onmessage = (evento) => self.postMessage(aplicarFiltro(evento.data));
```

Un Web Worker **no tiene DOM** (ni `document` ni `window`), porque el DOM no está hecho para varios hilos; sí tiene `fetch`, `IndexedDB`, temporizadores y `OffscreenCanvas`.

La forma `new Worker(new URL("./trabajo.js", import.meta.url), { type: "module" })` no es casual: es el patrón que reconocen Vite y webpack 5 para empaquetar el *worker* como un punto de entrada aparte (capítulo 23). Con una cadena suelta, el *bundler* no lo ve y la ruta se rompe en producción.

## `postMessage` y el clonado estructurado

Si los *heaps* están separados, ¿cómo viaja un objeto? Con el **algoritmo de clonado estructurado** (de la especificación HTML): serializa el valor en un formato independiente del *heap* y el otro lado lo reconstruye. Es lo mismo que hace `structuredClone(valor)`, global en navegadores y en Node, así que sus reglas se ven sin crear ningún *worker*:

```js
class Punto {
  constructor(x, y) { this.x = x; this.y = y; }
  get norma() { return Math.hypot(this.x, this.y); }
}

const original = {
  fecha: new Date(0),
  mapa: new Map([["a", 1]]),
  conjunto: new Set([1, 2]),
  regex: /ab+c/gi,
  grande: 10n,
  nada: undefined,
  error: new RangeError("fuera de rango", { cause: 42 }),
  punto: new Punto(3, 4),
};
original.yoMismo = original;

const copia = structuredClone(original);
console.log(copia.fecha instanceof Date, copia.mapa.get("a"), copia.conjunto.size); // => true 1 2
console.log(copia.regex.flags, copia.grande, "nada" in copia); // => gi 10n true
console.log(copia.error instanceof RangeError, copia.error.cause); // => true 42
console.log(copia.yoMismo === copia); // => true
console.log(copia.punto, copia.punto instanceof Punto, copia.punto.norma); // => { x: 3, y: 4 } false undefined
```

**Sí** copia primitivos (con `BigInt` y `undefined`), objetos y *arrays* planos, `Date`, `RegExp`, `Map`, `Set`, `ArrayBuffer`, *typed arrays*, `Blob` y los errores nativos con su `message` y `cause`. Y respeta **ciclos y referencias repetidas**, cosa que `JSON.parse(JSON.stringify(x))` no puede hacer (capítulo 19).

**No** sobreviven los **prototipos**: un `Punto` llega como objeto plano con sus propiedades propias, y el *getter* `norma`, que estaba en el prototipo, desaparece. Tampoco los descriptores (capítulo 4): un objeto congelado llega descongelado. Y las **funciones**, los `Symbol` y los nodos del DOM lanzan `DataCloneError`:

```js
for (const valor of [{ saludar() {} }, Symbol("s"), () => 1]) {
  try {
    structuredClone(valor);
  } catch (error) {
    console.log(error.name, error instanceof DOMException); // => DataCloneError true
  }
}
```

Lo que viaja son **datos**, no comportamiento. Es la frontera que `multiprocessing` cruza con `pickle` (capítulo 20 de *Python por dentro*), salvo que `pickle` sí reconstruye instancias de clases y el clonado estructurado no.

## Transferir en lugar de copiar

Copiar un `ArrayBuffer` de 100 MB para mandarlo a un *worker* cuesta tiempo y deja dos copias. Los **objetos transferibles** evitan la copia: se pasa la **propiedad** del bloque de memoria al otro hilo, y el original queda ***detached***: longitud 0 y sin datos. Se indica con una lista como segundo argumento de `postMessage` (o la opción `transfer` de `structuredClone`):

```js
const { port1, port2 } = new MessageChannel();

const datos = new Uint8Array(1024 * 1024).fill(7);
const buffer = datos.buffer;

port2.once("message", (recibido) => {
  const vista = new Uint8Array(recibido);
  console.log(vista.length, vista[0]); // => 1048576 7
  port1.close();
});

port1.postMessage(buffer, [buffer]);
console.log(buffer.byteLength, buffer.detached, datos.length); // => 0 true 0
```

`MessageChannel` crea dos puertos conectados; aquí están en el mismo hilo para abreviar, pero lo normal es pasar uno a un *worker* (los `MessagePort` también son transferibles). Transferir es casi gratis: el motor mueve un puntero de un *isolate* a otro. Fíjate en que `datos.length` también es 0: al separar el *buffer*, todas sus vistas quedan vacías. Es el error típico: transfieres la imagen al *worker* y luego el hilo principal intenta leerla.

## Memoria compartida: `SharedArrayBuffer`

A veces varios hilos tienen que trabajar a la vez sobre los **mismos** datos (una simulación, un búfer de audio). Para eso está `SharedArrayBuffer` (ES2017): al mandarlo por `postMessage` **no se copia ni se transfiere**; los dos lados ven la misma memoria.

Es lo único compartido, y solo como bytes: encima puedes poner un `Int32Array`, nunca objetos. Y en cuanto dos hilos escriben en la misma posición, vuelven las **carreras de datos**. Este *worker* incrementa un contador compartido un millón de veces, con `v[0]++` o con `Atomics.add`:

```js
// archivo: contador.mjs
import { workerData } from "node:worker_threads";

const { compartido, veces, atomico } = workerData;
const v = new Int32Array(compartido);
for (let i = 0; i < veces; i++) {
  if (atomico) Atomics.add(v, 0, 1);
  else v[0]++;
}
```

```js
import { Worker } from "node:worker_threads";

async function contarCon(hilos, atomico) {
  const compartido = new SharedArrayBuffer(4);
  const workers = Array.from({ length: hilos }, () =>
    new Worker(new URL("./contador.mjs", import.meta.url), {
      workerData: { compartido, veces: 1_000_000, atomico },
    }),
  );
  await Promise.all(workers.map((w) => new Promise((ok) => w.once("exit", ok))));
  return new Int32Array(compartido)[0];
}

const sinAtomics = await contarCon(4, false);
const conAtomics = await contarCon(4, true);
console.log(sinAtomics <= 4_000_000); // => true
console.log(conAtomics); // => 4000000
```

Sin `Atomics`, en mis pruebas sale alrededor de 1,2 millones, distinto cada vez: `v[0]++` es leer, sumar y escribir, y lo que otros hilos escriben entre medias se pierde. Es el contador con hilos de Python (capítulo 20 de *Python por dentro*), pero sin GIL que lo disimule: los cuatro hilos corren de verdad en paralelo.

## `Atomics`: operaciones indivisibles

`Atomics` opera sobre *typed arrays* enteros en memoria compartida con dos garantías. **Atomicidad**: `Atomics.add(v, i, 1)` lee, suma y escribe sin que nadie se cuele en medio (también `sub`, `and`, `or`, `xor`, `exchange`, `compareExchange`). Y **orden**: según el modelo de memoria de ECMAScript, las operaciones atómicas son *sequentially consistent*, mientras que las lecturas y escrituras normales pueden reordenarse (el compilador y la CPU lo hacen) y otro hilo puede verlas en otro orden o tarde.

La pieza clave es `Atomics.compareExchange(v, i, esperado, nuevo)`: «si `v[i]` vale `esperado`, ponle `nuevo`», y devuelve lo que había. Con ella se construye un **cerrojo**. Si está ocupado, en vez de dar vueltas gastando CPU, el hilo se duerme con `Atomics.wait(v, i, valor)` («mientras `v[i]` valga `valor`») y quien lo suelta despierta a uno con `Atomics.notify(v, i, 1)`:

```js
// archivo: cerrojo.mjs
const LIBRE = 0;
const OCUPADO = 1;

export class Cerrojo {
  constructor(i32, indice) {
    this.i32 = i32;
    this.indice = indice;
  }
  bloquear() {
    while (Atomics.compareExchange(this.i32, this.indice, LIBRE, OCUPADO) !== LIBRE) {
      Atomics.wait(this.i32, this.indice, OCUPADO);
    }
  }
  desbloquear() {
    Atomics.store(this.i32, this.indice, LIBRE);
    Atomics.notify(this.i32, this.indice, 1);
  }
}
```

`wait` compara y se duerme de forma atómica: si el cerrojo se soltó justo antes, vuelve en el acto y ningún aviso se pierde. Ahora, un banco con dos cuentas compartidas; cada *worker* hace transferencias entre ellas, que son varios pasos y van dentro del cerrojo:

```js
// archivo: banco-worker.mjs
import { workerData } from "node:worker_threads";
import { Cerrojo } from "./cerrojo.mjs";

const { compartido, operaciones } = workerData;
const memoria = new Int32Array(compartido); // [cerrojo, cuentaA, cuentaB, operaciones]
const cerrojo = new Cerrojo(memoria, 0);

for (let i = 0; i < operaciones; i++) {
  const cantidad = (i % 7) + 1;
  const [origen, destino] = i % 2 === 0 ? [1, 2] : [2, 1];
  cerrojo.bloquear();
  try {
    if (memoria[origen] >= cantidad) {
      memoria[origen] -= cantidad;
      memoria[destino] += cantidad;
    }
    memoria[3] += 1;
  } finally {
    cerrojo.desbloquear();
  }
}
```

```js
import { Worker } from "node:worker_threads";

const compartido = new SharedArrayBuffer(4 * Int32Array.BYTES_PER_ELEMENT);
const memoria = new Int32Array(compartido);
memoria[1] = 1000;
memoria[2] = 1000;

const workers = Array.from({ length: 4 }, () =>
  new Worker(new URL("./banco-worker.mjs", import.meta.url), {
    workerData: { compartido, operaciones: 50_000 },
  }),
);
await Promise.all(workers.map((w) => new Promise((ok, ko) => {
  w.once("exit", ok);
  w.once("error", ko);
})));

console.log(memoria[1] + memoria[2], memoria[3], memoria[0]); // => 2000 200000 0
```

Dentro del cerrojo bastan escrituras normales: `bloquear` y `desbloquear` usan operaciones atómicas, y el modelo de memoria garantiza que el siguiente dueño ve lo que escribió el anterior. Sin el cerrojo, el total dejaría de ser 2000.

Es `threading.Lock` hecho a mano, y casi nunca escribirás uno: **comparte lo mínimo** y pasa mensajes. `SharedArrayBuffer` y `Atomics` existen sobre todo para WebAssembly con hilos (las *pthreads* de C, C++ o Rust se compilan a esto) y para el audio en tiempo real.

## Esperar sin bloquear: `Atomics.waitAsync`

`Atomics.wait` **bloquea el hilo** entero: ni temporizadores, ni mensajes, ni microtareas. En un *worker* es aceptable; en el hilo principal del navegador está prohibido (lanza `TypeError`). Node lo permite, pero congela tu servidor igual.

`Atomics.waitAsync` (ES2024, en Node 24 y 26) no duerme: devuelve `{ async, value }`. Si tiene que esperar, `value` es una promesa que se cumple con `"ok"` al recibir un `notify`, o con `"timed-out"`; si el valor ya no coincide, devuelve `"not-equal"` sin esperar.

```js
import { Worker } from "node:worker_threads";

const estado = new Int32Array(new SharedArrayBuffer(8)); // [listo, resultado]

const worker = new Worker(
  `const { workerData } = require("node:worker_threads");
   let suma = 0;
   for (let i = 1; i <= 1000; i++) suma += i;
   Atomics.store(workerData, 1, suma);
   Atomics.store(workerData, 0, 1);
   Atomics.notify(workerData, 0);`,
  { eval: true, workerData: estado },
);

const espera = Atomics.waitAsync(estado, 0, 0, 5000);
const resultado = espera.async ? await espera.value : espera.value;
console.log(["ok", "not-equal"].includes(resultado)); // => true
console.log(Atomics.load(estado, 1)); // => 500500
await new Promise((ok) => worker.once("exit", ok));
```

El ejemplo admite `"not-equal"` porque el *worker* puede haber terminado antes de llamar a `waitAsync`. Un detalle de Node que encontré al probarlo: esa promesa **no mantiene vivo el proceso**; si nada más lo hace (aquí, el *worker*), el proceso sale sin esperarla. Y `Atomics.pause()`, una pista a la CPU para esperas activas muy cortas, ya está en Node 24 y 26, aunque TC39 lo asigna a ES2027.

## Por qué el navegador exige aislamiento entre orígenes

`SharedArrayBuffer` llegó a los navegadores en 2017 y se desactivó a principios de 2018 por **Spectre**: ataques que usan la ejecución especulativa de la CPU para leer memoria ajena midiendo diferencias de tiempo minúsculas en la caché. Hace falta un reloj muy preciso, y un `SharedArrayBuffer` lo es: un *worker* incrementa un contador sin parar y el hilo principal lo lee. Así, una página maliciosa podía leer datos de otros orígenes cargados en su mismo proceso.

La respuesta fue separar los sitios en procesos distintos (*site isolation*) y volver a habilitar `SharedArrayBuffer` **solo en páginas aisladas entre orígenes** (*cross-origin isolated*), que lo piden con dos cabeceras:

```text
Cross-Origin-Opener-Policy: same-origin
Cross-Origin-Embedder-Policy: require-corp
```

COOP impide que ventanas de otros orígenes compartan contexto con tu página; COEP exige que todo recurso de otro origen dé permiso explícito con CORS o `Cross-Origin-Resource-Policy` (`credentialless` los carga sin *cookies*). Con las dos, `self.crossOriginIsolated` vale `true` y `postMessage` acepta un `SharedArrayBuffer`. La misma condición controla la precisión de `performance.now()`, más gruesa a propósito en páginas no aisladas.

Lo que duele es COEP: anuncios, *widgets* o imágenes de terceros sin esas cabeceras dejan de cargarse. En Node no hay nada de esto: el código ya es de confianza y `SharedArrayBuffer` siempre está disponible.

## Cuándo compensa un *worker*

Un *worker* cuesta milisegundos y memoria al arrancar, una serialización por mensaje y complejidad. Compensa cuando:

- **El trabajo es de CPU** y dura bastante más que la comunicación: imágenes, compresión, cifrado, ficheros grandes, WebAssembly. Para E/S no sirve: el bucle ya la hace concurrente (capítulo 14).
- **El hilo principal tiene que seguir respondiendo**: la interfaz o el resto de peticiones.
- **Puedes reutilizarlo** en un *pool* de tantos *workers* como núcleos (`os.availableParallelism()`, o `navigator.hardwareConcurrency`, que Node también tiene). Piscina (Node) y Comlink (navegador, convierte los mensajes en llamadas con promesas) resuelven esto.

En un servidor, la alternativa simple son varios **procesos** tras un balanceador (`node:cluster`, réplicas en Kubernetes). Los *workers* encajan cuando una sola petición necesita un cálculo pesado que no debe bloquear a las demás.

Frente a Python (capítulo 20 de *Python por dentro*): con GIL, los hilos comparten *heap* sin ejecutar *bytecode* en paralelo, y para CPU se usan procesos con `pickle`. Los *workers* están a medio camino: paralelismo y *heaps* aislados como los procesos, pero en el mismo proceso y con memoria compartida opcional. Su pariente más cercano son los **subintérpretes** (`concurrent.interpreters`, Python 3.14), cada uno con su estado y su GIL; el Python sin GIL va en la dirección contraria.

## Resumen

- Un cálculo largo bloquea el bucle de eventos; para paralelismo de CPU hacen falta *workers*.
- Cada *worker* es un *isolate* con su *heap*, su GC y su bucle; los objetos no se comparten, así que no hay carreras sobre ellos ni hace falta un GIL.
- `postMessage` usa el clonado estructurado: copia datos (con ciclos, `Map`, `Date`, errores), pierde prototipos y descriptores, y no admite funciones ni símbolos.
- Los transferibles (`ArrayBuffer`, `MessagePort`) cambian de dueño sin copiarse; el original queda *detached*.
- `SharedArrayBuffer` es la única memoria compartida, solo de bytes; con ella vuelven las carreras. `Atomics` da operaciones indivisibles y ordenadas; `wait`/`notify` permiten cerrojos, y `waitAsync` espera sin bloquear.
- En el navegador, `SharedArrayBuffer` exige aislamiento entre orígenes (COOP y COEP) por Spectre.
- Un *worker* compensa para CPU, no para E/S, y mejor en un *pool*.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Mandas a un <em>worker</em> <code>{ usuario: new Usuario("ana"), alGuardar: () => {} }</code>. ¿Qué pasa? ¿Y si quitas <code>alGuardar</code>?</summary>

Con `alGuardar`, `postMessage` lanza `DataCloneError` en el hilo que envía: una función no son solo datos, es código más el entorno que captura (capítulo 6), y ese entorno vive en el *heap* de su hilo. Sin `alGuardar`, `usuario` llega como objeto plano: ni `instanceof Usuario` ni métodos.

```js
class Usuario {
  constructor(nombre) { this.nombre = nombre; }
  saludar() { return `hola, ${this.nombre}`; }
}

let error;
try {
  structuredClone({ usuario: new Usuario("ana"), alGuardar: () => {} });
} catch (e) {
  error = e.name;
}
console.log(error); // => DataCloneError

const { usuario } = structuredClone({ usuario: new Usuario("ana") });
console.log(usuario, typeof usuario.saludar); // => { nombre: 'ana' } undefined
console.log(Object.assign(new Usuario(""), usuario).saludar()); // => hola, ana
```

Se mandan datos planos y se reconstruye al otro lado (última línea); el *callback* se sustituye por un mensaje de vuelta (`{ tipo: "guardado" }`) ante el que el principal ejecuta su función.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe <code>ejecutarEnWorker(codigo, datos)</code>: arranca un <em>worker</em> con ese código, le pasa <code>datos</code> y devuelve una promesa con su primer mensaje; si el <em>worker</em> falla o termina sin responder, la promesa se rechaza.</summary>

Hay tres finales posibles: un mensaje (cumplir), un evento `error` (rechazar con él) y un `exit` sin mensaje previo, como un `process.exit(3)` (rechazar con el código). Una promesa solo se asienta una vez, así que no importa que tras el `error` llegue también el `exit`.

```js
import { Worker } from "node:worker_threads";

function ejecutarEnWorker(codigo, datos) {
  return new Promise((resolver, rechazar) => {
    const worker = new Worker(codigo, { eval: true, workerData: datos });
    worker.once("message", (mensaje) => {
      resolver(mensaje);
      worker.terminate();
    });
    worker.once("error", rechazar);
    worker.once("exit", (codigoSalida) => {
      rechazar(new Error(`el worker terminó con código ${codigoSalida} sin responder`));
    });
  });
}

const doble = await ejecutarEnWorker(
  `const { parentPort, workerData } = require("node:worker_threads");
   parentPort.postMessage(workerData.map((x) => x * 2));`,
  [1, 2, 3],
);
console.log(doble); // => [ 2, 4, 6 ]

const fallo = await ejecutarEnWorker(`throw new RangeError("mal")`, null).catch((e) => e.name);
console.log(fallo); // => RangeError

const mudo = await ejecutarEnWorker(`process.exit(3)`, null).catch((e) => e.message);
console.log(mudo); // => el worker terminó con código 3 sin responder
```

El `terminate()` evita que un *worker* con algo pendiente mantenga vivo el proceso; su `exit` posterior intenta rechazar una promesa ya cumplida y no tiene efecto. En producción no crearías un *worker* por llamada: esta es la pieza de dentro de un *pool*.
</details>

<details class="ej" markdown="1">
<summary>3. Tu API en Node genera PDFs con una librería síncrona que tarda 300 ms por documento, y en hora punta todas las peticiones (incluso <code>/health</code>) van lentas. ¿Qué pasa y qué haces?</summary>

Cada PDF es una tarea de 300 ms en el hilo principal: mientras se genera, el bucle no atiende nada, y con diez a la vez la última petición espera tres segundos. Es lo mismo que una función síncrona pesada dentro de un `async def` de FastAPI (capítulo 21 de *Python por dentro*).

Opciones: un **pool de *workers*** (Piscina) con tantos hilos como núcleos, devolviendo el PDF como `ArrayBuffer` transferido y con un límite de cola; **más procesos**, que reduce el problema pero no lo elimina; o **sacarlo de la petición** con una cola de trabajos y `202 Accepted`. Lo que no sirve es envolver la llamada en `async`: el código síncrono sigue en el mismo hilo, solo que algo más tarde (capítulo 16). Confirma antes el diagnóstico midiendo el retraso del bucle con `perf_hooks.monitorEventLoopDelay()`.
</details>
