# Del código fuente al ejecutable

Escribes `gcc hola.c -o hola`, ejecutas `./hola` y sale un saludo. Parece un solo paso, pero `gcc` es un director de orquesta que llama a cuatro programas distintos, y cada uno deja algo que puedes abrir y mirar. Entender esa cadena te explica mensajes que antes parecían ruido: `undefined reference to 'suma'`, `multiple definition`, `error while loading shared libraries`, o por qué `pip install` en una imagen Alpine se pone a compilar durante diez minutos un paquete que en Debian se instala en un segundo.

Al terminar sabrás qué hace cada fase (preprocesar, compilar, ensamblar y enlazar), qué hay dentro de un fichero objeto y de un ejecutable ELF, qué ocurre antes de la primera línea de `main` y en qué se diferencian una biblioteca estática y una dinámica. Todo con herramientas reales (`nm`, `objdump`, `readelf`, `ldd`) en la máquina de referencia: Linux x86-64, GCC 16.2 y glibc 2.44.

## Las cuatro fases de gcc

Partimos de un programa mínimo. El capítulo 2 tiene «Lo justo de C para este libro»; aquí solo hay dos cosas nuevas: `#define`, que verás en la sección siguiente, y que `%s` en `printf` imprime una cadena.

```c
#include <stdio.h>

#define SALUDO "Hola"
#define DOBLE(x) ((x) * 2)

int main(void) {
    printf("%s, %d\n", SALUDO, DOBLE(21));  // => Hola, 42
    return 0;
}
```

`gcc hola.c -o hola` hace cuatro cosas en orden, y cada opción te deja parar en una:

![Diagrama de las cuatro fases de gcc, de arriba abajo. hola.c, tu código fuente, pasa por el preprocesador y da hola.i (C sin #include ni macros; gcc -E para ahí). hola.i pasa por el compilador cc1 y da hola.s (ensamblador x86-64; gcc -S). hola.s pasa por el ensamblador as y da hola.o (código máquina con huecos; gcc -c). hola.o pasa por el enlazador ld y da hola (ejecutable ELF; gcc sin opciones).](figures/15-compile-stages.svg "De hola.c al ejecutable en cuatro fases")

Con `gcc -v` ves los programas que llama: `cc1` (el compilador propiamente dicho), `as` (el ensamblador de GNU) y `collect2`, que acaba llamando a `ld`, el enlazador. En esa última orden aparecen, además de tu `hola.o`, ficheros como `Scrt1.o`, `crti.o` o `crtbeginS.o` (el código de arranque, que verás más adelante) y `-lc`, la biblioteca de C. Un programa en C nunca es solo lo que tú escribiste.

Como cada fase tiene una entrada y una salida bien definidas, se pueden cambiar piezas: Clang, Rust o Go generan ficheros objeto que el mismo `ld` junta con los de C. Por eso `pydantic-core`, escrito en Rust, acaba cargado dentro de CPython, escrito en C.

## El preprocesador: copiar y pegar con reglas

El preprocesador trabaja con **texto**; no entiende C. Las líneas que empiezan por `#` son órdenes para él:

- `#include <stdio.h>` significa «pega aquí el contenido de `stdio.h`». Con `<…>` lo busca en los directorios del sistema (`/usr/include`); con `"…"`, primero junto al fichero actual.
- `#define SALUDO "Hola"` define una **macro**: cada aparición de `SALUDO` se sustituye por `"Hola"`.
- `#define DOBLE(x) ((x) * 2)` es una macro con parámetros: parece una función, pero es sustitución de texto.

`gcc -E` para después de preprocesar:

```text
$ gcc -E hola.c | wc -l
847
$ gcc -E hola.c | tail -4
int main(void) {
    printf("%s, %d\n", "Hola", ((21) * 2));
    return 0;
}
```

Tus nueve líneas se han convertido en 847. Casi todas vienen de `stdio.h` y de lo que este incluye, como `extern int printf (const char *__restrict __format, ...);`. Eso es una **declaración**: le dice al compilador que existe `printf`, qué recibe y qué devuelve, pero no trae su código. El código está en la biblioteca de C, y quien lo une con tu programa es el enlazador. La diferencia entre **declarar** (prometer que algo existe) y **definir** (darle cuerpo) es la clave de todo el capítulo.

Como las macros son sustitución de texto, los paréntesis de `DOBLE` no son decoración:

```c
#include <stdio.h>

#define CUADRADO_MAL(x) x * x
#define CUADRADO(x) ((x) * (x))

int main(void) {
    printf("%d\n", CUADRADO_MAL(1 + 2));  // => 5
    printf("%d\n", CUADRADO(1 + 2));  // => 9
    return 0;
}
```

`CUADRADO_MAL(1 + 2)` se expande a `1 + 2 * 1 + 2`, que vale 5. Si revisas código C generado por una IA, las macros sin paréntesis son de lo primero que conviene mirar.

## Compilar y ensamblar: el fichero objeto

El compilador traduce el C preprocesado a ensamblador (`gcc -S`; con las opciones del capítulo 9 verías `mov edx, 42`, porque `DOBLE(21)` ya está calculado, y `call printf`). El ensamblador (`gcc -c`) lo convierte en código máquina dentro de `hola.o`, un **fichero objeto**. Desensamblado con `objdump -d -r -M intel hola.o` (GCC 16, `-O1 -fcf-protection=none`):

```text
0000000000000000 <main>:
   0:	48 83 ec 08          	sub    rsp,0x8
   4:	ba 2a 00 00 00       	mov    edx,0x2a
   9:	48 8d 35 00 00 00 00 	lea    rsi,[rip+0x0]
			c: R_X86_64_PC32	.LC0-0x4
  10:	48 8d 3d 00 00 00 00 	lea    rdi,[rip+0x0]
			13: R_X86_64_PC32	.LC1-0x4
  17:	b8 00 00 00 00       	mov    eax,0x0
  1c:	e8 00 00 00 00       	call   21 <main+0x21>
			1d: R_X86_64_PLT32	printf-0x4
  21:	b8 00 00 00 00       	mov    eax,0x0
  26:	48 83 c4 08          	add    rsp,0x8
  2a:	c3                   	ret
```

Mira el `call` de la posición `0x1c`: `e8` es el código de operación, y los cuatro bytes siguientes, que deberían ser la distancia hasta `printf`, valen `00 00 00 00`. El ensamblador **no sabe dónde estará `printf`**; ni siquiera sabe dónde estará `main` en el ejecutable final (por eso empieza en 0). Deja un hueco y apunta una nota: «en `0x1d` escribe la dirección de `printf`, relativa a esta instrucción». Esas notas son **reubicaciones** (*relocations*). Las cadenas `.LC0` («Hola») y `.LC1` (el formato) tienen el mismo problema.

Un fichero objeto contiene, pues, código máquina con huecos, la lista de reubicaciones y una **tabla de símbolos** con los nombres que define y los que necesita. `nm` la enseña:

```text
$ nm hola.o
0000000000000000 T main
                 U printf
```

`T` dice que `main` está **definido** aquí, en la sección de código (`.text`). `U` (*undefined*) dice que `printf` se usa pero no se define: alguien tendrá que aportarlo. Es la lista de la compra del enlazador.

## Compilación separada: varios ficheros .c

Un proyecto real tiene muchos ficheros. La convención en C es poner las declaraciones en una cabecera (`.h`), que incluye quien quiera usarlas, y las definiciones en un `.c`:

```c
// archivo: suma.h
int suma(int a, int b);
extern int llamadas;
```

`extern` declara una variable sin definirla: «existe un `int` llamado `llamadas` en otro sitio». La definición va en `suma.c`:

```c
// archivo: suma.c
#include "suma.h"

int llamadas = 0;

int suma(int a, int b) {
    llamadas++;
    return a + b;
}
```

Y el programa principal solo ve la cabecera:

```c
// con: suma.c
#include <stdio.h>
#include "suma.h"

int main(void) {
    printf("%d\n", suma(2, 3));  // => 5
    printf("%d\n", llamadas);  // => 1
    return 0;
}
```

Compilas cada `.c` por separado (`gcc -c suma.c main.c`) y enlazas los objetos (`gcc main.o suma.o -o prog`). Sus tablas de símbolos:

```text
$ nm suma.o
0000000000000000 B llamadas
0000000000000000 T suma
$ nm main.o
                 U llamadas
0000000000000000 T main
                 U printf
                 U suma
```

`main.o` necesita `suma` y `llamadas`; `suma.o` los ofrece (`B` es una variable en la sección `.bss`, que verás enseguida). Al compilar `main.c`, el compilador no vio el código de `suma`: le bastó la declaración para saber cómo llamarla. Esa es la gracia de la **compilación separada**: si cambias `suma.c`, solo recompilas ese fichero y vuelves a enlazar. En un proyecto de miles de ficheros es la diferencia entre segundos y una hora, y es lo que automatizan `make`, CMake o Ninja.

## El enlazador: resolver símbolos y rellenar huecos

El enlazador hace dos trabajos:

1. **Resolución de símbolos.** Junta las tablas de todos los objetos y bibliotecas: cada `U` tiene que casar con **exactamente una** definición.
2. **Reubicación.** Decide dónde va cada sección en el ejecutable (todo el código junto, todos los datos juntos) y, con las direcciones fijadas, rellena cada hueco.

Los dos errores de enlace más famosos son los dos fallos posibles de la resolución. Si falta la definición (aquí, `solo.c` llama a `suma` pero no se enlaza `suma.c`):

```text
$ gcc solo.c -o solo
/usr/bin/ld: /tmp/ccSiH1tY.o: in function `main':
solo.c:(.text+0xf): undefined reference to `suma'
collect2: error: ld returned 1 exit status
```

Quien se queja no es el compilador, que aceptó la llamada gracias a la declaración, sino `ld` (en español: «referencia a `suma' sin definir»). Causas típicas: olvidar un `.c` o una biblioteca (`-lm` para `sqrt`).

El error contrario aparece con **dos** definiciones, por ejemplo, enlazando `suma.c` y una copia suya (líneas partidas):

```text
$ gcc solo.c suma.c suma2.c -o solo
/usr/bin/ld: /tmp/ccgpvUhZ.o:(.bss+0x0): multiple definition of
    `llamadas'; /tmp/ccWp4xNT.o:(.bss+0x0): first defined here
/usr/bin/ld: /tmp/ccgpvUhZ.o: in function `suma':
suma2.c:(.text+0x0): multiple definition of `suma';
    /tmp/ccWp4xNT.o:suma.c:(.text+0x0): first defined here
```

El caso real más habitual es poner una **definición** en una cabecera (`int llamadas = 0;` en `suma.h`): cada `.c` que la incluye recibe su copia, y al enlazar hay dos. Las cabeceras llevan declaraciones; cada definición vive en un solo `.c`. Lo que no tiene que verse fuera de su fichero se marca `static`, y su nombre queda privado.

## El formato ELF: secciones de un ejecutable

En Linux, objetos, ejecutables y bibliotecas dinámicas usan el mismo formato: **ELF** (*Executable and Linkable Format*); macOS usa Mach-O y Windows PE, con ideas parecidas. Un ELF es una cabecera seguida de **secciones**:

| Sección | Contenido | Permisos en memoria |
|---|---|---|
| `.text` | código máquina | lectura y ejecución |
| `.rodata` | constantes (cadenas literales, `const`) | solo lectura |
| `.data` | globales con valor inicial distinto de cero | lectura y escritura |
| `.bss` | globales a cero o sin valor inicial | lectura y escritura |

Este programa pone algo en cada una. `static` dentro de una función crea una variable que conserva su valor entre llamadas: se guarda como una global, aunque solo se vea dentro de la función.

```c
#include <stdio.h>

int contador = 7;               // con valor inicial: .data
int tabla[1000];                // a cero: .bss
const char mensaje[] = "hola";  // de solo lectura: .rodata

int main(void) {
    static int llamadas;        // static local: también .bss
    llamadas++;
    printf("%d %d %s %d\n", contador, tabla[0], mensaje, llamadas);  // => 7 0 hola 1
    return 0;
}
```

```text
$ nm secciones.o
0000000000000000 D contador
0000000000000fa0 b llamadas.0
0000000000000000 T main
0000000000000000 R mensaje
                 U printf
0000000000000000 B tabla
$ readelf -S -W secciones.o      (recortado)
  [Nr] Nombre     Tipo       Direc            Desp   Tam    ES Opt
  [ 1] .text      PROGBITS   0000000000000000 000040 000049 00  AX
  [ 3] .data      PROGBITS   0000000000000000 00008c 000004 00  WA
  [ 4] .bss       NOBITS     0000000000000000 000090 000fa4 00  WA
  [ 5] .rodata    PROGBITS   0000000000000000 000090 000012 00   A
```

En `nm`, la letra es la sección (`T` texto, `D` datos, `B` bss, `R` solo lectura); en minúscula, el símbolo es local al fichero. En `readelf`, `A` es «se carga en memoria», `W` escribible y `X` ejecutable. Mira el tipo de `.bss`: `NOBITS`. Ocupa `0xfa4` bytes (los 4000 de `tabla` y los 4 de `llamadas`), pero nada en el fichero: como todo es cero, basta con apuntar el tamaño y el sistema operativo da memoria a cero al cargar. Con `int ceros[1000000];` el ejecutable no crece; con `int unos[1000000] = {1};` crece 4 MB. Y los permisos los aplica la MMU página a página (capítulo 14): escribir en una cadena literal termina en un *segmentation fault*.

Tu intérprete de Python también es un ELF:

```python
import struct
import sys

with open(sys.executable, "rb") as f:
    cabecera = f.read(64)

tipo, maquina = struct.unpack_from("<HH", cabecera, 16)
print(cabecera[:4])  # => b'\x7fELF'
print(cabecera[4], cabecera[5])  # => 2 1
print(maquina)  # => 62
print(tipo in (2, 3))  # => True
```

Cuatro bytes «mágicos», 2 para ELF de 64 bits, 1 para *little endian* (capítulo 2), máquina 62 (x86-64) y tipo 2 (ejecutable de dirección fija) o 3 (independiente de la posición, PIE), según cómo se compilara tu Python.

## Antes de main: el punto de entrada

La cabecera ELF dice dónde empieza a ejecutarse el programa, y no es `main`:

```text
$ readelf -h hola | grep entrada
  Dirección del punto de entrada:    0x1040
$ nm hola | grep -E ' _start| main'
0000000000001040 T _start
0000000000001159 T main
```

`_start` viene de `Scrt1.o`, uno de los ficheros que añadió el enlazador. Recoge lo que el sistema operativo dejó en la pila (número de argumentos, `argv`, entorno), alinea la pila a 16 bytes (capítulo 17) y llama a `__libc_start_main` de glibc, que inicializa la biblioteca, ejecuta los **constructores**, llama a `main` y, cuando vuelve, llama a `exit` con su valor; `exit` ejecuta lo registrado con `atexit` y vacía los buffers de `printf`.

Lo puedes ver. `__attribute__((constructor))` es una extensión de GCC y Clang que registra una función para el arranque; `atexit`, de la biblioteca estándar, registra una para el final:

```c
#include <stdio.h>
#include <stdlib.h>

__attribute__((constructor)) static void antes(void) {
    printf("antes de main\n");  // => antes de main
}

static void al_salir(void);  // declaración: el cuerpo va después de main

int main(void) {
    atexit(al_salir);
    printf("dentro de main\n");  // => dentro de main
    return 0;
}

static void al_salir(void) {
    printf("después de main\n");  // => después de main
}
```

Nadie llama a `antes` y, sin embargo, se ejecuta primero.

## Bibliotecas estáticas y dinámicas

Una **biblioteca** es código ya compilado para reutilizar. Hay dos formas de unirla a tu programa.

Una **biblioteca estática** (`.a`) es un paquete de ficheros `.o` hecho con `ar`. Al enlazar, `ld` **copia** en tu ejecutable los objetos que resuelven algún símbolo pendiente:

```text
$ ar rcs libsuma.a suma.o
$ gcc main.c -L. -lsuma -o prog_est   # -L: dónde buscar; -lsuma: libsuma.*
$ nm prog_est | grep ' suma'
00000000000011a7 T suma
```

Una **biblioteca dinámica** (`.so`; `.dll` en Windows, `.dylib` en macOS) no se copia: el ejecutable apunta que la necesita, y el enlace final ocurre **cada vez que arranca**:

```text
$ gcc -shared -fPIC suma.c -o libsuma.so
$ gcc main.c -L. -lsuma -o prog_din
$ nm prog_din | grep ' suma'
                 U suma
$ readelf -d prog_din | grep NEEDED
 0x0000000000000001 (NEEDED)             Shared library: [libsuma.so]
 0x0000000000000001 (NEEDED)             Shared library: [libc.so.6]
```

`-fPIC` genera código que funciona cargado en cualquier dirección, porque cada proceso puede poner la biblioteca en un sitio distinto. Quien busca y carga las `.so` es el **cargador dinámico**, `/lib64/ld-linux-x86-64.so.2`. El ELF lo pide como «intérprete»; el sistema operativo lo carga junto a tu programa y le cede el control; él carga las bibliotecas, resuelve símbolos y salta a `_start`. Si falta una, el programa no llega a empezar:

```text
$ ldd prog_din
	linux-vdso.so.1 (0x00007f7fb417a000)
	libsuma.so => not found
	libc.so.6 => /usr/lib/libc.so.6 (0x00007f7fb3e00000)
	/lib64/ld-linux-x86-64.so.2 => /usr/lib64/ld-linux-x86-64.so.2 (...)
$ ./prog_din
./prog_din: error while loading shared libraries: libsuma.so: cannot open
shared object file: No such file or directory
$ LD_LIBRARY_PATH=. ./prog_din
5
1
```

El cargador busca en los directorios del sistema, en los grabados en el ejecutable (*rpath*) y en `LD_LIBRARY_PATH`. Las direcciones entre paréntesis cambian en cada ejecución por ASLR (capítulo 13).

La estática da un ejecutable autónomo y más grande; la dinámica, uno pequeño que depende de la `.so`, pero un parche de seguridad de la biblioteca llega a todos los programas cambiando un fichero, y su código se comparte en memoria entre procesos. Las extensiones de Python son `.so` que CPython carga con `dlopen` al hacer `import`.

Queda un detalle: `main` se compiló sin saber dónde caerá `printf` en este arranque, y reescribir cada `call` al cargar obligaría a modificar `.text`, que es de solo lectura. La solución es una indirección. La **GOT** (*Global Offset Table*) es una tabla de direcciones, en datos, que rellena el cargador; la **PLT** (*Procedure Linkage Table*) son trampolines en el código. Tu `call` va al trampolín, y el trampolín salta a donde diga la GOT:

```text
    1175:	e8 b6 fe ff ff    call   1030 <printf@plt>
0000000000001030 <printf@plt>:
    1030:	ff 25 ca 2f 00 00 jmp    QWORD PTR [rip+0x2fca]  # 4000 <printf@GLIBC_2.2.5>
```

El código nunca cambia; solo cambia el dato de la posición `0x4000`.

## glibc, manylinux y Alpine

Fíjate en `printf@GLIBC_2.2.5`: los símbolos de glibc llevan **versión**. Cuando glibc cambia una función, conserva la versión vieja con su etiqueta y añade la nueva, así lo compilado hace años sigue funcionando. El ejecutable pide versiones mínimas:

```text
$ objdump -T hola | grep GLIBC
0000000000000000      DF *UND*	0000000000000000 (GLIBC_2.34) __libc_start_main
0000000000000000      DF *UND*	0000000000000000 (GLIBC_2.2.5) printf
```

Este `hola`, compilado con mi glibc 2.44, necesita la 2.34 o posterior: en un servidor con la 2.31 no arrancaría. La compatibilidad va en una dirección: lo compilado contra una glibc antigua funciona en una moderna, no al revés.

De ahí las etiquetas de los *wheels* de Python. Un *wheel* con extensiones nativas trae `.so` compiladas que tienen que funcionar en la máquina de quien instala. El estándar **manylinux** (PEP 600) fija la glibc máxima que pueden pedir: `manylinux_2_17_x86_64` es «glibc 2.17 o posterior, en x86-64», y por eso se compilan en contenedores con distribuciones antiguas. El de `pydantic-core` de mi entorno:

```text
$ grep Tag pydantic_core-*.dist-info/WHEEL
Tag: cp314-cp314-manylinux2014_x86_64
Tag: cp314-cp314-manylinux_2_17_x86_64
$ objdump -T _pydantic_core.cpython-314-x86_64-linux-gnu.so \
    | grep -o 'GLIBC_[0-9.]*' | sort -uV | tail -1
GLIBC_2.14
```

Pide como mucho la 2.14, por debajo del límite. `cp314` dice que es para CPython 3.14: la API en C de CPython cambia entre versiones (salvo la «ABI estable», etiqueta `abi3`).

**Alpine Linux** no usa glibc sino **musl**, otra biblioteca de C con otros símbolos y otro cargador (`/lib/ld-musl-x86_64.so.1`). Un *wheel* `manylinux` no sirve ahí. Si el paquete no publica *wheels* `musllinux` (PEP 656), `pip` baja el código fuente y lo compila: necesitas compilador y cabeceras en la imagen, y tarda. Además, musl tiene otro `malloc` y otra pila por defecto, así que cambian el rendimiento y algunos fallos. Por eso muchas imágenes de producción usan Debian *slim*. Desde Python, `platform.libc_ver()` te dice cuál tienes.

## Qué es una ABI

Una **API** es un contrato de código fuente («existe `suma`, que recibe dos `int`»). Una **ABI** (*Application Binary Interface*) es el contrato que cumplen dos trozos de código máquina compilados por separado para poder llamarse:

- en qué registros van argumentos y resultado, y qué registros se conservan (la convención de llamada, capítulo 17);
- cuánto ocupa cada tipo y cómo se alinean los campos de un `struct` (capítulo 13);
- cómo se llaman los símbolos y el formato del fichero.

En x86-64 Linux la referencia es la **ABI System V AMD64**; GCC, Clang, Rust y Go la respetan, y por eso sus objetos se mezclan. Romper la ABI sin romper la API es facilísimo: si una biblioteca añade un campo en medio de un `struct` público, el código fuente de quien la usa compila igual, pero un programa ya compilado leerá los campos en posiciones equivocadas. Por eso las bibliotecas versionan su ABI (el `.6` de `libc.so.6`).

## Resumen

- `gcc` encadena preprocesador (`-E`, sustitución de texto), compilador (`-S`), ensamblador (`-c`) y enlazador.
- Un fichero objeto tiene código con huecos, reubicaciones y una tabla de símbolos que define (`T`, `D`, `B`, `R`) y necesita (`U`).
- Declarar promete que algo existe; definir le da cuerpo. Las cabeceras declaran; cada definición vive en un solo `.c`.
- El enlazador resuelve símbolos y reubica: falta una definición, `undefined reference`; sobra una, `multiple definition`.
- ELF reparte el programa en `.text`, `.rodata`, `.data` y `.bss`, con permisos distintos; `.bss` no ocupa espacio en el fichero.
- Las bibliotecas estáticas se copian al enlazar; las dinámicas las carga `ld-linux` al arrancar, y las llamadas pasan por la PLT y la GOT.
- Lo compilado con una glibc nueva no arranca con una antigua: de ahí `manylinux` y los problemas de Alpine (musl).
- La ABI es el contrato binario; se puede romper sin tocar la API.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un compañero pone <code>int contador = 0;</code> en <code>config.h</code>, que incluyen <code>a.c</code> y <code>b.c</code>. ¿Qué error sale, en qué fase y cómo se arregla?</summary>

El preprocesador pega `int contador = 0;` dentro de `a.c` y de `b.c`. Cada uno compila bien, porque por separado define la variable una sola vez. El fallo llega al **enlazar**: `a.o` y `b.o` definen los dos `contador` (`B` en `nm`) y `ld` dice `multiple definition of 'contador'`.

El arreglo es separar declaración y definición: `extern int contador;` en `config.h` y `int contador = 0;` en un único `config.c`. Si solo la usa un fichero, mejor `static int contador = 0;` en ese `.c`.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe un programa con una global <code>static</code> y otra sin <code>static</code>, compílalo con <code>gcc -c</code> y explica qué dice <code>nm</code> de cada una.</summary>

```c
#include <stdio.h>

static int privada = 1;
int publica = 2;

int main(void) {
    printf("%d\n", privada + publica);  // => 3
    return 0;
}
```

```text
0000000000000000 T main
                 U printf
0000000000000000 d privada
0000000000000004 D publica
```

Las dos están en `.data`, pero `privada` sale con `d` minúscula: es **local**. El enlazador no la usa para resolver referencias de otros ficheros, así que otro `.c` puede tener su propia `privada` sin conflicto; `publica` es global y dos definiciones chocarían. `static` en el ámbito de fichero es como no exportar un nombre en JavaScript.
</details>

<details class="ej" markdown="1">
<summary>3. Tu imagen <code>python:3.14-alpine</code> tarda diez minutos en <code>pip install</code> y falla con <code>gcc: not found</code>; en <code>python:3.14-slim</code> instala en segundos. ¿Por qué?</summary>

En `slim` (Debian, glibc), `pip` ve que el sistema cumple `manylinux_2_17_x86_64` y descarga el *wheel* con las `.so` compiladas: solo hay que descomprimir.

Alpine usa **musl**. Las `.so` de un *wheel* `manylinux` piden símbolos versionados de glibc (`printf@GLIBC_2.2.5`…) y el cargador `ld-linux-x86-64.so.2`, que ahí no existen, así que `pip` no puede usarlas. Sin *wheel* `musllinux`, baja el código fuente y lo compila: necesita `gcc`, las cabeceras de Python y las de cada biblioteca C que use (de ahí `gcc: not found`), y tarda lo que tarde compilar.

Soluciones: una imagen con glibc (`slim`) o versiones del paquete con *wheels* `musllinux`. La causa de fondo es la ABI: misma API, distinta biblioteca de C a nivel binario.
</details>
