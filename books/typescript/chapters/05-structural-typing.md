# Tipado estructural

Si vienes de Java, que TypeScript acepte un objeto que «no es» del tipo pedido parece un error del compilador. Si vienes de Python, suena a *duck typing*. Las dos impresiones tienen parte de razón, y saber dónde está la frontera es lo que separa leer los errores del compilador de pelearse con ellos.

En este capítulo vas a ver la regla central del sistema de tipos, la **asignabilidad estructural**: qué hace el *checker* al comparar dos tipos, por qué un literal de objeto se comprueba más estrictamente que una variable, qué significan de verdad `?` y `readonly`, y cómo conseguir un tipo **nominal** cuando lo necesitas (para no mezclar el id de un usuario con el de un pedido).

## Por forma, no por nombre

En un sistema de tipos **nominal**, como el de Java, un valor es de tipo `Punto` si su clase se llama `Punto` o declara que lo es (`extends`, `implements`). Dos clases con los mismos campos, `Euros` y `Dolares`, son incompatibles porque se llaman distinto. En un sistema **estructural**, como el de TypeScript, lo único que importa es la **forma**: qué propiedades tiene el valor y de qué tipos son.

```ts
interface Punto {
  x: number;
  y: number;
}

function distanciaAlOrigen(p: Punto): number {
  return Math.hypot(p.x, p.y);
}

class Pixel {
  x = 3;
  y = 4;
  color = "rojo";
}

const coordenadas = { x: 6, y: 8, etiqueta: "B" };

console.log(distanciaAlOrigen(new Pixel())); // => 5
console.log(distanciaAlOrigen(coordenadas)); // => 10
```

`Pixel` no menciona `Punto` en ningún sitio, y `coordenadas` tiene una propiedad de más. Da igual: los dos tienen `x: number` e `y: number`, así que encajan. Una interfaz de TypeScript no es un contrato que haya que firmar, es una **descripción** de una forma.

La razón es práctica: en JavaScript los objetos se crean con literales, se combinan con *spread* y viajan como JSON (capítulos 4 y 19 de *JavaScript por dentro*). Casi ningún valor tiene una clase con nombre, así que un tipado nominal obligaría a declarar relaciones que el código nunca expresa.

En Python existen las dos cosas: las clases normales y `abc.ABC` son nominales, y `typing.Protocol` es estructural (capítulo 13 de *Python por dentro*). Este `Protocol` es el equivalente directo de la interfaz `Punto`:

```py
from typing import Protocol

class Punto(Protocol):
    x: float
    y: float

class Pixel:  # no hereda de Punto
    def __init__(self) -> None:
        self.x, self.y = 3.0, 4.0
```

mypy acepta un `Pixel` donde se pide un `Punto`, igual que tsc. La diferencia es de grado: en Python lo nominal es lo normal y `Protocol` es la excepción que pides; en TypeScript es al revés, todo es estructural salvo un par de casos que verás al final del capítulo. Lo que comparten: en ejecución no queda nada de esta comprobación (capítulo 1), así que si los datos vienen de fuera (un `fetch`, un `JSON.parse`), su forma no la ha comprobado nadie (capítulo 20).

## La relación de asignabilidad del *checker*

Cuando asignas a una variable anotada, pasas un argumento o devuelves un valor, el *checker* se hace siempre la misma pregunta: **¿el tipo origen (*source*) es asignable al tipo destino (*target*)?** En el código del compilador eso es `isTypeAssignableTo(source, target)`, que existe con ese nombre tanto en TypeScript 6 (`src/compiler/checker.ts`) como en TypeScript 7 (`internal/checker/relater.go`, en el repositorio typescript-go).

La asignabilidad es una de varias **relaciones** que el *checker* calcula con el mismo motor (`isTypeRelatedTo` y, para los objetos, `structuredTypeRelatedTo`), con reglas algo distintas:

- **Asignabilidad** (`assignableRelation`): la de las asignaciones, los argumentos y los retornos. Es la que más ves.
- **Comparabilidad** (`comparableRelation`): más permisiva, para `===` y `as`. Por eso `"x" as number` da TS2352: no hay solapamiento posible.
- **Subtipo** y **subtipo estricto**: para simplificar uniones y elegir candidatos en la inferencia (capítulos 6 y 8).
- **Identidad** (`identityRelation`): los dos tipos tienen que ser el mismo. Es la que usa el ayudante `Igual` que se explica en el capítulo 6.

Para dos objetos, la asignabilidad es una regla recursiva: **para cada propiedad del destino, el origen tiene que tener una propiedad con ese nombre** (salvo que en el destino sea opcional) **cuyo tipo sea asignable al de la propiedad del destino**. Además se comparan las firmas de llamada, de construcción y de índice. Las propiedades de más no importan: tener más propiedades es ser *más específico*, y lo específico vale donde se pide lo general.

Por eso, cuando la comparación falla en lo hondo de un objeto, tsc cuenta el camino:

```ts
interface Usuario {
  nombre: string;
  direccion: { calle: string; numero: number };
}

const datos = { nombre: "Ana", direccion: { calle: "Mayor", numero: "3" } };
const usuario: Usuario = datos; // error: TS2322
```

```text
error TS2322: Type '{ nombre: string; direccion: { calle: string; numero: string; }; }' is not assignable to type 'Usuario'.
  The types of 'direccion.numero' are incompatible between these types.
    Type 'string' is not assignable to type 'number'.
```

Se lee de abajo arriba: la causa real es la última línea y las de arriba son el contexto (en qué propiedad, dentro de qué tipo). Esa cadena es la **elaboración** del error: mientras compara, el *checker* va apilando mensajes que solo imprime si la comparación falla. En un error de cinco líneas sobre un tipo de una librería, ve directo a la última.

!!! nota "Garantía frente a detalle de implementación"
    TypeScript no tiene una especificación formal al día (la que hubo se archivó hace años): lo «garantizado» es lo que documentan el manual y las *release notes*. Cuántas relaciones hay, cómo se llaman las funciones o que los resultados se guarden en una caché por pareja de tipos (en las dos versiones, un mapa por relación con claves de `getRelationKey`) es detalle de implementación: ayuda a entender los mensajes y el rendimiento, pero puede cambiar.

## Propiedades de más: los objetos «frescos»

Si las propiedades de más no importan, ¿por qué esto falla?

```ts
interface Punto {
  x: number;
  y: number;
}

const p: Punto = { x: 1, y: 2, z: 3 }; // error: TS2353

const temporal = { x: 1, y: 2, z: 3 };
const q: Punto = temporal;

console.log(q); // => { x: 1, y: 2, z: 3 }
```

El primer caso da *«Object literal may only specify known properties, and 'z' does not exist in type 'Punto'»*; el segundo, con exactamente los mismos valores, pasa sin quejas. La diferencia no es el tipo sino **de dónde viene**.

Un literal de objeto escrito directamente donde se espera un tipo es **fresco** (*fresh*): el *checker* le pone una marca (`ObjectFlags.FreshLiteral` en la 6, `ObjectFlagsFreshLiteral` en la 7) y, antes de la comparación estructural normal, ejecuta una comprobación extra, `hasExcessProperties`, que rechaza cualquier propiedad que el destino no conozca. En cuanto el literal se guarda en una variable, el tipo de la variable es la versión «regular» del literal, sin la marca (`getRegularTypeOfObjectLiteral`), y ya solo se aplica la regla estructural.

¿Por qué esta asimetría? Una **variable** con propiedades de más probablemente se usa también para otras cosas, y el destino solo necesita una parte. Pero si escribes un **literal** directamente en el sitio, nadie más puede ver esas propiedades: el único que va a leer el objeto es el destino, y no las conoce. Casi seguro, es una **errata**.

Donde más se nota es en los objetos de opciones, que suelen tener todas las propiedades opcionales:

```ts
interface Opciones {
  timeout?: number;
  reintentos?: number;
}

function conectar(opciones: Opciones): number {
  return opciones.timeout ?? 1000;
}

console.log(conectar({ timeout: 50 })); // => 50
conectar({ timeut: 50 }); // error: TS2561
```

tsc incluso sugiere el nombre correcto (*«Did you mean to write 'timeout'?»*). Sin esta comprobación, `{ timeut: 50 }` sería un `Opciones` válido (nada es obligatorio y lo de más no cuenta) y la errata llegaría a producción como un `timeout` ignorado.

Para esos tipos con todo opcional hay una segunda red, que funciona también con variables: la **detección de tipos débiles** (`isWeakType`). Si el destino solo tiene propiedades opcionales y el origen **no comparte ninguna**, el *checker* lo rechaza con TS2559 (*«Type '{ timeut: number; }' has no properties in common with type 'Opciones'»*), aunque el origen no sea fresco:

```ts
interface Opciones {
  timeout?: number;
  reintentos?: number;
}

const leidas = { timeut: 50 };
const opciones: Opciones = leidas; // error: TS2559

const mezcla = { timeut: 50, reintentos: 2 };
const opciones2: Opciones = mezcla;
console.log(opciones2.reintentos); // => 2
```

`mezcla` comparte `reintentos`, así que pasa, con su errata incluida. Las dos comprobaciones son heurísticas contra erratas, no parte de la regla estructural: por eso tienen sus propios códigos.

Dos detalles que conviene conocer de la comprobación de frescura:

- **Con uniones**, una propiedad es «de más» solo si no existe en **ningún** miembro de la unión. Con una unión discriminada (capítulo 7), el *checker* primero elige el miembro por el discriminante y comprueba contra ese.
- **Un `as` la desactiva**: `{ x: 1, y: 2, z: 3 } as Punto` compila. Otra razón para desconfiar de los `as` en el código que revisas (capítulo 22).

## `{}` y `object`: los tipos casi vacíos

Llevando la regla estructural al extremo: si un tipo **no exige ninguna propiedad**, cualquier valor que tenga propiedades (aunque sea a través de su prototipo) encaja. Ese tipo es `{}`, y lo cumplen también los primitivos, porque `(3).toFixed` existe:

```ts
const a: {} = 0;
const b: {} = "texto";
const c: { length: number } = "hola";
const d: {} = null; // error: TS2322
const e: object = 0; // error: TS2322

console.log(c.length); // => 4
```

`{}` significa «cualquier valor salvo `null` y `undefined`», no «un objeto vacío»; «cualquier objeto, pero no un primitivo» es `object`, en minúscula. Y `{ length: number }` acepta una cadena porque el *checker* busca las propiedades de un primitivo en su tipo envoltorio (`String`), como JavaScript las busca en `String.prototype` (capítulo 3 de *JavaScript por dentro*). El capítulo 8 estudia estos tipos como conjuntos de valores.

## Propiedades opcionales y `exactOptionalPropertyTypes`

`apodo?: string` se lee como «puede no estar». Pero en JavaScript «no estar» y «estar con valor `undefined`» son cosas distintas: `in`, `Object.keys`, el *spread* y `JSON.stringify` las distinguen. Con `strict`, TypeScript las trata igual: `apodo` es `string | undefined` y acepta las dos.

```ts
interface Perfil {
  apodo?: string;
}

const sinApodo: Perfil = {};
const apodoIndefinido: Perfil = { apodo: undefined };

console.log("apodo" in sinApodo, "apodo" in apodoIndefinido); // => false true
console.log({ apodo: "Ana", ...apodoIndefinido }); // => { apodo: undefined }
```

El segundo `console.log` es un bug típico al aplicar cambios parciales: el `apodo: undefined` explícito **borra** el valor anterior, porque el *spread* copia la propiedad aunque valga `undefined`.

La opción `exactOptionalPropertyTypes` (no está incluida en `strict`; capítulo 3) separa las dos cosas: `apodo?: string` pasa a significar «puede faltar, pero si está, es un `string`». Si de verdad quieres permitir `undefined`, lo escribes: `apodo?: string | undefined`.

```ts
// tsc: --exactOptionalPropertyTypes
interface Perfil {
  apodo?: string;
}
interface PerfilBorrable {
  apodo?: string | undefined;
}

const sinApodo: Perfil = {};
const apodoIndefinido: Perfil = { apodo: undefined }; // error: TS2375
const borrable: PerfilBorrable = { apodo: undefined };

console.log(Object.keys(sinApodo).length, Object.keys(borrable)); // => 0 [ 'apodo' ]
```

El mensaje de TS2375 lo dice claro: *«… with 'exactOptionalPropertyTypes: true'. Consider adding 'undefined' to the types of the target's properties»*.

## `readonly`: una promesa superficial y de una sola dirección

`readonly` marca una propiedad que no se puede reasignar **a través de ese tipo**. Tiene dos límites que sorprenden, y los dos salen de la regla estructural.

El primero: es **superficial**. Protege la propiedad, no lo que hay dentro, exactamente como `const` protege la variable y no el objeto (capítulo 6 de *JavaScript por dentro*).

El segundo, más grave: **un tipo con `readonly` es asignable al mismo tipo sin `readonly`**. La asignabilidad no mira el modificador, así que una asignación lo «quita»:

```ts
interface Config {
  readonly entorno: string;
  readonly limites: { peticiones: number };
}

const config: Config = { entorno: "prod", limites: { peticiones: 100 } };

config.entorno = "dev"; // error: TS2540
config.limites.peticiones = 1; // readonly es superficial

const mutable: { entorno: string } = config; // sin error
mutable.entorno = "dev";

console.log(config); // => { entorno: 'dev', limites: { peticiones: 1 } }
```

`readonly` es una ayuda para no equivocarte tú, no una garantía. En ejecución no queda nada de él: para inmutabilidad real, `Object.freeze` (que TypeScript tipa como `Readonly<T>`).

Hay una excepción: los **arrays y tuplas de solo lectura**. `readonly number[]` (o `ReadonlyArray<number>`) es otro tipo, sin `push`, `pop` ni `sort`, y el *checker* sí impide asignarlo a un `number[]` mutable:

```ts
const valores: readonly number[] = [3, 1, 2];
const copia: number[] = valores; // error: TS4104
const ordenados = [...valores].sort();

console.log(ordenados); // => [ 1, 2, 3 ]
```

Funciona porque a `ReadonlyArray` le faltan los métodos que mutan, que `Array` exige; TS4104 es solo un mensaje más claro para ese caso.

## Las clases también son estructurales (casi siempre)

Una clase en TypeScript declara dos cosas: un valor (la función constructora que existe en ejecución) y un tipo (la forma de sus instancias). Y ese tipo de instancia es tan estructural como una interfaz:

```ts
class Euros {
  cantidad = 10;
}

class Dolares {
  cantidad = 10;
}

const cobrar = (importe: Euros): string => `${importe.cantidad} €`;

console.log(cobrar(new Dolares())); // => 10 €
console.log(new Dolares() instanceof Euros); // => false
```

En Java, `cobrar(new Dolares())` no compilaría. Aquí compila, y la comprobación en ejecución (`instanceof`) dice lo contrario que el compilador: los tipos describen formas, `instanceof` mira la cadena de prototipos (capítulo 8 de *JavaScript por dentro*).

La excepción son los **miembros privados**. Si una clase tiene un miembro `private` o `protected` de TypeScript, solo son compatibles con ella las instancias de esa misma clase (o de sus subclases): el *checker* exige que el miembro privado venga **de la misma declaración**. Con los `#privados` de JavaScript pasa lo mismo, y aquí la regla del compilador coincide con la del lenguaje, porque en ejecución un `#id` de una clase no tiene nada que ver con un `#id` de otra:

```ts
class Pedido {
  #id: string;
  constructor(id: string) {
    this.#id = id;
  }
}

class Factura {
  #id: string;
  constructor(id: string) {
    this.#id = id;
  }
}

const anular = (pedido: Pedido): string => "anulado";

console.log(anular(new Pedido("P-1"))); // => anulado
anular(new Factura("F-1")); // error: TS2345
```

El mensaje elaborado lo explica: *«Property '#id' in type 'Factura' refers to a different member that cannot be accessed from within type 'Pedido'»*. Con `private id` el mensaje sería *«Types have separate declarations of a private property 'id'»*. La diferencia entre ambos (`private` se borra y no protege nada en ejecución; `#id` sí) se ve en el capítulo 10.

## Tipos nominales simulados: *brands*

Hay valores con la misma forma que no deberías mezclar: el id de un usuario y el de un pedido, céntimos y euros, HTML escapado y sin escapar. `type UsuarioId = string` no sirve: un alias es solo otro nombre para la misma forma.

La técnica habitual es la **marca** (*brand*): intersecar el primitivo con un objeto que tiene una propiedad que ningún valor real tiene.

```ts
type UsuarioId = string & { readonly __marca: "UsuarioId" };
type PedidoId = string & { readonly __marca: "PedidoId" };

function usuarioId(valor: string): UsuarioId {
  if (!valor.startsWith("u-")) throw new TypeError(`id de usuario no válido: ${valor}`);
  return valor as UsuarioId;
}

function cargarUsuario(id: UsuarioId): string {
  return `cargando ${id}`;
}

const id = usuarioId("u-42");
const pedido = "p-7" as PedidoId;

console.log(cargarUsuario(id)); // => cargando u-42
console.log(id.toUpperCase()); // => U-42
cargarUsuario("u-42"); // error: TS2345
cargarUsuario(pedido); // error: TS2345
```

Funciona por pura estructura: un `string` no tiene `__marca`, y un `PedidoId` la tiene con otro literal. Al revés, `UsuarioId` sigue siendo un `string` (una intersección: todo lo del `string` y algo más), así que se usa como tal. En ejecución no hay nada: la propiedad no existe, el `as` se borra y el valor es una cadena normal.

El único `as` está en la función que **crea** valores marcados después de validarlos: un *constructor inteligente* que comprueba y marca, y el resto del programa exige el tipo marcado. Es la idea de `NewType` de Python, que sí crea algo en ejecución (una función identidad).

Para que nadie pueda fabricar la marca a mano, usa como clave un **`unique symbol`**: un tipo de símbolo que solo es igual a sí mismo y que, si no lo exportas, nadie fuera del módulo puede nombrar:

```ts
declare const marca: unique symbol;
type Centimos = number & { readonly [marca]: "Centimos" };

const centimos = (n: number): Centimos => {
  if (!Number.isInteger(n)) throw new RangeError("los céntimos son enteros");
  return n as Centimos;
};

const total = (precios: Centimos[]): Centimos =>
  centimos(precios.reduce((suma, p) => suma + p, 0));

console.log(total([centimos(250), centimos(199)])); // => 449
total([250, 199]); // error: TS2322, TS2322
```

`declare const` no genera nada en ejecución: solo le dice al compilador que existe una constante de ese tipo. El último error sale dos veces, una por elemento del array.

## Resumen

- TypeScript compara tipos **por forma, no por nombre**: un valor encaja si tiene las propiedades obligatorias con tipos compatibles; las de más no importan.
- El *checker* tiene varias **relaciones** (asignabilidad, comparabilidad, subtipo, identidad) con el mismo motor; los errores largos son la **elaboración** del camino: lee la última línea.
- Los **literales de objeto frescos** tienen una comprobación extra de **propiedades de más** (TS2353, TS2561): casi siempre son erratas. En una variable pierden la frescura; un `as` la desactiva.
- Los **tipos débiles** (todo opcional) rechazan valores que no comparten ninguna propiedad (TS2559).
- `{}` acepta cualquier valor salvo `null` y `undefined`; `object`, cualquier no primitivo.
- `prop?: T` acepta `undefined` explícito salvo con **`exactOptionalPropertyTypes`**, que distingue «falta» de «vale `undefined`».
- `readonly` es **superficial** y un tipo `readonly` se puede asignar al mismo tipo mutable; los **arrays `readonly`** sí son otro tipo (TS4104).
- Las clases son estructurales, salvo que tengan miembros `private`, `protected` o `#privados`, que hacen la compatibilidad **nominal**.
- Lo nominal se simula con **marcas** (`string & { __marca: … }`, mejor con un `unique symbol`) y un constructor que valida antes de marcar.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué <code>conectar({ timeut: 50 })</code> da error pero <code>const o = { timeut: 50, reintentos: 1 }; conectar(o)</code> no, si <code>Opciones</code> tiene <code>timeout?</code> y <code>reintentos?</code>?</summary>

En el primer caso el argumento es un literal fresco y `hasExcessProperties` rechaza `timeut`. En el segundo, `o` ya no es fresco, así que solo se aplican la regla estructural (pasa: `Opciones` no exige nada y lo de más no cuenta) y la de tipos débiles (pasa: `o` comparte `reintentos`). La errata se cuela.

```ts
interface Opciones {
  timeout?: number;
  reintentos?: number;
}

const conectar = (opciones: Opciones): number => opciones.timeout ?? 1000;

conectar({ timeut: 50 }); // error: TS2561
const o = { timeut: 50, reintentos: 1 };
console.log(conectar(o)); // => 1000
```

El `1000` es el síntoma: tu `timeout` no se aplica. Escribe los objetos de opciones en la llamada o anota la variable (`const o: Opciones = { … }`): así el literal se comprueba fresco en su asignación.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe un tipo marcado <code>Email</code> y una función <code>email(texto)</code> que lo valide (que contenga una arroba y no tenga espacios), de forma que <code>enviar(destino: Email)</code> no acepte un <code>string</code> sin validar.</summary>

El patrón es el de la sección de marcas: un tipo `string & { … }` con una clave `unique symbol` y una única función que hace el `as` tras validar.

```ts
declare const marcaEmail: unique symbol;
type Email = string & { readonly [marcaEmail]: true };

function email(texto: string): Email {
  const limpio = texto.trim().toLowerCase();
  if (!limpio.includes("@") || /\s/.test(limpio)) {
    throw new TypeError(`email no válido: ${texto}`);
  }
  return limpio as Email;
}

const enviar = (destino: Email, asunto: string): string => `${asunto} -> ${destino}`;

console.log(enviar(email("  Ana@Ejemplo.es "), "Hola")); // => Hola -> ana@ejemplo.es
enviar("ana@ejemplo.es", "Hola"); // error: TS2345

try {
  email("sin arroba");
} catch (error) {
  console.log(error instanceof TypeError); // => true
}
```

Frente a validar dentro de `enviar`, aquí se valida **una vez**, en la frontera, y el tipo `Email` deja constancia de ello en todo el programa (la idea de «parsear en vez de validar» del capítulo 20).
</details>

<details class="ej" markdown="1">
<summary>3. En una revisión ves <code>const actualizado = { ...perfil, ...cambios }</code>, con <code>cambios: Partial&lt;Perfil&gt;</code> que viene de un formulario de React. A veces se borra el nombre del usuario. ¿Qué pasa y cómo lo evita el compilador?</summary>

`Partial<Perfil>` hace cada propiedad `?:`, que sin más opciones admite `undefined` explícito. Si el formulario construye `{ nombre: campoNombre || undefined }`, con el campo vacío sale `{ nombre: undefined }`, y el *spread* copia esa propiedad y machaca el nombre. Con `exactOptionalPropertyTypes` el compilador lo detecta:

```ts
// tsc: --exactOptionalPropertyTypes
interface Perfil {
  nombre: string;
  ciudad: string;
}

const perfil: Perfil = { nombre: "Ana", ciudad: "Soria" };
const campoNombre = "";

const malo: Partial<Perfil> = { nombre: campoNombre || undefined }; // error: TS2375
const bueno: Partial<Perfil> = campoNombre ? { nombre: campoNombre } : {};

console.log({ ...perfil, ...bueno }); // => { nombre: 'Ana', ciudad: 'Soria' }
```

El arreglo es no crear la propiedad cuando no hay valor (`bueno`). Sin la opción, la alternativa es quitar los `undefined` antes del *spread*, pero el compilador ya no te avisará la próxima vez.
</details>
