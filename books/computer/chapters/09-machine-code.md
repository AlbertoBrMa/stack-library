# El lenguaje máquina

En el capítulo 8 viste que una CPU solo entiende números. Tu código en C, en Rust o el propio intérprete de Python acaban convertidos en esos números. Pero ¿qué instrucciones salen de un `if`, de un `for` o de `v[i]`? ¿Y por qué el código optimizado parece no tener nada que ver con lo que escribiste?

En este capítulo vas a leer **ensamblador x86-64 real**, el que genera GCC en mi máquina para una suma, un `if`, un bucle y el recorrido de un array: registros, instrucciones, modos de direccionamiento, codificación en bytes y niveles de optimización. Al final escribirás a mano dos programas para la T16. No necesitas escribir ensamblador, pero saber **leerlo** te dice qué hace de verdad tu código.

## Cómo ver el ensamblador que genera un compilador

El **lenguaje ensamblador** es la forma legible del código máquina: una instrucción por línea, con nombres (**mnemónicos**) como `add` en lugar de números. GCC enseña el que genera con la opción `-S`. En todo el libro lo saco así (GCC 16.2, x86-64, Linux):

```bash
gcc -O1 -S -masm=intel -fno-asynchronous-unwind-tables -fcf-protection=none -o - archivo.c
```

- `-O1` activa las optimizaciones básicas. Sin ellas (`-O0`), el código es más largo y menos instructivo; lo verás al final.
- `-masm=intel` pide **sintaxis Intel**. Hay dos formas de escribir ensamblador x86: la de **Intel** (`add eax, 1`: el destino primero) y la de **AT&T** (`addl $1, %eax`: el destino al final). GCC, `objdump` y `gdb` usan AT&T por defecto; los manuales de Intel y AMD, la suya. En este libro, siempre Intel.
- Las otras dos opciones quitan directivas y una instrucción de protección (`endbr64`) que no ayudan a entender el código.

De la salida he quitado las directivas que distraen (`.file`, `.ident`, `.section`, `.type`, `.size`, `.globl`, `.p2align`) y las comillas con las que GCC 16 rodea los nombres de las funciones. Lo que acaba en dos puntos (`.L9:`) es una **etiqueta**: un nombre para una dirección, como en la T16.

!!! nota "Compiler Explorer"
    Para experimentar, usa Compiler Explorer (`godbolt.org`): escribes C, Rust o Go a un lado y ves el ensamblador al otro, con colores que unen cada línea con sus instrucciones, y cambias de compilador y de opciones al momento. Para los ejemplos de este capítulo, pon `-O1 -masm=intel`.

## Los registros de x86-64

La T16 tiene cuatro registros; x86-64 tiene **16 registros de propósito general** de 64 bits, ocho con nombres heredados de los años setenta y ocho numerados:

```text
 64 bits   32 bits bajos   16 bits   8 bits
 rax       eax             ax        al
 rbx       ebx             bx        bl
 rcx       ecx             cx        cl
 rdx       edx             dx        dl
 rsi       esi             si        sil
 rdi       edi             di        dil
 rbp       ebp             bp        bpl
 rsp       esp             sp        spl
 r8 … r15  r8d … r15d      r8w …     r8b …
```

`eax` es la **mitad baja** de `rax`, `ax` sus 16 bits bajos y `al` los 8 bits bajos. Un `int` de C (32 bits) se manipula con `eax`; un `long` o un puntero (64 bits), con `rax`. Una regla de la ISA: **escribir en un registro de 32 bits pone a cero los 32 bits altos** del de 64.

Algunos tienen un papel fijo: `rsp` es el puntero de pila, y la **convención de llamada** System V (la de Linux y macOS en x86-64) dice que los primeros argumentos enteros llegan en `rdi`, `rsi`, `rdx`, `rcx`, `r8` y `r9`, y el resultado se devuelve en `rax`. El capítulo 17 la explica a fondo. Además están `rip`, el contador de programa, y el registro de *flags*, con Z y N (allí, ZF y SF) y algunos más.

## `mov`, `add` y `lea`: una suma

```c
#include <stdio.h>

int suma(int a, int b) {
    return a + b;
}

int main(void) {
    printf("%d\n", suma(2, 3));  // => 5
    printf("%d\n", suma(-8, 3));  // => -5
    return 0;
}
```

Del capítulo 2 ya conoces `main` y `printf`. Lo nuevo es la función: `int suma(int a, int b)` recibe dos `int` y devuelve otro con `return`, como en Python. Su ensamblador:

```asm
suma:
	lea	eax, [rdi+rsi]
	ret
```

`a` llega en `edi` y `b` en `esi`, el resultado tiene que quedar en `eax`, y `ret` vuelve a quien llamó. ¿Y `lea`?

`lea` (*load effective address*) **calcula una dirección y la guarda, sin leer la memoria**: «calcula `rdi + rsi` como si fuera una dirección (los corchetes) y déjalo en `eax`». Con `add`, que suma sobre su primer operando (`add eax, esi` es `eax = eax + esi`), harían falta dos instrucciones: `mov eax, edi` y `add eax, esi`. Los compiladores usan `lea` para sumar continuamente, y también para multiplicar por constantes pequeñas: `x * 5` sale como `lea eax, [rdi+rdi*4]`.

`mov destino, origen` copia un valor entre registros, constantes y memoria; es la instrucción más frecuente. En sintaxis Intel, **el destino va primero**, como en una asignación.

## `cmp` y los saltos condicionales: un `if`

Como en la T16, un `if` se convierte en una comparación que pone los *flags* y un salto condicional que los mira. `cmp a, b` calcula `a - b`, **tira el resultado** y se queda con los *flags* (capítulo 6). Después, un salto condicional (`jcc`) decide:

| Salto | Salta si… (tras `cmp a, b`) |
|---|---|
| `je` / `jne` | `a == b` / `a != b` |
| `jl` / `jg` | `a < b` / `a > b`, con signo |
| `jb` / `ja` | `a < b` / `a > b`, sin signo |
| `js` | el resultado es negativo |
| `jmp` | siempre |

La resta es la misma con y sin signo, pero la lectura de los *flags* no: un `if (x < y)` con `unsigned` se compila con `jb`, y con `int`, con `jl`. Por eso mezclar enteros con y sin signo en una comparación de C da sorpresas (capítulo 2).

```c
#include <stdio.h>

int signo(int x) {
    if (x < 0)
        return -1;
    else if (x == 0)
        return 0;
    return 1;
}

int maximo(int a, int b) {
    if (a > b) {
        return a;
    }
    return b;
}

int main(void) {
    printf("%d %d %d\n", signo(-7), signo(0), signo(42));  // => -1 0 1
    printf("%d\n", maximo(3, 9));  // => 9
    return 0;
}
```

En C, `if (condición) { … } else { … }` funciona como en Python, con paréntesis y llaves en lugar de sangrado (con una sola instrucción, las llaves se pueden omitir). Lo que genera GCC:

```asm
signo:
	mov	eax, -1
	test	edi, edi
	js	.L4
	setne	al
	movzx	eax, al
.L4:
	ret
maximo:
	cmp	edi, esi
	mov	eax, esi
	cmovge	eax, edi
	ret
```

`signo` prepara `-1`; `test edi, edi` (un AND de `x` consigo mismo) pone los *flags* para comparar con 0, y si es negativo (`js`), salta al `ret`. Si no, `setne al` pone `al` a 1 si `x` no era cero, y `movzx` lo extiende a 32 bits: los casos «0» y «1» se resuelven **sin saltar**.

`maximo` no tiene ningún salto: compara, pone `b` en `eax` y `cmovge` (*conditional move if greater or equal*) lo sustituye por `a` si `a >= b`. ¿Por qué evitar saltos? Porque una CPU moderna adivina por dónde irá cada salto antes de saberlo y, si falla, pierde ciclos (capítulo 19).

## Un bucle `for`

```c
#include <stdio.h>

int suma_hasta(int n) {
    int s = 0;
    for (int i = 1; i <= n; i++) {
        s += i;
    }
    return s;
}

int main(void) {
    printf("%d\n", suma_hasta(10));  // => 55
    printf("%d\n", suma_hasta(0));   // => 0
    return 0;
}
```

`for (int i = 1; i <= n; i++)` tiene tres partes: la inicialización, la condición que se comprueba antes de cada vuelta y lo que se hace al final de cada una (`i++` suma 1). Equivale a `for i in range(1, n + 1)`.

```asm
suma_hasta:
	test	edi, edi
	jle	.L10
	add	edi, 1
	mov	eax, 1
	mov	edx, 0
.L9:
	add	edx, eax
	add	eax, 1
	cmp	eax, edi
	jne	.L9
.L7:
	mov	eax, edx
	ret
.L10:
	mov	edx, 0
	jmp	.L7
```

`edi` es `n`, `eax` es `i` y `edx` es `s`:

1. `test` y `jle .L10`: si `n <= 0`, el bucle no se ejecuta; `.L10` pone `s = 0` y va a devolverlo.
2. `edi = n + 1`, `i = 1`, `s = 0`.
3. El bucle (`.L9`): `s += i`, `i += 1` y, si `i != n + 1`, vuelta atrás.
4. `mov eax, edx`: el resultado, donde lo espera quien llamó.

El compilador ha **reescrito** tu bucle: comprueba la condición al principio y luego solo al final de cada vuelta (`i != n + 1`), con un solo salto por vuelta. Y `i` y `s` **no existen en memoria**: viven en registros.

## Recorrer un array: los modos de direccionamiento

Para leer `v[i]` de un array de `int`, la CPU necesita la dirección del elemento: la del principio más `i` por 4 bytes. x86-64 la calcula **dentro de la propia instrucción** con este modo de direccionamiento:

```text
[base + índice * escala + desplazamiento]
   |       |        |           |
registro registro 1, 2, 4 u 8  constante
```

```c
#include <stdio.h>

int elemento(const int *v, long i) {
    return v[i];
}

long suma_array(const int *v, long n) {
    long total = 0;
    for (long i = 0; i < n; i++) {
        total += v[i];
    }
    return total;
}

int main(void) {
    int datos[] = {10, 20, 30, 40};
    printf("%d\n", elemento(datos, 2));     // => 30
    printf("%ld\n", suma_array(datos, 4));  // => 100
    return 0;
}
```

`int datos[] = {10, 20, 30, 40};` crea un **array**: cuatro `int` seguidos en memoria. Al pasarlo a una función se pasa la **dirección** de su primer elemento: `const int *v` es un **puntero** a `int` (`const` promete no modificarlo). Los punteros llegan en el capítulo 13; aquí basta con que `v` es una dirección y `v[i]`, «el `int` que hay `i` posiciones más allá». `long` es un entero de 64 bits y `%ld`, su formato.

```asm
elemento:
	mov	eax, DWORD PTR [rdi+rsi*4]
	ret
suma_array:
	test	rsi, rsi
	jle	.L15
	mov	rax, rdi
	lea	rsi, [rdi+rsi*4]
	mov	edx, 0
.L14:
	movsxd	rcx, DWORD PTR [rax]
	add	rdx, rcx
	add	rax, 4
	cmp	rax, rsi
	jne	.L14
.L12:
	mov	rax, rdx
	ret
.L15:
	mov	edx, 0
	jmp	.L12
```

`elemento` es una instrucción: `[rdi+rsi*4]` es «`v` más `i` por 4», y `DWORD PTR` indica que se leen 4 bytes (`QWORD` serían 8). Calcular la dirección, leer la memoria y dejar el valor en `eax`, todo en una instrucción, es un rasgo CISC; en la T16 harían falta varias.

En `suma_array`, GCC **no** usa `v[i]`: ha convertido el índice en un **puntero que avanza**. `rax` empieza en `v`, `rsi` pasa a ser la dirección del final (`v + n*4`, calculada con `lea`), y cada vuelta lee `[rax]`, suma, avanza 4 bytes y compara con el final. `movsxd` lee 4 bytes y los **extiende con signo** a 64 (capítulo 2), porque `total` es `long`.

Recorrer direcciones consecutivas es el mejor caso para la memoria (capítulo 11): por eso un array de C o un `array.array` se recorren más rápido que una lista de Python, que guarda punteros a objetos dispersos.

## La pila: `push` y `pop`

A veces una función necesita memoria propia: variables que no caben en registros, la dirección de retorno, registros que hay que conservar. Para eso está la **pila**, a la que apunta `rsp`. Como en la T16, **crece hacia abajo**: `push rbp` resta 8 a `rsp` y escribe `rbp` en `[rsp]`; `pop rbp` lee `[rsp]` y suma 8. `call` mete en la pila la dirección de retorno y salta; `ret` la saca y salta a ella: los `CALL` y `RET` de la T16.

Con `-O1`, nuestras funciones no tocaban la pila. Con `-O0`, sí. Esta función

```c
#include <stdio.h>

int cien(void) {
    int s = 0;
    for (int i = 0; i < 100; i++) {
        s += i;
    }
    return s;
}

int main(void) {
    printf("%d\n", cien());  // => 4950
    return 0;
}
```

compilada con `-O0` da:

```asm
cien:
	push	rbp
	mov	rbp, rsp
	mov	DWORD PTR -8[rbp], 0
	mov	DWORD PTR -4[rbp], 0
	jmp	.L2
.L3:
	mov	eax, DWORD PTR -4[rbp]
	add	DWORD PTR -8[rbp], eax
	add	DWORD PTR -4[rbp], 1
.L2:
	cmp	DWORD PTR -4[rbp], 99
	jle	.L3
	mov	eax, DWORD PTR -8[rbp]
	pop	rbp
	ret
```

GCC 16 escribe `-8[rbp]` lo que otras herramientas escriben `[rbp-8]`. Las dos primeras líneas son el **prólogo**: guardar el `rbp` de quien llamó y usarlo como referencia del **marco** de la función (capítulo 17). `s` vive en `[rbp-8]` e `i` en `[rbp-4]`, **en memoria**, y cada vuelta lee y escribe allí: la traducción más literal, la que prefieren los depuradores.

## `-O0`, `-O1`, `-O2`: el código que desaparece

La misma función `cien` con más optimización:

```asm
; -O1
cien:
	mov	eax, 100
.L2:
	sub	eax, 1
	jne	.L2
	mov	eax, 4950
	ret

; -O2
cien:
	mov	eax, 4950
	ret
```

Con `-O1`, GCC ya ha calculado el resultado al compilar, aunque deja un bucle vacío que cuenta de 100 a 0. Con `-O2`, la función entera es «devuelve 4950». Es el **plegado de constantes** llevado al extremo: si todo lo que entra en un cálculo se conoce al compilar, se calcula al compilar. Consecuencias prácticas:

- **Medir código optimizado es traicionero**: si el resultado no se usa o se puede calcular de antemano, el trabajo desaparece (ejercicio 3).
- **Depurar código optimizado confunde**: las variables «no existen» y las líneas se ejecutan en otro orden. Por eso se depura con `-O0` (o `-Og`).
- **El comportamiento indefinido aflora**: el compilador optimiza suponiendo que no hay UB (capítulo 2); si lo hay, `-O0` y `-O2` pueden dar resultados distintos.
- **Cada compilador hace lo suyo**: con `-O2`, Clang convierte `suma_hasta` en la fórmula `n(n+1)/2`; GCC mantiene el bucle.

## Instrucciones de longitud variable

En la T16 cada instrucción ocupa una palabra. En x86-64, **de 1 a 15 bytes**. Para verlo, se compila a un **fichero objeto** (`-c`, capítulo 15) y se desensambla con `objdump`, que enseña los bytes de cada instrucción:

```bash
gcc -O1 -fcf-protection=none -c funciones.c -o funciones.o
objdump -d -M intel funciones.o
```

```text
0000000000000009 <maximo>:
   9:	39 f7                	cmp    edi,esi
   b:	89 f0                	mov    eax,esi
   d:	0f 4d c7             	cmovge eax,edi
  10:	c3                   	ret

0000000000000053 <suma_array>:
  53:	48 85 f6             	test   rsi,rsi
  56:	7e 2b                	jle    83 <suma_array+0x30>
  58:	48 89 f8             	mov    rax,rdi
  5b:	48 8d 34 b7          	lea    rsi,[rdi+rsi*4]
  5f:	ba 00 00 00 00       	mov    edx,0x0
  64:	90                   	nop
  65:	66 66 2e 0f 1f 84 00 	data16 cs nop WORD PTR [rax+rax*1+0x0]
  6c:	00 00 00 00 
  70:	48 63 08             	movsxd rcx,DWORD PTR [rax]
  73:	48 01 ca             	add    rdx,rcx
  76:	48 83 c0 04          	add    rax,0x4
  7a:	48 39 f0             	cmp    rax,rsi
  7d:	75 f1                	jne    70 <suma_array+0x1d>
```

(Es un fragmento: `funciones.c` contiene las funciones de este capítulo.) `ret` es un byte (`c3`); `cmp edi, esi`, dos; `mov edx, 0`, cinco, porque el `0` ocupa cuatro bytes dentro de la instrucción; y el relleno que alinea el bucle es un `nop` («no hacer nada») de **once bytes**. El prefijo `48` indica «operandos de 64 bits»: la huella de cómo AMD extendió en 2003 una ISA de 32 bits sin romperla.

El `jne` de la dirección `7d` son los bytes `75 f1`: `75` es «`jne` con distancia de un byte» y `f1` es `-15` en complemento a dos. El salto es **relativo** a la instrucción siguiente: `0x7f - 15 = 0x70`, el principio del bucle. Como en la T16, `rip` ya apunta a la siguiente instrucción cuando se ejecuta el salto.

La longitud variable da código compacto, pero complica decodificar varias instrucciones a la vez. En ARM64 todas miden **4 bytes**.

## La T16 a mano

Ahora te toca escribir ensamblador a ti, en la T16, haciendo lo que hacía GCC: decidir qué registro guarda cada variable y convertir los bucles en saltos.

**Sumar del 1 al 10**, contando hacia abajo para que el *flag* Z diga cuándo parar:

```text
        LOADI R0, 0      ; R0 = s = 0
        LOADI R1, 10     ; R1 = i = 10
        LOADI R2, 1      ; constante 1 (la T16 no suma inmediatos)
bucle:  ADD R0, R1       ; s += i
        SUB R1, R2       ; i -= 1; Z = 1 si i llega a 0
        JZ fin
        JMP bucle
fin:    OUT R0           ; saca 55
        HALT
```

La T16 no tiene `ADD R0, 1`, así que la constante ocupa un registro, ni «salta si no es cero» (`jne`), así que cada vuelta necesita dos saltos. Contar hacia abajo ahorra la comparación: la resta deja Z a 1 al llegar a 0, como el bucle de `cien` con `-O1`. Se ejecutan 44 instrucciones.

**El máximo de dos números**, guardados en memoria al final del programa:

```text
        LOAD R0, [a]
        LOAD R1, [b]
        MOV R2, R0
        SUB R2, R1       ; R2 = a - b; N = 1 si a < b
        JN b_mayor
        OUT R0           ; a >= b
        HALT
b_mayor: OUT R1
        HALT
a:      .word 7
b:      .word -3
```

`.word` es una **directiva**, no una instrucción: reserva una palabra con ese valor. `a` y `b` son etiquetas de datos; para la CPU no hay diferencia con las de código (capítulo 8). El programa saca 7.

Pero tiene un fallo sutil. Con `a = 30000` y `b = -30000`, `a - b = 60000` no cabe en 16 bits con signo (el máximo es 32767): el patrón resultante se lee como `-5536`, N vale 1 y el programa dice que el mayor es `-30000`. La resta ha **desbordado** y N miente. Por eso x86-64 tiene un *flag* más, **OF** (*overflow*), y `jl` no mira solo el signo: salta si `SF != OF`. La T16, por sencillez, no lo tiene. En el capítulo 10 podrás comprobar este fallo con el emulador.

## Resumen

- El **ensamblador** es la forma legible del código máquina (`gcc -S`, `objdump -d`, Compiler Explorer). Sintaxis **Intel** (la del libro) o **AT&T**.
- x86-64 tiene 16 registros de 64 bits que se usan por partes (`rax`, `eax`, `ax`, `al`). Los argumentos llegan en `rdi`, `rsi`… y el resultado vuelve en `rax`.
- `mov` copia, `add` suma sobre su destino y `lea` calcula direcciones sin leer memoria, lo que sirve para sumar y multiplicar por constantes.
- Un `if` es `cmp` o `test` más un **salto condicional** (con signo, `jl`; sin signo, `jb`), o un `cmov`/`set*` sin saltos. Un bucle es un salto hacia atrás.
- `[base + índice*escala + desplazamiento]` indexa arrays en una instrucción.
- La **pila** crece hacia abajo (`push`, `pop`, `call`, `ret`). Con `-O0` las variables viven en la pila; optimizando, en registros.
- El compilador **reescribe** tu código: pliega constantes, elimina bucles, cambia índices por punteros.
- Las instrucciones x86-64 miden de 1 a 15 bytes; las de ARM64, 4. Los saltos son relativos a la instrucción siguiente.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué GCC usa <code>lea eax, [rdi+rsi]</code> para sumar en lugar de <code>add</code>?</summary>

Porque `add` tiene **dos operandos** y sobrescribe uno: `add eax, esi` es `eax = eax + esi`. Como los sumandos llegan en `edi` y `esi` y el resultado tiene que quedar en `eax`, harían falta dos instrucciones (`mov eax, edi` y `add eax, esi`).

`lea` calcula `base + índice*escala + desplazamiento` con el circuito de direcciones y guarda el número **sin acceder a memoria**, en un destino independiente de las fuentes: la suma sale en una instrucción. Además no toca los *flags*, lo que da libertad al compilador para colocarla, y multiplica de paso por 2, 3, 4, 5, 8 o 9 (`[rdi+rdi*4]` es `x*5`).
</details>

<details class="ej" markdown="1">
<summary>2. Escribe para la T16 un programa que multiplique 6 por 7 sumando (sin <code>MUL</code>)</summary>

El patrón de la suma del 1 al 10: un acumulador, un contador que baja y la constante 1 en un registro.

```text
        LOADI R0, 0      ; resultado
        LOADI R1, 6      ; lo que se suma
        LOADI R2, 7      ; cuántas veces
        LOADI R3, 1
bucle:  ADD R0, R1       ; resultado += 6
        SUB R2, R3       ; Z = 1 al llegar a 0
        JZ fin
        JMP bucle
fin:    OUT R0           ; saca 42
        HALT
```

Falla si el número de veces es 0: suma una vez antes de comprobar, y `0 - 1` da `65535`, así que daría casi 65.536 vueltas. Es el caso que GCC resolvía en `suma_hasta` con `test` y `jle` antes de entrar. En la T16, como `MOV` no cambia los *flags*, se puede poner justo antes de `bucle:` un `ADD R2, R0` (suma 0, porque `R0` aún vale 0, y pone Z si `R2` es 0) seguido de `JZ fin`. En el capítulo 10 podrás comprobarlo.
</details>

<details class="ej" markdown="1">
<summary>3. Un compañero mide en C cuánto tarda una función que suma un millón de números y, con <code>-O2</code>, le sale 0 nanosegundos. ¿Qué ha pasado?</summary>

El compilador ha **eliminado el trabajo**. Si los números se conocen al compilar (un bucle de 0 a 999.999), GCC calcula la suma de antemano, como en `cien`. Y si el resultado no se usa, el cálculo entero desaparece: el estándar de C solo obliga a respetar los efectos observables, y una suma que nadie mira no lo es.

Para medir de verdad, los datos tienen que venir de fuera y el resultado tiene que usarse (imprimirlo). Y mira el ensamblador: si el bucle no está, no mides lo que crees.
</details>
