# Objetos por dentro

En JavaScript casi todo lo que no es un primitivo es un objeto: los *arrays*, las funciones, el `props` de un componente de React, el JSON que te devuelve tu API de FastAPI. Para el lenguaje, un objeto es algo muy sencillo: una colección de propiedades con nombre y atributos. Para el motor es un problema difícil: si cada objeto fuera un diccionario, leer `usuario.nombre` costaría una búsqueda por cadena en cada acceso.

En este capítulo vas a ver las dos caras: lo que **garantiza la especificación** (atributos, `freeze`, orden de las claves) y lo que **hace V8** para que vaya rápido (*hidden classes*, cachés en línea, modo diccionario, tipos de elementos). Lo segundo es detalle de implementación, pero explica por qué un `delete` inocente o un *array* con huecos pueden frenar tu código.

## Un objeto es una colección de propiedades

La especificación ECMAScript define un objeto como un conjunto de **propiedades**. Cada propiedad tiene una **clave**, que solo puede ser una cadena o un `Symbol` (los números se convierten a cadena: `obj[1]` y `obj["1"]` son la misma propiedad), y es de uno de dos tipos:

- **Propiedad de datos**: guarda un valor. Sus atributos son `[[Value]]`, `[[Writable]]`, `[[Enumerable]]` y `[[Configurable]]`.
- **Propiedad de acceso**: no guarda nada; tiene una función `[[Get]]` y otra `[[Set]]` que se ejecutan al leer o escribir. Comparte `[[Enumerable]]` y `[[Configurable]]`.

Los dobles corchetes son la notación de la especificación para lo interno, que no puedes tocar directamente. Lo que sí puedes hacer es pedir un **descriptor**, un objeto normal que describe esos atributos:

```js
const usuario = { nombre: "Ana" };
const desc = Object.getOwnPropertyDescriptor(usuario, "nombre");
console.log(desc); // => { value: 'Ana', writable: true, enumerable: true, configurable: true }
console.log(Object.getOwnPropertyDescriptor(usuario, "edad")); // => undefined
```

Además de sus propiedades, cada objeto tiene un **prototipo** (`[[Prototype]]`), del que hereda lo que no tenga propio (capítulo 8), y un indicador `[[Extensible]]` que dice si admite propiedades nuevas.

Todas las operaciones (`obj.x`, `delete obj.x`, `Object.keys`…) se definen como llamadas a **métodos internos** (`[[Get]]`, `[[Set]]`, `[[Delete]]`, `[[OwnPropertyKeys]]`…). Un **objeto ordinario** usa los algoritmos por defecto; uno **exótico** redefine alguno, como los *arrays* (por `length`) o los `Proxy` (capítulo 11).

## `defineProperty` y los atributos

Con `Object.defineProperty` creas o cambias una propiedad indicando sus atributos. Lo que no indiques vale `false`, al revés que con la asignación normal, donde todo vale `true`:

```js
const config = {};
Object.defineProperty(config, "version", { value: "2.1" });
console.log(Object.getOwnPropertyDescriptor(config, "version").writable); // => false
console.log(Object.keys(config)); // => []
console.log(JSON.stringify(config)); // => {}
console.log(config.version); // => 2.1
```

La propiedad existe, pero no es enumerable: no sale en `Object.keys`, `for…in`, `JSON.stringify` ni el *spread*. Así son los métodos de la biblioteca estándar, como `Array.prototype.map`.

Qué controla cada atributo:

- `writable: false`: la asignación no cambia el valor. En modo estricto lanza `TypeError`; fuera de él falla **en silencio**. Los módulos ESM y las clases van siempre en modo estricto (capítulo 1), así que en código moderno verás el error.
- `enumerable: false`: no aparece al enumerar, pero se puede leer.
- `configurable: false`: no se puede borrar ni cambiar sus atributos (salvo pasar `writable` de `true` a `false`, que solo endurece).

```js
const limites = {};
Object.defineProperty(limites, "max", { value: 100, enumerable: true });
try {
  limites.max = 5;
} catch (error) {
  console.log(error.name); // => TypeError
}
try {
  delete limites.max;
} catch (error) {
  console.log(error.name); // => TypeError
}
console.log(limites.max); // => 100
```

## *Getters* y *setters*

Una propiedad de acceso ejecuta código al leerla o escribirla. Se define con `get`/`set` en un literal o en una clase, o con `defineProperty`:

```js
const temperatura = {
  celsius: 20,
  get fahrenheit() {
    return this.celsius * 9 / 5 + 32;
  },
  set fahrenheit(f) {
    this.celsius = (f - 32) * 5 / 9;
  },
};
console.log(temperatura.fahrenheit); // => 68
temperatura.fahrenheit = 212;
console.log(temperatura.celsius); // => 100
const d = Object.getOwnPropertyDescriptor(temperatura, "fahrenheit");
console.log(typeof d.get, "value" in d); // => function false
```

Cumple el papel de `@property` en Python, con otro mecanismo. En Python, `property` es un **descriptor** que vive en la clase y que consulta el algoritmo de búsqueda de atributos (capítulo 12 de *Python por dentro*). En JavaScript, el *getter* es un tipo de propiedad en sí mismo; si lo defines en una clase, vive en el prototipo y se encuentra con la búsqueda normal. No hay un protocolo `__get__` que puedas implementar en un objeto cualquiera: para eso está `Proxy` (capítulo 11).

## `freeze`, `seal` y `preventExtensions`

Hay tres niveles para cerrar un objeto:

| Operación | Añadir | Borrar | Cambiar valores |
|---|---|---|---|
| `Object.preventExtensions(o)` | no | sí | sí |
| `Object.seal(o)` | no | no | sí |
| `Object.freeze(o)` | no | no | no |

Por dentro son simples. `preventExtensions` pone `[[Extensible]]` a `false`. `seal` hace eso y marca todas las propiedades propias como `configurable: false`. `freeze`, además, pone `writable: false` en las de datos (las de acceso siguen llamando a su `set`).

Lo importante es que **`freeze` es superficial**: congela las propiedades del objeto, no los objetos a los que apuntan.

```js
const estado = Object.freeze({ usuario: { nombre: "Ana" }, tags: ["a"] });
try {
  estado.usuario = null;
} catch (error) {
  console.log(error.name); // => TypeError
}
estado.usuario.nombre = "Eva";
estado.tags.push("b");
console.log(estado); // => { usuario: { nombre: 'Eva' }, tags: [ 'a', 'b' ] }
console.log(Object.isFrozen(estado), Object.isFrozen(estado.tags)); // => true false
```

React, en desarrollo, congela cada elemento y sus `props` para que mutarlos falle enseguida. Es como una tupla de Python que contiene una lista: la tupla no cambia, la lista sí.

## El orden de las claves

¿En qué orden salen las claves de `Object.keys`? Durante años fue «depende del motor»; hoy está fijado. El método `[[OwnPropertyKeys]]` de un objeto ordinario devuelve:

1. Las claves que son **índices de array** (`"0"`, `"7"`, `"42"`… hasta 2³² − 2), **en orden numérico ascendente**.
2. El resto de cadenas, **en orden de creación**.
3. Los `Symbol`, en orden de creación.

ES2015 fijó este orden para `Reflect.ownKeys` y `Object.getOwnPropertyNames`, y ES2020 lo extendió a `for…in`, `Object.keys` y `JSON.stringify`.

```js
const o = { b: 1, 2: "dos", a: 2, 1: "uno", "-1": "neg", "01": "cero-uno" };
o[Symbol("s")] = 3;
console.log(Object.keys(o)); // => [ '1', '2', 'b', 'a', '-1', '01' ]
console.log(Reflect.ownKeys(o).length); // => 7
console.log(JSON.stringify({ z: 1, 10: 1, 9: 1 })); // => {"9":1,"10":1,"z":1}
```

`"-1"` y `"01"` no son índices (un índice es la forma canónica de un entero no negativo), así que van con las cadenas normales.

La consecuencia práctica muerde a menudo: **un objeto indexado por ids numéricos pierde el orden de inserción**. Si tu API devuelve usuarios ordenados por fecha y los guardas en `porId[usuario.id]`, al recorrerlo salen ordenados por id. Si el orden importa, usa un `Map`, que conserva siempre el orden de inserción (capítulo 19). Los diccionarios de Python no tienen esta excepción (capítulo 8 de *Python por dentro*).

## *Hidden classes*: cómo evita V8 los diccionarios

Nada de lo que sigue está en la especificación: es cómo resuelve V8 el rendimiento. SpiderMonkey y JavaScriptCore usan ideas muy parecidas con otros nombres.

Los programas crean muchísimos objetos con **la misma forma** (mismas propiedades, mismo orden). V8 lo aprovecha separando el objeto en dos partes:

- La **forma** (en V8, ***map***; en SpiderMonkey, *shape*; en JavaScriptCore, *structure*; en general, *hidden class*): qué propiedades hay, con qué atributos y **en qué posición** se guarda cada valor. Se comparte entre todos los objetos con esa forma.
- Los **valores**, en posiciones fijas dentro del objeto.

Así, `usuario.nombre` se convierte en «si el *map* es el que espero, lee la posición 0», sin buscar ninguna cadena.

Los *maps* se construyen con **transiciones**. Un objeto vacío empieza con un *map* sin propiedades; al añadir `x`, V8 sigue (o crea) la transición «añadir `x`» hacia otro *map*; al añadir `y`, otra. Se forma un árbol: los objetos que reciben `x` y luego `y` acaban en el mismo *map*, pero los que reciben `y` y luego `x` van por otra rama.

Puedes verlo con los intrínsecos de V8, funciones internas que Node expone con `--allow-natives-syntax` (no son JavaScript estándar y cambian entre versiones; los de este capítulo funcionan igual en Node 24 y 26):

```js
// node: --allow-natives-syntax
class Punto {
  constructor(x, y) {
    this.x = x;
    this.y = y;
  }
}
const a = new Punto(1, 2);
const b = new Punto(3, 4);
console.log(%HaveSameMap(a, b)); // => true

const c = {};
c.y = 1;
c.x = 2;
const d = {};
d.x = 1;
d.y = 2;
console.log(%HaveSameMap(c, d)); // => false

b.z = 5;
console.log(%HaveSameMap(a, b)); // => false
```

Dos consejos: **inicializa todas las propiedades en el constructor, siempre en el mismo orden** (una clase o una función fábrica lo hace por ti), y **no añadas propiedades a unos objetos sí y a otros no**, porque cada variante es otra forma.

El *map* recuerda también la **representación** de cada campo: enteros pequeños (*Smi*, capítulo 3), números en coma flotante o referencias. Si un `Punto` guarda `1` en `x` y otro guarda `1.5`, V8 tiene que generalizar ese campo; en mis pruebas con Node 24 y 26, los dos objetos dejan de compartir *map* hasta que el primero se migra. Mantener estable el tipo de cada campo (un `precio` siempre número, nunca a veces cadena) ayuda al motor y a quien lee el código.

## Dónde se guardan los valores

Un objeto de V8 tiene, además del puntero al *map*, tres zonas:

- **Propiedades en el objeto** (*in-object*): huecos dentro del propio objeto. El acceso más rápido.
- **El almacén de propiedades** (*properties backing store*): un *array* aparte para las que no caben dentro.
- **Los elementos** (*elements*): otro almacén para las claves que son índices. Por eso V8 trata `obj[0]` de forma muy distinta a `obj.nombre`, aunque el objeto no sea un *array*.

¿Cuántos huecos reserva dentro? Al principio no lo sabe, así que usa ***slack tracking***: los primeros objetos de un constructor se crean con espacio de sobra y, tras unas cuantas construcciones, V8 encoge el tamaño a lo que se ha usado de verdad. Con `%DebugPrint` lo ves. Esta es una salida recortada de Node 26 para un `Punto` creado después de otros veinte, con dos propiedades añadidas fuera del constructor (las direcciones cambian en cada ejecución):

```text
DebugPrint: 0x14cc29cb5041: [JS_OBJECT_TYPE]
 - properties: 0x14cc29cb50d1 <PropertyArray[3]>
    #x: 1 (const data field 0, attrs: [WEC]) @ Any, location: in-object
    #y: 2 (const data field 1, attrs: [WEC]) @ Any, location: in-object
    #z: 3 (const data field 2, attrs: [WEC]) @ Any, location: properties[0]
    #w: 4 (const data field 3, attrs: [WEC]) @ Any, location: properties[1]
 - inobject properties: 2
```

`x` e `y` están dentro del objeto; `z` y `w`, en el almacén aparte. `[WEC]` son los atributos (*writable*, *enumerable*, *configurable*), que guarda el *map* una sola vez para todos los objetos con esa forma.

## Cachés en línea: por qué importa la forma

Las formas solo sirven si el código que accede a las propiedades las aprovecha. Eso lo hacen las **cachés en línea** (*inline caches*, IC). Cada punto del código donde se lee o escribe una propiedad (cada `p.x` del texto fuente) tiene una entrada en el ***feedback vector*** de su función (capítulo 2). La primera vez, V8 hace la búsqueda completa y apunta «para el *map* M, `x` está en la posición 0». Las siguientes, si el objeto trae el *map* M, se la salta.

Según cuántas formas vea cada punto, la caché es:

- **Monomórfica**: una sola forma. El caso ideal: Maglev y TurboFan pueden compilar el acceso a una comprobación del *map* y una lectura de memoria.
- **Polimórfica**: unas pocas (en Node 24 y 26, hasta 4, según la opción `--max-valid-polymorphic-map-count`). Se comprueban por turnos.
- **Megamórfica**: demasiadas. V8 renuncia a la caché local y usa una global, más lenta.

Una función de utilidad que recibe objetos de cinco formas distintas acaba megamórfica. En la mayoría de aplicaciones no se nota (sigue costando nanosegundos); importa en código muy caliente, como un analizador sintáctico. Cómo medirlo es cosa del capítulo 21.

## El modo diccionario y `delete`

Hay objetos que no encajan en formas fijas: los que se usan como diccionarios, con claves que llegan y se van. Para ellos V8 tiene el **modo diccionario** (*slow properties*): el objeto guarda sus propiedades en una tabla hash propia. Añadir y borrar es barato; leer, algo más caro, y las cachés en línea pierden su ventaja.

El cuándo es una heurística de V8 que cambia entre versiones, pero dos casos son estables: **borrar con `delete`** y **añadir muchas propiedades con nombres calculados**. `%HasFastProperties` te dice si un objeto sigue en modo rápido:

```js
// node: --allow-natives-syntax
const a = { x: 1, y: 2, z: 3 };
console.log(%HasFastProperties(a)); // => true
delete a.z;
console.log(%HasFastProperties(a)); // => false

const b = { x: 1, y: 2, z: 3 };
b.z = undefined;
console.log(%HasFastProperties(b)); // => true

const cache = {};
for (let i = 0; i < 100; i++) cache["clave" + i] = i;
console.log(%HasFastProperties(cache)); // => false
```

En mis pruebas con Node 24 y 26, cualquier `delete`, también el de la última propiedad añadida, deja el objeto en modo diccionario, y un objeto vacío al que le añades claves calculadas pasa a diccionario hacia la vigésima. No memorices las cifras; quédate con la tendencia:

- Para «quitar» un campo de un objeto que vas a usar mucho, ponlo a `undefined` o crea otro sin él: `const { password, ...publico } = usuario;`. Es además el estilo inmutable que espera React.
- Si lo que tienes es un diccionario de verdad (una caché, un índice por id), usa un `Map`: `delete` es su operación normal, no reordena claves numéricas y no hereda nada de un prototipo.

## Los *arrays* son objetos exóticos

Para la especificación, un *array* es un objeto cuyas claves de índice están ligadas a `length`. Es **exótico** porque redefine `[[DefineOwnProperty]]` para mantener dos reglas:

1. Si escribes en un índice mayor o igual que `length`, `length` pasa a ser ese índice más uno.
2. Si asignas a `length` un valor menor, se borran los elementos que sobran.

```js
const lista = ["a", "b", "c"];
lista[9] = "j";
console.log(lista.length); // => 10
lista.length = 2;
console.log(lista); // => [ 'a', 'b' ]
lista.extra = "no es un índice";
console.log(lista.length, Object.keys(lista)); // => 2 [ '0', '1', 'extra' ]
console.log(lista["1"] === lista[1]); // => true
```

`extra` es una propiedad normal: no cuenta en `length`. Que un *array* de V8 sea memoria contigua es otra optimización.

## Tipos de elementos en V8

V8 optimiza los elementos llevando la cuenta de qué valores contiene cada *array*: sus **tipos de elementos** (*elements kinds*). Los principales:

- `PACKED_SMI_ELEMENTS`: solo enteros pequeños, sin huecos.
- `PACKED_DOUBLE_ELEMENTS`: números con decimales, guardados como `double` sin envolver.
- `PACKED_ELEMENTS`: cualquier cosa.
- Las versiones `HOLEY_…` de los tres, que admiten huecos.
- `DICTIONARY_ELEMENTS`: *arrays* muy dispersos, guardados como tabla hash.

La regla clave: **las transiciones solo van hacia lo más general** (de SMI a DOUBLE, de DOUBLE a ELEMENTS, de PACKED a HOLEY). Aunque quites el valor que provocó el cambio, no se vuelve atrás.

```js
// node: --allow-natives-syntax
const nums = [1, 2, 3];
console.log(%HasSmiElements(nums)); // => true
nums.push(1.5);
console.log(%HasDoubleElements(nums)); // => true
nums.push("x");
console.log(%HasObjectElements(nums)); // => true
nums.pop();
nums.pop();
console.log(nums, %HasSmiElements(nums)); // => [ 1, 2, 3 ] false

const huecos = [1, 2, 3];
huecos[10] = 4;
console.log(%HasHoleyElements(huecos)); // => true
console.log(%HasHoleyElements(new Array(3))); // => true

const disperso = [];
disperso[100000] = 1;
console.log(%HasDictionaryElements(disperso)); // => true
```

En un `PACKED_SMI`, sumar es leer enteros seguidos. En un `HOLEY`, cada lectura comprueba si hay hueco y, si lo hay, **busca en la cadena de prototipos** (`Array.prototype` podría tener una propiedad `"3"`). En un `DICTIONARY`, cada lectura es una búsqueda en tabla. Por eso conviene crear los *arrays* con sus valores (`push`, `Array.from`, `map`) en vez de reservar con `new Array(n)`, y no mezclar tipos sin necesidad, sobre todo en código numérico caliente.

## Huecos y sus consecuencias

Un **hueco** no es un `undefined`: es un índice menor que `length` que **no tiene propiedad**. Y los métodos de *array*, diseñados en épocas distintas, no se ponen de acuerdo sobre cómo tratarlo:

```js
const a = [1, , 3];
console.log(a); // => [ 1, <1 empty item>, 3 ]
console.log(1 in a, a[1]); // => false undefined

const vistos = [];
a.forEach((x) => vistos.push(x));
console.log(vistos); // => [ 1, 3 ]
console.log(a.map((x) => x * 2)); // => [ 2, <1 empty item>, 6 ]
console.log([...a]); // => [ 1, undefined, 3 ]
console.log(a.indexOf(undefined), a.includes(undefined)); // => -1 true
console.log(Array.from({ length: 3 }, (_, i) => i)); // => [ 0, 1, 2 ]
```

Los métodos de ES5 (`forEach`, `map`, `filter`, `indexOf`, `reduce`…) **se saltan los huecos**, porque comprueban si existe cada propiedad. Los modernos (`includes`, `find`, `Array.from`, el *spread*, `for…of`) los leen como `undefined`.

Un bug que se ve a menudo en código generado por IA para «crear un rango»: `new Array(5).map((_, i) => i)` devuelve cinco huecos, porque `map` no llama a la función en ellos. Lo correcto es `Array.from({ length: 5 }, (_, i) => i)` o `[...Array(5).keys()]`.

## Comparación con Python

En CPython una instancia guarda sus atributos en `__dict__`, pero las instancias de una clase comparten el *array* de claves (*key-sharing dictionaries*) y, desde la 3.11–3.13, los valores van en línea (capítulo 8 de *Python por dentro*). Es casi un *map* de V8: claves compartidas, valores por instancia. Y el consejo coincide: todos los atributos en el constructor, en el mismo orden.

`__slots__` (capítulos 6 y 12 de *Python por dentro*) es un contrato **explícito** que fija los atributos y prohíbe añadir otros. JavaScript no tiene equivalente; lo más parecido es `Object.seal(this)` al final del constructor, o los campos privados `#x` (capítulo 8). V8 consigue la compacidad de `__slots__` **de forma implícita**, infiriendo la forma de cómo usas los objetos, y la pierde si la rompes con `delete` o con formas muy variables.

## Resumen

- Para la especificación, un objeto es una colección de propiedades con clave cadena o `Symbol`. Las de **datos** tienen `value`, `writable`, `enumerable` y `configurable`; las de **acceso**, `get` y `set`.
- `defineProperty` pone a `false` lo que no indicas. En modo estricto, escribir en una propiedad no modificable lanza `TypeError`.
- `preventExtensions`, `seal` y `freeze` cierran el objeto en tres niveles; `freeze` es **superficial**.
- Orden garantizado de las claves: índices en orden numérico, luego cadenas por orden de creación, luego símbolos. Para diccionarios con ids numéricos, `Map`.
- **Detalle de V8**: los objetos comparten una *hidden class* (*map*); las transiciones dependen del orden en que añades propiedades.
- Las **cachés en línea** recuerdan las formas vistas en cada punto: monomórficas, polimórficas (hasta 4 en Node 24 y 26) o megamórficas.
- `delete` y las claves calculadas en masa llevan a **modo diccionario**. Usa `undefined`, la desestructuración o un `Map`.
- V8 clasifica los *arrays* por **tipos de elementos**, con transiciones solo hacia lo general.
- Un hueco no es `undefined`: `forEach`/`map`/`indexOf` lo saltan; `includes`, `for…of` y el *spread* lo leen como `undefined`.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Qué imprime <code>Object.keys({ 10: "a", b: "b", 2: "c", "1.5": "d" })</code> y por qué?</summary>

`"2"` y `"10"` son índices de *array*: salen primero y en orden numérico (si fuera alfabético, `"10"` iría antes que `"2"`). `"1.5"` no es la forma canónica de un entero, así que es una cadena normal y sale en su orden de creación, después de `b`.

```js
console.log(Object.keys({ 10: "a", b: "b", 2: "c", "1.5": "d" })); // => [ '2', '10', 'b', '1.5' ]
```
</details>

<details class="ej" markdown="1">
<summary>2. Escribe <code>congelarProfundo(obj)</code>, que congele un objeto y todo lo que contiene, aunque tenga ciclos.</summary>

Recorre las claves propias con `Reflect.ownKeys` (incluye las no enumerables y los símbolos) y congela cada valor que sea un objeto. El truco está en congelar el objeto **antes** de recorrer sus hijos: si hay un ciclo, la segunda visita ve que ya está congelado y para.

```js
function congelarProfundo(obj) {
  if (obj === null || typeof obj !== "object" || Object.isFrozen(obj)) return obj;
  Object.freeze(obj);
  for (const clave of Reflect.ownKeys(obj)) congelarProfundo(obj[clave]);
  return obj;
}

const config = { db: { host: "localhost", puertos: [5432] } };
config.yo = config;
congelarProfundo(config);
try {
  config.db.puertos.push(5433);
} catch (error) {
  console.log(error.name); // => TypeError
}
console.log(Object.isFrozen(config.db.puertos)); // => true
```

No puede congelar el contenido de un `Map` o un `Set`: sus entradas no son propiedades.
</details>

<details class="ej" markdown="1">
<summary>3. Una IA te propone este código para quitar la contraseña antes de devolver usuarios desde un servidor Node con mucha carga. ¿Qué cambiarías?</summary>

```javascript
function limpiar(usuarios) {
  for (const u of usuarios) delete u.password;
  return usuarios;
}
```

Primero, **muta** lo que recibe: si `usuarios` viene de una caché en memoria, la siguiente petición que necesite la contraseña no la encontrará. Segundo, `delete` pasa cada objeto a modo diccionario y el código que los lea después pierde las formas compartidas. La desestructuración crea objetos nuevos, todos con la misma forma, sin tocar los originales:

```js
const limpiar = (usuarios) => usuarios.map(({ password, ...publico }) => publico);

const bd = [{ id: 1, nombre: "Ana", password: "x" }];
console.log(limpiar(bd)); // => [ { id: 1, nombre: 'Ana' } ]
console.log(bd[0].password); // => x
```

Mejor aún: define qué campos salen (como harías con `response_model` en FastAPI) en vez de quitar los que no deben salir. Si mañana alguien añade `tokenRecuperacion` al modelo, la lista negra lo dejaría pasar.
</details>
