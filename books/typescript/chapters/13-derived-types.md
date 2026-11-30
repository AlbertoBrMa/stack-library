# Tipos que se derivan de otros

En cualquier proyecto mediano aparece la misma tentación: tienes un objeto de configuración, un tipo `Usuario` o una lista de roles, y necesitas «otro tipo parecido»: las claves de la configuración, el usuario sin la contraseña, el formulario con todo opcional, el mapa de permisos por rol. Si escribes cada uno a mano, tienes varias fuentes de verdad que se desincronizan en cuanto alguien añade un campo, y el compilador no avisa porque cada tipo es correcto por sí solo.

TypeScript lo resuelve con **operadores de tipos**: `typeof` saca el tipo de un valor, `keyof` sus claves, `T["a"]` el tipo de una propiedad, y los ***mapped types*** recorren claves para construir un tipo nuevo. Al terminar sabrás qué calcula el *checker* con cada uno, por qué `keyof` de un diccionario da `string | number`, qué es un *mapped type* «homomórfico» (y por qué `Partial` funciona con tuplas y uniones) y cómo derivar los tipos de una aplicación desde un objeto `as const`. Comprobaremos los tipos con el ayudante `Igual` del capítulo 6.

## El problema: una sola fuente de verdad

Mira este código típico de un frontend que habla con un backend FastAPI:

```ts
const ROLES = ["admin", "editor", "lector"] as const;

type Rol = (typeof ROLES)[number];

function esRol(valor: string): valor is Rol {
  return (ROLES as readonly string[]).includes(valor);
}

console.log(esRol("editor"), esRol("root")); // => true false
const rol: Rol = "root"; // error: TS2322
```

El array `ROLES` existe en ejecución (para validar lo que llega del servidor o pintar un `<select>`) y el tipo `Rol`, en compilación. En lugar de mantener dos listas, el tipo **se deriva** del valor: si añades `"auditor"` al array, el tipo cambia solo y el compilador te señala cada `switch` que no lo contempla (capítulo 7). Como en una base de datos normalizada, el dato vive en un solo sitio y los tipos derivados son vistas calculadas.

## `typeof` en posición de tipo

JavaScript ya tiene un `typeof` que se ejecuta y devuelve una cadena (capítulo 3 de *JavaScript por dentro*). TypeScript añade otro con la misma palabra que solo existe **en posición de tipo**: después de `:`, dentro de `type X = …` o en un argumento de tipo. Ese no se ejecuta: le pide al *checker* el tipo que ha inferido para una variable o propiedad.

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

const config = { puerto: 8000, host: "localhost" };
ok<Igual<typeof config, { puerto: number; host: string }>>();

const fijo = { puerto: 8000, host: "localhost" } as const;
ok<Igual<typeof fijo, { readonly puerto: 8000; readonly host: "localhost" }>>();

console.log(typeof config); // => object
```

- `typeof config` da el tipo **ensanchado** (capítulo 6): `puerto` es `number`, no `8000`, porque las propiedades de un objeto son mutables. Con `as const` son `readonly` y conservan el literal.
- Solo admite **nombres** (`typeof config.puerto` vale), no expresiones como `typeof f("x")`; para el resultado de una función, `ReturnType<typeof f>` (capítulo 17).
- La última línea es el `typeof` de JavaScript: el *parser* los distingue por la posición.

## `keyof`: el tipo de las claves

`keyof T` es la unión de los tipos de las claves conocidas de `T`. Con un objeto normal es la unión de los nombres de sus propiedades; los casos interesantes son los bordes:

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

type Usuario = { id: number; nombre: string; email: string };
ok<Igual<keyof Usuario, "id" | "nombre" | "email">>();

type Diccionario = { [clave: string]: number };
ok<Igual<keyof Diccionario, string | number>>();

ok<Igual<keyof {}, never>>();

type Cliente = { id: number; nombre: string };
type Proveedor = { id: string; cif: string };
ok<Igual<keyof (Cliente | Proveedor), "id">>();
ok<Igual<keyof (Cliente & Proveedor), "id" | "nombre" | "cif">>();
```

El diccionario incluye `number` porque en JavaScript **las claves numéricas se convierten en cadenas** (capítulo 4 de *JavaScript por dentro*): `obj[1]` y `obj["1"]` son la misma propiedad. Una firma `[clave: string]` acepta también accesos con número, y `keyof` lo refleja (una firma `[i: number]`, en cambio, da solo `number`). Esto muerde en funciones genéricas con `K extends keyof T` que dan por hecho que `K` es una cadena; por eso muchas utilidades escriben `keyof T & string`.

Con uniones e intersecciones manda el álgebra del capítulo 8. De un valor `Cliente | Proveedor` solo puedes leer con seguridad las claves que tienen **los dos**, así que `keyof (A | B)` es la **intersección** de claves. De un `Cliente & Proveedor` puedes leer las de cualquiera: `keyof (A & B)` es la **unión**. `keyof` invierte la operación.

## Acceso indexado: `T["a"]`, `T[K]` y `T[number]`

El acceso indexado es el gemelo de `keyof`: si `keyof T` dice qué claves hay, `T[K]` dice qué tipo tiene el valor en ellas. Dentro de los corchetes va siempre un **tipo**: `Usuario["email"]` funciona porque `"email"` es un tipo literal.

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

type Pedido = {
  id: number;
  cliente: { nombre: string; pais: "ES" | "PT" };
  lineas: { sku: string; cantidad: number }[];
};

ok<Igual<Pedido["cliente"]["pais"], "ES" | "PT">>();
ok<Igual<Pedido["id" | "cliente"], number | Pedido["cliente"]>>();
ok<Igual<Pedido["lineas"][number], { sku: string; cantidad: number }>>();

type Linea = Pedido["lineas"][number];
const linea: Linea = { sku: "A-1", cantidad: 2 };
type Precio = Pedido["precio"]; // error: TS2339
console.log(linea.sku); // => A-1
```

- Con una **unión** de claves, el resultado es la unión de tipos: `T["a" | "b"]` es `T["a"] | T["b"]`, y `T[keyof T]` es la unión de todos los valores.
- Con **`number`** sobre un array o tupla obtienes el tipo de los elementos: así se «entra» en un array desde los tipos, sin haber dado nombre antes a `Linea`.
- Una clave que no existe es un error (TS2339, «Property 'precio' does not exist on type…»), no `undefined`.

En el *checker*, `keyof` lo calcula `getIndexType` y `T[K]`, `getIndexedAccessType` (con esos nombres en `checker.ts` de la 6 y en `internal/checker/checker.go` de la 7). Cuando `T` es un parámetro genérico aún sin resolver, no pueden calcular nada: devuelven un tipo **aplazado** que recuerda la operación y se resuelve cuando `T` se sustituye por algo concreto. El mismo mecanismo deja «pendientes» los tipos condicionales (capítulo 14).

## *Mapped types*: un bucle sobre las claves

Con `keyof` y `T[K]` lees la forma de un tipo; los ***mapped types*** construyen uno nuevo recorriendo claves. La sintaxis parece una firma de índice con un `in`:

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

type Usuario = { id: number; nombre: string };
type Errores<T> = { [K in keyof T]: string | null };
ok<Igual<Errores<Usuario>, { id: string | null; nombre: string | null }>>();
const e: Errores<Usuario> = { id: null, nombre: "Obligatorio" };
console.log(e.nombre); // => Obligatorio
```

Se lee como un bucle: «para cada `K` de esta unión, crea una propiedad `K` con este tipo». Lo de después del `in` es la **restricción** (cualquier unión de claves, también literales: `[K in "a" | "b"]`) y lo de la derecha, la **plantilla**, que se evalúa una vez por clave. Es el diccionario por comprensión de Python, `{k: str for k in campos}`, pero sin ejecutar nada.

Por dentro, un *mapped type* no se expande al escribirlo: el *checker* guarda la restricción y la plantilla, y solo cuando alguien pide sus propiedades (`resolveMappedTypeMembers`, en la 6 y en la 7) recorre las claves, instancia la plantilla con cada una y crea los símbolos. Si la restricción es genérica, se queda aplazado hasta que `T` sea concreto.

## Modificadores: `readonly`, `?` y cómo quitarlos

Una propiedad tiene, además de su tipo, dos **modificadores**: solo lectura y opcional. Un *mapped type* puede añadirlos, o quitarlos con un `-` delante:

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

type Perfil = { readonly id: number; nombre?: string; bio: string | undefined };

type Opcional<T> = { [K in keyof T]?: T[K] };
type SoloLectura<T> = { readonly [K in keyof T]: T[K] };
type Obligatorio<T> = { [K in keyof T]-?: T[K] };
type Mutable<T> = { -readonly [K in keyof T]: T[K] };

ok<Igual<Opcional<Perfil>, { readonly id?: number; nombre?: string; bio?: string | undefined }>>();
ok<Igual<Obligatorio<Perfil>, { readonly id: number; nombre: string; bio: string | undefined }>>();
ok<Igual<Mutable<Perfil>, { id: number; nombre?: string; bio: string | undefined }>>();

const p: SoloLectura<Perfil> = { id: 1, nombre: "Ana", bio: undefined };
p.nombre = "Eva"; // error: TS2540
console.log(p.nombre); // => Eva
```

Son `Partial`, `Readonly` y `Required` de la librería estándar (capítulo 17); `Mutable` no está en ella. Tres detalles:

- **`-?` también quita `undefined`** de la propiedad opcional (`nombre?: string` pasa a `nombre: string`), pero `bio`, que no era opcional, lo conserva: el *checker* trata ese `undefined` como parte del modificador.
- **`readonly` solo existe en compilación.** `p.nombre = "Eva"` da TS2540 («Cannot assign to 'nombre' because it is a read-only property»), pero la asignación se ejecuta y se imprime `Eva`. Para impedirlo hace falta `Object.freeze` (capítulo 4 de *JavaScript por dentro*).
- `Opcional<Perfil>` ha **conservado** el `readonly` de `id`. No es casualidad: es lo que hace especial a la forma `[K in keyof T]`.

## *Mapped types* homomórficos

Un *mapped type* es **homomórfico** cuando su restricción es `keyof T` para algún parámetro de tipo `T`: la transformación «conserva la estructura» del tipo de origen. En el *checker*, `getHomomorphicTypeVariable` mira si la restricción tiene esa forma y devuelve el `T`; si lo encuentra, el *mapped type* gana tres comportamientos que no tiene una versión con las claves escritas a mano:

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

type Copia<T> = { [K in keyof T]: T[K] };
type Caja<T> = { [K in keyof T]: { valor: T[K] } };

// 1. Conserva los modificadores
type Perfil = { readonly id: number; nombre?: string };
type AMano = { [K in "id" | "nombre"]: Perfil[K] };
ok<Igual<Copia<Perfil>, { readonly id: number; nombre?: string }>>();
ok<Igual<AMano, { id: number; nombre: string | undefined }>>();
ok<Igual<Pick<Perfil, "id">, { readonly id: number }>>();

// 2. Distribuye sobre uniones
type Exito = { ok: true; datos: string[] };
type Fallo = { ok: false; error: string };
type Directo = { [K in keyof (Exito | Fallo)]: (Exito | Fallo)[K] };
ok<Igual<Copia<Exito | Fallo>, Copia<Exito> | Copia<Fallo>>>();
ok<Igual<Directo, { ok: boolean }>>();

// 3. Respeta arrays, tuplas y primitivos
ok<Igual<Caja<[number, string]>, [{ valor: number }, { valor: string }]>>();
ok<Igual<Caja<boolean[]>, { valor: boolean }[]>>();
ok<Igual<Caja<string>, string>>();
```

**Uno: conserva los modificadores.** `AMano` recorre las mismas claves que `Copia<Perfil>`, pero no sabe de dónde vienen: pierde el `readonly` y convierte el opcional en `string | undefined` obligatorio. `Pick` también los conserva aunque su restricción sea `K` y no `keyof T`: el *checker* considera homomórfica una restricción que es un parámetro **restringido** a `keyof T`, precisamente para eso. `Omit`, definido con `Exclude<keyof T, K>`, queda fuera y tiene sus propias trampas (capítulo 17).

**Dos: distribuye sobre uniones.** `Directo` recorre `keyof (Exito | Fallo)`, que es solo `"ok"`: pierde `datos`, `error` y la unión discriminada. `Copia<Exito | Fallo>` aplica el bucle a cada miembro y conserva la unión, así que `Partial<Respuesta>` o `Readonly<Respuesta>` siguen siendo uniones discriminadas que el *narrowing* entiende (capítulo 7). La distribución ocurre al **instanciar** el parámetro con una unión; `Directo`, sin parámetro, no distribuye. Es la misma regla que en los tipos condicionales (capítulo 14).

**Tres: respeta arrays, tuplas y primitivos.** Sin esta regla, `keyof [number, string]` incluiría `"length"`, `"push"`, `"map"`… y saldría un objeto absurdo. La función `instantiateMappedType` (en la 6 y en la 7) lleva un comentario que enumera los casos: primitivo, sin *mapping*; unión, se distribuye; array, a array; tupla, a tupla; intersección de arrays o tuplas, a intersección de resultados; y si no, a un objeto. Gracias a esto, `Promise.all` se tipa con un *mapped type* sobre una tupla (`{ -readonly [P in keyof T]: Awaited<T[P]> }`, en `lib.es2015.promise.d.ts`) y sabe que el primer resultado es un `number` y el segundo un `string`.

Es **comportamiento documentado** (*release notes* de la 2.1 y la 3.1), aunque sin especificación formal: la lista exacta de casos vive en el código.

## Remapeo de claves con `as`

Desde la 4.1, un *mapped type* puede **renombrar** cada clave con una cláusula `as`. La expresión de la derecha calcula la clave nueva, y si da `never`, la propiedad desaparece:

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

type Usuario = { id: number; nombre: string; password: string };

type SinSecretos<T> = { [K in keyof T as K extends "password" ? never : K]: T[K] };
ok<Igual<SinSecretos<Usuario>, { id: number; nombre: string }>>();

type SoloDe<T, V> = { [K in keyof T as T[K] extends V ? K : never]: T[K] };
ok<Igual<SoloDe<Usuario, string>, { nombre: string; password: string }>>();

type Setters<T> = { [K in keyof T & string as `set${Capitalize<K>}`]: (v: T[K]) => void };
type S = Setters<{ nombre: string; edad: number }>;
ok<Igual<S, { setNombre: (v: string) => void; setEdad: (v: number) => void }>>();

const visto: string[] = [];
const s: S = { setNombre: (v) => visto.push(v.toUpperCase()), setEdad: () => {} };
s.setNombre("ana");
console.log(visto); // => [ 'ANA' ]

type ConPrefijo<T> = { [K in keyof T as `p${K & string}`]: T[K] };
ok<Igual<ConPrefijo<[1, 2]>["plength"], 2>>();
```

`SinSecretos` describe el usuario que mandas al frontend (en ejecución tendrás que quitar el campo de verdad). `SoloDe` filtra por el **tipo del valor**, cosa que `Pick` no puede hacer. `Setters` construye claves con un *template literal type* (capítulo 15); el `& string` está porque `keyof T` puede contener `number` o `symbol`, y `Capitalize` solo acepta cadenas.

Con `as` se conservan los modificadores, pero se pierde el trato especial de arrays y tuplas: las claves nuevas ya no tienen por qué ser índices. En `instantiateMappedType` se ve la condición: las ramas de array y tupla solo se toman si no hay `nameType` (la cláusula `as`). `ConPrefijo<[1, 2]>` es un objeto con todas las claves del array renombradas (`p0`, `plength`, `ppush`…).

## Caso real: todo desde una configuración `as const`

Juntemos las piezas: una tabla de *endpoints* de un frontend React contra un backend FastAPI, escrita una vez como datos, de la que salen los tipos y un mapa de permisos.

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

const API = {
  usuarios: { ruta: "/users", metodos: ["GET", "POST"] },
  pedidos: { ruta: "/orders", metodos: ["GET"] },
  informes: { ruta: "/reports", metodos: ["GET", "DELETE"] },
} as const;

type Recurso = keyof typeof API;
type MetodosDe<R extends Recurso> = (typeof API)[R]["metodos"][number];

ok<Igual<MetodosDe<Recurso>, "GET" | "POST" | "DELETE">>();
ok<Igual<MetodosDe<"pedidos">, "GET">>();

type Permisos = { [R in Recurso]: { [M in MetodosDe<R>]: boolean } };

const permisosEditor: Permisos = {
  usuarios: { GET: true, POST: false },
  pedidos: { GET: true },
  informes: { GET: true, DELETE: false },
};

function puede<R extends Recurso>(p: Permisos, recurso: R, metodo: MetodosDe<R>): boolean {
  const tabla: Record<string, boolean> = p[recurso];
  return tabla[metodo] ?? false;
}

console.log(puede(permisosEditor, "informes", "DELETE")); // => false
puede(permisosEditor, "pedidos", "DELETE"); // error: TS2345
```

Si añades un recurso a `API`, `permisosEditor` no compila hasta que le das permisos. Y `MetodosDe<R>` hace que el método válido dependa del recurso, el truco de los clientes generados desde OpenAPI (capítulo 24).

El `Record<string, boolean>` de `puede` es un detalle honesto: con `R` genérico, `p[recurso]` es un acceso aplazado y el *checker* no sabe indexarlo con `metodo`, otro genérico relacionado. Asignarlo a un tipo más general, que sí acepta, es más seguro que un `as`. Es un límite que volverás a ver: el *checker* no correlaciona dos genéricos (capítulos 14 y 16).

## Comparación con Python

En el tipado estático de Python no hay `keyof` ni *mapped types*: `TypedDict` admite `Required`/`NotRequired` por campo (desde la 3.11), pero no puedes pedirle a mypy «este `TypedDict` con todo opcional» (capítulo 13 de *Python por dentro*). En Python se deriva **en ejecución**: Pydantic tiene `create_model` y `model_fields`, y FastAPI introspecciona las anotaciones al arrancar (libro *SQLAlchemy y Pydantic*, parte I). TypeScript deriva en compilación porque es la única fase en la que sus tipos existen (capítulo 1).

## Resumen

- **`typeof` en posición de tipo** pide al *checker* el tipo inferido de un nombre (ensanchado, salvo con `as const`); no se ejecuta.
- **`keyof T`** es la unión de las claves; con firma de índice de cadena, `string | number`. `keyof (A | B)` son las comunes; `keyof (A & B)`, todas.
- **`T[K]`** da el tipo de las propiedades `K`; `T[number]`, el de los elementos de un array. Una clave inexistente es un error.
- Un ***mapped type*** recorre claves en compilación; se resuelve de forma perezosa y se aplaza si las claves son genéricas. `readonly`, `?`, `-readonly` y `-?` cambian modificadores (`-?` quita también el `undefined`).
- Uno **homomórfico** (`[K in keyof T]`, o `K extends keyof T`) conserva modificadores, **distribuye sobre uniones** y respeta arrays, tuplas y primitivos. Con `as`, renombra o filtra (`never`) y mapea los arrays como objetos.
- Patrón práctico: un objeto `as const` como fuente de verdad y todos los tipos derivados de él.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué <code>keyof (A | B)</code> tiene menos claves que <code>keyof A</code>, y qué diferencia hay entre <code>Partial&lt;A | B&gt;</code> y <code>{ [K in keyof (A | B)]?: (A | B)[K] }</code>?</summary>

`keyof` describe qué claves puedes leer con seguridad en **cualquier** valor del tipo, y un `A | B` puede ser cualquiera de los dos: solo son seguras las comunes.

`Partial<A | B>` es un *mapped type* homomórfico aplicado a un parámetro, así que **distribuye**: da `Partial<A> | Partial<B>` y conserva todas las claves de cada lado. La versión escrita sobre `keyof (A | B)` no tiene parámetro que distribuir y solo recorre las claves comunes.

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

type A = { tipo: "a"; x: number };
type B = { tipo: "b"; y: string };
ok<Igual<keyof (A | B), "tipo">>();
ok<Igual<Partial<A | B>, Partial<A> | Partial<B>>>();
ok<Igual<{ [K in keyof (A | B)]?: (A | B)[K] }, { tipo?: "a" | "b" }>>();
```
</details>

<details class="ej" markdown="1">
<summary>2. Escribe <code>ClavesOpcionales&lt;T&gt;</code>, la unión de las claves opcionales de <code>T</code>.</summary>

Hay que filtrar con `as`, y la forma de saber si `K` es opcional es preguntar si `{}` (un objeto sin esa clave) es asignable a `Pick<T, K>`: solo lo es si la propiedad es opcional.

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

type ClavesOpcionales<T> = keyof { [K in keyof T as {} extends Pick<T, K> ? K : never]: T[K] };

type Formulario = { readonly id: number; nombre: string; bio?: string; web?: string };

ok<Igual<ClavesOpcionales<Formulario>, "bio" | "web">>();

const vaciables: ClavesOpcionales<Formulario>[] = ["bio", "nombre"]; // error: TS2322
```

El `{} extends Pick<T, K>` es un tipo condicional (capítulo 14). Un uso práctico: tipar la lista de campos que un formulario puede dejar vacíos, para que nadie meta ahí uno obligatorio.
</details>

<details class="ej" markdown="1">
<summary>3. Una IA propone <code>function editar(u: Usuario, campo: string, valor: any)</code> para el formulario de edición de un usuario que devuelve tu API. ¿Qué tiparías de otra forma?</summary>

Con `string` y `any`, `editar(u, "edda", "31")` compila. Quieres que el campo sea una clave de `Usuario` y que el valor tenga el tipo de **ese** campo: un genérico restringido a `keyof` y un acceso indexado que los relaciona. Los campos no editables (el `id`) se quitan derivando, no con otra lista:

```ts
type Usuario = { id: number; nombre: string; email: string; edad: number };
type Editable = Exclude<keyof Usuario, "id">;

function editar<K extends Editable>(u: Usuario, campo: K, valor: Usuario[K]): Usuario {
  return { ...u, [campo]: valor };
}

const ana: Usuario = { id: 1, nombre: "Ana", email: "ana@ejemplo.es", edad: 30 };
console.log(editar(ana, "edad", 31).edad); // => 31
editar(ana, "edad", "31"); // error: TS2345
editar(ana, "edda", 31); // error: TS2345
editar(ana, "id", 2); // error: TS2345
```

El *checker* infiere `K = "edad"` del segundo argumento (capítulo 11) y exige que el tercero sea `Usuario["edad"]`. Si `Usuario` se genera desde el OpenAPI del backend, la función se adapta sola.
</details>
