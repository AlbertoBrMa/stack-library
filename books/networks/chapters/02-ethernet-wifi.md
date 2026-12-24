# Ethernet y Wi-Fi: la red local

Antes de cruzar internet, un paquete tiene que dar el primer salto: de tu ordenador al router de casa, del servidor al switch del centro de datos, del contenedor al puente de Docker. Ese tramo entre vecinos, máquinas conectadas al mismo medio, es la **capa de enlace**, y en la práctica son dos tecnologías: **Ethernet** por cable y **Wi-Fi** por el aire. Las dos hablan con tramas casi iguales y direcciones MAC; lo que cambia es el medio, y con él casi todo lo demás.

Verás la trama Ethernet byte a byte, con su código de errores calculado en Python; qué dicen los bits de una MAC; cómo aprende un **switch** dónde está cada máquina (con un simulador); de dónde salen los 1500 bytes de la **MTU**; y por qué el Wi-Fi va peor que un cable aunque anuncie más velocidad.

## Del bit a la señal

La capa física convierte bits en voltajes, pulsos de luz u ondas de radio. No basta con «voltaje alto = 1»: el receptor tiene que saber cuándo empieza cada bit, y con mil ceros seguidos la línea se queda plana y pierde la cuenta. Por eso los datos se **codifican** para garantizar transiciones frecuentes (Manchester en 10 Mbit/s, 8b/10b en el gigabit por fibra, 64b/66b con aleatorizador en 10 Gbit/s) y el receptor recupera el **reloj** de ellas. Y como el cobre no lleva bien frecuencias muy altas, se meten más bits por símbolo con varios niveles de tensión: 1000BASE-T usa los cuatro pares a la vez, en los dos sentidos. De todo esto se encarga el chip PHY de la tarjeta; el sistema operativo solo ve tramas.

## La trama Ethernet

Una trama Ethernet (en su formato habitual, llamado Ethernet II) tiene esta forma:

![Campos de una trama Ethernet II, de izquierda a derecha: preámbulo y SFD (8 B, solo en el cable), MAC de destino (6 B), MAC de origen (6 B), tipo o EtherType (2 B), datos (de 46 a 1500 B) y FCS (4 B, un CRC-32). Una llave bajo los campos que van del destino al FCS indica que la trama mide de 64 a 1518 B; el preámbulo queda fuera.](figures/02-ethernet-frame.svg "La trama Ethernet II")

- **Preámbulo y SFD** (8 bytes): `10101010…` para sincronizar el reloj, terminado en `…10101011`. Lo consume la tarjeta.
- **Destino y origen**: MAC de 6 bytes. El destino va primero para que un switch decida en cuanto lo lee.
- **Tipo** (EtherType): qué protocolo va dentro. `0x0800` es IPv4, `0x86DD` IPv6, `0x0806` ARP, `0x8100` una etiqueta VLAN. Valores ≤ 1500 significan otra cosa: en el formato original del IEEE 802.3, ese campo era la longitud.
- **Datos**: entre 46 y 1500 bytes. Si la carga es menor de 46, la tarjeta la rellena con ceros.
- **FCS** (*frame check sequence*): un **CRC-32** de todo lo anterior (desde el destino), para detectar errores de transmisión.

El CRC es una división de polinomios en aritmética binaria sin acarreos (con XOR, *Cómo funciona un ordenador*, capítulo 5): el emisor trata la trama como un número enorme, la divide por un polinomio fijo de grado 32 y manda el resto. Detecta con seguridad cualquier error de un bit, de dos bits, de un número impar de bits y cualquier ráfaga de hasta 32 bits seguidos. Ethernet usa el mismo CRC-32 que zip, PNG y `zlib`, así que Python lo calcula con `zlib.crc32`. Construye una trama y su FCS (la carga lleva un EtherType de pruebas, `0x88B5`, reservado por el IEEE para experimentos locales):

```python
import struct
import zlib

print(hex(zlib.crc32(b"123456789")))  # => 0xcbf43926

def trama(destino: bytes, origen: bytes, tipo: int, datos: bytes) -> bytes:
    datos = datos.ljust(46, b"\x00")                      # relleno hasta el mínimo
    sin_fcs = destino + origen + struct.pack("!H", tipo) + datos
    fcs = zlib.crc32(sin_fcs)
    return sin_fcs + fcs.to_bytes(4, "little")           # el FCS viaja así

DIFUSION = bytes.fromhex("ffffffffffff")
MI_MAC = bytes.fromhex("00005e005301")                   # MAC de documentación
t = trama(DIFUSION, MI_MAC, 0x88B5, b"hola, red local")
print(len(t))  # => 64
print(t[-4:].hex())  # => 7e63b049
```

`0xcbf43926` es el valor de comprobación del CRC-32 para `123456789`: así sabes que tienes la variante correcta. El tipo va en orden de red (*big-endian*, `!H`: *Cómo funciona un ordenador*, capítulo 2), pero el FCS va al revés, porque Ethernet transmite cada byte empezando por el bit bajo. Para comprobar una trama hay un atajo: el CRC de la trama **con su FCS incluido** da siempre la misma constante, `0x2144df1c`:

```python
def trama_valida(t: bytes) -> bool:
    return zlib.crc32(t) == 0x2144DF1C

print(trama_valida(t))  # => True
dañada = bytearray(t)
dañada[20] ^= 0b0000_0001                                # un bit cambiado por ruido
print(trama_valida(bytes(dañada)))  # => False
```

Una trama con el FCS incorrecto **se descarta en silencio**, sin aviso ni retransmisión; recuperarse es cosa de TCP (capítulo 14). El CRC detecta ruido, no ataques: quien cambie la trama puede recalcularlo (para eso hay MAC criptográficos, capítulo 21). Y Linux no te enseña el FCS: la tarjeta lo comprueba y lo quita al recibir, y lo calcula al enviar, así que las capturas de `tcpdump` (capítulo 4) terminan en el último byte de datos.

## Direcciones MAC

Una dirección MAC son 48 bits, escritos como seis bytes en hexadecimal (`00:00:5e:00:53:01`). Viene grabada de fábrica en la tarjeta y es única por diseño: los tres primeros bytes son el **OUI** (*organizationally unique identifier*), que el IEEE asigna a cada fabricante, y los tres siguientes los numera el fabricante. `00:00:5e` es el OUI de la IANA, y el bloque `00:00:5e:00:53:xx` está reservado para documentación (RFC 9542): por eso lo uso en los ejemplos.

Dos bits del primer byte tienen un significado especial:

| Bit (del primer byte) | 0 | 1 |
|---|---|---|
| 0, el menos significativo: I/G | unidifusión: una tarjeta | multidifusión: un grupo |
| 1: U/L | universal: asignada por el fabricante | administrada localmente |

La dirección de **difusión** (*broadcast*) `ff:ff:ff:ff:ff:ff` es el caso extremo de multidifusión: todas las máquinas de la red local. La multidifusión de IPv4 usa direcciones `01:00:5e:…` y la de IPv6 `33:33:…`. El bit I/G es el **primero que se transmite** (Ethernet manda cada byte empezando por el bit bajo), así que un switch sabe si la trama es de grupo desde el primer bit del destino.

```python
def mac(texto: str) -> bytes:
    return bytes(int(parte, 16) for parte in texto.split(":"))

def describir(m: bytes) -> str:
    if m == DIFUSION:
        return "difusión"
    tipo = "multidifusión" if m[0] & 0b01 else "unidifusión"
    origen = "local" if m[0] & 0b10 else "universal"
    return f"{tipo}, {origen}, OUI {m[:3].hex(':')}"

print(describir(mac("00:00:5e:00:53:01")))  # => unidifusión, universal, OUI 00:00:5e
print(describir(mac("01:00:5e:00:00:fb")))  # => multidifusión, universal, OUI 01:00:5e
print(describir(mac("02:00:00:00:00:01")))  # => unidifusión, local, OUI 02:00:00
```

(La segunda es el grupo de mDNS, capítulo 6.) Las direcciones **administradas localmente** son las que se inventa el software: las interfaces virtuales de Docker, los pares veth, las máquinas virtuales… y los móviles. Una MAC fija emitida en cada Wi-Fi permite seguirte por la ciudad, así que Android (desde la 10) e iOS (desde la 14) usan **MAC aleatorias**, distintas por red y con el bit U/L a 1; un router que «reconoce» tus dispositivos por la MAC se confunde cuando cambian. Y las MAC solo valen **dentro de la red local**: en cada router la trama se rehace con las MAC del siguiente tramo, mientras la IP de destino viaja intacta (capítulo 6).

## Del hub al switch

El Ethernet original (1980) era un cable coaxial compartido por todas las máquinas; luego llegaron los *hubs*, que repetían cada bit a todos los puertos. Si dos máquinas transmitían a la vez, se producía una **colisión**. La solución fue **CSMA/CD** (*carrier sense multiple access with collision detection*):

1. Escucha: si alguien transmite, espera.
2. Transmite, y mientras lo haces, escucha si lo que hay en el cable coincide con lo que envías.
3. Si no coincide, ha habido colisión: manda una señal de interferencia (*jam*) para que todos se enteren y para.
4. Espera un tiempo aleatorio y vuelve a intentarlo. Tras la colisión número *n*, elige al azar entre 0 y 2ⁿ − 1 «ranuras» de espera (con *n* máximo 10), y tras 16 intentos se rinde.

De ahí viene el **tamaño mínimo de 64 bytes**: el emisor tiene que seguir transmitiendo el tiempo suficiente para que, si hay una colisión en el extremo más lejano del cable, la señal le vuelva a tiempo de notarla. 512 bits a 10 Mbit/s son 51,2 µs, lo que fijaba la longitud máxima de la red.

Los **switches** acabaron con eso: reciben cada trama entera y la envían **solo por el puerto donde está el destino**, y cada enlace es **full duplex** (los dos lados transmiten a la vez), así que no hay colisiones. Mi tarjeta tiene el contador de colisiones a cero (al final del capítulo).

¿Cómo sabe el switch qué máquina está en cada puerto? **Lo aprende**, mirando la MAC de **origen** de cada trama que recibe. El algoritmo cabe en unas líneas:

- Al recibir una trama por el puerto *p*: apunta «la MAC de origen está en *p*».
- Si el destino es de difusión o multidifusión, o no está en la tabla: **inunda** (la manda por todos los puertos menos *p*).
- Si el destino está en la tabla, en un puerto distinto de *p*: la reenvía solo por ese puerto. Si está en *p*, la descarta (ya ha llegado).
- Las entradas caducan (300 s por defecto en el estándar 802.1D) para olvidar máquinas que se han movido.

```python
class Switch:
    def __init__(self, puertos: int, caducidad: float = 300.0):
        self.puertos = range(puertos)
        self.caducidad = caducidad
        self.tabla: dict[bytes, tuple[int, float]] = {}   # MAC → (puerto, visto en)

    def recibir(self, t: bytes, puerto: int, ahora: float) -> list[int]:
        destino, origen = t[0:6], t[6:12]
        if not origen[0] & 1:                             # aprender (nunca de un grupo)
            self.tabla[origen] = (puerto, ahora)
        entrada = self.tabla.get(destino)
        if entrada and ahora - entrada[1] > self.caducidad:
            del self.tabla[destino]
            entrada = None
        if destino[0] & 1 or entrada is None:             # grupo o desconocido
            return [p for p in self.puertos if p != puerto]
        return [] if entrada[0] == puerto else [entrada[0]]

a, b, c = (mac(f"00:00:5e:00:53:0{n}") for n in (1, 2, 3))
sw = Switch(puertos=4)
print(sw.recibir(trama(b, a, 0x88B5, b"hola b"), puerto=0, ahora=0))  # => [1, 2, 3]
print(sw.recibir(trama(a, b, 0x88B5, b"hola a"), puerto=1, ahora=1))  # => [0]
print(sw.recibir(trama(b, a, 0x88B5, b"otra"), puerto=0, ahora=2))  # => [1]
print(sw.recibir(trama(DIFUSION, c, 0x88B5, b"todos"), puerto=2, ahora=3))  # => [0, 1, 3]
print(sw.recibir(trama(b, a, 0x88B5, b"tarde"), puerto=0, ahora=400))  # => [1, 2, 3]
```

La primera trama a B se inunda porque el switch aún no sabe dónde está B; la respuesta de B le enseña que está en el puerto 1, y desde entonces A y B hablan sin molestar a nadie. La difusión siempre se inunda. Y 400 segundos después, la entrada de B ha caducado y vuelve a inundar.

De aquí salen dos problemas reales. Con dos cables entre dos switches, una difusión da vueltas para siempre (una **tormenta de difusión**); por eso existe el protocolo *spanning tree*, que desactiva enlaces hasta dejar un árbol. Y un atacante que llena la tabla con MAC inventadas convierte el switch en un *hub* que se lo inunda todo.

### VLAN

Una **VLAN** (IEEE 802.1Q) divide un switch físico en varias redes lógicas separadas: la de invitados, la de cámaras, la de oficina. Cada puerto pertenece a una VLAN, y en los enlaces entre switches (o hacia un servidor que está en varias) las tramas llevan una **etiqueta** de 4 bytes metida entre la MAC de origen y el tipo:

```python
def etiquetar(t: bytes, vid: int, prioridad: int = 0) -> bytes:
    """Inserta una etiqueta 802.1Q y recalcula el FCS."""
    tci = (prioridad << 13) | vid                       # 3 bits PCP, 1 bit DEI, 12 bits VID
    sin_fcs = t[:12] + struct.pack("!HH", 0x8100, tci) + t[12:-4]
    return sin_fcs + zlib.crc32(sin_fcs).to_bytes(4, "little")

v = etiquetar(t, vid=20)
print(v[12:16].hex(" "))  # => 81 00 00 14
print(len(v), trama_valida(v))  # => 68 True
```

`0x8100` avisa de la etiqueta: 3 bits de prioridad, 1 de DEI y 12 con la VLAN (1 a 4094). El tipo real va después.

## La MTU

La **MTU** (*maximum transmission unit*) es la carga máxima de una trama. En Ethernet, **1500 bytes**, sin razón física profunda: un compromiso de finales de los setenta entre la memoria de las tarjetas, la eficiencia y el reparto de un medio compartido, que se quedó porque cambiarla rompería todo lo existente.

Quien la sufre es IP: un paquete no puede superar la MTU de ningún enlace del camino. Si hay un tramo menor (un túnel VPN, o PPPoE, que deja 1492), el paquete se fragmenta o se descarta (capítulos 7 y 25). TCP lo evita anunciando en su *handshake* el segmento máximo, el MSS: con MTU 1500, 1460 bytes (1500 − 20 de IP − 20 de TCP). Los centros de datos usan a menudo ***jumbo frames*** de 9000 bytes, que solo funcionan si **todo** el tramo los admite, y `lo` tiene 65536 en Linux, porque no hay cable que limite.

## Wi-Fi: el aire es compartido

El Wi-Fi (IEEE 802.11) lleva tramas con MAC, y el *driver* las presenta a Linux como tramas Ethernet. Pero **el aire es un medio compartido**, como el coaxial de 1980, con tus dispositivos, los del vecino y el microondas.

Y en el aire no se pueden detectar colisiones: la señal propia, a centímetros de la antena, ahoga cualquier señal lejana. Así que el Wi-Fi intenta **evitarlas** en lugar de detectarlas, con **CSMA/CA** (*collision avoidance*): antes de transmitir, escucha el canal; si está libre, espera además un tiempo aleatorio (si alguien empieza mientras tanto, congela la cuenta); y como no puede saber si su trama ha llegado bien, **el receptor confirma cada trama unidifusión con un ACK de la capa de enlace**. Sin ACK, el emisor reintenta varias veces antes de rendirse. Las tramas de difusión no se confirman, y por eso se pierden más en Wi-Fi.

Queda el **nodo oculto**: dos portátiles que oyen al router pero no entre sí transmiten a la vez; para eso existe el intercambio opcional RTS/CTS, en el que el router concede el turno en voz alta.

Por todo esto, el Wi-Fi va peor que un cable aunque la cifra del router sea mayor:

- **Tiempo de aire compartido.** Todos los dispositivos del canal (también los de redes vecinas) se turnan, y las esperas, los ACK y las cabeceras de radio se comen capacidad.
- **Distancia y paredes.** Con peor señal, el Wi-Fi usa modulaciones más lentas; un dispositivo lejano ocupa más tiempo de aire para mandar lo mismo y frena a todos.
- **Retransmisiones.** Cada trama perdida se repite en la capa de enlace, y se nota como **latencia variable** (*jitter*), lo que estropea una videollamada.

**2,4 GHz** llega más lejos, pero solo caben tres canales de 20 MHz sin solaparse (1, 6 y 11) y está saturada. **5 GHz** tiene más canales y más anchos, con menos alcance. **6 GHz** es espacio nuevo, solo para dispositivos modernos; en la Unión Europea está abierta para Wi-Fi la parte baja (5945–6425 MHz), y el destino de la parte alta seguía en discusión entre el Wi-Fi y la telefonía móvil cuando escribí esto.

Los estándares, con el nombre comercial que les da la Wi-Fi Alliance desde 2018:

| Nombre | Estándar IEEE | Bandas | Novedades principales |
|---|---|---|---|
| Wi-Fi 4 | 802.11n (2009) | 2,4 y 5 GHz | MIMO: varias antenas a la vez |
| Wi-Fi 5 | 802.11ac (2013) | 5 GHz | canales de 80 y 160 MHz |
| Wi-Fi 6 / 6E | 802.11ax (2021) | 2,4, 5 y (6E) 6 GHz | OFDMA: varios clientes en la misma transmisión |
| Wi-Fi 7 | 802.11be (publicado en 2025) | 2,4, 5 y 6 GHz | canales de 320 MHz (solo en 6 GHz), 4096-QAM, MLO: varias bandas a la vez |

La Wi-Fi Alliance empezó a certificar Wi-Fi 7 en enero de 2024 con un borrador, antes de que el IEEE lo publicara (julio de 2025). Las velocidades máximas anunciadas suman todas las antenas y canales en condiciones ideales; a dos habitaciones del router verás una fracción. Mi máquina no tiene Wi-Fi: todas las salidas reales del libro son por cable.

## La red local de mi máquina

`ip link` lista las interfaces de red con su estado y su dirección de enlace. En mi máquina (con las MAC anonimizadas: las he sustituido por direcciones de ejemplo; la lista está recortada):

```bash
ip link show
```

```text
1: lo: <LOOPBACK,UP,LOWER_UP> mtu 65536 qdisc noqueue state UNKNOWN mode DEFAULT group default qlen 1000
    link/loopback 00:00:00:00:00:00 brd 00:00:00:00:00:00
2: enp5s0: <BROADCAST,MULTICAST,UP,LOWER_UP> mtu 1500 qdisc fq_codel state UP mode DEFAULT group default qlen 1000
    link/ether 02:00:00:00:00:01 brd ff:ff:ff:ff:ff:ff
    altname enx020000000001
7: docker0: <BROADCAST,MULTICAST,UP,LOWER_UP> mtu 1500 qdisc noqueue state UP mode DEFAULT group default qlen 0
    link/ether 02:00:00:00:00:07 brd ff:ff:ff:ff:ff:ff
13: vetheaae777@if2: <BROADCAST,MULTICAST,UP,LOWER_UP> mtu 1500 qdisc noqueue master docker0 state UP mode DEFAULT group default qlen 0
    link/ether 02:00:00:00:00:0d brd ff:ff:ff:ff:ff:ff link-netnsid 1
…
```

`enp5s0` es la tarjeta (*en* de Ethernet, bus PCI 5, ranura 0); `UP` es que está activada y `LOWER_UP` que hay señal en el cable. `docker0` es un **bridge**, un switch en software como el de antes, y cada `veth` es un «cable» virtual con el otro extremo en un contenedor (capítulo 23).

`ethtool` pregunta al *driver* por el enlace físico (sin privilegios, con algún aviso):

```bash
ethtool enp5s0
```

```text
netlink error: Operation not permitted
Settings for enp5s0:
	Supported link modes:   10baseT/Half 10baseT/Full
	                        100baseT/Half 100baseT/Full
	                        1000baseT/Full
	                        2500baseT/Full
…
	Link partner advertised link modes:  10baseT/Half 10baseT/Full
	                                     100baseT/Half 100baseT/Full
	                                     1000baseT/Half 1000baseT/Full
…
	Speed: 1000Mb/s
	Duplex: Full
	Auto-negotiation: on
…
	Link detected: yes
```

(Recortada.) Es la **autonegociación**: mi tarjeta admite 2,5 Gbit/s, el router anuncia hasta 1 Gbit/s y acuerdan 1000 Mbit/s **full duplex**. Un `Speed: 100Mb/s` en un equipo gigabit suele ser un cable dañado. Y los contadores, con `ip -s link`:

```bash
ip -s link show enp5s0
```

```text
2: enp5s0: <BROADCAST,MULTICAST,UP,LOWER_UP> mtu 1500 qdisc fq_codel state UP mode DEFAULT group default qlen 1000
    link/ether 02:00:00:00:00:01 brd ff:ff:ff:ff:ff:ff
    RX:   bytes  packets errors dropped  missed   mcast
    72753658783 59034698      0       0       0   14570
    TX:   bytes  packets errors dropped carrier collsns
    62541595507 69235237      0       0       0       0
```

59 millones de tramas, ninguna con errores, y **cero colisiones** (`collsns`). Si `errors` crece, sospecha del cable; si crece `dropped`, la máquina no da abasto (capítulo 3).

## Resumen

- Una trama Ethernet lleva **MAC de destino, MAC de origen, EtherType, datos (46–1500 bytes) y FCS**, un **CRC-32** (el de `zlib.crc32`) que detecta errores; una trama dañada se descarta en silencio.
- Una **MAC** son 48 bits: OUI del fabricante y número de serie. El bit bajo del primer byte marca multidifusión; el siguiente, dirección local (interfaces virtuales, **MAC aleatorias** de los móviles). Solo valen dentro de la red local.
- Los *hubs* compartían el medio (**CSMA/CD**). Los **switches** aprenden el puerto de cada MAC de origen, reenvían solo por ese puerto e inundan lo desconocido y la difusión; en full duplex no hay colisiones. Las **VLAN** añaden una etiqueta de 4 bytes.
- La **MTU** de Ethernet es 1500 bytes por compromiso histórico; un tramo con MTU menor causa fragmentación o pérdidas.
- El **Wi-Fi** comparte el aire: evita colisiones (**CSMA/CA**) y confirma cada trama. Distancia, interferencias y dispositivos lentos reducen la capacidad y añaden latencia variable.
- `ip link`, `ip -s link` y `ethtool` muestran interfaces, contadores y la negociación del enlace.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un switch acaba de arrancar con la tabla vacía. La máquina A (puerto 0) manda una trama a B (puerto 1); B responde a A; luego C (puerto 2) manda una trama a A. ¿Por qué puertos sale cada trama? ¿Llega a enterarse C de la primera conversación?</summary>

```python
sw2 = Switch(puertos=3)
print(sw2.recibir(trama(b, a, 0x88B5, b"1"), puerto=0, ahora=0))  # => [1, 2]
print(sw2.recibir(trama(a, b, 0x88B5, b"2"), puerto=1, ahora=1))  # => [0]
print(sw2.recibir(trama(a, c, 0x88B5, b"3"), puerto=2, ahora=2))  # => [0]
```

La primera se inunda, así que **C sí la recibe**: su tarjeta la descarta porque no es para ella, salvo que esté capturando en modo promiscuo (capítulo 4). El switch aprende entonces que A está en el puerto 0, y lo demás va directo.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe una función <code>parsear(t)</code> que reciba una trama completa (con FCS), compruebe el FCS y devuelva un diccionario con destino, origen, tipo, VLAN (o <code>None</code>) y datos. Pruébala con las tramas <code>t</code> y <code>v</code> del capítulo.</summary>

```python
def parsear(t: bytes) -> dict:
    if not trama_valida(t):
        raise ValueError("FCS incorrecto")
    destino, origen = t[0:6], t[6:12]
    (tipo,) = struct.unpack("!H", t[12:14])
    vlan, inicio = None, 14
    if tipo == 0x8100:                               # hay etiqueta: el tipo real va después
        tci, tipo = struct.unpack("!HH", t[14:18])
        vlan, inicio = tci & 0x0FFF, 18
    return {"destino": destino.hex(":"), "origen": origen.hex(":"),
            "tipo": hex(tipo), "vlan": vlan, "datos": t[inicio:-4]}

print(parsear(t)["tipo"], parsear(t)["vlan"])  # => 0x88b5 None
print(parsear(v)["tipo"], parsear(v)["vlan"])  # => 0x88b5 20
print(parsear(v)["datos"][:15])  # => b'hola, red local'
```

Los datos incluyen el relleno de ceros: Ethernet no sabe cuánto ocupaba la carga. Por eso IPv4 lleva su propia longitud (capítulo 5).
</details>

<details class="ej" markdown="1">
<summary>3. Un usuario se queja de que las videollamadas desde su portátil «van a tirones» en la oficina, aunque un test de velocidad le da 300 Mbit/s. Por cable, en la misma mesa, van perfectas. ¿Qué está pasando y qué le propondrías?</summary>

El test mide el **caudal** medio; la videollamada sufre con la **latencia variable**. En Wi-Fi cada trama compite por el aire, espera turnos aleatorios y se retransmite si se pierde: la media apenas baja, pero hay picos de decenas de milisegundos, y una llamada no puede esperar a los paquetes tardíos.

Un `ping` largo al router por Wi-Fi y por cable lo delata: la media se parece, pero la desviación (`mdev`) y los máximos no. Soluciones: cable para los puestos fijos, clientes en 5 o 6 GHz con canales menos ocupados, y más puntos de acceso con menos potencia (menos clientes por canal).
</details>
