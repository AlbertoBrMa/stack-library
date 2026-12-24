# Proxies, balanceadores y CDN

Cuando despliegas una API con FastAPI, casi nunca es uvicorn quien recibe la conexión del usuario. Delante hay un nginx, un balanceador de la nube o una CDN, a menudo varios en fila, y cada uno termina una conexión TCP y abre otra. De ahí salen preguntas muy reales: por qué `request.client.host` siempre vale `10.0.3.17`, de dónde sale un 502 que la aplicación no ha registrado o por qué un WebSocket se corta a los 60 segundos justos.

Vas a ver qué es un proxy y por qué hay uno delante de casi todo, escribir uno mínimo en Python que devuelve 502 y 504, comparar el balanceo de capa 4 y de capa 7, medir un *hash* consistente, hacer llegar la IP del cliente sin que nadie pueda falsificarla, ordenar los timeouts de la cadena y entender cómo una CDN acerca el contenido al usuario.

## Proxy de salida frente a proxy inverso

Un **proxy** es un intermediario: acepta la conexión de un cliente y abre otra hacia un servidor en su nombre. Lo que cambia es **a quién representa**:

- Un **proxy de salida** (*forward proxy*) representa a los **clientes**. Lo configura quien navega (`HTTPS_PROXY`, la red de la empresa). Con HTTPS, el cliente le pide `CONNECT servidor:443` y el proxy abre un túnel TCP por el que pasa el TLS cifrado: sabe a qué servidor vas, pero no qué pides.
- Un **proxy inverso** (*reverse proxy*) representa a los **servidores**. Lo pone quien publica el servicio, y el cliente no sabe que existe: para él, el proxy *es* el servidor. nginx delante de uvicorn, un balanceador o una CDN son proxies inversos.

![Diagrama de bloques con los dos tipos de proxy. A la izquierda, el proxy de salida, que elige el cliente: tres navegadores se conectan a un mismo proxy. En el centro, ese proxy se une por internet al proxy inverso de la derecha, que pone el servidor: nginx o una CDN, que reparte las peticiones entre uvicorn 1, uvicorn 2 y uvicorn 3.](figures/24-forward-reverse-proxy.svg "Proxy de salida y proxy inverso")

En los dos casos hay **dos conexiones TCP** distintas, con su handshake, su ventana de congestión (capítulo 15) y sus timeouts. Un proxy no deja pasar paquetes como un router (capítulo 7): lee bytes de un socket y los escribe en otro. Por eso puede leerlos, cambiarlos, guardarlos o contestar él mismo.

## Por qué hay un nginx delante de uvicorn

Uvicorn sabe servir HTTP, así que la pregunta es razonable. Un proxy inverso hace mejor varias cosas que no conviene repetir en cada aplicación (el lado de la aplicación está en *FastAPI por dentro*, capítulo 26):

- **Terminar TLS** (capítulo 22): guarda y renueva los certificados y negocia HTTP/2 o HTTP/3 con los navegadores; detrás habla HTTP/1.1 en claro por la red interna.
- **Servir ficheros estáticos** con `sendfile` (*Sistemas operativos*, capítulo 20), sin pasar por Python.
- **Proteger a la aplicación de los clientes lentos**. Un móvil con mala cobertura puede tardar segundos en enviar un cuerpo o en leer la respuesta, y mientras tanto ocuparía un hueco de la aplicación. nginx, por defecto, almacena la petición completa antes de pasarla (`proxy_request_buffering on`) y la respuesta completa antes de soltar a la aplicación (`proxy_buffering on`): la aplicación despacha en milisegundos y es nginx quien aguanta al cliente lento.
- **Poner límites** (tamaño del cuerpo, `client_max_body_size`, 1 MB por defecto; conexiones o peticiones por IP), **repartir** entre varios procesos o máquinas y **registrar** los accesos en un solo sitio.

El precio es una pieza más en la cadena, con sus propios errores. El más famoso es el 502, y lo vas a fabricar tú.

## Un proxy inverso mínimo

Un proxy inverso de HTTP/1.1 lee la cabecera de la petición, abre una conexión con el servidor de detrás (el *upstream*, en la jerga de nginx), reenvía la petición con algún cambio y copia la respuesta de vuelta. Este usa `asyncio` (*Python por dentro*, capítulo 21) y, para simplificar, pide `Connection: close` al *upstream* y copia hasta que se cierre:

```python
import asyncio
import socket


async def copiar(lector, escritor):
    try:
        while datos := await lector.read(65536):
            escritor.write(datos)
            await escritor.drain()          # contrapresión (capítulo 16)
    except (ConnectionError, asyncio.CancelledError):
        pass


class Proxy:
    def __init__(self, upstream, t_conexion=1.0, t_respuesta=1.0):
        self.upstream = upstream            # (host, puerto) de la aplicación
        self.t_conexion = t_conexion
        self.t_respuesta = t_respuesta

    async def error(self, escritor, codigo, texto):
        escritor.write(f"HTTP/1.1 {codigo} {texto}\r\nContent-Length: 0\r\n"
                       "Connection: close\r\n\r\n".encode())
        await escritor.drain()
        escritor.close()

    async def atender(self, lector, escritor):
        ip_cliente = escritor.get_extra_info("peername")[0]
        try:
            cabecera = await asyncio.wait_for(lector.readuntil(b"\r\n\r\n"), 5)
        except (asyncio.IncompleteReadError, asyncio.LimitOverrunError, TimeoutError):
            escritor.close()
            return
        lineas = cabecera.split(b"\r\n")[:-2]
        quitar = (b"connection:", b"x-forwarded-for:")
        lineas = [lineas[0]] + [l for l in lineas[1:] if not l.lower().startswith(quitar)]
        lineas += [b"X-Forwarded-For: " + ip_cliente.encode(), b"Connection: close"]
        try:
            up_lector, up_escritor = await asyncio.wait_for(
                asyncio.open_connection(*self.upstream), self.t_conexion)
        except (OSError, TimeoutError):
            await self.error(escritor, 502, "Bad Gateway")       # no hay nadie detrás
            return
        up_escritor.write(b"\r\n".join(lineas) + b"\r\n\r\n")
        subida = asyncio.create_task(copiar(lector, up_escritor))   # cuerpo, si lo hay
        try:
            primero = await asyncio.wait_for(up_lector.read(65536), self.t_respuesta)
        except TimeoutError:
            primero = None
        if not primero:
            subida.cancel()
            up_escritor.close()
            if primero is None:
                await self.error(escritor, 504, "Gateway Timeout")  # no contesta a tiempo
            else:
                await self.error(escritor, 502, "Bad Gateway")      # cerró sin responder
            return
        escritor.write(primero)
        await copiar(up_lector, escritor)
        subida.cancel()
        up_escritor.close()
        escritor.close()
```

**502 Bad Gateway** significa «el de detrás no me ha dado una respuesta válida»: nadie escuchaba (`ECONNREFUSED`) o cerró sin contestar. **504 Gateway Timeout**: «el de detrás no ha contestado a tiempo». Los dos los genera **el proxy**, por eso no aparecen en los registros de tu aplicación (semántica en el RFC 9110, secciones 15.6.3 y 15.6.5; el detalle de HTTP, en el libro previsto *HTTP y APIs*).

Para probarlo: una aplicación que contesta repitiendo el `X-Forwarded-For` que recibe, otra que lee la petición y nunca contesta, y un puerto donde no escucha nadie. El cliente manda además una cabecera `X-Forwarded-For` inventada:

```python
async def app_buena(lector, escritor):
    cabecera = (await lector.readuntil(b"\r\n\r\n")).decode()
    xff = [l for l in cabecera.split("\r\n") if l.lower().startswith("x-forwarded-for")]
    cuerpo = f"hola; {xff[0]}".encode()
    escritor.write(b"HTTP/1.1 200 OK\r\nContent-Length: %d\r\n\r\n" % len(cuerpo) + cuerpo)
    await escritor.drain()
    escritor.close()


async def app_muda(lector, escritor):
    await lector.readuntil(b"\r\n\r\n")
    await lector.read()                     # espera a que el proxy se canse y cierre
    escritor.close()


def puerto_libre():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


async def escenario(aplicacion):
    servidores = []
    if aplicacion is None:
        upstream = ("127.0.0.1", puerto_libre())
    else:
        servidores.append(await asyncio.start_server(aplicacion, "127.0.0.1", 0))
        upstream = servidores[0].sockets[0].getsockname()[:2]
    proxy = await asyncio.start_server(Proxy(upstream, t_respuesta=0.3).atender, "127.0.0.1", 0)
    servidores.append(proxy)
    try:
        lector, escritor = await asyncio.open_connection(*proxy.sockets[0].getsockname()[:2])
        escritor.write(b"GET / HTTP/1.1\r\nHost: api.test\r\nX-Forwarded-For: 6.6.6.6\r\n\r\n")
        respuesta = await asyncio.wait_for(lector.read(), 5)
        escritor.close()
        return respuesta.decode().splitlines()
    finally:
        for s in servidores:
            s.close()
            await s.wait_closed()


bien = asyncio.run(escenario(app_buena))
print(bien[0])  # => HTTP/1.1 200 OK
print(bien[-1])  # => hola; X-Forwarded-For: 127.0.0.1
print(asyncio.run(escenario(None))[0])  # => HTTP/1.1 502 Bad Gateway
print(asyncio.run(escenario(app_muda))[0])  # => HTTP/1.1 504 Gateway Timeout
```

La aplicación recibió `127.0.0.1`, no el `6.6.6.6` inventado: el proxy **sustituyó** la cabecera por la IP real del socket (lo verás en la sección sobre la IP del cliente). Con el proxy arrancado en el puerto 8080 y apuntando a un 8000 vacío, esto es lo que ve `curl`:

```bash
curl -sv http://127.0.0.1:8080/api/pedidos
```

```text
*   Trying 127.0.0.1:8080...
* Established connection to 127.0.0.1 (127.0.0.1 port 8080) from 127.0.0.1 port 37292
* using HTTP/1.x
> GET /api/pedidos HTTP/1.1
> Host: 127.0.0.1:8080
> User-Agent: curl/8.23.0
> Accept: */*
>
* Request completely sent off
< HTTP/1.1 502 Bad Gateway
< Content-Length: 0
< Connection: close
<
* shutting down connection #0
```

La conexión con el proxy **funcionó**: lo que falló fue la de detrás. nginx lo cuenta en su `error.log` con frases como `connect() failed (111: Connection refused) while connecting to upstream` (111 es `ECONNREFUSED` en Linux) o `upstream prematurely closed connection`.

## Balanceo en capa 4 y en capa 7

Un **balanceador** es un proxy inverso con varios *upstream* y una regla para elegir. Lo que más los distingue es **cuánto leen**:

| | Capa 4 (transporte) | Capa 7 (aplicación) |
|---|---|---|
| Ve | IP y puertos, bytes opacos | método, ruta, cabeceras, *cookies* |
| Decide | una vez por conexión | en cada petición |
| TLS | lo deja pasar (o lo termina sin mirar) | lo termina para leer HTTP |
| Puede | repartir conexiones, ver si el puerto abre | enrutar `/api` y `/static` aparte, reintentar, añadir cabeceras, dar 502/504 |
| Ejemplos | IPVS, AWS NLB, HAProxy `mode tcp` | nginx, Envoy, HAProxy `mode http`, AWS ALB |

El de capa 4 es más barato y sirve para cualquier protocolo (PostgreSQL, Redis, QUIC), pero decide por conexión: con HTTP/2, donde un navegador mete todas sus peticiones en una sola conexión (capítulo 20), todas van a la misma máquina. El de capa 7 reparte petición a petición.

## Algoritmos de reparto

*Round robin* da uno a cada uno, en orden (`itertools.cycle(nodos)`); es justo si todas las peticiones cuestan lo mismo, cosa que casi nunca pasa. **Menos conexiones** elige al que tiene menos activas (`min(activas, key=activas.get)`) y se adapta solo: una máquina atascada acumula conexiones y deja de recibir.

A veces interesa que la **misma clave** (un usuario, una URL) vaya siempre al **mismo nodo**, porque ese nodo tiene su caché caliente. Lo obvio es `hash(clave) % N`, pero al pasar de 4 a 5 nodos el resto cambia para casi todas las claves: con una caché, es vaciarla de golpe. El ***hash* consistente** (Karger y otros, 1997, la base de las primeras CDN) coloca nodos y claves en un mismo **anillo** de valores de *hash*, y cada clave va al primer nodo que encuentra avanzando. Al añadir un nodo solo se mueven las claves del tramo que el nuevo corta. Cada nodo aparece muchas veces en el anillo (**nodos virtuales**) para repartir mejor. Uso SHA-256 y no `hash()`, que para cadenas cambia entre ejecuciones de Python: todas las máquinas del balanceador tienen que repartir igual.

```python
import bisect
import hashlib
from collections import Counter


def h(texto):
    return int.from_bytes(hashlib.sha256(texto.encode()).digest()[:8], "big")


class Anillo:
    def __init__(self, nodos, virtuales=100):
        self.virtuales = virtuales
        self.puntos = []                    # [(hash, nodo)] ordenados
        for nodo in nodos:
            self.anadir(nodo)

    def anadir(self, nodo):
        for i in range(self.virtuales):
            bisect.insort(self.puntos, (h(f"{nodo}#{i}"), nodo))

    def nodo(self, clave):
        i = bisect.bisect(self.puntos, (h(clave),))   # el primer punto que no es menor
        return self.puntos[i % len(self.puntos)][1]   # el anillo da la vuelta


claves = [f"usuario-{i}" for i in range(10_000)]
cuatro = ["app1", "app2", "app3", "app4"]
cinco = cuatro + ["app5"]
print(sum(cuatro[h(c) % 4] != cinco[h(c) % 5] for c in claves))  # => 7986

anillo = Anillo(cuatro)
antes = {c: anillo.nodo(c) for c in claves}
anillo.anadir("app5")
despues = {c: anillo.nodo(c) for c in claves}
movidas = [c for c in claves if antes[c] != despues[c]]
print(len(movidas))  # => 1902
print({despues[c] for c in movidas})  # => {'app5'}
print(sorted(Counter(despues.values()).values()))  # => [1902, 1976, 1978, 2030, 2114]
```

Con el módulo se mueven 7.986 de 10.000 claves (el 80 %). Con el anillo, 1.902, cerca de 1/5, y **todas al nodo nuevo**: ninguna salta entre nodos viejos. nginx lo ofrece con `hash $request_uri consistent` y HAProxy con `hash-type consistent`; Cassandra y DynamoDB reparten sus particiones con la misma idea.

## Comprobaciones de salud

Para no mandar tráfico a una máquina caída, las comprobaciones **pasivas** observan el tráfico real: si las conexiones a un nodo fallan, se aparta un rato (en nginx, `max_fails=1` y `fail_timeout=10s` por defecto). Las **activas** preguntan cada pocos segundos: abrir TCP (capa 4) solo demuestra que el proceso escucha; pedir `GET /salud` y esperar un 200 (capa 7) demuestra algo más.

Dos trampas. Un `/salud` que comprueba la base de datos hace que, si esta cae, **todos** los nodos se declaren enfermos a la vez y el balanceador se quede sin nadie: por eso se separa «estoy vivo» de «estoy listo» (las sondas *liveness* y *readiness* de Kubernetes, en el libro previsto *Kubernetes*). Y al desplegar, el proceso que se para debe dejar de declararse listo **antes** de cerrar.

## La IP del cliente

Detrás de un proxy, la IP de origen del socket que ve tu aplicación es **la del proxy**. Para que la aplicación conozca al cliente, el proxy se lo dice de una de tres formas:

- **`X-Forwarded-For`**: cabecera no estandarizada pero universal. Cada proxy **añade** al final la IP de quien le conectó: `cliente, proxy1, proxy2`. Su prima `X-Forwarded-Proto` dice si el cliente llegó por HTTPS.
- **`Forwarded`** (RFC 7239): la versión estándar, `Forwarded: for=192.0.2.60;proto=https`, menos usada.
- **PROXY protocol** (de HAProxy): para balanceadores de **capa 4**, que no entienden HTTP y no pueden añadir cabeceras. Antes del primer byte del cliente escriben una línea en el flujo TCP, y el servidor (configurado para esperarla, como `listen 443 proxy_protocol` en nginx) la lee y la quita:

```python
linea = b"PROXY TCP4 198.51.100.23 203.0.113.10 51234 443\r\n"
_, familia, origen, destino, p_origen, p_destino = linea.decode().split()
print(familia, origen, int(p_origen))  # => TCP4 198.51.100.23 51234
```

La regla de oro: **esas cabeceras las puede escribir cualquiera**. Un cliente que llega directamente a tu aplicación puede mandar `X-Forwarded-For: 127.0.0.1` y saltarse un límite por IP. Solo se aceptan si la conexión viene de un proxy **de confianza**, y entonces se recorre la lista **de derecha a izquierda** (lo de la derecha lo escribieron tus proxies; lo de la izquierda, quien fuera) hasta la primera IP que no sea de un proxy propio:

```python
import ipaddress


def ip_cliente(ip_socket, xff, de_confianza):
    redes = [ipaddress.ip_network(r) for r in de_confianza]

    def confiable(ip):
        return any(ipaddress.ip_address(ip) in red for red in redes)

    if not confiable(ip_socket):            # no viene de un proxy propio
        return ip_socket
    saltos = [s.strip() for s in xff.split(",")] if xff else []
    for ip in reversed(saltos):
        if not confiable(ip):
            return ip
    return saltos[0] if saltos else ip_socket


propios = ["10.0.0.0/8"]
# Desde el balanceador (10.0.3.17); el cliente intentó colar 127.0.0.1
print(ip_cliente("10.0.3.17", "127.0.0.1, 198.51.100.23, 10.0.5.2", propios))  # => 198.51.100.23
# Un atacante conecta directamente con la cabecera inventada: se ignora
print(ip_cliente("203.0.113.99", "127.0.0.1", propios))  # => 203.0.113.99
```

Es lo que hace uvicorn con `--proxy-headers` (activado por defecto) y `--forwarded-allow-ips`, que según su ayuda vale por defecto `127.0.0.1,::1`: solo se fía de un proxy en la misma máquina. Si nginx va en otro contenedor, tendrás que darle su dirección; `*` solo es seguro si **nadie** puede llegar a uvicorn sin pasar por el proxy.

## Timeouts encadenados

Cada salto tiene sus timeouts, y si no están **ordenados** salen errores que nadie entiende. Una cadena típica, con sus valores por defecto:

| Salto | Timeout | Por defecto |
|---|---|---|
| Cliente HTTP | total de la petición | `requests`: ninguno si no lo pasas |
| CDN (Cloudflare) | esperar al origen | 100 s (error 524) |
| Balanceador (AWS ALB) | conexión inactiva | 60 s |
| nginx | `proxy_connect_timeout`, `proxy_read_timeout` | 60 s cada uno |
| uvicorn | `--timeout-keep-alive` (conexión inactiva) | 5 s |
| PostgreSQL | `statement_timeout` | sin límite |

Primera regla: **hacia dentro, cada vez más cortos**. Si la consulta puede tardar 120 s y nginx corta a los 60, el usuario recibe un **504** mientras la base de datos sigue trabajando para nadie. Mejor que la aplicación corte antes y devuelva un error con sentido.

Segunda, más sutil: **la conexión inactiva la debe cerrar el de dentro después que el de fuera**. El balanceador reutiliza sus conexiones con uvicorn (keep-alive). Si uvicorn las cierra a los 5 s y el balanceador las guarda 60, tarde o temprano el balanceador enviará una petición justo cuando uvicorn está cerrando esa conexión: recibe un cierre sin respuesta, y el usuario ve un **502** esporádico sin rastro en la aplicación. La documentación de AWS recomienda que el keep-alive de la aplicación sea **mayor** que el tiempo de inactividad del balanceador; con uvicorn, por ejemplo, `--timeout-keep-alive 65`.

## WebSockets y conexiones largas

Un WebSocket (*FastAPI por dentro*, capítulo 21) empieza como una petición HTTP/1.1 con `Upgrade: websocket` y después la conexión TCP se convierte en un canal bidireccional que puede durar horas. Para el proxy, eso supone tres cosas. Tiene que **reenviar el `Upgrade`**: `Upgrade` y `Connection` son cabeceras *hop-by-hop*, que cada proxy consume, y en nginx hay que pedir `proxy_http_version 1.1` y pasarlas a mano. Sus **timeouts de inactividad** cortan un chat sin mensajes a los 60 s: la aplicación debe enviar *pings* más a menudo que el timeout más corto de la cadena. Y los **despliegues** matan las conexiones abiertas: el cliente debe saber reconectar. Las respuestas en *streaming* y los *Server-Sent Events* necesitan además que el proxy **no** las almacene (`proxy_buffering off`), o el usuario lo recibirá todo de golpe al final.

## CDN: acercar el contenido

La luz en la fibra pone un suelo a la latencia (capítulo 1): Madrid y Sídney están a unos 17.600 km en línea recta, al menos 175 ms de ida y vuelta, y una página nueva necesita varios viajes (DNS, TCP, TLS, HTTP). Una **CDN** (red de distribución de contenidos) son cientos de puntos de presencia con proxies inversos delante de tu servidor de origen. Para llevar a cada usuario al más cercano hay dos técnicas, y desde esta máquina se ven las dos:

- **DNS geográfico**: el servidor autoritativo responde una IP distinta según dónde esté quien pregunta (el resolutor, o la subred del cliente si la manda con EDNS Client Subnet, RFC 7871). Wikipedia lo hace así, con un TTL corto para poder cambiar de destino deprisa:

```bash
dig es.wikipedia.org
```

```text
;; ANSWER SECTION:
es.wikipedia.org.	7152	IN	CNAME	dyna.wikimedia.org.
dyna.wikimedia.org.	127	IN	A	185.15.58.224
```

- **Anycast** (capítulo 10): la misma IP se anuncia por BGP desde todos los puntos, y el enrutamiento lleva cada paquete al más cercano según BGP. Cloudflare lo usa para todo, incluido `1.1.1.1`, que dice qué centro te atiende:

```bash
curl -s https://1.1.1.1/cdn-cgi/trace
```

```text
fl=1383f9
h=1.1.1.1
visit_scheme=https
colo=MAD
http=http/2
loc=ES
tls=TLSv1.3
…
```

(Recortada: he quitado las líneas con mi IP pública y el agente de usuario.) La misma `1.1.1.1` que se usa en Tokio me la contesta una máquina de Madrid (`colo=MAD`).

El otro papel de la CDN es la **caché en el borde**: si el origen lo permite con `Cache-Control` (`max-age` para el navegador, `s-maxage` para cachés compartidas, `private` para «solo el navegador»; RFC 9111, a fondo en *HTTP y APIs*), el punto de presencia sirve la copia sin preguntar al origen:

```bash
curl -sI https://www.wikipedia.org/
```

```text
HTTP/2 200
date: Wed, 02 Dec 2026 07:10:24 GMT
cache-control: s-maxage=86400, must-revalidate, max-age=3600
server: ATS/9.2.16
age: 45611
x-cache: cp6016 miss, cp6001 hit/610283
x-cache-status: hit-front
content-length: 122259
…
```

(Recortada; pedida a las 19:50 hora peninsular.) La copia lleva casi 13 horas guardada (`age: 45611` segundos, por eso `date` es de la mañana); la CDN puede guardarla un día y el navegador una hora. `x-cache` cuenta su paso por dos capas de caché: falló en `cp6016` y acertó en `cp6001`, que la ha servido 610.283 veces. Por la numeración de Wikimedia, su centro 6 es el de Marsella, lo que cuadra con los 44 ms de `ping` desde España; los servidores de origen están en Estados Unidos. En Cloudflare, el equivalente es `cf-cache-status: HIT` y un `cf-ray` que acaba en el código del centro (`…-MAD`).

Lo que no se puede guardar (una API personalizada) también gana: el TLS se termina en el borde, a pocos milisegundos, y la CDN reutiliza conexiones calientes con el origen, con la ventana de congestión ya abierta (capítulo 15). El precio: la CDN ve el tráfico en claro (con **tu** certificado), y aparecen problemas nuevos, como contenido viejo tras un despliegue (hay que purgar o versionar los nombres, `app.3f9a1c.js`) o una respuesta personal marcada por error como cacheable.

## Resumen

- Un **proxy** termina una conexión TCP y abre otra. El **de salida** representa a los clientes; el **inverso** (nginx, balanceadores, CDN), a los servidores.
- nginx delante de uvicorn termina TLS, sirve estáticos, absorbe a los clientes lentos, pone límites y reparte.
- **502**: el *upstream* no respondió bien (rechazó la conexión o cerró). **504**: no respondió a tiempo. Los genera el proxy.
- Capa **4** reparte conexiones sin entender el protocolo; capa **7** entiende HTTP y decide por petición.
- Con *hash* consistente, añadir un nodo mueve ~1/N de las claves, todas al nuevo; con el módulo, casi todas.
- `X-Forwarded-For`, `Forwarded` o PROXY protocol: solo si la conexión viene de un proxy de confianza, leyendo de derecha a izquierda.
- Timeouts más cortos hacia dentro, y keep-alive del de dentro más largo que el del de fuera.
- Una **CDN** acerca el contenido con DNS geográfico o anycast, cachea en el borde y termina TLS cerca del usuario.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Tu API detrás de nginx devuelve de vez en cuando un 502, pero FastAPI no registra ningún error ni ninguna petición en ese instante. ¿Qué causas hay y cómo las distingues?</summary>

Si la aplicación no registra nada, la petición no llegó a ejecutarse: el 502 lo fabricó nginx. Causas típicas:

- **Nadie escuchaba**: un reinicio o un despliegue sin cierre ordenado. nginx dice `connect() failed (111: Connection refused)`.
- **El proceso murió a mitad** (OOM, un *worker* que cae): `upstream prematurely closed connection`.
- **La carrera del keep-alive**: nginx reutiliza una conexión justo cuando uvicorn la cierra por inactividad (5 s por defecto). Es la más esporádica: solo afecta a conexiones que llevaban unos segundos quietas. Se arregla con un keep-alive de uvicorn mayor que el del proxy, o dejando que nginx reintente (`proxy_next_upstream` reintenta por defecto los errores de conexión, salvo en peticiones no idempotentes).

El `error.log` de nginx a esa hora dice cuál fue.
</details>

<details class="ej" markdown="1">
<summary>2. Amplía el proxy de la sección «Un proxy inverso mínimo» para repartir entre varios <i>upstream</i> con <i>round robin</i> y, si la conexión con uno falla, probar el siguiente antes de devolver un 502.</summary>

Basta con sustituir la conexión con el *upstream* por un método que recorra la lista empezando por el turno actual:

```python
import itertools


class Balanceador(Proxy):
    def __init__(self, upstreams, **kw):
        super().__init__(upstreams[0], **kw)
        self.upstreams = upstreams
        self.turno = itertools.cycle(range(len(upstreams)))

    async def conectar(self):
        primero = next(self.turno)
        for i in range(len(self.upstreams)):
            destino = self.upstreams[(primero + i) % len(self.upstreams)]
            try:
                return await asyncio.wait_for(asyncio.open_connection(*destino), self.t_conexion)
            except (OSError, TimeoutError):
                continue                    # caído: prueba el siguiente
        raise ConnectionError("ningún upstream disponible")
```

En `atender`, llama a `self.conectar()` en lugar de `asyncio.open_connection(*self.upstream)`; `ConnectionError` es subclase de `OSError`, así que el 502 sale igual. Reintentar **la conexión** es siempre seguro, porque la petición no ha salido. Reintentar una petición ya enviada solo lo es si es idempotente: un `POST` de un pago repetido son dos pagos, y por eso nginx no reintenta `POST` salvo que se lo pidas.
</details>

<details class="ej" markdown="1">
<summary>3. Tu API corre en un contenedor detrás de un nginx en otro contenedor (red <code>172.18.0.0/16</code>). Los registros muestran siempre <code>172.18.0.5</code> y el límite por IP bloquea a todos los usuarios a la vez. ¿Qué pasa y cómo lo arreglas sin abrir un agujero?</summary>

`172.18.0.5` es nginx: la conexión con uvicorn la abre él. nginx manda `X-Forwarded-For` (si tiene `proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for`), pero uvicorn solo se fía de esa cabecera si la conexión viene de `--forwarded-allow-ips`, que por defecto es `127.0.0.1,::1`. Como nginx está en otra IP, uvicorn la ignora, y el limitador ve a todo el mundo como un solo cliente.

La solución es fiarse **solo** de nginx: `--forwarded-allow-ips 172.18.0.5` (o la subred de esa red de Docker, si la IP cambia). No pongas `*` si el puerto de uvicorn está publicado al exterior (`-p 8000:8000`): cualquiera podría conectar directamente con un `X-Forwarded-For` inventado y saltarse el límite. Y recuerda que ni siquiera la IP real es una identidad: detrás de un CGNAT (capítulo 8) hay miles de usuarios con la misma.
</details>
