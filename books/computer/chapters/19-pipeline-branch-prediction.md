# El *pipeline* y la predicción de saltos

Hasta ahora has visto la CPU como en el capítulo 8: busca una instrucción, la decodifica, la ejecuta y pasa a la siguiente. La T16 del capítulo 10 funciona así, y es un buen modelo para entender *qué* hace una CPU, pero no *cuánto tarda*. Un núcleo a 5 GHz tiene 0,2 ns por ciclo y, aun así, en este capítulo vas a ver un bucle que hace una suma cada 0,17 ns (menos de un ciclo) y otro, casi idéntico al de al lado, que tarda 3,3 ns por elemento. La diferencia no está en lo que hacen, sino en si la CPU puede **adelantarse** a ellos.

Al terminar entenderás el *pipeline*, la ejecución fuera de orden, por qué un `if` impredecible cuesta caro, qué son las instrucciones vectoriales (SIMD) que usan NumPy y las bases de datos, y de dónde salió Spectre.

## La lavandería: hacer varias cosas a medias

En una lavandería, cada colada pasa 30 minutos en la lavadora, 30 en la secadora y 30 en la mesa de planchar. Una colada tras otra, cuatro tardan 360 minutos. Pero cuando la primera pasa a la secadora, la segunda ya puede entrar en la lavadora:

```text
minuto:     0    30   60   90   120  150
colada 1:  [lav][sec][pla]
colada 2:       [lav][sec][pla]
colada 3:            [lav][sec][pla]
colada 4:                 [lav][sec][pla]
```

Las cuatro terminan en 180 minutos. Cada colada **sigue tardando 90 minutos** (la *latencia* no mejora), pero con el circuito lleno **sale una cada 30** (el *rendimiento* o *throughput* se triplica). Eso es la **segmentación** o ***pipeline***: dividir un trabajo en etapas y tener cada etapa ocupada con un trabajo distinto.

## El *pipeline* de una CPU

El ciclo del capítulo 8 se presta a lo mismo. El modelo clásico de los libros de texto tiene cinco etapas, separadas por registros que guardan los resultados intermedios:

| Etapa | Qué hace |
|---|---|
| **F** (*fetch*) | lee la instrucción (de la caché L1i) y avanza el PC |
| **D** (*decode*) | decodifica y lee los registros de origen |
| **X** (*execute*) | la ALU calcula (o calcula la dirección de un acceso) |
| **M** (*memory*) | lee o escribe en memoria, si hace falta |
| **W** (*write back*) | escribe el resultado en el registro de destino |

```text
ciclo:     1  2  3  4  5  6  7  8
instr 1:   F  D  X  M  W
instr 2:      F  D  X  M  W
instr 3:         F  D  X  M  W
instr 4:            F  D  X  M  W
```

Cada instrucción sigue necesitando cinco ciclos, pero a partir del quinto termina una por ciclo. Y como cada etapa hace menos trabajo, su ruta crítica es más corta y el reloj puede ir más rápido (capítulo 7). Las CPU actuales tienen bastantes más etapas; la T16, ninguna.

## Los riesgos: cuando el *pipeline* se atasca

Las instrucciones, a diferencia de las coladas, no siempre son independientes. Hay dos problemas, llamados **riesgos** (*hazards*).

**Dependencias de datos.** En x86-64 (capítulo 9):

```asm
add rax, rbx        ; rax = rax + rbx
sub rcx, rax        ; necesita el rax nuevo
```

La segunda quiere leer `rax` en su etapa D, pero la primera no lo escribe hasta su etapa W. O se espera (se insertan «burbujas», ciclos vacíos) o se **adelanta** (*forwarding*): un cable lleva el resultado de la ALU directamente a su entrada. Así, las dependencias entre operaciones de la ALU apenas cuestan; las que esperan a una carga que falla en la caché (capítulo 11), sí.

**Saltos.** Un `jne` decide en la etapa X si salta, pero para entonces la etapa F ya ha buscado las instrucciones siguientes. ¿Cuáles? No se sabe hasta resolver el salto. Volveremos a esto enseguida.

## Superescalar y fuera de orden

Un *pipeline* sencillo termina, como mucho, una instrucción por ciclo. Las CPU actuales van más allá:

- **Superescalar**: varias ALU, varias unidades de carga y de coma flotante, que lanzan varias instrucciones independientes en el mismo ciclo.
- **Fuera de orden** (*out-of-order*): leen por delante una **ventana** de cientos de instrucciones y lanzan cada una en cuanto tiene sus operandos, aunque otras anteriores sigan esperando. Mientras una carga espera a la RAM, avanza todo lo que no depende de ella. Al final, el **retiro** confirma los resultados **en el orden del programa**: desde fuera parece que todo pasó en orden.

Dos trucos lo hacen posible. Las **micro-operaciones**: el núcleo traduce cada instrucción x86-64 (algunas, como `add QWORD PTR [rbp-16], rax`, leen, suman y escriben) en operaciones sencillas de estilo RISC (capítulo 8), que son las que se reordenan. Y el **renombrado de registros**: hay 16 registros enteros visibles, pero cientos **físicos**, y cada escritura en `rax` recibe uno nuevo. Así desaparecen las dependencias falsas («los dos usan el nombre `rax`») y quedan solo las verdaderas.

Consecuencia: **la velocidad de un bucle la marcan sus cadenas de dependencias**. Este programa suma 4.096 `double` 20.000 veces con un acumulador y luego con cuatro:

```c
// cc: -O2
#include <stdio.h>
#include <time.h>

#define N 4096
#define VUELTAS 20000

static double v[N];

int main(void) {
    for (int i = 0; i < N; i++) v[i] = i * 0.5;
    double a = 0, b0 = 0, b1 = 0, b2 = 0, b3 = 0;
    clock_t t0 = clock();
    for (int r = 0; r < VUELTAS; r++)
        for (int i = 0; i < N; i++) a += v[i];        // una cadena
    clock_t t1 = clock();
    for (int r = 0; r < VUELTAS; r++)
        for (int i = 0; i < N; i += 4) {               // cuatro cadenas
            b0 += v[i]; b1 += v[i + 1]; b2 += v[i + 2]; b3 += v[i + 3];
        }
    clock_t t2 = clock();
    double ns = 1e9 / CLOCKS_PER_SEC / ((double)N * VUELTAS);
    printf("un acumulador:       %.3f ns por suma\n", (t1 - t0) * ns);
    printf("cuatro acumuladores: %.3f ns por suma\n", (t2 - t1) * ns);
    printf("mismo resultado: %s\n", a == b0 + b1 + b2 + b3 ? "sí" : "no");
    return 0;
}
```

Lo nuevo de C: `static` fuera de una función deja la variable en la zona de datos, no en la pila; `clock()` (de `<time.h>`) da el tiempo de CPU consumido, en unidades de `1/CLOCKS_PER_SEC` segundos; un `for` sin llaves repite solo la instrucción siguiente. En mi máquina (Ryzen 7 7800X3D, GCC 16, `-O2`):

```text
un acumulador:       0.688 ns por suma
cuatro acumuladores: 0.172 ns por suma
mismo resultado: sí
```

Mismas sumas sobre los mismos 32 KiB (caben en la L1). Con un acumulador, cada suma espera a la anterior: unos 3 ciclos, lo que tarda una suma de coma flotante en salir de su unidad (su **latencia**). Con cuatro cadenas independientes, la CPU lleva cuatro sumas a la vez. El compilador no hace este cambio solo porque con `double`, `(a + b) + c` no siempre es igual que `a + (b + c)` (capítulo 3), y C le prohíbe cambiar el resultado; aquí coincide porque todas las sumas son exactas.

## Predicción de saltos

Con cientos de instrucciones en vuelo y un salto cada pocas, esperar a resolver cada salto dejaría la ventana vacía. Así que la CPU **adivina**: el **predictor de saltos** decide, al buscar el salto, si se tomará y a dónde, y la CPU sigue por ese camino. Es la **ejecución especulativa**. Si acierta, no se pierde nada. Si falla, al resolverse el salto hay que **tirar** lo ejecutado por el camino equivocado (nunca llegó a retirarse) y volver a llenar el *pipeline*: decenas de ciclos perdidos.

Un predictor sencillo que funciona bien es un **contador de saturación de 2 bits** por salto: vale de 0 a 3 (2 y 3 predicen «salta»), sube cuando el salto se toma y baja cuando no. Con dos fallos seguidos para cambiar de opinión, la salida de un bucle no estropea la predicción siguiente. Los predictores reales miran además la **historia** de los últimos saltos, con un contador por historia:

```python
import random

def acierto_contador(saltos):
    contador, aciertos = 2, 0
    for salta in saltos:
        aciertos += (contador >= 2) == salta
        contador = min(contador + 1, 3) if salta else max(contador - 1, 0)
    return aciertos / len(saltos)

def acierto_con_historia(saltos, bits=8):
    contadores = [2] * (2 ** bits)
    historia, aciertos = 0, 0
    for salta in saltos:
        c = contadores[historia]
        aciertos += (c >= 2) == salta
        contadores[historia] = min(c + 1, 3) if salta else max(c - 1, 0)
        historia = ((historia << 1) | salta) & (2 ** bits - 1)
    return aciertos / len(saltos)

azar = random.Random(42)
valores = [azar.randrange(256) for _ in range(100_000)]
desordenado = [x >= 128 for x in valores]          # el «if x >= 128»
ordenado = [x >= 128 for x in sorted(valores)]
alterno = [i % 2 == 0 for i in range(100_000)]     # sí, no, sí, no…
bucle = [i % 8 != 7 for i in range(100_000)]       # bucle de 8 vueltas

print(f"{acierto_contador(desordenado):.1%}", f"{acierto_con_historia(desordenado):.1%}")  # => 50.0% 50.1%
print(f"{acierto_contador(ordenado):.1%}", f"{acierto_con_historia(ordenado):.1%}")  # => 100.0% 100.0%
print(f"{acierto_contador(alterno):.1%}", f"{acierto_con_historia(alterno):.1%}")  # => 50.0% 100.0%
print(f"{acierto_contador(bucle):.1%}", f"{acierto_con_historia(bucle):.1%}")  # => 87.5% 100.0%
```

La `historia` guarda en 8 bits los últimos resultados y sirve de índice de la tabla (el empaquetado de bits del capítulo 5); con ella se aprenden el patrón alterno y la salida del bucle. Pero **nada** predice datos al azar. Los predictores reales (el de Zen 4 incluido) son mucho más sofisticados y no se publican, pero ese límite es el mismo.

## El `if` caro: un array ordenado frente a uno desordenado

El experimento clásico: sumar los elementos que valen 128 o más, con los datos desordenados y luego con los mismos datos ordenados.

```c
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

#define N 1000000

static unsigned char v[N];

static int compara(const void *a, const void *b) {
    return *(const unsigned char *)a - *(const unsigned char *)b;
}

static double ns_por_elemento(void) {
    long long suma = 0;
    clock_t t0 = clock();
    for (int r = 0; r < 20; r++) {
        for (int i = 0; i < N; i++) {
            if (v[i] >= 128) {
                suma += v[i];
            }
        }
    }
    clock_t t1 = clock();
    if (suma == 0) printf("imposible\n");  // usar suma: que no se descarte
    return (t1 - t0) * 1e9 / CLOCKS_PER_SEC / (20.0 * N);
}

int main(void) {
    srand(42);
    for (int i = 0; i < N; i++) v[i] = rand() % 256;
    printf("desordenado: %.2f ns por elemento\n", ns_por_elemento());
    qsort(v, N, 1, compara);
    printf("ordenado:    %.2f ns por elemento\n", ns_por_elemento());
    return 0;
}
```

Lo nuevo de C: `rand()` da números pseudoaleatorios (`srand(42)` fija la semilla); `qsort` ordena un array dados el número de elementos, su tamaño y una función que compare dos (con punteros genéricos, `const void *`: capítulo 13); `long long` tiene al menos 64 bits. En mi máquina:

```text
$ gcc -O0 ramas.c -o ramas && ./ramas
desordenado: 3.33 ns por elemento
ordenado:    0.77 ns por elemento
$ gcc -O1 ramas.c -o ramas && ./ramas
desordenado: 0.41 ns por elemento
ordenado:    0.40 ns por elemento
```

Con `-O0`, ordenar los datos hace el bucle **cuatro veces más rápido** con las mismas operaciones. Ordenados, el `if` dice «no» medio millón de veces seguidas y luego «sí» otro medio millón: el predictor falla un par de veces. Desordenados, falla la mitad. Unos 2,6 ns de diferencia con medio fallo por elemento son unos 5 ns por fallo: más de veinte ciclos tirados (la cifra varía unas décimas entre ejecuciones).

Con `-O1` la diferencia desaparece, y no porque el predictor acierte más: **ya no hay salto que predecir**. El bucle interno con `gcc -O1 -S -masm=intel -fno-asynchronous-unwind-tables -fcf-protection=none` (GCC 16; solo el bucle):

```asm
.L5:
	movzx	ecx, BYTE PTR [rax]
	movzx	edx, cl
	add	rdx, rbx
	test	cl, cl
	cmovs	rbx, rdx
	add	rax, 1
	cmp	rax, rsi
	jne	.L5
```

Calcula **siempre** la suma candidata `rdx = suma + v[i]` y luego `cmovs rbx, rdx`: «copia `rdx` en `rbx` (la suma) **si** el *flag* de signo está activo», y `test cl, cl` lo activa cuando el bit alto del byte vale 1 (`v[i] >= 128`). `cmov` (*conditional move*) no salta: elige entre dos valores ya calculados. Solo queda el salto del bucle, que se predice casi perfecto. Con `-O2`, GCC va más lejos y **vectoriza** el bucle (16 bytes por vuelta, con `pcmpgtb` y `paddq`): 0,29 ns por elemento. Moraleja: **un *benchmark* sin optimizar mide otra cosa** que el programa de verdad.

## Código sin saltos (*branchless*)

`cmov` es un caso de una técnica general: cambiar una decisión por aritmética. A mano:

```c
#include <stdio.h>

int main(void) {
    unsigned char v[] = {200, 3, 128, 127, 255};
    long long suma = 0;
    for (int i = 0; i < 5; i++) suma += v[i] & -(long long)(v[i] >> 7);
    printf("%lld\n", suma);  // => 583
    return 0;
}
```

`v[i] >> 7` deja el bit alto: 1 si vale 128 o más (capítulo 5). Negado, 1 pasa a −1, que en complemento a dos es **todo unos** (capítulo 2); un AND con todo unos deja el número igual y con cero lo anula: 200 + 128 + 255. Con esa línea en el programa anterior, a `-O0`, mi máquina da 0,94 ns por elemento con los datos desordenados y 0,93 con los ordenados: más de tres veces mejor que el `if` mal predicho y algo peor que el bien predicho (hace más trabajo en cada vuelta).

El criterio: si el salto es **predecible**, gana el `if`; si es **impredecible** (un filtro sobre datos aleatorios, una búsqueda binaria), gana el código sin saltos. Y **casi nunca hace falta escribirlo a mano**: el compilador lo hace cuando compensa. En criptografía hay otra razón para usarlo: tarda lo mismo con cualquier dato y no filtra secretos por el tiempo.

## SIMD: una instrucción, muchos datos

La tercera forma de hacer más por ciclo es que cada instrucción trabaje sobre **varios datos**: SIMD (*Single Instruction, Multiple Data*). Los registros vectoriales de x86-64 tienen 128 bits (`xmm`, SSE), 256 (`ymm`, AVX2) o 512 (`zmm`, AVX-512): una `vaddps` sobre `zmm` suma 16 `float` con otros 16. Los *flags* de `/proc/cpuinfo` de mi máquina incluyen `sse4_2`, `avx2`, `fma`, `avx512f`, `avx512bw`, `avx512vl` y `avx512_bf16`. Zen 4 es la primera microarquitectura de AMD con AVX-512; según los análisis de TechInsights y Phoronix de su lanzamiento, su unidad vectorial sigue siendo de 256 bits y ejecuta cada instrucción de 512 en dos mitades (*double pumping*). Las instrucciones son las de la ISA (capítulo 8); cómo de rápido van depende de la microarquitectura.

Casi nadie escribe estas instrucciones: el compilador **vectoriza** los bucles sencillos.

```c
// cc: -O3
#include <stdio.h>
#include <time.h>

#define N 4096
#define VUELTAS 50000

static float a[N], b[N], c[N];

int main(void) {
    for (int i = 0; i < N; i++) {
        a[i] = i;
        b[i] = 2 * i;
    }
    clock_t t0 = clock();
    for (int r = 0; r < VUELTAS; r++) {
        for (int i = 0; i < N; i++) c[i] = a[i] + b[i];
        a[r % N] = r;  // cambia un dato: cada vuelta hay que repetir el cálculo
    }
    double ns = (clock() - t0) * 1e9 / CLOCKS_PER_SEC / ((double)N * VUELTAS);
    printf("%.3f ns por elemento (c[5] = %.0f)\n", ns, c[5]);
    return 0;
}
```

Imprimir `c[5]` y tocar `a` en cada vuelta evita que el optimizador quite el trabajo (sin eso, el *benchmark* medía cero). Con `gcc -O3 -fopt-info-vec`, GCC avisa: `loop vectorized using 16 byte vectors`; con `-march=native`, `using 64 byte vectors`. Sin esa opción no usa AVX-512 porque el x86-64 básico solo **garantiza** SSE2, y un ejecutable con AVX-512 muere con «instrucción ilegal» en una CPU sin él. Por eso las ruedas de PyPI se compilan para el mínimo común, y NumPy comprueba la CPU al arrancar y elige la versión de cada función. Con `-march=native` («compila para *esta* CPU»), el bucle queda así (extracto de `gcc -O3 -march=native -S -masm=intel`):

```asm
	vmovaps	zmm0, ZMMWORD PTR [r12+rax]
	vaddps	zmm0, zmm0, ZMMWORD PTR [rbx+rax]
	vmovaps	ZMMWORD PTR [rdx+rax], zmm0
```

Tres instrucciones por 16 elementos. En mi máquina:

```text
gcc -O1                0.262 ns por elemento   (sin vectorizar)
gcc -O2                0.087 ns por elemento   (vectores de 16 bytes)
gcc -O3                0.085 ns por elemento   (vectores de 16 bytes)
gcc -O3 -march=native  0.077 ns por elemento   (vectores de 64 bytes)
```

Desde GCC 12, `-O2` ya vectoriza cuando el coste es claramente favorable (según sus notas de versión): la mejora gorda (×3) llega ahí. Pasar de 16 a 64 bytes gana poco porque este bucle hace una suma por cada dos lecturas y una escritura: el límite es cuántos datos mueven por ciclo las unidades de carga y almacenamiento (el ancho de banda del capítulo 11, dentro del núcleo). Los vectores anchos lucen con mucha aritmética por dato: matrices, convoluciones, compresión.

## Spectre y Meltdown

La especulación promete que, si la CPU se equivoca, **no queda rastro**. En enero de 2018 se publicó que no era del todo cierto: lo que las instrucciones especulativas **cargaron en la caché** sigue allí. Un atacante entrena al predictor para que la víctima ejecute especulativamente un acceso fuera de límites (`if (i < n) x = tabla[v[i] * 64];` con un `i` enorme) y luego mide qué línea de `tabla` está en la caché (un acierto es mucho más rápido que un fallo: capítulo 12); así deduce el byte secreto leído con `v[i]`. Eso es **Spectre**. **Meltdown** afectaba a algunas CPU, sobre todo de Intel: una lectura especulativa de memoria del sistema operativo dejaba huella antes de comprobarse los permisos de la página (capítulo 14).

Las defensas (microcódigo, cambios en el sistema operativo, barreras, compiladores más cuidadosos) cuestan algo de rendimiento; `lscpu` dice cuáles aplica Linux (en mi máquina, «Meltdown: Not affected» y mitigaciones para Spectre v1 y v2). Por esto los navegadores redujeron en 2018 la precisión de `performance.now()` y aíslan cada sitio en su proceso: el JavaScript de una web ajena corre en tu CPU.

## Qué significa todo esto en Python

En un bucle de Python cada operación cuesta decenas de instrucciones del intérprete (capítulo 16). El efecto del predictor se nota, pero diluido:

```python
import time

datos = [azar.randrange(256) for _ in range(1_000_000)]

def ns_por_elemento(v):
    inicio = time.perf_counter()
    suma = 0
    for x in v:
        if x >= 128:
            suma += x
    return (time.perf_counter() - inicio) / len(v) * 1e9

print(f"desordenado: {ns_por_elemento(datos):.1f} ns por elemento")
print(f"ordenado:    {ns_por_elemento(sorted(datos)):.1f} ns por elemento")
```

En mi máquina:

```text
Python 3.14                         Python 3.15
desordenado: 19.5 ns por elemento   desordenado: 15.5 ns por elemento
ordenado:    15.7 ns por elemento   ordenado:    11.7 ns por elemento
```

La diferencia absoluta (unos 4 ns) es del orden de la de C: son los mismos fallos, en el salto que implementa tu `if` dentro del intérprete. Pero en proporción pesa menos, diluida en lo que cuesta cada vuelta de Python.

Donde importa todo este capítulo es **debajo**. NumPy recorre arrays contiguos (capítulo 11) con bucles en C vectorizados, y una máscara como `v[v >= 128].sum()` es la versión sin saltos del `if`. Las bases de datos analíticas (DuckDB, ClickHouse) usan **ejecución vectorizada**: procesan lotes de miles de valores de una columna con bucles cerrados, sin saltos impredecibles y con SIMD.

## Resumen

- El ***pipeline*** tiene varias instrucciones en marcha, una por etapa: no mejora la latencia, sí cuántas terminan por ciclo. Los **riesgos** (dependencias, saltos) lo atascan.
- Las CPU modernas son **superescalares**, ejecutan micro-operaciones **fuera de orden** con **renombrado de registros** y retiran en orden. Mandan las **cadenas de dependencias**: un acumulador, 0,69 ns por suma; cuatro, 0,17 ns.
- El **predictor de saltos** adivina y la CPU **especula**; cada fallo cuesta vaciar el *pipeline* (unos 5 ns en mi medida). Un `if` sobre datos aleatorios fue cuatro veces más lento que sobre los mismos datos ordenados.
- El compilador elimina saltos con **`cmov`** o **vectorizando**: `-O0` y `-O2` miden cosas distintas.
- **SIMD** aplica una instrucción a muchos datos. GCC vectoriza desde `-O2`, y solo usa AVX-512 con `-march=native` o similar, porque x86-64 básico solo garantiza SSE2.
- **Spectre** y **Meltdown** explotan que la especulación deja huellas en la caché.
- En Python, el intérprete apenas lo aprovecha; NumPy y las bases de datos vectorizadas, sí.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué un <i>pipeline</i> de 5 etapas no hace que cada instrucción tarde 5 veces menos?</summary>

Porque cada instrucción sigue pasando por las cinco etapas: su **latencia** es la misma (o algo mayor). Lo que cambia es que hay cinco en marcha y, con el *pipeline* lleno, **termina una por ciclo**: mejora el *throughput*, como en la lavandería. Y solo sin riesgos: con un acumulador, cada suma espera la latencia completa de la anterior.
</details>

<details class="ej" markdown="1">
<summary>2. Simula un salto que se toma 9 veces y luego no 1, repetido. Predice antes la tasa de acierto de cada predictor.</summary>

El contador sube a 3; en la décima vuelta falla y baja a 2, pero sigue prediciendo «salta» y acierta la siguiente: 90 %.

```python
patron = [i % 10 != 9 for i in range(100_000)]
print(f"{acierto_contador(patron):.1%}")  # => 90.0%
print(f"{acierto_con_historia(patron):.1%}")  # => 90.0%
print(f"{acierto_con_historia(patron, bits=10):.1%}")  # => 100.0%
```

La historia de 8 saltos **no ayuda**: antes de la novena vuelta y antes de la décima, los 8 últimos saltos son ocho «sí», así que comparten contador, y ese contador no puede acertar a la vez un «sí» y un «no». Con 10 bits, el «no» anterior entra en la ventana, cada posición tiene su historia y el patrón es predecible del todo. Por eso los predictores reales guardan historias largas.
</details>

<details class="ej" markdown="1">
<summary>3. Un compañero sustituye todos los <code>if</code> de una función caliente por trucos de bits. Los tests pasan, pero la latencia no mejora. ¿Qué le dirías?</summary>

1. **Solo gana con saltos impredecibles.** Si los `if` casi siempre valían lo mismo (validaciones que casi nunca fallan), el predictor ya los acertaba; la versión sin saltos calcula las dos ramas y puede ir más lenta.
2. **El compilador ya lo hace** cuando compensa. Mira el ensamblador (Compiler Explorer, capítulo 9) antes de suponer que hay un salto.
3. **Mide antes.** En un servicio web mandan la red, la base de datos y la serialización, no un salto de unos nanosegundos.

Además, `suma += v & -(v >> 7)` es mucho más difícil de revisar que `if v >= 128`.
</details>
