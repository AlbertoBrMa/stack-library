# Objetos, interfaces y clases

Casi todo lo que tipas a diario es un objeto: props, respuestas de una API, configuración. TypeScript te da dos formas de nombrarlos, `interface` y `type`, y la pregunta «¿cuál uso?» tiene una respuesta más concreta que «da igual»: se diferencian en cómo se combinan, en qué pasa cuando chocan dos propiedades y en cuánto trabajo le cuestan al *checker*. Con las clases ocurre algo parecido: una sola declaración crea **dos** tipos, y varias palabras clave (`private`, `implements`, `abstract`) no hacen en ejecución lo que su nombre sugiere.

Vas a ver esas diferencias con el compilador delante y, al final, los decoradores: los estándar y los «experimentales» de Angular y NestJS, y qué hace Node 26 con ellos.

## `interface` y `type`: casi lo mismo

Para describir la forma de un objeto, las dos sirven y el resultado se comporta igual en la asignabilidad, porque el tipado es estructural (capítulo 5): lo que cuenta es la forma, no el nombre.

```ts
interface UsuarioI { id: number; email: string }
type UsuarioT = { id: number; email: string };

const a: UsuarioI = { id: 1, email: "ana@ejemplo.es" };
const b: UsuarioT = a; // misma forma: asignable en los dos sentidos
const c: UsuarioI = b;
console.log(c.email); // => ana@ejemplo.es
```

Las diferencias están en los bordes:

- **`type` nombra cualquier tipo**: uniones (`"get" | "post"`), tuplas, primitivos, tipos condicionales o *mapped types* (capítulos 13 y 14). `interface` solo describe objetos (y funciones o constructores, con firmas de llamada).
- **`interface` se puede reabrir** (*declaration merging*); `type`, no.
- **`extends` y `&` resuelven los conflictos de forma distinta.**
- **El *checker* trata mejor las interfaces** en jerarquías grandes.

## *Declaration merging*: interfaces que se reabren

Si declaras dos veces la misma interfaz en el mismo ámbito, el *checker* las **fusiona**: el binder (capítulo 2) junta las dos declaraciones en un único símbolo, y el tipo tiene los miembros de ambas. Con `type`, la segunda declaración es un error:

```ts
interface Config { url: string }
interface Config { reintentos: number }

const config: Config = { url: "/api", reintentos: 3 };
const incompleta: Config = { url: "/api" }; // error: TS2741

type Alias = { url: string }; // error: TS2300
type Alias = { reintentos: number }; // error: TS2300
console.log(config.reintentos); // => 3
```

Los dos `type Alias` dan *«Duplicate identifier 'Alias'»* (TS2300): tsc marca las dos declaraciones. Si dos interfaces fusionadas declaran la misma propiedad, los tipos deben ser idénticos; si no, es un error.

¿Para qué sirve? Para **ampliar tipos que no son tuyos**. Así se añade un campo a `Window`, a `Request` de Express o a los tipos de un módulo con `declare global` y `declare module` (capítulo 19). Es también un riesgo: una interfaz con un nombre que ya existe en el mismo ámbito no da error, se mezcla. En un módulo (un fichero con `import` o `export`) tus declaraciones son locales y no se mezclan con las globales, que es una razón más para no escribir *scripts* globales.

## `extends` frente a `&`: qué pasa cuando chocan

Una interfaz que **extiende** otra hereda sus miembros, y si redeclara uno, el nuevo tiene que ser **asignable** al heredado. Si no lo es, el error sale en la propia declaración. Una **intersección** no comprueba nada al declararse: combina los dos tipos y, si una propiedad choca, su tipo es la intersección de los dos, que puede quedarse en `never` sin que nadie te avise.

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

interface ConId { id: string }

interface ConIdNumerico extends ConId { id: number } // error: TS2430
type Mezcla = ConId & { id: number };

ok<Igual<Mezcla["id"], never>>();
const m: Mezcla = { id: "1" }; // error: TS2322
```

La interfaz falla en el sitio correcto: *«Interface 'ConIdNumerico' incorrectly extends interface 'ConId'. Types of property 'id' are incompatible.»* La intersección se declara sin quejarse y el problema aparece lejos, cuando intentas crear un valor y descubres que `id` es `string & number`, es decir, `never` (capítulo 8). Si la propiedad que choca es un **discriminante** (literales distintos, como `tipo: "a"` y `tipo: "b"`), el *checker* reduce la intersección entera a `never`.

### Interfaces y rendimiento del *checker*

La wiki de rendimiento del repositorio de TypeScript («Performance», sección «Preferring Interfaces Over Intersections») recomienda `interface … extends` en vez de intersecciones para componer objetos. Una interfaz es un único tipo de objeto «plano» cuyas relaciones se guardan en caché; al comprobar una intersección, el *checker* relaciona la fuente con **cada** componente antes que con el tipo aplanado.

Lo puedes medir con `--extendedDiagnostics`. En mis pruebas, con 300 tipos derivados de una interfaz base de 30 propiedades (`type T = Base & {…} & {…}` frente a `interface T extends Base {…}`), asignando un valor de cada uno a dos destinos:

```text
                          intersecciones   interfaces
TypeScript 6.0 Types            2713          2113
TypeScript 6.0 Assignability
               cache size       1585           685
TypeScript 7.0 Types            2986          2386
```

Las cifras son detalle de implementación (la 7 cuenta los tipos de otra forma y no muestra la caché) y aquí el tiempo es despreciable, pero la tendencia es la de la wiki. El capítulo 16 vuelve sobre cómo medir.

## Firmas de índice y `Record`

Cuando no conoces las claves de antemano (un diccionario de traducciones, un índice por id) usas una **firma de índice**:

```ts
// tsc: --noUncheckedIndexedAccess
interface Traducciones {
  [clave: string]: string;
  idioma: string;
  version: number; // error: TS2411
}

const precios: Record<string, number> = { pan: 1.2 };
const leche = precios["leche"];
console.log(leche === undefined); // => true

const total = precios["pan"] + 1; // error: TS2532
console.log((precios["pan"] ?? 0) + 1); // => 2.2
```

Dos reglas salen del bloque. Primera: todas las propiedades con nombre tienen que ser compatibles con la firma de índice, porque `t["version"]` también es un acceso por clave `string` (*«Property 'version' of type 'number' is not assignable to 'string' index type 'string'.»*). Segunda: `Record<string, number>` es exactamente `{ [clave: string]: number }` (un *mapped type*, capítulo 13), y **sin** `noUncheckedIndexedAccess` el *checker* da `precios["leche"]` por `number`, aunque no exista. La opción, que no está en `strict` (capítulo 3), añade `| undefined` a cada acceso por índice y obliga a comprobarlo (TS2532, *«Object is possibly 'undefined'»*).

`Record` con una unión de literales es otra cosa: `Record<"es" | "en", string>` exige **todas** las claves. Es la forma de garantizar que un mapa de traducciones no se olvida de ningún idioma.

`readonly` funciona igual en interfaces y en alias, y es **superficial**: `readonly usuario: Usuario` impide reasignar `usuario`, pero no `usuario.email`. Además, un objeto `readonly` se puede asignar a un tipo mutable sin error (capítulo 5); es una ayuda para quien escribe, no una garantía.

## Una clase, dos tipos

Una declaración `class` crea **dos cosas** con el mismo nombre: un **valor** (la función constructora, *JavaScript por dentro*, capítulo 8) y un **tipo** (el de las instancias). El tipo del valor no es `Punto`, sino `typeof Punto`: la firma de construcción más los miembros estáticos.

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

class Punto {
  static origen = new Punto(0, 0);
  x: number;
  y: number;
  constructor(x: number, y: number) { this.x = x; this.y = y; }
}

ok<Igual<InstanceType<typeof Punto>, Punto>>();
ok<Igual<ConstructorParameters<typeof Punto>, [x: number, y: number]>>();

const literal: Punto = { x: 1, y: 2 };          // estructural: vale un literal
const clase: typeof Punto = Punto;
const instancia: typeof Punto = new Punto(1, 2); // error: TS2739

function crear<T>(Clase: new (x: number, y: number) => T): T {
  return new Clase(3, 4);
}
console.log(crear(Punto).x, literal instanceof Punto, clase.origen.y); // => 3 false 0
```

Tres consecuencias. El tipo `Punto` describe solo la **forma de la instancia**: un literal con `x` e `y` es un `Punto` para el *checker*, aunque `instanceof` diga lo contrario en ejecución (el tipo no sabe nada del prototipo). Para pasar «la clase» como argumento, el tipo es `typeof Punto` o una firma `new (…) => T`, como en `crear`. Y las utilidades `InstanceType` y `ConstructorParameters` (capítulo 17) trabajan sobre ese tipo del constructor.

## `implements` no cambia el tipo

`implements` le pide al *checker* que compruebe que la clase cumple una interfaz. Solo eso: **no** añade miembros, no cambia el tipo de la clase y no tipa sus métodos.

```ts
interface Repositorio {
  buscar(id: number): string | undefined;
  guardar(valor: string): void;
}

class EnMemoria implements Repositorio { // error: TS2420
  buscar(id) { // error: TS7006
    return undefined;
  }
}

class Bien implements Repositorio {
  #datos = new Map<number, string>();
  buscar(id: number) { return this.#datos.get(id); }
  guardar(valor: string) { this.#datos.set(this.#datos.size, valor); }
}
const r = new Bien();
r.guardar("hola");
console.log(r.buscar(0)); // => hola
```

Dos errores que sorprenden. El primero es el esperado: falta `guardar` (*«Class 'EnMemoria' incorrectly implements interface 'Repositorio'»*). El segundo, `buscar(id)`, es la clave: aunque la interfaz diga que `id` es `number`, el parámetro **no** recibe tipado contextual de la interfaz, así que es `any` implícito (TS7006). Es una decisión de diseño documentada en el manual («Cautions»): `implements` comprueba después, no informa antes. Por eso tienes que anotar los parámetros de cada método aunque la interfaz ya los diga.

## `private` frente a `#privado`

TypeScript tiene `private` desde mucho antes de que JavaScript tuviera campos privados `#` (ES2022). Se parecen en el editor, pero son cosas distintas:

```ts
class Cuenta {
  private saldo = 100;
  #pin = 1234;
  verPin() { return this.#pin; }
}

const c = new Cuenta();
c.saldo; // error: TS2341
console.log(c["saldo"], JSON.stringify(c), Object.keys(c)); // => 100 {"saldo":100} [ 'saldo' ]
console.log(c.verPin(), "pin" in c); // => 1234 false
```

`private` es **solo para el *checker***: se borra, y en ejecución `saldo` es una propiedad normal que sale en `JSON.stringify` y en `Object.keys`. El propio *checker* deja pasar el acceso con corchetes, `c["saldo"]`, una escotilla de escape intencionada (útil en tests). `#pin` es **privacidad real** del motor (*JavaScript por dentro*, capítulo 8): no se ve desde fuera, ni por corchetes, ni al serializar.

En el sistema de tipos, en cambio, los dos hacen que la clase se comporte de forma **nominal**: dos clases con un miembro privado del mismo nombre no son asignables entre sí, porque el miembro tiene que venir de la **misma declaración** (capítulo 5). Si quieres privacidad, usa `#`.

## `protected`, `abstract` y `override`

`protected` permite el acceso desde la clase y sus subclases, no desde fuera. `abstract` marca una clase que no se puede instanciar y métodos que las subclases deben implementar. `override` declara que un método sobrescribe uno de la base. Los tres se borran sin dejar rastro, así que Node los ejecuta sin problema:

```ts
// tsc: --noImplicitOverride
// solo-tipos
abstract class Forma {
  protected abstract nombre: string;
  abstract area(): number;
  describir() { return `${this.nombre}: ${this.area().toFixed(1)}`; }
}

class Circulo extends Forma {
  protected nombre = "círculo";
  constructor(private readonly r: number) { super(); } // error: TS1294
  override area() { return Math.PI * this.r ** 2; }
  describir() { return `⭕ ${super.describir()}`; } // error: TS4114
  override perimetro() { return 2 * Math.PI * this.r; } // error: TS4113
}

const f = new Forma(); // error: TS2511
console.log(new Circulo(1).nombre); // error: TS2445
```

```ts
// tsc: --noImplicitOverride
abstract class Forma {
  protected abstract nombre: string;
  abstract area(): number;
  describir() { return `${this.nombre}: ${this.area().toFixed(1)}`; }
}

class Circulo extends Forma {
  protected nombre = "círculo";
  readonly r: number;
  constructor(r: number) { super(); this.r = r; }
  override area() { return Math.PI * this.r ** 2; }
  override describir() { return `(${super.describir()})`; }
}
console.log(new Circulo(1).describir()); // => (círculo: 3.1)
```

El primer bloque reúne los errores típicos. `new Forma()` da *«Cannot create an instance of an abstract class»* (TS2511) y leer `nombre` desde fuera, *«Property 'nombre' is protected and only accessible within class 'Circulo' and its subclasses»* (TS2445). Con `noImplicitOverride` (fuera de `strict`, recomendable), sobrescribir sin `override` es un error (TS4114) y poner `override` en algo que no existe en la base, también (TS4113): si alguien renombra el método de la base, te enteras. El segundo bloque es la versión correcta, y se ejecuta.

## *Parameter properties*: la sintaxis que no se borra

En el primer bloque había un error más, TS1294, en `constructor(private readonly r: number)`. Es una ***parameter property***: un atajo que declara el campo y lo asigna en una sola línea. El problema es que **no se puede borrar**: para ejecutarlo hay que **generar** código (`this.r = r;`), y eso es exactamente lo que `--erasableSyntaxOnly` prohíbe (*«This syntax is not allowed when 'erasableSyntaxOnly' is enabled.»*). Node 26, que solo borra tipos (capítulo 4), se niega a ejecutarlo:

```ts
// tsc: --erasableSyntaxOnly false
// solo-tipos
class Servicio {
  constructor(private readonly url: string) {}
  ruta(p: string) { return this.url + p; }
}
console.log(new Servicio("/api").ruta("/users"));
```

```text
SyntaxError [ERR_UNSUPPORTED_TYPESCRIPT_SYNTAX]: TypeScript parameter property is not supported in strip-only mode
```

Con tsc, esbuild o SWC, que transforman el código, funciona; lo mismo pasa con `enum` y `namespace` (capítulo 4). En Angular y NestJS son la forma habitual de inyectar dependencias; en código que ejecute Node directamente, escribe el campo y la asignación.

## `strictPropertyInitialization` y el `!`

Con `strict`, cada campo de una clase tiene que inicializarse en su declaración o en el constructor, o el *checker* protesta. Si sabes que se inicializa de otra forma (un método `iniciar()`, un *framework*), puedes usar la **aserción de asignación definitiva**, `campo!: Tipo`. Pero ojo: el `!` solo calla al *checker*, y el campo **sigue existiendo** en el JavaScript. Desde ES2022, un campo declarado se crea con `[[Define]]` después de `super()` (*JavaScript por dentro*, capítulo 8), con valor `undefined` si no tiene inicializador. Si la base ya lo había asignado, lo pisa:

```ts
class Componente {
  constructor() { this.iniciar(); }
  iniciar() {}
}

class ConBang extends Componente {
  valor!: number;
  override iniciar() { this.valor = 10; }
}

class ConDeclare extends Componente {
  declare valor: number;
  override iniciar() { this.valor = 10; }
}

class SinNada {
  valor: number; // error: TS2564
}

console.log(new ConBang().valor, new ConDeclare().valor); // => undefined 10
```

`ConBang` pierde el valor: `iniciar()` lo asigna dentro del constructor de la base, y después el campo `valor;` de la subclase lo redefine a `undefined`. `declare valor: number` no emite ningún campo (es solo un tipo), así que el valor sobrevive. El error de `SinNada` es *«Property 'valor' has no initializer and is not definitely assigned in the constructor.»* (TS2564). Este comportamiento depende de `useDefineForClassFields`, que vale `true` cuando el `target` es ES2022 o posterior; con *type stripping* siempre es así, porque Node ejecuta los campos tal como están.

## Decoradores: los estándar y los «experimentales»

Un **decorador** es una función que recibe un elemento de una clase (un método, un campo, la clase entera) y puede sustituirlo o registrarlo. Hay **dos sistemas incompatibles**:

- **Los estándar** (propuesta del TC39), que TypeScript implementa desde la 5.0. Un decorador de método recibe `(valor, contexto)`, donde `contexto` es un `ClassMethodDecoratorContext` con `name`, `kind`, `addInitializer`…
- **Los «experimentales»**, con `--experimentalDecorators`: el diseño antiguo, de 2015, que reciben `(objetivo, clave, descriptor)`. Son los de Angular, NestJS y TypeORM, junto con `--emitDecoratorMetadata`, que emite los tipos de los parámetros para la inyección de dependencias. Siguen funcionando en TypeScript 6 y 7, sin aviso de deprecación en mis pruebas.

Un decorador estándar se tipa así:

```ts
// solo-tipos
function medir<This, Args extends unknown[], R>(
  metodo: (this: This, ...args: Args) => R,
  contexto: ClassMethodDecoratorContext<This, (this: This, ...args: Args) => R>,
) {
  return function (this: This, ...args: Args): R {
    const inicio = performance.now();
    try {
      return metodo.call(this, ...args);
    } finally {
      console.log(`${String(contexto.name)}: ${(performance.now() - inicio).toFixed(1)} ms`);
    }
  };
}

class Informe {
  @medir
  generar(filas: number) { return "x".repeat(filas); }
}
new Informe().generar(3);
```

¿Por qué `// solo-tipos`? Porque los decoradores **son sintaxis de JavaScript**, no de TypeScript: no hay nada que borrar, y `--erasableSyntaxOnly` no se queja. Pero el motor tiene que entenderlos, y **V8 14.6, el de Node 26, no los implementa**: `@medir` es un `SyntaxError` (*«Invalid or unexpected token»*), en Node 26 y en Node 24, y en mis pruebas también con la opción experimental de V8 `--js-decorators`. En noviembre de 2026, la tabla de propuestas del TC39 coloca los decoradores en la fase 2.7.

Así que, hoy, los decoradores **necesitan una transformación**. tsc la hace según el `target`: con `--target esnext` deja `@medir` tal cual (supone que el motor lo entiende), y con `--target es2025` o anterior lo convierte en llamadas a dos funciones auxiliares, `__esDecorate` y `__runInitializers`. Lo comprobé con las dos versiones de tsc y el JavaScript generado es idéntico. Esbuild, SWC y Babel tienen sus propias transformaciones.

Lo que sí puedes ejecutar es la idea: un decorador estándar es una función normal, y lo que hace la sintaxis `@` es llamarla con el método y un contexto y sustituir el método por lo que devuelva. A mano:

```ts
const registro: string[] = [];

function registrar<A extends unknown[], R>(metodo: (...args: A) => R, contexto: { name: string }) {
  return (...args: A): R => {
    registro.push(`${contexto.name}(${args.join(", ")})`);
    return metodo(...args);
  };
}

const sumar = (a: number, b: number) => a + b;
const sumarRegistrado = registrar(sumar, { name: "sumar" });
console.log(sumarRegistrado(2, 3), registro); // => 5 [ 'sumar(2, 3)' ]
```

Es el patrón de los decoradores de Python (*Python por dentro*, capítulo 11), con una diferencia: allí `@` lo ejecuta el intérprete; en JavaScript, todavía no.

## Resumen

- `interface` y `type` describen objetos igual de bien. `type` nombra cualquier tipo; `interface` se puede reabrir (*declaration merging*), lo que sirve para ampliar tipos ajenos.
- `extends` comprueba los conflictos al declarar (TS2430); `&` los convierte en silencio en `never`. Para componer objetos, la wiki de rendimiento recomienda interfaces: menos tipos y mejor uso de las cachés del *checker*.
- Las propiedades con nombre deben encajar en la firma de índice. `Record<string, T>` es una firma de índice; sin `noUncheckedIndexedAccess`, leer una clave que no existe da `T`.
- Una clase crea un valor y dos tipos: `Punto` (la instancia, estructural) y `typeof Punto` (el constructor y los estáticos).
- `implements` solo comprueba: no tipa los parámetros de los métodos.
- `private` es del *checker* (se ve en ejecución y se salta con corchetes); `#privado` es del motor.
- `abstract`, `protected` y `override` se borran. `noImplicitOverride` detecta métodos que sobrescriben sin querer.
- Las *parameter properties* no se pueden borrar: `erasableSyntaxOnly` las rechaza y Node no las ejecuta.
- `campo!` calla al *checker*, pero el campo existe y puede pisar valores asignados por la base; `declare campo` no emite nada.
- Los decoradores son sintaxis de JavaScript que Node 26 no entiende: necesitan que tsc (con `target` ES2025 o anterior), esbuild o SWC los transformen.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué <code>type A = { id: string } & { id: number }</code> compila, y <code>interface B extends X { id: number }</code> (con <code>X</code> que tiene <code>id: string</code>) no?</summary>

Porque son operaciones distintas. Una intersección es una operación de conjuntos (capítulo 8): los valores que son a la vez de los dos tipos. Que no haya ninguno no es un error de la declaración; simplemente la propiedad `id` queda como `string & number`, que es `never`, y el problema sale cuando intentas crear un valor. `extends`, en cambio, es una relación de herencia con una regla: lo que redeclares tiene que ser asignable a lo heredado, porque un `B` debe poder usarse donde se pide un `X`. El *checker* lo comprueba al declarar la interfaz (TS2430). Por eso las interfaces dan errores más tempranos y más claros.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe una clase <code>Cache</code> con un <code>Map</code> privado de verdad, un método <code>obtener(clave, crear)</code> que guarde el resultado, y comprueba que el <code>Map</code> no se ve al serializar.</summary>

```ts
class Cache<V> {
  #datos = new Map<string, V>();
  obtener(clave: string, crear: () => V): V {
    if (!this.#datos.has(clave)) this.#datos.set(clave, crear());
    return this.#datos.get(clave) as V;
  }
  get tamano() { return this.#datos.size; }
}

const cache = new Cache<number>();
let llamadas = 0;
cache.obtener("a", () => ++llamadas);
cache.obtener("a", () => ++llamadas);
console.log(llamadas, cache.tamano, JSON.stringify(cache)); // => 1 1 {}
```

`#datos` no sale en `JSON.stringify` ni se lee desde fuera; con `private datos` aparecería como `{"datos":{}}`. El `as V` hace falta porque `Map.get` devuelve `V | undefined` y el *checker* no relaciona el `has` con el `get` (son dos llamadas independientes).
</details>

<details class="ej" markdown="1">
<summary>3. Migras un servicio de NestJS a ejecutarse con <code>node --watch src/main.ts</code>, sin compilar. Usa <code>@Injectable()</code> y <code>constructor(private readonly repo: UsuariosRepo) {}</code>. ¿Qué va a fallar y por qué?</summary>

Fallan dos cosas, por razones distintas:

1. **Las *parameter properties*** (`private readonly repo`): no son borrables. Node da `ERR_UNSUPPORTED_TYPESCRIPT_SYNTAX`, y con `erasableSyntaxOnly` en el `tsconfig` el editor ya te lo habría marcado (TS1294).
2. **Los decoradores** (`@Injectable()`): son sintaxis de JavaScript que V8 no entiende aún, así que Node da un `SyntaxError` al leer el fichero. Además, NestJS usa los decoradores **experimentales** con `emitDecoratorMetadata`: necesita que el compilador **emita** los tipos de los parámetros del constructor como metadatos, y el *type stripping* no emite nada; borra.

Un proyecto así necesita un paso de compilación (tsc, o SWC con soporte de metadatos); con el *type stripping* de Node no puede funcionar.
</details>
