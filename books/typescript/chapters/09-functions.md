# Funciones

En JavaScript una función es un objeto más (*JavaScript por dentro*, capítulo 7). Para el compilador es una **firma**: qué parámetros acepta, cuántos son obligatorios, qué `this` espera y qué devuelve. Casi todos los errores raros al pasar un *callback* a un `onChange` de React o al escribir sobrecargas salen de cómo compara el *checker* dos firmas.

Vas a ver qué significan de verdad los parámetros opcionales, por defecto y *rest*, cómo elige el *checker* entre sobrecargas, qué hace un parámetro `this` que desaparece al compilar y, sobre todo, la **varianza**: por qué un *handler* de `Animal` sirve donde se pide uno de `Perro` y no al revés, por qué TypeScript lo comprueba con rigor en unas firmas y no en otras, y por qué un *callback* que devuelve un número encaja en un `() => void`. Los genéricos, solo en lo básico; el capítulo 11 los trata a fondo.

## Tipos de función: una firma y nada más

Un tipo de función describe **parámetros y retorno**. Se puede escribir de dos formas: como expresión de tipo de función, con flecha, o como **firma de llamada** dentro de un tipo de objeto. La segunda sirve cuando la función, además, tiene propiedades (como un componente con `displayName`):

```ts
type Formateador = (valor: number, decimales?: number) => string;
type ConNombre = { (valor: number): string; nombre: string }; // firma de llamada + propiedad

const euros: Formateador = (v, d = 2) => `${v.toFixed(d)} €`;
const conNombre: ConNombre = Object.assign((v: number) => euros(v, 0), { nombre: "redondo" });
console.log(euros(3.14159), conNombre(2.7), conNombre.nombre); // => 3.14 € 3 € redondo
```

En `euros` no anotas `v` ni `d`, y aun así son `number`: es el **tipado contextual** (capítulo 6), lo mismo que en `onClick={(e) => …}`. Tres detalles más:

- **Los nombres de los parámetros no cuentan.** `(valor: number) => string` y `(x: number) => string` son el mismo tipo.
- **En la flecha de tipo, el nombre es obligatorio.** `(string) => void` no es una función que recibe un `string`: es una función con un parámetro **llamado** `string` de tipo `any` implícito. Con `noImplicitAny` (parte de `strict`) da un error con pista incluida, *«Parameter has a name but no type. Did you mean 'arg0: string'?»* (TS7051), y es un tropiezo clásico cuando se escribe de memoria.
- **Hay firmas de construcción.** `new (nombre: string) => Usuario` describe algo que se llama con `new`; es el tipo de una clase vista como valor (capítulo 10).

```ts
type Mal = (string) => void; // error: TS7051
type Construible = new (nombre: string) => { nombre: string };

class Usuario {
  nombre: string;
  constructor(nombre: string) { this.nombre = nombre; }
}
const fabrica: Construible = Usuario;
console.log(new fabrica("Ana").nombre); // => Ana
```

`Usuario` es asignable a `Construible` porque la clase, como valor, tiene esa firma de construcción. El capítulo 10 explica los dos tipos que crea cada clase.

!!! nota "Garantía y detalle"
    Que las firmas se comparen por su forma está en el manual («More on Functions»). Cómo se hace —la función `compareSignaturesRelated`, que existe con ese nombre en el *checker* de la 6 (en TypeScript) y en el de la 7 (en Go)— es detalle de implementación.

## Parámetros opcionales y por defecto

Un parámetro opcional, `decimales?: number`, significa dos cosas a la vez. **Desde fuera**, quien llama puede omitirlo. **Desde dentro**, su tipo es `number | undefined`, y con `strictNullChecks` tienes que comprobarlo antes de usarlo. Un parámetro con valor por defecto, `d = 2`, también es opcional desde fuera, pero **dentro** ya no puede ser `undefined`: el valor por defecto se aplica cuando llega `undefined` (*JavaScript por dentro*, capítulo 7), y el *checker* lo sabe.

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

function opcional(d?: number) { return d; }
function porDefecto(d = 2) { return d; }
function obligatorioPeroIndefinido(d: number | undefined) { return d; }

ok<Igual<ReturnType<typeof opcional>, number | undefined>>();
ok<Igual<ReturnType<typeof porDefecto>, number>>();
ok<Igual<Parameters<typeof porDefecto>, [d?: number]>>();

opcional();
porDefecto();
obligatorioPeroIndefinido(); // error: TS2554
obligatorioPeroIndefinido(undefined);
console.log(porDefecto(undefined), porDefecto(5)); // => 2 5
```

`Igual` es el ayudante del capítulo 6 (solo compila si los dos tipos son idénticos). Confirma que por dentro el opcional es `number | undefined` y el que tiene valor por defecto, `number`, y que desde fuera los dos son `[d?: number]`.

La diferencia entre `d?: number` y `d: number | undefined` es **de aridad**: con el segundo hay que pasar el argumento, aunque sea `undefined`; sirve para obligar a quien llama a pensar en ese valor. Con más de dos o tres opcionales, usa un objeto de opciones: `{ metodo = "GET" }: Opciones = {}`, con el tipo **después** del patrón.

## Parámetros *rest* y tuplas

Un parámetro *rest* tiene que ser de tipo array o **tupla**. Con un array (`...numeros: number[]`) aceptas cualquier número de argumentos; con una tupla describes una lista exacta, con nombres y opcionales:

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

function registrar(...args: [nivel: "info" | "error", mensaje: string, codigo?: number]) {
  const [nivel, mensaje, codigo] = args;
  return `[${nivel}] ${mensaje}${codigo === undefined ? "" : ` (${codigo})`}`;
}

function equivalente(nivel: "info" | "error", mensaje: string, codigo?: number) {
  return registrar(nivel, mensaje, codigo);
}

ok<Igual<Parameters<typeof registrar>, Parameters<typeof equivalente>>>();
console.log(registrar("error", "caído", 503)); // => [error] caído (503)
registrar("aviso", "x"); // error: TS2345
```

`Igual` lo confirma: un *rest* con una tupla etiquetada **es** la lista de parámetros. Para el *checker*, internamente, toda lista de parámetros se puede ver como una tupla; por eso `Parameters<F>` devuelve una tupla y por eso puedes construir firmas a partir de tuplas (lo aprovecharás en los capítulos 14 y 18).

El caso inverso, **esparcir** un array en una llamada, tropieza con lo mismo: el *checker* necesita saber cuántos elementos hay.

```ts
function mover(x: number, y: number) { return `${x},${y}`; }

const lista = [1, 2];
const tupla = [1, 2] as const;

mover(...lista); // error: TS2556
console.log(mover(...tupla)); // => 1,2
```

`lista` es `number[]`, de longitud desconocida, y `mover` exige dos: *«A spread argument must either have a tuple type or be passed to a rest parameter.»* `as const` convierte el literal en `readonly [1, 2]`, una tupla de longitud conocida (capítulo 6), y la llamada compila.

## Sobrecargas: varias firmas, una implementación

A veces una función devuelve un tipo distinto según lo que recibe. Una forma de expresarlo son las **sobrecargas**: varias firmas sin cuerpo seguidas de **una** implementación.

```ts
function analizar(valor: string): number;
function analizar(valor: number): string;
function analizar(valor: string | number): string | number {
  return typeof valor === "string" ? Number(valor) : String(valor);
}

const n: number = analizar("42");
const s: string = analizar(42);
console.log(n + 1, s + 1); // => 43 421

function conDudoso(dudoso: string | number) {
  return analizar(dudoso); // error: TS2769
}
```

Dos cosas sorprenden la primera vez.

**La firma de implementación no es visible desde fuera.** Aunque acepte `string | number`, quien llama solo ve las dos sobrecargas (el manual lo explica así). Por eso `analizar(dudoso)` falla con *«No overload matches this call»* (TS2769). Aquí hay una diferencia entre versiones: TypeScript 6 explica por qué falla cada sobrecarga (*«Overload 1 of 2, '(valor: string): number', gave the following error…»*), y la 7.0 solo la última:

```text
error TS2769: No overload matches this call.
  The last overload gave the following error.
    Argument of type 'string | number' is not assignable to parameter of type 'number'.
      Type 'string' is not assignable to type 'number'.
```

Si la sobrecarga que «debería» haber encajado no es la última, con la 7 tendrás que mirar cada firma tú.

**El orden importa.** El *checker* (`resolveCall`, que delega en `chooseOverload`; existen con esos nombres en la 6 y en la 7) recorre las firmas **en el orden en que las escribiste** y se queda con la primera que acepte los argumentos. En el código de la 6 se ve un detalle más: con varios candidatos, hace una primera pasada con la relación de **subtipo**, más estricta, y si nada encaja repite con la de **asignabilidad**. De ahí la regla del manual: **las firmas más específicas, primero**. Una general al principio se lo traga todo:

```ts
function etiqueta(x: unknown): string;
function etiqueta(x: number): "número";
function etiqueta(x: unknown): string {
  return typeof x === "number" ? "número" : "otro";
}

const e: "número" = etiqueta(5); // error: TS2322
console.log(etiqueta(5)); // => número
```

En ejecución sale `"número"`, pero el tipo es `string`: la primera firma ganó.

El error de `analizar(dudoso)` lleva a la recomendación del manual: **si puedes, usa una unión en vez de sobrecargas**, porque las sobrecargas no se combinan y un argumento de tipo unión no encaja en ninguna. Resérvalas para cuando el **tipo de retorno** depende del argumento y no te compensa un tipo condicional (capítulo 14).

Y un aviso al revisar código, también el generado por IA: el cuerpo **no** se comprueba contra cada sobrecarga, solo se exige que la firma de implementación sea compatible con ellas. Si `analizar` devolviera siempre `String(valor)`, compilaría igual y `analizar("42")` diría ser `number` mientras devuelve un `string`.

## `this` como parámetro

En JavaScript, `this` se decide al llamar (*JavaScript por dentro*, capítulo 7). TypeScript permite declarar qué `this` espera una función con un **parámetro falso** llamado `this`, el primero, que se borra al compilar.

```ts
interface Boton {
  etiqueta: string;
  pulsar(this: Boton): string;
}

function pulsar(this: Boton) {
  return `pulsado: ${this.etiqueta}`;
}

const boton: Boton = { etiqueta: "Guardar", pulsar };
console.log(boton.pulsar()); // => pulsado: Guardar

const suelto = boton.pulsar;
let error = "";
try {
  suelto(); // error: TS2684
} catch (e) {
  error = (e as Error).name;
}
console.log(error); // => TypeError
```

El *checker* sabe que `suelto()` se llama sin receptor, con `this` igual a `undefined` en un módulo, y lo rechaza: *«The 'this' context of type 'void' is not assignable to method's 'this' of type 'Boton'.»* En ejecución, efectivamente, `this.etiqueta` lanza un `TypeError`. Es el bug clásico de pasar `objeto.metodo` como *callback*.

Sin el parámetro `this`, el *checker* usa reglas por defecto: en un método, `this` es el objeto o la instancia; en una función suelta, con `noImplicitThis` (parte de `strict`), usar `this` sin tipo es un error.

## Varianza: cuándo una función sirve en lugar de otra

Tienes `Perro`, subtipo de `Animal`. Dos preguntas:

1. ¿Una función que **devuelve** `Perro` sirve donde se pide una que devuelve `Animal`? Sí: quien la use espera un animal y recibe un perro, que lo es. El retorno es **covariante**: va en el mismo sentido que el subtipo.
2. ¿Una función que **recibe** `Perro` sirve donde se pide una que recibe `Animal`? **No**: quien la use le pasará cualquier animal (un gato) y la función hará `ladrar()` sobre él. Al revés, sí. Los parámetros son **contravariantes**: van en sentido contrario.

```ts
interface Animal { nombre: string }
interface Perro extends Animal { ladrar(): string }
interface Gato extends Animal { maullar(): string }

let paraAnimales: (a: Animal) => string = (a) => a.nombre;
let paraPerros: (p: Perro) => string = (p) => p.ladrar();

const aceptaPerros: (p: Perro) => string = paraAnimales; // bien: contravarianza
paraAnimales = paraPerros; // error: TS2322

const gato: Gato = { nombre: "Misi", maullar: () => "miau" };
let fallo = "";
try {
  paraAnimales(gato);
} catch (e) {
  fallo = (e as Error).name;
}
console.log(fallo); // => TypeError
```

La línea con error es el bug que se ve después: el bloque se ejecuta igualmente (los tipos se borran), `paraAnimales` pasa a ser la función de perros, recibe un gato y `p.ladrar` no existe. El mensaje merece la pena aprender a leerlo:

```text
Type '(p: Perro) => string' is not assignable to type '(a: Animal) => string'.
  Types of parameters 'p' and 'a' are incompatible.
    Property 'ladrar' is missing in type 'Animal' but required in type 'Perro'.
```

Lee la segunda línea al revés de como la leerías con propiedades: para que la función sea asignable, el parámetro **del destino** (`Animal`) tiene que ser asignable al de **la fuente** (`Perro`). Por eso la última línea habla de que a `Animal` le falta `ladrar`.

### `strictFunctionTypes` y la excepción de los métodos

Hasta TypeScript 2.6, los parámetros eran **bivariantes**: bastaba con que fueran compatibles en cualquiera de los dos sentidos. `strictFunctionTypes` (incluida en `strict`) introdujo la contravarianza, pero **solo para tipos de función**, no para **métodos**:

```ts
interface Animal { nombre: string }
interface Perro extends Animal { ladrar(): string }

interface ConPropiedad { manejar: (a: Animal) => void }
interface ConMetodo { manejar(a: Animal): void }

const soloPerros = { manejar: (p: Perro) => { p.ladrar(); } };

const a: ConPropiedad = soloPerros; // error: TS2322
const b: ConMetodo = soloPerros;     // compila: método, bivariante
console.log(typeof b.manejar); // => function
```

La regla está en el *checker*: en la 6, `compareSignaturesRelated` decide si compara de forma estricta con una condición que, resumida, dice: «`strictFunctionTypes` activado y la firma **no** viene de una declaración de método, de una firma de método ni de un constructor». Si viene de un método, compara los parámetros en los dos sentidos.

¿Por qué esa excepción? Por los arrays. `Array<T>` tiene métodos como `push(...items: T[])`, con `T` en posición de parámetro. Si los métodos fueran contravariantes, `Perro[]` no sería asignable a `Animal[]`, y muchísimo código razonable dejaría de compilar. El anuncio de la 2.6 lo explica así. El precio es un agujero conocido:

```ts
interface Animal { nombre: string }
interface Perro extends Animal { ladrar(): string }

const perros: Perro[] = [{ nombre: "Rex", ladrar: () => "guau" }];
const animales: Animal[] = perros;      // compila: arrays covariantes
animales.push({ nombre: "Misi" });      // compila: es un Animal

let resultado = "";
try {
  perros.forEach((p) => p.ladrar());
} catch (e) {
  resultado = (e as Error).name;
}
console.log(resultado); // => TypeError
```

Python eligió lo contrario: en mypy, `Callable[[Animal], str]` es asignable a `Callable[[Perro], str]` como aquí, pero `list[Perro]` **no** lo es a `list[Animal]` (las listas son invariantes; para leer usas `Sequence`, covariante) (*Python por dentro*, capítulo 13). En TypeScript, la versión segura es `readonly Animal[]`, sin `push`: úsala en parámetros que solo leen. El capítulo 22 repasa este y otros agujeros.

La consecuencia práctica: **declara los *callbacks* como propiedades** (`onChange: (valor: string) => void`), no como métodos, si quieres que el *checker* los compruebe con rigor.

## Menos parámetros, sí; más, no

Una regla de asignabilidad que parece rara y es muy útil: una función con **menos** parámetros es asignable a un tipo de función con **más**.

```ts
const nombres = ["ana", "eva"];

const mayus = nombres.map((n) => n.toUpperCase());
console.log(mayus); // => [ 'ANA', 'EVA' ]

type Manejador = (evento: string, detalle: number) => void;
const ignoraTodo: Manejador = () => {};
const pideDemasiado: Manejador = (e: string, d: number, extra: boolean) => {}; // error: TS2322
```

`map` llama a su *callback* con tres argumentos (valor, índice y array), y en JavaScript ignorar argumentos es lo normal. Lo contrario no es seguro: `pideDemasiado` espera un `extra` que nadie le va a pasar, y el *checker* lo rechaza con *«Target signature provides too few arguments. Expected 3 or more, but got 2.»*

## `void` como retorno de *callbacks*

En una **declaración** de función, `void` significa «no devuelve nada», y el *checker* no te deja hacer `return 5`. En un **tipo de función**, `() => void` significa «lo que devuelvas lo voy a ignorar», y cualquier función encaja:

```ts
const lista: number[] = [];
[1, 2, 3].forEach((n) => lista.push(n)); // push devuelve number: da igual

type AlCambiar = () => void;
const f: AlCambiar = () => 42;
const r = f();
console.log(lista, r); // => [ 1, 2, 3 ] 42

function noDevuelve(): void {
  return 42; // error: TS2322
}
```

Sin esta regla, `forEach((n) => lista.push(n))` daría error porque `push` devuelve la nueva longitud (el manual usa este mismo ejemplo). Fíjate en `r`: es de tipo `void`, pero vale `42`. No puedes usarlo como número, así que no hay peligro, pero `void` no es `undefined`. Si un *callback* debe devolver de verdad `undefined`, tipa el retorno como `undefined`.

## Genéricos en funciones: lo básico

`primero(xs)` devuelve un elemento **del mismo tipo** que los del array: con `string[]` quieres `string`, no `unknown`. Una unión no lo captura; un **parámetro de tipo**, sí:

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

function primero<T>(xs: readonly T[]): T | undefined {
  return xs[0];
}

const p = primero(["a", "b"]);
const q = primero([1, 2, 3]);
ok<Igual<typeof p, string | undefined>>();
ok<Igual<typeof q, number | undefined>>();
console.log(p, q); // => a 1
```

En cada llamada, el *checker* **infiere** `T` a partir del argumento y sustituye. `T` relaciona la entrada con la salida: si apareciera una sola vez en la firma, no relacionaría nada y bastaría con `unknown`. Cómo se infiere, las restricciones y la varianza de los genéricos son el capítulo 11.

## Resumen

- Un tipo de función es una **firma**: parámetros, `this` y retorno. Los nombres de los parámetros no cuentan.
- `x?: T` es opcional desde fuera y `T | undefined` por dentro; `x = valor` es opcional desde fuera y `T` por dentro; `x: T | undefined` obliga a pasar el argumento.
- Un *rest* con tupla **es** una lista de parámetros. Esparcir un array solo compila si es una tupla de longitud conocida o va a otro *rest*.
- Las sobrecargas se eligen **en orden**; la firma de implementación no es visible y el cuerpo no se comprueba contra cada sobrecarga. Si basta una unión, usa una unión.
- El parámetro `this` se borra y detecta métodos llamados sin receptor.
- Retornos **covariantes**, parámetros **contravariantes**. Con `strictFunctionTypes` se cumple en tipos de función, pero los **métodos** siguen siendo **bivariantes** (por `Array<T>`); de ahí el agujero de los arrays covariantes. Declara los *callbacks* como propiedades.
- Menos parámetros, sí; más, no. `() => void` acepta funciones que devuelven cualquier cosa.
- Un genérico relaciona entrada y salida; si `T` aparece una sola vez, sobra.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué compila <code>const b: ConMetodo = soloPerros</code> y no la versión con propiedad? ¿Qué pasaría si el <em>checker</em> fuera estricto también con los métodos?</summary>

Porque, con `strictFunctionTypes`, el *checker* compara los parámetros de forma **contravariante** si la firma viene de un tipo de función y **bivariante** si viene de un método. Con bivarianza basta con que `Perro` sea asignable a `Animal` **o** al revés, y lo es.

Si los métodos fueran estrictos, `Array<T>` sería **invariante** en `T` (aparece en `push`, de entrada, y en `pop`, de salida), y `Perro[]` dejaría de ser asignable a `Animal[]`. Es la situación de `list` en Python: segura, pero obliga a usar `Sequence` (aquí, `readonly Animal[]`) en toda función que solo lee.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe <code>formatear</code> con sobrecargas: con un <code>Date</code> devuelve <code>string</code>; con un <code>Date[]</code>, <code>string[]</code>. Luego reescríbela sin sobrecargas y compara.</summary>

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

function formatear(fecha: Date): string;
function formatear(fechas: Date[]): string[];
function formatear(x: Date | Date[]): string | string[] {
  const una = (d: Date) => d.toISOString().slice(0, 10);
  return Array.isArray(x) ? x.map(una) : una(x);
}

const uno = formatear(new Date(Date.UTC(2026, 10, 30)));
const varios = formatear([new Date(Date.UTC(2026, 0, 1))]);
ok<Igual<typeof uno, string>>();
ok<Igual<typeof varios, string[]>>();
console.log(uno, varios); // => 2026-11-30 [ '2026-01-01' ]

function conDudoso(dudoso: Date | Date[]) {
  return formatear(dudoso); // error: TS2769
}
```

Con sobrecargas, cada llamada tiene un retorno preciso, pero un argumento de tipo unión no encaja en ninguna firma (TS2769). Sin sobrecargas, con `formatear(x: Date | Date[]): string | string[]`, todo se acepta, pero quien llama recibe `string | string[]` y tiene que estrecharlo. Para tener las dos ventajas, añade una tercera sobrecarga con la unión al final, o usa un genérico con un tipo condicional (capítulo 14).
</details>

<details class="ej" markdown="1">
<summary>3. Revisas un PR generado por IA con <code>interface Props { onGuardar(datos: Usuario | null): void }</code>, y el componente padre le pasa <code>(u: Usuario) => api.guardar(u.id)</code>. Compila. ¿Hay un bug? ¿Cómo harías que el compilador lo vea?</summary>

Sí. `onGuardar` está declarado con **sintaxis de método**, así que sus parámetros se comparan de forma bivariante: como `Usuario` es asignable a `Usuario | null`, la asignación pasa. Pero el componente hijo puede llamar a `onGuardar(null)` (su tipo se lo permite) y el padre hará `null.id`: un `TypeError` en producción.

Cambia la declaración a **sintaxis de propiedad**:

```ts
interface Usuario { id: number }
interface Props { onGuardar: (datos: Usuario | null) => void }

const props: Props = {
  onGuardar: (u: Usuario) => console.log(u.id), // error: TS2322
};
const corregido: Props = {
  onGuardar: (u) => console.log(u?.id ?? "sin usuario"),
};
corregido.onGuardar(null);
```

Ahora el *checker* compara de forma contravariante y señala la flecha; la corrección es que el padre maneje `null`. Al revisar, desconfía de los *callbacks* con sintaxis de método en props y servicios. La regla `method-signature-style` de typescript-eslint obliga a usar la de propiedad.
</details>
