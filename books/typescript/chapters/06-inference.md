# Inferencia

En un proyecto TypeScript bien escrito, la mayoría de las variables no llevan anotación: `const total = items.reduce(...)`, `onChange={(e) => ...}`. El tipo está ahí, pero nadie lo ha escrito: sale de la **inferencia**, que casi siempre acierta. Cuando no, el error aparece lejos de la causa: un `string` que debería ser `"GET" | "POST"`, un `any` que se cuela por un parámetro.

En este capítulo vas a ver de dónde saca el compilador cada tipo: del inicializador, con el **ensanchamiento** (*widening*) de literales; de varias expresiones a la vez; del **contexto**; del cuerpo de una función. Después, `as const` y `satisfies`, y cuándo anotar. Pero antes, una forma de comprobar qué ha inferido el compilador sin fiarte del editor.

## Comprobar tipos con el compilador: el ayudante `Igual`

Este libro no te pide que confíes en un comentario sobre lo que infiere el compilador: lo **comprueba** con tsc, con dos líneas que verás en muchos bloques:

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

const saludo = "hola";
ok<Igual<typeof saludo, "hola">>();
ok<Igual<typeof saludo, string>>(); // error: TS2344
```

`ok<X>()` solo compila si `X` es `true`: si `Igual` da `false`, tsc responde con TS2344 (*«Type 'false' does not satisfy the constraint 'true'»*). En ejecución `ok` es una función vacía; el `T | void` solo está para que `T` aparezca en la firma.

La versión ingenua de «son el mismo tipo» sería comprobar que cada uno es asignable al otro:

```ts
const ok = <T extends true>(): T | void => {};
type Ingenuo<A, B> = [A] extends [B] ? ([B] extends [A] ? true : false) : false;

ok<Ingenuo<string, string>>();
ok<Ingenuo<any, string>>(); // ¡pasa!
ok<Ingenuo<{ readonly n: 1 }, { n: 1 }>>(); // ¡también!
ok<Ingenuo<{ a?: number }, { a?: number; b?: string }>>(); // y este
```

(Los corchetes evitan que el condicional se reparta sobre uniones, capítulo 14.) Falla con `any`, que se asigna a todo y acepta todo (capítulo 8); con `readonly`, que la asignabilidad no mira (capítulo 5), y con tipos distintos que se aceptan mutuamente porque todo es opcional. Asignabilidad mutua no es igualdad.

`Igual` usa otra relación del *checker*, la **identidad**, con un rodeo:

1. `<T>() => T extends A ? 1 : 2` es una **función genérica** que devuelve un condicional sobre su propio `T`. Como `T` no se conoce, el condicional queda **aplazado** (*deferred*).
2. Para comparar dos funciones genéricas, el *checker* unifica sus parámetros de tipo (`compareSignaturesRelated` instancia una firma en el contexto de la otra) y compara los retornos: dos condicionales aplazados, `T extends A ? 1 : 2` frente a `T extends B ? 1 : 2`.
3. Dos condicionales aplazados se relacionan (en `structuredTypeRelatedTo`; en la 7, `internal/checker/relater.go`) si las ramas son compatibles, los tipos comprobados (`T` y `T`) también, y **los tipos de después de `extends` son idénticos**, según `isTypeIdenticalTo`: la relación de identidad.

La identidad es mucho más estricta que la asignabilidad: primero exige que los dos tipos sean de la misma clase (los *flags*: `any` frente a `string`, intersección frente a objeto) y, en los objetos, que cada propiedad tenga el mismo tipo **y los mismos modificadores**:

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

ok<Igual<any, string>>(); // error: TS2344
ok<Igual<any, unknown>>(); // error: TS2344
ok<Igual<{ readonly n: 1 }, { n: 1 }>>(); // error: TS2344
ok<Igual<1 | 2, 2 | 1>>();
ok<Igual<{ a: 1 } & { b: 2 }, { a: 1; b: 2 }>>(); // error: TS2344
```

El último caso es la contrapartida: una intersección y el objeto «aplanado» equivalente no son idénticos, aunque describan los mismos valores (el capítulo 17 enseña a aplanarlos con `Simplify`). Ten en cuenta que es un truco apoyado en detalles del *checker*, no algo documentado; lleva años funcionando, igual en la 6 y en la 7, y las librerías de pruebas de tipos lo usan. En el resto del libro lo verás como «el ayudante `Igual` del capítulo 6».

## Desde el inicializador

Una variable sin anotación toma el tipo de su valor inicial. Pero cuál depende de **cómo se declara**, porque el *checker* tiene que adivinar qué querrás guardar después.

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

const metodoFijo = "GET";
let metodoVariable = "GET";

ok<Igual<typeof metodoFijo, "GET">>();
ok<Igual<typeof metodoVariable, string>>();

metodoVariable = "POST";
console.log(metodoFijo, metodoVariable); // => GET POST
```

`"GET"` tiene el **tipo literal** `"GET"`: el conjunto con un solo valor (capítulo 8). Con `const`, la variable nunca cambiará y se queda con él. Con `let`, eso impediría `metodoVariable = "POST"`, que es para lo que usas `let`, así que el *checker* lo **ensancha** a `string`: el *widening* de literales.

Igual con números, booleanos, `bigint` y miembros de `enum`. Un caso especial: `let x = null` o `let x;` no tienen un tipo fijo sino uno **evolutivo**, que el análisis de flujo actualiza con cada asignación (capítulo 7). Los arrays vacíos, también:

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

const lista = [];
lista.push(1);
lista.push("dos");
ok<Igual<typeof lista, (string | number)[]>>();
console.log(lista); // => [ 1, 'dos' ]
```



## Literales frescos: por qué `let` no siempre ensancha

El *widening* depende también de **de dónde viene el literal**. El *checker* tiene dos versiones de cada tipo literal: la **fresca** (la de una expresión literal escrita en el código) y la **regular** (la de una anotación). Solo la fresca se ensancha (en el código, `getFreshTypeOfLiteralType`, `getRegularTypeOfLiteralType` y `getWidenedLiteralLikeTypeForContextualType`).

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

const inferido = "GET";
const anotado: "GET" = "GET";

let copiaInferido = inferido;
let copiaAnotado = anotado;

ok<Igual<typeof copiaInferido, string>>();
ok<Igual<typeof copiaAnotado, "GET">>();
```

`inferido` guarda el tipo fresco, que el `let` ensancha; `anotado`, el regular de la anotación, que se conserva. La lógica: si escribiste `"GET"` como tipo, lo querías así; si solo escribiste el valor, el compilador no sabe si importa el valor o la clase de valor.

## Objetos y arrays: las propiedades son `let`

Un objeto literal no es constante por dentro aunque esté en un `const`: sus propiedades se pueden reasignar. Así que el *checker* ensancha cada propiedad como si fuera un `let`:

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

const peticion = { metodo: "GET", reintentos: 3, cache: true };
ok<Igual<typeof peticion, { metodo: string; reintentos: number; cache: boolean }>>();

function enviar(metodo: "GET" | "POST"): string {
  return metodo;
}

enviar(peticion.metodo); // error: TS2345
console.log(enviar("GET")); // => GET
```

Es uno de los errores más comunes en código real: *«Argument of type 'string' is not assignable to parameter of type '"GET" | "POST"'»*. Tres arreglos: anotar el objeto con un tipo que diga `metodo: "GET" | "POST"`, `satisfies` o `as const`.

## `as const`: «no ensanches nada»

`as const` no es una conversión como `as T`: es una **aserción de constancia**. Le dice al *checker* que no ensanche ningún literal de la expresión, que haga `readonly` todas las propiedades y que convierta los arrays en tuplas de solo lectura:

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

const peticion = { metodo: "GET", reintentos: 3 } as const;
ok<Igual<typeof peticion, { readonly metodo: "GET"; readonly reintentos: 3 }>>();

const roles = ["admin", "editor", "lector"] as const;
ok<Igual<typeof roles, readonly ["admin", "editor", "lector"]>>();

type Rol = (typeof roles)[number];
ok<Igual<Rol, "admin" | "editor" | "lector">>();

console.log(roles.includes("admin")); // => true
```

La última parte es el patrón que más rinde: escribes **una vez** la lista de valores (que necesitas en ejecución para un `<select>` o una validación) y derivas de ella el tipo (capítulo 13), en lugar de mantener una unión y un array que se desincronizan. En Python harías lo contrario, `Literal` y `get_args`: allí la fuente es el tipo. Y `as const` no congela nada en ejecución: para eso, `Object.freeze`.

## El mejor tipo común

Con **varias** expresiones (los elementos de un array, las ramas de un `?:`, los `return`), el *checker* las combina. El manual lo llama «mejor tipo común»; en el compilador es, sobre todo, una **unión** de los candidatos simplificada con la relación de subtipo (`getUnionType` con reducción de subtipos):

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

const mezcla = [1, "dos", null];
ok<Igual<typeof mezcla, (string | number | null)[]>>();

class Animal {
  nombre = "";
}
class Perro extends Animal {
  ladrar = (): string => "guau";
}

const animales = [new Perro(), new Animal()];
ok<Igual<typeof animales, Animal[]>>();

const formas = [{ radio: 1 }, { lado: 2 }];
ok<Igual<typeof formas, ({ radio: number; lado?: undefined } | { lado: number; radio?: undefined })[]>>();
console.log(formas[0]?.lado); // => undefined
```

Tipos sin relación forman una **unión**; si un candidato es subtipo de otro, se **absorbe** (un `Perro` es un `Animal`); y los **objetos literales** se normalizan: cada miembro recibe, opcionales y `undefined`, las propiedades de los demás. Por eso `formas[0]?.lado` compila, cosa que con una unión normal no podrías (capítulo 8).

## Tipado contextual: el tipo viene de fuera

El **tipado contextual** va al revés que todo lo anterior: la expresión toma el tipo del **sitio donde está**. El caso típico, los parámetros de un *callback*:

```ts
const precios = [12.5, 3, 7.25];
const etiquetas = precios.map((precio) => precio.toFixed(2));

console.log(etiquetas); // => [ '12.50', '3.00', '7.25' ]

const doble = (n) => n * 2; // error: TS7006
```

`precio` es `number` sin anotación: la flecha es el argumento de `map`, cuyo parámetro espera `(value: number, index: number, array: number[]) => U`, y el *checker* usa esa firma como **tipo contextual**. La flecha suelta no tiene contexto, así que su parámetro sería `any` implícito (TS7006). El contexto lo calcula `getContextualType` mirando el nodo padre: el parámetro de una llamada, una asignación con tipo, la propiedad de un objeto anotado, el `return` de una función anotada…

Por eso, en `<input onChange={(e) => …} />`, `e` es un `ChangeEvent<HTMLInputElement>` (capítulo 21), y por eso, si sacas el manejador a una función aparte, pierde el contexto y hay que anotar `e`.

El contexto también frena el *widening*: un literal cuyo tipo contextual contiene literales **no se ensancha** (por eso `enviar("GET")` funciona). Y decide `this`: los métodos de un literal de objeto reciben como `this` el propio objeto, o lo que diga un `ThisType<T>` del contexto (capítulo 17).

## El tipo de retorno inferido

Sin anotación, el *checker* infiere el retorno de los `return`: la unión de los tipos de todas las expresiones devueltas (`getReturnTypeFromBody`, en las dos versiones).

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

function version() {
  return "1.0";
}
ok<Igual<ReturnType<typeof version>, string>>();

function clasificar(n: number) {
  if (n > 0) return "positivo";
  if (n < 0) return "negativo";
  return null;
}
ok<Igual<ReturnType<typeof clasificar>, "positivo" | "negativo" | null>>();

function respuesta() {
  return { estado: "ok", codigo: 200 };
}
ok<Igual<ReturnType<typeof respuesta>, { estado: string; codigo: number }>>();

function factorial(n: number) { // error: TS7023
  return n <= 1 ? 1 : n * factorial(n - 1);
}
console.log(clasificar(-3), factorial(5)); // => negativo 120
```

La regla del ensanchamiento aquí es curiosa: si el resultado es **un solo** literal (`"1.0"`), se ensancha a `string`; si es una **unión** de literales, se conserva, porque entonces está claro que los valores concretos importan. Y las propiedades de un objeto devuelto se ensanchan siempre, como en cualquier objeto.

La recursiva sin anotar da TS7023 (*«'factorial' implicitly has return type 'any' because it does not have a return type annotation and is referenced directly or indirectly in one of its return expressions»*): para inferir su retorno necesita el tipo de `factorial(n - 1)`, que es justo lo que está calculando. El *checker* detecta el ciclo y se rinde; `: number` lo corta.

## `satisfies`: comprobar sin cambiar el tipo

El dilema clásico de los objetos de configuración: si **anotas** la variable, se comprueba el objeto, pero la variable se queda con el tipo anotado, más general que el valor; si **no anotas**, conservas el tipo preciso, pero nadie comprueba nada.

```ts
type Color = "rojo" | "verde" | "azul";
type Paleta = Record<Color, string | [number, number, number]>;

const anotada: Paleta = { rojo: [255, 0, 0], verde: "#0f0", azul: [0, 0, 255] };
anotada.verde.toUpperCase(); // error: TS2339

const comprobada = { rojo: [255, 0, 0], verde: "#0f0", azul: [0, 0, 255] } satisfies Paleta;
console.log(comprobada.verde.toUpperCase()); // => #0F0
console.log(comprobada.rojo.length); // => 3

const conErrata = { rojo: "#f00", verde: "#0f0", azul: "#00f", amarillo: "#ff0" } satisfies Paleta; // error: TS2353
```

Con la anotación, `anotada.verde` es `string | [number, number, number]`, y la tupla no tiene `toUpperCase`. `satisfies` (TypeScript 4.9) **comprueba** que la expresión es asignable a `Paleta` (propiedades de más incluidas: el literal es fresco, capítulo 5) y **deja el tipo inferido**. Pero no el mismo que sin `satisfies`: `Paleta` hace de **contexto**, y `rojo` se infiere como tupla y no como `number[]`:

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

type Paleta = Record<"rojo" | "verde", string | [number, number, number]>;

const sinNada = { rojo: [255, 0, 0], verde: "#0f0" };
const comprobada = { rojo: [255, 0, 0], verde: "#0f0" } satisfies Paleta;

ok<Igual<typeof sinNada, { rojo: number[]; verde: string }>>();
ok<Igual<typeof comprobada, { rojo: [number, number, number]; verde: string }>>();

const modos = { tema: "oscuro" } satisfies { tema: "claro" | "oscuro" };
let tema = modos.tema;
ok<Igual<typeof tema, "oscuro">>();
```

El contexto también evita el *widening*: como `tema` espera `"claro" | "oscuro"`, el literal no se ensancha y queda como literal regular, que el `let` conserva.

Resumiendo: **anotar** (`const x: T = …`) comprueba y te deja `T`; **`satisfies T`** comprueba y te deja el tipo inferido, afinado por `T`; **`as T`** apenas comprueba (solo que los tipos se solapen) y te deja `T`. Y `as const satisfies T` combina literales, `readonly` y comprobación.

Un detalle de versión: si al objeto le falta una propiedad obligatoria, la 7.0 da directamente TS2741 (*«Property 'azul' is missing…»*), mientras que la 6.0 da TS1360 (*«Type '…' does not satisfy the expected type 'Paleta'»*) con el TS2741 como explicación debajo. El problema detectado es el mismo.

## Cuándo anotar y cuándo no

- **No anotes las variables locales** con un inicializador claro: no aporta nada, y una anotación general (`const metodo: string = "GET"`) **empeora** el tipo.
- **Anota los parámetros**: salvo en *callbacks* con contexto, el compilador no puede inferirlos.
- **Anota el retorno de las funciones exportadas**: es el contrato del módulo. Sin él, un cambio en el cuerpo cambia la API sin avisar y el error sale lejos, en quien la usa.
- **Usa `satisfies` o `as const`** para configuraciones y tablas de valores.

Dos razones más para anotar las fronteras públicas. El **rendimiento**: un retorno inferido hay que calcularlo (y a veces escribir en el `.d.ts` un tipo enorme); uno anotado ya está ahí. La guía *Performance* del wiki de TypeScript recomienda anotar los retornos por esto (capítulo 16).

Y **`isolatedDeclarations`** (TypeScript 5.5): exige que todo lo exportado tenga tipos que se puedan escribir en el `.d.ts` **sin el *checker***, mirando solo el fichero, para que otras herramientas generen las declaraciones en paralelo (capítulos 4 y 23):

```ts
// tsc: --declaration --isolatedDeclarations
function calcular(): number {
  return 42;
}

export const version = "1.0";
export const limites = [10, 20]; // error: TS9017
export const resultado = calcular(); // error: TS9010
export const anotado: number = calcular();
```

El tipo de `version` se escribe solo; `[10, 20]` necesitaría combinar los elementos (TS9017) y `calcular()` mirar otra declaración (TS9010). Con funciones exportadas sin anotar, la 6.0 y la 7.0 no dan el mismo error (la 6, TS9007 en el nombre; la 7, otros códigos en el `return`), pero piden lo mismo: anota.

## Resumen

- **`Igual`** compara dos funciones genéricas que devuelven condicionales aplazados; el *checker* exige que sus tipos de `extends` sean **idénticos**. Distingue `any`, `readonly` e intersecciones, que la asignabilidad mutua confunde.
- Las variables toman el tipo del **inicializador**: `const` conserva el literal; `let` y las propiedades de objetos lo **ensanchan**. Solo se ensanchan los literales **frescos**.
- `let x;`, `let x = null` y `const xs = []` tienen tipos **evolutivos** que siguen las asignaciones.
- **`as const`** evita todo ensanchamiento: literales, `readonly` y tuplas. Sirve para derivar tipos de valores.
- Con varias expresiones, el *checker* forma una **unión** simplificada por subtipos; los objetos literales se normalizan con propiedades opcionales `undefined`.
- El **tipado contextual** da tipo a los parámetros de los *callbacks*, evita el ensanchamiento y decide `this`. Se pierde al sacar la función a otro sitio.
- El **retorno** se infiere de los `return`; la recursión sin anotar da TS7023.
- **`satisfies`** comprueba sin cambiar el tipo inferido (aunque lo afina como contexto); `as` apenas comprueba.
- Anota parámetros y retornos exportados: contrato estable, *checker* más rápido e `isolatedDeclarations`.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué <code>Igual&lt;any, string&gt;</code> es <code>false</code> pero <code>[any] extends [string] ? true : false</code> es <code>true</code>?</summary>

`[any] extends [string]` usa la **asignabilidad**, en la que un origen `any` siempre se acepta (`isSimpleTypeRelatedTo`). `Igual` compara dos condicionales aplazados (`T extends any ? 1 : 2` frente a `T extends string ? 1 : 2`), y para relacionarlos exige que `any` y `string` sean **idénticos**. La identidad empieza comprobando que tengan los mismos *flags*, y no los tienen.

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

type ConAsignabilidad = [any] extends [string] ? true : false;
ok<ConAsignabilidad>();
ok<Igual<any, string>>(); // error: TS2344
```
</details>

<details class="ej" markdown="1">
<summary>2. Tienes <code>const ESTADOS = ["borrador", "publicado", "archivado"]</code> y una función <code>cambiarEstado(e: "borrador" | "publicado" | "archivado")</code>. Haz que la unión salga del array y que <code>cambiarEstado(ESTADOS[0])</code> compile.</summary>

Sin `as const`, el array es `string[]` y `ESTADOS[0]` es `string`. Con `as const`, es una tupla de literales, y el tipo de los elementos es `(typeof ESTADOS)[number]`:

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

const ESTADOS = ["borrador", "publicado", "archivado"] as const;
type Estado = (typeof ESTADOS)[number];
ok<Igual<Estado, "borrador" | "publicado" | "archivado">>();

function cambiarEstado(e: Estado): string {
  return `ahora: ${e}`;
}

const esEstado = (texto: string): texto is Estado => (ESTADOS as readonly string[]).includes(texto);

console.log(cambiarEstado(ESTADOS[0])); // => ahora: borrador
console.log(esEstado("publicado"), esEstado("borrado")); // => true false
```

`esEstado` valida en ejecución con el mismo array (un predicado de tipo, capítulo 7). El `as readonly string[]` hace falta porque el `includes` de una tupla de literales solo acepta esos literales; ensanchar a `readonly string[]` es seguro (solo se lee).
</details>

<details class="ej" markdown="1">
<summary>3. Una IA genera <code>const config = { url: "/api", reintentos: 3 } as Config;</code>, con <code>Config</code> que exige también <code>timeout: number</code>. Compila. ¿Qué problema tiene y cómo lo escribirías?</summary>

`as` usa la comparabilidad: basta con que un tipo sea asignable al otro. `Config` es asignable a `{ url: string; reintentos: number }`, así que la aserción pasa aunque **falte** `timeout`, y el compilador cree que `config.timeout` es un `number`:

```ts
interface Config {
  url: string;
  reintentos: number;
  timeout: number;
}

const conAs = { url: "/api", reintentos: 3 } as Config;
try {
  conAs.timeout.toFixed(0);
} catch (error) {
  console.log(error instanceof TypeError); // => true
}

const anotada: Config = { url: "/api", reintentos: 3 }; // error: TS2741
const comprobada = { url: "/api", reintentos: 3, timeout: 500 } satisfies Config;
console.log(comprobada.timeout); // => 500
```

Anotar o usar `satisfies` hace la comprobación completa (TS2741, *«Property 'timeout' is missing…»*; con `satisfies`, la 6.0 lo envuelve en un TS1360). Al revisar código: un `as` sobre un literal de objeto casi siempre debería ser una anotación o un `satisfies`.
</details>
