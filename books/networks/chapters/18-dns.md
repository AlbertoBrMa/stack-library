# DNS

Cada conexión de este libro empezaba con una dirección IP, pero tú no escribes `185.15.58.224` en el navegador ni pones IPs en el `DATABASE_URL` de tu FastAPI: escribes `wikipedia.org` o `db`. Antes del primer paquete de TCP hay otra conversación, casi siempre invisible, que traduce el nombre a una dirección. Cuando va mal: «la primera petición tarda cinco segundos», «en el contenedor no resuelve», «he cambiado el DNS y medio mundo ve el servidor viejo».

Verás cómo se organiza el DNS, qué hace cada pieza al resolver un nombre, cómo es un mensaje byte a byte (lo parsearás en Python), qué camino sigue una consulta dentro de Linux y por qué fallan las resoluciones. En el capítulo 19 construirás un resolutor completo.

## El problema: nombres para personas, direcciones para máquinas

IP encamina por direcciones (capítulo 5), que no se recuerdan y, sobre todo, **cambian**: si tu API se muda de servidor, no quieres avisar a todos los clientes. Hace falta un nombre estable que apunte a lo que haya debajo en cada momento.

En ARPANET, el SRI-NIC mantenía un fichero, `HOSTS.TXT`, con todos los nombres de la red, y cada máquina lo descargaba de vez en cuando (tu `/etc/hosts` es su descendiente). A principios de los ochenta ya crecía demasiado, y todos los cambios pasaban por una sola organización.

Paul Mockapetris propuso el DNS en 1983; la versión actual es de 1987: **RFC 1034** (conceptos) y **RFC 1035** (formato). Escala por tres ideas: una **jerarquía** de nombres, la **delegación** de cada rama a quien la posee y las **cachés**: cada respuesta lleva un tiempo de vida (TTL) durante el que se puede reutilizar.

## La jerarquía: raíz, TLD, zonas y delegación

`www.wikipedia.org.` se lee **de derecha a izquierda**: el punto final (que casi nunca se escribe) es la **raíz**; debajo, los dominios de primer nivel (**TLD**: `org`, `com`, `es`…); debajo, los que registra la gente. Cada trozo es una **etiqueta** de hasta 63 bytes, y el nombre codificado no pasa de 255.

Un **dominio** es una rama entera del árbol; una **zona** es la parte que administra un mismo conjunto de servidores, sus servidores **autoritativos**. La zona `org` no tiene los datos de `wikipedia.org`, solo un puntero a quien los tiene.

Ese puntero es la **delegación**: registros **NS** en la zona padre que dicen «de `wikipedia.org` sabe `ns0.wikimedia.org`». Si el servidor está dentro de su propia zona (`ns1.ejemplo.es` para `ejemplo.es`), para preguntarle necesitas su IP, y para saberla, preguntarle. Lo resuelven los **registros de pegamento** (*glue*): la zona padre da también su IP.

Arriba están los **servidores raíz**: 13 nombres, de `a.root-servers.net` a `m.root-servers.net` (el motivo habitual que se da para el 13 es que la lista tenía que caber en 512 bytes). Pero no son 13 máquinas: cada dirección se anuncia por **anycast** (capítulo 10) desde muchos sitios. Según root-servers.org, el 2 de diciembre de 2026 había **2.047 instancias** de **12 organizaciones**. Sus direcciones vienen con el resolutor (las *root hints*): es todo lo que necesita para empezar de cero.

## Resolutor recursivo frente a servidores autoritativos

| Papel | Qué hace | Ejemplos |
|---|---|---|
| **Resolutor *stub*** | Pide la respuesta final y espera | glibc, systemd-resolved hacia fuera |
| **Resolutor recursivo** | Pregunta a raíz, TLD y autoritativos, y guarda en caché | el del router o el proveedor, 1.1.1.1, 9.9.9.9 |
| **Servidor autoritativo** | Solo responde de sus zonas; si no sabe, delega | los raíz, los de `.com`, `ns0.wikimedia.org` |

El recursivo hace la **resolución iterativa**: el raíz contesta «pregunta a los de `org`, aquí tienes sus nombres e IPs»; los de `org`, «pregunta a `ns0.wikimedia.org`»; y ese responde con el *flag* **AA** (*authoritative answer*). Cada paso intermedio es una **referencia** (*referral*): una respuesta sin respuesta, con NS en la sección de autoridad y el *glue* en la adicional. `dig +trace` hace ese recorrido él mismo. En mi red (recortado):

![Diagrama de secuencia de la resolución iterativa de wikipedia.org entre cinco participantes: tu programa (el resolutor stub), el resolutor recursivo con caché, los servidores raíz (la zona «.»), los autoritativos del TLD org y ns0.wikimedia.org. Tu programa pregunta «¿wikipedia.org A?» al recursivo, con RD = 1. El recursivo pregunta lo mismo a la raíz, que contesta con una referencia: los NS de org y su glue. Pregunta a los servidores de org, que contestan con otra referencia: el NS ns0.wikimedia.org y su glue. Pregunta a ns0.wikimedia.org, que devuelve la respuesta A con el flag AA (autoritativa). El recursivo pasa la respuesta A a tu programa y la deja en caché.](figures/18-dns-iterative.svg "La resolución iterativa")

```bash
dig +trace wikipedia.org A
```

```text
.			12766	IN	NS	a.root-servers.net.
…
;; Received 773 bytes from 127.0.0.53#53(127.0.0.53) in 1 ms

wikipedia.org.		178	IN	A	185.15.58.224
;; Received 106 bytes from 198.97.190.53#53(h.root-servers.net) in 25 ms
```

¡Un raíz contestando la IP de `wikipedia.org`! Ningún raíz tiene esos datos: **en mi red alguien intercepta el puerto 53** (el router o el proveedor) y contesta cualquier consulta DNS que salga. `dig @198.41.0.4 example.com A +norec` lo confirma: dos registros A y el *flag* `ra` (*recursion available*), que un raíz nunca ofrece. Un `+trace` de verdad, lanzado desde un servicio público (digwebinterface.com, el 2 de diciembre de 2026), recortado:

```text
com.			172800	IN	NS	a.gtld-servers.net.
… (13 servidores de .com)
;; Received 1171 bytes from 199.7.91.13#53(d.root-servers.net) in 2 ms
example.com.		172800	IN	NS	hera.ns.cloudflare.com.
example.com.		172800	IN	NS	elliott.ns.cloudflare.com.
;; Received 506 bytes from 2001:503:eea3::30#53(g.gtld-servers.net) in 20 ms
example.com.		300	IN	A	104.20.23.154
example.com.		300	IN	A	172.66.147.243
;; Received 179 bytes from 2803:f800:50::6ca2:c0a2#53(hera.ns.cloudflare.com) in 5 ms
```

El raíz delega `com`, `g.gtld-servers.net` delega `example.com` a Cloudflare (TTL de dos días) y `hera.ns.cloudflare.com` responde con un TTL de 300 s: el árbol cambia poco; las IPs, más.

## Tipos de registro

Cada dato es un **registro de recurso** (RR): nombre, tipo, clase (casi siempre `IN`), TTL y datos. Con `dig +tls @1.1.1.1 +noall +answer <nombre> <tipo>` (el `+tls`, en «Seguridad»):

```text
example.com.		164	IN	AAAA	2606:4700:10::6814:179a
www.wikipedia.org.	86366	IN	CNAME	dyna.wikimedia.org.
dyna.wikimedia.org.	146	IN	A	185.15.58.224
wikipedia.org.		300	IN	MX	10 mx-in1001.wikimedia.org.
wikipedia.org.		166038	IN	NS	ns0.wikimedia.org.
example.com.		300	IN	TXT	"v=spf1 -all"
wikipedia.org.		600	IN	CAA	0 issue "letsencrypt.org"
_xmpp-server._tcp.jabber.org. 60 IN	SRV	30 30 5269 scarlet.jabber.org.
cloudflare.com.		286	IN	HTTPS	1 . alpn="h3,h2" ipv4hint=104.16.132.229,104.16.133.229 …
```

| Tipo | Para qué sirve |
|---|---|
| **A** / **AAAA** | Dirección IPv4 / IPv6. |
| **CNAME** | Alias de otro nombre. No puede convivir con otros registros, así que no cabe en el ápice (`ejemplo.es` a secas). |
| **MX** | Servidores de correo, con prioridad (menor, primero). |
| **NS** / **SOA** | Servidores de la zona (la delegación) y sus datos; el último campo del SOA es el TTL de las respuestas negativas. |
| **TXT** | Texto libre: verificaciones y correo (SPF, DKIM, DMARC). |
| **SRV** | Dónde está un servicio: prioridad, peso, puerto y máquina (RFC 2782). |
| **CAA** | Qué autoridades pueden emitir certificados para el dominio (RFC 8659; capítulo 22). |
| **HTTPS** | Pistas para conectar (RFC 9460): ALPN, IPs, si habla HTTP/3 (capítulo 20). |

## TTL y cachés: el mito de la propagación

Una caché **decrementa** el TTL de lo que guarda (de ahí números como 164) y lo descarta al llegar a cero. Dos consultas seguidas en mi máquina:

```bash
dig de.wikipedia.org; dig de.wikipedia.org
```

```text
dyna.wikimedia.org.	117	IN	A	185.15.58.224
;; Query time: 24 msec
dyna.wikimedia.org.	116	IN	A	185.15.58.224
;; Query time: 0 msec
```

La segunda sale de la caché de systemd-resolved. Y ahora, «el DNS tarda 48 horas en propagarse»: el DNS **no se propaga**. Nada empuja los cambios; **cada caché guarda la respuesta vieja hasta que caduca su TTL**. Con un TTL de 86.400 s, un resolutor que consultó un segundo antes del cambio sirve la IP vieja casi un día; otro ve la nueva al instante. En la práctica:

- **Antes de una migración, baja el TTL** (a 60 s) con al menos un TTL viejo de antelación; cambia y luego vuelve a subirlo.
- Lo que sí tarda son las **delegaciones** (cambiar de proveedor DNS cambia los NS en `.com`, con TTL de dos días) y el «no existe», que también se cachea.
- Un *pool* de conexiones sigue en la IP vieja hasta que cierra cada conexión (*Bases de datos relacionales por dentro*, capítulo 21).

## El mensaje DNS por dentro

Consultas y respuestas tienen el mismo formato (RFC 1035, sección 4): una cabecera de 12 bytes y cuatro secciones (pregunta, respuesta, autoridad y adicional).

![Cabecera de un mensaje DNS en filas de 16 bits, con los bits numerados de 0 a 15 y el desplazamiento en bytes a la izquierda. Byte 0: ID (16 bits). Byte 2, los flags: QR (bit 0), Opcode (bits 1 a 4), AA (5), TC (6), RD (7), RA (8), Z (9 a 11) y RCODE (12 a 15). Bytes 4, 6, 8 y 10: QDCOUNT, ANCOUNT, NSCOUNT y ARCOUNT, de 16 bits cada uno, que cuentan las entradas de las secciones de pregunta, respuesta, autoridad y adicional.](figures/18-dns-header.svg "La cabecera DNS: 12 bytes")

- **ID**: 16 bits que elige quien pregunta; la respuesta los copia, para emparejarlas.
- **QR**: 0 consulta, 1 respuesta. **AA**: autoritativa. **TC**: truncada. **RD**: «quiero recursión». **RA**: «la ofrezco». **RCODE**: 0 sin error, 2 SERVFAIL, 3 NXDOMAIN, 5 REFUSED.
- Los nombres van en **etiquetas**: un byte de longitud y los bytes, terminando en 0. `www.wikipedia.org` es `03 www 09 wikipedia 03 org 00`.

Mandé una consulta A por `www.wikipedia.org` (con ID `0x1a2b`) al *stub* de systemd-resolved y guardé la respuesta: 80 bytes, partidos aquí por secciones:

```python
import socket
import struct

respuesta = bytes.fromhex(
    "1a2b 8180 0001 0002 0000 0000"                                # cabecera
    "03 777777 09 77696b697065646961 03 6f7267 00 0001 0001"       # pregunta
    "c00c 0005 0001 00001c07 0011 04 64796e61 09 77696b696d65646961 c01a"
    "c02f 0001 0001 00000083 0004 b90f3ae0"                        # dos respuestas
)
print(len(respuesta))  # => 80

ident, flags, qd, an, ns, ar = struct.unpack("!6H", respuesta[:12])
print(hex(ident), qd, an, ns, ar)  # => 0x1a2b 1 2 0 0
print(flags >> 15, (flags >> 8) & 1, (flags >> 7) & 1, flags & 0xF)  # => 1 1 1 0
```

QR = 1, RD = 1, RA = 1 y RCODE = 0 (bits con desplazamientos y máscaras, *Cómo funciona un ordenador*, capítulo 5). La consulta es lo mismo al revés:

```python
def codificar_nombre(nombre):
    salida = b""
    for etiqueta in nombre.rstrip(".").split("."):
        crudo = etiqueta.encode("ascii")
        if not 0 < len(crudo) <= 63:
            raise ValueError(f"etiqueta no válida: {etiqueta!r}")
        salida += bytes([len(crudo)]) + crudo
    return salida + b"\x00"


def construir_consulta(nombre, tipo, ident, recursion=True):
    cabecera = struct.pack("!6H", ident, 0x0100 if recursion else 0, 1, 0, 0, 0)
    return cabecera + codificar_nombre(nombre) + struct.pack("!HH", tipo, 1)


consulta = construir_consulta("www.wikipedia.org", 1, 0x1a2b)
print(len(consulta))  # => 35
print(consulta[12:] == respuesta[12:35])  # => True
print("ñandú.es".encode("idna"))  # => b'xn--and-6ma2c.es'
```

La respuesta **repite la pregunta**, para que el cliente compruebe a qué contesta. Y los dominios con tildes viajan en ASCII, codificados con **Punycode** y el prefijo `xn--` (IDNA).

## Compresión de nombres

En la primera respuesta el nombre no está: solo hay `c00c`. Para no repetir nombres, RFC 1035 (sección 4.1.4) permite sustituir **el final** de un nombre por un **puntero** a un sitio anterior del mensaje: si los dos bits altos del byte de longitud son `11` (una etiqueta mide como mucho 63, `00111111`), ese byte y el siguiente son un puntero, y los 14 bits restantes, la posición donde sigue el nombre.

`c00c` apunta a la posición 12, la pregunta. El CNAME es `04 dyna 09 wikimedia c01a`: el resto está en la 26, el `03 org 00` de la pregunta. Y `c02f` es la 47, los datos del CNAME, que acaban en otro puntero. Hay que seguir punteros **en cadena** y recordar dónde acababa el nombre original:

```python
def leer_nombre(datos, pos):
    """Devuelve (nombre, posición tras el nombre en el sitio original)."""
    etiquetas, siguiente, saltos = [], None, 0
    while True:
        longitud = datos[pos]
        if longitud & 0xC0 == 0xC0:                 # puntero
            if siguiente is None:
                siguiente = pos + 2
            saltos += 1
            if saltos > 30:                         # mensaje malicioso: un bucle
                raise ValueError("demasiados punteros")
            pos = struct.unpack_from("!H", datos, pos)[0] & 0x3FFF
        elif longitud == 0:
            return ".".join(etiquetas), (siguiente if siguiente else pos + 1)
        else:
            etiquetas.append(datos[pos + 1:pos + 1 + longitud].decode("ascii"))
            pos += 1 + longitud


def leer_registro(datos, pos):
    nombre, pos = leer_nombre(datos, pos)
    tipo, clase, ttl, largo = struct.unpack_from("!HHIH", datos, pos)
    pos += 10
    if tipo == 1:
        valor = socket.inet_ntop(socket.AF_INET, datos[pos:pos + largo])
    elif tipo in (2, 5):                            # NS, CNAME: un nombre
        valor = leer_nombre(datos, pos)[0]
    else:
        valor = datos[pos:pos + largo]
    return (nombre, tipo, ttl, valor), pos + largo


nombre, pos = leer_nombre(respuesta, 12)
print(nombre, struct.unpack_from("!HH", respuesta, pos))  # => www.wikipedia.org (1, 1)
r1, pos = leer_registro(respuesta, pos + 4)
print(r1)  # => ('www.wikipedia.org', 5, 7175, 'dyna.wikimedia.org')
r2, pos = leer_registro(respuesta, pos)
print(r2)  # => ('dyna.wikimedia.org', 1, 131, '185.15.58.224')
print(pos == len(respuesta))  # => True
```

Los datos de un CNAME o un NS se leen sobre el **mensaje entero**: los punteros son posiciones del mensaje. Y el contador de saltos no es paranoia: `c00c` en la posición 12 apunta a sí mismo, y un parser ingenuo se queda en un bucle infinito.

```python
bucle = struct.pack("!6H", 1, 0, 1, 0, 0, 0) + b"\xc0\x0c"
try:
    leer_nombre(bucle, 12)
except ValueError as e:
    print(e)  # => demasiados punteros
print(len(codificar_nombre("dyna.wikimedia.org")))  # => 20
```

Escrito entero, `dyna.wikimedia.org` ocupa 20 bytes; comprimido, 2.

## UDP, TCP y EDNS(0)

Una consulta DNS cabe en un datagrama: el DNS va sobre **UDP** al puerto 53, sin *handshake* (capítulo 12), y si se pierde, el cliente reintenta. RFC 1035 limitaba los mensajes UDP a **512 bytes**. Si la respuesta no cabe, el servidor manda lo que quepa con el *flag* **TC** y el cliente repite por **TCP**, con cada mensaje precedido de **dos bytes de longitud** (el *framing* del capítulo 16). RFC 7766 hace TCP obligatorio.

Con IPv6 y DNSSEC, 512 bytes se quedaron cortos. **EDNS(0)** (RFC 6891) añade un pseudorregistro **OPT** en el que el cliente anuncia cuánto acepta por UDP: `udp: 65494` del *stub* local, `udp: 1232` de 1.1.1.1. El 1232 es del *DNS Flag Day* de 2020, para evitar la **fragmentación IP** (capítulo 7), que los cortafuegos pierden a menudo. En el capítulo 19 verás la respuesta truncada y el reintento.

## El camino en Linux: de `getaddrinfo` a systemd-resolved

Cuando tu código hace `httpx.get(...)` o `asyncpg.connect(host="db")`, por debajo llama a **`getaddrinfo`**, de la biblioteca C (el kernel no sabe nada de DNS). Qué hace glibc lo decide **`/etc/nsswitch.conf`**; en mi máquina:

```text
hosts: mymachines resolve [!UNAVAIL=return] files myhostname dns
```

Fuentes por orden: contenedores de systemd, systemd-resolved (`[!UNAVAIL=return]`: si está, su respuesta es definitiva), `/etc/hosts`, el nombre propio y el resolutor clásico de glibc. En un Debian sin resolved suele ser `hosts: files dns`. Con `strace` (*Sistemas operativos*, capítulo 2), recortado:

```bash
strace -f -e trace=openat,connect,sendto python3 -c \
  "import socket; socket.getaddrinfo('es.wikipedia.org', 443, type=socket.SOCK_STREAM)"
```

```text
openat(AT_FDCWD, "/etc/nsswitch.conf", O_RDONLY|O_CLOEXEC) = 3
openat(AT_FDCWD, "/etc/host.conf", O_RDONLY|O_CLOEXEC) = 3
openat(AT_FDCWD, "/etc/resolv.conf", O_RDONLY|O_CLOEXEC) = 3
connect(3, {sa_family=AF_UNIX, sun_path="/run/systemd/resolve/io.systemd.Resolve"}, 42) = 0
sendto(3, "{\"method\":\"io.systemd.Resolve.Re"..., 111, MSG_DONTWAIT|MSG_NOSIGNAL, NULL, 0) = 111
```

Ni un paquete DNS: glibc habla con resolved por un **socket Unix** (*Sistemas operativos*, capítulo 16), con JSON. Los programas que resuelven por su cuenta (`dig`, Node con `dns.resolve`) leen `/etc/resolv.conf`, que dice `nameserver 127.0.0.53`: el ***stub* de systemd-resolved**. Y resolved pregunta a lo que dio DHCP (capítulo 6): `resolvectl status` muestra `Current DNS Server: 192.168.0.1`, el router. `/etc/hosts` manda sobre lo demás:

```python
direcciones = {i[4][0] for i in socket.getaddrinfo("localhost", 80, type=socket.SOCK_STREAM)}
print("127.0.0.1" in direcciones)  # => True
```

Dos opciones de `/etc/resolv.conf` (`man 5 resolv.conf`) explican problemas reales: **`timeout`** (5 s por defecto) y **`attempts`** (2). Si el primer `nameserver` no contesta, glibc espera 5 s antes de probar el siguiente (capítulo 25). Y **`search`**: con `search empresa.local`, `db` se prueba como `db.empresa.local`.

En Docker, una red definida por el usuario (la de Compose) usa un DNS interno en **`127.0.0.11`** que conoce los nombres de los servicios. En la red por defecto no lo hay, y Docker copia el servidor de verdad (`127.0.0.53` no lleva a nada dentro del contenedor). `/etc/resolv.conf` de un contenedor de cada tipo:

```text
nameserver 127.0.0.11                  ← red creada con docker network create
# ExtServers: [host(127.0.0.53)]
nameserver 192.168.0.1                 ← red por defecto
# Based on host file: '/run/systemd/resolve/resolv.conf' (legacy)
```

Por eso `db` resuelve con Compose y no con `docker run` a secas (más en el capítulo 23).

## Seguridad: suplantación, DNSSEC, DoT y DoH

El DNS clásico no tiene autenticación. Una respuesta se acepta si viene de la IP y el puerto preguntados con el ID correcto. Un atacante que falsifica el origen tiene que **adivinar** esos valores antes de que llegue la respuesta legítima; si acierta, el resolutor cachea su respuesta falsa: **envenenamiento de caché**.

En 2008, Dan Kaminsky mostró que, preguntando por nombres inventados (`a1.banco.es`, `a2.banco.es`…), se fuerza al resolutor a preguntar sin parar y en cada intento se puede colar una referencia falsa: con 16 bits de ID, cuestión de segundos. El parche fue **aleatorizar también el puerto de origen** (RFC 5452):

```python
print(2**16)  # => 65536
print(2**16 * (60999 - 32768 + 1))  # => 1850212352
```

Con los puertos efímeros de Linux (capítulo 12), más de 1.800 millones de combinaciones. Las soluciones de fondo son criptográficas:

- **DNSSEC** firma las zonas (los **RRSIG** que he quitado de las salidas), con una cadena de confianza hasta la clave de la raíz, firmada desde 2010. Da **integridad**, no privacidad, si la zona está firmada y el resolutor valida; systemd-resolved aquí no valida (`DNSSEC=no/unsupported`).
- **DoT** (RFC 7858, puerto 853) y **DoH** (RFC 8484) cifran el tramo hasta el recursivo: ni la red local ni el proveedor ven tus consultas ni las cambian. Por eso usé `dig +tls`: en mi red el puerto 53 está interceptado, pero TLS no se deja interceptar sin que el cliente lo note (capítulo 22).

## Errores típicos: NXDOMAIN, SERVFAIL y la caché negativa

Lo primero es mirar el **RCODE**, que `dig` enseña como `status`.

**NXDOMAIN** (3): el nombre **no existe**, según el autoritativo. Lleva el SOA de la zona, que dice cuánto cachear el «no existe» (RFC 2308):

```bash
dig noexiste.wikipedia.org A
```

```text
;; ->>HEADER<<- opcode: QUERY, status: NXDOMAIN, id: 62216
;; flags: qr rd ra; QUERY: 1, ANSWER: 0, AUTHORITY: 1, ADDITIONAL: 1
;; AUTHORITY SECTION:
wikipedia.org.		900	IN	SOA	ns0.wikimedia.org. hostmaster.wikimedia.org. 2026112518 43200 7200 1209600 3600
```

Si creas un nombre justo después de que alguien preguntara por él, seguirá viendo NXDOMAIN un rato. Si el nombre existe pero no tiene ese tipo (pides AAAA y solo hay A), es **NODATA**: RCODE 0 con la respuesta vacía.

**SERVFAIL** (2): el resolutor **no ha podido** obtener respuesta (autoritativos caídos, delegación rota, firma inválida): un fallo del camino, no del nombre. Muchos añaden un **código extendido** (EDE, RFC 8914). `dnssec-failed.org` tiene la firma rota a propósito:

```bash
dig +tls @1.1.1.1 dnssec-failed.org A
```

```text
;; ->>HEADER<<- opcode: QUERY, status: SERVFAIL, id: 32274
; EDE: 9 (DNSKEY Missing): (no SEP matching the DS found for dnssec-failed.org.)
```

**REFUSED** (5): no quiere contestarte. Preparando este capítulo, el resolutor de mi red empezó a devolverlo solo para `example.com`, tras muchas pruebas: con toda probabilidad, un límite por nombre.

Para saber en qué tramo está el problema: `getent hosts nombre` resuelve **como tu programa** (nsswitch, `/etc/hosts`) y `dig` es un cliente DNS puro.

## Resumen

- El DNS es una base de datos jerárquica y distribuida (RFC 1034/1035): cada **zona** tiene sus servidores **autoritativos**, y la zona padre la **delega** con registros NS (y *glue*).
- Tu programa pregunta a un *stub*, este a un **recursivo**, que resuelve **iterativamente** (raíz → TLD → autoritativo) y cachea. Los 13 nombres raíz son más de 2.000 instancias por **anycast**.
- El DNS no se «propaga»: cada caché guarda la respuesta durante su **TTL**. Baja el TTL antes de migrar.
- Un mensaje: cabecera de 12 bytes y cuatro secciones; los nombres se **comprimen** con punteros de 14 bits (limita los saltos). Va por **UDP**; si no cabe, **TC** y se repite por **TCP**; **EDNS(0)** amplía el tamaño UDP.
- En Linux: `getaddrinfo` → `nsswitch.conf` → systemd-resolved → el servidor del DHCP; glibc espera 5 s por servidor. Docker usa `127.0.0.11` en sus redes.
- ID y puerto aleatorios dificultan la suplantación; **DNSSEC** firma; **DoT/DoH** cifran hasta el recursivo. NXDOMAIN: no existe; SERVFAIL: no he podido averiguarlo; REFUSED: no te contesto.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Has cambiado la IP de <code>api.ejemplo.es</code> hace una hora. Tu móvil ve la nueva y tu portátil, la vieja. ¿Qué pasa y qué harías la próxima vez?</summary>

Cada uno pregunta a un resolutor distinto (el móvil, al del operador; el portátil, al de casa), y cada uno guardó la respuesta vieja en un momento diferente: la sirve hasta que caduque su TTL (con 86.400 s, casi un día).

Compara `dig api.ejemplo.es` (el TTL que le queda a tu resolutor) con `dig @servidor-autoritativo api.ejemplo.es` (la verdad); `resolvectl flush-caches` limpia tu máquina, pero no las demás. La próxima vez: baja el TTL a 60–300 s **con al menos un TTL viejo de antelación**, cambia y vuelve a subirlo, y deja el servidor viejo vivo hasta que pase el TTL antiguo.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe <code>leer_mx(datos, pos)</code> que devuelva <code>(preferencia, servidor)</code> a partir de los datos de un registro MX, y pruébala con un mensaje en el que el nombre del servidor esté comprimido.</summary>

Son 2 bytes de preferencia y un nombre que puede llevar punteros, así que hace falta el mensaje entero:

```python
def leer_mx(datos, pos):
    preferencia = struct.unpack_from("!H", datos, pos)[0]
    return preferencia, leer_nombre(datos, pos + 2)[0]


cabecera = struct.pack("!6H", 7, 0x8180, 1, 1, 0, 0)
pregunta = codificar_nombre("ejemplo.es") + struct.pack("!HH", 15, 1)
rdata = struct.pack("!H", 10) + b"\x04mail\xc0\x0c"   # "mail" + puntero a "ejemplo.es"
registro = b"\xc0\x0c" + struct.pack("!HHIH", 15, 1, 3600, len(rdata)) + rdata
mensaje = cabecera + pregunta + registro
inicio = len(cabecera) + len(pregunta) + 12            # nombre (2) + cabecera del RR (10)
print(leer_mx(mensaje, inicio))  # => (10, 'mail.ejemplo.es')
```

El `c00c` de los datos apunta a la posición 12 del mensaje, la pregunta. Con `leer_nombre(rdata, 2)` apuntaría a la posición 12 de **rdata**, que no existe: es el error más común al escribir un parser de DNS.
</details>

<details class="ej" markdown="1">
<summary>3. Tu API en un contenedor tarda exactamente 5 s más en la primera petición a un servicio externo, y luego va bien un rato. ¿Qué sospechas y cómo lo confirmas?</summary>

Cinco segundos exactos es el `timeout` por defecto de glibc: el primer `nameserver` del `/etc/resolv.conf` del contenedor no contesta, glibc espera 5 s y prueba el siguiente. «Va bien un rato» porque la respuesta queda en una caché hasta que caduca el TTL.

Para confirmarlo: `cat /etc/resolv.conf` dentro del contenedor, `time getent hosts servicio.externo` (la misma ruta que tu programa) y `curl -w '%{time_namelookup}\n'` para separar la fase DNS (capítulo 25). Otra causa con el mismo síntoma: las consultas A y AAAA salen a la vez por el mismo puerto y un NAT pierde una respuesta (glibc tiene `options single-request` para eso). La solución: quitar el servidor muerto o arreglar la red del contenedor.
</details>
