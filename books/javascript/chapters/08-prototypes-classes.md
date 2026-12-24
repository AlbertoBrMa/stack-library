# Prototipos y clases

Desde 2015, JavaScript tiene `class`, `extends` y `super`, y un código con clases se parece mucho a uno de Python o de Java. Pero debajo no hay clases en el sentido de esos lenguajes: hay objetos que **delegan** en otros objetos. Cuando lees `usuario.saluda()` y `usuario` no tiene ninguna propiedad `saluda`, el motor no consulta ninguna «clase»: sigue un enlace oculto hasta otro objeto, y de ahí a otro, hasta encontrarla o llegar a `null`. Esa cadena de enlaces es el sistema de objetos entero; `class` es una sintaxis cómoda (y algo más estricta) para montarla.

Entender la cadena explica cosas que parecen bugs: por qué un campo de clase pisa los datos que asignó el constructor padre, por qué `instanceof` falla con un *array* de un `iframe` o por qué `#privado` no se puede leer a través de un `Proxy`. Al final lo compararás con el MRO de Python.

## `[[Prototype]]` y la búsqueda de propiedades

Todo objeto tiene un campo interno, `[[Prototype]]`, que apunta a otro objeto o a `null`. Lo lees con `Object.getPrototypeOf(obj)`. Cuando lees una propiedad, la especificación aplica `OrdinaryGet`: si el objeto tiene una propiedad **propia** con ese nombre, la usa; si no, repite la búsqueda en su prototipo, y así hasta llegar a `null`, en cuyo caso el resultado es `undefined`.

```js
const animal = {
  respira() {
    return `${this.nombre} respira`;
  },
};
const perro = Object.create(animal);
perro.nombre = "Toby";

console.log(perro.respira()); // => Toby respira
console.log(Object.hasOwn(perro, "respira")); // => false
console.log(Object.getPrototypeOf(perro) === animal); // => true
console.log(Object.getPrototypeOf(animal) === Object.prototype); // => true
console.log(Object.getPrototypeOf(Object.prototype)); // => null
```

El método está en `animal`, pero la búsqueda conserva el **receptor** original, así que `this` es `perro` (capítulo 7).

La **escritura** no es simétrica. `perro.nombre = "x"` (`OrdinarySet`) crea o modifica una propiedad **propia** de `perro`, aunque exista otra con el mismo nombre en la cadena: la del prototipo queda **sombreada** (*shadowing*). Hay dos excepciones, y las dos miran la cadena antes de escribir:

- Si en la cadena hay un *setter* con ese nombre, se llama al *setter* (con `this` igual al receptor) y no se crea nada.
- Si en la cadena hay una propiedad de datos **no escribible**, la asignación falla: `TypeError` en modo estricto, silencio en modo no estricto.

```js
const base = {};
Object.defineProperty(base, "version", { value: 1, writable: false });
const conSetter = {
  set nombre(valor) {
    this._nombre = valor.toUpperCase();
  },
};

const a = Object.create(base);
try {
  a.version = 2;
} catch (error) {
  console.log(error.name); // => TypeError
}
const b = Object.create(conSetter);
b.nombre = "ana";
console.log(Object.keys(b)); // => [ '_nombre' ]
console.log(b._nombre); // => ANA
```

La segunda regla sorprende: tras un `Object.freeze(Object.prototype)` (una defensa contra *prototype pollution*, capítulo 22), `obj.toString = …` falla en **cualquier** objeto. `Object.defineProperty` no consulta la cadena y crea la propiedad propia igualmente.

## `Object.create`, `__proto__` y `setPrototypeOf`

Hay tres formas de elegir el prototipo de un objeto:

- **`Object.create(proto, descriptores?)`** crea un objeto nuevo con ese prototipo. Con `Object.create(null)` obtienes un objeto **sin** prototipo: no hereda `toString`, `hasOwnProperty` ni `__proto__`, lo que lo hace seguro como diccionario de claves arbitrarias (aunque para eso suele ser mejor un `Map`, capítulo 19).
- **`__proto__`** tiene dos caras. En un **literal de objeto**, `{ __proto__: p }` es sintaxis que fija el prototipo al crearlo. Como **propiedad**, `obj.__proto__` es un *getter*/*setter* heredado de `Object.prototype`; está en el anexo B de la especificación (compatibilidad con la web) y no existe en los objetos sin prototipo.
- **`Object.setPrototypeOf(obj, p)`** cambia el prototipo de un objeto que ya existe.

```js
const proto = {
  saluda() {
    return `hola, ${this.nombre}`;
  },
};
const literal = { __proto__: proto, nombre: "Luis" };
const diccionario = Object.create(null);
diccionario.toString = "una clave como otra cualquiera";
const parseado = JSON.parse('{"__proto__": {"admin": true}}');

console.log(literal.saluda()); // => hola, Luis
console.log(Object.hasOwn(literal, "__proto__")); // => false
console.log(Object.getPrototypeOf(diccionario)); // => null
console.log(Object.hasOwn(parseado, "__proto__"), parseado.admin); // => true undefined
```

La última línea importa para la seguridad: `JSON.parse` crea `__proto__` como una propiedad propia normal, no cambia el prototipo. El peligro llega después, cuando una función `merge` mal escrita copia esa clave con `destino[clave] = valor` y activa el *setter* heredado (capítulo 22).

Cambiar el prototipo de un objeto existente funciona, pero MDN lo desaconseja por rendimiento. En V8, las cachés en línea (capítulo 4) que atraviesan una cadena de prototipos dependen de una *validity cell* que se invalida si la cadena cambia, y con ella el código optimizado que la usaba (lo explican Mathias Bynens y Benedikt Meurer en *JavaScript engine fundamentals: optimizing prototypes*). Es un detalle de implementación, pero la regla es estable: fija el prototipo al crear el objeto.

## La propiedad `prototype` de las funciones

Aquí está la confusión más habitual del tema: **`F.prototype` no es el prototipo de `F`**. Es el objeto que se usará como prototipo de los objetos que construya `new F()` (capítulo 7, paso 1 de `[[Construct]]`). El prototipo de la propia función `F` es `Function.prototype`, que es de donde saca `call`, `bind` y compañía.

```js
function Usuario(nombre) {
  this.nombre = nombre;
}
Usuario.prototype.saluda = function () {
  return `soy ${this.nombre}`;
};
const ana = new Usuario("Ana");

console.log(Object.getPrototypeOf(ana) === Usuario.prototype); // => true
console.log(Object.getPrototypeOf(Usuario) === Function.prototype); // => true
console.log(Usuario.prototype.constructor === Usuario); // => true
console.log(ana.constructor.name, ana.saluda()); // => Usuario soy Ana
```

Cada función normal nace con un objeto `prototype` que solo tiene la propiedad `constructor`, apuntando de vuelta a la función. Así se escribían las «clases» antes de ES2015, y así siguen funcionando por debajo. El mapa completo, para una instancia:

![Diagrama de las cadenas de prototipos. La instancia ana tiene como [[Prototype]] a Usuario.prototype, que guarda saluda y constructor; el [[Prototype]] de Usuario.prototype es Object.prototype, que guarda toString, hasOwnProperty…, y el de Object.prototype es null. La función constructora Usuario tiene como [[Prototype]] a Function.prototype, que guarda call, apply y bind, y cuyo [[Prototype]] es también Object.prototype. Una flecha discontinua, marcada .prototype, va de Usuario a Usuario.prototype: es una propiedad normal de la función, no su [[Prototype]].](figures/08-js-prototype-chain.svg "Las cadenas de prototipos de ana y de Usuario")

## Qué es `class` en realidad

`class` crea lo mismo que el ejemplo anterior: una función constructora y su `prototype` con los métodos. Pero no es solo azúcar; añade diferencias que evitan errores de la forma antigua:

- **El cuerpo es siempre estricto.**
- **No se puede llamar sin `new`**: su `[[Call]]` lanza `TypeError` (capítulo 7).
- **Zona muerta temporal**: una clase se comporta como `let`, no como `function`. Usarla antes de su declaración lanza `ReferenceError` (capítulo 6).
- **Los métodos no son enumerables** y **no son constructores**.
- **`prototype` no es escribible**: no puedes sustituir `Clase.prototype` por otro objeto.

```js
try {
  new Tarde();
} catch (error) {
  console.log(error.name); // => ReferenceError
}
class Tarde {}

class Punto {
  constructor(x) {
    this.x = x;
  }
  doble() {
    return this.x * 2;
  }
}

console.log(typeof Punto); // => function
console.log(Object.getOwnPropertyNames(Punto.prototype)); // => [ 'constructor', 'doble' ]
console.log(Object.keys(Punto.prototype)); // => []
console.log(Object.getOwnPropertyDescriptor(Punto, "prototype").writable); // => false
console.log(new Punto(4).doble()); // => 8
```

## `extends` y `super`

`class Hija extends Madre` monta **dos** cadenas de prototipos a la vez:

1. `Hija.prototype` hereda de `Madre.prototype`: las instancias de `Hija` ven los métodos de `Madre`.
2. `Hija` hereda de `Madre`: los métodos **estáticos** también se heredan. Esto no existía con las funciones constructoras salvo que lo montaras a mano.

```js
class Madre {
  static crea() {
    return new this();
  }
  habla() {
    return "madre";
  }
}
class Hija extends Madre {
  habla() {
    return `hija, y antes ${super.habla()}`;
  }
}

console.log(Object.getPrototypeOf(Hija.prototype) === Madre.prototype); // => true
console.log(Object.getPrototypeOf(Hija) === Madre); // => true
console.log(Hija.crea()); // => Hija {}
console.log(new Hija().habla()); // => hija, y antes madre
```

La diferencia profunda está en el constructor. Una clase con `extends` es un constructor **derivado**, y su `[[Construct]]` **no crea el objeto**: deja `this` sin inicializar hasta que llamas a `super(...)`, que hace, en esencia, `Reflect.construct(Madre, args, new.target)`. El objeto lo crea la base, con el prototipo de `new.target` (`Hija`). Antes, tocar `this` es un error:

```js
class Base {}
class Derivada extends Base {
  constructor() {
    try {
      this.a = 1;
    } catch (error) {
      console.log(error.name); // => ReferenceError
    }
    super();
    this.a = 1;
  }
}

console.log(new Derivada()); // => Derivada { a: 1 }
```

`super.metodo()` no busca en el prototipo de `this` (con tres niveles entraría en bucle), sino en el del objeto donde **se definió** el método. Cada método guarda al crearse un campo interno, `[[HomeObject]]`, y `super.habla` es `Object.getPrototypeOf([[HomeObject]]).habla`, llamado con el `this` actual. El enlace es **estático**: un método copiado a otro objeto conserva su `[[HomeObject]]`.

```js
const a = { quien() { return "a"; } };
const b = { __proto__: a, quien() { return `b, luego ${super.quien()}`; } };
const otro = { __proto__: { quien() { return "nunca"; } }, quien: b.quien };

console.log(b.quien()); // => b, luego a
console.log(otro.quien()); // => b, luego a
```

Solo los métodos escritos con sintaxis de método (en clases y en literales) tienen `[[HomeObject]]`. Una `function` asignada como propiedad no puede usar `super`: es un error de sintaxis.

## Campos de clase: cuándo y cómo se crean

Los **campos** (`nombre = "x";` en el cuerpo de la clase, ES2022) son propiedades propias de cada instancia. Dos detalles de la especificación causan bugs reales:

1. **Se crean con `DefineOwnProperty`, no con una asignación.** Un campo no llama a los *setters* que haya en la cadena: crea una propiedad propia que los tapa.
2. **Se inicializan justo después de que `super()` devuelva** (o al principio del constructor, en una clase base). Mientras el constructor base se ejecuta, los campos de la clase derivada todavía no existen.

```js
class Componente {
  constructor() {
    this.prepara();
  }
  prepara() {}
  set modo(valor) {
    console.log("nunca se llama");
  }
}
class Boton extends Componente {
  etiqueta = "Aceptar";
  modo = "claro";
  prepara() {
    console.log(`prepara ve: ${this.etiqueta}`); // => prepara ve: undefined
  }
}

const boton = new Boton();
console.log(boton.etiqueta, boton.modo); // => Aceptar claro
console.log(Object.hasOwn(boton, "modo")); // => true
```

El constructor de `Componente` llama a `prepara`, que es el de `Boton` (búsqueda normal en la cadena), pero cuando se ejecuta, `etiqueta` aún no se ha inicializado. En Python pasa lo contrario, porque los atributos se crean donde los asignas, normalmente en `__init__`. Regla práctica: no llames desde un constructor base a métodos pensados para que los redefinan las subclases.

«Definir» frente a «asignar» se notó en TypeScript: antes de `useDefineForClassFields` (activa por defecto con `target` ES2022 o superior), compilaba los campos como asignaciones, y al cambiar se rompió código que dependía de *setters* heredados.

## `#privados`: no son propiedades

Un campo `#saldo` no es una propiedad con un nombre raro. Según la especificación, cada objeto tiene, aparte de sus propiedades, una lista interna `[[PrivateElements]]`, y `#saldo` es un **Private Name**: una clave única creada al evaluar la clase, que solo se puede escribir dentro del cuerpo de esa clase. Consecuencias:

- No aparece en `Object.keys`, `Reflect.ownKeys`, `JSON.stringify` ni en un `for…in`. Ningún código de fuera puede leerla, ni con reflexión.
- Leer `obj.#saldo` en un objeto que no lo tiene **no da `undefined`**: lanza `TypeError`. Es un ***brand check***: comprueba que el objeto lo creó esta clase.
- `#saldo in obj` (ES2022) hace esa comprobación sin lanzar.
- Un `Proxy` (capítulo 11) no tiene los privados del objeto envuelto, así que los métodos que usan `#` fallan si los llamas a través del *proxy*.

```js
class Cuenta {
  #saldo = 0;
  ingresa(cantidad) {
    this.#saldo += cantidad;
    return this.#saldo;
  }
  static esCuenta(x) {
    return #saldo in x;
  }
  static saldoDe(x) {
    return x.#saldo;
  }
}

const cuenta = new Cuenta();
console.log(cuenta.ingresa(50)); // => 50
console.log(Reflect.ownKeys(cuenta), JSON.stringify(cuenta)); // => [] {}
console.log(Cuenta.esCuenta(cuenta), Cuenta.esCuenta({ saldo: 1 })); // => true false
try {
  Cuenta.saldoDe(new Proxy(cuenta, {}));
} catch (error) {
  console.log(error.name); // => TypeError
}
```

Un privado se comporta como un `WeakMap` con el objeto como clave (así lo transpilaban Babel y TypeScript), aunque V8 lo guarda en el propio objeto con un *symbol* privado que la reflexión no ve. Python no tiene nada equivalente: `__saldo` solo cambia el nombre (*name mangling*) y `obj._Cuenta__saldo` sigue accesible. En JavaScript, el privado es privado de verdad.

## Miembros estáticos y bloques `static`

`static` define propiedades de la propia clase (la función), no de las instancias. Los **bloques `static`** (ES2022) son código que se ejecuta una vez, al evaluar la definición de la clase, con acceso a los privados. Sirven para inicializaciones que no caben en una expresión:

```js
class Configuracion {
  static #valores = new Map();
  static entorno;
  static {
    const desdeEntorno = { MODO: "produccion", NIVEL: "info" };
    for (const [clave, valor] of Object.entries(desdeEntorno)) {
      Configuracion.#valores.set(clave, valor);
    }
    Configuracion.entorno = Configuracion.#valores.get("MODO");
  }
  static lee(clave) {
    return Configuracion.#valores.get(clave);
  }
}

console.log(Configuracion.entorno, Configuracion.lee("NIVEL")); // => produccion info
```

En un método estático, `this` es la clase sobre la que se llamó (capítulo 7): por eso `Hija.crea()` construía una `Hija`.

## Heredar de `Array` y `Error`

Antes de ES2015, heredar de `Array` no funcionaba: `Array.call(this)` no convierte `this` en un *array*, porque ser un **objeto exótico** con `length` automática se decide al crear el objeto.

Con `class` funciona porque, como has visto, en un constructor derivado **el objeto lo crea la base**: `super()` llama al `[[Construct]]` de `Array`, que crea un *array* exótico de verdad con el prototipo de la subclase.

```js
function Antigua() {
  Array.call(this);
}
Antigua.prototype = Object.create(Array.prototype);
const vieja = new Antigua();
vieja[0] = "a";

class Lista extends Array {
  suma() {
    return this.reduce((total, x) => total + x, 0);
  }
}
const lista = Lista.from([1, 2, 3]);
const dobles = lista.map((x) => x * 2);

console.log(vieja.length, Array.isArray(vieja)); // => 0 false
console.log(lista, Array.isArray(lista)); // => Lista(3) [ 1, 2, 3 ] true
console.log(dobles instanceof Lista, dobles.suma()); // => true 12
```

`map` devuelve una `Lista` por `Symbol.species`: los métodos que crean *arrays* nuevos preguntan a `this.constructor[Symbol.species]` qué constructor usar. Es de lo más criticado del lenguaje (complica los motores y ha causado fallos de seguridad); no lo uses en código nuevo.

Con `Error`, heredar es la forma correcta de crear errores propios (a fondo en el capítulo 12). Pon el `name` y pasa las opciones a `super` para conservar `cause`:

```js
class ErrorDeValidacion extends Error {
  constructor(mensaje, opciones) {
    super(mensaje, opciones);
    this.name = "ErrorDeValidacion";
  }
}

const error = new ErrorDeValidacion("email no válido", { cause: "falta @" });
console.log(error instanceof Error, error instanceof ErrorDeValidacion); // => true true
console.log(String(error), error.cause); // => ErrorDeValidacion: email no válido falta @
```

## `instanceof` y `Symbol.hasInstance`

`x instanceof C` no pregunta «¿lo creó `C`?». Pregunta si `C.prototype` aparece **en algún punto de la cadena de prototipos** de `x` (`OrdinaryHasInstance`). Antes, mira si `C` tiene un método `Symbol.hasInstance`, que puede redefinir la respuesta.

Que dependa de la identidad de `C.prototype` tiene una consecuencia práctica: cada **reino** (*realm*: una ventana, un `iframe`, un *worker*, un contexto de `node:vm`) tiene sus propios `Array`, `Object` y `Error`. Un *array* creado en un `iframe` no hereda del `Array.prototype` de la página principal, así que `instanceof Array` da `false`. Por eso existe `Array.isArray`, que comprueba si el objeto es un *array* exótico sin mirar la cadena (y, por la misma razón, ES2026 añadió `Error.isError`, capítulo 12).

```js
import vm from "node:vm";

const deOtroReino = vm.runInNewContext("[1, 2]");
console.log(deOtroReino instanceof Array, Array.isArray(deOtroReino)); // => false true

class Par {
  static [Symbol.hasInstance](n) {
    return Number.isInteger(n) && n % 2 === 0;
  }
}
console.log(4 instanceof Par, 3 instanceof Par); // => true false

const proto = {};
const hijo = Object.create(proto);
console.log(proto.isPrototypeOf(hijo)); // => true
```

Sin clases, `isPrototypeOf` hace la misma pregunta. Para datos que vienen de fuera, valida su forma (como Zod o Pydantic), no su prototipo.

## Comparación con Python: MRO, `super` y *mixins*

El sistema de Python (capítulo 12 de *Python por dentro*) es de clases de verdad: cada clase tiene un `__mro__`, una lista calculada con el algoritmo C3 que linealiza la **herencia múltiple**. `super()` en Python es **dinámico**: busca el siguiente de la clase actual en el MRO **del objeto**, que depende de cómo se combinaron las clases.

JavaScript tiene **una sola cadena** por objeto: no hay herencia múltiple, así que el «MRO» es la propia cadena y no hace falta ningún algoritmo. `super` es **estático**: sale del `[[HomeObject]]`. Para combinar comportamientos, el patrón habitual son los ***mixins*** como funciones que reciben una clase y devuelven una subclase. Cada *mixin* inserta un eslabón en la cadena, y el orden de aplicación hace de MRO:

```js
const ConRegistro = (Base) => class extends Base {
  guarda() {
    return `registro: ${super.guarda()}`;
  }
};
const ConValidacion = (Base) => class extends Base {
  guarda() {
    return `validado: ${super.guarda()}`;
  }
};
class Repositorio {
  guarda() {
    return "guardado";
  }
}
class RepositorioUsuarios extends ConRegistro(ConValidacion(Repositorio)) {}

console.log(new RepositorioUsuarios().guarda()); // => registro: validado: guardado
```

Se parece a los *mixins* cooperativos de Python con `super()`, pero la cadena se decide al escribir `extends`. Los decoradores de clase tampoco son estándar aún: la propuesta de TC39 está en fase 2.7 (noviembre de 2026) y Node 26 no la implementa; los de TypeScript o Babel son una transformación de la herramienta.

## Resumen

- Todo objeto tiene un `[[Prototype]]`. Leer una propiedad recorre la cadena hasta `null`; escribir crea una propiedad propia, salvo que en la cadena haya un *setter* o una propiedad no escribible.
- `Object.create(proto)` fija el prototipo al crear; `Object.create(null)` da un objeto sin prototipo. No cambies prototipos de objetos en uso: V8 invalida sus cachés.
- `class` crea una función y su `prototype`, con diferencias: estricta, con TDZ, sin `[[Call]]` útil, métodos no enumerables.
- `extends` enlaza dos cadenas (instancias y estáticos). En un constructor derivado, el objeto lo crea la base al llamar a `super()`; por eso funcionan `extends Array` y `extends Error`.
- `super.m()` usa el `[[HomeObject]]` del método: es estático.
- Los campos se **definen** (no llaman a *setters*) y se inicializan después de `super()`: el constructor base no los ve.
- `#privados` no son propiedades: están fuera de la reflexión, se comprueban con *brand checks* y se consultan con `#x in obj`.
- `instanceof` busca `C.prototype` en la cadena; falla entre reinos (usa `Array.isArray`, `Error.isError`) y se redefine con `Symbol.hasInstance`.
- Una sola cadena, sin herencia múltiple: se combina con *mixins*. Python usa MRO C3 y `super` dinámico.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Qué imprime cada línea y por qué?</summary>

```js
const base = { contador: 0, lista: [] };
const x = Object.create(base);
const y = Object.create(base);

x.contador += 1;
x.lista.push("x");

console.log(x.contador, y.contador); // => 1 0
console.log(y.lista); // => [ 'x' ]
console.log(Object.keys(x)); // => [ 'contador' ]
```

`x.contador += 1` es `x.contador = x.contador + 1`: la lectura encuentra `0` en `base` y la escritura crea una propiedad **propia** en `x`, que sombrea la de `base`. `y` sigue viendo `0`. En cambio, `x.lista.push("x")` solo **lee** `lista` (encuentra el *array* de `base`) y lo modifica: no hay ninguna asignación a `x.lista`, así que el *array* compartido cambia para todos. Es el mismo bug que un atributo de clase mutable en Python (`permisos = set()` en el cuerpo de la clase): datos mutables en el prototipo se comparten.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe <code>miInstanceof(x, C)</code> y <code>miNew(C, ...args)</code> para funciones constructoras normales.</summary>

`miInstanceof` recorre la cadena de `x` buscando `C.prototype`. `miNew` reproduce los tres pasos de `[[Construct]]` (capítulo 7): crear con el prototipo correcto, ejecutar el cuerpo con ese `this` y respetar un objeto devuelto.

```js
function miInstanceof(x, C) {
  if (x === null || (typeof x !== "object" && typeof x !== "function")) return false;
  let actual = Object.getPrototypeOf(x);
  while (actual !== null) {
    if (actual === C.prototype) return true;
    actual = Object.getPrototypeOf(actual);
  }
  return false;
}

function miNew(C, ...args) {
  const objeto = Object.create(C.prototype);
  const resultado = C.apply(objeto, args);
  const esObjeto = resultado !== null && (typeof resultado === "object" || typeof resultado === "function");
  return esObjeto ? resultado : objeto;
}

function Punto(x, y) {
  this.x = x;
  this.y = y;
}
Punto.prototype.norma1 = function () {
  return Math.abs(this.x) + Math.abs(this.y);
};

const p = miNew(Punto, 3, -4);
console.log(p, p.norma1()); // => Punto { x: 3, y: -4 } 7
console.log(miInstanceof(p, Punto), miInstanceof(p, Array), miInstanceof(5, Number)); // => true false false
```

Los primitivos nunca son `instanceof` de nada. `miNew` no sirve para clases: `C.apply` lanzaría `TypeError`, porque el `[[Call]]` de una clase siempre lanza. Para eso existe `Reflect.construct`.
</details>

<details class="ej" markdown="1">
<summary>3. Un modelo base asigna los datos en su constructor, pero las subclases pierden los valores. Explica el fallo y arréglalo.</summary>

Es un patrón común en código de modelos (también en el generado por IA que imita ORMs):

```js
class Modelo {
  constructor(datos) {
    Object.assign(this, datos);
  }
}
class Usuario extends Modelo {
  nombre = "sin nombre";
  rol;
}

console.log(new Usuario({ nombre: "Ana", rol: "admin" })); // => Usuario { nombre: 'sin nombre', rol: undefined }
```

El orden es: `super(datos)` ejecuta el constructor de `Modelo`, que asigna `nombre` y `rol`; al volver de `super()`, se inicializan los campos de `Usuario`, que **definen** de nuevo `nombre` y `rol` con sus valores iniciales (`rol` sin inicializador vale `undefined`) y pisan lo que había. Una solución es que la base no rellene datos y que lo haga una fábrica estática, que se ejecuta cuando la instancia ya está completa:

```js
class Modelo {
  static desde(datos) {
    const instancia = new this();
    return Object.assign(instancia, datos);
  }
}
class Usuario extends Modelo {
  nombre = "sin nombre";
  rol;
}

console.log(Usuario.desde({ nombre: "Ana", rol: "admin" })); // => Usuario { nombre: 'Ana', rol: 'admin' }
console.log(Usuario.desde({}).nombre); // => sin nombre
```

`new this()` crea un `Usuario` porque `desde` se llama como `Usuario.desde` (en un método estático, `this` es la clase). La regla: nada de lo que haga el constructor base puede depender de los campos de la subclase ni sobrevivir a ellos.
</details>
