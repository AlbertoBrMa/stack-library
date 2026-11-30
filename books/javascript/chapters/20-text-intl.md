# Texto e `Intl`

`"😀".length` vale 2. Para quien viene de Python, donde `len("😀")` es 1, parece un error, pero es una decisión de 1995 que condiciona todo el código que maneja texto: recortar un nombre, contar caracteres en un formulario, validar un correo u ordenar apellidos. Casi todos los bugs de texto en JavaScript vienen de confundir tres cosas que en inglés básico coinciden y en el resto del mundo no: las unidades de código, los *code points* y lo que el usuario ve como un carácter.

En este capítulo vas a ver cómo representa la especificación una cadena y cómo la guarda V8, la normalización, el motor de expresiones regulares (y cómo una expresión puede tumbar un servidor) y lo que te da `Intl` para formatear y ordenar en español.

## Una cadena es una secuencia de unidades UTF-16

La especificación define una cadena como una secuencia de **unidades de código de 16 bits**. Cuando nació JavaScript, Unicode cabía en 16 bits (UCS-2) y parecía razonable. En 1996 Unicode creció hasta 1.114.112 *code points* y se inventó UTF-16: los *code points* hasta U+FFFF ocupan una unidad, y los demás (emojis, muchos símbolos, escrituras históricas) se codifican con **dos unidades**, un **par sustituto** (*surrogate pair*): una unidad alta en el rango D800–DBFF y una baja en DC00–DFFF.

JavaScript (igual que Java y C#) se quedó con la interfaz de entonces: `length`, los índices, `charCodeAt` y `slice` trabajan con unidades de código, no con caracteres.

```js
const cara = "😀";
console.log(cara.length); // => 2
console.log(cara.charCodeAt(0).toString(16), cara.charCodeAt(1).toString(16)); // => d83d de00
console.log(cara.codePointAt(0).toString(16)); // => 1f600
console.log(cara.split("")); // => [ '\ud83d', '\ude00' ]
```

`charCodeAt` devuelve una unidad; `codePointAt` lee el par completo cuando el índice cae en una unidad alta. `split("")` parte por unidades y deja dos mitades sin sentido. Recortar con `slice` tiene el mismo problema: `"😀 hola".slice(0, 1)` devuelve medio emoji, que se pinta como `�`.

Python tomó el otro camino. Un `str` es una secuencia de *code points* (capítulo 5 de *Python por dentro*), así que `len` e índices cuentan *code points* y es imposible partir un par sustituto. Pero, como verás enseguida, tampoco Python cuenta lo que el usuario ve como un carácter.

## Recorrer por *code points*

ES2015 añadió el protocolo de iteración (capítulo 9) y decidió que el iterador de las cadenas avance por *code points*, no por unidades. Todo lo que usa ese protocolo (`for…of`, el *spread*, `Array.from`, la desestructuración) respeta los pares sustitutos:

```js
const texto = "a😀b";
console.log(texto.length); // => 4
console.log([...texto]); // => [ 'a', '😀', 'b' ]
console.log(Array.from(texto).length); // => 3

const puntos = [];
for (const c of texto) puntos.push(c.codePointAt(0).toString(16));
console.log(puntos.join(" ")); // => 61 1f600 62
console.log(String.fromCodePoint(0x1f600) === "😀"); // => true
```

La regla mínima: **no uses `length`, `split("")` ni `slice` con índices para hablar de caracteres**.

## Lo que ve el usuario: grafemas con `Intl.Segmenter`

Tampoco los *code points* son caracteres. Lo que una persona percibe como un carácter es un ***grapheme cluster*** (grafema extendido, según el anexo UAX #29 de Unicode), y puede estar formado por varios *code points*: una letra más un acento combinado, una bandera (dos «indicadores regionales»), un emoji con tono de piel o una familia, que son varios emojis unidos por el carácter invisible ZWJ (U+200D).

```js
const familia = "👨‍👩‍👧";
const segmentador = new Intl.Segmenter("es", { granularity: "grapheme" });

console.log(familia.length); // => 8
console.log([...familia].length); // => 5
console.log([...segmentador.segment(familia)].length); // => 1
```

Ocho unidades, cinco *code points* (tres personas, dos ZWJ), un grafema. Python daría 5: no sabe de grafemas sin una librería. JavaScript, en cambio, lo trae de serie desde ES2022 con `Intl.Segmenter`, que también parte en palabras y frases con las reglas del idioma:

```js
function recortar(texto, maximo) {
  const grafemas = [...new Intl.Segmenter("es", { granularity: "grapheme" }).segment(texto)];
  if (grafemas.length <= maximo) return texto;
  return grafemas.slice(0, maximo).map((g) => g.segment).join("") + "…";
}
console.log(recortar("Hola 👨‍👩‍👧 y 🇪🇸", 6)); // => Hola 👨‍👩‍👧…
console.log(["Hola 👨‍👩‍👧 y 🇪🇸".slice(0, 6)]); // => [ 'Hola \ud83d' ]

const palabras = new Intl.Segmenter("es", { granularity: "word" }).segment("¿Qué tal, María?");
console.log([...palabras].filter((s) => s.isWordLike).map((s) => s.segment)); // => [ 'Qué', 'tal', 'María' ]
```

El `slice` deja medio emoji (el `\ud83d` que `console.log` muestra escapado). Es el bug típico del contador de un `textarea` en React: usa grafemas para lo que ve el usuario y bytes para lo que limita el *backend*.

## Cadenas mal formadas y bytes

Como una cadena es una secuencia arbitraria de unidades, puede contener una unidad sustituta **suelta**, sin su pareja: basta con un `slice` mal hecho o con unir trozos que vinieron partidos. Esa cadena no es UTF-16 válido y no se puede convertir a UTF-8. Cada API reacciona a su manera: `encodeURIComponent` lanza `URIError`, y `TextEncoder` sustituye la unidad suelta por U+FFFD (`�`, tres bytes en UTF-8). ES2024 añadió `isWellFormed` y `toWellFormed` para detectarlo y repararlo antes:

```js
const roto = "😀".slice(0, 1);
console.log(roto.isWellFormed()); // => false
console.log(roto.toWellFormed() === "�"); // => true
try {
  encodeURIComponent(roto);
} catch (error) {
  console.log(error.name); // => URIError
}
console.log(new TextEncoder().encode(roto)); // => Uint8Array(3) [ 239, 191, 189 ]
```

Y cuando lo que importa es el tamaño en la red o en la base de datos (una cabecera HTTP, un `VARCHAR` en bytes, el límite de un servicio de mensajería), lo que cuenta son los **bytes UTF-8**, que no coinciden con ninguna de las cuentas anteriores:

```js
const s = "¡é😀";
console.log(s.length, [...s].length, new TextEncoder().encode(s).length); // => 4 3 8
```

`¡` y `é` ocupan dos bytes cada uno en UTF-8 y el emoji, cuatro.

## Normalización: `"é" !== "é"`

Unicode permite escribir algunos caracteres de varias formas. La «é» puede ser un solo *code point* (U+00E9, «precompuesto») o una «e» seguida del acento agudo combinable (U+0301). Se ven idénticas y `===` las considera distintas, porque compara unidades de código. Pasa de verdad con texto copiado de un PDF o de otro sistema.

```js
const compuesta = "é";
const descompuesta = "é";
console.log(compuesta === descompuesta); // => false
console.log(compuesta.length, descompuesta.length); // => 1 2
console.log(descompuesta.normalize("NFC") === compuesta); // => true
console.log("Pingüino Ñandú".normalize("NFD").replace(/\p{M}/gu, "")); // => Pinguino Nandu
```

`normalize` aplica una de las cuatro formas de Unicode: **NFC** (compone; es la de por defecto y la recomendada para guardar y comparar), **NFD** (descompone), y **NFKC**/**NFKD**, que además unifican variantes de «compatibilidad» (la ligadura «ﬁ» pasa a «fi», el «²» a «2»). La última línea es el truco clásico para buscar sin tildes: descomponer y quitar las marcas combinables (`\p{M}`). Funciona, pero cambia el texto; para **comparar** sin tildes ni mayúsculas, `Intl.Collator` (más abajo) es más correcto, porque conoce las reglas de cada idioma.

En un *backend* con FastAPI, normaliza a NFC al recibir (`unicodedata.normalize("NFC", s)` en Python) antes de guardar o de usar el texto como clave: dos usuarios «iguales» con formas distintas son un bug de unicidad.

## Cómo guarda V8 las cadenas

Lo anterior es la semántica que garantiza la especificación. Cómo se guardan las cadenas en memoria es **detalle de implementación**, y V8 tiene varios trucos que explican su rendimiento:

- **Una o dos unidades por carácter.** Si todos los caracteres caben en Latin-1, V8 guarda la cadena con un byte por unidad (*one-byte string*); si no, con dos (*two-byte string*). Es la misma idea que la representación flexible de CPython (PEP 393, con 1, 2 o 4 bytes por *code point*). Un solo emoji en un texto largo duplica su memoria.
- **Concatenación perezosa.** `a + b` no siempre copia: puede crear una *ConsString* (una cuerda o *rope*), un nodo que apunta a las dos mitades. Por eso concatenar con `+=` en un bucle es razonablemente rápido en V8; la cuerda se aplana (se copia a un bloque contiguo) cuando hace falta leerla por índices.
- **Subcadenas compartidas.** `slice` de una cadena larga puede crear una *SlicedString* que apunta a la original sin copiar. Tiene una consecuencia de memoria: un trozo pequeño de un texto enorme puede mantener vivo el texto entero.
- **Internalización.** Las cadenas que se usan como nombres de propiedad se guardan una sola vez en una tabla (*string table*), de modo que comparar claves es comparar punteros (como el *interning* de Python).

Nada de esto es visible desde el lenguaje, pero aparece en los perfiles de memoria (capítulo 21).

## Expresiones regulares por dentro

V8 ejecuta las expresiones regulares con **Irregexp**, un motor de **retroceso** (*backtracking*), como el `re` de Python, PCRE o el de Java. Compila la expresión a *bytecode* propio; si se usa con frecuencia, la compila a código máquina. Ejecutar es explorar: el motor prueba una alternativa y, si más adelante falla, vuelve atrás y prueba la siguiente.

El retroceso permite cosas que un autómata finito no puede (referencias hacia atrás como `(a)\1`, *lookbehind*), pero tiene un peor caso terrible. En `/^(a+)+$/` hay dos cuantificadores anidados que pueden repartirse las «a» de muchísimas maneras. Si el texto encaja, la primera manera vale. Si **no** encaja (una «!» al final), el motor prueba **todas** las particiones antes de rendirse: el tiempo se duplica con cada carácter. Es el ***backtracking* catastrófico**, y un atacante que lo conozca lo convierte en **ReDoS**: una petición con 30 caracteres bloquea el hilo (el único hilo de tu servidor Node, capítulo 14) durante segundos o minutos.

```js
const peligrosa = /^(a+)+$/;

function medir(n) {
  const texto = "a".repeat(n) + "!";
  const inicio = performance.now();
  peligrosa.test(texto);
  return performance.now() - inicio;
}

medir(10);
const corto = medir(14);
const largo = medir(22);
console.log(largo > corto * 20); // => true
console.log(/^a+$/.test("a".repeat(22) + "!")); // => false
```

Ocho caracteres más multiplican el tiempo por unas 200 veces en mis pruebas con Node 24 y 26 (en teoría, 2⁸ = 256). La versión sin anidar, `/^a+$/`, responde lo mismo en tiempo lineal. Los patrones peligrosos tienen siempre esa forma: **un cuantificador sobre algo que ya tiene un cuantificador**, o alternativas que se solapan (`(a|a)*`, `(\w|\d)+`), seguidos de algo que puede fallar.

Las defensas, de más a menos importantes: escribe expresiones sin ambigüedad (`/^a+$/`), limita la longitud de la entrada **antes** de aplicar la expresión, no construyas expresiones con texto del usuario sin escaparlo (`RegExp.escape`, más abajo) y, para expresiones que no controlas, usa un motor lineal. V8 tiene uno experimental desde 2021, sin retroceso, que se activa con una opción y la bandera `l`:

```js
// node: --enable-experimental-regexp-engine
const lineal = new RegExp("^(a+)+$", "l");
console.log(lineal.test("a".repeat(40) + "!")); // => false

try {
  new RegExp("(a)\\1", "l");
} catch (error) {
  console.log(error.name); // => SyntaxError
}
```

Con 40 caracteres, la versión con retroceso tardaría horas; la lineal responde al instante. A cambio, no admite las construcciones que exigen retroceso, como las referencias hacia atrás. Es una opción de V8, no del estándar, experimental en Node 24 y 26 (en Python, la alternativa a `re` es `google-re2`). Volverás al ReDoS como problema de seguridad en el capítulo 22.

## Banderas y novedades de las expresiones regulares

Las banderas cambian cómo se interpreta la expresión:

- **`u`** (*unicode*): trabaja por *code points*, así que `.` encaja con un emoji entero, y habilita `\p{…}` (propiedades Unicode: `\p{L}` letras, `\p{M}` marcas, `\p{Script=Greek}`).
- **`v`** (ES2024): sustituye a `u` y añade operaciones de conjuntos en las clases (`[\p{L}--[a-z]]`, letras que no son ASCII minúsculas) y propiedades de cadenas como `\p{RGI_Emoji}`, que encaja con emojis de varios *code points*.
- **`s`** (*dotAll*): `.` también encaja con saltos de línea.
- **`y`** (*sticky*): solo busca exactamente en `lastIndex`; es la base de un analizador léxico (capítulo 24).
- **`d`** (ES2022): añade `indices` con las posiciones de inicio y fin de cada grupo.

```js
console.log(/^.$/.test("😀"), /^.$/u.test("😀")); // => false true
console.log(/^\p{RGI_Emoji}$/v.test("👨‍👩‍👧"), /^[\p{L}--[a-z]]+$/v.test("ÑÁ")); // => true true
console.log(/a.b/.test("a\nb"), /a.b/s.test("a\nb")); // => false true
console.log(/mundo/d.exec("hola mundo").indices[0]); // => [ 5, 10 ]

const pegajosa = /\d+/y;
pegajosa.lastIndex = 3;
console.log(pegajosa.exec("abc123def")[0], pegajosa.lastIndex); // => 123 6
```

Los **grupos con nombre** (`(?<año>\d{4})`) dejan el resultado en `groups`, un objeto con prototipo `null`. ES2025 añadió tres cosas, disponibles ya en Node 24 y 26: **grupos con nombre duplicados** en alternativas distintas, **modificadores** que cambian banderas solo en un trozo (`(?i:…)`) y **`RegExp.escape`**, que escapa un texto para usarlo literalmente dentro de una expresión.

```js
const fecha = /(?<año>\d{4})-(?<mes>\d{2})|(?<mes>\d{2})\/(?<año>\d{4})/;
console.log(fecha.exec("11/2026").groups.año); // => 2026
console.log(/(?i:hola) Mundo/.test("HOLA Mundo"), /(?i:hola) Mundo/.test("HOLA MUNDO")); // => true false

const busqueda = "1.5*(x)";
console.log(RegExp.escape(busqueda)); // => \x31\.5\*\(x\)
console.log(new RegExp(RegExp.escape(busqueda)).test("vale 1.5*(x)")); // => true
```

`RegExp.escape` escapa incluso el primer dígito (`\x31`), para que el resultado no se pegue a algo anterior y forme otra cosa (una referencia `\1`). Antes cada proyecto tenía su propia función, casi siempre incompleta.

## `Intl`: formatear y ordenar como un nativo

`Intl` es la API de internacionalización (especificada aparte, en ECMA-402). No contiene datos de idiomas: los toma de **ICU** y del **CLDR** de Unicode. Los navegadores traen los suyos y los binarios oficiales de Node incluyen ICU completo (en Node 24.22 y 26.13, ICU 78.3 con CLDR 48: `process.versions.icu` y `process.versions.cldr`). Por eso aquí las salidas coinciden en las dos versiones; con otro ICU pueden cambiar detalles (espacios, abreviaturas).

### Números

```js
const visible = (s) => s.replace(/ /g, "⍽");

const euros = new Intl.NumberFormat("es-ES", { style: "currency", currency: "EUR" });
console.log(visible(euros.format(12345.5))); // => 12.345,50⍽€
console.log(visible(euros.format(1234.5))); // => 1234,50⍽€
console.log(new Intl.NumberFormat("es-ES", { useGrouping: "always" }).format(1234.5)); // => 1.234,5
console.log(new Intl.NumberFormat("en-US", { style: "currency", currency: "EUR" }).format(12345.5)); // => €12,345.50
console.log(new Intl.NumberFormat("es", { notation: "compact", compactDisplay: "long" }).format(2000000)); // => 2 millones
console.log(new Intl.NumberFormat("es-ES", { style: "unit", unit: "kilometer-per-hour" }).format(120)); // => 120 km/h
```

Hay dos detalles que sorprenden y que no son bugs. Entre el número y el símbolo va un **espacio de no separación** (U+00A0, que aquí se muestra como `⍽`) (el `€` nunca queda solo en otra línea); si un test compara con `"1234,50 €"` escrito con un espacio normal, falla. Y en español los números de cuatro cifras **no llevan separador de miles** (`1234,50`, no `1.234,50`): lo dice la norma de la RAE y lo recoge el CLDR con un «mínimo de dígitos de agrupación» de 2. Si tu diseño quiere el punto siempre, pídelo con `useGrouping: "always"`.

### Fechas

```js
const momento = new Date(Date.UTC(2026, 10, 30, 9, 5));
const madrid = new Intl.DateTimeFormat("es-ES", { dateStyle: "full", timeStyle: "short", timeZone: "Europe/Madrid" });
console.log(madrid.format(momento)); // => lunes, 30 de noviembre de 2026, 10:05
const nuevaYork = new Intl.DateTimeFormat("en-US", { dateStyle: "medium", timeStyle: "short", timeZone: "America/New_York" });
console.log(nuevaYork.format(momento)); // => Nov 30, 2026, 4:05 AM
```

Pasa siempre `timeZone` si el resultado tiene que ser igual en todas partes (un PDF del servidor, un test): sin ella se usa la del proceso, la fuente de los bugs del capítulo 19.

### Ordenar en español

`Array.prototype.sort` sin función compara **unidades de código UTF-16**: las mayúsculas van antes que las minúsculas y todo lo acentuado o con eñe, al final. `Intl.Collator` aplica el algoritmo de ordenación de Unicode con las reglas del idioma:

```js
const nombres = ["zeta", "Ñu", "nube", "árbol", "ola", "Oso"];
console.log([...nombres].sort()); // => [ 'Oso', 'nube', 'ola', 'zeta', 'Ñu', 'árbol' ]
console.log([...nombres].sort(new Intl.Collator("es").compare)); // => [ 'árbol', 'nube', 'Ñu', 'ola', 'Oso', 'zeta' ]

const ficheros = ["item10", "item2", "item1"];
console.log(ficheros.sort(new Intl.Collator("es", { numeric: true }).compare)); // => [ 'item1', 'item2', 'item10' ]
console.log(new Intl.Collator("es", { sensitivity: "base" }).compare("Árbol", "arbol")); // => 0
```

La ñ va entre la n y la o, como en el diccionario; `numeric: true` ordena los números por su valor; y `sensitivity: "base"` compara ignorando tildes y mayúsculas, que es lo que quieres para un buscador o para detectar duplicados. `a.localeCompare(b, "es")` hace lo mismo, pero crea un *collator* en cada llamada: para ordenar miles de elementos, crea uno y reutiliza su `compare`. En Python harían falta `locale.strxfrm` o PyICU.

### Plurales, tiempos relativos, listas y duraciones

```js
const plural = new Intl.PluralRules("es");
console.log(plural.select(0), plural.select(1), plural.select(2), plural.select(1000000)); // => other one other many
const ordinal = new Intl.PluralRules("en", { type: "ordinal" });
console.log([1, 2, 3, 4, 11, 21].map((n) => ordinal.select(n))); // => [ 'one', 'two', 'few', 'other', 'other', 'one' ]

const relativo = new Intl.RelativeTimeFormat("es", { numeric: "auto" });
console.log(relativo.format(-1, "day"), "|", relativo.format(2, "day"), "|", relativo.format(-3, "hour")); // => ayer | pasado mañana | hace 3 horas

const y = new Intl.ListFormat("es", { type: "conjunction" });
const o = new Intl.ListFormat("es", { type: "disjunction" });
console.log(y.format(["Ana", "Luis", "Marta"]), "|", y.format(["Ana", "Inés"]), "|", o.format(["siete", "ocho"])); // => Ana, Luis y Marta | Ana e Inés | siete u ocho
console.log(new Intl.DurationFormat("es", { style: "long" }).format({ hours: 1, minutes: 30 })); // => 1 hora y 30 minutos
```

`PluralRules` no traduce: te dice **qué categoría** gramatical toca (`zero`, `one`, `two`, `few`, `many`, `other`) para que elijas el mensaje. El español usa `one` y `other`, y en el CLDR actual también `many` para los millones exactos («un millón **de** usuarios», «1,5 millones de…»), algo que un `n === 1 ? "usuario" : "usuarios"` nunca contemplaría. `ListFormat` sabe que delante de «i» se dice «e» y delante de «o», «u». Y `DurationFormat`, la más reciente de las cuatro, existe en Node 24 y 26.

### Crear formateadores cuesta

Construir un objeto de `Intl` resuelve la configuración regional y carga datos de ICU; usarlo después es barato. Por eso `toLocaleString` con opciones dentro de un bucle (o en el cuerpo de un componente de React que se renderiza en cada tecla) es mucho más lento que crear el formateador una vez:

```js
const opciones = { style: "currency", currency: "EUR" };
let inicio = performance.now();
for (let i = 0; i < 5000; i++) new Intl.NumberFormat("es-ES", opciones).format(i);
const creandoCadaVez = performance.now() - inicio;

const formato = new Intl.NumberFormat("es-ES", opciones);
inicio = performance.now();
for (let i = 0; i < 5000; i++) formato.format(i);
const reutilizando = performance.now() - inicio;

console.log(creandoCadaVez > reutilizando * 3); // => true
```

En mis pruebas, entre 40 y 60 veces. Crea los formateadores a nivel de módulo o con `useMemo` en React.

## Resumen

- Una cadena es una secuencia de **unidades UTF-16**: `length`, los índices y `slice` cuentan unidades, y los *code points* por encima de U+FFFF ocupan dos (**par sustituto**). Python cuenta *code points*.
- El **iterador** de las cadenas (`for…of`, `[...s]`) avanza por *code points*.
- Lo que ve el usuario es un **grafema**, que puede tener varios *code points*: cuéntalo y recórtalo con **`Intl.Segmenter`**. Para límites del *backend*, cuenta **bytes UTF-8** con `TextEncoder`.
- Una unidad sustituta suelta hace la cadena **mal formada**: `isWellFormed`/`toWellFormed` (ES2024) la detectan y reparan.
- La misma letra puede escribirse de varias formas: **normaliza a NFC** antes de comparar o guardar.
- V8 guarda cadenas de uno o dos bytes por unidad, concatena con cuerdas (*ConsString*) y comparte subcadenas: **detalle de implementación**.
- **Irregexp** retrocede: los cuantificadores anidados o ambiguos producen ***backtracking* catastrófico** y **ReDoS**. Limita la entrada, escribe expresiones sin ambigüedad y escapa con **`RegExp.escape`** (ES2025). V8 tiene un motor lineal experimental (`l`).
- **`Intl`** usa ICU y CLDR (completos en Node): números con espacios de no separación y sin punto en cuatro cifras, fechas con `timeZone` explícita, `Collator` para ordenar en español, `PluralRules`, `RelativeTimeFormat`, `ListFormat` y `DurationFormat`. Crea los formateadores una vez.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Para la cadena <code>"🇪🇸"</code> (la bandera de España), ¿cuánto valen <code>length</code>, <code>[...s].length</code>, el número de grafemas y el número de bytes UTF-8? Razónalo antes de ejecutarlo.</summary>

Una bandera son dos *code points*, los «indicadores regionales» de la E y de la S (U+1F1EA y U+1F1F8). Los dos están por encima de U+FFFF, así que cada uno ocupa un par sustituto: 4 unidades de código. En UTF-8, cada *code point* por encima de U+FFFF ocupa 4 bytes: 8 bytes. Y la pareja forma un solo grafema.

```js
const bandera = "🇪🇸";
const grafemas = [...new Intl.Segmenter("es", { granularity: "grapheme" }).segment(bandera)];
console.log(bandera.length, [...bandera].length, grafemas.length); // => 4 2 1
console.log(new TextEncoder().encode(bandera).length); // => 8
```

Solo el segmentador da la respuesta que espera el usuario.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe <code>coincide(texto, busqueda)</code> que diga si <code>busqueda</code> aparece en <code>texto</code> sin distinguir tildes ni mayúsculas, aunque uno de los dos venga descompuesto.</summary>

Normaliza ambos a NFD, quita las marcas combinables y pasa a minúsculas. Así «Ñandú» (precompuesto) y «n» + tilde + «andu» (descompuesto) acaban igual: `nandu`.

```js
function plegar(s) {
  return s.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase();
}
function coincide(texto, busqueda) {
  return plegar(texto).includes(plegar(busqueda));
}
console.log(coincide("El Ñandú corre", "nandu")); // => true
console.log(coincide("Café con leche", "CAFÉ")); // => true
console.log(coincide("pingüino", "pinguino")); // => true
```

Hay que plegar los dos lados. Ojo: la «ñ» pasa a «n» (buscar «año» encontraría «ano»). `Intl.Collator` con `sensitivity: "base"` respeta la ñ, pero compara cadenas enteras, no subcadenas.
</details>

<details class="ej" markdown="1">
<summary>3. En una revisión de código, una IA propone validar correos en tu API de Node con <code>/^([a-zA-Z0-9]+\.?)+@ejemplo\.com$/</code>. ¿Qué problema ves y cómo lo arreglarías?</summary>

Tiene un cuantificador (`+` del grupo) sobre algo que ya tiene otro (`[a-zA-Z0-9]+`), y el `\.?` opcional hace que una secuencia de letras se pueda repartir entre repeticiones del grupo de muchísimas maneras. Con una entrada que casi encaja pero falla al final, el motor prueba todas: ***backtracking* catastrófico**. Como Node tiene un solo hilo para JavaScript, una petición con un correo malicioso de unas decenas de caracteres bloquea todas las demás.

```js
const segura = /^[a-zA-Z0-9]+(\.[a-zA-Z0-9]+)*@ejemplo\.com$/;
const ataque = "a".repeat(5000) + "!";
console.log(segura.test("ana.lopez@ejemplo.com")); // => true
console.log(segura.test(ataque)); // => false
console.log(ataque.length > 254); // => true
```

La versión segura no tiene ambigüedad: cada repetición del grupo empieza obligatoriamente por un punto, así que solo hay una forma de repartir el texto. Además, limita la longitud antes de validar (un correo no pasa de 254 caracteres) y, para validar correos en serio, prefiere una librería probada o la validación del *backend* (en FastAPI, `EmailStr` de Pydantic).
</details>
