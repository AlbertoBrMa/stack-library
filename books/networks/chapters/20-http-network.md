# HTTP desde la red

Casi todo lo que haces como desarrollador web acaba en una petición HTTP: el `fetch` de tu React, el `httpx` de tu FastAPI hacia otra API, el navegador cargando la página. Sabes qué es un `GET`, un 404 o una cabecera `Authorization`. Lo que este capítulo mira es lo que hay debajo: qué bytes viajan por la conexión, por qué abrir una conexión por petición es caro, por qué HTTP/2 metió muchas peticiones en una sola conexión y por qué HTTP/3 abandonó TCP para irse a UDP.

Escribirás una petición a mano con un socket, medirás el coste de no reutilizar conexiones, leerás tramas de HTTP/2 y enteros de QUIC y compararás las tres versiones contra un sitio real. La semántica de HTTP (métodos, estados, cabeceras, caché) es del libro previsto *HTTP y APIs*.

## HTTP/1.1 es texto sobre TCP

HTTP/1.1 (la semántica en RFC 9110, el formato de los mensajes en RFC 9112) es un protocolo de **texto**: el cliente abre una conexión TCP, escribe unas líneas terminadas en `\r\n` y el servidor contesta con otras. No hay nada más. Lo compruebas con un socket y un `http.server` en localhost:

```python
import http.client
import http.server
import socket
import struct
import threading
import time


class Manejador(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"          # con keep-alive
    disable_nagle_algorithm = True         # TCP_NODELAY (verás por qué)
    conexiones = set()                     # (ip, puerto) de cada cliente

    def do_GET(self):
        Manejador.conexiones.add(self.client_address)
        if self.path == "/trozos":
            self.send_response(200)
            self.send_header("Transfer-Encoding", "chunked")
            self.end_headers()
            for trozo in (b"hola", b" mundo"):
                self.wfile.write(b"%x\r\n%s\r\n" % (len(trozo), trozo))
            self.wfile.write(b"0\r\n\r\n")
            return
        cuerpo = b"hola\n"
        self.send_response(200)
        self.send_header("Content-Type", "text/plain")
        self.send_header("Content-Length", str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo)

    def log_message(self, *args):          # sin ruido en la consola
        pass


servidor = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Manejador)
puerto = servidor.server_address[1]
hilo = threading.Thread(target=servidor.serve_forever)
hilo.start()

peticion = (
    b"GET / HTTP/1.1\r\n"
    b"Host: localhost\r\n"
    b"Connection: close\r\n"
    b"\r\n"
)
with socket.create_connection(("127.0.0.1", puerto), timeout=5) as s:
    s.sendall(peticion)
    respuesta = b""
    while trozo := s.recv(4096):           # hasta que el servidor cierra
        respuesta += trozo

cabecera, _, cuerpo = respuesta.partition(b"\r\n\r\n")
lineas = cabecera.decode("latin-1").split("\r\n")
print(lineas[0])  # => HTTP/1.1 200 OK
cabeceras = dict(linea.split(": ", 1) for linea in lineas[1:])
print(cabeceras["Content-Length"], cuerpo)  # => 5 b'hola\n'
```

La petición es una **línea de petición** (método, ruta, versión), cabeceras `Nombre: valor` y una línea vacía. `Host` es obligatoria en HTTP/1.1: una misma IP sirve muchos dominios, y es la única forma de que el servidor sepa cuál quieres. La respuesta tiene la misma forma: **línea de estado**, cabeceras, línea vacía y cuerpo. Las cabeceras se decodifican como `latin-1` porque HTTP solo garantiza bytes, no UTF-8.

Si cambias `Connection: close` por nada, el bucle de `recv` se queda esperando: en HTTP/1.1 la conexión **sigue abierta por defecto** (*keep-alive*), y el servidor no la cierra para avisarte de que ha terminado. Eso lleva a la pregunta importante de este nivel: **¿dónde acaba una respuesta?**

## Dónde acaba un mensaje: `Content-Length` y *chunked*

TCP es un flujo de bytes sin límites de mensaje (capítulo 16), así que HTTP necesita su propio *framing*. Tiene tres formas de decir dónde acaba un cuerpo (RFC 9112, sección 6):

1. **`Content-Length: N`**: los siguientes N bytes son el cuerpo. Lo más sencillo, pero el servidor tiene que conocer el tamaño **antes** de empezar a mandar.
2. **`Transfer-Encoding: chunked`**: el cuerpo va en trozos, cada uno precedido de su longitud **en hexadecimal** y una línea; un trozo de longitud 0 marca el final. Sirve para lo que se genera sobre la marcha: una plantilla que se va renderizando, un `StreamingResponse` de FastAPI, una respuesta de un LLM.
3. **Cerrar la conexión** (lo que hizo nuestro servidor con `Connection: close`): solo vale para la respuesta, y no se distingue de un corte de red.

Decodificar *chunked* es leer una línea, convertirla de hexadecimal, leer exactamente esos bytes y el `\r\n` que los sigue, y repetir:

```python
def leer_chunked(f):
    cuerpo = b""
    while True:
        tamano = int(f.readline().split(b";")[0], 16)    # admite extensiones
        if tamano == 0:
            while f.readline() not in (b"\r\n", b""):     # cabeceras finales
                pass
            return cuerpo
        cuerpo += f.read(tamano)
        if f.read(2) != b"\r\n":
            raise ValueError("trozo mal terminado")


with socket.create_connection(("127.0.0.1", puerto), timeout=5) as s:
    s.sendall(b"GET /trozos HTTP/1.1\r\nHost: localhost\r\n\r\n")
    f = s.makefile("rb")
    print(f.readline())  # => b'HTTP/1.1 200 OK\r\n'
    while (linea := f.readline()) != b"\r\n":
        if linea.lower().startswith(b"transfer-encoding"):
            print(linea)  # => b'Transfer-Encoding: chunked\r\n'
    print(leer_chunked(f))  # => b'hola mundo'
    f.close()
```

Esta vez no hizo falta `Connection: close`: el trozo vacío marca el final y la conexión queda lista para otra petición. Si un mensaje trae `Content-Length` **y** `Transfer-Encoding`, cada pieza de la cadena (balanceador, proxy, aplicación) podría decidir un final distinto y un atacante colaría una segunda petición dentro de la primera: el ***request smuggling***. RFC 9112 obliga a rechazar o normalizar esos mensajes.

## Keep-alive: por qué una conexión por petición es caro

Abrir una conexión TCP cuesta un **viaje de ida y vuelta** (RTT) antes del primer byte útil: el *handshake* (capítulo 13). Con TLS 1.3 se suma otro RTT (capítulo 22). Y una conexión nueva empieza con una ventana de congestión pequeña (*slow start*, capítulo 15), así que las primeras respuestas grandes van lentas. Reutilizar la conexión se ahorra las tres cosas. `http.client.HTTPConnection` reutiliza si el servidor no la cierra, y el servidor de ejemplo apunta desde qué puerto le llega cada petición:

```python
def pedir(conexion):
    conexion.request("GET", "/")
    return conexion.getresponse().read()


Manejador.conexiones.clear()
for _ in range(10):
    c = http.client.HTTPConnection("127.0.0.1", puerto, timeout=5)
    pedir(c)
    c.close()
print(len(Manejador.conexiones))  # => 10

Manejador.conexiones.clear()
c = http.client.HTTPConnection("127.0.0.1", puerto, timeout=5)
respuestas = [pedir(c) for _ in range(10)]
c.close()
print(len(Manejador.conexiones), respuestas.count(b"hola\n"))  # => 1 10

servidor.shutdown()                        # ya no hace falta el servidor
hilo.join(timeout=5)
servidor.server_close()
print(hilo.is_alive())  # => False
```

Diez conexiones (diez puertos efímeros, diez *handshakes*, diez sockets en TIME_WAIT en el cliente) frente a una. Cuánto se nota lo medí con el mismo servidor y 2.000 peticiones en mi máquina:

```text
2000 peticiones: conexión nueva cada vez 0.47 s (235 µs/petición); reutilizando 0.14 s (71 µs/petición)
```

En loopback, con un RTT de microsegundos, ya es más del triple. Con la red de verdad, el coste es el RTT. En un namespace de red con `tc netem` (*Sistemas operativos*, capítulo 23, y capítulo 14) añadí 10 ms de retardo en cada sentido de `lo`, un RTT de 20 ms, como un servidor en otra ciudad:

```bash
unshare -rn sh -c 'ip link set lo up; tc qdisc add dev lo root netem delay 10ms
                   ping -c 2 -q 127.0.0.1 | tail -1; python3 medir.py'
```

```text
rtt min/avg/max/mdev = 20.017/20.022/20.027/0.005 ms
100 peticiones: conexión nueva cada vez 4.03 s (40345 µs/petición); reutilizando 2.04 s (20402 µs/petición)
```

Exactamente **dos RTT** por petición con conexión nueva (*handshake* + petición) frente a **uno** reutilizando. Con TLS serían tres frente a uno. Por eso existen los *pools* de conexiones de `httpx.Client`, de `requests.Session` o de tu cliente de base de datos (capítulo 16): crear un `httpx.AsyncClient` por petición dentro de un endpoint de FastAPI tira todo esto por la borda.

!!! nota "Los 40 ms de `http.server`"
    En la primera versión de la medida no puse `disable_nagle_algorithm = True`, y reutilizar la conexión salía **más lento**: 40.467 µs por petición en vez de 254. `BaseHTTPRequestHandler` escribe las cabeceras y el cuerpo en dos `send` separados; con keep-alive, el algoritmo de Nagle retiene el segundo segmento hasta que llega el ACK del primero, y el cliente retrasa ese ACK unos 40 ms. Es el choque entre Nagle y el ACK retrasado del capítulo 14, en vivo, y el motivo por el que casi todos los servidores HTTP activan `TCP_NODELAY`.

Los servidores no mantienen las conexiones abiertas para siempre: cierran las inactivas tras un tiempo (5 s en uvicorn por defecto, `--timeout-keep-alive`; 75 s en nginx, `keepalive_timeout`). Si un cliente reutiliza una conexión justo cuando el servidor la está cerrando, recibe un `ECONNRESET` o un «Server disconnected»: el clásico error intermitente de un *pool* cuyo timeout es **mayor** que el del servidor. La regla: el timeout de inactividad del cliente, por debajo del del servidor.

## El bloqueo de cabeza de línea de HTTP/1.1

Una conexión HTTP/1.1 lleva **una petición cada vez**: la siguiente no puede empezar hasta que acaba la respuesta anterior. HTTP/1.1 definió el *pipelining* (mandar varias peticiones seguidas sin esperar), pero las respuestas tienen que volver **en orden**, así que una respuesta lenta retiene a todas las de detrás. Es el **bloqueo de cabeza de línea** (*head-of-line blocking*). Además, muchos proxies lo implementaban mal, y los navegadores nunca lo activaron por defecto.

Los navegadores optaron por abrir **varias conexiones en paralelo** a cada dominio, como mucho 6 en los principales: 80 recursos se descargan de 6 en 6, con 6 *handshakes* y 6 *slow starts*. De ahí los trucos de la época (repartir recursos entre `static1`, `static2`…, *sprites*, concatenar el JavaScript), que HTTP/2 volvió innecesarios.

## HTTP/2: muchas peticiones en una conexión

HTTP/2 (RFC 9113, que en 2022 sustituyó al RFC 7540 de 2015) mantiene la semántica de HTTP (métodos, cabeceras, estados) y cambia por completo cómo viaja:

- **Binario y en tramas**. Todo va en *frames* con una cabecera fija de 9 bytes: longitud (24 bits), tipo (DATA, HEADERS, SETTINGS, WINDOW_UPDATE, RST_STREAM, GOAWAY…), *flags* y el identificador del *stream*.
- **Streams multiplexados**. Cada petición con su respuesta es un *stream* con su número (impar si lo abre el cliente). Las tramas de distintos *streams* se **intercalan** en la misma conexión TCP, así que una respuesta lenta no retiene a las demás: el bloqueo de cabeza de línea de HTTP **desaparece**.
- **HPACK** (RFC 7541) comprime las cabeceras, que en HTTP/1.1 se repiten enteras en cada petición (*cookies* de cientos de bytes incluidas): una tabla estática de 61 cabeceras comunes, una tabla dinámica con lo ya enviado en esa conexión y codificación Huffman.
- **Control de flujo por stream** con WINDOW_UPDATE, por encima del de TCP, para que un *stream* que no se lee no acapare la conexión.

La conexión empieza con un **prefacio** fijo y una trama SETTINGS. Se pueden construir y leer con `struct`:

```python
PREFACIO = b"PRI * HTTP/2.0\r\n\r\nSM\r\n\r\n"
print(len(PREFACIO))  # => 24


def trama(tipo, flags, stream, carga):
    largo = len(carga)
    return struct.pack("!BHBBI", largo >> 16, largo & 0xFFFF, tipo, flags, stream) + carga


def leer_trama(datos):
    alto, bajo, tipo, flags, stream = struct.unpack_from("!BHBBI", datos)
    largo = (alto << 16) | bajo
    return tipo, flags, stream & 0x7FFFFFFF, datos[9:9 + largo]


# SETTINGS (tipo 4): pares (identificador de 16 bits, valor de 32 bits)
ajustes = struct.pack("!HIHI", 0x3, 100, 0x4, 65535)  # MAX_CONCURRENT_STREAMS, INITIAL_WINDOW_SIZE
t = trama(4, 0, 0, ajustes)
print(t.hex(" "))  # => 00 00 0c 04 00 00 00 00 00 00 03 00 00 00 64 00 04 00 00 ff ff
print(leer_trama(t)[:3], len(leer_trama(t)[3]))  # => (4, 0, 0) 12
```

Las SETTINGS van en el *stream* 0, que es el de la propia conexión. Y HPACK en su forma más simple: una cabecera que está en la tabla estática se manda como **un byte** con el bit alto a 1 y el índice. `:method: GET` es el índice 2, `:scheme: https` el 7 y `:path: /` el 4 (RFC 7541, apéndice A); las *pseudocabeceras* con `:` sustituyen a la línea de petición de HTTP/1.1:

```python
ESTATICA = {2: (":method", "GET"), 4: (":path", "/"), 7: (":scheme", "https")}
bloque = bytes([0x82, 0x87, 0x84])
print([ESTATICA[b & 0x7F] for b in bloque])  # => [(':method', 'GET'), (':scheme', 'https'), (':path', '/')]
print(len(bloque), len(b"GET / HTTP/1.1\r\n"))  # => 3 16
```

Tres bytes frente a dieciséis. Con `:authority`, `user-agent` y las *cookies*, que tras la primera petición se refieren a la tabla dinámica, la segunda petición a un mismo sitio ocupa unas decenas de bytes en vez de cientos.

¿Cómo acuerdan hablar HTTP/2? Durante el *handshake* de TLS, con la extensión **ALPN**: el cliente ofrece `h2,http/1.1` y el servidor elige (capítulo 22); los navegadores solo usan HTTP/2 sobre TLS. La multiplexación tiene su lado oscuro: el ataque *Rapid Reset* (CVE-2023-44487, octubre de 2023) abría y cancelaba *streams* sin parar para tumbar servidores con muy pocas conexiones.

## El bloqueo que sigue: TCP

HTTP/2 quita el bloqueo de cabeza de línea de **HTTP**, pero hay otro debajo: el de **TCP**. TCP entrega un flujo de bytes en orden (capítulo 14). Si se pierde un segmento que llevaba una trama del *stream* 5, el kernel no entrega **nada** de lo que llegó después, aunque sean tramas completas de los *streams* 7 y 9, hasta que llega la retransmisión. Para TCP todo es un único flujo; no sabe que dentro hay respuestas independientes.

Con poca pérdida no importa, y HTTP/2 va mejor que HTTP/1.1. Pero en una red móvil o una Wi-Fi saturada, con un 1–2 % de pérdida, una sola conexión HTTP/2 puede ir **peor** que seis conexiones HTTP/1.1: con seis, una pérdida frena solo a una de ellas; con una, frena a todas las respuestas a la vez, y además la ventana de congestión de esa única conexión se reduce a la mitad (capítulo 15). Arreglarlo exigía cambiar TCP, que está en el kernel de miles de millones de dispositivos y en los *middleboxes* del camino. La solución fue construir otro transporte encima de UDP.

## HTTP/3 y QUIC

**QUIC** (RFC 9000, 2021) es un transporte fiable, con control de congestión y cifrado, que va dentro de datagramas **UDP**. **HTTP/3** (RFC 9114, 2022) es HTTP sobre QUIC, con QPACK (RFC 9204) en lugar de HPACK. Lo que cambia:

- **Streams independientes en el transporte**. QUIC conoce los *streams*: un paquete perdido solo retiene a los *streams* cuyos datos llevaba. El bloqueo de cabeza de línea desaparece de verdad.
- **TLS 1.3 integrado** (RFC 9001). El *handshake* de transporte y el criptográfico son el mismo: conexión cifrada en **1 RTT**, frente a 2 de TCP + TLS 1.3. Con una sesión anterior, **0-RTT**: la petición viaja en el primer paquete. Igual que en TLS (capítulo 22), los datos 0-RTT se pueden **repetir** si alguien los captura y reenvía, así que solo valen para peticiones idempotentes.
- **Casi todo cifrado**, incluidos los números de paquete y los ACK. Los *middleboxes* no pueden ver ni «optimizar» el transporte, lo que evita que lo osifiquen como pasó con TCP.
- **Migración de conexión**. TCP identifica una conexión por la tupla de IPs y puertos (capítulo 3): si el móvil pasa de Wi-Fi a datos, la conexión muere. QUIC la identifica por un **ID de conexión**, y sobrevive al cambio de dirección.
- **En espacio de usuario**. QUIC va en bibliotecas (ngtcp2 en curl, quiche, msquic…), no en el kernel: se actualiza con la aplicación, a cambio de más CPU por byte que TCP, que tiene décadas de optimización y descarga en la tarjeta.

QUIC codifica casi todos sus campos (longitudes, IDs de *stream*, desplazamientos) como **enteros de longitud variable**: los dos bits altos del primer byte dicen si ocupa 1, 2, 4 u 8 bytes (RFC 9000, sección 16). Comprobado con los ejemplos del apéndice A.1 del RFC:

```python
def leer_varint(datos):
    largo = 1 << (datos[0] >> 6)
    valor = datos[0] & 0x3F
    for b in datos[1:largo]:
        valor = (valor << 8) | b
    return valor, largo


def escribir_varint(valor):
    for largo, prefijo in ((1, 0x00), (2, 0x40), (4, 0x80), (8, 0xC0)):
        if valor < 1 << (8 * largo - 2):
            crudo = valor.to_bytes(largo, "big")
            return bytes([crudo[0] | prefijo]) + crudo[1:]
    raise ValueError("no cabe en 62 bits")


print(leer_varint(bytes.fromhex("c2197c5eff14e88c")))  # => (151288809941952652, 8)
print(leer_varint(bytes.fromhex("9d7f3e7d")))  # => (494878333, 4)
print(leer_varint(bytes.fromhex("7bbd")), leer_varint(b"\x25"))  # => (15293, 2) (37, 1)
print(leer_varint(bytes.fromhex("4025")))  # => (37, 2)
print(escribir_varint(15293).hex(), escribir_varint(37).hex())  # => 7bbd 25
```

Los valores coinciden con los del RFC. Los dos últimos muestran que el mismo número admite varias codificaciones; la mínima es la recomendada.

¿Cómo sabe el navegador que un sitio habla HTTP/3, si va por otro protocolo y otro puerto (UDP 443)? La primera vez conecta por TCP con HTTP/2, y el servidor anuncia `Alt-Svc: h3=":443"`; las siguientes, prueba QUIC. O, mejor, lo lee antes de conectar en el registro DNS **HTTPS** (capítulo 18), que en `cloudflare.com` decía `alpn="h3,h2"`. Si UDP 443 está bloqueado (pasa en algunas redes de empresa), el navegador vuelve a TCP sin que lo notes, con una carrera parecida a *Happy Eyeballs* (capítulo 9).

## Las tres versiones, medidas

Con `curl` (8.23, compilado con nghttp2 para HTTP/2 y ngtcp2/nghttp3 para HTTP/3) se fuerza cada versión y `-w` da los tiempos de cada fase (capítulo 25). Contra `www.cloudflare.com`, desde mi máquina, segunda tanda de tres medidas:

```bash
F='%{http_version} dns=%{time_namelookup} connect=%{time_connect} tls=%{time_appconnect} ttfb=%{time_starttransfer} total=%{time_total}\n'
for v in --http1.1 --http2 --http3-only; do
  curl -s -o /dev/null --max-time 8 $v -w "$v $F" https://www.cloudflare.com/
done
```

```text
--http1.1 1.1 dns=0.025492 connect=0.048950 tls=0.074972 ttfb=0.122207 total=0.245838
--http2 2 dns=0.024877 connect=0.047315 tls=0.076920 ttfb=0.107635 total=0.231081
--http3-only 3 dns=0.030498 connect=0.049218 tls=0.055474 ttfb=0.086298 total=0.203485
```

Los tiempos son acumulados desde el principio. Con TCP, `connect` llega a los ~48 ms (DNS + un RTT de unos 23 ms) y `tls` a los ~75 ms: **otro RTT** para TLS 1.3. Con QUIC, `connect` y `tls` casi coinciden (49 y 55 ms): el *handshake* de transporte **es** el de TLS. El primer byte llega unos 20–35 ms antes con HTTP/3. Es una medida pequeña, en una red doméstica con un RTT corto; con 150 ms de RTT hacia otro continente (capítulo 1), cada RTT ahorrado se nota mucho más. Con `-v`, la negociación:

```text
* ALPN: curl offers h2,http/1.1
* SSL connection using TLSv1.3 / TLS_AES_256_GCM_SHA384 / X25519MLKEM768 / id-ecPublicKey
* ALPN: server accepted h2
* using HTTP/2
…
< alt-svc: h3=":443"; ma=86400
```

ALPN eligió `h2`, y el servidor anuncia HTTP/3 en el puerto 443 durante un día (`ma=86400`). El intercambio de claves `X25519MLKEM768` es un híbrido poscuántico (capítulo 21). No todos los sitios hablan HTTP/3: `--http3-only` contra `www.wikipedia.org` se quedó esperando hasta el timeout de 10 s en mi prueba, y con `--http3` a secas curl habría vuelto a TCP.

## Cuánto se usa cada versión

Depende de qué midas. Según el resumen anual de **Cloudflare Radar** de 2025, de las peticiones que recibió Cloudflare ese año, un **50 %** fue HTTP/2, un **29 %** HTTP/1.x y un **21 %** HTTP/3, casi igual que en 2024. **W3Techs**, que mide sitios web y no tráfico, daba el 2 de diciembre de 2026 un **41,3 %** de sitios con HTTP/3 y un **35,1 %** con HTTP/2, según su propia metodología. Muchos sitios lo admiten y menos tráfico lo usa porque HTTP/3 lo hablan sobre todo los navegadores; bots, clientes de APIs y bibliotecas (`requests`, `httpx`) siguen en HTTP/1.1 o HTTP/2. Estas cifras cambian cada año: consúltalas en la fuente.

Para tu trabajo: entre servicios, HTTP/1.1 con keep-alive o HTTP/2 (gRPC va sobre él) está bien. HTTP/3 brilla con RTT largos, pérdidas y cambios de red, es decir, usuarios en móvil; lo normal es que lo hable tu CDN o tu balanceador (capítulo 24) hacia fuera.

## Resumen

- HTTP/1.1 es **texto sobre TCP**: línea de petición, cabeceras, línea vacía, cuerpo. `Host` es obligatoria. La conexión sigue abierta por defecto (**keep-alive**).
- El final del cuerpo lo marca **`Content-Length`**, la codificación **chunked** (trozos con longitud hexadecimal y uno vacío al final) o el cierre de la conexión. Mensajes ambiguos permiten el *request smuggling*.
- **Una conexión por petición es cara**: un RTT de *handshake* (dos con TLS) y *slow start*. Medido con 20 ms de RTT: 40 ms por petición con conexión nueva frente a 20 reutilizándola. Usa *pools* y pon el timeout de inactividad del cliente por debajo del del servidor.
- HTTP/1.1 sufre **bloqueo de cabeza de línea**: una petición cada vez por conexión, y los navegadores abren hasta 6 por dominio.
- **HTTP/2** (RFC 9113): tramas binarias, **streams multiplexados** en una conexión, **HPACK**, ALPN `h2`. Quita el bloqueo de HTTP, pero **no el de TCP**: una pérdida detiene todos los *streams*.
- **HTTP/3** sobre **QUIC** (RFC 9000/9114): UDP, TLS 1.3 integrado (1-RTT, 0-RTT con riesgo de repetición), *streams* independientes, migración por ID de conexión, casi todo cifrado. Se descubre por `Alt-Svc` o el registro DNS HTTPS.
- Según Cloudflare Radar (2025): 50 % HTTP/2, 29 % HTTP/1.x, 21 % HTTP/3 de sus peticiones.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un compañero dice que con HTTP/2 «ya no hay bloqueo de cabeza de línea». ¿Tiene razón?</summary>

A medias. HTTP/2 elimina el bloqueo de cabeza de línea **de HTTP**: varias respuestas viajan intercaladas en la misma conexión, y una lenta (un endpoint que tarda 2 s) no retiene a las demás, como pasaba con una conexión HTTP/1.1 o con el *pipelining*.

Pero queda el **de TCP**: todas esas respuestas van en un único flujo de bytes ordenado. Si se pierde un segmento, el kernel retiene todo lo que llega detrás, sea del *stream* que sea, hasta la retransmisión (al menos un RTT más). Con redes limpias no se nota; con pérdidas, una conexión HTTP/2 puede ir peor que seis HTTP/1.1. HTTP/3 lo resuelve llevando los *streams* al transporte (QUIC): una pérdida solo frena a los *streams* afectados.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe <code>codificar_chunked(trozos)</code> que convierta una lista de <code>bytes</code> en un cuerpo <i>chunked</i>, y comprueba que <code>leer_chunked</code> lo deshace.</summary>

Cada trozo no vacío se escribe como su longitud en hexadecimal, `\r\n`, los bytes y otro `\r\n`; al final, el trozo vacío `0\r\n\r\n`. Hay que saltarse los trozos vacíos de la entrada, porque uno de longitud 0 en medio se leería como el final:

```python
import io


def codificar_chunked(trozos):
    salida = b"".join(b"%x\r\n%s\r\n" % (len(t), t) for t in trozos if t)
    return salida + b"0\r\n\r\n"


cuerpo = codificar_chunked([b"a" * 26, b"", b"fin"])
print(cuerpo[:4])  # => b'1a\r\n'
print(leer_chunked(io.BytesIO(cuerpo)) == b"a" * 26 + b"fin")  # => True
```

26 en hexadecimal es `1a`. `io.BytesIO` sirve como el fichero de `makefile`: `leer_chunked` solo necesita `readline` y `read`, así que se puede probar sin red.
</details>

<details class="ej" markdown="1">
<summary>3. Tu FastAPI llama a otra API con <code>httpx</code> y, de vez en cuando, falla con «Server disconnected without sending a response», casi siempre tras unos segundos sin tráfico. ¿Qué pasa y cómo lo arreglas?</summary>

Es la carrera del keep-alive. El *pool* de `httpx` guarda la conexión abierta tras una petición; el servidor de la otra API (o un balanceador delante) cierra las conexiones inactivas tras su timeout (5 s en uvicorn, 60 s en muchos balanceadores). Si tu cliente reutiliza la conexión justo cuando el servidor la cierra, la petición sale por un socket que el otro extremo ya ha cerrado y la respuesta es un FIN o un RST: «disconnected» o `ECONNRESET`.

Arreglos: que el timeout de inactividad del *pool* del cliente sea **menor** que el del servidor (en `httpx`, `httpx.Limits(keepalive_expiry=...)`), y reintentar automáticamente las peticiones idempotentes (`GET`) que fallen así, porque el servidor nunca llegó a procesarlas. No lo «arregles» creando un cliente por petición: perderías la reutilización y pagarías un *handshake* TCP y otro TLS cada vez.
</details>
