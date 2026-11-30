# El álgebra de tipos

¿Por qué `string & number` es `never`? ¿Por qué `"a" | string` es solo `string`, y por qué alguien escribiría `string & {}` a propósito? ¿Por qué `unknown` no te deja hacer nada y `any` te deja hacerlo todo, si los dos aceptan cualquier valor? Todo se responde con un cambio de punto de vista: **un tipo es un conjunto de valores**, y las operaciones de tipos son operaciones de conjuntos.

En este capítulo vas a construir ese modelo (literales, unión, intersección, `unknown` como el todo y `never` como el vacío) y a ver las piezas que encajan peor: `any`, `void`, `null`, `undefined` y los tres tipos «objeto».

## Un tipo es un conjunto de valores

`number` es el conjunto de todos los números de JavaScript. `string`, el de todas las cadenas. `"GET"`, un **tipo literal**, es el conjunto que contiene una sola cadena. `boolean` no es un tipo atómico: es literalmente `true | false`, un conjunto de dos elementos.

Con este modelo, la asignabilidad del capítulo 5 tiene una lectura sencilla: **`A` es asignable a `B` si el conjunto `A` está contenido en `B`**. Todo valor de `A` es también un valor de `B`, así que se puede usar donde se pide `B`.

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

const metodo: "GET" = "GET";
const texto: string = metodo;
const otro: "GET" = texto; // error: TS2322

ok<Igual<boolean, true | false>>();
type EsSubconjunto<A, B> = [A] extends [B] ? true : false;
ok<EsSubconjunto<"GET", string>>();
ok<EsSubconjunto<string, "GET">>(); // error: TS2344
```

`"GET"` ⊂ `string`, así que el literal se asigna al primitivo. Al revés no: hay cadenas en `string` que no están en `"GET"`. `A extends B` en un tipo condicional es exactamente esa pregunta («¿está `A` contenido en `B`?»), y por eso se escribe con `extends`.

Para los objetos, el modelo explica el tipado estructural: `{ x: number }` es el conjunto de **todos** los valores con una propiedad `x` numérica, tengan lo que tengan además. `{ x: number; y: number }` exige más, así que contiene **menos** valores. Más propiedades, conjunto más pequeño: contraintuitivo al principio, y clave para lo que viene.

## La unión: ∪

`A | B` es la unión de conjuntos: los valores que están en `A`, en `B` o en los dos. Asignar a una unión es fácil (basta con estar en uno de los miembros); **usar** un valor de tipo unión es más difícil, porque solo puedes hacer con él lo que se pueda hacer con **todos** los miembros:

```ts
type Gato = { nombre: string; maullar: () => string };
type Pez = { nombre: string; nadar: () => string };

function presentar(mascota: Gato | Pez): string {
  mascota.maullar(); // error: TS2339
  return mascota.nombre;
}

const michi: Gato = { nombre: "Michi", maullar: () => "miau" };
console.log(presentar(michi)); // => Michi
```

`nombre` existe en los dos; `maullar`, solo en `Gato` (*«Property 'maullar' does not exist on type 'Pez'»*), así que hay que estrechar primero (capítulo 7). Es la dualidad que más confunde: **unir conjuntos de valores intersecta lo que puedes hacer con ellos**. `keyof` dice lo mismo:

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

type Gato = { nombre: string; maullar: () => string };
type Pez = { nombre: string; nadar: () => string };

ok<Igual<keyof (Gato | Pez), "nombre">>();
ok<Igual<keyof (Gato & Pez), "nombre" | "maullar" | "nadar">>();

type ConTexto = (x: string) => void;
type ConNumero = (x: number) => void;
function llamar(f: ConTexto | ConNumero) {
  f("hola"); // error: TS2345
}
```

Con funciones, igual: si no sabes cuál tienes, el argumento tiene que valer para **las dos**, ser `string` **y** `number`. Ningún valor lo es: *«Argument of type 'string' is not assignable to parameter of type 'never'»*. Los parámetros se combinan al revés que el resto (contravarianza, capítulo 9).

## La intersección: ∩

`A & B` son los valores que están **a la vez** en `A` y en `B`. Un valor que cumple `Gato` y `Pez` tiene las propiedades de los dos: con objetos, la intersección **junta** propiedades. Con primitivos, suele ser vacía:

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

ok<Igual<string & number, never>>();
ok<Igual<"a" & string, "a">>();
ok<Igual<("a" | "b" | 1) & string, "a" | "b">>();

type Choque = { id: string } & { id: number };
ok<Igual<Choque["id"], never>>();
ok<Igual<Choque, never>>(); // error: TS2344

type Imposible = { tipo: "gato" } & { tipo: "pez" };
ok<Igual<Imposible, never>>();
```

Fíjate en las dos últimas. Si una propiedad tiene tipos incompatibles, esa propiedad es `never`, pero el objeto **no** se reduce a `never`: queda un tipo que nadie podrá construir. Si la propiedad es un **discriminante** literal (capítulo 7), desde la 3.9 el *checker* reduce el objeto entero a `never` (`getReducedType`): al intersecar uniones discriminadas salen muchas combinaciones imposibles, y quitarlas da tipos legibles.

Intersecar funciones también tiene sentido como conjuntos: un valor que es a la vez `(x: string) => void` y `(x: number) => void` acepta las dos llamadas. El *checker* trata esa intersección como una función **sobrecargada** (capítulo 9):

```ts
type Ambas = ((x: string) => string) & ((x: number) => string);

const describir: Ambas = (x: string | number) => `valor ${x}`;
console.log(describir("a"), describir(1)); // => valor a valor 1
```

## `unknown` y `never`: el todo y la nada

Si los tipos son conjuntos, hay dos especialmente importantes:

- **`unknown`** es el conjunto de **todos** los valores (el tipo *top*). Cualquier valor se le puede asignar, y por eso no puedes hacer nada con él sin estrecharlo antes: no sabes qué es.
- **`never`** es el conjunto **vacío** (el tipo *bottom*). Ningún valor es de tipo `never`, así que no puedes asignarle nada; y, como el conjunto vacío está contenido en cualquier otro, `never` se puede asignar a **todo**.

Las reglas del álgebra de conjuntos salen solas, y el *checker* las aplica al construir uniones e intersecciones (`getUnionType`, `getIntersectionType`):

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

ok<Igual<string | never, string>>(); // A ∪ ∅ = A
ok<Igual<string & never, never>>(); // A ∩ ∅ = ∅
ok<Igual<string | unknown, unknown>>(); // A ∪ U = U
ok<Igual<string & unknown, string>>(); // A ∩ U = A

const valor: unknown = "hola";
valor.length; // error: TS18046
const texto: string = valor; // error: TS2322
if (typeof valor === "string") {
  console.log(valor.length); // => 4
}
```

¿Para qué sirve un tipo sin valores? Para decir cosas que **no pueden pasar**:

- Una función que nunca vuelve (lanza siempre o es un bucle infinito) devuelve `never`. Por eso `assertNever` del capítulo 7 puede ir en un `return` de cualquier tipo.
- Lo que queda de una unión cuando has tratado todos los casos es `never` (exhaustividad, capítulo 7).
- En tipos condicionales, `never` es el «elemento neutro» que hace desaparecer miembros de una unión: `Exclude<"a" | "b", "a">` es `"b"` porque la rama de `"a"` produce `never` y `"b" | never` es `"b"` (capítulo 14).

```ts
function fallar(mensaje: string): never {
  throw new Error(mensaje);
}

function puerto(texto: string): number {
  const n = Number(texto);
  return Number.isInteger(n) ? n : fallar(`puerto no válido: ${texto}`);
}

console.log(puerto("8080")); // => 8080
```

`Number.isInteger(n) ? n : fallar(…)` tiene tipo `number | never`, que es `number`: la rama que lanza no aporta nada al tipo.

## `any`: fuera del álgebra

`any` no encaja en el modelo de conjuntos: es el tipo que **apaga** la comprobación. Se comporta a la vez como `unknown` (todo se le asigna) y como `never` (se asigna a todo), cosa que ningún conjunto puede hacer, y permite cualquier operación.

En el *checker* esto son reglas explícitas en `isSimpleTypeRelatedTo` (con ese nombre en la 6 y en la 7, `internal/checker/relater.go`): si el destino es `any`, cualquier origen vale; y, en las relaciones de asignabilidad y comparabilidad, si el **origen** es `any`, también vale (con una sola excepción: `never` como destino).

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

const datos: any = JSON.parse('{"precio": "12"}');
const precio: number = datos.precio;
const imposible: never = datos; // error: TS2322

ok<Igual<string | any, any>>();
ok<Igual<string & any, any>>();
ok<Igual<never & any, never>>();

console.log(precio + 1); // => 121
```

El `121` resume el problema: `datos.precio` es una cadena, el compilador cree que es un `number`, y la suma concatena. `any` **se contagia** (sus propiedades y llamadas son `any`) y **absorbe** (`string | any` es `any`). La alternativa segura es `unknown`: acepta cualquier valor, pero no deja hacer nada sin comprobarlo. Es el tipo correcto para lo que viene de fuera (capítulo 20) y para el `catch` (capítulo 3); cómo cazar los `any`, en el capítulo 22.

## `null`, `undefined` y `strictNullChecks`

Con `strictNullChecks` (incluido en `strict`), `null` y `undefined` son tipos de un solo valor que no pertenecen a ningún otro conjunto salvo `unknown`, `any` y las uniones que los mencionen. Sin la opción, pertenecían a **todos**: el código de `isSimpleTypeRelatedTo` lo dice tal cual, sin `strictNullChecks` son asignables a cualquier cosa salvo `never`.

```ts
// tsc: --strictNullChecks false
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

ok<Igual<string | null, string>>();

function longitud(texto: string): number {
  return texto.length;
}

try {
  longitud(null);
} catch (error) {
  console.log(error instanceof TypeError); // => true
}
```

`string | null` es lo mismo que `string` (el `null` ya estaba dentro), y `longitud(null)` compila y falla en ejecución: el «error del billón de dólares» de Tony Hoare dentro de cada tipo. Mypy hizo el mismo camino: su `strict_optional` también acabó activado por defecto.

## `void`

`void` significa «el valor de retorno no se va a usar». Como conjunto es parecido a `undefined` (una función `void` devuelve `undefined` en ejecución), pero no es lo mismo, y tiene una regla especial para los *callbacks*:

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

const alPulsar: () => void = () => 42;
const resultado = alPulsar();
const indefinido: undefined = resultado; // error: TS2322

function registrar(): void {
  return 42; // error: TS2322
}

ok<Igual<undefined extends void ? 1 : 2, 1>>();
ok<Igual<void extends undefined ? 1 : 2, 2>>();

const longitudes: number[] = [];
["a", "bb"].forEach((s) => longitudes.push(s.length));
console.log(resultado, longitudes); // => 42 [ 1, 2 ]
```

Un **tipo de función** que devuelve `void` acepta funciones que devuelven cualquier cosa (`resultado` vale `42`), para que puedas pasar `(s) => longitudes.push(s.length)` a `forEach` aunque `push` devuelva un número. A cambio, no te deja usar ese valor como `undefined`: `void` no es asignable a `undefined`, aunque al revés sí. Una **declaración** con `: void`, en cambio, no puede devolver un valor.

## `object`, `{}` y `Object`

Tres nombres parecidos, tres significados:

- **`object`** (minúscula): cualquier valor **no primitivo**: objetos, arrays, funciones. Excluye `string`, `number`, `boolean`, `symbol`, `bigint`, `null` y `undefined`.
- **`{}`**: el tipo de objeto sin propiedades exigidas, que por la regla estructural acepta **cualquier valor salvo `null` y `undefined`**, primitivos incluidos (capítulo 5).
- **`Object`** (mayúscula): el tipo de la interfaz `Object` de `lib.es5.d.ts`. Acepta casi lo mismo que `{}`, pero como esa interfaz declara métodos (`toString`, `valueOf`…), además comprueba que no los contradigas.

```ts
const a: object = [1, 2];
const b: object = () => 1;
const c: object = "texto"; // error: TS2322
const d: {} = "texto";
const e: {} = undefined; // error: TS2322
const f: Object = 42;
const g: Object = { toString: 1 }; // error: TS2322
const h: {} = { toString: 1 };

console.log(typeof d, typeof f); // => string number
```

En el modelo de conjuntos, `{}` es casi `unknown`: le faltan justo `null` y `undefined`. De hecho, el *checker* trata `{} | null | undefined` como equivalente a `unknown` para la asignabilidad (`isUnknownLikeUnionType`), aunque no sean idénticos. Y eso explica la definición de `NonNullable` en el `lib.es5.d.ts` de la 6 (desde la 4.8): `type NonNullable<T> = T & {};`. Intersecar con «todo menos `null` y `undefined`» es quitar `null` y `undefined`.

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

ok<Igual<NonNullable<string | null | undefined>, string>>();
ok<Igual<(string | null) & {}, string>>();

const algo: unknown = 3;
const casi: {} | null | undefined = algo;
ok<Igual<{} | null | undefined, unknown>>(); // error: TS2344
```

Regla práctica: para «cualquier objeto», `object` o, mejor, el tipo concreto (`Record<string, unknown>` si es un diccionario). Para «cualquier valor», `unknown`. `{}` y `Object` casi nunca son lo que quieres, y la regla `@typescript-eslint/no-empty-object-type` (y `no-wrapper-object-types` para `Object`) los marca por eso (capítulo 22).

## Uniones que se simplifican y el truco de `string & {}`

Al construir una unión, el *checker* la simplifica. Quita duplicados, aplana uniones anidadas y, si hay un literal y su primitivo, **absorbe el literal** (`"a" | string` es `string`): el conjunto `"a"` ya está dentro de `string`.

Esa absorción tiene una consecuencia molesta. Imagina un componente con una prop de talla que acepta las tallas habituales, pero también cualquier otra cadena. La forma obvia de escribirlo destruye el autocompletado del editor, porque el tipo se reduce a `string` y los literales desaparecen. El truco habitual es intersecar el `string` con `{}`:

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

type TallaReducida = "S" | "M" | "L" | string;
ok<Igual<TallaReducida, string>>();

type Talla = "S" | "M" | "L" | (string & {});
ok<Igual<Talla, string>>(); // error: TS2344

const habitual: Talla = "M";
const rara: Talla = "XXL";
console.log(habitual, rara); // => M XXL
```

`string & {}` acepta exactamente las mismas cadenas que `string` (toda cadena es un valor que no es `null` ni `undefined`), pero para el *checker* es un tipo **distinto**: una intersección, que no se simplifica a `string` y que, al no ser el primitivo `string`, no absorbe los literales. La unión conserva `"S" | "M" | "L"` y el editor puede sugerirlos. Se apoya en un detalle de implementación (que esa intersección no se reduce), no en una garantía documentada, pero está muy extendido: `@types/react` lo usa, por ejemplo, en `autoCapitalize`.

La reducción de subtipos tiene un límite: el *checker* absorbe literales en su primitivo siempre, pero no reduce objetos en una unión que tú escribes. `{ a: string } | { a: string; b: number }` se queda tal cual, aunque el segundo esté contenido en el primero. Hacerlo exigiría comparar cada par de miembros, y eso es caro; solo lo hace en sitios concretos, como al combinar los elementos de un array (capítulo 6).

## Comparación con Python

El modelo de conjuntos es el mismo en Python (capítulo 13 de *Python por dentro*), con nombres distintos y un par de diferencias:

| TypeScript | Python (`typing`) | Notas |
|---|---|---|
| `A \| B` | `A \| B`, `Union[A, B]` | igual |
| `A & B` | no existe | se discute desde hace años, sin PEP aprobada |
| `unknown` | `object` | en Python, `object` es el *top*: todo valor es un `object` |
| `never` | `Never`, `NoReturn` | `NoReturn` es el nombre antiguo para retornos |
| `any` | `Any` | igual de permisivo en los dos sentidos |
| `null`/`undefined` | `None` | un solo «nulo»; `Optional[X]` es `X \| None` |
| `"GET"` | `Literal["GET"]` | igual |

La diferencia más útil de recordar: el `object` de Python se parece al `unknown` de TypeScript (acepta todo y no deja hacer casi nada), no al `object` de TypeScript. Y Python no tiene intersecciones: lo que en TypeScript harías con `A & B`, en Python se resuelve con herencia o con un `Protocol` que combine los dos.

## Resumen

- Un tipo es un **conjunto de valores**; `A` es asignable a `B` si `A` ⊂ `B`. Más propiedades, conjunto más pequeño.
- **Unión**: asignar es fácil, usar es difícil (solo lo común a todos los miembros).
- **Intersección**: junta propiedades; con primitivos incompatibles, o con discriminantes literales en conflicto, da `never`.
- **`unknown`** es el todo (acepta cualquier valor, no permite nada sin estrechar); **`never`**, el vacío (se asigna a todo, nada se le asigna). `A | never = A`, `A & unknown = A`.
- **`any`** está fuera del álgebra: se asigna a todo y acepta todo, se contagia y absorbe las uniones. Para lo desconocido, `unknown`.
- Sin **`strictNullChecks`**, `null` y `undefined` están dentro de todos los tipos.
- Un tipo de función que devuelve **`void`** acepta funciones que devuelven cualquier cosa; `void` no es `undefined`.
- **`object`**: no primitivos. **`{}`**: todo menos `null`/`undefined`. **`Object`**: casi como `{}`, comprobando sus métodos. `NonNullable<T>` es `T & {}`.
- Las uniones absorben literales en su primitivo; **`string & {}`** evita la absorción y conserva el autocompletado.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Sin ejecutar el compilador, ¿qué tipo es cada uno? <code>("a" | "b") &amp; ("b" | "c")</code>, <code>(string | number) &amp; (number | boolean)</code>, <code>keyof ({ a: 1; b: 2 } | { b: 3; c: 4 })</code> y <code>unknown | never</code>.</summary>

Con el modelo de conjuntos:

- `("a" | "b") & ("b" | "c")`: lo común, `"b"` (el *checker* distribuye y descarta las combinaciones vacías).
- `(string | number) & (number | boolean)`: lo común, `number`.
- `keyof` de una unión: solo las claves presentes en **todos** los miembros, `"b"`.
- `unknown | never`: el todo unido al vacío, `unknown`.

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

ok<Igual<("a" | "b") & ("b" | "c"), "b">>();
ok<Igual<(string | number) & (number | boolean), number>>();
ok<Igual<keyof ({ a: 1; b: 2 } | { b: 3; c: 4 }), "b">>();
ok<Igual<unknown | never, unknown>>();
```
</details>

<details class="ej" markdown="1">
<summary>2. Escribe un tipo <code>Color</code> que acepte <code>"rojo"</code>, <code>"verde"</code>, cualquier color hexadecimal <code>`#${string}`</code> y que siga ofreciendo los dos nombres en el autocompletado. ¿Hace falta el truco de <code>string &amp; {}</code>?</summary>

No. El truco solo hace falta cuando el tipo abierto es `string`, que absorbe los literales. `` `#${string}` `` (las cadenas que empiezan por `#`) no contiene ni a `"rojo"` ni a `"verde"`, así que la unión no se reduce:

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

type Color = "rojo" | "verde" | `#${string}`;
ok<Igual<Color, `#${string}`>>(); // error: TS2344

const a: Color = "rojo";
const b: Color = "#00ff88";
const c: Color = "azul"; // error: TS2322

console.log(a, b); // => rojo #00ff88
```

Para aceptar además **cualquier** cadena, entonces sí: `"rojo" | "verde" | (string & {})`.
</details>

<details class="ej" markdown="1">
<summary>3. Revisas un cliente de API que declara <code>async function pedir(url: string): Promise&lt;any&gt;</code> y lo usa como <code>const usuario: Usuario = await pedir("/usuarios/1")</code>. ¿Qué garantiza ese tipo y cómo lo mejorarías?</summary>

Nada. `any` se asigna a cualquier tipo, así que `: Usuario` es una **afirmación** sin respaldo: si el backend devuelve otra forma (o un error `{ detail: … }`, como FastAPI), el fallo aparece lejos, al usar `usuario.nombre`. Con `unknown`, el compilador obliga a comprobar en la frontera (capítulo 20):

```ts
interface Usuario {
  id: number;
  nombre: string;
}

function esUsuario(valor: unknown): valor is Usuario {
  return (
    typeof valor === "object" && valor !== null &&
    "id" in valor && typeof valor.id === "number" &&
    "nombre" in valor && typeof valor.nombre === "string"
  );
}

const respuesta: unknown = JSON.parse('{"detail": "Not Found"}');

const usuarioMal: Usuario = respuesta; // error: TS2322
const usuario = esUsuario(respuesta) ? respuesta : null;
console.log(usuario); // => null
```

La firma buena es `Promise<unknown>`, o una genérica que reciba el validador: `pedir<T>(url: string, validar: (v: unknown) => v is T): Promise<T>`. Así el tipo lo respalda una comprobación, no una esperanza.
</details>
