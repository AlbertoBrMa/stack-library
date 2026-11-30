# Proyecto: una librería reactiva de *signals*

En este proyecto vas a construir, sin dependencias, una librería de **reactividad de grano fino**: valores observables (`signal`), valores derivados que se calculan solos (`computed`), efectos que se vuelven a ejecutar cuando cambia lo que leyeron (`effect`), una forma de agrupar cambios (`batch`) y, encima de todo, un `reactive(obj)` con `Proxy` al estilo de Vue 3. Es el modelo de Preact Signals, SolidJS, Angular, Vue y MobX. Repasa las *closures* (capítulo 6), `Proxy` (capítulo 11) y `WeakMap` (capítulo 5).

Al terminar entenderás cómo sabe un `computed` de qué depende **sin que se lo digas** (lo descubre mientras se ejecuta), por qué un valor derivado no se recalcula hasta que alguien lo lee, y qué es un *glitch* y cómo evitar que un efecto vea un estado a medias.

!!! nota "Cómo hacer este proyecto"
    Hazlo **sin IA**. Las pistas de cada etapa están plegadas; ábrelas solo si te atascas. La solución completa está al final. Las pruebas reciben las cinco funciones en un objeto (`comprobar({ signal, computed, effect, batch, reactive })`), así que puedes organizar tu código como quieras. Trabaja en un `signals.mjs` junto a `pruebas.mjs`: las pruebas van por etapas y se paran en el primer `assert` que falle.

## Qué vas a construir

```javascript
const precio = signal(20);
const unidades = signal(3);
const total = computed(() => precio.get() * unidades.get()); // aún no calcula nada

const parar = effect(() => {
  console.log(`Total: ${total.get()} €`);        // se ejecuta ya: "Total: 60 €"
  return () => console.log("limpieza");          // antes de repetir y al parar
});

precio.set(25);                                  // "limpieza", "Total: 75 €"
precio.set(25);                                  // mismo valor (Object.is): nada
batch(() => { precio.set(10); unidades.set(5); }); // una sola vez: "Total: 50 €"
parar();                                         // "limpieza"; ya no reacciona

const estado = reactive({ usuario: { nombre: "Ana" } });
effect(() => console.log(estado.usuario.nombre)); // "Ana"
estado.usuario.nombre = "Eva";                    // "Eva": el Proxy hizo de signal
```

`get` y `set` son los de `Signal.State` en la propuesta del TC39; `peek()` (leer sin crear dependencia) viene de Preact Signals.

## La idea: avisar hacia abajo, calcular hacia arriba

Un sistema reactivo es un **grafo**: las *signals* son las hojas, los `computed` son nodos intermedios y los efectos son los nodos finales. Las aristas no las declaras tú: se crean **al leer**. Mientras un `computed` o un efecto se ejecuta, una variable global apunta a él (el "observador actual"); cada `get()` de una *signal* mira esa variable y apunta la dependencia en los dos sentidos. Funciona porque JavaScript ejecuta un solo hilo (capítulo 14): nadie más puede estar leyendo a la vez.

Cuando cambia una *signal* hay dos formas ingenuas de propagar el cambio, y las dos fallan:

- **Solo empujar** (*push*): cada nodo recalcula y avisa a sus hijos en cuanto cambia una fuente. Si `total` depende de `a` por dos caminos (un **diamante**), el efecto final se ejecuta dos veces, y la primera con un valor nuevo y otro viejo. Eso es un *glitch*: un estado que nunca existió de verdad. En una API, sería una petición con datos incoherentes.
- **Solo tirar** (*pull*): no avisar a nadie y recalcular al leer. Es correcto, pero nadie sabe cuándo volver a ejecutar los efectos.

La solución que usan las librerías actuales (y la propuesta del TC39) es **empujar avisos y tirar valores**: al cambiar una *signal*, se marca a sus hijos directos como **sucios** y a todos los descendientes como **por revisar**, sin calcular nada. Luego, cada efecto marcado se pone al día pidiendo a sus fuentes que se actualicen, de arriba abajo, y solo se ejecuta si alguna fuente **cambió de verdad**. Así cada nodo se recalcula como mucho una vez por cambio y nunca ve un valor a medias.

## Las pruebas

Las pruebas cuentan cuántas veces se ejecuta cada función: así distinguen una librería correcta de una que recalcula de más o ve estados intermedios.

```js
// archivo: pruebas.mjs
import assert from "node:assert/strict";

export function comprobar({ signal, computed, effect, batch, reactive }) {
  // Etapa 1: signal
  const n = signal(1);
  assert.equal(n.get(), 1);
  n.set(2);
  assert.equal(n.get(), 2);
  assert.equal(n.peek(), 2);

  // Etapa 2: computed perezoso y con caché
  let calculos = 0;
  const doble = computed(() => (calculos++, n.get() * 2));
  assert.equal(calculos, 0, "computed no calcula hasta que alguien lo lee");
  assert.equal(doble.get(), 4);
  assert.equal(doble.get(), 4);
  assert.equal(calculos, 1, "la segunda lectura sale de la caché");
  n.set(5);
  assert.equal(calculos, 1, "cambiar una fuente solo invalida");
  assert.equal(doble.get(), 10);
  assert.equal(calculos, 2);
  const cuadrado = computed(() => doble.get() ** 2);
  assert.equal(cuadrado.get(), 100, "un computed puede depender de otro");
  const usarA = signal(true), a = signal("a"), b = signal("b");
  let lecturas = 0;
  const elegido = computed(() => (lecturas++, usarA.get() ? a.get() : b.get()));
  assert.equal(elegido.get(), "a");
  b.set("B");
  assert.equal(elegido.get(), "a");
  assert.equal(lecturas, 1, "b no es dependencia mientras usarA sea true");
  usarA.set(false);
  assert.equal(elegido.get(), "B");
  a.set("A");
  elegido.get();
  assert.equal(lecturas, 2, "tras cambiar de rama, a ya no es dependencia");

  // Etapa 3: effect
  const nombre = signal("Ana");
  const vistos = [];
  const parar = effect(() => {
    const actual = nombre.get();
    vistos.push(actual);
    return () => vistos.push(`limpia ${actual}`);
  });
  assert.deepEqual(vistos, ["Ana"], "el efecto se ejecuta al crearlo");
  nombre.set("Eva");
  assert.deepEqual(vistos, ["Ana", "limpia Ana", "Eva"], "limpieza antes de repetir");
  nombre.set("Eva");
  assert.equal(vistos.length, 3, "el mismo valor (Object.is) no dispara nada");
  parar();
  assert.deepEqual(vistos.at(-1), "limpia Eva", "parar ejecuta la limpieza");
  nombre.set("Leo");
  assert.equal(vistos.length, 4, "un efecto parado no vuelve a ejecutarse");
  const raro = signal(NaN);
  let vecesRaro = 0;
  effect(() => { raro.get(); vecesRaro++; });
  raro.set(NaN);
  assert.equal(vecesRaro, 1, "NaN es igual a NaN con Object.is");
  const sinSeguir = signal(0);
  let vecesPeek = 0;
  effect(() => { sinSeguir.peek(); vecesPeek++; });
  sinSeguir.set(1);
  assert.equal(vecesPeek, 1, "peek lee sin crear dependencia");

  // Etapa 4: sin glitches
  const base = signal(1);
  const izq = computed(() => base.get() * 10);
  const der = computed(() => base.get() + 1);
  const totales = [];
  effect(() => totales.push(izq.get() + der.get()));
  base.set(2);
  assert.deepEqual(totales, [12, 23], "diamante: una ejecución, valores coherentes");
  let calculosPar = 0, vecesPar = 0;
  const par = computed(() => (calculosPar++, base.get() % 2 === 0));
  effect(() => { par.get(); vecesPar++; });
  base.set(4);
  assert.equal(calculosPar, 2, "par se recalcula...");
  assert.equal(vecesPar, 1, "...pero no cambia, así que el efecto no se repite");
  let calculosIzq = 0;
  const izq2 = computed(() => (calculosIzq++, base.get() * 10));
  effect(() => izq2.get());
  effect(() => izq2.get());
  base.set(5);
  assert.equal(calculosIzq, 2, "un computed compartido se recalcula una vez");

  // Etapa 5: batch
  const x = signal(1), y = signal(2);
  const sumas = [];
  effect(() => sumas.push(x.get() + y.get()));
  const devuelto = batch(() => {
    x.set(10);
    y.set(20);
    assert.deepEqual(sumas, [3], "dentro del batch no se ejecuta ningún efecto");
    assert.equal(x.get(), 10, "pero los valores ya han cambiado");
    batch(() => x.set(100));
    assert.deepEqual(sumas, [3], "un batch anidado no vacía la cola");
    return "hecho";
  });
  assert.equal(devuelto, "hecho");
  assert.deepEqual(sumas, [3, 120], "un solo efecto al terminar el batch");
  const celsius = signal(0), fahrenheit = signal(32);
  effect(() => fahrenheit.set(celsius.get() * 9 / 5 + 32));
  celsius.set(100);
  assert.equal(fahrenheit.get(), 212, "un efecto puede escribir en otra signal");
  assert.throws(() => batch(() => { throw new Error("falla"); }), /falla/);
  x.set(7);
  assert.equal(sumas.at(-1), 27, "un batch que falla no bloquea la cola");

  // Etapa 6: reactive con Proxy
  const datos = { usuario: { nombre: "Ana" }, total: 0 };
  const estado = reactive(datos);
  assert.equal(reactive(datos), estado, "el mismo objeto da el mismo proxy");
  assert.equal(reactive(estado), estado, "un proxy no se envuelve dos veces");
  assert.equal(estado.usuario, estado.usuario, "los objetos anidados también se cachean");
  const nombres = [];
  let vecesTotal = 0;
  effect(() => nombres.push(estado.usuario.nombre));
  effect(() => { estado.total; vecesTotal++; });
  estado.usuario.nombre = "Eva";
  assert.deepEqual(nombres, ["Ana", "Eva"]);
  assert.equal(datos.usuario.nombre, "Eva", "escribe en el objeto original");
  assert.equal(vecesTotal, 1, "cambiar una clave no despierta a quien lee otra");
  estado.usuario = { nombre: "Leo" };
  assert.deepEqual(nombres, ["Ana", "Eva", "Leo"], "sustituir el objeto anidado también avisa");
  const tiene = [];
  effect(() => tiene.push("email" in estado));
  estado.email = "a@b.es";
  delete estado.email;
  assert.deepEqual(tiene, [false, true, false], "in y delete también son reactivos");
  return "todas las pruebas superadas";
}
```

## Etapa 1: `signal`

`signal(inicial)` devuelve un objeto con tres métodos:

- `get()`: devuelve el valor y, si hay un observador ejecutándose, apunta la dependencia.
- `peek()`: devuelve el valor sin apuntar nada.
- `set(valor)`: si el valor nuevo es igual al anterior según `Object.is`, no hace nada; si no, lo guarda y avisa a quien dependa de él.

Por ahora `get` y `peek` hacen lo mismo, pero cada *signal* ya necesita un conjunto de **observadores**.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué <code>Object.is</code> y no <code>===</code>?</summary>

Porque `NaN === NaN` es `false`: con `===`, una *signal* que vale `NaN` avisaría en cada `set(NaN)`. `Object.is` trata `NaN` como igual a sí mismo y distingue `0` de `-0` (capítulo 3). Es la comparación que usa React para decidir si un `useState` o una dependencia de `useEffect` ha cambiado, con la misma consecuencia: si mutas un objeto y lo vuelves a pasar a `set`, para la *signal* no ha cambiado. Guarda el valor en un objeto interno (el "nodo") que no devuelvas: la fachada con `get`/`set` es lo único que ve el usuario.
</details>

## Etapa 2: `computed` perezoso y con dependencias automáticas

`computed(fn)` devuelve un objeto con `get()`. Reglas:

- **Perezoso**: no ejecuta `fn` al crearse, solo la primera vez que alguien llama a `get()`.
- **Con caché**: si ninguna fuente ha cambiado, `get()` devuelve el valor guardado sin ejecutar `fn`.
- **Invalidación sin cálculo**: cuando cambia una fuente, solo queda marcado; se recalcula en el siguiente `get()`.
- **Dependencias dinámicas**: son las que se leyeron en la **última** ejecución; una *signal* de la rama de un `if` que no se ejecutó no cuenta.
- Un `computed` puede leer otros `computed`.

<details class="ej" markdown="1">
<summary>Pista: ¿cómo sabe el <code>computed</code> qué ha leído?</summary>

Con una variable de módulo, `observador`, que apunta al nodo que se está ejecutando. Antes de llamar a `fn`, guarda el anterior, pon el tuyo y restaura el anterior en un `finally`: así funcionan los `computed` anidados. En `get()` de una *signal*, si hay observador, apunta la dependencia en los dos sentidos. React usa un patrón parecido para saber qué componente está ejecutando un *hook*, y por eso los *hooks* solo se pueden llamar durante el renderizado.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿cómo consigo que las dependencias sean dinámicas?</summary>

Antes de cada ejecución, **desengancha** el nodo de todas sus fuentes (quítalo de sus conjuntos de observadores y vacía sus fuentes) y deja que la ejecución vuelva a apuntarlas. Preact Signals o Solid reutilizan los enlaces con listas enlazadas y contadores de versión; aquí bastan dos `Set`.
</details>

## Etapa 3: `effect`

`effect(fn)` ejecuta `fn` **inmediatamente**, apunta sus dependencias igual que un `computed` y la vuelve a ejecutar cada vez que alguna cambie. Además:

- Si `fn` devuelve una función, es la **limpieza**: se llama antes de la siguiente ejecución y al parar el efecto (igual que la función que devuelve un `useEffect` de React).
- `effect` devuelve una función `parar()` que desengancha el efecto del grafo y ejecuta la última limpieza. Un efecto parado no vuelve a ejecutarse.

<details class="ej" markdown="1">
<summary>Pista: ¿cuándo se ejecuta un efecto marcado?</summary>

Al final de `set`, no durante el marcado: si lo ejecutaras al marcarlo, volverías a "solo empujar" y tendrías *glitches*. Mete los efectos marcados en una **cola** y vacíala cuando termine el marcado. Al parar, quita el efecto de los observadores de sus fuentes: si no, la *signal* lo mantiene vivo, con todo lo que capture su *closure*. Es la fuga del `useEffect` sin limpieza (capítulo 5), en versión librería.
</details>

## Etapa 4: sin *glitches*

- En un **diamante** (`izq` y `der` dependen de `base`, y un efecto lee los dos), cambiar `base` ejecuta el efecto **una sola vez** y con los dos valores nuevos.
- **Corte por igualdad**: si un `computed` se recalcula y su resultado no cambia (`par` sigue siendo `true`), sus dependientes no se ejecutan.
- Un `computed` leído por dos efectos se recalcula **una vez** por cambio.

Usa tres estados por nodo: `LIMPIO`, `REVISAR` (alguna fuente lejana cambió; puede que yo no) y `SUCIO` (una fuente directa cambió: hay que recalcular).

<details class="ej" markdown="1">
<summary>Pista: el marcado</summary>

Al cambiar una *signal*, marca a sus observadores directos como `SUCIO` y, recursivamente, a los descendientes de esos como `REVISAR`. Solo hace falta seguir bajando cuando un nodo **sale** de `LIMPIO`: si ya estaba marcado, sus descendientes también lo están. Y un efecto entra en la cola justo en ese momento, así que nunca entra dos veces. 
</details>

<details class="ej" markdown="1">
<summary>Pista: la actualización (tirar)</summary>

Escribe `actualizar(nodo)`: si el nodo está en `REVISAR`, recorre sus fuentes y actualiza primero las que sean `computed`; si alguna, al recalcularse, cambia de valor, marca a sus observadores como `SUCIO`, y en cuanto el nodo pase a `SUCIO` puedes dejar de revisar. Si al terminar está `SUCIO`, se ejecuta; si no, vuelve a `LIMPIO` sin ejecutarse. Así se sigue el orden topológico sin calcularlo. `computed.get()` también llama a `actualizar` sobre sí mismo: un `computed` leído fuera de cualquier efecto se pone al día igual.
</details>

## Etapa 5: `batch`

`batch(fn)` ejecuta `fn` sin vaciar la cola de efectos hasta que termina. Dentro del *batch*, los valores cambian enseguida (`x.get()` ya ve el nuevo), pero ningún efecto se ejecuta. Los *batches* se pueden anidar: solo el más externo vacía la cola. `batch` devuelve lo que devuelva `fn` y, si `fn` lanza, la excepción se propaga **sin dejar el sistema bloqueado**. Además, un efecto puede escribir en otra *signal*, y los efectos que dependen de ella se ejecutan en la misma vuelta.

<details class="ej" markdown="1">
<summary>Pista: un contador y un <code>finally</code></summary>

Un contador de profundidad: `batch` lo incrementa, ejecuta `fn` y, en un `finally`, lo decrementa y vacía la cola si ha llegado a cero. Sin el `finally`, una excepción dejaría el contador en 1 para siempre. Es la idea del *automatic batching* de React 18, que lo consigue programando el renderizado para más tarde (capítulo 14); aquí es síncrono y explícito. Para los efectos que escriben, usa una bandera `vaciando`: si ya estás vaciando, el `set` solo encola, y el `while (cola.length > 0)` exterior recoge los efectos nuevos.
</details>

## Etapa 6: `reactive(obj)` con `Proxy`

`reactive(obj)` devuelve un `Proxy` que se comporta como `obj`, pero cuyas propiedades son reactivas: leer `estado.total` dentro de un efecto crea una dependencia con **esa clave**, y escribirla avisa solo a quien la leyó. Además:

- Los objetos anidados también son reactivos (`estado.usuario.nombre`), y se envuelven al leerlos, no al crear el *proxy*.
- `reactive(obj)` devuelve siempre el mismo *proxy* para el mismo objeto, y `reactive(proxy)` devuelve el propio *proxy*.
- `"email" in estado` y `delete estado.email` también son reactivos.
- Los cambios se escriben en el objeto original.

<details class="ej" markdown="1">
<summary>Pista: una <em>signal</em> por clave</summary>

Guarda en un `WeakMap` (objeto → `Map` de clave → *signal*) una *signal* por cada propiedad leída. La trampa `get` llama a su `get()` para apuntar la dependencia y devuelve el valor real con `Reflect.get(objetivo, clave, receptor)`; `set` escribe con `Reflect.set` y llama a `set()` de la *signal*, que ya ignora los valores iguales. Pasa el `receptor` para que los *getters* vean el *proxy* como `this` (capítulo 11), y deja pasar los símbolos sin seguirlos.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿por qué <code>WeakMap</code> y no <code>Map</code>?</summary>

Para que la caché no mantenga vivos los objetos: si nadie más los referencia, su *proxy* y sus *signals* deben poder recogerse (capítulo 5). Vue 3 usa lo mismo en `@vue/reactivity`: un `WeakMap` de objetos a *proxies* y otro con las dependencias por objeto y clave.
</details>

## Para ir más allá

- **Ciclos**: un `computed` que se lee a sí mismo hoy produce una recursión infinita. Detéctalo con un estado `CALCULANDO` y lanza un error claro.
- **Iterar un objeto reactivo**: `Object.keys(estado)` o un `for…in` dentro de un efecto no se enteran de que se añade una clave. Añade la trampa `ownKeys` con una *signal* de "versión de las claves" que se incremente al añadir o borrar propiedades. Es el `ITERATE_KEY` de Vue.
- **Arrays reactivos**: `push` hace dos `set` (índice y `length`); envuelve los métodos que mutan en un `batch`.
- **Efectos asíncronos**: programa el vaciado de la cola con `queueMicrotask` (capítulo 14). Ganas un *batch* automático de todo lo que ocurra en la misma tarea; es lo que hace Vue, y el `Watcher` del TC39 deja esa decisión al *framework*.
- **Conectarlo con React**: escribe un *hook* `useSignal(s)` con `useSyncExternalStore`, suscribiéndote con un `effect`. React volverá a renderizar el componente entero: el grano fino se pierde en la frontera.

## Solución

<details class="ej" markdown="1">
<summary>Ver una solución completa (intenta antes hacerlo tú)</summary>

```js
import { comprobar } from "./pruebas.mjs";

const LIMPIO = 0, REVISAR = 1, SUCIO = 2;

let observador = null;   // el computed o effect que se está ejecutando ahora
let profundidadBatch = 0;
let vaciando = false;
const cola = [];         // efectos pendientes, en orden

function seguir(fuente) {
  if (observador === null) return;
  fuente.observadores.add(observador);
  observador.fuentes.add(fuente);
}

function marcar(nodo, estado) {
  if (nodo.estado >= estado) return;
  const anterior = nodo.estado;
  nodo.estado = estado;
  if (anterior !== LIMPIO) return;          // sus descendientes ya están marcados
  if (nodo.esEfecto) cola.push(nodo);
  for (const hijo of nodo.observadores) marcar(hijo, REVISAR);
}

function avisar(observadores) {
  for (const hijo of [...observadores]) marcar(hijo, SUCIO);
  vaciar();
}

function vaciar() {
  if (profundidadBatch > 0 || vaciando) return;
  vaciando = true;
  try {
    while (cola.length > 0) actualizar(cola.shift());
  } finally {
    vaciando = false;
  }
}

function desenganchar(nodo) {
  for (const fuente of nodo.fuentes) fuente.observadores.delete(nodo);
  nodo.fuentes.clear();
}

// Tirar: deja el nodo al día recalculando solo lo necesario.
function actualizar(nodo) {
  if (nodo.estado === REVISAR) {
    for (const fuente of nodo.fuentes) {
      if (fuente.actualizar) actualizar(fuente);
      if (nodo.estado === SUCIO) break;      // una fuente cambió de verdad
    }
  }
  if (nodo.estado === SUCIO) nodo.ejecutar();
  nodo.estado = LIMPIO;
}

function rastrear(nodo, fn) {
  desenganchar(nodo);
  const previo = observador;
  observador = nodo;
  try {
    return fn();
  } finally {
    observador = previo;
  }
}

export function signal(inicial) {
  const nodo = { valor: inicial, observadores: new Set() };
  return {
    get() { seguir(nodo); return nodo.valor; },
    peek() { return nodo.valor; },
    set(valor) {
      if (Object.is(valor, nodo.valor)) return;
      nodo.valor = valor;
      avisar(nodo.observadores);
    },
  };
}

export function computed(fn) {
  const nodo = {
    estado: SUCIO, valor: undefined, fuentes: new Set(), observadores: new Set(),
    actualizar: true,
    ejecutar() {
      const nuevo = rastrear(nodo, fn);
      if (!Object.is(nuevo, nodo.valor)) {
        nodo.valor = nuevo;
        for (const hijo of nodo.observadores) hijo.estado = SUCIO;
      }
    },
  };
  return {
    get() { actualizar(nodo); seguir(nodo); return nodo.valor; },
  };
}

export function effect(fn) {
  let limpieza;
  const nodo = {
    estado: SUCIO, fuentes: new Set(), observadores: new Set(), esEfecto: true,
    ejecutar() {
      if (typeof limpieza === "function") limpieza();
      limpieza = rastrear(nodo, fn);
    },
  };
  actualizar(nodo);
  return () => {
    desenganchar(nodo);
    nodo.ejecutar = () => {};
    if (typeof limpieza === "function") limpieza();
    limpieza = undefined;
  };
}

export function batch(fn) {
  profundidadBatch++;
  try {
    return fn();
  } finally {
    profundidadBatch--;
    vaciar();
  }
}

const proxies = new WeakMap();   // objeto original -> su proxy
const esProxy = new WeakSet();
const senales = new WeakMap();   // objeto original -> Map(clave -> signal)

function senalDe(objetivo, clave) {
  let mapa = senales.get(objetivo);
  if (!mapa) senales.set(objetivo, (mapa = new Map()));
  let s = mapa.get(clave);
  if (!s) mapa.set(clave, (s = signal(objetivo[clave])));
  return s;
}

export function reactive(obj) {
  if (esProxy.has(obj)) return obj;
  if (proxies.has(obj)) return proxies.get(obj);
  const proxy = new Proxy(obj, {
    get(objetivo, clave, receptor) {
      if (typeof clave === "symbol") return Reflect.get(objetivo, clave, receptor);
      senalDe(objetivo, clave).get();
      const valor = Reflect.get(objetivo, clave, receptor);
      return valor !== null && typeof valor === "object" ? reactive(valor) : valor;
    },
    has(objetivo, clave) {
      if (typeof clave !== "symbol") senalDe(objetivo, clave).get();
      return Reflect.has(objetivo, clave);
    },
    set(objetivo, clave, valor, receptor) {
      const ok = Reflect.set(objetivo, clave, valor, receptor);
      if (typeof clave !== "symbol") senalDe(objetivo, clave).set(valor);
      return ok;
    },
    deleteProperty(objetivo, clave) {
      const ok = Reflect.deleteProperty(objetivo, clave);
      if (typeof clave !== "symbol") senalDe(objetivo, clave).set(undefined);
      return ok;
    },
  });
  proxies.set(obj, proxy);
  esProxy.add(proxy);
  return proxy;
}

console.log(comprobar({ signal, computed, effect, batch, reactive })); // => todas las pruebas superadas
```

Detalles que merece la pena mirar:

- **El grafo se descubre ejecutando.** Ni `computed` ni `effect` reciben una lista de dependencias; las apunta `seguir` mientras `observador` apunta a ellos. Es lo contrario del *array* de dependencias de `useEffect`, que escribes a mano y que, si te equivocas, produce *closures* obsoletas (capítulo 6). Con *signals* no puedes olvidar una dependencia, pero sí crear una sin querer: por eso existe `peek`.
- **Marcar es barato; calcular es perezoso.** `set` solo cambia estados y llena la cola. El trabajo de verdad lo hace `actualizar`, de arriba abajo y solo donde hace falta. Un `computed` que nadie lee nunca se calcula, por muchas veces que cambien sus fuentes.
- **El corte por igualdad está en `computed`, no en el efecto.** Cuando un `computed` se recalcula y su valor no cambia según `Object.is`, no marca a sus hijos como `SUCIO`, y estos vuelven a `LIMPIO` sin ejecutarse. Es lo que hace que un derivado como `par` actúe de cortafuegos.
- **`try/finally` en todo lo que cambia estado global.** Si una excepción del código del usuario dejara a medias `observador`, `profundidadBatch` o `vaciando`, la librería entera quedaría rota.
- **El `in` reactivo tiene un límite.** Añadir una propiedad con valor `undefined` no despierta a quien preguntó `"x" in estado`, porque la *signal* de la clave ya valía `undefined`. Vue usa disparadores distintos para añadir, cambiar y borrar.
- **El estándar todavía no tiene *signals*.** La propuesta del TC39 (`Signal.State`, `Signal.Computed` y `Signal.subtle.Watcher`) está en **fase 1** en la tabla de propuestas del TC39 en noviembre de 2026, con un *polyfill* de referencia. Es una API para que los *frameworks* compartan el grafo, no para usarla a diario.
</details>
