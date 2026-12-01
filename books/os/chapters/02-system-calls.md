# Las llamadas al sistema

En el capítulo 1 viste que un programa en el anillo 3 no puede tocar el hardware: ni el disco, ni la red, ni la tabla de páginas. Pero tu API de FastAPI lee peticiones, consulta una base de datos y escribe logs. Todo eso lo hace **pidiéndoselo al kernel**, y la forma de pedírselo es una **llamada al sistema** (*system call*, o *syscall*). Es la frontera más importante del libro: todo lo que un programa hace fuera de su propia memoria pasa por ella.

En este capítulo verás qué ocurre en esa frontera: la instrucción `syscall`, los registros, qué hace el kernel al otro lado; cómo se notifican los errores (`errno`); qué papel tiene glibc; cómo algunas «llamadas» no entran en el kernel (el vDSO); cuánto cuesta una llamada, medido; y cómo espiar las llamadas de cualquier programa con **strace**, la herramienta que más usarás en este libro.

## Cómo se pide algo al kernel

Una llamada al sistema se parece a una llamada a función, pero no se puede saltar al kernel con `call`: sus páginas no son accesibles desde el anillo 3 (capítulo 1). x86-64 tiene una instrucción dedicada, **`syscall`**, que hace tres cosas a la vez:

1. Guarda la dirección de vuelta (el `rip` del programa) en el registro `rcx`, y los indicadores (`rflags`) en `r11`.
2. Cambia al **anillo 0**.
3. Salta a la dirección que el kernel escribió al arrancar en un registro especial de la CPU (un MSR llamado `LSTAR`). El programa no elige adónde va: siempre entra por la misma puerta.

Qué se pide va, por convenio, en registros, como en la convención System V del capítulo 17 de *Cómo funciona un ordenador*, con un cambio:

| Dato | Registro |
|---|---|
| Número de la llamada | `rax` |
| Argumentos 1 a 6 | `rdi`, `rsi`, `rdx`, **`r10`**, `r8`, `r9` |
| Resultado | `rax` |

El cuarto argumento va en `r10` y no en `rcx` como en una función normal, porque `syscall` usa `rcx` para guardar la dirección de vuelta. Y no hay más de seis argumentos: si una llamada necesita más datos, recibe un puntero a una estructura.

En x86-64, `read` es la 0, `write` la 1, `getpid` la 39, `getppid` la 110, `exit_group` la 231 (están en `/usr/include/asm/unistd_64.h`; en mi máquina, hasta la 471). Los números son **de cada arquitectura**: en ARM64, `write` es la 64. Y Linux nunca cambia el número ni el comportamiento de una llamada existente, para no romper programas antiguos: las mejoras llegan como llamadas nuevas (`open` → `openat` → `openat2`).

## Al otro lado: qué hace el kernel

Desde `syscall` hasta la vuelta, en Linux sobre x86-64, a grandes rasgos:

```text
  programa (anillo 3)              kernel (anillo 0)
  rax=1 rdi=1 rsi=buf rdx=5
  syscall ──────────────────────►  entry_SYSCALL_64:
                                     cambia a la pila del kernel del hilo
                                     guarda todos los registros (pt_regs)
                                     comprueba el número (¿existe?)
                                     llama a la función: ksys_write(…)
                                       comprueba fd, permisos, puntero
                                       copia los datos desde tu memoria
                                     pone el resultado en rax
  ◄──────────────────────────────  restaura registros, sysret
  sigue en la instrucción siguiente
```

Tres detalles importan:

- **Cada hilo tiene su propia pila del kernel** (16 KiB en x86-64). El kernel no usa la tuya: podría apuntar a cualquier sitio.
- **El kernel no se fía de tus punteros.** Comprueba que están en la mitad del usuario y copia con funciones especiales (`copy_from_user`) que sobreviven a un fallo de página. Si el puntero es basura, la llamada devuelve `EFAULT` en vez de romper el kernel.
- La llamada **puede dormir**. Si lees de una tubería vacía, el kernel marca tu hilo como «esperando», da la CPU a otro (capítulo 6) y solo vuelve a ti cuando hay datos. Para tu programa, `read` simplemente ha tardado.

El número elige la función a partir de una tabla (`arch/x86/entry/syscalls/syscall_64.tbl` en el código del kernel; desde Linux 6.9, por una mitigación de seguridad, compilada como un `switch` en vez de un array de punteros).

## La llamada a mano, en C

Puedes ejecutar `syscall` tú mismo, sin glibc, con ensamblador en línea. Este programa escribe en la salida estándar (el descriptor 1, capítulo 17) con la llamada `write` hecha a mano:

```c
#define _GNU_SOURCE
#include <errno.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>

static long mi_write(long fd, const void *datos, long n) {
    long resultado;
    __asm__ volatile("syscall"
                     : "=a"(resultado)                     // rax: el resultado
                     : "a"(1L), "D"(fd), "S"(datos), "d"(n) // rax=1, rdi, rsi, rdx
                     : "rcx", "r11", "memory");             // syscall pisa rcx y r11
    return resultado;
}

int main(void) {
    mi_write(1, "hola desde syscall\n", 19);  // => hola desde syscall
    long r = mi_write(99, "x", 1);              // el descriptor 99 no existe
    printf("a mano: %ld\n", r);  // => a mano: -9
    fflush(stdout);

    ssize_t r2 = write(99, "x", 1);             // la misma llamada, con glibc
    printf("glibc: %zd, errno = %s\n", r2, strerrorname_np(errno));  // => glibc: -1, errno = EBADF
    return 0;
}
```

Las restricciones del `__asm__` dicen en qué registro va cada cosa (`a` es `rax`, `D` es `rdi`, `S` es `rsi`, `d` es `rdx`) y cuáles quedan destruidos. Con un descriptor que no existe, el kernel devuelve **`-9`**: los errores son un número entre −4095 y −1, el código de error cambiado de signo (9 es `EBADF`, *bad file descriptor*).

glibc traduce ese convenio al de POSIX: **devuelve −1 y guarda el código en `errno`**. Puedes verlo en el código máquina de la función `dup` de glibc 2.44 en mi máquina:

```bash
objdump -d --no-show-raw-insn --start-address=0x1353b0 --stop-address=0x1353d5 /usr/lib/libc.so.6
```

```text
00000000001353b0 <dup>:
  1353b0:	endbr64
  1353b4:	mov    $0x20,%eax                  ; rax = 32, el número de dup
  1353b9:	syscall
  1353bb:	cmp    $0xfffffffffffff001,%rax    ; ¿es un valor entre -4095 y -1?
  1353c1:	jae    1353c4 <dup+0x14>
  1353c3:	ret                                ; no: devolverlo tal cual
  1353c4:	mov    0x10891d(%rip),%rcx
  1353cb:	neg    %eax                        ; sí: cambiarle el signo…
  1353cd:	mov    %eax,%fs:(%rcx)             ; …guardarlo en errno…
  1353d0:	or     $0xffffffffffffffff,%rax    ; …y devolver -1
  1353d4:	ret
```

(Los comentarios con `;` son míos.) El `%fs:` delata que `errno` no es una variable global normal: cada hilo tiene la suya (capítulo 5), para que dos hilos que fallan a la vez no se pisen. Y **`errno` solo significa algo justo después de una llamada que ha fallado**: las que tienen éxito no lo ponen a 0, y cualquier llamada intermedia (un `printf`) puede cambiarlo. Los nombres (`EBADF`, `ENOENT`…) los fija POSIX; los números, cada sistema.

## glibc frente a `syscall(2)`

Entre tu código y `syscall` casi siempre hay una función de glibc. Muchas son envolturas finas como `dup`; otras hacen más: `printf` acumula en un *buffer* y solo llama a `write` cuando conviene (capítulo 17), `fork` ejecuta la llamada `clone` y los manejadores de `pthread_atfork`, y `exit` vacía los *buffers* antes de `exit_group`. Para una llamada que glibc no envuelve (algunas recientes tardan en tener función propia), está la función genérica `syscall`:

```c
#define _GNU_SOURCE
#include <stdio.h>
#include <sys/syscall.h>
#include <unistd.h>

int main(void) {
    long directo = syscall(SYS_getppid);        // número 110, sin envoltura específica
    printf("%d\n", directo == getppid());  // => 1
    printf("%d\n", SYS_getppid);  // => 110
    return 0;
}
```

Python expone las llamadas en el módulo `os` casi una a una, con los mismos nombres y con los errores convertidos en `OSError` (con el `errno` dentro). Con `ctypes` puedes llamar incluso a `syscall` de glibc:

```python
import ctypes
import errno
import os

libc = ctypes.CDLL(None, use_errno=True)       # las funciones de C ya cargadas: glibc
print(libc.syscall(39) == os.getpid())  # => True

fd = os.open("/dev/null", os.O_WRONLY)
os.close(fd)                                   # ahora fd no es un descriptor válido
try:
    os.write(fd, b"x")
except OSError as e:
    print(e.errno, errno.errorcode[e.errno])  # => 9 EBADF
```

## El vDSO: llamadas que no entran en el kernel

Algunas peticiones son tan frecuentes y sencillas que entrar en el kernel sería un despilfarro. El caso típico es la hora: un servidor web la consulta varias veces por petición, para logs y métricas. Para eso el kernel **mapea en cada proceso una pequeña biblioteca propia**, el **vDSO** (*virtual dynamic shared object*), y unas páginas de datos de solo lectura que mantiene al día (`vvar`), con lo necesario para calcular la hora con el contador de ciclos de la CPU (el TSC) sin cambiar de anillo.

Lo ves en el mapa de cualquier proceso (salida de `cat /proc/self/maps` en mi máquina, recortada):

```text
7f577d08b000-7f577d08f000 r--p 00000000 00:00 0      [vvar]
7f577d08f000-7f577d091000 r--p 00000000 00:00 0      [vvar_vclock]
7f577d091000-7f577d093000 r-xp 00000000 00:00 0      [vdso]
```

Al arrancar un programa, el kernel le pasa la dirección del vDSO en el **vector auxiliar** (*auxv*), pares clave-valor que deja en la pila junto a los argumentos y el entorno. glibc la lee y, desde entonces, `clock_gettime`, `gettimeofday` o `getcpu` son llamadas a función dentro de tu proceso. La clave 33 (`AT_SYSINFO_EHDR`) apunta justo al principio de `[vdso]`:

```python
import struct

with open("/proc/self/auxv", "rb") as f:
    auxv = dict(struct.iter_unpack("QQ", f.read()))   # pares (clave, valor) de 64 bits

AT_SYSINFO_EHDR = 33
with open("/proc/self/maps") as f:
    linea = next(l for l in f if l.rstrip().endswith("[vdso]"))
inicio_vdso = int(linea.split("-")[0], 16)
print(auxv[AT_SYSINFO_EHDR] == inicio_vdso)  # => True
```

Y `strace`, que solo ve las llamadas que entran en el kernel, no ve ninguna `clock_gettime`. Con un programa que la llama mil veces y luego llama mil veces a `getppid`, en mi máquina:

```bash
strace -c ./vdso
```

```text
% time     seconds  usecs/call     calls    errors syscall
 98,45    0,000637           0      1000           getppid
…
100,00    0,000647           0      1034         1 total
```

(Recortada.) Las mil de `getppid` están; las de `clock_gettime`, no. El vDSO es un detalle de Linux, no de POSIX, y depende de la fuente de reloj: si el kernel no se fía del TSC (pasa en algunas máquinas virtuales), el vDSO recurre a la llamada de verdad y `time.time()` se vuelve bastante más lento.

## Cuánto cuesta una llamada

Entrar y salir del kernel no es gratis: guardar y restaurar registros, cambiar de pila, comprobar argumentos y, desde 2018, las **mitigaciones** de vulnerabilidades de ejecución especulativa (Meltdown, Spectre y sucesoras), que limpian o aíslan estructuras internas de la CPU al cruzar la frontera. Compara una función normal, `getppid` (el kernel solo lee un campo) y `clock_gettime` por el vDSO:

```c
#define _GNU_SOURCE
#include <stdio.h>
#include <sys/syscall.h>
#include <time.h>
#include <unistd.h>

__attribute__((noinline)) static long funcion(long x) { return x + 1; }

static double ahora(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec + t.tv_nsec / 1e9;
}

int main(void) {
    const long n = 2000000;
    volatile long s = 0;
    struct timespec t;
    double t0 = ahora();
    for (long i = 0; i < n; i++) s += funcion(i);
    double t1 = ahora();
    for (long i = 0; i < n; i++) s += syscall(SYS_getppid);
    double t2 = ahora();
    for (long i = 0; i < n; i++) { clock_gettime(CLOCK_MONOTONIC, &t); s += t.tv_nsec; }
    double t3 = ahora();
    printf("función normal:   %6.1f ns\n", (t1 - t0) * 1e9 / n);
    printf("getppid (kernel): %6.1f ns\n", (t2 - t1) * 1e9 / n);
    printf("clock_gettime:    %6.1f ns\n", (t3 - t2) * 1e9 / n);
    return s == 42;                              // usar s para que no se elimine
}
```

En mi máquina (Ryzen 7 7800X3D, Linux 7.3), con GCC y con Clang los resultados son casi iguales:

```text
función normal:      1.2 ns
getppid (kernel):  250.9 ns
clock_gettime:      16.3 ns
```

Una llamada al sistema que no hace nada cuesta unos **250 ns**: doscientas veces una llamada a función, y unas quince veces la consulta de la hora por el vDSO. Buena parte de esa cifra son las mitigaciones que este kernel aplica a este procesador; puedes ver cuáles en `/sys/devices/system/cpu/vulnerabilities/`:

```bash
grep -H . /sys/devices/system/cpu/vulnerabilities/* | grep -v 'Not affected'
```

```text
…/spec_rstack_overflow:Mitigation: Safe RET
…/spec_store_bypass:Mitigation: Speculative Store Bypass disabled via prctl
…/spectre_v1:Mitigation: usercopy/swapgs barriers and __user pointer sanitization
…/tsa:Mitigation: Clear CPU buffers
…/vmscape:Mitigation: IBPB before exit to userspace
```

(Rutas recortadas.) En otra CPU o con otro kernel, la cifra puede ser la mitad o el doble; lo que importa es el orden de magnitud: cientos de nanosegundos. Desde Python se suma el intérprete: con `timeit`, en mi máquina, una función vacía costó 14 ns, `os.getppid()` 297 ns y `time.time()` (vDSO) 37 ns.

## strace: espiar las llamadas de un programa

**strace** ejecuta un programa (o se engancha a uno que corre, con `-p PID`) y muestra cada llamada al sistema con sus argumentos y su resultado. Usa `ptrace`, la llamada de los depuradores: el kernel detiene al programa en cada entrada y salida para que strace mire, así que todo va mucho más lento. Úsalo para entender, no para medir. Un `cat` de un fichero de 5 bytes (salida real, recortada por el principio):

```bash
strace cat saludo.txt
```

```text
…
openat(AT_FDCWD, "saludo.txt", O_RDONLY) = 3
fstat(3, {st_mode=S_IFREG|0644, st_size=5, ...}) = 0
fadvise64(3, 0, 0, POSIX_FADV_SEQUENTIAL) = 0
mmap(NULL, 270336, PROT_READ|PROT_WRITE, MAP_PRIVATE|MAP_ANONYMOUS, -1, 0) = 0x7fe240973000
read(3, "hola\n", 262144)               = 5
write(1, "hola\n", 5hola
)                   = 5
read(3, "", 262144)                     = 0
close(3)                                = 0
munmap(0x7fe240973000, 270336)          = 0
close(1)                                = 0
close(2)                                = 0
exit_group(0)                           = ?
+++ exited with 0 +++
```

Se lee como un programa: abre el fichero (descriptor 3), pregunta su tamaño, avisa de que lo leerá en orden (`fadvise64`), reserva un *buffer* de 256 KiB con `mmap`, lee 5 bytes, los escribe en el descriptor 1, lee otra vez y recibe 0 (fin de fichero) y termina. Lo recortado, unas 35 llamadas, es el arranque: el enlazador dinámico mapea glibc (capítulo 15 del libro anterior) y glibc carga la configuración regional. En total, 48 llamadas para mostrar 5 bytes.

`strace -c` resume en vez de listar. Con un `print("hola")` en Python 3.14 (ordenado por número de llamadas, con `-S calls`):

```bash
strace -c -S calls python -c 'print("hola")'
```

```text
% time     seconds  usecs/call     calls    errors syscall
------ ----------- ----------- --------- --------- ------------------
 48,40    0,000106           1        66           rt_sigaction
  3,65    0,000008           0        58        19 newfstatat
  5,48    0,000012           0        30           read
  5,94    0,000013           0        30           fstat
  3,65    0,000008           0        29         4 openat
  0,00    0,000000           0        27           mmap
  4,11    0,000009           0        26           close
…
100,00    0,000219           0       354        31 total
```

354 llamadas, y solo una es el `write(1, "hola\n", 5)` que querías. El resto es el arranque del intérprete: configurar señales (`rt_sigaction`, una por señal), buscar módulos por las carpetas de `sys.path` (`newfstatat` y `openat`, con errores `ENOENT` en las rutas donde no están), leer los `.pyc` y mapear bibliotecas. Con `python -S` (sin importar `site`) bajan a unas 317. Por eso arrancar Python cuesta decenas de milisegundos.

Las opciones que más usarás:

| Opción | Para qué |
|---|---|
| `-e trace=openat,read` | Filtrar llamadas concretas (también clases: `trace=%file`, `%network`, `%process`) |
| `-f` | Seguir a los procesos hijos e hilos (imprescindible con `subprocess` o *workers*) |
| `-p PID` | Engancharse a un proceso que ya corre (por ejemplo, uno colgado: ¿en qué llamada espera?) |
| `-c` | Resumen: cuántas llamadas de cada tipo y cuántos errores |
| `-T` / `-tt` | Tiempo dentro de cada llamada / hora de cada una |
| `-o fichero` | Escribir la traza en un fichero en vez de en la salida de error |

Un diagnóstico típico: un programa dice «no encuentro la configuración» sin decir dónde la busca; `strace -f -e trace=%file programa 2>&1 | grep ENOENT` enseña cada ruta que ha intentado abrir. Y así lista `ls` un directorio (traza real, filtrada):

```bash
strace -e trace=openat,getdents64,write ls demo
```

```text
openat(AT_FDCWD, "demo", O_RDONLY|O_NONBLOCK|O_CLOEXEC|O_DIRECTORY) = 3
getdents64(3, 0x5612844717a0 /* 4 entries */, 32768) = 112
getdents64(3, 0x5612844717a0 /* 0 entries */, 32768) = 0
write(1, "a.txt\nb.txt\n", 12a.txt
b.txt
)          = 12
```

Un directorio se abre como un fichero y se lee con `getdents64`, que devuelve sus entradas (`a.txt`, `b.txt`, `.` y `..`). macOS no tiene strace; su equivalente aproximado es `dtruss`.

## Por qué leer de byte en byte es lento

Si cada llamada al sistema cuesta cientos de nanosegundos, un programa que hace una llamada por byte va a ser lento, por rápido que sea el disco. Compara leer un fichero de 100 000 bytes con `os.read(fd, 1)`, una llamada por byte, frente a `f.read(1)` sobre un fichero abierto con `open`, que tiene un *buffer* en espacio de usuario:

```python
import tempfile
import time

TAM = 100_000
with tempfile.NamedTemporaryFile(delete=False) as f:
    f.write(b"x" * TAM)
    ruta = f.name

def sin_buffer():                     # una llamada al sistema por byte
    fd = os.open(ruta, os.O_RDONLY)
    n = 0
    while os.read(fd, 1):
        n += 1
    os.close(fd)
    return n

def con_buffer():                     # open() lee bloques grandes por debajo
    n = 0
    with open(ruta, "rb") as f:
        while f.read(1):
            n += 1
    return n

for funcion in (sin_buffer, con_buffer):
    t0 = time.perf_counter()
    n = funcion()
    t = time.perf_counter() - t0
    print(f"{funcion.__name__}: {n} bytes, {t / n * 1e9:.0f} ns por byte")
os.remove(ruta)
```

En mi máquina:

```text
sin_buffer: 100000 bytes, 533 ns por byte
con_buffer: 100000 bytes, 33 ns por byte
```

Dieciséis veces más lento, y `strace -e trace=read` lo explica: la versión sin *buffer* hace una llamada `read` por byte, más de 100 000; la otra, dos, porque `open` pide al kernel bloques de 128 KiB (`io.DEFAULT_BUFFER_SIZE` en Python 3.14 y 3.15) y reparte los bytes desde su memoria. En los dos casos los datos venían de la caché de páginas (capítulo 19), sin tocar el disco: toda la diferencia es cruzar la frontera. Por eso `cat` pide bloques de 256 KiB, `print` acumula antes de escribir y un log que hace `flush` en cada línea puede frenar un servidor (capítulo 17).

## Resumen

- Una **llamada al sistema** es la única forma de que un programa pida algo al kernel. En x86-64 se hace con la instrucción **`syscall`**: número en `rax`, argumentos en `rdi`, `rsi`, `rdx`, `r10`, `r8`, `r9`, resultado en `rax`.
- `syscall` salta a una entrada fija del kernel, que usa su propia pila, valida argumentos y punteros, ejecuta la función (puede dormir) y vuelve con `sysret`. Los números son de cada arquitectura y no cambian nunca.
- El kernel devuelve los errores como un **número negativo** (−4095 a −1); glibc lo convierte en **−1 y `errno`**, que es propio de cada hilo y solo vale justo después del fallo. Python lo convierte en `OSError`.
- glibc envuelve las llamadas; la función `syscall()` permite hacer cualquiera por número.
- El **vDSO** es código del kernel mapeado en cada proceso: `clock_gettime` y compañía se resuelven sin entrar en el kernel y no aparecen en strace.
- Una llamada vacía cuesta del orden de **cientos de nanosegundos**, en parte por las mitigaciones de seguridad. Hacer una llamada por byte es la receta de la lentitud: por eso existen los *buffers*.
- **strace** muestra las llamadas de un programa: `-f` para seguir hijos, `-e trace=` para filtrar, `-c` para resumir, `-p` para engancharse.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué el kernel no puede simplemente confiar en el puntero <code>rsi</code> que le pasa <code>write</code> y leer de él? Piensa en qué pasaría si el programa pasara una dirección de la mitad alta, la del kernel.</summary>

El kernel corre en el anillo 0 y **puede leer cualquier dirección**, incluidas las suyas. Si no comprobara el puntero, un programa podría pedir `write(fd, direccion_del_kernel, 4096)` y el kernel copiaría su propia memoria (claves, datos de otros procesos) a un fichero del atacante.

Por eso cada puntero del espacio de usuario se trata como hostil: se comprueba que está en la mitad baja (`access_ok`) y se copia con funciones (`copy_from_user`, `copy_to_user`) que, si la página no existe, devuelven un error en vez de provocar un fallo fatal del kernel: la llamada acaba en `EFAULT`. La mitigación *spectre_v1* («`__user pointer sanitization`») refuerza esa comprobación contra la ejecución especulativa.
</details>

<details class="ej" markdown="1">
<summary>2. Usa <code>ctypes</code> para llamar a <code>syscall</code> de glibc con el número de <code>getppid</code> (110) y comprueba que coincide con <code>os.getppid()</code>. Después provoca un error: llama a <code>close</code> (número 3) sobre un descriptor que no existe y lee <code>errno</code> con <code>ctypes.get_errno()</code>.</summary>

```python
print(libc.syscall(110) == os.getppid())  # => True

fd = os.open("/dev/null", os.O_RDONLY)
os.close(fd)                              # fd ya no es válido
r = libc.syscall(3, fd)                   # close(fd) por número
print(r, errno.errorcode[ctypes.get_errno()])  # => -1 EBADF
```

`syscall` de glibc aplica el convenio de las envolturas: el kernel devuelve −9 y glibc lo convierte en −1 y `errno = 9`. `use_errno=True` (al crear `libc`) hace que `ctypes` guarde una copia de `errno` justo después de la llamada, antes de que otra llamada interna del intérprete lo cambie.
</details>

<details class="ej" markdown="1">
<summary>3. Un compañero ha escrito un servicio en FastAPI que, por cada petición, escribe una línea de log en un fichero con <code>open(ruta, "a")</code>, <code>write</code> y <code>close</code>. Bajo carga, el servicio va lento y en el perfil de CPU domina el tiempo «de sistema». ¿Qué le dirías y cómo lo comprobarías?</summary>

Cada línea cuesta al menos tres llamadas (`openat`, `write`, `close`), y `openat` es cara: recorre la ruta componente a componente, comprueba permisos y crea estructuras en el kernel. Con miles de peticiones por segundo, es tiempo de CPU en modo kernel (el «sys» de `time` o de `top`) sin nada útil.

Para comprobarlo, engánchate al proceso durante unos segundos de carga con `strace -c -f -p <PID>` (y Ctrl+C para ver el resumen). Si `openat` y `close` aparecen tantas veces como peticiones, es eso.

La solución es abrir el fichero **una vez**: `logging` con un `FileHandler` hace exactamente eso. En contenedores, lo habitual es escribir a la salida estándar y que el entorno recoja los logs. Ojo: lo acumulado en un *buffer* se pierde si el proceso muere de golpe (SIGKILL, capítulo 7); es el equilibrio entre rendimiento y durabilidad del capítulo 19.
</details>
