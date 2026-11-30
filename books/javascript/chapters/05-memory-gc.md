# Memoria y recolector

En JavaScript nunca liberas memoria a mano: no hay `free`, ni `del`, ni destructores. El motor recupera, cuando le parece, lo que ya no sirve. Eso no quita que las fugas existan, y son de las peores averías: una pestaña que pasa de 200 MB a 2 GB en una tarde, un servidor Node que muere con `heap out of memory`, un componente de React que sigue recibiendo eventos después de desmontarse.

Vas a ver qué decide si un objeto se puede recoger (la **alcanzabilidad**, no el conteo de referencias de CPython), cómo trabaja el recolector de V8 (Orinoco), las fugas típicas, qué ofrecen `WeakMap`, `WeakRef` y `FinalizationRegistry`, y cómo medir. La especificación **garantiza muy poco**; casi todo lo demás es **detalle de V8**.

## Pila y *heap*: un mito que conviene desmontar

Se oye mucho que «los primitivos van en la pila y los objetos en el *heap*». ECMAScript no habla de pila ni de *heap*, y en V8 la realidad es otra:

- La **pila** guarda los marcos de las llamadas en curso (los registros de Ignition, capítulo 2, direcciones de retorno). Cada valor es una palabra etiquetada: un entero pequeño (*Smi*, capítulo 3) o un **puntero al *heap***.
- En el ***heap*** vive casi todo: objetos, funciones, cadenas (también las cadenas, aunque sean primitivos), `BigInt` y los números que no caben en un *Smi*, como `0.5`, que V8 guarda en un `HeapNumber`.
- Las variables que captura una *closure* tampoco están en la pila: viven en un objeto *Context* del *heap* (capítulo 6), porque sobreviven a la llamada que las creó.

La pila tiene un tamaño limitado. Cuando una recursión se pasa, V8 lanza un `RangeError`:

```js
function infinita(n) {
  return infinita(n + 1);
}
try {
  infinita(0);
} catch (error) {
  console.log(error instanceof RangeError, error.message); // => true Maximum call stack size exceeded
}
```

ES2015 especificó las llamadas de cola (*proper tail calls*), que evitarían este error, pero solo JavaScriptCore (Safari) las implementa.

## Alcanzabilidad, no conteo de referencias

La especificación solo fija la idea: un objeto puede desaparecer cuando ningún cálculo futuro puede llegar a él. Los motores lo implementan como **alcanzabilidad** desde unas **raíces**:

- el objeto global (`globalThis`) y todo lo que cuelga de él;
- las variables de los marcos de la pila y los *Context* de las *closures* vivas;
- lo que el *host* mantiene: temporizadores pendientes, *listeners* registrados, promesas con reacciones pendientes, el DOM del documento.

El recolector parte de las raíces, sigue los punteros y **marca** lo que encuentra. Lo no marcado es basura, aunque se apunte entre sí.

Compáralo con CPython (capítulo 7 de *Python por dentro*). CPython lleva un **contador de referencias** en cada objeto y lo destruye **en el mismo instante** en que llega a cero; los ciclos, que el contador no resuelve, quedan para un recolector aparte. En JavaScript:

- **Los ciclos no son un problema.** Dos objetos que se apuntan entre sí, sin nadie que llegue a ellos desde las raíces, se recogen igual que uno solo.
- **No hay destrucción inmediata.** El objeto se recoge «en algún momento», o nunca si el programa termina antes. No existe `__del__`, y por eso un fichero o una conexión no se cierran solos al perder la última referencia: hay que cerrarlos a mano, con `try/finally` o con `using` (capítulo 12).
- **Vale «alguien puede llegar»**, no «alguien lo usa». Una fuga es casi siempre un objeto que ya no usas pero sigue alcanzable.

Para ver si algo se ha recogido usaremos `WeakRef` (más abajo) y `gc()`, que Node expone con `--expose-gc` y fuerza una recolección completa.

```js
// node: --expose-gc
import { setTimeout as esperar } from "node:timers/promises";

function crearCiclo() {
  const a = { nombre: "a" };
  const b = { nombre: "b", a };
  a.b = b;
  return new WeakRef(a);
}

const ref = crearCiclo();
await esperar(0);
gc();
console.log(ref.deref()); // => undefined
```

`a` y `b` se apuntan mutuamente, pero nada los alcanza desde fuera: se recogen. El `await esperar(0)` antes de `gc()` tiene una razón que verás en la sección de `WeakRef`.

## Orinoco: la hipótesis generacional

El recolector de V8 se llama **Orinoco** (SpiderMonkey y JavaScriptCore tienen diseños propios), y se apoya, como casi todos los modernos, en la **hipótesis generacional**: *la mayoría de objetos mueren jóvenes*. El objeto temporal de un `map` o la cadena de un *log* viven microsegundos.

Por eso V8 divide el *heap* en **generaciones**:

- La **generación joven**, pequeña, donde nace casi todo.
- La **generación vieja**, grande, para lo que sobrevive.

Y aplica a cada una un algoritmo distinto. En `v8.getHeapSpaceStatistics()` (módulo `node:v8`) aparecen como `new_space` y `old_space`, junto a otros espacios como `code_space` (código del JIT) o `large_object_space` (objetos grandes que no compensa mover).

## La generación joven: el *scavenger*

La generación joven usa un **recolector de copia** llamado ***scavenger***, con dos **semiespacios** del mismo tamaño. Los objetos nuevos se reservan en uno de ellos simplemente avanzando un puntero, lo que hace que crear objetos en JavaScript sea baratísimo. Cuando se llena, llega una **recolección menor**:

1. V8 recorre lo alcanzable desde las raíces **y desde la generación vieja**, y **copia** cada objeto vivo al otro semiespacio, dejándolos juntos.
2. Lo que no se ha copiado no se toca: el semiespacio entero se da por vacío.
3. Los papeles se intercambian.

El coste es proporcional a **lo que sobrevive**, no a lo reservado: si de un millón de temporales sobreviven mil, solo se copian mil. El precio es que la mitad del espacio joven está siempre vacía.

Según el blog de V8 (*Trash talk*):

- Un objeto que sobrevive a una recolección menor pasa a ser «intermedio»; si sobrevive a **una segunda**, se **promociona** a la generación vieja.
- Para no recorrer toda la generación vieja buscando punteros a objetos jóvenes, V8 usa una **barrera de escritura** (*write barrier*): al guardar un puntero en un objeto, comprueba si va de viejo a joven y lo apunta en un **conjunto recordado** (*remembered set*).

Con `--trace-gc`, Node imprime una línea por recolección. Esta es una salida recortada de Node 26 para un bucle que crea 300.000 objetos y conserva uno de cada cien:

```text
[126299:0x47101000]       15 ms: Scavenge 4.8 (5.4) -> 4.1 (5.9) MB, 3.45 / 0.00 ms  allocation failure;
[126299:0x47101000]       16 ms: Scavenge 4.8 (6.4) -> 4.1 (6.9) MB, 0.21 / 0.00 ms  allocation failure;
[126299:0x47101000]       16 ms: Scavenge 4.9 (6.9) -> 4.1 (6.9) MB, 0.13 / 0.00 ms  allocation failure;
[126299:0x47101000]       24 ms: Mark-Compact 6.4 (11.4) -> 4.0 (11.4) MB, 0.90 / 0.00 ms  testing; GC in old space requested
```

Cada `Scavenge` tarda décimas de milisegundo y recupera casi todo. *Allocation failure* no es un error: significa «el semiespacio se llenó». La última línea es el `gc()` final, una recolección completa.

La promoción se puede observar. `gc({ type: "minor" })` pide solo una recolección menor (es una opción de pruebas de V8 que funciona en Node 24 y 26):

```js
// node: --expose-gc
import v8 from "node:v8";

const usado = (nombre) =>
  v8.getHeapSpaceStatistics().find((e) => e.space_name === nombre).space_used_size;

const vivos = [];
for (let i = 0; i < 100_000; i++) vivos.push({ i });
const antes = usado("old_space");
gc({ type: "minor" });
gc({ type: "minor" });
console.log(usado("old_space") > antes); // => true
```

Los objetos de `vivos` siguen alcanzables, así que tras dos recolecciones menores están en `old_space`. V8 tiene también un recolector menor que marca en vez de copiar (*MinorMS*), desactivado por defecto en Node 24 y 26 (`--minor-ms`).

## La generación vieja: marcar y compactar

En la generación vieja la copia no compensa: es grande y casi todo sobrevive. V8 usa **marcado y compactación** (*Mark-Compact*), en tres fases:

1. **Marcado**: desde las raíces se recorre el grafo y se marca cada objeto alcanzable. Se suele explicar con tres colores: blanco (no visto), gris (visto, con hijos por visitar) y negro (visto con todos sus hijos).
2. **Barrido** (*sweeping*): los huecos de los objetos no marcados se apuntan en listas de espacio libre, para reutilizarlos en reservas futuras.
3. **Compactación**: en las páginas muy fragmentadas, los objetos vivos se mueven juntos y se actualizan todos los punteros que apuntaban a ellos.

Hacerlo todo con el programa parado supondría pausas de decenas o cientos de milisegundos con un *heap* grande. Orinoco las reduce de tres maneras:

- **Incremental**: el hilo principal marca en trocitos intercalados con la ejecución de JavaScript.
- **Concurrente**: hilos auxiliares marcan y barren **mientras** JavaScript sigue ejecutándose. La barrera de escritura vuelve a ser clave: si tu código guarda un objeto blanco dentro de uno negro mientras otro hilo marca, la barrera lo marca para que no se pierda.
- **Paralela**: en la pausa final (y en el *scavenger*), varios hilos se reparten el trabajo de compactar y actualizar punteros.

En Node 24 y 26, las opciones `--incremental-marking`, `--concurrent-marking` y `--parallel-scavenge` están activadas por defecto. En el navegador, además, Chrome aprovecha el tiempo libre entre fotogramas para hacer trabajo del recolector (*idle-time GC*). Las pausas suelen quedarse en pocos milisegundos, pero el recolector consume CPU en otros hilos y su trabajo crece con lo vivo.

Si la generación vieja llega a su límite y el recolector no libera sitio, el proceso muere con `JavaScript heap out of memory`. El límite por defecto depende de la máquina: consúltalo con `v8.getHeapStatistics().heap_size_limit` y, en contenedores, fíjalo tú con `--max-old-space-size=<MB>`.

## Fugas típicas

Una fuga es memoria que ya no usas pero que sigue alcanzable. Estas son las que más se ven:

**1. Temporizadores y *listeners* que nadie quita.** Un `setInterval` pendiente es una raíz: mantiene viva su función y todo lo que esta captura. Igual un *listener* en `window` o en un `EventEmitter` global.

```js
// node: --expose-gc
import { setTimeout as esperar } from "node:timers/promises";

function arrancarSondeo() {
  const estado = { buffer: new Array(100_000).fill(0) };
  const id = setInterval(() => estado.buffer.length, 1);
  return { id, ref: new WeakRef(estado) };
}

const sondeo = arrancarSondeo();
await esperar(10);
gc();
console.log(sondeo.ref.deref() !== undefined); // => true
clearInterval(sondeo.id);
await esperar(0);
gc();
console.log(sondeo.ref.deref() !== undefined); // => false
```

Para los *listeners*, la forma moderna de quitarlos es un `AbortSignal`: `addEventListener` acepta `{ signal }` y, al abortar, se eliminan todos los registrados con esa señal. Funciona en el navegador y en el `EventTarget` de Node:

```js
const objetivo = new EventTarget();
const control = new AbortController();
let recibidos = 0;
objetivo.addEventListener("ping", () => recibidos++, { signal: control.signal });
objetivo.dispatchEvent(new Event("ping"));
control.abort();
objetivo.dispatchEvent(new Event("ping"));
console.log(recibidos); // => 1
```

**2. El `useEffect` sin limpieza de React.** Un efecto que se suscribe a algo externo y no devuelve una limpieza deja el *listener* vivo tras desmontar el componente, y con él la *closure* y el estado de ese render:

```javascript
useEffect(() => {
  const alCambiar = () => setAncho(window.innerWidth);
  window.addEventListener("resize", alCambiar);
  return () => window.removeEventListener("resize", alCambiar); // sin esto, fuga
}, []);
```

El modo estricto de React, en desarrollo, monta, desmonta y vuelve a montar cada componente para que estas faltas se noten pronto.

**3. Cachés que solo crecen.** Un `Map` de módulo usado como caché retiene todo lo que metas: en un servidor que vive semanas, cada clave distinta es memoria para siempre. Ponle un límite (LRU), una caducidad, o usa un `WeakMap` si la clave es un objeto cuya vida decide otro.

**4. *Closures* que capturan de más.** En V8, todas las *closures* creadas en el mismo ámbito **comparten un único *Context***, con todas las variables que alguna de ellas captura (capítulo 6). Si una función vecina usa una variable grande, la *closure* que devuelves la retiene, aunque ella no la use:

```js
// node: --expose-gc
import { setTimeout as esperar } from "node:timers/promises";

function conVecina() {
  const grande = new Array(1_000_000).fill(0);
  const ref = new WeakRef(grande);
  const medir = () => grande.length; // nadie la devuelve, pero captura grande
  return { saluda: () => "hola", ref };
}

function sinVecina() {
  const grande = new Array(1_000_000).fill(0);
  const ref = new WeakRef(grande);
  return { saluda: () => "hola", ref };
}

const a = conVecina();
const b = sinVecina();
await esperar(0);
gc();
console.log(a.ref.deref() !== undefined, b.ref.deref() !== undefined); // => true false
```

`medir` nunca sale de `conVecina`, pero captura `grande`, así que `grande` va al *Context* compartido que `saluda` mantiene vivo. V8 decide qué va al *Context* analizando el texto de la función, no lo que se ejecuta: basta una `medir` dentro de un `if` que nunca se cumple. Y si una *closure* usa `eval`, V8 guarda **todas** las variables del ámbito.

**5. Nodos del DOM desconectados.** Guardar en un *array* o un `Map` nodos que luego quitas de la página los mantiene vivos con todo su subárbol; en las *heap snapshots* de Chrome aparecen como *Detached*.

## `WeakMap` y `WeakSet`: asociar sin retener

A veces quieres asociar datos a un objeto que no es tuyo (un nodo del DOM, una petición). Con un `Map`, la clave queda retenida. En un **`WeakMap`** (ES2015) **las claves no cuentan para la alcanzabilidad**: cuando nadie más llega a la clave, la entrada desaparece.

Hay una sutileza más: un `WeakMap` es una tabla de ***ephemerons***. El valor solo se considera alcanzable si la clave lo es, **aunque el valor apunte a la clave**. Si no fuera así, un valor como `{ dueño: clave }` mantendría viva su propia clave y la entrada no se iría nunca.

```js
// node: --expose-gc
import { setTimeout as esperar } from "node:timers/promises";

const fuerte = new Map();
const debil = new WeakMap();

function registrar() {
  const a = { id: 1 };
  const b = { id: 2 };
  fuerte.set(a, "datos");
  debil.set(b, { dueño: b });
  return [new WeakRef(a), new WeakRef(b)];
}

const [refA, refB] = registrar();
await esperar(0);
gc();
console.log(refA.deref() !== undefined, refB.deref() !== undefined); // => true false
```

El precio: un `WeakMap` **no se puede recorrer** ni tiene `size`, porque el resultado dependería de cuándo ha pasado el recolector. Y las claves tienen que ser objetos o símbolos no registrados (estos, desde ES2023): un primitivo como `"x"` se puede recrear en cualquier momento, así que nunca «deja de ser alcanzable».

```js
const wm = new WeakMap();
wm.set(Symbol("local"), 1);
for (const clave of ["x", Symbol.for("registrado")]) {
  try {
    wm.set(clave, 1);
  } catch (error) {
    console.log(error.name); // => TypeError
  }
}
```

Es el equivalente de `weakref.WeakKeyDictionary` de Python (capítulo 7 de *Python por dentro*). Usos típicos: cachés de datos derivados por objeto y marcar objetos visitados (`WeakSet`) al recorrer un grafo.

## `WeakRef` y `FinalizationRegistry`: sin garantías

ES2021 añadió dos herramientas de más bajo nivel:

- **`WeakRef`**: una referencia débil a un objeto. `ref.deref()` devuelve el objeto o `undefined` si ya se recogió.
- **`FinalizationRegistry`**: registra objetos y llama a una función **algún tiempo después** de que se recojan, con un valor que tú eliges (nunca con el objeto, que ya no existe).

La especificación es muy clara en que **no hay garantías**: un objeto inalcanzable puede tardar lo que sea en recogerse, la función de limpieza puede no llamarse nunca (por ejemplo, si el programa termina) y el orden no está fijado. La propuesta original de TC39 recomienda evitarlos si no tienes una razón muy concreta.

Hay una regla sí garantizada que explica el `await esperar(0)` de los ejemplos: **un objeto que se acaba de crear o de consultar con `deref()` se mantiene vivo hasta que termina el trabajo síncrono actual** (la especificación lo hace con la operación `AddToKeptObjects`). Así, dos `deref()` seguidos en el mismo código síncrono nunca dan resultados distintos:

```js
// node: --expose-gc
import { setTimeout as esperar } from "node:timers/promises";

let datos = { n: 1 };
const ref = new WeakRef(datos);
datos = null;
gc();
console.log(ref.deref() !== undefined); // => true
await esperar(0);
gc();
console.log(ref.deref() !== undefined); // => false
```

Y un `FinalizationRegistry` en acción. La limpieza llega en una tarea posterior, nunca en medio de tu código:

```js
// node: --expose-gc
import { setTimeout as esperar } from "node:timers/promises";

const avisos = [];
const registro = new FinalizationRegistry((etiqueta) => avisos.push(etiqueta));
(() => {
  registro.register({ conexion: "simulada" }, "conexión 1");
})();
await esperar(0);
gc();
await esperar(10);
console.log(avisos); // => [ 'conexión 1' ]
```

Con `gc()` forzado es fiable; en un programa normal podría llegar segundos después o no llegar. Por eso **un `FinalizationRegistry` nunca debe ser la forma principal de liberar un recurso**: úsalo como red de seguridad («si alguien olvidó cerrar esto, avisa en el *log*»), y cierra de forma explícita con `close()`, `try/finally` o `using` (capítulo 12). Es la lección de `__del__` frente a `with` en Python, sin siquiera la destrucción inmediata del conteo de referencias.

## Medir la memoria

Antes de buscar una fuga, confirma que la hay. En Node, `process.memoryUsage()` devuelve:

- `rss`: memoria física total del proceso (incluye código, pilas, *buffers*…).
- `heapTotal` y `heapUsed`: el *heap* de V8 reservado y el realmente ocupado.
- `external` y `arrayBuffers`: memoria fuera del *heap* que pertenece a objetos de JavaScript, como los `Buffer` y `ArrayBuffer`.

```js
const m = process.memoryUsage();
console.log(Object.keys(m)); // => [ 'rss', 'heapTotal', 'heapUsed', 'external', 'arrayBuffers' ]
console.log(m.heapUsed <= m.heapTotal, m.rss > m.heapUsed); // => true true
```

Una fuga se ve como un `heapUsed` que, **medido tras recolecciones completas**, sube sin parar con la carga; sin esa condición engaña, porque el *heap* hace dientes de sierra.

Para encontrar qué retiene la memoria, la herramienta es la ***heap snapshot***: una foto de todos los objetos del *heap* y sus referencias. En Node se genera así (escribe un fichero de decenas de MB, por eso no se ejecuta aquí):

```javascript
import v8 from "node:v8";

const fichero = v8.writeHeapSnapshot(); // Heap-<fecha>-<pid>.heapsnapshot
console.log(fichero);
```

También con `node --heapsnapshot-signal=SIGUSR2` o conectando las DevTools de Chrome a `node --inspect`, y se abre en la pestaña *Memory*. La técnica clásica: tres fotos (antes, tras repetir la operación sospechosa varias veces y tras repetirla otras tantas); lo que crece entre ellas es la fuga. La vista *Retainers* enseña la cadena de referencias que une cada objeto a una raíz: eso es lo que tienes que romper.

## Resumen

- La especificación no habla de pila ni de *heap*. En V8, casi todo vive en el *heap*, cadenas incluidas; la pila guarda marcos con *Smis* y punteros.
- Un objeto se puede recoger cuando **no es alcanzable** desde las raíces (globales, pila, *closures* vivas, temporizadores, *listeners*). Los ciclos no son problema y no hay destrucción inmediata, a diferencia del conteo de referencias de CPython.
- **Orinoco** es generacional: el *scavenger* copia lo poco que sobrevive en la generación joven y promociona tras dos recolecciones; la vieja usa marcado y compactación incremental, concurrente y paralela, con barreras de escritura.
- Fugas típicas: temporizadores y *listeners* sin quitar (`clearInterval`, `AbortSignal`, la limpieza de `useEffect`), cachés que solo crecen, *closures* que comparten *Context* con una vecina que captura algo grande, nodos del DOM desconectados.
- `WeakMap`/`WeakSet` no retienen sus claves (y sus valores son *ephemerons*); a cambio, no se pueden recorrer.
- `WeakRef` y `FinalizationRegistry` no dan garantías de cuándo; úsalos como red de seguridad, no para liberar recursos.
- Mide con `process.memoryUsage()` tras recolecciones completas y busca la causa con *heap snapshots* y la vista *Retainers*.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. En CPython, un objeto con un ciclo de referencias necesita el recolector de ciclos. ¿Por qué en V8 no hay un mecanismo especial para los ciclos?</summary>

Porque V8 no cuenta referencias: marca desde las raíces, y un ciclo no alcanzable simplemente no se marca, como un objeto suelto. Los ciclos solo son un problema para el conteo, donde cada objeto mantiene el contador del otro por encima de cero. La contrapartida: V8 no puede destruir nada en el instante en que pierde su última referencia.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe <code>memoizar(fn)</code> para funciones que reciben un objeto, de modo que la caché no impida recoger los objetos que ya nadie usa.</summary>

Un `WeakMap` con el argumento como clave: mientras el objeto viva, se reutiliza el resultado; cuando nadie más lo alcance, la entrada desaparece con él. Con un `Map`, cada configuración procesada se quedaría en memoria para siempre.

```js
function memoizar(fn) {
  const cache = new WeakMap();
  return (obj) => {
    if (!cache.has(obj)) cache.set(obj, fn(obj));
    return cache.get(obj);
  };
}

let llamadas = 0;
const normalizar = memoizar((cfg) => {
  llamadas++;
  return { ...cfg, host: cfg.host.toLowerCase() };
});
const cfg = { host: "API.Ejemplo.com" };
normalizar(cfg);
console.log(normalizar(cfg).host, llamadas); // => api.ejemplo.com 1
```

Se usa `has` para que un resultado `undefined` también quede guardado. Ojo: manda la identidad; dos objetos con el mismo contenido son dos entradas.
</details>

<details class="ej" markdown="1">
<summary>3. Un servidor Node con este código va subiendo de memoria hasta que lo reinicia el orquestador. ¿Dónde está la fuga y cómo la arreglarías?</summary>

```javascript
const sesiones = new Map();

app.post("/login", (req, res) => {
  const sesion = { usuario: req.body.usuario, creada: Date.now(), req };
  sesiones.set(crypto.randomUUID(), sesion);
  setInterval(() => refrescarToken(sesion), 60_000);
  res.json({ ok: true });
});
```

Hay tres fugas que se refuerzan. El `Map` de módulo solo crece: nunca se borra una sesión. Cada sesión guarda `req`, que retiene la petición entera (cabeceras, cuerpo, *socket*). Y cada inicio de sesión crea un `setInterval` que nadie para: aunque borraras la entrada del `Map`, el temporizador es una raíz que mantiene viva la *closure* y, con ella, `sesion` y `req`.

El arreglo: guarda solo lo necesario (nada de `req`), pon caducidad con un único temporizador que borre las sesiones expiradas y, con varias réplicas, saca las sesiones a Redis o a la base de datos. Para confirmarlo, compara *heap snapshots* tras varios inicios de sesión: crecerán los `Timeout` y los objetos de petición, y *Retainers* te llevará hasta `sesiones`.
</details>
