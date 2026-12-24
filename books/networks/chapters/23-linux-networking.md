# Redes en Linux

Cuando haces `docker run -p 8080:80 nginx` y abres `localhost:8080`, la petición atraviesa una interfaz virtual, un switch hecho de software, una regla que reescribe la dirección de destino, una tabla que recuerda cada conexión y otro conjunto de interfaces, rutas y sockets que pertenecen a una «máquina» que no existe. Nada de eso es magia de Docker: son piezas del kernel de Linux que puedes montar a mano.

Construirás esas piezas sin root: **namespaces de red**, pares **veth**, un **bridge**, el reenvío entre redes, **nftables** (filtro y NAT), **conntrack** y las colas de `tc`. Al final verás cómo Docker monta su red con ellas y por qué un contenedor no ve el `localhost` del anfitrión.

## Las piezas y las órdenes

La pila de red de Linux son unas pocas familias de objetos, casi todas visibles con `ip` (de iproute2, que sustituyó a `ifconfig`, `route` y `arp`, como `ss` a `netstat`):

| Objeto | Qué es | Orden |
|---|---|---|
| Interfaz | Algo que envía y recibe tramas | `ip link` |
| Dirección | IP asignada a una interfaz | `ip addr` |
| Ruta | Por dónde sale cada destino (capítulo 7) | `ip route` |
| Vecino | La caché ARP/NDP (capítulos 6 y 9) | `ip neigh` |
| Regla de filtrado o NAT | Qué se hace con cada paquete | `nft` |
| Cola (*qdisc*) | En qué orden y a qué ritmo salen | `tc` |
| Socket | El extremo de una conexión (capítulo 3) | `ss` |

Las **interfaces** pueden ser **físicas**, con tarjeta y *driver* (`enp5s0` en mi máquina); el *loopback* **`lo`**, cuyo tráfico vuelve a entrar sin salir de la máquina; o **virtuales**, estructuras del kernel sin hardware: pares **veth**, **bridges**, **tun/tap** (cuyo «cable» es un proceso, como en las VPN), **wireguard**, VLAN… En mi máquina (MAC anonimizadas):

```bash
ip -br link
```

```text
lo               UNKNOWN        00:00:00:00:00:00 <LOOPBACK,UP,LOWER_UP>
enp5s0           UP             02:00:00:00:00:01 <BROADCAST,MULTICAST,UP,LOWER_UP>
br-5f5385620c3a  UP             02:00:00:00:00:02 <BROADCAST,MULTICAST,UP,LOWER_UP>
docker0          UP             02:00:00:00:00:03 <BROADCAST,MULTICAST,UP,LOWER_UP>
veth223e583@if2  UP             02:00:00:00:00:04 <BROADCAST,MULTICAST,UP,LOWER_UP>
…
```

`docker0` y `br-…` son bridges de Docker; cada `veth…@if2` es el extremo, en el anfitrión, del cable de un contenedor (el `@if2` dice que su pareja es la interfaz 2 de *otro* namespace: el `eth0` del contenedor).

## Namespaces de red

Un **namespace de red** (*Sistemas operativos* 23) es una copia independiente de **toda** la pila: interfaces, direcciones, rutas, caché ARP, reglas de netfilter, colas, sockets y hasta los parámetros de `/proc/sys/net`. Un proceso dentro de uno nuevo ve solo un `lo` apagado:

```bash
unshare -rn ip -br link
```

```text
lo               DOWN           00:00:00:00:00:00 <LOOPBACK>
```

`-n` crea el namespace de red y `-r`, uno de usuario en el que eres root: tu `CAP_NET_ADMIN` vale para los namespaces que ese namespace de usuario posee, no para la red del anfitrión. Es el truco que usa este libro para capturar con `tcpdump`. Desde Python:

```py
import os, socket

pid = os.fork()
if pid == 0:
    os.unshare(os.CLONE_NEWUSER | os.CLONE_NEWNET)
    print("hijo: ", socket.if_nameindex(), os.readlink("/proc/self/ns/net"), flush=True)
    os._exit(0)
os.waitpid(pid, 0)
print("padre:", len(socket.if_nameindex()), "interfaces,", os.readlink("/proc/self/ns/net"))
```

```text
hijo:  [(1, 'lo')] net:[4026533020]
padre: 10 interfaces, net:[4026531833]
```

El número identifica el namespace. No lo ejecuta el comprobador, porque el CI puede tener prohibidos los namespaces de usuario sin privilegios (Ubuntu los restringe con AppArmor desde la 24.04); lo básico sí se comprueba en cualquier Linux:

```python
import ipaddress
import os
import socket
from dataclasses import dataclass, replace

nombres = [nombre for _, nombre in socket.if_nameindex()]
print("lo" in nombres, os.readlink("/proc/self/ns/net").startswith("net:["))  # => True True
```

`ip netns add a` crea un namespace con nombre y lo «ancla» con un montaje en `/run/netns/a` (si no, desaparecería con su último proceso). Sin root no puedes escribir en `/run`, pero en un namespace de **montajes** propio (`-m`) sí puedes montar un `tmpfs` encima. Los experimentos que siguen van dentro de:

```bash
unshare -rnm sh -c 'mount -t tmpfs tmpfs /run; …'
```

El namespace exterior hará de «anfitrión», y los que cree `ip netns`, de máquinas o contenedores. Todo desaparece al acabar la orden.

## Dos máquinas y un cable: veth

Un **par veth** son dos interfaces unidas: lo que entra por una sale por la otra. Si pones cada extremo en un namespace, tienes dos máquinas con un cable cruzado:

```bash
ip netns add a; ip netns add b
ip link add va netns a type veth peer name vb netns b
ip -n a addr add 10.0.0.1/24 dev va;  ip -n a link set va up
ip -n b addr add 10.0.0.2/24 dev vb;  ip -n b link set vb up
ip -n a route; ip netns exec a ping -c 2 10.0.0.2; ip -n a neigh
```

```text
10.0.0.0/24 dev va proto kernel scope link src 10.0.0.1
PING 10.0.0.2 (10.0.0.2) 56(84) bytes of data.
64 bytes from 10.0.0.2: icmp_seq=1 ttl=64 time=0.022 ms
64 bytes from 10.0.0.2: icmp_seq=2 ttl=64 time=0.014 ms
…
10.0.0.2 dev va lladdr 02:00:00:00:00:0b REACHABLE
```

Todo lo de la parte II funciona igual: al asignar `10.0.0.1/24` el kernel añade la ruta de la red conectada, y el primer `ping` dispara un ARP cuya respuesta queda en la caché de vecinos (`ip -n a` es un atajo de `ip netns exec a ip`). Los 20 µs de RTT son el coste de cruzar dos veces la pila sin tocar hardware.

## Tres máquinas y un switch: el bridge

Con más de dos máquinas hace falta un **switch**, y un **bridge** de Linux es exactamente eso (capítulo 2): aprende en qué puerto está cada MAC. Creo `br0` en el «anfitrión», con la IP `172.30.0.1`, y le conecto dos «contenedores»:

```bash
ip link add br0 type bridge
ip addr add 172.30.0.1/24 dev br0; ip link set br0 up
for i in 2 3; do
  ip netns add c$i
  ip link add veth-c$i type veth peer name eth0 netns c$i
  ip link set veth-c$i master br0 up              # un extremo, al switch
  ip -n c$i addr add 172.30.0.$i/24 dev eth0      # el otro, en el contenedor
  ip -n c$i link set eth0 up
  ip -n c$i route add default via 172.30.0.1      # el anfitrión es la puerta de enlace
done
bridge link; ip netns exec c2 ping -c 1 172.30.0.3
```

```text
4: veth-c2@…: <BROADCAST,MULTICAST,UP,LOWER_UP> mtu 1500 master br0 state forwarding …
5: veth-c3@…: <BROADCAST,MULTICAST,UP,LOWER_UP> mtu 1500 master br0 state forwarding …
64 bytes from 172.30.0.3: icmp_seq=1 ttl=64 time=0.021 ms
```

El `ttl=64` dice que no hay router en medio, solo un switch. Los extremos `veth-c*` **no tienen IP**: son puertos del switch; la IP del anfitrión en esa red está en `br0`. Es, pieza por pieza, la red `bridge` de Docker.

## Reenviar entre redes

Para que `c2` llegue a «internet», creo otro namespace, `internet`, con la IP `198.51.100.1` (de documentación), unido al anfitrión por un veth cuyo extremo local, `up0`, tiene la `198.51.100.2`. Pero el `ping` de `c2` a `198.51.100.1` falla:

```text
1 packets transmitted, 0 received, 100% packet loss, time 0ms
```

Linux, por defecto, **no reenvía** entre interfaces: lo que llega por `br0` para otra máquina se tira. Para que actúe como router (`ip_forward` en la documentación `ip-sysctl` del kernel):

```bash
sysctl -w net.ipv4.ip_forward=1
```

En mi máquina real vale 1 porque lo activa Docker. Aun así el `ping` falla: la petición llega con origen `172.30.0.2`, e `internet` no tiene ruta de vuelta hacia `172.30.0.0/24` (ejercicio 1). La solución es la del capítulo 8: **NAT**.

![Diagrama de la red de juguete. Arriba, tres namespaces: c2, con eth0 y la dirección 172.30.0.2/24; c3, con eth0 y la 172.30.0.3/24; e internet, con la 198.51.100.1. Cada uno se une al anfitrión con un par veth. En el anfitrión, los extremos veth-c2 y veth-c3, sin IP, son puertos del bridge br0, que tiene la 172.30.0.1/24; el extremo del veth que va a internet es up0, con la 198.51.100.2.](figures/23-netns-topology.svg "Los contenedores de juguete y su «internet»")

## netfilter y nftables

**netfilter** son los **ganchos** (*hooks*) del kernel en el camino de cada paquete, donde se cuelgan cadenas de reglas que lo aceptan, lo tiran o reescriben sus direcciones. El recorrido de un paquete IPv4:

![Diagrama de flujo de los ganchos de netfilter para un paquete IPv4. El paquete entra y pasa por PREROUTING; luego se decide si es para esta máquina. Si lo es, va a INPUT y al proceso local. Si no, va a FORWARD y después a POSTROUTING. Lo que envía el proceso local pasa por OUTPUT, que también lleva a POSTROUTING, y de POSTROUTING el paquete sale.](figures/23-netfilter-hooks.svg "Los ganchos de netfilter")

El **DNAT** (cambiar el destino) va en PREROUTING, porque el destino decide la ruta; el **SNAT/masquerade** (cambiar el origen), en POSTROUTING, cuando ya se sabe por dónde sale. Un cortafuegos de escritorio filtra en INPUT (lo que va a procesos locales); un router o un anfitrión de contenedores, también en FORWARD (lo que solo pasa por él).

**nftables** (`nft`, en el kernel desde Linux 3.13) es la herramienta actual para programarlos; la orden `iptables` de casi todas las distribuciones es ya `iptables-nft`, una capa que escribe reglas de nftables (en mi máquina, `iptables v1.8.13 (nf_tables)`). Tú creas las **tablas** (con familia: `ip`, `ip6` o `inet` para las dos) y las **cadenas**, y cada cadena base declara gancho, tipo (`filter`, `nat`) y prioridad. Para el anfitrión de juguete:

```bash
nft -f - <<'EOF'
table ip nat {
  chain postrouting {
    type nat hook postrouting priority srcnat;
    ip saddr 172.30.0.0/24 oifname "up0" masquerade
  }
  chain prerouting {
    type nat hook prerouting priority dstnat;
    iifname "up0" tcp dport 8080 dnat to 172.30.0.2:80
  }
}
table inet filtro {
  chain forward {
    type filter hook forward priority filter; policy drop;
    ct state established,related accept
    iifname "br0" oifname "up0" accept
    ct status dnat accept
  }
}
EOF
```

**masquerade**: lo que salga de los contenedores por `up0` lleva como origen la IP de `up0`. **dnat**: lo que llegue a `up0` al 8080 va a `172.30.0.2:80` (el `-p 8080:80`). Y un **cortafuegos** en FORWARD que lo tira todo salvo las conexiones establecidas, lo que sale de los contenedores y lo que pasó por el DNAT. Capturando en `internet` mientras `c2` hace `ping`:

```text
IP 198.51.100.2 > 198.51.100.1: ICMP echo request, id 25797, seq 1, length 64
IP 198.51.100.1 > 198.51.100.2: ICMP echo reply, id 25797, seq 1, length 64
```

`internet` ve al anfitrión, no a `c2`, y responde a una dirección que conoce. Y su `curl http://198.51.100.2:8080/` llega al `python3 -m http.server 80` de `c2`: un 200.

## conntrack: el estado de las conexiones

Cuando la respuesta del `ping` vuelve a `198.51.100.2`, ¿cómo sabe el anfitrión que es para `c2`? Ninguna regla lo dice. Lo sabe **conntrack**, que **sigue cada conexión** (TCP, UDP, ICMP): con el primer paquete crea una entrada con la tupla original y la de la respuesta esperada, ya traducida. Las cadenas `nat` solo ven el **primer paquete**; los demás, en ambos sentidos, se traducen según la entrada. Es la tabla NAPT del capítulo 8, y lo que permite un cortafuegos **con estado** (`ct state established`).

Con `meta nftrace set 1` en una cadena previa marco lo que llega a `up0` al puerto 8080, y `nft monitor trace` enseña su recorrido durante el `curl` (recorto campos Ethernet y TCP):

```text
trace id 2c60cf39 ip nat prerouting packet: iif "up0" ip saddr 198.51.100.1 ip daddr 198.51.100.2 … tcp dport 8080 tcp flags == syn
trace id 2c60cf39 ip nat prerouting rule iifname "up0" tcp dport 8080 dnat to 172.30.0.2:80 (verdict accept)
trace id 2c60cf39 inet filtro forward packet: iif "up0" oif "br0" ip saddr 198.51.100.1 ip daddr 172.30.0.2 ip ttl 63 … tcp dport 80 tcp flags == syn
trace id 2c60cf39 inet filtro forward rule ct status dnat accept (verdict accept)
trace id 2c60cf39 ip nat postrouting policy accept
trace id 107f734a inet filtro forward conntrack: ct direction original ct state established …
trace id 107f734a inet filtro forward rule ct state established,related accept (verdict accept)
…
```

El SYN entra hacia `198.51.100.2:8080`, el DNAT lo cambia en PREROUTING, la ruta lo manda a FORWARD (TTL 63: el anfitrión es un router) hacia `172.30.0.2:80` y sale tras POSTROUTING. El ACK siguiente **no pasa por las cadenas `nat`**: conntrack ya lo conoce. El contador `/proc/sys/net/netfilter/nf_conntrack_count` del laboratorio pasó de 0 a 1. En mi máquina real hay 113 entradas de un máximo de 262.144 (`nf_conntrack_max`); si se llena (muchísimas conexiones cortas detrás de NAT), el kernel tira conexiones nuevas con `nf_conntrack: table full, dropping packet` en el log. Leer las entradas (`conntrack -L`) necesita root de verdad.

Un simulador con las dos reglas de NAT del laboratorio y una tabla que guarda, para cada tupla vista en el cable, cómo traducirla:

```python
@dataclass(frozen=True)
class Paquete:
    src: str
    sport: int
    dst: str
    dport: int

    def invertido(self):
        return Paquete(self.dst, self.dport, self.src, self.sport)

LOCALES = {"198.51.100.2", "172.30.0.1"}
CONTENEDORES = ipaddress.ip_network("172.30.0.0/24")

def dnat(p):                                  # nat/prerouting: el -p 8080:80
    if p.dst == "198.51.100.2" and p.dport == 8080:
        return replace(p, dst="172.30.0.2", dport=80)
    return p

def masquerade(p):                            # nat/postrouting, si sale por up0
    sale_por_up0 = ipaddress.ip_address(p.dst) not in CONTENEDORES
    if ipaddress.ip_address(p.src) in CONTENEDORES and sale_por_up0:
        return replace(p, src="198.51.100.2")
    return p

conntrack = {}                                # tupla en el cable -> tupla traducida

def recorrer(p):
    nuevo = p not in conntrack
    t = dnat(p) if nuevo else conntrack[p]    # las cadenas nat, solo el primero
    if t.dst in LOCALES:
        return "PREROUTING > INPUT", f"{t.dst}:{t.dport}", nuevo
    if nuevo:
        t = masquerade(t)
        conntrack[p] = t                              # sentido original
        conntrack[t.invertido()] = p.invertido()      # la respuesta esperada
    return "PREROUTING > FORWARD > POSTROUTING", f"{t.src} -> {t.dst}:{t.dport}", nuevo

syn = Paquete("198.51.100.1", 48740, "198.51.100.2", 8080)
print(recorrer(syn))  # => ('PREROUTING > FORWARD > POSTROUTING', '198.51.100.1 -> 172.30.0.2:80', True)
print(recorrer(syn)[2])  # => False
respuesta = Paquete("172.30.0.2", 80, "198.51.100.1", 48740)
print(recorrer(respuesta)[1])  # => 198.51.100.2 -> 198.51.100.1:48740
print(recorrer(Paquete("198.51.100.1", 5000, "198.51.100.2", 22))[0])  # => PREROUTING > INPUT
sale = Paquete("172.30.0.2", 40000, "198.51.100.1", 443)
print(recorrer(sale)[1], len(conntrack))  # => 198.51.100.2 -> 198.51.100.1:443 4
```

La respuesta sale con origen `198.51.100.2` sin que ninguna regla lo pida: es la entrada inversa. (El kernel solo cambia también el puerto al enmascarar si dos conexiones chocaran.)

## tc: las colas de salida

Antes de llegar a la tarjeta, cada paquete pasa por la **disciplina de cola** (*qdisc*) de la interfaz, que decide orden y ritmo. Aquí es `fq_codel` (`net.core.default_qdisc`), que reparte entre flujos y tira paquetes cuando la cola acumula retardo, contra el *bufferbloat* (capítulo 15):

```bash
tc qdisc show dev enp5s0
```

```text
qdisc fq_codel 0: root refcnt 2 limit 10240p flows 1024 quantum 1514 target 5ms interval 100ms memory_limit 32Mb ecn drop_batch 64
```

`target 5ms` es el retardo de cola que CoDel tolera antes de empezar a tirar. Otras *qdisc* limitan el caudal (`tbf`, `htb`) o, como **netem**, simulan una red mala, la herramienta de los capítulos 14 y 15. En el laboratorio, 40 ms en la salida hacia `c3`:

```bash
tc qdisc add dev veth-c3 root netem delay 40ms
ip netns exec c2 ping -c 3 172.30.0.3
```

```text
rtt min/avg/max/mdev = 40.018/40.022/40.025/0.003 ms
```

Solo se retrasa un sentido: las colas actúan a la **salida** (para frenar lo que entra se redirige a una interfaz `ifb`).

## Cómo monta Docker su red

Con todo lo anterior, la red `bridge` de Docker no tiene secretos. En mi máquina:

```bash
ip -br addr show docker0; ip route | grep docker0
docker run --rm node:24-alpine sh -c 'ip addr show eth0; ip route; cat /etc/resolv.conf'
```

```text
docker0          UP             172.17.0.1/16 fe80::…/64
172.17.0.0/16 dev docker0 proto kernel scope link src 172.17.0.1
2: eth0@if145: <BROADCAST,MULTICAST,UP,LOWER_UP,M-DOWN> mtu 1500 qdisc noqueue state UP
    inet 172.17.0.4/16 brd 172.17.255.255 scope global eth0
default via 172.17.0.1 dev eth0
172.17.0.0/16 dev eth0 scope link  src 172.17.0.4
# Generated by Docker Engine.
…
nameserver 192.168.0.1
```

Lo que montaste a mano: `docker0` es un bridge con la `172.17.0.1`; el `eth0` del contenedor es un extremo de veth (`@if145`: su pareja es la interfaz 145 del anfitrión, enchufada a `docker0`); la ruta por defecto apunta al anfitrión, y Docker activa `ip_forward` y pone **masquerade** para salir.

En la red `bridge` por defecto, el **DNS** son los servidores del anfitrión copiados; como el suyo es `127.0.0.53` (systemd-resolved, capítulo 18), que en el contenedor no existe, usa los de verdad (el router `192.168.0.1`). En una red **creada por ti** (`docker network create demo-libro`) hay un DNS interno que resuelve los contenedores por su nombre:

```text
nameserver 127.0.0.11
options edns0 trust-ad ndots:0

# Based on host file: '/etc/resolv.conf' (internal resolver)
# ExtServers: [host(127.0.0.53)]
```

`127.0.0.11` está en el *loopback* **del contenedor**: reglas de NAT en su namespace lo llevan a un DNS del propio demonio, que contesta los nombres de los contenedores y reenvía el resto al resolutor del anfitrión.

**Publicar un puerto** (`-p 127.0.0.1:18080:80`) son dos mecanismos:

```bash
docker run -d --name demo-libro-web -p 127.0.0.1:18080:80 node:24-alpine node -e "…"
ss -tln | grep 18080; ps -eo args | grep 'docker-prox[y]'; curl -s http://127.0.0.1:18080/
```

```text
LISTEN 0      4096       127.0.0.1:18080      0.0.0.0:*
/usr/bin/docker-proxy -proto tcp -host-ip 127.0.0.1 -host-port 18080 -container-ip 172.17.0.4 -container-port 80 -use-listen-fd
hola desde el contenedor
```

Una regla **DNAT** como la del laboratorio para lo que llega de fuera, y **docker-proxy**, un proceso que escucha en el puerto del anfitrión y copia bytes al contenedor en los casos que el DNAT no cubre (como las conexiones a `127.0.0.1`, que no pasan por PREROUTING). Las reglas no se ven sin root:

```bash
nft list ruleset; iptables -t nat -S
```

```text
Error: Operation not permitted (perhaps you must be root?)
iptables v1.8.13 (nf_tables): Could not fetch rule set generation id: Permission denied (you must be root)
```

Con root verías lo que crea Docker con su *backend* `iptables` (el que indica `docker info` aquí): cadenas `DOCKER` y `DOCKER-USER`, un `MASQUERADE` para `172.17.0.0/16` y un `DNAT` por puerto publicado. Docker 29 trae también un *backend* de nftables, aún experimental.

El error clásico: **«desde el contenedor no llego a mi API en `localhost:8000`»**. `localhost` en el contenedor es **su** `lo`; tu API está en otro namespace. Hay que ir a la IP del anfitrión en el bridge:

```bash
docker run --rm --add-host=host.docker.internal:host-gateway node:24-alpine \
  sh -c 'getent hosts host.docker.internal; wget -q -T 2 -O- http://localhost:18081/'
```

```text
172.17.0.1        host.docker.internal  host.docker.internal
wget: can't connect to remote host: Connection refused
```

Y la API debe **escuchar** en una dirección alcanzable desde el bridge (`0.0.0.0` o `172.17.0.1`), no en `127.0.0.1` (capítulo 3). Por lo mismo, uvicorn dentro de un contenedor escucha en `0.0.0.0`: si no, el DNAT entrega los paquetes a un `eth0` donde nadie escucha. Con `--network host` el contenedor comparte el namespace del anfitrión: sin NAT ni aislamiento. Docker como herramienta, en el libro previsto *Docker y contenedores*; las redes de Kubernetes, en el libro previsto *Kubernetes*: las mismas piezas a mayor escala.

## Resumen

- La red de Linux se ve con `ip` (`link`, `addr`, `route`, `neigh`), `nft`, `tc` y `ss`.
- Un **namespace de red** tiene su propia pila completa; con `unshare -rnm` construyes redes enteras sin root.
- Un **par veth** es un cable entre dos namespaces; un **bridge**, un switch con sus puertos. Para reenviar entre redes hace falta `ip_forward=1` y rutas de vuelta, o NAT.
- **netfilter** ofrece cinco ganchos (PREROUTING, INPUT, FORWARD, OUTPUT, POSTROUTING); **nftables** cuelga de ellos tablas y cadenas. DNAT en PREROUTING, masquerade en POSTROUTING, filtrado en INPUT y FORWARD.
- **conntrack** sigue cada conexión: las cadenas `nat` solo ven el primer paquete y el resto se traduce por su entrada; también permite cortafuegos con estado (`ct state established`).
- **tc** gestiona las colas de salida (`fq_codel`, `netem`).
- Docker monta su red con estas piezas: bridge `docker0`, un veth por contenedor, masquerade para salir, DNAT y `docker-proxy` para `-p`, y un DNS en `127.0.0.11` en las redes propias. `localhost` en un contenedor es el suyo; al anfitrión se llega por `host.docker.internal`.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. En el laboratorio, con <code>ip_forward=1</code> pero sin NAT, el <code>ping</code> de <code>c2</code> a <code>198.51.100.1</code> falla. ¿Llega la petición a <code>internet</code>? ¿Qué dos formas hay de arreglarlo y cuál usa tu router de casa?</summary>

Sí llega, con origen `172.30.0.2`. Falla la **vuelta**: `internet` no tiene ruta hacia `172.30.0.0/24`. `tcpdump` en `internet` enseñaría peticiones sin respuesta.

1. **Rutas**: `ip route add 172.30.0.0/24 via 198.51.100.2` en `internet`, posible en una red que controlas (entre redes, lo anuncia BGP, capítulo 10).
2. **NAT**: masquerade en el anfitrión. Es lo que hace tu router de casa (capítulo 8), porque el proveedor no aprenderá rutas hacia tu `192.168.0.0/24`, y lo que hace Docker.
</details>

<details class="ej" markdown="1">
<summary>2. Con los namespaces <code>a</code> y <code>b</code> de la sección de veth, arranca en <code>b</code> <code>python3 -m http.server</code> y añade en <code>b</code> una regla de nftables que rechace las conexiones entrantes al puerto 8000. Compara <code>reject</code> y <code>drop</code> con <code>curl</code> desde <code>a</code>.</summary>

Dentro de `unshare -rnm`, con el `tmpfs` en `/run` y el veth montado:

```bash
ip netns exec b python3 -m http.server 8000 --bind 10.0.0.2 &
ip netns exec b nft add table inet f
ip netns exec b nft add chain inet f in '{ type filter hook input priority filter; }'
ip netns exec b nft add rule inet f in tcp dport 8000 reject with tcp reset
ip netns exec a curl -sS -m 3 http://10.0.0.2:8000/
ip netns exec b nft flush chain inet f in
ip netns exec b nft add rule inet f in tcp dport 8000 drop
ip netns exec a curl -sS -m 3 http://10.0.0.2:8000/
```

```text
curl: (7) Failed to connect to 10.0.0.2:8000 after 0 ms: Could not connect to server
curl: (28) Connection timed out after 3001 milliseconds
```

Con `reject with tcp reset`, `b` responde al SYN con un RST y `connect` falla en el acto con `ECONNREFUSED`, como un puerto cerrado (capítulo 13). Con `drop`, el SYN desaparece: TCP reintenta y `curl` se rinde a los 3 s de su `-m`. Un cortafuegos que tira paquetes produce esperas, no errores (capítulo 25).
</details>

<details class="ej" markdown="1">
<summary>3. En un servidor con <code>ufw</code> que solo permite los puertos 22 y 443, lanzas PostgreSQL con <code>docker run -p 5432:5432 postgres</code>. Días después, un escaneo desde internet encuentra el 5432 abierto. ¿Cómo es posible y cómo lo arreglas?</summary>

`ufw` filtra en **INPUT**. Pero el paquete al 5432 recibe el **DNAT** de Docker en PREROUTING, antes de la decisión de ruta; su destino pasa a ser `172.17.0.x:5432`, no local, y va por **FORWARD**, donde las reglas de Docker lo aceptan. `ufw` nunca lo ve. Y `-p 5432:5432` publica en todas las interfaces.

Arreglos, de mejor a peor:

1. **No publicar** el puerto: si solo lo usan otros contenedores, que compartan una red de Docker.
2. Publicarlo **solo en loopback**: `-p 127.0.0.1:5432:5432` (y entrar por un túnel SSH).
3. Filtrar en la cadena **`DOCKER-USER`** (con el *backend* `iptables`), que Docker evalúa antes que las suyas.

Para saber qué filtra un cortafuegos, sigue el recorrido del paquete por los ganchos.
</details>
