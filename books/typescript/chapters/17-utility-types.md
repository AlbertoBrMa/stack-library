# Los *utility types* por dentro

`Partial`, `Pick`, `Omit`, `ReturnType`, `Awaited`… Parecen parte del lenguaje, pero casi todos son **alias de tipo normales** de un fichero de declaraciones que viene con el compilador. Cada uno es un *mapped type* (capítulo 13) o un condicional con `infer` (capítulo 14), y saber cuál es cuál explica sus rarezas: por qué `Partial` respeta las tuplas y `Omit` no, por qué `Omit` sobre una unión discriminada borra la discriminación o por qué el editor te enseña `A & B` en lugar de un objeto.

Vas a leer las definiciones reales de `lib.es5.d.ts`, reimplementarlas comprobando que se comportan igual y construir las que faltan: `Mutable`, `DeepPartial`, `DeepReadonly`, `PickByValue` y `Simplify`.

## Dónde viven: `lib.es5.d.ts`

`Partial` se busca en el ámbito global, como `Array`, y está en `lib.es5.d.ts`, uno de los ficheros que carga la opción `lib` (capítulo 3). En la 6.0.3 está en `node_modules/typescript/lib/`; en la 7.0.2, en la carpeta `lib` del paquete con el binario nativo de tu plataforma (en Linux, `@typescript/typescript-linux-x64`). He comparado el bloque de los *utility types* en las dos y es **idéntico**. Un extracto, tal cual (sin los comentarios):

```typescript
type Partial<T> = { [P in keyof T]?: T[P]; };
type Pick<T, K extends keyof T> = { [P in K]: T[P]; };
type Record<K extends keyof any, T> = { [P in K]: T; };
type Omit<T, K extends keyof any> = Pick<T, Exclude<keyof T, K>>;
type NonNullable<T> = T & {};
type ReturnType<T extends (...args: any) => any> = T extends (...args: any) => infer R ? R : any;
type NoInfer<T> = intrinsic;
interface ThisType<T> {}
```

Hay tres familias:

- **Alias normales**: los *mapped types* (`Partial`, `Pick`, `Record`…) y los condicionales (`Exclude`, `ReturnType`…), que el *checker* trata como cualquier alias tuyo.
- **Intrínsecos** (`intrinsic`, palabra que solo admite la biblioteca): `Uppercase`, `Lowercase`, `Capitalize`, `Uncapitalize` y `NoInfer`, implementados dentro del compilador (en la 6, el mapa `intrinsicTypeKinds` tiene esos cinco nombres).
- **Marcadores**: `ThisType<T>` es una interfaz vacía que el *checker* busca por su nombre.

El lenguaje garantiza el **comportamiento** (manual, «Utility Types»); la definición es un detalle que cambia: `NonNullable<T>` era un condicional hasta la 4.8.

## `Partial`, `Required` y `Readonly`: *mapped types* homomórficos

Los tres recorren `keyof T` y copian `T[P]`, cambiando solo un modificador. Puedes reescribirlos y comprobar que son el mismo tipo con el ayudante `Igual` del capítulo 6:

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

type MiPartial<T> = { [P in keyof T]?: T[P] };
type MiRequired<T> = { [P in keyof T]-?: T[P] };
type MiReadonly<T> = { readonly [P in keyof T]: T[P] };

interface Usuario { readonly id: number; nombre: string; email?: string }

ok<Igual<MiPartial<Usuario>, Partial<Usuario>>>();
ok<Igual<MiPartial<Usuario>, { readonly id?: number; nombre?: string; email?: string }>>();
ok<Igual<MiRequired<Usuario>, { readonly id: number; nombre: string; email: string }>>();
ok<Igual<MiReadonly<Usuario>, { readonly id: number; readonly nombre: string; readonly email?: string }>>();
```

`MiPartial` **conserva** el `readonly` de `id`. Es la primera propiedad de un *mapped type* **homomórfico** (`{ [P in keyof T]: … }` con `T` parámetro de tipo): el *checker* sabe de qué propiedad de `T` viene cada `P` y copia sus modificadores, salvo los que añadas (`?`, `readonly`) o quites (`-?`, `-readonly`).

La segunda propiedad la explica un comentario de `instantiateMappedType`, en el *checker* de la 6 y en `internal/checker/checker.go` de typescript-go. Al instanciar un homomórfico, según lo que valga `T`:

un **primitivo** se queda igual; una **unión** se distribuye; un **array** o una **tupla** dan un array o una tupla con los elementos transformados; cualquier otra cosa, un objeto con cada propiedad transformada.

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};
ok<Igual<Partial<[string, number]>, [string?, number?]>>();
ok<Igual<Readonly<string[]>, readonly string[]>>();
ok<Igual<Partial<number>, number>>();
ok<Igual<Partial<{ a: 1 } | { b: 2 }>, { a?: 1 } | { b?: 2 }>>();
ok<Igual<Readonly<() => void>, {}>>();

const par: Partial<[string, number]> = ["solo el primero"];
console.log(par.length); // => 1
```

La última comprobación avisa de un caso feo: una **función** se trata como un objeto, y como solo tiene firmas de llamada, no hay propiedades que recorrer: el resultado es `{}`. Lo tendrás en cuenta en `DeepReadonly`.

En Python no hay nada parecido: `TypedDict` tiene `total=False`, `NotRequired[...]` o `ReadOnly[...]`, pero se escriben campo a campo. Y recuerda que `Readonly` es superficial y solo de tipos: no congela nada en ejecución (capítulo 5).

## `Pick` y `Record`: elegir claves

`Pick<T, K>` recorre `K`, no `keyof T`, pero también conserva los modificadores: como `K extends keyof T`, el *checker* (`getModifiersTypeFromMappedType`) sabe de qué tipo copiarlos.

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

type MiPick<T, K extends keyof T> = { [P in K]: T[P] };
type MiRecord<K extends PropertyKey, V> = { [P in K]: V };

interface Usuario { readonly id: number; nombre: string; email?: string }

ok<Igual<MiPick<Usuario, "id" | "email">, { readonly id: number; email?: string }>>();
type Mal = MiPick<Usuario, "edad">; // error: TS2344

ok<Igual<MiRecord<"es" | "en", string>, { es: string; en: string }>>();
ok<Igual<MiRecord<string, number>, { [clave: string]: number }>>();

const visitas: MiRecord<string, number> = { "/": 3 };
const n = visitas["/no-existe"];
ok<Igual<typeof n, number>>();
console.log(n); // => undefined
```

`Record` fabrica una propiedad por cada miembro de `K` (`keyof any` es `string | number | symbol`, el alias global `PropertyKey`). Con `K = string` no hay claves que enumerar y sale una **firma de índice**, con su trampa: `visitas["/no-existe"]` es `number` aunque valga `undefined`, salvo con `noUncheckedIndexedAccess` (capítulo 3). Si las claves son un conjunto cerrado, escríbelas: `Record<"es" | "en", string>` te avisa si olvidas una traducción.

## `Omit` y sus trampas

`Omit` es un `Pick` de las claves que **no** quieres, y ese diseño tiene tres consecuencias:

1. **No comprueba las claves.** Su `K` es `K extends keyof any`: `Omit<Usuario, "emial">` compila y no quita nada. Es intencionado (permite omitir claves en tipos genéricos que quizá no las tengan), pero las erratas pasan.
2. **No distribuye sobre uniones.** No es homomórfico: recorre `Exclude<keyof T, K>`, y `keyof (A | B)` son solo las claves **comunes**. Una unión discriminada se aplana en un objeto con las propiedades compartidas.
3. **Destroza las firmas de índice.** Con `[clave: string]: …`, `keyof T` es `string | number`, y quitarle `"id"` a `string` sigue siendo `string`: se pierden todas las propiedades con nombre.

El segundo caso es el que más duele: un formulario que recibe `Omit<Forma, "id">` acepta `{ tipo: "círculo" }` sin radio y no puede estrechar por `tipo`. La solución es distribuir con un condicional sobre un parámetro «desnudo» (capítulo 14):

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

type Forma =
  | { tipo: "círculo"; radio: number; id: string }
  | { tipo: "rectángulo"; ancho: number; alto: number; id: string };
interface Fila { [columna: string]: unknown; id: number; nombre: string }

ok<Igual<Omit<{ id: number }, "emial">, { id: number }>>();
ok<Igual<Omit<Forma, "id">, { tipo: "círculo" | "rectángulo" }>>();
ok<Igual<Omit<Fila, "id">, { [columna: string]: unknown; [columna: number]: unknown }>>();

type DistributiveOmit<T, K extends PropertyKey> = T extends unknown ? Omit<T, K> : never;
type OmitEstricto<T, K extends keyof T> = Omit<T, K>;

type NuevaForma = DistributiveOmit<Forma, "id">;
ok<Igual<NuevaForma, { tipo: "círculo"; radio: number } | { tipo: "rectángulo"; ancho: number; alto: number }>>();

function area(f: NuevaForma): number {
  return f.tipo === "círculo" ? Math.PI * f.radio ** 2 : f.ancho * f.alto;
}
console.log(area({ tipo: "rectángulo", ancho: 2, alto: 3 })); // => 6
type Errata = OmitEstricto<Forma, "emial">; // error: TS2344
```

`T extends unknown ? … : never` siempre se cumple: solo existe para que la condicional se distribuya. `OmitEstricto` resuelve la primera trampa, y librerías como type-fest combinan las dos ideas. Para las firmas de índice no hay arreglo genérico: si un tipo mezcla firma de índice y propiedades con nombre, plantéate si necesitas la firma.

## `Exclude`, `Extract` y `NonNullable`

Los dos primeros los reimplementaste en el capítulo 14: condicionales distributivos que **quitan miembros de una unión** (`Omit` quita **propiedades de un objeto**). `NonNullable<T> = T & {}` funciona porque `{}` son todos los valores salvo `null` y `undefined` (capítulo 8); al ser una intersección y no un condicional, no se queda aplazado con un `T` genérico. Es el tipo que usa el predicado inferido (capítulo 7) de `x != null`:

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

type Evento = "click" | "keydown" | "keyup" | "scroll";
ok<Igual<Exclude<Evento, `key${string}`>, "click" | "scroll">>();
ok<Igual<Extract<Evento, `key${string}`>, "keydown" | "keyup">>();

const sinNulos = [null, 0, undefined, 5].filter((x) => x != null);
ok<Igual<typeof sinNulos, NonNullable<number | null | undefined>[]>>();
console.log(sinNulos); // => [ 0, 5 ]
```

## `ReturnType`, `Parameters` y compañía

Son tipos condicionales con `infer` sobre una firma de función o de constructor:

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

type MiReturnType<F extends (...args: any) => any> = F extends (...args: any) => infer R ? R : any;
type MisParametros<F extends (...args: any) => any> = F extends (...args: infer P) => any ? P : never;

function crearUsuario(nombre: string, edad?: number) {
  return { nombre, edad: edad ?? 0 };
}
ok<Igual<MiReturnType<typeof crearUsuario>, { nombre: string; edad: number }>>();
ok<Igual<MisParametros<typeof crearUsuario>, [nombre: string, edad?: number]>>();

abstract class Repositorio { constructor(tabla: string) {} }
class RepoUsuarios extends Repositorio {}
ok<Igual<ConstructorParameters<typeof Repositorio>, [tabla: string]>>();
ok<Igual<InstanceType<typeof RepoUsuarios>, RepoUsuarios>>();

function sobre(x: string): string;
function sobre(x: number): number;
function sobre(x: string | number) { return x; }
ok<Igual<ReturnType<typeof sobre>, number>>();
```

Trabajan sobre tipos, así que van con `typeof` (capítulo 1); las tuplas conservan los nombres de los parámetros; `abstract new` admite clases abstractas; y con sobrecargas usan **la última firma** (lo documenta el manual en «Inferring Within Conditional Types»), así que pon al final la más general. Si la condición falla, `ReturnType` da `any` y `Parameters`, `never`: en tus utilidades prefiere `never`, porque `any` contamina en silencio.

## `Awaited`: el tipo de `await`

`Awaited<T>` imita `await` (*JavaScript por dentro*, capítulo 15): solo desenvuelve objetos con un `then` invocable, y lo hace **recursivamente**, porque una promesa resuelta con otra adopta su estado.

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

type MiAwaited<T> =
  T extends null | undefined ? T :
  T extends object & { then(alCumplir: infer F, ...resto: infer _): any } ?
    F extends (valor: infer V, ...resto: infer _) => any ? MiAwaited<V> : never :
  T;

ok<Igual<MiAwaited<Promise<Promise<number>>>, number>>();
ok<Igual<MiAwaited<number | Promise<string>>, number | string>>();
ok<Igual<MiAwaited<{ then(x: number): void }>, never>>();

const datos = await Promise.resolve(Promise.resolve([1, 2]));
ok<Igual<typeof datos, number[]>>();
console.log(datos); // => [ 1, 2 ]
```

El caso de `null | undefined` existe, según su comentario en `lib.es5.d.ts`, para cuando `strictNullChecks` está desactivado. Un `then` que no recibe una función da `never`. El *checker* no usa este alias para tipar `await`: tiene su propia función, `getAwaitedType` (en la 6 y en la 7). `Awaited` es la versión para tus tipos, como el resultado de un `async` genérico.

## Los intrínsecos: `NoInfer` y `ThisType`

### `NoInfer`

`NoInfer<T>` (5.4) se evalúa como `T`, pero marca esa posición para que la inferencia de argumentos de tipo (capítulo 11) **no** saque candidatos de ella. Sirve cuando un parámetro debe ajustarse a lo que se infiere de otro, no ampliarlo:

```ts
function elegirLibre<T extends string>(opciones: T[], porDefecto: T): T {
  return opciones.includes(porDefecto) ? porDefecto : opciones[0]!;
}
function elegir<T extends string>(opciones: T[], porDefecto: NoInfer<T>): T {
  return porDefecto;
}

const libre = elegirLibre(["rojo", "verde"], "azul");
const color = elegir(["rojo", "verde"], "verde");
elegir(["rojo", "verde"], "azul"); // error: TS2345
console.log(libre, color); // => rojo verde
```

En `elegirLibre`, `"azul"` es un candidato más y `T` es `"rojo" | "verde" | "azul"`: no hay error. Con `NoInfer`, `T` sale solo del array. Es intrínseco porque cambia el **algoritmo de inferencia**, no el tipo (el *checker* lo reconoce con `isNoInferType`, en la 6 y en la 7).

### `ThisType`

Cuando el tipo contextual (capítulo 6) de un objeto literal incluye `ThisType<X>`, el *checker* da a `this` en sus métodos el tipo `X`. Es lo que permite APIs como las *options* de Vue o un *store* de Pinia:

```ts
type Definicion<D, M> = { datos: D; metodos: M & ThisType<D & M> };

function crearStore<D extends object, M extends object>(def: Definicion<D, M>): D & M {
  return Object.assign({}, def.datos, def.metodos);
}

const contador = crearStore({
  datos: { n: 0 },
  metodos: {
    sumar(k: number) { this.n += k; },
  },
});
contador.sumar(2);
console.log(contador.n); // => 2

const sinMarcador = {
  sumar(k: number) { this.n += k; }, // error: TS2339
};
```

Sin el marcador, `this` en un método de un objeto literal es el propio objeto, que no tiene `n`. Con `ThisType<D & M>`, `this` es el objeto combinado. Es una **promesa tuya**: si llamas a esos métodos con otro `this`, el compilador no se entera. Requiere `noImplicitThis` (incluido en `strict`).

## Utilidades propias

La biblioteca estándar se queda corta con tipos de varios niveles o al filtrar propiedades por su tipo.

### `Mutable`, `DeepPartial` y `DeepReadonly`

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

type Mutable<T> = { -readonly [K in keyof T]: T[K] };
type DeepPartial<T> = T extends (...args: any[]) => unknown ? T : { [K in keyof T]?: DeepPartial<T[K]> };
type DeepReadonly<T> = T extends (...args: any[]) => unknown ? T : { readonly [K in keyof T]: DeepReadonly<T[K]> };

interface Ajustes {
  tema: { modo: "claro" | "oscuro"; acento: string };
  atajos: string[];
  alGuardar: (ok: boolean) => void;
}

ok<Igual<DeepPartial<Ajustes>["tema"], { modo?: "claro" | "oscuro"; acento?: string } | undefined>>();
ok<Igual<DeepReadonly<Ajustes>["atajos"], readonly string[]>>();
ok<Igual<DeepReadonly<Ajustes>["alGuardar"], (ok: boolean) => void>>();

const base: Ajustes = { tema: { modo: "claro", acento: "azul" }, atajos: [], alGuardar: () => {} };
const congelado: DeepReadonly<Ajustes> = base;
congelado.tema.modo = "oscuro"; // error: TS2540
const editable: Mutable<typeof congelado> = congelado;
editable.atajos = ["ctrl+s"];
editable.tema.modo = "oscuro"; // error: TS2540
console.log(base.tema.modo, base.atajos); // => oscuro [ 'ctrl+s' ]
```

`Mutable` es superficial: `editable.tema.modo` sigue protegido. Y la última línea recuerda que todo es solo de tipos: las tres variables son el mismo objeto, y el `modo` «protegido» cambió en ejecución.

En las versiones profundas no hace falta un caso para primitivos, arrays ni uniones: las reglas homomórficas lo hacen solas (`DeepReadonly<string[]>` es `readonly string[]`). Solo hay que interceptar las **funciones**, que se convertirían en `{}`. Ojo con `Date`, `Map` o tus clases: también se recorren propiedad a propiedad y dejan de ser asignables a su tipo original; añade casos (`T extends Date ? T : …`) si los usas.

### `PickByValue`: remapeo con `as`

Para quedarte con las propiedades de un tipo según el **tipo de su valor** necesitas el remapeo de claves del capítulo 13: devolver `never` como nombre elimina la propiedad.

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

type PickByValue<T, V> = { [K in keyof T as T[K] extends V ? K : never]: T[K] };
type ClavesDeTipo<T, V> = keyof PickByValue<T, V>;

interface Pedido { readonly id: number; cliente: string; total: number; notas?: string; pagado: boolean }

ok<Igual<PickByValue<Pedido, number>, { readonly id: number; total: number }>>();
ok<Igual<ClavesDeTipo<Pedido, string>, "cliente">>();
const campo: ClavesDeTipo<Pedido, number> = "cliente"; // error: TS2322
```

`notas` no aparece: es opcional, y `string | undefined` no extiende `string` (compara con `NonNullable<T[K]>` si la quieres). Con `as` se conservan los modificadores, pero **ya no se transforman arrays y tuplas**: `instantiateMappedType` solo aplica ese caso sin `as`.

### `Simplify`: por qué tu tipo se ve como `A & B`

Con `&`, el compilador guarda una **intersección**, no un objeto nuevo. Para la asignabilidad da igual, pero el editor enseña `Base & { … }` y las comparaciones estrictas como `Igual` los distinguen:

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

type Simplify<T> = { [K in keyof T]: T[K] } & {};

type Base = { id: number };
type ConNombre = Base & { nombre: string };

ok<Igual<ConNombre, { id: number; nombre: string }>>(); // error: TS2344
ok<Igual<Simplify<ConNombre>, { id: number; nombre: string }>>();
```

El *mapped type* obliga al *checker* a calcular las propiedades y fabricar un objeto plano; el `& {}` no cambia el conjunto de valores, pero es un truco extendido (type-fest lo llama `Simplify`; otros, `Prettify`) para que el editor muestre el objeto expandido en lugar del alias. Ese efecto es un detalle del servicio de lenguaje, no una garantía. Úsalo en los tipos **públicos** de una librería; en los internos solo añade trabajo al *checker*.

## Resumen

- Los *utility types* son alias de `lib.es5.d.ts` (idénticos en la 6 y la 7), salvo los intrínsecos (`Uppercase` y compañía, `NoInfer`) y el marcador `ThisType`.
- `Partial`, `Required` y `Readonly` son homomórficos: copian modificadores, dejan los primitivos, distribuyen sobre uniones y respetan arrays y tuplas; las funciones se convierten en `{}`.
- `Record<string, T>` crea una firma de índice que miente sin `noUncheckedIndexedAccess`.
- `Omit` no comprueba las claves, no distribuye sobre uniones (`DistributiveOmit`) y pierde las propiedades con nombre si hay firma de índice.
- `ReturnType` y compañía son condicionales con `infer`: van con `typeof` y usan la última sobrecarga. `Awaited` imita `await` de forma recursiva.
- `NoInfer` cambia la inferencia, no el tipo; `ThisType` tipa `this` en objetos literales y es una promesa tuya.
- `DeepReadonly` solo necesita excluir funciones; `PickByValue` usa `as`; `Simplify` aplana intersecciones.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué <code>Partial&lt;[string, number]&gt;</code> es una tupla y <code>Omit&lt;[string, number], "length"&gt;</code> no?</summary>

`Partial` es homomórfico (`[P in keyof T]` con `T` parámetro de tipo) y, al instanciarlo con una tupla, `instantiateMappedType` aplica el caso de las tuplas. `Omit` recorre una unión de claves ya calculada (`Exclude<keyof T, K>`), así que ese caso no se aplica: el resultado es un objeto con todas las claves de la tupla salvo `length`, incluidos `"0"`, `"1"` y los métodos de `Array`.

Regla práctica: con arrays y tuplas, transforma elementos con un *mapped type* homomórfico sin `as`; para quitar posiciones, usa tuplas con `infer` (capítulo 14).
</details>

<details class="ej" markdown="1">
<summary>2. Escribe <code>OpcionalesDe&lt;T, K&gt;</code>: el mismo objeto con las claves <code>K</code> opcionales</summary>

Típico del cuerpo de un `POST` cuando el servidor rellena campos. Combina `Omit` y `Partial<Pick<…>>` y aplana con `Simplify`:

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

type Simplify<T> = { [K in keyof T]: T[K] } & {};
type OpcionalesDe<T, K extends keyof T> = Simplify<Omit<T, K> & Partial<Pick<T, K>>>;

interface Articulo { readonly id: number; titulo: string; publicado: boolean }
ok<Igual<OpcionalesDe<Articulo, "id" | "publicado">, { readonly id?: number; titulo: string; publicado?: boolean }>>();
const borrador: OpcionalesDe<Articulo, "id" | "publicado"> = { titulo: "Utility types" };
console.log(borrador); // => { titulo: 'Utility types' }
```

`K extends keyof T` evita erratas, y el `readonly` sobrevive porque `Pick` y `Partial` copian modificadores. Con uniones, distribuye con `T extends unknown ? … : never`.
</details>

<details class="ej" markdown="1">
<summary>3. En un PR ves <code>type Props = Omit&lt;BotonProps, "onClick"&gt;</code>, con <code>BotonProps</code> una unión discriminada por <code>variante</code>. ¿Qué falla?</summary>

`Omit` no distribuye: se queda con las claves comunes, quita `onClick` y deja `{ variante: "enlace" | "acción" }`. Se pierden `href` y la discriminación, y el compilador acepta un enlace sin `href`:

```ts
type BotonProps =
  | { variante: "enlace"; href: string; onClick?: () => void }
  | { variante: "acción"; onClick: () => void; deshabilitado?: boolean };

const roto: Omit<BotonProps, "onClick"> = { variante: "enlace" };

type DistributiveOmit<T, K extends PropertyKey> = T extends unknown ? Omit<T, K> : never;
type Props = DistributiveOmit<BotonProps, "onClick">;
const mal: Props = { variante: "enlace" }; // error: TS2322
const bien: Props = { variante: "enlace", href: "/" };
console.log(roto.variante, bien.variante === "enlace" && bien.href); // => enlace /
```

Es típico del código generado por IA porque «parece» funcionar. Sospecha de cualquier `Omit` o `Pick` sobre un tipo con variantes.
</details>
