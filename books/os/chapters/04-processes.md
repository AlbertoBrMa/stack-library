# Procesos

Cuando ejecutas `uvicorn main:app --workers 4` aparecen cinco procesos; cuando un `subprocess.run(["git", "status"])` devuelve un código de salida, alguien lo ha guardado y te lo ha entregado. Detrás está una de las abstracciones centrales del sistema operativo, el **proceso**, y tres llamadas que en Unix lo hacen casi todo: **`fork`**, **`exec`** y **`wait`**.

En este capítulo verás qué es un proceso para el kernel, cómo se crea (clonándose), por qué crear y cambiar de programa son dos pasos, por qué clonar un proceso de 2 GiB cuesta milisegundos, sus estados, qué son los **zombis** y los **huérfanos**, y qué hace `subprocess` por debajo. Los ejemplos van en C y en Python, cuyo módulo `os` expone estas llamadas casi tal cual.

## Qué es un proceso para el kernel

Un programa es un fichero ELF en el disco (capítulo 15 de *Cómo funciona un ordenador*). Un **proceso** es un programa **en ejecución**: ese código más todo lo que necesita para correr. Ejecuta el mismo programa diez veces y tendrás diez procesos. Para el kernel, cada proceso (y cada hilo, capítulo 5) es una estructura, la **`task_struct`** (`include/linux/sched.h`), de cientos de campos. Lo esencial:

| Qué | Para qué |
|---|---|
| PID, PID del padre, hijos | Identidad y lugar en el árbol de procesos |
| Estado | Ejecutándose, esperando, parado, zombi… |
| Registros guardados | Para reanudarlo donde se quedó cuando vuelva a la CPU (capítulo 6) |
| Espacio de direcciones (`mm`) | Su tabla de páginas y sus zonas de memoria (capítulo 9) |
| Tabla de descriptores (`files`) | Los ficheros, tuberías y *sockets* abiertos (capítulo 17) |
| Directorio actual y raíz (`fs`) | Desde dónde se resuelven las rutas relativas |
| Credenciales (`cred`) | Usuario y grupo, *capabilities* (capítulo 22) |
| Señales (`signal`) | Manejadores y señales pendientes (capítulo 7) |
| Datos del planificador | Prioridad, tiempo de CPU consumido (capítulo 6) |

Casi todos son punteros a otras estructuras, así que dos tareas pueden **compartir** la misma memoria o los mismos descriptores: así son los hilos. `/proc/<pid>/status` da una versión legible (un `python3` en mi máquina, recortada):

```text
Name:	python3
State:	R (running)
Tgid:	656488
Pid:	656488
PPid:	656487
Uid:	1000	1000	1000	1000
FDSize:	64
VmSize:	   44244 kB
VmRSS:	   12200 kB
Threads:	1
```

`Tgid` es el PID del proceso visto desde fuera y `Pid` el de esta tarea; con un solo hilo coinciden (capítulo 5). Los cuatro `Uid` se explican en el capítulo 22.

## Su espacio de direcciones y sus recursos

Cada proceso tiene su **espacio de direcciones virtual**, con su tabla de páginas (capítulo 14 del libro anterior). Sus zonas, que ya viste en el capítulo 13 de ese libro, están en `/proc/<pid>/maps`; las de un `cat /proc/self/maps` en mi máquina (recortada):

```text
5642ae1f4000-5642ae1fe000 r-xp 00002000 00:23 18643     /usr/bin/cat
5642ae202000-5642ae203000 rw-p 00010000 00:23 18643     /usr/bin/cat
5642d1167000-5642d1188000 rw-p 00000000 00:00 0         [heap]
7f577ce24000-7f577cfc1000 r-xp 00024000 00:23 3760493   /usr/lib/libc.so.6
7f577d091000-7f577d093000 r-xp 00000000 00:00 0         [vdso]
7ffdf2a37000-7ffdf2a59000 rw-p 00000000 00:00 0         [stack]
```

Código, datos, *heap*, glibc, el vDSO del capítulo 2 y la pila (el capítulo 9 explica cómo las gestiona el kernel). Y además de memoria, el proceso tiene **recursos**: descriptores, directorio actual, credenciales, límites. Todo se ve en `/proc/self`:

```python
import os
import sys

print(os.readlink("/proc/self/cwd") == os.getcwd())  # => True
print({0, 1, 2} <= {int(fd) for fd in os.listdir("/proc/self/fd")})  # => True
print(os.getuid() == os.stat("/proc/self").st_uid)  # => True
```

El directorio actual es del proceso, no de la shell: por eso `cd` tiene que ser una orden interna (capítulo 8). Los descriptores 0, 1 y 2 (entrada, salida y error) se heredan del padre.

## El árbol de procesos

Todo proceso, salvo el PID 1 y los hilos del kernel, tiene un **padre**: el que lo creó. Eso forma un árbol con systemd en la raíz (capítulo 3), que `ps --forest` dibuja. Una shell que lanza una tubería y un programa en segundo plano:

```bash
bash -c 'sleep 3 | cat & python3 -c "import time; time.sleep(3)" & sleep 0.3; ps --forest -o pid,ppid,stat,comm -p $$ --ppid $$'
```

```text
    PID    PPID STAT COMMAND
 656489  656487 S<   bash
 656490  656489 S<    \_ sleep
 656491  656489 S<    \_ cat
 656492  656489 S<    \_ python3
 656494  656489 R<    \_ ps
```

Son hijos de la misma `bash` (el `<` indica prioridad alta, capítulo 6): `sleep 3 | cat` son dos hermanos conectados por la shell (capítulos 8 y 16).

## fork: el proceso se clona

En Unix, **un proceso se crea clonándose** con `fork`. El hijo es una copia casi exacta del padre: misma memoria (copiada), mismos descriptores, mismo directorio, mismo punto de ejecución. Los dos siguen desde la vuelta de `fork`, que devuelve **el PID del hijo en el padre y 0 en el hijo** (−1 si falla, sin hijo). Es la llamada que «vuelve dos veces». Este programa lo demuestra, y también que las memorias son independientes aunque las direcciones coincidan:

```c
#define _GNU_SOURCE
#include <stdio.h>
#include <sys/wait.h>
#include <unistd.h>

int x = 1;

int main(void) {
    int tubo[2];
    pipe(tubo);                                  // para que el hijo nos mande un dato
    fflush(stdout);                              // nada pendiente en el buffer al clonar
    pid_t pid = fork();
    if (pid == 0) {                              // ---- hijo: fork devolvió 0
        x = 100;                                 // cambia SU copia de x
        int *direccion = &x;
        write(tubo[1], &direccion, sizeof direccion);
        _exit(x);                                // código de salida: 100
    }
    // ---- padre: fork devolvió el PID del hijo
    int *direccion_hijo;
    read(tubo[0], &direccion_hijo, sizeof direccion_hijo);
    int estado;
    waitpid(pid, &estado, 0);                    // esperar a que termine
    printf("padre: x = %d\n", x);  // => padre: x = 1
    printf("hijo: salió con %d\n", WEXITSTATUS(estado));  // => hijo: salió con 100
    printf("misma dirección: %d\n", direccion_hijo == &x);  // => misma dirección: 1
    return 0;
}
```

El hijo cambia `x` en **la misma dirección virtual** y el padre sigue viendo 1: cada proceso tiene su tabla de páginas. Para mandar un dato al padre, el hijo necesita un canal del kernel, aquí una tubería (capítulo 16), o su código de salida. Dos detalles que verás siempre:

- **`fflush(stdout)` antes de `fork`.** Si quedara texto en el *buffer* de stdio, el hijo heredaría una copia y **los dos** lo escribirían: líneas duplicadas (capítulo 17).
- **El hijo termina con `_exit`, no con `exit`**, que vaciaría los *buffers* y ejecutaría los `atexit` heredados del padre. En Python, `os._exit`, nunca `sys.exit`: su excepción podría capturarla código del padre y el hijo seguiría ejecutando lo que no le toca.

## exec: cambiar de programa

Para ejecutar **otro programa** está **`exec`** (la llamada es `execve`; glibc añade variantes como `execvp`, que busca en el `PATH`). `exec` **sustituye** el programa del proceso: el kernel tira su espacio de direcciones, carga el nuevo ELF y salta a su punto de entrada. Se conservan el PID, el padre, los descriptores (salvo los `O_CLOEXEC`), el directorio y las credenciales. Si funciona, **no vuelve**. Lanzar un programa es, pues, `fork` y, en el hijo, `exec`; el padre espera con `wait`:

```c
#define _GNU_SOURCE
#include <stdio.h>
#include <sys/wait.h>
#include <unistd.h>

static int ejecutar(char *const argv[]) {
    fflush(stdout);
    pid_t pid = fork();
    if (pid == 0) {
        execvp(argv[0], argv);                   // solo vuelve si falla
        _exit(127);                              // el convenio de las shells: «no encontrado»
    }
    int estado;
    waitpid(pid, &estado, 0);
    if (WIFEXITED(estado)) return WEXITSTATUS(estado);
    return 128 + WTERMSIG(estado);               // murió por una señal
}

int main(void) {
    char *const bien[] = {"sh", "-c", "exit 3", NULL};
    char *const mal[] = {"no-existe-este-programa", NULL};
    char *const matado[] = {"sh", "-c", "kill -KILL $$", NULL};
    printf("%d\n", ejecutar(bien));  // => 3
    printf("%d\n", ejecutar(mal));  // => 127
    printf("%d\n", ejecutar(matado));  // => 137
    return 0;
}
```

El estado de `waitpid` dice **cómo** terminó el hijo: con `exit(n)` (`WIFEXITED`; `WEXITSTATUS` da `n`, de 0 a 255) o por una señal (`WIFSIGNALED`; `WTERMSIG`). Las shells traducen la señal a 128 + su número: SIGKILL es la 9, de ahí el **137** de un contenedor que muere por falta de memoria (capítulo 11). 127 es «orden no encontrada».

## Por qué fork y exec son dos llamadas

Parece torpe clonar todo para tirarlo enseguida; Windows lo hace en un paso, `CreateProcess`, con una estructura de opciones. La ventaja de Unix es el **hueco entre las dos llamadas**: el hijo ya es otro proceso pero aún ejecuta tu código, y puede **prepararse** con llamadas normales (redirigir la salida, cambiar de directorio, bajar privilegios, cerrar descriptores) que `exec` conserva. Así hace una shell `echo hola > salida.txt`:

```python
import tempfile

directorio = tempfile.mkdtemp()
ruta = os.path.join(directorio, "salida.txt")

sys.stdout.flush()                                # nada pendiente antes de clonar
pid = os.fork()
if pid == 0:                                      # hijo
    try:
        fd = os.open(ruta, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)
        os.dup2(fd, 1)                            # el descriptor 1 pasa a ser el fichero
        os.close(fd)
        os.execvp("echo", ["echo", "hola desde echo"])
    finally:
        os._exit(127)                             # solo se llega aquí si algo falló

_, estado = os.waitpid(pid, 0)
print(os.waitstatus_to_exitcode(estado))  # => 0
with open(ruta) as f:
    print(f.read().strip())  # => hola desde echo
os.remove(ruta)
os.rmdir(directorio)
```

`echo` escribe en su descriptor 1 como siempre, pero el hijo, antes del `exec`, lo hizo apuntar al fichero (`dup2`, capítulo 17). El `try`/`finally` garantiza que el hijo **nunca** vuelve al código del padre: si `execvp` falla, termina con 127. `os.waitstatus_to_exitcode` traduce el estado (−señal si murió por una señal).

## Copia al escribir: por qué fork es barato

Si `fork` copiara la memoria, clonar un proceso de 2 GiB costaría cientos de milisegundos y 2 GiB de RAM, para tirarlos en el `exec`. Usa **copia al escribir** (*copy-on-write*, COW): el hijo recibe una copia de la **tabla de páginas**, cuyas entradas apuntan a los mismos marcos físicos, marcados como **solo lectura** en los dos. Mientras solo leen, comparten. Cuando uno escribe, salta un fallo de página (capítulo 14 del libro anterior), el kernel copia **solo esa página** y repite la escritura. Mide `fork` en un proceso pequeño y en uno con 2 GiB tocados:

```py
def medir_fork():
    sys.stdout.flush()
    t0 = time.perf_counter()
    pid = os.fork()
    if pid == 0:
        os._exit(0)
    t1 = time.perf_counter()
    os.waitpid(pid, 0)
    return (t1 - t0) * 1e3

print(f"pequeño: {min(medir_fork() for _ in range(5)):.2f} ms")
zona = mmap.mmap(-1, 2 << 30, flags=mmap.MAP_PRIVATE | mmap.MAP_ANONYMOUS)
zona.madvise(mmap.MADV_NOHUGEPAGE)                # páginas de 4 KiB
for i in range(0, len(zona), mmap.PAGESIZE):
    zona[i] = 1                                   # tocar cada página: 2 GiB residentes
print(f"con 2 GiB: {min(medir_fork() for _ in range(5)):.2f} ms")
```

No va como bloque ejecutable porque reserva 2 GiB. En mi máquina:

```text
pequeño: 0.10 ms
con 2 GiB: 10.87 ms
```

Once milisegundos: se copian las tablas de páginas (4 MiB de entradas para 524 288 páginas), no los datos. Con páginas de 2 MiB, 512 veces menos, bajó a 3 ms. El capítulo 9 mide el otro lado: lo que cuesta cuando padre e hijo empiezan a escribir.

## Estados de un proceso

Los estados, con la letra que muestran `ps` y `/proc/<pid>/stat`:

| Letra | Estado | Qué significa |
|---|---|---|
| R | *Running* | Ejecutándose o listo esperando turno de CPU |
| S | *Sleeping* | Esperando algo (datos, un temporizador, un hijo); una señal lo despierta |
| D | *Disk sleep* | Esperando sin poder ser interrumpido, casi siempre E/S del kernel |
| T | *Stopped* | Parado por una señal (SIGSTOP, Ctrl+Z en la terminal) |
| Z | *Zombie* | Ha terminado, pero su padre aún no ha recogido el código de salida |
| I | *Idle* | Hilo del kernel ocioso (solo hilos del kernel) |

Un hijo que duerme, al que se para, se mata y se recoge (el cambio de estado no es instantáneo: `esperar_estado` consulta `/proc` hasta que llega):

```python
import signal
import time

def estado(pid):
    with open(f"/proc/{pid}/stat") as f:
        return f.read().rpartition(")")[2].split()[0]

def esperar_estado(pid, deseado, limite=5.0):
    fin = time.monotonic() + limite
    while estado(pid) != deseado and time.monotonic() < fin:
        time.sleep(0.01)
    return estado(pid)

sys.stdout.flush()
pid = os.fork()
if pid == 0:
    try:
        time.sleep(30)                            # el hijo duerme…
    finally:
        os._exit(0)

print(esperar_estado(pid, "S"))  # => S
os.kill(pid, signal.SIGSTOP)                      # …lo paramos…
print(esperar_estado(pid, "T"))  # => T
os.kill(pid, signal.SIGKILL)                      # …lo matamos…
print(esperar_estado(pid, "Z"))  # => Z
_, st = os.waitpid(pid, 0)                        # …y lo recogemos
print(os.waitstatus_to_exitcode(st) == -signal.SIGKILL)  # => True
```

El estado **D** aparece en problemas reales: el proceso espera algo del kernel que no se puede abandonar a medias (una lectura de disco o de un NFS), y **ni SIGKILL lo saca**. Procesos en D que se acumulan suelen señalar un disco o un NFS que no responde, y cuentan en la carga aunque no usen CPU (capítulo 6).

## Zombis y huérfanos

Cuando un proceso termina, el kernel libera casi todo pero **guarda una entrada mínima** con su PID y su código de salida, para cuando el padre pregunte. Hasta que el padre llama a `wait`, es un **zombi**. Un `os.fork()` cuyo padre no llama a `waitpid`, en mi máquina:

```text
    PID    PPID STAT COMMAND
 656445  656443 S<   python3
 656446  656445 Z<   python3 <defunct>
```

Un zombi no gasta CPU ni memoria, pero ocupa un PID: si se acumulan, agotan el límite (`/proc/sys/kernel/pid_max` o el `pids.max` del cgroup, capítulo 23) y ya no se pueden crear procesos. Matarlos no sirve, ya están muertos: o los recoge el padre o muere el padre.

Si **muere el padre** antes, el hijo queda **huérfano** y el kernel se lo asigna al PID 1 o al antepasado más cercano que se haya declarado **recolector** (*subreaper*) con `prctl(PR_SET_CHILD_SUBREAPER)`. systemd lo hace en cada sesión: en mi máquina, un nieto huérfano de un script de la terminal lo adoptó el PID 940, `systemd --user`. En Python, el hijo crea un nieto y muere, y el nieto informa de su nuevo padre:

```python
import ctypes

libc = ctypes.CDLL(None, use_errno=True)
PR_SET_CHILD_SUBREAPER = 36                       # de <linux/prctl.h>
libc.prctl(PR_SET_CHILD_SUBREAPER, 1, 0, 0, 0)

lectura, escritura = os.pipe()
sys.stdout.flush()
hijo = os.fork()
if hijo == 0:
    try:
        nieto = os.fork()
        if nieto == 0:
            try:
                padre_original = os.getppid()
                fin = time.monotonic() + 5
                while os.getppid() == padre_original and time.monotonic() < fin:
                    time.sleep(0.01)              # esperar a quedarse huérfano
                os.write(escritura, f"{os.getpid()} {os.getppid()}".encode())
            finally:
                os._exit(0)
    finally:
        os._exit(0)                               # el hijo muere enseguida

os.close(escritura)
os.waitpid(hijo, 0)
nieto, nuevo_padre = map(int, os.read(lectura, 100).split())
os.close(lectura)
os.waitpid(nieto, 0)                              # ahora es nuestro: lo recogemos
libc.prctl(PR_SET_CHILD_SUBREAPER, 0, 0, 0, 0)
print(nuevo_padre == os.getpid())  # => True
```

El recolector es de Linux (desde la 3.4), no de POSIX; los PID 1 mínimos como `tini` hacen esto (capítulos 3 y 7).

## subprocess por dentro

`subprocess.run` hace todo esto por ti. `strace -f` enseña sus llamadas en Python 3.14 lanzando `echo` (con un `PATH` reducido para acortar):

```bash
PATH=/usr/local/bin:/usr/bin strace -f -e trace=vfork,clone,clone3,execve,wait4,pipe2,close_range,exit_group \
    python -c 'import subprocess; r = subprocess.run(["echo", "hola"]); print(r.returncode)'
```

```text
588139 pipe2([3, 4], O_CLOEXEC)         = 0
588139 vfork( <unfinished ...>
588140 close_range(3, 3, 0)             = 0
588140 close_range(5, 2147483647, 0)    = 0
588140 execve("/usr/local/bin/echo", ["echo", "hola"], 0x7ffc97df49b8 /* 109 vars */) = -1 ENOENT (No existe el fichero o el directorio)
588140 execve("/usr/bin/echo", ["echo", "hola"], 0x7ffc97df49b8 /* 109 vars */ <unfinished ...>
588139 <... vfork resumed>)             = 588140
588140 <... execve resumed>)            = 0
588139 wait4(588140 <unfinished ...>
588140 exit_group(0)                    = ?
588140 +++ exited with 0 +++
588139 <... wait4 resumed>, [{WIFEXITED(s) && WEXITSTATUS(s) == 0}], 0, NULL) = 588140
```

(Recortada.) Una tubería con `O_CLOEXEC` (si `exec` falla, el hijo escribe ahí el error para que el padre lance la excepción; si funciona, se cierra sola); **`vfork`**; en el hijo, `close_range` cierra todo salvo 0, 1, 2 y la tubería (`close_fds=True`, por defecto); `execve` por cada carpeta del `PATH`; y `wait4` en el padre.

**`vfork`** es un `fork` sin copia: el hijo usa **la misma memoria** que el padre, congelado hasta que el hijo hace `exec` o termina. Es delicado (el hijo no debe tocar nada), pero ahorra hasta la copia de las tablas de páginas. CPython lo usa en Linux desde la 3.10 cuando es seguro. El estándar es **`posix_spawn`**: crear y ejecutar en una función, con una lista de acciones (abrir, cerrar, duplicar descriptores) para el hueco intermedio:

```c
#define _GNU_SOURCE
#include <spawn.h>
#include <stdio.h>
#include <sys/wait.h>

extern char **environ;                           // las variables de entorno del proceso

int main(void) {
    pid_t pid;
    char *argv[] = {"sh", "-c", "exit 7", NULL};
    if (posix_spawnp(&pid, "sh", NULL, NULL, argv, environ) != 0) return 1;
    int estado;
    waitpid(pid, &estado, 0);
    printf("código de salida: %d\n", WEXITSTATUS(estado));  // => código de salida: 7
    return 0;
}
```

glibc lo implementa con `clone3` y `CLONE_VM|CLONE_VFORK`, un `vfork` con pila propia para el hijo (su traza en mi máquina: `clone3({flags=CLONE_VM|CLONE_VFORK|CLONE_CLEAR_SIGHAND, …})`). En macOS, `posix_spawn` es una llamada al sistema del propio kernel.

## Los workers de gunicorn: fork de verdad

Donde sí se quiere un **clon** es en los servidores **pre-fork**. El maestro de gunicorn abre el *socket* de escucha y crea N *workers* con `os.fork()`; cada uno hereda el *socket* y acepta conexiones en él, y el maestro vigila: si un *worker* muere, lo recoge con `wait` y crea otro. Con `--preload`, el maestro importa tu aplicación **antes** de clonar y la copia al escribir comparte el código y los datos de solo lectura entre los *workers*.

No todos clonan. `uvicorn --workers 4` usa `multiprocessing` en modo `spawn` (un intérprete nuevo que importa la aplicación desde cero). Y desde Python 3.14, el modo por defecto de `multiprocessing` en Linux es `forkserver`, no `fork`: clonar un proceso con hilos es peligroso, porque solo se copia el hilo que llama a `fork`, y un cerrojo que tuviera otro hilo se queda cogido para siempre en el hijo (capítulo 5).

## Resumen

- Un **proceso** es un programa en ejecución: para el kernel, una `task_struct` con PID, estado, registros, memoria, descriptores, directorio, credenciales y señales. Forman un **árbol**.
- **`fork`** clona el proceso y vuelve dos veces: el PID del hijo en el padre y 0 en el hijo. Vacía los *buffers* antes y termina el hijo con `_exit` (`os._exit` en Python).
- **`exec`** sustituye el programa conservando PID y descriptores; si funciona, no vuelve. **`wait`** recoge el código de salida: `exit(n)` o 128 + señal en las shells (137 = SIGKILL).
- Entre `fork` y `exec` hay un **hueco** para preparar al hijo (redirecciones, directorio, límites).
- `fork` es barato por la **copia al escribir**: copia tablas de páginas, no datos.
- Estados: **R, S, D, T, Z**. Un **zombi** espera el `wait` de su padre; un **huérfano** lo adopta el PID 1 o el **recolector** más cercano.
- `subprocess` usa **`vfork`** + `exec` en Linux; `posix_spawn` es la alternativa estándar. gunicorn clona *workers* con `fork`; uvicorn y `multiprocessing` (desde 3.14) evitan `fork`.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Cuántas veces se imprime «hola» en este programa, si se ejecuta con la salida a la terminal? ¿Y si se redirige a un fichero? <code>printf("hola\n"); fork(); fork();</code></summary>

Con la salida a una **terminal**, una vez: stdio usa *buffer* de línea, el `\n` hace que `printf` escriba antes del primer `fork` y los clones no heredan nada pendiente. Los dos `fork` crean cuatro procesos, pero ninguno vuelve a imprimir.

Redirigida a un **fichero** o a una tubería, **cuatro** veces: con *buffer* completo, «hola\n» sigue en el *buffer* al clonar, y cada uno de los cuatro procesos lo escribe al terminar. Por eso hay un `fflush(stdout)` antes de cada `fork` de este capítulo.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe <code>ejecutar_con_entrada(orden, texto)</code> que lance una orden con <code>fork</code> y <code>execvp</code>, le pase <code>texto</code> por su entrada estándar con una tubería y devuelva su código de salida. Pruébala con <code>["grep", "-q", "b"]</code> y los textos <code>"a\nb\n"</code> y <code>"a\n"</code>.</summary>

El hijo conecta el extremo de lectura de la tubería a su descriptor 0 antes del `exec`; el padre escribe en el otro extremo y **lo cierra**, para que el hijo vea el fin de la entrada:

```python
def ejecutar_con_entrada(orden, texto):
    lectura, escritura = os.pipe()
    sys.stdout.flush()
    pid = os.fork()
    if pid == 0:
        try:
            os.dup2(lectura, 0)                   # la entrada estándar es la tubería
            os.close(lectura)
            os.close(escritura)                   # el hijo no escribe en ella
            os.execvp(orden[0], orden)
        finally:
            os._exit(127)
    os.close(lectura)
    os.write(escritura, texto.encode())
    os.close(escritura)                           # fin de la entrada para el hijo
    _, estado = os.waitpid(pid, 0)
    return os.waitstatus_to_exitcode(estado)

print(ejecutar_con_entrada(["grep", "-q", "b"], "a\nb\n"))  # => 0
print(ejecutar_con_entrada(["grep", "-q", "b"], "a\n"))  # => 1
```

`grep -q` termina con 0 si encuentra la línea y 1 si no. Lo importante es cerrar **todos** los extremos de escritura: si el hijo conservara `escritura` abierta, nunca vería el fin de la entrada (el fallo clásico de las tuberías que no terminan, capítulo 8). Con más de 64 KiB (la capacidad de una tubería en Linux, capítulo 16), `os.write` se bloquearía si el hijo no lee; por eso `subprocess.run(input=…)` escribe y lee a la vez.
</details>

<details class="ej" markdown="1">
<summary>3. Un servicio en Python lanza cada minuto un script con <code>subprocess.Popen</code> y guarda los objetos en una lista «para consultarlos luego», pero nunca llama a <code>wait()</code> ni a <code>poll()</code>. Días después, <code>ps</code> muestra miles de procesos <code>&lt;defunct&gt;</code> y lanzar más falla con <code>BlockingIOError: [Errno 11] Resource temporarily unavailable</code>. ¿Qué pasa?</summary>

Cada script que termina queda **zombi**: el servicio es su padre y nunca llama a `wait`. (CPython recoge de forma oportunista los zombis de objetos `Popen` que se destruyen sin esperar, pero aquí la lista los mantiene vivos.)

Cada zombi ocupa un PID. Al llegar al límite (el `pids.max` del cgroup o el `pid_max` del sistema), `fork` falla con `EAGAIN` (errno 11), que Python convierte en `BlockingIOError`.

Solución: `subprocess.run` (que espera), o llamar a `poll()` periódicamente sobre los guardados y quitar los terminados. Para diagnosticar, `ps -o pid,ppid,stat,comm --ppid <PID del servicio>` muestra los zombis colgando del culpable.
</details>
