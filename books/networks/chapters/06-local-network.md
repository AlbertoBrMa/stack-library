# La red local: ARP y DHCP

Tu máquina quiere enviar un paquete IP a `192.168.0.1`. Sabe la dirección IP, pero la tarjeta de red solo sabe enviar **tramas Ethernet**, y una trama necesita una MAC de destino (capítulo 2). ¿De dónde sale esa MAC? Y antes aún: cuando enciendes el portátil en una red nueva, ¿de dónde sale tu propia IP, la máscara y el router al que mandar todo lo demás? Nadie los escribe a mano en una cafetería.

Las respuestas son dos protocolos pequeños en la frontera entre la capa de enlace y la de red: **ARP**, que traduce IP a MAC, y **DHCP**, que te da la configuración al llegar. Los verás por dentro, con capturas reales y un simulador, junto con sus riesgos, el Wi-Fi de una cafetería y cómo se resuelven nombres sin servidor DNS.

## ¿Está en mi red o hay que salir?

Antes de enviar cada paquete, el kernel se hace una pregunta: **¿el destino está en mi red local?** La respuesta sale de la máscara (capítulo 5): si la parte de red del destino coincide con la mía, está en el mismo enlace y puedo enviarle la trama **directamente**. Si no, se la envío a la **puerta de enlace** (*gateway*, el router), que se encargará de reenviarla.

La dirección IP de destino del paquete **no cambia** en ninguno de los dos casos. Lo que cambia es la **MAC** de destino de la trama: la del destino final o la del router.

```python
import ipaddress

def siguiente_salto(destino, mi_interfaz, puerta_enlace):
    red = ipaddress.ip_interface(mi_interfaz).network
    if ipaddress.ip_address(destino) in red:
        return destino                  # entrega directa: ARP del propio destino
    return puerta_enlace                # entrega indirecta: ARP del router

yo, router = "192.168.0.206/24", "192.168.0.1"
print(siguiente_salto("192.168.0.50", yo, router))  # => 192.168.0.50
print(siguiente_salto("1.1.1.1", yo, router))  # => 192.168.0.1
print(siguiente_salto("192.168.1.50", yo, router))  # => 192.168.0.1
```

En Linux esa decisión la toma la tabla de rutas (capítulo 7): una entrada por la red local («`192.168.0.0/24` directamente por `enp5s0`») y una ruta por defecto («todo lo demás, vía `192.168.0.1`»). `ip route get 1.1.1.1` lo confirma con un `via 192.168.0.1`; para una vecina, sale sin `via`. Una máscara mal puesta rompe esto: con `/16` en vez de `/24`, tu máquina creería que `192.168.1.50` está en su cable, preguntaría por ARP y nadie respondería («Destination Host Unreachable»).

## ARP: de IP a MAC

**ARP** (*Address Resolution Protocol*, RFC 826, de 1982) resuelve la pregunta «¿qué MAC tiene esta IP?» de la forma más simple posible: **preguntando a todos**.

1. La máquina A envía una **petición ARP** a la MAC de *broadcast* `ff:ff:ff:ff:ff:ff`: «¿quién tiene `10.0.0.2`? Que se lo diga a `10.0.0.1`».
2. El switch inunda la trama por todos sus puertos (capítulo 2); todas las máquinas la reciben y la procesan.
3. Solo la que tiene `10.0.0.2` contesta con una **respuesta ARP** dirigida (unidifusión) a la MAC de A: «`10.0.0.2` está en `02:00:00:00:00:0b`».
4. A guarda la respuesta en su **caché ARP** y envía el paquete. Las siguientes veces no pregunta.

Aquí está, capturado. Sin root, `tcpdump` no puede capturar en la red de mi máquina, así que monté dos «máquinas» (namespaces `a` y `b`) unidas por un *veth*, un cable virtual con dos extremos, dentro de un namespace de red propio creado con `unshare -rnm`, donde soy root sobre una red vacía (el truco del capítulo 4, con los namespaces de *Sistemas operativos*, capítulo 23). Las MAC las puse a mano para que se lean bien:

```bash
ip netns exec a tcpdump -i va -n -e arp &
ip netns exec a ping -c 1 10.0.0.2
ip -n a neigh
```

```text
02:00:00:00:00:0a > ff:ff:ff:ff:ff:ff, ethertype ARP (0x0806), length 42: Request who-has 10.0.0.2 tell 10.0.0.1, length 28
02:00:00:00:00:0b > 02:00:00:00:00:0a, ethertype ARP (0x0806), length 42: Reply 10.0.0.2 is-at 02:00:00:00:00:0b, length 28
10.0.0.2 dev va lladdr 02:00:00:00:00:0b REACHABLE
```

(Sin las marcas de tiempo: las dos tramas se separan 9 µs.) Con `-e`, `tcpdump` muestra la cabecera Ethernet: la petición va a `ff:ff:ff:ff:ff:ff` y la respuesta, a una MAC concreta; el EtherType `0x0806` es ARP (IP es `0x0800`).

El mensaje ARP son 28 bytes (para Ethernet e IPv4) y va directamente sobre Ethernet, no dentro de IP: tipo de hardware y de protocolo, sus longitudes, la operación (1 petición, 2 respuesta) y las parejas MAC-IP del emisor y del destinatario. Lo construimos y lo leemos con `struct`, como en el capítulo 4:

```python
import socket
import struct

BROADCAST = bytes.fromhex("ffffffffffff")

def mac(texto):
    return bytes.fromhex(texto.replace(":", ""))

def trama_arp(operacion, mac_emisor, ip_emisor, mac_destino, ip_destino):
    arp = struct.pack("!HHBBH6s4s6s4s", 1, 0x0800, 6, 4, operacion,
                      mac_emisor, socket.inet_aton(ip_emisor),
                      mac_destino, socket.inet_aton(ip_destino))
    destino_eth = BROADCAST if operacion == 1 else mac_destino
    return destino_eth + mac_emisor + struct.pack("!H", 0x0806) + arp

def lee_arp(trama):
    (_, _, _, _, op, mac_e, ip_e, mac_d, ip_d) = struct.unpack("!HHBBH6s4s6s4s", trama[14:42])
    return op, mac_e.hex(":"), socket.inet_ntoa(ip_e), mac_d.hex(":"), socket.inet_ntoa(ip_d)

peticion = trama_arp(1, mac("02:00:00:00:00:0a"), "10.0.0.1", bytes(6), "10.0.0.2")
print(len(peticion), peticion[:6].hex(":"))  # => 42 ff:ff:ff:ff:ff:ff
print(lee_arp(peticion))  # => (1, '02:00:00:00:00:0a', '10.0.0.1', '00:00:00:00:00:00', '10.0.0.2')
```

En la petición, la MAC del destinatario va a ceros: es lo que se pregunta. Los 42 bytes son el `length 42` de `tcpdump` (14 de Ethernet y 28 de ARP). Y la petición ya lleva la pareja del **emisor**: quien la recibe la aprende de paso, así que B no necesita preguntar por A para responderle.

## La caché ARP

Preguntar por cada paquete sería absurdo, así que cada máquina guarda lo aprendido en la **tabla de vecinos** (en Linux, el subsistema *neighbour*, compartido con NDP de IPv6, capítulo 9). Esta es la de mi máquina, con las MAC anonimizadas y las entradas de IPv6 recortadas:

```bash
ip -4 neigh
```

```text
192.168.0.235 dev enp5s0 lladdr 02:00:00:00:00:21 REACHABLE
192.168.0.1 dev enp5s0 lladdr 02:00:00:00:00:fe REACHABLE
172.17.0.2 dev docker0 lladdr 02:00:00:00:00:32 STALE
192.168.0.172 dev enp5s0 lladdr 02:00:00:00:00:22 STALE
172.17.0.4 dev docker0 lladdr 02:00:00:00:00:34 STALE
172.17.0.3 dev docker0 lladdr 02:00:00:00:00:33 STALE
192.168.0.100 dev enp5s0 lladdr 02:00:00:00:00:23 STALE
```

Están el router, otros equipos de casa y los contenedores de Docker en `docker0`, vecinos como cualquier otro. Los estados son de Linux, no del RFC 826 (`man 7 arp`): **REACHABLE** es una entrada confirmada hace poco (unos 30 s, `base_reachable_time_ms`); **STALE**, una sin confirmar que se sigue usando, y que el kernel vuelve a comprobar por unidifusión (estados DELAY y PROBE) la próxima vez que la necesite; **FAILED**, que nadie respondió. Las entradas que no se usan se borran solas, así que si cambias la tarjeta de un servidor, los demás se enteran en segundos.

## Un simulador: dos máquinas, un switch y ARP

Juntemos el switch que aprende del capítulo 2 con ARP. Las máquinas tienen una caché y, si no conocen la MAC, preguntan por *broadcast* y dejan el paquete esperando; el switch aprende de las MAC de origen y solo inunda lo que no sabe dónde va:

```python
class Switch:
    def __init__(self):
        self.puertos, self.tabla, self.inundadas = [], {}, 0

    def conecta(self, maquina):
        self.puertos.append(maquina)
        maquina.switch = self

    def recibe(self, trama, origen):
        destino, emisor = trama[:6], trama[6:12]
        self.tabla[emisor] = origen                    # aprende de dónde viene cada MAC
        if destino in self.tabla:
            self.tabla[destino].recibe(trama)
        else:
            self.inundadas += 1
            for m in self.puertos:
                if m is not origen:
                    m.recibe(trama)

class Maquina:
    def __init__(self, nombre, mac_texto, ip):
        self.nombre, self.mac, self.ip = nombre, mac(mac_texto), ip
        self.cache, self.pendientes, self.recibidos = {}, [], []

    def envia_ip(self, ip_destino, datos):
        if ip_destino in self.cache:
            cab = self.cache[ip_destino] + self.mac + struct.pack("!H", 0x0800)
            self.switch.recibe(cab + datos, self)
        else:
            self.pendientes.append((ip_destino, datos))
            self.switch.recibe(trama_arp(1, self.mac, self.ip, bytes(6), ip_destino), self)

    def recibe(self, trama):
        if trama[:6] not in (self.mac, BROADCAST):
            return                                     # no es para mí: la tarjeta la descarta
        tipo = struct.unpack("!H", trama[12:14])[0]
        if tipo == 0x0800:
            self.recibidos.append(trama[14:])
            return
        op, mac_e, ip_e, _, ip_d = lee_arp(trama)
        if ip_d != self.ip:
            return
        self.cache[ip_e] = mac(mac_e)                  # aprende del emisor
        if op == 1:
            self.switch.recibe(trama_arp(2, self.mac, self.ip, mac(mac_e), ip_e), self)
        for pendiente in [p for p in self.pendientes if p[0] == ip_e]:
            self.pendientes.remove(pendiente)
            self.envia_ip(*pendiente)

sw = Switch()
a = Maquina("a", "02:00:00:00:00:0a", "10.0.0.1")
b = Maquina("b", "02:00:00:00:00:0b", "10.0.0.2")
c = Maquina("c", "02:00:00:00:00:0c", "10.0.0.3")
for m in (a, b, c):
    sw.conecta(m)

a.envia_ip("10.0.0.2", b"hola")
print(b.recibidos, c.recibidos, sw.inundadas)  # => [b'hola'] [] 1
print({ip: m.hex(":") for ip, m in b.cache.items()})  # => {'10.0.0.1': '02:00:00:00:00:0a'}
a.envia_ip("10.0.0.2", b"otra vez")
print(len(b.recibidos), sw.inundadas)  # => 2 1
```

Solo hubo una inundación, la petición ARP: la respuesta fue directa (el switch ya sabía dónde estaba A) y el segundo paquete no necesitó ARP. C vio la petición y la ignoró.

## ARP gratuito y ARP spoofing

Una máquina también puede anunciarse sin que nadie le pregunte: un **ARP gratuito** es una petición sobre **su propia IP**, enviada a *broadcast*. Sirve para dos cosas:

- **Detectar conflictos** (RFC 5227): antes de usar una dirección, se pregunta por ella; si alguien responde, ya está en uso. NetworkManager lo hace al recibir una IP por DHCP (el `acd pending` que verás en su registro).
- **Avisar de un cambio**: si una IP pasa a otra MAC (un servidor de reserva toma la IP de uno caído, como hace keepalived), el anuncio actualiza las cachés de los vecinos al momento.

En el namespace de antes, cambié la MAC de B y la anuncié con `arping -U`. La caché de A se actualizó sin que A preguntara:

```bash
ip -n b link set vb address 02:00:00:00:00:bb
ip netns exec b arping -U -c 1 -I vb 10.0.0.2
ip -n a neigh
```

```text
02:00:00:00:00:bb > ff:ff:ff:ff:ff:ff, ethertype ARP (0x0806), length 42: Request who-has 10.0.0.2 (ff:ff:ff:ff:ff:ff) tell 10.0.0.2, length 28
10.0.0.2 dev va lladdr 02:00:00:00:00:bb STALE
```

Y aquí está el problema: **ARP no tiene ninguna autenticación**. Cualquier máquina puede decir «`192.168.0.1` está en mi MAC» y los demás la creerán. Es el **ARP spoofing**: el atacante se hace pasar por el router, recibe el tráfico de las víctimas, lo lee o lo modifica y lo reenvía al router de verdad. Un ataque de intermediario desde cualquier equipo del Wi-Fi de un hotel.

```python
mallory = Maquina("mallory", "02:00:00:00:00:66", "10.0.0.66")
sw.conecta(mallory)
mentira = trama_arp(2, mallory.mac, "10.0.0.2", a.mac, "10.0.0.1")   # «10.0.0.2 soy yo»
sw.recibe(mentira, mallory)
a.envia_ip("10.0.0.2", b"secreto")
print(mallory.recibidos, len(b.recibidos))  # => [b'secreto'] 2
```

Linux no crea entradas nuevas por un ARP no solicitado (`arp_accept = 0` por defecto, `ip-sysctl` de la documentación del kernel), pero sí **actualiza** las existentes, que es lo que el atacante necesita. Las defensas reales no están en ARP:

- En la red: **Dynamic ARP Inspection** en los switches gestionados (solo pasan respuestas coherentes con lo que asignó el DHCP) y aislamiento de clientes en el Wi-Fi.
- Arriba: **TLS** (capítulo 22). El atacante no tiene el certificado del servidor y el navegador lo detecta. Por eso una red ajena es razonablemente segura con HTTPS y peligrosa con HTTP.

## DHCP: la configuración al llegar

Para hablar IP necesitas tu **dirección**, la **máscara**, la **puerta de enlace** y algún **servidor DNS**. **DHCP** (RFC 2131, opciones en el RFC 2132) te los da al conectarte, con un problema de partida curioso: hay que hablar con un servidor **sin tener aún dirección**. Por eso el cliente envía desde `0.0.0.0` (puerto UDP 68) a `255.255.255.255` (puerto 67), el *broadcast* limitado, que llega a todo el enlace.

El intercambio tiene cuatro mensajes, **DORA**:

1. **Discover** (cliente, por *broadcast*): «¿hay algún servidor DHCP? Esta es mi MAC».
2. **Offer** (servidor): «te ofrezco `192.168.50.104`, durante 12 horas, con esta máscara, este router y este DNS».
3. **Request** (cliente, por *broadcast*, para que otros servidores sepan que su oferta se rechazó): «acepto la de **este** servidor».
4. **Ack** (servidor): «confirmado, es tuya».

Esto es una captura real en un namespace: un servidor `dnsmasq` en un extremo de un *veth* y, en el otro, un cliente DHCP mínimo en Python, construido con las funciones de abajo (recortada a los campos importantes):

```text
20:52:42.112519 IP 0.0.0.0.68 > 255.255.255.255.67: BOOTP/DHCP, Request from 02:00:00:00:00:0b, xid 0x1234abcd
	    DHCP-Message (53), length 1: Discover
	      Subnet-Mask (1), Default-Gateway (3), Domain-Name-Server (6), Lease-Time (51)
20:52:45.115586 IP 192.168.50.1.67 > 255.255.255.255.68: BOOTP/DHCP, Reply, xid 0x1234abcd
	  Your-IP 192.168.50.104
	    DHCP-Message (53), length 1: Offer
	    Lease-Time (51), length 4: 43200
	    RN (58), length 4: 21600
	    RB (59), length 4: 37800
	    Subnet-Mask (1), length 4: 255.255.255.0
	    Default-Gateway (3), length 4: 192.168.50.1
	    …
20:52:45.115644 IP 0.0.0.0.68 > 255.255.255.255.67: BOOTP/DHCP, Request from 02:00:00:00:00:0b, xid 0x1234abcd
	    DHCP-Message (53), length 1: Request
	    Requested-IP (50), length 4: 192.168.50.104
20:52:45.115700 IP 192.168.50.1.67 > 255.255.255.255.68: BOOTP/DHCP, Reply, xid 0x1234abcd
	    DHCP-Message (53), length 1: ACK
```

Los **3 segundos** entre Discover y Offer no son lentitud: `dnsmasq` hace `ping` a la dirección antes de ofrecerla, para comprobar que nadie la usa (`man dnsmasq`, opción `--no-ping`), y espera una respuesta que no llega. El `xid` lo elige el cliente para reconocer las respuestas que son suyas, porque llegan por *broadcast*.

DHCP reutiliza el formato de **BOOTP**, un protocolo de 1985 para arrancar máquinas sin disco (de ahí el `BOOTP/DHCP` de `tcpdump`): 236 bytes fijos, casi todos inútiles hoy, una «galleta mágica» y las **opciones** en formato tipo-longitud-valor:

```python
def mensaje_dhcp(tipo, mac_cliente, xid, opciones=b""):
    fijo = struct.pack("!BBBBIHH4s4s4s4s16s64s128s",
                       1, 1, 6, 0,             # petición, Ethernet, MAC de 6 bytes, 0 saltos
                       xid, 0, 0x8000,         # transacción, segundos, flag de broadcast
                       bytes(4), bytes(4), bytes(4), bytes(4),   # ciaddr, yiaddr, siaddr, giaddr
                       mac_cliente.ljust(16, b"\0"), bytes(64), bytes(128))
    return (fijo + bytes([99, 130, 83, 99])              # la galleta mágica: 0x63825363
            + bytes([53, 1, tipo]) + opciones            # opción 53: tipo de mensaje
            + bytes([55, 4, 1, 3, 6, 51])                # 55: lo que pido (máscara, router, DNS, lease)
            + b"\xff")                                   # 255: fin

def lee_opciones(mensaje):
    i, opciones = 240, {}
    while mensaje[i] != 255:
        if mensaje[i] == 0:                              # relleno
            i += 1
            continue
        codigo, longitud = mensaje[i], mensaje[i + 1]
        opciones[codigo] = mensaje[i + 2:i + 2 + longitud]
        i += 2 + longitud
    return opciones

discover = mensaje_dhcp(1, mac("02:00:00:00:00:0b"), 0x1234ABCD)
print(len(discover), discover[236:240].hex())  # => 250 63825363
print(lee_opciones(discover))  # => {53: b'\x01', 55: b'\x01\x03\x063'}
```

Los 250 bytes coinciden con el `length 250` de la captura original. Una oferta lleva la dirección propuesta en el campo fijo `yiaddr` (*your IP address*, bytes 16 a 20) y lo demás en opciones: 1 la máscara, 3 el router, 6 el DNS, 51 la duración del arrendamiento.

## Arrendamientos: la dirección es prestada

DHCP no regala la dirección: la **presta** (*lease*) por un tiempo. Así, las direcciones de los móviles que se van de la red vuelven al reparto sin que nadie avise. El cliente renueva antes de que caduque, con dos temporizadores que define el RFC 2131:

- **T1**, a la mitad del arrendamiento por defecto: pide la renovación por unidifusión al mismo servidor.
- **T2**, al 87,5 %: si el servidor no ha respondido, pide la renovación a cualquiera por *broadcast*.
- Si llega al final sin respuesta, debe dejar de usar la dirección.

En la captura, `RN` (T1) y `RB` (T2) son 21.600 y 37.800 s: la mitad y el 87,5 % de 43.200. Esto es lo que le dio el router a mi máquina (recortado):

```bash
nmcli -f DHCP4 dev show enp5s0
```

```text
DHCP4.OPTION[3]:                        dhcp_lease_time = 86400
DHCP4.OPTION[4]:                        dhcp_server_identifier = 192.168.0.1
DHCP4.OPTION[5]:                        domain_name_servers = 192.168.0.1
DHCP4.OPTION[8]:                        ip_address = 192.168.0.206
DHCP4.OPTION[10]:                       ntp_servers = 192.168.0.1
DHCP4.OPTION[28]:                       routers = 192.168.0.1
DHCP4.OPTION[29]:                       subnet_mask = 255.255.255.0
```

Un arrendamiento de 24 horas, y el router hace de puerta de enlace, DNS y hora. El registro de NetworkManager (`journalctl -u NetworkManager`) muestra una renovación cada 12 horas, la T1, y siempre con la misma dirección (nombre del equipo anonimizado):


```text
nov 29 21:52:05 mi-equipo NetworkManager[774]: <info>  [1795985525.9956] dhcp4 (enp5s0): state changed new lease, address=192.168.0.206, acd pending
nov 29 21:52:06 mi-equipo NetworkManager[774]: <info>  [1795985526.1353] dhcp4 (enp5s0): state changed new lease, address=192.168.0.206
nov 30 09:52:06 mi-equipo NetworkManager[774]: <info>  [1796028726.6022] dhcp4 (enp5s0): state changed new lease, address=192.168.0.206
```

Los servidores DHCP intentan devolver a cada cliente la dirección que tuvo, y en un router doméstico puedes **reservar** una IP para una MAC (lo que quieres para un servidor de casa; con los móviles, que usan una MAC aleatoria por red, puede no funcionar). En redes grandes, el router de cada red hace de **agente de retransmisión** (*relay*) y reenvía los *broadcast* a un servidor DHCP central.

## El Wi-Fi de la cafetería

Al conectarte al Wi-Fi de una cafetería, DHCP te da dirección, router y DNS en un segundo, pero todavía no puedes navegar: hay un **portal cautivo**, la página donde aceptas condiciones o metes el número de habitación. Funciona así:

1. El router deja pasar el DNS pero intercepta el HTTP de las máquinas no registradas y responde con una redirección a su página.
2. El sistema lo detecta pidiendo una URL conocida con contenido fijo. En mi máquina, NetworkManager pide `http://ping.archlinux.org/nm-check.txt` y espera `NetworkManager is online`; Android, iOS y Windows tienen las suyas. Si llega otra cosa, abre el portal en una ventana.
3. Tras aceptar, el router apunta tu MAC como autorizada.

La URL de prueba es **HTTP sin cifrar** a propósito: con HTTPS, el router no podría redirigirla sin un error de certificado. El RFC 8910 añade una opción de DHCP (la 114) para que la red anuncie la URL de su portal sin adivinanzas. Y en cuanto a seguridad, es la red de la sección de ARP: cualquiera de la mesa de al lado puede intentar ser tu router.

## Nombres sin servidor: mDNS y LLMNR

Para hacer `ssh raspberrypi.local` en casa sin montar un servidor DNS, se pregunta por **multidifusión** a toda la red local y contesta el que se llama así.

- **mDNS** (RFC 6762): mensajes DNS normales a `224.0.0.251`, puerto UDP 5353, para nombres en `.local`. Con **DNS-SD** (RFC 6763) descubre además servicios: así encuentra el móvil la impresora. Es el Bonjour de Apple y Avahi en Linux.
- **LLMNR** (RFC 4795): parecido, de Microsoft, en `224.0.0.252`, puerto 5355. Microsoft anunció en 2022 que lo irá retirando en favor de mDNS.

En mi máquina los dos los atiende systemd-resolved, el mismo que resuelve el DNS normal (capítulo 18):

```bash
resolvectl status
```

```text
Global
           Protocols: +LLMNR +mDNS -DNSOverTLS DNSSEC=no/unsupported
…
Link 2 (enp5s0)
    Current Scopes: DNS LLMNR/IPv4 LLMNR/IPv6 mDNS/IPv4 mDNS/IPv6
         Protocols: +DefaultRoute +LLMNR +mDNS -DNSOverTLS DNSSEC=no/unsupported
Current DNS Server: 192.168.0.1
…
```

`ss -ulnp` muestra los sockets escuchando en los puertos 5353 y 5355 (también los del navegador, que hace su propio mDNS para descubrir dispositivos). Igual que ARP, mDNS y LLMNR **creen a quien responda**, y hay herramientas de ataque que contestan a todas las preguntas LLMNR de una red Windows para recibir credenciales; por eso en redes corporativas se suelen desactivar.

## La red de Docker: otra red local

Todo esto pasa también dentro de tu máquina. Docker crea un *bridge* `docker0` (un switch virtual) con la red `172.17.0.0/16`; cada contenedor recibe un extremo de un par *veth* conectado a él, una IP de esa red (asignada por Docker, sin DHCP) y, como puerta de enlace, `172.17.0.1`, la dirección del anfitrión en el *bridge*. El anfitrión tiene la ruta directa `172.17.0.0/16 dev docker0` y habla con los contenedores por ARP, como vimos en `ip neigh`. Cómo salen a internet lo verás en el capítulo 8, y cómo se monta todo, en el 23.

## Resumen

- Con la **máscara**, la máquina decide: destino en su red, entrega directa; si no, a la **puerta de enlace** (cambia la MAC de la trama, no la IP de destino).
- **ARP** (RFC 826) pregunta por *broadcast* «¿quién tiene esta IP?» y la máquina dueña responde con su MAC. El resultado va a la **caché** (`ip neigh`: REACHABLE, STALE, FAILED).
- El **ARP gratuito** anuncia la propia dirección: detecta conflictos (RFC 5227) y avisa de cambios. ARP **no se autentica**: el *ARP spoofing* permite hacerse pasar por el router; la defensa real es TLS y, en la red, Dynamic ARP Inspection.
- **DHCP** (RFC 2131) da dirección, máscara, router y DNS con **DORA** (Discover, Offer, Request, Ack) por *broadcast* entre los puertos UDP 68 y 67. La dirección se **presta**: se renueva en T1 (50 %) y T2 (87,5 %).
- Un **portal cautivo** intercepta HTTP hasta que te registras; el sistema lo detecta pidiendo una URL HTTP conocida.
- **mDNS** (`.local`, `224.0.0.251:5353`) y **LLMNR** resuelven nombres en la red local sin servidor.
- `docker0` es otra red local, con sus vecinos ARP y su puerta de enlace `172.17.0.1`.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un servidor tiene <code>192.168.0.10/24</code> y puerta de enlace <code>192.168.0.1</code>. Hace <code>ping 8.8.8.8</code>. ¿Por qué IP pregunta ARP? ¿Qué MAC de destino y qué IP de destino lleva la trama que sale por el cable?</summary>

`8.8.8.8` no está en `192.168.0.0/24`, así que ARP pregunta por `192.168.0.1`, nunca por `8.8.8.8` (no está en el cable y nadie respondería). La trama lleva la **MAC del router** y, dentro, un paquete cuya **IP de destino sigue siendo `8.8.8.8`**: la cabecera Ethernet se reescribe en cada salto; la IP viaja de extremo a extremo (salvo NAT, capítulo 8).
</details>

<details class="ej" markdown="1">
<summary>2. Amplía <code>lee_opciones</code> para construir un diccionario legible de una oferta DHCP: dirección ofrecida, máscara, router, DNS y duración, y calcula T1 y T2 si el servidor no los manda.</summary>

```python
def lee_oferta(mensaje):
    o = lee_opciones(mensaje)
    arrendamiento = struct.unpack("!I", o[51])[0]
    return {
        "ip": socket.inet_ntoa(mensaje[16:20]),
        "mascara": socket.inet_ntoa(o[1]),
        "router": socket.inet_ntoa(o[3][:4]),             # puede haber varios: el primero
        "dns": [socket.inet_ntoa(o[6][i:i + 4]) for i in range(0, len(o[6]), 4)],
        "t1": struct.unpack("!I", o[58])[0] if 58 in o else arrendamiento // 2,
        "t2": struct.unpack("!I", o[59])[0] if 59 in o else arrendamiento * 7 // 8,
    }

oferta = bytearray(mensaje_dhcp(2, mac("02:00:00:00:00:0b"), 0x1234ABCD,
                                bytes([1, 4, 255, 255, 255, 0, 3, 4, 192, 168, 50, 1,
                                       6, 8, 192, 168, 50, 1, 9, 9, 9, 9, 51, 4])
                                + struct.pack("!I", 43200)))
oferta[16:20] = socket.inet_aton("192.168.50.104")
print(lee_oferta(bytes(oferta)))  # => {'ip': '192.168.50.104', 'mascara': '255.255.255.0', 'router': '192.168.50.1', 'dns': ['192.168.50.1', '9.9.9.9'], 't1': 21600, 't2': 37800}
```

Las opciones 3 y 6 son **listas** de direcciones de 4 bytes; la dirección ofrecida no es una opción, sino el campo fijo `yiaddr`. Y si faltan T1 y T2, el RFC 2131 dice que valen el 50 % y el 87,5 % del arrendamiento.
</details>

<details class="ej" markdown="1">
<summary>3. En la oficina, algunos portátiles pierden la conexión cada cierto tiempo y en <code>ip neigh</code> ves que la MAC de <code>192.168.1.1</code> cambia de vez en cuando por otra. Otro día, al conectar un equipo nuevo, media oficina se queda sin internet. ¿Qué puede estar pasando en cada caso?</summary>

Que la MAC del router cambie es la firma de un **conflicto o un envenenamiento ARP**: otra máquina responde por `192.168.1.1`. Puede ser un ataque, pero a menudo es un error, como un equipo con esa IP puesta a mano o un segundo router. Busca la MAC intrusa (su OUI dice el fabricante, capítulo 2) y el puerto del switch donde la aprende.

Lo del equipo nuevo apunta a un **servidor DHCP intruso**: un router doméstico enchufado por su puerto de LAN reparte direcciones con él mismo como puerta de enlace, y los clientes aceptan la **primera** oferta que llega. Lo verás en `nmcli -f DHCP4 dev show` (el `dhcp_server_identifier` no será el bueno). La defensa en switches gestionados es **DHCP snooping**: solo el puerto del servidor legítimo puede enviar ofertas.
</details>
