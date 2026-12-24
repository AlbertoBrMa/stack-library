# E/S eficiente

Un servidor web pasa casi todo su tiempo **esperando**: a que llegue la siguiente petición, a que el cliente lea la respuesta, a que conteste la base de datos. Con `read` y `write` tal como los viste en el capítulo 17, esperar significa que el hilo se queda dormido dentro del kernel. Con diez clientes, diez hilos dormidos no son problema. Con diez mil, sí.

Verás cómo atender muchas conexiones con pocos hilos: E/S **no bloqueante**, **multiplexación** con `select`, `poll` y `epoll`, **`io_uring`**, **copia cero** y cómo lo usan nginx, asyncio y libuv. Los ejemplos usan sockets Unix y `socketpair`; las redes de verdad son del libro previsto *Redes*.

## El problema de los 10.000 clientes

En 1999, Dan Kegel publicó «The C10K problem»: cómo atender **diez mil clientes a la vez**. El modelo clásico, un hilo (o proceso) por conexión que hace `read`, procesa y hace `write`, es el más fácil de programar, pero cada hilo cuesta:

- **Memoria**: una pila por hilo (8 MiB de reserva virtual por defecto en glibc, aunque solo ocupe lo que toca, capítulo 9), más las estructuras del kernel.
- **Cambios de contexto** (capítulo 6): diez mil hilos que despiertan y se duermen saturan el planificador, y cada cambio ensucia las cachés.

Y casi todos esperan sin hacer nada. La alternativa es **un hilo que espera a muchos descriptores** y atiende al que esté listo. Hacen falta dos piezas: que `read` y `write` no duerman, y una forma de preguntar «¿cuál está listo?».

Es el modelo de nginx, de Node, de asyncio (y por tanto de uvicorn): un **bucle de eventos** (*Python por dentro* 21, *JavaScript por dentro* 14). Lo que hacen gunicorn con sus *workers* o uvicorn con `--workers` es repetir ese bucle en varios procesos, uno por núcleo, porque un bucle usa una sola CPU (capítulo 5).

## Bloqueante frente a no bloqueante

Por defecto, un descriptor es **bloqueante**: `read` sobre un socket sin datos duerme al hilo hasta que lleguen, y `write` sobre un socket cuyo búfer de envío está lleno duerme hasta que haya sitio. Con el *flag* **`O_NONBLOCK`** (en `open`, o después con `fcntl`; en Python, `sock.setblocking(False)`), en vez de dormir, la llamada vuelve en el acto con el error **`EAGAIN`** (también llamado `EWOULDBLOCK`): «ahora no hay nada, vuelve luego». Python lo convierte en `BlockingIOError`:

```python
import errno
import os
import resource
import select
import selectors
import socket
import tempfile
import threading

a, b = socket.socketpair()              # dos sockets Unix conectados entre sí
b.setblocking(False)
try:
    b.recv(100)                         # no hay datos: no duerme, falla
except BlockingIOError as e:
    print(e.errno == errno.EAGAIN)  # => True

a.sendall(b"hola")
print(b.recv(100))  # => b'hola'
```

Lo mismo al escribir: un socket tiene un búfer de envío en el kernel, y cuando el otro extremo no lee, se llena. En modo no bloqueante, `send` escribe lo que quepa y luego da `EAGAIN`:

```python
enviados = 0
try:
    while True:
        enviados += b.send(b"x" * 4096)
except BlockingIOError:
    pass
print(enviados > 0)  # => True
a.close()
b.close()
```

Cuántos caben depende del sistema, así que no lo imprimo. Lo importante: **`send` puede escribir menos de lo pedido**, y un servidor no bloqueante guarda lo que falta para reintentarlo (el `await escritor.drain()` de asyncio).

Ojo: **`O_NONBLOCK` no funciona con ficheros normales**. Un `read` del disco nunca da `EAGAIN`; si la página no está en la caché (capítulo 19), duerme lo que tarde el disco. Volveremos a esto al final.

## `select` y `poll`: preguntar por muchos a la vez

Falta saber **cuándo** reintentar sin preguntar en bucle (gastaría la CPU entera): pedirle al kernel que duerma al hilo hasta que **alguno** de una lista esté listo. Es la **multiplexación de E/S**.

La primera fue **`select`** (BSD, 1983): le pasas tres conjuntos de descriptores (para leer, para escribir, excepciones) como **mapas de bits**, y te devuelve los que están listos. Tiene tres problemas:

1. **Un límite fijo**: el mapa de bits tiene `FD_SETSIZE` bits, 1.024 en glibc. Un descriptor con número 1.024 o mayor **no se puede usar** con `select`. Es el motivo del límite blando de 1.024 descriptores del capítulo 17.
2. **Coste O(n) en cada llamada**: el kernel recorre todos los descriptores de la lista para ver cuáles están listos, y tú recorres el resultado para encontrarlos.
3. **Se copia todo en cada llamada**: la lista de interés va y vuelve del kernel cada vez, aunque no haya cambiado.

**`poll`** (System V, 1986) arregla el primero: recibe un *array* de estructuras `{fd, eventos}`, sin límite de número. Los otros dos siguen. En Python se ve el límite de `select` con un descriptor alto (subo el límite blando un momento para poder crearlo):

```python
x, y = socket.socketpair()
blando, duro = resource.getrlimit(resource.RLIMIT_NOFILE)
resource.setrlimit(resource.RLIMIT_NOFILE, (max(blando, 2048), duro))
alto = os.dup2(y.fileno(), 1500)        # el mismo socket, con el número 1500
try:
    select.select([alto], [], [], 0)
except ValueError as e:
    print(e)  # => filedescriptor out of range in select()

p = select.poll()
p.register(alto, select.POLLIN)
print(p.poll(0))  # => []
x.send(b"!")
print(p.poll(0) == [(alto, select.POLLIN)])  # => True
y.recv(1)
os.close(alto)
resource.setrlimit(resource.RLIMIT_NOFILE, (blando, duro))
```

El `ValueError` lo lanza Python antes de llamar al kernel: en C, meter el descriptor 1500 en un `fd_set` escribiría fuera del mapa de bits, un desbordamiento clásico.

## `epoll`: el kernel recuerda la lista

Con diez mil conexiones de las que en cada momento solo unas pocas tienen datos, `poll` hace diez mil comprobaciones para encontrar tres. **`epoll`** (Linux 2.6, 2002) separa las dos cosas:

- `epoll_create1` crea un objeto `epoll` en el kernel (que es, cómo no, un descriptor).
- `epoll_ctl(ADD | MOD | DEL, fd, eventos)` añade o quita descriptores de la **lista de interés**, que el kernel guarda (en un árbol rojo-negro). Se hace una vez por conexión, no en cada espera.
- Cuando un descriptor se pone listo, el propio *driver* (la pila de red, la tubería) lo apunta en una **lista de preparados**.
- `epoll_wait` duerme hasta que esa lista no está vacía y devuelve **solo los preparados**.

Esperar cuesta según los descriptores **listos**, no los vigilados. Equivalentes: **kqueue** en FreeBSD y macOS, y los **puertos de finalización** (IOCP) de Windows, del modelo de terminación como `io_uring`.

### Por nivel o por flanco

`epoll` puede avisar de dos formas, con nombres de la electrónica (capítulo 7 de *Cómo funciona un ordenador*):

- **Por nivel** (*level-triggered*, por defecto): `epoll_wait` informa del descriptor **mientras** esté listo. Si llegan 6 bytes y lees 2, la siguiente llamada vuelve a avisar.
- **Por flanco** (*edge-triggered*, `EPOLLET`): avisa solo cuando **cambia** el estado, cuando llegan datos nuevos. Si lees 2 de 6, no vuelve a avisar hasta que llegue algo más; los 4 restantes se quedan ahí.

```python
def avisos(flags):
    ep = select.epoll()
    ep.register(y.fileno(), flags)
    x.send(b"abcdef")
    primera = len(ep.poll(0))
    y.recv(2)                           # leo solo una parte
    segunda = len(ep.poll(0))
    y.recv(100)                         # vacío el resto
    ep.close()
    return primera, segunda

print(avisos(select.EPOLLIN))  # => (1, 1)
print(avisos(select.EPOLLIN | select.EPOLLET))  # => (1, 0)
x.close()
y.close()
```

Por flanco hay menos despertares inútiles, pero obliga a **leer hasta `EAGAIN` en cada aviso**; si no, lo que queda no vuelve a anunciarse y la conexión se cuelga. nginx usa `EPOLLET`; el bucle de asyncio usa el modo por nivel, más fácil de hacer bien.

## Un servidor de eco con `selectors`

El módulo `selectors` de Python envuelve lo anterior: `DefaultSelector` es el mejor que haya en el sistema (`epoll` en Linux, `kqueue` en macOS, `select` en Windows). Un servidor completo, con **un solo hilo** para todos los clientes, sobre un socket Unix en un directorio temporal:

```python
directorio = tempfile.mkdtemp()
ruta = os.path.join(directorio, "eco.sock")
servidor = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
servidor.bind(ruta)
servidor.listen()
servidor.setblocking(False)

sel = selectors.DefaultSelector()
print(type(sel).__name__)  # => EpollSelector
sel.register(servidor, selectors.EVENT_READ, data="aceptar")
parar_r, parar_w = os.pipe()                      # para despertar al bucle y pararlo
sel.register(parar_r, selectors.EVENT_READ, data="parar")

def bucle_de_eventos():
    while True:
        for clave, _ in sel.select():             # epoll_wait: duerme hasta que algo está listo
            if clave.data == "parar":
                return
            if clave.data == "aceptar":           # el socket de escucha «se lee» al llegar alguien
                conexion, _ = servidor.accept()
                conexion.setblocking(False)
                sel.register(conexion, selectors.EVENT_READ, data="cliente")
                continue
            conexion = clave.fileobj
            datos = conexion.recv(4096)
            if datos:
                conexion.send(datos.upper())      # mensajes cortos: caben en el búfer
            else:                                 # 0 bytes: el cliente cerró
                sel.unregister(conexion)
                conexion.close()

hilo = threading.Thread(target=bucle_de_eventos)
hilo.start()

clientes = []
for i in range(3):
    c = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    c.connect(ruta)
    c.sendall(f"cliente {i}".encode())
    clientes.append(c)
print([c.recv(100) for c in clientes])  # => [b'CLIENTE 0', b'CLIENTE 1', b'CLIENTE 2']

for c in clientes:
    c.close()
os.write(parar_w, b"x")
hilo.join()
for clave in list(sel.get_map().values()):        # cierra lo que quede registrado
    sel.unregister(clave.fileobj)
sel.close()
servidor.close()
os.close(parar_r)
os.close(parar_w)
```

La tubería `parar` es el *self-pipe* del capítulo 7: para despertar a un hilo dormido en `epoll_wait`, dale un descriptor más que vigilar. El `send` sin comprobar es una simplificación; un servidor real guarda lo que falte y vigila `EVENT_WRITE`.

asyncio es esto mismo con una capa más: corrutinas que se suspenden en cada `await` hasta que el selector diga que su descriptor está listo. Un servidor de eco de asyncio, visto con `strace` (recortado):

```bash
strace -e trace=epoll_create1,epoll_ctl,epoll_wait,recvfrom,sendto,accept4 python aeco.py
```

```text
epoll_create1(EPOLL_CLOEXEC)            = 3
epoll_ctl(3, EPOLL_CTL_ADD, 6, {events=EPOLLIN, data=0x7f5600000006}) = 0
epoll_wait(3, [{events=EPOLLIN, data=0x7f5600000006}], 2, 0) = 1
accept4(6, {sa_family=AF_UNIX}, [110 => 2], SOCK_CLOEXEC) = 8
accept4(6, 0x7ffd53989918, [110], SOCK_CLOEXEC) = -1 EAGAIN (Recurso no disponible temporalmente)
epoll_ctl(3, EPOLL_CTL_ADD, 8, {events=EPOLLIN, data=0x7f5600000008}) = 0
epoll_wait(3, [{events=EPOLLIN, data=0x7f5600000008}], 4, 0) = 1
recvfrom(8, "hola", 262144, 0, NULL, NULL) = 4
sendto(8, "HOLA", 4, 0, NULL, 0)        = 4
epoll_wait(3, [{events=EPOLLIN, data=0x7f5600000007}], 4, -1) = 1
```

El socket de escucha (6) se pone listo, se acepta en un bucle hasta `EAGAIN` (puede haber varios clientes esperando), el nuevo socket (8) se añade a la lista de interés y, cuando llegan datos, se leen y se contesta. El `-1` del penúltimo `epoll_wait` es «espera sin límite de tiempo»: ahí el proceso duerme sin gastar CPU.

## `io_uring`: colas compartidas con el kernel

`epoll` responde a «¿cuándo puedo leer sin esperar?» (modelo de **preparación**), y luego hay que hacer la llamada. Son al menos dos llamadas al sistema por operación, y no sirve para ficheros. **`io_uring`** (Linux 5.1, 2019, de Jens Axboe) cambia la pregunta por «haz esto y avísame cuando termine» (modelo de **terminación**), y elimina casi todas las llamadas al sistema con una idea que ya viste en el NVMe (capítulo 21 de *Cómo funciona un ordenador*): **dos colas circulares en memoria compartida** entre el proceso y el kernel.

![Diagrama de io_uring. A la izquierda, tu programa; a la derecha, el kernel; en medio, en memoria compartida entre los dos, dos colas. Arriba, la cola de envío (SQ): el programa escribe entradas SQE (leer, …) y el kernel las recoge y ejecuta las operaciones. Abajo, la cola de terminación (CQ): el kernel deja en ella el resultado como entradas CQE y el programa las lee.](figures/20-io-uring.svg "io_uring: dos colas en memoria compartida entre el programa y el kernel")

Escribes en la **cola de envío** entradas (*SQE*) como «lee 7 bytes del descriptor 3 en la posición 8», avanzas su índice y con **una** llamada a `io_uring_enter` envías decenas de operaciones. Los resultados llegan a la **cola de terminación** (*CQE*) con el `user_data` que pusiste. Sirve para ficheros (asíncronos de verdad), sockets, `accept`, `fsync`…, y con `IORING_SETUP_SQPOLL` un hilo del kernel vigila la cola y sobra hasta esa llamada.

Lo normal es usar **liburing** (`io_uring_queue_init`, `io_uring_prep_read`, `io_uring_submit`, `io_uring_wait_cqe`…). En mi máquina está (la 2.15), pero no en todas, así que el ejemplo usa las llamadas directas con `<linux/io_uring.h>`: dos lecturas en una sola llamada. Es largo porque enseña lo que liburing hace por ti:

```c
#define _GNU_SOURCE
#include <errno.h>
#include <linux/io_uring.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/syscall.h>
#include <unistd.h>

// glibc no envuelve estas dos llamadas: se hacen con syscall(2)
static int uring_setup(unsigned n, struct io_uring_params *p) {
    return (int)syscall(SYS_io_uring_setup, n, p);
}
static int uring_enter(int fd, unsigned enviar, unsigned esperar, unsigned flags) {
    return (int)syscall(SYS_io_uring_enter, fd, enviar, esperar, flags, NULL, 0);
}

int main(void) {
    char ruta[] = "/tmp/cap20-XXXXXX";
    int f = mkstemp(ruta);
    if (write(f, "primero segundo", 15) != 15) return 1;
    char a[8] = {0}, b[8] = {0};

    struct io_uring_params p;
    memset(&p, 0, sizeof p);
    int ring = uring_setup(8, &p);                     // colas de 8 entradas
    if (ring < 0) {                                    // p. ej., dentro de Docker
        fprintf(stderr, "io_uring no disponible (%s): uso pread\n", strerror(errno));
        if (pread(f, a, 7, 0) != 7 || pread(f, b, 7, 8) != 7) return 1;
    } else {
        // Las colas viven en memoria compartida con el kernel: se proyectan con mmap
        size_t tam_sq = p.sq_off.array + p.sq_entries * sizeof(unsigned);
        size_t tam_cq = p.cq_off.cqes + p.cq_entries * sizeof(struct io_uring_cqe);
        char *sq = mmap(NULL, tam_sq, PROT_READ | PROT_WRITE, MAP_SHARED, ring, IORING_OFF_SQ_RING);
        char *cq = mmap(NULL, tam_cq, PROT_READ | PROT_WRITE, MAP_SHARED, ring, IORING_OFF_CQ_RING);
        struct io_uring_sqe *sqes = mmap(NULL, p.sq_entries * sizeof(struct io_uring_sqe),
                                         PROT_READ | PROT_WRITE, MAP_SHARED, ring, IORING_OFF_SQES);
        unsigned *sq_cola = (unsigned *)(sq + p.sq_off.tail);
        unsigned *sq_array = (unsigned *)(sq + p.sq_off.array);
        char *destinos[2] = {a, b};
        for (unsigned i = 0; i < 2; i++) {             // dos lecturas en la cola de envío
            struct io_uring_sqe *e = &sqes[i];
            memset(e, 0, sizeof *e);
            e->opcode = IORING_OP_READ;
            e->fd = f;
            e->addr = (unsigned long)destinos[i];
            e->len = 7;
            e->off = i * 8;
            e->user_data = i;                          // para reconocer la respuesta
            sq_array[i] = i;
        }
        __atomic_store_n(sq_cola, 2, __ATOMIC_RELEASE); // publica las dos entradas
        int n = uring_enter(ring, 2, 2, IORING_ENTER_GETEVENTS);  // una sola llamada
        unsigned *cq_cabeza = (unsigned *)(cq + p.cq_off.head);
        unsigned cola = __atomic_load_n((unsigned *)(cq + p.cq_off.tail), __ATOMIC_ACQUIRE);
        struct io_uring_cqe *cqes = (struct io_uring_cqe *)(cq + p.cq_off.cqes);
        unsigned mascara = *(unsigned *)(cq + p.cq_off.ring_mask);
        int bien = 0;
        for (unsigned i = *cq_cabeza; i != cola; i++)  // recoge las terminaciones
            bien += cqes[i & mascara].res == 7;
        __atomic_store_n(cq_cabeza, cola, __ATOMIC_RELEASE);
        if (n != 2 || bien != 2) return 1;
        close(ring);
    }
    printf("%s / %s\n", a, b);  // => primero / segundo
    close(f);
    unlink(ruta);
    return 0;
}
```

Los índices de las colas se publican con atómicos con semántica de liberación y adquisición (capítulo 20 de *Cómo funciona un ordenador*): el kernel, en otro núcleo, no debe ver el índice nuevo antes que la entrada. Con `strace` se ve que las dos lecturas no aparecen como llamadas al sistema; solo la preparación y **una** entrada al kernel (recortado):

```text
io_uring_setup(8, {flags=0, …, sq_entries=8, cq_entries=16, features=IORING_FEAT_SINGLE_MMAP|…}) = 4
mmap(NULL, 352, PROT_READ|PROT_WRITE, MAP_SHARED, 4, 0) = 0x7f5c731a7000
mmap(NULL, 320, PROT_READ|PROT_WRITE, MAP_SHARED, 4, 0x8000000) = 0x7f5c731a6000
mmap(NULL, 512, PROT_READ|PROT_WRITE, MAP_SHARED, 4, 0x10000000) = 0x7f5c731a5000
io_uring_enter(4, 2, 2, IORING_ENTER_GETEVENTS, NULL, 0) = 2
```

¿Y el plan B con `pread`? `io_uring` es una superficie de ataque enorme y ha tenido muchos fallos de seguridad: Docker lo **bloquea** en su perfil seccomp por defecto (capítulo 23) y Linux 6.6 añadió `kernel.io_uring_disabled` para apagarlo (aquí vale 0). El mismo programa, compilado estático como `us`, dentro de un contenedor:

```bash
docker run --rm -v $PWD/us:/us:ro --entrypoint /us node:24-alpine
```

```text
io_uring no disponible (Operation not permitted): uso pread
primero / segundo
```

Un programa serio que use `io_uring` tiene que tener una alternativa.

## Copia cero: `sendfile` y `splice`

Servir un fichero con `read` + `write` copia los datos de la caché de páginas a tu búfer y de ahí al socket: dos copias con la CPU, y dos llamadas por trozo, para bytes que tu programa ni mira.

**`sendfile(sock, fichero, posición, n)`** le pide al kernel que copie directamente de la caché de páginas al socket, sin pasar por el espacio de usuario. Es la **copia cero** (*zero-copy*); con tarjetas que lo admiten, la tarjeta lee las páginas por DMA. nginx la usa para los ficheros estáticos (`sendfile on;`), y Python la expone como `os.sendfile` y como el método `socket.sendfile`:

```python
fichero = os.path.join(directorio, "estatico.bin")
contenido = os.urandom(1 << 20)                    # 1 MiB
with open(fichero, "wb") as f:
    f.write(contenido)

emisor, receptor = socket.socketpair()
recibido = bytearray()

def recibir():
    while datos := receptor.recv(65536):
        recibido.extend(datos)

h = threading.Thread(target=recibir)
h.start()
fd = os.open(fichero, os.O_RDONLY)
enviado = 0
while enviado < len(contenido):                    # puede enviar menos de lo pedido
    enviado += os.sendfile(emisor.fileno(), fd, enviado, len(contenido) - enviado)
emisor.shutdown(socket.SHUT_WR)                    # fin de los datos: el receptor lee 0
h.join()
print(enviado, bytes(recibido) == contenido)  # => 1048576 True
os.close(fd)
emisor.close()
receptor.close()
```

**`splice`** generaliza la idea a dos descriptores cualesquiera siempre que uno sea una **tubería**: mueve páginas entre la tubería y el otro extremo sin copiarlas a tu proceso (Python 3.10 añadió `os.splice`). Con dos `splice` se monta un *proxy* que reenvía de un socket a otro sin tocar los datos, y **`tee`** duplica el contenido de una tubería en otra. El límite: si hay que **transformar** los datos (comprimir, cifrar), tienen que pasar por el programa; por eso existe kTLS, TLS dentro del kernel, que devuelve `sendfile` a HTTPS.

## Cómo lo usan nginx, asyncio y Node

Las piezas de este capítulo explican la arquitectura de los servidores que usas:

- **nginx**: un *worker* por núcleo, cada uno con su bucle sobre `epoll` por flanco, y `sendfile` para los estáticos; para leer ficheros sin bloquear, *thread pools* opcionales (`aio threads`).
- **asyncio**: `selectors.DefaultSelector` (`epoll` por nivel en Linux) con corrutinas encima. Uvicorn usa por defecto `uvloop` si está instalado (un bucle hecho sobre libuv) y, si no, el de asyncio; con `--workers`, varios procesos, cada uno con su bucle.
- **libuv** (Node): `epoll` para sockets, tuberías y temporizadores, y un ***threadpool*** de 4 hilos por defecto (`UV_THREADPOOL_SIZE`, hasta 1.024) para **todas las operaciones de ficheros**, `getaddrinfo` y el trabajo pesado de algunos módulos. En Linux, libuv usa `io_uring` para algunas operaciones de ficheros desde su versión 1.45 (2023), con una lista creciente de excepciones según el kernel y la arquitectura.

¿Por qué un *threadpool* para ficheros? Porque **`O_NONBLOCK` no sirve con ficheros normales** y `epoll` no los admite (`EPERM`): leer un fichero fuera de la caché bloquea al hilo, y si es el del bucle, se para **todo** el servidor. La antigua AIO de Linux (`io_submit`) solo era asíncrona de verdad con `O_DIRECT`, así que la salida práctica fueron los hilos: `asyncio.to_thread`, `run_in_executor` o, por dentro, `aiofiles`. `io_uring` es la primera solución real.

La consecuencia para tu código: en un *endpoint* `async def` de FastAPI, un `open(...).read()` de un fichero grande, un `time.sleep` o un cliente de base de datos síncrono **bloquean el bucle** y todas las peticiones en curso esperan. FastAPI ejecuta los *endpoints* `def` (sin `async`) en un *threadpool* precisamente por eso (*FastAPI por dentro* 2).

## Resumen

- Un hilo por conexión es sencillo pero caro (memoria, cambios de contexto); con miles de conexiones ociosas, un **bucle de eventos** atiende a todas con un hilo.
- Con **`O_NONBLOCK`**, `read` y `send` vuelven con **`EAGAIN`** en vez de dormir, y pueden mover menos bytes de los pedidos. No sirve con ficheros normales.
- **`select`** tiene un límite de 1.024 descriptores y coste O(n); **`poll`** quita el límite; **`epoll`** guarda la lista de interés en el kernel y devuelve solo los preparados.
- **Por nivel**, `epoll` avisa mientras haya datos; **por flanco**, solo cuando llegan nuevos, y hay que leer hasta `EAGAIN`.
- **`io_uring`** usa dos colas en memoria compartida (envío y terminación) y permite E/S asíncrona real de ficheros con muy pocas llamadas al sistema. Está bloqueado en Docker y en otros entornos: ten alternativa.
- **`sendfile`** y **`splice`** evitan copiar los datos al espacio de usuario (copia cero).
- nginx, asyncio y libuv combinan `epoll` con *threadpools* para lo que bloquea, como los ficheros. En un `async def`, nada síncrono y lento.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un servidor usa <code>epoll</code> por flanco y, al recibir un aviso, hace un único <code>recv(4096)</code>. Funciona en las pruebas, pero en producción algunas conexiones se quedan colgadas. ¿Por qué?</summary>

Por flanco, `epoll` avisa cuando **llegan** datos, no mientras los haya. Si un cliente manda 10 KB de golpe, llega un aviso, el servidor lee 4.096 bytes y vuelve a `epoll_wait`. Los 6 KB restantes siguen en el búfer del socket, pero como no ha llegado nada **nuevo**, no hay otro aviso: el servidor espera al cliente y el cliente espera la respuesta. En las pruebas los mensajes eran pequeños y cabían en un `recv`.

La corrección: leer hasta `EAGAIN` en cada aviso (y escribir hasta `EAGAIN` o vaciar lo pendiente), o usar el modo por nivel.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe <code>leer_todo(sock)</code> para un socket no bloqueante: lee hasta <code>EAGAIN</code> y devuelve lo leído y si el otro extremo cerró. Pruébala con un <code>socketpair</code>.</summary>

Hay que distinguir tres resultados de `recv`: datos (seguir leyendo), `b""` (el otro extremo cerró: no habrá más) y `BlockingIOError` (no hay más **por ahora**). Es justo el bucle que exige `epoll` por flanco.

```python
import socket

def leer_todo(sock):
    partes = []
    while True:
        try:
            datos = sock.recv(4096)
        except BlockingIOError:
            return b"".join(partes), False
        if not datos:
            return b"".join(partes), True
        partes.append(datos)

uno, otro = socket.socketpair()
otro.setblocking(False)
uno.sendall(b"x" * 10_000)
datos, cerrado = leer_todo(otro)
print(len(datos), cerrado)  # => 10000 False
uno.close()
print(leer_todo(otro))  # => (b'', True)
otro.close()
```
</details>

<details class="ej" markdown="1">
<summary>3. Un servicio FastAPI con <code>async def</code> lee en cada petición un fichero JSON de 50 MB del disco con <code>open(...).read()</code>. Con poca carga va bien; con 20 peticiones a la vez, hasta los <code>/health</code> tardan segundos. Explica qué pasa y da dos soluciones.</summary>

El *endpoint* corre en el hilo del bucle. `open(...).read()` sobre un fichero normal **bloquea** (no hay `O_NONBLOCK` que valga), y mientras se leen y procesan 50 MB el bucle no atiende nada: las 20 peticiones van en fila y el `/health` espera detrás.

1. **No leerlo en cada petición**: cargarlo una vez en el `lifespan` (*FastAPI por dentro* 14) y guardarlo en memoria, o en una base de datos si cambia.
2. **Sacarlo del bucle**: *endpoint* con `def` (FastAPI lo ejecuta en su *threadpool*) o `await asyncio.to_thread(leer, ruta)`, como hace libuv con los ficheros.

Una biblioteca «asíncrona» de ficheros no hace magia: usa hilos por dentro, y parsear 50 MB de JSON es CPU, que ningún bucle reparte.
</details>
