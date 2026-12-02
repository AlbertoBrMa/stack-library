# UDP y puertos

IP lleva un paquete de una máquina a otra (capítulos 5 a 10), pero tu servidor no es una máquina: es un proceso, uno de los cientos que corren en ella. Cuando llega un paquete a `192.168.0.206`, ¿es para uvicorn, para PostgreSQL o para el navegador? IP no lo sabe. Esa es la primera tarea de la **capa de transporte**: llevar los datos de un *proceso* a otro.

El transporte más sencillo es **UDP**, que hace eso y casi nada más: ocho bytes de cabecera, sin conexión, sin garantías. Es justo lo que quieren DNS, los juegos, las llamadas de voz y, sorprendentemente, HTTP/3. Verás qué son los puertos, cómo es un datagrama UDP por dentro (con su checksum calculado a mano), qué garantiza UDP y por qué un servidor UDP que no lee a tiempo pierde datos sin que nadie se entere.

## De la máquina al proceso: los puertos

La solución es un número de 16 bits en la cabecera de transporte: el **puerto**. Cada socket se asocia (`bind`, capítulo 3) a una IP y un puerto; cuando llega un paquete, el kernel mira el protocolo (el campo de la cabecera IP: 6 para TCP, 17 para UDP; capítulo 5) y el puerto de destino, y lo deja en la cola del socket que corresponda. Eso es **demultiplexar**; que muchos sockets compartan la misma IP al enviar es **multiplexar**.

Cada paquete lleva **dos** puertos: el de destino (a qué proceso va) y el de origen (a quién responder; el servidor solo tiene que darle la vuelta a la pareja). TCP y UDP tienen espacios de puertos **separados**: el 53/UDP y el 53/TCP son sockets distintos, aunque DNS use ambos. Y mientras que una conexión TCP se identifica por la tupla de cinco elementos (capítulo 3), un socket UDP enlazado a `0.0.0.0:53` recibe datagramas de cualquier origen, y es el programa el que decide qué hacer con cada uno.

## Puertos bien conocidos, registrados y efímeros

La **IANA** (la misma organización que reparte direcciones, capítulo 5) divide los 65.536 puertos en tres rangos (RFC 6335):

| Rango | Nombre | Para qué |
|---|---|---|
| 0–1023 | bien conocidos (*system ports*) | servicios clásicos: 22 SSH, 53 DNS, 80 HTTP, 443 HTTPS |
| 1024–49151 | registrados (*user ports*) | servicios con número asignado: 5432 PostgreSQL, 6379 Redis |
| 49152–65535 | dinámicos o efímeros | los que el sistema da a los clientes |

El registro es una **convención**: nada impide poner SSH en el 2222. Linux guarda los nombres en `/etc/services`.

Cuando un cliente no hace `bind`, el kernel le da un **puerto efímero** al enviar o conectar. Linux no usa el rango de la IANA, sino `net.ipv4.ip_local_port_range` (`man 7 ip`): en mi máquina, y por defecto, del 32768 al 60999, unos 28.000 puertos (Windows y macOS usan el de la IANA). Elige uno al azar, por seguridad: un puerto predecible facilita colar respuestas falsas (lo verás con DNS en el capítulo 18).

```python
import errno
import socket

with open("/proc/sys/net/ipv4/ip_local_port_range") as f:
    minimo, maximo = map(int, f.read().split())

with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
    print(s.getsockname())  # => ('0.0.0.0', 0)
    s.sendto(b"x", ("127.0.0.1", 9))   # el 9 es «discard»; si nadie escucha, se pierde
    puerto = s.getsockname()[1]
print(minimo <= puerto <= maximo)  # => True
```

### Por qué los puertos bajos piden privilegios

En Linux, enlazar un puerto menor que 1024 exige ser root o tener la *capability* `CAP_NET_BIND_SERVICE` (*Sistemas operativos*, capítulo 22); si no, `bind` falla con `PermissionError` (`EACCES`). Venía de las máquinas multiusuario (un puerto bajo garantizaba que el servicio lo había arrancado el administrador); hoy esa garantía vale poco, y desde Linux 4.11 el límite es configurable con `net.ipv4.ip_unprivileged_port_start` (1024 por defecto). Docker lo pone a 0 dentro de los contenedores: por eso nginx escucha en el 80 en un contenedor sin ser root. Comprobado con Docker 29:

```bash
docker run --rm node:24-alpine cat /proc/sys/net/ipv4/ip_unprivileged_port_start
```

```text
0
```

En el anfitrión, lo habitual es dar al proceso solo esa *capability* (`AmbientCapabilities=` en systemd) o poner delante un proxy (capítulo 24).

## La cabecera UDP

UDP se define en el RFC 768, de 1980, que ocupa tres páginas. La cabecera tiene cuatro campos de 16 bits:

```text
 0                   1                   2                   3
 0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6 7 8 9 0 1
+-------------------------------+-------------------------------+
|        Puerto de origen       |       Puerto de destino       |
+-------------------------------+-------------------------------+
|            Longitud           |           Checksum            |
+-------------------------------+-------------------------------+
|                     datos (carga útil) ...                    |
+---------------------------------------------------------------+
```

La **longitud** cuenta cabecera más datos (mínimo 8). El **checksum** es el de internet (complemento a uno, RFC 1071, capítulo 4), calculado sobre el datagrama y una **pseudocabecera**: IP de origen y de destino, un byte a cero, el protocolo (17) y la longitud UDP. Así, un datagrama que llegara a la máquina equivocada por un error en la cabecera IP fallaría el checksum, aunque UDP no lleve las direcciones.

Este es un datagrama real con la carga `hola`, de `127.0.0.1:40000` a `127.0.0.1:9999`, capturado con `tcpdump -X` (verás la captura enseguida). Lo parseo y calculo el checksum que debería llevar:

```python
import struct

def suma_internet(datos):
    if len(datos) % 2:
        datos += b"\x00"
    total = sum(struct.unpack(f"!{len(datos) // 2}H", datos))
    while total >> 16:                             # «end-around carry»
        total = (total & 0xFFFF) + (total >> 16)
    return total

def checksum_udp(ip_origen, ip_destino, segmento):
    pseudo = socket.inet_aton(ip_origen) + socket.inet_aton(ip_destino)
    pseudo += struct.pack("!BBH", 0, 17, len(segmento))
    suma = ~suma_internet(pseudo + segmento) & 0xFFFF
    return suma or 0xFFFF            # 0 significa «sin checksum»: se envía 0xFFFF

paquete = bytes.fromhex(
    "45000020590f40004011e3bb7f0000017f000001"   # cabecera IPv4 (20 bytes)
    "9c40270f000cfe1f686f6c61"                   # cabecera UDP (8) + b"hola"
)
udp = paquete[20:]
origen, destino, longitud, en_el_paquete = struct.unpack("!HHHH", udp[:8])
print(origen, destino, longitud, udp[8:])  # => 40000 9999 12 b'hola'
sin_checksum = udp[:6] + b"\x00\x00" + udp[8:]
print(hex(checksum_udp("127.0.0.1", "127.0.0.1", sin_checksum)))  # => 0x69b3
print(hex(en_el_paquete))  # => 0xfe1f
```

El checksum correcto es `0x69b3`, pero el paquete lleva `0xfe1f`. ¿Está roto? Mira la suma de la pseudocabecera sola:

```python
pseudo = socket.inet_aton("127.0.0.1") * 2 + struct.pack("!BBH", 0, 17, 12)
print(hex(suma_internet(pseudo)))  # => 0xfe1f
```

Es la **descarga del checksum** (*checksum offload*): la tarjeta de red calcula el checksum en hardware, así que el kernel deja en el campo la suma de la pseudocabecera y la tarjeta completa el resto. `tcpdump` captura *antes* de la tarjeta, y en `lo` nadie lo completa (el paquete no sale de la memoria). Por eso `tcpdump -vv` se queja de checksums «malos» en tu propia máquina: no es un error. El receptor comprueba sumando todo, checksum incluido: si sale `0xFFFF` (cero en complemento a uno), está bien.

En IPv4, el checksum de UDP es **opcional** (un 0 significa «no calculado»); en IPv6 es obligatorio (RFC 8200), porque IPv6 quitó el de su propia cabecera (capítulo 9).

## Datagramas: lo que UDP garantiza y lo que no

UDP ofrece **datagramas**: cada `sendto` produce un mensaje independiente que llega entero o no llega. Eso implica:

- **Se conservan los límites**: dos `sendto` de 4 bytes son dos `recvfrom` de 4 bytes, nunca uno de 8 (al revés que TCP, capítulo 16).
- **Sin conexión**: el primer paquete ya lleva datos (una consulta DNS cuesta un solo viaje de ida y vuelta).
- **Sin entrega, orden ni unicidad garantizados**: un datagrama puede perderse, duplicarse o adelantar a otro, y nadie avisa.
- **Sin control de flujo ni de congestión**: UDP envía tan rápido como le pidas, aunque el receptor o la red no puedan con ello.

Un servidor de eco UDP en localhost no tiene `listen` ni `accept`: un solo socket atiende a todos los clientes, y `recvfrom` devuelve, con los datos, de dónde vienen:

```python
import threading

def servidor_eco(sock):
    while True:
        datos, origen = sock.recvfrom(2048)
        if datos == b"FIN":
            return
        sock.sendto(datos.upper(), origen)

servidor = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
servidor.bind(("127.0.0.1", 0))
direccion = servidor.getsockname()
hilo = threading.Thread(target=servidor_eco, args=(servidor,))
hilo.start()

with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as cliente:
    cliente.settimeout(2)
    cliente.sendto(b"hola", direccion)
    cliente.sendto(b"mundo", direccion)
    print(cliente.recvfrom(2048)[0])  # => b'HOLA'
    print(cliente.recvfrom(2048)[0])  # => b'MUNDO'
    cliente.sendto(b"FIN", direccion)
hilo.join(timeout=2)
servidor.close()
```

En una red real, ninguna respuesta tiene garantizado llegar: sin el timeout, una respuesta perdida dejaría al cliente bloqueado para siempre.

Para capturarlo uso un namespace de red (el truco de *Sistemas operativos*, capítulo 23: `unshare -rn` te hace root dentro de una red vacía, solo con `lo`, y ahí `tcpdump` funciona sin privilegios en el anfitrión). `eco.py` es el mismo eco con puertos fijos, 40000 y 9999, para que la salida se lea mejor:

```bash
unshare -rn sh -c 'ip link set lo up; tcpdump -i lo -nn -vv -X -c 2 udp & sleep 0.5; python3 eco.py; wait'
```

```text
IP (tos 0x0, ttl 64, id 22799, offset 0, flags [DF], proto UDP (17), length 32)
    127.0.0.1.40000 > 127.0.0.1.9999: [bad udp cksum 0xfe1f -> 0x69b3!] UDP, length 4
	0x0000:  4500 0020 590f 4000 4011 e3bb 7f00 0001  E...Y.@.@.......
	0x0010:  7f00 0001 9c40 270f 000c fe1f 686f 6c61  .....@'.....hola
IP (tos 0x0, ttl 64, id 22800, offset 0, flags [DF], proto UDP (17), length 32)
    127.0.0.1.9999 > 127.0.0.1.40000: [bad udp cksum 0xfe1f -> 0xa9f3!] UDP, length 4
	0x0000:  4500 0020 5910 4000 4011 e3ba 7f00 0001  E...Y.@.@.......
	0x0010:  7f00 0001 270f 9c40 000c fe1f 484f 4c41  ....'..@....HOLA
```

(Sin las marcas de tiempo.) Son los bytes que parseaste arriba, con el «bad udp cksum» de la descarga. Y nada más: ni saludo, ni confirmación, ni despedida.

Como cada datagrama es una unidad, si lo lees con un *buffer* más pequeño que él, el resto **se descarta** (no queda para la siguiente lectura, como en TCP); `recvmsg` lo avisa con el *flag* `MSG_TRUNC`. Un servidor UDP debe leer con un *buffer* del tamaño máximo que pueda recibir.

## `connect` en UDP

Un socket UDP admite `connect`, aunque no haya conexión: no envía ningún paquete, solo le dice al kernel «este socket habla con esta dirección». Cambian tres cosas (`man 7 udp`):

1. Puedes usar `send` y `recv` sin indicar la dirección.
2. El kernel **filtra**: solo entrega datagramas que vengan de esa IP y puerto. Un cliente conectado ignora respuestas falsas enviadas desde otro sitio.
3. Recibes los **errores ICMP**. Si envías a un puerto donde nadie escucha, el destino responde con un ICMP «puerto inalcanzable» (capítulo 7). Un socket sin conectar lo ignora, porque el kernel no sabría a qué envío corresponde; uno conectado lo convierte en `ECONNREFUSED` en la siguiente operación.

```python
with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as tmp:   # un puerto que
    tmp.bind(("127.0.0.1", 0))                                  # queda cerrado
    cerrado = tmp.getsockname()

with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
    s.settimeout(0.3)
    s.sendto(b"hay alguien?", cerrado)
    try:
        s.recvfrom(100)
    except TimeoutError:
        print("sin conectar: silencio")  # => sin conectar: silencio

with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
    s.settimeout(0.3)
    s.connect(cerrado)
    s.send(b"hay alguien?")
    try:
        s.recv(100)
    except ConnectionRefusedError as e:
        print("conectado:", e.errno == errno.ECONNREFUSED)  # => conectado: True
```

En una captura en un namespace (con los puertos fijos de antes) se ve el ICMP que lo provoca:

```text
IP 127.0.0.1.40000 > 127.0.0.1.9999: UDP, length 12
IP 127.0.0.1 > 127.0.0.1: ICMP 127.0.0.1 udp port 9999 unreachable, length 48
```

Que **no** llegue un ICMP no significa que alguien escuche: muchos cortafuegos descartan sin responder.

Los clientes DNS y QUIC conectan sus sockets por el filtrado (y porque `send` sin dirección ahorra buscar la ruta en cada envío). Se ve en `ss -uan`, que llama `ESTAB` a un socket UDP conectado:

```bash
ss -uan
```

```text
State  Recv-Q Send-Q        Local Address:Port   Peer Address:Port
UNCONN 0      0                127.0.0.54:53          0.0.0.0:*
UNCONN 0      0             127.0.0.53%lo:53          0.0.0.0:*
ESTAB  0      0      192.168.0.206%enp5s0:68      192.168.0.1:67
ESTAB  0      0             192.168.0.206:33230   192.168.0.1:53
ESTAB  0      0             192.168.0.206:51214  203.0.113.10:443
UNCONN 0      0               224.0.0.251:5353        0.0.0.0:*
UNCONN 0      0                   0.0.0.0:5355        0.0.0.0:*
ESTAB  0      0                 127.0.0.1:57366    127.0.0.53:53
…
```

Recortada, y con la IP remota anonimizada (`203.0.113.10`, de documentación). Ahí están systemd-resolved escuchando en `127.0.0.53:53` y preguntando al DNS del router, el cliente DHCP conectado al router (68 → 67, capítulo 6), mDNS y LLMNR (5353 y 5355), y una conexión **QUIC** del navegador al **443/UDP**: HTTP/3 (capítulo 20).

## Tamaño máximo y fragmentación

La longitud UDP tiene 16 bits, y la longitud total de IPv4 también, así que caben 65.535 − 20 (IP) − 8 (UDP) = **65.507 bytes** de datos:

```python
with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as rx, \
     socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as tx:
    rx.bind(("127.0.0.1", 0))
    rx.settimeout(2)
    tx.sendto(b"x" * 65507, rx.getsockname())
    print(len(rx.recv(70000)))  # => 65507
    try:
        tx.sendto(b"x" * 65508, rx.getsockname())
    except OSError as e:
        print(e.errno == errno.EMSGSIZE)  # => True
```

Que quepa no significa que sea buena idea. La red tiene una **MTU** (1.500 bytes en Ethernet, capítulo 2); un datagrama mayor se **fragmenta** en IP (capítulo 7), y si se pierde **un solo** fragmento, el receptor tira el datagrama entero. Con `lo` a MTU 1.500 en un namespace, 3.000 bytes salen en tres trozos (`frag.py` envía un datagrama de 3.000 bytes con los mismos puertos fijos):

```bash
unshare -rn sh -c 'ip link set lo up mtu 1500; tcpdump -i lo -nn -v -c 3 & sleep 0.5; python3 frag.py; wait'
```

```text
IP (tos 0x0, ttl 64, id 41853, offset 0, flags [+], proto UDP (17), length 1500)
    127.0.0.1.40000 > 127.0.0.1.9999: UDP, length 3000
IP (tos 0x0, ttl 64, id 41853, offset 1480, flags [+], proto UDP (17), length 1500)
    127.0.0.1 > 127.0.0.1: ip-proto-17
IP (tos 0x0, ttl 64, id 41853, offset 2960, flags [none], proto UDP (17), length 68)
    127.0.0.1 > 127.0.0.1: ip-proto-17
```

Comparten la identificación `41853`; `+` es «más fragmentos». Solo el primero lleva la cabecera UDP: los otros no tienen puertos, y los cortafuegos que filtran por puerto a menudo los descartan.

De ahí viene el límite de **512 bytes** de DNS: el RFC 1035 (1987) lo fija porque toda máquina IPv4 debe aceptar datagramas de al menos 576 bytes (RFC 791 y RFC 1122), y 576 menos la cabecera IP más larga (60) y la UDP (8) deja 508. Las respuestas más largas llegaban truncadas (bit `TC`) y el cliente repetía por TCP. Con DNSSEC e IPv6 se quedó corto, y **EDNS(0)** (RFC 6891) permite anunciar que se acepta más: es el `options edns0` del `/etc/resolv.conf` de mi máquina. El *DNS Flag Day* de 2020 recomendó **1.232 bytes**, que caben sin fragmentar en casi cualquier camino (1.280 de MTU mínima de IPv6 menos 48 de cabeceras; capítulo 18).

La regla práctica para un protocolo sobre UDP: mensajes de menos de ~1.200 bytes.

## *Broadcast* y *multicast*

Sin conexión, un datagrama puede ir a **muchos** receptores a la vez. Con ***broadcast*** va a todas las máquinas de la red local (`255.255.255.255` o el *broadcast* de la subred, capítulo 5; el socket necesita `SO_BROADCAST`): así pregunta DHCP antes de tener dirección (capítulo 6). Con ***multicast***, solo a las que se han unido a un **grupo** de `224.0.0.0/4` (`IP_ADD_MEMBERSHIP`), como mDNS en `224.0.0.251`. Los routers de internet no encaminan ninguno de los dos, así que en la práctica se quedan en la red local. IPv6 no tiene *broadcast*: lo sustituye con grupos *multicast* (capítulo 9).

## Quién usa UDP y por qué

Si UDP no garantiza nada, ¿por qué se usa? Porque a veces las garantías de TCP **estorban**:

| Uso | Por qué UDP |
|---|---|
| **DNS** (53) | una pregunta y una respuesta: una conexión TCP costaría un viaje extra; si se pierde, se repite |
| **DHCP** (67/68) | el cliente aún no tiene IP: necesita *broadcast* |
| **Voz, vídeo** (RTP), **juegos** | un dato que llega tarde no sirve: mejor perderlo que congelarlo todo esperando una retransmisión |
| **QUIC / HTTP/3** (443) | hace su propia fiabilidad y congestión **encima** de UDP, en el espacio de usuario (capítulo 20) |
| **WireGuard** | túnel: si dentro va TCP, ya retransmite él; dos fiabilidades apiladas se estorban |
| **Métricas** (statsd) | «dispara y olvida»: la aplicación nunca se bloquea porque el colector vaya lento |

QUIC no usa UDP porque quiera datagramas, sino porque es lo único, además de TCP, que atraviesa los cortafuegos y los NAT de internet (capítulo 8): un transporte con su propio número de protocolo IP sería bloqueado por medio internet.

## Cuando el receptor no da abasto

UDP no tiene control de flujo. Los datagramas que llegan esperan en la **cola de recepción** del socket (`SO_RCVBUF`, capítulo 3), y cuando está llena, el kernel **los tira** sin avisar: ni al emisor, para el que `sendto` funcionó, ni al receptor, que no los verá.

```python
def contador_udp(campo):
    with open("/proc/net/snmp") as f:
        cabecera, valores = [linea.split() for linea in f if linea.startswith("Udp:")]
    return int(valores[cabecera.index(campo)])

antes = contador_udp("RcvbufErrors")
with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as rx, \
     socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as tx:
    rx.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 16384)
    rx.bind(("127.0.0.1", 0))
    for _ in range(500):                          # nadie lee mientras tanto
        tx.sendto(b"x" * 1000, rx.getsockname())
    rx.setblocking(False)
    recibidos = 0
    try:
        while True:
            rx.recv(2048)
            recibidos += 1
    except BlockingIOError:
        pass
perdidos = 500 - recibidos
print(0 < recibidos < 500)  # => True
print(contador_udp("RcvbufErrors") - antes >= perdidos)  # => True
```

De 500 datagramas, el receptor encuentra unos pocos (14 en mi máquina); el resto se ha perdido **dentro de la misma máquina**. El contador `RcvbufErrors` de `/proc/net/snmp` (global para el namespace de red, de ahí el `>=`) es el sitio donde mirar cuando un servicio UDP «pierde» mensajes, y `ss -uamn` lo muestra por socket. Con la cola por defecto y 1.000 datagramas de 1.000 bytes, en un namespace:

```text
State  Recv-Q Send-Q Local Address:Port Peer Address:Port
UNCONN 211968 0          127.0.0.1:9999      0.0.0.0:*
	 skmem:(r211968,rb212992,t0,tb212992,f1024,w0,o0,bl0,d908)

Udp: InDatagrams NoPorts InErrors OutDatagrams RcvbufErrors SndbufErrors …
Udp: 0 0 908 1000 908 0 …
```

`rb212992` es el tamaño de la cola (`net.core.rmem_default`, 208 KiB) y `d908`, los descartados: solo cupieron 92. ¿Por qué tan pocos, si 92 × 1.000 son 92 KB? Porque la cola no cuenta datos, sino la memoria real de cada paquete en el kernel (el `sk_buff` y su *buffer*, capítulo 3): 211.968 / 92 = **2.304 bytes** por datagrama de 1.000.

La solución: agrandar la cola (`SO_RCVBUF`, limitado por `net.core.rmem_max`) y **leer deprisa**. Y si los datos importan, el protocolo de encima tiene que detectar pérdidas y pedir que se repitan: empezar a construir TCP, como harás en el capítulo 17.

## Resumen

- El transporte lleva datos de **proceso a proceso**: el **puerto** (16 bits) identifica el socket. TCP y UDP tienen espacios de puertos separados.
- IANA: **bien conocidos** 0–1023, **registrados** 1024–49151, **dinámicos** 49152–65535. Linux da los **efímeros**, al azar, de `ip_local_port_range` (32768–60999).
- Un puerto < 1024 pide root o `CAP_NET_BIND_SERVICE`, según `ip_unprivileged_port_start`, que Docker pone a 0.
- **UDP** (RFC 768): 8 bytes de cabecera. El checksum cubre una **pseudocabecera** con las IP; opcional en IPv4, obligatorio en IPv6. El «bad cksum» de `tcpdump` en tu máquina es la descarga del checksum.
- **Datagramas**: límites conservados; sin conexión, entrega, orden ni control de flujo.
- `connect` en UDP no envía nada: fija el destino, **filtra** el origen y convierte los ICMP en `ECONNREFUSED`.
- Máximo 65.507 bytes sobre IPv4, pero mejor menos de ~1.200 para no fragmentar. DNS tenía 512; EDNS(0) amplía (1.232 recomendado).
- Si el receptor no lee a tiempo, el kernel **tira** datagramas: `RcvbufErrors` en `/proc/net/snmp` y la `d` de `ss -uamn`.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un compañero dice: «UDP no tiene puerto de origen, porque no hay conexión a la que volver». ¿Qué está mal? ¿Para qué serviría ponerlo a 0, como permite el RFC 768?</summary>

La cabecera UDP lleva **siempre** los dos campos, y el de origen es justo lo que permite responder sin conexión: el servidor recibe con `recvfrom` el par (IP, puerto) de origen y contesta ahí. Así funciona el eco del capítulo y cualquier servidor DNS.

El RFC 768 dice que un puerto de origen 0 significa «no espero respuesta»: tendría sentido para avisos de un solo sentido. En la práctica no se usa: la API de sockets asigna siempre un puerto efímero al enviar, y muchos cortafuegos tratan el puerto 0 como sospechoso.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe <code>pedir(direccion, mensaje, intentos=3, timeout=0.2)</code>, que envía un datagrama y espera la respuesta, repitiendo si no llega. Pruébala contra un servidor que ignora las dos primeras peticiones.</summary>

```python
def pedir(direccion, mensaje, intentos=3, timeout=0.2):
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.connect(direccion)              # filtra respuestas de otros orígenes
        s.settimeout(timeout)
        for _ in range(intentos):
            s.send(mensaje)
            try:
                return s.recv(2048)
            except TimeoutError:
                continue
    raise TimeoutError(f"sin respuesta tras {intentos} intentos")

def servidor_remolon(sock, ignorar):
    for _ in range(ignorar):
        sock.recvfrom(2048)               # lee y no contesta
    datos, origen = sock.recvfrom(2048)
    sock.sendto(b"por fin: " + datos, origen)

srv = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
srv.bind(("127.0.0.1", 0))
srv.settimeout(3)
hilo = threading.Thread(target=servidor_remolon, args=(srv, 2))
hilo.start()
print(pedir(srv.getsockname(), b"hora?"))  # => b'por fin: hora?'
hilo.join(timeout=3)
srv.close()
```

Es lo que hace un cliente DNS (glibc espera 5 s por intento, capítulo 25). El reintento puede hacer que el servidor reciba la misma petición dos veces: aquí da igual, pero si la operación no es **idempotente** (cobrar, incrementar), el protocolo necesita un identificador de petición para reconocer duplicados.
</details>

<details class="ej" markdown="1">
<summary>3. Tu aplicación FastAPI envía métricas a un agente statsd por UDP en localhost. En las horas punta, las gráficas muestran menos peticiones de las que registra nginx, pero no hay ningún error en los logs. ¿Qué pasa y cómo lo confirmas?</summary>

Lo más probable es que el agente no lea lo bastante rápido en los picos: su cola se llena y el kernel **descarta** datagramas. Ni la aplicación (para ella, `sendto` funcionó) ni el agente (no ve lo que no llega) pueden registrar el error.

Para confirmarlo, mira `RcvbufErrors` en `/proc/net/snmp` antes y después de un pico, y `ss -uamn sport = :8125`: si `Recv-Q` va pegado a `rb` y la `d` crece, la cola está llena (si el agente corre en un contenedor, míralo dentro de su namespace de red). Soluciones: subir `SO_RCVBUF` del agente (y `net.core.rmem_max`), leer en un hilo dedicado o con varios sockets en el mismo puerto (`SO_REUSEPORT`) y agrupar varias métricas en cada datagrama. Es el precio de «disparar y olvidar»: la aplicación nunca se bloquea, a cambio de aceptar pérdidas que hay que saber medir.
</details>
