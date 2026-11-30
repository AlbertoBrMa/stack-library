# Valores y tipos

`0.1 + 0.2` no da `0.3`, `typeof null` es `"object"`, `[] == ![]` es `true` y el ID `9007199254740993` que devuelve tu API llega al navegador como `9007199254740992`. Ninguna de estas rarezas es aleatoria: todas salen de unas pocas reglas de la especificación. Cuando las conoces, pasan a ser comportamientos predecibles y empiezas a ver en las revisiones los errores que provocan.

Vas a ver los tipos del lenguaje, cómo representa V8 los números, `BigInt`, las cadenas, los símbolos y sobre todo la **coerción**: `ToPrimitive`, `ToNumber` y `ToString`, que explican qué hacen `+`, `==` y las plantillas con tipos distintos. En *Python por dentro* (capítulo 2) todo era un objeto; aquí la frontera entre primitivos y objetos es la clave.

## Siete primitivos y los objetos

La especificación define ocho tipos de valores. Siete son **primitivos**:

| Tipo | Valores | `typeof` |
|---|---|---|
| Undefined | solo `undefined` | `"undefined"` |
| Null | solo `null` | `"object"` (sí, mal) |
| Boolean | `true`, `false` | `"boolean"` |
| Number | *doubles* de 64 bits | `"number"` |
| BigInt | enteros de tamaño arbitrario | `"bigint"` |
| String | secuencias de unidades UTF-16 | `"string"` |
| Symbol | identificadores únicos | `"symbol"` |

El octavo es **Object**: todo lo demás (*arrays*, funciones, fechas, `Map`, tus clases). Los primitivos son **inmutables y no tienen identidad**: dos `"hola"` son el mismo valor, mientras que dos `{}` son siempre distintos. Por eso `===` compara primitivos por valor y objetos por referencia.

```js
console.log("hola" === "hola"); // => true
console.log({} === {}); // => false
console.log([1, 2] === [1, 2]); // => false

const a = { n: 1 };
const b = a;
b.n = 2;
console.log(a.n); // => 2
```

React compara así el estado y las dependencias de `useEffect` (con `Object.is`): si mutas un objeto en vez de crear uno nuevo, la referencia no cambia y React no se entera.

`typeof` tiene tres rarezas que conviene saber de memoria:

- `typeof null` es `"object"`: un error de la implementación de 1995 (la etiqueta de tipo de los objetos era 0, como el puntero nulo) que no se arregló para no romper la web. Usa `x === null`.
- Una función da `"function"`, aunque sea un objeto: la especificación mira si tiene el método interno `[[Call]]`. Las clases también.
- Una variable no declarada da `"undefined"` en vez de lanzar `ReferenceError` (pero una `let` en su zona muerta temporal sí lanza, capítulo 6).

```js
console.log(typeof null, typeof undefined); // => object undefined
console.log(typeof function () {}, typeof class {}); // => function function
console.log(typeof [], typeof noDeclarada); // => object undefined
console.log(Array.isArray([])); // => true
```

Para los *arrays*, `Array.isArray`.

## `number`: un *double* de IEEE 754

JavaScript no tiene enteros. Todos los `number` son números en coma flotante de doble precisión de IEEE 754, los `float` de Python: 1 bit de signo, 11 de exponente y 52 de mantisa. Esa decisión tiene consecuencias que se ven a diario.

**No todos los decimales son representables.** `0.1` en binario es periódico, como 1/3 en decimal, y se guarda redondeado. Al sumar dos valores redondeados, el error asoma:

```js
console.log(0.1 + 0.2); // => 0.30000000000000004
console.log(0.1 + 0.2 === 0.3); // => false
console.log(Math.abs(0.1 + 0.2 - 0.3) < Number.EPSILON); // => true
console.log(Number.EPSILON); // => 2.220446049250313e-16
```

Python da lo mismo: es el formato, no el lenguaje. `Number.EPSILON` es la distancia entre 1 y el siguiente *double*, útil cerca de 1 (para números grandes hace falta una tolerancia relativa). Para dinero, céntimos enteros o `BigInt`.

**Los enteros son exactos solo hasta 2⁵³.** Con 52 bits de mantisa (más uno implícito), todos los enteros hasta 2⁵³ − 1 se representan exactamente. A partir de ahí, los *doubles* se separan de dos en dos, luego de cuatro en cuatro…

```js
console.log(Number.MAX_SAFE_INTEGER); // => 9007199254740991
console.log(2 ** 53 === 2 ** 53 + 1); // => true
console.log(9007199254740993); // => 9007199254740992
console.log(Number.isSafeInteger(2 ** 53)); // => false
console.log(JSON.parse('{"id": 9007199254740993}').id); // => 9007199254740992
```

La última línea es un bug real: una columna `BIGINT` de PostgreSQL, serializada como número JSON por tu API de FastAPI, llega corrompida sin ningún error. Python no lo sufre porque su `int` es de precisión arbitraria; `JSON.parse` convierte cada número en un *double* (el ejercicio 3 trae las soluciones).

**Hay dos ceros.** IEEE 754 tiene `+0` y `-0`. Casi todo los trata igual (`0 === -0` es `true` y `String(-0)` es `"0"`), pero no todo: dividir entre ellos da infinitos de signo distinto, y `console.log` muestra el signo.

**`NaN` no es igual a sí mismo.** *Not a Number* es el resultado de operaciones sin sentido (`0 / 0`, `Number("hola")`). IEEE 754 dice que cualquier comparación con `NaN` es falsa, también `NaN === NaN`. Y su `typeof` es `"number"`.

Para esos dos casos, la especificación tiene tres igualdades distintas:

- `===` (*IsStrictlyEqual*): `NaN` distinto de todo, `+0` igual a `-0`.
- `Object.is` (*SameValue*): `NaN` igual a `NaN`, `+0` distinto de `-0`.
- *SameValueZero*: `NaN` igual a `NaN`, `+0` igual a `-0`. La usan `includes`, `Map` y `Set`.

```js
console.log(-0, 1 / -0, 0 === -0, Object.is(0, -0)); // => -0 -Infinity true false
console.log(NaN === NaN, Object.is(NaN, NaN)); // => false true
console.log([NaN].includes(NaN), [NaN].indexOf(NaN)); // => true -1
console.log(new Set([NaN, NaN]).size, new Map([[0, "cero"]]).get(-0)); // => 1 cero
```

`indexOf` usa `===` y no encuentra `NaN`; `includes` usa *SameValueZero* y sí. React usa `Object.is` para comparar estados, así que pasar de `NaN` a `NaN` no provoca un renderizado, y pasar de `0` a `-0` sí.

## Smis y *HeapNumbers* en V8

La especificación dice que un `number` es un *double*, pero no obliga a guardarlo así. Sería caro: cada contador de un bucle viviría en el *heap*. V8 usa palabras **etiquetadas**: si el bit más bajo es 0, el resto no es un puntero sino un entero pequeño, un ***Smi*** (*small integer*). Los demás números (decimales, enteros grandes, `-0`, `NaN`) son ***HeapNumbers***, objetos con el *double* dentro.

Chrome usa **compresión de punteros** y sus *Smis* son de 31 bits. Node, por defecto, se compila sin ella y sus *Smis* son de 32 bits:

```js
// node: --allow-natives-syntax
console.log(%IsSmi(42), %IsSmi(2 ** 31 - 1)); // => true true
console.log(%IsSmi(2 ** 31), %IsSmi(1.5)); // => false false
console.log(%IsSmi(-0), %IsSmi(NaN)); // => false false
```

`-0` no puede ser un *Smi*: en complemento a dos no hay cero negativo. Es invisible para tu código, pero explica por qué el `MulSmi` del capítulo 2 se desoptimiza con `1.5` y por qué los *arrays* de enteros pequeños son más compactos (capítulo 4).

## `BigInt`: enteros sin límite

ES2020 añadió `BigInt`, enteros de precisión arbitraria, como el `int` de Python. Se escriben con una `n` final o con `BigInt(...)`:

```js
console.log(9007199254740993n); // => 9007199254740993n
console.log(2n ** 64n); // => 18446744073709551616n
console.log(7n / 2n); // => 3n
console.log(BigInt("9007199254740993") + 1n); // => 9007199254740994n
console.log(typeof 1n, 1n == 1, 1n === 1); // => bigint true false
```

Las reglas que más sorprenden:

- **No se mezclan con `number` en la aritmética.** `1n + 1` lanza `TypeError`: tienes que decidir tú si pierdes precisión (`Number(x)`) o decimales (`BigInt(x)`). Comparar (`<`, `==`) sí funciona.
- **La división trunca hacia cero**: `-7n / 2n` es `-3n`, mientras que `-7 // 2` en Python es `-4`.
- **`JSON.stringify` y `Math` no los aceptan**: lanzan `TypeError`.

```js
for (const prueba of [() => 1n + 1, () => JSON.stringify({ id: 1n }), () => Math.max(1n)]) {
  try {
    prueba();
  } catch (error) {
    console.log(error.name); // => TypeError
  }
}
console.log(Number(2n ** 64n), -7n / 2n); // => 18446744073709552000 -3n
```

`BigInt` es más lento que `number` (cada valor vive en el *heap*). Su sitio son los IDs grandes, los *timestamps* en nanosegundos (`process.hrtime.bigint()`) y la criptografía.

## Cadenas: secuencias de unidades UTF-16

Una cadena de JavaScript es una secuencia inmutable de **unidades de código de 16 bits**, interpretadas normalmente como UTF-16. No es una secuencia de caracteres, como el `str` de Python (capítulo 5 de *Python por dentro*), que es una secuencia de *code points*. La diferencia aparece con todo lo que está fuera del plano básico de Unicode, como los emojis, que ocupan dos unidades (un **par sustituto**):

```js
console.log("hola".length, "😀".length); // => 4 2
console.log([..."😀"].length); // => 1
console.log("😀".charCodeAt(0), "😀".codePointAt(0).toString(16)); // => 55357 1f600
console.log("é".length, "é".length); // => 1 2
```

`length` cuenta unidades; el iterador (el de `[...s]`) avanza por *code points*, y ni eso son «letras»: una `e` con un acento combinable son dos *code points*. Un `maxLength` que corta por `length` puede partir un emoji. El capítulo 20 lo trata a fondo.

Por dentro, V8 guarda las cadenas en un byte por carácter cuando todos caben en Latin-1, y al concatenar crea una ***ConsString*** (una cuerda: un nodo con dos hijos) en vez de copiar, por eso concatenar en un bucle no es cuadrático. Detalles de implementación: la especificación solo dice que las cadenas son inmutables.

## `Symbol`: claves que no chocan

`Symbol()` crea un valor **único**: dos símbolos con la misma descripción son distintos. Sirven como claves de propiedades que no pueden chocar con ninguna otra, ni con las cadenas ni con las de otra librería:

```js
const id = Symbol("id");
const otro = Symbol("id");
const usuario = { nombre: "Ana", [id]: 7 };

console.log(id === otro, id.description); // => false id
console.log(usuario[id], Object.keys(usuario)); // => 7 [ 'nombre' ]
console.log(JSON.stringify(usuario)); // => {"nombre":"Ana"}
console.log(Symbol.for("app") === Symbol.for("app")); // => true
```

Las claves símbolo no salen en `Object.keys`, `for…in` ni JSON. `Symbol.for` usa un **registro global**: la misma clave da el mismo símbolo en todo el programa. React marca así sus elementos (`Symbol.for("react.transitional.element")` en React 19): como JSON no puede producir símbolos, un objeto llegado de una API no puede hacerse pasar por un elemento, lo que cierra una vía de XSS.

Los ***well-known symbols*** (`Symbol.iterator`, `Symbol.toPrimitive`…) son los ganchos para cambiar el comportamiento del lenguaje; uno aparece más abajo y el resto en el capítulo 11.

## La coerción según la especificación

Casi todos los operadores convierten sus operandos al tipo que necesitan, siempre con las mismas operaciones abstractas (capítulo 1):

**`ToNumber(valor)`**: `undefined` da `NaN`; `null`, `0`; los booleanos, `1` y `0`; una cadena se analiza como literal numérico sin los espacios de los extremos (la vacía da `0`, un texto inválido `NaN`; acepta `0x`, `0b`, `Infinity` y exponentes, no `_`); `BigInt` y `Symbol` lanzan `TypeError`; un objeto pasa antes por `ToPrimitive` con la pista `number`.

```js
console.log(Number(""), Number(" 12 "), Number("0x10"), Number("1e3")); // => 0 12 16 1000
console.log(Number("12px"), parseInt("12px"), Number("1_000")); // => NaN 12 NaN
console.log(Number(null), Number(undefined), Number(true)); // => 0 NaN 1
console.log(Number([]), Number([5]), Number([1, 2]), Number({})); // => 0 5 NaN NaN
```

`parseInt` no es `ToNumber`: lee dígitos y se para en el primero inválido. Y `Number([])` es `0` (el *array* vacío pasa a `""`, y `""` a `0`): un campo vacío convertido con `Number` es `0`, no un error.

**`ToString(valor)`**: los números se escriben con la representación más corta que vuelve al mismo *double* (exponencial desde 10²¹); `-0` da `"0"`; un `Symbol` lanza `TypeError` (`String(simbolo)` es una excepción explícita); un objeto pasa por `ToPrimitive` con la pista `string`.

```js
console.log(String([1, [2, 3]]), String([null]), String([undefined, 1])); // => 1,2,3  ,1
console.log(String({}), String(1e21), String(-0)); // => [object Object] 1e+21 0
```

**`ToPrimitive(objeto, pista)`**: convierte un objeto en un primitivo. La pista (*hint*) es `"number"`, `"string"` o `"default"`. El algoritmo:

1. Si el objeto tiene un método `[Symbol.toPrimitive]`, lo llama con la pista. Si devuelve un primitivo, ese es el resultado; si devuelve un objeto, `TypeError`.
2. Si no, aplica `OrdinaryToPrimitive`: con la pista `"string"` prueba primero `toString()` y luego `valueOf()`; con `"number"` o `"default"`, al revés. Se queda con el primer resultado que sea primitivo.
3. Si ninguno da un primitivo, `TypeError`.

El `valueOf` heredado devuelve el propio objeto (no cuenta) y el `toString` heredado da `"[object Object]"`; en los *arrays*, `toString` hace `join(",")`. Con eso se explica todo lo anterior.

## `valueOf`, `toString` y `Symbol.toPrimitive`

Puedes decidir cómo se convierten tus objetos definiendo esos métodos:

```js
const precio = {
  valueOf() { return 42; },
  toString() { return "cuarenta y dos"; },
};
console.log(precio + 1, precio * 2); // => 43 84
console.log(`${precio}`, String(precio)); // => cuarenta y dos cuarenta y dos
console.log(precio + ""); // => 42
```

La plantilla y `String` piden la pista `"string"` (`toString`); `precio + ""` pide `"default"`, que se comporta como `"number"` (`valueOf`): concatenar con `""` no es `String(x)`.

`Symbol.toPrimitive` da el control completo, porque recibe la pista:

```js
const temperatura = {
  [Symbol.toPrimitive](pista) {
    if (pista === "number") return 21;
    if (pista === "string") return "21 °C";
    return "por defecto";
  },
};
console.log(+temperatura, temperatura * 2); // => 21 42
console.log(`${temperatura}`, temperatura + ""); // => 21 °C por defecto
```

El único objeto predefinido que lo usa de forma distinta es `Date`: su `Symbol.toPrimitive` trata la pista `"default"` como `"string"`. Por eso `fecha + 1` concatena y `fecha - 1` resta:

```js
const fecha = new Date(0);
console.log(typeof (fecha + 1), typeof (fecha - 1)); // => string number
console.log(fecha - 1); // => -1
```

## `+` con objetos y otros operadores

El `+` es el operador más complicado porque hace dos cosas: sumar y concatenar. La especificación (*ApplyStringOrNumericBinaryOperator*) dice:

1. Aplica `ToPrimitive` a los dos operandos, con la pista `"default"`.
2. Si alguno de los dos resultados es una cadena, convierte los dos con `ToString` y concatena.
3. Si no, convierte los dos a número (o a `BigInt`) y suma.

Los demás operadores aritméticos (`-`, `*`, `/`, `%`, `**`) y el `+` unario siempre convierten a número. Con eso, las rarezas famosas se deducen:

```js
console.log(JSON.stringify([] + [])); // => ""
console.log([] + {}); // => [object Object]
console.log(1 + "2", "3" * "4", "5" - 2); // => 12 12 3
console.log(1 + null, 1 + undefined, true + 1); // => 1 NaN 2
console.log([1] + [2]); // => 12
```

`[] + []`: los dos pasan a `""`. Y el famoso `{} + []`, que en la consola del navegador da `0`, no es una suma: al principio de una sentencia, `{}` es un **bloque vacío** y queda `+[]`, el `+` unario. Entre paréntesis es una expresión:

```js
import vm from "node:vm";

console.log(vm.runInNewContext("{} + []")); // => 0
console.log(vm.runInNewContext("({} + [])")); // => [object Object]
```

El caso real: un valor de un `<input>` o de la URL siempre es cadena, y `cantidad + 1` con `"3"` da `"31"`. Convierte en el borde con `Number()` y `Number.isNaN`, o valida con un esquema (zod, como Pydantic en FastAPI).

## `==` frente a `===`

`===` (*IsStrictlyEqual*) es sencillo: si los tipos son distintos, `false`; si son números, igualdad numérica (con las excepciones de `NaN` y `-0`); si son objetos, misma referencia; si no, mismo valor.

`==` (*IsLooselyEqual*) convierte antes de comparar, con estas reglas en orden:

1. Si los tipos son iguales, usa `===`.
2. `null == undefined` es `true`, y ninguno de los dos es igual a nada más.
3. Número y cadena: convierte la cadena a número.
4. `BigInt` y cadena: convierte la cadena a `BigInt`.
5. Si uno es booleano, **conviértelo a número** y vuelve a empezar.
6. Si uno es objeto y el otro un primitivo, aplica `ToPrimitive` al objeto (pista `"default"`) y vuelve a empezar.
7. `BigInt` y número: compara sus valores matemáticos.
8. En cualquier otro caso, `false`.

La regla 5 confunde porque no compara con la «verdad» del valor (`ToBoolean`), sino con `0` o `1`. `[] == ![]` paso a paso: `![]` es `false` (un objeto es verdadero). Regla 5: queda `[] == 0`. Regla 6: `[]` pasa a `""`. Regla 3: `""` pasa a `0`, y `0 == 0` es `true`.

```js
console.log([] == ![], [] == false, "0" == false); // => true true true
console.log(null == undefined, null == 0, undefined == 0); // => true false false
console.log(null >= 0, NaN == NaN, "1" == 1); // => true false true
```

`"0"` es verdadera en un `if` y, sin embargo, `"0" == false`. Y los operadores relacionales no siguen las reglas de `==`: convierten a número, así que `null >= 0` es `true` aunque `null == 0` sea `false`.

Usa siempre `===` (la regla `eqeqeq` de ESLint), con una excepción legítima: `x == null`, que por la regla 2 detecta a la vez `null` y `undefined`. Si un revisor o una IA la cambia por `x === null`, deja de detectar `undefined`. Para eso también están `??` y `?.`.

## Los *wrappers* de los primitivos

¿Cómo funcionan entonces `"abc".length` o `(3.14159).toFixed(2)`? Al acceder a una propiedad de un primitivo, la especificación aplica `ToObject`, que crea un **envoltorio** temporal (`String`, `Number`, `Boolean`, `Symbol` o `BigInt`) y busca en él y en su prototipo. V8 se salta ese objeto en los casos comunes y va directo al método de `String.prototype`.

Por eso no puedes añadir propiedades a un primitivo: en modo descuidado se pierden con el envoltorio; en modo estricto, lanza `TypeError`:

```js
const nombre = "Ana";
try {
  nombre.apodo = "Anita";
} catch (error) {
  console.log(error.name); // => TypeError
}
console.log(nombre.length, nombre.toUpperCase()); // => 3 ANA
```

También puedes crear los envoltorios explícitamente con `new`, y casi nunca es buena idea:

```js
const envuelto = new String("a");
console.log(typeof envuelto, envuelto === "a", envuelto == "a"); // => object false true
console.log(Boolean(new Boolean(false))); // => true
console.log(typeof Number("5"), typeof new Number("5")); // => number object
```

`new Boolean(false)` es un objeto, y todo objeto es verdadero. Sin `new`, `Number(x)`, `String(x)` y `Boolean(x)` devuelven primitivos y son la forma recomendada de convertir. `BigInt` y `Symbol` ni siquiera admiten `new`.

## Resumen

- Siete primitivos y los objetos. Los primitivos se comparan por valor; los objetos, por referencia (como hace React con `Object.is`).
- `typeof null` es `"object"` por un error histórico.
- `number` es un *double*: decimales inexactos, enteros exactos hasta 2⁵³ − 1, dos ceros y `NaN`.
- `===`, `Object.is` y *SameValueZero* (`includes`, `Map`, `Set`) difieren en `NaN` y `-0`.
- V8 guarda los enteros pequeños como *Smis* (32 bits en Node, 31 en Chrome) y el resto como *HeapNumbers*.
- `BigInt` es exacto, no se mezcla con `number` y no va en JSON.
- `length` cuenta unidades UTF-16, no caracteres.
- Los símbolos son claves únicas, invisibles para `Object.keys` y JSON.
- La coerción sigue `ToPrimitive` (pista, `Symbol.toPrimitive`, `valueOf`, `toString`), `ToNumber` y `ToString`. `+` concatena si algún operando es cadena.
- `==` pasa los booleanos a número. Usa `===`, salvo `x == null`.
- No crees envoltorios de primitivos con `new`.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Explica paso a paso, con las reglas de la especificación, por qué <code>[0] == false</code> es <code>true</code> y, en cambio, <code>if ([0])</code> entra en el bloque.</summary>

En `[0] == false` se aplica *IsLooselyEqual*:

1. Uno es booleano: `false` pasa a `0`. Queda `[0] == 0`.
2. Objeto contra primitivo: `ToPrimitive([0], "default")` prueba `valueOf` (devuelve el propio *array*, no sirve) y luego `toString`, que da `"0"`. Queda `"0" == 0`.
3. Cadena contra número: `"0"` pasa a `0`. Queda `0 == 0`: `true`.

El `if` no usa `==`: aplica `ToBoolean`, y ningún objeto es falso.

```js
console.log([0] == false); // => true
console.log(Boolean([0])); // => true
console.log([0] === false); // => false
```
</details>

<details class="ej" markdown="1">
<summary>2. Escribe una clase <code>Dinero</code> que guarde céntimos como <code>BigInt</code>, se imprima como <code>"12,34 €"</code> en una plantilla, se pueda comparar con <code>&lt;</code> y lance un error si alguien intenta sumarla con <code>+</code>.</summary>

```js
class Dinero {
  constructor(centimos) {
    this.centimos = BigInt(centimos);
  }
  sumar(otro) {
    return new Dinero(this.centimos + otro.centimos);
  }
  [Symbol.toPrimitive](pista) {
    if (pista === "string") {
      const euros = this.centimos / 100n;
      const resto = String(this.centimos % 100n).padStart(2, "0");
      return `${euros},${resto} €`;
    }
    if (pista === "number") return this.centimos;
    throw new TypeError("Usa .sumar() en vez de +");
  }
}

const a = new Dinero(1234);
const b = new Dinero(66);
console.log(`${a}`); // => 12,34 €
console.log(`${a.sumar(b)}`); // => 13,00 €
console.log(b < a); // => true
try {
  a + b;
} catch (error) {
  console.log(error.message); // => Usa .sumar() en vez de +
}
```

La plantilla pide `"string"`; `<` pide `"number"`, y `ToPrimitive` puede devolver un `BigInt`, que `<` compara sin problemas; `+` pide `"default"`, y ahí lanzamos el error. Para negativos habría que tratar el signo aparte (la división de `BigInt` trunca hacia cero).
</details>

<details class="ej" markdown="1">
<summary>3. Tu API de FastAPI devuelve pedidos con <code>{"id": 9007199254740993, "total": 19.99}</code> y en React el pedido «no se encuentra» al buscarlo por su ID en la URL. ¿Qué pasa y cómo lo arreglas?</summary>

`JSON.parse` convierte el `id` en un *double* y, como está por encima de `Number.MAX_SAFE_INTEGER`, se redondea a `9007199254740992`. El ID de la URL es la cadena original, `"9007199254740993"`, y ya no coincide con el del pedido; si el frontend pide el pedido al backend con el ID redondeado, el backend busca otro registro.

```js
const pedido = JSON.parse('{"id": 9007199254740993, "total": 19.99}');
console.log(pedido.id); // => 9007199254740992
console.log(String(pedido.id) === "9007199254740993"); // => false
console.log(Number.isSafeInteger(pedido.id)); // => false
```

Soluciones, de mejor a peor:

- **Serializa los IDs de 64 bits como cadenas en la API** (en Pydantic, un `field_serializer` o un tipo anotado que convierta a `str`).
- Léelos con el *reviver* de `JSON.parse` y su acceso al texto fuente (ES2026, disponible en Node 24 y 26; capítulo 19).
- Trátalos en el frontend como cadenas opacas, sin pasar por `Number`.

Y el `total`: `19.99` no es exacto como *double*; mejor céntimos enteros o una cadena decimal.
</details>
