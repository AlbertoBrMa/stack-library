# `this` y las funciones

En Python, `self` es un parámetro normal que escribes tú: lo ves en la firma y sabes de dónde sale. En JavaScript, `this` es un parámetro **implícito** cuyo valor no depende de dónde escribiste la función, sino de **cómo la llamas**. La misma función recibe un `this` distinto según la invoques como `obj.metodo()`, como `metodo()`, con `new` o pasándola a `setTimeout`, y de ahí sale una familia entera de bugs.

Al terminar sabrás decir qué `this` recibe cualquier llamada, con las cuatro reglas de la especificación y su prioridad. Y entenderás qué son las funciones por dentro: objetos con dos métodos internos (`[[Call]]` y `[[Construct]]`) que explican por qué unas admiten `new` y otras no, y con unos parámetros que tienen más mecánica de la que parece.

## `this` es un parámetro que decide quien llama

La forma más útil de pensar en `this` es como **un argumento más**, el argumento cero, que no se escribe entre los paréntesis sino delante del punto. En la especificación ECMAScript, cuando evalúas `obj.saluda()`, la expresión `obj.saluda` no produce directamente la función: produce un **Reference Record**, una estructura interna que recuerda dos cosas, la *base* (`obj`) y el nombre de la propiedad (`"saluda"`). Al hacer la llamada, el algoritmo `EvaluateCall` mira esa referencia: si es una propiedad de un objeto, usa la base como valor de `this`. Si la referencia se ha perdido por el camino, no hay base, y `this` es `undefined`.

```js
const usuario = {
  nombre: "Ana",
  saluda() {
    return `hola, soy ${this?.nombre}`;
  },
};

console.log(usuario.saluda()); // => hola, soy Ana
const suelta = usuario.saluda;
console.log(suelta()); // => hola, soy undefined
console.log(suelta === usuario.saluda); // => true
```

Es **la misma función**: nada la «liga» al objeto. Lo que cambia es la expresión de la llamada. `usuario.saluda()` lleva base; `suelta()` no.

En el bytecode de V8 se ve igual: el receptor llega en un registro especial, `<this>`, que el motor trata como un parámetro más (un método sin parámetros declara `Parameter count 1`).

## Regla 1: la llamada simple

Cuando llamas a una función sin base (`f()`), la especificación pasa `undefined` como `this`. Qué pasa después depende del **modo** de la función (capítulo 1):

- En **modo estricto**, `this` se queda en `undefined`.
- En **modo no estricto** (*sloppy*), un `this` `undefined` o `null` se sustituye por el objeto global (`globalThis`: `window` en el navegador, `global` en Node), y un primitivo se envuelve en su objeto (*wrapper*, capítulo 3).

Los módulos ESM y los cuerpos de `class` son **siempre** estrictos, así que en código moderno casi siempre verás `undefined`. Para ver el modo antiguo en un módulo hay que salir de él: `new Function` crea funciones no estrictas aunque la llames desde un módulo.

```js
function estricta() {
  return this;
}
const antigua = new Function("return this;");
const tipoAntiguo = new Function("return typeof this;");

console.log(estricta()); // => undefined
console.log(antigua() === globalThis); // => true
console.log(estricta.call(5)); // => 5
console.log(tipoAntiguo.call(5)); // => object
```

El nivel superior de un módulo ESM tiene `this === undefined`, mientras que en un *script* clásico del navegador vale `window` y en un fichero CommonJS de Node vale `module.exports` (capítulo 10).

## Regla 2: la llamada como método

Si la expresión que llamas es un acceso a propiedad (`obj.m()`, `obj["m"]()`, `obj?.m()`), `this` es el objeto que hay a la izquierda del último punto. No importa dónde se definió la función ni en qué objeto vive: importa la base en el momento de la llamada.

```js
function describe() {
  return this?.tipo;
}
const coche = { tipo: "coche", describe };
const moto = { tipo: "moto", describe };
const garaje = { vehiculo: moto };

console.log(coche.describe()); // => coche
console.log(garaje.vehiculo.describe()); // => moto
console.log((coche.describe)()); // => coche
console.log((0, coche.describe)()); // => undefined
```

Los paréntesis `(coche.describe)()` **no** pierden la referencia. En cambio, `(0, coche.describe)` usa el operador coma, que evalúa la referencia y devuelve su **valor**: la función suelta, sin base.

Si miras lo que generan Babel o esbuild al convertir `import { f } from "./m.js"; f()` a CommonJS, verás `(0, _m.f)()`: así `f` recibe `this === undefined`, como en un módulo de verdad, y no el objeto `_m` (capítulo 23).

La referencia se pierde en cuanto tratas la función como un valor: asignarla, pasarla como argumento, devolverla o desestructurarla.

## Regla 3: `call`, `apply` y `bind`

Las funciones heredan de `Function.prototype` tres métodos para elegir `this` a mano:

- `f.call(valorThis, a, b)` llama a `f` con ese `this` y esos argumentos.
- `f.apply(valorThis, [a, b])` hace lo mismo con los argumentos en un *array*.
- `f.bind(valorThis, a)` **no llama** a nada: devuelve una función nueva que, cuando se llame, invocará a `f` con ese `this` y esos primeros argumentos fijados.

```js
function presenta(saludo, signo) {
  return `${saludo}, ${this.nombre}${signo}`;
}
const ana = { nombre: "Ana" };

console.log(presenta.call(ana, "Hola", "!")); // => Hola, Ana!
console.log(presenta.apply(ana, ["Buenas", "."])); // => Buenas, Ana.

const holaAna = presenta.bind(ana, "Hola");
console.log(holaAna("?")); // => Hola, Ana?
console.log(holaAna.name, holaAna.length); // => bound presenta 1
console.log(holaAna.call({ nombre: "Luis" }, "!")); // => Hola, Ana!
console.log(holaAna.bind({ nombre: "Luis" })("!")); // => Hola, Ana!
```

`bind` devuelve un **bound function exotic object**, que solo guarda `[[BoundTargetFunction]]`, `[[BoundThis]]` y `[[BoundArguments]]`. Su `[[Call]]` ignora el `this` que le pasen y llama al destino con el `[[BoundThis]]` guardado. Por eso las dos últimas líneas siguen diciendo «Ana»: ni `call` ni un segundo `bind` pueden cambiar un `this` ya fijado (el segundo `bind` sí puede añadir más argumentos).

Cada `bind` crea una función nueva: en React, `onClick={this.manejar.bind(this)}` dentro de `render` da una *prop* distinta en cada renderizado y anula la memoización de un hijo que compare por referencia (`Object.is`, capítulo 3).

## Regla 4: `new`

`new F(args)` no llama a `F` como una función normal: usa su método interno `[[Construct]]`. Para una función ordinaria (declarada con `function`), el algoritmo hace, simplificando:

1. Crea un objeto nuevo cuyo prototipo es `F.prototype` (`OrdinaryCreateFromConstructor`; los prototipos son el capítulo 8).
2. Llama al cuerpo de `F` con ese objeto como `this`.
3. Si el cuerpo devuelve un **objeto**, el resultado de `new` es ese objeto. Si devuelve un primitivo o nada, el resultado es el `this` creado en el paso 1.

```js
function Punto(x, y) {
  this.x = x;
  this.y = y;
}
function Raro() {
  this.a = 1;
  return { b: 2 };
}

console.log(new Punto(1, 2)); // => Punto { x: 1, y: 2 }
console.log(new Raro()); // => { b: 2 }
```

Dentro del cuerpo, la metapropiedad `new.target` vale el constructor si te han llamado con `new` y `undefined` si no; con ella se protegían los constructores del olvido del `new`. Las clases (capítulo 8) no lo necesitan: llamar a una clase sin `new` lanza siempre un `TypeError`.

## Qué regla gana

Si una llamada encaja en varias reglas, la prioridad es:

1. **`new`**: crea el `this`, aunque la función esté ligada con `bind`. El `[[Construct]]` de una función ligada ignora `[[BoundThis]]` (sí respeta los argumentos fijados).
2. **`bind`**: una función ligada siempre usa su `this` guardado, la llames como método o con `call`.
3. **`call`/`apply`** y **llamada como método**: el `this` que les pasas o la base del punto.
4. **Llamada simple**: `undefined` (o `globalThis` en modo no estricto).

Y aparte de la tabla, las **funciones flecha** no tienen `this` propio, así que ninguna regla les afecta (lo verás en la siguiente sección).

```js
function Caja(valor) {
  this.valor = valor;
}
const Ligada = Caja.bind({ ignorado: true }, "fijo");
const caja = new Ligada("no llega");

console.log(caja); // => Caja { valor: 'fijo' }
console.log(caja instanceof Caja); // => true

const obj = { quien: "obj", f: function () { return this.quien; }.bind({ quien: "ligado" }) };
console.log(obj.f()); // => ligado
```

## Funciones flecha: `this` léxico

Las funciones flecha (ES2015) no tienen `this` propio. Tampoco tienen `arguments`, `super` ni `new.target`. Cuando dentro de una flecha escribes `this`, el motor lo busca en el **entorno léxico** que la rodea, igual que buscaría una variable (capítulo 6). En la especificación, su *Function Environment Record* tiene `[[ThisBindingStatus]]` igual a `lexical`: «no tengo `this`, pregunta fuera».

Eso resuelve el problema de siempre: un *callback* dentro de un método.

```js
const contador = {
  cuenta: 0,
  sumaConFlecha(valores) {
    valores.forEach(() => {
      this.cuenta += 1; // el this del método: el contador
    });
    return this.cuenta;
  },
  sumaConFunction(valores) {
    valores.forEach(function () {
      this.cuenta += 1; // llamada simple desde forEach: this es undefined
    });
  },
};

console.log(contador.sumaConFlecha([1, 2, 3])); // => 3
try {
  contador.sumaConFunction([1]);
} catch (error) {
  console.log(error.name); // => TypeError
}
```

En V8, si una flecha usa `this`, el receptor del método exterior se guarda en el *Context* de la *closure* (capítulo 6), como cualquier variable capturada.

Como el `this` de una flecha no es un parámetro, `call`, `apply` y `bind` no pueden cambiarlo. Y como no tiene `[[Construct]]` ni propiedad `prototype`, no se puede usar con `new`:

```js
const flecha = () => this;
console.log(flecha()); // => undefined
console.log(flecha.call({ a: 1 })); // => undefined
console.log(Object.hasOwn(flecha, "prototype")); // => false

try {
  new flecha();
} catch (error) {
  console.log(error.name); // => TypeError
}
```

Aquí `this` es el del nivel superior del módulo: `undefined`. El error contrario es usar una flecha **como método** de un objeto literal: `{ saluda: () => this.nombre }` no ve el objeto, porque las llaves de un literal no crean ámbito.

Regla práctica: **métodos con sintaxis de método** (`saluda() {}`), ***callbacks* con flecha**.

## El `this` perdido en los *callbacks*

Al pasar un método como argumento (`setTimeout(obj.m)`, `promesa.then(obj.m)`) pasas la función suelta. Quien la llame decidirá su `this`, y casi nunca será `obj`:

- `map`, `forEach` y `then` la llaman con `undefined`.
- En el navegador, `addEventListener` la llama con `this` igual al elemento (`event.currentTarget`): lo dice la especificación DOM.
- En Node, `setTimeout` la llama con `this` igual al objeto `Timeout` que devuelve. En el navegador, con `window`: la especificación HTML pasa el objeto global como `this`, incluso si la función es estricta.

```js
class Temporizador {
  nombre = "reloj";
  avisa() {
    return this?.nombre ?? `this es ${this?.constructor?.name}`;
  }
}
const t = new Temporizador();

setTimeout(function () {
  console.log(t.avisa.call(this)); // => this es Timeout
}, 0);
console.log(["x"].map(t.avisa)); // => [ 'this es undefined' ]
console.log(["x"].map(() => t.avisa())); // => [ 'reloj' ]
```

Los **componentes de clase de React** tenían exactamente este problema: `<button onClick={this.manejar}>` pasa la función suelta, y React la llama sin base, así que dentro `this` es `undefined` (las clases son estrictas).

Se arreglaba de dos formas, que siguen apareciendo en código antiguo: `this.manejar = this.manejar.bind(this)` en el constructor, o declarando el método como campo de clase con flecha (`manejar = () => { … }`). Las dos funcionan, pero no son gratis: un campo con flecha (o el `bind` en el constructor) crea **una función nueva por instancia**, guardada como propiedad propia, mientras que un método normal vive una sola vez en el prototipo:

```js
class ConMetodo {
  m() {}
}
class ConCampo {
  m = () => {};
}

console.log(new ConMetodo().m === new ConMetodo().m); // => true
console.log(new ConCampo().m === new ConCampo().m); // => false
console.log(Object.hasOwn(new ConCampo(), "m")); // => true
```

En un componente de React da igual; en una clase con millones de instancias, no. Los componentes funcionales con *hooks* eliminaron el problema de `this` por completo, a cambio de otro que ya conoces: las *closures* obsoletas (capítulo 6).

## Las funciones son objetos

Las funciones no son un tipo aparte: son **objetos** con el método interno `[[Call]]`, y `typeof` devuelve `"function"` precisamente para los objetos que lo tienen.

```js
function suma(a, b) {
  return a + b;
}
suma.llamadas = 0;

console.log(Object.getOwnPropertyNames(suma)); // => [ 'length', 'name', 'prototype', 'llamadas' ]
console.log(Object.getOwnPropertyDescriptor(suma, "length")); // => { value: 2, writable: false, enumerable: false, configurable: true }
console.log(typeof suma, suma instanceof Object); // => function true
console.log(suma.toString().startsWith("function suma(a, b)")); // => true
```

- **`length`** es el número de parámetros «esperados»: los que hay antes del primer parámetro por defecto o *rest*. `function f(a, b = 1, ...c) {}` tiene `length` 1. Express la usa para reconocer los manejadores de errores (4 parámetros): un valor por defecto puede cambiar su comportamiento.
- **`name`**: en funciones anónimas, la especificación lo **infiere** de la asignación (`const f = () => {}` se llama `"f"`); los *getters* llevan `"get "` delante y las ligadas `"bound "`.
- **`prototype`** solo existe en los constructores (y en los generadores, capítulo 9).
- **`toString`** devuelve, desde ES2019, el texto fuente exacto de la función.

## `[[Call]]` y `[[Construct]]`: qué se puede llamar y qué se puede construir

La especificación distingue dos métodos internos. Todo objeto función tiene `[[Call]]` (es lo que lo hace función); algunos, además, tienen `[[Construct]]`, y solo esos son **constructores** que admiten `new`. Qué tiene cada tipo de función es una **garantía del lenguaje**:

| Tipo | `[[Call]]` (llamar) | `[[Construct]]` (`new`) | `prototype` propio |
|---|---|---|---|
| `function f() {}` | sí | sí | sí |
| Flecha `() => {}` | sí | no | no |
| Método `{ m() {} }`, *getter*, *setter* | sí | no | no |
| `class A {}` | sí, pero lanza `TypeError` | sí | sí |
| `function*`, `async function`, `async () => {}` | sí | no | solo los generadores |
| Ligada con `bind` | la del destino | la del destino | no |

```js
class Clase {
  metodo() {}
}
const intenta = (f) => {
  try {
    f();
    return "ok";
  } catch (error) {
    return error.name;
  }
};

console.log(intenta(() => Clase())); // => TypeError
console.log(intenta(() => new Clase.prototype.metodo())); // => TypeError
console.log(intenta(() => new (async function () {})())); // => TypeError
console.log(intenta(() => new (function () {})())); // => ok
```

Una clase tiene `[[Call]]` (de ahí `typeof Clase === "function"`), pero lanza siempre `TypeError`. Las `function` cargan con las dos capacidades por historia: antes de ES2015 eran la única forma de escribir tanto funciones como «clases».

## Parámetros: valores por defecto, *rest* y `arguments`

Los **valores por defecto** se evalúan **en cada llamada** en la que el argumento falte o sea `undefined` (`null` no lo activa). Es lo contrario de Python, que lo evalúa una vez al definir la función: por eso `def f(x=[])` comparte la lista entre llamadas (capítulo 4 de *Python por dentro*).

```js
function añade(valor, lista = []) {
  lista.push(valor);
  return lista;
}

console.log(añade(1)); // => [ 1 ]
console.log(añade(2)); // => [ 2 ]
```

Además, cuando una función tiene algún valor por defecto, la especificación crea **un entorno propio para los parámetros**, separado del entorno del cuerpo (en el algoritmo `FunctionDeclarationInstantiation`). Los parámetros se inicializan de izquierda a derecha, cada uno puede usar los anteriores, y los posteriores están en la zona muerta temporal (capítulo 6). Una *closure* creada en un valor por defecto ve el entorno de los parámetros, no las variables del cuerpo:

```js
let x = "de fuera";
function f(leer = () => x) {
  let x = "del cuerpo";
  return leer();
}
function g(a = b, b = 1) {
  return a;
}

console.log(f()); // => de fuera
try {
  g();
} catch (error) {
  console.log(error.name); // => ReferenceError
}
```

Los **parámetros *rest*** (`...resto`) recogen los argumentos sobrantes en un ***array* de verdad**. El **objeto `arguments`** es la forma antigua: un objeto parecido a un *array* (con `length` e índices, sin `map` ni `filter`). En modo no estricto, además, es un objeto exótico **mapeado**: `arguments[0]` y el primer parámetro son alias, y cambiar uno cambia el otro. En modo estricto esa conexión no existe.

```js
function estricta(a) {
  arguments[0] = 99;
  return a;
}
const antigua = new Function("a", "arguments[0] = 99; return a;");
function resto(primero, ...demas) {
  return [Array.isArray(demas), demas, Array.isArray(arguments)];
}

console.log(estricta(1)); // => 1
console.log(antigua(1)); // => 99
console.log(resto(1, 2, 3)); // => [ true, [ 2, 3 ], false ]
```

El mapeo obligaba al motor a mantener dos sitios sincronizados, y usar `arguments` fue durante años una causa conocida de desoptimización en V8. En código nuevo, usa *rest*. Las flechas no tienen `arguments`: dentro de una flecha, `arguments` es el de la función que la rodea (o un error de referencia en el nivel de un módulo).

La **propagación** en llamadas (`f(...iterable)`) acepta cualquier iterable (capítulo 9). Ojo con *arrays* enormes: cada elemento es un argumento en la pila, y con cientos de miles V8 lanza `RangeError` (el límite depende de la pila y la versión).

## Comparación con Python: métodos ligados por descriptores

Python lo resuelve al revés: sus funciones son **descriptores** (capítulo 12 de *Python por dentro*): al leer `obj.metodo`, el `__get__` de la función crea un **método ligado** que guarda la función y `obj`. El enlace ocurre al **acceder** al atributo, no al llamar.

Por eso en Python `suelta = u.saluda; suelta()` funciona, y `u.saluda is u.saluda` es `False`: cada acceso crea un método ligado nuevo, que guarda `u` en `__self__`.

En JavaScript, `u.saluda` devuelve la función tal cual (`u.saluda === u.saluda` es `true`) y el enlace con `u` solo existe durante la llamada `u.saluda()`. La consecuencia práctica: en Python, pasar `u.saluda` como *callback* funciona; en JavaScript pierdes el `this` y necesitas `bind` o una flecha. Visto así, `bind` es el método ligado de Python hecho a mano.

## Resumen

- `this` es un parámetro implícito que fija **quien llama**, no quien define la función.
- Cuatro reglas, por prioridad: `new` (objeto nuevo), `bind` (el `this` guardado), `call`/`apply` o llamada como método (el que pasas o el objeto antes del punto), llamada simple (`undefined` en modo estricto; `globalThis` en modo no estricto).
- Las flechas no tienen `this`, `arguments`, `super` ni `new.target` propios: los buscan en el entorno léxico. No se pueden ligar ni usar con `new`.
- Pasar un método como *callback* lo separa de su objeto: envuélvelo en una flecha o usa `bind`.
- Las funciones son objetos con `[[Call]]`; los constructores tienen además `[[Construct]]`. Flechas, métodos, generadores y funciones `async` no son constructores; las clases no se pueden llamar sin `new`.
- Los valores por defecto se evalúan en cada llamada, en su propio ámbito. Prefiere *rest* a `arguments`.
- Python liga al acceder (`obj.metodo` crea un método ligado por el descriptor); JavaScript liga al llamar.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Sin ejecutarlo, ¿qué imprime cada línea? Justifica con la regla que aplica.</summary>

```js
const persona = {
  nombre: "Ana",
  normal() { return this?.nombre; },
  flecha: () => typeof this,
  ligada: function () { return this.nombre; }.bind({ nombre: "Luis" }),
};
const { normal } = persona;

console.log(persona.normal()); // => Ana
console.log(normal()); // => undefined
console.log(persona.flecha()); // => undefined
console.log(persona.ligada.call({ nombre: "Eva" })); // => Luis
console.log([persona].map((p) => p.normal())); // => [ 'Ana' ]
```

- `normal()`: la desestructuración copia la función como valor y pierde la base. Llamada simple en un módulo (estricto): `this` es `undefined`, y `this?.nombre` también.
- `persona.flecha()`: la flecha no tiene `this`; usa el del nivel superior del módulo, que es `undefined`, y `typeof undefined` es la cadena `"undefined"`. El punto delante no importa.
- `persona.ligada.call(...)`: `bind` tiene más prioridad que `call`, y gana `{ nombre: "Luis" }`.
- Dentro de la flecha de `map`, `p.normal()` vuelve a ser una llamada como método, como la primera línea.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe tu propio <code>miBind(f, thisFijo, ...fijos)</code> que respete la prioridad de <code>new</code>.</summary>

Con `new`, hay que ignorar el `this` fijado y construir el destino. `new.target` te dice en qué caso estás, y `Reflect.construct` invoca el `[[Construct]]` del destino.

```js
function miBind(f, thisFijo, ...fijos) {
  return function ligada(...resto) {
    if (new.target !== undefined) {
      return Reflect.construct(f, [...fijos, ...resto]);
    }
    return f.call(thisFijo, ...fijos, ...resto);
  };
}

function Punto(x, y) {
  this.x = x;
  this.y = y;
}
function suma(a, b) {
  return this.base + a + b;
}

const sumaDiez = miBind(suma, { base: 10 }, 1);
console.log(sumaDiez(2)); // => 13
console.log(sumaDiez.call({ base: 0 }, 2)); // => 13
const PuntoEnX1 = miBind(Punto, { ignorado: true }, 1);
console.log(new PuntoEnX1(5)); // => Punto { x: 1, y: 5 }
```

Como `ligada` devuelve un objeto desde `[[Construct]]`, `new` entrega ese objeto (regla del paso 3) y no el `this` que había creado. Le faltaría, frente al nativo, el `name` y el `length` correctos.
</details>

<details class="ej" markdown="1">
<summary>3. Este <code>debounce</code> funciona con funciones sueltas pero rompe los métodos. Encuentra el fallo y arréglalo.</summary>

```javascript
function debounce(fn, ms) {
  let id;
  return (...args) => {
    clearTimeout(id);
    id = setTimeout(() => fn(...args), ms);
  };
}
// en una clase: busca = debounce(function (t) { this.consultas += 1; }, 10);
// buscador.busca("x") -> TypeError: this es undefined
```

Hay dos fallos. La función que devuelve `debounce` es una flecha, así que aunque la llames como método (`buscador.busca("x")`) no recibe ningún `this`. Y dentro, `fn(...args)` es una llamada simple: aunque hubiera un `this`, se perdería. La solución es devolver una `function` normal, guardar su `this` y reenviarlo con `apply` (o `call`):

```js
function debounce(fn, ms) {
  let id;
  return function (...args) {
    clearTimeout(id);
    id = setTimeout(() => fn.apply(this, args), ms);
  };
}

class Buscador {
  consultas = 0;
  busca = debounce(function (texto) {
    this.consultas += 1;
    this.ultima = texto;
  }, 10);
}

const b = new Buscador();
b.busca("j");
b.busca("ja");
b.busca("jav");
setTimeout(() => {
  console.log(b.consultas, b.ultima); // => 1 jav
}, 50);
```

La flecha del `setTimeout` sí es correcta: captura el `this` de la `function` exterior, que es `b` porque `b.busca(...)` es una llamada como método. Al revisar código generado por IA, desconfía de cualquier envoltorio (`debounce`, `memoize`, `retry`) que devuelva una flecha o llame a `fn(...)` sin `this`: pasará las pruebas con funciones sueltas y fallará con un método.
</details>
