# Colecciones y datos

Durante años, JavaScript tuvo una sola estructura de datos de verdad: el objeto. Servía de diccionario, de registro, de conjunto y de caché, y cada uso venía con su trampa. Los datos binarios se manejaban con cadenas, las fechas con un objeto copiado de Java en 1995 y las copias con `JSON.parse(JSON.stringify(x))`.

Hoy hay una herramienta para cada cosa. En este capítulo vas a ver qué garantiza cada una, cómo está hecha por dentro y qué cambia entre Node 24 y Node 26, para elegir bien y detectar el código (tuyo o de una IA) que sigue usando el apaño de siempre.

## `Map` y `Set` frente a objetos

Un objeto usado como diccionario tiene tres problemas de diseño. Las claves solo pueden ser cadenas o símbolos: todo lo demás pasa por `ToPropertyKey`, así que `obj[1]` y `obj["1"]` son la misma entrada y dos objetos distintos como clave acaban en `"[object Object]"`. Hereda de `Object.prototype`, así que `"toString" in obj` es `true`, y la clave `"__proto__"` no crea una propiedad propia, sino que intenta cambiar el prototipo (la raíz del *prototype pollution*, capítulo 22). Y el orden de las claves está garantizado, pero no es el de inserción: primero los índices enteros en orden ascendente y luego el resto por orden de creación (capítulo 4).

```js
const obj = {};
obj["__proto__"] = "valor";
console.log(Object.keys(obj)); // => []
console.log(Object.keys({ b: 1, 2: 1, a: 1, 1: 1 })); // => [ '1', '2', 'b', 'a' ]

const mapa = new Map([["__proto__", "valor"]]);
console.log(mapa.size); // => 1
```

`Map` resuelve las tres cosas. Las claves pueden ser **cualquier valor**, comparadas con *SameValueZero*: como `===`, salvo que `NaN` es igual a sí mismo (y `+0` y `-0` son la misma clave). Los objetos se comparan por identidad. El orden de iteración es **siempre el de inserción** y `size` es una propiedad.

```js
const m = new Map();
m.set(NaN, "no es un número");
m.set(-0, "cero");
m.set({ id: 1 }, "objeto");

console.log(m.get(NaN)); // => no es un número
console.log(m.get(0)); // => cero
console.log(m.get({ id: 1 })); // => undefined
```

El último `get` devuelve `undefined` porque `{ id: 1 }` es otro objeto, igual que para el `Object.is` con el que React compara. JavaScript no tiene el *hashable* de Python (una tupla como clave): para una clave compuesta, construye una cadena estable (`` `${usuario}|${fecha}` ``). `Set` es lo mismo sin valores: elementos únicos según *SameValueZero*, en orden de inserción (`[...new Set(lista)]` quita duplicados).

### Por dentro: tablas hash deterministas

La especificación solo exige que las operaciones sean, de media, sublineales y que se itere en orden de inserción. V8 usa una **tabla hash ordenada** (`OrderedHashMap` y `OrderedHashSet` en su código), basada en las tablas deterministas de Tyler Close: las entradas van en un *array* en orden de llegada y aparte hay cubos que apuntan a ellas; borrar deja un hueco que se compacta al crecer. Es la misma idea del `dict` de CPython desde la 3.6 (capítulo 8 de *Python por dentro*): el orden sale gratis.

Un objeto, en cambio, vive con *hidden classes* y cachés en línea (capítulo 4). Con claves fijas (`{ id, nombre, email }`), V8 lo optimiza mucho mejor que un `Map`; con claves que se añaden y borran sin parar, acaba en modo diccionario y pierde esa ventaja. La regla práctica:

- **Objeto** para registros con forma fija (una *dataclass* de Python) y para lo que vaya a JSON.
- **`Map`** para diccionarios de verdad: claves dinámicas o que no son cadenas, muchas inserciones y borrados, o cuando necesites `size` y el orden de inserción.

Si tienes que usar un objeto como diccionario (porque viene de JSON), créalo con `Object.create(null)` y consulta con `Object.hasOwn(obj, clave)`, no con `in`.

## Agrupar: `groupBy` y `getOrInsert`

Agrupar una lista por un criterio se escribía con un `reduce` difícil de leer. Desde ES2024 hay dos funciones estáticas que aceptan cualquier iterable:

```js
const pedidos = [
  { id: 1, estado: "pagado", total: 30 },
  { id: 2, estado: "pendiente", total: 15 },
  { id: 3, estado: "pagado", total: 20 },
];

const porEstado = Object.groupBy(pedidos, (p) => p.estado);
console.log(porEstado.pagado.map((p) => p.id)); // => [ 1, 3 ]
console.log(Object.getPrototypeOf(porEstado)); // => null

const porTramo = Map.groupBy(pedidos, (p) => (p.total >= 20 ? "grande" : "pequeño"));
console.log(porTramo.get("grande").length); // => 2
```

Son **estáticas** porque un método `group` en los *arrays* rompía webs antiguas. `Object.groupBy` devuelve un objeto con **prototipo `null`**, para que una clave como `"constructor"` no choque con nada heredado. `Map.groupBy` sirve cuando la clave no es una cadena.

El otro patrón típico es «si no existe, créalo; luego modifícalo». ES2026 incluye la propuesta *Upsert*: `Map.prototype.getOrInsert(clave, porDefecto)` y `getOrInsertComputed(clave, función)` (también en `WeakMap`). Está en Node 26, pero **no en Node 24**, así que este ejemplo no se ejecuta en el comprobador:

```javascript
// Solo Node 26 (y Chrome 145, Firefox 144)
const visitas = new Map();
for (const ruta of ["/a", "/b", "/a"]) {
  visitas.set(ruta, visitas.getOrInsert(ruta, 0) + 1);
}
console.log(visitas);

const porAutor = new Map();
porAutor.getOrInsertComputed("ana", () => []).push("post 1");
porAutor.getOrInsertComputed("ana", () => []).push("post 2");
console.log(porAutor);
```

```text
Map(2) { '/a' => 2, '/b' => 1 }
Map(1) { 'ana' => [ 'post 1', 'post 2' ] }
```

`getOrInsertComputed` solo llama a la función si falta la clave: es el `dict.setdefault` de Python, pero perezoso. En Node 24, `has` + `set` a mano.

## Operaciones de conjuntos

En Python, `a | b`, `a & b` y `a - b` existen desde siempre; en JavaScript había que escribirlas con `filter` y `has`. ES2025 añadió siete métodos a `Set.prototype`, disponibles en Node 24 y 26:

```js
const frontend = new Set(["ana", "luis", "marta"]);
const backend = new Set(["marta", "pedro"]);

console.log(frontend.union(backend)); // => Set(4) { 'ana', 'luis', 'marta', 'pedro' }
console.log(frontend.intersection(backend)); // => Set(1) { 'marta' }
console.log(frontend.difference(backend)); // => Set(2) { 'ana', 'luis' }
console.log(frontend.symmetricDifference(backend)); // => Set(3) { 'ana', 'luis', 'pedro' }
console.log(new Set(["ana"]).isSubsetOf(frontend)); // => true
console.log(frontend.isDisjointFrom(backend)); // => false
```

Todos devuelven un `Set` nuevo. El argumento basta con que sea *set-like*: que tenga `size`, `has` y `keys`. Un `Map` cumple (sus claves hacen de elementos); un *array* no, y `a.union([1, 2])` lanza `TypeError`.

La especificación elige el algoritmo según los tamaños para no recorrer el conjunto grande sin necesidad. En `intersection`, si el receptor es mayor, recorre el argumento, así que **el orden del resultado depende de cuál era más pequeño**:

```js
console.log(new Set([5, 4, 3, 2, 1]).intersection(new Set([1, 2]))); // => Set(2) { 1, 2 }
console.log(new Set([2, 1]).intersection(new Set([1, 2, 3]))); // => Set(2) { 2, 1 }
```

Si el orden importa, ordena después.

## `WeakMap` como caché

Un `Map` mantiene vivas sus claves: si guardas datos derivados de objetos, esos objetos nunca se liberan (capítulo 5). En un `WeakMap` la clave **no** cuenta para la alcanzabilidad: cuando el objeto deja de ser alcanzable desde otro sitio, la entrada desaparece con él. Por eso solo admite objetos (y símbolos no registrados) como clave y no tiene `size` ni se puede recorrer: su contenido depende de cuándo pase el recolector, y la especificación no quiere que eso sea observable.

```js
const cache = new WeakMap();
let calculos = 0;

function total(pedido) {
  if (!cache.has(pedido)) {
    calculos++;
    cache.set(pedido, pedido.lineas.reduce((s, l) => s + l.precio * l.unidades, 0));
  }
  return cache.get(pedido);
}

const pedido = { lineas: [{ precio: 10, unidades: 2 }, { precio: 5, unidades: 1 }] };
console.log(total(pedido), total(pedido), calculos); // => 25 25 1
```

Con estado inmutable, como en React o Redux, la caché nunca se queda obsoleta: un objeto nuevo es una clave nueva.

## Datos binarios: `ArrayBuffer`, *typed arrays* y `DataView`

Para trabajar con bytes (un fichero, un paquete de red, WebAssembly), JavaScript separa la memoria de la forma de leerla. Un **`ArrayBuffer`** es un bloque de bytes sin tipo que no se lee directamente. Encima pones **vistas**: un *typed array* (`Uint8Array`, `Int16Array`, `Float32Array`, `BigInt64Array`… y desde ES2025 `Float16Array`) interpreta los bytes como números de un tipo fijo, y varias vistas pueden compartir el mismo *buffer*.

```js
const buffer = new ArrayBuffer(4);
const bytes = new Uint8Array(buffer);
const palabras = new Uint16Array(buffer);

bytes[0] = 1;
bytes[1] = 1;
console.log(palabras[0]); // => 257
console.log(new Uint8Array([256, 257, -1])); // => Uint8Array(3) [ 0, 1, 255 ]
console.log(new Uint8ClampedArray([300, -5])); // => Uint8ClampedArray(2) [ 255, 0 ]
```

Un *typed array* tiene longitud fija y elementos del tipo declarado: en un `Uint8Array`, `256` se guarda como `0` (módulo 256); `Uint8ClampedArray` satura. Los datos van contiguos, sin huecos (capítulo 4), como en un `memoryview` de Python.

El `257` delata algo que se deja a la plataforma: el **orden de bytes** (*endianness*). En x86 y ARM habituales es *little-endian*, el byte menos significativo primero, así que `[1, 1]` como `Uint16` es `1 + 1·256`. Si el formato lo fija un protocolo, usa **`DataView`**, que lee y escribe cualquier tipo en cualquier posición con el orden explícito (por defecto, *big-endian*):

```js
const vista = new DataView(new ArrayBuffer(4));
vista.setUint32(0, 0x12345678);

console.log(new Uint8Array(vista.buffer)); // => Uint8Array(4) [ 18, 52, 86, 120 ]
console.log(vista.getUint32(0, true).toString(16)); // => 78563412
```

Desde ES2024, un `ArrayBuffer` puede ser **redimensionable** hasta un máximo, y las vistas creadas sin longitud siguen su tamaño. Y `transfer()` mueve el contenido a un *buffer* nuevo y deja el original **desconectado** (*detached*), lo mismo que ocurre al transferirlo a un *worker* (capítulo 17):

```js
const buf = new ArrayBuffer(4, { maxByteLength: 16 });
const vista = new Uint8Array(buf);
buf.resize(8);
console.log(vista.length); // => 8

const nuevo = buf.transfer();
console.log(buf.byteLength, buf.detached, nuevo.byteLength); // => 0 true 8
```

Para crecer sin mover los datos, V8 reserva memoria virtual hasta `maxByteLength` (detalle de implementación).

## Base64 y hexadecimal con `Uint8Array`

`btoa` y `atob` vienen del navegador, no del lenguaje, trabajan con «cadenas binarias» (un carácter por byte) y fallan fuera de Latin-1; en Node se usaba `Buffer`, que no existe en el navegador. ES2026 incluye *Uint8Array to/from Base64*: `toBase64`, `toHex`, `Uint8Array.fromBase64`, `Uint8Array.fromHex` y `setFromBase64`/`setFromHex`. Están en Node 26 y **no** en Node 24:

```javascript
// Solo Node 26 (y Chrome 140, Firefox 133, Safari 18.2)
const bytes = new TextEncoder().encode("¡Hola!");
console.log(bytes.toBase64());
console.log(bytes.toBase64({ alphabet: "base64url", omitPadding: true }));
console.log(bytes.toHex());
console.log(new TextDecoder().decode(Uint8Array.fromBase64("wqFIb2xhIQ==")));
try {
  Uint8Array.fromBase64("no válido!");
} catch (error) {
  console.log(error.name);
}
```

```text
wqFIb2xhIQ==
wqFIb2xhIQ
c2a1486f6c6121
¡Hola!
SyntaxError
```

Base64 codifica **bytes**, no texto: primero `TextEncoder` pasa el texto a UTF-8 («¡» ocupa dos bytes, `c2 a1`; capítulo 20). El alfabeto `base64url` es el de las URL y los JWT (`-` y `_` en vez de `+` y `/`). En Node 24, el camino sigue siendo `Buffer`:

```js
const b64 = Buffer.from("¡Hola!", "utf8").toString("base64");
console.log(b64); // => wqFIb2xhIQ==
console.log(Buffer.from(b64, "base64").toString("utf8")); // => ¡Hola!
```

## JSON a fondo: lo que se pierde por el camino

`JSON.stringify` no serializa JavaScript: convierte a un formato con seis tipos (objeto, *array*, cadena, número, booleano y `null`). Lo demás se transforma o se pierde, a menudo en silencio:

```js
const datos = {
  a: undefined,
  b: () => 1,
  c: NaN,
  d: new Date(Date.UTC(2026, 10, 30)),
  e: new Map([[1, 2]]),
  f: [undefined],
  g: Symbol("s"),
};
console.log(JSON.stringify(datos)); // => {"c":null,"d":"2026-11-30T00:00:00.000Z","e":{},"f":[null]}

try {
  JSON.stringify({ n: 1n });
} catch (error) {
  console.log(error.name); // => TypeError
}
```

`undefined`, funciones y símbolos desaparecen (en un *array*, pasan a `null` para no mover los índices); `NaN` e `Infinity` acaban en `null`. Un `Map` o un `Set` salen como `{}` (no tienen propiedades propias enumerables): el error clásico al guardar estado en `localStorage`. La fecha se convierte en cadena porque existe `Date.prototype.toJSON`, y al volver sigue siendo una cadena. Y `BigInt` lanza un error a propósito: mejor fallar que perder precisión sin avisar.

Tienes tres puntos de control: un método `toJSON` en el objeto; el *replacer*, segundo argumento de `stringify`, que se llama con `(clave, valor)` para cada valor (o es una lista de claves permitidas); y el *reviver*, segundo argumento de `parse`, que recorre el resultado de dentro afuera y permite reconstruir tipos (el ejercicio 2 lo usa). Es lo mismo que `default=` y `object_hook` en el `json` de Python.

### Números grandes y el texto fuente

`JSON.parse` convierte los números en `number` (un *double*, capítulo 3), exacto solo hasta `Number.MAX_SAFE_INTEGER` (2⁵³ − 1). Un id de 64 bits de un *backend* en Go o Java se corrompe al leerlo sin que nadie se entere:

```js
console.log(JSON.parse("12345678901234567890")); // => 12345678901234567000
console.log(JSON.parse('{"id": 9007199254740993}').id); // => 9007199254740992
```

La solución de siempre era mandar los ids como cadenas. ES2026 incorpora *JSON.parse source text access*: el *reviver* recibe un tercer argumento con el texto original de cada primitivo en `contexto.source`, y `JSON.rawJSON(texto)` crea un valor que `stringify` escribe tal cual. Ambos están ya en Node 24 y 26:

```js
const json = '{"id": 12345678901234567890, "nombre": "ana"}';
const objeto = JSON.parse(json, (clave, valor, contexto) =>
  clave === "id" ? BigInt(contexto.source) : valor);
console.log(objeto.id); // => 12345678901234567890n

const salida = JSON.stringify({ id: objeto.id }, (clave, valor) =>
  typeof valor === "bigint" ? JSON.rawJSON(valor.toString()) : valor);
console.log(salida); // => {"id":12345678901234567890}
```

`JSON.rawJSON` solo acepta el texto de un primitivo JSON válido, para que no puedas inyectar estructura en la salida.

## Copias: superficial, profunda y `structuredClone`

El *spread* (`{ ...obj }`, `[...lista]`) y `Object.assign` hacen copias **superficiales**, como `copy.copy` en Python (capítulo 4 de *Python por dentro*): el contenedor es nuevo, pero lo de dentro se comparte. Es lo que hace el `setState` idiomático de React, y la razón de copiar cada nivel que cambias.

Para una copia **profunda**, `JSON.parse(JSON.stringify(x))` hereda todas las pérdidas de JSON que acabas de ver y falla con ciclos. La herramienta correcta es `structuredClone`, de la plataforma (la especificación HTML; Node la expone igual), que usa el **algoritmo de clonado estructurado** de `postMessage`. Sus reglas están en el capítulo 17; en resumen, copia `Date`, `Map`, `Set`, `RegExp`, *typed arrays*, errores y ciclos, las instancias de tus clases vuelven como objetos planos y las funciones, los nodos del DOM y los símbolos lanzan `DataCloneError`:

```js
const original = { fecha: new Date(Date.UTC(2026, 10, 30)), roles: new Set(["admin"]) };

const porJson = JSON.parse(JSON.stringify(original));
console.log(typeof porJson.fecha, porJson.roles); // => string {}

original.yoMismo = original;
const copia = structuredClone(original);
console.log(copia.fecha instanceof Date, copia.roles.has("admin")); // => true true
console.log(copia.yoMismo === copia, copia.roles !== original.roles); // => true true
```

Copia **datos**, no comportamiento; `copy.deepcopy` de Python sí conserva la clase porque reconstruye la instancia.

## `Date` y sus trampas

Un `Date` es solo un número: milisegundos desde el 1 de enero de 1970 UTC. El año, el mes o la hora se calculan al vuelo, **en la zona horaria del proceso** o en UTC según el método. De ahí sus problemas:

- **Los meses empiezan en 0**: `new Date(2026, 0, 31)` es el 31 de enero.
- **Es mutable**: `setMonth` cambia el objeto para todos los que lo comparten.
- **Desborda en silencio**: el 31 de enero más un mes es el 3 de marzo, porque el «31 de febrero» rueda.
- **`Date.parse` mezcla zonas**: una fecha ISO sola (`"2026-11-30"`) es UTC, pero con hora y sin zona (`"2026-11-30T00:00"`) es hora **local**. Cualquier otro formato depende del motor.

```js
const fin = new Date(2026, 0, 31);
fin.setMonth(fin.getMonth() + 1);
console.log(fin.getMonth(), fin.getDate()); // => 2 3

console.log(Date.parse("2026-11-30") === Date.UTC(2026, 10, 30)); // => true
console.log(new Date("2026-11-30T00:00").getTime() === new Date(2026, 10, 30).getTime()); // => true
```

La última trampa produce el bug de «en Madrid sale el día 30 y en México el 29» (ejercicio 3). El ejemplo da lo mismo en cualquier zona porque compara cada cadena con su construcción equivalente.

## `Temporal`

`Temporal` sustituye a `Date` tras casi una década de trabajo en el TC39. Es una propuesta terminada (fase 4) y, según la tabla de propuestas terminadas del TC39, se publica en **ES2027**, no en ES2026. Está en **Node 26** (V8 14.6), en Chrome desde la 144 y en Firefox desde la 139, y **no existe en Node 24**, así que los ejemplos van sin ejecutar, con la salida real de Node 26.

Cada concepto tiene su tipo: `Instant` (un punto exacto en el tiempo, sin zona), `ZonedDateTime` (un instante con zona IANA, que respeta los cambios de hora), `PlainDate`, `PlainTime` y `PlainDateTime` (fechas y horas «de pared», sin zona) y `Duration`. Todos son **inmutables** y los meses empiezan en 1:

```javascript
// Solo Node 26
const fecha = Temporal.PlainDate.from("2026-01-31");
console.log(fecha.add({ months: 1 }).toString());
try {
  Temporal.PlainDate.from({ year: 2026, month: 2, day: 30 }, { overflow: "reject" });
} catch (error) {
  console.log(error.name);
}
const hoy = Temporal.PlainDate.from("2026-11-30");
console.log(hoy.with({ day: 1 }).toString(), hoy.toString());
console.log(hoy.until("2027-02-14", { largestUnit: "months" }).toString());
console.log(hoy.toLocaleString("es-ES", { dateStyle: "full" }));
```

```text
2026-02-28
RangeError
2026-11-01 2026-11-30
P2M15D
lunes, 30 de noviembre de 2026
```

El 31 de enero más un mes da el 28 de febrero: `overflow` vale `"constrain"` por defecto (ajusta al último día válido) y con `"reject"` lanza `RangeError`. Las cadenas ISO se validan siempre de forma estricta: `PlainDate.from("2026-02-30")` lanza un error.

Donde más brilla es en la diferencia entre «un día» y «24 horas». En España, la madrugada del 29 de marzo de 2026 se adelanta el reloj:

```javascript
// Solo Node 26
const reunion = Temporal.ZonedDateTime.from("2026-03-28T10:00[Europe/Madrid]");
console.log(reunion.add({ days: 1 }).toString());
console.log(reunion.add({ hours: 24 }).toString());

const antiguo = new Date(Date.UTC(2026, 10, 30, 9));
console.log(antiguo.toTemporalInstant().toZonedDateTimeISO("America/New_York").toString());
```

```text
2026-03-29T10:00:00+02:00[Europe/Madrid]
2026-03-29T11:00:00+02:00[Europe/Madrid]
2026-11-30T04:00:00-05:00[America/New_York]
```

Es el modelo de `zoneinfo` en Python, pero con tipos separados en lugar de un `datetime` con `tzinfo` opcional. `Date.prototype.toTemporalInstant()` es el puente para migrar; si tienes que funcionar en Node 24, usa un *polyfill* que se cargue solo si `globalThis.Temporal` no existe.

## Resumen

- **Objetos** para registros de forma fija; **`Map`** para diccionarios: claves de cualquier tipo (*SameValueZero*), orden de inserción, `size` y sin herencia.
- **`Object.groupBy`** (prototipo `null`) y **`Map.groupBy`** son de ES2024; **`getOrInsert`** y **`getOrInsertComputed`**, de ES2026 y solo en Node 26.
- Los **métodos de conjuntos** de ES2025 aceptan objetos *set-like*; el orden de una intersección depende de los tamaños.
- **`ArrayBuffer`** es memoria cruda; los ***typed arrays*** la leen con el orden de bytes de la plataforma y **`DataView`** con el que elijas.
- **Base64 y hex en `Uint8Array`**: ES2026, solo Node 26; en Node 24, `Buffer`.
- **JSON** pierde `undefined`, funciones, símbolos, `Map`, `Set` y el tipo de las fechas, y rechaza `BigInt`. `contexto.source` y `JSON.rawJSON` (ES2026, Node 24 y 26) conservan números grandes.
- **`Date`**: meses desde 0, mutable, desborda y `Date.parse` mezcla UTC y hora local. **`Temporal`** (ES2027, Node 26) separa instantes, fechas de pared y fechas con zona.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué <code>new Set([{ id: 1 }, { id: 1 }]).size</code> vale 2, pero <code>new Set([NaN, NaN]).size</code> vale 1?</summary>

`Set` compara con *SameValueZero*. Para objetos es identidad: los dos literales crean dos objetos distintos, y no hay un `__eq__`/`__hash__` que puedas redefinir como en Python. Para `NaN`, *SameValueZero* hace una excepción a `===` y lo considera igual a sí mismo.

```js
console.log(new Set([{ id: 1 }, { id: 1 }]).size); // => 2
console.log(new Set([NaN, NaN]).size); // => 1
const porId = new Map([{ id: 1 }, { id: 1 }].map((u) => [u.id, u]));
console.log(porId.size); // => 1
```

Para quitar duplicados por contenido, elige tú la clave: un `Map` indexado por `id` se queda con un elemento por identificador.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe <code>aJSON(valor)</code> y <code>desdeJSON(texto)</code> que conserven <code>Map</code>, <code>Set</code> y <code>BigInt</code> en un viaje de ida y vuelta.</summary>

Marca cada tipo especial con un objeto etiquetado en el *replacer* y reconstrúyelo en el *reviver*:

```js
function aJSON(valor) {
  return JSON.stringify(valor, (clave, v) => {
    if (v instanceof Map) return { $map: [...v] };
    if (v instanceof Set) return { $set: [...v] };
    if (typeof v === "bigint") return { $bigint: v.toString() };
    return v;
  });
}

function desdeJSON(texto) {
  return JSON.parse(texto, (clave, v) => {
    if (v && typeof v === "object") {
      if (Array.isArray(v.$map)) return new Map(v.$map);
      if (Array.isArray(v.$set)) return new Set(v.$set);
      if (typeof v.$bigint === "string") return BigInt(v.$bigint);
    }
    return v;
  });
}

const estado = { usuarios: new Map([["ana", { visitas: 3n }]]), tags: new Set(["x"]) };
console.log(aJSON(estado)); // => {"usuarios":{"$map":[["ana",{"visitas":{"$bigint":"3"}}]]},"tags":{"$set":["x"]}}
const vuelta = desdeJSON(aJSON(estado));
console.log(vuelta.usuarios.get("ana").visitas, vuelta.tags instanceof Set); // => 3n true
```

Funciona porque el *reviver* va de dentro afuera: cuando llega a `{ $map: [...] }`, el `{ $bigint }` interior ya es un `BigInt`. Con datos de fuera, valida antes: cualquiera puede mandar un objeto con la clave `$map`.
</details>

<details class="ej" markdown="1">
<summary>3. Un endpoint de FastAPI devuelve <code>{"vence": "2026-12-01"}</code> y en el <i>frontend</i> alguien escribe <code>new Date(datos.vence).getDate()</code>. En Madrid sale 1 y en Ciudad de México, 30. ¿Por qué? Propón dos soluciones.</summary>

`Date.parse` trata una fecha ISO sin hora como **UTC**: el resultado es la medianoche UTC del 1 de diciembre. `getDate()` devuelve el día **en la zona local**: en Madrid (UTC+1) es la una de la madrugada del día 1; en Ciudad de México (UTC−6), las seis de la tarde del 30.

```js
console.log(new Date("2026-12-01").getUTCDate()); // => 1
const [anio, mes, dia] = "2026-12-01".split("-").map(Number);
const local = new Date(anio, mes - 1, dia);
console.log(local.getDate(), local.getMonth()); // => 1 11
```

1. Si es una fecha de calendario y no un instante, no la conviertas en medianoche UTC: trátala como cadena o construye la fecha **local** con sus componentes (ojo al `mes - 1`).
2. Con `Temporal` (Node 26, navegadores recientes o un *polyfill*), `Temporal.PlainDate.from(datos.vence).day` vale 1 en cualquier zona, porque un `PlainDate` no tiene zona.

En el *backend*, un instante va siempre con zona (`2026-12-01T00:00:00Z`): es el problema de los `datetime` «ingenuos» de Python.
</details>
