# Tipos condicionales

Con lo del capítulo 13 puedes recorrer claves y leer propiedades, pero no puedes **decidir**: «si `T` es una promesa, dame lo que contiene; si no, `T` tal cual», «quita de esta unión lo que sea `null`», «si la función devuelve algo, dame su tipo». Para eso existen los **tipos condicionales**, `T extends U ? X : Y`: un `if` que se ejecuta en el compilador y cuya condición es la relación de asignabilidad del capítulo 5.

Son la pieza que convierte el sistema de tipos en un pequeño lenguaje de programación, y la fuente de algunos de los errores más desconcertantes. Al terminar sabrás por qué el *checker* a veces los resuelve y a veces los deja «aplazados» (y entonces no te deja devolver un valor que parece correcto), qué es la distributividad, cómo funciona `infer`, y podrás reescribir `Exclude`, `ReturnType` o `Awaited`. Usaremos el ayudante `Igual` del capítulo 6.

## La forma: un `if` sobre asignabilidad

Un tipo condicional pregunta si el tipo de la izquierda es **asignable** al de la derecha y elige una rama:

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

type EsCadena<T> = T extends string ? "sí" : "no";

ok<Igual<EsCadena<"hola">, "sí">>();
ok<Igual<EsCadena<42>, "no">>();

type TieneId<T> = T extends { id: number } ? T["id"] : never;
ok<Igual<TieneId<{ id: 7; nombre: string }>, 7>>();
ok<Igual<TieneId<{ nombre: string }>, never>>();

function describir<T>(x: T): EsCadena<T> {
  return (typeof x === "string" ? "sí" : "no") as EsCadena<T>;
}
console.log(describir("a"), describir(1)); // => sí no
```

El `extends` es el de las restricciones de los genéricos (capítulo 11): «es asignable a», no herencia. Como la asignabilidad es estructural (capítulo 5), `{ id: 7; nombre: string }` cumple `{ id: number }` aunque tenga más propiedades. Y dentro de la rama verdadera el *checker* sabe que `T` cumple la condición: por eso `T["id"]` es válido en `TieneId`. Es un *narrowing* en el nivel de tipos (capítulo 7).

El `as EsCadena<T>` de `describir` no es un descuido: es uno de los pocos casos en que el *checker* no puede comprobar lo que tú sabes (lo verás con los condicionales aplazados).

## Distributividad sobre uniones

¿Qué da `EsCadena<"a" | 1>`? Si lo lees como «¿es `"a" | 1` asignable a `string`?», la respuesta sería `"no"`. Pero el resultado es `"sí" | "no"`:

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

type EsCadena<T> = T extends string ? "sí" : "no";
ok<Igual<EsCadena<"a" | 1>, "sí" | "no">>();
ok<Igual<EsCadena<boolean>, "no">>();
ok<Igual<EsCadena<never>, never>>();

type EsCadenaEntera<T> = [T] extends [string] ? "sí" : "no";
ok<Igual<EsCadenaEntera<"a" | 1>, "no">>();
ok<Igual<EsCadenaEntera<"a" | "b">, "sí">>();

type Directo = "a" | 1 extends string ? "sí" : "no";
ok<Igual<Directo, "no">>();
```

Cuando el tipo comprobado (lo que hay a la izquierda del `extends`) es un **parámetro de tipo desnudo**, el condicional es **distributivo**: al instanciarlo con una unión, el *checker* lo aplica a cada miembro por separado y une los resultados. `EsCadena<"a" | 1>` es `EsCadena<"a"> | EsCadena<1>`. En el código, la raíz de cada condicional guarda un campo `isDistributive` (en la 6 y en la 7), que es verdadero si el tipo comprobado es un parámetro de tipo sin envolver; al instanciar, si lo es y el argumento es una unión, se recorre con `mapType`.

Tres consecuencias que sorprenden:

- **`boolean` es una unión**, `true | false`, así que también se reparte. Aquí las dos ramas dan `"no"` y se nota poco, pero con `T extends true ? 1 : 0` y `boolean` obtienes `0 | 1`.
- **`never` es la unión vacía**: repartir sobre cero miembros da cero resultados, así que `EsCadena<never>` es `never`, no `"sí"` ni `"no"`.
- **Solo distribuye un parámetro desnudo e instanciado.** `Directo` escribe la unión a mano y no distribuye: se evalúa entera y da `"no"`.

Para **evitar** la distribución, envuelve los dos lados en una tupla de un elemento: `[T] extends [string]`. Ya no es un parámetro desnudo, así que se compara la unión entera. Fíjate en que la tupla va **en los dos lados**: `[T] extends [string]` y no `[T] extends string`, que sería otra pregunta.

La distribución es justo lo que quieres casi siempre. Toda la familia `Exclude`, `Extract` y `NonNullable` existe gracias a ella, como verás al reimplementarlas.

## `never` en condicionales

El caso `never` merece un aparte, porque es una trampa clásica. Si quieres saber si un tipo es `never`, lo natural sería:

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

type EsNeverMal<T> = T extends never ? true : false;
type EsNever<T> = [T] extends [never] ? true : false;

ok<Igual<EsNeverMal<never>, never>>();
ok<Igual<EsNever<never>, true>>();
ok<Igual<EsNever<string>, false>>();

type ClavesDeTipo<T, V> = { [K in keyof T]: T[K] extends V ? K : never }[keyof T];
type Usuario = { id: number; nombre: string; email: string };
ok<Igual<ClavesDeTipo<Usuario, string>, "nombre" | "email">>();
ok<Igual<ClavesDeTipo<Usuario, boolean>, never>>();
```

`EsNeverMal<never>` no da `true`: da `never`, porque distribuye sobre la unión vacía y no llega a evaluar ninguna rama. Con la tupla se pregunta si `[never]` es asignable a `[never]`, y lo es.

La segunda mitad muestra el otro papel de `never`: **filtrar**. En una unión, `never` desaparece (es el elemento neutro, capítulo 8). `ClavesDeTipo` construye un objeto cuyas propiedades valen su propia clave o `never`, y lo indexa con `[keyof T]` (capítulo 13): los `never` se esfuman y quedan las claves cuyo valor es del tipo pedido.

## `infer`: sacar piezas de un tipo

Hasta aquí las condiciones solo responden sí o no. Con **`infer`** puedes además **capturar** una parte del tipo que encaja: es una variable de tipo que se declara dentro del `extends` y que el *checker* rellena por inferencia, como haría con los argumentos de tipo de una llamada genérica (capítulo 11).

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

type Elemento<T> = T extends readonly (infer E)[] ? E : never;
type Primero<T> = T extends [infer P, ...unknown[]] ? P : never;
type Ultimo<T> = T extends [...unknown[], infer U] ? U : never;
type Contenido<T> = T extends Promise<infer V> ? V : T;
type Retorno<F> = F extends (...args: never[]) => infer R ? R : never;

ok<Igual<Elemento<string[]>, string>>();
ok<Igual<Primero<[1, 2, 3]>, 1>>();
ok<Igual<Ultimo<[1, 2, 3]>, 3>>();
ok<Igual<Contenido<Promise<number>>, number>>();
ok<Igual<Contenido<Promise<Promise<number>>>, Promise<number>>>();
ok<Igual<Retorno<(x: string) => boolean>, boolean>>();

type Ruta<S> = S extends `/${infer Recurso}/${infer Id}` ? { recurso: Recurso; id: Id } : never;
ok<Igual<Ruta<"/users/42">, { recurso: "users"; id: "42" }>>();
```

Cada `infer X` es un hueco con nombre en el patrón: el *checker* deduce qué tiene que haber en cada hueco para que el tipo encaje (con la misma maquinaria de inferencia de las llamadas, `inferTypes`) y, si encaja, evalúa la rama verdadera con esos valores. Es *pattern matching* sobre tipos, como el `match` de Python con capturas (`case [primero, *_]:`), pero en compilación. `infer` solo vale dentro del `extends` de un condicional, y la variable solo existe en la rama verdadera. La última línea adelanta el *pattern matching* sobre cadenas (capítulo 15).

`Contenido` desenvuelve **un solo nivel**: `Promise<Promise<number>>` da `Promise<number>`. Para llegar al fondo hace falta recursión, y así es exactamente `Awaited`, como verás al final del capítulo.

### Varios `infer` con el mismo nombre

Si el mismo `infer U` aparece en varias posiciones, el *checker* reúne los candidatos, y cómo los combina depende de la **varianza** de la posición (capítulo 9):

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

type Ambos<T> = T extends { a: infer U; b: infer U } ? U : never;
ok<Igual<Ambos<{ a: string; b: number }>, string | number>>();

type Parametro<T> = T extends { a: (x: infer U) => void; b: (x: infer U) => void } ? U : never;
type Manejadores = { a: (x: { id: number }) => void; b: (x: { nombre: string }) => void };
ok<Igual<Parametro<Manejadores>, { id: number } & { nombre: string }>>();
```

En posiciones **covariantes** (propiedades, retornos) el resultado es la **unión** de los candidatos: un valor que valga para `a` o para `b`. En posiciones **contravariantes** (parámetros de función) es la **intersección**: algo que se pueda pasar a las dos funciones tiene que satisfacer a las dos. Este es el truco detrás del famoso `UnionToIntersection` que verás en librerías de tipos.

## Restricciones en `infer`

A veces quieres capturar algo y, además, exigir que sea de cierto tipo. Desde la 4.7 puedes poner una restricción directamente en el `infer`:

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

type ANumero<S> = S extends `${infer N extends number}` ? N : never;
ok<Igual<ANumero<"42">, 42>>();
ok<Igual<ANumero<"3.5">, 3.5>>();
ok<Igual<ANumero<"x">, never>>();

type PrimeraCadena<T> = T extends [infer P extends string, ...unknown[]] ? P : never;
ok<Igual<PrimeraCadena<["a", 1]>, "a">>();
ok<Igual<PrimeraCadena<[1, "a"]>, never>>();

function puerto<S extends string>(texto: S): ANumero<S> {
  return Number(texto) as ANumero<S>;
}
const p = puerto("8000");
ok<Igual<typeof p, 8000>>();
console.log(p + 1); // => 8001
```

`infer P extends string` es azúcar para el patrón antiguo `T extends [infer P, ...unknown[]] ? P extends string ? P : never : never`, más corto y, sobre todo, con un efecto que no tenía el antiguo: dentro de una plantilla de texto, `infer N extends number` **convierte** el fragmento de cadena en un literal numérico (`"42"` → `42`). El *checker* lo hace solo si la conversión es reversible: si al volver a escribir el número como cadena sale exactamente el mismo texto. Por eso `"3.5"` da `3.5`, pero algo como `"007"` no daría `7` (al reescribir `7` sale `"7"`, no `"007"`): en ese caso se queda con `number`. Es comportamiento documentado en las *release notes* de la 4.8.

## Cómo los evalúa el *checker*: resolver o aplazar

Cuando el *checker* encuentra un tipo condicional, `getConditionalType` (existe con ese nombre en la 6 y en la 7) decide entre tres resultados. Simplificando su lógica:

1. Si el tipo comprobado o el de `extends` **contienen parámetros de tipo sin resolver**, el condicional se **aplaza**: se guarda tal cual, `T extends string ? "sí" : "no"`, a la espera de que `T` sea concreto.
2. Si no, comprueba si el tipo comprobado **no puede** ser asignable en ningún caso (usa una instanciación «permisiva» de los dos lados). Si no lo es, elige la rama **falsa**.
3. Si es asignable incluso con la instanciación «restrictiva», elige la rama **verdadera**. Si ninguna de las dos pruebas es concluyente, también se aplaza.

El caso que más afecta a tu código es el primero: dentro de una función genérica, `EsCadena<T>` es un tipo aplazado, y **el *checker* no sabe en qué rama estás aunque tú sí lo sepas**:

```ts
type EsCadena<T> = T extends string ? "sí" : "no";

function describir<T>(x: T): EsCadena<T> {
  if (typeof x === "string") return "sí"; // error: TS2322
  return "no"; // error: TS2322
}

function tolerante<T>(x: T): "sí" | "no" {
  const r = (typeof x === "string" ? "sí" : "no") as EsCadena<T>;
  const s: "sí" | "no" = r;
  return s;
}

type Id<T> = T extends string ? string | number : number;
function enLasDos<T>(): Id<T> {
  return 1;
}

console.log(describir("a"), tolerante(1)); // => sí no
```

El error dice «Type '"sí"' is not assignable to type 'EsCadena<T>'» (TS2322). El *narrowing* de `typeof x === "string"` estrecha la **variable** `x`, no el **parámetro de tipo** `T`: `T` podría ser `string | number` y entonces `EsCadena<T>` sería `"sí" | "no"`, o `never`, y así hasta el infinito. Para aceptar `"sí"`, el *checker* tendría que demostrar que es asignable a `EsCadena<T>` **para todo `T` posible**, y un condicional aplazado solo admite valores asignables a las dos ramas a la vez: `enLasDos` compila porque `1` vale en las dos ramas de `Id<T>`.

En sentido contrario sí funciona, como muestra `tolerante`: un condicional aplazado es asignable a la **unión de sus ramas**, porque el *checker* usa esa unión como su restricción. Las salidas habituales cuando necesitas devolver un condicional son tres: un `as` local y bien comentado, como en `describir` de la primera sección; **sobrecargas** (capítulo 9), que dan una firma pública precisa y una implementación con tipos amplios; o reorganizar el código para que la relación la exprese un acceso indexado (`Mapa[K]`), que el *checker* sí sabe relacionar. Ha habido propuestas para que el *checker* compruebe los `return` contra cada rama, pero en la 6 y en la 7 el error sigue ahí (los dos dan TS2322 en este bloque).

## Reimplementar la librería estándar

Con todo lo anterior puedes reescribir las utilidades condicionales de `lib.es5.d.ts`. Estas son sus definiciones reales (idénticas en el paquete de la 6 y en el de la 7, salvo algún comentario de documentación):

```typescript
type Exclude<T, U> = T extends U ? never : T;
type Extract<T, U> = T extends U ? T : never;
type NonNullable<T> = T & {};
type Parameters<T extends (...args: any) => any> = T extends (...args: infer P) => any ? P : never;
type ReturnType<T extends (...args: any) => any> = T extends (...args: any) => infer R ? R : any;
```

Y nuestras versiones, comprobadas contra las originales:

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

type MiExclude<T, U> = T extends U ? never : T;
type MiExtract<T, U> = T extends U ? T : never;
type MiNonNullable<T> = T extends null | undefined ? never : T;
type MiParameters<F extends (...args: any) => any> = F extends (...args: infer P) => any ? P : never;
type MiReturnType<F extends (...args: any) => any> = F extends (...args: any) => infer R ? R : any;

type Estado = "borrador" | "publicado" | "archivado" | null;
ok<Igual<MiExclude<Estado, "archivado" | null>, "borrador" | "publicado">>();
ok<Igual<MiExtract<Estado, `p${string}`>, "publicado">>();
ok<Igual<MiNonNullable<Estado>, NonNullable<Estado>>>();

function crear(nombre: string, edad?: number) {
  return { nombre, edad: edad ?? 0 };
}
ok<Igual<MiParameters<typeof crear>, [nombre: string, edad?: number]>>();
ok<Igual<MiReturnType<typeof crear>, { nombre: string; edad: number }>>();

type Sobrecargada = { (x: string): string; (x: number): number };
ok<Igual<MiReturnType<Sobrecargada>, number>>();
```

Algunos detalles de las originales:

- **`Exclude` y `Extract` son una línea**, y funcionan solo gracias a la distributividad: `Exclude<"a" | "b", "a">` reparte, da `never | "b"`, y el `never` desaparece.
- **`NonNullable` ya no es condicional.** Hasta la 4.7 era `T extends null | undefined ? never : T`; desde la 4.8 es `T & {}`, porque el *checker* aprendió a reducir `null & {}` a `never` (`{}` es «cualquier valor no nulo», capítulo 8), y una intersección no se aplaza con un `T` genérico.
- **`ReturnType` y `Parameters` restringen `T`** a funciones: `ReturnType<string>` es un error al usarlo, no un `never` silencioso.
- Con una **función sobrecargada**, `infer` toma la **última** firma (limitación documentada en el manual), que suele ser la más general.

## `Awaited` y la recursión

`Awaited` es el ejemplo de tipo condicional recursivo de la librería. Modela lo que hace `await` en ejecución (capítulo 16 de *JavaScript por dentro*): desenvolver *thenables* tantas veces como haga falta.

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

type MiAwaited<T> = T extends null | undefined
  ? T
  : T extends object & { then(onfulfilled: infer F, ...args: infer _): any }
    ? F extends (value: infer V, ...args: infer _) => any
      ? MiAwaited<V>
      : never
    : T;

ok<Igual<MiAwaited<Promise<Promise<number>>>, number>>();
ok<Igual<MiAwaited<PromiseLike<string> | boolean>, string | boolean>>();
ok<Igual<MiAwaited<Promise<number>>, Awaited<Promise<number>>>>();

const doble = Promise.resolve(Promise.resolve(21));
const valor = await doble;
ok<Igual<typeof valor, number>>();
console.log(valor * 2); // => 42
```

Es casi copia literal de `lib.es5.d.ts`, y cada línea responde a algo de `await`: `null | undefined` pasan tal cual (solo importa sin `strictNullChecks`); solo se desenvuelven **objetos** con un `then` (*thenables*), así que `await 5` da `5`; del `then` se saca el primer parámetro de `onfulfilled`, el valor con el que se resuelve, y se **vuelve a aplicar** `Awaited` hasta llegar al fondo. Y es distributivo: con una unión, desenvuelve cada miembro.

Un tipo condicional que se llama a sí mismo es potente y peligroso: el *checker* tiene un límite de profundidad, y no es el mismo si la llamada recursiva está en posición «de cola» o no. Eso, con los números exactos sacados del código de la 6 y de la 7, es el tema del capítulo 16.

## Comparación con Python

El tipado de Python no tiene tipos condicionales ni `infer`. Lo más parecido son las **sobrecargas** con `@overload` (capítulo 13 de *Python por dentro*), que relacionan el tipo de entrada con el de salida, justo una de las salidas que viste para los condicionales aplazados. Por eso las librerías de Python que necesitan «calcular» tipos recurren a *plugins* del comprobador (el de mypy para Pydantic) o a introspección en ejecución, mientras que en TypeScript se escribe en el propio lenguaje de tipos.

## Resumen

- `T extends U ? X : Y` elige rama según la **asignabilidad**; en la rama verdadera, `T` queda estrechado a `U`.
- Con un **parámetro desnudo** es **distributivo**: se aplica a cada miembro de una unión (`boolean` incluido; `never` da `never`). `[T] extends [U]` lo evita.
- Una rama `never` **filtra** uniones; para detectar `never`, `[T] extends [never]`.
- **`infer X`** captura partes del tipo por *pattern matching*; varios `infer` iguales dan unión (posiciones covariantes) o intersección (contravariantes). **`infer X extends C`** restringe la captura y convierte texto en literales numéricos.
- `getConditionalType` resuelve si los tipos son concretos y **aplaza** si hay genéricos. No puedes devolver un valor concreto como un condicional aplazado (TS2322): usa un `as` local, sobrecargas o accesos indexados.
- `Exclude`/`Extract` son condicionales distributivos de una línea; `NonNullable` es hoy `T & {}`; `ReturnType` y `Parameters` usan `infer` (y la última sobrecarga); `Awaited` es recursivo.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Qué dan <code>Envuelto&lt;string | number&gt;</code> y <code>EnvueltoEntero&lt;string | number&gt;</code>, y por qué?</summary>

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

type Envuelto<T> = T extends unknown ? T[] : never;
type EnvueltoEntero<T> = [T] extends [unknown] ? T[] : never;

ok<Igual<Envuelto<string | number>, string[] | number[]>>();
ok<Igual<EnvueltoEntero<string | number>, (string | number)[]>>();
```

`Envuelto` tiene el parámetro desnudo y distribuye: un array de cadenas **o** uno de números. `EnvueltoEntero` compara la unión entera: un array que mezcla los dos. `T extends unknown` siempre es cierto; solo sirve para forzar la distribución, un truco habitual en librerías.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe <code>ParamsDeRuta&lt;S&gt;</code>, que de <code>"/users/:id/posts/:postId"</code> saque <code>"id" | "postId"</code>.</summary>

Hace falta `infer` sobre plantillas y recursión: se busca el primer `:`, se captura el nombre hasta la siguiente `/` y se sigue con el resto. Si no hay más `/`, el nombre llega hasta el final.

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

type ParamsDeRuta<S extends string> = S extends `${string}:${infer Nombre}/${infer Resto}`
  ? Nombre | ParamsDeRuta<Resto>
  : S extends `${string}:${infer Nombre}`
    ? Nombre
    : never;

ok<Igual<ParamsDeRuta<"/users/:id/posts/:postId">, "id" | "postId">>();
ok<Igual<ParamsDeRuta<"/health">, never>>();

function ruta<S extends string>(plantilla: S, params: Record<ParamsDeRuta<S>, string>): string {
  return plantilla.replace(/:(\w+)/g, (_, nombre: string) => (params as Record<string, string>)[nombre] ?? "");
}
console.log(ruta("/users/:id/posts/:postId", { id: "7", postId: "99" })); // => /users/7/posts/99
ruta("/users/:id", { user: "7" }); // error: TS2353
```

`${string}` delante del `:` encaja con cualquier prefijo. El capítulo 15 explica cómo hace el *checker* este emparejamiento y el 18 construye un router completo con esta idea.
</details>

<details class="ej" markdown="1">
<summary>3. Revisando código generado por IA encuentras <code>function obtener&lt;T extends "json" | "texto"&gt;(f: T): T extends "json" ? object : string</code> con un <code>// @ts-ignore</code> en cada <code>return</code>. ¿Qué está pasando y cómo lo dejarías?</summary>

El tipo de retorno es un condicional sobre un genérico, que dentro de la función queda **aplazado**: ningún `return` concreto es asignable a él (TS2322), y la IA ha tapado los errores con `@ts-ignore`, que además taparía cualquier otro error que aparezca en esas líneas (capítulo 22).

Lo más limpio aquí son **sobrecargas**: la firma pública es precisa y la implementación usa la unión de los dos casos, que sí se puede comprobar.

```ts
function obtener(formato: "json"): object;
function obtener(formato: "texto"): string;
function obtener(formato: "json" | "texto"): object | string {
  const crudo = '{"ok":true}';
  return formato === "json" ? (JSON.parse(crudo) as object) : crudo;
}

const datos = obtener("json");
const texto = obtener("texto");
console.log(typeof datos, texto.length); // => object 11
const n: number = obtener("texto"); // error: TS2322
```

Otra opción es un mapa de tipos con acceso indexado (retorno `Formatos[T]`), que el *checker* relaciona mejor que un condicional. Lo que no debe quedar es el `@ts-ignore`.
</details>
