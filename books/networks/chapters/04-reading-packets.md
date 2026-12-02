# Leer paquetes

Cuando algo va mal en una red (una conexión que se cuelga, un servidor que «no recibe nada», un proxy que corta a los 60 segundos), la verdad está en los paquetes que cruzan el cable. Capturarlos y leerlos es la herramienta de diagnóstico más potente de las redes, y no es difícil: **un paquete son bytes**, con campos en posiciones fijas que describe un RFC.

Vas a leer y escribir cabeceras IPv4 y UDP con `struct`, calcular el *checksum* de internet (RFC 1071), generar y leer ficheros **pcap** en Python, y usar **tcpdump**: capturar sin ser root, leer su salida y entender cómo compila sus filtros a un programa que corre en el kernel.

## Un paquete son bytes

Este es un paquete real, capturado en mi máquina con `tcpdump -X` (lo harás tú más adelante en el capítulo): un datagrama UDP con el texto `hola`, enviado de `127.0.0.1:5555` a `127.0.0.1:9999`.

```text
0x0000:  4500 0020 42e1 4000 4011 f9e9 7f00 0001  E...B.@.@.......
0x0010:  7f00 0001 15b3 270f 000c fe1f 686f 6c61  ......'.....hola
```

Son 32 bytes: 20 de cabecera IPv4, 8 de cabecera UDP y 4 de datos. La cabecera IPv4 se define en el RFC 791 con un diagrama que verás muchas veces, en filas de 32 bits:

```text
 0                   1                   2                   3
 0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6 7 8 9 0 1
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|Version|  IHL  |   DSCP/ECN    |          Total Length         |
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|         Identification        |Flags|      Fragment Offset    |
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|  Time to Live |    Protocol   |         Header Checksum       |
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|                       Source Address                          |
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|                    Destination Address                        |
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
```

Los números de varios bytes van en **orden de red**, *big-endian* (*Cómo funciona un ordenador*, capítulo 2), y tu CPU es *little-endian*. `struct` convierte con un formato: `!` es orden de red, `B` un byte, `H` dos, `I` cuatro y `4s` cuatro bytes tal cual.

```python
import ipaddress
import struct

paquete = bytes.fromhex("45000020 42e14000 4011f9e9 7f000001 7f000001"
                        "15b3270f 000cfe1f 686f6c61")

(ver_ihl, tos, longitud, ident, flags_frag, ttl, proto, checksum,
 origen, destino) = struct.unpack("!BBHHHBBH4s4s", paquete[:20])

print(ver_ihl >> 4, (ver_ihl & 0x0F) * 4)  # => 4 20
print(longitud, ttl, proto)  # => 32 64 17
print(ipaddress.IPv4Address(origen), ipaddress.IPv4Address(destino))  # => 127.0.0.1 127.0.0.1
print(bool(flags_frag & 0x4000), flags_frag & 0x1FFF)  # => True 0
print(hex(checksum))  # => 0xf9e9
```

El primer byte, `0x45`, lleva dos campos de 4 bits, que se separan con desplazamientos y máscaras (*Cómo funciona un ordenador*, capítulo 5): la versión (4) y el IHL, la longitud de la cabecera en palabras de 32 bits (5, o sea, 20 bytes). El TTL es 64 (el inicial de Linux), el protocolo **17** es UDP (6 sería TCP) y está activado el bit DF (*don't fragment*). El capítulo 5 explica cada campo; aquí importa la técnica. Tras la cabecera IP va la UDP (RFC 768): puertos de origen y destino, longitud y *checksum*, 16 bits cada uno.

```python
ihl = (ver_ihl & 0x0F) * 4
p_origen, p_destino, long_udp, cs_udp = struct.unpack("!HHHH", paquete[ihl:ihl + 8])
print(p_origen, p_destino, long_udp)  # => 5555 9999 12
print(paquete[ihl + 8:])  # => b'hola'
```

La longitud de UDP cuenta cabecera y datos (8 + 4 = 12), mientras que `tcpdump` escribe `UDP, length 4`, solo la carga. Cada herramienta y cada campo cuentan distinto: al escribir un *parser* a mano, **compara siempre lo que lees con lo que dice otra herramienta**.

## El *checksum* de internet

IPv4, UDP, TCP e ICMP protegen sus cabeceras con el mismo algoritmo, el **checksum de internet** (RFC 1071): la **suma en complemento a uno** de los datos tomados como palabras de 16 bits, negada. En la práctica:

1. Divide los datos en palabras de 16 bits (en orden de red). Si sobra un byte, añade un cero.
2. Súmalas todas. Cada vez que la suma pase de 16 bits, suma el acarreo de vuelta a los 16 bits bajos (*end-around carry*).
3. Niega bit a bit el resultado (`~`): eso es el *checksum*.

```python
def checksum(datos: bytes) -> int:
    if len(datos) % 2:
        datos += b"\x00"
    suma = sum(struct.unpack(f"!{len(datos) // 2}H", datos))
    while suma >> 16:                         # plegar los acarreos
        suma = (suma & 0xFFFF) + (suma >> 16)
    return ~suma & 0xFFFF

print(hex(checksum(bytes.fromhex("0001f203f4f5f6f7"))))  # => 0x220d
```

Ese es el ejemplo numérico del propio RFC 1071: la suma de esos ocho bytes es `0xddf2` y su complemento, `0x220d`. Para calcular el *checksum* de una cabecera, el campo se pone a cero mientras se suma. Y para **comprobarla** hay un atajo: si sumas la cabecera **con** su *checksum* dentro, el resultado (antes de negar) es `0xFFFF`, así que la función devuelve 0:

```python
cabecera = paquete[:20]
sin_cs = cabecera[:10] + b"\x00\x00" + cabecera[12:]
print(hex(checksum(sin_cs)))  # => 0xf9e9
print(checksum(cabecera))  # => 0
```

Se eligió por ser rapidísimo (solo sumas) y porque un router puede **actualizarlo** sin recalcularlo entero cuando cambia el TTL (RFC 1624). A cambio, detecta mucho peor que un CRC: no ve dos palabras intercambiadas, porque la suma es la misma. Es solo una red de seguridad más, junto al CRC de Ethernet (capítulo 2) y la criptografía de TLS (capítulo 21).

## UDP y la pseudocabecera

El *checksum* de UDP (y el de TCP) incluye además una **pseudocabecera** con las IP de origen y destino, el protocolo y la longitud, que no viaja: los dos extremos la reconstruyen, para detectar un paquete entregado a la máquina equivocada. Construye las dos cabeceras desde cero y compáralas con el paquete capturado:

```python
def construir_ipv4(origen: str, destino: str, proto: int, carga: bytes,
                   ident: int = 0, ttl: int = 64) -> bytes:
    sin_cs = struct.pack("!BBHHHBBH4s4s", 0x45, 0, 20 + len(carga), ident, 0x4000,
                         ttl, proto, 0, ipaddress.IPv4Address(origen).packed,
                         ipaddress.IPv4Address(destino).packed)
    cs = checksum(sin_cs)
    return sin_cs[:10] + struct.pack("!H", cs) + sin_cs[12:] + carga

def construir_udp(origen: str, destino: str, p_origen: int, p_destino: int,
                  datos: bytes) -> bytes:
    longitud = 8 + len(datos)
    pseudo = (ipaddress.IPv4Address(origen).packed + ipaddress.IPv4Address(destino).packed
              + struct.pack("!BBH", 0, 17, longitud))
    sin_cs = struct.pack("!HHHH", p_origen, p_destino, longitud, 0) + datos
    cs = checksum(pseudo + sin_cs) or 0xFFFF      # 0 significa «sin checksum» en UDP
    return sin_cs[:6] + struct.pack("!H", cs) + sin_cs[8:]

udp = construir_udp("127.0.0.1", "127.0.0.1", 5555, 9999, b"hola")
mio = construir_ipv4("127.0.0.1", "127.0.0.1", 17, udp, ident=0x42E1)
print(mio[:20] == paquete[:20])  # => True
print(mio[20:26] == paquete[20:26], mio[28:] == paquete[28:])  # => True True
print(hex(struct.unpack("!H", mio[26:28])[0]))  # => 0xf040
```

La cabecera IPv4 coincide byte a byte. La UDP también, **salvo el *checksum***: yo calculo `0xf040` y el paquete capturado lleva `0xfe1f`. ¿Está mal el mío? Mira qué es `0xfe1f`:

```python
pseudo = paquete[12:20] + struct.pack("!BBH", 0, 17, 12)
print(hex(0xFFFF - checksum(pseudo)))  # => 0xfe1f
```

Es la suma (sin negar) de la pseudocabecera sola: la huella del ***checksum offload***. Linux deja que la tarjeta calcule los *checksums* al enviar: escribe en el campo la suma parcial de la pseudocabecera y la tarjeta la completa antes de transmitir. `tcpdump` captura **antes** de la tarjeta, así que ve el valor a medias (en `lo`, que no sale de la máquina, nunca se completa). Con `-vv`, verás avisos de *checksum* incorrecto en el tráfico saliente que no son ningún problema.

## El formato pcap

`tcpdump -w fichero` guarda los paquetes en formato **pcap**, el de la biblioteca libpcap, que leen Wireshark, Scapy y casi cualquier herramienta de redes. Es un formato muy simple: una **cabecera global** de 24 bytes y, después, cada paquete precedido de una **cabecera de registro** de 16.

| Cabecera global | Bytes | Qué es |
|---|---|---|
| *magic* | 4 | `0xa1b2c3d4`: dice el orden de bytes del fichero |
| versión | 2 + 2 | 2.4 |
| zona horaria, precisión | 4 + 4 | siempre 0 |
| *snaplen* | 4 | bytes máximos guardados de cada paquete |
| tipo de enlace | 4 | 1 = Ethernet |

| Cabecera de cada paquete | Bytes | Qué es |
|---|---|---|
| segundos, microsegundos | 4 + 4 | marca de tiempo |
| longitud guardada | 4 | bytes que siguen en el fichero |
| longitud original | 4 | lo que medía el paquete (mayor si se recortó con `-s`) |

El que escribe pone el *magic* en **su** orden de bytes, y el que lee sabe por él si el fichero es *big* o *little-endian*. Genera un pcap con dos tramas UDP y léelo de vuelta:

```python
import os
import tempfile

def escribir_pcap(ruta: str, tramas: list[tuple[float, bytes]]) -> None:
    with open(ruta, "wb") as f:
        f.write(struct.pack("<IHHiIII", 0xA1B2C3D4, 2, 4, 0, 0, 262144, 1))
        for instante, trama in tramas:
            seg, usec = int(instante), round(instante % 1 * 1_000_000)
            f.write(struct.pack("<IIII", seg, usec, len(trama), len(trama)))
            f.write(trama)

def leer_pcap(datos: bytes) -> list[tuple[float, bytes]]:
    magic = datos[:4]
    orden = "<" if magic == bytes.fromhex("d4c3b2a1") else ">"
    _, _, _, _, _, _, enlace = struct.unpack(orden + "IHHiIII", datos[:24])
    assert enlace == 1, "solo Ethernet"
    paquetes, pos = [], 24
    while pos < len(datos):
        seg, usec, guardada, _ = struct.unpack(orden + "IIII", datos[pos:pos + 16])
        paquetes.append((seg + usec / 1e6, datos[pos + 16:pos + 16 + guardada]))
        pos += 16 + guardada
    return paquetes

ceros = bytes(12)                                 # MAC de destino y origen de «lo»
tramas = [(1000.25, ceros + b"\x08\x00" + mio),
          (1000.50, ceros + b"\x08\x00" + construir_ipv4(
              "127.0.0.1", "127.0.0.1", 17,
              construir_udp("127.0.0.1", "127.0.0.1", 9999, 5555, b"adios")))]

with tempfile.TemporaryDirectory() as tmp:
    ruta = os.path.join(tmp, "prueba.pcap")
    escribir_pcap(ruta, tramas)
    with open(ruta, "rb") as f:
        contenido = f.read()

def resumen(instante: float, trama: bytes) -> str:
    ip = trama[14:]
    ihl = (ip[0] & 0x0F) * 4
    po, pd, lon, _ = struct.unpack("!HHHH", ip[ihl:ihl + 8])
    return f"{instante} {po} → {pd} {ip[ihl + 8:ihl + lon]!r}"

leidos = leer_pcap(contenido)
print(len(contenido))  # => 149
print(resumen(*leidos[0]))  # => 1000.25 5555 → 9999 b'hola'
print(resumen(*leidos[1]))  # => 1000.5 9999 → 5555 b'adios'
```

24 bytes de cabecera más 16 + 46 y 16 + 47 de los dos paquetes: 149. Linux presenta `lo` como Ethernet con MAC a ceros; por eso los 12 bytes a cero y el tipo `0x0800`. Y uso la longitud **de UDP** para cortar los datos, porque una trama puede llevar relleno (capítulo 2).

Ahora con un fichero de verdad. Estos son los 86 bytes del pcap que guardó `tcpdump -w` al capturar el paquete del principio del capítulo:

```python
real = bytes.fromhex(
    "d4c3b2a102000400000000000000000000000400010000001677106b4d7e"
    "0c002e0000002e00000000000000000000000000000008004500002042e1"
    "40004011f9e97f0000017f00000115b3270f000cfe1f686f6c61")

print(len(real), real[:4].hex())  # => 86 d4c3b2a1
[(instante, trama)] = leer_pcap(real)
print(trama[14:] == paquete)  # => True
```

El *magic* `d4 c3 b2 a1` dice que el fichero es *little-endian*, porque lo escribió un x86. La marca de tiempo son segundos desde el 1 de enero de 1970 (el tiempo Unix) más microsegundos:

```python
import datetime

print(datetime.datetime.fromtimestamp(int(instante), datetime.UTC))  # => 2026-12-02 19:52:54+00:00
```

Wireshark guarda por defecto en **pcapng**, el sucesor del formato (varias interfaces, comentarios, metadatos); `tcpdump` escribe pcap clásico, y los dos leen ambos.

## tcpdump

**tcpdump** usa libpcap, que en Linux abre un socket `AF_PACKET`: recibe **copias** de todas las tramas que entran y salen de una interfaz. Como eso permite leer el tráfico de todos los usuarios, Linux exige la capacidad **`CAP_NET_RAW`** (*Sistemas operativos*, capítulo 22). Sin ella:

```bash
tcpdump -i lo -c 1
```

```text
tcpdump: lo: You don't have permission to perform this capture on that device
(Attempt to create packet socket failed - CAP_NET_RAW may be required)
```

Sin `sudo` hay un truco limpio: `unshare -rn` crea un **namespace de usuario** en el que eres root y un **namespace de red** nuevo y vacío (*Sistemas operativos*, capítulo 23). Tienes todas las capacidades, pero solo sobre esa red aislada, con una `lo` apagada; ahí capturas el tráfico de los programas que lances dentro:

```bash
unshare -rn sh -c 'ip link set lo up
    tcpdump -i lo -nn -c 1 -w udp.pcap udp &
    sleep 0.5; python3 udp.py; wait'
tcpdump -nn -v -X -r udp.pcap
```

```text
reading from file udp.pcap, link-type EN10MB (Ethernet), snapshot length 262144
20:52:54.818765 IP (tos 0x0, ttl 64, id 17121, offset 0, flags [DF], proto UDP (17), length 32)
    127.0.0.1.5555 > 127.0.0.1.9999: UDP, length 4
	0x0000:  4500 0020 42e1 4000 4011 f9e9 7f00 0001  E...B.@.@.......
	0x0010:  7f00 0001 15b3 270f 000c fe1f 686f 6c61  ......'.....hola
```

Los mismos campos que sacaste a mano. El límite es obvio: el *namespace* no ve tu tráfico a internet, que exige root en el anfitrión. En este libro, internet se estudia con `curl -v`, `dig`, `ss` y `traceroute`, y las capturas se hacen en `localhost` o en redes virtuales.

Las opciones que más usarás:

| Opción | Para qué |
|---|---|
| `-i lo` / `-i any` | Interfaz donde capturar (`any`: todas, sin cabecera Ethernet) |
| `-n` / `-nn` | No traducir direcciones a nombres / tampoco puertos (evita consultas DNS lentas) |
| `-c 10` | Parar tras 10 paquetes |
| `-w f.pcap` / `-r f.pcap` | Guardar en fichero / leer de fichero |
| `-v`, `-vv` | Más detalle de las cabeceras |
| `-X` / `-A` | Volcar el contenido en hexadecimal y ASCII / solo ASCII |
| `-e` / `-s 96` | Mostrar las MAC / guardar solo 96 bytes de cada paquete |
| `--immediate-mode` | Entregar cada paquete en cuanto llega, sin acumular |

La última la aprendí a golpes: al capturar con `-w` y parar con `kill`, el fichero quedaba vacío, porque libpcap recoge los paquetes del kernel en bloques y aún no había recogido ninguno. Con `--immediate-mode` (o `-c`) no pasa.

Una petición HTTP mínima a un servidor en el puerto 8080, capturada igual:

```bash
tcpdump -nn -r http.pcap
```

```text
20:53:28.390582 IP 127.0.0.1.37474 > 127.0.0.1.8080: Flags [S], seq 3039919276, win 65495, options [mss 65495,sackOK,TS val 1045567620 ecr 0,nop,wscale 10], length 0
20:53:28.390589 IP 127.0.0.1.8080 > 127.0.0.1.37474: Flags [S.], seq 1704776849, ack 3039919277, win 65483, options [mss 65495,sackOK,TS val 1794638139 ecr 1045567620,nop,wscale 10], length 0
20:53:28.390595 IP 127.0.0.1.37474 > 127.0.0.1.8080: Flags [.], ack 1, win 64, options [nop,nop,TS val 1045567620 ecr 1794638139], length 0
20:53:28.390608 IP 127.0.0.1.37474 > 127.0.0.1.8080: Flags [P.], seq 1:36, ack 1, win 64, options [nop,nop,TS val 1045567620 ecr 1794638139], length 35: HTTP: GET / HTTP/1.1
20:53:28.390610 IP 127.0.0.1.8080 > 127.0.0.1.37474: Flags [.], ack 36, win 64, options [nop,nop,TS val 1794638139 ecr 1045567620], length 0
20:53:28.390629 IP 127.0.0.1.8080 > 127.0.0.1.37474: Flags [P.], seq 1:44, ack 36, win 64, options [nop,nop,TS val 1794638139 ecr 1045567620], length 43: HTTP: HTTP/1.1 200 OK
20:53:28.390633 IP 127.0.0.1.37474 > 127.0.0.1.8080: Flags [.], ack 44, win 64, options [nop,nop,TS val 1045567620 ecr 1794638139], length 0
20:53:28.390646 IP 127.0.0.1.37474 > 127.0.0.1.8080: Flags [F.], seq 36, ack 44, win 64, options [nop,nop,TS val 1045567620 ecr 1794638139], length 0
20:53:28.390651 IP 127.0.0.1.8080 > 127.0.0.1.37474: Flags [F.], seq 44, ack 37, win 64, options [nop,nop,TS val 1794638139 ecr 1045567620], length 0
20:53:28.390659 IP 127.0.0.1.37474 > 127.0.0.1.8080: Flags [.], ack 45, win 64, options [nop,nop,TS val 1045567620 ecr 1794638139], length 0
```

Cada línea: hora, `origen.puerto > destino.puerto`, las ***flags*** de TCP (`S` SYN, `.` ACK, `P` PUSH, `F` FIN, `R` RST) y detalles. Es la conversación completa: *handshake* (`[S]`, `[S.]`, `[.]`), petición de 35 bytes y su ACK, respuesta de 43 y su ACK, y cierre con dos FIN y un ACK; los números de secuencia se muestran **relativos** al inicial (`seq 1:36`). El capítulo 13 la recorre campo a campo. Con `-A`, el contenido en ASCII:

```bash
tcpdump -nn -A -r http.pcap 'tcp[tcpflags] & tcp-push != 0 and dst port 8080'
```

```text
20:53:28.390608 IP 127.0.0.1.37474 > 127.0.0.1.8080: Flags [P.], seq 3039919277:3039919312, ack 1704776850, win 64, options [nop,nop,TS val 1045567620 ecr 1794638139], length 35: HTTP: GET / HTTP/1.1
E..W.G@.@.9X.........b...1|.e......@.K.....
>R..j..;GET / HTTP/1.1
Host: localhost

```

Tras las cabeceras mostradas como texto, la petición HTTP tal cual: así de visible es HTTP sin cifrar para quien capture en el camino. Con HTTPS solo verías bytes aleatorios (capítulo 22).

## Los filtros y su compilación

La expresión del final de la orden es un **filtro** de libpcap: protocolos (`tcp`, `udp`, `icmp`, `arp`, `ip6`), direcciones (`host 192.0.2.7`, `net 192.0.2.0/24`), puertos (`port 443`, `portrange 8000-8100`), con `src`/`dst` para fijar el sentido, combinados con `and`, `or`, `not` y paréntesis (entre comillas), y acceso a bytes: `tcp[13] & 2 != 0`, o `tcp[tcpflags] & tcp-syn != 0`, para los SYN.

libpcap compila el filtro a un programa para la máquina virtual **BPF** (*Berkeley Packet Filter*, 1992) y lo carga en el kernel, que lo ejecuta sobre cada paquete: lo que no pasa ni siquiera se copia al proceso. `tcpdump -d` muestra el programa:

```bash
tcpdump -d 'tcp port 8080'
```

```text
(000) ldh      [12]
(001) jeq      #0x86dd          jt 2	jf 8
(002) ldb      [20]
(003) jeq      #0x6             jt 4	jf 19
(004) ldh      [54]
(005) jeq      #0x1f90          jt 18	jf 6
(006) ldh      [56]
(007) jeq      #0x1f90          jt 18	jf 19
(008) jeq      #0x800           jt 9	jf 19
(009) ldb      [23]
(010) jeq      #0x6             jt 11	jf 19
(011) ldh      [20]
(012) jset     #0x1fff          jt 19	jf 13
(013) ldxb     4*([14]&0xf)
(014) ldh      [x + 14]
(015) jeq      #0x1f90          jt 18	jf 16
(016) ldh      [x + 16]
(017) jeq      #0x1f90          jt 18	jf 19
(018) ret      #262144
(019) ret      #0
```

Los desplazamientos cuentan desde el inicio de la trama. `ldh [12]` carga el EtherType. Si es `0x86dd` (IPv6), comprueba que el byte 20 («siguiente cabecera») sea 6 (TCP) y compara los puertos en 54 y 56 (la cabecera IPv6 mide siempre 40 bytes). Si es `0x800` (IPv4), comprueba el protocolo (byte 23), que **no sea un fragmento** (`jset #0x1fff`), calcula en el registro X el IHL, `4*([14]&0xf)`, y compara los puertos con `0x1f90`, que es 8080. `ret #262144` acepta el paquete; `ret #0` lo descarta. Es tu análisis con `struct`, compilado. Su sucesor ampliado, **eBPF**, es hoy la base de cortafuegos de alto rendimiento, de `bpftrace` y de las redes de Kubernetes.

## Wireshark

**Wireshark** captura con la misma libpcap y, sobre todo, **interpreta** cientos de protocolos: cada campo desplegable, conversaciones TCP reconstruidas, gráficas de RTT y filtros de visualización ricos (`tcp.analysis.retransmission`). Su versión de terminal es `tshark`. En mi máquina no está ninguno de los dos, así que el libro usa `tcpdump`; el flujo habitual combina ambos: capturar en el servidor con `tcpdump -w` y analizar el fichero con Wireshark en tu portátil.

## Resumen

- Un paquete son **bytes con campos en posiciones fijas** que describe un RFC, en **orden de red** (*big-endian*); en Python, `struct` con el prefijo `!`.
- El **checksum de internet** (RFC 1071) es la suma en complemento a uno de palabras de 16 bits, negada; UDP y TCP añaden una **pseudocabecera** con las IP. Con ***checksum offload***, `tcpdump` ve incompleto el de los paquetes salientes, y no es un error.
- **pcap**: cabecera global de 24 bytes con un *magic* que indica el orden de bytes, y 16 bytes por paquete con marca de tiempo y longitudes.
- `tcpdump` necesita **`CAP_NET_RAW`**; dentro de `unshare -rn` capturas sin root el tráfico de ese namespace.
- Los **filtros** se compilan a **BPF** y se ejecutan en el kernel (`tcpdump -d`). Wireshark interpreta y visualiza las capturas.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un compañero captura en un servidor con <code>tcpdump -vv</code> y ve que todos los paquetes que envía el servidor dicen <code>bad udp cksum</code> (o <code>incorrect</code> en TCP), pero los clientes reciben las respuestas sin problema. ¿Hay que cambiar la tarjeta de red?</summary>

No. Es el *checksum offload*: el kernel deja en el campo la suma de la pseudocabecera y la tarjeta lo completa al transmitir; `tcpdump` captura antes, así que ve el valor incompleto. Por eso **solo** pasa en los paquetes **salientes**.

Para comprobarlo, captura en el otro extremo: en los paquetes recibidos el *checksum* sale bien. Un *checksum* incorrecto **en paquetes recibidos** sí sería un problema real (el kernel los descartaría y subiría `InCsumErrors` en `/proc/net/snmp`).
</details>

<details class="ej" markdown="1">
<summary>2. Este es el primer paquete (el SYN) de la captura HTTP, sacado con <code>tcpdump -X</code>. Extrae con <code>struct</code> los puertos, el número de secuencia, la longitud de la cabecera TCP, las <i>flags</i> y el MSS de las opciones, y compáralos con la línea de <code>tcpdump</code>.</summary>

La cabecera TCP (capítulo 13) empieza tras los 20 bytes de IP: puertos (2 + 2), número de secuencia (4), ACK (4), un byte cuyo nibble alto es la longitud de la cabecera en palabras de 32 bits, un byte de *flags*, ventana (2), *checksum* (2), puntero urgente (2) y opciones. Las opciones son tipo-longitud-valor; la 2 es el MSS, la 1 es relleno (NOP).

```python
syn = bytes.fromhex(
    "4500003c03454000400639757f0000017f000001"
    "92621f90b5317cac00000000a002ffd7fe300000"
    "0204ffd70402080a3e52188400000000010303 0a".replace(" ", ""))

tcp = syn[(syn[0] & 0x0F) * 4:]
p_o, p_d, seq, ack, off, flags, ventana = struct.unpack("!HHIIBBH", tcp[:16])
largo = (off >> 4) * 4
print(p_o, p_d, seq)  # => 37474 8080 3039919276
print(largo, bin(flags), ventana)  # => 40 0b10 65495

opciones, mss = tcp[20:largo], None
i = 0
while i < len(opciones):
    tipo = opciones[i]
    if tipo == 0:                       # fin de la lista
        break
    if tipo == 1:                       # NOP: un solo byte
        i += 1
        continue
    largo_op = opciones[i + 1]
    if tipo == 2:
        (mss,) = struct.unpack("!H", opciones[i + 2:i + 4])
    i += largo_op
print(mss)  # => 65495
```

Coincide con `tcpdump` (`0b10` es el bit SYN). El MSS es enorme porque `lo` tiene MTU 65536 (capítulo 2). Y hay que recorrer las opciones por su longitud porque su orden y presencia varían entre sistemas.
</details>

<details class="ej" markdown="1">
<summary>3. Tu API en producción tarda a veces 5 segundos en conectar con PostgreSQL (puerto 5432, en 10.0.0.12) y sospechas de la red. Puedes usar <code>sudo</code> en el servidor de la API. Escribe la orden de captura que usarías y explica qué buscarías en ella.</summary>

```bash
sudo tcpdump -i any -nn -s 128 --immediate-mode -w pg.pcap 'host 10.0.0.12 and tcp port 5432'
```

`-i any` evita adivinar la interfaz; `-nn` evita consultas DNS; `-s 128` guarda solo las cabeceras, que bastan para analizar TCP y no guardan datos de la base de datos (una captura es un fichero sensible); y el filtro limita la captura a esa conversación.

Lo que buscarías: ¿se repite el SYN? Un SYN retransmitido al cabo de un segundo apunta a pérdidas o a una cola de `listen` llena (capítulo 13). Si el *handshake* es instantáneo y la espera viene después, el problema no es la red sino el servidor (autenticación lenta, una consulta DNS inversa del propio PostgreSQL). Y 5 segundos exactos son la pista clásica de un *timeout* de DNS (capítulo 25).
</details>
