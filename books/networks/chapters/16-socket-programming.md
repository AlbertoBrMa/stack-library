# Programar con sockets de verdad

Con lo del capítulo 3 puedes escribir un cliente y un servidor TCP que funcionan **en tu máquina**, donde los mensajes llegan enteros y nadie tarda ni corta. En producción, el mismo código recibe medio mensaje, se cuelga esperando a un servidor que no contesta o revienta con un `ECONNRESET` que nadie sabe explicar.

Este capítulo trata de lo que separa un ejemplo de un programa fiable: poner tú los límites de los mensajes (*framing*), **timeouts** en todo, entender cada error, la **contrapresión** y reutilizar conexiones. Al final lo juntarás en un pequeño protocolo de clave-valor.

## TCP es un flujo de bytes, no de mensajes

TCP (RFC 9293) entrega **una secuencia de bytes**, en orden y sin huecos, y nada más. No hay mensajes: si el emisor hace dos `send`, el receptor puede recibirlos en un `recv`, en tres, o partidos por cualquier sitio. Los límites dependen de cómo se trocearon los segmentos, de lo que había en la cola de recepción cuando el proceso leyó y del tamaño que pidió. Es como una tubería (*Sistemas operativos* 16), no como un buzón; UDP sí conserva los límites (capítulo 12).

Para verlo sin depender de la suerte, un servidor de prueba espera a que hayan llegado los 9 bytes de dos `sendall` (mira la cola con `MSG_PEEK`, que lee sin sacar) y luego pide 3 y el resto. Este ayudante, `servidor_de_prueba`, atiende **una** conexión en un hilo; lo usaré en todo el capítulo:

```python
import asyncio
import errno
import signal
import socket
import struct
import threading
import time

def servidor_de_prueba(atender):
    """Escucha en un puerto libre de localhost y atiende una conexión en un hilo."""
    srv = socket.create_server(("127.0.0.1", 0))
    srv.settimeout(5)

    def hilo():
        with srv:
            conexion, _ = srv.accept()
            with conexion:
                conexion.settimeout(5)
                try:
                    atender(conexion)
                except OSError:
                    pass                  # el cliente se fue antes de tiempo

    h = threading.Thread(target=hilo)
    h.start()
    return srv.getsockname(), h

recibido = {}

def lector(c):
    while len(c.recv(100, socket.MSG_PEEK)) < 9:
        time.sleep(0.01)
    recibido["primero"] = c.recv(3)
    recibido["resto"] = c.recv(100)

destino, hilo = servidor_de_prueba(lector)
with socket.create_connection(destino, timeout=5) as c:
    c.sendall(b"hola")
    c.sendall(b"mundo")
    hilo.join(timeout=5)
print(recibido["primero"])  # => b'hol'
print(recibido["resto"])  # => b'amundo'
```

Dos `send` se han convertido en «medio mensaje» y en «el final del primero pegado al segundo». Y al revés, un `sendall` grande llega en muchos trozos:

```python
trozos = []

def lector_grande(c):
    while datos := c.recv(1 << 20):       # pido hasta 1 MiB cada vez
        trozos.append(len(datos))

destino, hilo = servidor_de_prueba(lector_grande)
with socket.create_connection(destino, timeout=5) as c:
    c.sendall(b"x" * 1_000_000)
hilo.join(timeout=5)
print(sum(trozos))  # => 1000000
print(len(trozos) > 1)  # => True
```

Cuántos trozos salen depende de la máquina y del momento, por eso solo compruebo que son varios. En localhost con mensajes pequeños el problema casi nunca se ve, y por eso el código que supone «un `recv` = un mensaje» pasa las pruebas y falla en producción, con latencia y pérdidas de verdad.

## *Framing*: poner los límites tú

Si TCP no tiene mensajes, el protocolo de aplicación tiene que decir dónde acaba cada uno. Hay tres formas:

- **Delimitador**: el mensaje termina con una secuencia que no puede aparecer dentro, normalmente `\r\n`. Lo usan las cabeceras de HTTP/1.1, SMTP y Redis para sus líneas. Sencillo, pero hay que escapar el delimitador si aparece en los datos y no sabes cuánto reservar hasta encontrarlo.
- **Longitud prefijada**: el mensaje empieza con su longitud en un número de tamaño fijo, en orden de red (*Cómo funciona un ordenador* 2). Con eso el receptor sabe exactamente cuánto leer.
- **Cerrar la conexión**: el mensaje acaba cuando acaba el flujo. Era HTTP/1.0; obliga a una conexión por mensaje.

La longitud prefijada necesita una pieza que en el capítulo 3 no hacía falta: **leer exactamente n bytes**, llamando a `recv` hasta tenerlos. Y distinguir el fin normal del flujo (`recv` devuelve `b""`, el otro hizo `close` o `shutdown`) de un corte a mitad de mensaje:

```python
def recv_exacto(sock, n):
    partes = []
    while n:
        trozo = sock.recv(min(n, 1 << 16))
        if not trozo:
            raise ConnectionError("el otro extremo cerró a mitad de mensaje")
        partes.append(trozo)
        n -= len(trozo)
    return b"".join(partes)

def enviar_mensaje(sock, datos):
    sock.sendall(struct.pack("!I", len(datos)) + datos)

def recibir_mensaje(sock):
    (longitud,) = struct.unpack("!I", recv_exacto(sock, 4))
    return recv_exacto(sock, longitud)

mensajes = []

def eco_de_mensajes(c):
    for _ in range(3):
        mensajes.append(recibir_mensaje(c))

destino, hilo = servidor_de_prueba(eco_de_mensajes)
with socket.create_connection(destino, timeout=5) as c:
    for m in (b"hola", b"", b"z" * 200_000):
        enviar_mensaje(c, m)
    hilo.join(timeout=5)
print([len(m) for m in mensajes])  # => [4, 0, 200000]
```

Los protocolos reales combinan las tres ideas:

- **HTTP/1.1** (RFC 9112): cabeceras terminadas en `\r\n` y una línea vacía; el cuerpo, con `Content-Length` o con `Transfer-Encoding: chunked`: bloques precedidos de su longitud en hexadecimal, hasta uno de longitud 0, para respuestas cuyo tamaño no se conoce al empezar (capítulo 20).
- **Redis** (RESP): cada orden es un *array* de cadenas; `*2` dice «dos elementos» y `$3` «una cadena de 3 bytes», cada cosa en su línea.
- **PostgreSQL** (protocolo frontend/backend): cada mensaje es un byte de tipo y un entero de 4 bytes con la longitud, que se cuenta a sí mismo pero no al byte de tipo.

```python
def resp(*partes):
    salida = [b"*%d\r\n" % len(partes)]
    for p in partes:
        salida.append(b"$%d\r\n%s\r\n" % (len(p), p))
    return b"".join(salida)

def pg_consulta(sql):
    cuerpo = sql.encode() + b"\0"                  # cadena terminada en cero
    return b"Q" + struct.pack("!I", 4 + len(cuerpo)) + cuerpo

print(resp(b"GET", b"clave"))  # => b'*2\r\n$3\r\nGET\r\n$5\r\nclave\r\n'
print(pg_consulta("SELECT 1"))  # => b'Q\x00\x00\x00\rSELECT 1\x00'
```

El `\r` de PostgreSQL es el byte 13: 4 de la longitud más 9 de `SELECT 1\0`. RESP usa longitudes **y** `\r\n`: las longitudes admiten valores binarios; los `\r\n` lo hacen legible con `socat`.

Al escribir, el problema es simétrico: `send` copia en el *buffer* del kernel lo que **quepa** y puede devolver menos de lo pedido (capítulo 3); `sendall` repite hasta terminar. Y que vuelva no significa que los datos hayan llegado, solo que están en el kernel: si necesitas saber que el otro los **procesó**, el protocolo necesita una respuesta.

!!! nota "Nunca te fíes de una longitud que te manda otro"
    Un cliente malicioso (o con un fallo) puede anunciar 4 GB. Si reservas esa memoria o esperas a recibirla, te tumba con un paquete. Todo protocolo con longitud prefijada necesita un **máximo** y cerrar la conexión si se supera (`client_max_body_size` en nginx).

## Timeouts: los tres que necesitas

Un socket recién creado espera **para siempre**. Si el servidor no contesta, tu hilo (o tu petición de FastAPI) se queda bloqueado hasta que TCP se rinda, que puede ser nunca: una conexión establecida sin tráfico no caduca (salvo *keepalive*, capítulo 14). Todo cliente de red necesita tres límites:

1. **De conexión**: cuánto esperar al *handshake*. Sin él, manda el kernel. Lo medí en un namespace de red (`unshare -rn`, *Sistemas operativos* 23) con `netem loss 100%` en `lo`, para que ningún SYN llegue:

    ```text
    timeout=3: TimeoutError errno=None tras 3.0 s
    timeout=None: TimeoutError errno=ETIMEDOUT tras 133.9 s
    ```

    Con `timeout=3`, Python corta a los 3 s. Sin él, `connect` espera a que el kernel agote los 6 reintentos del SYN (`tcp_syn_retries`, `man 7 tcp`), doblando la espera cada vez, y falla con `ETIMEDOUT` a los dos minutos largos. En otros sistemas y versiones la cifra cambia; lo único fiable es tu propio límite.

2. **De lectura**: cuánto esperar **entre** dos datos. Es el que pone `settimeout` (o el `timeout` de `create_connection`, que vale para la conexión y para todas las operaciones siguientes).

3. **Total**: cuánto puede durar la operación entera. El de lectura no basta: un servidor que manda un byte cada poco nunca lo dispara. El plazo total se construye calculando el instante límite al empezar y poniendo como timeout, antes de cada `recv`, lo que quede:

```python
def recv_con_plazo(sock, n, fin):
    """Lee exactamente n bytes antes del instante fin (de time.monotonic)."""
    partes = []
    while n:
        queda = fin - time.monotonic()
        try:
            if queda <= 0:
                raise TimeoutError
            sock.settimeout(queda)
            trozo = sock.recv(n)
        except TimeoutError:
            raise TimeoutError("plazo total agotado") from None
        if not trozo:
            raise ConnectionError("el otro extremo cerró a mitad de mensaje")
        partes.append(trozo)
        n -= len(trozo)
    return b"".join(partes)

def goteo(c):                                     # 10 bytes, uno cada 0,1 s
    for _ in range(10):
        c.sendall(b".")
        time.sleep(0.1)

destino, hilo = servidor_de_prueba(goteo)
with socket.create_connection(destino, timeout=0.5) as c:
    print(recv_exacto(c, 10))  # => b'..........'
hilo.join(timeout=5)

destino, hilo = servidor_de_prueba(goteo)
with socket.create_connection(destino, timeout=0.5) as c:
    try:
        recv_con_plazo(c, 10, time.monotonic() + 0.35)
    except TimeoutError as e:
        print(e)  # => plazo total agotado
hilo.join(timeout=5)
```

Con un timeout de lectura de 0,5 s, `recv_exacto` tarda un segundo entero sin quejarse; con un servidor que gotea de verdad podría tardar horas (el ataque *slowloris* es lo mismo al revés: clientes que gotean para ocupar al servidor). En Python, `TimeoutError` es la misma clase que `socket.timeout` desde la 3.10. En las bibliotecas: `httpx` separa `connect`, `read`, `write` y `pool`; `requests` acepta `timeout=(conexión, lectura)` pero **no tiene total** ni pone ninguno por defecto. En asyncio, el total es `asyncio.timeout(...)` alrededor de toda la operación.

## Los errores y qué significan

Cada error de red cuenta algo distinto sobre lo que ha pasado. Python los convierte en subclases de `OSError` con su `errno` (*Sistemas operativos* 2):

| Error | Excepción de Python | Qué ha pasado |
|---|---|---|
| `ECONNREFUSED` | `ConnectionRefusedError` | Llegaste a la máquina, pero nadie escucha en ese puerto: su kernel respondió RST al SYN (capítulo 13) |
| `ETIMEDOUT` | `TimeoutError` | No contestó nadie: máquina apagada, cortafuegos que tira, ruta rota |
| `ECONNRESET` | `ConnectionResetError` | El otro extremo abortó la conexión (RST) con ella abierta |
| `EPIPE` | `BrokenPipeError` | Escribiste en una conexión que el otro ya cerró |
| `EADDRINUSE` | `OSError` | `bind` a un puerto que ya está en uso (capítulo 13: `SO_REUSEADDR`) |
| `EADDRNOTAVAIL` | `OSError` | La dirección no es de esta máquina, o no quedan puertos efímeros |

Los cuatro primeros, provocados en localhost:

```python
s = socket.socket()
s.bind(("127.0.0.1", 0))
puerto_libre = s.getsockname()[1]
s.close()                                         # nadie escucha ahí
try:
    socket.create_connection(("127.0.0.1", puerto_libre), timeout=2)
except ConnectionRefusedError as e:
    print(e.errno == errno.ECONNREFUSED)  # => True

def abortar(c):                                   # lee y cierra con RST
    c.recv(100)
    c.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("ii", 1, 0))

destino, hilo = servidor_de_prueba(abortar)
with socket.create_connection(destino, timeout=5) as c:
    c.sendall(b"hola")
    hilo.join(timeout=5)
    try:
        c.recv(100)
    except ConnectionResetError as e:
        print(e.errno == errno.ECONNRESET)  # => True

destino, hilo = servidor_de_prueba(lambda c: None)  # acepta y cierra sin leer
with socket.create_connection(destino, timeout=5) as c:
    hilo.join(timeout=5)
    c.sendall(b"primero")                         # sale bien: el kernel lo acepta
    time.sleep(0.1)                               # ...y el otro lado responde RST
    try:
        c.sendall(b"segundo")
    except (BrokenPipeError, ConnectionResetError) as e:
        print(e.errno in (errno.EPIPE, errno.ECONNRESET))  # => True

print(signal.getsignal(signal.SIGPIPE) == signal.SIG_IGN)  # => True
```

- `SO_LINGER` con tiempo 0 hace que `close` mande RST en vez de FIN (capítulo 13), como un proxy que corta por timeout.
- El **primer** `sendall` contra una conexión cerrada **funciona**: el kernel copia los datos y vuelve. El otro extremo responde RST y el error sale en la operación **siguiente**: `EPIPE` en Linux si ya había llegado el FIN (`CLOSE_WAIT`), `ECONNRESET` si no. Por eso compruebo los dos.
- Escribir en un socket roto envía además **SIGPIPE**, que por defecto mata al proceso (*Sistemas operativos* 7). Python lo ignora al arrancar (la última línea); en C hay que ignorarlo o usar `MSG_NOSIGNAL`.

Así nace el `ECONNRESET` más famoso: un cliente con *pool* reutiliza una conexión que el servidor (o un balanceador, o un NAT, capítulo 8) cerró por inactividad. La escritura «funciona» y la respuesta es un RST. Las bibliotecas serias reintentan **solo si la petición es idempotente**: no saben si el servidor llegó a procesarla.

`EADDRNOTAVAIL` tiene dos caras: `bind` a una IP que no es tuya y, más traicionera, **quedarse sin puertos efímeros**. La tupla de 5 elementos (capítulo 3) tiene que ser única, así que hacia un mismo destino caben tantas conexiones como puertos haya en `ip_local_port_range` (28.232 con el rango por defecto, `32768–60999`), contando las que esperan en `TIME_WAIT` (capítulo 13). Lo reproduje en un namespace con el rango reducido a 5 puertos: dos servidores escuchando y siete conexiones, seis al primero y una al segundo:

```bash
unshare -rn sh -c 'ip link set lo up
  sysctl -w net.ipv4.ip_local_port_range="40000 40004"; python3 puertos.py'
```

```text
net.ipv4.ip_local_port_range = 40000 40004
conectado desde ('127.0.0.1', 40002) a 40001
conectado desde ('127.0.0.1', 40004) a 40001
conectado desde ('127.0.0.1', 40003) a 40001
a 40001 -> OSError [Errno 99] Cannot assign requested address
a 40001 -> OSError [Errno 99] Cannot assign requested address
a 40001 -> OSError [Errno 99] Cannot assign requested address
conectado desde ('127.0.0.1', 40002) a 40000
```

Los servidores, con `bind` al puerto 0, se llevaron dos puertos del rango (40000 y 40001); quedaban tres, y la cuarta conexión falla. La séptima, a **otro** destino, reutiliza el 40002: la tupla es distinta. Es lo que le pasa a un servicio que abre una conexión por petición al mismo *upstream*: miles de `TIME_WAIT` y, de pronto, `Cannot assign requested address`.

## Reutilizar conexiones: los *pools*

Abrir una conexión cuesta un RTT de *handshake* (capítulo 13), uno o dos más de TLS (capítulo 22) y arrancar en *slow start* con la ventana mínima (capítulo 15). Lo medí en un namespace con 50 ms de RTT: veinte petición-respuesta pequeñas, con una conexión nueva cada vez y con la misma:

```bash
unshare -rn sh -c 'ip link set lo up; tc qdisc add dev lo root netem delay 25ms
  python3 reutilizar.py'
```

```text
20 peticiones, conexión nueva cada vez:  2006 ms
20 peticiones, la misma conexión:        1051 ms
```

Justo el doble: 2 RTT por petición frente a 1; con TLS, el triple. Por eso los clientes HTTP (`httpx.Client`, `requests.Session`) y los *drivers* de bases de datos mantienen un **pool** de conexiones abiertas que se prestan y se devuelven, con:

- **Tamaño máximo**, para no ahogar al servidor (PostgreSQL crea un proceso por conexión; *Bases de datos relacionales por dentro* 21).
- **Tiempo máximo de inactividad**, menor que el del servidor, el balanceador y los NAT del camino.
- **Comprobación o reintento** al sacar una conexión, por el `ECONNRESET` anterior.

Crear un `httpx.Client()` por petición en un *endpoint* de FastAPI tira todo esto a la basura: créalo una vez, en el *lifespan*.

## Atender a muchos clientes

El servidor de prueba atiende una sola conexión. Un servidor real tiene tres modelos (*Sistemas operativos* 20):

- **Un hilo (o proceso) por conexión**, con código bloqueante normal: sencillo y correcto hasta unos miles de conexiones, cuando pesan las pilas y los cambios de contexto. Es `socketserver.ThreadingTCPServer`, y PostgreSQL con procesos.
- **Un bucle de eventos** con `selectors` (`epoll` debajo): un hilo, sockets no bloqueantes y una máquina de estados por conexión.
- **`asyncio`**: el mismo bucle con corrutinas que se leen como código secuencial (*Python por dentro* 21). Es lo que usa uvicorn (*FastAPI por dentro* 2). Aquí, una llamada bloqueante congela a **todos** los clientes.

## Contrapresión

En asyncio, `writer.write(datos)` **nunca bloquea**: lo que el kernel no admite se guarda en un *buffer* de la aplicación, sin límite. Si el otro lee más despacio de lo que produces (un móvil con mala cobertura, un *proxy* atascado), tu proceso acumula memoria hasta morir. La solución es la **contrapresión** (*backpressure*): que el productor espere al consumidor. En asyncio es `await writer.drain()`, que suspende la corrutina mientras el *buffer* supere su límite alto (64 KiB por defecto):

```python
async def sin_contrapresion():
    liberar = asyncio.Event()

    async def no_leo(reader, writer):             # un cliente que nunca lee
        await liberar.wait()
        writer.close()

    srv = await asyncio.start_server(no_leo, "127.0.0.1", 0)
    puerto = srv.sockets[0].getsockname()[1]
    _, writer = await asyncio.open_connection("127.0.0.1", puerto)
    for _ in range(100):
        writer.write(b"x" * 250_000)              # 25 MB sin esperar a nadie
    acumulado = writer.transport.get_write_buffer_size()
    try:
        await asyncio.wait_for(writer.drain(), 0.5)
        espera = False
    except TimeoutError:
        espera = True                             # drain se queda esperando
    writer.transport.abort()
    liberar.set()
    srv.close()
    await srv.wait_closed()
    return acumulado, espera

acumulado, espera = asyncio.run(sin_contrapresion())
print(acumulado > 10_000_000)  # => True
print(espera)  # => True
```

Sin `drain`, más de 10 MB de los 25 se quedan en la memoria del proceso (el resto cupo en los *buffers* del kernel de los dos extremos). Con `drain`, la corrutina se queda esperando hasta que el otro lea. La regla: **tras cada `write`, `await drain()`**, con un plazo total para que un cliente que no lee no la retenga para siempre. Al leer, lo mismo: no aceptes más trabajo del que puedes procesar.

## Un protocolo de clave-valor

Junto todo en un servicio mínimo al estilo de Redis. Petición: cabecera de 9 bytes (operación `S`, `G` o `D` y las longitudes de clave y valor) seguida de la clave y el valor. Respuesta: 5 bytes (`+` o `-` y la longitud) y el valor. El servidor usa asyncio con `readexactly`, un máximo de longitud y `drain`, en un hilo con su propio bucle para que el cliente pueda ser bloqueante:

```python
PETICION = struct.Struct("!cII")                  # operación, long. clave, long. valor
RESPUESTA = struct.Struct("!cI")                  # estado, long. valor
MAXIMO = 1 << 20

async def atender_kv(reader, writer, datos):
    try:
        while True:
            try:
                op, lk, lv = PETICION.unpack(await reader.readexactly(PETICION.size))
            except asyncio.IncompleteReadError:
                return                            # el cliente cerró
            if lk + lv > MAXIMO:
                return                            # longitud absurda: cierro
            clave = await reader.readexactly(lk)
            valor = await reader.readexactly(lv)
            estado, salida = b"+", b""
            if op == b"S":
                datos[clave] = valor
            elif op == b"G" and clave in datos:
                salida = datos[clave]
            elif op == b"D" and clave in datos:
                del datos[clave]
            else:
                estado = b"-"
            writer.write(RESPUESTA.pack(estado, len(salida)) + salida)
            await writer.drain()
    finally:
        writer.close()

class ServidorKV:
    def __enter__(self):
        self.listo = threading.Event()
        self.hilo = threading.Thread(target=asyncio.run, args=(self._principal(),))
        self.hilo.start()
        self.listo.wait(5)
        return self

    async def _principal(self):
        datos = {}
        self.bucle, self.parar = asyncio.get_running_loop(), asyncio.Event()
        srv = await asyncio.start_server(
            lambda r, w: atender_kv(r, w, datos), "127.0.0.1", 0)
        self.direccion = srv.sockets[0].getsockname()
        self.listo.set()
        async with srv:
            await self.parar.wait()

    def __exit__(self, *excepcion):
        self.bucle.call_soon_threadsafe(self.parar.set)
        self.hilo.join(timeout=5)

class ClienteKV:
    def __init__(self, direccion, timeout=2):
        self.sock = socket.create_connection(direccion, timeout=timeout)
        self.sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)

    def _pedir(self, op, clave, valor=b""):
        self.sock.sendall(PETICION.pack(op, len(clave), len(valor)) + clave + valor)
        estado, lv = RESPUESTA.unpack(recv_exacto(self.sock, RESPUESTA.size))
        return estado == b"+", recv_exacto(self.sock, lv)

    def set(self, clave, valor):
        return self._pedir(b"S", clave, valor)[0]

    def get(self, clave):
        ok, valor = self._pedir(b"G", clave)
        return valor if ok else None

    def delete(self, clave):
        return self._pedir(b"D", clave)[0]

    def close(self):
        self.sock.close()
```

`TCP_NODELAY` desactiva Nagle (capítulo 14): cada petición sale en el acto, sin esperar al ACK de la anterior. Y el cliente envía la cabecera y los datos en un solo `sendall`, para no partir la petición en dos segmentos. Ahora, varios clientes a la vez desde hilos, un valor grande y un cliente que manda una longitud absurda:

```python
def escribir_muchas(direccion, prefijo):
    cliente = ClienteKV(direccion)
    for i in range(100):
        cliente.set(f"{prefijo}{i}".encode(), str(i).encode())
    cliente.close()

with ServidorKV() as servidor:
    hilos = [threading.Thread(target=escribir_muchas, args=(servidor.direccion, p))
             for p in "abc"]
    for h in hilos:
        h.start()
    for h in hilos:
        h.join(timeout=10)

    kv = ClienteKV(servidor.direccion)
    print(kv.get(b"b42"), kv.get(b"c99"))  # => b'42' b'99'
    print(kv.set(b"grande", bytes(300_000)), len(kv.get(b"grande")))  # => True 300000
    print(kv.delete(b"a0"), kv.delete(b"a0"), kv.get(b"a0"))  # => True False None
    kv.close()

    malo = socket.create_connection(servidor.direccion, timeout=2)
    malo.sendall(PETICION.pack(b"S", 4, 3_000_000_000))  # «te mando 3 GB»
    print(malo.recv(10))  # => b''
    malo.close()
```

El servidor no reserva los 3 GB ni espera a recibirlos: cierra, y el cliente lee `b""`, el fin del flujo. Los tres clientes de los hilos (300 peticiones) se atendieron en un solo hilo de servidor, intercalados por el bucle de eventos.

## Resumen

- TCP es un **flujo de bytes**: un `recv` puede traer medio mensaje o dos. El protocolo de aplicación pone los límites (*framing*): delimitador, longitud prefijada o cierre de conexión. HTTP/1.1, Redis y PostgreSQL combinan las dos primeras.
- Lee con un bucle hasta tener **exactamente** n bytes, y trata `b""` a mitad de mensaje como error. Escribe con `sendall`. Pon un **máximo** a toda longitud que venga de fuera.
- Todo cliente necesita **tres timeouts**: de conexión, de lectura y total. Sin el primero, Linux espera más de dos minutos; sin el último, un servidor que gotea te retiene para siempre.
- `ECONNREFUSED`: nadie escucha. `ETIMEDOUT`: nadie contesta. `ECONNRESET`: el otro abortó. `EPIPE`: escribiste tras el cierre (y SIGPIPE, que Python ignora). `EADDRNOTAVAIL`: dirección ajena o puertos efímeros agotados.
- **Reutiliza conexiones** con un *pool*: ahorra *handshakes*, TLS, *slow start* y puertos efímeros. Con un tiempo máximo de inactividad y reintentos solo para peticiones idempotentes.
- En asyncio, `write` nunca bloquea: **`await drain()`** tras cada escritura para tener contrapresión.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un compañero lee mensajes JSON separados por <code>\n</code> así: <code>for linea in sock.recv(4096).split(b"\n")</code>. En sus pruebas funciona. ¿Qué dos fallos tiene?</summary>

Supone que un `recv` trae mensajes completos, y TCP no lo garantiza:

1. Si un mensaje queda partido entre dos `recv`, el último trozo de la lista es medio JSON, y el `json.loads` falla (o, peor, el siguiente `recv` empieza con la otra mitad y también falla).
2. Si llega más de lo que cabe en 4096 bytes, o varios mensajes juntos, el código procesa algunos y pierde la parte que quedó para el siguiente `recv`, porque no la guarda.

La forma correcta es un *buffer* que acumula y solo entrega líneas completas:

```python
class LectorDeLineas:
    def __init__(self, sock):
        self.sock, self.pendiente = sock, b""

    def linea(self):
        while b"\n" not in self.pendiente:
            trozo = self.sock.recv(4096)
            if not trozo:
                raise ConnectionError("cierre a mitad de línea")
            self.pendiente += trozo
        linea, self.pendiente = self.pendiente.split(b"\n", 1)
        return linea

a, b = socket.socketpair()
a.sendall(b'{"n": 1}\n{"n"')
a.sendall(b': 2}\n')
lector = LectorDeLineas(b)
print(lector.linea(), lector.linea())  # => b'{"n": 1}' b'{"n": 2}'
a.close()
b.close()
```

`socket.makefile("rb").readline()` hace lo mismo por ti (con un límite de longitud si se lo pasas, que conviene). En asyncio, `reader.readline()` o `reader.readuntil()`.
</details>

<details class="ej" markdown="1">
<summary>2. Añade al <code>ClienteKV</code> un plazo total por operación, para que un servidor que contesta a cuentagotas no lo bloquee más de ese tiempo.</summary>

Basta con calcular el instante límite al empezar `_pedir` y usar `recv_con_plazo` en las dos lecturas (cabecera y valor), con el **mismo** límite:

```python
class ClienteKVConPlazo(ClienteKV):
    def __init__(self, direccion, plazo=1.0):
        super().__init__(direccion, timeout=plazo)
        self.plazo = plazo

    def _pedir(self, op, clave, valor=b""):
        fin = time.monotonic() + self.plazo
        self.sock.sendall(PETICION.pack(op, len(clave), len(valor)) + clave + valor)
        estado, lv = RESPUESTA.unpack(recv_con_plazo(self.sock, RESPUESTA.size, fin))
        return estado == b"+", recv_con_plazo(self.sock, lv, fin)

def lento(c):                                     # responde un byte cada 0,1 s
    c.recv(100)
    for byte in RESPUESTA.pack(b"+", 4) + b"hola":
        c.sendall(bytes([byte]))
        time.sleep(0.1)

destino, hilo = servidor_de_prueba(lento)
cliente = ClienteKVConPlazo(destino, plazo=0.3)
try:
    cliente.get(b"k")
except TimeoutError as e:
    print(e)  # => plazo total agotado
cliente.close()
hilo.join(timeout=5)
```

El `sendall` queda cubierto por el timeout del socket, que es el plazo entero. Un detalle importante: tras un timeout, la conexión queda en un estado desconocido (la respuesta abandonada puede llegar después y confundirse con la de la petición siguiente), así que hay que **cerrarla** y no devolverla nunca a un *pool*.
</details>

<details class="ej" markdown="1">
<summary>3. Dos servicios tuyos llaman a la misma API. A usa un <code>requests.Session()</code> global y, tras ratos sin tráfico, ve <code>ConnectionResetError</code> esporádicos. B hace <code>requests.get(url)</code> en cada petición y, con carga, ve <code>Cannot assign requested address</code>. Explica ambos y cómo lo arreglarías.</summary>

- **A** reutiliza conexiones, pero su *pool* no tiene tiempo máximo de inactividad: la API (o un balanceador, o un NAT del camino) cierra las que llevan un rato quietas. La siguiente petición escribe en una conexión muerta, la escritura «funciona» y la respuesta es un RST: `ECONNRESET`.
- **B** abre y cierra una conexión por petición. Cada cierre deja un `TIME_WAIT` de 60 s en el lado que cierra primero (capítulo 13), ocupando una tupla hacia el mismo `host:puerto`. Con cientos de peticiones por segundo, los ~28.000 puertos efímeros se agotan: `EADDRNOTAVAIL`. Además paga un *handshake* (y TLS) por petición.

Los dos tienen otro problema: `requests` no pone timeouts por defecto, así que una API colgada bloquea hilos hasta agotar el *pool* de hilos de FastAPI. El arreglo: un cliente compartido con *pool* (por ejemplo `httpx.AsyncClient` creado en el *lifespan*), con inactividad máxima menor que la del otro lado, timeouts de conexión, lectura y total, y reintento ante `ECONNRESET` en conexión reutilizada solo para peticiones idempotentes. Para confirmarlo, `ss -tan state time-wait | wc -l` en B y `ss -tn dst <ip>` en los dos (capítulo 25).
</details>
