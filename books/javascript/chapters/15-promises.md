# Las promesas por dentro

Una promesa es un objeto que representa un resultado que todavía no tienes. `fetch`, `node:fs/promises`, `async`/`await` (capítulo 16) y casi cualquier librería moderna están construidos sobre ella, y su comportamiento, definido paso a paso en la especificación ECMAScript, explica cosas que parecen caprichosas: por qué un `then` sobre una promesa ya resuelta no se ejecuta enseguida, por qué devolver una promesa desde un `then` retrasa la cadena dos "vueltas" o por qué Node termina el proceso por una promesa rechazada que nadie miró.

Vas a ver qué problema resuelven, cómo son por dentro (estados, reacciones y los *jobs* que encolan), cómo se propagan valores y errores, los combinadores, `Promise.withResolvers` y `Promise.try`, y los errores más repetidos. Todo se apoya en la cola de microtareas del capítulo 14.

## El problema: *callbacks* e inversión de control

Antes de las promesas, una operación asíncrona recibía una función a la que llamar al terminar. Encadenar varias anidaba el código hacia la derecha (el *callback hell*), pero el problema de fondo es de **confianza**. Cuando le pasas tu *callback* a otra función, le entregas el resto de tu programa: es una **inversión de control**. Y esa función puede llamarlo dos veces, no llamarlo nunca, llamarlo a veces de forma síncrona y a veces asíncrona, o tragarse un error.

```js
function cargarConfig(listo) {
  // Una librería con un bug: avisa dos veces si hay caché
  listo(null, { origen: "caché" });
  setTimeout(() => listo(null, { origen: "red" }), 1);
}

let llamadas = 0;
cargarConfig(() => llamadas++);

const config = new Promise((resolver) => cargarConfig((error, valor) => resolver(valor)));
const resultado = await config;

setTimeout(() => {
  console.log(llamadas); // => 2
  console.log(resultado.origen); // => caché
}, 10);
```

La promesa invierte la inversión: la función ya no recibe tu código, te **devuelve un objeto** que tú controlas. Y la especificación le da tres garantías que ningún *callback* tiene:

- **Se resuelve una sola vez.** Las llamadas posteriores a `resolver` o `rechazar` se ignoran.
- **Las reacciones son siempre asíncronas.** Un `then` nunca se ejecuta al registrarlo, aunque la promesa ya esté cumplida: el orden no depende de si el dato venía de la caché o de la red.
- **Los errores viajan por la cadena**, como un `throw` sube por la pila.

## Estados y funciones de resolución

Según la especificación, una promesa es un objeto con estas ranuras internas:

- `[[PromiseState]]`: `pending`, `fulfilled` o `rejected`. Una promesa cumplida o rechazada está **asentada** (*settled*) y nunca vuelve a cambiar.
- `[[PromiseResult]]`: el valor o el motivo del rechazo.
- `[[PromiseFulfillReactions]]` y `[[PromiseRejectReactions]]`: las listas de reacciones registradas con `then` mientras está pendiente.
- `[[PromiseIsHandled]]`: si alguien ha registrado ya un manejador (sirve para detectar rechazos sin manejar).

`new Promise(ejecutor)` crea la promesa en `pending`, crea un par de **funciones de resolución** (`CreateResolvingFunctions`) que comparten una bandera `alreadyResolved`, y llama al ejecutor **de forma síncrona** con ellas. Si el ejecutor lanza una excepción, la promesa se rechaza con ella.

```js
const orden = [];
const p = new Promise((resolver, rechazar) => {
  orden.push("ejecutor");
  resolver("primero");
  resolver("segundo"); // ignorado: alreadyResolved ya es true
  rechazar(new Error("tarde")); // ignorado también
});
orden.push("después del constructor");

const fallida = new Promise(() => {
  throw new TypeError("dentro del ejecutor");
});

const valor = await p;
const error = await fallida.catch((e) => e);
console.log(orden.join(" → ")); // => ejecutor → después del constructor
console.log(valor); // => primero
console.log(error.name); // => TypeError
```

Fíjate en la diferencia entre **resuelta** y **cumplida**. "Resolver" una promesa significa fijar su destino, y ese destino puede ser otra promesa: si llamas a `resolver(otraPromesa)`, la tuya queda resuelta (ya no puedes cambiarla) pero sigue **pendiente** hasta que `otraPromesa` se asiente, y entonces copia su resultado.

## `then` por dentro: reacciones y `PromiseReactionJob`

`promesa.then(alCumplir, alRechazar)` hace tres cosas (`PerformPromiseThen` en la especificación):

1. Crea una **promesa derivada** nueva, que es lo que devuelve `then`.
2. Crea dos **registros de reacción** (*PromiseReaction Records*): cada uno guarda un manejador y la capacidad de resolver la promesa derivada.
3. Si la promesa está pendiente, añade las reacciones a sus listas. Si ya está asentada, encola **inmediatamente** un `PromiseReactionJob` con el resultado.

Cuando una promesa pendiente se cumple o se rechaza (`TriggerPromiseReactions`), encola un `PromiseReactionJob` por cada reacción de la lista correspondiente, en el orden en que se registraron, y vacía las listas. Cada *job* se encola con `HostEnqueuePromiseJob`, que en el navegador y en Node es la cola de **microtareas** (capítulo 14). El *job*, al ejecutarse, llama al manejador con el resultado y usa lo que devuelva (o lo que lance) para resolver la promesa derivada.

```js
const orden = [];
const cumplida = Promise.resolve("dato");

cumplida.then((v) => orden.push(`then A: ${v}`));
cumplida.then((v) => orden.push(`then B: ${v}`));
orden.push("síncrono");

setTimeout(() => {
  console.log(orden.join(" → ")); // => síncrono → then A: dato → then B: dato
}, 0);
```

Aunque `cumplida` ya está cumplida, los manejadores esperan al final del código síncrono, en orden de registro. Todas las reacciones reciben el mismo valor sin recalcular nada: por eso puedes cachear la promesa de una petición en curso y repartirla entre varios consumidores.

## Encadenar: cada `then` devuelve una promesa nueva

Como `then` devuelve una promesa derivada, puedes encadenar. El `PromiseReactionJob` la resuelve así:

- Si el manejador **devuelve** un valor, la derivada se resuelve con él (y si es una promesa, la sigue: lo verás en la sección siguiente).
- Si el manejador **lanza**, la derivada se rechaza con lo lanzado.
- Si **no hay manejador** para ese caso (un `then` sin segundo argumento ante un rechazo), la especificación usa uno por defecto: la identidad para el cumplimiento y "volver a lanzar" para el rechazo. El resultado **atraviesa** ese eslabón sin cambios.

De ahí sale que un error se propaga por la cadena hasta el primer manejador de rechazo, como una excepción sube por la pila hasta el primer `catch`. `catch(f)` es literalmente `then(undefined, f)`, y `finally(f)` llama a `f` sin argumentos y deja pasar el resultado original, salvo que `f` lance o devuelva una promesa rechazada.

```js
const pasos = [];
const final = await Promise.resolve(1)
  .then((v) => v + 1)
  .then((v) => {
    throw new Error(`fallo con ${v}`);
  })
  .then(() => pasos.push("no se ejecuta"))
  .catch((error) => {
    pasos.push(error.message);
    return "recuperado";
  })
  .finally(() => {
    pasos.push("finally");
    return "ignorado";
  });

console.log(pasos); // => [ 'fallo con 2', 'finally' ]
console.log(final); // => recuperado
```

Un detalle que sorprende: `then(ok, error)` no es lo mismo que `then(ok).catch(error)`. En el primero, `error` solo captura un rechazo de la promesa original; si `ok` lanza, el error pasa a la derivada y nadie lo maneja. En el segundo, `catch` está un eslabón más abajo y captura las dos cosas. Es la diferencia entre poner el código dentro del `try` o en su `else` en Python (capítulo 15 de *Python por dentro*).

## Resolver con una promesa: `PromiseResolveThenableJob`

Cuando resuelves una promesa con algo que tiene un método `then` (un ***thenable***), la especificación no copia el estado directamente, aunque sea una promesa nativa ya cumplida. La función de resolución comprueba si el valor es un objeto con `then` invocable y, si lo es, encola un `PromiseResolveThenableJob`. Ese *job* llama a `valor.then(resolver, rechazar)`, lo que registra una reacción que, a su vez, necesitará **otro** *job* para ejecutarse. Resultado: resolver con una promesa cuesta **dos microtareas más** que resolver con un valor.

Lo puedes medir con una cadena de `then` que hace de reloj, apuntando una marca por microtarea:

```js
const orden = [];
const conValor = new Promise((resolver) => resolver("x"));
const conPromesa = new Promise((resolver) => resolver(Promise.resolve("x")));

conPromesa.then(() => orden.push("con promesa"));
conValor.then(() => orden.push("con valor"));
Promise.resolve()
  .then(() => orden.push("tick 1"))
  .then(() => orden.push("tick 2"))
  .then(() => orden.push("tick 3"));

setTimeout(() => {
  console.log(orden.join(" → ")); // => con valor → tick 1 → tick 2 → con promesa → tick 3
}, 0);
```

`conValor` ya estaba cumplida: su reacción entra la primera. Para `conPromesa`, el constructor encoló un `PromiseResolveThenableJob`, que registra una reacción en la promesa interna (ya cumplida, así que encola otro *job*), y ese segundo *job* cumple por fin `conPromesa` y encola su reacción. Tres saltos en lugar de uno.

Lo mismo pasa al **devolver** una promesa desde un `then` o desde una función `async`: la promesa derivada se resuelve con ella y paga los dos *ticks*. En mis pruebas con Node 24 y 26, `async () => promesa` termina dos microtareas después que `async () => valor`, y `async () => await promesa`, una después. No es para optimizarlo a mano, pero explica por qué dos versiones "equivalentes" imprimen en distinto orden (más en el capítulo 16).

¿Por qué no copiar el estado y ahorrar los saltos? Porque el `then` de un *thenable* es código arbitrario, y la especificación garantiza que nunca se ejecuta de forma síncrona durante la resolución. Hay una excepción: `Promise.resolve(p)` devuelve **el mismo** `p` si ya es una promesa nativa del mismo constructor, sin envolverlo.

## *Thenables*: lo que se parece a una promesa

Cualquier objeto con un método `then` se trata como una promesa en `await`, en `Promise.resolve` y en los combinadores. Así convivieron las promesas nativas con librerías anteriores (Bluebird, Q, jQuery), y así algunos *query builders* lanzan la consulta con un simple `await consulta`.

```js
const consulta = {
  sql: "SELECT 1",
  then(cumplir, rechazar) {
    cumplir(`ejecutada: ${this.sql}`);
  },
};

const resultado = await consulta;
console.log(resultado); // => ejecutada: SELECT 1
console.log(Promise.resolve(consulta) instanceof Promise); // => true

const nativa = Promise.resolve(42);
console.log(Promise.resolve(nativa) === nativa); // => true
```

La otra cara: un objeto con `then` **por accidente** se "absorbe" al resolver: quien haga `await` recibirá lo que haga su `then`, o esperará para siempre. Por eso los *namespaces* de los módulos ESM no deberían exportar nada llamado `then`: un `await import("./mod.mjs")` lo trataría como *thenable* (capítulo 10).

## Los combinadores: `all`, `allSettled`, `race` y `any`

Los cuatro reciben un iterable (de promesas o de valores, que se convierten con `Promise.resolve`) y devuelven una promesa. Se diferencian en cuándo terminan:

| Combinador | Se cumple cuando… | Se rechaza cuando… | Con un iterable vacío |
|---|---|---|---|
| `Promise.all` (ES2015) | todas se cumplen: *array* de valores, en el orden de entrada | la primera se rechaza | se cumple con `[]` |
| `Promise.allSettled` (ES2020) | todas se asientan: *array* de `{ status, value }` o `{ status, reason }` | nunca | se cumple con `[]` |
| `Promise.race` (ES2015) | la primera en asentarse se cumple | la primera en asentarse se rechaza | queda pendiente para siempre |
| `Promise.any` (ES2021) | la primera se cumple | todas se rechazan: `AggregateError` con `errors` | se rechaza con `AggregateError` |

```js
const tras = (ms, valor, falla = false) =>
  new Promise((cumplir, rechazar) =>
    setTimeout(() => (falla ? rechazar(new Error(valor)) : cumplir(valor)), ms));

const todos = await Promise.all([tras(6, "lento"), tras(2, "rápido"), "inmediato"]);
console.log(todos); // => [ 'lento', 'rápido', 'inmediato' ]

const primero = await Promise.race([tras(6, "lento"), tras(2, "rápido")]);
console.log(primero); // => rápido

const fallos = await Promise.allSettled([tras(2, "ok"), tras(4, "mal", true)]);
console.log(fallos.map((r) => r.status)); // => [ 'fulfilled', 'rejected' ]

const algunaVale = await Promise.any([tras(2, "a", true), tras(4, "b")]);
console.log(algunaVale); // => b

const ninguna = await Promise.any([tras(2, "x", true), tras(3, "y", true)]).catch((e) => e);
console.log(ninguna.name, ninguna.errors.map((e) => e.message)); // => AggregateError [ 'x', 'y' ]
```

`Promise.all` **no cancela** nada: si una se rechaza, `all` se rechaza enseguida, pero las demás operaciones siguen en marcha (para cancelar está `AbortController`, capítulo 16). Y el resultado va en orden de **entrada**, no de llegada, porque cada reacción guarda su índice. Es como `asyncio.gather` (capítulo 21 de *Python por dentro*), con una diferencia: `asyncio.TaskGroup` sí cancela las demás tareas cuando una falla.

## `Promise.withResolvers` y `Promise.try`

Dos incorporaciones recientes resuelven patrones que todo el mundo escribía a mano:

- **`Promise.withResolvers()`** (ES2024) devuelve `{ promise, resolve, reject }`. Sustituye al truco de sacar `resolve` del ejecutor a una variable exterior, útil cuando quien crea la promesa y quien la resuelve están en sitios distintos: un evento, un mensaje de un *worker*, una cola.
- **`Promise.try(f, ...args)`** (ES2025) llama a `f` de forma **síncrona** y devuelve una promesa con su resultado. Si `f` lanza, la promesa sale rechazada en lugar de propagarse la excepción; si devuelve una promesa, la sigue. Así una función que a veces falla de forma síncrona y a veces asíncrona se maneja con un solo `catch`.

Las dos están en Node 24 y en Node 26 (en la tabla de propuestas terminadas del TC39, `withResolvers` figura con año 2024 y `try` con 2025).

```js
import { EventEmitter } from "node:events";

function esperarEvento(emisor, nombre) {
  const { promise, resolve } = Promise.withResolvers();
  emisor.once(nombre, resolve);
  return promise;
}

const emisor = new EventEmitter();
const llegada = esperarEvento(emisor, "listo");
emisor.emit("listo", "conectado");
const estado = await llegada;
console.log(estado); // => conectado

function leerJson(texto) {
  return JSON.parse(texto); // lanza de forma síncrona si el texto no es JSON
}
const malo = await Promise.try(leerJson, "{roto").catch((e) => e.name);
const bueno = await Promise.try(leerJson, '{"ok":true}');
console.log(malo); // => SyntaxError
console.log(bueno); // => { ok: true }
```

Sin `Promise.try`, `Promise.resolve().then(() => leerJson(texto))` también captura el error, pero ejecuta `leerJson` una microtarea más tarde; `Promise.try` la ejecuta ya.

## Rechazos sin manejar

El capítulo 12 cuenta qué hace cada *host* con una promesa rechazada que nadie maneja: el navegador dispara `unhandledrejection` y sigue; Node, desde la versión 15 (`--unhandled-rejections=throw`), la convierte en una excepción sin capturar y termina el proceso con código 1. Aquí interesa el mecanismo que hay debajo. La especificación llama a la operación del *host* `HostPromiseRejectionTracker` en dos momentos: cuando una promesa se rechaza sin manejadores (operación `"reject"`) y cuando se añade un manejador a una promesa ya rechazada que no lo tenía (`"handle"`). Para eso está la ranura `[[PromiseIsHandled]]`, que `then` pone a `true`.

Lo que importa en la práctica es **cuándo** mira Node: después de vaciar la cola de microtareas. Un manejador añadido en la misma vuelta síncrona o en una microtarea posterior llega a tiempo; uno añadido en un temporizador, no:

```js
const eventos = [];
process.on("unhandledRejection", (motivo) => eventos.push(`sin manejar: ${motivo.message}`));

const aTiempo = Promise.reject(new Error("a tiempo"));
queueMicrotask(() => aTiempo.catch(() => eventos.push("catch en microtarea")));

const tarde = Promise.reject(new Error("tarde"));
setTimeout(() => tarde.catch(() => {}), 0);

setTimeout(() => {
  console.log(eventos); // => [ 'catch en microtarea', 'sin manejar: tarde' ]
}, 20);
```

Un oyente de `unhandledRejection` sirve para registrar el error y salir ordenadamente, no para seguir como si nada (ejercicio 3 del capítulo 12).

## Errores típicos

**La promesa que nadie espera** (*floating promise*). Llamar a una función `async` sin `await` ni `return` deja la promesa suelta: el código sigue sin esperar el resultado y, si falla, es un rechazo sin manejar. La regla `@typescript-eslint/no-floating-promises` lo detecta, y es de lo primero que hay que buscar al revisar código generado por IA.

**`forEach` con `async`**. `forEach` llama a la función y descarta lo que devuelve. Con un *callback* `async`, descarta las promesas: no espera a ninguna, el código de después se ejecuta antes que ellas y sus errores quedan sin manejar.

```js
const espera = (id) => new Promise((r) => setTimeout(r, id * 20)); // 60, 20 y 40 ms
const ids = [3, 1, 2];

const conForEach = [];
ids.forEach(async (id) => {
  await espera(id);
  conForEach.push(id);
});
console.log(conForEach.length); // => 0

const enParalelo = await Promise.all(ids.map(async (id) => {
  await espera(id);
  return id;
}));
console.log(enParalelo); // => [ 3, 1, 2 ]

const enSerie = [];
for (const id of ids) {
  await espera(id);
  enSerie.push(id);
}
console.log(enSerie); // => [ 3, 1, 2 ]
console.log(conForEach); // => [ 1, 2, 3 ]
```

Con `forEach`, al imprimir la primera vez no ha terminado ninguna, y luego terminan en el orden de sus esperas. `Promise.all` con `map` las lanza a la vez; `for…of` con `await`, una detrás de otra. Elegir entre las dos es el tema del capítulo 16.

**El constructor innecesario**. Envolver una promesa en `new Promise` no aporta nada, y si olvidas el rechazo, la exterior queda colgada para siempre. `new Promise` es para adaptar APIs de *callbacks* (en Node, también `util.promisify`).

**El `then` sin `return`**: el siguiente eslabón recibe `undefined` enseguida y los errores de la operación interna se pierden.

**Promesas nuevas en cada renderizado.** En React, crear una promesa dentro del componente (por ejemplo, para pasársela a `use` en React 19) genera un objeto distinto en cada renderizado, y React compara por referencia: hay que crearla fuera o cachearla.

## Comparación con los *futures* de Python

Una promesa se parece a un `asyncio.Future` (capítulo 21 de *Python por dentro*): un contenedor de un resultado futuro, con *callbacks* que se ejecutan al resolverse, y que se ejecutan siempre a través del bucle (`call_soon` allí, microtareas aquí). Diferencias de fondo:

- **Una promesa no es una tarea.** El trabajo que representa ya está en marcha cuando la tienes: el ejecutor se ejecuta en el constructor. En Python, llamar a una corrutina no ejecuta nada hasta que se espera o se envuelve en una `Task`. Por eso aquí no hay aviso *coroutine was never awaited*: la operación se hace igual.
- **Una promesa no se cancela.** `Future.cancel()` existe en Python; en JavaScript no hay `cancel` en las promesas, y la cancelación va aparte, con `AbortSignal`.
- **No necesitan bucle propio**: las promesas son del lenguaje; un `Future` pertenece a un bucle concreto.

## Resumen

- Las promesas resuelven la **inversión de control** de los *callbacks*: se asientan una vez, sus reacciones son siempre asíncronas y los errores se propagan.
- Por dentro tienen estado, resultado y listas de reacciones. El ejecutor es síncrono; las funciones de resolución solo hacen caso a la primera llamada.
- **Resuelta** no es **cumplida**: una promesa resuelta con otra promesa sigue pendiente hasta que la otra se asiente.
- `then` crea una promesa derivada y registra reacciones; al asentarse la promesa (o enseguida, si ya lo estaba) se encola un `PromiseReactionJob` por reacción, como **microtarea**.
- Lo que devuelve el manejador resuelve la derivada; lo que lanza, la rechaza; un eslabón sin manejador deja pasar el resultado.
- Resolver con un *thenable* encola un `PromiseResolveThenableJob` y cuesta **dos microtareas más**; por eso devolver una promesa desde un `then` o un `async` retrasa la cadena.
- `all` (falla al primer rechazo, no cancela), `allSettled` (nunca falla), `race` (el primero en asentarse) y `any` (el primero en cumplirse, `AggregateError` si ninguno).
- `Promise.withResolvers` (ES2024) y `Promise.try` (ES2025), en Node 24 y 26.
- Node termina el proceso ante un rechazo sin manejar (modo `throw`, desde Node 15); el navegador lo avisa con `unhandledrejection`.
- Errores típicos: promesas sueltas, `forEach` con `async`, envolver promesas en `new Promise`, `then` sin `return`.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿En qué orden se imprimen <code>a</code>, <code>b</code>, <code>c</code> y <code>d</code>?</summary>

```js
const orden = [];
const p = Promise.resolve();
p.then(() => orden.push("a")).then(() => orden.push("c"));
p.then(() => orden.push("b")).then(() => orden.push("d"));
Promise.reject(new Error("x"))
  .then(() => orden.push("nunca"))
  .catch(() => orden.push("e"));
setTimeout(() => {
  console.log(orden.join(" ")); // => a b c d e
}, 0);
```

Las dos primeras reacciones de `p` se encolan al registrarse, porque `p` ya está cumplida: `a` y `b` van en la primera ronda. Al ejecutarse, cada una cumple su promesa derivada y encola la siguiente: `c` y `d`, en la segunda ronda. La promesa rechazada tiene dos eslabones: en la primera ronda, el `then` sin manejador de rechazo deja pasar el error (una microtarea); en la segunda, la derivada rechazada encola el `catch`, que se ejecuta en la tercera, después de `c` y `d`. Cada eslabón cuesta una microtarea aunque no haga nada.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe <code>miAllSettled(iterable)</code> usando solo <code>Promise.all</code> y <code>then</code>.</summary>

La idea es convertir cada elemento en una promesa que **nunca se rechaza**: un `then` con los dos manejadores transforma tanto el cumplimiento como el rechazo en un objeto descriptivo. Así `Promise.all` no puede fallar y espera a todas.

```js
function miAllSettled(iterable) {
  return Promise.all(
    Array.from(iterable, (x) =>
      Promise.resolve(x).then(
        (value) => ({ status: "fulfilled", value }),
        (reason) => ({ status: "rejected", reason }),
      ),
    ),
  );
}

const resultados = await miAllSettled([1, Promise.reject(new Error("mal")), Promise.resolve("ok")]);
console.log(resultados.map((r) => r.status)); // => [ 'fulfilled', 'rejected', 'fulfilled' ]
console.log(resultados[1].reason.message, resultados[2].value); // => mal ok
const vacio = await miAllSettled([]);
console.log(vacio); // => []
```

`Promise.resolve(x)` hace que valgan también valores sueltos y *thenables*, como en el nativo, y el orden de los resultados es el de entrada porque lo pone `Promise.all`. Fíjate en que la promesa rechazada se crea antes de llamar a `miAllSettled`, pero su manejador se registra en la misma vuelta síncrona: llega a tiempo y no hay aviso de rechazo sin manejar.
</details>

<details class="ej" markdown="1">
<summary>3. El servidor que se cae por un correo</summary>

Este manejador de una API de Node se cae de vez en cuando con un error del servicio de correo, y el proceso entero se reinicia, aunque el usuario se crea bien. ¿Por qué? ¿Cómo lo arreglarías?

```javascript
app.post("/usuarios", async (req, res) => {
  const usuario = await db.crearUsuario(req.body);
  enviarCorreoBienvenida(usuario.email); // async, sin await
  res.status(201).json(usuario);
});
```

`enviarCorreoBienvenida` devuelve una promesa que nadie espera ni maneja. Cuando el servicio de correo falla, esa promesa se rechaza sin manejador y, con el modo por defecto de Node (`throw`, desde la versión 15), el rechazo se convierte en una excepción sin capturar que termina el proceso.

Si el correo debe enviarse antes de responder, añade `await` y maneja el error. Si debe ir "en segundo plano", hazlo explícito: `enviarCorreoBienvenida(usuario.email).catch((e) => log.error(e))`, o encola el envío con reintentos, como las *background tasks* de FastAPI. `no-floating-promises` habría señalado la línea.
</details>
