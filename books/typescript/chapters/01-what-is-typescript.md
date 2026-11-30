# Qué es TypeScript hoy

Usas TypeScript todos los días: tipas las *props* de tus componentes de React, el cliente que llama a tu API de FastAPI, los *hooks*. Y casi seguro que alguna vez te has encontrado con lo que no encaja en la idea de «JavaScript con tipos»: un `as Usuario` que compila y revienta en producción, un error de cuatro líneas que dice que `string` no es asignable a `"admin" | "lector"` cuando tú habías escrito `"admin"`, un `interface` que no puedes usar en un `instanceof`. Ninguna de esas cosas es un fallo del compilador. Son consecuencias directas de cómo está diseñado TypeScript.

Este capítulo pone los cimientos: qué problema resuelve TypeScript, qué decidieron sus diseñadores que **no** haría, qué significa que los tipos «se borran», qué garantiza el compilador, de dónde sale la versión 7 escrita en Go, cómo se compara con Python y mypy, y cómo leer un error del compilador. Al terminar podrás explicar cada una de esas rarezas.

## El problema: JavaScript a escala

JavaScript es dinámico: una variable no tiene tipo, lo tiene el valor que guarda (*JavaScript por dentro*, capítulo 3). Escribir código pequeño es rapidísimo; mantener código grande, difícil. En un proyecto de cien mil líneas, renombrar un campo de tu API (`email` pasa a ser `correo`) obliga a buscar a mano dónde se lee, y el que se te escape aparecerá como un `undefined` en la pantalla de un usuario.

TypeScript nació en Microsoft (la versión 0.8 se publicó en octubre de 2012, con Anders Hejlsberg, el diseñador de C#, al frente) para resolver justo eso: describir la forma de los valores de un programa JavaScript y comprobar, **antes de ejecutarlo**, que el código usa esos valores de forma coherente.

```ts
interface Usuario {
  id: number;
  email: string;
}

function saludar(u: Usuario): string {
  return `Hola, ${u.emial}`; // error: TS2551
}

console.log(saludar({ id: 1, email: "ana@example.com" })); // => Hola, undefined
```

El compilador da el error TS2551 («Property 'emial' does not exist on type 'Usuario'. Did you mean 'email'?») sin ejecutar nada. Si ejecutas el código de todas formas, JavaScript lee una propiedad que no existe y obtiene `undefined`. Ese es el error que TypeScript existe para cazar.

Pero la parte más importante de TypeScript no es `tsc` en tu CI: es **el editor**. El mismo motor que da ese error te ofrece autocompletado al escribir `u.`, salta a la definición de `Usuario`, renombra `email` en todos los ficheros y te enseña el tipo al pasar el ratón. Tener el editor como cliente principal explica muchas decisiones internas que verás en el capítulo 2: un *checker* perezoso que solo calcula lo que le preguntan, un *parser* que tolera código a medio escribir y un servicio de lenguaje que mantiene el programa en memoria.

## Los objetivos y los no objetivos del diseño

El equipo de TypeScript mantiene una lista de objetivos de diseño («TypeScript Design Goals», en la wiki de microsoft/TypeScript) que sigue siendo la mejor explicación de por qué el lenguaje es como es. Entre los objetivos:

- «Statically identify constructs that are likely to be errors»: detectar de forma estática lo que probablemente es un error. Fíjate en el «probablemente»: no promete detectar todos.
- «Preserve runtime behavior of all JavaScript code»: no cambiar lo que hace el código JavaScript.
- «Use a consistent, fully erasable, structural type system»: un sistema de tipos **borrable** y **estructural**.

Y, lo que es más revelador, una lista de **no objetivos**:

- «Apply a sound or "provably correct" type system. Instead, strike a balance between correctness and productivity.» No busca un sistema de tipos *sound* (que demuestre matemáticamente que un programa que compila no tiene errores de tipos en ejecución), sino un equilibrio entre corrección y productividad.
- «Add or rely on run-time type information in programs, or emit different code based on the results of the type system.» No añade información de tipos en ejecución ni genera código distinto según los tipos.
- «Provide additional runtime functionality or libraries.» No aporta funcionalidad ni bibliotecas en ejecución: describe las que ya existen.

Estas tres frases explican la mitad de este libro. TypeScript es una capa **encima** de JavaScript que desaparece al ejecutar, no un lenguaje con su propio *runtime*. Lo que el compilador sabe de tus tipos no llega nunca a producción, y donde demostrar la corrección haría incómodo el JavaScript real, el diseño prefiere la comodidad y acepta agujeros conocidos (capítulo 22).

Hay excepciones históricas: `enum`, `namespace`, las *parameter properties* y los decoradores antiguos generan código. Son anteriores a este principio, y hoy la opción `erasableSyntaxOnly` las prohíbe (capítulos 3 y 4).

Un aviso que vale para todo el libro: TypeScript **no tiene una especificación formal actualizada** (la última se abandonó hace años). Lo que «garantiza el lenguaje» es lo que documentan el manual y las notas de cada versión; el resto es comportamiento del compilador, que puede cambiar. Cuando algo sea un detalle de implementación, te lo diré.

## Los tipos se borran

Que el sistema de tipos sea «borrable» significa algo muy concreto: si quitas del código todas las anotaciones, interfaces, alias y genéricos, lo que queda es un programa JavaScript válido que hace exactamente lo mismo. Ejecutar TypeScript es, en esencia, borrar los tipos y ejecutar el JavaScript que queda.

Node lo hace literalmente. Desde Node 23.6 (y en Node 24 y 26), `node fichero.ts` funciona sin opciones: Node sustituye cada anotación por espacios en blanco y ejecuta el resultado (*type stripping*). Puedes ver ese borrado con `stripTypeScriptTypes`, del módulo `node:module`:

```ts
import { stripTypeScriptTypes } from "node:module";

const fuente = "const n: number = f<string>(x as any);";
const borrado = stripTypeScriptTypes(fuente);
console.log(JSON.stringify(borrado)); // => "const n         = f        (x       );"
console.log(borrado.length === fuente.length); // => true
```

`: number`, `<string>` y `as any` se han convertido en espacios. Al conservar las posiciones, las líneas y columnas de un error en ejecución coinciden con las del `.ts` sin *source maps* (capítulo 4).

La consecuencia práctica más importante es que **en ejecución no existe ningún tipo**. Una `interface` no deja rastro, así que no puedes preguntar por ella:

```ts
interface Usuario {
  id: number;
  email: string;
}

function esUsuario(x: unknown): boolean {
  return x instanceof Usuario; // error: TS2693
}

console.log(typeof esUsuario); // => function
```

El error TS2693 dice «'Usuario' only refers to a type, but is being used as a value here». `instanceof` necesita un valor en ejecución (una función constructora, con su `prototype`: *JavaScript por dentro*, capítulo 8), y `Usuario` solo existe para el compilador. Si quieres comprobar en ejecución que algo es un `Usuario`, tienes que escribir tú el código que mira sus propiedades (capítulos 7 y 20).

Esto explica también por qué TypeScript tiene **dos `typeof` distintos**. En una expresión, `typeof` es el operador de JavaScript, que se ejecuta y devuelve una cadena. En una posición de tipo, `typeof` es un operador del compilador que te da el tipo de una variable, y se borra:

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

const config = { puerto: 8000, host: "localhost" };
type Config = typeof config; // typeof de tipos: lo calcula el compilador

console.log(typeof config); // => object
ok<Igual<Config, { puerto: number; host: string }>>();
ok<Igual<Config, { puerto: 8000; host: string }>>(); // error: TS2344
```

Las dos primeras líneas definen `Igual`, un ayudante que usaremos en todo el libro: `ok<Igual<A, B>>()` compila si `A` y `B` son el mismo tipo y da el error TS2344 si no. El capítulo 6 explica cómo funciona; de momento, léelo como un `assert` en el nivel de tipos. Aquí confirma que el compilador ha **ensanchado** el `8000` a `number`, porque las propiedades de un objeto se pueden reasignar.

## Qué garantiza el compilador y qué no

Si tu programa compila, ¿qué sabes? Algo así: **si los valores que entran son lo que dicen sus tipos y no has usado escotillas de escape, el código usa esos valores de forma coherente.** Las dos condiciones se rompen con facilidad.

La primera, la de los valores que entran: `JSON.parse`, `fetch().json()`, `localStorage`, `process.env` y cualquier otra frontera con el exterior devuelven datos que el compilador no puede conocer. `JSON.parse` devuelve `any`, el tipo que desactiva la comprobación, y un `any` se asigna a cualquier cosa sin rechistar:

```ts
interface Usuario {
  id: number;
  email: string;
}

const respuesta = '{"id": 1, "correo": "ana@example.com"}';
const u: Usuario = JSON.parse(respuesta); // compila: JSON.parse devuelve any

try {
  console.log(u.email.toUpperCase());
} catch (error) {
  console.log(error instanceof TypeError); // => true
}
```

El tipo dice que `u.email` es un `string`; en ejecución es `undefined`, porque el backend llama al campo `correo`. Es la situación de un *frontend* que confía en que tu API de FastAPI devuelve lo que dice su modelo: Pydantic lo comprobaría en el lado de Python (libro *SQLAlchemy y Pydantic*, parte I); en TypeScript tienes que validar tú en la frontera (capítulo 20).

La segunda condición, las escotillas de escape: `as`, `any`, el `!` de «no es nulo» y los comentarios `@ts-ignore` le dicen al compilador «confía en mí». Una aserción con `as` no convierte nada, solo cambia lo que el compilador cree:

```ts
interface Usuario {
  id: number;
  email: string;
}

const u = { id: 1 } as Usuario; // el compilador lo acepta: los tipos se solapan
console.log(u.email); // => undefined

const n = "42" as number; // error: TS2352
```

`as` solo se niega cuando los tipos no se solapan nada (TS2352), y aun así basta con pasar por `unknown` (`"42" as unknown as number`). Cuando revisas código, también el que genera una IA, cada `as`, `any` o `!` es un sitio donde el compilador ha dejado de comprobar (capítulo 22).

Y hay una tercera fuente de sorpresas, el no objetivo de ser *sound*: programas sin `any` ni `as` que compilan y fallan. El clásico son los arrays, que el compilador trata como **covariantes** (un `Perro[]` es asignable a un `Animal[]`), aunque escribir en ellos lo haga inseguro:

```ts
interface Animal { nombre: string }
interface Perro extends Animal { ladrar(): string }

const perros: Perro[] = [{ nombre: "Rex", ladrar: () => "guau" }];
const animales: Animal[] = perros; // aceptado: los arrays son covariantes
animales.push({ nombre: "Misi" }); // un gato, sin ladrar()

try {
  console.log(perros.map((p) => p.ladrar()));
} catch (error) {
  console.log(error instanceof TypeError); // => true
}
```

`animales` y `perros` son el mismo array, así que el gato acaba entre los perros. Un sistema *sound* rechazaría la línea 5, pero entonces no podrías pasar un `Perro[]` a una función que recibe `Animal[]` aunque solo lo lea. TypeScript elige la comodidad (capítulos 9 y 22).

## De la 0.8 a la 7: historia breve

TypeScript ha crecido con JavaScript, y algunas etapas explican el código que verás por ahí:

- **2012–2014: la 0.8 y la 1.0.** Clases y módulos cuando JavaScript aún no los tenía. De esa época vienen `namespace` y `enum`, que hoy chocan con el principio de no generar código.
- **2016: la 2.0** trae `strictNullChecks`: hasta entonces `null` y `undefined` eran asignables a todo.
- **2.x–4.x: el sistema de tipos se vuelve un lenguaje.** `keyof` y los *mapped types* (2.1), los tipos condicionales (2.8), los *template literal types* (4.1): se puede calcular un tipo a partir de otro (parte III del libro).
- **2024–2025: los tipos como comentarios.** Node empieza a ejecutar `.ts` borrando los tipos (con opción en la 22.6, sin ella desde la 23.6) y TypeScript 5.8 añade `erasableSyntaxOnly` para garantizar que tu código se puede ejecutar así.
- **Marzo de 2025: el anuncio del port a Go** (proyecto *typescript-go*, nombre en clave «Corsa»), con el titular «A 10x Faster TypeScript».
- **Marzo de 2026: TypeScript 6.0**, la última escrita en TypeScript. Es de transición: cambia valores por defecto (`strict` activado sin pedirlo, por ejemplo) y depreca lo que la 7 quita (capítulo 3).
- **Julio de 2026: TypeScript 7.0**, el compilador portado a Go, publicado en npm con el mismo nombre de siempre, `typescript`. El anuncio oficial lo presenta como «a 10x faster native port of TypeScript» y precisa que las compilaciones completas suelen ser entre 8 y 12 veces más rápidas que con la 6.0 (en su tabla, entre 7,7 y 11,9 veces con cuatro *checkers* en paralelo). La 7.1 está en beta mientras escribo esto.

Este libro usa la **7.0** como referencia y comprueba todos los ejemplos también con la **6.0**. En el lenguaje apenas difieren (el port es fiel al original a propósito: capítulo 2); cuando lo hagan, lo diré.

## TypeScript frente a Python con mypy

Las anotaciones de Python tampoco se comprueban al ejecutar (*Python por dentro*, capítulo 13): es mypy (o Pyright, el de tu editor) quien lee el código sin ejecutarlo y avisa. Hasta ahí, TypeScript es igual. Las diferencias:

| | Python + mypy | TypeScript |
|---|---|---|
| ¿Quedan los tipos en ejecución? | Sí: `__annotations__`, que leen Pydantic, FastAPI o `dataclasses` | No: se borran por completo |
| ¿Quién comprueba? | Una herramienta aparte (mypy, Pyright) | `tsc`, que además es el compilador |
| Compatibilidad entre tipos | Nominal por defecto (clases); estructural con `Protocol` | Estructural por defecto (capítulo 5) |
| Escotilla de escape | `Any`, `cast()`, `# type: ignore` | `any`, `as`, `!`, `// @ts-ignore` |
| Validar datos externos | Pydantic lee las anotaciones y valida | Hace falta un validador aparte (Zod…) que **genera** el tipo |

La primera fila es la que más pesa. FastAPI valida el cuerpo de una petición a partir de `usuario: UsuarioIn` porque esa anotación existe en ejecución (libro *FastAPI por dentro*, capítulo 9). En TypeScript es imposible: cuando el código corre, `UsuarioIn` ya no está. Por eso los validadores de TypeScript van **al revés**: describes el esquema con valores (`z.object({ email: z.string() })`) y el compilador **deduce** el tipo del esquema. En el capítulo 12 construirás uno.

## Leer un error del compilador paso a paso

Los mensajes de error de TypeScript tienen fama de ilegibles, pero siguen siempre la misma estructura. Toma este código:

```ts
interface Usuario {
  id: number;
  email: string;
  rol: "admin" | "lector";
}

function guardar(u: Usuario): void {
  console.log(`guardando ${u.email}`);
}

const datos = { id: 1, email: "ana@example.com", rol: "admin" };
guardar(datos); // error: TS2345
```

Si lo guardas como `usuario.ts`, `tsc` (tanto la 7 como la 6) responde así:

```text
usuario.ts:12:9 - error TS2345: Argument of type '{ id: number; email: string; rol: string; }' is not assignable to parameter of type 'Usuario'.
  Types of property 'rol' are incompatible.
    Type 'string' is not assignable to type '"admin" | "lector"'.

12 guardar(datos);
           ~~~~~
```

Léelo por partes:

1. **Dónde.** `usuario.ts:12:9`: fichero, línea y columna. El subrayado marca la expresión concreta, aquí el argumento `datos`, no la llamada entera.
2. **El código.** `TS2345` identifica el tipo de error («argumento no asignable a parámetro»); este libro lo anota con `// error: TS2345`.
3. **La primera línea: qué ha fallado.** Casi todos los errores de tipos son una comprobación de **asignabilidad** que no ha salido: ¿se puede usar un valor del tipo A donde se espera uno del tipo B? (capítulo 5).
4. **Las líneas sangradas: por qué.** Cada nivel de sangría baja un paso en la comparación. El compilador comparó los dos objetos propiedad a propiedad, encontró que `rol` no encaja y bajó a comparar sus tipos. **La línea más profunda es la causa real**: `string` no es asignable a `"admin" | "lector"`.
5. **Los tipos que cita: lo que el compilador cree, no lo que tú escribiste.** Tú escribiste `"admin"`, un valor permitido, pero el compilador dice que `rol` es `string`: al inferir el tipo de `datos` ensanchó el literal, porque `datos.rol` podría reasignarse después a cualquier otra cadena.

El arreglo es decirle al compilador el tipo de `datos` al crearlo, para que no lo ensanche. Estas cuatro formas compilan:

```ts
interface Usuario {
  id: number;
  email: string;
  rol: "admin" | "lector";
}

function guardar(u: Usuario): string {
  return `${u.email} (${u.rol})`;
}

const anotado: Usuario = { id: 1, email: "ana@example.com", rol: "admin" };
const constante = { id: 2, email: "luis@example.com", rol: "admin" } as const;
const comprobado = { id: 3, email: "eva@example.com", rol: "lector" } satisfies Usuario;
const directo = guardar({ id: 4, email: "sara@example.com", rol: "admin" });

console.log(guardar(anotado), guardar(constante), guardar(comprobado)); // => ana@example.com (admin) luis@example.com (admin) eva@example.com (lector)
console.log(directo); // => sara@example.com (admin)
```

Anotar la variable le da el tipo de golpe; `as const` le dice que no ensanche nada (y marca las propiedades como `readonly`); `satisfies` comprueba que el objeto cumple `Usuario` y lo usa como contexto, de modo que `"lector"` no se ensancha; y pasar el objeto directamente funciona porque el parámetro da el contexto. El capítulo 6 explica estas reglas; lo que importa ahora es el método: **busca la línea más profunda del error y compara los tipos que cita con los que tú creías que había.** En la mayoría de los casos, la diferencia está en un tipo que el compilador infirió de otra forma.

## Resumen

- TypeScript comprueba el uso de los valores **antes de ejecutar**. Su cliente principal es el editor.
- Sus no objetivos explican el lenguaje: no es *sound* a propósito, no añade información de tipos en ejecución ni funcionalidad propia, sigue a ECMAScript.
- Los tipos **se borran**: Node ejecuta `.ts` sustituyendo los tipos por espacios. En ejecución no existen interfaces ni alias; por eso no puedes usar un `interface` en un `instanceof`.
- `typeof` en una expresión es el operador de JavaScript; en una posición de tipo, el del compilador.
- El compilador garantiza coherencia **si** los datos que entran son lo que dicen sus tipos y **si** no usas escotillas (`as`, `any`, `!`, `@ts-ignore`). `JSON.parse` devuelve `any` y rompe esa garantía sin avisar.
- TypeScript 6.0 (marzo de 2026) es la última versión en TypeScript y prepara la transición; la 7.0 (julio de 2026) es el compilador portado a Go, publicado como `typescript`.
- Las anotaciones de Python existen en ejecución (Pydantic las lee); las de TypeScript no: los validadores de TypeScript deducen el tipo de un esquema.
- Para leer un error: el código `TSxxxx`, la primera línea (qué relación falló) y la línea más profunda (la causa), comparando los tipos que cita con los que creías tener.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un compañero dice que «TypeScript comprueba los tipos en ejecución, porque si le paso un número a una función que espera una cadena da error». ¿Qué parte es cierta y qué parte no?</summary>

Es cierto que da error, pero no en ejecución: lo da `tsc` (o el editor) **antes** de ejecutar, leyendo el código. En ejecución los tipos no existen. Si el número llega de un `JSON.parse` (que devuelve `any`), la función lo recibe sin queja y el fallo, si lo hay, será un `TypeError` dentro de ella. Pydantic sí valida en ejecución porque las anotaciones de Python existen mientras el programa corre; en TypeScript, esa validación hay que escribirla (capítulo 20).
</details>

<details class="ej" markdown="1">
<summary>2. Escribe una función <code>esUsuario(x: unknown)</code> que compruebe en ejecución si un valor tiene la forma <code>{ id: number; email: string }</code>, ya que <code>instanceof Usuario</code> no compila con un <code>interface</code>.</summary>

Como el `interface` no existe en ejecución, la comprobación tiene que mirar el valor: que sea un objeto no nulo y que sus propiedades tengan el tipo de JavaScript correcto.

```ts
interface Usuario {
  id: number;
  email: string;
}

function esUsuario(x: unknown): x is Usuario {
  return (
    typeof x === "object" &&
    x !== null &&
    "id" in x &&
    typeof x.id === "number" &&
    "email" in x &&
    typeof x.email === "string"
  );
}

const datos: unknown = JSON.parse('{"id": 1, "correo": "ana@example.com"}');
console.log(esUsuario(datos)); // => false
console.log(esUsuario({ id: 2, email: "luis@example.com" })); // => true
```

El tipo de retorno `x is Usuario` es un **predicado de tipo**: si la función devuelve `true`, el compilador trata `x` como `Usuario` en esa rama. Ojo: el compilador no comprueba que la función mire de verdad todas las propiedades; si olvidas la del `email`, sigue compilando. El predicado es otro «confía en mí», aunque con la comprobación a la vista. El capítulo 7 cuenta cómo se estrecha el tipo de `x` línea a línea.
</details>

<details class="ej" markdown="1">
<summary>3. Revisas una PR generada por una IA que hace <code>const pedido = (await res.json()) as Pedido;</code> después de un <code>fetch</code> a tu API de FastAPI. Compila y los tests pasan. ¿Qué le dirías?</summary>

Que el `as Pedido` no comprueba nada: `res.json()` devuelve `Promise<any>`, y el `as` solo cambia lo que cree el compilador. Si mañana el backend renombra un campo o devuelve un 422 con `{"detail": [...]}`, el código seguirá compilando y el fallo aparecerá lejos de su causa (un `undefined` en un componente, tres pantallas más allá).

La corrección depende de cuánto te juegues:

- Como mínimo, comprobar `res.ok` antes de leer el cuerpo y tratar el `any` como `unknown`.
- Mejor, validar en la frontera con un predicado de tipo (como el del ejercicio 2) o con un validador de esquemas, de forma que el `Pedido` que circula por el resto del programa sea verdad.
- Si los tipos se generan desde el OpenAPI de FastAPI, el `as` sigue siendo una promesa: el esquema describe lo que el backend **dice** que devuelve, no lo que llega por la red.

La pregunta que hay que hacerse en cada revisión es siempre la misma: ¿en qué línea deja el compilador de comprobar, y quién comprueba a partir de ahí? (capítulo 20).
</details>
