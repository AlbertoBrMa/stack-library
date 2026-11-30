# *Narrowing* y análisis de flujo

En `function f(x: string | null)`, `x` es `string | null`, pero dentro de un `if (x !== null)`, o tras un `return` temprano, el compilador te deja llamar a `x.toUpperCase()`. El tipo de `x` **depende del punto del código**. Eso es el ***narrowing*** (estrechamiento): lo que permite escribir JavaScript normal, con sus `typeof`, `if` y `switch`, y que el compilador lo entienda.

Vas a ver el **grafo de flujo de control** que construye el *binder* y que el *checker* recorre hacia atrás; las formas de estrechar; las **uniones discriminadas** y la **exhaustividad**; los predicados y las aserciones; y los **límites**: dónde se pierde el *narrowing* y dónde el compilador confía en algo que ya no es verdad.

## El grafo de flujo de control

El *narrowing* se apoya en una estructura que construye el ***binder*** (capítulo 2) al recorrer el AST: el **grafo de flujo de control**. Cada punto relevante (una condición, una asignación, una llamada, la unión de dos ramas) es un ***flow node*** que apunta a sus **antecedentes**: de dónde puede venir la ejecución.

Puedes verlo con la API clásica del compilador de la 6 (la 7 solo publica una API marcada como inestable, `typescript/unstable/*`; capítulo 2). Para esta función:

```ts
function f(x: string | number | null) {
  if (x === null) return 0;
  if (typeof x === "string") {
    x = x.length;
  }
  return x;
}

console.log(f("hola"), f(7), f(null)); // => 4 7 0
```

Este es el grafo que cuelga de la `x` del `return x` final, sacado con un pequeño script que recorre `flowNode` y sus `antecedent` (sin los *flags* internos `Referenced` y `Shared`):

```text
#1 BranchLabel
  #2 Assignment  [x = x.length]
    #3 TrueCondition  [typeof x === "string"]
      #4 FalseCondition  [x === null]
        #5 Start
  #6 FalseCondition  [typeof x === "string"]
    -> #4
```

Al `return x` se llega por una **etiqueta de unión** (`BranchLabel`, #1) con dos caminos: por la asignación (#2), tras un `typeof` verdadero (#3), o por el `typeof` falso (#6). Los dos vienen de que `x === null` fue **falso** (#4), y todo empieza en el inicio de la función (#5).

Cuando el *checker* necesita el tipo de `x` en ese punto, llama a `getFlowTypeOfReference` (con ese nombre en la 6 y en la 7, en `internal/checker/flow.go`), que **recorre el grafo hacia atrás** desde la referencia (`getTypeAtFlowNode`), partiendo del tipo declarado:

- En `Start` (#5), el tipo es el declarado: `string | number | null`.
- `FalseCondition [x === null]` (#4) lo estrecha a `string | number`.
- Por la rama #6, `FalseCondition [typeof x === "string"]` deja `number`.
- Por la rama #2, la asignación fija el tipo al del valor asignado: `number` (`x.length`).
- En el `BranchLabel` (#1), los tipos de las dos ramas se **unen**: `number | number`, o sea, `number`.

El tipo de una referencia en un punto es la unión, sobre todos los caminos que llegan a él, del tipo declarado filtrado por las condiciones y asignaciones del camino. Los bucles añaden `LoopLabel` (se itera hasta que el tipo deja de cambiar) y hay nodos para `switch`, llamadas y mutaciones de arrays. Y es **perezoso**: solo se calcula para las referencias cuyo tipo alguien pide.

## `typeof`, igualdad y *truthiness*

Cada clase de condición tiene su función en el *checker* (`narrowTypeByTypeof`, `narrowTypeByTruthiness`, `narrowTypeByEquality`…), que filtra los miembros de la unión compatibles con ella:

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

function describir(valor: string | number | boolean | null | undefined): string {
  if (typeof valor === "object") {
    ok<Igual<typeof valor, null>>();
    return "nulo";
  }
  if (valor == null) {
    ok<Igual<typeof valor, undefined>>();
    return "sin valor";
  }
  if (typeof valor === "string" || typeof valor === "number") {
    return `texto o número: ${valor}`;
  }
  ok<Igual<typeof valor, boolean>>();
  return valor ? "sí" : "no";
}

console.log(describir(null), describir(undefined), describir(false)); // => nulo sin valor no
```

`typeof valor === "object"` deja solo `null`: el compilador conoce la rareza histórica de `typeof null` (capítulo 3 de *JavaScript por dentro*). `valor == null`, con doble igual, cubre `null` y `undefined` a la vez, que es justo lo que hace en ejecución.

El *truthiness* (`if (valor)`) tiene una trampa: también descarta `0`, `""` y `NaN`. El compilador lo modela con precisión:

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

function paginar(pagina: number | undefined): number {
  if (pagina) {
    ok<Igual<typeof pagina, number>>();
    return pagina;
  }
  ok<Igual<typeof pagina, number | undefined>>();
  return 1;
}

console.log(paginar(3), paginar(0), paginar(undefined)); // => 3 1 1
```

En la rama falsa, `pagina` sigue siendo `number | undefined`, porque `0` es falsy: `paginar(0)` devuelve `1`. No es un error de compilación, pero el tipo de esa rama te avisa. Para «no está definido», compara con `undefined` o usa `??`.

## `instanceof` e `in`

`instanceof` estrecha a la clase (o a cualquier cosa con un `Symbol.hasInstance` tipado). Es lo habitual con errores, ya que en un `catch` la variable es `unknown` (capítulo 12 de *JavaScript por dentro* y capítulo 20):

```ts
class ErrorHttp extends Error {
  estado: number;
  constructor(estado: number) {
    super(`HTTP ${estado}`);
    this.estado = estado;
  }
}

function mensaje(error: unknown): string {
  if (error instanceof ErrorHttp) return `estado ${error.estado}`;
  if (error instanceof Error) return error.message;
  return String(error);
}

console.log(mensaje(new ErrorHttp(404)), mensaje(new Error("roto")), mensaje(42)); // => estado 404 roto 42
```

El operador `in` estrecha uniones de objetos según tengan o no una propiedad. Y desde la 4.9, si el tipo no la menciona, la **añade** como `unknown`:

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

type Gato = { maullar: () => string };
type Perro = { ladrar: () => string };

function hablar(animal: Gato | Perro): string {
  if ("maullar" in animal) return animal.maullar();
  return animal.ladrar();
}

function tieneId(valor: object) {
  if ("id" in valor) {
    ok<Igual<typeof valor, object & Record<"id", unknown>>>();
    return valor.id;
  }
  return undefined;
}

console.log(hablar({ ladrar: () => "guau" }), tieneId({ id: 7 })); // => guau 7
```

Ojo: un `Perro` que además tenga `maullar` (el tipado estructural lo permite, capítulo 5) caería en la rama equivocada; el compilador asume que nadie tiene propiedades que no declara. Si diseñas tú el tipo, mejor un discriminante explícito.

## Asignaciones: el tipo declarado y el tipo actual

Tras `x = valor`, el tipo de `x` es el del valor asignado **filtrado por el tipo declarado**: los miembros de la unión declarada que admiten el valor (`getAssignmentReducedType`).

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

let id: string | number = "u-1";
ok<Igual<typeof id, string>>();
id.toUpperCase();

id = 42;
ok<Igual<typeof id, number>>();
try {
  id.toUpperCase(); // error: TS2339
} catch (error) {
  console.log(error instanceof TypeError); // => true
}

id = "u-2";
console.log(id.toUpperCase()); // => U-2

let metodo = "GET";
let activo = true;
ok<Igual<typeof metodo, string>>();
ok<Igual<typeof activo, true>>();
```

El tipo **declarado** limita lo que puedes asignar; el **actual** (el estrechado) dice lo que puedes hacer con el valor en ese punto. Como se filtra una unión, solo estrecha si el declarado lo es: `metodo` se declara `string` (capítulo 6) y sigue siéndolo, pero `boolean` es la unión `true | false` (capítulo 8), así que `activo` vale `true` en ese punto.

## Uniones discriminadas

La forma más útil de *narrowing* es la **unión discriminada**: objetos que comparten una propiedad (el **discriminante**) con un literal distinto en cada miembro. Al comprobarlo, el *checker* elige el miembro (`narrowTypeByDiscriminant`):

```ts
type Estado =
  | { tipo: "cargando" }
  | { tipo: "ok"; datos: string[] }
  | { tipo: "error"; mensaje: string; reintentable: boolean };

function pintar(estado: Estado): string {
  switch (estado.tipo) {
    case "cargando":
      return "…";
    case "ok":
      return estado.datos.join(", ");
    case "error":
      return estado.reintentable ? `${estado.mensaje} (reintentar)` : estado.mensaje;
  }
}

console.log(pintar({ tipo: "ok", datos: ["a", "b"] })); // => a, b
console.log(pintar({ tipo: "error", mensaje: "500", reintentable: true })); // => 500 (reintentar)
```

Es el patrón de estado de un componente de React o un *reducer* (capítulo 21): imposible leer `datos` si el estado es `"error"`. Frente a un objeto con todo opcional (`{ cargando?: boolean; datos?: string[]; error?: string }`), elimina estados absurdos como «cargando y con error».

El *checker* también entiende el discriminante desestructurado (desde la 4.6) y en una variable `const` aparte:

```ts
type Accion = { tipo: "sumar"; cantidad: number } | { tipo: "reiniciar" };

function aplicar(total: number, accion: Accion): number {
  const { tipo } = accion;
  if (tipo === "sumar") return total + accion.cantidad;
  return 0;
}

console.log(aplicar(5, { tipo: "sumar", cantidad: 3 })); // => 8
```

## `never` y la exhaustividad

Cada rama del `switch` quita miembros de la unión. Si las cubres todas, lo que queda es el conjunto vacío, `never` (capítulo 8). Por eso `pintar` no necesita un `return` final: el *checker* sabe que el final es inalcanzable. Si añades una variante y no la tratas, el aviso llega como TS2366 (*«Function lacks ending return statement…»*), lejos de la causa y solo si la función devuelve algo. Mejor hacerlo explícito: llevar el valor sobrante a un sitio que exige `never`, con la clásica `assertNever` o con `satisfies never`:

```ts
type Forma = { tipo: "circulo" } | { tipo: "cuadrado" } | { tipo: "triangulo"; base: number };

function assertNever(valor: never): never {
  throw new Error(`caso no tratado: ${JSON.stringify(valor)}`);
}

function lados(forma: Forma): number {
  switch (forma.tipo) {
    case "circulo":
      return 0;
    case "cuadrado":
      return 4;
    default:
      return assertNever(forma); // error: TS2345
  }
}

function nombre(forma: Forma): string {
  if (forma.tipo === "circulo") return "círculo";
  if (forma.tipo === "cuadrado") return "cuadrado";
  forma satisfies never; // error: TS1360
  return "desconocida";
}

console.log(lados({ tipo: "cuadrado" }), nombre({ tipo: "circulo" })); // => 4 círculo
```

Los errores nombran lo que falta: *«Argument of type '{ tipo: "triangulo"; base: number; }' is not assignable to parameter of type 'never'»*. `assertNever` protege además en ejecución: si el backend añade un `tipo` antes que el frontend, lanza en vez de seguir con datos sin tratar. `satisfies never` no hace nada en ejecución.

## Predicados de tipo: `x is T`

Cuando la condición es demasiado compleja o quieres reutilizarla, un **predicado de tipo** es una función que devuelve `boolean` y cuyo tipo de retorno se escribe `valor is T`: le dice al *checker* que, si devuelve `true`, el argumento es un `T`, y si devuelve `false`, no lo es.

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

const recibido: unknown = JSON.parse('{"id": 1, "nombre": "Ana"}');
if (esUsuario(recibido)) {
  console.log(recibido.nombre.toUpperCase()); // => ANA
}
```

Es la herramienta básica para validar datos de fuera a mano (capítulo 20). Pero **el compilador no comprueba que el cuerpo diga la verdad**, solo que devuelva un `boolean`:

```ts
interface Usuario {
  id: number;
  nombre: string;
}

const esUsuarioMentira = (valor: unknown): valor is Usuario => typeof valor === "object";

const recibido: unknown = { id: 1 };
if (esUsuarioMentira(recibido)) {
  try {
    recibido.nombre.toUpperCase();
  } catch (error) {
    console.log(error instanceof TypeError); // => true
  }
}
```

Un predicado es una **promesa** que haces al compilador, como un `as` con forma de función: al revisar código, lee con atención el cuerpo de cada `is`.

## Funciones de aserción: `asserts x is T`

Una **función de aserción** dice «si vuelvo, la condición es cierta» (si no, lanza). Tras la llamada, el tipo queda estrechado sin necesidad de `if`:

```ts
function afirmarTexto(valor: unknown, campo: string): asserts valor is string {
  if (typeof valor !== "string") throw new TypeError(`${campo} debe ser texto`);
}

function saludar(datos: Record<string, unknown>): string {
  afirmarTexto(datos.nombre, "nombre");
  return `hola, ${datos.nombre.toUpperCase()}`;
}

console.log(saludar({ nombre: "ana" })); // => hola, ANA
try {
  saludar({ nombre: 3 });
} catch (error) {
  console.log(error instanceof TypeError); // => true
}
```

Estrecha `datos.nombre`, una propiedad: el análisis sigue **referencias** (variables, parámetros, `this` y accesos a propiedades sobre ellos; lo decide `isMatchingReference`). Y tiene una restricción que sorprende:

```ts
const afirmarNumero = (valor: unknown): asserts valor is number => {
  if (typeof valor !== "number") throw new TypeError("no es un número");
};

function doble(valor: unknown): number {
  afirmarNumero(valor); // error: TS2775
  return valor * 2; // error: TS18046
}

const afirmarNumeroAnotado: (valor: unknown) => asserts valor is number = afirmarNumero;
function triple(valor: unknown): number {
  afirmarNumeroAnotado(valor);
  return valor * 3;
}

console.log(triple(2)); // => 6
```

TS2775: *«Assertions require every name in the call target to be declared with an explicit type annotation»*. Para saber si una llamada (un nodo `Call` del grafo) estrecha algo, el análisis de flujo necesita el tipo de la función en mitad del análisis; si tuviera que inferirlo, podría necesitar a su vez el análisis de flujo, un ciclo. Así que solo mira tipos escritos (`getExplicitTypeOfSymbol`): una declaración `function` o una anotación. Como la aserción no se aplica, `valor` sigue siendo `unknown` y la línea siguiente también falla.

## Predicados inferidos (TypeScript 5.5)

Hasta la 5.4, este código daba tipos decepcionantes:

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

const ids = [3, undefined, 7, undefined];
const definidos = ids.filter((id) => id !== undefined);
ok<Igual<typeof definidos, number[]>>();

const esNumero = (x: unknown) => typeof x === "number";
ok<Igual<typeof esNumero, (x: unknown) => x is number>>();

const veraces = ids.filter((id) => id);
ok<Igual<typeof veraces, (number | undefined)[]>>();

console.log(definidos, veraces); // => [ 3, 7 ] [ 3, 7 ]
```

Antes, `definidos` era `(number | undefined)[]`. Desde la 5.5, el *checker* **infiere** un predicado (`getTypePredicateFromBody`) si una función sin retorno anotado tiene un único `return` booleano, no reasigna el parámetro y la condición vale en los dos sentidos: con `true`, el parámetro es `T`; con `false`, **no** lo es. Por eso `(id) => id` no se convierte en `id is number`: devolver algo falsy no significa que `id` no sea un número (podría ser `0`), y en ejecución también quitaría los ceros.

## Los límites del *narrowing*

El *narrowing* es **local** (no mira qué hacen las funciones que llama) y, a veces, **optimista** (si no sabe si algo ha cambiado, asume que no).

**Las *closures* y `let`.** Un *callback* se puede ejecutar en cualquier momento. Si la variable capturada es `let` y se reasigna **después** de crear la *closure*, el compilador no sabe qué valor verá y vuelve al tipo declarado:

```ts
function conLet(entrada: string | null) {
  let valor = entrada;
  if (valor !== null) {
    setTimeout(() => valor.length); // error: TS18047
  }
  valor = null;
}

function sinReasignarDespues(entrada: string | null) {
  let valor = entrada;
  if (valor !== null) {
    setTimeout(() => console.log(valor.length)); // aquí sí
  }
}

function conConst(entrada: string | null) {
  const valor = entrada;
  if (valor !== null) {
    setTimeout(() => valor.length);
  }
}

sinReasignarDespues("hola");
conConst("hola");
```

TS18047, *«'valor' is possibly 'null'»*, y con razón: el `setTimeout` se ejecuta después de `valor = null`. Desde la 5.4, el estrechamiento se conserva si no hay asignaciones **después** de crear la *closure* (`sinReasignarDespues`; antes de la 5.4 también daba error). Con `const` nunca hay problema: si el compilador pierde el tipo en un *callback*, copia el valor a una `const`.

**Las propiedades después de una llamada.** Aquí el compilador es optimista, y se equivoca:

```ts
interface Sesion {
  usuario: string | null;
  cerrar(): void;
}

const sesion: Sesion = {
  usuario: "ana",
  cerrar() {
    this.usuario = null;
  },
};

function despedir(s: Sesion): string {
  if (s.usuario !== null) {
    s.cerrar();
    return s.usuario.toUpperCase(); // el compilador sigue creyendo que es string
  }
  return "";
}

try {
  despedir(sesion);
} catch (error) {
  console.log(error instanceof TypeError); // => true
}
```

Una llamada **no invalida** el *narrowing* de las propiedades: si lo hiciera, habría que volver a comprobar cada propiedad tras cada `console.log`. El equipo de TypeScript eligió este compromiso (*issue* #9998 de microsoft/TypeScript, «Trade-offs in Control Flow Analysis»), y es un agujero conocido (capítulo 22). Lo mismo pasa tras un `await`.

**Lo que no es una referencia.** El análisis sigue `x`, `x.y.z`, `x["literal"]` y, desde la 5.5, `x[clave]` si ni `x` ni `clave` se reasignan. `obtener().valor` no: cada llamada es un valor nuevo, y comprobar una no estrecha la siguiente. Guarda el resultado en una `const`.

## Resumen

- El tipo de una variable **depende del punto del código**: el *binder* construye un **grafo de flujo** y el *checker* lo recorre **hacia atrás** desde cada referencia, filtrando el tipo declarado.
- `typeof`, igualdad, *truthiness*, `instanceof` e `in` estrechan uniones. El *truthiness* descarta también `0` y `""`.
- Una **asignación** fija el tipo actual al asignado, dentro del límite del tipo **declarado** (solo estrecha si el declarado es una unión).
- Las **uniones discriminadas** son la forma más útil de modelar estados.
- Cubrir todos los casos deja `never`. La **exhaustividad** se comprueba con `assertNever` (que además lanza en ejecución) o `satisfies never`.
- Los **predicados de tipo** (`x is T`) y las **funciones de aserción** (`asserts x is T`) enseñan al compilador a estrechar, pero **no se comprueban**: son promesas. Las aserciones exigen tipos anotados explícitamente (TS2775).
- Desde la 5.5, el *checker* **infiere predicados** de funciones simples si la condición vale en los dos sentidos (por eso `filter((x) => x)` no estrecha).
- Límites: en *closures* se pierde con `let` reasignado después (5.4 lo mejoró); las llamadas y `await` **no invalidan** el *narrowing* de propiedades (agujero conocido); las llamadas no son referencias.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué en <code>if (s.usuario !== null) { s.cerrar(); s.usuario.length }</code> el compilador no se queja, y en cambio en una <em>closure</em> con <code>let</code> sí?</summary>

Son compromisos opuestos. En la *closure*, el compilador ve una asignación posterior a la variable y no sabe cuándo se ejecutará el *callback*: volver al tipo declarado es barato (afecta a una variable en un *callback*) y evita un error real. Tras una llamada, invalidar todas las propiedades rompería casi todo el código, y el análisis es local (no mira qué modifica `cerrar`), así que asume que nada cambia. Conservador en un caso, optimista en el otro. La defensa en el segundo es copiar a una `const` lo que comprobaste:

```ts
interface Sesion {
  usuario: string | null;
  cerrar(): void;
}

function despedir(s: Sesion): string {
  const usuario = s.usuario;
  if (usuario === null) return "";
  s.cerrar();
  return usuario.toUpperCase();
}

const sesion: Sesion = { usuario: "ana", cerrar() { this.usuario = null; } };
console.log(despedir(sesion), sesion.usuario); // => ANA null
```
</details>

<details class="ej" markdown="1">
<summary>2. Modela la respuesta de un <code>fetch</code> a tu API FastAPI como una unión discriminada (<code>"ok"</code> con datos, <code>"no_encontrado"</code>, <code>"error"</code> con código) y escribe <code>describir</code> con comprobación de exhaustividad.</summary>

El discriminante `estado` separa las variantes y cada una lleva solo sus campos. `assertNever` en el `default` hace que añadir una variante obligue a tratarla:

```ts
type Respuesta<T> =
  | { estado: "ok"; datos: T }
  | { estado: "no_encontrado" }
  | { estado: "error"; codigo: number };

function assertNever(valor: never): never {
  throw new Error(`variante no tratada: ${JSON.stringify(valor)}`);
}

function describir(respuesta: Respuesta<{ nombre: string }>): string {
  switch (respuesta.estado) {
    case "ok":
      return `usuario ${respuesta.datos.nombre}`;
    case "no_encontrado":
      return "no existe";
    case "error":
      return `fallo ${respuesta.codigo}`;
    default:
      return assertNever(respuesta);
  }
}

console.log(describir({ estado: "ok", datos: { nombre: "Ana" } })); // => usuario Ana
console.log(describir({ estado: "error", codigo: 503 })); // => fallo 503
```

El tipo no comprueba nada en ejecución: el JSON del backend hay que validarlo al recibirlo (capítulo 20). `assertNever` es la última red ante un `estado` desconocido.
</details>

<details class="ej" markdown="1">
<summary>3. En una revisión aparece <code>const esAdmin = (u: Usuario): u is Admin =&gt; u.rol !== "invitado";</code>, con <code>rol: "admin" | "editor" | "invitado"</code>. ¿Qué está mal y cómo lo corriges?</summary>

El predicado miente: con un `editor` también devuelve `true`, y el compilador lo trata como `Admin`, porque no comprueba el cuerpo contra lo que promete. Lo más seguro es **no escribir el predicado a mano**: con una condición sobre el discriminante, el *checker* infiere uno correcto (5.5).

```ts
type Admin = { rol: "admin"; permisos: string[] };
type Editor = { rol: "editor"; secciones: string[] };
type Invitado = { rol: "invitado" };
type Usuario = Admin | Editor | Invitado;

const esAdminMal = (u: Usuario): u is Admin => u.rol !== "invitado";
const esAdmin = (u: Usuario) => u.rol === "admin";

const editor: Usuario = { rol: "editor", secciones: ["blog"] };
const usuarios: Usuario[] = [editor, { rol: "admin", permisos: ["todo"] }];

console.log(usuarios.filter(esAdminMal).map((a) => a.permisos)); // => [ undefined, [ 'todo' ] ]
console.log(usuarios.filter(esAdmin).map((a) => a.permisos)); // => [ [ 'todo' ] ]
```

Con `esAdminMal`, `a.permisos` compila pero vale `undefined` para el editor. `esAdmin` recibe el predicado inferido `u is Admin`, verdadero en los dos sentidos.
</details>
