# Herramientas y rendimiento

En un proyecto pequeño, TypeScript es «el editor subraya en rojo y `tsc` compila». En uno grande aparecen preguntas que no tienen que ver con los tipos sino con el compilador como programa: ¿por qué Vite arranca con errores de tipos y no dice nada? ¿Por qué el CI tarda tres minutos en `tsc` y el editor se queda pensando al abrir un fichero? ¿Qué guarda `.tsbuildinfo`? ¿Qué son las *project references* y cuándo merecen la pena en un monorepo? ¿Qué gano, de verdad, pasando a TypeScript 7?

Este capítulo responde a esas preguntas con lo que viste en el capítulo 2 (las fases del compilador y el *checker* perezoso) y en el 16 (cómo medir el coste de los tipos). Las cifras oficiales están atribuidas al anuncio de la 7.0; las demás son mías, medidas con TypeScript 6.0.3 y 7.0.2 en un AMD Ryzen 7 7800X3D (8 núcleos, 16 hilos) sobre un proyecto sintético de 1.500 módulos encadenados, cada uno con interfaces, *mapped types*, *template literal types* y genéricos. Son un orden de magnitud, no un *benchmark*.

## Quién comprueba los tipos y quién no

Hay dos trabajos distintos que a menudo se confunden: **transpilar** (convertir `.ts` en `.js`) y **comprobar tipos**. Solo `tsc` (y el servidor de lenguaje del editor, que es el mismo *checker*) hace lo segundo. esbuild, SWC, Babel, Vite (que usa esbuild en desarrollo), Bun o Node con *type stripping* (capítulo 4) **solo borran tipos**: leen cada fichero por separado, quitan las anotaciones y siguen adelante, haya errores o no.

```ts
const puerto: number = "8080"; // error: TS2322
console.log(typeof puerto); // => string
```

Este bloque tiene un error de tipos y aun así se ejecuta: el comprobador del libro le pasa `tsc` (que da TS2322 en la línea 1) y después lo ejecuta con Node, que borra la anotación y no mira nada más. Es exactamente lo que pasa con `vite dev`: la documentación de Vite dice que solo transpila los `.ts` y que la comprobación de tipos es cosa del IDE y del proceso de *build*.

Por eso la configuración habitual de un proyecto separa los dos trabajos:

```json
{
  "scripts": {
    "dev": "vite",
    "typecheck": "tsc --noEmit",
    "build": "tsc -b && vite build"
  }
}
```

- En desarrollo, Vite transpila al vuelo (rápido, fichero a fichero) y el editor te enseña los errores.
- En CI, `tsc --noEmit` (o `tsc -b` con *project references*) comprueba el proyecto **entero**. Es el único sitio donde un error de tipos para el proceso; si no está en el CI, un error que el editor no tenía abierto llega a `main`.
- En el *build*, el `tsc -b &&` delante de `vite build` hace lo mismo antes de empaquetar (es lo que trae la plantilla de React + TypeScript de Vite).

Para que transpilar fichero a fichero sea seguro, el proyecto tiene que evitar lo que necesita información de otros ficheros: `isolatedModules`, `verbatimModuleSyntax` y `erasableSyntaxOnly` (capítulos 3 y 4) hacen que `tsc` dé error en lo que esbuild o Node no sabrían transpilar solos. Es un contrato: tsc comprueba, otros transpilan, y las opciones garantizan que los dos ven el mismo programa.

## Compilación incremental: qué guarda `.tsbuildinfo`

Con `"incremental": true` (implícito con `composite`), tsc escribe al terminar un fichero `.tsbuildinfo` con lo que necesita para no repetir trabajo la próxima vez:

- la lista de ficheros del programa con una **versión** (un *hash*) de cada uno;
- para cada fichero, su **firma**: un *hash* de su forma exportada, es decir, de lo que sería su `.d.ts`;
- qué ficheros importa cada uno;
- los diagnósticos de los ficheros que tenían errores, y las opciones con que se compiló.

En la siguiente ejecución, tsc compara versiones. Un fichero cambiado se vuelve a comprobar; si además cambia su **firma**, se vuelven a comprobar los que lo importan. Si solo cambió el cuerpo de una función y no su tipo exportado, los demás reutilizan sus diagnósticos guardados. Ese es el motivo práctico de anotar los tipos de retorno de las funciones exportadas (capítulo 6): una inferencia que cambia con un detalle del cuerpo cambia la firma y despierta a todos los que la importan.

Lo que el incremental **no** ahorra es leer, analizar (*parse*) y enlazar (*bind*) todos los ficheros: el *checker* necesita el programa entero para resolver tipos. En mis pruebas con la 6.0, una ejecución incremental tras cambiar el cuerpo de una función de un fichero bajó el *check time* de 1,39 s a 0,82 s, pero el *parse* siguió costando lo mismo (0,35 s); con la 7.0, de 0,17 s a 0,06 s:

| Proyecto sintético (1.500 módulos) | TS 6.0.3 | TS 7.0.2 |
|---|---|---|
| `tsc -p .` completo (tiempo real, 3 ejecuciones) | 2,18–2,20 s | 0,24–0,25 s |
| Incremental, sin cambios | 0,80 s | 0,13 s |
| Incremental, un fichero cambiado | 1,74 s | 0,20 s |
| `.tsbuildinfo` | 227 KB | 172 KB |

El formato de `.tsbuildinfo` es un detalle de implementación: no lo leas ni lo compartas entre versiones, y no lo metas en el repositorio. En CI se puede guardar en la caché entre ejecuciones de la misma rama; si cambias de versión de TypeScript, tsc lo descarta solo.

## *Project references* y `tsc -b`

En un monorepo con un paquete de tipos compartidos, una API y una web, comprobarlo todo como un único programa tiene dos problemas: cada cambio vuelve a cargar el código de todos, y no hay fronteras (la web puede importar un fichero interno de la API). Las ***project references*** parten el código en proyectos con su propio `tsconfig.json` que se compilan **por separado** y se ven entre sí **solo a través de sus `.d.ts`**:

```json
{
  "compilerOptions": {
    "composite": true,
    "strict": true,
    "module": "nodenext",
    "outDir": "dist",
    "rootDir": "."
  },
  "include": ["*.ts"],
  "references": [{ "path": "../tipos" }]
}
```

`composite` obliga a lo que necesita el sistema: `declaration` (para que existan los `.d.ts` que leerán los demás), `incremental` y que todos los ficheros estén listados en `include`/`files`. Un `tsconfig.json` raíz sin ficheros propios (`"files": []`) con las tres referencias es la «solución» que construye `tsc -b`. Con `--verbose` se ve cómo decide (salida real de tsc 7.0, la segunda vez que se ejecuta):

```text
04:20:22 PM - Projects in this build:
    * tipos/tsconfig.json
    * api/tsconfig.json
    * web/tsconfig.json
    * tsconfig.json

04:20:22 PM - Project 'tipos/tsconfig.json' is up to date because newest input 'tipos/index.ts' is older than output 'tipos/dist/tsconfig.tsbuildinfo'
04:20:22 PM - Project 'api/tsconfig.json' is up to date because newest input 'api/index.ts' is older than output 'api/dist/tsconfig.tsbuildinfo'
04:20:22 PM - Project 'web/tsconfig.json' is up to date because newest input 'web/index.ts' is older than output 'web/dist/tsconfig.tsbuildinfo'
```

`tsc -b` ordena los proyectos por dependencias, construye primero `tipos` y, si su `.d.ts` no cambia, ni siquiera vuelve a comprobar `api` y `web`. Es el mismo razonamiento de las firmas, a escala de proyecto. El precio: más configuración, `.d.ts` que generar y una frontera explícita entre paquetes (que en un monorepo suele ser una ventaja). Merece la pena cuando el proyecto tarda lo suficiente como para que te moleste, o cuando quieres que el editor cargue solo el proyecto en el que trabajas. La alternativa más ligera (*paths* o *workspaces* de npm que apuntan al código fuente de otros paquetes) es más simple, pero lo comprueba todo como un único programa.

## `isolatedDeclarations`: `.d.ts` sin el *checker*

Para generar el `.d.ts` de un fichero, tsc necesita el *checker*: si una función exportada no anota su retorno, hay que inferirlo, y la inferencia puede depender de otros ficheros. Por eso los `.d.ts` de un proyecto se generan en orden y los proyectos que dependen de él esperan.

`isolatedDeclarations` (TypeScript 5.5) exige que todo lo exportado tenga el tipo **escrito o trivialmente deducible** del propio fichero (un literal, por ejemplo). A cambio, cualquier herramienta puede generar el `.d.ts` de un fichero sin mirar los demás, en paralelo y sin el *checker*, igual que esbuild transpila sin él (oxc, por ejemplo, lo implementa):

```ts
// tsc: --isolatedDeclarations --declaration
export const config = { puerto: 8080, modo: "dev" };
export const dobles = [1, 2].map((n) => n * 2); // error: TS9010
export const doblesBien: number[] = [1, 2].map((n) => n * 2);
export function suma(a: number, b: number): number {
  return a + b;
}
console.log(suma(config.puerto, doblesBien.length)); // => 8082
```

`config` es un literal: su tipo se lee sin inferir nada. `dobles` necesita saber qué devuelve `map`, que está en otro fichero (`lib.es5.d.ts`), y da TS9010 (*Variable must have an explicit type annotation with --isolatedDeclarations*). Con una función exportada sin tipo de retorno, la 6 y la 7 dan **errores distintos**, una de las pocas diferencias de diagnóstico que encontré entre las dos:

```text
TS 6.0: error TS9007: Function must have an explicit return type annotation with --isolatedDeclarations.  (en el nombre de la función)
TS 7.0: error TS9013: Expression type can't be inferred with --isolatedDeclarations.                       (en la expresión del return)
```

Es la misma regla con otro mensaje y en otra columna: si tu CI filtra errores por código, tenlo en cuenta al migrar.

## El editor: el servidor de lenguaje

El editor no ejecuta `tsc`: habla con un **servidor de lenguaje** que mantiene el programa cargado en memoria y responde a peticiones (errores del fichero abierto, autocompletado, ir a la definición, renombrar). En la 6 es `tsserver`, con un protocolo propio; en la 7, un servidor que habla LSP estándar y puede atender varias peticiones a la vez en distintos hilos (capítulo 2).

Por qué va lento en un proyecto grande:

- **Al abrir un fichero** carga su proyecto entero (lee, analiza y enlaza todo lo que alcanzan `include` y los imports, incluidos los `.d.ts` de `node_modules`). Un `include` demasiado amplio o un `tsconfig` que abarca todo el monorepo lo multiplican.
- **Los errores** del fichero abierto obligan al *checker* a resolver los tipos que ese fichero toca, y con tipos caros (capítulo 16) eso se nota en cada pulsación.
- **El autocompletado de *imports*** recorre los símbolos exportados de todo el proyecto y de las dependencias.

Lo que ayuda es lo mismo que acelera `tsc`: `skipLibCheck`, un `include` ajustado, *project references* (el editor carga solo el proyecto del fichero) y tipos baratos. El anuncio oficial de la 7.0 da una cifra del lado del editor: abrir un fichero con un error en el código de VS Code pasó de unos 17,5 s a menos de 1,3 s. También avisa de una limitación: las herramientas que incrustan TypeScript en otros lenguajes (Vue, Svelte, Astro, MDX) todavía no pueden usar la 7 en el editor porque no hay una API estable.

## Medir: `--extendedDiagnostics` y `--generateTrace`

Antes de optimizar, mide (capítulo 16). `--extendedDiagnostics` resume dónde se va el tiempo. Sobre el proyecto sintético, la 6.0 da (recortado):

```text
Files:                        1593
Types:                       70635
Instantiations:             162025
Memory used:               272567K
Parse time:                  0.39s
Bind time:                   0.20s
Check time:                  1.39s
Total time:                  2.10s
```

y la 7.0:

```text
Files:             1593
Types:             74054
Instantiations:   162094
Memory used:    188888K
Parse time:       0.061s
Bind time:        0.013s
Check time:       0.171s
Total time:       0.250s
```

Los contadores de tipos no coinciden entre versiones (son implementaciones distintas que crean tipos internos distintos), así que compara siempre con la misma versión. Si *Check time* domina, el problema son los tipos; si dominan *Parse* o *Program*, son demasiados ficheros (revisa `include`, `types` y `skipLibCheck`).

`--generateTrace <directorio>` escribe un `trace.json` en el formato de trazas de Chrome (se abre en Perfetto o en `about:tracing`) con cada fase y cada fichero comprobado, y la lista de tipos creados. En la 6 la lista es un único `types.json`; en mis pruebas con la 7 aparecieron **cuatro**, `types_0.json` a `types_3.json`, de unos 5 MB cada uno: uno por cada *checker*, porque la 7 comprueba en paralelo.

## TypeScript 7: el paralelismo

La 7.0 reparte los ficheros de un proyecto entre varios *checkers* que trabajan a la vez (capítulo 2). `tsc --help --all` de la 7.0.2 muestra tres opciones nuevas para controlarlo:

- `--checkers <n>`: *Set the number of checkers per project*. El anuncio de la 7.0 dice que por defecto son 4 y que valores más altos suelen costar más memoria. También admite `"checkers"` en `compilerOptions` (la 6.0 lo rechaza con TS5025, *Unknown compiler option*).
- `--builders <n>`: *Set the number of projects to build concurrently* con `tsc -b`. Se multiplica con el anterior: `--checkers 4 --builders 4` permite hasta 16 *checkers* a la vez.
- `--singleThreaded`: todo en un hilo, también el análisis y la emisión; útil para depurar o en máquinas limitadas.

En mis pruebas, sobre el proyecto sintético:

| TS 7.0.2 | *Check time* | *Total time* | Memoria |
|---|---|---|---|
| `--singleThreaded` | 0,452 s | 0,615 s | — |
| `--checkers 1` | 0,477 s | 0,542 s | 186 MB |
| `--checkers 4` (por defecto) | 0,141 s | 0,220 s | 189 MB |
| `--checkers 8` | 0,080 s | 0,148 s | 191 MB |

Incluso en un solo hilo, la 7 comprobó este proyecto unas tres veces más rápido que la 6 (0,45 s frente a 1,39 s), y el paralelismo multiplicó lo demás. Las cifras oficiales, con proyectos reales: el anuncio habla de compilaciones completas entre 8 y 12 veces más rápidas con la configuración por defecto (VS Code, de 125,7 s a 10,6 s; Playwright, de 12,8 s a 1,47 s), y algo más con `--checkers 8`; y de menos memoria total en todos los casos que cita.

Un aviso del propio anuncio: **cambiar el número de *checkers* puede hacer aflorar resultados que dependen del orden**. Cada *checker* recorre sus ficheros en un orden distinto, y algunas cosas del sistema de tipos (el orden de los miembros de una unión en un mensaje, qué error aparece primero en un ciclo) dependían históricamente del orden de comprobación. La 7 activa `stableTypeOrdering` siempre para minimizarlo, pero si un error aparece o desaparece al cambiar `--checkers`, es un caso de esos (y merece un *issue* en typescript-go). Variar `--builders`, en cambio, no debería cambiar resultados.

## typescript-eslint y la API

Las reglas de typescript-eslint con información de tipos (capítulo 22) no reutilizan el trabajo de `tsc`: crean **su propio programa** con la API de TypeScript y le preguntan al *checker* el tipo de cada expresión. Es otra pasada completa. En mis pruebas, ESLint sobre el proyecto sintético tardó 3,4 s con `recommended` (sin tipos) y 8,2 s con `recommendedTypeChecked`; `tsc` 6.0 tardaba 2,2 s y la 7.0, 0,25 s.

Y aquí está la gran limitación de la 7.0: **no trae API de JavaScript**. El anuncio lo dice así: *While TypeScript 7.0 is here, it does not ship with an API*, y espera una API nueva (y distinta) en la 7.1. El paquete `typescript@7.0.2` exporta en `"."` solo un `lib/version.cjs`, y lo demás está bajo rutas `./unstable/…` (comprobado en su `package.json`). Las herramientas que usan la API (typescript-eslint, ts-morph, los *plugins* de lenguaje de Vue o Astro) siguen con la 6.0: typescript-eslint 8.74 declara `"typescript": ">=4.8.4 <6.1.0"` en sus `peerDependencies`, más una dependencia opcional `@typescript/native` para la 7.1 en pruebas.

La solución que propone el anuncio es tener las dos versiones instaladas con alias de npm: el paquete `@typescript/typescript6` trae el ejecutable `tsc6` y reexporta la API de la 6.0. Por ejemplo, `typescript` apuntando a la 6.0 (para las herramientas) y `@typescript/native` a la 7.0 (para el `tsc` del CI):

```bash
npm install -D typescript@npm:@typescript/typescript6 @typescript/native@npm:typescript@^7.0.2
```

Comprueba el montaje exacto en la documentación de cada herramienta: es una situación de transición.

## Migrar de la 5.x a la 7, pasando por la 6

La 6.0 es una versión puente (capítulo 1): depreca lo que la 7.0 elimina y cambia los valores por defecto a los de la 7. El camino que recomiendan las notas de las dos versiones:

1. **Sube a la 6.0** y arregla los avisos de deprecación (TS5101, TS5107) **sin** `"ignoreDeprecations": "6.0"`: `target: es5`, `moduleResolution: node`/`node10`/`classic`, `baseUrl`, `module: amd`/`umd`/`system`/`none`, `outFile`, `downlevelIteration`, `esModuleInterop: false`, los `asserts` de los *imports*. En la 7 son errores (TS5108, TS5102).
2. **Revisa los nuevos valores por defecto**, que cambian en la 6 y siguen en la 7: `strict: true`, `module: esnext`, `types: []` (si usas globales de Node o Jest, escribe `"types": ["node", "jest"]`), `rootDir` en la carpeta del `tsconfig.json` (si la salida aparece en `dist/src/`, pon `"rootDir": "./src"`) y `noUncheckedSideEffectImports: true`.
3. **Activa `--stableTypeOrdering` en la 6.0** para ver las diferencias que dependen del orden de los tipos. El anuncio de la 6.0 avisa de que puede ralentizar la comprobación hasta un 25 %: úsalo para diagnosticar, no lo dejes puesto. Según el anuncio de la 7.0, el código que compila limpio en la 6.0 con esa opción y sin `ignoreDeprecations` debería compilar igual en la 7.0.
4. **Cambia `tsc` del CI a la 7** y mantén la 6 para las herramientas que necesitan la API.
5. **Revisa lo que dependa de mensajes o códigos de error** exactos (como el TS9007/TS9013 de `isolatedDeclarations`).

Para `baseUrl` y `rootDir`, el anuncio de la 6.0 menciona una herramienta experimental, `ts5to6`, que ajusta el código automáticamente.

## Resumen

- Solo `tsc` (y el servidor de lenguaje) comprueba tipos; esbuild, SWC, Vite y Node solo los borran. El CI tiene que ejecutar `tsc --noEmit` o `tsc -b`.
- `.tsbuildinfo` guarda versiones y firmas de cada fichero: un cambio que no altera la forma exportada no despierta a quien lo importa. El incremental ahorra comprobación, no lectura ni análisis.
- Las *project references* (`composite`, `references`, `tsc -b`) parten un monorepo en proyectos que se ven por sus `.d.ts` y se reconstruyen solo si cambian.
- `isolatedDeclarations` exige tipos explícitos en lo exportado para que los `.d.ts` se generen fichero a fichero, sin el *checker*.
- Mide con `--extendedDiagnostics` y `--generateTrace`; en la 7, la traza trae un `types_N.json` por *checker*.
- La 7.0 comprueba en paralelo (`--checkers`, por defecto 4; `--builders`; `--singleThreaded`) y es del orden de 10 veces más rápida, pero no trae API: typescript-eslint y compañía siguen con la 6.0.
- Migración: 5.x → 6.0 sin deprecaciones ni `ignoreDeprecations` → `stableTypeOrdering` para diagnosticar → 7.0 en el CI.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un compañero dice: «No hace falta <code>tsc</code> en el CI, porque <code>vite build</code> ya falla si hay errores». ¿Tiene razón?</summary>

No. `vite build` transpila los `.ts` sin comprobar tipos (con esbuild, o con el transpilador que use la versión de Vite), igual que Node ejecuta el bloque de la primera sección con `puerto` como cadena. Solo falla por errores de **sintaxis** o de resolución de módulos, no por un `string` donde se esperaba un `number`. Si `vite build` parece fallar por errores de tipos, es porque el *script* de `build` lleva delante un `tsc -b &&` (como el de la plantilla de React + TypeScript), y ese es justamente el `tsc` que tu compañero quiere quitar.

Lo que sí puede hacerse es no duplicarlo: si el *script* `build` ya ejecuta `tsc -b`, el CI no necesita un paso aparte de `tsc --noEmit`. Lo que no puede faltar es que, en algún paso, `tsc` compruebe el proyecto entero.
</details>

<details class="ej" markdown="1">
<summary>2. En un monorepo con <code>packages/tipos</code>, <code>packages/api</code> y <code>apps/web</code>, cambiar un comentario en <code>tipos</code> hace que <code>tsc -b</code> vuelva a comprobar <code>web</code> entero. ¿Qué puede estar pasando?</summary>

`tsc -b` decide si un proyecto que depende de otro está al día comparando su salida con la de sus referencias. Si `tipos` se reconstruye y **su `.d.ts` cambia**, los que dependen de él se reconstruyen. Un comentario no debería cambiar la firma, así que hay que mirar:

- Si `tipos` emite comentarios en sus `.d.ts` (`removeComments: false`, el valor por defecto) y el comentario es un JSDoc de algo exportado: entonces **sí** cambia el `.d.ts` y es correcto reconstruir.
- Si `web` no referencia `tipos` a través de `references`, sino que importa su código fuente (por *paths* o por un *workspace* que apunta a `src/`): entonces no hay frontera y `web` comprueba `tipos` como parte de su propio programa. `tsc -b --verbose` dice, para cada proyecto, por qué lo considera desfasado.
- Si los tipos exportados de `tipos` son inferidos y dependen de detalles del cuerpo: anotarlos (o activar `isolatedDeclarations`) estabiliza la firma.

La regla general es la de la sección del incremental: lo que importa es la **forma exportada**. Todo lo que la haga cambiar sin motivo provoca trabajo aguas abajo.
</details>

<details class="ej" markdown="1">
<summary>3. Tras pasar el CI a TypeScript 7.0, un error de tipos aparece en unas ejecuciones y no en otras según la máquina. ¿Qué sospechas y cómo lo investigas?</summary>

La sospecha principal es la que señala el anuncio de la 7.0: un resultado que depende del **orden de comprobación**. Con `--checkers` por defecto (4), los ficheros se reparten entre varios *checkers*; si en una máquina el CI fija otro número (o el proyecto lo pone en `compilerOptions`), el orden cambia.

Para investigarlo:

1. Ejecuta `tsc --singleThreaded` y `tsc --checkers 1`, `--checkers 4` y `--checkers 8` en local y compara: si el error depende del número de *checkers*, es un caso de orden.
2. Con la 6.0, ejecuta `tsc6 --stableTypeOrdering` (si mantienes la 6 instalada): si allí también aparece, el código tenía un problema real que la 6 escondía por casualidad.
3. Mira el error: suele estar en tipos recursivos, inferencias circulares o uniones grandes. Anotar el tipo explícitamente (un retorno, una variable) suele romper la dependencia del orden.

Mientras lo resuelves, fija `--checkers` en el CI para que el resultado sea reproducible, y si consigues un caso mínimo, abre un *issue* en microsoft/typescript-go: según el anuncio, no debería pasar.
</details>
