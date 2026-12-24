# Sockets: la red vista desde el sistema operativo

Tu código nunca toca la red directamente. Cuando uvicorn acepta una petición, cuando `httpx` llama a una API o cuando SQLAlchemy abre una conexión con PostgreSQL, todos acaban haciendo lo mismo: pedirle al kernel un **socket** y leer y escribir en él con llamadas al sistema. Todo lo que verás en el resto del libro (TCP, UDP, la fiabilidad, el control de congestión) ocurre dentro del kernel, al otro lado de esa interfaz.

Verás la interfaz de sockets llamada a llamada, con `strace`; qué identifica a una conexión y por qué `accept` devuelve un socket nuevo; por qué `send` vuelve antes de que el dato llegue; el camino de un paquete desde la tarjeta hasta tu proceso; `ss`; y por qué un servidor que escucha en `127.0.0.1` dentro de un contenedor no responde desde fuera.

## La interfaz de Berkeley

La interfaz de sockets nació en 4.2BSD, el Unix de Berkeley, en 1983, y la copiaron todos: Linux, macOS, Windows (como Winsock) y la especificación POSIX. Son unas pocas llamadas al sistema (*Sistemas operativos*, capítulo 2):

| Llamada | Quién | Qué hace |
|---|---|---|
| `socket(familia, tipo, protocolo)` | los dos | Crea un socket y devuelve un descriptor |
| `bind(fd, dirección)` | servidor | Le asigna una dirección local (IP y puerto) |
| `listen(fd, backlog)` | servidor | Lo convierte en un socket que acepta conexiones |
| `accept(fd)` | servidor | Espera una conexión y devuelve **un descriptor nuevo** para ella |
| `connect(fd, dirección)` | cliente | Conecta con un servidor (en TCP, hace el *handshake*) |
| `send`/`recv` (o `write`/`read`) | los dos | Envían y reciben bytes |
| `close(fd)` | los dos | Cierra (en TCP, empieza el cierre ordenado) |

El módulo `socket` de Python las expone casi una a una. Un servidor que devuelve en mayúsculas lo que recibe y un cliente, en el mismo programa (el servidor en un hilo):

```python
import socket
import threading

servidor = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
servidor.bind(("127.0.0.1", 0))           # puerto 0: que el kernel elija uno libre
servidor.listen()
servidor.settimeout(5)
direccion = servidor.getsockname()        # ('127.0.0.1', <el puerto elegido>)

def atender():
    conn, cliente = servidor.accept()
    with conn:
        conn.settimeout(5)
        datos = conn.recv(1024)
        conn.sendall(datos.upper())

hilo = threading.Thread(target=atender)
hilo.start()
with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as c:
    c.settimeout(5)
    c.connect(direccion)
    c.sendall(b"hola")
    print(c.recv(1024))  # => b'HOLA'
hilo.join(timeout=5)
servidor.close()
```

(En un programa real, un `recv` puede devolver menos bytes de los que se enviaron; con cuatro bytes en `localhost` no pasa, pero el capítulo 16 explica cómo leer bien.) Con `strace` (*Sistemas operativos*, capítulo 2) se ven las llamadas de verdad. He separado servidor y cliente en dos programas que usan el puerto 8000 y he filtrado las llamadas de red y `close` (salida real, quitando las del arranque de Python):

```bash
strace -e trace=%network,close python3 servidor.py
```

```text
socket(AF_INET, SOCK_STREAM|SOCK_CLOEXEC, IPPROTO_IP) = 3
setsockopt(3, SOL_SOCKET, SO_REUSEADDR, [1], 4) = 0
bind(3, {sa_family=AF_INET, sin_port=htons(8000), sin_addr=inet_addr("127.0.0.1")}, 16) = 0
listen(3, 128)                          = 0
accept4(3, {sa_family=AF_INET, sin_port=htons(35368), sin_addr=inet_addr("127.0.0.1")}, [16], SOCK_CLOEXEC) = 4
getsockname(4, {sa_family=AF_INET, sin_port=htons(8000), sin_addr=inet_addr("127.0.0.1")}, [128 => 16]) = 0
recvfrom(4, "hola", 1024, 0, NULL, NULL) = 4
sendto(4, "HOLA", 4, 0, NULL, 0)        = 4
close(4)                                = 0
close(3)                                = 0
+++ exited with 0 +++
```

```bash
strace -e trace=%network,close,write python3 cliente.py
```

```text
socket(AF_INET, SOCK_STREAM|SOCK_CLOEXEC, IPPROTO_IP) = 3
connect(3, {sa_family=AF_INET, sin_port=htons(8000), sin_addr=inet_addr("127.0.0.1")}, 16) = 0
sendto(3, "hola", 4, 0, NULL, 0)        = 4
recvfrom(3, "HOLA", 1024, 0, NULL, NULL) = 4
close(3)                                = 0
write(1, "b'HOLA'\n", 8)                = 8
+++ exited with 0 +++
```

Varios detalles se ven solo aquí:

- La dirección viaja como una estructura binaria con el puerto en orden de red: el `htons(8000)` (*Cómo funciona un ordenador*, capítulo 2).
- `accept4` devuelve el **descriptor 4**, el socket nuevo de la conexión; el 3 sigue escuchando.
- `listen(3, 128)`: el *backlog* por defecto de Python, la cola de conexiones que esperan su `accept` (capítulo 13).
- El cliente no hace `bind`: `connect` le asigna una IP y un **puerto efímero** (aquí, 35368).

## Un socket es un descriptor

Para el proceso, un socket es un descriptor de fichero como cualquier otro (*Sistemas operativos*, capítulo 17): un número en su tabla de descriptores que apunta a un objeto del kernel. Por eso funcionan con él `read`, `write`, `close`, `dup`, `poll` y `epoll`, y por eso un hijo de `fork` lo hereda. En `/proc` aparece como `socket:[inodo]`:

```python
import os

with socket.socket() as s:
    destino = os.readlink(f"/proc/self/fd/{s.fileno()}")
    print(destino.startswith("socket:["))  # => True

a, b = socket.socketpair()                # dos sockets Unix ya conectados entre sí
os.write(a.fileno(), b"con write")        # la llamada de ficheros de toda la vida
print(os.read(b.fileno(), 100))  # => b'con write'
a.close()
b.close()
```

Esa uniformidad permite que un bucle con `epoll` espere a la vez en sockets, tuberías y temporizadores (*Sistemas operativos*, capítulo 20). Y explica un error clásico: `Too many open files` en un servidor con muchas conexiones es que cada una consume un descriptor y se ha agotado el límite del proceso (`ulimit -n`).

## Familias, tipos y direcciones

`socket()` recibe dos parámetros principales. La **familia** dice qué tipo de direcciones usa:

| Familia | Dirección en Python | Para qué |
|---|---|---|
| `AF_INET` | `("127.0.0.1", 8000)` | IPv4 |
| `AF_INET6` | `("::1", 8000, flujo, ámbito)` | IPv6 (capítulo 9) |
| `AF_UNIX` | `"/run/app.sock"` | Entre procesos de la misma máquina (*Sistemas operativos*, capítulo 16) |

El **tipo** dice qué servicio quieres: `SOCK_STREAM` es un **flujo de bytes** fiable y ordenado, que en las familias de internet es **TCP**; `SOCK_DGRAM` son **datagramas** sueltos, sin conexión ni garantías, que en internet es **UDP** (capítulo 12). El tercer parámetro, el protocolo, casi siempre es 0: «el normal para esta familia y tipo».

En lugar de escribir la familia a mano, lo correcto es preguntar al sistema con `getaddrinfo`, que traduce un nombre y un servicio a la lista de direcciones posibles, con la familia de cada una. En mi máquina, `localhost` resuelve a las dos versiones de IP, IPv6 primero:

```py
for familia, tipo, proto, _, direccion in socket.getaddrinfo("localhost", 8000, type=socket.SOCK_STREAM):
    print(familia.name, tipo.name, direccion)
```

```text
AF_INET6 SOCK_STREAM ('::1', 8000, 0, 0)
AF_INET SOCK_STREAM ('127.0.0.1', 8000)
```

Un cliente bien hecho prueba las direcciones en orden hasta que una funciona (`socket.create_connection` lo hace por ti). Si tu servidor solo escucha en `127.0.0.1`, el cliente intenta primero `::1`, recibe un rechazo y pasa a la siguiente: funciona, con un pequeño retraso. En sistemas sin IPv6 en `/etc/hosts` la lista cambia, y ahí nace el clásico «en mi máquina conecta y en la tuya no» (capítulo 9).

## Lo que identifica una conexión

Un servidor web atiende miles de conexiones en el mismo puerto 443. ¿Cómo sabe el kernel a qué socket va cada segmento que llega? Por la **tupla de cinco elementos**: protocolo, IP de origen, puerto de origen, IP de destino y puerto de destino. Dos conexiones pueden compartir cuatro de los cinco, pero no los cinco. Con dos clientes contra el mismo servidor:

```python
servidor = socket.create_server(("127.0.0.1", 0))
servidor.settimeout(5)
direccion = servidor.getsockname()

c1 = socket.create_connection(direccion, timeout=5)
c2 = socket.create_connection(direccion, timeout=5)
s1, _ = servidor.accept()
s2, _ = servidor.accept()

print(s1.getsockname() == s2.getsockname() == direccion)  # => True
print(s1.getpeername() != s2.getpeername())  # => True
print(s1.getpeername() == c1.getsockname())  # => True
```

Los dos sockets del servidor tienen la **misma dirección local**; los distingue el puerto efímero de cada cliente. De ahí un límite real: un cliente solo puede abrir hacia el **mismo** destino tantas conexiones como puertos efímeros tenga (28 232 en mi máquina, del 32768 al 60999; capítulo 16).

## El socket que escucha y los conectados

¿Por qué `accept` devuelve un descriptor nuevo en lugar de usar el que escucha? Porque son objetos distintos con trabajos distintos. El socket que escucha **no lleva datos**: es una recepción con su cola de conexiones pendientes. Cada conexión aceptada es un socket completo, con su tupla, sus números de secuencia, sus *buffers* y su estado. Si `accept` reutilizara el socket que escucha, el servidor solo podría atender a un cliente a la vez.

Hay un detalle sorprendente: **el kernel completa la conexión antes de que llames a `accept`**. El *handshake* de TCP lo hace el kernel en cuanto llega el SYN, si cabe en la cola (el *backlog*); `accept` solo recoge una conexión ya establecida. Por eso el cliente puede conectar y enviar datos aunque el servidor esté ocupado:

```python
c3 = socket.create_connection(direccion, timeout=5)  # nadie ha llamado a accept todavía
c3.sendall(b"llego antes del accept")
s3, _ = servidor.accept()
s3.settimeout(5)
print(s3.recv(100))  # => b'llego antes del accept'
```

Lo ves con `ss` (la herramienta moderna que sustituye a `netstat`). Este es un programa que crea un servidor en el puerto 8000, abre dos conexiones contra él y escribe 1000 bytes por la primera sin que nadie los lea, ejecutado dentro de un namespace de red propio para que la salida solo tenga lo suyo (*Sistemas operativos*, capítulo 23):

```bash
unshare -rn sh -c 'ip link set lo up; python3 dos.py'     # dos.py llama a «ss -tanp»
```

```text
State  Recv-Q Send-Q Local Address:Port  Peer Address:Port Process
LISTEN 0      128        127.0.0.1:8000       0.0.0.0:*     users:(("python3",pid=808509,fd=3))
ESTAB  0      0          127.0.0.1:8000     127.0.0.1:44364 users:(("python3",pid=808509,fd=7))
ESTAB  1000   0          127.0.0.1:8000     127.0.0.1:44348 users:(("python3",pid=808509,fd=5))
ESTAB  0      0          127.0.0.1:44348    127.0.0.1:8000  users:(("python3",pid=808509,fd=4))
ESTAB  0      0          127.0.0.1:44364    127.0.0.1:8000  users:(("python3",pid=808509,fd=6))
```

Cada conexión aparece dos veces, una por extremo. Las columnas **cambian de significado** según el estado: en `LISTEN`, `Recv-Q` son conexiones que esperan `accept` y `Send-Q` el *backlog* (128); en `ESTAB`, `Recv-Q` son bytes que la aplicación aún no ha leído (los 1000) y `Send-Q` bytes que el otro extremo no ha confirmado. Un `Recv-Q` que crece es una aplicación que no lee al ritmo que llegan los datos.

## Los *buffers* del kernel

Cada socket TCP tiene dos colas en el kernel: la de **envío** y la de **recepción**. Esto tiene una consecuencia que sorprende a mucha gente: **`send` no envía**. Copia tus bytes a la cola de envío y vuelve; el kernel los mandará cuando TCP lo decida, los retransmitirá si se pierden y los borrará cuando el otro extremo confirme que los ha recibido. Que `send` devuelva 10 000 solo significa que el kernel se ha quedado con 10 000 bytes, no que hayan llegado, y mucho menos que la aplicación del otro lado los haya leído:

```python
c4 = socket.create_connection(direccion, timeout=5)
s4, _ = servidor.accept()                    # s4 nunca leerá nada

enviados = c4.send(b"x" * 10_000)
print(enviados)  # => 10000

c4.setblocking(False)                        # seguir hasta que el kernel no acepte más
total = enviados
while True:
    try:
        total += c4.send(b"x" * 65536)
    except BlockingIOError:
        break
print(total > 100_000)  # => True
```

Cuando las dos colas se llenan (la de recepción del servidor, porque nadie lee, y la de envío del cliente), `send` se bloquearía; en modo no bloqueante, lanza `BlockingIOError` (`EAGAIN`). En mi máquina caben unos 2,6 MB:

```text
bytes aceptados sin que nadie lea: 2661136
SO_SNDBUF: 2626560 SO_RCVBUF del receptor: 131072
```

Los tamaños de las colas se consultan y se cambian con las opciones `SO_SNDBUF` y `SO_RCVBUF`, pero en TCP rara vez hace falta: Linux los **ajusta solo** (*autotuning*) entre los límites de `net.ipv4.tcp_wmem` y `tcp_rmem` según el ritmo de la conexión (en mi máquina, de 4 KiB a 4 MiB para enviar y a 32 MiB para recibir). Por eso el `SO_SNDBUF` de arriba ha crecido hasta 2,6 MB desde los 16 KiB iniciales. Si fijas un tamaño a mano, desactivas ese ajuste para ese socket. Y Linux tiene una peculiaridad documentada en `man 7 socket`: **duplica** el valor que pides, para dejar espacio a su contabilidad interna:

```python
with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
    s.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 100_000)
    print(s.getsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF) == 200_000)  # => True

for s in (c1, c2, c3, c4, s1, s2, s3, s4, servidor):
    s.close()
```

Estos *buffers* son la base de la **contrapresión**: si tu servidor no lee, la cola de recepción se llena, TCP anuncia una ventana cero (capítulo 14), el emisor deja de mandar, su cola de envío se llena y su `send` se bloquea. La lentitud del receptor se propaga sola hasta el emisor, sin perder datos (capítulo 16).

## El camino de un paquete por el kernel

¿Qué pasa entre que un paquete llega al cable y tu `recv` vuelve con los datos? En Linux, a grandes rasgos:

![Diagrama de bloques del camino de un paquete recibido, de arriba abajo: la tarjeta de red (hardware) escribe la trama por DMA en el anillo de RX en RAM; una interrupción (IRQ) pone en marcha NAPI, en una softirq, que crea el sk_buff; después, ya en el kernel, pasan por Ethernet (mira el EtherType), IP (rutas y netfilter), TCP (busca el socket por la tupla) y la cola de recepción del socket; al final se despierta el proceso de usuario que esperaba en recv o epoll.](figures/03-rx-path.svg "De la tarjeta a tu recv")

1. **DMA**: la tarjeta escribe la trama directamente en un **anillo de recepción**, una zona de memoria que el *driver* preparó, sin pasar por la CPU (*Cómo funciona un ordenador*, capítulo 21).
2. **Interrupción**: la tarjeta avisa con una interrupción. Pero con millones de paquetes por segundo, una interrupción por paquete ahogaría a la CPU, así que Linux usa **NAPI**: el manejador de la interrupción solo desactiva las interrupciones de la tarjeta y programa una tarea diferida (una *softirq*); esa tarea recoge en bucle todos los paquetes del anillo, hasta un presupuesto (`net.core.netdev_budget`, 300 en mi máquina), y solo cuando el anillo queda vacío vuelve a activar las interrupciones. Con poco tráfico, una interrupción por paquete; con mucho, sondeo.
3. **`sk_buff`**: cada paquete se representa con un `struct sk_buff`, la estructura central de la red de Linux, con punteros a los datos y a dónde empieza cada cabecera. Las capas no copian el paquete: mueven punteros dentro del mismo *buffer*. En este punto, GRO (*generic receive offload*) puede fusionar varios segmentos TCP seguidos de la misma conexión en uno grande para procesarlos de una vez.
4. **Las capas**: Ethernet mira el EtherType; IP comprueba la cabecera, consulta la tabla de rutas («¿es para mí o hay que reenviarlo?») y pasa por los ganchos de netfilter, donde actúan el cortafuegos y el NAT (capítulo 23); TCP busca el socket en una tabla *hash* por la tupla de cinco elementos, procesa números de secuencia y ACK y mete los datos en la **cola de recepción** del socket.
5. **Despertar**: si un hilo dormía en `recv`, o un `epoll_wait` vigilaba ese socket, el kernel lo despierta. `recv` copia los datos de la cola a tu memoria y vuelve.

Al enviar, el camino se invierte: `sk_buff`, TCP, IP, la cola de salida de la interfaz (la *qdisc*, `fq_codel` aquí; capítulo 15) y el anillo de transmisión. Muchas tarjetas calculan ellas los *checksums* y trocean los segmentos grandes (TSO), lo que tendrá consecuencias curiosas en las capturas del capítulo 4.

Puedes ver las interrupciones de la tarjeta en `/proc/interrupts` (línea recortada, de mi máquina):

```text
 117:  … 55253565 (en la CPU 10) …  IR-PCI-MSIX-0000:05:00.0  0-edge  enp5s0
```

Mi tarjeta tiene una sola cola, atendida por la CPU 10; las de servidor tienen varias y reparten las conexiones entre núcleos con un *hash* de la tupla (RSS). Y en `lo` no hay tarjeta: el paquete «sale» y vuelve a entrar en la pila dentro de la misma llamada.

## Ver los sockets con `ss`

`ss` lee los sockets del kernel: `-t` TCP, `-u` UDP, `-l` los que escuchan, `-a` todos, `-n` sin traducir puertos, `-p` el proceso dueño e `-i` detalles de TCP (capítulo 15). Lo que escucha en mi máquina (recortado):

```bash
ss -tln
```

```text
State  Recv-Q Send-Q Local Address:Port  Peer Address:Port
LISTEN 0      4096   127.0.0.53%lo:53         0.0.0.0:*
LISTEN 0      4096       127.0.0.1:55432      0.0.0.0:*
LISTEN 0      4096       127.0.0.1:55433      0.0.0.0:*
LISTEN 0      4096         0.0.0.0:5355       0.0.0.0:*
LISTEN 0      4096         0.0.0.0:8080       0.0.0.0:*
LISTEN 0      4096            [::]:8080          [::]:*
…
```

`127.0.0.53:53` es systemd-resolved, el resolutor DNS local (capítulo 18), atado a la interfaz `lo`; 55432 y 55433 son dos PostgreSQL en contenedores publicados solo para esta máquina; 5355 es LLMNR (capítulo 6); y el 8080 es un nginx en Docker, publicado en todas las direcciones, IPv4 y IPv6. El 4096 de `Send-Q` es el *backlog* que pidieron esos programas (limitado por `net.core.somaxconn`, que vale 4096 aquí). La diferencia entre `127.0.0.1` y `0.0.0.0` en esa columna es el tema de la última sección.

## `0.0.0.0` frente a `127.0.0.1`

La dirección que pasas a `bind` decide **por qué interfaces** se puede llegar al servidor:

- `127.0.0.1` (o `::1`): solo desde la propia máquina, por la interfaz `lo`. Nadie de fuera puede conectar.
- `0.0.0.0` (o `::` en IPv6, que en Linux también acepta IPv4 salvo que actives `IPV6_V6ONLY`): **todas** las direcciones de la máquina, presentes y futuras. Es lo que significa el `*` de `ss`.
- Una IP concreta (`192.168.0.206`): solo los paquetes dirigidos a esa dirección.

Por eso uvicorn y el servidor de desarrollo de Django escuchan por defecto en `127.0.0.1`: es seguro, nadie de tu red puede entrar. Y por eso, **dentro de un contenedor**, hay que arrancarlos con `--host 0.0.0.0`. Un contenedor tiene su propio namespace de red con su propia `lo` (capítulo 23): cuando Docker publica un puerto con `-p`, el tráfico llega al contenedor por su interfaz `eth0`, con su IP de la red de Docker, y un servidor atado a la `127.0.0.1` del contenedor no está escuchando ahí. Dos contenedores iguales con un servidor de Node, uno escuchando en `127.0.0.1` y otro en `0.0.0.0`, publicados en los puertos 18081 y 18082 de mi máquina:

```bash
docker run -d --rm --name demo-lo -p 127.0.0.1:18081:3000 node:24-alpine \
    node -e "require('http').createServer((q,r)=>r.end('hola\n')).listen(3000,'127.0.0.1')"
docker run -d --rm --name demo-any -p 127.0.0.1:18082:3000 node:24-alpine \
    node -e "require('http').createServer((q,r)=>r.end('hola\n')).listen(3000,'0.0.0.0')"
curl -sS http://127.0.0.1:18081/
curl -sS http://127.0.0.1:18082/
```

```text
curl: (56) Recv failure: Conexión reinicializada por la máquina remota
hola
```

Dentro del primero, `netstat -tln` muestra `127.0.0.1:3000`; dentro del segundo, `0.0.0.0:3000`. En mi máquina el error es un *reset*: el proxy de Docker acepta en el anfitrión, intenta conectar con el contenedor, nadie escucha en su `eth0` y corta (con otra configuración puede salir `Connection refused`). Y el lado del anfitrión sigue la misma lógica: con `-p 18081:3000` a secas, Docker publica en `0.0.0.0` y el puerto queda abierto a toda tu red.

## Resumen

- Un programa usa la red a través de **sockets**: `socket`, `bind`, `listen`, `accept`, `connect`, `send`/`recv` y `close` son llamadas al sistema, visibles con `strace`.
- Un socket es un **descriptor de fichero**: funciona con `read`, `write`, `close` y `epoll`, y cuenta para el límite de descriptores del proceso.
- La **familia** fija el tipo de dirección (`AF_INET`, `AF_INET6`, `AF_UNIX`) y el **tipo**, el servicio (`SOCK_STREAM` = TCP, `SOCK_DGRAM` = UDP).
- Una conexión TCP se identifica por la **tupla de cinco elementos**. Los sockets aceptados comparten la dirección local del servidor y se distinguen por el otro extremo.
- El socket que escucha solo tiene una cola de conexiones; **`accept` devuelve un socket nuevo** por conexión. El kernel completa el *handshake* antes de `accept`.
- Cada socket tiene **colas de envío y recepción** en el kernel: `send` vuelve en cuanto copia los datos, no cuando llegan. Linux ajusta sus tamaños solo y duplica el valor que pides con `SO_RCVBUF`/`SO_SNDBUF`.
- Un paquete entra por **DMA**, una interrupción activa **NAPI**, viaja como `sk_buff` por Ethernet, IP y TCP, se encola en el socket y despierta al proceso.
- `ss -tlnp` muestra quién escucha y `ss -tn` las conexiones; `Recv-Q` y `Send-Q` cambian de significado según el estado.
- `127.0.0.1` solo acepta conexiones locales; `0.0.0.0`, de todas las interfaces. Dentro de un contenedor, un servidor tiene que escuchar en `0.0.0.0` para que llegue el tráfico publicado.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un compañero ha leído que «<code>send</code> devuelve el número de bytes enviados» y usa ese valor para registrar en la base de datos que un mensaje «ha sido entregado». ¿Qué falla?</summary>

`send` devuelve cuántos bytes ha **copiado el kernel a la cola de envío**, no cuántos han llegado. Después de que `send` vuelva, la red puede caerse, el otro extremo puede morir antes de leerlos o la conexión puede romperse con un *reset*, y esos bytes se pierden sin que tu programa lo sepa (como mucho, un `send` o `recv` posterior fallará con `ECONNRESET` o `EPIPE`).

Ni siquiera el ACK de TCP dice que la **aplicación** lo haya procesado. La única confirmación real es una respuesta de la aplicación del otro lado: por eso HTTP, PostgreSQL o las colas de mensajes confirman en la capa de aplicación.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe un servidor que acepte dos clientes y, para cada conexión aceptada, imprima su tupla de cinco elementos. Comprueba que las dos tuplas solo se diferencian en el puerto del cliente.</summary>

```python
def tupla(s: socket.socket) -> tuple:
    proto = "tcp" if s.type == socket.SOCK_STREAM else "udp"
    return (proto, *s.getpeername(), *s.getsockname())

with socket.create_server(("127.0.0.1", 0)) as srv:
    srv.settimeout(5)
    clientes = [socket.create_connection(srv.getsockname(), timeout=5) for _ in range(2)]
    aceptados = [srv.accept()[0] for _ in range(2)]
    t1, t2 = (tupla(s) for s in aceptados)
    distintos = [i for i in range(5) if t1[i] != t2[i]]
    print(distintos)  # => [2]
    for s in clientes + aceptados:
        s.close()
```

El índice 2 es el puerto de origen (el del cliente). Protocolo, IP del cliente, IP y puerto del servidor coinciden. Si los clientes estuvieran en máquinas distintas, cambiaría también el índice 1.
</details>

<details class="ej" markdown="1">
<summary>3. Has desplegado una API de FastAPI con <code>docker run -p 8000:8000 mi-api</code>, y el contenedor arranca con <code>uvicorn main:app</code>. Desde tu navegador, <code>http://localhost:8000</code> no responde, pero <code>docker exec mi-api curl localhost:8000</code> sí. ¿Qué pasa y cómo lo arreglas? ¿Hay algo más que deberías revisar del <code>-p</code>?</summary>

uvicorn escucha por defecto en `127.0.0.1`, es decir, en la interfaz `lo` del **namespace de red del contenedor**. Desde dentro (`docker exec`), `localhost` es esa misma `lo`, así que funciona. Desde fuera, Docker reenvía el puerto 8000 del anfitrión a la IP del contenedor en su red (`172.17.0.x`), por su `eth0`, donde nadie escucha: la conexión se rechaza o se corta.

Se arregla con `uvicorn main:app --host 0.0.0.0`, que dentro del contenedor no abre nada al mundo: solo es accesible lo que publiques. Y revisa el lado del anfitrión: `-p 8000:8000` publica en su `0.0.0.0`, abierto a toda tu red; si solo lo necesitas tú o un nginx local, usa `-p 127.0.0.1:8000:8000`.
</details>
