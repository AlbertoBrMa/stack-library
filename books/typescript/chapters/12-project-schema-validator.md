# Proyecto: un validador de esquemas al estilo Zod

En este proyecto vas a construir, sin dependencias, un validador de datos como Zod, Valibot o ArkType: describes la forma de los datos con un **esquema** que es un valor normal (`s.object({ email: s.string() })`), `parse` lo comprueba **en ejecución** y devuelve el valor ya tipado, y `Infer<typeof esquema>` deduce el tipo **en compilación**, sin escribirlo dos veces. Repasa las funciones y la varianza (capítulo 9), las clases y `#privados` (capítulo 10) y los genéricos, `const` incluido (capítulo 11).

Al terminar entenderás por qué en TypeScript el esquema tiene que ser un valor del que se deriva el tipo, y no al revés como en Pydantic; cómo un genérico «transporta» un tipo desde una llamada como `s.string()` hasta el resultado de `parse`; y cómo construir errores con ruta (`["usuarios", 0, "email"]`) que se recogen todos de una vez, igual que el `loc` de un `ValidationError` de Pydantic.

!!! nota "Cómo hacer este proyecto"
    Hazlo **sin IA**. Las pistas de cada etapa están plegadas; ábrelas solo si te atascas. La solución completa está al final. Trabaja en un `validador.ts` junto a `pruebas.ts` y ejecuta `node prueba.ts` con un fichero que haga `console.log(comprobar(V))` (verás cómo en la solución). Las pruebas van por etapas y se paran en el primer `assert` que falle. Además, **las pruebas comprueban tus tipos**: compílalas con `tsc --noEmit --strict` y, si `Infer` deduce un tipo distinto del esperado, tsc falla en la línea de esa etapa. Mientras no llegues a una etapa, comenta sus líneas `ok<…>`.

## Qué vas a construir

```typescript
import { s, type Infer } from "./validador.ts";

const Usuario = s.object({
  id: s.number(),
  email: s.string(),
  rol: s.union([s.literal("admin"), s.literal("lector")]),
  apodo: s.optional(s.string()),
  etiquetas: s.array(s.string()),
});

type Usuario = Infer<typeof Usuario>;
// { id: number; email: string; rol: "admin" | "lector"; apodo?: string | undefined; etiquetas: string[] }

const datos: unknown = await (await fetch("/api/users/1")).json();
const usuario = Usuario.parse(datos);   // Usuario, o lanza ErrorValidacion
const r = Usuario.safeParse(datos);     // { ok: true, valor } | { ok: false, problemas }
if (!r.ok) console.log(r.problemas);    // [{ ruta: ["etiquetas", 2], mensaje: "esperaba string, recibió number" }]
```

`parse` y `safeParse` son los nombres de Zod, e `Infer` es su `z.infer`; `problemas` con `ruta` y `mensaje` es la versión en español de sus *issues* con `path` y `message`.

## La idea: un valor que lleva un tipo dentro

Los tipos de TypeScript se borran (capítulo 1): en ejecución no queda nada que mirar. Por eso no puedes escribir `parse<Usuario>(datos)` y esperar que compruebe algo; eso es el genérico que solo aparece en el retorno del capítulo 11, un `as` disfrazado. Pydantic puede ir del tipo al validador porque en Python las anotaciones **existen en ejecución** (`Usuario.__annotations__`, *Python por dentro*, capítulo 13) y pydantic-core compila un validador a partir de ellas. TypeScript tiene que ir en el sentido contrario: el esquema es un **valor** que sabe validar, y además lleva su tipo como parámetro genérico, `Esquema<T>`. Cada constructor fija `T`: `s.string()` devuelve un `Esquema<string>`, y `s.array(e)` toma el `T` de `e` y devuelve un `Esquema<T[]>`. Al final, `Infer` solo tiene que leer ese `T`.

La otra mitad es la validación. Cada esquema sabe comprobar un valor en una **ruta** y anotar los problemas en una lista compartida, sin lanzar: así un objeto con tres campos mal da tres problemas, no uno. `parse` y `safeParse` son una capa fina encima.

## Las pruebas

Las pruebas reciben el módulo entero (`comprobar(V)`, con `V` el resultado de `import * as V from "./validador.ts"`), así que tu `validador.ts` tiene que exportar el objeto `s`, la clase `ErrorValidacion` y el tipo `Infer`. Las comprobaciones de tipos usan el ayudante `Igual` del capítulo 6: si tu `Infer` se equivoca, el fallo es de compilación.

```ts
// archivo: pruebas.ts
import assert from "node:assert/strict";
import type * as V from "./validador.ts";

type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

export function comprobar({ s, ErrorValidacion }: typeof V) {
  // Etapa 1: primitivos, parse y safeParse
  const texto = s.string();
  assert.equal(texto.parse("hola"), "hola");
  assert.deepEqual(texto.safeParse(1), {
    ok: false, problemas: [{ ruta: [], mensaje: "esperaba string, recibió number" }],
  });
  assert.equal(s.number().parse(0), 0);
  assert.equal(s.number().safeParse(NaN).ok, false, "NaN no es un número válido");
  assert.equal(s.boolean().parse(false), false);
  assert.deepEqual(s.literal("admin").safeParse("lector"), {
    ok: false, problemas: [{ ruta: [], mensaje: 'esperaba "admin", recibió "lector"' }],
  });
  assert.throws(() => texto.parse(null), (e) =>
    e instanceof ErrorValidacion && e.problemas[0]?.mensaje === "esperaba string, recibió null");
  ok<Igual<V.Infer<typeof texto>, string>>();
  ok<Igual<V.Infer<ReturnType<typeof s.boolean>>, boolean>>();
  ok<Igual<V.Infer<ReturnType<typeof s.literal<"admin">>>, "admin">>();

  // Etapa 2: objetos
  const direccion = s.object({ calle: s.string(), numero: s.number() });
  const entrada = { calle: "Mayor", numero: 3, extra: true };
  const salida = direccion.parse(entrada);
  assert.deepEqual(salida, { calle: "Mayor", numero: 3 }, "las claves desconocidas se descartan");
  assert.notEqual(salida, entrada, "parse devuelve un objeto nuevo");
  assert.deepEqual(direccion.safeParse({ calle: 1 }), {
    ok: false,
    problemas: [
      { ruta: ["calle"], mensaje: "esperaba string, recibió number" },
      { ruta: ["numero"], mensaje: "esperaba number, recibió undefined" },
    ],
  }, "se recogen todos los problemas, no solo el primero");
  assert.deepEqual(direccion.safeParse([]), {
    ok: false, problemas: [{ ruta: [], mensaje: "esperaba object, recibió array" }],
  });
  const envio = s.object({ destino: direccion });
  assert.deepEqual(envio.safeParse({ destino: { calle: "Sol", numero: "3" } }), {
    ok: false, problemas: [{ ruta: ["destino", "numero"], mensaje: "esperaba number, recibió string" }],
  });
  ok<Igual<V.Infer<typeof envio>, { destino: { calle: string; numero: number } }>>();

  // Etapa 3: arrays
  const numeros = s.array(s.number());
  assert.deepEqual(numeros.parse([1, 2]), [1, 2]);
  assert.deepEqual(numeros.safeParse([1, "2", true]), {
    ok: false,
    problemas: [
      { ruta: [1], mensaje: "esperaba number, recibió string" },
      { ruta: [2], mensaje: "esperaba number, recibió boolean" },
    ],
  });
  const equipo = s.object({ usuarios: s.array(s.object({ email: s.string() })) });
  assert.deepEqual(equipo.safeParse({ usuarios: [{ email: "a@b.es" }, {}] }), {
    ok: false, problemas: [{ ruta: ["usuarios", 1, "email"], mensaje: "esperaba string, recibió undefined" }],
  });
  ok<Igual<V.Infer<typeof numeros>, number[]>>();
  ok<Igual<V.Infer<typeof equipo>, { usuarios: { email: string }[] }>>();

  // Etapa 4: opcionales
  const perfil = s.object({ nombre: s.string(), apodo: s.optional(s.string()) });
  const sinApodo = perfil.parse({ nombre: "Ana" });
  assert.deepEqual(sinApodo, { nombre: "Ana" });
  assert.equal("apodo" in sinApodo, false, "una clave opcional ausente no se crea");
  assert.deepEqual(perfil.parse({ nombre: "Ana", apodo: "Anita" }), { nombre: "Ana", apodo: "Anita" });
  assert.deepEqual(perfil.safeParse({ nombre: "Ana", apodo: 3 }), {
    ok: false, problemas: [{ ruta: ["apodo"], mensaje: "esperaba string, recibió number" }],
  });
  ok<Igual<V.Infer<typeof perfil>, { nombre: string; apodo?: string | undefined }>>();

  // Etapa 5: uniones
  const id = s.union([s.number(), s.string()]);
  assert.equal(id.parse(7), 7);
  assert.equal(id.parse("7"), "7");
  assert.deepEqual(s.object({ id }).safeParse({ id: true }), {
    ok: false, problemas: [{ ruta: ["id"], mensaje: "ningún esquema de la unión encaja" }],
  });
  const evento = s.union([
    s.object({ tipo: s.literal("clic"), x: s.number() }),
    s.object({ tipo: s.literal("tecla"), codigo: s.string() }),
  ]);
  const e = evento.parse({ tipo: "tecla", codigo: "Enter", repetida: false });
  assert.equal(e.tipo === "tecla" ? e.codigo : e.x, "Enter", "el resultado es una unión discriminada");
  assert.deepEqual(e, { tipo: "tecla", codigo: "Enter" });
  ok<Igual<V.Infer<typeof id>, string | number>>();
  ok<Igual<V.Infer<typeof evento>, { tipo: "clic"; x: number } | { tipo: "tecla"; codigo: string }>>();
  return "todas las pruebas superadas";
}
```

## Etapa 1: primitivos, `parse` y `safeParse`

Crea una clase `Esquema<T>` y el objeto `s` con `s.string()`, `s.number()`, `s.boolean()` y `s.literal(valor)`. Cada esquema tiene:

- `safeParse(x: unknown)`: devuelve `{ ok: true, valor: T }` o `{ ok: false, problemas }`, donde cada problema es `{ ruta, mensaje }`. Nunca lanza.
- `parse(x: unknown): T`: devuelve el valor o lanza un `ErrorValidacion` (subclase de `Error`) con la propiedad `problemas`.

Los mensajes son `esperaba <tipo>, recibió <tipo>`, donde el tipo recibido es el de `typeof`, salvo `null`, `array` y `NaN`, que se nombran así. Para los literales, los dos valores van con `JSON.stringify`. Exporta además `type Infer<E>`, que da el `T` de un `Esquema<T>`.

<details class="ej" markdown="1">
<summary>Pista: ¿cómo saca <code>Infer</code> el tipo de dentro?</summary>

El `T` ya está en un sitio fácil de leer: el retorno de `parse`. Con lo que conoces del capítulo 9, `ReturnType<E["parse"]>` lo extrae, si restringes `E` a `Esquema<unknown>`. Para que un `Esquema<string>` cumpla esa restricción, `Esquema` tiene que ser **covariante** en `T` (capítulo 11): `T` solo debe aparecer en posiciones de salida. Si `T` apareciera como parámetro de un tipo de función (por ejemplo, una propiedad `porDefecto: (valor: T) => void`), `Esquema<string>` dejaría de ser un `Esquema<unknown>` y nada compilaría.
</details>

<details class="ej" markdown="1">
<summary>Pista: un solo método interno para todo</summary>

Haz que cada esquema se construya con una función `(x: unknown, ruta, problemas) => T` que, en vez de lanzar, **añade** problemas a la lista que recibe y devuelve el valor. `safeParse` crea la lista vacía, llama con la ruta `[]` y mira si la lista sigue vacía. Así los esquemas compuestos de las etapas siguientes solo tienen que llamar a la función de sus hijos con una ruta más larga. Para `literal`, usa un parámetro de tipo `const` o una restricción primitiva (`L extends string | number | boolean`) para que `s.literal("admin")` dé `Esquema<"admin">` y no `Esquema<string>`.
</details>

## Etapa 2: objetos

`s.object(forma)` recibe un objeto de esquemas y valida un objeto (no `null`, no un array) campo a campo. Reglas:

- Las claves que no están en la forma **se descartan** del resultado (lo que hacen Zod y Pydantic por defecto).
- Se recogen **todos** los problemas, cada uno con su ruta (`["destino", "numero"]`).
- El resultado es un objeto nuevo.
- `Infer` da un objeto con el tipo de cada campo.

<details class="ej" markdown="1">
<summary>Pista: el tipo del resultado</summary>

Con un parámetro de tipo para la forma, `F extends Record<string, Esquema<unknown>>`, el tipo es un *mapped type* (capítulo 13): `{ [K in keyof F]: Infer<F[K]> }`. El *checker* recorre las claves de `F` y aplica `Infer` a cada esquema. Fíjate en que no hace falta `const` aquí: las claves de un objeto literal ya se infieren como literales, y los valores son esquemas cuyo tipo ya está fijado.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿por qué recorrer la forma y no el objeto recibido?</summary>

Recorre `Object.entries(forma)` y lee cada clave del objeto recibido. Así las claves desconocidas se descartan solas, y una clave maliciosa como `__proto__` en el JSON nunca llega a escribirse en tu resultado (*JavaScript por dentro*, capítulo 22). Dentro, `x` es `unknown`: tras comprobar `typeof x === "object"`, `x !== null` y `!Array.isArray(x)`, el *checker* lo estrecha a `object`, que no admite índices por `string`; un `as Record<string, unknown>` localizado y justificado por esa comprobación es razonable.
</details>

## Etapa 3: arrays

`s.array(elemento)` valida un array y cada elemento con su índice en la ruta (`["usuarios", 1, "email"]`). Si no es un array, `esperaba array, recibió …`.

<details class="ej" markdown="1">
<summary>Pista: la ruta mezcla textos y números</summary>

Tipa la ruta como `(string | number)[]` y añade el índice como número, no como texto: `["usuarios", 1]` y no `["usuarios", "1"]`. Es lo que hacen Zod (`path`) y Pydantic (`loc`), y le permite a un formulario de React encontrar el campo exacto de la fila 1. Copia la ruta al crear cada problema (`[...ruta, i]`): si compartieras el mismo array entre llamadas, todos los problemas acabarían con la última ruta.
</details>

## Etapa 4: opcionales

`s.optional(esquema)` acepta `undefined` además de lo que acepte `esquema`. En un objeto, la clave puede faltar; si falta, **no** aparece en el resultado. Y el tipo tiene que marcarla como opcional: `{ nombre: string; apodo?: string | undefined }`, no `{ apodo: string | undefined }`.

<details class="ej" markdown="1">
<summary>Pista: dos <em>mapped types</em> y una intersección aplanada</summary>

Calcula primero qué claves son opcionales: aquellas cuyo `Infer` admite `undefined`. Un tipo condicional (capítulo 14) lo dice: `undefined extends Infer<F[K]> ? K : never`, dentro de un *mapped type* indexado con `[keyof F]` para quedarte con la unión de claves. Luego construye dos objetos, uno con las obligatorias y otro con las opcionales marcadas con `?`, e intersécalos. Para que `Igual` los vea como un único objeto, «aplánalos» con `{ [K in keyof T]: T[K] } & {}`: es el `Simplify` que verás en el capítulo 17, y sirve también para que el editor muestre un objeto legible en vez de una intersección.
</details>

## Etapa 5: uniones

`s.union([a, b, …])` acepta el valor si **alguna** opción lo acepta, y devuelve el resultado de la primera que encaje. Si ninguna encaja, un solo problema en la ruta de la unión: `ningún esquema de la unión encaja`. El tipo es la unión de los `Infer` de las opciones, y con objetos con un campo literal común queda una unión discriminada (capítulo 7) que puedes estrechar con `if (e.tipo === "tecla")`.

<details class="ej" markdown="1">
<summary>Pista: el tipo de las opciones</summary>

Declara las opciones como `const O extends readonly Esquema<unknown>[]` para que el *checker* conserve una tupla con cada esquema. Entonces `O[number]` es la unión de los tipos de esquema, y `Infer<O[number]>` es la unión de sus resultados: `ReturnType` es un tipo condicional y se **distribuye** sobre las uniones (capítulo 14). Para la validación, prueba cada opción con su **propia** lista de problemas; si la usaras compartida, los fallos de las opciones descartadas se mezclarían con el resultado.
</details>

## Para ir más allá

- **Refinamientos**: `s.string().refine((x) => x.includes("@"), "email no válido")`, que añade una comprobación sin cambiar el tipo.
- **Coerción**: `s.coerce.number()` que convierta `"3"` en `3`, como el modo *lax* de Pydantic con los parámetros de una URL.
- **Transformaciones**: `s.string().transform((x) => new Date(x))`, donde el tipo de salida cambia (`Esquema<Date>`). Necesitarás separar el tipo de entrada del de salida, como hace Zod con `z.input` y `z.output`.
- **Uniones discriminadas rápidas**: `s.discriminatedUnion("tipo", [...])`, que mire el campo `tipo` y valide solo esa opción, con mensajes de error mucho mejores.
- **Métodos encadenados**: `s.string().optional()`. Cuidado con la varianza: un método que reciba `T` rompe la covarianza de `Esquema<T>` si lo declaras como propiedad.

## Solución

<details class="ej" markdown="1">
<summary>Ver una solución completa (intenta antes hacerlo tú)</summary>

```ts
// archivo: validador.ts
export type Ruta = (string | number)[];
export interface Problema { ruta: Ruta; mensaje: string }
export type Resultado<T> = { ok: true; valor: T } | { ok: false; problemas: Problema[] };
type Validar<T> = (x: unknown, ruta: Ruta, problemas: Problema[]) => T;

export class ErrorValidacion extends Error {
  override name = "ErrorValidacion";
  readonly problemas: Problema[];
  constructor(problemas: Problema[]) {
    super(problemas.map((p) => `${p.ruta.join(".") || "(raíz)"}: ${p.mensaje}`).join("; "));
    this.problemas = problemas;
  }
}

export class Esquema<T> {
  readonly validarEn: Validar<T>;
  constructor(validar: Validar<T>) { this.validarEn = validar; }

  safeParse(x: unknown): Resultado<T> {
    const problemas: Problema[] = [];
    const valor = this.validarEn(x, [], problemas);
    return problemas.length === 0 ? { ok: true, valor } : { ok: false, problemas };
  }

  parse(x: unknown): T {
    const resultado = this.safeParse(x);
    if (!resultado.ok) throw new ErrorValidacion(resultado.problemas);
    return resultado.valor;
  }
}

export type Infer<E extends Esquema<unknown>> = ReturnType<E["parse"]>;

type Forma = Record<string, Esquema<unknown>>;
type ClavesOpcionales<F extends Forma> = {
  [K in keyof F]: undefined extends Infer<F[K]> ? K : never;
}[keyof F];
type Aplanar<T> = { [K in keyof T]: T[K] } & {};
type InferObjeto<F extends Forma> = Aplanar<
  { [K in Exclude<keyof F, ClavesOpcionales<F>>]: Infer<F[K]> } &
  { [K in ClavesOpcionales<F>]?: Infer<F[K]> }
>;

function describir(x: unknown): string {
  if (x === null) return "null";
  if (Array.isArray(x)) return "array";
  if (Number.isNaN(x)) return "NaN";
  return typeof x;
}

function problema(problemas: Problema[], ruta: Ruta, mensaje: string) {
  problemas.push({ ruta: [...ruta], mensaje });
}

// Si hay problemas, el valor devuelto se descarta: por eso los "as" internos no se escapan.
function primitivo<T>(nombre: string, es: (x: unknown) => x is T): Esquema<T> {
  return new Esquema((x, ruta, problemas) => {
    if (!es(x)) problema(problemas, ruta, `esperaba ${nombre}, recibió ${describir(x)}`);
    return x as T;
  });
}

export const s = {
  string: () => primitivo("string", (x): x is string => typeof x === "string"),
  number: () => primitivo("number", (x): x is number => typeof x === "number" && !Number.isNaN(x)),
  boolean: () => primitivo("boolean", (x): x is boolean => typeof x === "boolean"),

  literal<const L extends string | number | boolean>(valor: L): Esquema<L> {
    return new Esquema((x, ruta, problemas) => {
      if (x !== valor) {
        problema(problemas, ruta, `esperaba ${JSON.stringify(valor)}, recibió ${JSON.stringify(x)}`);
      }
      return x as L;
    });
  },

  object<F extends Forma>(forma: F): Esquema<InferObjeto<F>> {
    return new Esquema((x, ruta, problemas) => {
      if (typeof x !== "object" || x === null || Array.isArray(x)) {
        problema(problemas, ruta, `esperaba object, recibió ${describir(x)}`);
        return x as InferObjeto<F>;
      }
      const entrada = x as Record<string, unknown>;
      const salida: Record<string, unknown> = {};
      for (const [clave, esquema] of Object.entries(forma)) {
        const valor = esquema.validarEn(entrada[clave], [...ruta, clave], problemas);
        if (valor !== undefined || Object.hasOwn(entrada, clave)) salida[clave] = valor;
      }
      return salida as InferObjeto<F>;
    });
  },

  array<E extends Esquema<unknown>>(elemento: E): Esquema<Infer<E>[]> {
    return new Esquema((x, ruta, problemas) => {
      if (!Array.isArray(x)) {
        problema(problemas, ruta, `esperaba array, recibió ${describir(x)}`);
        return [];
      }
      return x.map((item, i) => elemento.validarEn(item, [...ruta, i], problemas) as Infer<E>);
    });
  },

  optional<E extends Esquema<unknown>>(esquema: E): Esquema<Infer<E> | undefined> {
    return new Esquema((x, ruta, problemas) =>
      x === undefined ? undefined : (esquema.validarEn(x, ruta, problemas) as Infer<E>));
  },

  union<const O extends readonly Esquema<unknown>[]>(opciones: O): Esquema<Infer<O[number]>> {
    return new Esquema((x, ruta, problemas) => {
      for (const opcion of opciones) {
        const propios: Problema[] = [];
        const valor = opcion.validarEn(x, ruta, propios);
        if (propios.length === 0) return valor as Infer<O[number]>;
      }
      problema(problemas, ruta, "ningún esquema de la unión encaja");
      return x as Infer<O[number]>;
    });
  },
};
```

```ts
import * as V from "./validador.ts";
import { comprobar } from "./pruebas.ts";

const Usuario = V.s.object({ id: V.s.number(), email: V.s.string(), apodo: V.s.optional(V.s.string()) });
const r = Usuario.safeParse({ id: "1", email: "ana@ejemplo.es" });
console.log(r.ok ? r.valor : r.problemas); // => [ { ruta: [ 'id' ], mensaje: 'esperaba number, recibió string' } ]

console.log(comprobar(V)); // => todas las pruebas superadas
```

Detalles que merece la pena mirar:

- **El tipo viaja dentro del valor.** `Esquema<T>` no guarda nada de tipo en ejecución: `T` vive solo en la firma de `validarEn` y de `parse`. `s.string()` fija `T = string` gracias a `primitivo<T>` y al predicado `x is string`; `object`, `array` y `union` construyen su `T` a partir de los de sus hijos. `Infer` lee el retorno de `parse`, sin necesidad de `infer` ni de campos fantasma.
- **La covarianza es imprescindible.** `T` solo aparece en retornos (`validarEn` es una propiedad de tipo función, pero `T` está en su retorno), así que el *checker* mide `Esquema` como covariante y un `Esquema<string>` cumple `Esquema<unknown>`. Prueba a añadir una propiedad `porDefecto: (x: T) => void`: todas las restricciones `E extends Esquema<unknown>` empiezan a fallar.
- **Los `as` están acorralados.** Hay varios, todos dentro de `validador.ts` y todos con la misma justificación: si la validación falla, el valor devuelto se descarta y `safeParse` devuelve los problemas. Fuera, el usuario nunca ve un `as`. Es el patrón de cualquier frontera tipada (capítulo 20): la mentira controlada en un solo sitio, y verdad en el resto.
- **Recoger, no lanzar.** Lanzar en el primer error es más sencillo, pero un formulario o una respuesta 422 de FastAPI necesitan **todos** los errores a la vez, cada uno con su ruta. Por eso la lista de problemas se pasa hacia abajo y `parse` decide al final si lanza.
- **Comparado con Pydantic.** Pydantic va del tipo al validador porque las anotaciones de Python existen en ejecución; aquí el esquema es la fuente de verdad y el tipo se deriva. Pydantic, en modo *lax*, convierte `"1"` en `1`; este validador se parece a su modo estricto. Y el `loc` de Pydantic (`("usuarios", 1, "email")`) es la `ruta` de aquí: es lo que FastAPI devuelve en el `detail` de un 422 (libro *SQLAlchemy y Pydantic*, parte I).
- **Las pruebas también estrechan.** En la etapa 5, la comprobación `e.tipo === "tecla" ? e.codigo : e.x` va **antes** del `assert.deepEqual(e, …)`. Al revés no compila: en `@types/node`, `deepStrictEqual` es una función de aserción (`asserts actual is T`, capítulo 7), así que después de ella `e` ya es solo la variante `"tecla"` y `e.x` está en una rama de tipo `never`.
- **El coste en el *checker*.** Cada `s.object` instancia varios *mapped types* y condicionales. En esquemas con cientos de campos anidados se nota en el editor; el capítulo 16 explica cómo medirlo.
</details>
