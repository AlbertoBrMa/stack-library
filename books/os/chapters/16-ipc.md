# Comunicación entre procesos

Los hilos comparten memoria y por eso necesitan cerrojos (capítulos 13 a 15). Los procesos están en el extremo contrario: cada uno tiene su propio espacio de direcciones (capítulo 9) y no ve nada del otro. Por eso un fallo en un *worker* de gunicorn no corrompe a los demás; pero entonces, ¿cómo comparten su caché los procesos de PostgreSQL? ¿Cómo habla el cliente `docker` con el demonio?

Con la **comunicación entre procesos** (IPC, *inter-process communication*): mecanismos del kernel para mover datos o compartir memoria a propósito. Verás tuberías, sockets Unix (incluido pasar un descriptor de un proceso a otro), memoria compartida con su sincronización, colas de mensajes y señales, cuál usa cada herramienta real y cuánto cuesta cada uno.

## Por qué los procesos no comparten memoria

Tras `fork`, el hijo tiene una **copia** del espacio de direcciones del padre (con copia al escribir, capítulo 9). Lo que escribe uno no lo ve el otro:

```python
import os
import sys

valor = [0]
sys.stdout.flush()                 # vacía el buffer antes de fork (capítulo 17)
pid = os.fork()
if pid == 0:
    valor[0] = 42                  # modifica SU copia
    os._exit(valor[0])             # y lo comunica por el código de salida
_, estado = os.waitpid(pid, 0)
print(valor[0], os.waitstatus_to_exitcode(estado))  # => 0 42
```

El padre sigue viendo 0. El código de salida es una IPC mínima (un número de 0 a 255, una vez); para más, hay dos familias: lo que **copia** datos a través del kernel (tuberías, sockets, colas de mensajes) y lo que **comparte** páginas físicas (memoria compartida).

## Tuberías anónimas

Una **tubería** (*pipe*) es un *buffer* dentro del kernel con dos descriptores (capítulo 17): uno para escribir y otro para leer. `pipe()` devuelve los dos, y tras `fork` padre e hijo los heredan; cada uno cierra el extremo que no usa. Es unidireccional y transmite un **flujo de bytes**, sin fronteras de mensaje. Es lo que construye la shell con `a | b` (capítulo 8).

```c
#define _GNU_SOURCE
#include <signal.h>
#include <stdio.h>
#include <string.h>
#include <sys/wait.h>
#include <unistd.h>

int main(void) {
    int t[2];                                   // t[0] lee, t[1] escribe
    pipe(t);
    fflush(stdout);
    if (fork() == 0) {
        close(t[0]);
        const char *msg = "hola desde el hijo";
        write(t[1], msg, strlen(msg));
        _exit(0);                               // al salir se cierra t[1]
    }
    close(t[1]);                                // si no, read nunca vería el final
    char buf[64];
    ssize_t n, total = 0;
    while ((n = read(t[0], buf + total, sizeof buf - 1 - total)) > 0) total += n;
    buf[total] = '\0';
    wait(NULL);
    printf("%s\n", buf);  // => hola desde el hijo

    // Escribir en una tubería sin lectores: el kernel envía SIGPIPE
    pipe(t);
    close(t[0]);
    if (fork() == 0) {
        write(t[1], "x", 1);
        _exit(0);                               // no llega
    }
    int estado;
    wait(&estado);
    printf("el escritor murió por %s\n", sigabbrev_np(WTERMSIG(estado)));  // => el escritor murió por PIPE
    return 0;
}
```

`read` devuelve 0 (fin de fichero) solo cuando **todos** los descriptores de escritura están cerrados, también el copiado en el propio padre: olvidar ese `close(t[1])` es el fallo clásico de una tubería que «no termina». Y escribir cuando ya no queda ningún lector provoca **SIGPIPE**, cuya acción por defecto es terminar el proceso (capítulo 7). Así para `yes | head -1`: cuando `head` sale, `yes` muere al siguiente `write`. CPython ignora SIGPIPE al arrancar, así que en Python ese caso es una excepción:

```python
leer, escribir = os.pipe()
os.close(leer)
try:
    os.write(escribir, b"x")
except BrokenPipeError as e:
    print(e.errno == 32, type(e).__name__)  # => True BrokenPipeError
os.close(escribir)
```

Es el `BrokenPipeError` que ves cuando haces `python script.py | head` o cuando un cliente cierra la conexión mientras tu servidor escribe (en un socket, el error es el mismo: `EPIPE`).

## Capacidad y bloqueo

El *buffer* de la tubería es limitado. Si el lector no lee, el escritor se **bloquea** al llenarlo: es la contrapresión del productor-consumidor (capítulo 14), implementada por el kernel. Con el extremo de escritura en modo no bloqueante, `write` devuelve `EAGAIN` en vez de esperar, y así se puede medir la capacidad:

```python
import fcntl

leer, escribir = os.pipe()
os.set_blocking(escribir, False)
metidos = 0
try:
    while True:
        metidos += os.write(escribir, b"x" * 4096)
except BlockingIOError:
    pass
print(metidos)  # => 65536
print(fcntl.fcntl(escribir, fcntl.F_GETPIPE_SZ))  # => 65536
os.close(leer)
os.close(escribir)
```

En Linux, una tubería guarda por defecto **16 páginas, 64 KiB** (`pipe(7)`); `F_SETPIPE_SZ` la amplía hasta `/proc/sys/fs/pipe-max-size` (1 MiB en mi máquina) sin privilegios. POSIX solo exige un mínimo y garantiza otra cosa importante: una escritura de hasta **`PIPE_BUF`** bytes (4.096 en Linux) es **atómica**, no se mezcla con las de otros escritores. Por eso varios procesos pueden escribir líneas cortas en la misma tubería sin que se intercalen a mitad, y las largas sí pueden partirse.

Esa capacidad limitada tiene una trampa clásica con `subprocess`, que verás en el primer ejercicio.

## Tuberías con nombre: FIFOs

Una tubería anónima solo la pueden usar procesos emparentados, que heredan los descriptores. Una **FIFO** (o tubería con nombre) es la misma tubería del kernel, pero con un **nombre en el sistema de ficheros** que cualquier proceso con permisos puede abrir. Se crea con `mkfifo` (orden o llamada); abrirla para leer se bloquea hasta que alguien la abre para escribir, y al revés.

```python
import tempfile

with tempfile.TemporaryDirectory() as directorio:
    ruta = os.path.join(directorio, "canal")
    os.mkfifo(ruta)
    sys.stdout.flush()
    pid = os.fork()
    if pid == 0:
        with open(ruta, "w") as f:          # se bloquea hasta que haya lector
            f.write("mensaje por la FIFO\n")
        os._exit(0)
    with open(ruta) as f:                   # se bloquea hasta que haya escritor
        recibido = f.read()
    os.waitpid(pid, 0)
    tipo = os.stat(ruta).st_mode
print(recibido.strip())  # => mensaje por la FIFO
print(oct(tipo)[:4])  # => 0o10
```

El `0o10` del modo es el tipo «FIFO» (`S_IFIFO`), y `ls -l` lo muestra con una `p` al principio. Los datos nunca tocan el disco: el nombre es solo un punto de encuentro.

## Sockets Unix

Un **socket de dominio Unix** (`AF_UNIX`) usa la misma interfaz que un socket de red (`socket`, `bind`, `listen`, `accept`, `connect`; el libro previsto *Redes* los trata a fondo), pero sin red: los datos van de proceso a proceso a través del kernel. Respecto a una tubería añade tres cosas: es **bidireccional**, admite **muchos clientes** conectados a un servidor por una ruta (`/var/run/docker.sock`) y puede enviar **datos de control**, como descriptores de fichero o las credenciales del otro extremo (`SO_PEERCRED`: el PID, UID y GID del cliente, verificados por el kernel). `socketpair` crea dos ya conectados, el equivalente de `pipe`.

Hay dos tipos principales. `SOCK_STREAM` es un flujo de bytes, como una tubería; `SOCK_DGRAM` conserva las **fronteras de mensaje**:

```python
import socket

for tipo in (socket.SOCK_STREAM, socket.SOCK_DGRAM):
    a, b = socket.socketpair(socket.AF_UNIX, tipo)
    a.send(b"hola")
    a.send(b"mundo")
    print(b.recv(100))
    a.close()
    b.close()
```

```text
b'holamundo'
b'hola'
```

Con flujo, `recv` devuelve lo que haya, sin saber dónde acababa cada `send`, así que el protocolo tiene que delimitar los mensajes (ejercicio 2); con datagramas, cada `recv` devuelve un mensaje entero. (No lo anoto con `# =>`: lo del flujo no está garantizado, aunque en Linux, con los datos ya en cola, sale siempre así.)

### Pasar un descriptor de fichero

Lo más sorprendente de un socket Unix: con un mensaje de control **`SCM_RIGHTS`** se puede enviar un **descriptor abierto** a otro proceso. El kernel no copia el número, sino la referencia al fichero abierto: el receptor obtiene un descriptor nuevo, con otro número, que apunta al mismo fichero. Python lo ofrece como `socket.send_fds` y `socket.recv_fds`. Aquí el hijo abre un fichero, **lo borra** (ya no tiene nombre) y envía el descriptor:

```python
padre, hijo = socket.socketpair(socket.AF_UNIX, socket.SOCK_STREAM)
directorio = tempfile.mkdtemp()
sys.stdout.flush()
pid = os.fork()
if pid == 0:
    ruta = os.path.join(directorio, "secreto.txt")
    fd = os.open(ruta, os.O_RDWR | os.O_CREAT, 0o600)
    os.write(fd, b"solo por el descriptor")
    os.unlink(ruta)                                  # ya no tiene nombre
    socket.send_fds(hijo, [b"toma"], [fd])
    os._exit(0)
_, fds, _, _ = socket.recv_fds(padre, 100, maxfds=1)
os.waitpid(pid, 0)
print(os.pread(fds[0], 100, 0))  # => b'solo por el descriptor'
print(os.listdir(directorio))  # => []
os.close(fds[0])
os.rmdir(directorio)
padre.close()
hijo.close()
```

El padre lee un fichero que no tiene nombre en ningún directorio y que nunca podría haber abierto él. Se usa para separar privilegios (un proceso con permisos abre el fichero o el puerto y se lo pasa a otro sin ellos), en la *socket activation* de systemd y para que un servidor nuevo herede las conexiones del viejo sin cortes.

## Memoria compartida

Las tuberías y los sockets **copian** los datos dos veces: del proceso al kernel y del kernel al otro proceso. Para mucho volumen o latencias mínimas, la alternativa es que dos procesos mapeen **las mismas páginas físicas** en sus espacios de direcciones (el `MAP_SHARED` del capítulo 9). Lo que uno escribe, el otro lo ve al instante, sin llamadas al sistema. A cambio, vuelven todos los problemas de los hilos: hace falta sincronizar.

En POSIX, `shm_open` crea un objeto de memoria con nombre (en Linux, un fichero en el tmpfs `/dev/shm`), `ftruncate` le da tamaño y `mmap` lo mapea. Para sincronizar, un *mutex* puede vivir **dentro** de la memoria compartida si se crea con el atributo `PTHREAD_PROCESS_SHARED`: el futex funciona igual entre procesos que entre hilos, porque el kernel identifica la palabra por su página física.

```c
#define _GNU_SOURCE
#include <fcntl.h>
#include <pthread.h>
#include <stdio.h>
#include <sys/mman.h>
#include <sys/wait.h>
#include <unistd.h>

struct compartido {
    pthread_mutex_t m;
    long contador;
};

static void suma(struct compartido *c) {
    for (int i = 0; i < 1000000; i++) {
        pthread_mutex_lock(&c->m);
        c->contador++;
        pthread_mutex_unlock(&c->m);
    }
}

int main(void) {
    char nombre[64];
    snprintf(nombre, sizeof nombre, "/libro-shm-%d", (int)getpid());
    int fd = shm_open(nombre, O_CREAT | O_EXCL | O_RDWR, 0600);
    ftruncate(fd, sizeof(struct compartido));
    struct compartido *c = mmap(NULL, sizeof *c, PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
    close(fd);
    shm_unlink(nombre);              // el nombre sobra: la memoria vive mientras esté mapeada

    pthread_mutexattr_t atributos;
    pthread_mutexattr_init(&atributos);
    pthread_mutexattr_setpshared(&atributos, PTHREAD_PROCESS_SHARED);
    pthread_mutex_init(&c->m, &atributos);
    c->contador = 0;

    fflush(stdout);
    pid_t hijo = fork();
    suma(c);                         // padre e hijo, a la vez
    if (hijo == 0) _exit(0);
    waitpid(hijo, NULL, 0);
    printf("%ld\n", c->contador);  // => 2000000
    munmap(c, sizeof *c);
    return 0;
}
```

Dos **procesos** incrementan el mismo contador sin perder nada. Si quitas el *mutex*, pierdes incrementos igual que con hilos (capítulo 13). Con `-pthread` no hace falta nada más: desde glibc 2.34, `shm_open` está en la propia libc (antes había que enlazar con `-lrt`).

En Python, `multiprocessing.shared_memory.SharedMemory` es lo mismo (`shm_open` + `mmap`), y `multiprocessing.Lock` es un semáforo POSIX compartible:

```python
import struct
from multiprocessing import Lock, shared_memory

memoria = shared_memory.SharedMemory(create=True, size=8)
cerrojo = Lock()

def suma_compartida(veces):
    vista = shared_memory.SharedMemory(name=memoria.name, track=False)
    for _ in range(veces):
        with cerrojo:
            n, = struct.unpack_from("q", vista.buf, 0)
            struct.pack_into("q", vista.buf, 0, n + 1)
    vista.close()

sys.stdout.flush()
pid = os.fork()
if pid == 0:
    try:
        suma_compartida(10_000)
    finally:
        os._exit(0)
suma_compartida(10_000)
os.waitpid(pid, 0)
print(struct.unpack_from("q", memoria.buf, 0)[0])  # => 20000
print(os.path.exists("/dev/shm/" + memoria.name))  # => True
memoria.close()
memoria.unlink()
```

El segundo `SharedMemory` se abre **por nombre**, como lo haría un proceso sin parentesco; `track=False` (Python 3.13 o posterior) evita que el rastreador de recursos de `multiprocessing` lo borre por su cuenta. Y el objeto aparece en `/dev/shm` hasta el `unlink`: si un programa muere sin llamarlo, la memoria se queda ocupando RAM hasta que la borres o reinicies. En un contenedor, `/dev/shm` es por defecto un tmpfs de 64 MiB en Docker, y es un motivo habitual de errores en PostgreSQL y en los *DataLoader* de PyTorch, que lo usan para compartir datos.

## Colas de mensajes y señales

Las **colas de mensajes POSIX** (`mq_open`, `mq_send`, `mq_receive`) guardan en el kernel mensajes con frontera y **prioridad**; se ven en `/dev/mqueue` y sus límites por defecto son pequeños (en mi máquina, `/proc/sys/fs/mqueue/msg_max` = 10 mensajes por cola). Python no las expone en la biblioteca estándar, y casi siempre se prefieren sockets Unix o un *broker* (Redis, RabbitMQ). Sus antecesoras de System V (`msgget`, `shmget`, `semget`; se ven con `ipcs`) siguen existiendo.

Las **señales** (capítulo 7) son la IPC más pequeña: un número, sin datos (con `sigqueue`, un entero de acompañamiento). Sirven para avisar, no para transportar: «termina» (SIGTERM), «vuelve a leer la configuración» (SIGHUP en nginx), «añade un *worker*» (SIGTTIN en gunicorn).

## Qué usa cada herramienta

| Herramienta | Mecanismos de IPC |
|---|---|
| **gunicorn** | el maestro abre el socket de escucha y hace `fork`: los *workers* **heredan** ese descriptor y aceptan conexiones de él directamente. El maestro los controla con **señales**, y cada *worker* da señales de vida actualizando con `os.utime` la fecha de un fichero temporal borrado (`WorkerTmp`), que el maestro consulta con `fstat` |
| **PostgreSQL** | **memoria compartida**: `shared_buffers` y las tablas de bloqueos, mapeados en el *postmaster* antes de hacer `fork` de cada proceso; segmentos dinámicos en `/dev/shm` para las consultas en paralelo; **señales** y *latches* para despertar procesos |
| **Docker** | el cliente `docker` habla **HTTP sobre el socket Unix** `/var/run/docker.sock` con el demonio |
| **`multiprocessing`** | `Pipe()` es un `socketpair` (o un `pipe` si es unidireccional); los objetos viajan serializados con **pickle**. `Queue` es una tubería con un hilo alimentador y un cerrojo; `shared_memory`, `Value` y `Array` usan memoria compartida |

Lo de PostgreSQL se ve en el contenedor del libro. Dos procesos distintos (el *checkpointer* y el *background writer*) tienen la misma región compartida (`s` en los permisos) en la misma dirección, porque la heredaron del *postmaster* (salida recortada):

```bash
docker exec -u postgres stacklib-pg19 sh -c 'grep -E "zero|SYSV|PostgreSQL" /proc/64/maps; grep zero /proc/65/maps'
```

```text
7f3acb200000-7f3ad4cbc000 rw-s 00000000 00:01 71363       /dev/zero (deleted)
7f3ad4e36000-7f3ad4e3e000 rw-s 00000000 00:ac 11          /dev/shm/PostgreSQL.322470056
7f3ad4e4f000-7f3ad4e50000 rw-s 00000000 00:01 5           /SYSV0049ba24 (deleted)
7f3acb200000-7f3ad4cbc000 rw-s 00000000 00:01 71363       /dev/zero (deleted)
```

Los unos 162 MB de `/dev/zero (deleted)` son el `mmap` anónimo compartido que contiene los 128 MB de `shared_buffers` y el resto de estructuras; `/SYSV…` es el pequeño segmento System V. Y Docker, con el socket Unix:

```bash
ls -l /var/run/docker.sock
curl -s --unix-socket /var/run/docker.sock http://localhost/version
```

```text
srw-rw---- 1 root docker 0 nov 29 21:52 /var/run/docker.sock
{"Platform":{"Name":""},"Version":"29.10.1","ApiVersion":"1.57",…}
```

La `s` inicial indica un socket, y los permisos `rw-rw----` del grupo `docker` son todo el control de acceso: quien puede escribir en ese socket controla el demonio, que corre como root. Por eso pertenecer al grupo `docker` equivale a ser root, y montar `/var/run/docker.sock` dentro de un contenedor le da el control del anfitrión (capítulo 22).

## Cuánto cuesta cada uno

Este programa mide el **caudal** (256 MiB en trozos de 64 KiB) y la **latencia** (20.000 viajes de ida y vuelta de un byte) de una tubería y de un socket Unix entre dos procesos, y la latencia de un turno en memoria compartida, con un atómico y `sched_yield` para no acaparar la CPU:

```c
#define _GNU_SOURCE
#include <sched.h>
#include <stdatomic.h>
#include <stdio.h>
#include <sys/mman.h>
#include <sys/socket.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

#define TOTAL (256L << 20)
#define TROZO (64 << 10)
#define IDAS 20000

struct canal { int padre_lee, padre_escribe, hijo_lee, hijo_escribe; };

static struct canal abre(int usar_socket) {
    int x[2], y[2];
    if (usar_socket) {                       // un socket sirve en los dos sentidos
        socketpair(AF_UNIX, SOCK_STREAM, 0, x);
        return (struct canal){x[0], x[0], x[1], x[1]};
    }
    pipe(x);                                 // x: padre -> hijo
    pipe(y);                                 // y: hijo -> padre
    return (struct canal){y[0], x[1], x[0], y[1]};
}

static double ahora(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec + t.tv_nsec / 1e9;
}

static double caudal(int usar_socket) {      // GiB/s
    static char buf[TROZO];
    struct canal c = abre(usar_socket);
    double t0 = ahora();
    if (fork() == 0) {
        long recibido = 0;
        while (recibido < TOTAL) recibido += read(c.hijo_lee, buf, TROZO);
        _exit(0);
    }
    for (long enviado = 0; enviado < TOTAL;) enviado += write(c.padre_escribe, buf, TROZO);
    wait(NULL);
    return TOTAL / (ahora() - t0) / (1 << 30);
}

static double latencia(int usar_socket) {    // µs por ida y vuelta
    char b = 'x';
    struct canal c = abre(usar_socket);
    if (fork() == 0) {
        for (int i = 0; i < IDAS; i++) {
            read(c.hijo_lee, &b, 1);
            write(c.hijo_escribe, &b, 1);
        }
        _exit(0);
    }
    double t0 = ahora();
    for (int i = 0; i < IDAS; i++) {
        write(c.padre_escribe, &b, 1);
        read(c.padre_lee, &b, 1);
    }
    double t = ahora() - t0;
    wait(NULL);
    return t / IDAS * 1e6;
}

static double latencia_memoria(void) {
    atomic_int *turno = mmap(NULL, sizeof *turno, PROT_READ | PROT_WRITE,
                             MAP_SHARED | MAP_ANONYMOUS, -1, 0);
    atomic_store(turno, 0);
    if (fork() == 0) {
        for (int i = 0; i < IDAS; i++) {
            while (atomic_load(turno) != 1) sched_yield();
            atomic_store(turno, 0);
        }
        _exit(0);
    }
    double t0 = ahora();
    for (int i = 0; i < IDAS; i++) {
        atomic_store(turno, 1);
        while (atomic_load(turno) != 0) sched_yield();
    }
    double t = ahora() - t0;
    wait(NULL);
    return t / IDAS * 1e6;
}

int main(void) {
    fflush(stdout);
    double ct = caudal(0), cs = caudal(1);
    double lt = latencia(0), ls = latencia(1), lm = latencia_memoria();
    printf("caudal:   tubería %.1f GiB/s, socket Unix %.1f GiB/s\n", ct, cs);
    printf("latencia: tubería %.1f µs, socket Unix %.1f µs, memoria %.2f µs\n", lt, ls, lm);
    return 0;
}
```

Para abreviar, no cierra descriptores ni comprueba errores. Dos ejecuciones en mi máquina:

```text
caudal:   tubería 7.6 GiB/s, socket Unix 9.8 GiB/s
latencia: tubería 4.6 µs, socket Unix 4.6 µs, memoria 0.47 µs
caudal:   tubería 8.1 GiB/s, socket Unix 12.7 GiB/s
latencia: tubería 4.0 µs, socket Unix 4.1 µs, memoria 0.47 µs
```

En volumen, tuberías y sockets Unix rondan los 8–12 GiB/s: dos copias por byte y una llamada al sistema cada 64 KiB, nada que limite a un servidor web. En **latencia**, la memoria compartida gana por un orden de magnitud: un viaje por tubería o socket son cuatro llamadas al sistema y dos despertares (cambios de contexto, capítulo 6); con memoria compartida, en núcleos distintos, basta con que una línea de caché viaje de uno a otro. Restringido a una sola CPU (`taskset -c 0`), la memoria compartida sube a 1,7 µs, porque cada turno exige un cambio de contexto. En la práctica, la diferencia entre tubería y socket es pequeña; lo que decide es la forma: flujo, mensajes, muchos clientes, descriptores. Y casi siempre cuesta más **serializar** que transportar: un `pickle` de un objeto grande en `multiprocessing` tarda mucho más que mover sus bytes.

## Resumen

- Los procesos tienen espacios de direcciones separados; para comunicarse, se lo piden al kernel: **copiando** (tuberías, sockets, colas) o **compartiendo** páginas (memoria compartida).
- Una **tubería** es un *buffer* del kernel unidireccional de 64 KiB por defecto en Linux; bloquea al llenarse (contrapresión), `read` da fin de fichero cuando se cierran **todos** los escritores, y escribir sin lectores provoca **SIGPIPE** (en Python, `BrokenPipeError`). Hasta `PIPE_BUF` (4.096 bytes), las escrituras son atómicas.
- Una **FIFO** es una tubería con nombre en el sistema de ficheros.
- Los **sockets Unix** son bidireccionales, admiten muchos clientes, conservan mensajes con `SOCK_DGRAM` y pueden pasar **descriptores** (`SCM_RIGHTS`) y credenciales.
- La **memoria compartida** (`shm_open` + `mmap`, `multiprocessing.shared_memory`) evita copias, pero exige sincronizar (un *mutex* `PTHREAD_PROCESS_SHARED` o un semáforo). Lo que no se borra se queda en `/dev/shm`.
- gunicorn hereda sockets y usa señales; PostgreSQL, memoria compartida; Docker, HTTP por un socket Unix; `multiprocessing`, tuberías con pickle.
- Tuberías y sockets dan ~8–12 GiB/s y ~4 µs de ida y vuelta en mi máquina; la memoria compartida, ~0,45 µs.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un script hace <code>p = subprocess.Popen(orden, stdout=subprocess.PIPE)</code>, luego <code>p.wait()</code> y después <code>p.stdout.read()</code>. Con salidas pequeñas funciona; con una grande se queda colgado para siempre. ¿Por qué?</summary>

El hijo escribe en una tubería de 64 KiB. Mientras la salida cabe, el hijo termina y `wait` vuelve. Si es mayor, el hijo llena la tubería y se bloquea en `write` esperando a que alguien lea; el padre está bloqueado en `wait` esperando a que el hijo termine, y solo leerá después. Cada uno espera al otro: un interbloqueo (capítulo 15) en el que el recurso es el espacio del *buffer*.

La solución es leer mientras se espera: `p.communicate()` o `subprocess.run(..., capture_output=True)`, que leen `stdout` y `stderr` a la vez (con hilos o `select`) hasta el fin de fichero y solo entonces hacen `wait`.
</details>

<details class="ej" markdown="1">
<summary>2. Envía tres mensajes de longitud variable por un socket Unix de flujo y recupéralos intactos en el otro extremo, aunque lleguen pegados.</summary>

```python
def envia(s, datos):
    s.sendall(struct.pack("!I", len(datos)) + datos)    # 4 bytes de longitud delante

def recibe_exacto(s, n):
    trozos = b""
    while len(trozos) < n:
        trozo = s.recv(n - len(trozos))
        if not trozo:
            raise EOFError("el otro extremo cerró")
        trozos += trozo
    return trozos

def recibe(s):
    (n,) = struct.unpack("!I", recibe_exacto(s, 4))
    return recibe_exacto(s, n)

a, b = socket.socketpair(socket.AF_UNIX, socket.SOCK_STREAM)
for m in (b"uno", b"", b"tres" * 1000):
    envia(a, m)
print([len(recibe(b)) for _ in range(3)])  # => [3, 0, 4000]
a.close()
b.close()
```

Un socket de flujo no sabe de mensajes, así que el protocolo los delimita con un **prefijo de longitud** (4 bytes en orden de red, `!I`). `recibe_exacto` hace falta porque `recv(n)` puede devolver menos de `n` bytes. Es lo que hacen `multiprocessing.Connection` por dentro, PostgreSQL en su protocolo y HTTP/2 en sus tramas. La alternativa, un separador como `\n`, obliga a escapar el separador si aparece en los datos.
</details>

<details class="ej" markdown="1">
<summary>3. Un servicio de Python procesa imágenes con un <code>ProcessPoolExecutor</code>: envía a cada proceso una imagen de 50 MB y recibe otra de vuelta. El uso de CPU es alto, pero buena parte se va en el proceso principal y la mejora frente a un solo proceso es pequeña. ¿Qué está pasando y qué harías?</summary>

Cada tarea **serializa** 50 MB con pickle en el proceso principal, los copia por una tubería al *worker* (dos copias por el kernel), el *worker* los deserializa, y lo mismo a la vuelta. Todo eso es trabajo secuencial en el proceso principal: la parte que no se reparte de la ley de Amdahl. El transporte en sí (varios GiB/s) es lo de menos; pickle y las copias en Python son lo caro.

Opciones: pasar **rutas** de fichero en vez de los datos (cada *worker* lee y escribe su imagen); o poner las imágenes en **memoria compartida** (`multiprocessing.shared_memory`, con un *array* de NumPy encima) y enviar solo el nombre del segmento y las dimensiones; o, si la biblioteca de imágenes suelta el GIL, usar hilos, que comparten memoria sin copiar. Mide con un perfil antes y después: el síntoma de «mucha CPU en el proceso principal» con procesos casi siempre es serialización.
</details>
