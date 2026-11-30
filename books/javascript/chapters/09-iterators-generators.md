# Iteradores y generadores

`for…of` recorre un *array*, una cadena, un `Map`, un `Set`, los resultados de una consulta o una secuencia infinita con la misma sintaxis. `[...x]`, `Array.from(x)`, `new Set(x)`, `Promise.all(x)` y `const [a, b] = x` también aceptan todos esos tipos. No es casualidad ni una lista de casos especiales: todos hablan un mismo **protocolo**, un contrato de dos métodos que cualquier objeto puede cumplir. Y los generadores son la forma cómoda de cumplirlo: funciones que se pausan en cada `yield` y se reanudan cuando alguien pide el siguiente valor.

La idea es la del capítulo 14 de *Python por dentro*, con otra forma de señalar el final. Verás el protocolo según la especificación, quién lo usa y cuándo cierra los iteradores, cómo convierte V8 un generador en una máquina de estados, los *iterator helpers* para trabajar de forma perezosa y la versión asíncrona con `for await`.

## El protocolo de iteración

Son dos papeles distintos:

- Un **iterable** es un objeto con un método `[Symbol.iterator]()` que devuelve un iterador. Los *arrays*, las cadenas, `Map`, `Set`, los *typed arrays* y `arguments` lo son.
- Un **iterador** es el objeto que hace el recorrido. Tiene un método `next()` que devuelve un **objeto resultado** `{ value, done }`. Mientras `done` es `false`, `value` es el siguiente elemento; cuando es `true`, se acabó. Opcionalmente tiene `return()` (para cerrarlo antes de tiempo) y `throw()`.

`Symbol.iterator` es un *well-known symbol* (capítulo 11): una clave que no puede chocar con ninguna propiedad normal. Un iterador escrito a mano:

```js
class CuentaAtras {
  constructor(desde) {
    this.desde = desde;
  }
  [Symbol.iterator]() {
    let actual = this.desde;
    return {
      next() {
        if (actual <= 0) return { value: undefined, done: true };
        return { value: actual--, done: false };
      },
    };
  }
}

const cuenta = new CuentaAtras(3);
console.log([...cuenta]); // => [ 3, 2, 1 ]
console.log([...cuenta]); // => [ 3, 2, 1 ]

const it = cuenta[Symbol.iterator]();
console.log(it.next(), it.next()); // => { value: 3, done: false } { value: 2, done: false }
```

Como cada llamada a `[Symbol.iterator]()` crea un iterador nuevo con su propio `actual`, `CuentaAtras` se puede recorrer tantas veces como quieras. El iterador, en cambio, se gasta.

La diferencia de diseño con Python está en **cómo se señala el final**. En Python, `__next__` devuelve el valor y lanza `StopIteration` al terminar; en JavaScript, `next()` nunca lanza para terminar: devuelve `{ done: true }`. Así el final puede llevar un valor (`{ value: 42, done: true }`), que es lo que devuelve el `return` de un generador. Crear un objeto resultado por elemento parece caro, pero en código optimizado V8 puede evitarlos cuando demuestra que nadie los ve (análisis de escape): detalle de implementación, la especificación siempre habla de objetos resultado.

## Quién usa el protocolo

La especificación define una operación abstracta, `GetIterator`, y la usan todas estas construcciones:

- `for (const x of iterable)`.
- La propagación en *arrays* y llamadas: `[...it]`, `f(...it)`. (La propagación de objetos, `{ ...obj }`, **no** usa el protocolo: copia propiedades propias enumerables.)
- La desestructuración de *arrays*: `const [a, , c] = it`.
- `Array.from`, `new Map(it)`, `new Set(it)`, `Object.fromEntries`, `Promise.all` y compañía.
- `yield*` dentro de un generador.

```js
const texto = "añ😀";
const precios = new Map([["café", 1.2], ["té", 1.5]]);

console.log(texto.length, [...texto]); // => 4 [ 'a', 'ñ', '😀' ]
console.log([...precios.keys()], Array.from(precios.values(), (p) => p * 2)); // => [ 'café', 'té' ] [ 2.4, 3 ]
console.log(Object.fromEntries(precios)); // => { 'café': 1.2, 'té': 1.5 }

const [primero, ...resto] = new Set(["x", "y", "z"]);
console.log(primero, resto); // => x [ 'y', 'z' ]
```

`length` cuenta unidades UTF-16 (el emoji ocupa dos, capítulo 20), pero el iterador de las cadenas recorre ***code points***: `[...texto]` no parte el emoji.

Los **objetos normales no son iterables**: `for (const x of { a: 1 })` lanza `TypeError: ... is not iterable`. Para recorrer un objeto, conviértelo antes con `Object.keys`, `Object.values` u `Object.entries`, que devuelven *arrays*. No lo confundas con `for…in`, que recorre claves enumerables, **incluidas las heredadas** (capítulo 8).

## Cerrar un iterador: `return()`

Si sales de un `for…of` con `break`, el iterador puede tener algo abierto: un fichero, un cursor, una conexión. Por eso la especificación define `IteratorClose`: cuando una construcción deja de consumir un iterador **sin agotarlo** (por `break`, `return`, una excepción o una desestructuración que no necesita más elementos), llama a su método `return()`, si lo tiene.

```js
function recursoConRegistro(registro) {
  let n = 0;
  return {
    [Symbol.iterator]() {
      return this;
    },
    next() {
      n += 1;
      return { value: n, done: false };
    },
    return() {
      registro.push(`cerrado tras ${n}`);
      return { value: undefined, done: true };
    },
  };
}

const registro = [];
for (const x of recursoConRegistro(registro)) {
  if (x === 2) break;
}
const [a, b, c] = recursoConRegistro(registro);
try {
  for (const x of recursoConRegistro(registro)) {
    throw new Error("fallo");
  }
} catch {
  registro.push("error capturado");
}

console.log(registro.join(" | ")); // => cerrado tras 2 | cerrado tras 3 | cerrado tras 1 | error capturado
```

El iterador es infinito, pero el `break`, la desestructuración y la excepción llaman a `return()`. Si el iterador se agota por sí solo (`done: true`), `return()` **no** se llama: ya no queda nada que cerrar.

El iterador devuelve `this` en `[Symbol.iterator]()`: es a la vez iterable e iterador, como los del lenguaje.

## Generadores: funciones que se pausan

Escribir iteradores a mano obliga a guardar el estado a mano. Una **función generadora** (`function*`) lo hace por ti. Llamarla **no ejecuta su cuerpo**: devuelve un **objeto generador**, que es un iterador. Cada `next()` ejecuta el cuerpo hasta el siguiente `yield`, entrega el valor y **suspende** la función ahí, con sus variables locales intactas.

```js
const pasos = [];
function* cuentaAtras(desde) {
  pasos.push("empieza");
  while (desde > 0) {
    yield desde;
    desde -= 1;
  }
  pasos.push("termina");
  return "despegue";
}

const gen = cuentaAtras(2);
console.log(pasos); // => []
console.log(gen.next(), pasos); // => { value: 2, done: false } [ 'empieza' ]
console.log(gen.next()); // => { value: 1, done: false }
console.log(gen.next(), pasos); // => { value: 'despegue', done: true } [ 'empieza', 'termina' ]
console.log(gen.next()); // => { value: undefined, done: true }
console.log([...cuentaAtras(3)]); // => [ 3, 2, 1 ]
```

El valor del `return` llega en el objeto resultado con `done: true`, pero `for…of`, la propagación y la desestructuración lo **ignoran**: solo les interesan los valores con `done: false`. Igual que en Python, donde `for` no ve el valor de `StopIteration`.

Como todo iterador, un generador **solo se recorre una vez**: un segundo `[...gen]` da `[]` sin ningún error, el mismo bug silencioso que en Python. Si necesitas recorrer varias veces, guarda la función generadora y crea un generador nuevo cada vez.

## Cómo congela V8 una función

Para la especificación, un generador es un objeto con un estado (`[[GeneratorState]]`: *suspended-start*, *suspended-yield*, *executing* o *completed*) y un **contexto de ejecución** guardado. Cómo se guarda es cosa del motor.

En V8, Ignition compila la función generadora como una **máquina de estados**. Cada `yield` es un `SuspendGenerator` que **copia los registros vivos** al objeto generador (en el *heap*) y vuelve; cada `next()` entra de nuevo, salta al punto de reanudación (`SwitchOnGeneratorState`), restaura los registros (`ResumeGenerator`) y mira el **modo de reanudación** (`next`, `return` o `throw`) para seguir, devolver o lanzar. Salida de `node --print-bytecode --print-bytecode-filter=pasos` con Node 26 para `function* pasos() { const a = yield 1; return a; }`, recortada:

```text
@    0 : SwitchOnGeneratorState r0, [0:20], [2] { 0: @20, 1: @53 }
@   10 : InvokeIntrinsic [_CreateJSGeneratorObject], r2-r3
@   15 : SuspendGenerator r0, r0-r1, [0]
@   20 : ResumeGenerator r0, r0-r1
@   39 : LdaSmi [1]
@   44 : InvokeIntrinsic [_CreateIterResultObject], r2-r3
@   48 : SuspendGenerator r0, r0-r1, [1]
@   53 : ResumeGenerator r0, r0-r1
@   58 : InvokeIntrinsic [_GeneratorGetResumeMode], r0-r0
@   62 : SwitchOnSmiNoFeedback [4:10], [2], [0] { 0: @72, 1: @69 }
@   72 : Mov r2, r1
@   77 : Return
```

Hay dos puntos de suspensión: uno inicial (estado 0, tras crear el objeto: por eso llamar a la función no ejecuta el cuerpo) y el del `yield` (estado 1). El bytecode cambia entre versiones de V8 (capítulo 2); el esquema, no.

Compara con CPython (capítulo 14 de *Python por dentro*): allí el generador guarda su **marco** entero, que ya vivía en el *heap*. En V8 los marcos viven en la pila de la máquina, así que suspender significa copiar lo necesario fuera y reanudar significa copiarlo de vuelta.

## `next(valor)`, `return()` y `throw()`

Un generador es un canal en **dos** sentidos. El argumento de `next(valor)` se convierte en el resultado de la expresión `yield` en la que estaba parado el generador. El argumento del primer `next` **se descarta**, porque no hay ningún `yield` esperando (Python lanza `TypeError` si no es `None`).

```js
function* mediaMovil() {
  let total = 0;
  let n = 0;
  let valor = yield;
  while (valor !== undefined) {
    total += valor;
    n += 1;
    valor = yield total / n;
  }
  return n;
}

const media = mediaMovil();
media.next("se descarta");
console.log(media.next(10).value, media.next(20).value); // => 10 15
console.log(media.next()); // => { value: 2, done: true }
```

`return(v)` reanuda el generador como si en el `yield` hubiera un `return v`: se ejecutan los `finally` y termina (es lo que llama `IteratorClose`). `throw(error)` lanza el error en el `yield`; si el generador lo captura, puede seguir:

```js
const registro = [];
function* conRecurso() {
  registro.push("abre");
  try {
    while (true) {
      try {
        yield "dato";
      } catch (error) {
        registro.push(`recupera: ${error.message}`);
      }
    }
  } finally {
    registro.push("cierra");
  }
}

const recurso = conRecurso();
recurso.next();
console.log(recurso.throw(new Error("dato corrupto"))); // => { value: 'dato', done: false }
console.log(recurso.return("fin")); // => { value: 'fin', done: true }

for (const dato of conRecurso()) break;
console.log(registro); // => [ 'abre', 'recupera: dato corrupto', 'cierra', 'abre', 'cierra' ]
```

El `for…of` con `break` cierra el segundo generador y ejecuta su `finally`: la limpieza está **garantizada** si el consumidor usa el protocolo. Pero un generador simplemente olvidado a medias **no** ejecuta su `finally`: el recolector lo liberará sin ejecutar nada (capítulo 5). CPython sí llama a `close()` al destruirlo, gracias al conteo de referencias.

## `yield*`: delegar en otro iterable

`yield* iterable` entrega los valores de otro iterable y **reenvía** `next(valor)`, `throw` y `return` al iterador interno; como expresión, vale lo que este devolvió con `return`. Es el `yield from` de Python:

```js
function* subtarea() {
  yield "paso 1";
  return "resultado";
}
function* tarea() {
  const r = yield* subtarea();
  yield `la subtarea devolvió ${r}`;
}

function* recorre(nodo) {
  yield nodo.nombre;
  for (const hijo of nodo.hijos ?? []) {
    yield* recorre(hijo);
  }
}
const arbol = { nombre: "src", hijos: [{ nombre: "lib", hijos: [{ nombre: "x.js" }] }, { nombre: "main.js" }] };

console.log([...tarea()]); // => [ 'paso 1', 'la subtarea devolvió resultado' ]
console.log([...recorre(arbol)]); // => [ 'src', 'lib', 'x.js', 'main.js' ]
```

Cada nivel de recursión añade un generador intermedio por el que pasa cada valor: con árboles muy profundos, una pila explícita es más rápida. Y esta pareja (`next(valor)` para inyectar resultados y `yield*` para delegar) basta para escribir corrutinas: librerías como `co` reanudaban generadores que hacían `yield promesa` con el resultado. Así funciona `async`/`await` por dentro (capítulo 16).

## Iteradores perezosos y los *iterator helpers*

Un generador puede describir secuencias infinitas sin ocupar memoria por ellas, pero para filtrar o transformar un iterador había que escribir otro generador o convertirlo en *array* (perdiendo la pereza). ES2025 añadió los ***iterator helpers***: métodos en `Iterator.prototype`, del que heredan todos los iteradores del lenguaje (generadores incluidos).

- **Perezosos**, devuelven otro iterador: `map`, `filter`, `take`, `drop`, `flatMap`.
- **Consumidores**, recorren y devuelven un resultado: `toArray`, `reduce`, `forEach`, `some`, `every`, `find`.
- **`Iterator.from(x)`** envuelve un iterable o un iterador «a mano» para que tenga esos métodos.

Los tienes en Node 24 y en Node 26, y en las versiones actuales de Chrome, Firefox y Safari.

```js
const log = [];
function* naturales() {
  let n = 0;
  while (true) {
    log.push(n);
    yield n++;
  }
}

const cuadradosImpares = naturales()
  .filter((n) => n % 2 === 1)
  .map((n) => n * n)
  .take(3);

console.log(log); // => []
console.log(cuadradosImpares.toArray()); // => [ 1, 9, 25 ]
console.log(log); // => [ 0, 1, 2, 3, 4, 5 ]
console.log(naturales().drop(10).find((n) => n % 7 === 0)); // => 14
```

Hasta `toArray()` no se ejecuta nada, y entonces se piden solo los seis primeros naturales: `take(3)` deja de pedir en cuanto tiene tres, y además **cierra** el iterador de debajo (llama a su `return()`). Con métodos de *array* sería imposible: habría que materializar una secuencia infinita.

Frente a `arr.filter(f).map(g)`, que crea un *array* intermedio, `arr.values().filter(f).map(g).toArray()` pasa cada elemento por toda la cadena sin intermedios. Para *arrays* pequeños da igual; para datos grandes o infinitos, los *helpers* son la herramienta. Los *callbacks* reciben un contador como segundo argumento.

```js
const conIndice = ["a", "b", "c"].values().map((x, i) => `${i}:${x}`);
const aMano = { i: 0, next() { return this.i < 2 ? { value: this.i++, done: false } : { done: true, value: undefined }; } };

console.log(conIndice.toArray()); // => [ '0:a', '1:b', '2:c' ]
console.log(Iterator.from(aMano).map((x) => x * 10).toArray()); // => [ 0, 10 ]
```

**Lo nuevo de ES2026.** `Iterator.concat(...iterables)` (*Iterator Sequencing*) encadena iterables de forma perezosa. Existe en Node 26, pero **no** en Node 24:

```javascript
// Node 26 o superior
const todos = Iterator.concat([1, 2], new Set([3]), ["a"].values());
console.log(todos.toArray());
```

```text
[ 1, 2, 3, 'a' ]
```

`Iterator.concat` no acepta cadenas sueltas (lanza `TypeError`). La tabla de propuestas terminadas de TC39 ya incluye para ES2027 `Iterator.zip` (*Joint Iteration*) y la división en trozos (*Iterator Chunking*), pero en mis pruebas ni Node 24 ni Node 26 los implementan todavía. Hasta entonces, un generador de cinco líneas los sustituye (ejercicio 2).

## Iteradores y generadores asíncronos

Para datos que llegan con espera (páginas de una API, filas de un cursor, mensajes de un *socket*), el **protocolo asíncrono** es el mismo con dos cambios: el método se llama `[Symbol.asyncIterator]()` y `next()` devuelve una **promesa** de objeto resultado. Se consume con `for await (const x of fuente)`.

Un **generador asíncrono** (`async function*`) puede hacer `await` entre `yield` y `yield`. El caso típico es ocultar una paginación:

```js
const paginas = { 1: ["a", "b"], 2: ["c", "d"], 3: ["e"] };
const pedidas = [];

async function pidePagina(n) {
  pedidas.push(n);
  await new Promise((resolve) => setTimeout(resolve, 1));
  return { items: paginas[n] ?? [], hayMas: n < 3 };
}

async function* todosLosItems() {
  let pagina = 1;
  while (true) {
    const respuesta = await pidePagina(pagina);
    yield* respuesta.items;
    if (!respuesta.hayMas) return;
    pagina += 1;
  }
}

const primeros = [];
for await (const item of todosLosItems()) {
  primeros.push(item);
  if (primeros.length === 3) break;
}
console.log(primeros, pedidas); // => [ 'a', 'b', 'c' ] [ 1, 2 ]

const todos = await Array.fromAsync(todosLosItems());
console.log(todos); // => [ 'a', 'b', 'c', 'd', 'e' ]
```

Quien recorre no sabe nada de páginas, y el primer bucle solo pide dos: el `break` cierra el generador. `Array.fromAsync` (ES2026, disponible en Node 24 y 26) es el `Array.from` asíncrono: recorre con `for await` y junta los valores.

Tres detalles del mecanismo:

- `for await` también acepta iterables **síncronos** y espera cada valor. Sobre un *array* de promesas ya lanzadas es peligroso: si una posterior se rechaza mientras esperas a una anterior, es un rechazo sin capturar, y Node termina el proceso (capítulo 12). Usa `Promise.all`.
- Un generador asíncrono tiene una **cola**: tres `next()` sin esperar se atienden en orden, uno detrás de otro.
- Los *helpers* asíncronos (`asyncIterator.map(...)`) **no** existen todavía: la propuesta *Async Iterator Helpers* está en fase 2 en TC39 (noviembre de 2026). Los *helpers* de este capítulo son solo síncronos.

En Node son iterables asíncronos los *streams*, `readline` y `ReadableStream` (lo verás en el libro previsto *Node.js por dentro*).

## Comparación con Python

| | Python | JavaScript |
|---|---|---|
| Siguiente valor | `next(it)` → `__next__` | `it.next()` → `{ value, done }` |
| Fin | excepción `StopIteration` | `done: true` |
| Valor de retorno | `StopIteration.value` | `value` con `done: true` |
| Enviar un valor | `gen.send(v)` (el primero, `None`) | `gen.next(v)` (el primero se descarta) |
| Cerrar | `gen.close()` → `GeneratorExit` | `gen.return(v)` → ejecuta `finally` |
| Delegar | `yield from` | `yield*` |
| Herramientas perezosas | `itertools` | *iterator helpers* (ES2025) |
| Asíncrono | `async for`, `__anext__`, `aclose` | `for await`, `Symbol.asyncIterator`, `return` |
| Limpieza de un generador olvidado | al destruirse (conteo de referencias, CPython) | ninguna garantía |

JavaScript no tiene expresiones generadoras: lo más parecido a `(x * 2 for x in datos)` es `datos.values().map((x) => x * 2)`.

## Resumen

- Un **iterable** tiene `[Symbol.iterator]()`; un **iterador** tiene `next()` y devuelve `{ value, done }`. Opcionalmente, `return()` y `throw()`.
- Si una construcción deja un iterador sin agotar (`break`, excepción, desestructuración parcial), llama a su `return()`: así se cierran los recursos.
- Llamar a una función generadora no ejecuta nada; cada `next()` avanza hasta el siguiente `yield`. Un generador se recorre una sola vez.
- `next(v)` hace que el `yield` valga `v` (el primero se descarta); `return(v)` termina ejecutando los `finally`; `throw(e)` lanza en el `yield`. `yield*` delega y reenvía todo.
- Los *iterator helpers* (ES2025, en Node 24 y 26) son perezosos y cierran el iterador de debajo. `Iterator.concat` es ES2026 y solo está en Node 26.
- `for await` consume iterables asíncronos; los generadores asíncronos son ideales para paginar. `Array.fromAsync` es ES2026. Los *helpers* asíncronos aún no existen.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué la segunda línea imprime un <code>finally</code> que nadie ha pedido, y por qué la tercera no recibe nada?</summary>

```js
const eventos = [];
function* tres() {
  try {
    yield 1;
    yield 2;
    yield 3;
  } finally {
    eventos.push("finally");
  }
}

const g = tres();
const [a] = g;
console.log(a, eventos); // => 1 [ 'finally' ]
console.log([...g]); // => []
```

`const [a] = g` usa el protocolo: pide un valor y, como no necesita más y el generador no se ha agotado, llama a `IteratorClose`, es decir, a `g.return()`. El generador estaba parado en `yield 1`, dentro del `try`, así que `return()` ejecuta el `finally` y lo deja en estado *completed*. Por eso `[...g]` no recibe nada: está cerrado, no solo «avanzado». Para tomar el primero y seguir, usa `g.next()` o `const [primero, ...resto] = g`.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe un generador <code>lotes(iterable, n)</code> que agrupe en <em>arrays</em> de <code>n</code> elementos (como <code>batched</code> de Python), y úsalo con un iterable infinito.</summary>

Hasta que llegue *Iterator Chunking*, un generador lo resuelve. Hay que acumular en un *array*, entregarlo al llegar a `n`, y no olvidar el último lote incompleto:

```js
function* lotes(iterable, n) {
  if (!Number.isInteger(n) || n < 1) throw new RangeError("n debe ser un entero positivo");
  let lote = [];
  for (const x of iterable) {
    lote.push(x);
    if (lote.length === n) {
      yield lote;
      lote = [];
    }
  }
  if (lote.length > 0) yield lote;
}

function* naturales() {
  let n = 1;
  while (true) yield n++;
}

console.log([...lotes([1, 2, 3, 4, 5, 6, 7], 3)]); // => [ [ 1, 2, 3 ], [ 4, 5, 6 ], [ 7 ] ]
console.log(Iterator.from(lotes(naturales(), 2)).take(2).toArray()); // => [ [ 1, 2 ], [ 3, 4 ] ]
```

Se crea un *array* nuevo por lote (en vez de vaciar el anterior) porque quien lo recibe podría guardarlo. Con un iterable infinito funciona porque todo es perezoso: `take(2)` deja de pedir y cierra `lotes`, que a su vez está dentro de un `for…of`, así que el cierre se propaga y también se cierra `naturales()`. Ojo: la validación de `n` no se ejecuta al llamar a `lotes(...)`, sino en el primer `next()`.
</details>

<details class="ej" markdown="1">
<summary>3. Un exportador lee filas de un cursor con un generador asíncrono. Comprueba que, si el consumidor se para a mitad, el cursor se cierra, y explica qué fallaría con un iterador hecho a mano sin <code>return()</code>.</summary>

Es el patrón de exportar una tabla grande con un cursor de servidor de PostgreSQL. El `finally` cierra el cursor; el consumidor corta con `break`:

```js
const registro = [];

function abreCursor(total) {
  let leidas = 0;
  registro.push("cursor abierto");
  return {
    async siguiente() {
      await new Promise((resolve) => setTimeout(resolve, 1));
      return leidas < total ? { id: ++leidas } : null;
    },
    async cierra() {
      registro.push(`cursor cerrado tras ${leidas} filas`);
    },
  };
}

async function* filas(total) {
  const cursor = abreCursor(total);
  try {
    let fila;
    while ((fila = await cursor.siguiente()) !== null) {
      yield fila;
    }
  } finally {
    await cursor.cierra();
  }
}

const exportadas = [];
for await (const fila of filas(1_000_000)) {
  exportadas.push(fila.id);
  if (exportadas.length === 3) break;
}
console.log(exportadas, registro); // => [ 1, 2, 3 ] [ 'cursor abierto', 'cursor cerrado tras 3 filas' ]
```

El `break` hace que `for await` llame a `return()` del generador y **espere** su promesa; el generador se reanuda en el `yield` como si hubiera un `return` y ejecuta el `finally`. Sin eso, el cursor seguiría abierto en el servidor mientras viva la conexión, que con un *pool* (capítulo 21 de *Bases de datos relacionales por dentro*) puede ser mucho tiempo.

Con un objeto hecho a mano que solo tuviera `next()`, el `break` no tendría a quién avisar: la especificación solo llama a `return()` **si existe**. Al revisar código (tuyo o generado), busca iteradores a mano que abran recursos sin definir `return()` y generadores que los abran fuera de un `try…finally`. Y recuerda que un generador olvidado a medias nunca ejecuta su `finally`.
</details>
