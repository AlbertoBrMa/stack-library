# Genéricos

Un genérico es una función, una clase o un tipo con **parámetros de tipo**: huecos que se rellenan en cada uso. Los usas a todas horas sin escribirlos (`useState(0)`, `array.map(…)`, `Promise<Usuario>`), y casi siempre funcionan solos porque el *checker* **infiere** qué poner en el hueco. Cuando no aciertan, los errores son de los más difíciles de leer: *«could be instantiated with a different subtype of constraint»*, un `unknown` que aparece de la nada, un literal que se ensancha a `string` justo cuando lo necesitabas literal.

Vas a ver para qué sirve un genérico (y cuándo sobra), cómo infiere el *checker* los argumentos de tipo, restricciones, valores por defecto, `const` y `NoInfer`, y cómo mide la **varianza** de un tipo genérico. Todo, comparado con `TypeVar` y `def f[T]` de Python.

## Para qué: relacionar entradas y salidas

Imagina una función que devuelve el primer elemento que cumple una condición. Sin genéricos tienes dos opciones malas:

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

function buscarUnknown(xs: unknown[], p: (x: unknown) => boolean) { return xs.find(p); }
function buscarAny(xs: any[], p: (x: any) => boolean) { return xs.find(p); }
function buscar<T>(xs: readonly T[], p: (x: T) => boolean): T | undefined { return xs.find(p); }

const usuarios = [{ nombre: "Ana", edad: 34 }, { nombre: "Leo", edad: 17 }];

const u1 = buscarUnknown(usuarios, (u) => true);
const u2 = buscarAny(usuarios, (u) => u.edda > 18); // sin error: any
const u3 = buscar(usuarios, (u) => u.edad >= 18);

ok<Igual<typeof u1, unknown>>();
ok<Igual<typeof u2, any>>();
ok<Igual<typeof u3, { nombre: string; edad: number } | undefined>>();
console.log(u3?.nombre); // => Ana
```

Con `unknown` el resultado no sirve para nada sin comprobarlo; con `any` pierdes la comprobación (y la errata `u.edda` pasa). Con `T`, la firma dice algo preciso: «lo que devuelvo es del mismo tipo que los elementos que me das, y el predicado recibe ese tipo». Ese es el criterio para escribir un genérico: **un parámetro de tipo tiene que relacionar al menos dos posiciones** (dos parámetros, o un parámetro y el retorno). Si `T` aparece una sola vez, no relaciona nada.

En Python es la misma idea con `TypeVar` o, desde la 3.12, con `def buscar[T](xs: Sequence[T], p: Callable[[T], bool]) -> T | None` (*Python por dentro*, capítulo 13).

## Cómo infiere el *checker* los argumentos de tipo

Cuando llamas a `buscar(usuarios, …)` sin escribir `<…>`, el *checker* tiene que decidir qué es `T`. El algoritmo (la función `inferTypes`, con ese nombre en el *checker* de la 6 y en el de la 7) funciona así, a grandes rasgos:

1. Recorre cada argumento y lo compara **estructuralmente** con el tipo del parámetro, buscando dónde aparece `T`. Cada coincidencia es un **candidato**: `usuarios` frente a `readonly T[]` da el candidato `{ nombre: string; edad: number }`.
2. Cada candidato lleva una **prioridad** según cómo se encontró (en el código de la 6, el enum `InferencePriority`: cuanto menor el número, mejor). Uno obtenido directamente de un argumento (`None`, 0) gana a uno sacado del tipo esperado del resultado (`ReturnType`, 128). Solo cuentan los de la mejor prioridad.
3. Combina los candidatos (función `getInferredType`) y, si el resultado no cumple la restricción o no hay candidatos, usa el valor por defecto o la restricción.

Dos consecuencias se ven enseguida:

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

function par<T>(a: T, b: T): [T, T] { return [a, b]; }
function uno<T>(a: T): T { return a; }
function unoTexto<T extends string>(a: T): T { return a; }

const p = par(1, "dos"); // error: TS2345
const q = par<number | string>(1, "dos");
const r = par("a", "b");
ok<Igual<typeof q, [string | number, string | number]>>();
ok<Igual<typeof r, [string, string]>>();

const ancho = uno("hola");
let ancho2 = uno("hola");
let estrecho = unoTexto("hola");
ok<Igual<typeof ancho, "hola">>();
ok<Igual<typeof ancho2, string>>();
ok<Igual<typeof estrecho, "hola">>();
console.log(q); // => [ 1, 'dos' ]
```

**Los candidatos de tipos distintos no se unen.** Con `par(1, "dos")`, el *checker* tiene los candidatos `number` y `string`. Para combinarlos usa `getCommonSupertype` (en la 6 y en la 7): si uno es supertipo de los demás, gana ese; si no, se queda con el primero. Con `T = number`, `"dos"` no encaja y da error. Es deliberado (lo verás en el ejercicio 1); si quieres la unión, escríbela. La excepción son los **literales del mismo tipo base** cuando se conservan (por ejemplo, con `T extends string`): `"a"` y `"b"` se unen en `"a" | "b"`. En `par`, sin restricción, se ensanchan antes y `r` queda en `[string, string]`.

**Los literales se ensanchan según la firma.** La regla está en `getCovariantInference`: si `T` aparece «desnudo» en el retorno, como en `uno`, el *checker* conserva el literal (`"hola"`) y deja que el destino decida (un `let` lo ensancha a `string`, capítulo 6); si no (en `par`, el retorno es `[T, T]`), ensancha los candidatos antes de combinarlos. Con una restricción primitiva (`T extends string`), conserva el literal siempre, incluso en un `let`: es la pista que usan las librerías para inferir literales.

### Primero lo que no depende del contexto

Las funciones flecha sin anotar son un problema para la inferencia: para tipar `(u) => u.edad` necesitas saber qué es `T`, pero ese argumento también podría aportar candidatos a `T`. El *checker* lo resuelve en **dos fases**: primero infiere con los argumentos que no son *sensibles al contexto* (en `resolveCall` del código de la 6 se ve el modo `SkipContextSensitive`), fija lo que puede, y después tipa las flechas con lo ya inferido. Por eso el orden de los argumentos casi nunca importa:

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

function transformar<T, U>(fn: (x: T) => U, valor: T): U { return fn(valor); }

const largo = transformar((s) => s.length, "abc");
ok<Igual<typeof largo, number>>();

function vacia<T>(): T[] { return []; }
const nombres: string[] = vacia();
const sinPista = vacia();
ok<Igual<typeof sinPista, unknown[]>>();
console.log(largo, nombres); // => 3 []
```

`transformar` recibe la flecha **antes** que el valor y aun así `s` es `string`. Las dos últimas líneas muestran la **inferencia desde el tipo de retorno**: en `const nombres: string[] = vacia()` no hay argumentos, pero el tipo esperado aporta el candidato `string` (con la prioridad `ReturnType`, la más baja). Sin pistas, `T` se queda en `unknown`. Es lo que ves con `new Set()` o `useState([])` sin anotar: un `Set<unknown>` o un `never[]` que luego no te deja añadir nada.

## Restricciones: `extends`

Una restricción (`T extends Algo`) dice qué argumentos de tipo se admiten. Dentro de la función, permite usar lo que garantiza `Algo`; fuera, rechaza las llamadas que no lo cumplen. La combinación más útil es con `keyof`:

```ts
function obtener<T, K extends keyof T>(obj: T, clave: K): T[K] {
  return obj[clave];
}

const usuario = { id: 1, email: "ana@ejemplo.es", activo: true };
const email = obtener(usuario, "email");
console.log(email.toUpperCase()); // => ANA@EJEMPLO.ES
obtener(usuario, "nombre"); // error: TS2345

function conId<T extends { id: number }>(x: T): T {
  return { id: x.id }; // error: TS2322
}
```

`K extends keyof T` limita la clave a `"id" | "email" | "activo"`, y `T[K]` (acceso indexado, capítulo 13) da el tipo exacto de esa propiedad: `email` es `string` sin ninguna anotación.

El error de `conId` es el más malinterpretado de los genéricos:

```text
Type '{ id: number; }' is not assignable to type 'T'.
  '{ id: number; }' is assignable to the constraint of type 'T', but 'T' could be instantiated with a different subtype of constraint '{ id: number; }'.
```

La restricción es un **mínimo**, no el tipo. Quien llama puede pasar `{ id: 1, nombre: "Ana" }`, y entonces `T` es ese tipo, con `nombre`. Devolver `{ id: x.id }` perdería `nombre`, así que no es un `T`. Si ves un `as T` para callar este error, casi siempre hay un bug detrás; lo correcto suele ser devolver el tipo de la restricción (`{ id: number }`) o construir el resultado a partir de `x` (`{ ...x, id: 2 }`).

## Valores por defecto

Un parámetro de tipo puede tener un valor por defecto, `<T = string>`, que se usa cuando no se escribe y no se puede inferir. Es más útil en tipos e interfaces que en funciones, porque en los tipos no hay inferencia:

```ts
interface Respuesta<T = unknown, E = { mensaje: string }> {
  ok: boolean;
  datos?: T;
  error?: E;
}

const r1: Respuesta = { ok: true, datos: 42 };
const r2: Respuesta<{ id: number }> = { ok: true, datos: { id: 1 } };
const r3: Respuesta<number, string> = { ok: false, error: "caído" };
const r4: Respuesta<number> = { ok: false, error: "caído" }; // error: TS2322
console.log(r2.datos?.id, r3.error); // => 1 caído
```

Van detrás de los obligatorios y pueden referirse a los anteriores (`<T, K extends keyof T = keyof T>`). Python 3.13 añadió lo mismo (PEP 696: `class Respuesta[T = object]`).

## Parámetros de tipo `const`

A veces quieres que el *checker* infiera el tipo **más literal posible** del argumento, como si quien llama hubiera escrito `as const`. Desde TypeScript 5.0, eso se pide en la declaración con un parámetro de tipo `const`:

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

function rutas<T extends readonly string[]>(xs: T): T { return xs; }
function rutasConst<const T extends readonly string[]>(xs: T): T { return xs; }

const a = rutas(["/", "/users"]);
const b = rutasConst(["/", "/users"]);
ok<Igual<typeof a, string[]>>();
ok<Igual<typeof b, readonly ["/", "/users"]>>();

function config<const T>(x: T): T { return x; }
const c = config({ modo: "oscuro", tamanos: [12, 14] });
ok<Igual<typeof c, { readonly modo: "oscuro"; readonly tamanos: readonly [12, 14] }>>();
console.log(b[1], c.tamanos.length); // => /users 2
```

`const` solo afecta a literales escritos **en la llamada**: si pasas una variable que ya tiene tipo `string[]`, se queda en `string[]`. Fíjate en la restricción `readonly string[]`: con `T extends string[]` (mutable), el tipo `readonly [...]` no cumpliría la restricción y el *checker* volvería a `string[]`. Las librerías de rutas, de esquemas (capítulo 12) y de máquinas de estados lo usan para que el usuario no tenga que escribir `as const`.

## `NoInfer`: aquí no se infiere

El problema contrario: un parámetro que **no** debe aportar candidatos. En una máquina de estados, el estado inicial tiene que ser uno de los estados declarados, no ampliar la lista:

```ts
function maquina<S extends string>(estados: S[], inicial: S) { return { estados, inicial }; }
function maquinaSegura<S extends string>(estados: S[], inicial: NoInfer<S>) { return { estados, inicial }; }

const m1 = maquina(["inactivo", "cargando"], "listo");    // compila: S incluye "listo"
const m2 = maquinaSegura(["inactivo", "cargando"], "listo"); // error: TS2345
console.log(m1.inicial); // => listo
```

Sin `NoInfer`, `"listo"` es un candidato más para `S`, y como los tres son literales del mismo tipo base (y la restricción primitiva los conserva), la unión crece hasta incluirlo. `NoInfer<S>`, desde TypeScript 5.4, es un tipo intrínseco que el *checker* conoce: en la comparación de inferencia, no genera candidatos, y una vez fijado `S` se comporta como `S`. El error dice exactamente lo que querías: *«Argument of type '"listo"' is not assignable to parameter of type '"cargando" | "inactivo"'.»* (La 6 escribe la unión como `"inactivo" | "cargando"`: la 7 ordena los miembros de las uniones de otra forma, y lo notarás en muchos mensajes.)

## Genéricos en clases e interfaces

Las clases y las interfaces también tienen parámetros de tipo, y la inferencia funciona con el constructor:

```ts
class Pila<T> {
  #items: T[] = [];
  apilar(x: T) { this.#items.push(x); return this; }
  desapilar(): T | undefined { return this.#items.pop(); }
  static vacia<U>() { return new Pila<U>(); }
  static porDefecto: T; // error: TS2302
}

const pila = new Pila<number>().apilar(1).apilar(2);
new Pila<number>().apilar("tres"); // error: TS2345
const otra = Pila.vacia<string>().apilar("a");
console.log(pila.desapilar(), otra.desapilar()); // => 2 a
```

El error de `porDefecto` muestra algo que se deduce de los dos tipos de una clase (capítulo 10): los miembros estáticos pertenecen al **constructor**, que es uno solo para todas las instancias, así que no pueden usar el `T` de una instancia (*«Static members cannot reference class type parameters»*). Por eso `vacia` declara su propio parámetro `U`.

## La varianza de los genéricos

En el capítulo 9 viste que los parámetros de una función son contravariantes y el retorno, covariante. Con un tipo genérico la pregunta es la misma, pero sobre el parámetro de tipo: si `Perro` es subtipo de `Animal`, ¿es `Caja<Perro>` subtipo de `Caja<Animal>`? Depende de **dónde aparece `T`** en `Caja`:

- Solo en salidas (propiedades `readonly`, retornos): **covariante**. `Caja<Perro>` es asignable a `Caja<Animal>`.
- Solo en entradas (parámetros de tipos de función): **contravariante**. Al revés.
- En las dos: **invariante**. Ninguna de las dos.

Comparar `Caja<Perro>` con `Caja<Animal>` miembro a miembro sería caro, sobre todo con tipos grandes y recursivos. Así que el *checker* hace un atajo: **mide la varianza una vez** por cada tipo genérico y la guarda. En TypeScript 6 se ve en `getVariancesWorker` (existe también en la 7): instancia el tipo con dos tipos marcadores internos, uno subtipo del otro (`markerSubType` y `markerSuperType`), comprueba la asignabilidad en los dos sentidos y anota el resultado: `Covariant`, `Contravariant`, `Invariant`, `Bivariant` o `Independent` (si `T` no se usa). A partir de ahí, comparar dos instancias es comparar sus argumentos de tipo según esa varianza.

```ts
// solo-tipos
interface Animal { nombre: string }
interface Perro extends Animal { ladrar(): string }

interface Productor<T> { obtener: () => T }
interface Consumidor<T> { aceptar: (x: T) => void }
interface Celda<T> { obtener: () => T; poner: (x: T) => void }

declare const pPerro: Productor<Perro>;
declare const cAnimal: Consumidor<Animal>;
declare const celdaPerro: Celda<Perro>;

const p: Productor<Animal> = pPerro;   // covariante
const c: Consumidor<Perro> = cAnimal;  // contravariante
const x: Celda<Animal> = celdaPerro; // error: TS2322
```

### Anotaciones `in` y `out`

Desde TypeScript 4.7 puedes **declarar** la varianza: `out T` (covariante), `in T` (contravariante), `in out T` (invariante). Sirve para documentar y para tipos muy recursivos, donde medir es caro o no concluyente. Si la anotación contradice el uso, es un error:

```ts
// solo-tipos
interface Animal { nombre: string }
interface Perro extends Animal { ladrar(): string }

interface Fuente<out T> { leer: () => T }
interface Sumidero<in T> { escribir: (x: T) => void }
interface Mal<out T> { escribir: (x: T) => void } // error: TS2636

declare const fuentePerro: Fuente<Perro>;
declare const sumideroAnimal: Sumidero<Animal>;
const f: Fuente<Animal> = fuentePerro;
const s: Sumidero<Perro> = sumideroAnimal;
```

El mensaje delata el mecanismo: *«Type 'Mal<sub-T>' is not assignable to type 'Mal<super-T>' as implied by variance annotation»*, con los marcadores de la medida. El manual avisa de que no son para «arreglar» errores de varianza: úsalas cuando la medida automática se equivoque o sea cara.

Python hace lo mismo con otra sintaxis: `TypeVar("T", covariant=True)` es el `out T`, y desde la 3.12, con `class Caja[T]`, la varianza se **infiere** del uso, como hace aquí el *checker* sin anotaciones.

## Errores típicos

Tres patrones que verás al revisar código, también en el que genera una IA:

```ts
// 1. T aparece una sola vez: no relaciona nada
function registrar<T>(x: T): void { console.log(typeof x); }
function registrarMejor(x: unknown): void { console.log(typeof x); }

// 2. Un genérico que solo existe para hacer un cast escondido
function leerJson<T>(texto: string): T { return JSON.parse(texto); }
const usuario = leerJson<{ id: number }>('{"id":"no-es-un-número"}');
console.log(typeof usuario.id); // => string

// 3. Restringir a un tipo concreto cuando bastaría el tipo
function largoGen<T extends string>(s: T): number { return s.length; }
function largo(s: string): number { return s.length; }
registrar(1);
registrarMejor(1);
console.log(largoGen("ab") === largo("ab")); // => true
```

El primero y el tercero son ruido: la versión sin genérico dice lo mismo. El segundo es peligroso: `T` solo aparece en el retorno y `JSON.parse` devuelve `any`, asignable a `T`, así que la función es un `as` disfrazado: el tipo dice `id: number` y en ejecución es un `string`. La regla de typescript-eslint `no-unnecessary-type-parameters` detecta los parámetros de tipo que aparecen una sola vez. La versión honesta devuelve `unknown` y valida (capítulos 12 y 20).

## Resumen

- Un genérico relaciona entradas y salidas. Si `T` aparece una sola vez en la firma, sobra; si solo aparece en el retorno, es un `as` escondido.
- El *checker* infiere los argumentos de tipo recogiendo **candidatos** con **prioridades** (`inferTypes`, `InferencePriority`), primero de los argumentos no sensibles al contexto y luego de las flechas. Los candidatos de tipos distintos no se unen.
- Los literales inferidos se ensanchan como siempre, salvo con restricciones primitivas o con parámetros `const`.
- Sin pistas, `T` es `unknown` (o su restricción o su valor por defecto). El tipo esperado del resultado también aporta candidatos.
- La restricción es un mínimo: un valor de la restricción no es un `T` («could be instantiated with a different subtype»).
- `NoInfer<T>` impide que un parámetro aporte candidatos.
- Los estáticos no pueden usar el `T` de la clase.
- El *checker* mide la varianza de cada genérico con tipos marcadores y la guarda; `in`/`out` la declaran.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué <code>par(1, "dos")</code> da error, si <code>T = number | string</code> haría que compilara?</summary>

Porque el *checker* no une candidatos de tipos distintos: de `1` saca `number` y de `"dos"`, `string`; como ninguno es supertipo del otro, `getCommonSupertype` se queda con el primero (`number`) y `"dos"` no encaja. Es una decisión de diseño: si uniera, `par(a, b)` aceptaría cualquier pareja y el genérico no detectaría el error de mezclar tipos, que es justo lo que suele querer decir `(a: T, b: T)`. Cuando quieres la unión, la escribes: `par<number | string>(1, "dos")`. Los literales del mismo tipo base, en cambio, sí se unen: `par("a", "b")` da `T = string` (unión `"a" | "b"` ensanchada) y, con `T extends string`, `"a" | "b"`.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe <code>agruparPor(xs, clave)</code> que agrupe un array de objetos por el valor de una propiedad, con el tipo del resultado deducido.</summary>

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

type ClavesTexto<T> = { [K in keyof T]: T[K] extends string ? K : never }[keyof T];

function agruparPor<T, K extends ClavesTexto<T>>(xs: readonly T[], clave: K): Record<string, T[]> {
  const grupos: Record<string, T[]> = {};
  for (const x of xs) {
    const valor = x[clave] as string;
    (grupos[valor] ??= []).push(x);
  }
  return grupos;
}

const pedidos = [
  { id: 1, estado: "pagado" },
  { id: 2, estado: "pendiente" },
  { id: 3, estado: "pagado" },
];
const grupos = agruparPor(pedidos, "estado");
ok<Igual<typeof grupos, Record<string, { id: number; estado: string }[]>>>();
agruparPor(pedidos, "id"); // error: TS2345
console.log(grupos["pagado"]?.map((p) => p.id)); // => [ 1, 3 ]
```

`T` relaciona la entrada con los grupos del resultado. `K` está restringido a las claves cuyo valor es `string` (un *mapped type* filtrado, capítulo 13), así que agrupar por `id`, un número, da error. El `as string` es necesario porque el *checker* no sabe razonar que `T[K]` es `string` a partir de cómo se construyó `K` (los tipos genéricos aplazados del capítulo 14); es un `as` localizado y justificado por la restricción.
</details>

<details class="ej" markdown="1">
<summary>3. Un compañero escribe <code>async function api&lt;T&gt;(url: string): Promise&lt;T&gt; { return (await fetch(url)).json(); }</code> y lo usa como <code>api&lt;Usuario[]&gt;("/users")</code> contra el backend de FastAPI. ¿Qué problema tiene y cómo lo mejorarías?</summary>

Es el error típico número 2: `T` solo aparece en el retorno, y `json()` devuelve `Promise<any>`, así que la función promete un `Usuario[]` sin comprobar nada. Si el backend cambia un campo (`email` pasa a `correo`, un `id` pasa a ser `string`), el código compila y falla lejos, en un componente. Es exactamente lo que en FastAPI resuelve Pydantic al validar la respuesta, pero en el otro sentido: aquí nadie valida.

Dos mejoras. La mínima: que devuelva `Promise<unknown>` y que quien llama tenga que validar o, al menos, hacer un `as` visible. La buena: que reciba un **validador** y que `T` salga de él, de forma que el tipo y la comprobación en ejecución no puedan separarse:

```ts
type Validador<T> = (x: unknown) => T;

async function api<T>(url: string, validar: Validador<T>, hacerFetch: typeof fetch): Promise<T> {
  const respuesta = await hacerFetch(url);
  return validar(await respuesta.json());
}

const esIds: Validador<number[]> = (x) => {
  if (!Array.isArray(x) || !x.every((n) => typeof n === "number")) throw new TypeError("no son ids");
  return x;
};
const falso = (async () => new Response("[1,2,3]")) as typeof fetch;
const ids = await api("/ids", esIds, falso);
console.log(ids); // => [ 1, 2, 3 ]
```

Ahora `T` aparece dos veces (en el validador y en el retorno) y la inferencia lo saca de `esIds`. El capítulo 12 construye un validador de este tipo y el 20 vuelve sobre las fronteras del programa.
</details>
