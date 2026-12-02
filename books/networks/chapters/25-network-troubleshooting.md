# Diagnosticar problemas de red

«No funciona» y «va lento» son los informes de error más habituales en cualquier cosa que use la red, y sin un método no sirven de nada. Entre tu código y el servidor hay un resolutor DNS, rutas, routers, quizá un NAT y un cortafuegos, dos handshakes, un proxy y la aplicación. Casi todos fallan de una forma reconocible: un `Connection refused` no se parece a un timeout, ni un DNS lento a una conexión lenta.

Este capítulo junta el libro en un **método por capas** y lo practica con casos reproducidos en localhost y en namespaces de red, con la salida real de mi máquina: la conexión rechazada frente a la que no contesta, el servidor que acepta y se calla, el agujero negro de PMTU, el DNS que tarda cinco segundos y la IPv6 rota.

## Un método por capas

La idea es la del capítulo 1: cada capa se apoya en la de abajo, así que se diagnostica **de abajo arriba** y se para en la primera que falla. Con una pregunta por capa:

| Pregunta | Herramienta | Si falla, verás |
|---|---|---|
| ¿Resuelve el nombre? | `dig`, `resolvectl query`, `getent ahosts` | `Could not resolve host`, NXDOMAIN, SERVFAIL, esperas de 5 s |
| ¿Hay ruta hasta la IP? | `ip route get`, `ping`, `mtr` | `Network is unreachable`, pérdidas en un salto |
| ¿Abre TCP? | `curl -v`, `ss -tan` | `Connection refused` (RST) o timeout (silencio) |
| ¿Pasa TLS? | `openssl s_client`, `curl -v` | errores de certificado, de nombre, de versión |
| ¿Responde la aplicación? | `curl -v`, registros | 4xx/5xx, 502/504 del proxy, silencio |
| ¿Cuánto tarda cada fase? | `curl -w`, `ss -ti`, `tcpdump` | qué fase se come el tiempo |

Dos consejos. **Reproduce desde la máquina o el contenedor que falla**, porque la red de tu portátil no es la del servidor. Y **cambia una sola cosa cada vez**: la IP en lugar del nombre (`curl --resolve api.test:443:203.0.113.10 https://api.test/`), `-4` o `-6`, `-k` para saltarte la verificación (solo para diagnosticar).

## Medir cada fase con curl

`curl -w` imprime variables al terminar, y cinco de ellas son tiempos **acumulados** desde el principio, cada uno al final de una fase:

```bash
F='dns:         %{time_namelookup}\ntcp:         %{time_connect}\ntls:         %{time_appconnect}\nprimer byte: %{time_starttransfer}\ntotal:       %{time_total}\n%{http_code} HTTP/%{http_version} %{remote_ip} %{size_download} bytes\n'
curl -so /dev/null -w "$F" https://es.wikipedia.org/wiki/Internet
```

```text
dns:         0.028027
tcp:         0.069426
tls:         0.121042
primer byte: 0.174852
total:       0.402266
200 HTTP/2 185.15.58.224 537148 bytes
```

Restando, cada fase: 28 ms de DNS; 41 ms de handshake TCP, que es **un RTT** (el `ping` a esa IP da 44 ms); 52 ms de TLS 1.3, otro RTT (capítulo 22); 54 ms hasta el primer byte, un RTT más lo que tardó el servidor en pensar (poco: la página venía de la caché de la CDN, capítulo 24); y 227 ms para bajar medio megabyte, donde manda el control de congestión (capítulo 15). Así, «va lento» se vuelve concreto: un `dns` de 5 s es un resolutor que no contesta; un primer byte alto con todo lo demás bajo, la aplicación o la base de datos.

`curl -v` lo cuenta en palabras (recortado):

```text
*   Trying 185.15.58.224:443...
* Host es.wikipedia.org:443 was resolved.
* IPv6: (none)
* IPv4: 185.15.58.224
* ALPN: curl offers h2,http/1.1
…
* SSL connection using TLSv1.3 / TLS_AES_128_GCM_SHA256 / x25519 / id-ecPublicKey
* ALPN: server accepted h2
* Server certificate:
*   subject: CN=*.wikipedia.org
*   expire date: Jan  2 18:34:50 2027 GMT
*   subjectAltName: "es.wikipedia.org" matches cert's "*.wikipedia.org"
* SSL certificate verified via OpenSSL.
* Established connection to es.wikipedia.org (185.15.58.224 port 443) from 192.168.0.206 port 51034
* using HTTP/2
> GET /wiki/Internet HTTP/2
```

Cada línea es una capa: qué devolvió el DNS (`IPv6: (none)`: no hay AAAA, capítulo 9), a qué IP conecta, el TLS negociado, el protocolo que eligió ALPN, el certificado con su caducidad y su nombre, y la petición.

## Las herramientas, capa a capa

**DNS.** `dig nombre` pregunta al resolutor del sistema (aquí `127.0.0.53`) y `dig @1.1.1.1 nombre`, a otro, para saber si el culpable es tu resolutor. `getent ahosts nombre` resuelve **como tu programa**, pasando por `/etc/hosts` y `nsswitch.conf` (capítulo 18): si `dig` funciona y `getent` no, el problema no es el DNS.

**Ruta.** `ip route get` pregunta al kernel qué haría con un paquete hacia esa IP: por qué interfaz, con qué origen y por qué puerta de enlace:

```bash
ip route get 185.15.58.224
```

```text
185.15.58.224 via 192.168.0.1 dev enp5s0 src 192.168.0.206 uid 1000
    cache
```

Es la respuesta rápida a «¿se está yendo por la VPN?». `ping` mide el RTT y la pérdida (sin root, gracias a los sockets ICMP, capítulo 7), y `mtr` combina `traceroute` y `ping` por cada salto. Esta es una salida real, con el nombre de mi equipo y los saltos de mi proveedor anonimizados:

```bash
mtr -rwnz -c 5 es.wikipedia.org
```

```text
HOST: equipo                       Loss%   Snt   Last   Avg  Best  Wrst StDev
  1. AS???         192.168.0.1      0.0%     5    0.4   0.5   0.4   0.6   0.1
  2. AS???         198.51.100.1     0.0%     5   12.2  13.8  11.4  18.5   2.8
  3. AS???         ???             100.0     5    0.0   0.0   0.0   0.0   0.0
  4. AS???         ???             100.0     5    0.0   0.0   0.0   0.0   0.0
  5. AS64500       198.51.100.53    0.0%     5   20.1  20.8  20.1  21.6   0.7
  6. AS64500       198.51.100.110   0.0%     5   20.5  22.4  19.3  25.6   2.7
  7. AS6453        80.231.137.28    0.0%     5   34.3  36.1  34.3  39.5   2.1
…
 10. AS6453        195.219.175.67  60.0%     5   35.9  36.0  35.9  36.1   0.1
 11. AS6453        80.231.165.24   80.0%     5   35.1  35.1  35.1  35.1   0.0
 12. AS14907       185.15.58.224    0.0%     5   44.3  45.2  44.1  46.3   1.0
```

Hay que leerlo con cuidado. Los saltos 3 y 4 con 100 % de pérdida y los 10 y 11 con 60 y 80 % **no** pierden tráfico: el destino final tiene un 0 %. Son routers que limitan los ICMP de «tiempo excedido» (capítulo 7). **Una pérdida solo es real si sigue en todos los saltos siguientes hasta el destino.**

**Sockets.** `ss -tanp` lista las conexiones TCP con su estado y su proceso, y `ss -ti` añade lo que sabe el kernel de cada una: RTT, ventana de congestión, retransmisiones (capítulos 14 y 15). Dos columnas resuelven muchos casos: **Recv-Q** en una conexión establecida son bytes que han llegado y **tu programa no ha leído**; **Send-Q**, bytes enviados que el otro lado aún no ha confirmado.

**TLS.** `openssl s_client -connect host:443 -servername host` hace el handshake y enseña la cadena de certificados verificada eslabón a eslabón (capítulo 22).

**Llamadas al sistema.** Cuando un programa da un error confuso, `strace -e trace=network` (*Sistemas operativos*, capítulo 2) enseña qué pidió al kernel y qué le contestó. Así se ve un `curl` contra un puerto cerrado:

```bash
strace -f -e trace=network curl -sS http://127.0.0.1:1/
```

```text
socket(AF_INET, SOCK_STREAM|SOCK_CLOEXEC|SOCK_NONBLOCK, IPPROTO_TCP) = 5
…
connect(5, {sa_family=AF_INET, sin_port=htons(1), sin_addr=inet_addr("127.0.0.1")}, 16) = -1 EINPROGRESS (Operación en curso)
…
getsockopt(5, SOL_SOCKET, SO_ERROR, [ECONNREFUSED], [4]) = 0
curl: (7) Failed to connect to 127.0.0.1:1 after 0 ms: Could not connect to server
```

El socket es no bloqueante (*Sistemas operativos*, capítulo 20): `connect` vuelve con `EINPROGRESS` y el resultado se lee después con `SO_ERROR`: `ECONNREFUSED`.

**Paquetes.** `tcpdump` es el recurso definitivo: lo que no aparece en la captura no se envió. Sin root no puede capturar en la red del anfitrión, así que los casos con capturas o cortafuegos de este capítulo se montan en un **namespace de red** con `unshare -rn` (*Sistemas operativos*, capítulo 23, y capítulo 23 de este libro), donde soy root de una red vacía.

## Rechazada frente a timeout

Son los dos fallos de conexión más comunes y significan cosas muy distintas:

- **`Connection refused`** (`ECONNREFUSED`): llegaste a la máquina, y su kernel contestó al SYN con un **RST** porque nadie escuchaba en ese puerto (capítulo 13). Es instantáneo. Causas: el servicio está caído, escucha en otro puerto, o escucha en `127.0.0.1` y tú llegas por otra interfaz (el clásico de Docker, capítulo 3).
- **Timeout** (`ETIMEDOUT`): el SYN se fue y **nadie contestó nada**. Algo tiró el paquete por el camino: un cortafuegos con `drop`, un grupo de seguridad de la nube, una ruta que no vuelve, una máquina apagada. Tarda lo que diga el timeout.

En un namespace, con un servidor en el puerto 8000 y una regla de nftables que **tira** los paquetes que van a él:

```bash
unshare -rn sh -c '…'     # lo, http.server en 8000 y esta regla de nftables:
nft add rule inet filtro entrada tcp dport 8000 drop
```

```text
$ curl -sS http://127.0.0.1:8001/
curl: (7) Failed to connect to 127.0.0.1:8001 after 0 ms: Could not connect to server
$ curl -sS --connect-timeout 5 http://127.0.0.1:8000/
curl: (28) Connection timed out after 5005 milliseconds
$ time curl -sS http://127.0.0.1:8000/
curl: (28) Failed to connect to 127.0.0.1:8000 after 135963 ms: Could not connect to server
real	2m15,968s
```

Sin `--connect-timeout`, el que se rinde es el kernel: reintenta el SYN `tcp_syn_retries` veces (6 por defecto en Linux, `ip-sysctl` de la documentación del kernel) doblando la espera cada vez, y eso son más de dos minutos. Pon siempre un timeout de conexión explícito (capítulo 16).

Lo mismo en Python, como un diagnosticador que dice en qué fase se queda, con tres casos que se reproducen en localhost: un puerto cerrado, un servidor que hace `listen` pero nunca `accept`, y uno que funciona:

```python
import errno
import socket
import threading
import time


def diagnosticar(host, puerto, t=0.5):
    fases = {}
    inicio = time.perf_counter()
    try:
        destino = socket.getaddrinfo(host, puerto, type=socket.SOCK_STREAM)[0][4]
    except socket.gaierror:
        return "dns: no resuelve", fases
    fases["dns"] = time.perf_counter() - inicio
    try:
        s = socket.create_connection(destino[:2], timeout=t)
    except ConnectionRefusedError:
        return "tcp: rechazada (RST)", fases
    except TimeoutError:
        return "tcp: sin respuesta (timeout)", fases
    fases["tcp"] = time.perf_counter() - inicio
    with s:
        s.sendall(b"GET / HTTP/1.1\r\nHost: prueba\r\n\r\n")
        try:
            datos = s.recv(1024)
        except TimeoutError:
            return "aplicación: conecta pero no contesta", fases
    fases["primer byte"] = time.perf_counter() - inicio
    if not datos:
        return "aplicación: cerró sin responder", fases
    return "ok: " + datos.split(b"\r\n")[0].decode(), fases


cerrado = socket.socket()
cerrado.bind(("127.0.0.1", 0))
puerto_cerrado = cerrado.getsockname()[1]
cerrado.close()                                 # reservado y liberado: nadie escucha

mudo = socket.socket()
mudo.bind(("127.0.0.1", 0))
mudo.listen()                                   # escucha, pero nunca hace accept

bueno = socket.socket()
bueno.bind(("127.0.0.1", 0))
bueno.listen()


def atender():
    conexion, _ = bueno.accept()
    with conexion:
        conexion.recv(1024)
        conexion.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: 0\r\n\r\n")


hilo = threading.Thread(target=atender)
hilo.start()
print(diagnosticar("127.0.0.1", puerto_cerrado)[0])  # => tcp: rechazada (RST)
print(diagnosticar("127.0.0.1", mudo.getsockname()[1])[0])  # => aplicación: conecta pero no contesta
estado, fases = diagnosticar("127.0.0.1", bueno.getsockname()[1])
print(estado)  # => ok: HTTP/1.1 200 OK
print(list(fases))  # => ['dns', 'tcp', 'primer byte']
hilo.join(timeout=5)
mudo.close()
bueno.close()
```

Fíjate en el segundo caso: el servidor **nunca llamó a `accept`** y aun así la conexión se abrió. El handshake lo completa el kernel y deja la conexión en la cola de `listen` (capítulo 13): aunque el programa esté colgado, el cliente ve una conexión abierta que no contesta. «El puerto responde» no significa «el servicio funciona».

## El servidor que acepta y no contesta

Es la versión de producción del caso anterior, y produce el famoso **timeout de 60 s**: 60 s es el `proxy_read_timeout` de nginx y el tiempo de inactividad por defecto de muchos balanceadores (capítulo 24), así que una petición que se queda colgada en la aplicación acaba casi siempre en un 504 a los 60 s exactos. En el cliente, el síntoma es `Operation timed out … with 0 bytes received`. En un namespace, con un servidor que acepta y se duerme:

```text
$ curl -sS -m 4 http://127.0.0.1:8000/lento
curl: (28) Operation timed out after 4005 milliseconds with 0 bytes received
```

Y `ss -tanp` mientras tanto, que es lo que hay que mirar en el servidor:

```text
State    Recv-Q Send-Q Local Address:Port  Peer Address:Port Process
LISTEN   0      128        127.0.0.1:8000       0.0.0.0:*     users:(("python3",pid=809850,fd=3))
ESTAB    0      0          127.0.0.1:59988    127.0.0.1:8000  users:(("curl",pid=809857,fd=5))
ESTAB    83     0          127.0.0.1:8000     127.0.0.1:59988 users:(("python3",pid=809850,fd=4))
```

La última línea lo dice todo: la conexión está establecida y tiene **83 bytes en Recv-Q**, la petición de `curl` entera, que el proceso Python no ha leído. La red ha hecho su trabajo; el problema está en el programa. El siguiente paso es ver **dónde** espera el proceso: `py-spy dump`, `strace -p` o las consultas activas de PostgreSQL (*Bases de datos relacionales por dentro*, capítulo 21).

Si la cola de `listen` se llena (en un socket en `LISTEN`, Recv-Q es la cola de conexiones pendientes y Send-Q su máximo, el *backlog*), el kernel empieza a ignorar SYN nuevos y los clientes ven timeouts de **conexión**, no de lectura. `nstat -az TcpExtListenOverflows` cuenta cuántas veces ha pasado.

## El 502 del proxy

Con un proxy delante (capítulo 24), los fallos de la conexión de dentro se vuelven códigos: **502** si no pudo conectar con la aplicación o esta cerró sin responder, **504** si no respondió a tiempo, **503** si no hay ningún *upstream* sano. La petición sí llegó al proxy, y su registro de errores tiene la causa; después, aplica el mismo método a la conexión de dentro, desde la máquina del proxy.

## El agujero negro de PMTU

El caso más desconcertante: la conexión se abre, lo pequeño funciona y las respuestas grandes se cuelgan para siempre, mientras `ping` va perfecto.

La causa la viste en el capítulo 7. TCP negocia el MSS con la MTU de **cada extremo** (1500 en Ethernet), pero en el camino puede haber un enlace con una MTU menor (un túnel, una VPN, PPPoE). Linux envía con el bit DF (*Path MTU Discovery*), así que el router de ese enlace no fragmenta: tira el paquete y devuelve un ICMP «*fragmentation needed*» para que el emisor reduzca el tamaño. Si **un cortafuegos bloquea ese ICMP**, el emisor nunca se entera y retransmite el mismo paquete grande una y otra vez.

Para reproducirlo monté tres namespaces dentro de un `unshare -rn`: un servidor, un router y un cliente, unidos por dos pares veth. El enlace del router hacia el cliente tiene MTU 1400; los demás, 1500. En el router, una regla de nftables tira los ICMP de «*fragmentation needed*» que él mismo genera:

```bash
nft add rule inet filtro salida icmp type destination-unreachable icmp code frag-needed drop
```

Desde el cliente, un fichero de 5 bytes y otro de 200.000:

```text
200 5 bytes en 0.000354 s
curl: (28) Operation timed out after 5001 milliseconds with 0 out of 200000 bytes received
```

Sin la regla, el mismo fichero grande baja en 5 ms y `ip route get` en el servidor muestra que ha aprendido la MTU del camino (`cache expires 599sec mtu 1400`). Con la regla, `tcpdump` en el router cuenta la historia (recortado: quito opciones de TCP y algunas líneas):

```text
20:55:11.795739 IP 10.0.2.2.45896 > 10.0.1.2.8000: Flags [S], seq 3128035661, win 64240, options [mss 1460,…], length 0
20:55:11.795748 IP 10.0.1.2.8000 > 10.0.2.2.45896: Flags [S.], seq 957095605, ack 3128035662, win 65160, options [mss 1460,…], length 0
20:55:11.795782 IP 10.0.2.2.45896 > 10.0.1.2.8000: Flags [P.], seq 1:88, ack 1, win 63, length 87
20:55:11.796122 IP 10.0.1.2.8000 > 10.0.2.2.45896: Flags [P.], seq 1:201, ack 88, win 64, length 200
20:55:11.796128 IP 10.0.2.2.45896 > 10.0.1.2.8000: Flags [.], ack 201, win 63, length 0
20:55:11.796223 IP 10.0.1.2.8000 > 10.0.2.2.45896: Flags [P.], seq 201:7441, ack 88, win 64, length 7240
20:55:12.005494 IP 10.0.1.2.8000 > 10.0.2.2.45896: Flags [.], seq 201:1649, ack 88, win 64, length 1448
…
20:55:13.277501 IP 10.0.1.2.8000 > 10.0.2.2.45896: Flags [.], seq 201:1649, ack 88, win 64, length 1448
20:55:14.941500 IP 10.0.1.2.8000 > 10.0.2.2.45896: Flags [.], seq 201:1649, ack 88, win 64, length 1448
20:55:16.797515 IP 10.0.2.2.45896 > 10.0.1.2.8000: Flags [F.], seq 88, ack 201, win 63, length 0
```

Handshake con MSS 1460 en los dos lados; la petición (87 bytes) y la cabecera de la respuesta (200 bytes) pasan, y el cliente confirma hasta el byte 201. Después, el servidor envía bloques de 7.240 bytes: no es un error, el kernel agrupa varios segmentos en un solo paquete interno (GSO) para ahorrar trabajo, pero cada segmento lleva 1.448 bytes de datos más 52 de cabeceras, 1.500 en total, que no caben en la MTU de 1.400 del enlace siguiente. Ningún ACK vuelve, y llegan las retransmisiones del segmento `201:1649` con la espera doblándose cada vez (0,2 s; 0,4; 0,9; 1,7: el RTO del capítulo 14). A los 5 s, `curl` se rinde y cierra. `ss -ti` en el servidor lo confirma: `pmtu:1500`, `backoff:4`, `lost:11` y 94.120 bytes sin enviar.

Las soluciones: **no bloquear ese ICMP** (tipo 3, código 4, en IPv4; en IPv6, el «*Packet Too Big*», imprescindible porque allí los routers nunca fragmentan); **reducir el MSS** en el router del túnel (*MSS clamping*; en nftables, `tcp flags syn tcp option maxseg size set rt mtu`), como hacen los routers con PPPoE y las VPN; o activar `net.ipv4.tcp_mtu_probing` (RFC 4821) en los extremos, que en Linux viene a 0, desactivado.

## El DNS que tarda cinco segundos

Si cada petición nueva tarda **exactamente** 5 o 10 segundos más de lo normal y luego va rápida, sospecha del DNS. glibc espera **5 s** a cada servidor de `/etc/resolv.conf` y lo intenta **2 veces** (`options timeout:5 attempts:2` por defecto, `man 5 resolv.conf`). Si el primer servidor no contesta, cada resolución paga esa espera antes de probar el siguiente o rendirse.

Para reproducirlo sin tocar el sistema, en un namespace de red y de montaje (`unshare -rmn`) monté encima de `/etc/resolv.conf` uno que apunta a un servidor que no contesta (una IP en una interfaz `dummy` con una regla que tira el UDP al 53), y encima de `/etc/nsswitch.conf` uno con `hosts: files dns`, para que `getent` no pregunte a systemd-resolved:

```text
$ cat /etc/resolv.conf
nameserver 10.53.0.1
$ time getent ahosts api.ejemplo.test
real	0m10,010s
$ cat /etc/resolv.conf
nameserver 10.53.0.1
options timeout:1 attempts:1
$ time getent ahosts api.ejemplo.test
real	0m1,002s
```

10 s justos: dos intentos de 5. Los números redondos son la firma de un timeout. En producción aparece cuando el primer `nameserver` de un contenedor está caído o un cortafuegos bloquea las respuestas, y en `curl -w` se ve como un `time_namelookup` de 5 o 10 s.

En esta máquina, con systemd-resolved, `/etc/resolv.conf` apunta a `127.0.0.53`, que siempre contesta: los reintentos y la elección del servidor real los hace resolved, y `resolvectl status` dice cuál está usando.

## IPv6 roto y Happy Eyeballs

Un nombre con registros A y AAAA, una máquina con IPv6 global y un camino IPv6 que **no funciona**. Los navegadores y `curl` ni se enteran; un *script* de Python tarda segundos en cada conexión. La diferencia es **Happy Eyeballs** (RFC 8305, capítulo 9): `curl` prueba IPv6 y, si a los 200 ms no ha conectado, lanza IPv4 en paralelo y se queda con la primera que conteste. `socket.create_connection` de Python prueba las direcciones **en orden** y espera el timeout entero en cada una.

Lo reproduje en un namespace: una interfaz `dummy` con `2001:db8::2/64` (los paquetes que salen por ella desaparecen, como en una ruta rota), y un `/etc/hosts` montado encima con `doble.test` en `2001:db8::10` y en `127.0.0.1`, donde escucha un servidor:

```text
$ curl -sS -o /dev/null -w '%{remote_ip} conectado en %{time_connect} s\n' http://doble.test:8000/
127.0.0.1 conectado en 0.200269 s
$ curl -6 -sS --connect-timeout 3 -o /dev/null http://doble.test:8000/
curl: (28) Connection timed out after 3005 milliseconds
```

Y con Python 3.15, dentro del mismo namespace (salida recortada):

```py
print(socket.getaddrinfo("doble.test", 8000, type=socket.SOCK_STREAM))
t = time.monotonic()
with socket.create_connection(("doble.test", 8000), timeout=3) as s:
    print("create_connection:", s.getpeername(), f"{time.monotonic() - t:.2f} s")
```

```text
[(<AddressFamily.AF_INET6: 10>, …, ('2001:db8::10', 8000, 0, 0)), (<AddressFamily.AF_INET: 2>, …, ('127.0.0.1', 8000))]
create_connection: ('127.0.0.1', 8000) 3.00 s
```

`curl` tardó 200 ms: el retardo de Happy Eyeballs y ni uno más. Python esperó los 3 s del timeout entero con la IPv6 antes de probar la IPv4 (y sin timeout serían los dos minutos de reintentos de SYN). `getaddrinfo` pone IPv6 primero porque la máquina tiene una dirección global de esa familia (las reglas de orden del RFC 6724). Remedios: arreglar la IPv6 (lo correcto), usar `asyncio.open_connection(..., happy_eyeballs_delay=0.25)`, que implementa el algoritmo, o forzar IPv4 en el cliente como parche. En mi red no hay IPv6 global (capítulo 9), así que no me afecta, pero es un clásico en contenedores con IPv6 a medio configurar.

## Una lista de comprobación

1. **¿Desde dónde?** Reproduce con `curl -v` desde la máquina o el contenedor que falla.
2. **DNS**: `getent ahosts` (como tu programa) y `dig`. ¿IP esperada? ¿Tarda 5 s?
3. **Ruta**: `ip route get`, `ping`, `mtr`. ¿Pérdida que siga hasta el destino?
4. **TCP**: rechazada (¿escucha? ¿en `0.0.0.0` o solo en `127.0.0.1`? `ss -tlnp`) o timeout (algo tira paquetes).
5. **TLS**: `openssl s_client`. ¿Cadena completa, nombre, fechas, reloj?
6. **Aplicación**: ¿contesta ella o el proxy? 502/504 son del proxy.
7. **Tiempo**: `curl -w` por fases. Los números redondos (5 s, 60 s) son timeouts.
8. **Lo grande se cuelga**: la MTU. **Solo a veces**: keep-alive del proxy, un nodo malo, NAT que olvida conexiones (capítulo 8), IPv6.
9. **Si nada cuadra**: `tcpdump` en los dos extremos.

## Resumen

- Diagnostica **de abajo arriba**: DNS, ruta, TCP, TLS, aplicación; y mide cada fase con `curl -w`.
- **Rechazada** (RST, instantánea): llegaste y nadie escucha. **Timeout** (silencio): algo tira los paquetes. Sin timeout explícito, Linux tarda más de dos minutos en rendirse.
- Una conexión abierta que no contesta es un problema del **programa**: mira Recv-Q en `ss`. El kernel completa el handshake aunque nadie haga `accept`.
- **Agujero negro de PMTU**: abre, lo pequeño pasa, lo grande se cuelga. Se arregla dejando pasar el ICMP «*fragmentation needed*» o con *MSS clamping*.
- **DNS lento**: esperas de 5 o 10 s exactos; `options timeout` y `attempts` en `resolv.conf`.
- **IPv6 roto**: los clientes con Happy Eyeballs apenas lo notan; los que prueban en orden esperan el timeout entero.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un compañero dice: «El servidor está caído: <code>curl</code> se queda colgado y al final da timeout». ¿Por qué es probable que se equivoque, y qué comprobarías para saberlo?</summary>

Si el proceso estuviera parado con la máquina encendida, verías **`Connection refused`** al instante: el kernel contesta al SYN con un RST. Un timeout significa que **nadie** contestó, ni siquiera el kernel: lo probable es que algo tire los paquetes (un cortafuegos, un grupo de seguridad de la nube, una ruta de vuelta que falta) o que la máquina esté apagada.

Comprueba la ruta (`ip route get`, `mtr`), prueba `curl -v --connect-timeout 5` desde otra máquina de la red del servidor (si allí da `refused`, el problema es el cortafuegos entre las dos redes) y, si puedes, `tcpdump` en el servidor: si el SYN no llega, lo tiraron antes; si llega y no sale respuesta, lo tira su propio cortafuegos.
</details>

<details class="ej" markdown="1">
<summary>2. Amplía <code>diagnosticar</code> con un parámetro <code>tls</code> que, si es verdadero, haga el handshake con <code>ssl</code> después de conectar, mida la fase <code>tls</code> y distinga un error de certificado de un servidor que no habla TLS.</summary>

Después de `create_connection`, envuelve el socket con un contexto por defecto:

```python
import ssl


def handshake(s, host, t=0.5):
    contexto = ssl.create_default_context()
    try:
        tls = contexto.wrap_socket(s, server_hostname=host)
    except ssl.SSLCertVerificationError as e:
        return None, f"tls: certificado no válido ({e.verify_message})"
    except (ssl.SSLError, ConnectionResetError, TimeoutError):
        return None, "tls: el servidor no habla TLS en este puerto"
    return tls, None
```

Llama a `handshake` tras la fase `tcp`, guarda `fases["tls"]` y usa el socket TLS para enviar la petición. `server_hostname` hace dos cosas (capítulo 22): manda el nombre en el SNI y activa la comprobación del nombre del certificado. `SSLCertVerificationError` es la subclase de `SSLError` para los fallos de verificación, y su `verify_message` dice cuál («certificate has expired», «Hostname mismatch», «unable to get local issuer certificate»). Si el puerto habla HTTP en claro, el servidor responde con texto que no es un `ServerHello` y `ssl` lanza un `SSLError` de protocolo, o el servidor cierra la conexión.
</details>

<details class="ej" markdown="1">
<summary>3. Desde que se activó una VPN en la oficina, <code>git push</code> de cambios pequeños funciona, pero los <code>git clone</code> grandes y algunas páginas internas se quedan colgados. <code>ping</code> va perfecto. ¿Qué sospechas y cómo lo confirmas?</summary>

Es el patrón del agujero negro de PMTU: lo pequeño pasa, lo grande se cuelga, y `ping` (paquetes de 84 bytes) no lo nota. La VPN encapsula cada paquete dentro de otro, así que la MTU del túnel es menor que 1500 (por ejemplo, 1420 en WireGuard), y algún punto del camino está bloqueando el ICMP «*fragmentation needed*».

Para confirmarlo: `ping -M do -s 1472 servidor` (1472 + 28 de cabeceras = 1500, sin fragmentar) debería fallar, y bajando el tamaño encuentras el máximo que pasa; `tracepath` lo busca solo (capítulo 7). En `ss -ti` de la conexión colgada verás retransmisiones y `pmtu:1500`. Soluciones: permitir el ICMP, *MSS clamping* en la VPN o bajar la MTU de su interfaz en los clientes.
</details>
