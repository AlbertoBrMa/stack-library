# Escotillas de escape

TypeScript no es *sound* a propósito (capítulo 1): hay programas que el compilador acepta y que fallan con un error de tipos en ejecución. Algunos de esos agujeros los abres tú, con una herramienta pensada para ello: `as`, `!`, `any`, `@ts-ignore`. Otros vienen de serie: arrays covariantes, métodos bivariantes, índices que nunca devuelven `undefined`. En los dos casos el *checker* deja de protegerte **sin avisar**, y el error aparece lejos, en producción.

Este capítulo es un catálogo de esas escotillas: qué hace cada una, cuándo está justificada y cómo encontrarla en una revisión, sobre todo en código generado por IA, que tiende a usarlas para que «compile», y con typescript-eslint.

## `as`: decirle al compilador qué tipo tiene algo

Una aserción de tipo (`expr as T`) cambia el tipo **estático** de una expresión y nada más: en el JavaScript emitido desaparece. No convierte, no comprueba, no lanza. Es una promesa que haces tú y que el compilador se cree.

```ts
type Usuario = { id: number; nombre: string; email: string };

const texto = '{"id": 1, "nombre": "Ana"}';
const usuario = JSON.parse(texto) as Usuario;

console.log(typeof usuario.email); // => undefined
try {
  console.log(usuario.email.toLowerCase());
} catch (error) {
  console.log(error instanceof TypeError); // => true
}
```

El tipo dice que `email` es un `string`; la realidad, que no existe. Ningún error en compilación: `JSON.parse` devuelve `any`, y de `any` a cualquier cosa vale todo.

¿Qué permite `as` y qué no? El *checker* la acepta si uno de los dos tipos es **comparable** con el otro (una relación más laxa que la asignabilidad del capítulo 5): hacia arriba (de `Perro` a `Animal`, seguro) y hacia abajo (de `Animal` a `Perro`, confiando en ti). No deja saltar entre tipos que no se solapan:

```ts
type Animal = { nombre: string };
type Perro = { nombre: string; ladra: () => string };

const animal: Animal = { nombre: "Toby" };
const haciaArriba = { nombre: "Rex", ladra: () => "guau" } as Animal;
const haciaAbajo = animal as Perro;
const imposible = "42" as number; // error: TS2352
const aLaFuerza = "42" as unknown as number;

console.log(typeof aLaFuerza); // => string
console.log(typeof haciaAbajo.ladra); // => undefined
```

El mensaje de TS2352 termina con una sugerencia: *If this was intentional, convert the expression to 'unknown' first.* Es la escotilla de la escotilla: `as unknown as T` funciona con cualquier `T`. Cuando lo veas en un PR, alguien apagó un error del compilador en lugar de entenderlo.

¿Cuándo está justificado `as`? Cuando **sabes** algo que el *checker* no puede saber y lo has comprobado tú: un elemento que tu propio HTML garantiza, o código genérico donde el *checker* no consigue relacionar dos tipos (los condicionales aplazados del capítulo 14). Fuera de eso, hay alternativas que no mienten:

- **`satisfies`** (capítulo 6) comprueba que un valor cumple un tipo **sin** cambiarlo. Es lo que suele querer quien escribe `const config = {…} as Config`.
- **Una anotación** (`const u: Usuario = …`) comprueba en lugar de afirmar: con `as`, un objeto al que le falta un campo pasa; con la anotación, no.
- **Validar** en la frontera (capítulo 20): un predicado de tipo o un validador que devuelve el valor ya tipado.

```ts
type Config = { puerto: number; modo: "dev" | "prod" };

const conAs = { puerto: 8080 } as Config;
const anotada: Config = { puerto: 8080 }; // error: TS2741
const comprobada = { puerto: 8080, modo: "dev" } satisfies Config;

console.log(conAs.modo); // => undefined
console.log(comprobada.modo); // => dev
```

`as const` no es una escotilla, aunque se escriba igual: no afirma nada falso, solo pide el tipo más estrecho posible (capítulo 6). Tampoco lo es la sintaxis antigua `<Usuario>valor`, que es la misma aserción y no se puede usar en `.tsx`.

## `!`: la aserción de no nulo

El operador `!` posfijo quita `null` y `undefined` del tipo de una expresión. Como `as`, se borra al emitir: `a!.b` es `a.b` en JavaScript. Es un `as NonNullable<typeof a>` abreviado, y tiene el mismo problema: si te equivocas, el fallo aparece en ejecución, en la línea siguiente o diez llamadas después.

```ts
const precios = new Map<string, number>([["cafe", 1.5]]);

const cafe = precios.get("cafe")!;
console.log(cafe * 2); // => 3

const te = precios.get("te")!;
console.log(te * 2); // => NaN

try {
  const nombre = (null as string | null)!;
  console.log(nombre.length);
} catch (error) {
  console.log(error instanceof TypeError); // => true
}
```

El caso de `te` es el peor: no hay excepción, solo un `NaN` que viaja por el programa. Y un `if (precios.has("te"))` previo no evita el `!`: el análisis de flujo no relaciona `has` con `get`. Las alternativas honestas son comprobar el resultado de `get`, dar un valor por defecto (`?? 0`) o lanzar un error con un mensaje útil.

Hay un segundo `!`, el de **asignación definitiva**, que se pone en la declaración: `let x!: number` o un campo de clase `nombre!: string`. Desactiva la comprobación de inicialización (`strictPropertyInitialization`, capítulo 10): legítimo cuando la inicialización ocurre donde el compilador no la ve (un *framework* que llama a `init`), una mentira en el resto de casos.

## `any`: el tipo que apaga el *checker*

`any` no es «cualquier valor» en el sentido de `unknown` (capítulo 8). Es una instrucción: **no compruebes nada con esto**. Se puede asignar a cualquier tipo y desde cualquier tipo, se puede llamar, indexar y leer cualquier propiedad, y el resultado de todo eso es otra vez `any`. Esa última parte es la peligrosa: `any` **se contagia**.

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

const datos = JSON.parse('{"precio": "20"}');
const precio = datos.precio;
const total = precio * 2;

ok<Igual<typeof datos, any>>();
ok<Igual<typeof precio, any>>();
ok<Igual<typeof total, number>>();

console.log(total); // => 40
try {
  const etiqueta: string = datos.precio.toFixed(2);
  console.log(etiqueta);
} catch (error) {
  console.log(error instanceof TypeError); // => true
}
```

Lo curioso es `total`: `precio * 2` es `number` porque el operador `*` siempre devuelve un número, y aquí la coerción de JavaScript (capítulo 3 de *JavaScript por dentro*) convierte `"20"` en `20`. Pero `datos.precio.toFixed(2)` es `any`, se asigna a un `string` sin queja y lanza un `TypeError` en ejecución, porque las cadenas no tienen `toFixed`. El tipo `string` de `etiqueta` no lo comprobó nadie.

`any` entra en tu código por más sitios de los que parece:

- `JSON.parse`, `Response.prototype.json()` (`Promise<any>`), muchos `.d.ts` antiguos.
- Parámetros sin anotar cuando `noImplicitAny` está desactivado (con `strict`, es un error TS7006).
- `catch (e)` sin `useUnknownInCatchVariables` (incluido en `strict`: con él, `e` es `unknown`).
- Escrito a mano: `function f(x: any)`, `as any`, `Record<string, any>`.

`noImplicitAny` solo caza el `any` **implícito**. El explícito y el que llega de una librería pasan sin ruido, y por eso hacen falta las reglas `no-unsafe-*` de typescript-eslint del final del capítulo, que siguen el `any` por el código igual que aquí.

La alternativa es `unknown`: también acepta cualquier valor, pero **no deja hacer nada** con él hasta que lo estreches (capítulo 7). Si una función no sabe qué recibe, `unknown` obliga a quien la escribe a comprobarlo; `any` permite olvidarlo.

## Silenciar errores: `@ts-ignore`, `@ts-expect-error` y `@ts-nocheck`

Tres comentarios le dicen al compilador que no informe de errores. Ninguno cambia los tipos: solo esconden diagnósticos.

- `// @ts-ignore` suprime **cualquier** error de la línea siguiente. Si la línea no tiene error, no pasa nada.
- `// @ts-expect-error` (desde la 3.9) suprime el error de la línea siguiente, y **da error si no hay ninguno** (TS2578, *Unused '@ts-expect-error' directive*).
- `// @ts-nocheck` al principio de un fichero desactiva la comprobación de todo el fichero.

```ts
// @ts-expect-error: la API antigua aceptaba números
const id: string = 42;

// @ts-expect-error // error: TS2578
const nombre: string = "Ana";

// @ts-ignore
const edad: number = "treinta";

console.log(typeof id, typeof edad); // => number string
```

La diferencia importa cuando el código cambia: si alguien arregla el problema, `@ts-expect-error` avisa de que sobra; un `@ts-ignore` se queda para siempre y esconde también los errores **nuevos** de esa línea. Por eso la configuración recomendada de typescript-eslint prohíbe `@ts-ignore` y `@ts-nocheck` y solo permite `@ts-expect-error` con descripción.

## Agujeros que vienen de serie

Estas son las *unsoundness* más conocidas del sistema de tipos. No se pueden «arreglar» sin romper código real, y el equipo de TypeScript las mantiene a sabiendas (las discusiones están en los *issues* de microsoft/TypeScript); conviene saber dónde están.

### Arrays covariantes

Un `Perro[]` es asignable a `Animal[]`. Para leer es correcto; para escribir, no: a través de la variable `Animal[]` puedes meter un `Gato` en el array de perros.

```ts
type Animal = { nombre: string };
type Perro = Animal & { ladra: () => string };

const perros: Perro[] = [{ nombre: "Rex", ladra: () => "guau" }];
const animales: Animal[] = perros;
animales.push({ nombre: "Misi" });

console.log(perros.length); // => 2
console.log(typeof perros[1]?.ladra); // => undefined
```

Lo correcto sería que los arrays mutables fueran invariantes; TypeScript eligió la covarianza porque casi todo el código que pasa un `Perro[]` donde se pide `Animal[]` solo lee. Si tu función solo lee, pide `readonly Animal[]`: sin `push`, no hay agujero.

### Métodos bivariantes

Con `strictFunctionTypes` (parte de `strict`), los parámetros de una **propiedad de tipo función** se comprueban de forma contravariante (capítulo 9). Pero los declarados con **sintaxis de método** siguen siendo bivariantes:

```ts
type Animal = { nombre: string };
type Perro = Animal & { ladra: () => string };

type ConMetodo = { manejar(a: Animal): void };
type ConPropiedad = { manejar: (a: Animal) => void };

const soloPerros = (p: Perro) => console.log(p.ladra());

const m: ConMetodo = { manejar: soloPerros };
const p: ConPropiedad = { manejar: soloPerros }; // error: TS2322

try {
  m.manejar({ nombre: "Misi" });
} catch (error) {
  console.log(error instanceof TypeError); // => true
}
```

El motivo es `Array<T>`: sus métodos (`push`, `indexOf`…) usan `T` en parámetros, y con métodos contravariantes `Perro[]` dejaría de ser asignable a `Animal[]`. La regla del *checker* es estrictamente sintáctica: `manejar(a: Animal): void` y `manejar: (a: Animal) => void` describen lo mismo en ejecución y se comprueban distinto. En tus propios tipos, prefiere la sintaxis de propiedad para las *callbacks*.

### Índices que nunca son `undefined`

Sin `noUncheckedIndexedAccess`, `arr[i]` tiene el tipo del elemento aunque `i` esté fuera de rango, y `registro[clave]` en un `Record<string, T>` es `T` aunque la clave no exista:

```ts
const nombres = ["Ana", "Eva"];
const tercero = nombres[2];
const precios: Record<string, number> = { cafe: 1.5 };
const te = precios["te"];

console.log(tercero === undefined); // => true
console.log(te === undefined); // => true
try {
  console.log(tercero.toUpperCase());
} catch (error) {
  console.log(error instanceof TypeError); // => true
}
```

Con la opción activada, los mismos accesos añaden `| undefined` y el *checker* te obliga a comprobarlo:

```ts
// tsc: --noUncheckedIndexedAccess
const nombres = ["Ana", "Eva"];
const tercero = nombres[2];
const gritar = () => tercero.toUpperCase(); // error: TS18048

const longitudes = nombres.map((nombre) => nombre.length);
console.log(longitudes); // => [ 3, 3 ]
const [primero] = nombres;
console.log(primero?.toUpperCase()); // => ANA
```

No está en `strict` porque hace ruido: un `for (let i = 0; i < a.length; i++)` con `a[i]` también pasa a ser `T | undefined`, aunque `i` esté en rango, porque el *checker* no razona sobre números. `for…of`, `forEach` y `map` no se ven afectados. En proyectos nuevos compensa activarla (capítulo 3).

### *Narrowing* que sobrevive a una llamada

El análisis de flujo (capítulo 7) estrecha propiedades, pero no puede saber qué hace una función a la que llamas. Por pragmatismo, **supone que no cambia nada**:

```ts
type Pedido = { cupon: string | null };

const pedido: Pedido = { cupon: "VERANO" };
function cancelarCupones() {
  pedido.cupon = null;
}

if (pedido.cupon !== null) {
  cancelarCupones();
  try {
    console.log(pedido.cupon.length);
  } catch (error) {
    console.log(error instanceof TypeError); // => true
  }
}
```

Tras `cancelarCupones()`, `pedido.cupon` sigue siendo `string` para el *checker*: olvidar los estrechamientos tras cada llamada haría el lenguaje inutilizable. Con propiedades de objetos compartidos, copia el valor a una constante antes de llamar a nada.

### `Object.keys` devuelve `string[]`

Mucha gente espera que `Object.keys(obj)` devuelva `(keyof typeof obj)[]`, y escribe `as (keyof T)[]` para conseguirlo. El motivo de que no sea así es el tipado estructural (capítulo 5): un valor de tipo `{ a: number }` puede tener **más** propiedades.

```ts
type Punto = { x: number; y: number };

function sumar(p: Punto): number {
  let total = 0;
  for (const clave of Object.keys(p) as (keyof Punto)[]) {
    total += p[clave];
  }
  return total;
}

const punto3d = { x: 1, y: 2, z: "tres" };
console.log(sumar(punto3d)); // => 3tres
```

`punto3d` es un `Punto` válido (tiene `x` e `y`), así que `sumar` lo acepta, y la aserción hace que `p[clave]` se tipe como `number` cuando en ejecución una de las claves es `"z"`. El tipo `string[]` de `Object.keys` es la respuesta honesta. Si necesitas recorrer claves concretas, recórrelas explícitamente (`const claves = ["x", "y"] as const`).

### `{}` no es «objeto vacío»

`{}` es el tipo de todo lo que no sea `null` ni `undefined` (capítulo 8): un número o una cadena lo cumplen. Además, un parámetro de tipo sin restricción **no** es asignable a `{}` desde la 4.8, porque `T` podría ser `null`:

```ts
const n: {} = 42;
const s: {} = "hola";
const nada: {} = null; // error: TS2322

function guardar<T>(valor: T) {
  const objeto: {} = valor; // error: TS2322
  return objeto;
}
function guardarBien<T extends {}>(valor: T) {
  const objeto: {} = valor;
  return objeto;
}
console.log(guardarBien(0)); // => 0
```

Para «cualquier objeto», el tipo es `object`; para «un objeto sin propiedades», `Record<string, never>`.

## Revisar código buscando escotillas

En una revisión, sobre todo de código generado por IA, estas son las preguntas:

- **Cada `as`**: ¿qué sabe quien lo escribió que el compilador no sabe? ¿Dónde se comprobó? Un `as` justo después de `JSON.parse`, `fetch(...).json()` o `localStorage.getItem` es una frontera sin validar (capítulo 20).
- **Cada `as unknown as`**: casi siempre es un error de tipos real disfrazado.
- **Cada `!`**: ¿qué pasa si es `null`? Si la respuesta es «no puede serlo», ¿por qué el tipo dice que sí?
- **Cada `any`**: explícito, de una librería o de una frontera. ¿Hasta dónde llega? Sigue la variable.
- **Cada `@ts-ignore`/`@ts-expect-error`**: ¿qué error tapa? Quítalo y mira el mensaje.
- **Tipos que se debilitan**: `Record<string, any>`, `Function`, `[key: string]: any`.

`grep` es un buen comienzo, pero no ve el `any` que llega de una librería ni sigue el contagio. Para eso está **typescript-eslint con información de tipos**, que pregunta al *checker* el tipo de cada expresión. Las reglas relevantes, comprobadas en typescript-eslint 8.74:

| Regla | Qué detecta | Configuración que la activa |
|---|---|---|
| `no-explicit-any` | `any` escrito a mano | `recommended` |
| `ban-ts-comment` | `@ts-ignore`, `@ts-nocheck`, `@ts-expect-error` sin descripción | `recommended` |
| `no-unsafe-assignment`, `no-unsafe-member-access`, `no-unsafe-call`, `no-unsafe-return`, `no-unsafe-argument` | un valor `any` que se asigna, se indexa, se llama, se devuelve o se pasa | `recommended-type-checked` |
| `no-unnecessary-type-assertion` | aserciones que no cambian el tipo | `recommended-type-checked` |
| `no-non-null-assertion` | cualquier `!` posfijo | `strict` |
| `no-unnecessary-condition` | comprobaciones de algo que el tipo dice que siempre es verdadero o falso | `strict-type-checked` |
| `no-unsafe-type-assertion` | aserciones que estrechan el tipo (`Animal as Perro`) o parten de `any` | ninguna: hay que activarla |
| `no-empty-object-type` | `{}` como tipo | `recommended` |

Con este fichero y la configuración `strictTypeChecked`:

```typescript
type Pedido = { id: number; total: number; cupon?: string };

export async function cargar(id: number): Promise<Pedido> {
  const respuesta = await fetch(`/api/pedidos/${String(id)}`);
  const datos = await respuesta.json();
  return datos;
}

export function descuento(p: Pedido): number {
  // @ts-ignore
  const extra: number = p.extra;
  return p.cupon!.length > 0 ? p.total * 0.9 + extra : p.total;
}

export function parsear(texto: string): Pedido {
  return JSON.parse(texto) as Pedido;
}
```

ESLint da esto (salida real, recortada de espacios):

```text
   5:9   error  Unsafe assignment of an `any` value                    @typescript-eslint/no-unsafe-assignment
   6:3   error  Unsafe return of a value of type `any`                 @typescript-eslint/no-unsafe-return
  10:3   error  Use "@ts-expect-error" instead of "@ts-ignore", as "@ts-ignore" will do nothing if the following line is error-free  @typescript-eslint/ban-ts-comment
  11:9   error  Unsafe assignment of an error typed value              @typescript-eslint/no-unsafe-assignment
  12:10  error  Forbidden non-null assertion                           @typescript-eslint/no-non-null-assertion

✖ 5 problems (5 errors, 0 warnings)
```

Fíjate en lo que **no** detecta: `JSON.parse(texto) as Pedido` pasa limpio con `strictTypeChecked`. Si activas a mano `no-unsafe-type-assertion`, sí lo marca (*Unsafe assertion from `any` detected: consider using type guards or a safer assertion*), igual que cualquier `Animal as Perro`. En la línea 11, `p.extra` no existe y tiene el «tipo de error» del *checker*, que la regla trata como `any`. Estas reglas cuestan una pasada completa del *checker* y, en la 8.74, según sus `peerDependencies`, typescript-eslint usa la API de TypeScript 6 (o la 7.1 en beta como `@typescript/native`): lo verás en el capítulo 23.

## Resumen

- `as` cambia el tipo estático sin comprobar nada; solo se queja si los tipos no se solapan (TS2352), y `as unknown as` se salta incluso eso. Prefiere anotaciones, `satisfies` o validar.
- `!` quita `null`/`undefined` del tipo y se borra al emitir; si te equivocas, el fallo (o un `NaN`) aparece en ejecución.
- `any` desactiva la comprobación en los dos sentidos y se contagia a todo lo que toca; `noImplicitAny` solo caza el implícito. Usa `unknown`.
- `@ts-expect-error` es la única supresión que avisa cuando sobra (TS2578); `@ts-ignore` y `@ts-nocheck` tapan errores futuros.
- Agujeros de serie: arrays covariantes, métodos bivariantes, índices sin `undefined` (actívalo con `noUncheckedIndexedAccess`), estrechamientos que sobreviven a llamadas y `Object.keys` con `string[]` por el tipado estructural.
- En revisión, cada escotilla merece una pregunta; typescript-eslint con tipos (`no-unsafe-*`, `no-non-null-assertion`, `ban-ts-comment`) encuentra la mayoría, pero no un `as` tras `JSON.parse`.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. En el ejemplo de la sección de <code>any</code>, ¿por qué <code>datos.precio.toFixed(2)</code> no da error de tipos? ¿Qué cambia si el resultado de <code>JSON.parse</code> se guarda como <code>unknown</code>?</summary>

`datos` es `any` porque `JSON.parse` devuelve `any`. Leer una propiedad de `any` da `any`, y llamar a un método de `any` también da `any`, así que `datos.precio.toFixed(2)` es `any`. Y `any` es asignable a `string`, de modo que `const etiqueta: string = …` pasa sin queja.

En ejecución, `datos.precio` es la cadena `"20"`: `datos.precio.toFixed` es `undefined` y llamarlo lanza `TypeError` al calcular `etiqueta`. Con `unknown`, el mismo código no compila:

```ts
// solo-tipos
const seguro: unknown = JSON.parse('{"precio": "20"}');
const mal: string = seguro.precio.toFixed(2); // error: TS18046
```

y te obliga a comprobar la forma antes de usarla:

```ts
const seguro: unknown = JSON.parse('{"precio": "20"}');
const precio = typeof seguro === "object" && seguro !== null && "precio" in seguro ? seguro.precio : undefined;
console.log(typeof precio === "number" ? precio.toFixed(2) : "precio no válido"); // => precio no válido
```

Con `unknown`, el compilador no te deja llamar a `toFixed` hasta que compruebas que es un número, y el caso de la cadena sale por la rama honesta.
</details>

<details class="ej" markdown="1">
<summary>2. Reescribe sin <code>!</code> ni <code>as</code> esta función: <code>function primerAdmin(us: Usuario[]) { return us.find((u) =&gt; u.rol === "admin")!.email as string; }</code>, donde <code>email</code> es <code>string | null</code>.</summary>

Hay dos mentiras: `!` supone que siempre hay un administrador, y `as string` que su email nunca es `null`. La versión honesta lo dice en el tipo de retorno y deja la decisión a quien llama:

```ts
type Usuario = { rol: "admin" | "editor"; email: string | null };

function primerAdmin(us: Usuario[]): string | undefined {
  const admin = us.find((u) => u.rol === "admin");
  return admin?.email ?? undefined;
}

function primerAdminObligatorio(us: Usuario[]): string {
  const email = primerAdmin(us);
  if (email === undefined) throw new Error("No hay ningún administrador con email");
  return email;
}

const equipo: Usuario[] = [{ rol: "editor", email: "e@x.es" }, { rol: "admin", email: null }];
console.log(primerAdmin(equipo)); // => undefined
try {
  primerAdminObligatorio(equipo);
} catch (error) {
  console.log((error as Error).message); // => No hay ningún administrador con email
}
```

Si el programa no puede seguir sin administrador, `primerAdminObligatorio` lanza un error **que explica qué pasa**, en lugar del `Cannot read properties of undefined` del `!`. (El `as Error` del `catch` es una aserción justificada solo porque en este bloque no puede llegar otra cosa; en general, compruébalo con `instanceof`.)
</details>

<details class="ej" markdown="1">
<summary>3. Una IA propone este «arreglo» para un error de tipos en un manejador de FastAPI consumido desde React: <code>const pedidos = (await res.json()) as unknown as Pedido[];</code>. El error original era que <code>res.json()</code> devuelve <code>Promise&lt;any&gt;</code> y la función debía devolver <code>Pedido[]</code>. ¿Qué le dirías en la revisión?</summary>

Primero, que el `as unknown as` sobra incluso para lo que pretende: `any` ya es asignable a `Pedido[]` sin aserción. Si había un error, venía de otro sitio (quizá de `no-unsafe-return` de typescript-eslint), y el arreglo lo tapa sin entenderlo.

Segundo, que el problema de fondo es una **frontera sin validar** (capítulo 20): `Pedido[]` es una promesa sobre lo que manda el backend, y si FastAPI cambia un campo o devuelve un 500 con `{"detail": …}`, el *frontend* lo trata como pedidos y falla lejos. Lo correcto es comprobar `res.ok`, recibir el JSON como `unknown` y validarlo (con el validador del capítulo 12, Zod o un predicado de tipo), de modo que `Pedido[]` salga de una comprobación y no de una aserción. Y si los tipos se generan desde el OpenAPI del backend (capítulo 24), un cambio del backend rompe la compilación en lugar de la aplicación.
</details>
