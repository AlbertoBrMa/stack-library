# Los límites del *checker*

En los capítulos 13 a 15 has visto que el sistema de tipos es, en la práctica, un lenguaje de programación: condicionales, recursión, *pattern matching* sobre cadenas, bucles sobre claves. Es Turing completo, así que se pueden escribir tipos cuya evaluación no termina. Pero el compilador tiene que terminar siempre, y deprisa: el editor le pide tipos cada vez que pulsas una tecla (capítulo 2).

La solución es pragmática: **contadores con límites fijos** repartidos por el *checker*. Cuando uno se supera, el compilador abandona el cálculo y te da uno de los mensajes más temidos: «Type instantiation is excessively deep and possibly infinite» (TS2589) o «Expression produces a union type that is too complex to represent» (TS2590). Vas a ver de dónde salen esos números en el código de la 6 y de la 7, a provocar los errores a propósito, a medir el coste de tus tipos con `--extendedDiagnostics` y `--generateTrace`, y a arreglar los patrones caros. Usaremos el ayudante `Igual` del capítulo 6.

## Tipos recursivos: lo que sí funciona

Primero, lo normal: un tipo puede referirse a sí mismo para describir datos recursivos, como árboles o el propio JSON.

```ts
type Json = string | number | boolean | null | Json[] | { [clave: string]: Json };

interface Categoria {
  nombre: string;
  hijas: Categoria[];
}

const respuesta: Json = { usuarios: [{ id: 1, tags: ["a"] }], total: 1 };
const fecha: Json = { creado: new Date() }; // error: TS2322

const raiz: Categoria = { nombre: "Libros", hijas: [{ nombre: "Técnicos", hijas: [] }] };

function contar(c: Categoria): number {
  return 1 + c.hijas.reduce((n, h) => n + contar(h), 0);
}
console.log(contar(raiz)); // => 2

type Bucle = Bucle; // error: TS2456
```

`Json` se menciona a sí mismo dentro de un array y de un objeto. Funciona porque el *checker* **no expande** esas referencias al declarar el alias, sino cuando necesita mirar dentro (desde la 3.7, las referencias recursivas dentro de arrays, tuplas y objetos se aplazan): describe un árbol infinito sin construirlo. Y `Date` no es JSON: le falta la firma de índice del objeto.

Lo que no puede existir es una recursión que no pase por ninguna estructura: `type Bucle = Bucle` no describe nada («Type alias 'Bucle' circularly references itself», TS2456). Es el caso fácil, un ciclo que se ve sin calcular. Los difíciles solo se descubren calculando, y ahí entran los límites.

## TS2589: profundidad y número de instanciaciones

**Instanciar** un tipo es sustituir sus parámetros por argumentos concretos: `Rutas<Config>` instancia `Rutas` con `T = Config`, lo que a su vez instancia el *mapped type*, la plantilla de cada clave, el `Rutas<T[K]>` de dentro… Todo pasa por una función del *checker*, `instantiateType`, que en el código fuente de la 6 (`src/compiler/checker.ts`, etiqueta `v6.0.3`) empieza así:

```typescript
if (instantiationDepth === 100 || instantiationCount >= 5000000) {
  // We have reached 100 recursive type instantiations, or 5M type instantiations caused by the same statement
  // or expression. There is a very high likelyhood we're dealing with a combination of infinite generic types
  // that perpetually generate new type identities, so we stop the recursion here by yielding the error type.
  tracing?.instant(tracing.Phase.CheckTypes, "instantiateType_DepthLimit", { typeId: type.id, instantiationDepth, instantiationCount });
  error(currentNode, Diagnostics.Type_instantiation_is_excessively_deep_and_possibly_infinite);
  return errorType;
}
```

Y en la 7 (`internal/checker/checker.go`, función `instantiateTypeWithAlias`), traducido a Go con los mismos números y el mismo comentario:

```text
if c.instantiationDepth == 100 || c.instantiationCount >= 5_000_000 {
    // We have reached 100 recursive type instantiations, or 5M type instantiations caused by the same statement
    // or expression. ...
    c.error(c.currentNode, diagnostics.Type_instantiation_is_excessively_deep_and_possibly_infinite)
    return c.errorType
}
```

Hay, por tanto, **dos límites** detrás del mismo mensaje:

- **Profundidad: 100** instanciaciones anidadas (una que, para completarse, necesita otra, que necesita otra…).
- **Cantidad: 5 millones** de instanciaciones en total **por sentencia o expresión**. El contador se pone a cero al empezar a comprobar cada sentencia (`checkSourceElement`), cada expresión (`checkExpression`) y cada nodo aplazado, en las dos versiones.

Los dos números son **detalle de implementación**: no aparecen en el manual, han cambiado en el pasado y pueden cambiar en el futuro. Pero hoy coinciden en la 6.0.3 y en la 7.0.2, y por tanto el mismo código falla igual en las dos. Provoquemos el primero con una recursión que no es «de cola» (enseguida verás qué significa):

```ts
type Equis<N extends number, A extends unknown[] = []> =
  A["length"] extends N ? "" : `x${Equis<N, [...A, unknown]>}`;

type Cuarenta = Equis<40>;
type CuarentaYSiete = Equis<47>;
type CuarentaYOcho = Equis<48>; // error: TS2589

const x: Cuarenta = "xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx";
console.log(x.length); // => 40
```

`Equis<N>` construye `N` equis usando una tupla `A` como contador (su `length` es un literal numérico que crece). Con 47 funciona; con 48, TS2589. ¿Por qué no 100? Porque el límite cuenta instanciaciones **anidadas** dentro del *checker*, no niveles de tu tipo: cada paso instancia el condicional y, dentro, la plantilla que instancia el siguiente `Equis`, unos dos niveles internos por cada nivel tuyo. No tiene sentido memorizar «mi tipo admite N niveles»: depende de cómo esté escrito.

El segundo límite, el de los 5 millones, aparece con tipos que no son profundos sino **anchos**. Con el `Rutas<T>` del capítulo 15 aplicado a una configuración generada con 6 niveles y 9 claves por nivel (531.441 hojas, un fichero de 9 MB), las dos versiones fallan en la línea del alias, y `--extendedDiagnostics` (ahora lo verás) cuenta las instanciaciones justo al pasar del límite:

```text
todas.ts(4,17): error TS2589: Type instantiation is excessively deep and possibly infinite.
Types:           1848804
Instantiations:  5001483
Check time:       4.460s
```

Es la salida de la 7.0.2; la 6.0.3 da el mismo error, en la misma posición, con 5.001.076 instanciaciones. El mensaje dice «excessively deep», pero aquí nada era profundo: era **mucho**.

## La recursión de cola en tipos condicionales

`Equis` se queda corta a los pocos niveles. Desde la 4.5, el *checker* optimiza un caso concreto: cuando la llamada recursiva de un condicional es **directamente** el resultado de una rama (sin envolverla en una plantilla, una tupla u otro tipo), no la anida, sino que vuelve al principio con los argumentos nuevos, como la recursión de cola de un compilador. En `getConditionalType` es un bucle con un contador: `for { if tailCount == 1000 { … } }` en la 7 y `while (true) { if (tailCount === 1000) { … } }` en la 6, con el mismo mensaje. `tailCount` sube cada vez que una rama devuelve otra instancia de un alias condicional (`getTailRecursionRoot` en la 7, `canTailRecurse` en la 6), y el límite es **1.000**.

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

type Repetir<S, N extends number, A extends S[] = []> =
  A["length"] extends N ? A : Repetir<S, N, [...A, S]>;

ok<Igual<Repetir<"x", 999>["length"], 999>>();
type Mil = Repetir<"x", 1000>; // error: TS2589

type EquisCola<N extends number, A extends unknown[] = [], Acc extends string = ""> =
  A["length"] extends N ? Acc : EquisCola<N, [...A, unknown], `${Acc}x`>;
type Cien = EquisCola<100>;
ok<Igual<Cien extends `${string}x` ? true : false, true>>();

type Infinito<T> = T extends string ? Infinito<T> : never;
type I = Infinito<"a">; // error: TS2589
```

`Repetir` llega a 999 y falla en 1.000: es el contador de la cola. `EquisCola` es `Equis` reescrita con un **acumulador** (`Acc`) que lleva la cadena construida: la rama falsa ya es la llamada a sí misma, y llega a 100 sin problema. Es la transformación que harías en un lenguaje funcional para no desbordar la pila. Y `Infinito` deja de ser un cuelgue: tras mil vueltas, TS2589.

La analogía con la ejecución es directa: CPython corta la recursión con `sys.getrecursionlimit()`, 1.000 por defecto (capítulo 6 de *Python por dentro*), y V8 por tamaño de pila. Nadie evita que escribas una recursión infinita; se detiene con un error en vez de colgarse.

## TS2590: uniones demasiado grandes

El otro error de límite trata del **tamaño** de las uniones. Hay dos sitios que lo emiten, los dos con la misma estructura en la 6 y en la 7:

- **`checkCrossProductUnion`**, antes de construir un producto cartesiano (plantillas con uniones dentro, capítulo 15; tuplas con uniones en sus posiciones variádicas; el *spread* de objetos con uniones): si el producto de los tamaños es **100.000 o más**, error. En la 6, `if (size >= 100000)`; en la 7, `if size >= 100_000`.
- **`removeSubtypes`**, al simplificar una unión quitando los miembros que son subtipos de otros (lo que hace, por ejemplo, el mejor tipo común de un array literal, capítulo 6): es una comparación de cada miembro con todos los demás, cuadrática. Cuando lleva 100.000 comparaciones, estima cuántas le faltan y, si el total previsto pasa de **un millón**, se rinde con TS2590.

```ts
type D = "0" | "1" | "2" | "3" | "4" | "5" | "6" | "7" | "8" | "9";
type Cuatro = `${D}${D}${D}${D}`;
type Cinco = `${D}${D}${D}${D}${D}`; // error: TS2590

type L = "a" | "b" | "c" | "d" | "e" | "f" | "g" | "h" | "i" | "j" | "k" | "l" | "m" | "n" | "o" | "p";
type CasiCienMil = `${L}${L}${L}${L}`;

const codigo: Cuatro = "0042";
console.log(codigo); // => 0042
```

`Cuatro` tiene 10.000 miembros; `CasiCienMil`, 16⁴ = 65.536, y todavía pasa; `Cinco` serían 100.000 y no se construye. Fíjate en que el límite es sobre el **producto** que se va a construir, no sobre el resultado: el *checker* se niega antes de empezar, porque construir el tipo ya sería el problema (cada miembro es un objeto en memoria).

Cerca de estos hay un tercer mensaje que verás alguna vez: «Excessive stack depth comparing types 'X' and 'Y'» (TS2321). Sale de la relación de asignabilidad (`recursiveTypeRelatedTo` en la 6; `relater.go` en la 7) cuando la pila de comparaciones anidadas llega a **100** niveles. Antes de eso actúa otra heurística, `isDeeplyNestedType`: si en la pila aparecen **tres** tipos con la misma «identidad de recursión» (instancias del mismo alias o interfaz genéricos), el *checker* supone que está ante una expansión infinita y da la comparación por buena provisionalmente (un resultado «quizá»). Es la razón por la que dos tipos recursivos muy profundos a veces se consideran compatibles sin mirar hasta el fondo.

## Medir: `--extendedDiagnostics`

Cuando el compilador o el editor van lentos, lo primero es **medir**. La opción `--extendedDiagnostics` (y su versión corta `--diagnostics`) imprime al terminar un resumen del trabajo hecho. Con la configuración de 6 niveles y 6 claves (46.656 hojas, `Rutas` aplicado una vez), la 7.0.2 da:

```text
Files:               88
Lines:            14003
Identifiers:      11810
Symbols:         195162
Types:           198736
Instantiations:  608000
Memory used:    101812K
Memory allocs:  1803374
Parse time:      0.020s
Bind time:       0.010s
Check time:      0.374s
Emit time:       0.000s
Total time:      0.405s
```

Y la 6.0.3, con el mismo fichero (recorto las líneas a cero):

```text
Files:                          88
Lines of Library:            13984
Lines of TypeScript:             6
Identifiers:                 11810
Symbols:                    194473
Types:                      198348
Instantiations:             607593
Memory used:               171648K
Assignability cache size:     9402
Parse time:                  0.09s
Program time:               0.11s
Bind time:                   0.08s
Check time:                  0.62s
Total time:                  0.81s
```

Cómo leerlo:

- **`Types`** cuenta los tipos distintos que ha creado el *checker* (cada literal de la unión de rutas, cada objeto, cada instancia) e **`Instantiations`**, las instanciaciones. Son los números que mejor miden el coste de tus tipos, y son casi iguales en las dos versiones. Si un cambio baja `Instantiations` de 600.000 a 4.000, has ganado aunque el tiempo aún no lo note.
- **`Check time`** suele dominar. Los tiempos varían entre ejecuciones y máquinas: compara siempre en la misma.
- La 7 imprime **menos campos** (sin los tamaños de las cachés de relaciones ni el desglose de líneas, y con `Memory allocs`); en mis pruebas, sus `--diagnostics` y `--extendedDiagnostics` dan lo mismo.
- **`Files: 88`** con un solo fichero tuyo: son los `lib.*.d.ts` de `--lib esnext`. `--explainFiles` dice por qué está cada fichero.

La 7 tarda aquí la mitad que la 6 y usa menos memoria, pero no esperes aquí el «10 veces más rápido» con el que Microsoft anunció el proyecto (*A 10x Faster TypeScript*, marzo de 2025): con un solo fichero solo trabaja un *checker*, y la ganancia del paralelismo (capítulo 2) aparece con muchos ficheros. Lo que la 7 no cambia es la **cantidad** de trabajo: un tipo que genera 600.000 instanciaciones las genera en las dos.

## Medir: `--generateTrace`

`--extendedDiagnostics` dice cuánto, pero no **dónde**. Para eso está `--generateTrace <directorio>`, que existe en las dos versiones y escribe una traza de eventos en el formato de Chrome (el de `chrome://tracing`, que también abre ui.perfetto.dev):

```bash
npx tsc --noEmit --generateTrace traza
```

Lo que aparece en el directorio cambia entre versiones. La 6 escribe `trace.json` (los eventos) y `types.json` (la descripción de cada tipo creado, con su `id`). La 7 escribe `trace.json`, **un `types_N.json` por cada *checker*** (cuatro por defecto: `types_0.json` … `types_3.json`, porque cada *checker* numera sus tipos por separado) y un `legend.json` que dice qué fichero de tipos corresponde a cada `checkerId`. En ambos, los eventos con duración (`"ph":"X"`) se anidan por fases (`createProgram`, `bindSourceFile`, `checkSourceFile`, `checkVariableDeclaration`, `checkExpression`…) y llevan la posición en el fichero, así que puedes ir del evento lento a la línea de código. No aparece cada nodo: en la 6, el código de trazas solo escribe un evento si cruza una marca de muestreo de 10 ms, así que los nodos lentos siempre salen y los rápidos casi nunca (en mis trazas de la 7 pasa lo mismo).

Además, los límites que has visto dejan una marca instantánea (`"ph":"I"`) en la traza. Con `Equis<48>`, la 7 escribe:

```text
{"pid":1,"tid":5,"ph":"I","cat":"checkTypes","ts":14715.624,"name":"instantiateType_DepthLimit","s":"g","args":{"checkerId":3,"instantiationCount":1609,"instantiationDepth":100,"typeId":1690}}
```

Y la 6:

```text
{"pid":1,"tid":1,"ph":"I","cat":"checkTypes","ts":154205.337,"name":"instantiateType_DepthLimit","s":"g","args":{"typeId":1690,"instantiationDepth":100,"instantiationCount":1609}}
```

Los dos dicen lo mismo: profundidad 100, 1.609 instanciaciones en esa sentencia, y el `typeId` del tipo que se estaba instanciando, que buscas en `types.json` (o en el `types_3.json` del *checker* 3, en la 7) para saber cuál era. Hay marcas equivalentes para TS2590 (`checkCrossProductUnion_DepthLimit`, `removeSubtypes_DepthLimit`). Ojo: el límite de la recursión de cola (`tailCount`) no deja marca en ninguna de las dos versiones; solo el error.

Para trazas grandes, el equipo de TypeScript publica en npm el paquete `@typescript/analyze-trace`, que resume los puntos calientes de una traza de la 6. No lo he comprobado con las trazas de la 7, que tienen otra estructura de ficheros.

## Patrones caros y cómo arreglarlos

La página «Performance» de la wiki del repositorio de TypeScript (microsoft/TypeScript) recoge las recomendaciones del propio equipo. Con lo que ya sabes del *checker*, cada una tiene una explicación.

**Corta la recursión.** Un tipo recursivo sin tope trabaja en proporción al tamaño de la entrada, y la entrada la decide quien lo usa. Un contador con una tupla limita la profundidad:

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

type Rutas<T, Prof extends unknown[] = []> = Prof["length"] extends 3
  ? never
  : T extends object
    ? { [K in keyof T & string]: K | `${K}.${Rutas<T[K], [...Prof, unknown]>}` }[keyof T & string]
    : never;

const config = { a: { b: { c: { d: 1 } } }, x: 2 };
ok<Igual<Rutas<typeof config>, "a" | "a.b" | "a.b.c" | "x">>();

const ruta: Rutas<typeof config> = "a.b.c";
console.log(ruta.split(".").length); // => 3
```

Con la configuración de 46.656 hojas, esta versión limitada a 3 niveles baja de **608.000 a 4.391 instanciaciones** en la 7 (de 607.593 a 4.076 en la 6). El número de tipos sigue alto porque el propio objeto de configuración tiene decenas de miles de propiedades: el coste que queda ya no es de tus tipos.

**Prefiere `interface … extends` a las intersecciones.** Una interfaz es un tipo con nombre cuyas propiedades se calculan una vez y se cachean, igual que las relaciones con otras interfaces. Una intersección `A & B & C` mezcla las propiedades cada vez que se construye. Además, `extends` detecta los conflictos al declarar (capítulo 10) y `&` los convierte en `never` en silencio.

**Anota los tipos de retorno** de las funciones exportadas. Sin anotación, el *checker* infiere el retorno comprobando el cuerpo, y la declaración emitida puede ser un tipo enorme y anónimo; con ella, el retorno es un dato. Es la condición de `isolatedDeclarations` (capítulos 6 y 23).

**Pon nombre a los tipos complejos.** Un alias con nombre (`type RutaConfig = Rutas<Config>`) se instancia una vez y se reutiliza desde la caché; el mismo tipo escrito en línea en cada firma se vuelve a construir en cada sitio. Por la misma razón, un genérico como `get<T, P extends Rutas<T>>` es más caro que una función sobre un `RutaConfig` ya calculado.

**Evita uniones enormes de objetos.** Comparar con una unión de N objetos es, en el peor caso, N comparaciones por cada asignación, y simplificarla es cuadrático (`removeSubtypes`). Si tienes cientos de variantes, una unión discriminada con un campo literal permite al *checker* ir directo al miembro correcto (en la 6 y la 7, `getKeyPropertyName` busca, en uniones de 10 o más objetos, una propiedad con tipos literales que sirva de índice), y un tipo base común evita la comparación miembro a miembro.

Y si un tipo «inteligente» hace que el editor tarde en autocompletar, lo paga todo el equipo en cada tecla: a veces el mejor arreglo es un tipo más simple y una validación en ejecución (capítulo 20).

## Resumen

- Los tipos recursivos que pasan por arrays, tuplas u objetos (`Json`, árboles) son normales: el *checker* los resuelve de forma perezosa. Un alias que solo se refiere a sí mismo es TS2456.
- **TS2589** tiene dos causas en `instantiateType`: **100** instanciaciones anidadas o **5 millones** en una sola sentencia o expresión. Los números coinciden en la 6 y en la 7; son detalle de implementación.
- La profundidad cuenta instanciaciones internas, no niveles de tu tipo (`Equis<47>` pasa, `Equis<48>` no).
- La **recursión de cola** en condicionales (4.5) evita la profundidad y llega a **1.000** iteraciones (`tailCount`). Un acumulador convierte una recursión normal en una de cola.
- **TS2590** salta antes de construir un producto cartesiano de **100.000** o más miembros o cuando simplificar una unión requeriría más de **un millón** de comparaciones.
- **`--extendedDiagnostics`** da `Types`, `Instantiations`, memoria y tiempos (la 7 imprime menos campos); **`--generateTrace`** da una traza de Chrome con eventos por nodo y marcas `*_DepthLimit` (la 7 escribe un `types_N.json` por *checker* y un `legend.json`).
- Arreglos: cortar la recursión, `interface extends` en vez de `&`, anotar retornos, nombrar tipos complejos y evitar uniones enormes. La 7 hace el mismo trabajo más deprisa, pero no menos trabajo.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un compañero dice: «TS2589 significa que mi tipo es recursivo infinito». ¿Es cierto?</summary>

No necesariamente. El mensaje sale de dos límites distintos en `instantiateType`: la **profundidad** (100 instanciaciones anidadas) y la **cantidad** (5 millones por sentencia o expresión), además del límite de 1.000 iteraciones de la recursión de cola. Un tipo perfectamente finito puede superar cualquiera de ellos: `Equis<48>` termina en 48 pasos pero anida más de 100 instanciaciones, y el `Rutas` sobre una configuración de 531.441 hojas no es profundo, sino ancho.

El «possibly infinite» del mensaje describe lo que el *checker* no puede saber: corta porque no tiene forma de distinguir un tipo muy grande de uno infinito. La pregunta útil no es «¿es infinito?» sino «¿cuánto trabajo genera y por qué?», y para eso están `--extendedDiagnostics` (cuánto) y `--generateTrace` (la marca `instantiateType_DepthLimit` con el `typeId`).
</details>

<details class="ej" markdown="1">
<summary>2. Reescribe <code>Longitud&lt;S&gt;</code>, que cuenta los caracteres de un literal, para que funcione con cadenas de 200 caracteres.</summary>

La versión ingenua envuelve la llamada recursiva en una tupla (`[unknown, ...Longitud<R>]`), así que no es de cola y se queda en unas decenas de caracteres. Con un acumulador, la rama recursiva es directamente la llamada, y el *checker* aplica la optimización de cola hasta 1.000 iteraciones:

```ts
type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

type Longitud<S extends string, Acc extends unknown[] = []> =
  S extends `${string}${infer Resto}` ? Longitud<Resto, [...Acc, unknown]> : Acc["length"];

ok<Igual<Longitud<"hola">, 4>>();
ok<Igual<Longitud<"">, 0>>();

type Doscientos = Longitud<"xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx">;
ok<Igual<Doscientos, 200>>();

const largo: Longitud<"abc"> = 3;
console.log(largo); // => 3
```

`${string}${infer Resto}` usa la regla de dos huecos seguidos del capítulo 15: el primero se lleva un carácter y `Resto` el resto. El contador es una tupla porque es la única forma de «sumar» en tipos: su `length` es un literal numérico. Más allá de 1.000 caracteres volvería TS2589: para eso, mejor `string` y una comprobación en ejecución.
</details>

<details class="ej" markdown="1">
<summary>3. Tras actualizar una librería de formularios, <code>tsc</code> pasa de 20 a 90 segundos en CI. ¿Cómo buscas el culpable?</summary>

Paso a paso, de lo grueso a lo fino:

1. **Confirma dónde está el tiempo** con `tsc --noEmit --extendedDiagnostics`, antes y después de la actualización. Si sube `Check time` junto con `Instantiations` y `Types`, el problema son tipos caros; si sube `Files` o `Parse time`, son ficheros de más (mira `--explainFiles`).
2. **Localiza el punto caliente** con `tsc --noEmit --generateTrace traza`. Abre `trace.json` en ui.perfetto.dev y busca los `checkSourceFile` más largos y, dentro, los `checkExpression` o `checkVariableDeclaration` que duren segundos: llevan la ruta y la posición. Busca también marcas `*_DepthLimit`.
3. **Aísla**: copia la expresión lenta a un fichero pequeño y mide sus `Instantiations` mientras simplificas (anotar el tipo de la variable, poner nombre al tipo genérico, quitar un nivel de anidamiento del esquema del formulario).

```bash
npx tsc --noEmit --extendedDiagnostics | grep -E "Instantiations|Types|Check time"
npx tsc --noEmit --generateTrace traza
```

Lo habitual es una inferencia muy profunda en el tipo del formulario (rutas de campos como las del capítulo 15 sobre un esquema grande), que se arregla anotando el tipo una vez. Con la 7 el tiempo bajará por el paralelismo, pero las instanciaciones de más seguirán ahí.
</details>
