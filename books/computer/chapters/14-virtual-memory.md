# Memoria virtual: la parte del hardware

En el capítulo 13 imprimiste direcciones como `0x7ffef11451bc` en una máquina con 30 GiB de RAM. Eso son unos 128 TiB: la dirección no puede ser la posición real de un byte en los módulos de memoria. Y dos programas a la vez pueden usar la misma dirección sin pisarse. Detrás de las dos cosas está la **memoria virtual**: cada proceso ve un espacio de direcciones propio, y el hardware traduce cada acceso a una dirección física real.

Este capítulo explica esa traducción desde el lado del hardware: páginas, la tabla de páginas de x86-64, la MMU y la TLB (con su coste medido), los fallos de página, los permisos, las páginas grandes y por qué pedir 1 GiB no gasta 1 GiB. Al final entenderás qué cuenta el límite de memoria de un contenedor. Lo que hace el sistema operativo con todo esto es tema del libro previsto *Sistemas operativos*.

## El problema: varios programas, una sola RAM

Sin memoria virtual, las direcciones de los programas serían físicas, con tres problemas:

1. **Reubicación**: si el navegador ocupa las direcciones 0 a 2 GiB, tu programa tiene que cargarse en otro sitio, y todas sus direcciones tendrían que ajustarse.
2. **Aislamiento**: nada impide que un puntero mal calculado (capítulo 13) escriba en la memoria de otro programa o del sistema operativo.
3. **Fragmentación y escasez**: si la RAM libre está en trozos, no hay forma de darte 1 GiB contiguo; y si los programas piden más de lo que hay, no hay plan B.

La memoria virtual resuelve los tres con **una capa de traducción en cada acceso**. Cada proceso usa **direcciones virtuales**, y el hardware las traduce a **físicas** con una tabla que mantiene el sistema operativo. La misma dirección virtual en dos procesos lleva a sitios físicos distintos; un proceso no puede ni nombrar memoria que no esté en su tabla; y lo contiguo en virtual puede estar disperso en físico, o ni siquiera estar en la RAM.

## Páginas y marcos

Traducir byte a byte exigiría una tabla tan grande como la memoria. Por eso se traduce por bloques: la memoria virtual se divide en **páginas** y la física en **marcos** (*frames*) del mismo tamaño, **4 KiB** en x86-64 (y en la mayoría de los ARM; los Apple M usan 16 KiB). La tabla dice, para cada página virtual, en qué marco físico está.

Una dirección virtual se parte entonces en dos:

![Diagrama de la traducción de direcciones. La dirección virtual se divide en el número de página virtual y el desplazamiento, de 12 bits (4 KiB). El número de página virtual pasa por la traducción (la tabla de páginas) y se convierte en el número de marco físico; el desplazamiento se copia tal cual. La dirección física es el número de marco físico seguido del mismo desplazamiento.](figures/14-page-translation.svg "Solo se traduce el número de página; el desplazamiento se copia")

El desplazamiento dentro de la página no cambia; solo se traduce el número de página. Es la misma idea que el tag y el desplazamiento de la caché (capítulo 12), y por eso las L1 se diseñan para indexarse con esos 12 bits que no cambian.

```python
import mmap

print(mmap.PAGESIZE)  # => 4096
```

## La tabla de páginas de x86-64

En x86-64, las direcciones virtuales que se usan de verdad tienen **48 bits**: 256 TiB de espacio por proceso. Con páginas de 4 KiB, son 2³⁶ páginas posibles. Una tabla plana con una entrada de 8 bytes por página ocuparía:

```python
print(2**36 * 8 // 2**30, "GiB")  # => 512 GiB
```

512 GiB por proceso, cuando un proceso típico usa unos pocos cientos de MiB. La solución es una tabla **multinivel**, un árbol de cuatro niveles donde solo existen las ramas que se usan. Los 36 bits del número de página se reparten en cuatro índices de 9 bits; cada tabla del árbol tiene 2⁹ = 512 entradas de 8 bytes, justo una página de 4 KiB:

![Arriba, los 48 bits de una dirección virtual de x86-64 divididos en cinco campos: PML4 (bits 47 a 39, 9 bits), PDPT (bits 38 a 30, 9 bits), PD (bits 29 a 21, 9 bits), PT (bits 20 a 12, 9 bits) y desplazamiento (bits 11 a 0, 12 bits). Debajo, la cadena de la traducción: el registro CR3 apunta a la tabla PML4 (nivel 1), que apunta a la PDPT (nivel 2), a la PD (nivel 3) y a la PT (nivel 4), que da el marco; al marco se le suma el desplazamiento. Cada campo de 9 bits baja hasta su tabla, porque es el índice que elige una entrada en ella, y el desplazamiento baja hasta el marco.](figures/14-page-walk.svg "Los cuatro niveles de la tabla de páginas de x86-64")

El registro **CR3** guarda la dirección física de la tabla raíz del proceso actual (cambiar de proceso es, en buena parte, cambiar CR3). Cada nivel elige una entrada con su índice, y esa entrada contiene la dirección física de la tabla siguiente; la última da el marco. Los nombres (PML4, PDPT, PD, PT) son los del manual de Intel; Linux los llama PGD, PUD, PMD y PTE.

Desglosa una dirección real del capítulo 13:

```python
def desglosar(direccion):
    desplazamiento = direccion & 0xFFF                         # 12 bits bajos
    indices = [(direccion >> (12 + 9 * nivel)) & 0x1FF for nivel in (3, 2, 1, 0)]
    return indices, desplazamiento

print(desglosar(0x7FFD_1234_5678))  # => ([255, 500, 145, 325], 1656)
```

Entrada 255 de la PML4, 500 de la PDPT, 145 de la PD, 325 de la PT y byte 1656 de la página. Un proceso pequeño necesita solo unas pocas tablas: una PML4 y unas cuantas ramas para el código, el *heap*, las bibliotecas y la pila. Unos pocos KiB en vez de 512 GiB.

¿Y los 16 bits altos? Tienen que ser copia del bit 47 (direcciones **canónicas**): la mitad de abajo (`0x0000…` a `0x00007fff…`, por eso la pila estaba en `0x7ff…`) es para los procesos, y la de arriba (`0xffff8000…`), para el núcleo del sistema. Algunos procesadores recientes admiten un quinto nivel con direcciones de **57 bits** (128 PiB), para servidores enormes; el mío no lo anuncia (no aparece `la57` en `/proc/cpuinfo`, que dice `48 bits physical, 48 bits virtual`).

Cada entrada de la tabla, además del marco, lleva bits de control: **presente** (si la página está en RAM), **escritura permitida**, **usuario** (si la puede tocar un programa o solo el núcleo), **accedida** y **sucia** (los pone el hardware; el SO los usa para decidir qué echar) y **NX** (*no execute*, el bit 63), que prohíbe ejecutar instrucciones de esa página.

## La MMU y la TLB

La traducción la hace un circuito de la CPU, la **MMU** (*memory management unit*), en **cada** acceso a memoria: cada instrucción, cada lectura, cada escritura. Recorrer el árbol completo son cuatro lecturas de memoria antes de la lectura que querías. Si se hiciera siempre, la memoria sería cinco veces más lenta.

Por eso la MMU tiene su propia caché: la **TLB** (*translation lookaside buffer*), que guarda traducciones recientes de página virtual a marco. Si la traducción está en la TLB (lo normal), sale en un ciclo o menos, en paralelo con la búsqueda en la L1. Si no está, el hardware recorre el árbol (*page walk*), cuyas entradas a su vez suelen estar en las cachés L1–L3.

La TLB es pequeña. La instrucción CPUID de mi Ryzen 7 7800X3D (hojas `0x80000005` y `0x80000006`, documentadas por AMD) informa de una TLB de datos de **72 entradas** en el primer nivel y **3 072** en el segundo, para páginas de 4 KiB: 3 072 × 4 KiB = **12 MiB** cubiertos. Quien salta al azar por más memoria paga, además del fallo de caché, un fallo de TLB.

¿Recuerdas el escalón raro de 64 MiB del capítulo 11? Este programa repite la persecución de punteros, pero pidiendo la memoria con `mmap` y diciéndole al sistema, con `madvise`, que use páginas de 4 KiB o páginas grandes de 2 MiB (que en la TLB cuentan como una sola entrada):

```c
// cc: -O2
#define _DEFAULT_SOURCE              // para madvise y mmap (POSIX/Linux, no C estándar)
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <time.h>

static double segundos(void) {
    struct timespec t;
    timespec_get(&t, TIME_UTC);
    return t.tv_sec + t.tv_nsec / 1e9;
}

static double medir(size_t bytes, int consejo) {
    char *zona = mmap(NULL, bytes, PROT_READ | PROT_WRITE,
                      MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    madvise(zona, bytes, consejo);           // páginas grandes, sí o no
    size_t n = bytes / 64;
    char **v = (char **)zona;                // un puntero cada 64 bytes
    size_t *orden = malloc(n * sizeof(size_t));
    uint64_t s = 42;
    for (size_t i = 0; i < n; i++) orden[i] = i;
    for (size_t i = n - 1; i > 0; i--) {
        s ^= s << 13; s ^= s >> 7; s ^= s << 17;
        size_t j = s % (i + 1);
        size_t t = orden[i]; orden[i] = orden[j]; orden[j] = t;
    }
    for (size_t i = 0; i < n; i++)
        v[orden[i] * 8] = (char *)&v[orden[(i + 1) % n] * 8];
    char **p = &v[orden[0] * 8];
    const size_t pasos = 1u << 21;
    double t0 = segundos();
    for (size_t i = 0; i < pasos; i++) p = (char **)*p;
    double ns = (segundos() - t0) * 1e9 / pasos;
    free(orden);
    munmap(zona, bytes);
    return p ? ns : -1;
}

int main(void) {
    size_t tams[] = {4, 32, 256};
    for (int k = 0; k < 3; k++) {
        size_t bytes = tams[k] << 20;
        double pequenas = medir(bytes, MADV_NOHUGEPAGE);
        double grandes = medir(bytes, MADV_HUGEPAGE);
        printf("%4zu MiB: páginas de 4 KiB %5.1f ns, de 2 MiB %5.1f ns\n",
               tams[k], pequenas, grandes);
    }
    return 0;
}
```

Lo nuevo de C: `#define _DEFAULT_SOURCE` activa funciones de Linux y POSIX que el C estándar no incluye; `mmap` pide al sistema una zona de memoria virtual (más abajo lo usarás desde Python) y `munmap` la devuelve. `char **v` es un puntero a punteros: cada posición guarda una dirección, y `v[k * 8]` está a `k * 64` bytes del principio. En mi máquina:

```text
   4 MiB: páginas de 4 KiB  12.9 ns, de 2 MiB  11.2 ns
  32 MiB: páginas de 4 KiB  18.6 ns, de 2 MiB  12.5 ns
 256 MiB: páginas de 4 KiB  88.9 ns, de 2 MiB  75.6 ns
```

Con 4 MiB, ambos caben en la TLB de segundo nivel y la diferencia es pequeña (la del primer nivel, de 72 entradas, solo cubre 288 KiB). Con **32 MiB**, los datos siguen en la L3, pero con páginas de 4 KiB casi cada salto falla en la TLB y paga un recorrido del árbol: 18,6 ns frente a 12,5. Con 256 MiB, la RAM domina, pero las páginas grandes siguen ahorrando unos 13 ns por acceso.

Y un detalle: en el capítulo 11, 32 MiB daba 12,5 ns, igual que aquí con páginas grandes. No era casualidad: en mi sistema, las páginas grandes automáticas (THP, más abajo) están en modo `always`, y aquel `malloc` grande ya las recibía sin pedirlas.

## Fallos de página

Si la MMU encuentra una entrada con el bit **presente** a 0, o un acceso que los permisos no permiten, no puede terminar la traducción. Lanza una **excepción** de la CPU, el **fallo de página** (*page fault*): la instrucción se detiene y la CPU salta a una rutina del núcleo del sistema operativo, que mira qué ha pasado. Hay tres casos:

- **Fallo menor** (*minor*): la página es legítima, pero aún no tiene marco (o el marco ya está en RAM y solo falta la entrada). Lo típico: la primera vez que escribes en memoria recién pedida. El SO busca un marco libre, lo rellena con ceros, escribe la entrada y **repite la instrucción**. Cuesta del orden de un microsegundo: en mi máquina, escribir desde Python en cada página nueva de la prueba de más abajo costó unos 1,1 µs por página, frente a 50 ns al repetir el bucle con las páginas ya asignadas.
- **Fallo mayor** (*major*): la página es legítima pero sus datos están en disco: un fichero mapeado que aún no se ha leído o una página que el SO había mandado al *swap*. Hay que leer del almacenamiento: de decenas de microsegundos (SSD) a milisegundos (disco duro).
- **Acceso inválido**: la dirección no pertenece a ninguna zona del proceso, o la zona no permite esa operación. El SO no puede arreglarlo y envía al proceso la señal SIGSEGV: el ***segmentation fault*** del capítulo 13.

El programa no se entera de los dos primeros: una instrucción ha tardado un poco más. Así el SO puede dar memoria **perezosamente**, cargar los programas página a página y mandar a disco lo poco usado. Cómo decide qué páginas echar, el *swap* o el *copy-on-write* los cuenta el libro previsto *Sistemas operativos*.

## Permisos por página y el *segfault*

Los bits de permiso de cada entrada los comprueba el hardware en cada acceso. Por eso los permisos del mapa de un proceso (`r-xp` para el código, `rw-p` para los datos, capítulo 13) no son decorativos. Un ejemplo: en C, un literal de texto vive en una página de solo lectura, y escribir en él es comportamiento indefinido.

```c
// solo-compilar
#include <stdio.h>

int main(void) {
    char *saludo = "hola";       // el literal está en una página de solo lectura
    printf("%c\n", saludo[0]);   // leer: bien
    fflush(stdout);
    saludo[0] = 'H';             // escribir: comportamiento indefinido
    printf("%s\n", saludo);
    return 0;
}
```

Compila sin un aviso. Al ejecutarlo, en mi máquina:

```text
h
bash: line 1: 375385 Segmentation fault         (core dumped) ./literal
exit: 139
```

La lectura funciona; la escritura provoca un fallo de página por permisos, el SO ve que la zona es de solo lectura y mata el proceso. Un *segmentation fault* es, por tanto, **un fallo de página que el sistema operativo no puede atender**.

El bit **NX** cierra otra puerta. Un ataque clásico era desbordar un buffer de la pila (capítulo 17) con código máquina y saltar a él; con NX, datos, *heap* y pila no son ejecutables, y saltar ahí es otro fallo de página. Por eso los JIT (V8, la JVM) tienen que pedir explícitamente páginas ejecutables para el código que generan.

## Páginas grandes

Además de 4 KiB, x86-64 admite páginas de **2 MiB** (la entrada de la PD apunta directamente a un marco de 2 MiB, saltándose un nivel) y de **1 GiB** (desde la PDPT; mi CPU lo anuncia con el indicador `pdpe1gb`). Ventajas: una entrada de TLB cubre 512 veces más memoria y el recorrido del árbol es más corto. Inconvenientes: hace falta encontrar 2 MiB físicos contiguos y alineados, y se desperdicia memoria si solo usas una parte.

Linux las ofrece de dos formas:

- ***Huge pages* explícitas** (`hugetlbfs`): un grupo reservado de antemano por el administrador. Las usan bases de datos como PostgreSQL (`huge_pages = try`) o máquinas virtuales.
- ***Transparent Huge Pages*** (THP): el núcleo usa páginas de 2 MiB automáticamente en zonas grandes de memoria anónima. Se configura en `/sys/kernel/mm/transparent_hugepage/enabled`: `always`, `madvise` (solo donde el programa lo pide con `madvise`, como en el programa de arriba) o `never`.

En mi máquina está en `always`, y `AnonHugePages` en `/proc/meminfo` dice cuánta memoria está en páginas de 2 MiB. THP no es gratis: compactar memoria para conseguir bloques de 2 MiB cuesta CPU, y Redis, por ejemplo, recomienda desactivarlo por los picos de latencia.

## Reservar no es usar: RSS y *overcommit*

Pedir memoria no la gasta. Cuando un programa pide 1 GiB, el SO solo apunta que esa zona de direcciones virtuales es válida; los marcos llegan uno a uno, con un fallo menor, la primera vez que se toca cada página.

Linux distingue las dos cifras en `/proc/self/status`: **VmSize** (memoria virtual reservada) y **VmRSS** (*resident set size*: páginas que de verdad están en RAM). Mídelo desde Python con `mmap`, que pide una zona de memoria virtual directamente al SO, como haría `malloc` con un bloque grande:

```python
import resource

def memoria(campo):
    """Valor en KiB de un campo de /proc/self/status (Linux)."""
    with open("/proc/self/status") as f:
        for linea in f:
            if linea.startswith(campo + ":"):
                return int(linea.split()[1])

def fallos_menores():
    return resource.getrusage(resource.RUSAGE_SELF).ru_minflt

GiB = 1 << 30
rss0, virtual0 = memoria("VmRSS"), memoria("VmSize")
zona = mmap.mmap(-1, GiB, flags=mmap.MAP_PRIVATE | mmap.MAP_ANONYMOUS)
zona.madvise(mmap.MADV_NOHUGEPAGE)                 # páginas de 4 KiB, para contarlas

print(memoria("VmSize") - virtual0 >= GiB // 1024)  # => True
print(memoria("VmRSS") - rss0 < 10 * 1024)  # => True
```

La memoria virtual ha crecido 1 GiB (1 048 576 KiB) y la residente, casi nada. Ahora escribe un byte en cada página de la primera mitad:

```python
f0 = fallos_menores()
for i in range(0, GiB // 2, mmap.PAGESIZE):
    zona[i] = 1
fallos = fallos_menores() - f0

print(512 * 1024 <= memoria("VmRSS") - rss0 < 530 * 1024)  # => True
print(131072 <= fallos < 135000)  # => True
zona.close()
print(memoria("VmRSS") - rss0 < 10 * 1024)  # => True
```

512 MiB tocados son 131 072 páginas de 4 KiB, y cada una ha costado un fallo de página menor (en mi máquina, 131 073: uno más de algo del propio intérprete). El RSS sube exactamente lo tocado, 512 MiB, y al cerrar la zona vuelve a bajar. La otra mitad del GiB nunca ha ocupado RAM.

`malloc` hace lo mismo: en glibc, los bloques grandes (por defecto, de más de 128 KiB) se piden al SO con `mmap`. Puedes comprobarlo llamando a `malloc` de la biblioteca de C con `ctypes`:

```python
import ctypes

libc = ctypes.CDLL(None)                       # las funciones ya cargadas: libc
libc.malloc.restype = ctypes.c_void_p
libc.malloc.argtypes = [ctypes.c_size_t]
libc.free.argtypes = [ctypes.c_void_p]

rss0, virtual0 = memoria("VmRSS"), memoria("VmSize")
p = libc.malloc(GiB)
print(p is not None, memoria("VmSize") - virtual0 >= GiB // 1024)  # => True True
print(memoria("VmRSS") - rss0 < 10 * 1024)  # => True
libc.free(p)
```

Si las reservas no gastan, el SO puede prometer más memoria de la que tiene: es el ***overcommit***. En Linux lo controla `/proc/sys/vm/overcommit_memory`: con `0` (por defecto) aplica una heurística que rechaza solo las peticiones disparatadas; con `1`, acepta todo; con `2`, no promete más de un límite calculado. Mi máquina está en `0`, con 30 GiB de RAM y 30 de *swap*:

```python
for gib in (16, 64):
    try:
        mmap.mmap(-1, gib * GiB, flags=mmap.MAP_PRIVATE | mmap.MAP_ANONYMOUS).close()
        print(f"{gib} GiB: concedido")
    except OSError as error:
        print(f"{gib} GiB: {error}")
```

```text
16 GiB: concedido
64 GiB: [Errno 12] Cannot allocate memory
```

16 GiB se conceden sin pestañear, aunque no se usen; 64 GiB, más que RAM y *swap* juntas, se rechazan. El resultado depende de la máquina, por eso no va anotado.

La consecuencia es incómoda: en Linux, `malloc` casi nunca devuelve `NULL`. El problema llega cuando los procesos **tocan** más páginas de las que caben: el núcleo no puede atender un fallo de página y, como el `malloc` ya devolvió éxito, despierta al ***OOM killer***, que elige un proceso (normalmente el que más memoria usa) y lo mata con SIGKILL.

## Contenedores y el OOM

En Docker o Kubernetes, el límite de memoria de un contenedor (`--memory=512m`, `resources.limits.memory`) lo aplica un **cgroup** de Linux: un grupo de procesos con su propia contabilidad. Lo que cuenta ese límite no es la memoria virtual, sino las **páginas que el grupo tiene en RAM**: las anónimas (*heap*, pilas: el RSS de sus procesos) y también la caché de ficheros que han leído o escrito, aunque esta el núcleo puede soltarla antes de llegar al límite. Dentro del contenedor (cgroup v2), `/sys/fs/cgroup/memory.max` es el límite, `memory.current` lo que hay en RAM y `memory.events` cuenta las muertes por OOM.

Cuando una página nueva haría pasar `memory.current` del límite y no hay caché que soltar, el OOM killer actúa **dentro del grupo**: mata un proceso del contenedor. Desde fuera ves que el contenedor murió con código 137 (128 + 9, SIGKILL) y, en Kubernetes, el estado `OOMKilled`. No hay excepción de Python ni *traceback*: SIGKILL no se puede capturar.

Consecuencias: 4 *workers* de Gunicorn que cargan cada uno un modelo de 300 MiB necesitan más de 1,2 GiB residentes; un pico de RSS mata el contenedor aunque la media sea baja, porque el límite se aplica en cada fallo de página; y una VmSize enorme no importa, porque son direcciones reservadas que nunca se tocan.

## Resumen

- Cada proceso usa **direcciones virtuales**; el hardware las traduce a **físicas** en cada acceso. Eso da aislamiento, reubicación y memoria que no tiene por qué estar en RAM.
- Se traduce por **páginas** de 4 KiB (marcos en físico). El desplazamiento de 12 bits se copia tal cual.
- x86-64 usa una **tabla de páginas de 4 niveles** con direcciones de 48 bits (9 + 9 + 9 + 9 + 12); existe un quinto nivel con 57 bits. Las direcciones deben ser **canónicas**.
- La **MMU** traduce y la **TLB** cachea traducciones. En mi Ryzen, 72 + 3 072 entradas: unos 12 MiB con páginas de 4 KiB. Con saltos aleatorios sobre 32 MiB, las páginas de 2 MiB bajaron la latencia de 18,6 a 12,5 ns.
- Un **fallo de página** menor da un marco a una página nueva; uno mayor lee de disco; si el acceso es inválido, el SO envía SIGSEGV: el *segmentation fault*.
- Cada página tiene permisos (escritura, usuario, **NX**) que comprueba el hardware.
- **Reservar no es usar**: VmSize frente a VmRSS. Las páginas se asignan al tocarlas (131 072 fallos menores por 512 MiB). Con el ***overcommit***, cuando la RAM no alcanza actúa el **OOM killer**.
- El límite de memoria de un contenedor cuenta **páginas residentes** del cgroup; superarlo acaba en SIGKILL (código 137).

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Cuántas tablas de páginas (de 4 KiB cada una) hacen falta como mínimo para traducir una única página de 4 KiB? ¿Y para 1 GiB contiguo de páginas de 4 KiB, alineado a 1 GiB?</summary>

Para una sola página hace falta un camino completo del árbol: una PML4, una PDPT, una PD y una PT. **Cuatro tablas** (16 KiB de tablas para 4 KiB de datos).

Para 1 GiB: son 262 144 páginas. Cada PT tiene 512 entradas y cubre 2 MiB, así que hacen falta 512 PT. Esas 512 PT las apunta una sola PD (512 entradas × 2 MiB = 1 GiB), que cuelga de una PDPT, que cuelga de la PML4. Total:

```python
pt = (1 << 30) // (512 * 4096)
print(pt, pt + 3, (pt + 3) * 4, "KiB")  # => 512 515 2060 KiB
```

Unos 2 MiB de tablas por cada GiB mapeado con páginas de 4 KiB: el 0,2 %. Con páginas de 2 MiB, las PT desaparecen (la PD apunta directamente a los marcos) y bastan 3 tablas.
</details>

<details class="ej" markdown="1">
<summary>2. Pide con <code>mmap</code> una zona de 100 MiB, toca solo una de cada 16 páginas y mide cuánto sube el RSS. Predice el resultado antes de ejecutarlo.</summary>

Cada página tocada se asigna entera, aunque escribas un byte: 25 600 páginas / 16 = 1 600 páginas = 6 400 KiB.

```python
rss0 = memoria("VmRSS")
z = mmap.mmap(-1, 100 << 20, flags=mmap.MAP_PRIVATE | mmap.MAP_ANONYMOUS)
z.madvise(mmap.MADV_NOHUGEPAGE)
for i in range(0, 100 << 20, 16 * mmap.PAGESIZE):
    z[i] = 1
subida = memoria("VmRSS") - rss0
print(6400 <= subida < 6400 + 1024)  # => True
z.close()
```

Sin el `madvise`, con THP en `always`, cada byte tocado podría asignar 2 MiB enteros y el RSS subiría casi los 100 MiB: la cara mala de las páginas grandes con accesos dispersos.
</details>

<details class="ej" markdown="1">
<summary>3. Un contenedor con una API de FastAPI y límite de 1 GiB muere con <code>OOMKilled</code> cada pocas horas, siempre durante una exportación a CSV. Las métricas de Python (<code>tracemalloc</code>) dicen que el pico es de 400 MiB. ¿Qué puede estar pasando y qué mirarías?</summary>

El límite cuenta páginas residentes de **todo el cgroup**, no lo que ve `tracemalloc` (que solo sigue las reservas de objetos de Python). Candidatos:

1. **Varios procesos**: 2 o 3 *workers*, cada uno con su RSS base (intérprete, bibliotecas), más el pico de 400 MiB del que exporta, pasan de 1 GiB.
2. **Memoria nativa**: el driver de la base de datos o una librería de compresión reservan en C, fuera de `tracemalloc`; y la fragmentación de `malloc` hace que el RSS no baje tras el pico (*Python por dentro*, capítulo 6).
3. **Caché de ficheros**: si el CSV se escribe en un fichero temporal, sus páginas cuentan en el cgroup mientras están en memoria.

Qué mirar: `memory.stat` del cgroup durante una exportación (separa `anon` de `file`) y el RSS de cada proceso. La solución suele ser no materializar la exportación: generar el CSV en *streaming* (`StreamingResponse` con un cursor del servidor), para que la memoria residente no dependa del tamaño del resultado.
</details>
