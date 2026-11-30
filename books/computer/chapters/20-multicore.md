# Varios núcleos

Durante décadas, para que un programa fuera más rápido bastaba con esperar: cada año y medio salía una CPU con más GHz. Eso se acabó a mediados de los 2000. Desde entonces lo que crece es el número de **núcleos**, y un programa no aprovecha un núcleo más si no está escrito para repartir el trabajo. Repartirlo trae problemas que no existían con uno solo.

Verás por qué llegaron los núcleos, cómo se ponen de acuerdo sus cachés, por qué dos hilos que no comparten datos se estorban, por qué `x++` no es seguro con dos hilos, cuánto se gana con más núcleos y qué tiene que ver todo con el GIL de Python.

## El muro de la potencia

La potencia dinámica de un chip es, aproximadamente, `P ≈ C · V² · f`: capacidad, por tensión al cuadrado, por frecuencia. Durante décadas, cada generación encogía los transistores y bajaba con ellos tensión y capacidad: el **escalado de Dennard** (por un artículo de 1974) daba más transistores y más GHz **sin gastar más por milímetro cuadrado**.

A mediados de los 2000 se rompió. Por debajo de cierta tensión, los transistores ya no se apagan del todo (**corrientes de fuga**) y dejan de ser fiables. Sin bajar `V`, subir `f` dispara la potencia, que se convierte en calor que hay que sacar de un trozo de silicio del tamaño de una uña: el **muro de la potencia**.

La **ley de Moore** (el doble de transistores cada dos años, más o menos) siguió cumpliéndose, y esos transistores fueron a más caché (los 96 MiB de L3 de mi 7800X3D) y a **más núcleos**: copias completas de la CPU en el mismo chip, cada una con su *pipeline*, sus registros, su L1 y su L2. **El hardware dejó de acelerar el código secuencial** al ritmo de antes: la velocidad extra hay que programarla.

## Núcleos y SMT: los «16 CPUs» de 8 núcleos

`os.cpu_count()` en mi máquina dice 16, pero el Ryzen 7 7800X3D tiene 8 núcleos. La diferencia es el **SMT** (*Simultaneous Multithreading*; Intel lo llama *Hyper-Threading*): cada núcleo se presenta como **dos CPU lógicas** o **hilos de hardware**. Como viste en el capítulo 19, un solo hilo casi nunca llena las unidades de un núcleo fuera de orden. Con SMT, el núcleo duplica lo barato (PC y registros: el estado visible de un hilo) y comparte lo caro (ALU, cachés, predictor), y cuando un hilo espera, el otro aprovecha el hueco.

```text
$ cat /sys/devices/system/cpu/cpu0/topology/thread_siblings_list
0,8
```

Las CPU lógicas 0 y 8 son el mismo núcleo. **Dos hilos de hardware no son dos núcleos**: el SMT ayuda en cargas que esperan mucho (servidores web, bases de datos) y poco en cálculo intenso, como medirás enseguida.

## Cachés privadas y compartidas

```text
$ cd /sys/devices/system/cpu/cpu0/cache
$ for i in 0 1 2 3; do echo $(cat index$i/{level,type,size,shared_cpu_list}); done
1 Data 32K 0,8
1 Instruction 32K 0,8
2 Unified 1024K 0,8
3 Unified 98304K 0-15
```

La L1 y la L2 del núcleo 0 solo las comparte con su hermana de SMT; la L3, con todas. Aquí aparece el problema central del capítulo. Si los núcleos 0 y 1 leen la variable `x`, su línea se copia en la L1 de cada uno: hay **dos copias**. Si el núcleo 0 escribe `x = 5`, con la política *write-back* del capítulo 12 el valor nuevo se queda en su L1. Si el núcleo 1 sigue leyendo su copia, verá el valor viejo para siempre.

## Coherencia de caché: el protocolo MESI

Para evitarlo, las cachés siguen un **protocolo de coherencia**: reglas para que todos los núcleos vean una única historia de cada dirección. El de los libros de texto es **MESI**, por los estados de una línea en cada caché:

| Estado | Significado |
|---|---|
| **M** (*Modified*) | solo yo la tengo y la he cambiado: la memoria está desfasada |
| **E** (*Exclusive*) | solo yo la tengo, sin cambiar |
| **S** (*Shared*) | la tenemos varios, sin cambiar: solo se puede leer |
| **I** (*Invalid*) | no la tengo (o mi copia ya no vale) |

La regla de oro: **para escribir, un núcleo tiene que ser el único que tiene la línea** (M o E); si otros tienen copias, primero les pide que las **invaliden**. Y si alguien lee una línea que otro tiene en M, ese otro le entrega su versión. Para dos núcleos, A y B, y una línea:

```python
class Linea:
    def __init__(self):
        self.estado = {"A": "I", "B": "I"}

    def ver(self, n, op, nota):
        return f"{n} {op} -> A={self.estado['A']} B={self.estado['B']} ({nota})"

    def lee(self, n):
        otro = "B" if n == "A" else "A"
        if self.estado[n] != "I":
            return self.ver(n, "lee", "acierto")
        if self.estado[otro] == "I":
            self.estado[n] = "E"
            return self.ver(n, "lee", "fallo: de memoria")
        nota = f"fallo: {otro} entrega su copia" if self.estado[otro] == "M" else "fallo"
        self.estado[n] = self.estado[otro] = "S"
        return self.ver(n, "lee", nota)

    def escribe(self, n):
        otro = "B" if n == "A" else "A"
        nota = "invalida a " + otro if self.estado[otro] != "I" else "sin avisar a nadie"
        self.estado[n], self.estado[otro] = "M", "I"
        return self.ver(n, "escribe", nota)

linea = Linea()
print(linea.lee("A"))  # => A lee -> A=E B=I (fallo: de memoria)
print(linea.escribe("A"))  # => A escribe -> A=M B=I (sin avisar a nadie)
print(linea.lee("B"))  # => B lee -> A=S B=S (fallo: A entrega su copia)
print(linea.escribe("B"))  # => B escribe -> A=I B=M (invalida a A)
print(linea.escribe("A"))  # => A escribe -> A=M B=I (invalida a B)
print(linea.lee("A"))  # => A lee -> A=M B=I (acierto)
```

El estado E ahorra mensajes en el caso más común, datos privados de un hilo: A escribe sin avisar a nadie. Y cuando A y B escriben por turnos en la misma línea, **cada escritura** necesita mensajes entre núcleos: la línea «rebota». Los fabricantes usan variantes (el manual de arquitectura AMD64 describe MOESI, con un estado *Owned* más). Tú no ves los estados; ves su coste.

## *False sharing*: estorbarse sin compartir nada

La coherencia trabaja con **líneas de 64 bytes**, no con variables. Si dos hilos escriben en variables **distintas** de la **misma línea**, la línea rebota como si compartieran datos: es el ***false sharing***.

Para crear hilos en C se usa **pthreads** (*POSIX threads*): `pthread_create(&h, NULL, funcion, argumento)` lanza un hilo que ejecuta `funcion(argumento)` y `pthread_join(h, NULL)` espera a que termine. La función recibe y devuelve un puntero genérico, `void *` (capítulo 13). Se compila con `-pthread`.

```c
// cc: -pthread
#include <pthread.h>
#include <stdio.h>
#include <time.h>

#define VUELTAS 100000000

struct juntos { volatile long a, b; };    // b a 8 bytes de a: misma línea
struct separados {
    _Alignas(64) volatile long a;
    _Alignas(64) volatile long b;         // cada uno en su línea de 64 bytes
};

static struct juntos j;
static struct separados s;

static void *suma(void *arg) {
    volatile long *contador = arg;
    for (long i = 0; i < VUELTAS; i++) (*contador)++;
    return NULL;
}

static double dos_hilos(volatile long *x, volatile long *y) {
    struct timespec t0, t1;
    pthread_t h1, h2;
    timespec_get(&t0, TIME_UTC);
    pthread_create(&h1, NULL, suma, (void *)x);
    pthread_create(&h2, NULL, suma, (void *)y);
    pthread_join(h1, NULL);
    pthread_join(h2, NULL);
    timespec_get(&t1, TIME_UTC);
    return (t1.tv_sec - t0.tv_sec) + (t1.tv_nsec - t0.tv_nsec) / 1e9;
}

int main(void) {
    printf("misma línea:      %.2f s\n", dos_hilos(&j.a, &j.b));
    printf("líneas distintas: %.2f s\n", dos_hilos(&s.a, &s.b));
    printf("sizeof: %zu y %zu bytes\n", sizeof j, sizeof s);
    return 0;
}
```

Lo nuevo de C: `volatile` obliga a leer y escribir la variable en memoria en cada acceso (si no, el compilador sumaría en un registro y escribiría una vez al final); `_Alignas(64)` hace que el campo empiece en una dirección múltiplo de 64, al principio de una línea; `timespec_get` da la hora real (con hilos no sirve `clock()`, que suma el tiempo de CPU de todos). Cada hilo incrementa **su propio** contador. En mi máquina:

```text
misma línea:      0.22 s
líneas distintas: 0.06 s
sizeof: 16 y 128 bytes
```

**Casi cuatro veces más lento** porque los contadores están a 8 bytes. El relleno cuesta memoria (128 bytes en vez de 16) y lo arregla. Con `taskset`, que restringe el programa a unas CPU lógicas, también se ve el SMT:

```text
$ taskset -c 0,1 ./falso      # dos núcleos distintos
misma línea:      0.22 s
líneas distintas: 0.06 s
$ taskset -c 0,8 ./falso      # los dos hilos de un mismo núcleo
misma línea:      0.24 s
líneas distintas: 0.11 s
```

Sin *false sharing*, dos hilos en el mismo núcleo tardan casi el doble que en dos núcleos: se reparten sus unidades. En la vida real, el *false sharing* aparece en contadores por hilo guardados en un array (`stats[id_hilo]++`) o en colas con los índices de lectura y escritura juntos; por eso Linux, Java (`@Contended`) o Rust (`CachePadded`) rellenan las variables muy escritas por hilos distintos.

## El modelo de memoria: el orden no es el que escribiste

La coherencia garantiza una historia única de **cada** dirección, pero no el **orden** entre direcciones distintas. Y la CPU reordena. Cuando un núcleo escribe, no espera a conseguir la línea en exclusiva (cuesta decenas de ciclos de mensajes): deja la escritura en un **búfer de escritura** (*store buffer*) y sigue. Una lectura posterior de **otra** dirección puede completarse antes de que la escritura sea visible para los demás. x86-64 permite esta reordenación «escritura → lectura» (casi la única que permite; ARM64 permite muchas más). El compilador, además, reordena lo que, visto desde un solo hilo, no cambia el resultado.

El experimento clásico, con `x` e `y` a cero:

```text
hilo A:  x = 1;  r1 = y;
hilo B:  y = 1;  r2 = x;
```

Si se respeta el orden de cada hilo, alguno ve el 1 del otro. Con el búfer de escritura, los dos pueden leer 0. Este programa lo prueba 200.000 veces:

```c
// cc: -pthread
#include <pthread.h>
#include <sched.h>
#include <stdatomic.h>
#include <stdbool.h>
#include <stdio.h>

#define RONDAS 200000

static atomic_int x, y, ronda, hechos;
static bool relajado;

struct papel {
    atomic_int *escribe, *lee;  // A escribe x y lee y; B, al revés
    int leido;
};

static void *hilo(void *arg) {
    struct papel *p = arg;
    for (int i = 1; i <= RONDAS; i++) {
        while (atomic_load(&ronda) != i) sched_yield();  // espera a la salida
        if (relajado) {
            atomic_store_explicit(p->escribe, 1, memory_order_relaxed);
            p->leido = atomic_load_explicit(p->lee, memory_order_relaxed);
        } else {
            atomic_store(p->escribe, 1);     // seq_cst, el orden por defecto
            p->leido = atomic_load(p->lee);
        }
        atomic_fetch_add(&hechos, 1);
    }
    return NULL;
}

static int ambos_cero(bool relajar) {
    struct papel a = {&x, &y, 0}, b = {&y, &x, 0};
    pthread_t ha, hb;
    int veces = 0;
    relajado = relajar;
    atomic_store(&ronda, 0);
    pthread_create(&ha, NULL, hilo, &a);
    pthread_create(&hb, NULL, hilo, &b);
    for (int i = 1; i <= RONDAS; i++) {
        atomic_store(&x, 0);
        atomic_store(&y, 0);
        atomic_store(&hechos, 0);
        atomic_store(&ronda, i);              // ¡salida!
        while (atomic_load(&hechos) != 2) sched_yield();  // espera a los dos
        if (a.leido == 0 && b.leido == 0) veces++;
    }
    pthread_join(ha, NULL);
    pthread_join(hb, NULL);
    return veces;
}

int main(void) {
    int con_relaxed = ambos_cero(true);
    int con_seq_cst = ambos_cero(false);
    printf("los dos leen 0 con relaxed: %d de %d rondas\n", con_relaxed, RONDAS);
    printf("los dos leen 0 con seq_cst: %d de %d rondas\n", con_seq_cst, RONDAS);
    return con_seq_cst == 0 ? 0 : 1;
}
```

`<stdatomic.h>` (C11) define tipos **atómicos** como `atomic_int`, con funciones que el compilador no puede partir ni eliminar y que aceptan un **orden de memoria**: `memory_order_relaxed` solo garantiza que el acceso es atómico; `memory_order_seq_cst` (el de por defecto) garantiza que todos los hilos ven esas operaciones en un único orden global, compatible con el de cada hilo. El hilo principal pone `x` e `y` a 0, da la salida y espera a los dos; mientras esperan, los hilos llaman a `sched_yield()` (de `<sched.h>`), que cede la CPU para que el programa no se atasque en máquinas con pocos núcleos. Con `-O0`, en mi máquina:

```text
los dos leen 0 con relaxed: 1740 de 200000 rondas
los dos leen 0 con seq_cst: 0 de 200000 rondas
```

El número con `relaxed` varía muchísimo (en otras ejecuciones, de 240 a 5.591; restringido a dos CPU con `taskset`, casi siempre 0, porque los hilos rara vez coinciden en el tiempo). El de `seq_cst` es 0 siempre: lo **garantiza** el estándar (y el programa termina con error si no). La diferencia en la máquina, en la función `hilo` (GCC 16, `-O1`; extracto reordenado, con mis comentarios):

```asm
	mov	DWORD PTR [rax], 1         ; relaxed: x = 1 es un mov normal
	xchg	edx, DWORD PTR [rax]       ; seq_cst: x = 1 con xchg
	lock add	DWORD PTR hechos[rip], 1   ; atomic_fetch_add
```

En x86-64 un acceso alineado normal ya es atómico, así que `relaxed` es un `mov`. La escritura `seq_cst` usa `xchg`, que actúa como **barrera** (*fence*): vacía el búfer antes de dejar pasar la lectura siguiente. En ARM64 salen otras instrucciones (`stlr`, `ldar`…): el estándar fija el **resultado**, y cada arquitectura lo consigue a su manera.

## `x++` con dos hilos y las operaciones atómicas

El error de concurrencia más famoso:

```c
// cc: -pthread
#include <pthread.h>
#include <stdio.h>

#define VUELTAS 1000000

static long contador = 0;

static void *incrementa(void *arg) {
    (void)arg;  // no usamos el argumento
    for (int i = 0; i < VUELTAS; i++) contador++;
    return NULL;
}

int main(void) {
    pthread_t h1, h2;
    pthread_create(&h1, NULL, incrementa, NULL);
    pthread_create(&h2, NULL, incrementa, NULL);
    pthread_join(h1, NULL);
    pthread_join(h2, NULL);
    printf("esperado %d, obtenido %ld\n", 2 * VUELTAS, contador);
    return contador <= 2 * VUELTAS ? 0 : 1;
}
```

Tres ejecuciones en mi máquina (`-O0`):

```text
esperado 2000000, obtenido 1106597
esperado 2000000, obtenido 1053284
esperado 2000000, obtenido 1037399
```

`contador++` es leer, sumar 1 y escribir: si los dos hilos leen 41, los dos escriben 42 y se pierde un incremento. El resultado nunca pasa de 2.000.000 (el programa lo comprueba con su código de salida), pero cuánto se queda por debajo depende del momento. Para el estándar de C, dos hilos que acceden sin sincronizar a la misma variable normal, y al menos uno escribe, es una **carrera de datos**: **comportamiento indefinido**. Con `-O2`, GCC convierte el bucle en una sola suma y el error deja de verse, lo que no significa que esté arreglado. El arreglo son las operaciones atómicas:

```c
// cc: -pthread
#include <pthread.h>
#include <stdatomic.h>
#include <stdio.h>

static atomic_long contador = 0, maximo = 0;

static void actualiza_maximo(long valor) {
    long actual = atomic_load(&maximo);
    while (valor > actual && !atomic_compare_exchange_weak(&maximo, &actual, valor)) {
        // otro hilo lo cambió: actual ya tiene el valor nuevo; reintenta
    }
}

static void *trabaja(void *arg) {
    long desde = *(long *)arg;
    for (long i = 0; i < 1000000; i++) {
        atomic_fetch_add(&contador, 1);
        actualiza_maximo(desde + i);
    }
    return NULL;
}

int main(void) {
    pthread_t h1, h2;
    long a = 0, b = 500000;
    pthread_create(&h1, NULL, trabaja, &a);
    pthread_create(&h2, NULL, trabaja, &b);
    pthread_join(h1, NULL);
    pthread_join(h2, NULL);
    printf("%ld\n", atomic_load(&contador));  // => 2000000
    printf("%ld\n", atomic_load(&maximo));  // => 1499999
    return 0;
}
```

`atomic_fetch_add` (el `lock add` de antes) da siempre 2.000.000. Para lo que no es una suma, como un máximo, está la operación en la que se basa casi todo lo concurrente: **compare-and-swap** (CAS). `atomic_compare_exchange_weak(&maximo, &actual, valor)` dice: «si `maximo` sigue valiendo `actual`, pon `valor` y devuelve verdadero; si no, copia en `actual` lo que vale ahora y devuelve falso». En x86-64 es `lock cmpxchg`. Solo se escribe si nadie ha tocado el dato entretanto; si no, se reintenta (y `_weak` puede fallar sin motivo en algunas arquitecturas, por eso va en un bucle). Con CAS se construyen los *mutex* y las colas sin bloqueos; el control optimista de las bases de datos (`UPDATE … WHERE version = 7`) es la misma idea a otra escala.

Y lo atómico no es gratis: `lock add` necesita la línea en exclusiva, y un contador atómico disputado por muchos núcleos rebota como en el *false sharing*.

## Por qué la concurrencia es difícil desde el hardware

Cada núcleo tiene **su copia** de los datos; la CPU y el compilador **reordenan**; lo que parece una operación (`x++`) son **varias**; y los fallos **dependen del momento**: un test pasa mil veces y falla en producción, o solo en ARM64 (Apple Silicon, Graviton), que reordena más. Los lenguajes lo ocultan con **modelos de memoria** (C11, Java, Go): si sincronizas bien (*mutex*, atómicos, canales), todo se comporta como si pasara en un orden; si no, cualquier cosa. Usa herramientas de alto nivel (*locks*, colas, `concurrent.futures`) y, en C, `-fsanitize=thread`, que detecta carreras de datos al ejecutar.

## La ley de Amdahl

Si una fracción `p` del trabajo se puede repartir y el resto es secuencial, con `n` núcleos el tiempo pasa de 1 a `(1 − p) + p/n`. La aceleración es la inversa: es la **ley de Amdahl** (1967).

```python
def amdahl(p, n):
    return 1 / ((1 - p) + p / n)

for p in (0.5, 0.9, 0.95, 0.99):
    print(p, [round(amdahl(p, n), 1) for n in (2, 8, 16, 64)], round(1 / (1 - p)))

print(round(amdahl(0.95, 16), 2))  # => 9.14
```

```text
0.5 [1.3, 1.8, 1.9, 2.0] 2
0.9 [1.8, 4.7, 6.4, 8.8] 10
0.95 [1.9, 5.9, 9.1, 15.4] 20
0.99 [2.0, 7.5, 13.9, 39.3] 100
```

La última columna es el límite con infinitos núcleos. Con un 95 % paralelizable, los 16 hilos de mi máquina dan ×9,1, y nunca pasarías de ×20: **la parte secuencial manda**. Ese 5 % puede ser leer la entrada, juntar los resultados, un *lock* global o serializar la respuesta a JSON. Antes de añadir núcleos, mide qué parte no se reparte.

## Python: el GIL y el *free-threading*

Si has leído *Python por dentro*, capítulo 20, conoces el **GIL**: un candado que solo deja ejecutar *bytecode* a un hilo cada vez, de modo que repartir un cálculo en Python puro entre 4 hilos tarda lo mismo que en uno (en mi máquina, con 3.14: 0,14 s con un hilo, 0,13 s con cuatro). Ahora se entiende por qué existe: el conteo de referencias de cada objeto es un `x++`/`x--` que todos los hilos tocan sin parar. Hacerlo atómico en cada referencia sería caro y haría rebotar las líneas de los objetos más usados; un candado global lo evita, a cambio de que el Python puro no use más de un núcleo. (Con E/S es distinto: el GIL se suelta al esperar.)

El **free-threading** (PEP 703) es CPython sin GIL. Según la documentación oficial:

- En **3.13** llegó como compilación aparte y **experimental**.
- En **3.14** está **oficialmente soportado** (PEP 779, la «fase II»), pero es **opcional**: otro ejecutable (`python3.14t`), no el de por defecto. Las notas de la versión cifran su penalización en código de un hilo en un 5–10 %.
- En **3.15** sigue sin ser el de por defecto; los instaladores oficiales de macOS ya instalan el soporte por defecto y hay una ABI estable para extensiones compatibles (`abi3t`, PEP 803). Hacerlo el predeterminado («fase III») queda para un PEP futuro.

`sysconfig.get_config_var("Py_GIL_DISABLED")` vale 1 en la compilación sin GIL, y `sys._is_gil_enabled()` dice si está activo en el proceso (puede reactivarse si importas una extensión en C que no se declara compatible, o con `PYTHON_GIL=1`). Mis dos entornos son compilaciones normales, así que no he medido la versión sin GIL. Sin él, los hilos sí reparten el cálculo, y vuelven todos los problemas de este capítulo: tu código con hilos necesitará sus *locks*.

## NUMA, a vista de pájaro

En mi máquina toda la RAM está a la misma distancia de todos los núcleos (`lscpu`: «Modo(s) NUMA: 1»). En un servidor de dos zócalos (*sockets*), cada CPU tiene su memoria y leer la del otro zócalo es más lento: es **NUMA** (*Non-Uniform Memory Access*). El sistema operativo intenta colocar las páginas de un proceso en su nodo (`numactl` permite fijarlo); cómo lo hace es tema del libro previsto *Sistemas operativos*.

## Resumen

- Con el fin del **escalado de Dennard** (**muro de la potencia**), los transistores de la ley de Moore se usan en **más núcleos** y más caché, no en más GHz.
- **SMT**: cada núcleo se presenta como dos CPU lógicas que comparten sus unidades; dos hilos de hardware no rinden como dos núcleos.
- L1 y L2 son **privadas** y la L3, **compartida**. La **coherencia** (MESI y variantes) obliga a invalidar las demás copias para escribir.
- ***False sharing***: variables distintas en la misma línea, escritas por hilos distintos, se estorban (casi ×4 en mi máquina). Se arregla con relleno a 64 bytes.
- La CPU (**búfer de escritura**) y el compilador **reordenan**; los **atómicos** de C11 y sus órdenes de memoria fijan qué se garantiza.
- `x++` con dos hilos pierde incrementos (en C, es comportamiento indefinido); `atomic_fetch_add` y **CAS** son la base de la sincronización.
- **Amdahl**: la parte secuencial limita la aceleración.
- El **GIL** evita atomizar el conteo de referencias; el **free-threading** está soportado y es opcional desde 3.14, y no es el predeterminado en 3.15.
- **NUMA**: en servidores grandes, la memoria tiene distancia.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Dos núcleos leen continuamente la misma variable y nadie la escribe. ¿Rebota la línea? ¿Y si uno la escribe una vez por segundo?</summary>

Si nadie escribe, no: la línea queda en **S** en las dos cachés y cada lectura es un acierto en la L1 propia; por eso los datos compartidos de solo lectura escalan bien. Si uno escribe una vez por segundo, cada escritura invalida la copia del otro y provoca un fallo por segundo: irrelevante. El problema es la **frecuencia**: millones de escrituras por segundo desde núcleos distintos.
</details>

<details class="ej" markdown="1">
<summary>2. Con <code>amdahl</code>, calcula la aceleración con 8 núcleos de un trabajo paralelizable al 80 %. ¿Cuántos núcleos harían falta para llegar a ×4?</summary>

```python
print(round(amdahl(0.8, 8), 2))  # => 3.33
print(min(n for n in range(1, 1000) if amdahl(0.8, n) >= 4))  # => 16
```

Con 8 núcleos, ×3,33; para ×4 hacen falta 16: duplicar los núcleos da un 20 % más. El límite es 1 / 0,2 = ×5. Bajar la parte secuencial al 10 % subiría el límite a ×10: muchas veces compensa más eso que añadir núcleos.
</details>

<details class="ej" markdown="1">
<summary>3. Un servicio guarda las estadísticas de sus 16 <i>workers</i> en un array de 16 estructuras con dos contadores de 8 bytes cada una. Con 16 <i>workers</i> va peor que con 4. ¿Qué sospechas?</summary>

Cada estructura ocupa 16 bytes, así que caben cuatro por línea de 64: los *workers* 0–3 escriben en la misma línea, el 4–7 en la siguiente… Cada incremento invalida la línea en otros tres núcleos: *false sharing*, multiplicado por cuatro líneas. Si además hay *workers* en los dos hilos de SMT de un núcleo, se reparten sus unidades.

El arreglo es rellenar cada estructura hasta 64 bytes (`_Alignas(64)` en C), para que cada una viva en estado M en la L1 de su núcleo, y sumar las 16 al leer. Confírmalo antes midiendo con y sin relleno.
</details>
