# Ficheros y descriptores

Cada vez que tu programa lee un fichero, escribe en la terminal, recibe una petición HTTP o habla con PostgreSQL, por debajo hace lo mismo: pide al kernel un **descriptor de fichero**, un número pequeño, y luego llama a `read` y `write` con ese número. Uvicorn aceptando conexiones, el `print` de Python, el `>` de la shell, el `docker.sock` del capítulo 16: todo pasa por la misma interfaz de media docena de llamadas al sistema.

Verás esas llamadas, las **tres tablas** del kernel detrás de cada descriptor, cómo funciona la redirección de la shell del capítulo 8, qué comparten padre e hijo tras `fork`, qué significa «todo es un fichero», por qué `print` no llama al kernel en cada línea y qué hacer ante «Too many open files».

## Un descriptor es un número

El proceso no puede tocar las estructuras del kernel (capítulo 1), pero necesita una forma de decir «ese fichero que abrí antes». La solución: el kernel guarda todo lo que sabe del fichero abierto y le da al proceso solo un **índice**, un entero no negativo. Con él no se puede falsificar nada; un número que no está abierto da `EBADF`.

Las cinco llamadas básicas son las de POSIX desde los años 70:

| Llamada | Qué hace |
|---|---|
| `open(ruta, flags, modo)` | Abre (o crea) y devuelve el descriptor **más bajo libre** |
| `read(fd, buf, n)` | Lee **hasta** `n` bytes desde la posición actual; 0 es el fin del fichero |
| `write(fd, buf, n)` | Escribe **hasta** `n` bytes y avanza la posición |
| `lseek(fd, desp, desde)` | Mueve la posición (`SEEK_SET`, `SEEK_CUR`, `SEEK_END`) |
| `close(fd)` | Libera el descriptor |

En Python, el módulo `os` las expone tal cual, sin búfer ni objetos de fichero por medio:

```python
import os
import sys
import tempfile

directorio = tempfile.mkdtemp()
ruta = os.path.join(directorio, "notas.txt")

fd = os.open(ruta, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)
print(fd > 2)  # => True
print(os.write(fd, "hola, núcleo\n".encode()))  # => 14
os.close(fd)

fd = os.open(ruta, os.O_RDONLY)
print(os.read(fd, 4))  # => b'hola'
print(os.read(fd, 100))  # => b', n\xc3\xbacleo\n'
print(os.read(fd, 100))  # => b''
os.close(fd)
```

El descriptor es mayor que 2 porque 0, 1 y 2 ya están ocupados. `write` cuenta **bytes**: la `ú` ocupa dos en UTF-8 (capítulo 4 de *Cómo funciona un ordenador*). Y `read` pidió 100 y devolvió 10: **leer menos de lo pedido no es un error** (en tuberías y sockets es lo normal), y 0 es el fin del fichero. Un bucle de lectura correcto lee «hasta que devuelva 0», nunca «una vez `n` bytes».

Con `strace` se ve que `cat` no hace nada más (salida recortada: quito la carga de bibliotecas y la configuración regional):

```bash
strace -e trace=openat,read,write,close cat notas.txt > /dev/null
```

```text
openat(AT_FDCWD, "notas.txt", O_RDONLY) = 3
read(3, "hola, n\303\272cleo\n", 262144) = 14
write(1, "hola, n\303\272cleo\n", 14)   = 14
read(3, "", 262144)                     = 0
close(3)                                = 0
```

`open` de glibc usa la llamada `openat` (`AT_FDCWD`: relativo al directorio actual). `cat` pide 256 KiB, recibe 14 bytes y repite hasta el 0.

## La posición: `lseek` y `pread`

Cada fichero abierto tiene una **posición** (el *offset*): `read` y `write` empiezan ahí y la avanzan. `lseek` la mueve sin leer, y con `SEEK_END` te dice el tamaño. `pread` y `pwrite` usan una posición dada **sin moverla**: así varios hilos comparten un descriptor sin pisarse (con `lseek` + `read`, otro hilo podría mover la posición entre medias).

```python
fd = os.open(ruta, os.O_RDWR)
print(os.lseek(fd, 0, os.SEEK_END))  # => 14
os.lseek(fd, 6, os.SEEK_SET)
print(os.read(fd, 3))  # => b'n\xc3\xba'
print(os.pread(fd, 4, 0))  # => b'hola'
print(os.lseek(fd, 0, os.SEEK_CUR))  # => 9
os.close(fd)
```

También se puede mover la posición más allá del final: lo que queda en medio es un *agujero*, que verás en el capítulo 18.

## Los tres niveles: descriptor, fichero abierto e inodo

¿Qué hay detrás del número? El kernel mantiene **tres niveles** de estructuras, y casi todas las sorpresas de este capítulo se explican con ellos:

```text
 proceso A                 tabla de ficheros          inodos
 descriptores              abiertos (del sistema)     (uno por fichero)
 ┌───┬────────┐           ┌──────────────────┐
 │ 3 │ ───────┼─────────► │ posición: 5      │       ┌──────────────┐
 │ 4 │ ───────┼──┐        │ flags: O_RDONLY  │ ────► │ inodo 141967 │
 │ 5 │ ───────┼──┼──────► │ (dup de 3)       │       │ tamaño, dueño│
 └───┴────────┘  │        └──────────────────┘       │ bloques…     │
                 │        ┌──────────────────┐ ────► └──────────────┘
                 └──────► │ posición: 0      │
                          │ flags: O_RDONLY  │
                          └──────────────────┘
```

1. **La tabla de descriptores**, una por proceso: un *array* de punteros indexado por el número. Además guarda un único *flag* por descriptor, `FD_CLOEXEC`.
2. **La tabla de ficheros abiertos** (en Linux, cada entrada es una `struct file`): una por cada `open`. Guarda la **posición**, el modo de apertura (`O_RDONLY`, `O_APPEND`, `O_NONBLOCK`…) y un contador de cuántos descriptores la apuntan.
3. **El inodo** (en memoria, `struct inode`): uno por fichero, compartido por todos los que lo abren. Guarda lo que es del fichero y no de quien lo usa: tamaño, dueño, permisos, dónde están los datos.

La consecuencia: **dos `open` del mismo fichero tienen posiciones independientes**, pero **dos descriptores duplicados comparten posición**, porque apuntan a la misma entrada del nivel 2. `dup(fd)` crea un descriptor nuevo (el más bajo libre) que apunta al mismo fichero abierto:

```python
a = os.open(ruta, os.O_RDONLY)
b = os.open(ruta, os.O_RDONLY)          # otro open: otra entrada, otra posición
c = os.dup(a)                           # mismo fichero abierto que a
os.read(a, 5)
posiciones = [os.lseek(x, 0, os.SEEK_CUR) for x in (a, b, c)]
print(posiciones)  # => [5, 0, 5]
print(os.fstat(a).st_ino == os.fstat(b).st_ino)  # => True
```

Linux enseña el nivel 2 en `/proc/<pid>/fdinfo/<fd>`:

```python
with open(f"/proc/self/fdinfo/{c}") as f:
    print(f.readline().split())  # => ['pos:', '5']
for x in (a, b, c):
    os.close(x)
```

El contador del nivel 2 explica `close`: cerrar `a` no cierra el fichero mientras `c` siga abierto.

## 0, 1, 2 y `dup2`: cómo funciona `>`

Por convenio (al kernel le dan igual), todo proceso empieza con tres descriptores: **0** (entrada estándar), **1** (salida) y **2** (errores). `printf` escribe en el 1 sin saber si al otro lado hay una terminal, un fichero o una tubería, y eso es lo que aprovecha la shell.

Cuando escribes `orden > salida.txt`, la shell del capítulo 8 hace, en el hijo, entre `fork` y `exec`:

1. `fd = open("salida.txt", O_WRONLY|O_CREAT|O_TRUNC, 0644)`.
2. `dup2(fd, 1)`: cierra el 1 si estaba abierto y lo hace apuntar al mismo fichero abierto que `fd`.
3. `close(fd)`, porque ya sobra.
4. `exec("orden")`: la orden escribe en el 1 como siempre, y acaba en el fichero.

Por eso `fork` y `exec` son dos llamadas (capítulo 4). `2>&1` es `dup2(1, 2)`, y el orden importa: `orden 2>&1 > f` deja los errores en la terminal, porque al hacer `dup2(1, 2)` el 1 todavía era la terminal.

El mismo truco dentro de un proceso, guardando la salida original para restaurarla. Como en el resto del libro, `#define _GNU_SOURCE` antes de los `#include` hace visibles las funciones POSIX (`mkstemp`, `fdopen`…) que `-std=c17` esconde:

```c
#define _GNU_SOURCE
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>

int main(void) {
    char ruta[] = "/tmp/cap17-XXXXXX";
    int fd = mkstemp(ruta);              // crea un fichero de nombre único
    int copia = dup(1);                  // guarda la salida estándar original
    dup2(fd, 1);                         // ahora 1 es el fichero: «> ruta»
    close(fd);
    printf("esto va al fichero\n");
    fflush(stdout);                      // vacía el búfer de stdio antes de cambiar
    dup2(copia, 1);                      // restaura la salida original
    close(copia);

    char buf[64] = {0};
    int f = open(ruta, O_RDONLY);
    ssize_t n = read(f, buf, sizeof buf - 1);
    close(f);
    unlink(ruta);
    printf("el fichero tiene %zd bytes: %s", n, buf);  // => el fichero tiene 19 bytes: esto va al fichero
    return 0;
}
```

El `fflush` no es decorativo: `printf` no escribe en el descriptor, sino en un búfer de la biblioteca (lo verás más abajo), y sin él el texto saldría por el descriptor 1 *después* de restaurarlo.

## Qué comparten padre e hijo tras `fork`

`fork` copia la tabla de descriptores del padre (capítulo 4), pero **no** los ficheros abiertos: cada descriptor del hijo apunta a la **misma entrada del nivel 2** que el del padre, como un `dup`. Así que comparten la posición. Si el hijo lee, el padre lo nota:

```python
fd = os.open(ruta, os.O_RDONLY)
sys.stdout.flush()                      # que el hijo no herede texto sin escribir
pid = os.fork()
if pid == 0:                            # hijo
    os.read(fd, 5)
    os._exit(0)                         # sale sin ejecutar nada más
os.waitpid(pid, 0)
print(os.lseek(fd, 0, os.SEEK_CUR))  # => 5
os.close(fd)
```

Es una garantía de POSIX. Tiene usos (un padre y sus hijos que escriben en un log heredado no se pisan: avanzan la misma posición) y trampas: si el padre abre un fichero, hace `fork` y los dos leen, se reparten las líneas. Para posiciones independientes, que el hijo haga su propio `open`.

## `O_APPEND` y `O_CLOEXEC`

**`O_APPEND`**: con él, **cada** `write` mueve antes la posición al final del fichero, de forma atómica con la escritura. Sin él, dos procesos que abren el mismo log por separado (dos entradas del nivel 2, dos posiciones) se sobrescriben:

```python
log = os.path.join(directorio, "app.log")

def dos_escritores(extra):
    open(log, "w").close()              # fichero vacío
    uno = os.open(log, os.O_WRONLY | extra)
    otro = os.open(log, os.O_WRONLY | extra)
    os.write(uno, b"AAAA\n")
    os.write(otro, b"BBBB\n")
    os.close(uno)
    os.close(otro)
    with open(log, "rb") as f:
        return f.read()

print(dos_escritores(0))  # => b'BBBB\n'
print(dos_escritores(os.O_APPEND))  # => b'AAAA\nBBBB\n'
```

Sin `O_APPEND`, los dos escribieron en la posición 0. Por eso los logs se abren en modo *append* (`open(ruta, "a")` en Python). POSIX garantiza que «ir al final y escribir» es un paso atómico; en NFS, avisa `open(2)`, `O_APPEND` puede corromper el fichero si escriben varios clientes.

**`O_CLOEXEC`**: los descriptores sobreviven a `exec`. Es lo que necesitan 0, 1 y 2, pero no el resto: un servidor que lanza un programa le pasaría su socket de escucha y su conexión a la base de datos, que el hijo mantendría vivos y podría leer. Con `O_CLOEXEC` (el `FD_CLOEXEC` del nivel 1), el kernel los cierra al hacer `exec`.

Python, desde la 3.4 (PEP 446), abre **todo** con `O_CLOEXEC` («no heredable»), y además `subprocess` cierra en el hijo todo salvo 0, 1 y 2 (`close_fds=True`). Desactivo eso último y le pregunto al hijo si ve el descriptor:

```python
import subprocess

fd = os.open(ruta, os.O_RDONLY)
mira = f"import os; print(os.path.exists('/proc/self/fd/{fd}') and os.readlink('/proc/self/fd/{fd}') == {ruta!r})"

def el_hijo_lo_ve():
    r = subprocess.run([sys.executable, "-c", mira], close_fds=False,
                       capture_output=True, text=True, check=True)
    return r.stdout.strip()

print(os.get_inheritable(fd))  # => False
print(el_hijo_lo_ve())  # => False
os.set_inheritable(fd, True)
print(el_hijo_lo_ve())  # => True
os.close(fd)
```

En C tienes que pasar `O_CLOEXEC` a cada `open` (y `SOCK_CLOEXEC`, `pipe2`…); ponerlo después con `fcntl` deja una ventana en la que otro hilo puede hacer `fork` + `exec`.

## «Todo es un fichero»

Unix generalizó la idea: detrás de un descriptor puede haber un fichero, un directorio, una tubería (capítulo 16), un socket, una terminal o un **dispositivo** de `/dev`, cuyo `read`/`write` el kernel desvía al *driver* (el VFS del capítulo 18):

```python
with open("/dev/null", "wb") as f:      # se traga todo
    print(f.write(b"se pierde"))  # => 9
with open("/dev/null", "rb") as f:      # y no da nada
    print(f.read())  # => b''
with open("/dev/urandom", "rb") as f:   # bytes aleatorios del kernel
    print(len(f.read(16)))  # => 16
```

Linux añade dos **sistemas de ficheros virtuales**, sin disco: el kernel genera su contenido al leerlos.

- **`/proc`**: un directorio por proceso (`/proc/<pid>/maps`, `status`, `fd/`, `limits`…) más información del sistema (`/proc/meminfo`, `/proc/loadavg`). `/proc/self` es siempre el proceso que lo mira.
- **`/sys`**: el modelo de dispositivos y muchos ajustes del kernel (`/sys/block/nvme0n1/queue/…`, `/sys/fs/cgroup/…`).

```python
print(os.readlink("/proc/self/exe") == os.path.realpath(sys.executable))  # => True
print(os.path.isdir("/proc/self/fd"))  # => True
```

Más exacto sería «casi todo es un descriptor» (un directorio no se lee con `read`; muchos dispositivos necesitan `ioctl`). Pero esa interfaz común permite que `cat /proc/meminfo` funcione sin que `cat` sepa de memoria, y que `epoll` (capítulo 20) espere a la vez a sockets, tuberías, temporizadores (`timerfd`) y señales (`signalfd`, capítulo 7).

En Windows, el equivalente es el *handle* (`HANDLE`), que apunta a objetos del kernel pero no es un entero pequeño consecutivo; su biblioteca de C simula descriptores POSIX encima.

## El búfer de stdio y de Python

Una llamada al sistema cuesta cientos de nanosegundos (capítulo 2). Por eso stdio (`printf`, `fwrite`) y los ficheros de Python acumulan los datos en un **búfer** en espacio de usuario y llaman a `write` cuando se llena, al cerrar o con `flush`.

Cuándo se vacía depende de adónde apunta el descriptor:

| Destino | stdio de C (glibc) | `print` de Python |
|---|---|---|
| Terminal | por líneas | por líneas |
| Fichero o tubería | bloque (`st_blksize`, 4 KiB) | bloque (128 KiB en 3.14 y 3.15) |
| `stderr` | sin búfer | por líneas |

Con `strace` se ve la diferencia. Un bucle que imprime mil números, con la salida a un fichero, hace **una** llamada:

```bash
strace -e trace=write python -c 'for i in range(1000): print(i)' > salida.txt
```

```text
write(1, "0\n1\n2\n3\n4\n5\n6\n7\n8\n9\n10\n11\n12\n13\n"..., 3890) = 3890
+++ exited with 0 +++
```

Con `python -u` (sin búfer) son **2.000**: `print` escribe el número y el salto de línea por separado. En una terminal, 1.000, una por línea.

Medido con un script que escribe un millón de líneas en `/dev/null` (que no hace nada: solo cuenta la llamada), con `f.write` sobre un fichero de Python y con `os.write` directo:

```text
con búfer: 38 ns por línea
sin búfer: 380 ns por línea
```

Diez veces más. La contrapartida: lo escrito **no ha salido del proceso** hasta que se vacía, y si muere con SIGKILL se pierde. Por eso los logs de un contenedor a veces no aparecen hasta que el proceso termina (su salida es una tubería, con búfer de bloque), y por eso los Dockerfile de Python llevan `ENV PYTHONUNBUFFERED=1` (el equivalente de `-u`).

### El búfer doble tras `fork`

El búfer es memoria del proceso, así que `fork` lo copia (capítulo 4). Si había datos sin vaciar, el padre y el hijo tienen **cada uno su copia** y los dos acabarán escribiéndola:

```c
#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <sys/wait.h>
#include <unistd.h>

static int copias_tras_fork(int vaciar) {
    char ruta[] = "/tmp/cap17-XXXXXX";
    FILE *f = fdopen(mkstemp(ruta), "w");      // FILE* con búfer sobre el descriptor
    fprintf(f, "solo lo escribo una vez\n");    // se queda en el búfer
    if (vaciar) fflush(f);
    pid_t pid = fork();
    if (pid == 0) { fclose(f); _exit(0); }      // el hijo vacía SU copia del búfer
    waitpid(pid, NULL, 0);
    fclose(f);                                  // el padre vacía la suya
    FILE *r = fopen(ruta, "r");
    char linea[64];
    int n = 0;
    while (fgets(linea, sizeof linea, r)) n++;
    fclose(r);
    unlink(ruta);
    return n;
}

int main(void) {
    printf("sin fflush: %d copias\n", copias_tras_fork(0));  // => sin fflush: 2 copias
    printf("con fflush: %d copias\n", copias_tras_fork(1));  // => con fflush: 1 copias
    return 0;
}
```

Las copias quedan seguidas porque padre e hijo comparten la posición. Y el hijo sale con `_exit`, que, a diferencia de `exit`, no vacía stdio: con `exit` habría escrito también su copia de `stdout`, que en el segundo `fork` ya tenía pendiente la línea «sin fflush…». La regla práctica: **`fflush` (o `sys.stdout.flush()`) antes de `fork`, y `_exit` en el hijo que no hace `exec`**.

## El límite de descriptores: «Too many open files»

Cada descriptor ocupa memoria del kernel, así que hay límites:

- **Por proceso**: `RLIMIT_NOFILE` (`ulimit -n`), con un valor **blando**, el que se aplica, y uno **duro**, hasta el que el proceso puede subir el blando sin privilegios.
- **Del sistema**: `/proc/sys/fs/file-max` y `/proc/sys/fs/nr_open`.

Al superarlo, `open`, `socket`, `accept` o `pipe` fallan con **`EMFILE`**: «Too many open files». Se demuestra bajando el límite blando un momento (y restaurándolo):

```python
import errno
import resource

blando, duro = resource.getrlimit(resource.RLIMIT_NOFILE)
resource.setrlimit(resource.RLIMIT_NOFILE, (64, duro))
abiertos = []
try:
    while True:
        abiertos.append(os.open("/dev/null", os.O_RDONLY))
except OSError as e:
    error = e
finally:
    for x in abiertos:
        os.close(x)
    resource.setrlimit(resource.RLIMIT_NOFILE, (blando, duro))

print(error.errno == errno.EMFILE, error.strerror)  # => True Too many open files
print(len(abiertos) < 64)  # => True

import shutil
shutil.rmtree(directorio)              # limpia los ficheros del capítulo
```

Menos de 64, porque ya había otros abiertos. En mi máquina, una terminal tiene 1.024 de límite blando y 1.048.576 de duro (los valores por defecto de systemd para las sesiones de usuario):

```bash
grep "open files" /proc/self/limits
```

```text
Max open files            1024                 1048576              files
```

El blando es bajo a propósito: los programas que usan `select` no admiten descriptores por encima de 1023 (capítulo 20). Quien necesita más lo sube al arrancar (nginx con `worker_rlimit_nofile`; Go lo hace solo desde la 1.19) o se configura fuera (`LimitNOFILE=` en systemd, `--ulimit nofile=…` en Docker). Python no lo sube.

Pero un `EMFILE` en producción suele ser una **fuga**: un fichero abierto sin `with`, una respuesta de `httpx` sin cerrar, un cliente creado en cada petición. Se diagnostica mirando el proceso desde fuera. Un programa de juguete que «atiende» cinco peticiones y olvida cerrar lo que abre:

```bash
ls -l /proc/605225/fd
```

```text
lr-x------ 1 bertobm bertobm 64 dic  1 23:51 0 -> /dev/null
l-wx------ 1 bertobm bertobm 64 dic  1 23:51 1 -> /dev/null
l-wx------ 1 bertobm bertobm 64 dic  1 23:51 2 -> /dev/null
lr-x------ 1 bertobm bertobm 64 dic  1 23:51 3 -> /etc/hostname
lr-x------ 1 bertobm bertobm 64 dic  1 23:51 4 -> /etc/hostname
lr-x------ 1 bertobm bertobm 64 dic  1 23:51 5 -> /etc/hostname
lr-x------ 1 bertobm bertobm 64 dic  1 23:51 6 -> /etc/hostname
lr-x------ 1 bertobm bertobm 64 dic  1 23:51 7 -> /etc/hostname
```

Cinco descriptores al mismo fichero son la huella. En un servidor real, `ls /proc/<pid>/fd | wc -l` cada pocos minutos dice si crece, y el destino (`socket:[…]`, `pipe:[…]` o una ruta) qué se fuga. `lsof -p <pid>` da lo mismo con más columnas. Y `/proc/<pid>/fdinfo/3` dice `flags: 02100000`: en octal, `O_CLOEXEC` (`02000000`, cosa de Python) más `O_LARGEFILE` (`0100000`, que el kernel añade en 64 bits).

## Resumen

- Un **descriptor** es un índice en la tabla del proceso; `open` devuelve el más bajo libre. `read` y `write` pueden mover **menos** bytes de los pedidos, y `read` devuelve 0 al final.
- Hay **tres niveles**: tabla de descriptores (por proceso, con `FD_CLOEXEC`), tabla de **ficheros abiertos** (posición y modo, una entrada por `open`) e **inodo** (uno por fichero).
- `dup`, `dup2` y `fork` crean descriptores que **comparten posición**; dos `open` no la comparten. `pread`/`pwrite` leen y escriben sin mover la posición.
- La shell implementa `>` con `open` + `dup2(fd, 1)` + `close` entre `fork` y `exec`.
- **`O_APPEND`** hace que cada escritura vaya al final de forma atómica (logs); **`O_CLOEXEC`** evita que los descriptores se filtren a los programas que lanzas (Python lo usa siempre).
- **Casi todo es un descriptor**: dispositivos de `/dev`, `/proc`, `/sys`, tuberías, sockets.
- stdio y Python usan un **búfer** en espacio de usuario: por líneas en una terminal, por bloques en un fichero o tubería. Ahorra llamadas, pero puede perder datos si el proceso muere y duplicarlos tras `fork`.
- `EMFILE` («Too many open files») suele ser una **fuga**: mírala en `/proc/<pid>/fd` antes de subir `RLIMIT_NOFILE`.
## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un proceso abre <code>datos.txt</code> dos veces (<code>a</code> y <code>b</code>), hace <code>c = dup(a)</code> y luego <code>fork</code>. El hijo lee 10 bytes de <code>c</code>. ¿Dónde están las posiciones de <code>a</code>, <code>b</code> y <code>c</code> en el padre?</summary>

`a` y `c` en 10, `b` en 0. Hay dos entradas en la tabla de ficheros abiertos (una por `open`). `c` apunta a la misma que `a` por el `dup`, y el hijo, tras `fork`, tiene copias de los tres descriptores que apuntan a esas mismas dos entradas. Al leer por `c`, el hijo avanza la posición de la entrada compartida por `a` y `c`, y la ven así **los dos procesos**. `b` tiene su propia entrada y nadie la ha tocado.
</details>

<details class="ej" markdown="1">
<summary>2. Implementa <code>redirigir_salida(ruta, funcion)</code>: ejecuta <code>funcion()</code> con el descriptor 1 apuntando a <code>ruta</code> y lo deja como estaba al terminar, aunque <code>funcion</code> lance una excepción. Pruébala con <code>os.write(1, …)</code>.</summary>

Se guarda el 1 con `dup`, se apunta al fichero con `dup2` y se restaura en un `finally`. A diferencia de `contextlib.redirect_stdout`, que solo cambia el objeto `sys.stdout`, esto redirige el descriptor: afecta también a una extensión en C o a un proceso hijo.

```python
import os, tempfile

def redirigir_salida(ruta, funcion):
    copia = os.dup(1)
    fd = os.open(ruta, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)
    try:
        os.dup2(fd, 1)
        os.close(fd)
        funcion()
    finally:
        os.dup2(copia, 1)
        os.close(copia)

with tempfile.TemporaryDirectory() as d:
    destino = os.path.join(d, "salida.txt")
    redirigir_salida(destino, lambda: os.write(1, b"al fichero\n"))
    with open(destino, "rb") as f:
        print(f.read())  # => b'al fichero\n'
```
</details>

<details class="ej" markdown="1">
<summary>3. Un servicio FastAPI empieza a devolver errores 500 tras unas horas con <code>OSError: [Errno 24] Too many open files</code>. Al reiniciarlo funciona otra vez. ¿Cómo lo diagnosticas y qué no deberías hacer primero?</summary>

Que se arregle al reiniciar y vuelva con el tiempo es la firma de una **fuga**. Lo primero que **no** hay que hacer es subir `LimitNOFILE` a un millón: solo retrasa el fallo.

1. Cuenta los descriptores del *worker* cada pocos minutos: `ls /proc/<pid>/fd | wc -l`. Si crecen con el tráfico, es una fuga.
2. Mira **qué** se fuga con `ls -l /proc/<pid>/fd` o `lsof -p <pid>`: rutas (ficheros sin `with`), `socket:[…]` (un cliente HTTP o de base de datos creado por petición en vez de uno compartido desde el `lifespan`, *FastAPI por dentro* 14) o `pipe:[…]` (procesos hijos sin esperar).
3. Solo si el número es estable pero legítimamente alto (miles de conexiones con un límite de 1.024), sube el límite.

La corrección va en el código, y conviene dejar una métrica con `len(os.listdir("/proc/self/fd"))` para que la fuga no vuelva sin que nadie lo note.
</details>
