# NAT y el router de casa

En casa tienes un portátil, dos móviles, una tele y quizá un servidor de pruebas, todos con direcciones `192.168.0.x`. Pero esas direcciones son privadas (capítulo 5): ningún router de internet sabe llegar a ellas, y hay miles de casas usando exactamente las mismas. Y sin embargo, todos navegan a la vez con **una sola IP pública**, la que tu proveedor le da al router. El truco que lo hace posible es la **traducción de direcciones**, NAT, y es la razón de que IPv4 haya durado una década más de lo que le correspondía.

Casi nadie piensa en NAT hasta que algo choca: no puedes entrar desde fuera a tu servidor de casa, una videollamada necesita un servidor intermedio, una conexión a la base de datos se corta sola tras unos minutos de silencio. Verás la tabla de traducción (simulada y en el NAT real de Linux), las conexiones entrantes, el P2P, CGNAT y por qué NAT no es un cortafuegos.

## El problema: muchas máquinas, una dirección

La idea original de internet era que cada máquina tuviera una dirección única alcanzable por cualquier otra. El agotamiento de IPv4 (capítulo 5) la hizo imposible: a duras penas te dan una IP pública por casa.

**NAT** (*Network Address Translation*, RFC 1631 en 1994, hoy RFC 3022) es la solución pragmática: el router cambia la dirección de origen privada de lo que sale por la pública y deshace el cambio en las respuestas. Para el servidor de fuera, toda tu casa es una máquina. Pero si el portátil y el móvil hablan a la vez con el mismo servidor, ¿a quién se entrega cada respuesta? Por eso se traducen también los **puertos**: es **NAPT**, que en Linux se llama *masquerade* y en el lenguaje común, simplemente, NAT.

## NAPT: la tabla de traducción

El router guarda una **tabla de traducción**. Cuando sale una conexión nueva, elige un **puerto externo** libre en su IP pública y apunta la correspondencia:

```text
 Interno                Externo               Destino
 192.168.0.206:54918 ↔  203.0.113.1:54918  →  198.51.100.80:443
 192.168.0.172:54918 ↔  203.0.113.1:7861   →  198.51.100.80:443
 192.168.0.100:40211 ↔  203.0.113.1:40211  →  1.1.1.1:53
```

- **De salida**: el router cambia origen `192.168.0.206:54918` por `203.0.113.1:54918` (o el puerto que haya elegido) y recalcula los checksums de IP y de TCP/UDP, que incluyen las direcciones.
- **De entrada**: un paquete dirigido a `203.0.113.1:7861` se busca en la tabla, se le cambia el destino por `192.168.0.172:54918` y se entrega dentro.
- **Sin entrada en la tabla**: el paquete no es respuesta de nada, y el router no sabe a quién dárselo. Lo descarta.

El router conserva el puerto original si puede (Linux lo hace) y, si está ocupado, como en la segunda línea, elige otro. Como la tabla se indexa por la tupla completa, una IP pública da para unas 64.000 conexiones simultáneas **a cada destino**. Lo simulamos con paquetes como tuplas (protocolo, origen, puerto, destino, puerto):

```python
class NAT:
    def __init__(self, ip_publica, red_interna):
        self.ip = ip_publica
        self.red = red_interna
        self.salida = {}        # (proto, ip_int, p_int, destino, p_destino) -> puerto externo
        self.entrada = {}       # (proto, p_ext, destino, p_destino) -> (ip_int, p_int)

    def _puerto_libre(self, proto, deseado, destino, p_destino):
        puerto = deseado
        while (proto, puerto, destino, p_destino) in self.entrada:
            puerto = 1024 + (puerto * 7919) % 64511          # siguiente candidato
        return puerto

    def sale(self, paquete):
        proto, origen, p_origen, destino, p_destino = paquete
        clave = (proto, origen, p_origen, destino, p_destino)
        if clave not in self.salida:
            p_ext = self._puerto_libre(proto, p_origen, destino, p_destino)
            self.salida[clave] = p_ext
            self.entrada[(proto, p_ext, destino, p_destino)] = (origen, p_origen)
        return (proto, self.ip, self.salida[clave], destino, p_destino)

    def entra(self, paquete):
        proto, origen, p_origen, destino, p_destino = paquete
        interno = self.entrada.get((proto, p_destino, origen, p_origen))
        if interno is None:
            return None                                       # nadie lo pidió: se descarta
        return (proto, origen, p_origen, *interno)

router = NAT("203.0.113.1", "192.168.0.0/24")
web = ("198.51.100.80", 443)
a = router.sale(("tcp", "192.168.0.206", 54918, *web))
b = router.sale(("tcp", "192.168.0.172", 54918, *web))
print(a)  # => ('tcp', '203.0.113.1', 54918, '198.51.100.80', 443)
print(b[2] != a[2])  # => True
respuesta = ("tcp", "198.51.100.80", 443, "203.0.113.1", b[2])
print(router.entra(respuesta))  # => ('tcp', '198.51.100.80', 443, '192.168.0.172', 54918)
print(router.entra(("tcp", "198.51.100.9", 5555, "203.0.113.1", 22)))  # => None
```

El último es alguien de internet intentando entrar al puerto 22: no coincide con nada y se descarta. Por eso NAT **parece** un cortafuegos (volveremos a ello al final).

## NAT de verdad: masquerade en Linux

Linux hace NAT con **netfilter** (capítulo 23), configurado hoy con `nftables`. Lo monté en tres namespaces de red unidos por pares *veth*: `casa` (`192.168.1.2`), `router` (`192.168.1.1` hacia dentro, `203.0.113.1` hacia fuera) e `internet` (`203.0.113.2`; las `203.0.113.x` son de documentación y aquí hacen de públicas; con un servidor TCP en el puerto 8080 que contesta con la dirección desde la que le llega la conexión). Todo dentro de un `unshare -rnm`, donde soy root sobre una red vacía sin serlo en el sistema; por eso puedo usar `nft` y `tcpdump` (el truco del capítulo 4, con los namespaces de *Sistemas operativos*, capítulo 23).

Primero, con el reenvío activado en el router pero **sin NAT**:

```text
# casa$ python3 cliente.py 203.0.113.2
TimeoutError timed out
```

El SYN llega, pero `internet` no tiene ruta para responder a `192.168.1.2`, como ningún router de la internet real. Ahora, una regla de *masquerade* en el router: «a lo que salga por `wan`, ponle como origen la dirección de `wan`»:

```bash
nft add table ip nat
nft add chain ip nat postrouting '{ type nat hook postrouting priority srcnat; }'
nft add rule ip nat postrouting oifname wan masquerade
```

```text
# casa$ python3 cliente.py 203.0.113.2
yo soy 192.168.1.2:54918 -> te veo como 203.0.113.1:54918
```

El cliente cree que es `192.168.1.2:54918`; el servidor ve `203.0.113.1:54918`. Capturando a la vez en las dos interfaces del router se ve la traducción del SYN y del SYN-ACK (líneas recortadas: quité las opciones TCP):

```text
# lan (dentro)
21:08:27.647132 IP 192.168.1.2.54918 > 203.0.113.2.8080: Flags [S], seq 1880509413, …
21:08:27.647157 IP 203.0.113.2.8080 > 192.168.1.2.54918: Flags [S.], seq 2272615646, ack 1880509414, …
# wan (fuera)
21:08:27.647144 IP 203.0.113.1.54918 > 203.0.113.2.8080: Flags [S], seq 1880509413, …
21:08:27.647154 IP 203.0.113.2.8080 > 203.0.113.1.54918: Flags [S.], seq 2272615646, ack 1880509414, …
```

Mismo número de secuencia, mismos puertos; solo cambia la dirección privada por la pública. La tabla de traducción de Linux es el **conntrack**, el registro de conexiones de netfilter, que se puede leer en `/proc/net/nf_conntrack` (la herramienta `conntrack` no está instalada en mi máquina):

```text
ipv4     2 tcp      6 119 TIME_WAIT src=192.168.1.2 dst=203.0.113.2 sport=54918 dport=8080 src=203.0.113.2 dst=203.0.113.1 sport=8080 dport=54918 [ASSURED] mark=0 zone=0 use=2
```

Cada entrada guarda el flujo **original** (de `casa` a `internet`) y la **respuesta esperada** (de `internet` a `203.0.113.1`); que no coincidan es la traducción. `TIME_WAIT` es el estado TCP (capítulo 13) y 119, los segundos que le quedan. Y al conectar desde dos direcciones de `casa` con el mismo puerto de origen, el 40000, la primera salió con el 40000 y la segunda con el 7861, como en el simulador.

Docker hace exactamente esto: instala una regla equivalente para que lo que salga de `172.17.0.0/16` por una interfaz que no sea `docker0` se haga *masquerade* con la IP del anfitrión. Por eso un contenedor sale a internet con la IP de tu máquina. No puedo enseñar las reglas reales sin ser root en el anfitrión; el capítulo 23 lo cuenta en detalle.

## Por qué no funcionan las conexiones entrantes

Desde `internet`, el servidor de casa no existe:

```text
# internet$ python3 cliente.py 192.168.1.2
OSError [Errno 101] Network is unreachable
# internet$ python3 cliente.py 203.0.113.1
ConnectionRefusedError [Errno 111] Connection refused
```

A la dirección privada no hay ruta. A la pública sí, pero llega al **router**, que no tiene nada escuchando en el 8080 y responde con un RST (capítulo 13). Para que funcione hay que decirle al router qué hacer con lo que llega a ese puerto: es la **redirección de puertos** (*port forwarding*), un NAT de destino (DNAT):

```bash
nft add chain ip nat prerouting '{ type nat hook prerouting priority dstnat; }'
nft add rule ip nat prerouting iifname wan tcp dport 8080 dnat to 192.168.1.2
```

```text
# internet$ python3 cliente.py 203.0.113.1
yo soy 203.0.113.2:54436 -> te veo como 203.0.113.2:54436
```

Ahora el servidor de casa ve la dirección real del cliente, y en conntrack aparece la traducción en el otro sentido:

```text
ipv4     2 tcp      6 119 TIME_WAIT src=203.0.113.2 dst=203.0.113.1 sport=54436 dport=8080 src=192.168.1.2 dst=203.0.113.2 sport=8080 dport=54436 [ASSURED] mark=0 zone=0 use=2
```

Es lo que hace `docker run -p 8080:80`: un DNAT del puerto del anfitrión al contenedor (capítulo 23). En casa se configura en el router, o lo pide el propio programa con **UPnP IGD**, NAT-PMP (RFC 6886) o **PCP** (RFC 6887): cómodo y peligroso, porque cualquier programa de tu red puede exponerse a internet sin preguntarte.

## Tipos de NAT

No todos los NAT se comportan igual, y para las aplicaciones P2P la diferencia es enorme. El RFC 4787 (2007) los clasifica por dos comportamientos independientes:

**Asignación** (*mapping*): si una máquina usa el mismo puerto de origen con dos destinos, ¿recibe el mismo puerto externo?

- **Independiente del destino** (EIM): sí, siempre el mismo. Es lo que exige el RFC 4787.
- **Dependiente de la dirección**, o **de la dirección y el puerto**: un puerto externo distinto por cada destino. Es el NAT **simétrico**.

**Filtrado** (*filtering*): abierto un puerto externo, ¿quién puede enviar a través de él?

- **Independiente del destino**: cualquiera de internet (el antiguo «cono completo»).
- **Dependiente de la dirección**: solo las IP a las que la máquina interna ha enviado antes («cono restringido»).
- **Dependiente de la dirección y el puerto**: solo la IP y el puerto exactos («cono restringido por puerto»).

Los nombres entre comillas vienen del STUN original (RFC 3489) y aún se oyen, aunque el RFC 4787 los abandonó porque los NAT reales mezclan comportamientos. El NAT de Linux guarda una entrada por conexión, pero como conserva el puerto de origen siempre que puede, en la práctica suele verse independiente del destino mientras no haya choques. Simulemos los dos extremos: un NAT simétrico que estrena puerto para cada destino, y uno con asignación independiente del destino y filtrado configurable:

```python
class NATSimetrico(NAT):
    def __init__(self, ip_publica, red_interna):
        super().__init__(ip_publica, red_interna)
        self.siguiente = 20000

    def _puerto_libre(self, proto, deseado, destino, p_destino):
        self.siguiente += 1                                   # un puerto nuevo por destino
        return self.siguiente

class NATCono(NAT):
    def __init__(self, ip_publica, red_interna, filtrado="direccion_y_puerto"):
        super().__init__(ip_publica, red_interna)
        self.asignaciones = {}    # (proto, ip_int, p_int) -> puerto externo
        self.permitidos = {}      # puerto externo -> set de (destino, p_destino)
        self.filtrado = filtrado

    def sale(self, paquete):
        proto, origen, p_origen, destino, p_destino = paquete
        clave = (proto, origen, p_origen)
        if clave not in self.asignaciones:
            usados = set(self.asignaciones.values())
            p_ext = p_origen
            while p_ext in usados:
                p_ext = 1024 + (p_ext * 7919) % 64511
            self.asignaciones[clave] = p_ext
        p_ext = self.asignaciones[clave]
        self.permitidos.setdefault(p_ext, set()).add((destino, p_destino))
        return (proto, self.ip, p_ext, destino, p_destino)

    def entra(self, paquete):
        proto, origen, p_origen, destino, p_destino = paquete
        interno = next((k for k, v in self.asignaciones.items() if v == p_destino and k[0] == proto), None)
        if interno is None:
            return None
        vistos = self.permitidos[p_destino]
        if self.filtrado == "direccion_y_puerto" and (origen, p_origen) not in vistos:
            return None
        if self.filtrado == "direccion" and origen not in {d for d, _ in vistos}:
            return None
        return (proto, origen, p_origen, interno[1], interno[2])

# Un cliente pregunta a dos servidores STUN distintos «¿desde dónde me ves?»
def misma_vista(nat):
    vista_1 = nat.sale(("udp", "192.168.0.20", 5000, "192.0.2.10", 3478))[2]
    vista_2 = nat.sale(("udp", "192.168.0.20", 5000, "192.0.2.20", 3478))[2]
    return vista_1 == vista_2

print(misma_vista(NATSimetrico("203.0.113.1", "")), misma_vista(NATCono("203.0.113.1", "")))  # => False True
```

Ese experimento, preguntar a dos servidores por el puerto con el que te ven y comparar, es exactamente cómo detecta **STUN** (RFC 8489) si estás detrás de un NAT simétrico.

## Hole punching: P2P a través de dos NAT

Dos personas en una videollamada, cada una detrás del NAT de su casa. Ninguna acepta conexiones entrantes. ¿Cómo hablan directamente, sin pasar todo el vídeo por un servidor?

Con **hole punching** («perforar» el NAT), que funciona bien con UDP:

1. Cada uno pregunta a un servidor **STUN** público «¿con qué IP y puerto me ves?». Así conoce su dirección externa (su **candidato** reflejado).
2. Se intercambian esas direcciones a través de un servidor de señalización (el de la aplicación).
3. **Los dos** se envían UDP a la dirección externa del otro. El primer paquete de A abre el NAT de A («he hablado con B») y muere en el de B, que aún no espera nada; pero cuando B envía el suyo, el NAT de A ya lo espera y lo deja pasar. Los dos agujeros quedan abiertos.

```python
def hole_punching(nat_a, nat_b):
    a_int, b_int = ("10.0.0.2", 4000), ("192.168.1.5", 4000)
    stun = ("192.0.2.10", 3478)
    a_ext = nat_a.sale(("udp", *a_int, *stun))[1:3]          # 1. STUN: ¿desde dónde me ves?
    b_ext = nat_b.sale(("udp", *b_int, *stun))[1:3]
    # 2. señalización: cada uno conoce la dirección externa del otro
    sale_a = nat_a.sale(("udp", *a_int, *b_ext))             # 3. A dispara primero...
    primero = nat_b.entra(sale_a)                            # ...y B aún no ha abierto
    sale_b = nat_b.sale(("udp", *b_int, *a_ext))             # B dispara
    llega_a = nat_a.entra(sale_b)
    sale_a = nat_a.sale(("udp", *a_int, *b_ext))             # A vuelve a enviar
    llega_b = nat_b.entra(sale_a)
    return primero is None, llega_a is not None and llega_b is not None

print(hole_punching(NATCono("198.51.100.1", ""), NATCono("203.0.113.1", "")))  # => (True, True)
print(hole_punching(NATSimetrico("198.51.100.1", ""), NATSimetrico("203.0.113.1", "")))  # => (True, False)
```

Con dos NAT de asignación independiente funciona: el primer paquete se pierde, pero los siguientes pasan. Con NAT simétricos, no: el puerto que B vio en STUN **no es** el que el NAT de A usa para hablar con B, así que cada uno dispara a un puerto equivocado.

Para esos casos, **TURN** (RFC 8656) es un servidor que hace de relé: siempre funciona, pero cuesta ancho de banda y añade latencia. **ICE** (RFC 8445) lo orquesta en WebRTC: recoge los candidatos (local, reflejado por STUN, relé TURN), prueba las parejas por orden de preferencia y se queda con la mejor que funcione. Por eso una aplicación de videollamadas necesita, además de su servidor, STUN y TURN.

Con TCP es mucho más difícil (haría falta que los dos hicieran `connect` a la vez), y por eso el P2P prefiere UDP.

## CGNAT: NAT del proveedor

¿Y si el proveedor tampoco tiene una IP pública para cada router? Le pone a tu router una dirección privada en su lado WAN y hace **otro NAT** en su red: es el **CGNAT** (*Carrier-Grade NAT*, también NAT444 porque hay tres espacios de direcciones IPv4). Para esas direcciones intermedias se reservó en 2012 el bloque **`100.64.0.0/10`** (RFC 6598): no se podía usar `192.168.x.x`, porque coincidiría con la red de casa del cliente.

Consecuencias, frecuentes en redes móviles y en algunos proveedores de fibra:

- **No hay redirección de puertos posible**: el NAT del proveedor no los abre. Ni servidor en casa ni acceso a la cámara, salvo con un túnel saliente (una VPN o un servicio que conecte hacia fuera).
- **Compartes IP con cientos de clientes**: si bloquean a uno por IP, te bloquean a ti; los *captchas* se multiplican.
- **Puertos limitados** por abonado (el RFC 6888 recomienda cuotas), y el proveedor debe registrar cada asignación para identificar a alguien por IP, puerto y hora.

Para saber si estás detrás de CGNAT, compara la IP WAN de tu router con la IP con la que te ven los servidores: si no coinciden (o la del router está en `100.64.0.0/10`), hay otro NAT más. Que un salto de `traceroute` tenga una dirección privada, como el segundo del capítulo 7, no lo demuestra.

## Los timeouts de NAT

Una entrada de la tabla de NAT ocupa memoria, y el router no sabe cuándo ha terminado una conexión UDP (no hay cierre) ni si una conexión TCP sigue viva cuando el otro extremo desaparece sin enviar FIN. Así que **las entradas caducan tras un tiempo de inactividad**. Linux tiene sus propios valores, que en el namespace del router se ven así:

```bash
cd /proc/sys/net/netfilter; for f in nf_conntrack_tcp_timeout_established nf_conntrack_udp_timeout nf_conntrack_udp_timeout_stream; do echo $f = $(cat $f); done
```

```text
nf_conntrack_tcp_timeout_established = 432000
nf_conntrack_udp_timeout = 30
nf_conntrack_udp_timeout_stream = 120
```

Cinco días para TCP establecido; para UDP, 30 s si solo hubo tráfico en un sentido y 120 s si hubo respuesta. Los RFC piden mínimos: 2 minutos para UDP (RFC 4787, que recomienda 5) y 2 horas y 4 minutos para TCP establecido (RFC 5382). Muchos equipos no los cumplen, y el NAT Gateway de AWS corta las conexiones inactivas a los **350 segundos** y responde con un RST si se intentan usar después (según su documentación).

El síntoma: una conexión de un *pool* de base de datos que pasa por un NAT, sin uso un rato, falla al reutilizarla con `ECONNRESET` o «server closed the connection unexpectedly». La aplicación la creía viva; el NAT la había olvidado. Con un reloj inyectable:

```python
class TablaConCaducidad:
    def __init__(self, timeout, reloj):
        self.timeout, self.reloj, self.ultimo_uso = timeout, reloj, {}

    def usa(self, conexion):
        ahora = self.reloj()
        visto = self.ultimo_uso.get(conexion)
        if visto is not None and ahora - visto > self.timeout:
            del self.ultimo_uso[conexion]                    # caducada: el NAT la olvidó
            return "RST"
        self.ultimo_uso[conexion] = ahora
        return "ok"

ahora = [0]
nat = TablaConCaducidad(timeout=350, reloj=lambda: ahora[0])
print(nat.usa("pool-1"))  # => ok
ahora[0] = 400                                               # 400 s sin usarla
print(nat.usa("pool-1"))  # => RST
# Con un keepalive cada 240 s, la entrada no caduca nunca
nat2 = TablaConCaducidad(timeout=350, reloj=lambda: ahora[0])
ahora[0] = 0
nat2.usa("pool-2")
for t in range(240, 3600, 240):
    ahora[0] = t
    nat2.usa("pool-2")                                       # el keepalive mantiene viva la entrada
ahora[0] = 3600
print(nat2.usa("pool-2"))  # => ok
```

Soluciones: **TCP keepalive** (capítulo 14) con un intervalo menor que el timeout del NAT; en Linux el primero sale tras **2 horas** (`net.ipv4.tcp_keepalive_time = 7200`), así que hay que bajarlo por socket con `TCP_KEEPIDLE` (en PostgreSQL, `keepalives_idle`). O que el *pool* compruebe la conexión antes de usarla (`pool_pre_ping=True` en SQLAlchemy) o la recicle (`pool_recycle`). En UDP o WebSockets, mensajes de *ping* periódicos.

## NAT no es un cortafuegos

Como un NAT descarta lo que llega sin entrada en su tabla, mucha gente cree que protege su red. Protege algo, por accidente, pero no es un mecanismo de seguridad:

- **Bloquea por no saber a quién entregar**, no por una política. Cualquier cosa que abra una entrada la deja pasar: un programa de dentro que conecte hacia fuera (así trabaja el malware), UPnP, una redirección olvidada, el *hole punching*, o un NAT con filtrado independiente del destino.
- **No protege de lo que ya está dentro**: el ARP spoofing del capítulo 6, un dispositivo comprometido, una web maliciosa que ataque desde tu navegador el panel del router o tu servidor de desarrollo en `localhost:8000`.
- **Con IPv6 no hay NAT** (capítulo 9): cada dispositivo tiene una dirección global. Si la seguridad de tu red dependía del NAT, IPv6 la expone entera. Lo que la protege es lo que el NAT hacía de paso: un **cortafuegos con estado** que deja salir y solo deja entrar las respuestas.

Ese cortafuegos con estado es, en Linux, el mismo conntrack que viste antes, con una regla explícita: `ct state established,related accept` y descartar lo demás que entre (capítulo 23). Esa es la protección que de verdad quieres, y funciona igual con IPv4 que con IPv6, con NAT o sin él.

## Resumen

- **NAPT** (*masquerade* en Linux) traduce direcciones y puertos para que muchas máquinas compartan una IP pública.
- La **tabla de traducción** (en Linux, **conntrack**) asocia IP:puerto interno con puerto externo; lo que llega sin entrada se descarta.
- Las conexiones **entrantes** necesitan **redirección de puertos** (DNAT), como `docker run -p`.
- El RFC 4787 clasifica los NAT por **asignación** (independiente del destino o simétrica) y **filtrado**. STUN detecta el tipo comparando cómo te ven dos servidores.
- El **hole punching** con UDP permite P2P entre dos NAT de asignación independiente; con NAT simétrico hace falta un relé **TURN**. **ICE** lo orquesta en WebRTC.
- **CGNAT** (`100.64.0.0/10`) es un segundo NAT en el proveedor.
- Las entradas **caducan** por inactividad (AWS NAT Gateway: 350 s): las conexiones largas necesitan **keepalive**.
- NAT **no es un cortafuegos**: la protección real es un cortafuegos con estado, imprescindible con IPv6.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. En el conntrack de un router ves <code>src=192.168.1.7 dst=1.1.1.1 sport=51000 dport=53 src=1.1.1.1 dst=203.0.113.1 sport=53 dport=61234</code>. ¿Qué conexión es, qué puerto externo se usó y qué paquete aceptará el router de vuelta?</summary>

Es una consulta DNS (puerto 53, normalmente UDP) de la máquina interna `192.168.1.7` desde su puerto 51000 hacia `1.1.1.1`. La primera mitad es la dirección original; la segunda, la respuesta esperada: el router espera un paquete de `1.1.1.1:53` dirigido a `203.0.113.1:61234`. Así que la IP pública es `203.0.113.1` y el puerto externo **61234**: aquí el router no conservó el 51000, quizá porque estaba ocupado. Al llegar esa respuesta, la reescribe a `192.168.1.7:51000`. Un paquete de `1.1.1.1:53` a otro puerto, o de otra IP al 61234, no coincide con nada y se descarta (o, con filtrado independiente del destino, pasaría el segundo).
</details>

<details class="ej" markdown="1">
<summary>2. Amplía la clase <code>NAT</code> con un método <code>redirige(puerto_externo, ip_interna, puerto_interno)</code> para la redirección de puertos, y comprueba que una conexión entrante llega al servidor interno y que su respuesta sale con la IP pública.</summary>

```python
class NATConRedireccion(NAT):
    def __init__(self, ip_publica, red_interna):
        super().__init__(ip_publica, red_interna)
        self.redirecciones = {}

    def redirige(self, proto, p_ext, ip_int, p_int):
        self.redirecciones[(proto, p_ext)] = (ip_int, p_int)

    def entra(self, paquete):
        traducido = super().entra(paquete)
        if traducido is not None:
            return traducido
        proto, origen, p_origen, destino, p_destino = paquete
        if (proto, p_destino) not in self.redirecciones:
            return None
        ip_int, p_int = self.redirecciones[(proto, p_destino)]
        # apunta la conexión para traducir las respuestas del servidor interno
        self.salida[(proto, ip_int, p_int, origen, p_origen)] = p_destino
        self.entrada[(proto, p_destino, origen, p_origen)] = (ip_int, p_int)
        return (proto, origen, p_origen, ip_int, p_int)

casa = NATConRedireccion("203.0.113.1", "192.168.1.0/24")
casa.redirige("tcp", 8080, "192.168.1.2", 80)
llega = casa.entra(("tcp", "198.51.100.9", 50000, "203.0.113.1", 8080))
print(llega)  # => ('tcp', '198.51.100.9', 50000, '192.168.1.2', 80)
print(casa.sale(("tcp", "192.168.1.2", 80, "198.51.100.9", 50000)))  # => ('tcp', '203.0.113.1', 8080, '198.51.100.9', 50000)
print(casa.entra(("tcp", "198.51.100.9", 50000, "203.0.113.1", 22)))  # => None
```

La clave es que la redirección, al usarse, **crea una entrada** en la tabla; si no, la respuesta del servidor saldría con un puerto externo nuevo y el cliente recibiría paquetes de un puerto al que nunca se conectó. Es lo que hace conntrack con las conexiones DNAT.
</details>

<details class="ej" markdown="1">
<summary>3. Tu API en FastAPI corre en una red privada de la nube y sale a internet por un NAT Gateway. Un cliente HTTP que mantiene conexiones abiertas con un proveedor de pagos falla de vez en cuando con <code>ECONNRESET</code> en la primera petición tras un rato sin tráfico. ¿Qué pasa y cómo lo arreglas?</summary>

El cliente HTTP reutiliza conexiones *keep-alive* de su *pool* (capítulo 16). Si una conexión se queda sin tráfico más de 350 s, el NAT Gateway borra su entrada; cuando el cliente la reutiliza, el NAT no la reconoce y responde con un RST, que tu código ve como `ECONNRESET`. La conexión estaba muerta desde hacía rato, pero nadie lo sabía.

Arreglos, de mejor a peor: limitar el tiempo que una conexión puede estar ociosa en el *pool* por debajo del timeout (en `httpx`, `limits=httpx.Limits(keepalive_expiry=…)`; en muchas bibliotecas el valor por defecto ya es corto, compruébalo); activar TCP keepalive con `TCP_KEEPIDLE` menor de 350 s; y reintentar automáticamente las peticiones **idempotentes** que fallen al reutilizar una conexión (un pago no se reintenta a ciegas: necesita una clave de idempotencia). Lo mismo aplica a las conexiones con la base de datos: `pool_pre_ping` y `pool_recycle` en SQLAlchemy.
</details>
