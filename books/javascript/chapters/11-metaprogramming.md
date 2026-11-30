# Metaprogramación

Vue detecta que has cambiado `estado.contador` sin que llames a ningún `setState`. Una librería de SQL convierte `` sql`SELECT … WHERE id = ${id}` `` en una consulta parametrizada a prueba de inyección. `for…of` sabe recorrer tus propias clases. Las tres cosas son **metaprogramación**: código que cambia cómo se comporta el propio lenguaje con tus objetos.

Hay tres herramientas: `Proxy` y `Reflect`, que interceptan las operaciones básicas sobre un objeto; los *well-known symbols*, ganchos que el lenguaje consulta en momentos concretos, y las *tagged templates*, que procesan una plantilla antes de que sea cadena. Verás cómo funcionan, qué límites impone la especificación y por qué React eligió un camino distinto al de Vue.

## Las operaciones internas de un objeto

Para entender `Proxy` hay que bajar un nivel. La especificación no define `obj.x` ni `delete obj.x` directamente: los traduce a llamadas a **métodos internos** del objeto, escritos entre dobles corchetes. Todo objeto tiene once: `[[GetPrototypeOf]]`, `[[SetPrototypeOf]]`, `[[IsExtensible]]`, `[[PreventExtensions]]`, `[[GetOwnProperty]]`, `[[DefineOwnProperty]]`, `[[HasProperty]]`, `[[Get]]`, `[[Set]]`, `[[Delete]]` y `[[OwnPropertyKeys]]`. Las funciones añaden dos más: `[[Call]]` y `[[Construct]]` (capítulo 7).

Un objeto **ordinario** usa los algoritmos por defecto (`OrdinaryGet`, `OrdinarySet`…). Uno **exótico** redefine alguno: los *arrays*, `[[DefineOwnProperty]]` para mantener `length` (capítulo 4); el espacio de nombres de un módulo, un `[[Set]]` que siempre falla (capítulo 10). `Proxy` te deja crear los tuyos.

Es la idea de `__getattribute__` o `__setattr__` en Python, pero allí los redefines en la **clase**; aquí envuelves un objeto concreto en otro que intercepta.

## `Proxy`: un objeto que intercepta

`new Proxy(objetivo, manejador)` crea un objeto exótico cuyos métodos internos consultan al `manejador`. Si el manejador tiene una función con el nombre de la operación (una **trampa**: `get`, `set`, `has`, `deleteProperty`, `ownKeys`…), se llama a esa función; si no, la operación pasa tal cual al `objetivo`. Hay exactamente trece trampas, una por método interno.

Para ver qué operaciones internas dispara cada línea, usa un espía: el manejador es un objeto, así que puede ser otro `Proxy` que fabrique una trampa para cualquier nombre:

```js
const registro = [];
const manejador = new Proxy({}, {
  get(_, trampa) {
    return (...args) => {
      registro.push(trampa);
      return Reflect[trampa](...args);
    };
  },
});

function espiar(operacion) {
  registro.length = 0;
  operacion(new Proxy({ a: 1 }, manejador));
  return registro.join(", ");
}

console.log(espiar((o) => o.a)); // => get
console.log(espiar((o) => { o.b = 2; })); // => set, getOwnPropertyDescriptor, defineProperty
console.log(espiar((o) => "a" in o)); // => has
console.log(espiar((o) => Object.keys(o))); // => ownKeys, getOwnPropertyDescriptor
console.log(espiar((o) => ({ ...o }))); // => ownKeys, getOwnPropertyDescriptor, get
console.log(espiar((o) => JSON.stringify(o))); // => get, ownKeys, getOwnPropertyDescriptor, get
```

Mira lo que revela:

- Una asignación no es una sola operación: `[[Set]]` por defecto (`OrdinarySet`) comprueba si la propiedad existe con `[[GetOwnProperty]]` y luego la crea con `[[DefineOwnProperty]]`.
- `Object.keys` pide las claves y después el descriptor de cada una, para quedarse solo con las enumerables.
- `JSON.stringify` empieza con un `get`: está buscando un método `toJSON`.

Si solo interceptas `set`, te pierdes `Object.defineProperty`; si solo `get`, te pierdes `in`.

### Un ejemplo útil: índices negativos

Las claves de las propiedades son cadenas (o símbolos), así que `arr[-1]` busca la propiedad `"-1"`. Con una trampa `get` puedes darle el significado de Python:

```js
function conIndicesNegativos(array) {
  return new Proxy(array, {
    get(objetivo, clave, receptor) {
      if (typeof clave === "string" && /^-\d+$/.test(clave)) {
        clave = String(objetivo.length + Number(clave));
      }
      return Reflect.get(objetivo, clave, receptor);
    },
  });
}

const letras = conIndicesNegativos(["a", "b", "c"]);
console.log(letras[-1]); // => c
console.log(letras[-3]); // => a
console.log(letras.length); // => 3
console.log(Array.isArray(letras)); // => true
```

`Array.isArray` atraviesa el *proxy* y mira el objetivo, a propósito.

## `Reflect`: la operación por defecto

`Reflect` tiene una función por trampa, con la misma firma (`Reflect.get(objetivo, clave, receptor)`…), que ejecuta el método interno **por defecto**: dentro de una trampa, es la forma correcta de decir «ahora haz lo normal».

¿Por qué no basta con `objetivo[clave]`? Por el tercer argumento, el **receptor** (*receiver*): el objeto que debe valer `this` si la propiedad es un *getter*. Con `objetivo[clave]`, el *getter* se ejecuta con `this === objetivo` y todo lo que lea por dentro esquiva al *proxy*:

```js
const usuario = {
  _nombre: "ana",
  get nombre() {
    return this._nombre.toUpperCase();
  },
};

function vigilar(objetivo, usarReflect) {
  const leidas = [];
  const proxy = new Proxy(objetivo, {
    get(obj, clave, receptor) {
      leidas.push(clave);
      return usarReflect ? Reflect.get(obj, clave, receptor) : obj[clave];
    },
  });
  proxy.nombre;
  return leidas;
}

console.log(vigilar(usuario, false)); // => [ 'nombre' ]
console.log(vigilar(usuario, true)); // => [ 'nombre', '_nombre' ]
```

Para un sistema reactivo es crucial: si no ves la lectura de `_nombre`, no sabrás que el resultado depende de ella. Con herencia, el receptor es el objeto que hereda del *proxy*, no el *proxy*.

Además, `Reflect` **devuelve booleanos** en vez de lanzar, que es justo lo que debe devolver la trampa `set`. Si devuelve `false`, en modo estricto (los módulos lo son) la asignación lanza `TypeError`:

```js
function validado(esquema) {
  return new Proxy({}, {
    set(objetivo, clave, valor, receptor) {
      if (typeof valor !== esquema[clave]) return false;
      return Reflect.set(objetivo, clave, valor, receptor);
    },
  });
}

const config = validado({ puerto: "number", host: "string" });
config.puerto = 8000;
try {
  config.host = 42;
} catch (error) {
  console.log(error.name); // => TypeError
}
console.log(Reflect.set(config, "host", 42)); // => false
console.log(config.puerto); // => 8000
```

En la práctica, librerías como Zod validan al entrar y devuelven objetos normales, más rápidos y fáciles de depurar.

## Invariantes: lo que un `Proxy` no puede mentir

Si un *proxy* pudiera devolver cualquier cosa, rompería garantías en las que se apoya código ajeno: `Object.freeze` promete que una propiedad congelada no cambiará nunca. Por eso la especificación, tras cada trampa, comprueba **invariantes** contra el objetivo y lanza `TypeError` si se violan. Algunas:

- `get` debe devolver el valor real si la propiedad del objetivo es **no configurable y no escribible**.
- `has` no puede ocultar una propiedad no configurable, ni ninguna si el objetivo no es extensible.
- `ownKeys` debe incluir todas las claves no configurables del objetivo y no puede devolver duplicados.

```js
const objetivo = {};
Object.defineProperty(objetivo, "version", { value: 1, writable: false, configurable: false });

const mentiroso = new Proxy(objetivo, {
  get: () => 2,
  has: () => false,
  ownKeys: () => [],
});

for (const operacion of [() => mentiroso.version, () => "version" in mentiroso, () => Reflect.ownKeys(mentiroso)]) {
  try {
    operacion();
  } catch (error) {
    console.log(error.name); // => TypeError
  }
}

const sinCongelar = new Proxy({ a: 1 }, { get: () => 2 });
console.log(sinCongelar.a); // => 2
```

Con una propiedad configurable, la trampa puede devolver lo que quiera: las invariantes solo protegen lo que el objetivo ha prometido de forma irreversible.

## Lo que un `Proxy` no atraviesa

Un *proxy* intercepta los métodos internos, pero no puede fingir los **slots internos** (`[[MapData]]` de un `Map`, `[[DateValue]]` de un `Date`) ni los **campos privados** (`#x`, capítulo 8). Los métodos de esas clases comprueban el slot en `this`, y `this` es el *proxy*:

```js
class Cuenta {
  #saldo = 100;
  saldo() {
    return this.#saldo;
  }
}

const cuenta = new Proxy(new Cuenta(), {});
try {
  cuenta.saldo();
} catch (error) {
  console.log(error.name); // => TypeError
}

const mapa = new Proxy(new Map([["a", 1]]), {});
try {
  mapa.get("a");
} catch (error) {
  console.log(error.name); // => TypeError
}

const { proxy, revoke } = Proxy.revocable({ a: 1 }, {});
console.log(proxy.a); // => 1
revoke();
try {
  proxy.a;
} catch (error) {
  console.log(error.name); // => TypeError
}
```

Por eso Vue 3 trata `Map` y `Set` con un manejador que llama a sus métodos con el objeto original como `this`. `Proxy.revocable` crea un *proxy* que se puede desactivar para siempre: sirve para dar acceso temporal a un objeto y retirarlo.

Otros dos avisos:

- **Identidad**: `proxy !== objetivo`; si guardas uno en un `Set`, no encontrarás el otro (Vue tiene `toRaw()` para eso).
- **Rendimiento**: cada operación es una llamada a función, y las cachés en línea de V8 (capítulo 4) no pueden especializar el acceso. En mis pruebas con Node 24 y 26, leer una propiedad en bucle a través de un *proxy* con trampa `get` fue decenas de veces más lento que sobre el objeto normal. Úsalos en las fronteras (estado de la interfaz, configuración), no en un bucle de cálculo.

Ojo al depurar: en Node 26, `console.log(proxy)` imprime `Proxy(Clase {…})`; en Node 24 solo imprimía el objetivo.

## Reactividad con `Proxy`: cómo lo hacen Vue 3 y MobX

Un sistema reactivo necesita dos cosas: saber **qué datos lee** cada efecto (un renderizado, un `computed`) y enterarse **cuándo cambian**. Con `Proxy`, las dos son trampas: `get` registra la dependencia (*track*) y `set` avisa a quien dependa de esa propiedad (*trigger*). Es, en miniatura, lo que hace el paquete `@vue/reactivity` de Vue 3:

```js
let efectoActivo = null;
const dependencias = new WeakMap(); // objetivo -> Map(clave -> Set(efectos))
const proxies = new WeakMap(); // objetivo -> su proxy, para no crear dos

function track(objetivo, clave) {
  if (efectoActivo === null) return;
  if (!dependencias.has(objetivo)) dependencias.set(objetivo, new Map());
  const porClave = dependencias.get(objetivo);
  if (!porClave.has(clave)) porClave.set(clave, new Set());
  porClave.get(clave).add(efectoActivo);
}

function trigger(objetivo, clave) {
  for (const efecto of dependencias.get(objetivo)?.get(clave) ?? []) efecto();
}

function reactive(objeto) {
  if (proxies.has(objeto)) return proxies.get(objeto);
  const proxy = new Proxy(objeto, {
    get(obj, clave, receptor) {
      track(obj, clave);
      const valor = Reflect.get(obj, clave, receptor);
      return typeof valor === "object" && valor !== null ? reactive(valor) : valor;
    },
    set(obj, clave, valor, receptor) {
      const anterior = obj[clave];
      const ok = Reflect.set(obj, clave, valor, receptor);
      if (!Object.is(anterior, valor)) trigger(obj, clave);
      return ok;
    },
  });
  proxies.set(objeto, proxy);
  return proxy;
}

function effect(fn) {
  const ejecutar = () => {
    efectoActivo = ejecutar;
    try {
      fn();
    } finally {
      efectoActivo = null;
    }
  };
  ejecutar();
}

const estado = reactive({ contador: 0, usuario: { nombre: "ana" } });
const pantalla = [];
effect(() => pantalla.push(`contador = ${estado.contador}`));
effect(() => pantalla.push(`hola, ${estado.usuario.nombre}`));

estado.contador++;
estado.contador = 1; // mismo valor: no avisa
estado.usuario.nombre = "eva";
console.log(pantalla); // => [ 'contador = 0', 'hola, ana', 'contador = 1', 'hola, eva' ]
console.log(estado.usuario === estado.usuario); // => true
```

Detalles que copian los sistemas reales:

- La reactividad es **profunda y perezosa**: `estado.usuario` se envuelve al leerlo. El `WeakMap` da siempre el mismo *proxy* para un objeto sin impedir que el recolector lo libere (capítulo 5).
- `Object.is` evita avisos si el valor no cambia, y `track` solo registra dentro de un efecto.

Le faltan cosas que verás en el proyecto del capítulo 13: limpiar dependencias obsoletas, evitar *glitches* y agrupar cambios. MobX 6 usa la misma idea con `observable`, y Valtio la lleva a React.

## Por qué React no usa `Proxy`

React tomó el camino contrario: **inmutabilidad y comparación por referencia**. No vigila tus objetos; tú le das un objeto nuevo con `setState`, y React decide si algo ha cambiado comparando con `Object.is` el valor anterior y el nuevo (y las dependencias de `useEffect` y `useMemo`, una a una).

```js
const estado = { items: [1] };
const mutado = estado;
mutado.items.push(2);
console.log(Object.is(estado, mutado)); // => true

const nuevo = { ...estado, items: [...estado.items, 3] };
console.log(Object.is(estado, nuevo)); // => false
console.log(Object.is(estado.items, nuevo.items)); // => false
```

Si mutas el estado y llamas a `setEstado(estado)`, React ve la misma referencia y no vuelve a renderizar: el bug típico de quien llega de Vue. A cambio, comparar referencias cuesta lo mismo sea cual sea el tamaño del objeto, los objetos siguen siendo normales y cada renderizado ve una «foto» consistente del estado, algo que necesita el renderizado concurrente.

El `Proxy` vuelve a aparecer por la puerta de atrás: **Immer** (el que usa Redux Toolkit) te da un borrador envuelto en un *proxy*, registra lo que mutas y construye con eso un objeto nuevo e inmutable que comparte con el anterior todo lo que no tocaste.

## Los *well-known symbols*

La otra forma de metaprogramar son los **símbolos bien conocidos**: símbolos predefinidos (`Symbol.iterator`, `Symbol.toPrimitive`…) que la especificación consulta en operaciones concretas. Si tu objeto tiene un método con esa clave, el lenguaje lo usa. En Node 24 y 26 son quince:

| Símbolo | Lo consulta |
|---|---|
| `Symbol.iterator`, `Symbol.asyncIterator` | `for…of`, *spread*, `for await` (capítulo 9) |
| `Symbol.toPrimitive` | la conversión a primitivo (`+obj`, `` `${obj}` ``, `==`; capítulo 3) |
| `Symbol.toStringTag` | `Object.prototype.toString` |
| `Symbol.hasInstance` | `instanceof` (capítulo 8) |
| `Symbol.species` | métodos que crean objetos derivados (`map`, `filter`, `then`) |
| `Symbol.isConcatSpreadable` | `Array.prototype.concat` |
| `Symbol.match`, `matchAll`, `replace`, `search`, `split` | los métodos de *string* que aceptan un patrón |
| `Symbol.unscopables` | la sentencia `with` |
| `Symbol.dispose`, `Symbol.asyncDispose` | `using` y `await using` (capítulo 12) |

Tres ejemplos en uno:

```js
class Dinero {
  constructor(centimos) {
    this.centimos = centimos;
  }
  [Symbol.toPrimitive](pista) {
    if (pista === "number") return this.centimos / 100;
    return `${(this.centimos / 100).toFixed(2)} €`;
  }
  get [Symbol.toStringTag]() {
    return "Dinero";
  }
  static [Symbol.hasInstance](valor) {
    return typeof valor?.centimos === "number";
  }
}

const precio = new Dinero(1999);
console.log(+precio); // => 19.99
console.log(`${precio}`); // => 19.99 €
console.log(precio + ""); // => 19.99 €
console.log(Object.prototype.toString.call(precio)); // => [object Dinero]
console.log({ centimos: 5 } instanceof Dinero); // => true
```

La **pista** (*hint*) de `Symbol.toPrimitive` la pone la operación: `"number"` para el `+` unario, `"string"` para la plantilla y `"default"` para el `+` binario y `==`. `Symbol.toStringTag` es lo que hace que `Object.prototype.toString.call(new Map())` dé `[object Map]`. `Symbol.hasInstance` permite comprobaciones estructurales, pero abusar de ello confunde.

`Symbol.species` merece aparte. Cuando llamas a `map` sobre una subclase de `Array`, el resultado es de la subclase, porque `map` crea el resultado con `this.constructor[Symbol.species]`:

```js
class Lista extends Array {}
class ListaSimple extends Array {
  static get [Symbol.species]() {
    return Array;
  }
}

console.log(Lista.from([1, 2]).map((x) => x * 2) instanceof Lista); // => true
console.log(ListaSimple.from([1, 2]).map((x) => x * 2) instanceof ListaSimple); // => false
```

Es flexible, pero obliga a cada método nativo a consultar el símbolo, complica las optimizaciones (V8 mantiene «protectores» que detectan si alguien lo ha tocado) y ha causado fallos de seguridad. Hay una propuesta del TC39, en fase 1, para restringirlo; no lo uses en código nuevo.

## *Tagged templates*

Una plantilla normal (`` `hola ${nombre}` ``) se convierte en cadena en cuanto se evalúa. Una **plantilla etiquetada** (`` etiqueta`hola ${nombre}` ``) llama a la función `etiqueta` con las piezas separadas: un *array* con los trozos de texto y, aparte, los valores interpolados. La función decide qué devolver, y no tiene por qué ser una cadena.

```js
function piezas(textos, ...valores) {
  return { textos: [...textos], valores };
}

console.log(piezas`a${1}b${2}`); // => { textos: [ 'a', 'b', '' ], valores: [ 1, 2 ] }

const etiqueta = (textos) => textos;
const plantilla = () => etiqueta`hola ${"x"}`;
console.log(plantilla() === plantilla()); // => true
console.log(Object.isFrozen(plantilla())); // => true
console.log(plantilla().raw); // => [ 'hola ', '' ]

const latex = (textos) => [textos[0], textos.raw[0]];
console.log(latex`\unicode`); // => [ undefined, '\\unicode' ]
console.log(String.raw`C:\nuevo\tabla`); // => C:\nuevo\tabla
```

Tres garantías de la especificación que hacen útil el mecanismo:

- Siempre hay un trozo de texto más que valores (puede ser `''`), así que se reconstruye intercalando.
- El *array* de textos está **congelado** y es **el mismo objeto** cada vez que se evalúa esa plantilla en ese punto del código (`GetTemplateObject` lo guarda por posición). Una librería puede usarlo como clave de un `WeakMap` para analizar la plantilla una sola vez, como hace lit-html.
- `textos.raw` guarda el texto sin interpretar los escapes. Desde ES2018, un escape no válido (el `\u` de `\unicode`) no es error en una plantilla etiquetada: el texto «cocinado» queda `undefined`.

El ejemplo con más impacto en tu trabajo diario es SQL. Como la etiqueta recibe los valores **separados** del texto, puede generar una consulta parametrizada en vez de concatenar:

```js
function sql(textos, ...valores) {
  const texto = textos.reduce((consulta, trozo, i) => `${consulta}$${i}${trozo}`);
  return { texto, valores };
}

const id = "1; DROP TABLE usuarios";
const consulta = sql`SELECT * FROM usuarios WHERE id = ${id} AND activo = ${true}`;
console.log(consulta.texto); // => SELECT * FROM usuarios WHERE id = $1 AND activo = $2
console.log(consulta.valores); // => [ '1; DROP TABLE usuarios', true ]
```

El valor peligroso nunca llega al texto de la consulta: viaja aparte, como los parámetros de psycopg en *Bases de datos relacionales por dentro*. Lo hacen el paquete `postgres` o `$queryRaw` de Prisma. Al revisar código generado por IA, entre `` sql`… ${id}` `` y `` `… ${id}` `` hay tres letras de diferencia y una inyección SQL.

Python 3.14 incorporó la misma idea con las *template strings* (PEP 750): `t"hola {nombre}"` no produce una cadena sino un objeto `Template` con `strings` y `values` separados, pensado exactamente para SQL y HTML seguros.

## Comparación con Python

| Python (*Python por dentro*, capítulo 12) | JavaScript |
|---|---|
| `__getattr__` (solo atributos que faltan) | trampa `get` que mira primero `Reflect.has` |
| `__getattribute__` (todas las lecturas) | trampa `get` |
| `__setattr__`, `__delattr__` | trampas `set`, `deleteProperty` |
| `__call__` | trampa `apply` (solo si el objetivo es una función) |
| descriptores (`property`) | propiedades de acceso (*getters*/*setters*, capítulo 4) |
| metaclases, `__init_subclass__` | no existen; la trampa `construct`, bloques `static` y los decoradores |

En Python el comportamiento vive en la **clase**; en JavaScript, el `Proxy` envuelve **un objeto** y el original sigue sin trampas. No hay metaclases: una clase es una función (capítulo 8) y lo más parecido es interceptar su `[[Construct]]` o usar **decoradores**. Los decoradores de clase están en fase 2.7 del TC39: TypeScript y Babel ya los transforman, pero V8 (Node 24 y 26) todavía da `SyntaxError` con `@decorador`.

## Resumen

- Las operaciones sobre objetos son **métodos internos** (`[[Get]]`, `[[Set]]`…). `Proxy` crea un objeto exótico cuyos métodos internos llaman a trece **trampas**; una línea puede disparar varias.
- Dentro de una trampa, usa `Reflect` con el **receptor**, para que los *getters* no esquiven al *proxy*. Si `set` devuelve `false`, en modo estricto la asignación lanza `TypeError`.
- Tras cada trampa se comprueban **invariantes**: un *proxy* no puede mentir sobre lo que el objetivo hizo irreversible.
- Un *proxy* no atraviesa slots internos (`Map`, `Date`) ni campos `#privados`, no es idéntico a su objetivo y es bastante más lento.
- Vue 3 y MobX registran dependencias en `get` y avisan en `set`. React prefiere inmutabilidad y `Object.is`; Immer usa `Proxy` para producir objetos inmutables.
- Los **well-known symbols** son ganchos del lenguaje (`toPrimitive`, `toStringTag`, `hasInstance`, `iterator`…); `species`, mejor no tocarlo.
- Las **tagged templates** reciben textos (congelados, mismo objeto en cada evaluación, con `raw`) y valores por separado: la base del SQL seguro con plantillas.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué esta trampa rompe el operador <code>in</code> y <code>Object.keys</code> para las propiedades ocultas solo a medias? <code>new Proxy(obj, { get: (o, k) =&gt; k.startsWith("_") ? undefined : o[k] })</code></summary>

Porque solo intercepta `[[Get]]`; lo demás pasa directo al objetivo. `"_secreto" in proxy` usa `[[HasProperty]]` (trampa `has`) y da `true`; `Object.keys(proxy)` usa `[[OwnPropertyKeys]]` y lista `_secreto`; `Object.getOwnPropertyDescriptor` devuelve el descriptor con el valor dentro. Ocultar de verdad exige también `has`, `ownKeys` y `getOwnPropertyDescriptor`.

Hay más fallos: `k.startsWith` lanza `TypeError` si la clave es un símbolo (por ejemplo, `Symbol.toStringTag`), y `o[k]` ignora el receptor, así que un *getter* leería lo oculto sin pasar por la trampa. Y si `_secreto` fuera no configurable y no escribible, devolver `undefined` violaría una invariante.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe <code>soloLectura(obj)</code>: un <code>Proxy</code> profundo que impida asignar, borrar o definir propiedades a cualquier nivel, sin congelar el objeto original.</summary>

```js
function soloLectura(objeto) {
  return new Proxy(objeto, {
    get(obj, clave, receptor) {
      const valor = Reflect.get(obj, clave, receptor);
      return typeof valor === "object" && valor !== null ? soloLectura(valor) : valor;
    },
    set: () => false,
    deleteProperty: () => false,
    defineProperty: () => false,
  });
}

const original = { servidor: { puerto: 8000 } };
const vista = soloLectura(original);
try {
  vista.servidor.puerto = 1;
} catch (error) {
  console.log(error.name); // => TypeError
}
console.log(Reflect.deleteProperty(vista, "servidor")); // => false
original.servidor.puerto = 9000;
console.log(vista.servidor.puerto); // => 9000
```

`get` envuelve los objetos anidados al leerlos: la protección es profunda sin recorrer nada por adelantado. Las trampas de escritura devuelven `false`, que en modo estricto convierte la asignación en `TypeError`. El original sigue siendo modificable y la vista lo refleja: es una **vista**, no una copia, y no viola invariantes porque el objetivo sigue siendo configurable. Mejorable: cada lectura crea un *proxy* nuevo (`vista.servidor !== vista.servidor`); un `WeakMap` como el de la reactividad lo arregla.
</details>

<details class="ej" markdown="1">
<summary>3. En una revisión encuentras una llamada a <code>db.query</code> con una plantilla sin etiqueta que mete <code>${cliente}</code> entre comillas simples dentro del SQL. El autor dice que «ya usa plantillas». ¿Qué le contestas y cómo lo arreglas con una etiqueta?</summary>

```javascript
db.query(`SELECT * FROM pedidos WHERE cliente = '${cliente}'`);
```

Que es una plantilla **sin etiqueta**: JavaScript la convierte en cadena antes de llamar a `query`, que recibe el valor ya pegado. Si `cliente` vale `x' OR '1'='1`, salen todos los pedidos. Con una etiqueta, los valores llegan aparte y van como parámetros:

```js
function sql(textos, ...valores) {
  return { texto: textos.reduce((acc, trozo, i) => `${acc}$${i}${trozo}`), valores };
}

const cliente = "x' OR '1'='1";
const consulta = sql`SELECT * FROM pedidos WHERE cliente = ${cliente}`;
console.log(consulta.texto); // => SELECT * FROM pedidos WHERE cliente = $1
console.log(consulta.valores); // => [ "x' OR '1'='1" ]
```

La base de datos trata el valor como dato, nunca como SQL. La corrección es `` db.query(sql`… WHERE cliente = ${cliente}`) `` (o `db.query("… = $1", [cliente])`), sin comillas alrededor del parámetro.
</details>
