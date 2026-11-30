# Proyecto: tu propia `Promise`

En este proyecto vas a escribir `MiPromesa`, una clase que se comporta como la `Promise` nativa: los tres estados, `then` con su propio planificador de microtareas, el procedimiento de resolución que adopta *thenables*, el encadenamiento con su propagación de errores, `catch`, `finally`, `resolve`, `reject`, `all` y `race`. La prueba final es exigente: en varios escenarios, tus *callbacks* tienen que ejecutarse **en el mismo orden** que con la promesa nativa, microtarea a microtarea.

Repasa antes el bucle de eventos y las microtareas (capítulo 14), las promesas por dentro (capítulo 15: `PromiseReactionJob`, `PromiseResolveThenableJob`) y la sección sobre los *ticks* de `await` (capítulo 16). Vas a usar campos privados (capítulo 8) para el estado, *closures* (capítulo 6) para las funciones de resolución y `queueMicrotask` como cola de trabajos. Al terminar, el orden de cualquier ejemplo con promesas dejará de ser un misterio: sabrás qué encola cada línea y cuándo.

!!! nota "Cómo hacer este proyecto"
    Hazlo **sin IA**. Las pistas de cada etapa están plegadas; ábrelas solo si te atascas. La solución completa está al final. Las pruebas reciben tu clase y la usan como si fuera `Promise`, así que tu código solo tiene que exportar (o pasar) una clase con `new MiPromesa(ejecutor)`, `then`, `catch`, `finally` y los estáticos `resolve`, `reject`, `all` y `race`.

## Qué vas a construir

```javascript
const p = new MiPromesa((resolver, rechazar) => {
  setTimeout(() => resolver(21), 10);
});

p.then((v) => v * 2)
  .then((v) => { throw new Error(`no me gusta el ${v}`); })
  .catch((error) => error.message)        // "no me gusta el 42"
  .finally(() => console.log("limpieza"));

const valor = await MiPromesa.resolve(5);  // await funciona: es un thenable
await MiPromesa.all([p, 3, fetch(url)]);   // mezcla tus promesas, valores y nativas
await MiPromesa.race([lenta, rapida]);
```

El `await` del final funciona sin que hagas nada especial: `await` usa `PromiseResolve`, que envuelve cualquier objeto con un método `then` en una promesa nativa (capítulo 16). Es la interoperabilidad que define el estándar Promises/A+, el contrato que siguen todas las librerías de promesas (Bluebird, Q, las de jQuery modernas) y en el que se basó la especificación ECMAScript.

## Las pruebas

Guarda esto como `pruebas.mjs`. La función `comprobar(P)` recibe tu clase y la pone a prueba etapa por etapa con `node:assert/strict`. Es `async` porque necesita esperar a tus promesas; el ayudante `motivo` devuelve el motivo de un rechazo y falla si la promesa se cumple o se queda pendiente más de 100 ms. La etapa 6 ejecuta tres escenarios con tu clase y con `Promise` y compara el orden de los *callbacks*.

```js
// archivo: pruebas.mjs
import assert from "node:assert/strict";

const esperar = (ms = 0) => new Promise((ok) => setTimeout(ok, ms));
const PENDIENTE = Symbol("pendiente");

async function motivo(promesa) {
  let valor;
  try {
    valor = await Promise.race([promesa, esperar(100).then(() => PENDIENTE)]);
  } catch (error) {
    return error;
  }
  throw new Error(valor === PENDIENTE ? "se quedó pendiente" : "no se rechazó");
}

function traza(P, escenario) {
  const orden = [];
  const marca = (texto) => () => { orden.push(texto); };
  escenario(P, marca);
  return esperar(5).then(() => orden.join(" "));
}

const escenarios = [
  (P, m) => {
    const a = new P((r) => r());
    const b = new P((r) => r());
    a.then(m("a1")).then(m("a2"));
    b.then(m("b1")).then(m("b2"));
  },
  (P, m) => {
    new P((r) => r(new P((r2) => r2("x")))).then(m("adoptada"));
    new P((r) => r()).then(m("t1")).then(m("t2")).then(m("t3"));
  },
  (P, m) => {
    new P((r) => r()).then(() => ({ then: (r) => r() })).then(m("thenable"));
    new P((_, rechazar) => rechazar()).catch(m("c1")).then(m("c2")).then(m("c3"));
  },
];

export async function comprobar(P) {
  // Etapa 1: estados y ejecutor
  let llamado = false;
  new P(() => { llamado = true; });
  assert.ok(llamado, "el ejecutor se ejecuta en el acto");
  assert.equal(await new P((res, rej) => { res(1); res(2); rej(3); }), 1);
  const lanzado = new Error("en el ejecutor");
  assert.equal(await motivo(new P(() => { throw lanzado; })), lanzado);
  assert.equal(await new P((res) => { res("bien"); throw new Error("ignorado"); }), "bien");

  // Etapa 2: then
  const orden = [];
  const p = new P((res) => res(1));
  const q = p.then((v) => { orden.push(`then ${v}`); });
  orden.push("síncrono");
  assert.ok(q instanceof P && q !== p, "then devuelve una promesa nueva");
  await q;
  assert.deepEqual(orden, ["síncrono", "then 1"]);
  assert.equal(await p.then((v) => v + 1).then((v) => v * 2), 4);
  assert.equal(await p.then(null).then(undefined, 5).then((v) => v), 1);
  const error = new Error("en el manejador");
  assert.equal(await motivo(p.then(() => { throw error; })), error);
  assert.equal(await new P((_, rej) => rej("no")).then((v) => v).then(null, (e) => `recuperado: ${e}`), "recuperado: no");
  const varios = [];
  p.then(() => varios.push(1));
  p.then(() => varios.push(2));
  const pendiente = new P((res) => setTimeout(() => res("tarde"), 5));
  pendiente.then((v) => varios.push(v));
  await esperar(15);
  assert.deepEqual(varios, [1, 2, "tarde"]);

  // Etapa 3: el procedimiento de resolución
  let resolverla;
  const ciclo = new P((res) => { resolverla = res; });
  resolverla(ciclo);
  assert.ok((await motivo(ciclo)) instanceof TypeError, "resolver con sí misma es TypeError");
  const propia = p.then(() => propia);
  assert.ok((await motivo(propia)) instanceof TypeError);
  assert.equal(await p.then(() => ({ then(r) { r(42); } })), 42);
  assert.equal(await p.then(() => Promise.resolve("nativa")), "nativa");
  assert.equal(await p.then(() => ({ then(r) { r({ then(r2) { r2("anidada"); } }); } })), "anidada");
  const travieso = { then(r, j) { r("primero"); r("segundo"); j("tercero"); throw new Error("ignorado"); } };
  assert.equal(await p.then(() => travieso), "primero");
  const errorGetter = new Error("then explota");
  const trampa = Object.defineProperty({}, "then", { get() { throw errorGetter; } });
  assert.equal(await motivo(p.then(() => trampa)), errorGetter);
  assert.deepEqual(await p.then(() => ({ then: 5 })), { then: 5 });

  // Etapa 4: catch y finally
  const rechazada = new P((_, rej) => rej(new Error("fallo")));
  assert.equal(await rechazada.catch((e) => e.message).then((m) => m.toUpperCase()), "FALLO");
  const argumentos = [];
  assert.equal(await p.finally((...args) => { argumentos.push(args.length); return "ignorado"; }), 1);
  assert.equal((await motivo(rechazada.finally(() => {}))).message, "fallo");
  assert.equal((await motivo(p.finally(() => { throw new Error("del finally"); }))).message, "del finally");
  const pasos = [];
  await p.finally(() => new P((res) => setTimeout(() => { pasos.push("limpieza"); res(); }, 5))).then(() => pasos.push("después"));
  assert.deepEqual(argumentos, [0]);
  assert.deepEqual(pasos, ["limpieza", "después"]);

  // Etapa 5: resolve, reject, all y race
  assert.equal(P.resolve(p), p, "resolve devuelve la misma promesa si ya es de la clase");
  assert.equal(await P.resolve(7), 7);
  assert.equal(await P.resolve({ then(r) { r("adoptado"); } }), "adoptado");
  assert.equal(await motivo(P.reject("motivo")), "motivo");
  const tras = (ms, valor) => new P((res) => setTimeout(() => res(valor), ms));
  assert.deepEqual(await P.all([tras(10, "lenta"), tras(1, "rápida"), 3, Promise.resolve(4)]), ["lenta", "rápida", 3, 4]);
  assert.deepEqual(await P.all([]), []);
  assert.deepEqual(await P.all(new Set([1, 2])), [1, 2]);
  assert.equal(await motivo(P.all([tras(10, "lenta"), P.reject("primero en fallar")])), "primero en fallar");
  assert.equal(await P.race([tras(10, "lenta"), tras(1, "rápida")]), "rápida");
  assert.equal(await motivo(P.race([tras(10, "lenta"), P.reject("error")])), "error");

  // Etapa 6: el mismo orden que la Promise nativa
  for (const [i, escenario] of escenarios.entries()) {
    assert.equal(await traza(P, escenario), await traza(Promise, escenario), `escenario ${i + 1}`);
  }
  return "todas las pruebas superadas";
}
```

## Etapa 1: estados y ejecutor

Una promesa empieza **pendiente** y se asienta una sola vez: **cumplida** con un valor o **rechazada** con un motivo. El constructor recibe un ejecutor y lo llama **en el acto, de forma síncrona**, pasándole dos funciones: `resolver` y `rechazar`. Las dos comparten una bandera: en cuanto se llama a una, las siguientes llamadas (a cualquiera de las dos) no hacen nada. Si el ejecutor lanza, la promesa se rechaza con lo lanzado, salvo que ya estuviera asentada.

Guarda el estado y el valor en campos privados (`#estado`, `#valor`): nadie de fuera debe poder cambiarlos, igual que los *internal slots* `[[PromiseState]]` y `[[PromiseResult]]` de la especificación. En esta etapa `resolver(x)` puede limitarse a cumplir con `x`; los *thenables* llegan en la etapa 3.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué la bandera es compartida y no un campo de la promesa?</summary>

Porque en la etapa 3 vas a necesitar **varias parejas** de funciones de resolución para la misma promesa: una para el ejecutor y otra cada vez que adoptes un *thenable*. Cada pareja tiene su propia bandera `usada`, capturada por las dos funciones en una *closure* (capítulo 6). La especificación hace lo mismo con `CreateResolvingFunctions`, que crea las dos funciones con un registro `[[AlreadyResolved]]` común. Si la bandera fuese el estado de la promesa, no podrías distinguir «ya me resolvieron con un *thenable* que aún no ha respondido» (la promesa sigue pendiente, pero no debe aceptar otro `resolver`) de «nadie me ha resuelto todavía».
</details>

## Etapa 2: `then` y las microtareas

`then(alCumplir, alRechazar)` devuelve **siempre una promesa nueva**, que se resuelve con lo que devuelva el manejador que toque, o se rechaza si ese manejador lanza. Si el manejador no es una función, el valor o el motivo **atraviesan** la promesa tal cual: así funciona `p.then(f).catch(g)`, donde el rechazo de `p` salta el `then` y llega al `catch`.

Los manejadores nunca se ejecutan dentro de `then`, ni siquiera si la promesa ya está asentada: van a una microtarea. Una promesa pendiente guarda las **reacciones** en una lista; cuando se asienta, encola una microtarea por cada reacción, en el orden en que se registraron. Si `then` se llama sobre una promesa ya asentada, la reacción se encola en el acto.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué no ejecutar el manejador directamente si la promesa ya está cumplida?</summary>

Porque entonces el mismo código se comportaría de forma distinta según la promesa estuviera asentada o no: a veces el manejador correría antes de la línea siguiente al `then`, y a veces después. Es lo que Isaac Z. Schlueter bautizó como «liberar a Zalgo»: APIs que son a veces síncronas y a veces asíncronas, fuente de bugs imposibles de reproducir. Promises/A+ lo prohíbe (regla 2.2.4: los manejadores se llaman con la pila de ejecución vacía) y ECMAScript lo garantiza con `HostEnqueuePromiseJob`. En tu clase, `queueMicrotask` hace de `HostEnqueuePromiseJob`: mete el trabajo en la misma cola de microtareas que usan las promesas nativas, y por eso el orden puede coincidir con el de ellas.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿qué guarda exactamente cada reacción?</summary>

Una función sin argumentos que, al ejecutarse, mira el estado de la promesa original, elige el manejador, lo llama con `#valor` y resuelve o rechaza la promesa *derivada*. Para eso necesita las funciones `resolver` y `rechazar` de la promesa derivada: créala con `new MiPromesa((resolver, rechazar) => { ... })` y define la reacción dentro de su ejecutor, que se ejecuta en el acto. Así la *closure* lo captura todo y la lista de reacciones solo guarda funciones.
</details>

## Etapa 3: el procedimiento de resolución

Aquí está el corazón de las promesas: qué hace `resolver(x)` según lo que sea `x`.

1. Si `x` es la propia promesa, se rechaza con `TypeError` (si no, esperaría a sí misma para siempre).
2. Si `x` no es un objeto ni una función, se cumple con `x`.
3. Si lo es, se lee `x.then` **una sola vez**. Si leerlo lanza (puede ser un *getter*), se rechaza con ese error.
4. Si `then` no es una función, se cumple con `x` (un objeto cualquiera con una propiedad `then: 5` es un valor normal).
5. Si es una función, `x` es un *thenable*: en una **microtarea**, se llama a `then` con `x` como `this` y con una pareja **nueva** de funciones de resolución. Si esa llamada lanza antes de que el *thenable* responda, se rechaza.

Así, una promesa resuelta con otra promesa (o con cualquier *thenable*) **adopta** su estado: se queda pendiente hasta que la otra se asiente y luego copia su resultado. Y como `then` devuelve lo que devuelve `resolver(manejador(valor))`, devolver una promesa desde un manejador encadena sin anidar.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué la llamada a <code>then</code> va en una microtarea, si Promises/A+ permite hacerla en el acto?</summary>

Promises/A+ solo exige que los manejadores se ejecuten con la pila vacía; no dice cuándo llamar al `then` del *thenable*. ECMAScript sí: `resolver` encola un `PromiseResolveThenableJob`, y es ese trabajo el que llama a `then` (capítulo 15). Lo hace para no ejecutar código ajeno (el `then` de un objeto cualquiera) en mitad de tu código síncrono. La consecuencia es la que viste en el capítulo 16: resolver con una promesa cuesta dos *ticks* más. El escenario 2 de la etapa 6 comprueba justo esto; si llamas a `then` en el acto, tu clase cumple Promises/A+ pero no da el orden de la nativa.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿por qué leer <code>x.then</code> una sola vez y llamarlo con <code>call</code>?</summary>

Porque `x.then` puede ser un *getter* que devuelva una función distinta cada vez, o que tenga efectos. La regla 2.3.3.1 de Promises/A+ pide guardarlo en una variable y usar siempre esa. Y `then.call(x, ...)` es necesario porque, al sacarlo a una variable, has perdido el `this` (capítulo 7): sin `call`, el `then` de una promesa de otra librería no sabría sobre qué objeto actuar.
</details>

## Etapa 4: `catch` y `finally`

`catch(f)` es `then(undefined, f)`, sin más. `finally(f)` es más sutil: `f` se llama **sin argumentos** cuando la promesa se asienta, y la cadena continúa con el valor o el motivo **originales**, como si `finally` no estuviera. Hay dos excepciones: si `f` lanza (o devuelve una promesa que se rechaza), ese error sustituye al resultado; y si `f` devuelve una promesa, la cadena **espera** a que termine antes de continuar. Es exactamente lo que esperas de un bloque `finally` en `try/catch` (capítulo 12): limpiar sin alterar lo que pasó.

<details class="ej" markdown="1">
<summary>Pista: ¿cómo espero a lo que devuelve <code>f</code> sin perder el valor original?</summary>

Con dos manejadores que convierten lo que devuelva `f` en una promesa (con `MiPromesa.resolve`, de la etapa 5) y, cuando esta se cumple, devuelven el valor guardado o vuelven a lanzar el motivo guardado. El valor original viaja en la *closure* del manejador. Así lo define la especificación (`thenFinally` y `catchFinally`), y por eso un `finally` cuesta varios *ticks* más que un `then`.
</details>

## Etapa 5: `resolve`, `reject`, `all` y `race`

`resolve(v)` devuelve `v` sin tocarlo si ya es una instancia de tu clase; si no, una promesa nueva resuelta con `v` (que pasará por el procedimiento de resolución y adoptará los *thenables*). `reject(m)` crea una promesa rechazada con `m`, sin adoptar nada.

`all(iterable)` acepta cualquier iterable (un `Set`, un generador), pasa cada elemento por `resolve` (así mezcla valores, promesas nativas y las tuyas), y se cumple con un *array* de resultados **en el orden de entrada**, no en el de llegada. Se rechaza en cuanto se rechace uno, y con un iterable vacío se cumple en el acto con `[]`. `race` se asienta como la primera que se asiente.

<details class="ej" markdown="1">
<summary>Pista: ¿cómo sé cuándo han terminado todas en <code>all</code>?</summary>

Con un contador de pendientes y un *array* de resultados del tamaño de la entrada; cada reacción escribe en su índice (capturado por la *closure* del bucle) y resta uno. Cuando llega a cero, resuelves. No uses `resultados.push`: el orden de llegada no es el de entrada. Y no necesitas comprobar si ya rechazaste: las funciones de resolución de la etapa 1 ignoran las llamadas tras la primera, así que los rechazos y cumplimientos posteriores no hacen nada.
</details>

## Etapa 6: el mismo orden que la nativa

Si has seguido las reglas de las etapas anteriores, esta etapa no requiere código nuevo: los tres escenarios de `pruebas.mjs` comparan el orden de tus *callbacks* con el de `Promise`. El primero comprueba que dos cadenas se intercalan *tick* a *tick* (`a1 b1 a2 b2`); el segundo, que resolver con otra promesa cuesta dos *ticks* más (`t1 t2 adoptada t3`); el tercero, que devolver un *thenable* desde un manejador añade un *tick*, y que `catch` sobre una promesa rechazada se encola igual que un `then`.

<details class="ej" markdown="1">
<summary>Pista: el escenario 2 falla y los demás no. ¿Dónde miro?</summary>

En el paso 5 del procedimiento de resolución. Si llamas a `then` del *thenable* en el acto, ahorras un *tick* y `adoptada` sale antes que `t2`. Si encolas también la reacción final con un `queueMicrotask` extra, la retrasas uno de más. Cuenta las microtareas a mano como en el capítulo 15: el trabajo que llama a `then`, la reacción de la promesa interna que llama a tu `resolver`, y la reacción de la externa que ejecuta el manejador.
</details>

## Para ir más allá

- **`allSettled`, `any` y `withResolvers`.** `any` necesita un `AggregateError` con todos los motivos (capítulo 12); `withResolvers` devuelve `{ promise, resolve, reject }` sacando las funciones del ejecutor.
- **Rechazos sin manejar.** Las nativas avisan (`unhandledRejection` en Node) si una promesa rechazada no tiene manejador al terminar el *tick*. Añade un aviso: marca la promesa cuando se registre un `alRechazar` y, en una tarea posterior (`setTimeout`), avisa si se rechazó sin marca.
- **Subclases y `Symbol.species`.** `class Temporizada extends MiPromesa` debería devolver `Temporizada` desde `then`. Usa `this.constructor` en lugar de `MiPromesa` y mira cómo lo resuelve la especificación con `SpeciesConstructor` (capítulo 11).
- **La batería oficial.** El repositorio `promises-aplus/promises-tests` tiene la batería de pruebas del estándar. Se ejecutan con `npx promises-aplus-tests adaptador.js`, donde el adaptador exporta `resolved`, `rejected` y `deferred`. Hazlo en una carpeta aparte, fuera de este repositorio.

## Solución

<details class="ej" markdown="1">
<summary>Ver una solución completa (intenta antes hacerlo tú)</summary>

```js
import { comprobar } from "./pruebas.mjs";

const PENDIENTE = "pendiente";
const CUMPLIDA = "cumplida";
const RECHAZADA = "rechazada";

class MiPromesa {
  #estado = PENDIENTE;
  #valor = undefined;
  #reacciones = [];

  constructor(ejecutor) {
    const { resolver, rechazar } = this.#funcionesDeResolucion();
    try {
      ejecutor(resolver, rechazar);
    } catch (error) {
      rechazar(error);
    }
  }

  #funcionesDeResolucion() {
    let usada = false;
    const resolver = (x) => {
      if (usada) return;
      usada = true;
      this.#resolver(x);
    };
    const rechazar = (motivo) => {
      if (usada) return;
      usada = true;
      this.#asentar(RECHAZADA, motivo);
    };
    return { resolver, rechazar };
  }

  #resolver(x) {
    if (x === this) {
      this.#asentar(RECHAZADA, new TypeError("una promesa no puede resolverse consigo misma"));
      return;
    }
    if (x === null || (typeof x !== "object" && typeof x !== "function")) {
      this.#asentar(CUMPLIDA, x);
      return;
    }
    let then;
    try {
      then = x.then;
    } catch (error) {
      this.#asentar(RECHAZADA, error);
      return;
    }
    if (typeof then !== "function") {
      this.#asentar(CUMPLIDA, x);
      return;
    }
    queueMicrotask(() => {
      const { resolver, rechazar } = this.#funcionesDeResolucion();
      try {
        then.call(x, resolver, rechazar);
      } catch (error) {
        rechazar(error);
      }
    });
  }

  #asentar(estado, valor) {
    this.#estado = estado;
    this.#valor = valor;
    for (const reaccion of this.#reacciones) queueMicrotask(reaccion);
    this.#reacciones = [];
  }

  then(alCumplir, alRechazar) {
    return new MiPromesa((resolver, rechazar) => {
      const reaccion = () => {
        const manejador = this.#estado === CUMPLIDA ? alCumplir : alRechazar;
        if (typeof manejador !== "function") {
          if (this.#estado === CUMPLIDA) resolver(this.#valor);
          else rechazar(this.#valor);
          return;
        }
        try {
          resolver(manejador(this.#valor));
        } catch (error) {
          rechazar(error);
        }
      };
      if (this.#estado === PENDIENTE) this.#reacciones.push(reaccion);
      else queueMicrotask(reaccion);
    });
  }

  catch(alRechazar) {
    return this.then(undefined, alRechazar);
  }

  finally(alTerminar) {
    if (typeof alTerminar !== "function") return this.then(alTerminar, alTerminar);
    return this.then(
      (valor) => MiPromesa.resolve(alTerminar()).then(() => valor),
      (motivo) => MiPromesa.resolve(alTerminar()).then(() => { throw motivo; }),
    );
  }

  static resolve(valor) {
    if (valor instanceof MiPromesa) return valor;
    return new MiPromesa((resolver) => resolver(valor));
  }

  static reject(motivo) {
    return new MiPromesa((_, rechazar) => rechazar(motivo));
  }

  static all(iterable) {
    return new MiPromesa((resolver, rechazar) => {
      const elementos = [...iterable];
      const resultados = new Array(elementos.length);
      let pendientes = elementos.length;
      if (pendientes === 0) resolver(resultados);
      elementos.forEach((elemento, i) => {
        MiPromesa.resolve(elemento).then((valor) => {
          resultados[i] = valor;
          if (--pendientes === 0) resolver(resultados);
        }, rechazar);
      });
    });
  }

  static race(iterable) {
    return new MiPromesa((resolver, rechazar) => {
      for (const elemento of iterable) MiPromesa.resolve(elemento).then(resolver, rechazar);
    });
  }
}

const resultado = await comprobar(MiPromesa);
console.log(resultado); // => todas las pruebas superadas
```

### Detalles que merece la pena mirar

- **Dos parejas de funciones de resolución con su propia bandera.** `#funcionesDeResolucion` crea `resolver` y `rechazar` con una bandera `usada` en su *closure*. Se llama una vez en el constructor y otra cada vez que se adopta un *thenable*. Es `CreateResolvingFunctions` de la especificación, y es lo que hace que el `travieso` de las pruebas (que llama a `r` dos veces, luego a `j` y luego lanza) solo cuente la primera.
- **`#asentar` es el único sitio que cambia el estado.** Al asentarse, encola las reacciones pendientes y vacía la lista para que el recolector (capítulo 5) libere los manejadores. Fíjate en que `resolver` con un *thenable* **no** asienta: deja la promesa pendiente, pero con la bandera puesta, hasta que el *thenable* responda.
- **El *thenable* se adopta en una microtarea**, que hace de `PromiseResolveThenableJob`. Ese `queueMicrotask` es la diferencia entre cumplir Promises/A+ y dar el mismo orden que ECMAScript.
- **`then` crea la promesa derivada y define la reacción dentro de su ejecutor**, que se ejecuta en el acto: la reacción captura el `resolver` y el `rechazar` de la derivada sin guardarlos en ningún campo.
- **`resolver(manejador(valor))`** es todo el encadenamiento: si el manejador devuelve un valor, la derivada se cumple; si devuelve una promesa, la adopta (etapa 3); si lanza, el `catch` la rechaza.
- **`all` no comprueba si ya rechazó**: las funciones de resolución ya ignoran todo lo que llegue después de la primera llamada.
- **Lo que no hace**: no avisa de rechazos sin manejar, no admite subclases y no es más rápida que la nativa. V8 implementa `Promise` con *builtins* propios (escritos en Torque y CodeStubAssembler) y atajos que tu clase no puede tener, como el que ahorra *ticks* a `await` (capítulo 16); por eso `await new MiPromesa(...)` cuesta un *tick* más que `await` sobre una nativa, que no necesita el envoltorio de `PromiseResolve`.
</details>
