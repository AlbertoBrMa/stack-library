# Errores

En JavaScript puedes lanzar un número o `undefined` sin que el lenguaje se queje, envolver un `setTimeout` en un `try` y que el error se escape igual, u olvidar un `await` y que Node tire el proceso minutos después. Gestionar errores es saber **dónde** puede salir uno y **quién** está ahí para recogerlo.

Verás qué es un error para la especificación, la jerarquía nativa, la pila (que no es estándar), los errores propios y encadenados, la semántica exacta de `finally`, los errores asíncronos y `using`, el equivalente del `with` de Python (capítulo 15 de *Python por dentro*).

## Puedes lanzar cualquier cosa

`throw expresión` acepta **cualquier valor**. No crea un error: produce un *completion record* de tipo `throw` (más abajo verás qué es) con lo que hayas lanzado, y el motor deshace la pila hasta un `catch` que lo recibe tal cual.

```js
function lanzar(valor) {
  try {
    throw valor;
  } catch (capturado) {
    return capturado;
  }
}

console.log(lanzar(42)); // => 42
console.log(lanzar("algo falló")); // => algo falló
console.log(lanzar(undefined)); // => undefined
console.log(lanzar("texto").stack); // => undefined
console.log(lanzar(new Error("de verdad")).stack.startsWith("Error: de verdad")); // => true
```

Lanzar algo que no sea un `Error` es legal, pero casi siempre es un error de diseño:

- **No hay pila**. La traza la captura el constructor de `Error`, no `throw`. Con `throw "texto"` no sabrás de dónde vino.
- **Quien captura no sabe qué tiene**: `e.message.includes(…)` puede lanzar un `TypeError` dentro del propio `catch`. Por eso TypeScript tipa la variable del `catch` como `unknown`.

**Lanza siempre instancias de `Error`** y, en el `catch`, no des por hecho que lo que llega lo sea. Para comprobarlo, `instanceof Error` falla con errores de otro reino (*realm*: un `iframe`, el módulo `vm`, capítulo 8), que tiene su propio `Error.prototype`. ES2026 añadió `Error.isError`, que mira el slot interno `[[ErrorData]]` de los errores de verdad:

```js
import vm from "node:vm";

const ajeno = vm.runInNewContext("new TypeError('de otro realm')");
const impostor = Object.create(Error.prototype);

console.log(ajeno instanceof Error); // => false
console.log(Error.isError(ajeno)); // => true
console.log(impostor instanceof Error); // => true
console.log(Error.isError(impostor)); // => false
```

`Error.isError` está en Node 24 y 26 y en Chrome desde la 134; es lo que deberían usar las librerías de *logging*.

## La jerarquía de errores nativos

La especificación define `Error` y siete constructores derivados que lanza el propio motor:

| Constructor | Cuándo lo lanza el motor |
|---|---|
| `TypeError` | operación sobre un valor del tipo equivocado: `null.x`, llamar a algo que no es función, asignar a una constante |
| `ReferenceError` | leer una variable que no existe o que está en la TDZ (capítulo 6) |
| `RangeError` | valor fuera de rango: `new Array(-1)`, `(1).toFixed(200)`, desbordar la pila |
| `SyntaxError` | código mal formado (en `eval`, `new Function`, `JSON.parse`, imports que no existen) |
| `URIError` | `decodeURIComponent("%")` |
| `EvalError` | ya no lo lanza nada; se conserva por compatibilidad |
| `AggregateError` | varios errores a la vez (`Promise.any`) |

A ellos se suma `SuppressedError`, que llega con `using` (lo verás al final del capítulo), y los *hosts* añaden los suyos: el navegador tiene `DOMException` (con `name` como `"AbortError"` o `"NotFoundError"`), y Node 26 añade además `QuotaExceededError`, que Node 24 no tiene.

Node añade la propiedad **`code`**: un código estable (`ERR_MODULE_NOT_FOUND`, `ENOENT`, `ECONNREFUSED`) que no cambia aunque cambie el mensaje. Compara por `code`, nunca por `message`: los mensajes de V8 cambian entre versiones (capítulo 10). Una propuesta del TC39 en fase 2 quiere estandarizarla.

## La pila: `stack` no es estándar

`error.stack` es lo más útil de un error y **no está en la especificación**. Cada motor tiene su formato (V8 escribe `    at función (fichero:línea:columna)`; SpiderMonkey y JavaScriptCore, `función@fichero:línea:columna`). Hay una propuesta en fase 3, *Error Stack Accessor*, que solo estandariza que exista un *getter* y *setter* `stack`, no su formato.

En V8, la pila se captura **al construir** el error, no al lanzarlo, y se formatea la primera vez que se lee `stack`. V8 tiene además una API propia:

- `Error.stackTraceLimit`: cuántos marcos se capturan (10 por defecto).
- `Error.captureStackTrace(objeto, funcion?)`: añade `stack` a cualquier objeto y, si le pasas una función, omite esa función y los marcos por encima: la auxiliar que crea errores no aparece en la traza.
- `Error.prepareStackTrace(error, marcos)`: un gancho para formatear la pila con objetos `CallSite`; lo usan paquetes como `source-map-support` (capítulo 23).

```js
Error.stackTraceLimit = 1;
const corta = new Error("corta").stack.split("\n");
console.log(corta.length); // => 2
Error.stackTraceLimit = 10;

function fallar(mensaje) {
  const error = new Error(mensaje);
  Error.captureStackTrace(error, fallar);
  return error;
}

function validarEdad(edad) {
  if (edad < 0) throw fallar("edad negativa");
}

try {
  validarEdad(-1);
} catch (error) {
  const primerMarco = error.stack.split("\n")[1];
  console.log(primerMarco.includes("validarEdad")); // => true
  console.log(error.stack.includes("at fallar")); // => false
}
```

`Error.captureStackTrace` nació en V8, pero Firefox (desde la 138) y Safari (desde la 17.2) también lo implementan; está en fase 2 del TC39. `prepareStackTrace` es exclusivo de V8.

**Crear** un `Error` cuesta bastante más que crear un objeto, porque recorre la pila. Para resultados esperados (una validación fallida en un bucle de miles de elementos), devuelve un valor; reserva las excepciones para lo excepcional.

## Errores propios con clases

Una subclase de `Error` (capítulo 8 para `extends` con *built-ins*) te da un tipo que puedes distinguir con `instanceof` y campos con información estructurada:

```js
class HttpError extends Error {
  constructor(status, mensaje, opciones) {
    super(mensaje, opciones);
    this.name = "HttpError";
    this.status = status;
  }
}

class NoEncontrado extends HttpError {
  constructor(recurso, opciones) {
    super(404, `${recurso} no existe`, opciones);
    this.name = "NoEncontrado";
  }
}

const error = new NoEncontrado("usuario 7");
console.log(error instanceof NoEncontrado && error instanceof HttpError); // => true
console.log(String(error)); // => NoEncontrado: usuario 7 no existe
console.log(error.status); // => 404
console.log(error.stack.split("\n")[0]); // => NoEncontrado: usuario 7 no existe
console.log(JSON.stringify(error)); // => {"name":"NoEncontrado","status":404}
```

Tres detalles:

- **Asigna `name`**. Sin él, la primera línea de la pila y `String(error)` dirían `Error: …`. La primera línea de `stack` se calcula la primera vez que se lee, así que asignar `name` en el constructor basta.
- **Pasa `opciones` a `super`**: es donde viaja `cause` (siguiente sección).
- **`JSON.stringify` pierde el mensaje y la pila**, porque `message` y `stack` son propiedades propias **no enumerables**; solo salen las que tú añadiste. Es un bug clásico de APIs que devuelven `{ "error": {} }` o de *logs* vacíos. Serializa a mano (`{ name, message, status }`) o usa un serializador de errores. `structuredClone` sí conserva el tipo, `message` y `cause`, pero no tus propiedades extra.

En una API, lanza errores de dominio desde la lógica y tradúcelos a HTTP en un manejador central, como los *exception handlers* de FastAPI.

## `cause` y `AggregateError`: encadenar y agrupar

Cuando capturas un error de bajo nivel y lanzas otro con más contexto, perder el original hace imposible depurar. Desde ES2022, todos los constructores de error aceptan `{ cause }`:

```js
function leerConfig(texto) {
  try {
    return JSON.parse(texto);
  } catch (error) {
    throw new Error("configuración inválida", { cause: error });
  }
}

try {
  leerConfig("{ puerto: 8000 }");
} catch (error) {
  console.log(error.message); // => configuración inválida
  console.log(error.cause.name); // => SyntaxError
  console.log(Object.hasOwn(new Error("sin causa"), "cause")); // => false
}
```

Es el `raise ConfigError(...) from e` de Python. `cause` solo existe si la pasas, puede ser cualquier valor y Node la imprime anidada con `[cause]`. Encadena en cada capa que añade contexto, no en todas.

`AggregateError` agrupa varios errores en uno, en la propiedad `errors`. Lo lanza `Promise.any` cuando todas las promesas fallan (capítulo 15), y es la herramienta natural para validaciones que acumulan problemas:

```js
const resultado = await Promise.any([Promise.reject(new Error("réplica 1")), Promise.reject(new Error("réplica 2"))]).catch((error) => error);

console.log(resultado.name); // => AggregateError
console.log(resultado.errors.map((e) => e.message)); // => [ 'réplica 1', 'réplica 2' ]

const validacion = new AggregateError([new RangeError("edad"), new TypeError("email")], "datos inválidos");
console.log(validacion.message); // => datos inválidos
console.log(validacion.errors.length); // => 2
```

Se parece a `ExceptionGroup` de Python, pero sin `except*`: no hay sintaxis para capturar solo algunos de los errores agrupados; recorres `errors` a mano.

## `try`, `catch`, `finally` y los *completion records*

En la especificación, cada sentencia termina con un **completion record**: un registro con un tipo (`normal`, `return`, `throw`, `break` o `continue`) y un valor. `return x` produce un *completion* de tipo `return` que sube por los bloques hasta la función; `throw`, uno de tipo `throw` que sube hasta un `catch`.

La regla de `try…finally` en la especificación es corta: se ejecuta el bloque `try` (y el `catch`, si lo hay) y se guarda su *completion*; luego se ejecuta el `finally`. **Si el `finally` termina de forma normal, se devuelve el *completion* guardado; si termina de forma abrupta (`return`, `throw`, `break`), ese gana y el guardado se descarta.**

```js
function retornoGana() {
  try {
    return "try";
  } finally {
    return "finally";
  }
}

function errorTragado() {
  try {
    throw new Error("se pierde");
  } finally {
    return "sin rastro del error";
  }
}

function finallyNormal() {
  const pasos = [];
  try {
    pasos.push("try");
    return pasos;
  } finally {
    pasos.push("finally");
  }
}

console.log(retornoGana()); // => finally
console.log(errorTragado()); // => sin rastro del error
console.log(finallyNormal()); // => [ 'try', 'finally' ]
```

El segundo caso es peligroso: un `return` (o un `break`) en el `finally` **se traga la excepción** sin dejar rastro. El tercero muestra otro detalle: el valor de `return` se evalúa **antes** del `finally`; como `pasos` es un objeto, la mutación posterior se ve, pero si devolvieras un número y lo cambiaras en el `finally`, el resultado sería el valor original.

Python ha llegado a la misma conclusión: desde la 3.14, un `return` dentro de un `finally` da un `SyntaxWarning` (PEP 765). JavaScript no avisa, pero ESLint tiene la regla `no-unsafe-finally`, activada en la configuración recomendada.

Dos comodidades más del `catch`:

- **Sin variable** (ES2019): `catch { … }` cuando no necesitas el error.
- **Con desestructuración**: `catch ({ name, message })`. Cuidado: si lo lanzado fuera `null` o `undefined`, la desestructuración misma lanzaría un `TypeError` dentro del `catch`.

## Errores asíncronos

`try`/`catch` solo captura lo que ocurre **mientras se ejecuta su bloque**, en la misma pila. Un *callback* que se ejecuta después, desde el bucle de eventos (capítulo 14), tiene otra pila:

```js
const capturados = [];
process.on("uncaughtException", (error) => capturados.push(`global: ${error.message}`));

try {
  setTimeout(() => {
    throw new Error("en el callback");
  }, 0);
} catch {
  capturados.push("try local");
}

setTimeout(() => {
  console.log(capturados); // => [ 'global: en el callback' ]
}, 10);
```

El `try` terminó hace mucho cuando el *callback* lanza. Sin el manejador de `uncaughtException`, Node imprimiría el error y terminaría con código 1. Por eso las APIs de *callbacks* de Node usan el convenio *error-first* (`(error, resultado) => …`): el error se **pasa** como argumento, no se lanza.

Las promesas resolvieron esto: un error dentro de un `then` o de una función `async` **rechaza la promesa**, y el rechazo viaja por la cadena hasta un `.catch` o hasta un `await` dentro de un `try`. El `try`/`catch` vuelve a funcionar con código asíncrono porque `await` reanuda la función dentro de su bloque `try` (capítulo 16).

### Promesas rechazadas que nadie espera

¿Y si una promesa se rechaza y nadie la maneja? La especificación lo deja en manos del *host* con la operación `HostPromiseRejectionTracker`, que avisa cuando se rechaza una promesa sin manejadores y cuando más tarde se le añade uno.

- En el **navegador**, se dispara el evento `unhandledrejection` en `window` (y `rejectionhandled` si se maneja tarde). La página sigue funcionando; el error sale en la consola.
- En **Node**, desde la versión 15 el modo por defecto es `--unhandled-rejections=throw`: emite el evento `unhandledRejection` del proceso y, si nadie lo escucha, lo trata como una excepción no capturada y **termina el proceso con código 1**.

```js
import { spawnSync } from "node:child_process";

const hijo = spawnSync(process.execPath, ["-e", "Promise.reject(new Error('nadie me espera'))"], {
  encoding: "utf8",
});
console.log(hijo.status); // => 1
console.log(hijo.stderr.includes("Error: nadie me espera")); // => true

const conNumero = spawnSync(process.execPath, ["-e", "Promise.reject(42)"], { encoding: "utf8" });
console.log(conNumero.stderr.includes("UnhandledPromiseRejection")); // => true
```

Fíjate en el segundo caso: al rechazar con algo que no es un `Error`, Node tiene que inventarse un `UnhandledPromiseRejection` que no dice de dónde vino. Otra razón para rechazar siempre con errores.

«Sin manejar» significa sin manejar **cuando se vacía la cola de microtareas**. Si añades el `catch` más tarde, Node ya ha avisado:

```js
const eventos = [];
process.on("unhandledRejection", (motivo) => eventos.push(`sin manejar: ${motivo.message}`));
process.on("rejectionHandled", () => eventos.push("manejada tarde"));

const promesa = Promise.reject(new Error("pronto"));
await new Promise((resolve) => setTimeout(resolve, 10));
promesa.catch(() => eventos.push("catch"));
await new Promise((resolve) => setTimeout(resolve, 10));

console.log(eventos); // => [ 'sin manejar: pronto', 'catch', 'manejada tarde' ]
```

En un servidor, el manejador de `unhandledRejection` debe **anotar el error y terminar** de forma ordenada, no tragárselo. Las causas típicas, también en código generado por IA: una llamada `async` sin `await` y `array.forEach(async (x) => …)`, que ignora las promesas del *callback* (capítulo 15). En React, una función `async` que falla dentro de un `useEffect` acaba como `unhandledrejection`: los *error boundaries* solo ven errores lanzados al renderizar.

## `using`: gestión explícita de recursos

Abres una conexión, un fichero o un *lock*, y tienes que cerrarlo pase lo que pase. Con `try`/`finally`, cada recurso añade un nivel de anidamiento, y si el cierre falla, tapa el error original. Python lo resolvió con `with`; JavaScript, con **`using`**.

Una declaración `using x = valor` es como un `const`, con una promesa añadida: cuando el bloque termina (normalmente, con `return` o con una excepción), se llama a `x[Symbol.dispose]()`. Si hay varios, se liberan en **orden inverso** a su declaración, como una pila. `await using` hace lo mismo con `Symbol.asyncDispose` y espera a que termine.

```js
function recurso(nombre, registro, fallaAlCerrar = false) {
  return {
    [Symbol.dispose]() {
      registro.push(`cierra ${nombre}`);
      if (fallaAlCerrar) throw new Error(`fallo al cerrar ${nombre}`);
    },
  };
}

const registro = [];
try {
  using conexion = recurso("conexión", registro);
  using fichero = recurso("fichero", registro, true);
  registro.push("trabajo");
  throw new Error("fallo en el trabajo");
} catch (error) {
  console.log(registro); // => [ 'trabajo', 'cierra fichero', 'cierra conexión' ]
  console.log(error.name); // => SuppressedError
  console.log(error.error.message); // => fallo al cerrar fichero
  console.log(error.suppressed.message); // => fallo en el trabajo
}
```

Cuando el cierre falla mientras ya había un error, ninguno se pierde: se lanza un **`SuppressedError`** cuyo `error` es el nuevo y cuyo `suppressed` es el que había antes. `using x = null` (o `undefined`) es válido y no hace nada, útil para recursos opcionales; cualquier otro valor sin `Symbol.dispose` lanza `TypeError` en la declaración.

Para un número variable de recursos, o para integrar APIs que no conocen `Symbol.dispose`, existe **`DisposableStack`** (y `AsyncDisposableStack`), el equivalente de `contextlib.ExitStack`:

```js
const orden = [];
{
  using pila = new DisposableStack();
  pila.defer(() => orden.push("borra el temporal"));
  const conexion = pila.adopt({ id: 7 }, (c) => orden.push(`cierra conexión ${c.id}`));
  pila.use({ [Symbol.dispose]: () => orden.push("suelta el lock") });
  orden.push(`trabaja con ${conexion.id}`);
}
console.log(orden.join(" → ")); // => trabaja con 7 → suelta el lock → cierra conexión 7 → borra el temporal

const pasos = [];
{
  await using tarea = {
    async [Symbol.asyncDispose]() {
      await new Promise((resolve) => setTimeout(resolve, 5));
      pasos.push("cerrada");
    },
  };
  pasos.push("dentro");
}
console.log(pasos); // => [ 'dentro', 'cerrada' ]
```

`defer` registra una función, `adopt` un valor con su función de cierre, `use` algo que ya es *disposable*, y `move()` lo transfiere todo a otra pila (útil en un constructor: si algo falla a mitad, se libera lo ya abierto; si no, la mueves al objeto).

Node ya implementa estos símbolos en varias APIs: los `FileHandle` de `fs/promises` tienen `Symbol.asyncDispose` (`await using f = await open(ruta)`) y los temporizadores de `setTimeout`, `Symbol.dispose`.

Sobre el estado: la tabla de propuestas terminadas del TC39 asigna la gestión explícita de recursos a **ES2027**, no a ES2026. Aun así, ya funciona sin opciones en Node 24 y 26 (Chrome desde la 134) y en Firefox desde la 141; para navegadores, comprueba el soporte o deja que el transpilador la convierta (capítulo 23). Una diferencia con Python: `__exit__` recibe la excepción y puede suprimirla; `Symbol.dispose` no recibe nada y no puede suprimir errores.

## Comparación con Python

| Python (*Python por dentro*, capítulo 15) | JavaScript |
|---|---|
| `raise` solo admite excepciones | `throw` admite cualquier valor |
| `BaseException` / `Exception` | no hay separación: todo hereda de `Error` (o no hereda de nada) |
| `except TipoError as e` | un solo `catch`; filtras con `instanceof` o `code` dentro |
| `raise X from e` | `new X(mensaje, { cause: e })` |
| `ExceptionGroup`, `except*` | `AggregateError`, sin sintaxis especial |
| `e.__traceback__` (estándar) | `e.stack` (no estándar, cadena de texto) |
| `with` y `__enter__`/`__exit__` | `using` y `Symbol.dispose` (sin entrada ni supresión) |
| `contextlib.ExitStack` | `DisposableStack` |

La diferencia que más se nota en el código es el `catch` único: no puedes escribir varios `catch` por tipo, así que el patrón es capturar, comprobar y **relanzar** lo que no sabes manejar:

```js
class NoEncontrado extends Error {}

function buscar(id) {
  if (id === 0) throw new TypeError("id inválido");
  throw new NoEncontrado(`no existe ${id}`);
}

function buscarOpcional(id) {
  try {
    return buscar(id);
  } catch (error) {
    if (error instanceof NoEncontrado) return null;
    throw error;
  }
}

console.log(buscarOpcional(5)); // => null
try {
  buscarOpcional(0);
} catch (error) {
  console.log(error.name); // => TypeError
}
```

Olvidar el `throw error` final es el equivalente a un `except:` a secas en Python: un error de programación (aquí, el `TypeError`) desaparece convertido en un `null` silencioso.

## Resumen

- `throw` lanza cualquier valor, pero solo los `Error` tienen pila: lanza siempre errores y no asumas el tipo en el `catch`. `Error.isError` (ES2026) reconoce errores de otros reinos.
- El motor lanza `TypeError`, `ReferenceError`, `RangeError`, `SyntaxError`, `URIError`; `AggregateError` y `SuppressedError` agrupan. En Node, compara por `error.code`.
- `stack` no es estándar; en V8 se captura al construir el error y se controla con `stackTraceLimit`, `captureStackTrace` y `prepareStackTrace`.
- En tus subclases, asigna `name` y pasa las opciones a `super`; `{ cause }` encadena como `raise … from`. `JSON.stringify(error)` pierde `message` y `stack`.
- Si `finally` termina con `return`, `throw` o `break`, sustituye al *completion* del `try` y puede tragarse una excepción.
- `try` no captura errores de *callbacks* posteriores. En Node, una promesa rechazada sin manejar termina el proceso con código 1.
- `using`/`await using` liberan en orden inverso al salir del bloque; `SuppressedError` conserva los dos errores; `DisposableStack` gestiona recursos variables. Es ES2027, pero ya funciona en Node 24 y 26.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Qué devuelve <code>f()</code> y por qué? La función tiene un <code>try</code> con <code>return 1</code>, un <code>catch</code> vacío y un <code>finally</code> con <code>x = 2</code>, donde <code>x</code> es la variable devuelta.</summary>

```js
function f() {
  let x = 1;
  try {
    return x;
  } catch {
    // nada
  } finally {
    x = 2;
  }
}

console.log(f()); // => 1
```

Devuelve `1`. La expresión del `return` se evalúa **antes** del `finally`: el `try` termina con un *completion record* `{ tipo: return, valor: 1 }`. El `finally` cambia la variable pero termina de forma normal, así que se devuelve el *completion* guardado. Si `x` fuera un objeto mutado en el `finally`, verías la mutación (se guarda la referencia); con un `return` propio en el `finally`, ganaría ese.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe <code>conTimeout(promesa, ms)</code> que rechace con un error propio <code>TiempoAgotado</code> (con la duración en una propiedad y la causa si la hay) y que no deje temporizadores vivos al terminar.</summary>

```js
class TiempoAgotado extends Error {
  constructor(ms, opciones) {
    super(`tiempo agotado tras ${ms} ms`, opciones);
    this.name = "TiempoAgotado";
    this.ms = ms;
  }
}

async function conTimeout(promesa, ms) {
  using pila = new DisposableStack();
  const limite = new Promise((_, rechazar) => {
    const temporizador = setTimeout(() => rechazar(new TiempoAgotado(ms)), ms);
    pila.defer(() => clearTimeout(temporizador));
  });
  return await Promise.race([promesa, limite]);
}

const lenta = new Promise((resolve) => setTimeout(() => resolve("tarde"), 50));
try {
  await conTimeout(lenta, 10);
} catch (error) {
  console.log(error instanceof TiempoAgotado, error.ms); // => true 10
}

const valor = await conTimeout(Promise.resolve("a tiempo"), 10);
console.log(valor); // => a tiempo
```

`Promise.race` se queda con la primera que termine. El `using` garantiza que el temporizador se cancela al salir, gane quien gane: sin eso, un límite de 30 segundos mantendría vivo el proceso 30 segundos aunque la promesa terminara al instante. El `return await` es necesario: sin él, la función saldría del bloque (y liberaría la pila) antes de que la carrera terminara. Esto no cancela el trabajo de la promesa lenta; para eso está `AbortSignal` (capítulo 16).
</details>

<details class="ej" markdown="1">
<summary>3. En un servicio Node, alguien ha añadido <code>process.on("unhandledRejection", () =&gt; {})</code> «porque se caía el servidor». ¿Qué problema esconde y qué harías en su lugar?</summary>

El manejador vacío convierte cada rechazo sin manejar en un error **silencioso**. La causa sigue ahí (una función `async` que nadie espera, un `forEach(async …)`, un `.then()` sin `.catch()`) y el programa continúa en un estado que nadie ha comprobado: una transacción a medias, una conexión sin devolver al *pool*, una respuesta que nunca se envió.

En su lugar:

1. **Encontrar la promesa huérfana**. Si el motivo es un `Error` (otra razón para rechazar siempre con errores), registrar `motivo.stack` en el manejador señala dónde nació. Arreglarlo con `await` dentro de un `try`, o con `.catch()` si de verdad es «dispara y olvida».
2. **Dejar un manejador que registre y termine**: anotar el error con su pila y su `cause` y salir con código 1 tras cerrar lo que se pueda. El orquestador (Docker, Kubernetes, systemd) reinicia el proceso limpio.
3. **Prevenirlo en revisión**: la regla `@typescript-eslint/no-floating-promises` detecta promesas que nadie espera, que es justo el error que más se repite en código generado por IA.
</details>
