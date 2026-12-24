# El compilador por dentro

Cuando ejecutas `tsc`, o abres un `.ts` en el editor, se pone en marcha una cadena de piezas que convierte texto en diagnósticos, tipos y JavaScript. Conocerla explica por qué un error de sintaxis esconde los errores de tipos, por qué la 7.0 puede comprobar en paralelo y la 6.0 no, y qué significan los números de `--extendedDiagnostics` cuando el CI va lento.

Recorrerás las fases del compilador con salidas reales, verás cómo arma el *program*, qué es el servicio de lenguaje del editor y qué cambió con el port a Go, y lo compararás con el compilador de CPython (*Python por dentro*, capítulo 1).

## Del texto al diagnóstico: las fases

El compilador de TypeScript tiene una arquitectura clásica, la misma en la 6 (escrita en TypeScript, en el repositorio microsoft/TypeScript) y en la 7 (escrita en Go, en microsoft/typescript-go, donde cada fase es un paquete con su nombre: `internal/scanner`, `internal/parser`, `internal/binder`, `internal/checker`…):

![Diagrama de las fases del compilador. El texto pasa por el scanner y se convierte en tokens; los tokens pasan por el parser y se convierten en el AST; el AST pasa por el binder, que produce los símbolos y el grafo de flujo. De ahí, una flecha lleva al checker, que calcula los tipos bajo demanda; del checker, otra lleva al emitter, que escribe los ficheros .js, .d.ts y .map.](figures/02-ts-compiler-phases.svg "Las fases del compilador de TypeScript")

- El **scanner** (analizador léxico) parte el texto en *tokens*.
- El **parser** construye con ellos el **AST**, el árbol de sintaxis.
- El **binder** recorre el AST y crea los **símbolos** (una entrada por cada cosa con nombre) y el **grafo de flujo de control**.
- El **checker** calcula tipos y comprueba que encajan. Es, con mucho, la parte más grande: en la 7.0.2, `internal/checker/checker.go` tiene unas 32.000 líneas, sin contar otros ficheros del paquete.
- El **emitter** escribe el JavaScript, las declaraciones `.d.ts` y los *source maps* (capítulo 4).

Todo trabaja sobre un **program**: los ficheros del proyecto (los tuyos, los `.d.ts` de las librerías y los de la librería estándar) con las opciones del `tsconfig.json`. Cada fichero analizado es un *source file*.

## El scanner: de caracteres a tokens

El *scanner* lee caracteres y agrupa los que forman una unidad: una palabra clave, un identificador, un número, un operador. Con la API de la 6 (`ts.createScanner`) puedes verlo sobre una línea:

```text
const total: number = precio * 2;

ConstKeyword "const"
Identifier "total"
ColonToken ":"
NumberKeyword "number"
EqualsToken "="
Identifier "precio"
AsteriskToken "*"
NumericLiteral "2"
SemicolonToken ";"
```

Dos detalles. El *scanner* depende del contexto: `/` puede ser una división o el inicio de una expresión regular, y `>` cerrar un genérico o formar parte de `>>`; por eso el *parser* le pide los tokens de uno en uno y a veces le pide que relea uno de otra forma. Y los espacios y comentarios (*trivia*) no son tokens, aunque su posición se conserva.

## El parser y el AST

El *parser* es de descenso recursivo y escrito a mano (no generado con una gramática), y produce un árbol de nodos. Este es el AST de la misma línea, sacado con `ts.createSourceFile` de la 6:

```text
SourceFile pos=0 start=0 end=33
  VariableStatement pos=0 start=0 end=33
    VariableDeclarationList pos=0 start=0 end=32
      VariableDeclaration pos=5 start=6 end=32
        Identifier pos=5 start=6 end=11 "total"
        NumberKeyword pos=12 start=13 end=19 "number"
        BinaryExpression pos=21 start=22 end=32
          Identifier pos=21 start=22 end=28 "precio"
          AsteriskToken pos=28 start=29 end=30 "*"
          NumericLiteral pos=30 start=31 end=32 "2"
  EndOfFileToken pos=33 start=33 end=33 ""
```

Cada nodo tiene un `kind` y dos posiciones: `pos` incluye la *trivia* que lo precede (el espacio antes de `total` está en 5) y `start` es donde empieza el texto (6). Guardar las dos permite reescribir código conservando los comentarios. Y la anotación `: number` es un nodo más (`NumberKeyword`), hermano del inicializador: para el *parser*, los tipos son sintaxis como cualquier otra.

La propiedad más importante del *parser* es que **tolera errores**: el editor analiza código a medio escribir en cada pulsación, así que si falta una expresión, el *parser* inserta un nodo «ausente» y sigue. Pero `tsc` no se fía de los tipos de un fichero roto: **mientras haya errores de sintaxis, no informa de los de tipos**:

```ts
// solo-tipos
const total = ; // error: TS1109
const n: number = "uno"; // la 7 y la 6 no informan del TS2322: hay un error de sintaxis antes
```

Las dos versiones dan solo el TS1109 («Expression expected»): `tsc` pide primero los diagnósticos sintácticos y, si hay alguno, no pide los semánticos. Si arreglas un error de sintaxis y aparecen veinte errores nuevos, estaban ahí, escondidos.

## El binder: símbolos y grafo de flujo

El AST dice qué hay escrito, pero no a qué se refiere cada nombre. El *binder* recorre cada fichero una vez y hace dos cosas.

La primera es crear **símbolos**. Un símbolo representa una entidad con nombre (variable, función, interfaz, propiedad) y reúne todas sus **declaraciones**. Cada ámbito tiene una **tabla de símbolos** (`locals`), y cada símbolo, *flags* que dicen qué clase de cosa es. Para este fichero:

```ts
interface Punto { x: number }
interface Punto { y: number }

export function describir(p: Punto) {
  let d: number | string = p.x;
  if (typeof p.y === "number") {
    d = "lejos";
  }
  return d;
}
```

la API de la 6 muestra, tras el *binding*:

```text
locals del fichero:
  describir: ExportValue (1 declaraciones)
  Punto: Interface (2 declaraciones)
locals de describir:
  p: FunctionScopedVariable
  d: BlockScopedVariable
miembros de Punto: x, y
```

Las dos `interface Punto` son **un solo símbolo con dos declaraciones** cuyos miembros se juntan: la fusión de declaraciones (capítulo 10) ocurre aquí, antes de calcular ningún tipo. Y el *binder* ya distingue parámetros (`FunctionScopedVariable`) de `let`/`const` (`BlockScopedVariable`), lo que necesita para detectar un `let` usado antes de declararse (*JavaScript por dentro*, capítulo 6).

La segunda tarea es construir el **grafo de flujo de control**: cada uso de una variable recibe un **nodo de flujo** (*flow node*) que apunta a los nodos por los que puede haber llegado la ejecución. Este es el que llega al `return d`:

```text
BranchLabel
  Assignment "d"
    TrueCondition "typeof p.y === \"number\""
      Assignment "d: number | string = p.x"
        Start
  FalseCondition "typeof p.y === \"number\""
    Assignment "d: number | string = p.x" (ya visto)
```

Al `return` se llega por dos caminos que se juntan en una etiqueta (`BranchLabel`): la rama `true`, con la asignación de `"lejos"`, y la rama `false`, con la asignación inicial. El *checker* recorre este grafo hacia atrás para calcular el tipo de `d` en cada punto (*narrowing*, capítulo 7): `string` por un camino, `number` por el otro, `string | number` en el `return`. Un detalle de implementación: con la condición `p.y > 0` no aparecen los nodos `TrueCondition`/`FalseCondition`, porque el *binder* solo los crea para condiciones que pueden estrechar algún tipo.

## El checker: tipos bajo demanda

Con símbolos y grafo, el *checker* responde a la pregunta central: ¿qué tipo tiene esto y encaja donde se usa? Lo hace de forma **perezosa**: no hay una pasada que calcule «todos los tipos». Hay funciones que calculan un tipo cuando alguien lo pide (`getTypeOfSymbol`, `getTypeOfExpression`, `checkExpression`) y lo guardan en una caché del símbolo o del nodo. Comprobar un fichero (`checkSourceFile`) es recorrer sus sentencias pidiendo los tipos que hagan falta, y cada petición desencadena otras.

La pereza existe por el editor: al pasar el ratón por una variable, el *checker* calcula el tipo de **esa** variable y lo que necesite, nada más. Por eso el editor contesta en milisegundos en un proyecto donde `tsc` tarda un minuto. Hasta el *binder* espera: en la API de la 6, los `locals` de un *source file* son `undefined` hasta que creas el *checker*.

Esas funciones existen en las dos implementaciones: `getTypeOfSymbol`, `checkSourceFile` o `instantiateType` están en `checker.ts` de la 6 y como métodos de `Checker` en `internal/checker/checker.go` de la 7, que separa `isTypeAssignableTo` en `relater.go` y `getFlowTypeOfReference` (el que recorre el grafo de flujo) en `flow.go`. El port copió la estructura función a función, y por eso las dos versiones dan los mismos errores.

También cachea **relaciones**: si comprueba que un tipo es asignable a otro, apunta el resultado para ese par, porque en un proyecto real las mismas comparaciones se repiten miles de veces. `--extendedDiagnostics` de la 6 cuenta esas entradas («Assignability cache size»).

Todo esto son **detalles de implementación**: el manual no garantiza orden ni cachés. Pero se notan: en casos raros (inferencias circulares) el error depende de qué se compruebe primero, y anotar el tipo de retorno de una función exportada ahorra trabajo, porque el *checker* lo lee en lugar de inferirlo del cuerpo (capítulos 6 y 16).

## El emitter

El *emitter* escribe JavaScript después de que unos **transformadores** reescriban el árbol: uno borra los tipos, otros adaptan la sintaxis al `target`, otro convierte `enum` y `namespace` en código, otro genera los `.d.ts` (capítulo 4). Necesita poco del *checker*: para borrar una anotación basta con saber que es una anotación. Por eso `tsc` escribe el JavaScript **aunque haya errores de tipos** (salvo con `noEmitOnError`), y por eso herramientas como esbuild o el propio Node pueden quitar los tipos sin comprobarlos. Las excepciones, como `const enum` o la eliminación de `import` que solo traen tipos, son las que obligan a tener opciones como `isolatedModules` (capítulos 3 y 4).

## El program: qué ficheros entran y por qué

Antes de comprobar nada, el compilador construye el *program*: parte de los ficheros raíz (`include` o `files`), los analiza, resuelve sus `import` a ficheros y repite hasta no encontrar nada nuevo. Añade la librería estándar que toca según `target` y `lib`, y los paquetes de `types`.

Para un proyecto de tres ficheros (`src/main.ts` importa `./servicio.js`, que importa `./modelos.js`), `--traceResolution` enseña cómo se resuelve cada `import` (con `module: nodenext`; acorto las rutas):

```text
======== Resolving module './servicio.js' from '…/proy/src/main.ts'. ========
Module resolution kind is not specified, using 'NodeNext'.
Resolving in ESM mode with conditions 'import', 'types', 'node'.
Loading module as file / folder, candidate module location '…/proy/src/servicio.js', target file types: TypeScript, JavaScript, Declaration, JSON.
File name '…/proy/src/servicio.js' has a '.js' extension - stripping it.
File '…/proy/src/servicio.ts' exists - use it as a name resolution result.
======== Module name './servicio.js' was successfully resolved to '…/proy/src/servicio.ts'. ========
```

El `import` dice `.js` porque así se llamará el fichero compilado, y el compilador sabe que detrás puede haber un `.ts` (capítulos 3 y 19). Su compañera, `--explainFiles`, dice por qué está cada fichero en el program (`Imported via "./servicio.js" from file 'src/main.ts'`, `Matched by include pattern 'src'`…). Son las primeras opciones que hay que probar cuando entra un fichero que no debería o el editor y `tsc` discrepan sobre qué versión de un paquete se usa.

## Medir: `--extendedDiagnostics`

`--extendedDiagnostics` imprime, al terminar, cuántas cosas ha creado el compilador y cuánto ha tardado cada fase. Para ese mismo proyecto de tres ficheros, con la 7.0:

```text
Files:              96
Lines:           59544
Identifiers:     51213
Symbols:         60660
Types:           35775
Instantiations:  34587
Memory used:    66478K
Memory allocs:  283654
Config time:    0.000s
Parse time:     0.023s
Bind time:      0.008s
Check time:     0.164s
Emit time:      0.000s
Total time:     0.196s
```

Y con la 6.0:

```text
Files:                          96
Lines of Library:            59514
Lines of TypeScript:            17
Identifiers:                 51213
Symbols:                     58019
Types:                       30938
Instantiations:              33236
Memory used:               117543K
Assignability cache size:    12763
Parse time:                  0.13s
Program time:                0.15s
Bind time:                   0.06s
Check time:                  0.63s
Emit time:                   0.01s
Total time:                  0.85s
```

(La 6 da más líneas; dejo las comparables.) Primero: **96 ficheros** para 17 líneas de código. Son los `.d.ts` de la librería estándar (de `lib.es5.d.ts` a `esnext`, más el DOM): en un proyecto pequeño, casi todo el trabajo es la librería estándar. Segundo, los tiempos de mis pruebas: 0,2 s la 7 y 0,85 s la 6. Aquí pesa sobre todo el arranque (la 6 carga y compila con V8 `lib/_tsc.js`, unas 134.000 líneas de JavaScript; la 7 es un binario nativo); para proyectos grandes, el anuncio oficial habla de compilaciones entre 8 y 12 veces más rápidas. Tercero, más sutil: la 7 crea **más tipos** (35.775 frente a 30.938), y con `--singleThreaded` baja a 31.328. Es el precio del paralelismo, como verás ahora.

El capítulo 16 usa estas cifras para encontrar tipos caros, y el 23, para optimizar un proyecto grande.

## El servicio de lenguaje: el editor como cliente

El editor no ejecuta `tsc`. Habla con un proceso que mantiene el program en memoria, lo actualiza cuando editas un fichero (reanaliza solo ese y reaprovecha los demás) y responde preguntas: autocompletado, tipos, ir a la definición, renombrar. Es el **servicio de lenguaje**, construido sobre el mismo *parser*, *binder* y *checker* que `tsc`.

En la 6, ese proceso es **tsserver**, con un protocolo propio en JSON. En la 7, el binario nativo incluye un servidor **LSP** (*Language Server Protocol*), el estándar que usan casi todos los editores. Su `main.go` (en `cmd/tsgo`) lo deja claro: con `--lsp` arranca el servidor de lenguaje, con `--api` el de la API (enseguida) y con cualquier otra cosa se comporta como `tsc`.

Según el anuncio de la 7.0, el nuevo servidor atiende peticiones en varios hilos y, frente al de la 6.0, falla más de un 80 % menos de órdenes y se cae más de un 60 % menos; abrir un fichero con un error en el código de VS Code pasó de unos 17,5 segundos a menos de 1,3 (cifras del equipo de TypeScript).

## TypeScript 7: el port a Go

En marzo de 2025, Anders Hejlsberg anunció que el compilador se estaba **portando** a Go, no reescribiendo. En la discusión «Why Go?» del repositorio typescript-go, el equipo explica que la prioridad era la compatibilidad con el compilador existente (las dos versiones convivirían mucho tiempo) y que «Idiomatic Go strongly resembles the existing coding patterns of the TypeScript codebase»: el código se puede traducir casi función a función. Añaden que Go da buen control de la disposición de la memoria sin gestionarla a mano (tiene recolector de basura, y en una compilación por lotes apenas trabaja) y que hace cómodo recorrer árboles de nodos polimórficos en todas direcciones. No dicen que otros lenguajes fueran peores en abstracto, sino que Go era el que mejor encajaba para un port fiel de **este** código. El punto débil que reconocen es la interoperabilidad con JavaScript dentro del mismo proceso, y eso afecta a la API.

¿Qué es nativo? Todo el compilador y el servidor de lenguaje. El paquete `typescript` trae un lanzador en JavaScript (`bin/tsc`) que busca el binario de tu plataforma, publicado como dependencia opcional (`@typescript/typescript-linux-x64`, unos 24 MB), y le pasa el control.

**El paralelismo.** La versión en JavaScript corre en un solo hilo. La 7 aprovecha la memoria compartida entre hilos de Go en todas las fases:

- El *parser* y el *binder* trabajan **un fichero por tarea**, en paralelo: un fichero se puede analizar y enlazar sin mirar los demás.
- El *checker* no se divide tan fácilmente: comprobar un fichero exige tipos de otros, y compartir cachés obligaría a sincronizar los hilos. La 7.0 crea **varios *checkers* independientes**, cada uno con sus cachés, y les reparte los ficheros. Por defecto son 4 (`--checkers`); en el código de la 7.0.2 (`internal/compiler/checkerpool.go`) el número se limita al de ficheros y a 256, y el reparto es por turnos (el fichero *i* va al *checker* *i* módulo *n*).
- El *emitter* escribe los ficheros de salida en paralelo.

Como cada *checker* tiene sus cachés, algunos tipos se calculan varias veces: de ahí los tipos de más del ejemplo anterior, y de ahí que subir `--checkers` gaste más memoria. `--singleThreaded` lo hace todo en un hilo. El anuncio avisa de que variar `--checkers` puede, en casos raros, cambiar resultados que dependen del orden; `--builders` paraleliza los proyectos de `--build` (capítulo 23).

Para que la salida no dependa de qué *checker* llega antes, la 7 ordena las uniones por contenido, de forma estable. La 6.0 trae `--stableTypeOrdering` para imitar ese orden al comparar salidas de las dos versiones; en la 7 no se puede desactivar.

**La API.** Es el cambio que más afecta a las herramientas. La 6 es una librería de JavaScript: `require("typescript")` te da `ts.createProgram` y todo el compilador, y así funcionan typescript-eslint, ts-morph o los ejemplos de este capítulo. En la 7 solo exporta la versión:

```bash
$ node -e 'console.log(require("typescript"))'
{ version: '7.0.2', versionMajorMinor: '7.0' }
```

El anuncio lo dice sin rodeos: «TypeScript 7.0 does not ship with an API», y promete una API nueva y distinta para la 7.1. Lo que sí trae el paquete 7.0.2 son exportaciones inestables (`typescript/unstable/sync`, `…/async`, `…/ast`) que lanzan el binario en modo `--api` y le preguntan por una tubería con mensajes MessagePack. Este código, ejecutado a mano, imprime el tipo de una variable del proyecto anterior, pero lo que está bajo `unstable` puede cambiar en cualquier versión:

```typescript
import { API } from "typescript/unstable/sync";

const api = new API({ cwd: "/ruta/proy" });
const snapshot = api.updateSnapshot({ openProject: "/ruta/proy/tsconfig.json" });
const proyecto = snapshot.getProjects()[0];
const tipo = proyecto.checker.getTypeAtPosition("/ruta/proy/src/main.ts", 48);
console.log(proyecto.checker.typeToString(tipo));
// { readonly id: 1; readonly email: "ana@example.com"; readonly rol: "admin"; }
api.close();
```

Mientras tanto, las herramientas que necesitan la API clásica usan la 6, que puede convivir con la 7 gracias al paquete `@typescript/typescript6` (con un ejecutable `tsc6`). Por lo mismo, las herramientas de lenguajes embebidos (Vue, Svelte, Astro) aún no pueden usar la 7 en el editor.

## Comparación con el compilador de CPython

CPython (*Python por dentro*, capítulo 1) tiene piezas muy parecidas: *tokenizer*, *parser* PEG, AST, tabla de símbolos (prima hermana del *binder*) y compilador a *bytecode*. Las diferencias están en el objetivo:

- CPython **genera código que se ejecuta**; `tsc` genera sobre todo **diagnósticos**, y el JavaScript que escribe es casi el texto que leyó.
- CPython no tiene *checker*: mypy o Pyright repiten su propio *parser* y *binder*. En TypeScript, compilador y comprobador son el mismo programa.
- CPython compila cada módulo al importarlo; `tsc` necesita el program entero, porque el tipo de un `import` depende del otro fichero.
- El *parser* de CPython se detiene en el primer `SyntaxError`; el de TypeScript se recupera, porque su primer cliente es un editor.

## Resumen

- Fases: *scanner*, *parser* (AST), *binder* (símbolos y grafo de flujo), *checker* (tipos) y *emitter*. La 6 y la 7 tienen la misma estructura.
- El *parser* tolera errores, pero `tsc` no informa de errores de tipos mientras haya errores de sintaxis.
- El *checker* es perezoso: calcula cada tipo cuando se lo piden y lo cachea, igual que los resultados de asignabilidad.
- El program son tus ficheros, sus `import` resueltos y la librería estándar. `--traceResolution` y `--explainFiles` explican qué entra y por qué; `--extendedDiagnostics`, cuánto cuesta.
- El editor usa el servicio de lenguaje: tsserver en la 6, un servidor LSP nativo en la 7.
- La 7 es un port fiel a Go: *parser*, *binder* y *emitter* en paralelo por fichero, y 4 *checkers* independientes por defecto (`--checkers`, `--singleThreaded`), a costa de algo más de memoria y tipos duplicados.
- La 7.0 no tiene API estable: herramientas como typescript-eslint siguen con la API de la 6 (`@typescript/typescript6`).

## Ejercicios

<details class="ej" markdown="1">
<summary>1. En la 7, la misma compilación da 35.775 tipos con la configuración por defecto y 31.328 con <code>--singleThreaded</code>. Si el resultado (los errores) es el mismo, ¿de dónde salen los 4.000 tipos de más?</summary>

De que hay cuatro *checkers* en lugar de uno, cada uno con sus propias cachés (compartirlas entre hilos obligaría a sincronizarlas). Cuando dos *checkers* necesitan el mismo tipo (`Array`, `Promise`, un `interface` que importan ficheros de los dos), cada uno lo calcula por su cuenta. Los tipos de más son ese trabajo duplicado, y explican que la memoria suba con `--checkers`.

Es un compromiso deliberado: algo de trabajo duplicado a cambio de comprobar cuatro grupos de ficheros a la vez. En un *runner* de CI con poca memoria puede convenir bajar `--checkers`; con muchos núcleos, subirlo y medir.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe un <em>scanner</em> mínimo para expresiones aritméticas (<code>precio * 2 + iva</code>) que devuelva los tokens con su tipo y su posición de inicio, saltándose los espacios como hace el de TypeScript.</summary>

Un *scanner* es un bucle que mira el carácter actual, decide qué token empieza ahí y consume sus caracteres; los espacios se saltan, pero cada token guarda su posición, como `start` en el AST.

```ts
type Token = { tipo: "numero" | "identificador" | "operador"; texto: string; inicio: number };

function escanear(fuente: string): Token[] {
  const tokens: Token[] = [];
  let i = 0;
  while (i < fuente.length) {
    const c = fuente[i] ?? "";
    if (c === " ") {
      i++;
      continue;
    }
    const inicio = i;
    if (/[0-9]/.test(c)) {
      while (/[0-9.]/.test(fuente[i] ?? "")) i++;
      tokens.push({ tipo: "numero", texto: fuente.slice(inicio, i), inicio });
    } else if (/[a-zA-Z_]/.test(c)) {
      while (/[a-zA-Z_0-9]/.test(fuente[i] ?? "")) i++;
      tokens.push({ tipo: "identificador", texto: fuente.slice(inicio, i), inicio });
    } else if ("+-*/()".includes(c)) {
      i++;
      tokens.push({ tipo: "operador", texto: c, inicio });
    } else {
      throw new SyntaxError(`carácter inesperado ${c} en ${i}`);
    }
  }
  return tokens;
}

console.log(escanear("precio * 2 + iva").map((t) => `${t.tipo}:${t.texto}@${t.inicio}`).join(" ")); // => identificador:precio@0 operador:*@7 numero:2@9 operador:+@11 identificador:iva@13
```

El de TypeScript no lanza una excepción ante un carácter raro: produce un token desconocido y un diagnóstico, para que el *parser* pueda seguir.
</details>

<details class="ej" markdown="1">
<summary>3. El paso de <code>tsc --noEmit</code> de tu CI tarda cuatro minutos en un monorepo con un <em>frontend</em> en React y varias librerías compartidas. ¿Qué mirarías primero?</summary>

Medir antes de adivinar, con `--extendedDiagnostics`:

- **Files** y **Lines**: si hay miles de ficheros que no esperabas, el problema es el program, no el *checker*; `--explainFiles` dice quién los arrastra (un `include` amplio, un `types` que carga todo `@types`).
- **Check time** frente a **Parse time**, y **Types** e **Instantiations**: si dominan, hay tipos caros que se instancian una y otra vez (capítulo 16).
- **Memory used**: si roza el límite del *runner*, cada recolección de basura cuesta tiempo.

Después, las palancas: pasar a la 7, ajustar `--checkers` a los núcleos y la memoria del *runner*, dividir el monorepo con *project references* y `--build` (capítulo 23) y activar `skipLibCheck` (capítulo 3).
</details>
