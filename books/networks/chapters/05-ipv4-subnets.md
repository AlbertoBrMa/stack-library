# Direcciones IPv4 y subredes

Ethernet y Wi-Fi (capítulo 2) llevan una trama de una tarjeta a otra **dentro de la misma red local**. Pero tu petición a una API alojada en otro país cruza decenas de redes que no saben nada de tu MAC. Hace falta una dirección que sirva en todo el planeta y que, sobre todo, permita a cada router del camino decidir hacia dónde mandar el paquete sin conocer los miles de millones de máquinas que existen. Esa es la dirección IP.

Verás por qué una dirección IPv4 se parte en red y máquina, cómo se calculan máscaras y subredes (con bits y con `ipaddress`), qué rangos son especiales, por qué se acabaron las direcciones y, al final, la cabecera IPv4 campo a campo sobre un paquete real.

## Para qué sirve una dirección

Una dirección IP hace dos trabajos. El primero es obvio: **identificar** una interfaz de red (no una máquina: un portátil con cable y Wi-Fi tiene dos). El segundo es el importante: **encaminar**. Una dirección no es un número de serie arbitrario, como una MAC; dice **dónde** está la interfaz.

Piensa en un código postal. Una oficina de correos de Sevilla no necesita conocer todas las calles de Bilbao: le basta saber que lo que empieza por 48 va hacia allí. Con IP pasa lo mismo. Una dirección IPv4 tiene 32 bits divididos en dos partes:

```text
 192.168.0.206/24
 11000000 10101000 00000000 | 11001110
 └──── 24 bits de red ────┘   └ 8 bits de máquina
```

- La **parte de red** (el **prefijo**) es común a todas las interfaces de una misma red local.
- La **parte de máquina** distingue a cada interfaz dentro de esa red.

Un router de internet guarda **prefijos**, no máquinas: «lo que empiece por estos 24 bits, por esa interfaz». Así, unos cientos de miles de prefijos bastan para llegar a miles de millones de direcciones (capítulos 7 y 10).

Escribimos las direcciones en **notación decimal con puntos**: cada byte en decimal, de mayor a menor peso. Pero para el kernel es un entero de 32 bits en **orden de red** (*big-endian*, *Cómo funciona un ordenador*, capítulo 2):

```python
import socket
import struct

def a_entero(texto):
    return struct.unpack("!I", socket.inet_aton(texto))[0]

def a_texto(n):
    return socket.inet_ntoa(struct.pack("!I", n))

print(a_entero("192.168.0.206"))  # => 3232235726
print(hex(a_entero("192.168.0.206")))  # => 0xc0a800ce
print(a_texto(0xC0A800CE))  # => 192.168.0.206
print(socket.inet_aton("192.168.0.206"))  # => b'\xc0\xa8\x00\xce'
```

`inet_aton` devuelve los 4 bytes tal como viajan en el paquete; `"!I"` los lee como entero sin signo en orden de red. Todo lo que sigue son operaciones con ese entero.

## De las clases a CIDR

¿Dónde termina la red y empieza la máquina? La primera respuesta, la del RFC 791 (1981), fue meterlo en la propia dirección: los primeros bits decidían la **clase**.

| Clase | Primeros bits | Primer byte | Red / máquina | Máquinas por red |
|---|---|---|---|---|
| A | `0` | 0–127 | 8 / 24 bits | 16.777.214 |
| B | `10` | 128–191 | 16 / 16 bits | 65.534 |
| C | `110` | 192–223 | 24 / 8 bits | 254 |
| D (multidifusión) | `1110` | 224–239 | — | — |
| E (reservada) | `1111` | 240–255 | — | — |

Era elegante (el router sabía el tamaño de la red con mirar los primeros bits) y desastroso en la práctica: una universidad con 2.000 equipos no cabía en una C, así que pedía una B y desperdiciaba 63.000 direcciones. A finales de los 80 las B se agotaban, y darle ocho C multiplicaba las entradas en las tablas de los routers.

La solución fue **CIDR** (*Classless Inter-Domain Routing*, RFC 1519 en 1993, hoy RFC 4632): el límite entre red y máquina puede estar en **cualquier bit**, y se indica aparte con la **longitud del prefijo**, la notación `/n`. `192.168.0.0/24` son los 24 primeros bits; `10.20.0.0/14`, los 14 primeros. A aquella universidad se le puede dar una `/21` (2.046 máquinas) y a un proveedor un bloque grande que **agrega** a todos sus clientes en una sola entrada de la tabla de rutas.

Las clases ya no significan nada para el enrutamiento, aunque sobreviven en el vocabulario («una clase C» por «una /24»).

## Máscaras con operaciones de bits

La longitud del prefijo se representa también como **máscara de red**: 32 bits con unos en la parte de red y ceros en la de máquina. `/24` es `255.255.255.0`. Con ella, todo se reduce a las operaciones de bits de *Cómo funciona un ordenador*, capítulo 5:

- **Red** = dirección `AND` máscara (apaga los bits de máquina).
- **Broadcast** = red `OR` (`NOT` máscara) (enciende todos los bits de máquina).
- **Máquinas utilizables** = 2^(32 − n) − 2: la primera dirección identifica la red y la última es el *broadcast* de la red.

```python
def mascara(n):
    return (0xFFFFFFFF << (32 - n)) & 0xFFFFFFFF   # n unos seguidos de ceros

def describe(direccion, n):
    ip, m = a_entero(direccion), mascara(n)
    red = ip & m
    difusion = red | (~m & 0xFFFFFFFF)
    return a_texto(m), a_texto(red), a_texto(difusion), 2 ** (32 - n) - 2

print(describe("192.168.0.206", 24))  # => ('255.255.255.0', '192.168.0.0', '192.168.0.255', 254)
print(describe("172.17.0.3", 16))  # => ('255.255.0.0', '172.17.0.0', '172.17.255.255', 65534)
print(describe("10.20.35.7", 21))  # => ('255.255.248.0', '10.20.32.0', '10.20.39.255', 2046)
```

El `& 0xFFFFFFFF` es necesario porque los enteros de Python no tienen tamaño fijo: `~m` daría un número negativo y el desplazamiento dejaría bits por encima del 32.

El último ejemplo es el que cuesta de cabeza. En `/21`, el tercer byte tiene 5 bits de red y 3 de máquina (`11111000` = 248). 35 en binario es `00100011`; con `AND 11111000` queda `00100000` = 32. La red va de `10.20.32.0` a `10.20.39.255`: los 3 bits libres del tercer byte dan 8 valores (32 a 39).

Para saber si dos direcciones están en la misma red, se aplica la máscara a las dos y se comparan: es la pregunta que se hace tu máquina antes de enviar cada paquete (capítulo 6).

## El módulo ipaddress

En código de verdad no hace falta hacer las cuentas a mano: la biblioteca estándar trae `ipaddress`, con tres tipos: **dirección** (`ip_address`), **red** (`ip_network`) e **interfaz** (`ip_interface`, una dirección con su prefijo, que es lo que tiene configurado una tarjeta).

```python
import ipaddress

interfaz = ipaddress.ip_interface("192.168.0.206/24")
red = interfaz.network
print(interfaz.ip, red, red.netmask)  # => 192.168.0.206 192.168.0.0/24 255.255.255.0
print(red.broadcast_address, red.num_addresses)  # => 192.168.0.255 256
maquinas = list(red.hosts())
print(len(maquinas), maquinas[0], maquinas[-1])  # => 254 192.168.0.1 192.168.0.254
print(ipaddress.ip_address("192.168.0.1") in red)  # => True
```

Una red no admite bits de máquina encendidos: `ip_network("192.168.0.206/24")` lanza `ValueError` (para obtener su red, `strict=False` o `ip_interface`).

Dos casos límite: una `/32` es una sola dirección (rutas a una máquina concreta), y una `/31` tiene dos direcciones sin reserva, porque el RFC 3021 la permite en enlaces punto a punto entre routers, donde no hace falta *broadcast*:

```python
print([str(d) for d in ipaddress.ip_network("10.0.0.0/31").hosts()])  # => ['10.0.0.0', '10.0.0.1']
print([str(d) for d in ipaddress.ip_network("10.0.0.0/30").hosts()])  # => ['10.0.0.1', '10.0.0.2']
```

## Partir una red: subnetting y agregación

Tienes una `/24` para una oficina y quieres separar el Wi-Fi de invitados, los equipos y los servidores. **Subnetting** es tomar bits de la parte de máquina para la de red: cada bit duplica el número de subredes y divide por dos su tamaño.

```python
oficina = ipaddress.ip_network("192.168.10.0/24")
print([str(r) for r in oficina.subnets(prefixlen_diff=2)])  # => ['192.168.10.0/26', '192.168.10.64/26', '192.168.10.128/26', '192.168.10.192/26']
```

Dos bits más dan cuatro `/26` de 62 máquinas cada una.

No todas las partes tienen que ser iguales (**VLSM**, máscaras de longitud variable). Si hay 100 equipos, 40 invitados y 10 servidores, se reparte de mayor a menor, para que cada bloque quede alineado (un bloque `/n` siempre empieza en un múltiplo de su tamaño): los equipos necesitan 7 bits de máquina (126 direcciones útiles), así que reciben `192.168.10.0/25`; los invitados, 6 bits, `192.168.10.128/26`; los servidores, 4 bits, `192.168.10.192/28`. Sobran `192.168.10.208/28` y `192.168.10.224/27` para crecer.

La operación inversa es la **agregación** (o resumen de rutas): varias redes contiguas y alineadas se anuncian como una sola. Es lo que hace que la tabla de rutas de internet quepa en la memoria de un router:

```python
cuatro = [ipaddress.ip_network(f"192.168.{i}.0/24") for i in range(4)]
print(list(ipaddress.collapse_addresses(cuatro)))  # => [IPv4Network('192.168.0.0/22')]
tres = cuatro[:3]
print([str(r) for r in ipaddress.collapse_addresses(tres)])  # => ['192.168.0.0/23', '192.168.2.0/24']
print(ipaddress.ip_network("192.168.1.0/24").supernet(new_prefix=22))  # => 192.168.0.0/22
```

Tres `/24` no completan una `/22`, así que quedan una `/23` y una `/24`.

## Rangos especiales

No todas las direcciones son iguales. El registro de direcciones de propósito especial de IANA (RFC 6890 y sus actualizaciones) reserva varios bloques; estos son los que te vas a encontrar:

| Bloque | Para qué | RFC |
|---|---|---|
| `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16` | Direcciones privadas: redes internas, no se enrutan en internet | 1918 |
| `127.0.0.0/8` | *Loopback*: la propia máquina, nunca sale por un cable | 1122 |
| `169.254.0.0/16` | Enlace local: autoconfiguración cuando no hay DHCP | 3927 |
| `100.64.0.0/10` | Espacio compartido para CGNAT de los proveedores (capítulo 8) | 6598 |
| `192.0.2.0/24`, `198.51.100.0/24`, `203.0.113.0/24` | Documentación y ejemplos | 5737 |
| `198.18.0.0/15` | Pruebas de rendimiento de equipos de red | 2544 |
| `0.0.0.0/8` | «Esta red»; `0.0.0.0` como origen = aún no tengo dirección | 1122 |
| `224.0.0.0/4` | Multidifusión (la antigua clase D) | 5771 |
| `240.0.0.0/4` | Reservado (clase E); `255.255.255.255` es el *broadcast* limitado | 1112, 919 |

Varias te las cruzas en el trabajo:

- **`172.16.0.0/12`** va de `172.16.0.0` a `172.31.255.255` (`172.32.0.1` ya es pública). Docker reparte sus redes de ahí: `172.17.0.0/16` para `docker0`, luego `172.18`, `172.19`…
- **`169.254.x.x`** en un `ip addr` suele significar que el DHCP no respondió y el sistema se autoasignó una. En la nube, `169.254.169.254` es el servicio de metadatos de AWS, GCP y Azure, de donde una máquina virtual saca sus credenciales: el objetivo favorito de un ataque SSRF.
- **`127.0.0.0/8`** es entero de *loopback*: puedes hacer `bind` a `127.0.0.2` en Linux sin configurar nada.

`ipaddress` conoce el registro, con un matiz: `is_private` significa en realidad «no alcanzable globalmente», así que también es `True` para las de documentación o *loopback*, y el espacio de CGNAT no es ni privado ni global:

```python
print([ipaddress.ip_address(t).is_private for t in ("10.1.2.3", "192.0.2.1", "127.0.0.1")])  # => [True, True, True]
print(ipaddress.ip_address("100.64.1.1").is_private, ipaddress.ip_address("100.64.1.1").is_global)  # => False False
print(ipaddress.ip_address("169.254.169.254").is_link_local)  # => True
```

Para filtrar destinos peligrosos en un servicio que hace peticiones salientes, usa `not d.is_global` en lugar de `d.is_private`: así cubres de una vez CGNAT, enlace local, *loopback* y reservadas.

!!! nota "Valores de documentación en este libro"
    Cuando veas `192.0.2.x`, `198.51.100.x` o `203.0.113.x` en una salida real, es que he sustituido una dirección pública de mi red por una de documentación (RFC 5737), que existen justamente para eso: nunca se asignan a nadie.

## El agotamiento de IPv4

32 bits dan 4.294.967.296 direcciones, y casi 600 millones están en los rangos especiales. En 1981 parecía inagotable; con un móvil por persona, no lo es.

El reparto es jerárquico: la IANA entrega bloques `/8` a los cinco **registros regionales** (RIR; en Europa, RIPE NCC), y estos los reparten entre proveedores y empresas. Las fechas clave, según los anuncios oficiales de la NRO y de RIPE NCC:

- **3 de febrero de 2011**: la IANA entrega sus últimos bloques `/8`, uno a cada RIR, y su reserva libre queda a cero (anuncio de la NRO).
- **Abril de 2011** (APNIC) y **septiembre de 2012** (RIPE NCC): los registros llegan a su último `/8` y empiezan a racionar; en Europa, una `/22` (1.024 direcciones) por miembro.
- **25 de noviembre de 2019**: RIPE NCC hace su última asignación de una `/22` y anuncia que se ha quedado sin direcciones IPv4; lo que recupera va a una lista de espera, en bloques `/24`.

Desde entonces, las direcciones se **compran y venden** en un mercado de transferencias, y los proveedores estiran las que tienen con NAT y CGNAT (capítulo 8). La solución de fondo es IPv6 (capítulo 9), cuya adopción va mucho más lenta de lo previsto: mi proveedor, sin ir más lejos, no la da.

## La cabecera IPv4 campo a campo

Todo paquete IPv4 empieza con una cabecera de al menos 20 bytes, definida en el RFC 791. En el formato de los RFC, cada fila son 32 bits:

```text
 0                   1                   2                   3
 0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6 7 8 9 0 1
+-------+-------+-----------+---+-------------------------------+
|Versión|  IHL  |   DSCP    |ECN|        Longitud total         |
+-------+-------+-----------+---+-----+-------------------------+
|        Identificación         |Flags|  Desplazamiento de frag. |
+---------------+---------------+-----+-------------------------+
|      TTL      |   Protocolo   |     Checksum de cabecera      |
+---------------+---------------+-------------------------------+
|                       Dirección de origen                     |
+---------------------------------------------------------------+
|                       Dirección de destino                    |
+---------------------------------------------------------------+
|                    Opciones (si IHL > 5)                      |
+---------------------------------------------------------------+
```

- **Versión**: 4. **IHL**: longitud de la cabecera en palabras de 32 bits; 5 = 20 bytes, sin opciones (casi nunca se usan).
- **DSCP y ECN** (el antiguo *Type of Service*): prioridad y notificación de congestión (capítulo 15).
- **Longitud total**: cabecera más datos, en bytes (máximo 65.535).
- **Identificación, flags y desplazamiento**: para la fragmentación (capítulo 7). Los *flags* son 3 bits: reservado, **DF** (*Don't Fragment*) y **MF** (*More Fragments*).
- **TTL** (8 bits): cada router lo resta en uno y descarta el paquete al llegar a 0, para que un bucle no lo haga circular para siempre (capítulo 7).
- **Protocolo** (8 bits): qué va dentro. 1 = ICMP, 6 = TCP, 17 = UDP.
- **Checksum** (16 bits): de la **cabecera** solamente, con el algoritmo de complemento a uno del RFC 1071 (capítulo 4). Como el TTL cambia en cada salto, cada router lo recalcula.
- **Origen y destino**: 32 bits cada uno.

Vamos a leer un paquete de verdad. Lo capturé con `tcpdump` mientras un programa enviaba el datagrama UDP `b"hola, red"` a `127.0.0.1:9999`. Como `tcpdump` necesita privilegios, lo hice dentro de un namespace de red propio, donde soy root sobre una red vacía con su propio *loopback* (el truco del capítulo 4):

```bash
unshare -rn sh -c 'ip link set lo up; tcpdump -i lo -n -v -x -c 1 udp & sleep 0.7; python3 enviar.py; wait'
```

```text
20:56:03.337929 IP (tos 0x0, ttl 64, id 49023, offset 0, flags [DF], proto UDP (17), length 37)
    127.0.0.1.47979 > 127.0.0.1.9999: UDP, length 9
	0x0000:  4500 0025 bf7f 4000 4011 7d46 7f00 0001
	0x0010:  7f00 0001 bb6b 270f 0011 fe24 686f 6c61
	0x0020:  2c20 7265 64
```

Copiamos esos bytes y los parseamos con `struct` (`!` = orden de red):

```python
paquete = bytes.fromhex(
    "4500 0025 bf7f 4000 4011 7d46 7f00 0001"
    "7f00 0001 bb6b 270f 0011 fe24 686f 6c61"
    "2c20 7265 64"
)

def parsea_ipv4(datos):
    (ver_ihl, tos, longitud, ident, flags_frag, ttl, proto, suma,
     origen, destino) = struct.unpack("!BBHHHBBH4s4s", datos[:20])
    ihl = (ver_ihl & 0x0F) * 4
    return {
        "version": ver_ihl >> 4,
        "ihl": ihl,
        "dscp": tos >> 2,
        "ecn": tos & 0b11,
        "longitud": longitud,
        "id": ident,
        "DF": bool(flags_frag & 0x4000),
        "MF": bool(flags_frag & 0x2000),
        "desplazamiento": (flags_frag & 0x1FFF) * 8,
        "ttl": ttl,
        "protocolo": proto,
        "checksum": suma,
        "origen": socket.inet_ntoa(origen),
        "destino": socket.inet_ntoa(destino),
        "datos": datos[ihl:longitud],
    }

cab = parsea_ipv4(paquete)
print(cab["version"], cab["ihl"], cab["longitud"], len(paquete))  # => 4 20 37 37
print(cab["id"], cab["DF"], cab["MF"], cab["desplazamiento"])  # => 49023 True False 0
print(cab["ttl"], cab["protocolo"], hex(cab["checksum"]))  # => 64 17 0x7d46
print(cab["origen"], "->", cab["destino"])  # => 127.0.0.1 -> 127.0.0.1
```

Coincide con lo que dijo `tcpdump`: versión 4, cabecera de 20 bytes, 37 bytes en total (20 de IP, 8 de UDP y los 9 de `hola, red`), TTL 64, protocolo 17 (UDP). Los datos de IP son el datagrama UDP entero; sus 4 primeros campos son puerto de origen, de destino, longitud y checksum (capítulo 12):

```python
udp = cab["datos"]
print(struct.unpack("!HHHH", udp[:8])[1:3], udp[8:])  # => (9999, 17) b'hola, red'
```

Y el checksum: sumando en complemento a uno las 10 palabras de 16 bits de la cabecera, **incluido** el propio campo de checksum, el resultado debe ser `0xFFFF` (o 0 tras invertirlo):

```python
def checksum(datos):
    suma = sum(struct.unpack(f"!{len(datos) // 2}H", datos))
    while suma >> 16:
        suma = (suma & 0xFFFF) + (suma >> 16)
    return ~suma & 0xFFFF

print(checksum(paquete[:20]))  # => 0
copia = bytearray(paquete[:20])
copia[8] -= 1                                  # un router resta 1 al TTL...
print(checksum(bytes(copia)) == 0)  # => False
copia[10:12] = b"\0\0"
copia[10:12] = struct.pack("!H", checksum(bytes(copia)))   # ...y recalcula
print(hex(struct.unpack("!H", copia[10:12])[0]), checksum(bytes(copia)))  # => 0x7e46 0
```

Restar uno al TTL (el byte alto de su palabra) sube el checksum exactamente en `0x0100`; por eso los routers lo actualizan de forma incremental (RFC 1624) sin volver a sumar la cabecera. Otros detalles del paquete:

- **DF activado** con un datagrama UDP de 9 bytes: Linux marca DF por defecto para descubrir la MTU del camino (capítulo 7).
- **Identificación 49023**: un valor que genera el kernel y que no significa nada mientras el paquete no se fragmente.
- **TTL 64**: el valor inicial de Linux (`net.ipv4.ip_default_ttl`); Windows usa 128. Por eso, cuando `ping` a un servidor dice `ttl=57`, puedes suponer que es un Linux a 7 saltos.

## Tu dirección: ip addr

Con todo lo anterior, la salida de `ip addr` se lee sola. Esta es la de mi máquina, recortada a las interfaces interesantes. La MAC y la IPv6 de enlace local están anonimizadas:

```bash
ip addr
```

```text
1: lo: <LOOPBACK,UP,LOWER_UP> mtu 65536 qdisc noqueue state UNKNOWN group default qlen 1000
    link/loopback 00:00:00:00:00:00 brd 00:00:00:00:00:00
    inet 127.0.0.1/8 scope host lo
       valid_lft forever preferred_lft forever
    …
2: enp5s0: <BROADCAST,MULTICAST,UP,LOWER_UP> mtu 1500 qdisc fq_codel state UP group default qlen 1000
    link/ether 02:00:00:00:00:01 brd ff:ff:ff:ff:ff:ff
    inet 192.168.0.206/24 brd 192.168.0.255 scope global dynamic noprefixroute enp5s0
       valid_lft 70491sec preferred_lft 70491sec
    inet6 fe80::1234:5678:9abc:def0/64 scope link noprefixroute
       valid_lft forever preferred_lft forever
…
7: docker0: <BROADCAST,MULTICAST,UP,LOWER_UP> mtu 1500 qdisc noqueue state UP group default qlen 0
    link/ether 02:00:00:00:00:07 brd ff:ff:ff:ff:ff:ff
    inet 172.17.0.1/16 brd 172.17.255.255 scope global docker0
…
```

- `inet 192.168.0.206/24`: una **interfaz** en el sentido de `ipaddress`: dirección y prefijo. La red es `192.168.0.0/24` y `brd 192.168.0.255` es su *broadcast*, el que calculamos antes.
- `scope host` solo vale dentro de la máquina y `scope link` (la IPv6 `fe80::`), solo en ese cable (capítulo 9).
- `dynamic` y `valid_lft 70491sec`: la dirección viene de DHCP y su arrendamiento caduca en unas 19,5 horas si no se renueva (capítulo 6).
- `docker0` tiene `172.17.0.1/16`: es el router de la red privada de los contenedores, de la que hablaremos en los capítulos 6, 8 y 23. Mi máquina tiene además cuatro *bridges* `br-…` con `172.18` a `172.21.0.0/16`, uno por cada red de Docker Compose.
- `mtu 1500` en Ethernet y `65536` en *loopback*: el tamaño máximo de paquete que cabe en cada enlace (capítulos 2 y 7).

Para scripts, `ip -j addr` da lo mismo en JSON.

## Resumen

- Una dirección IPv4 son 32 bits que **identifican** una interfaz y, sobre todo, sirven para **encaminar**: la parte de **red** (prefijo) dice adónde ir y la de **máquina**, quién es dentro de esa red.
- Las **clases** A, B y C fijaban el límite en 8, 16 o 24 bits y desperdiciaban direcciones; **CIDR** (RFC 4632) lo pone en cualquier bit con la notación `/n`.
- Con la **máscara**: red = dirección `AND` máscara; *broadcast* = red `OR NOT` máscara; máquinas = 2^(32−n) − 2 (salvo /31 y /32).
- `ipaddress` hace estas cuentas: `ip_interface`, `ip_network` (estricta con los bits de máquina), `subnets`, `supernet`, `collapse_addresses`.
- **Subnetting** toma bits de máquina para hacer subredes; la **agregación** une redes contiguas para que las tablas de rutas sean pequeñas.
- Rangos especiales: privados RFC 1918, *loopback* 127/8, enlace local 169.254/16 (y los metadatos de la nube), CGNAT 100.64/10, documentación, multidifusión. Para «¿es pública?», `is_global`.
- La IANA repartió sus últimos `/8` en febrero de 2011; RIPE NCC se quedó sin direcciones en noviembre de 2019.
- La cabecera IPv4 tiene 20 bytes: versión, IHL, DSCP/ECN, longitud, identificación, *flags* y desplazamiento, TTL, protocolo, checksum de la cabecera y direcciones.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Tu máquina tiene <code>10.8.3.200/22</code>. ¿Cuál es su red, su <em>broadcast</em> y cuántas máquinas caben? ¿Está <code>10.8.4.1</code> en la misma red?</summary>

En `/22`, el tercer byte tiene 6 bits de red y 2 de máquina (máscara `255.255.252.0`). 3 en binario es `00000011`; con `AND 11111100` queda 0, así que la red es `10.8.0.0/22`, que abarca de `10.8.0.0` a `10.8.3.255`. El *broadcast* es `10.8.3.255`, y caben 2^10 − 2 = 1.022 máquinas. `10.8.4.1` tiene el tercer byte `00000100`, que tras la máscara da 4: es otra red (`10.8.4.0/22`), así que tu máquina enviará ese paquete a la puerta de enlace.

```python
iface = ipaddress.ip_interface("10.8.3.200/22")
print(iface.network, iface.network.broadcast_address, iface.network.num_addresses - 2)  # => 10.8.0.0/22 10.8.3.255 1022
print(ipaddress.ip_address("10.8.4.1") in iface.network)  # => False
```
</details>

<details class="ej" markdown="1">
<summary>2. Escribe <code>es_destino_seguro(texto)</code> para un servicio que descarga URL que le pasa el usuario: debe rechazar cualquier dirección que no sea pública, incluidas las IPv4 escritas de formas raras.</summary>

```python
def es_destino_seguro(texto):
    try:
        direccion = ipaddress.ip_address(texto)
    except ValueError:
        return False                        # ni siquiera es una dirección
    return direccion.is_global and not direccion.is_multicast

pruebas = ["8.8.8.8", "127.0.0.1", "169.254.169.254", "100.64.0.1", "10.0.0.1", "224.0.0.1", "0177.0.0.1"]
print([es_destino_seguro(p) for p in pruebas])  # => [True, False, False, False, False, False, False]
print(socket.inet_aton("0177.0.0.1"))  # => b'\x7f\x00\x00\x01'
```

`is_global` deja fuera privadas, *loopback*, enlace local, CGNAT, documentación y reservadas; la multidifusión se descarta aparte, porque `ipaddress` considera global parte de ella. La trampa es el último caso: `inet_aton` (como muchas bibliotecas de C) acepta el octal antiguo, y `0177.0.0.1` es `127.0.0.1`; `ipaddress` lo rechaza. En un servicio real, además, hay que resolver el nombre **una vez**, comprobar la dirección y conectar a **esa** dirección; si no, un DNS malicioso puede dar una pública al comprobar y `127.0.0.1` al conectar (*DNS rebinding*).
</details>

<details class="ej" markdown="1">
<summary>3. Tu equipo levanta con Docker Compose varios proyectos y, de repente, al arrancar la VPN de la empresa, la base de datos de staging (<code>172.20.5.10</code>) deja de responder desde tu portátil. ¿Qué está pasando y cómo lo arreglarías?</summary>

Docker reparte una `/16` de `172.16.0.0/12` a cada red que crea: `172.17` para `docker0` y luego `172.18`, `172.19`, `172.20`… Si un proyecto de Compose recibió `172.20.0.0/16`, tu máquina tiene la ruta «`172.20.0.0/16` por el *bridge* `br-…`». Si la VPN añade una ruta más general, como `172.16.0.0/12`, gana la de Docker por ser más específica (regla del prefijo más largo, capítulo 7) y tus paquetes hacia `172.20.5.10` acaban en un *bridge* local vacío.

Compruébalo con `ip route get 172.20.5.10`, que dice por qué interfaz sale. El arreglo duradero es que Docker reparta sus redes desde un rango que la empresa no use, con `default-address-pools` en `/etc/docker/daemon.json` (por ejemplo, `{"base": "10.200.0.0/16", "size": 24}`), y borrar la red que estorba.
</details>
