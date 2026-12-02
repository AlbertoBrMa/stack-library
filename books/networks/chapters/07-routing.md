# Enrutamiento

Tu máquina sabe entregar un paquete a la puerta de enlace (capítulo 6), pero el router de casa tampoco conoce el destino final: se lo pasa al de tu proveedor, y así una docena de veces. Cada router decide **solo el siguiente salto**, mirando su propia tabla, sin saber el camino completo. Que de millones de decisiones locales salga un camino que funciona es lo que llamamos **enrutamiento**.

Verás la tabla de rutas y la regla del prefijo más largo, el TTL, ICMP, cómo funciona `traceroute` y por qué enseña asteriscos, qué pasa cuando un paquete no cabe en un enlace y cómo aprenden los routers sus rutas.

## La tabla de rutas

Cada máquina con IP, no solo los routers, tiene una **tabla de rutas**: una lista de prefijos, cada uno con el siguiente salto y la interfaz de salida. Esta es la de mi máquina:

```bash
ip route
```

```text
default via 192.168.0.1 dev enp5s0 proto dhcp src 192.168.0.206 metric 100
172.17.0.0/16 dev docker0 proto kernel scope link src 172.17.0.1
172.18.0.0/16 dev br-8e4da17b0165 proto kernel scope link src 172.18.0.1 linkdown
…
192.168.0.0/24 dev enp5s0 proto kernel scope link src 192.168.0.206 metric 100
```

- `default` es `0.0.0.0/0`, la **ruta por defecto**, que encaja con todo; `via` es el siguiente salto y `proto dhcp`, que la puso el cliente DHCP (capítulo 6).
- Las `proto kernel scope link` las crea el kernel al asignar una dirección: redes **directamente conectadas**, sin `via`.
- `src` es el origen por defecto; `metric`, la preferencia entre rutas al mismo prefijo (menor gana); `linkdown`, un *bridge* sin contenedores.

Esa es la tabla `main`; Linux tiene más tablas y reglas para elegir entre ellas (`ip rule`), que usan las VPN. Y `ip route get <destino>` dice qué ruta usaría el kernel.

## La regla del prefijo más largo

Un destino puede encajar en varias rutas a la vez. `172.17.0.5` encaja con `172.17.0.0/16` y también con `default`. ¿Cuál gana? La regla de todos los routers IP (RFC 1812) es la **coincidencia del prefijo más largo** (*longest prefix match*): gana la ruta **más específica**, la que fija más bits.

Una ruta con más bits describe menos direcciones, así que es información más precisa; la ruta por defecto, con 0 bits, solo se usa cuando no hay nada mejor. (Lo comprobé en un namespace de red con cuatro rutas solapadas, `default`, `/8`, `/16` y `/24`, e `ip route get` eligió siempre la más larga.) Con `ipaddress`:

```python
import ipaddress

TABLA = [
    ("0.0.0.0/0", "192.168.0.1", "enp5s0"),
    ("192.168.0.0/24", None, "enp5s0"),
    ("172.17.0.0/16", None, "docker0"),
    ("10.0.0.0/8", "10.8.0.1", "tun0"),
    ("10.20.0.0/16", "10.8.0.2", "tun0"),
]
RUTAS = [(ipaddress.ip_network(p), salto, dev) for p, salto, dev in TABLA]

def busca(destino):
    d = ipaddress.ip_address(destino)
    candidatas = [r for r in RUTAS if d in r[0]]
    red, salto, dev = max(candidatas, key=lambda r: r[0].prefixlen)
    return str(red), salto or destino, dev

print(busca("1.1.1.1"))  # => ('0.0.0.0/0', '192.168.0.1', 'enp5s0')
print(busca("192.168.0.50"))  # => ('192.168.0.0/24', '192.168.0.50', 'enp5s0')
print(busca("10.1.2.3"))  # => ('10.0.0.0/8', '10.8.0.1', 'tun0')
print(busca("10.20.9.9"))  # => ('10.20.0.0/16', '10.8.0.2', 'tun0')
```

Recorrer la lista vale para cinco rutas, pero un router de internet tiene más de un millón de prefijos y decide en nanosegundos. Linux usa un árbol de prefijos comprimido (*LC-trie*, `net/ipv4/fib_trie.c`), y los routers grandes, memorias TCAM que comparan con todas las entradas a la vez. La consecuencia práctica: **una ruta más específica siempre gana**. Así «capturan» todo el tráfico algunas VPN sin borrar tu ruta por defecto (añaden `0.0.0.0/1` y `128.0.0.0/1`), y así hacen daño ciertos incidentes de BGP (capítulo 10).

## El TTL: un contador contra los bucles

Si dos routers se equivocan y se apuntan el uno al otro, el paquete rebotaría entre ellos para siempre, hasta saturar el enlace. IP se defiende con el campo **TTL** (*Time To Live*) de la cabecera (capítulo 5).

El emisor pone un valor inicial (64 en Linux, `net.ipv4.ip_default_ttl`; 128 en Windows), y **cada router lo resta en uno** antes de reenviar. Si llega a 0, el router descarta el paquete y avisa al emisor con un mensaje ICMP de «tiempo excedido». El RFC 791 lo definía en segundos, pero en la práctica todos lo tratan como un contador de saltos, y así lo llama IPv6 (*Hop Limit*).

```python
def viaja(ttl, rutas, origen, destino):
    nodo, saltos = origen, []
    while nodo != destino:
        ttl -= 1
        if ttl == 0:
            return "tiempo excedido en " + nodo, saltos
        nodo = rutas[nodo]
        saltos.append(nodo)
    return "entregado", saltos

bien = {"casa": "isp", "isp": "transito", "transito": "servidor"}
print(viaja(64, bien, "casa", "servidor"))  # => ('entregado', ['isp', 'transito', 'servidor'])
bucle = {"casa": "isp", "isp": "transito", "transito": "isp"}
resultado, saltos = viaja(64, bucle, "casa", "servidor")
print(resultado, len(saltos))  # => tiempo excedido en isp 63
```

Con el bucle, el paquete da 63 saltos inútiles y muere. Si pones un TTL pequeño con `ping -t`, muere por el camino y te responde el router donde murió (la dirección de ese salto, de mi proveedor, está anonimizada):

```bash
ping -c 1 -t 2 1.1.1.1
```

```text
PING 1.1.1.1 (1.1.1.1) 56(84) bytes de datos.
Origen 10.0.0.1 icmp_seq=1 Tiempo de vida superado
```

Esa es exactamente la idea de `traceroute`. Pero antes, el protocolo que lleva ese aviso.

## ICMP: los mensajes de control de IP

IP no tiene forma de decir «esto ha fallado». Para eso está **ICMP** (RFC 792), que viaja dentro de IP (protocolo 1) con una cabecera mínima: tipo, código, checksum y 4 bytes que dependen del tipo. Los mensajes que importan:

| Tipo | Código | Mensaje | Cuándo |
|---|---|---|---|
| 8 / 0 | 0 | Petición / respuesta de eco | `ping` |
| 3 | 0, 1 | Red / máquina inalcanzable | No hay ruta, o ARP sin respuesta |
| 3 | 3 | Puerto inalcanzable | UDP a un puerto sin nadie escuchando |
| 3 | 4 | Fragmentación necesaria y DF activado | El paquete no cabe (PMTUD) |
| 3 | 13 | Prohibido administrativamente | Un cortafuegos lo rechaza (RFC 1812) |
| 11 | 0 | Tiempo excedido en tránsito | El TTL llegó a 0 |

Un mensaje de error ICMP lleva dentro la **cabecera IP del paquete original y sus primeros 8 bytes** (RFC 792), que en UDP y TCP incluyen los puertos. Así el emisor puede saber a qué conexión se refiere el error y el kernel puede convertirlo en un `ECONNREFUSED` para el socket correcto (capítulo 12). Construimos una petición de eco y un «tiempo excedido» como el que genera un router:

```python
import socket
import struct

def checksum(datos):
    if len(datos) % 2:
        datos += b"\0"
    suma = sum(struct.unpack(f"!{len(datos) // 2}H", datos))
    while suma >> 16:
        suma = (suma & 0xFFFF) + (suma >> 16)
    return ~suma & 0xFFFF

def icmp(tipo, codigo, resto4, datos):
    sin_suma = struct.pack("!BBH4s", tipo, codigo, 0, resto4) + datos
    return sin_suma[:2] + struct.pack("!H", checksum(sin_suma)) + sin_suma[4:]

def ipv4(origen, destino, proto, datos, ttl=64):
    cab = struct.pack("!BBHHHBBH4s4s", 0x45, 0, 20 + len(datos), 0, 0x4000, ttl, proto, 0,
                      socket.inet_aton(origen), socket.inet_aton(destino))
    return cab[:10] + struct.pack("!H", checksum(cab)) + cab[12:] + datos

eco = icmp(8, 0, struct.pack("!HH", 0x1234, 1), b"hola")
print(eco.hex(" "), checksum(eco))  # => 08 00 10 fa 12 34 00 01 68 6f 6c 61 0
# Una sonda de traceroute: UDP al puerto 33434 con TTL 1
sonda = ipv4("10.1.0.2", "10.2.0.2", 17, struct.pack("!HHHH", 50000, 33434, 13, 0) + b"SUPER", ttl=1)
# El primer router la descarta y responde con tipo 11 y la cabecera original + 8 bytes
aviso = icmp(11, 0, bytes(4), sonda[:28])
tipo, codigo = aviso[0], aviso[1]
original = aviso[8:]
puerto_destino = struct.unpack("!H", original[22:24])[0]
print(tipo, codigo, socket.inet_ntoa(original[16:20]), puerto_destino)  # => 11 0 10.2.0.2 33434
```

Con la dirección de destino y el puerto de la cabecera que viene dentro, `traceroute` sabe a qué sonda corresponde cada aviso.

Bloquear ICMP entero «por seguridad» rompe cosas: sin el tipo 3 código 4 no funciona el descubrimiento de la MTU, como verás enseguida. Y los routers **limitan** cuántos ICMP generan por segundo (en Linux, `net.ipv4.icmp_ratelimit`), lo que explica parte de los asteriscos de `traceroute`.

## Ping sin ser root

Enviar ICMP a mano exige un socket crudo (`SOCK_RAW`) y la capacidad `CAP_NET_RAW` (*Sistemas operativos*, capítulo 22); por eso `ping` era *setuid root*. Mi `/usr/bin/ping` ya no tiene ni *setuid* ni capacidades: usa **sockets de datagramas ICMP** (`socket(AF_INET, SOCK_DGRAM, IPPROTO_ICMP)`), que Linux permite a los grupos de `net.ipv4.ping_group_range`. Aquí vale `0 2147483647`, todos (systemd lo deja así; otras distribuciones lo cierran). Con ese socket solo se envían ecos, y el kernel pone el identificador y entrega a cada socket solo sus respuestas. Desde Python funciona igual, con `icmp(8, 0, …)` como carga de `sendto`; no lo ejecuto al comprobar el libro porque depende de ese ajuste del sistema.

## Cómo funciona traceroute

`traceroute` aprovecha el TTL para descubrir el camino: envía una sonda con **TTL 1**, que muere en el primer router, el cual responde «tiempo excedido» desde su dirección. Luego otra con **TTL 2**, que muere en el segundo, y así hasta llegar al destino. Por defecto envía tres sondas por salto y mide cuánto tarda cada respuesta.

¿Cómo sabe que ha llegado? Depende del tipo de sonda:

- **UDP** (por defecto en Linux): datagramas a puertos improbables desde el 33434; el destino responde «puerto inalcanzable», que marca el final.
- **ICMP** (`-I`, y `tracert` de Windows): ecos; el destino responde al eco.
- **TCP** (`-T`): SYN a un puerto abierto, como el 443, que atraviesa los cortafuegos que solo dejan pasar web; sin privilegios falla (`You do not have enough privileges to use this traceroute method`).

En una red de namespaces (A, dos routers y B) sale limpio: `10.1.0.1`, `10.12.0.2`, `10.2.0.2`. En internet, no tanto. Hacia `wikipedia.org`, con `traceroute -n -q 1 wikipedia.org` (una sonda por salto, UDP), mi router responde como salto 1, el proveedor como salto 2, los saltos 3 y 4 son `*`, aparecen varios routers hasta el 9… y del 10 al 30, todo asteriscos. Con `-I` (ICMP), en cambio, el servidor aparece en el salto 12. `mtr` hace lo mismo en bucle y acumula estadísticas; cinco rondas en modo informe, con los saltos entre mi router y el destino anonimizados (son de mi proveedor y de redes de tránsito) y el nombre de mi equipo cambiado:

```bash
mtr -n -r -c 5 -w wikipedia.org
```

```text
HOST: mi-equipo          Loss%   Snt   Last   Avg  Best  Wrst StDev
  1.|-- 192.168.0.1     0.0%     5    0.4   0.6   0.4   0.8   0.2
  2.|-- 10.0.0.1        0.0%     5   13.7  13.6  10.7  16.9   2.7
  3.|-- ???            100.0     5    0.0   0.0   0.0   0.0   0.0
  4.|-- ???            100.0     5    0.0   0.0   0.0   0.0   0.0
  5.|-- 203.0.113.5     0.0%     5   20.8  24.5  20.5  32.6   5.0
  6.|-- 203.0.113.6     0.0%     5   20.8  21.3  18.9  23.3   1.8
  7.|-- 198.51.100.7    0.0%     5   36.2  35.4  33.8  36.2   1.0
  8.|-- 198.51.100.8    0.0%     5   35.4  35.5  33.6  36.7   1.2
  9.|-- 198.51.100.9   20.0%     5   38.4  38.6  36.7  40.3   1.5
 10.|-- 198.51.100.10  80.0%     5   35.0  35.0  35.0  35.0   0.0
 11.|-- 198.51.100.11  80.0%     5   39.6  39.6  39.6  39.6   0.0
 12.|-- 185.15.58.224   0.0%     5   44.2  46.6  44.2  50.7   2.5
```

Hay mucho que leer aquí:

- **`???` (o `*`)**: routers que no envían «tiempo excedido» (lo filtran o lo limitan). El paquete pasa por ellos; solo callan.
- **Con UDP nunca llega** porque el cortafuegos de Wikipedia tira los datagramas a puertos raros sin responder: no hay «puerto inalcanzable» que marque el final. Si un `traceroute` acaba en asteriscos, prueba otro tipo de sonda antes de concluir nada.
- **El salto 2 es una dirección privada** (`10.x`, aunque la real es otra): los proveedores numeran así sus enlaces internos.
- **Los tiempos no son la latencia de cada tramo**: la respuesta la genera la CPU del router, con prioridad baja. Pero el salto de ~21 a ~35 ms entre el 6 y el 7 dice algo: la sonda entra en otra red, tras cientos de kilómetros de fibra (capítulo 1).
- **La pérdida de los saltos 9 a 11 es falsa**: el destino tiene 0 %. Es la limitación de ICMP de esos routers. La pérdida que importa es la que persiste hasta el final.

Y el camino de vuelta **no tiene por qué ser el de ida** (capítulo 10): `traceroute` solo ve la ida, pero los tiempos incluyen la vuelta. `tracepath` marca como `asimétrico` los saltos donde lo detecta.

## Fragmentación

Cada enlace tiene una **MTU**, el tamaño máximo de paquete IP que lleva: 1.500 bytes en Ethernet (capítulo 2), menos en un túnel VPN (que añade sus cabeceras) o en conexiones PPPoE de fibra (1.492). ¿Qué pasa si un router recibe un paquete de 1.500 bytes y el siguiente enlace solo admite 1.400?

IPv4 permite **fragmentar**: el router lo parte en trozos que quepan, cada uno con su propia cabecera IP y los campos que vimos en el capítulo 5. Todos comparten la **identificación**; el **desplazamiento** dice dónde va cada trozo (en unidades de 8 bytes, por eso la carga de cada fragmento, salvo el último, es múltiplo de 8); y el *flag* **MF** (*More Fragments*) está activo en todos menos en el último. Solo el destino final **reensambla**:

```python
def fragmenta(carga, mtu, cabecera=20):
    por_trozo = (mtu - cabecera) // 8 * 8          # múltiplo de 8
    trozos = []
    for inicio in range(0, len(carga), por_trozo):
        trozo = carga[inicio:inicio + por_trozo]
        mf = inicio + por_trozo < len(carga)
        trozos.append({"desplazamiento": inicio // 8, "MF": mf, "datos": trozo})
    return trozos

def reensambla(trozos):
    trozos = sorted(trozos, key=lambda t: t["desplazamiento"])
    assert not trozos[-1]["MF"], "falta el último fragmento"
    datos = b""
    for t in trozos:
        assert t["desplazamiento"] * 8 == len(datos), "falta un fragmento intermedio"
        datos += t["datos"]
    return datos

carga = bytes(range(256)) * 12                      # 3.072 bytes de datos
trozos = fragmenta(carga, mtu=1400)
print([(t["desplazamiento"], t["MF"], len(t["datos"])) for t in trozos])  # => [(0, True, 1376), (172, True, 1376), (344, False, 320)]
print(reensambla(trozos[::-1]) == carga)  # => True
try:
    reensambla([trozos[0], trozos[2]])
except AssertionError as e:
    print(e)  # => falta un fragmento intermedio
```

Funciona, pero sale caro (el RFC 8900 se titula «IP Fragmentation Considered Fragile»): **perder un fragmento es perderlos todos**, porque no se retransmiten trozos; el destino **guarda trozos** a la espera de los demás (30 s en Linux), lo que permite ataques que agotan esa memoria; y **solo el primer fragmento lleva los puertos**, así que muchos cortafuegos y balanceadores descartan los demás.

## El bit DF y Path MTU Discovery

La alternativa es que el **emisor** envíe paquetes que quepan en todo el camino. Pero no sabe la MTU más pequeña del camino. **Path MTU Discovery** (PMTUD, RFC 1191) la averigua así:

1. El emisor marca sus paquetes con **DF** (*Don't Fragment*). Linux lo hace por defecto (`ip_no_pmtu_disc = 0`): es el `flags [DF]` que vimos en el capítulo 5.
2. Si un router no puede reenviar un paquete sin fragmentarlo, lo descarta y responde con ICMP tipo 3, código 4, «fragmentación necesaria», **indicando la MTU del enlace siguiente**.
3. El emisor apunta esa MTU para ese destino y envía paquetes más pequeños. TCP ajusta su tamaño de segmento solo; las aplicaciones de UDP reciben `EMSGSIZE`.

En el namespace de antes, puse una MTU de 1.400 en el enlace entre el segundo router y B. `tracepath` (que no necesita privilegios) encuentra el estrechamiento:

```bash
tracepath -n 10.2.0.2
```

```text
 1?: [LOCALHOST]                      pmtu 1500
 1:  10.1.0.1                                              0.012ms
 1:  10.1.0.1                                              0.006ms
 2:  10.12.0.2                                             0.009ms
 3:  10.12.0.2                                             0.027ms pmtu 1400
 3:  10.2.0.2                                              0.034ms reached
     Resume: pmtu 1400 hops 3 back 3
```

Y con `ping -M do` (DF, sin fragmentar) y 1.472 bytes de datos, que con 8 de ICMP y 20 de IP son exactamente 1.500, se ve el ICMP del router y cómo el kernel lo apunta en la caché de rutas durante 10 minutos (`net.ipv4.route.mtu_expires`, 600 s):

```bash
ping -c 2 -M do -s 1472 10.2.0.2; ip route get 10.2.0.2
```

```text
PING 10.2.0.2 (10.2.0.2) 1472(1500) bytes of data.
From 10.12.0.2 icmp_seq=1 Frag needed and DF set (mtu = 1400)
ping: sendmsg: Message too long
…
10.2.0.2 via 10.1.0.1 dev a0 src 10.1.0.2 uid 0
    cache expires 597sec mtu 1400
```

El primer `ping` provoca el ICMP; el segundo ya ni sale: el kernel sabe que no cabe y `sendmsg` falla con `EMSGSIZE`. En mi conexión real, el camino a `1.1.1.1` admite los 1.500 bytes y con 1.501 `ping` falla igual, en mi propia máquina, por la MTU de `enp5s0`.

## El agujero negro de PMTU

PMTUD depende de que el ICMP de «fragmentación necesaria» **llegue**. Si un cortafuegos por el camino bloquea todo ICMP («por seguridad»), el router descarta el paquete grande, su aviso se pierde y el emisor vuelve a enviar el mismo paquete grande, una y otra vez. Es un **agujero negro de PMTU**. Lo reproduje en el namespace añadiendo una regla de nftables en el segundo router que tira los ICMP de destino inalcanzable que él mismo genera:

```bash
nft add rule inet f out icmp type destination-unreachable drop    # en el router r2
ping -c 2 -W 1 -M do -s 1472 10.2.0.2; ping -c 1 -M do -s 1372 10.2.0.2
```

```text
PING 10.2.0.2 (10.2.0.2) 1472(1500) bytes of data.

--- 10.2.0.2 ping statistics ---
2 packets transmitted, 0 received, 100% packet loss, time 1002ms
PING 10.2.0.2 (10.2.0.2) 1372(1400) bytes of data.
1380 bytes from 10.2.0.2: icmp_seq=1 ttl=62 time=0.030 ms
```

Los grandes desaparecen sin rastro y los pequeños pasan. En TCP, el síntoma desconcierta: **la conexión se abre** (el *handshake* es de paquetes pequeños), pero la primera respuesta grande se cuelga para siempre: una web que se queda en blanco, un `ssh` que se congela al hacer `ls`. El capítulo 25 lo reproduce con TCP. Las defensas: no bloquear ICMP tipo 3; el **MSS clamping**, con el que el router de un túnel reescribe el tamaño máximo de segmento que anuncian las conexiones TCP al abrirse (capítulo 13); y la sonda de MTU sin ICMP (PLPMTUD, RFC 4821 y 8899), que Linux activa con `net.ipv4.tcp_mtu_probing` (desactivada en mi máquina) y QUIC usa de serie.

## Cómo aprenden las rutas los routers

¿Quién rellena las tablas? Hay tres fuentes:

- **Rutas conectadas**: las que el kernel crea al configurar una dirección (las `proto kernel` de mi `ip route`).
- **Rutas estáticas**: escritas a mano (`ip route add`) o por un programa, como la ruta por defecto que puso DHCP. Es lo que tiene tu máquina y lo que basta en una red pequeña.
- **Protocolos de enrutamiento dinámico**: los routers se cuentan unos a otros qué redes alcanzan y recalculan las rutas cuando algo cambia.

Dentro de una organización (un **sistema autónomo**, capítulo 10) se usan protocolos interiores. En **RIP** (RFC 2453, vector de distancias), cada router cuenta a sus vecinos «llego a tal red en N saltos»: sencillo, pero lento en converger. En **OSPF** (RFC 2328, estado de enlace), cada router difunde a todos el estado de sus enlaces; todos tienen el mapa completo y calculan los caminos más cortos con Dijkstra, y si un enlace cae, las rutas se recalculan en segundos. Entre organizaciones nadie quiere enseñar su mapa ni elegir el camino más corto, sino el que dicten sus contratos: para eso está **BGP** (capítulo 10).

## Resumen

- La **tabla de rutas** (`ip route`) asocia prefijos con siguiente salto (`via`) e interfaz; `default` es `0.0.0.0/0`.
- Cuando varias encajan, gana el **prefijo más largo**; `ip route get` dice cuál usaría el kernel.
- El **TTL** se resta en cada router; al llegar a 0, el paquete se descarta con un ICMP de «tiempo excedido». Corta los bucles.
- **ICMP** (RFC 792) lleva los avisos de IP: eco, destino o puerto inalcanzable, fragmentación necesaria, tiempo excedido. Los errores incluyen la cabecera original y 8 bytes. Bloquearlo entero rompe cosas.
- **traceroute** envía sondas con TTL creciente (UDP, ICMP o TCP). Los `*` son routers que no responden; la pérdida y la latencia de los saltos intermedios engañan: importa lo que llega al final. Los caminos son asimétricos.
- La **fragmentación** IPv4 es frágil y cara; con **DF** y **Path MTU Discovery**, el emisor aprende la MTU del camino gracias a un ICMP. Si ese ICMP se bloquea, aparece el **agujero negro de PMTU**: conexiones que se abren y se cuelgan con los paquetes grandes.
- Las rutas son conectadas, estáticas o dinámicas (OSPF dentro de una red; BGP entre redes).

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un router tiene las rutas <code>0.0.0.0/0 vía A</code>, <code>10.0.0.0/8 vía B</code>, <code>10.1.0.0/16 vía C</code> y <code>10.1.2.0/24 vía D</code>. ¿Por dónde salen <code>10.1.2.200</code>, <code>10.1.3.1</code>, <code>10.200.0.1</code> y <code>11.0.0.1</code>? ¿Qué pasa si borras la ruta por defecto?</summary>

Por la más específica que encaje: `10.1.2.200` por D (`/24`), `10.1.3.1` por C (no está en `10.1.2.0/24`, pero sí en `10.1.0.0/16`), `10.200.0.1` por B y `11.0.0.1` por A, porque solo encaja en la ruta por defecto. Sin ruta por defecto, `11.0.0.1` no tiene ruta: el router lo descarta y responde con ICMP «red inalcanzable»; en tu propia máquina, `connect` fallaría al instante con `ENETUNREACH` (*Network is unreachable*), sin enviar nada.

```python
RUTAS = [(ipaddress.ip_network(p), s, "eth0") for p, s in
         [("0.0.0.0/0", "A"), ("10.0.0.0/8", "B"), ("10.1.0.0/16", "C"), ("10.1.2.0/24", "D")]]
print([busca(d)[1] for d in ("10.1.2.200", "10.1.3.1", "10.200.0.1", "11.0.0.1")])  # => ['D', 'C', 'B', 'A']
```
</details>

<details class="ej" markdown="1">
<summary>2. Un datagrama UDP con 4.000 bytes de datos sale por un enlace con MTU 1.500. ¿Cuántos fragmentos produce, con qué desplazamientos y tamaños? ¿Y si por el camino hay un enlace con MTU 1.400 y DF desactivado?</summary>

Los datos de IP son 4.008 bytes (8 de cabecera UDP más 4.000). Cada fragmento lleva 20 de cabecera IP y hasta 1.480 de datos (múltiplo de 8): tres fragmentos de 1.480, 1.480 y 1.048.

```python
print([(t["desplazamiento"], len(t["datos"])) for t in fragmenta(bytes(4008), 1500)])  # => [(0, 1480), (185, 1480), (370, 1048)]
print(len(fragmenta(bytes(1480), 1400)))  # => 2
```

Un router con MTU 1.400 refragmenta cada fragmento de 1.500 en dos (1.376 + 104 bytes), con desplazamientos relativos al datagrama original, así que llegan cinco trozos. El único sin `MF` sigue siendo el último. Perder cualquiera de los cinco pierde el datagrama entero: por eso DNS sobre UDP limita el tamaño de sus respuestas (capítulo 12).
</details>

<details class="ej" markdown="1">
<summary>3. Después de configurar una VPN, tu API en FastAPI puede hacer login contra un servicio remoto, pero la llamada que descarga un informe grande se queda colgada hasta el timeout. Las peticiones pequeñas funcionan. ¿Qué sospechas y cómo lo confirmas?</summary>

Es la firma del **agujero negro de PMTU**. La VPN encapsula los paquetes y reduce la MTU (a 1.420 con WireGuard, por defecto). La conexión se abre y lo pequeño pasa, pero los segmentos de 1.500 bytes del servidor no caben en el túnel; el ICMP «fragmentación necesaria» se queda en un cortafuegos y el emisor retransmite el mismo segmento hasta rendirse.

Para confirmarlo: `tracepath` hacia el servidor para ver la MTU del camino; `ping -M do -s 1372` (pasa) frente a `-s 1472` (se pierde sin aviso). Arreglos: MSS clamping en el extremo de la VPN (en nftables, `tcp flags syn tcp option maxseg size set rt mtu`), bajar la MTU de la interfaz del túnel, activar `net.ipv4.tcp_mtu_probing=1` en el cliente, y que quien bloquea ICMP deje pasar al menos el tipo 3.
</details>
