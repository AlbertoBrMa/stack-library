# Las llamadas a función

Llamar a una función es lo más normal del mundo: `total = calcular(precio, iva)`. Pero la CPU no sabe qué es una función. Solo tiene un contador de programa que avanza, saltos y unos pocos registros (capítulos 8 y 9). Una llamada, vista desde abajo, es un salto a otro trozo de código con un problema añadido: **hay que volver**, al sitio exacto de donde se salió, con el resultado y sin haber estropeado nada de lo que el llamador estaba usando. Y eso tiene que funcionar aunque la función se llame a sí misma mil veces.

Este capítulo explica cómo se resuelve (la pila, los marcos y la convención de llamada de x86-64 con el ensamblador real de GCC) y sus consecuencias: el *stack overflow* en C y el `RecursionError` de Python, los desbordamientos de buffer como vulnerabilidad y la recursión de cola. Al final, lo mismo en la CPU de juguete T16.

## Qué necesita una llamada

Cuando `main` llama a `calcular(precio, iva)` hay que: **pasar los argumentos** a un sitio acordado; **saltar** al código de `calcular`; **recordar a dónde volver** (`calcular` puede llamarse desde cien sitios); dar **espacio a sus variables locales**, que solo existen mientras dura la llamada; **no pisar** los valores que `main` tenía en registros; y **devolver el resultado** en un sitio acordado.

La dirección de vuelta podría guardarse en una variable fija por función, y así lo hacían algunas máquinas antiguas. Pero entonces una función no podría llamarse a sí misma: la segunda llamada pisaría la vuelta de la primera. La recursión exige que cada **llamada en curso** tenga su propio espacio, y la estructura que lo da es la pila.

## La pila de llamadas y los marcos

La **pila** (*stack*) es una zona de memoria del proceso que funciona como una pila de platos: lo último que entra es lo primero que sale. El registro `rsp` (*stack pointer*) apunta a su cima, y en x86-64, como en la T16, **crece hacia abajo**: meter algo resta de `rsp`. Cada llamada en curso ocupa un trozo de pila llamado **marco** (*stack frame*) con su dirección de vuelta, los registros que ha guardado y sus variables locales. Como las llamadas se anidan perfectamente (la última en empezar es la primera en terminar), una pila es justo lo que hace falta.

`call destino` mete en la pila la dirección de la instrucción **siguiente** (resta 8 a `rsp` y escribe ahí) y salta; `ret` saca esa dirección y salta a ella. `ret` no sabe de dónde vino: salta a lo que haya en la cima. Si alguien ha escrito encima de la dirección de vuelta, salta a donde no debe (lo verás con el *buffer overflow*).

## La convención de llamada System V AMD64

Que dos funciones compiladas por separado, incluso en lenguajes distintos, se entiendan exige un acuerdo: la **convención de llamada**, parte de la ABI (capítulo 15). En Linux, macOS y los BSD sobre x86-64 es la **System V AMD64 ABI**. Para enteros y punteros:

| Qué | Dónde |
|---|---|
| Argumentos 1 a 6 | `rdi`, `rsi`, `rdx`, `rcx`, `r8`, `r9` |
| Argumentos 7 en adelante | en la pila, el 7.º en la dirección más baja |
| Valor de retorno | `rax` |
| Los conserva quien es llamado (*callee-saved*) | `rbx`, `rbp`, `r12`–`r15` (y `rsp`) |
| Puede machacarlos quien es llamado (*caller-saved*) | `rax`, `rcx`, `rdx`, `rsi`, `rdi`, `r8`–`r11` |
| Alineación | `rsp` múltiplo de 16 justo antes de cada `call` |

Los flotantes van en `xmm0`–`xmm7`. Windows x64 usa otro acuerdo (`rcx`, `rdx`, `r8`, `r9`) y ARM64 usa `x0`–`x7`. Para verlo con código real, `ocho` y `doble` van en otro fichero, así que el compilador no ve su código y tiene que seguir la convención al pie de la letra:

```c
// archivo: aux.c
long ocho(long a, long b, long c, long d, long e, long f, long g, long h) {
    return a + b + c + d + e + f + g + h;
}

long doble(long x) {
    return 2 * x;
}
```

```c
// con: aux.c
#include <stdio.h>

// Definidas en aux.c: al compilar este fichero, el compilador no ve su código.
long ocho(long a, long b, long c, long d, long e, long f, long g, long h);
long doble(long x);

long suma_dobles(long a, long b) {
    long da = doble(a);
    long db = doble(b);
    return da + db;
}

int main(void) {
    printf("%ld\n", ocho(1, 2, 3, 4, 5, 6, 7, 8));  // => 36
    printf("%ld\n", suma_dobles(10, 20));  // => 60
    return 0;
}
```

`long` es un entero de 64 bits en Linux x86-64, y `%ld` lo imprime. Con GCC 16 (`-O1 -S -masm=intel -fno-asynchronous-unwind-tables -fcf-protection=none`, sin las directivas), así llama `main` a `ocho`:

```asm
"main":
	push	rbx
	push	8
	push	7
	mov	r9d, 6
	mov	r8d, 5
	mov	ecx, 4
	mov	edx, 3
	mov	esi, 2
	mov	edi, 1
	call	"ocho"@PLT
	mov	rsi, rax
	...
```

Los seis primeros van a sus registros (escribir `edi`, la mitad baja de `rdi`, pone a cero la alta: capítulo 9). El 7 y el 8 van a la pila con `push`, primero el último. Y así los recoge `ocho`:

```asm
"ocho":
	add	rdi, rsi
	add	rdi, rdx
	add	rdi, rcx
	add	rdi, r8
	lea	rax, [rdi+r9]
	add	rax, QWORD PTR 8[rsp]
	add	rax, QWORD PTR 16[rsp]
	ret
```

Al entrar en `ocho`, `[rsp]` es la dirección de vuelta que dejó `call`, `[rsp+8]` el 7.º argumento y `[rsp+16]` el 8.º. El resultado queda en `rax`.

## Quién guarda qué: registros y alineación

`suma_dobles` necesita conservar `b` mientras llama a `doble(a)`, pero `doble` puede machacar `rsi` (*caller-saved*). Solución: usar registros que `doble` está obligada a respetar, guardando antes sus valores antiguos, porque `suma_dobles` también tiene que respetarlos ante quien la llamó:

```asm
"suma_dobles":
	push	r14          ; guarda los registros callee-saved que va a usar
	push	rbx
	sub	rsp, 8       ; alinea la pila a 16 antes del call
	mov	r14, rsi     ; b, a salvo en r14
	call	"doble"@PLT  ; doble(a): a ya está en rdi
	mov	rbx, rax     ; da, a salvo en rbx
	mov	rdi, r14
	call	"doble"@PLT  ; doble(b)
	add	rbx, rax
	mov	rax, rbx     ; resultado en rax
	add	rsp, 8
	pop	rbx          ; restaura en orden inverso
	pop	r14
	ret
```

(Los comentarios son míos.) El reparto mitad y mitad permite que las funciones pequeñas, como `ocho` o `doble`, no guarden nada. Y el `sub rsp, 8`: la ABI exige que `rsp` sea múltiplo de 16 justo antes de cada `call`. Al entrar, `call` acaba de meter 8 bytes, así que `rsp` está desalineado en 8; los dos `push` suman 16 y el `sub rsp, 8` lo alinea. Hay instrucciones SIMD (capítulo 19) que exigen datos alineados a 16 en la pila: con la pila desalineada, una función de biblioteca puede morir con un *segfault* que no tiene nada que ver con su código.

## Recursión: el factorial con su pila

Con todo esto, la recursión no tiene nada de mágico. Cada llamada es una llamada más, con su propio marco:

```c
#include <stdio.h>

long factorial(long n) {
    if (n <= 1) {
        return 1;
    }
    return n * factorial(n - 1);
}

int main(void) {
    printf("%ld\n", factorial(5));  // => 120
    return 0;
}
```

Con GCC 16 y `-O0`, la versión más literal:

```asm
"factorial":
	push	rbp
	mov	rbp, rsp
	sub	rsp, 16
	mov	QWORD PTR -8[rbp], rdi
	cmp	QWORD PTR -8[rbp], 1
	jg	.L2
	mov	eax, 1
	jmp	.L3
.L2:
	mov	rax, QWORD PTR -8[rbp]
	sub	rax, 1
	mov	rdi, rax
	call	"factorial"
	imul	rax, QWORD PTR -8[rbp]
.L3:
	leave
	ret
```

Las tres primeras líneas son el **prólogo**: guardar el `rbp` del llamador, apuntar `rbp` a la base del marco y reservar 16 bytes de locales. `n` se guarda en `[rbp-8]`, porque `rdi` se reutiliza para pasar `n - 1`. `leave` deshace el prólogo. En el momento de máxima profundidad:

![La pila de x86-64 en el momento de máxima profundidad de factorial(5), con las direcciones altas arriba y las bajas abajo. Arriba, el marco de main. Debajo empieza el marco de factorial(5), de 32 bytes: dirección de vuelta a main, rbp de main, n = 5 en [rbp-8] y relleno. Después, los marcos de factorial(4), (3) y (2), resumidos. Abajo, el marco de factorial(1), también de 32 bytes: vuelta a factorial(2) (al imul), rbp de factorial(2), n = 1 en [rbp-8] y relleno; rsp apunta al final de ese relleno, la dirección más baja en uso.](figures/17-factorial-frames.svg "Los marcos de factorial en la pila, de main a factorial(1)")

Cada marco ocupa 32 bytes. `factorial(1)` devuelve 1 en `rax`, `ret` vuelve al `imul` de `factorial(2)`, que multiplica por su `n` (que sigue en su marco), y así hasta `main`. Con `-O1`, GCC se ahorra `rbp` y conserva `n` en `rbx` a través de la llamada recursiva (guardándolo antes con `push rbx`, porque es *callee-saved*).

## Stack overflow

La pila no es infinita. En Linux, la del hilo principal tiene el límite de `ulimit -s` (en kilobytes; en mi máquina, 8192, es decir, 8 MiB). Por debajo hay una zona sin mapear: cuando una recursión la alcanza, la escritura provoca un fallo de página que el sistema operativo no puede atender (capítulo 14) y el proceso recibe la señal SIGSEGV. Eso es un ***stack overflow***.

Este programa (no se ejecuta en el comprobador, porque muere a propósito) intenta anidar cien millones de llamadas. `char relleno[100]` es un array de 100 bytes en el marco, y `fprintf(stderr, …)` escribe en la salida de errores, que no se queda en un buffer y por eso se ve aunque el programa muera:

```c
// solo-compilar
#include <stdio.h>

long profundidad = 0;

void baja(long pendientes) {
    char relleno[100];  // 100 bytes de variables locales
    relleno[0] = (char)pendientes;
    profundidad++;
    if (profundidad % 20000 == 0) {
        fprintf(stderr, "profundidad %ld\n", profundidad);
    }
    if (pendientes > 0) {
        baja(pendientes - 1);
    }
    relleno[1] = relleno[0];  // trabajo después de volver
}

int main(void) {
    baja(100000000);  // cien millones de llamadas anidadas
    return 0;
}
```

Compilado con GCC 16 y `-O0`:

```text
$ ./desborda; echo "exit: $?"
profundidad 20000
profundidad 40000
bash: line 1: 372387 Segmentation fault         (core dumped) ./desborda
exit: 139
$ ulimit -s 16384; ./desborda 2>&1 | tail -1
profundidad 100000
```

El marco de `baja` ocupa 144 bytes (128 que reserva el prólogo, más el `rbp` guardado y la dirección de vuelta), y 8 MiB / 144 da unas 58.000 llamadas; imprimiendo cada mil, el último mensaje es «profundidad 58000». Con el doble de pila llega al doble. El código de salida 139 es 128 + 11, y 11 es el número de SIGSEGV. El mensaje es el mismo que el de un puntero mal usado: para el sistema operativo, salirse de la pila es leer una dirección prohibida. Y los hilos tienen pilas más pequeñas que el principal, así que una recursión que funciona en tu *script* puede reventar en un servidor con hilos.

## RecursionError: la pila de Python

Python no te deja llegar al *segfault*: lanza `RecursionError` mucho antes, por un límite propio.

```python
import sys

def cuenta(n):
    return 0 if n == 0 else 1 + cuenta(n - 1)

print(sys.getrecursionlimit())  # => 1000
try:
    cuenta(5000)
except RecursionError as error:
    print(error)  # => maximum recursion depth exceeded
```

¿Por qué tan bajo? Antes, cada llamada de Python a Python anidaba llamadas en C dentro del intérprete y consumía pila de C: sin límite, una recursión infinita mataba el proceso con un *segfault*. Desde la 3.11, CPython guarda los marcos de Python en una zona propia del *heap* y esas llamadas ya no gastan pila de C, así que puedes subir el límite sin romper nada:

```python
sys.setrecursionlimit(200_000)
print(cuenta(100_000))  # => 100000
sys.setrecursionlimit(1000)
```

La pila de C sigue limitando cuando hay código C de por medio, como el codificador JSON recorriendo una estructura muy anidada. En mis pruebas con 3.14 y 3.15, CPython comprueba cuánta pila de C queda y lanza un `RecursionError` con otro mensaje:

```text
>>> d = []
>>> for _ in range(100_000): d = [d]
>>> json.dumps(d)
RecursionError: Stack overflow (used 8148 kB) while encoding a JSON object
```

En una API, un JSON anidado diez mil niveles es una forma barata de tumbar un servicio que lo procese recursivamente.

## Buffer overflow en la pila: canarios y NX

Las locales y la dirección de vuelta viven juntas en la pila. Si un programa escribe en un array local más de lo que cabe, sigue hacia direcciones más altas, hasta **la dirección de vuelta**. `strcpy(destino, origen)`, de `<string.h>`, copia una cadena sin mirar el tamaño del destino:

```c
#include <stdio.h>
#include <string.h>

void saluda(const char *nombre) {
    char buffer[16];
    strcpy(buffer, nombre);  // copia sin mirar el tamaño de buffer
    printf("Hola, %s\n", buffer);
}

int main(int argc, char *argv[]) {
    saluda(argc > 1 ? argv[1] : "Ana");  // => Hola, Ana
    return 0;
}
```

`argc` y `argv` son los argumentos de la línea de órdenes; sin argumentos, saluda a «Ana». Pasarle 48 letras `A` es **comportamiento indefinido** (escribir fuera de un array), así que lo que ocurra depende del compilador y de las opciones. En mi máquina, con GCC 16 y Clang 23 a `-O0`:

```text
$ ./canario AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA; echo "exit: $?"
*** stack smashing detected ***: terminated
bash: line 1: 374275 Aborted                    (core dumped) ./canario AAAA…
exit: 134
$ ./canario-sin-proteccion AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA; echo "exit: $?"
bash: line 1: 374280 Segmentation fault         (core dumped) ./canario-sin-proteccion AAAA…
exit: 139
```

(He recortado las `A`; el «Hola» no sale porque, con la salida redirigida, se queda en un buffer que muere con el proceso.) El segundo se compiló con `-fno-stack-protector`: `buffer` está en `[rbp-16]` y la dirección de vuelta en `[rbp+8]`, así que los bytes 24 a 31 de la copia la dejan valiendo `0x4141414141414141` (la `A` es `0x41`) y `ret` salta ahí. Un atacante no escribe letras `A`, sino la dirección de un código que le interese: es el ataque clásico de *stack smashing*. Las defensas:

- **Canarios** (`-fstack-protector`). El compilador coloca, entre las locales y la dirección de vuelta, un valor aleatorio elegido al arrancar el proceso, y lo comprueba antes de `ret`: si ha cambiado, llama a `__stack_chk_fail` y aborta. En el ensamblador lo reconoces por `mov rax, QWORD PTR fs:40`. GCC y Clang de mi distribución activan `-fstack-protector-strong` por defecto; es una decisión de la distribución, no del compilador.
- **NX** (*no execute*). Las páginas de la pila se marcan como no ejecutables (capítulo 14), así que el atacante no puede meter su código en el buffer y saltar a él.
- **ASLR**. Las direcciones cambian en cada ejecución (capítulo 13), así que el atacante no sabe a dónde saltar.

Ninguna es perfecta, pero juntas encarecen mucho el ataque. La defensa de verdad es no escribir fuera de un array: funciones con tamaño (`snprintf`) o lenguajes que lo comprueban, como Python o Rust.

## Recursión de cola

Una llamada es **de cola** cuando es lo último que hace la función: `return f(x)`, sin nada que hacer después. En ese caso, el marco del llamador ya no hace falta, y el compilador puede **reutilizarlo** y cambiar `call` por `jmp`: la recursión se convierte en un bucle y no gasta pila. `factorial` no es de cola (tras volver hay que multiplicar), pero GCC con `-O2` es lo bastante listo para reescribirla con un acumulador y convertirla en bucle:

```asm
"factorial":
	mov	eax, 1
	cmp	rdi, 1
	jle	.L1
.L2:
	imul	rax, rdi
	sub	rdi, 1
	cmp	rdi, 1
	jne	.L2
.L1:
	ret
```

Ni un `call`. Pero es una optimización, no una garantía: el estándar de C no la exige, con `-O0` no ocurre y un cambio pequeño puede impedirla. Scheme sí la garantiza en su especificación.

**Python no la hace, a propósito.** Guido van Rossum lo explicó en 2009: eliminar marcos borraría información de los *tracebacks*, y prefiere que la recursión no sea la forma idiomática de iterar en Python. Si tu función recursiva puede ir muy hondo (recorrer un árbol de dependencias, un JSON anidado), conviértela en un bucle con una pila explícita (una lista a la que haces `append` y `pop`). Es exactamente lo que hace la CPU, pero con la memoria del *heap*, que es mucho más grande.

## La misma idea en la T16

La T16 (capítulos 8 y 10) tiene lo mínimo: `CALL dir` guarda en la pila el `PC` (que ya apunta a la instrucción siguiente) y salta; `RET` lo saca y salta a él; `PUSH` y `POP` meten y sacan registros. `SP` empieza en 256 y la pila crece hacia abajo. La convención la inventamos: argumento y resultado en `R0`, y cada función guarda en la pila lo que necesite conservar.

Este programa calcula 4! con recursión:

```text
        LOADI R0, 4      ; 0: n = 4
        CALL fact        ; 1
        OUT R0           ; 2: saca 24
        HALT             ; 3
fact:                    ; recibe n en R0, devuelve n! en R0
        LOADI R1, 1      ; 4
        SUB R1, R0       ; 5: R1 = 1 - n (negativo si n > 1)
        JN recursivo     ; 6
        LOADI R0, 1      ; 7: caso base: 1
        RET              ; 8
recursivo:
        PUSH R0          ; 9: guarda n en la pila
        LOADI R1, 1      ; 10
        SUB R0, R1       ; 11: R0 = n - 1
        CALL fact        ; 12: R0 = (n - 1)!
        POP R1           ; 13: recupera n
        MUL R0, R1       ; 14: R0 = n * (n - 1)!
        RET              ; 15
```

Cada nivel deja dos palabras: la vuelta (que mete `CALL`) y su `n` (que mete `PUSH R0`, porque `R0` se reutiliza para pasar `n - 1`), igual que `factorial` guardaba `n` en `[rbp-8]`. En el momento más profundo, recién entrado en `fact` con `n = 1`, `SP` vale 249 y la pila es esta:

![La pila de la T16 en el momento más profundo, de la dirección 255 (arriba) a la 249 (abajo). 255: valor 2, vuelta a main (tras CALL en 1). 254: valor 4, n del primer nivel. 253: valor 13, vuelta a fact (tras CALL en 12). 252: valor 3, n del segundo nivel. 251: valor 13, vuelta a fact. 250: valor 2, n del tercer nivel. 249: valor 13, vuelta a fact; SP apunta a esta dirección.](figures/17-t16-stack.svg "La pila de la T16 con SP en 249")

Al volver, cada `POP R1` recupera su `n` y `MUL` multiplica: 1, 2, 6 y 24. El programa termina con `SP` otra vez en 256 y la salida `[24]`, tras 38 instrucciones más el `HALT` (lo comprobé con el emulador del capítulo 10, en la versión compacta del capítulo 18). Con 256 palabras de memoria, una recursión de un centenar de niveles pisaría el propio programa, y nada lo detectaría: una máquina real necesita la MMU para convertir ese error en un fallo limpio.

## Resumen

- La pila da a cada llamada en curso su propio **marco** (vuelta, registros guardados, locales); por eso funciona la recursión. En x86-64 y en la T16 crece hacia abajo.
- `call` apila la dirección de vuelta y salta; `ret` la desapila y salta a ella, sin comprobar nada.
- System V AMD64: argumentos en `rdi`, `rsi`, `rdx`, `rcx`, `r8`, `r9` y luego en la pila; retorno en `rax`; `rbx`, `rbp` y `r12`–`r15` los conserva quien es llamado; `rsp` alineado a 16 antes de cada `call`.
- Un *stack overflow* es salirse del límite de la pila (8 MiB por defecto en mi Linux): termina en SIGSEGV, código 139.
- Python limita la recursión (1000 por defecto) y lanza `RecursionError`; desde la 3.11 sus marcos no gastan pila de C, pero el código C que recursa sí.
- Escribir fuera de un array local puede sobrescribir la dirección de vuelta; canarios, NX y ASLR lo dificultan, no lo hacen imposible.
- La recursión de cola se puede convertir en bucle; GCC lo hace con `-O2`, pero C no lo garantiza y Python no lo hace.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Una función recibe 10 argumentos <code>long</code>. ¿Dónde encuentra el 1.º, el 6.º y el 9.º según System V AMD64? ¿Por qué los argumentos de la pila se meten del último al primero?</summary>

El 1.º en `rdi` y el 6.º en `r9`. Del 7.º al 10.º van a la pila, metidos del 10.º al 7.º, y luego `call` mete la vuelta: al entrar, `[rsp]` es la vuelta, `[rsp+8]` el 7.º, `[rsp+16]` el 8.º y `[rsp+24]` el 9.º.

Al revés para que el 7.º quede siempre en la misma posición, justo encima de la vuelta, sin depender de cuántos argumentos haya. Eso permite funciones con número variable de argumentos, como `printf`: lee el formato y, según lo que diga, va a buscar los demás.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe en C la suma de los números de 1 a <code>n</code> de forma recursiva y con un bucle, comprueba que dan lo mismo con <code>n = 10000</code> y explica qué versión puede reventar la pila con <code>-O0</code>.</summary>

```c
#include <stdio.h>

long suma_rec(long n) {
    if (n == 0) {
        return 0;
    }
    return n + suma_rec(n - 1);
}

long suma_bucle(long n) {
    long total = 0;
    for (long i = 1; i <= n; i++) {
        total += i;
    }
    return total;
}

int main(void) {
    printf("%ld\n", suma_rec(10000));  // => 50005000
    printf("%ld\n", suma_bucle(10000));  // => 50005000
    return 0;
}
```

La recursiva gasta un marco por nivel, de unas pocas decenas de bytes con `-O0`: 10.000 niveles caben en 8 MiB, pero con un millón se sale de la pila y muere con SIGSEGV (lo probé: código 139). La del bucle usa un solo marco para cualquier `n`. Con `-O2`, GCC probablemente convierta la recursiva en bucle, pero no puedes contar con ello.
</details>

<details class="ej" markdown="1">
<summary>3. Tu servicio recorre recursivamente un JSON de configuración que suben los clientes y, con un fichero concreto, el proceso muere sin <i>traceback</i>. ¿Qué sospechas y cómo lo arreglas?</summary>

Sospecha: un JSON muy anidado. En Python puro saldría un `RecursionError` con *traceback*; morir sin él apunta a recursión en **código C** (un analizador nativo, una extensión) que agota la pila de C y recibe SIGSEGV (código 139, o «señal 11» en el contenedor). Con hilos, la pila es más pequeña y se llega antes.

Arreglos: **limitar la profundidad** de lo que aceptas (rechazar con un 400 un JSON de más de, por ejemplo, 64 niveles: es una entrada no confiable y la profundidad es una forma de denegación de servicio), y recorrer la estructura **con un bucle y una pila explícita** (una lista en el *heap*). Subir `sys.setrecursionlimit` no arregla nada si el problema está en la pila de C.
</details>
