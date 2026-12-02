# TCP: la conexión

UDP entrega datagramas sueltos y no promete nada (capítulo 12). Casi todo lo que usas a diario, en cambio, necesita que los bytes lleguen **todos, una vez y en orden**: una petición HTTP, una consulta a PostgreSQL, un `git push`. Conseguirlo sobre una red que pierde y desordena paquetes es el trabajo de **TCP**, y empieza por algo que UDP no tiene: una **conexión** que se abre, se usa y se cierra.

Verás la cabecera, el saludo de tres pasos, una conversación capturada con `tcpdump`, los estados de un socket y los dos cierres, con FIN y con RST, y entenderás errores de todos los días: `Connection refused` frente a un timeout, `Address already in use`, el `TIME_WAIT` que asusta en `ss` y los `CLOSE_WAIT` que delatan un fallo de tu programa. La fiabilidad viene en el capítulo 14, y la congestión, en el 15.

## Qué promete TCP

TCP se definió en el RFC 793 (1981) y hoy lo describe el **RFC 9293** (2022), que lo reúne con 40 años de correcciones. Promete a tu programa:

- **Un flujo de bytes** en cada sentido, sin límites de mensaje: varios `send` pueden leerse con un solo `recv`, o al revés (capítulo 16).
- **Fiable y ordenado**: los bytes llegan todos, sin duplicados y en orden, o la conexión falla con un error.
- **Control de flujo** (no enviar más de lo que el receptor puede guardar, capítulo 14) y **de congestión** (ni más de lo que la red puede llevar, capítulo 15).
- **Bidireccional**: los dos sentidos son independientes y se cierran por separado.

Lo que **no** promete es que la otra aplicación haya **procesado** los datos: que el otro kernel los confirme solo significa que están en *su* *buffer* (capítulo 3). Por eso las aplicaciones tienen sus propias respuestas («200 OK», un `COMMIT` confirmado).

## La cabecera TCP

Un **segmento** TCP lleva una cabecera de al menos 20 bytes (RFC 9293, sección 3.1):

```text
 0                   1                   2                   3
 0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6 7 8 9 0 1
+-------------------------------+-------------------------------+
|        Puerto de origen       |       Puerto de destino       |
+-------------------------------+-------------------------------+
|                     Número de secuencia                       |
+---------------------------------------------------------------+
|                 Número de confirmación (ACK)                  |
+-------+-------+-+-+-+-+-+-+-+-+-------------------------------+
|Desplaz|  Res. |C|E|U|A|P|R|S|F|            Ventana            |
+-------+-------+-+-+-+-+-+-+-+-+-------------------------------+
|           Checksum            |      Puntero de urgencia      |
+-------------------------------+-------------------------------+
|                 Opciones (de 0 a 40 bytes)                    |
+---------------------------------------------------------------+
```

- **Número de secuencia**: la posición, dentro del flujo, del primer byte de este segmento. TCP numera **bytes**, no paquetes.
- **Número de confirmación**: el siguiente byte que espero del otro lado («tengo todo hasta aquí»). Vale si está el *flag* ACK.
- **Desplazamiento**: longitud de la cabecera en palabras de 32 bits.
- ***Flags***: **SYN** (abrir), **ACK** (confirmación válida), **FIN** (no enviaré más), **RST** (abortar), **PSH** (entrégalo ya a la aplicación), **URG** (casi en desuso), y **ECE** y **CWR** para ECN (capítulo 15).
- **Ventana**: cuántos bytes más acepta el receptor (capítulo 14).

Este es el primer segmento real de una conexión de `127.0.0.1:59108` a `127.0.0.1:8000`, sacado con `tcpdump -X` de la captura de la sección siguiente:

```python
import errno
import socket
import struct
import time

syn = bytes.fromhex(
    "4500003c4be540004006f0d47f0000017f000001"      # IPv4 (20 bytes)
    "e6e41f40561d89fc00000000a002ffd7fe300000"      # TCP (20 bytes fijos)
    "0204ffd70402080a625b3c51000000000103030a"      # opciones TCP (20 bytes)
)
tcp = syn[20:]
origen, destino, seq, ack, desp_flags, ventana = struct.unpack("!HHIIHH", tcp[:16])
nombres = "FIN SYN RST PSH ACK URG ECE CWR".split()
flags = [n for i, n in enumerate(nombres) if desp_flags & (1 << i)]
print(origen, destino, seq, ack)  # => 59108 8000 1444776444 0
print((desp_flags >> 12) * 4, flags, ventana)  # => 40 ['SYN'] 65495
print(tcp[20:24].hex(" "), tcp[37:40].hex(" "))  # => 02 04 ff d7 03 03 0a
```

Son 20 bytes fijos y 20 de **opciones**, en formato tipo-longitud-valor: `02 04 ffd7` es el tipo 2, de 4 bytes, valor 65.495. `tcpdump` las decodifica como `options [mss 65495,sackOK,TS val … ecr 0,nop,wscale 10]`, las cuatro que lleva siempre un SYN de Linux. El **MSS** (*maximum segment size*) es el mayor segmento de datos que acepto: la MTU menos 40 bytes de cabeceras (1.460 en Ethernet; aquí 65.495, porque `lo` tiene MTU de 65.536). **SACK permitido** dice que sé confirmar bloques sueltos (capítulo 14). Las **marcas de tiempo** (RFC 7323) sirven para medir el RTT. Y la **escala de ventana** (RFC 7323) amplía la ventana de 16 bits, que no pasa de 64 KiB: con escala 10, cada unidad vale 2¹⁰ = 1.024 bytes. La NOP solo alinea; el checksum, `0xfe30`, es la suma parcial de la descarga del checksum (capítulo 12).

## El saludo de tres pasos

Antes de enviar datos, los dos extremos tienen que acordar **desde qué número de secuencia** cuenta cada uno. Para eso sirve el ***three-way handshake***:

1. El cliente envía **SYN** con su número de secuencia inicial (ISN), *x*.
2. El servidor responde **SYN+ACK**: su ISN, *y*, y ACK = *x* + 1.
3. El cliente responde **ACK** = *y* + 1. Conexión establecida.

SYN y FIN **consumen un número de secuencia** aunque no lleven datos, para poder confirmarlos como si fueran un byte. Son tres mensajes porque cada lado envía su ISN **y** recibe confirmación del suyo; el SYN+ACK hace las dos cosas a la vez. El coste: un viaje de ida y vuelta (1 RTT) antes del primer byte útil. Con 100 ms de RTT a otro continente (capítulo 1), cada conexión nueva paga 100 ms, y por eso se reutilizan (capítulo 16).

**¿Por qué el ISN es aleatorio?** Por dos motivos (RFC 9293, sección 3.4.1, y RFC 6528). Primero, **segmentos viejos**: si una conexión se cierra y se abre otra con la misma tupla de cinco elementos, un segmento retrasado de la anterior podría caer dentro de la nueva; si cada una empieza en un punto distinto de los 2³² números, es muy improbable. Segundo, **seguridad**: con un ISN predecible, un atacante que no ve el tráfico puede falsificar segmentos con la IP de otro y acertar los números para inyectar datos. Es lo que aprovechó el famoso ataque de Kevin Mitnick contra los equipos de Tsutomu Shimomura en la Navidad de 1994. El RFC 6528 recomienda un reloj más un *hash* secreto de la tupla; Linux lo hace así (con SipHash). Por eso los ISN de la captura parecen al azar y no se pueden anotar en un ejemplo comprobado.

## Una conversación completa, segmento a segmento

Este programa abre una conexión, el cliente envía `hola\n`, el servidor responde en mayúsculas y los dos cierran. Lo capturo en un namespace de red con puerto fijo, 8000 (como en el capítulo 12: `unshare -rn` te da una red vacía en la que eres root y `tcpdump` funciona sin privilegios; *Sistemas operativos*, capítulo 23):

```bash
unshare -rn sh -c 'ip link set lo up; tcpdump -i lo -nn -c 10 -w conv.pcap tcp & sleep 0.5; python3 conv.py; wait'
tcpdump -r conv.pcap -nn -t
```

```text
1  59108 > 8000: Flags [S], seq 1444776444, win 65495, options [mss 65495,sackOK,TS val 1650146385 ecr 0,nop,wscale 10], length 0
2  8000 > 59108: Flags [S.], seq 3440997138, ack 1444776445, win 65483, options [mss 65495,sackOK,TS val 2507718954 ecr 1650146385,nop,wscale 10], length 0
3  59108 > 8000: Flags [.], ack 1, win 64, …, length 0
4  59108 > 8000: Flags [P.], seq 1:6, ack 1, win 64, …, length 5
5  8000 > 59108: Flags [.], ack 6, win 64, …, length 0
6  8000 > 59108: Flags [P.], seq 1:6, ack 6, win 64, …, length 5
7  59108 > 8000: Flags [.], ack 6, win 64, …, length 0
8  59108 > 8000: Flags [F.], seq 6, ack 6, win 64, …, length 0
9  8000 > 59108: Flags [F.], seq 6, ack 7, win 64, …, length 0
10 59108 > 8000: Flags [.], ack 7, win 64, …, length 0
```

He numerado las líneas y recortado direcciones, marcas de tiempo y, desde la tercera, las opciones. `S` es SYN, `.` ACK, `P` PSH y `F` FIN.

- **1–3, el saludo.** El SYN+ACK confirma `1444776445` (ISN + 1). Desde la línea 3, `tcpdump` muestra números **relativos** al ISN. La ventana pasa de `65495` a `64` porque ya se aplica la escala: 64 × 1.024 = 65.536 bytes.
- **4–5, la petición.** `seq 1:6` son los bytes 1 a 5 (`hola\n`), con PSH. El servidor responde `ack 6`: «tengo hasta el 5, espero el 6».
- **6–7, la respuesta**, con la numeración propia de ese sentido.
- **8–10, el cierre.** El cliente envía FIN (`seq 6`). El servidor lee el fin de fichero, cierra y envía su FIN, que confirma el del cliente (`ack 7`: el FIN ocupó el 6). El cliente confirma el último.

Diez segmentos para diez bytes. En una red real, a menudo falta el ACK de la línea 5: el receptor lo **retrasa** para enviarlo con la respuesta (capítulo 14).

## Los estados de una conexión

El RFC 9293 describe TCP como una máquina de estados. El camino habitual, con el cliente cerrando primero:

```text
      cliente                                     servidor
                                                  LISTEN
connect()  SYN_SENT    ------- SYN ------->       SYN_RECV
           ESTABLISHED <---- SYN+ACK ------
                       ------- ACK ------->       ESTABLISHED
                ...  datos en los dos sentidos  ...
close()    FIN_WAIT_1  ------- FIN ------->       CLOSE_WAIT
           FIN_WAIT_2  <------ ACK --------    (la app aún no
                                                 ha cerrado)
                       <------ FIN --------  close()  LAST_ACK
           TIME_WAIT   ------- ACK ------->       CLOSED
   (espera 2×MSL)
           CLOSED
```

Desde fuera ves los estados con `ss -tan`; desde dentro del programa, con la opción `TCP_INFO` de Linux (`man 7 tcp`), cuyo primer byte es el estado (los números son los de `include/net/tcp_states.h` del kernel):

```python
ESTADOS = {1: "ESTABLISHED", 2: "SYN_SENT", 3: "SYN_RECV", 4: "FIN_WAIT1",
           5: "FIN_WAIT2", 6: "TIME_WAIT", 7: "CLOSE", 8: "CLOSE_WAIT",
           9: "LAST_ACK", 10: "LISTEN", 11: "CLOSING"}

def estado(s):
    return ESTADOS[s.getsockopt(socket.IPPROTO_TCP, socket.TCP_INFO, 1)[0]]

servidor = socket.create_server(("127.0.0.1", 0))
cliente = socket.create_connection(servidor.getsockname(), timeout=2)
conexion, _ = servidor.accept()
print(estado(servidor), estado(cliente), estado(conexion))  # => LISTEN ESTABLISHED ESTABLISHED
```

Y `ss -tan` en un namespace con una conexión establecida, otra a medio cerrar y otra recién cerrada:

```text
State      Recv-Q Send-Q Local Address:Port  Peer Address:Port
LISTEN     0      128        127.0.0.1:8000       0.0.0.0:*
CLOSE-WAIT 1      0          127.0.0.1:8000     127.0.0.1:42292
ESTAB      0      0          127.0.0.1:42278    127.0.0.1:8000
FIN-WAIT-2 0      0          127.0.0.1:42292    127.0.0.1:8000
TIME-WAIT  0      0          127.0.0.1:42302    127.0.0.1:8000
ESTAB      0      0          127.0.0.1:8000     127.0.0.1:42278
```

Cada conexión sale dos veces, una por extremo. En la 42292, el cliente cerró y el servidor no: uno espera en `FIN-WAIT-2` y el otro se ha quedado en `CLOSE-WAIT`. En la 42302 cerraron los dos, y solo queda el `TIME-WAIT` del que cerró primero.

## El cierre: FIN, medio cierre y CLOSE_WAIT

Un FIN dice «no enviaré más», no «no quiero recibir más». Con `shutdown(SHUT_WR)` envías el FIN y sigues leyendo: es el **medio cierre**, para decir «ya está toda mi petición» cuando el protocolo no tiene otra forma de marcarlo:

```python
cliente.sendall(b"esta es toda mi peticion")
cliente.shutdown(socket.SHUT_WR)                  # envía FIN, pero sigue leyendo
time.sleep(0.05)
print(estado(cliente), estado(conexion))  # => FIN_WAIT2 CLOSE_WAIT
print(conexion.recv(100))  # => b'esta es toda mi peticion'
print(conexion.recv(100))  # => b''
conexion.sendall(b"respuesta tras el medio cierre")
print(cliente.recv(100))  # => b'respuesta tras el medio cierre'
conexion.close()
cliente.close()
servidor.close()
```

`recv` devuelve `b""` al llegar el FIN: es el **fin de fichero**, como en una tubería (*Sistemas operativos*, capítulo 16).

`CLOSE_WAIT` es el estado de un socket que **ha recibido el FIN del otro lado y tu programa no ha cerrado**. El kernel no sale de ahí solo, así que muchos `CLOSE_WAIT` en `ss` casi siempre significan que **tu programa pierde sockets**. Los casos típicos:

- Un servidor que, al recibir `b""`, sale del bucle sin `close` (sin `with`).
- Un *pool* de conexiones (HTTP, base de datos) cuyas conexiones ociosas cerró el servidor: esperan en `CLOSE_WAIT` hasta que alguien las usa y recibe un error. Por eso los *pools* las comprueban antes de usarlas (`pool_pre_ping` en SQLAlchemy) o las reciclan antes de que el servidor las cierre.

## TIME_WAIT

El extremo que cierra **primero** no pasa a `CLOSED` al recibir el último FIN, sino a `TIME_WAIT`, durante 2×MSL (*maximum segment lifetime*), por dos motivos (RFC 9293, sección 3.6): poder reenviar el último ACK si se pierde (el otro lado repetirá su FIN), y que los segmentos retrasados de esta conexión mueran antes de que otra con la misma tupla pueda recibirlos.

El RFC sugiere una MSL de 2 minutos; **Linux usa 60 s fijos** de `TIME_WAIT` (`TCP_TIMEWAIT_LEN` en el kernel; no se configura). Ojo: `net.ipv4.tcp_fin_timeout`, a pesar del nombre, no lo controla: es la espera en `FIN_WAIT_2` de un socket que la aplicación ya cerró.

¿Es un problema? Casi nunca: no tiene descriptor ni *buffers*, y en un **servidor** no impide aceptar conexiones nuevas, que tienen otra tupla. Solo molesta a un **cliente** que abre muchísimas conexiones cortas **al mismo destino**: cada una retiene un puerto efímero 60 s, y con 28.232 puertos (capítulo 12) salen unas 470 conexiones por segundo antes de agotarlos (`EADDRNOTAVAIL`, capítulo 16). La solución es **reutilizar conexiones**. Linux también puede reaprovechar un `TIME_WAIT` para una conexión saliente si las marcas de tiempo lo hacen seguro (`net.ipv4.tcp_tw_reuse`, por defecto 2: solo en loopback).

## RST: cerrar de golpe

Un segmento con **RST** aborta la conexión al momento, sin confirmación ni espera. El kernel lo envía cuando llega un SYN a un puerto donde **nadie escucha** (el cliente recibe `ECONNREFUSED`), cuando llega un segmento de una conexión que **no existe** (el otro lado se reinició) y cuando la aplicación cierra con **datos sin leer** en la cola o con `SO_LINGER` a 0 segundos.

```python
# 1. Puerto sin nadie escuchando: un socket con bind pero sin listen
with socket.socket() as reservado:
    reservado.bind(("127.0.0.1", 0))
    try:
        socket.create_connection(reservado.getsockname(), timeout=2)
    except ConnectionRefusedError as e:
        print("refused:", e.errno == errno.ECONNREFUSED)  # => refused: True

# 2. El servidor responde y cierra sin leer lo que le enviaron
servidor = socket.create_server(("127.0.0.1", 0))
cliente = socket.create_connection(servidor.getsockname(), timeout=2)
conexion, _ = servidor.accept()
cliente.sendall(b"POST /subir HTTP/1.1\r\n...")          # el servidor no lo lee
conexion.sendall(b"HTTP/1.1 413 Content Too Large\r\n\r\n")
conexion.close()                                      # datos sin leer -> RST
time.sleep(0.05)
print(cliente.recv(100))  # => b'HTTP/1.1 413 Content Too Large\r\n\r\n'
try:
    cliente.recv(100)
except ConnectionResetError as e:
    print("reset:", e.errno == errno.ECONNRESET)  # => reset: True
cliente.close()
servidor.close()
```

En el segundo caso, la captura muestra `Flags [R.]` donde antes iba `[F.]`. El cliente aún lee la respuesta, que ya estaba en su cola, pero la siguiente lectura da `ECONNRESET` («Connection reset by peer»). Es un fallo real: un servidor que rechaza una subida demasiado grande sin vaciar el cuerpo puede hacer que el cliente vea un error de conexión en vez del 413.

### `Connection refused` frente a un timeout

Un RST es una **buena** noticia para diagnosticar: la máquina existe, la red llega y no hay nadie en ese puerto (capítulo 3). Lo malo es el **silencio** (un cortafuegos que descarta, una máquina apagada): el SYN no recibe respuesta y el kernel lo **reintenta**. En un namespace con una regla de `nftables` que descarta lo que llega al puerto 8000, `drop.py` intenta conectar sin timeout y muestra el error y el tiempo:

```bash
unshare -rn sh -c 'ip link set lo up
  nft add table inet f
  nft add chain inet f entrada "{ type filter hook input priority 0; }"
  nft add rule inet f entrada tcp dport 8000 drop
  tcpdump -i lo -nn -ttttt tcp > syns.txt & sleep 0.5; python3 drop.py; kill %1'
```

```text
 00:00:00.000000 IP 127.0.0.1.59122 > 127.0.0.1.8000: Flags [S], seq 2696035246, …
 00:00:01.053640 … [S] …
 00:00:02.077645 … [S] …
 …
 00:00:05.149640 … [S] …
 00:00:07.197662 … [S] …
 00:00:11.229644 … [S] …
 00:00:19.293667 … [S] …
 00:00:35.677643 … [S] …
 00:01:07.933648 … [S] …
TimeoutError 136.0 s
```

Once SYN idénticos (recortados) y **136 segundos** hasta `ETIMEDOUT`. El presupuesto lo marca `net.ipv4.tcp_syn_retries` (6: unos 127 s si cada espera dobla la anterior), pero los kernels recientes hacen lineales las primeras esperas (`tcp_syn_linear_timeouts`, documentado en `ip-sysctl`), y caben más intentos. Windows y macOS usan otros números, pero la lección es la misma: **sin timeout propio, un `connect` a una máquina que no responde bloquea tu programa minutos** (capítulo 16), y «refused» en 1 ms y «timeout» a los 30 s apuntan a problemas muy distintos (capítulo 25).

## La cola de `listen`

¿Qué pasa con una conexión que llega cuando tu servidor no llama a `accept`? El saludo **lo hace el kernel, no tu programa**. Linux tiene dos colas por socket que escucha (`man 2 listen`): la **cola SYN**, con las conexiones a medio abrir (`SYN_RECV`; `net.ipv4.tcp_max_syn_backlog`, 2.048 aquí), y la **cola de aceptación**, con las completas que esperan a `accept`, de tamaño el `backlog` de `listen` limitado por `net.core.somaxconn` (4.096 aquí).

```python
servidor = socket.create_server(("127.0.0.1", 0), backlog=2)
clientes = [socket.create_connection(servidor.getsockname(), timeout=2) for _ in range(3)]
print([estado(c) for c in clientes])  # => ['ESTABLISHED', 'ESTABLISHED', 'ESTABLISHED']
for c in clientes:
    c.close()
servidor.close()
```

Nadie ha llamado a `accept`, y los tres clientes están conectados. Con cinco, en un namespace:

```text
State    Recv-Q Send-Q Local Address:Port  Peer Address:Port
LISTEN   3      2          127.0.0.1:8000       0.0.0.0:*
ESTAB    0      0          127.0.0.1:42318    127.0.0.1:8000
ESTAB    0      0          127.0.0.1:42328    127.0.0.1:8000
ESTAB    0      0          127.0.0.1:42340    127.0.0.1:8000
SYN-SENT 0      1          127.0.0.1:42342    127.0.0.1:8000
SYN-SENT 0      1          127.0.0.1:42346    127.0.0.1:8000
…
```

En una línea `LISTEN`, `Recv-Q` son las conexiones en la cola de aceptación y `Send-Q`, el *backlog*. Caben 3 (Linux admite *backlog* + 1); los otros dos clientes siguen en `SYN-SENT`: el kernel **ignora** sus SYN y ellos los reintentan con las esperas de antes. Para el cliente, un servidor saturado parece inalcanzable. Si en producción ves `Recv-Q` cerca de `Send-Q` en el socket de escucha, el servidor no acepta al ritmo que llegan las conexiones. (El `listen()` de Python sin argumento usa 128; uvicorn, 2.048 por defecto.)

La cola SYN tiene su ataque, el ***SYN flood***: miles de SYN con orígenes falsos que nunca completan el saludo. Linux se defiende con ***SYN cookies*** (`net.ipv4.tcp_syncookies = 1`, solo cuando la cola se desborda): no guarda nada y codifica lo imprescindible (MSS y un *hash* secreto de la tupla) en **su propio ISN**; si llega un ACK válido, reconstruye la conexión con el número confirmado.

## `Address already in use` y `SO_REUSEADDR`

Reinicias tu servidor y falla con `OSError: [Errno 98] Address already in use`, aunque el proceso anterior ya terminó. Suele ser `TIME_WAIT`: el servidor viejo cerró primero algunas conexiones, que siguen ocupando su puerto 60 s, y `bind` no permite enlazar un puerto en uso por **ningún** socket.

La opción **`SO_REUSEADDR`** relaja eso: permite el `bind` si los sockets que ocupan el puerto están en `TIME_WAIT` (nunca si hay otro en `LISTEN`: para repartir un puerto entre varios procesos que escuchan está `SO_REUSEPORT`). En Linux, **tienen que haberla activado los dos**, el socket viejo y el nuevo:

```python
def reinicia(reutilizar):
    viejo = socket.socket()
    viejo.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, reutilizar)
    viejo.bind(("127.0.0.1", 0))
    viejo.listen()
    direccion = viejo.getsockname()
    cliente = socket.create_connection(direccion, timeout=2)
    conexion, _ = viejo.accept()
    conexion.close()                  # el servidor cierra primero: TIME_WAIT
    time.sleep(0.05)
    cliente.close()
    viejo.close()
    time.sleep(0.05)
    nuevo = socket.socket()
    nuevo.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, reutilizar)
    try:
        nuevo.bind(direccion)
        nuevo.listen()
        return "arranca"
    except OSError as e:
        return errno.errorcode[e.errno]
    finally:
        nuevo.close()

print(reinicia(0), reinicia(1))  # => EADDRINUSE arranca
```

Por eso todos los servidores la activan al arrancar: `socket.create_server` de Python (en Unix), `socketserver`, uvicorn y nginx. Si escribes uno a mano con `socket.socket()`, añádela antes de `bind`. (En Windows significa otra cosa, más peligrosa.) Si el error dura más de un minuto, no es `TIME_WAIT`: hay otro proceso escuchando, y `ss -tlnp 'sport = :8000'` te dice cuál.

## Resumen

- TCP (RFC 9293) da un **flujo de bytes** fiable, ordenado y bidireccional, con control de flujo y de congestión.
- La **cabecera** (20–60 bytes) lleva puertos, **secuencia** (de bytes), **confirmación**, *flags*, **ventana**, checksum y opciones (MSS, SACK, marcas de tiempo, escala de ventana).
- El **saludo de tres pasos** sincroniza los números de secuencia y cuesta 1 RTT. Los **ISN aleatorios** evitan confundir segmentos viejos y dificultan la suplantación.
- `CLOSE_WAIT` acumulados = tu programa no cierra sockets. `TIME_WAIT` (60 s en Linux) lo tiene quien cierra primero y casi nunca es un problema.
- **FIN** cierra un sentido (`shutdown(SHUT_WR)`; `recv` devuelve `b""`). **RST** aborta: puerto cerrado (`ECONNREFUSED`), datos sin leer al cerrar (`ECONNRESET`).
- Sin respuesta, Linux reintenta el SYN más de dos minutos: usa siempre un timeout de conexión.
- El kernel completa el saludo sin tu programa: **cola SYN** y **cola de aceptación** (*backlog*). Si se llena, los SYN se ignoran. Las **SYN cookies** resisten el *SYN flood*.
- `Address already in use` al reiniciar: `TIME_WAIT`. **`SO_REUSEADDR`** en los dos sockets lo evita.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. En el saludo, ¿por qué el servidor confirma <code>ISN + 1</code> si el SYN no lleva datos? ¿Qué pasaría si SYN y FIN no consumieran número de secuencia?</summary>

Porque el SYN **ocupa** un número de secuencia, como un byte: confirmar `ISN + 1` es «he recibido tu SYN, espero tu primer byte de datos».

Si SYN y FIN no ocuparan número, no habría forma inequívoca de confirmarlos: un ACK con el mismo número de antes no distinguiría «recibí tu FIN» de un ACK repetido de datos anteriores. Al ocupar una posición en el flujo, se confirman y se retransmiten con el mismo mecanismo que los datos (capítulo 14): si el FIN se pierde, no llega su ACK y se reenvía.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe una función que cuente, a partir de <code>/proc/net/tcp</code>, cuántos sockets IPv4 hay en cada estado, y úsala para ver un <code>CLOSE_WAIT</code> provocado por ti.</summary>

La cuarta columna de cada línea es el estado, en hexadecimal, con los mismos números que `TCP_INFO`:

```python
from collections import Counter

def estados_tcp():
    with open("/proc/net/tcp") as f:
        next(f)                                    # cabecera
        return Counter(ESTADOS.get(int(linea.split()[3], 16)) for linea in f)

servidor = socket.create_server(("127.0.0.1", 0))
cliente = socket.create_connection(servidor.getsockname(), timeout=2)
conexion, _ = servidor.accept()
antes = estados_tcp()["CLOSE_WAIT"]
cliente.close()                       # el cliente cierra; el servidor «se olvida»
time.sleep(0.05)
print(estados_tcp()["CLOSE_WAIT"] - antes >= 1)  # => True
conexion.close()
servidor.close()
```

El `>=` es porque el fichero incluye los sockets de otros programas. En producción, `ss -tanp state close-wait` da la lista con el proceso: si crece y no baja, busca el `return` o la excepción que se salta el `close`.
</details>

<details class="ej" markdown="1">
<summary>3. Un servicio en FastAPI llama a otro servicio interno por HTTP. Tras cada despliegue del servicio interno, durante un rato aparecen errores <code>ConnectionResetError</code> y «Server disconnected» que se arreglan solos. ¿Qué pasa?</summary>

El cliente HTTP guarda un *pool* de conexiones abiertas (*keep-alive*). Al desplegar, los procesos viejos del servicio interno se paran: sus conexiones se cierran con FIN (y quedan en `CLOSE_WAIT` en el *pool* sin que el cliente lo note) o desaparecen sin más, y el siguiente segmento recibe un RST porque el proceso nuevo no las conoce. Cuando el cliente reutiliza una de ellas, lee un fin de fichero («Server disconnected») o recibe `ECONNRESET`. Según el *pool* las descarta y abre otras, el problema desaparece.

Soluciones: **reintentar** una vez las peticiones idempotentes que fallan al reutilizar una conexión; que el cliente cierre las ociosas **antes** que el servidor (un *keep-alive timeout* menor); y que el servidor se pare de forma ordenada (*FastAPI por dentro*, capítulo 26).
</details>
