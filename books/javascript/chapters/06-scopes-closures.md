# Ámbitos y *closures*

Cada vez que escribes un nombre en JavaScript, el motor tiene que decidir a qué variable se refiere. Casi siempre la respuesta es obvia, pero los casos que no lo son producen algunos de los bugs más conocidos del lenguaje: el bucle con `var` que imprime tres veces el mismo número, el `ReferenceError` de una variable que «sí está declarada», el *hook* de React que sigue viendo el estado de hace cinco renders.

Todos salen de las mismas tres ideas: el **ámbito léxico** (lo que ve una función se decide por dónde está escrita, no por quién la llama), los ***Environment Records*** de la especificación (donde viven las variables) y el campo **`[[Environment]]`** de cada función (que es, literalmente, una *closure*). En este capítulo vas a verlas en la especificación, luego en V8, y después aplicadas a `var`/`let`/`const`, a la zona muerta temporal y a los *hooks*.

## Ámbito léxico: dónde está escrita la función

JavaScript usa **ámbito léxico** (o estático): para saber qué variable es `x` dentro de una función, miras el texto del programa, de dentro afuera, hasta encontrar su declaración. Quién llame a la función no importa.

```js
const nivel = "módulo";

function crearLector() {
  const nivel = "crearLector";
  return () => nivel;
}

function llamarDesdeOtroSitio(fn) {
  const nivel = "llamador";
  return fn();
}

console.log(llamarDesdeOtroSitio(crearLector())); // => crearLector
```

La flecha está escrita dentro de `crearLector`, así que su `nivel` es el de `crearLector`, aunque la ejecute `llamarDesdeOtroSitio`, que tiene su propio `nivel`. Si JavaScript tuviera ámbito **dinámico** (como algunos *shells* o el Lisp antiguo), saldría `"llamador"`.

La excepción histórica es `this`, que se decide al llamar y no al escribir (capítulo 7). Por eso las funciones flecha, que toman `this` del entorno léxico, resolvieron tantos problemas: hacen que `this` se comporte como cualquier otra variable.

## *Environment Records*: dónde viven las variables

La especificación modela los ámbitos con ***Environment Records***: estructuras que asocian nombres (*bindings*) a valores. Cada uno tiene un campo **`[[OuterEnv]]`** que apunta al entorno que lo contiene, y así se forma una cadena que termina en el entorno global. Hay varios tipos:

- **Declarative Environment Record**: para bloques (`{ … }`), `catch`, y las variables `let`, `const` y `class`.
- **Function Environment Record**: un declarativo especial que se crea en cada llamada a una función; guarda sus parámetros y variables, y además `this` y `new.target`.
- **Module Environment Record**: el ámbito superior de cada módulo ESM, con los *bindings* importados (capítulo 10).
- **Global Environment Record**: una mezcla. Tiene una parte declarativa (para `let`/`const`/`class` de los *scripts*) y una parte de objeto, que es el propio `globalThis` (para `var` y las declaraciones de función).
- **Object Environment Record**: un entorno cuyas variables son las propiedades de un objeto. Lo usa la parte de objeto del global y también `with`, que no existe en modo estricto.

Resolver un nombre es la operación abstracta `ResolveBinding`: empieza en el entorno actual (el *running execution context*) y sigue `[[OuterEnv]]` hasta encontrar el *binding*. Si llega al final sin encontrarlo, leer lanza `ReferenceError`; al asignar, en modo estricto también es `ReferenceError` y fuera de él crea una global (el famoso error de la variable sin declarar).

La mezcla del entorno global explica una rareza que se ve en el navegador: un `var` de nivel superior en un *script* clásico se convierte en propiedad de `window`, pero un `let` no. En un módulo, ninguno de los dos, porque el nivel superior es un *Module Environment Record*. Con `node:vm` puedes ejecutar código como *script* y verlo:

```js
import vm from "node:vm";

vm.runInThisContext("var comoVar = 1; let comoLet = 2; function decl() {}");
console.log(globalThis.comoVar, globalThis.comoLet, typeof globalThis.decl); // => 1 undefined function
console.log(vm.runInThisContext("comoLet")); // => 2

var enModulo = 3;
console.log(globalThis.enModulo); // => undefined
```

`comoLet` existe en el ámbito global (otro *script* la ve), pero en la parte declarativa, no como propiedad de `globalThis`. Y `enModulo` es del módulo, aunque sea `var`.

## `[[Environment]]`: una *closure* es una función más su entorno

Aquí está la pieza clave. Cuando se **crea** un objeto función (al evaluar una declaración, una expresión o una flecha), la especificación guarda en su campo interno **`[[Environment]]`** el entorno donde se ha creado. Cuando más tarde se **llama** a la función, `NewFunctionEnvironment` crea su Function Environment Record con `[[OuterEnv]]` = ese `[[Environment]]` guardado.

Es decir: en JavaScript **todas las funciones son *closures***. Cada una lleva consigo un puntero al entorno donde nació, y ese entorno sigue vivo mientras la función lo esté (capítulo 5), aunque la llamada que lo creó haya terminado hace rato.

```js
function crearContador() {
  let cuenta = 0;
  return {
    incrementar: () => ++cuenta,
    leer: () => cuenta,
  };
}

const a = crearContador();
const b = crearContador();
a.incrementar();
a.incrementar();
b.incrementar();
console.log(a.leer(), b.leer()); // => 2 1
```

Dos detalles que conviene tener claros:

- **Cada llamada crea un entorno nuevo.** `a` y `b` tienen su propio `cuenta`, porque cada llamada a `crearContador` produjo un Function Environment Record distinto.
- **Las *closures* capturan variables, no valores.** `incrementar` y `leer` comparten el mismo `cuenta`; no tienen una copia cada una. Si la variable cambia después de crear la *closure*, la *closure* ve el cambio:

```js
let mensaje = "hola";
const leer = () => mensaje;
mensaje = "adiós";
console.log(leer()); // => adiós
```

Este es el patrón con el que se hacían «campos privados» antes de existir `#privados` (capítulo 8) y el que siguen usando muchas librerías: el estado vive en un entorno al que solo llegan las funciones que devuelves.

## `var`, `let` y `const`

Las tres declaran variables, pero en sitios distintos y con reglas distintas:

| | Ámbito | Antes de la declaración | Redeclarar | Reasignar |
|---|---|---|---|---|
| `var` | función (o módulo/global) | vale `undefined` | sí | sí |
| `let` | bloque | `ReferenceError` (TDZ) | no | sí |
| `const` | bloque | `ReferenceError` (TDZ) | no | no |

`var` ignora los bloques: un `var` dentro de un `if` o de un `for` pertenece a toda la función. `let` y `const` (ES2015) pertenecen al bloque `{ … }` más cercano, que tiene su propio Declarative Environment Record.

```js
function prueba() {
  if (true) {
    var conVar = "visible";
    let conLet = "solo en el bloque";
  }
  return [typeof conVar, typeof conLet];
}
console.log(prueba()); // => [ 'string', 'undefined' ]

const fijo = { n: 1 };
fijo.n = 2;
try {
  fijo = {};
} catch (error) {
  console.log(error.name); // => TypeError
}
console.log(fijo); // => { n: 2 }
```

`const` impide **reasignar la variable**, no modificar el objeto: el objeto sigue siendo mutable (para eso está `Object.freeze`, capítulo 4). Es la misma distinción que en Python entre nombre y objeto (capítulo 3 de *Python por dentro*).

En la práctica: `const` por defecto, `let` para reasignar y `var` solo en código heredado. Un `var` en código generado por IA suele delatar patrones de antes de 2015.

## *Hoisting* de verdad: la creación del entorno

El *hoisting* se suele explicar como «las declaraciones suben al principio». Es una metáfora útil pero falsa: nada se mueve. Lo que pasa de verdad es que **el entorno se crea con todas sus variables antes de ejecutar ninguna línea**.

Al entrar en una función (o en un módulo, o en un bloque), la especificación recorre el código en busca de declaraciones y crea sus *bindings* en el nuevo Environment Record (en las funciones, la operación es `FunctionDeclarationInstantiation`). Lo que cambia es **cómo se inicializa** cada uno:

- **`var`**: se crea **e inicializa a `undefined`**. Por eso leerlo antes de su línea da `undefined`.
- **Declaraciones de función** (`function f() {}`): se crean e inicializan **con la función ya construida**. Por eso puedes llamar a una función antes de su declaración.
- **`let`, `const` y `class`**: se crean **sin inicializar**. El *binding* existe, pero cualquier acceso lanza `ReferenceError` hasta que se ejecuta su declaración.

```js
console.log(temprano, typeof antes); // => undefined function
var temprano = "ya";
function antes() {}

try {
  console.log(tarde);
} catch (error) {
  console.log(error.name); // => ReferenceError
}
let tarde = "ya";
```

Las expresiones de función (`const f = function () {}`, `const f = () => {}`) siguen la regla de la variable a la que las asignas, no la de las declaraciones: con `const`, la función no existe hasta esa línea.

## La zona muerta temporal (TDZ)

El tramo entre el principio del ámbito y la línea que inicializa un `let`/`const`/`class` se llama **zona muerta temporal** (*temporal dead zone*, TDZ). Es «temporal» porque depende del momento de la ejecución, no del orden del texto: una función puede mencionar una variable declarada más abajo, siempre que no se **ejecute** antes de su inicialización.

```js
const saludar = () => `hola, ${nombre}`;

try {
  saludar();
} catch (error) {
  console.log(error.message); // => Cannot access 'nombre' before initialization
}

const nombre = "Ana";
console.log(saludar()); // => hola, Ana
```

Dos detalles que sorprenden:

- **`typeof` no te salva.** `typeof noDeclarada` da `"undefined"`, pero `typeof x` en la TDZ de `x` lanza `ReferenceError`. La variable existe; simplemente no se puede tocar.
- **La TDZ tapa la variable de fuera.** Si en un bloque declaras `let x`, todo el bloque usa *esa* `x`, también antes de la declaración. Leer `x` ahí no encuentra la `x` exterior: da `ReferenceError`.

```js
const x = "fuera";
{
  try {
    console.log(x);
  } catch (error) {
    console.log(error.name); // => ReferenceError
  }
  const x = "dentro";
}
```

¿Por qué existe la TDZ, si `var` se apañaba con `undefined`? Por `const`: una constante que valiera `undefined` primero y otra cosa después no sería constante. Y porque leer una variable antes de asignarla casi siempre es un bug, mejor que falle en voz alta.

En V8, la TDZ tiene un coste pequeño: el valor sin inicializar es un marcador especial (*the hole*) y, cuando el motor no puede demostrar que la variable ya está inicializada, cada lectura comprueba si vale *the hole*. Lo verás en el *bytecode* de la sección siguiente. Es la misma idea que el `LOAD_FAST_CHECK` de CPython y su `UnboundLocalError` (capítulo 10 de *Python por dentro*).

## *Closures* por dentro: los *Context* de V8

La especificación crea un Environment Record por llamada y por bloque, con todas sus variables. V8 no hace eso literalmente, porque sería caro: casi todas las variables locales mueren al terminar la llamada.

Lo que hace V8 es analizar cada función **al compilarla** (el análisis de ámbitos del *parser*, capítulo 2) y clasificar cada variable:

- Si **ninguna función interna la usa**, vive en un **registro** del marco de Ignition (en la pila) y desaparece al volver.
- Si **alguna función interna la captura**, va a un objeto **`Context`** del *heap*, que la función interna guarda como su `[[Environment]]`.

Con `--print-bytecode` lo ves. Esta función tiene una variable capturada (`cuenta`) y otra que no (`temporal`):

```js
function contador() {
  let cuenta = 0;
  let temporal = 10;
  temporal = temporal * 2;
  return () => ++cuenta;
}
const inc = contador();
console.log(inc(), inc()); // => 1 2
```

Este es su *bytecode* en Node 26, con `node --print-bytecode --print-bytecode-filter=contador` (recortado, sin direcciones):

```text
CreateFunctionContextWithCells [0], [1]
PushContext r1
LdaTheHole
StaCurrentContextSlot [2]
LdaZero
StaCurrentContextSlot [2]
LdaSmi [10]
Star0
MulSmi [2], FBV[0]
Star0
CreateClosure [1], FBV[0], #2
Return
```

`cuenta` va al *Context*: primero se guarda *the hole* (la TDZ) y luego `0` en la ranura 2 (`StaCurrentContextSlot`). `temporal`, en cambio, vive en el registro `r0` (`Star0`): ninguna *closure* la ve, así que no ocupa sitio en el *heap*. `CreateClosure` crea la flecha apuntando al *Context* actual. En Node 24 la primera instrucción se llama `CreateFunctionContext`: los nombres de *bytecode* cambian entre versiones, la idea no.

La consecuencia ya la viste en el capítulo 5: **todas las *closures* de un mismo ámbito comparten un único *Context***. Si dos funciones internas capturan variables distintas, las dos variables van al mismo *Context*, y cualquiera de las dos funciones lo mantiene vivo entero. Por eso una *closure* pequeña puede retener un objeto grande que solo usaba su vecina.

## El bucle con `var` y `setTimeout`

El bug más clásico de JavaScript:

```js
const conVar = [];
for (var i = 0; i < 3; i++) {
  conVar.push(() => i);
}
console.log(conVar.map((f) => f())); // => [ 3, 3, 3 ]

const conLet = [];
for (let j = 0; j < 3; j++) {
  conLet.push(() => j);
}
console.log(conLet.map((f) => f())); // => [ 0, 1, 2 ]
```

Con `var`, solo hay **una** variable `i`, de toda la función. Las tres flechas la capturan (capturan la variable, no el valor) y, cuando se ejecutan, el bucle ya ha terminado con `i === 3`. En la versión clásica, con `setTimeout(() => console.log(i), 0)` dentro del bucle, el efecto es el mismo: los temporizadores se ejecutan después del bucle (capítulo 14).

Con `let`, la especificación hace algo especial: `CreatePerIterationEnvironment` crea **un entorno nuevo en cada vuelta** del bucle y copia en él el valor actual de `j` antes de evaluar el incremento. Cada flecha captura la `j` de su vuelta. No es un truco del motor: está en la especificación de `for` precisamente para esto.

En código anterior a ES2015 verás la solución clásica: una IIFE por vuelta, `(function (i) { … })(i)`. Python tiene el mismo problema con las `lambda` en un bucle (el *late binding* del capítulo 10 de *Python por dentro*) y no tiene un `let` que lo resuelva: allí se usa el truco del argumento por defecto o `functools.partial`.

## Las *closures* obsoletas de React

Un componente de función de React es una función que se **vuelve a llamar** en cada render. Cada llamada crea un entorno nuevo, con su propio `count`, sus propios manejadores y sus propios efectos. Las funciones creadas en un render capturan las variables **de ese render**. Esto es una ventaja (cada render es una foto coherente) hasta que una función de un render viejo sigue viva y se ejecuta tarde: es una ***closure* obsoleta** (*stale closure*).

El caso típico:

```javascript
function Contador() {
  const [count, setCount] = useState(0);
  useEffect(() => {
    const id = setInterval(() => setCount(count + 1), 1000); // count del primer render
    return () => clearInterval(id);
  }, []); // el efecto solo se crea una vez
  return <p>{count}</p>;
}
```

El intervalo se crea en el primer render, con `count === 0`, y no se vuelve a crear porque la lista de dependencias está vacía. Cada segundo ejecuta `setCount(0 + 1)`: el contador se queda en 1 para siempre. Puedes reproducir el mecanismo sin React, con una simulación mínima de `useState`:

```js
let estado = 0;
const setCount = (siguiente) => {
  estado = typeof siguiente === "function" ? siguiente(estado) : siguiente;
};

function render() {
  const count = estado;
  return {
    obsoleto: () => setCount(count + 1),
    funcional: () => setCount((c) => c + 1),
  };
}

const primerRender = render();
primerRender.obsoleto();
primerRender.obsoleto();
primerRender.obsoleto();
console.log(estado); // => 1

estado = 0;
primerRender.funcional();
primerRender.funcional();
primerRender.funcional();
console.log(estado); // => 3
```

`obsoleto` capturó el `count` del primer render, que siempre vale 0. `funcional` no lee ninguna variable capturada: pide el valor actual a quien lo guarda. Las soluciones en React son exactamente esas:

- **Actualización funcional**: `setCount((c) => c + 1)`, que no depende del valor capturado.
- **Declarar bien las dependencias** del efecto (`[count]`), para que se vuelva a crear con el valor nuevo. La regla `react-hooks/exhaustive-deps` de ESLint existe para detectar este bug, y es la primera que conviene mirar cuando una IA genera un *hook*.
- **Un `useRef`** cuando necesitas leer siempre el último valor sin recrear el efecto: un objeto mutable que todos los renders comparten, de modo que la *closure* captura la referencia y lee `ref.current` al ejecutarse.

Este es también el problema que resuelven las librerías de *signals* (capítulo 13): en vez de capturar valores, las funciones leen el valor actual en el momento de ejecutarse.

## Comparación con Python

Los dos lenguajes tienen ámbito léxico y *closures* que capturan variables, no valores. La diferencia principal está en **cómo se decide que una variable es local**:

- En **Python**, la **asignación** crea la variable local (capítulo 10 de *Python por dentro*): si una función asigna `x` en cualquier parte, `x` es local en toda la función. Para modificar la variable de una función exterior necesitas `nonlocal`, y para la del módulo, `global`.
- En **JavaScript**, la **declaración** (`let`, `const`, `var`, `function`) crea la variable. Una asignación sin declaración busca por la cadena de entornos y modifica la variable que encuentre. Por eso no hace falta `nonlocal`: `++cuenta` dentro de la flecha de `crearContador` ya modifica la de fuera.

```js
function exterior() {
  let total = 0;
  function sumar(n) {
    total += n; // sin declarar: es la de exterior
  }
  sumar(2);
  sumar(3);
  return total;
}
console.log(exterior()); // => 5
```

El equivalente en Python fallaría con `UnboundLocalError` sin el `nonlocal total`. La contrapartida en JavaScript: si te olvidas del `let` en una variable nueva, en vez de crear una local estarás modificando una de fuera (o, en modo no estricto, creando una global). Otras diferencias: Python no tiene ámbito de bloque (un `if` o un `for` no crean ámbito, solo las funciones, clases y comprensiones), y las celdas de CPython (`cell`, `__closure__`) son, por variable, lo que el *Context* de V8 es por ámbito.

## Resumen

- JavaScript tiene **ámbito léxico**: una función ve las variables del sitio donde está escrita, no de quien la llama (salvo `this`, capítulo 7).
- La especificación guarda las variables en ***Environment Records*** encadenados por `[[OuterEnv]]`: declarativos (bloques), de función, de módulo y el global (mitad objeto, mitad declarativo).
- Cada función guarda en **`[[Environment]]`** el entorno donde se creó: todas las funciones son *closures*, y capturan variables, no valores.
- `var` es de función e inicializa a `undefined`; `let` y `const` son de bloque y empiezan sin inicializar. `const` impide reasignar, no mutar.
- El *hoisting* es la **creación del entorno** antes de ejecutar: `var` a `undefined`, las funciones ya construidas, `let`/`const`/`class` en la **TDZ** hasta su línea.
- **Detalle de V8**: solo las variables capturadas van a un ***Context*** del *heap*; las demás viven en registros. Todas las *closures* de un ámbito comparten el mismo *Context*.
- En un `for` con `let`, cada vuelta tiene su propio entorno (`CreatePerIterationEnvironment`); con `var`, hay una sola variable.
- Las ***closures* obsoletas** de React son funciones de un render viejo que leen sus variables; se evitan con actualizaciones funcionales, dependencias correctas o `useRef`.
- En Python la asignación crea la local y hace falta `nonlocal`; en JavaScript la crea la declaración.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Qué imprime este código y por qué? <code>let x = 1; function f() { console.log(x); let x = 2; } f();</code></summary>

Lanza `ReferenceError` (*Cannot access 'x' before initialization*), no imprime `1`. Al entrar en `f`, su entorno se crea con un *binding* `x` sin inicializar, porque `let x = 2` está en el cuerpo de `f`. `console.log(x)` resuelve `x` en ese entorno (el más cercano), lo encuentra en la TDZ y falla. La `x` de fuera queda tapada desde el principio de la función, no desde la línea del `let`.

```js
let x = 1;
function f() {
  console.log(x);
  let x = 2;
}
try {
  f();
} catch (error) {
  console.log(error.name); // => ReferenceError
}
```
</details>

<details class="ej" markdown="1">
<summary>2. Escribe <code>limitarLlamadas(fn, max)</code>, que devuelva una función que llama a <code>fn</code> como mucho <code>max</code> veces y después devuelve el último resultado.</summary>

El estado (cuántas llamadas van y el último resultado) vive en el entorno de `limitarLlamadas`, al que solo llega la función devuelta. Cada llamada a `limitarLlamadas` crea un entorno nuevo, así que dos funciones limitadas no se pisan.

```js
function limitarLlamadas(fn, max) {
  let llamadas = 0;
  let ultimo;
  return (...args) => {
    if (llamadas < max) {
      llamadas++;
      ultimo = fn(...args);
    }
    return ultimo;
  };
}

const iniciar = limitarLlamadas((n) => `conexión ${n}`, 1);
console.log(iniciar(1), iniciar(2)); // => conexión 1 conexión 1
const doble = limitarLlamadas((n) => n * 2, 2);
console.log([1, 2, 3].map((n) => doble(n))); // => [ 2, 4, 4 ]
```

Con `max = 1` es el `once` de muchas librerías: útil para inicializar algo una sola vez, como un cliente de base de datos.
</details>

<details class="ej" markdown="1">
<summary>3. Una IA genera este <em>hook</em> para guardar un borrador cada 5 segundos, pero siempre guarda el texto vacío. ¿Por qué y cómo lo arreglas?</summary>

```javascript
function useAutoguardado(texto) {
  useEffect(() => {
    const id = setInterval(() => guardarBorrador(texto), 5000);
    return () => clearInterval(id);
  }, []);
}
```

Es una *closure* obsoleta. El efecto se crea una sola vez (dependencias vacías), en el primer render, cuando `texto` era `""`. La flecha del intervalo captura **ese** `texto`, y los renders siguientes, con su propio `texto`, crean entornos nuevos que el intervalo nunca ve.

Añadir `[texto]` a las dependencias lo corrige, pero reinicia el intervalo en cada pulsación de tecla, así que el guardado podría no llegar nunca mientras el usuario escribe. Lo adecuado aquí es un `useRef`: el intervalo captura la referencia (un objeto que no cambia entre renders) y lee su valor actual al ejecutarse.

```javascript
function useAutoguardado(texto) {
  const ultimo = useRef(texto);
  useEffect(() => {
    ultimo.current = texto; // tras cada render, el valor más reciente
  });

  useEffect(() => {
    const id = setInterval(() => guardarBorrador(ultimo.current), 5000);
    return () => clearInterval(id);
  }, []);
}
```

La lección general: cuando una función vive más que el render que la creó (temporizadores, suscripciones, *callbacks* de WebSocket), pregúntate qué variables captura y de qué render son.
</details>
