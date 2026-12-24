# Internet a gran escala

El router de casa solo sabe «todo lo que no es local, al proveedor» (capítulo 7). ¿Y el proveedor, cómo sabe por dónde se llega a Wikipedia? Nadie tiene un mapa de internet. Hay decenas de miles de redes independientes que se cuentan unas a otras qué direcciones alcanzan, con un protocolo de finales de los ochenta y criterios sobre todo comerciales.

Verás qué es un **sistema autónomo**, cómo se interconectan, cómo funciona **BGP** y por qué no busca el camino más corto. Escribirás un simulador de BGP, reproducirás en él un secuestro de prefijos como el que dejó a YouTube sin servicio en 2008 y verás cómo lo frena RPKI. Terminarás con **anycast** y con la física de los cables submarinos, que pone a la latencia un suelo que ningún protocolo puede bajar.

## Una red de redes: los sistemas autónomos

Un **sistema autónomo** (AS) es una red bajo una única administración y con una política de enrutamiento propia hacia el exterior: un operador, una universidad, un proveedor de nube, Wikipedia. Cada uno tiene un número, el **ASN**, que asignan los registros regionales (RIPE NCC en Europa, ARIN en Norteamérica…). Eran de 16 bits y, al escasear, se ampliaron a 32 (RFC 6793). Como con las IP, hay ASN de documentación: del 64496 al 64511 y del 65536 al 65551 (RFC 5398).

Dentro de su AS, cada operador encamina como quiere (rutas estáticas, OSPF: capítulo 7). Entre AS se habla **BGP**, e internet es la unión de todos los AS que se anuncian rutas entre sí.

`mtr -z` muestra el AS de cada salto (salida real de la máquina del autor; el salto 2, de su proveedor, y los saltos 5 y 6, de la red de tránsito con la que conecta, están **anonimizados** con direcciones y un AS de documentación, y se ha quitado el nombre del equipo):

```bash
mtr -z -n -r -c 3 -w wikipedia.org
```

```text
                                  Loss%   Snt   Last   Avg  Best  Wrst StDev
  1. AS???         192.168.0.1     0.0%     3    0.5   0.4   0.4   0.5   0.0
  2. AS???         198.51.100.1    0.0%     3   15.1  13.5  12.5  15.1   1.3
  3. AS???         ???            100.0     3    0.0   0.0   0.0   0.0   0.0
  4. AS???         ???            100.0     3    0.0   0.0   0.0   0.0   0.0
  5. AS64500       203.0.113.53    0.0%     3   21.3  21.6  19.6  24.0   2.2
  6. AS64500       203.0.113.110    0.0%     3   21.9  22.5  21.2  24.5   1.7
  7. AS6453        80.231.137.28   0.0%     3   36.4  35.7  35.2  36.4   0.7
  8. AS6453        80.231.137.35   0.0%     3   39.2  36.2  34.0  39.2   2.7
  9. AS6453        195.219.85.1   33.3%     3   39.3  37.1  34.9  39.3   3.1
 10. AS???         ???            100.0     3    0.0   0.0   0.0   0.0   0.0
 11. AS???         ???            100.0     3    0.0   0.0   0.0   0.0   0.0
 12. AS14907       185.15.58.224   0.0%     3   46.9  45.2  43.8  46.9   1.6
```

Tras la red del proveedor, el paquete cruza dos grandes redes de tránsito (la anonimizada como AS64500 y AS6453) y entra en AS14907, la de la Fundación Wikimedia. `whois` no está instalado en esta máquina: `mtr -z` saca el AS con consultas DNS a un servicio público que traduce IP a ASN. El 33 % de pérdida del salto 9 no se arrastra al 12: como viste en el capítulo 7, muchos routers limitan las respuestas ICMP que generan.

## Tránsito, *peering* y puntos neutros

Dos AS se conectan con uno de dos tipos de acuerdo, y el tipo decide qué rutas se cuentan:

- **Tránsito** (cliente y proveedor): el cliente paga para llegar a **todo** internet. El proveedor anuncia las rutas del cliente al mundo y le pasa todas las que conoce. Tu proveedor doméstico es cliente de uno o varios proveedores de tránsito.
- ***Peering*** (pares): dos redes intercambian tráfico **entre sus propios clientes**, normalmente sin pagar. Cada una anuncia a la otra solo sus rutas y las de sus clientes: un par no te da tránsito gratis hacia el resto de internet.

En la cima hay unas pocas redes de «nivel 1» que llegan a todo internet solo con *peering* entre ellas.

El *peering* se hace sobre todo en los **puntos neutros** (IXP): edificios con grandes switches donde cientos de redes conectan un cable y abren sesiones BGP con quien quieran, en vez de tender un enlace con cada una. El mayor de Europa por tráfico es DE-CIX Frankfurt, que según sus notas de prensa superó por primera vez los 21 Tbit/s de pico en octubre de 2026. En Madrid están ESpanix, el punto neutro histórico de España, y DE-CIX Madrid.

## BGP: cómo se anuncian las rutas

**BGP** (versión 4, RFC 4271) es sencillo en su núcleo. Dos routers de AS vecinos abren una conexión **TCP al puerto 179** (la fiabilidad de BGP es la de TCP, capítulos 13 y 14) y se intercambian mensajes UPDATE que dicen: «puedes llegar a este **prefijo** a través de mí, por este **camino de AS**» (`AS_PATH`, del más reciente al origen, el dueño del prefijo), o «ya no puedes» (una **retirada**).

Al reenviar un anuncio, cada AS se **añade al principio del camino**; si recibe uno que ya contiene su número, lo descarta. Así BGP evita los bucles sin contar saltos: es un protocolo de **vector de caminos**.

Cada AS recibe un anuncio del mismo prefijo por cada vecino y elige **uno**, el único que instala y reenvía. Y el criterio **no** es la distancia: el proceso de decisión empieza por la **preferencia local**, que el operador asigna según su política, y solo si empata mira la longitud del camino. La política habitual es económica:

1. Rutas de **clientes** (te pagan) antes que de **pares** (gratis), y estas antes que de **proveedores** (pagas tú).
2. A igual preferencia, el camino de AS más corto.
3. Después, desempates (aquí, el vecino con ASN menor).

Al reenviar se aplica la regla de exportación: las rutas de clientes se anuncian a todos; las de pares y proveedores, **solo a clientes**. Son las condiciones de Gao y Rexford, que garantizan que BGP converja y que el tráfico nunca baje a un cliente para volver a subir a otro proveedor. Y fíjate: «camino de AS más corto» no es «camino más corto». Un AS puede ser un router o una red que cruza tres continentes; BGP no sabe nada de kilómetros.

## Un simulador de BGP

Este simulador implementa exactamente eso: relaciones de cliente, proveedor y par; anuncios que se propagan por una cola; elección por preferencia y longitud; la regla de exportación; y retiradas cuando la mejor ruta deja de poder exportarse. Cada AS guarda lo que le ha dicho cada vecino (`recibidas`) y la ruta elegida (`mejor`):

```python
import ipaddress
from collections import deque

PREFERENCIA = {"propia": 3, "cliente": 2, "par": 1, "proveedor": 0}

def validar(roas, prefijo, origen):
    """Validación de origen de RPKI (RFC 6811); se explica más adelante."""
    cubren = [(maximo, asn) for p, maximo, asn in roas if prefijo.subnet_of(p)]
    if not cubren:
        return "desconocida"
    if any(asn == origen and prefijo.prefixlen <= maximo for maximo, asn in cubren):
        return "válida"
    return "inválida"

class Internet:
    def __init__(self):
        self.vecinos = {}      # asn -> {vecino: qué es el vecino para mí}
        self.recibidas = {}    # asn -> {prefijo: {vecino: camino}}
        self.mejor = {}        # asn -> {prefijo: (vecino, camino)}
        self.con_rov = set()   # AS que descartan las rutas inválidas
        self.roas = []         # (prefijo, longitud máxima, AS de origen)

    def _alta(self, *asns):
        for asn in asns:
            for tabla in (self.vecinos, self.recibidas, self.mejor):
                tabla.setdefault(asn, {})

    def proveedor_de(self, proveedor, cliente):
        self._alta(proveedor, cliente)
        self.vecinos[cliente][proveedor] = "proveedor"
        self.vecinos[proveedor][cliente] = "cliente"

    def pares(self, a, b):
        self._alta(a, b)
        self.vecinos[a][b] = self.vecinos[b][a] = "par"

    def _clave(self, asn, vecino, camino):
        relacion = "propia" if vecino == asn else self.vecinos[asn][vecino]
        return (PREFERENCIA[relacion], -len(camino), -vecino)

    def anunciar(self, origen, prefijo):
        prefijo = ipaddress.ip_network(prefijo)
        cola = deque([(origen, origen, ())])        # (receptor, emisor, camino)
        while cola:
            asn, emisor, camino = cola.popleft()
            if camino is not None and asn in self.con_rov:
                if validar(self.roas, prefijo, camino[-1] if camino else asn) == "inválida":
                    camino = None
            tabla = self.recibidas[asn].setdefault(prefijo, {})
            if camino is None:
                tabla.pop(emisor, None)                 # retirada
            else:
                tabla[emisor] = camino
            antes = self.mejor[asn].get(prefijo)
            ahora = max(tabla.items(), key=lambda e: self._clave(asn, *e), default=None)
            if ahora == antes:
                continue                                # nada cambia: no se avisa a nadie
            if ahora is None:
                del self.mejor[asn][prefijo]
            else:
                self.mejor[asn][prefijo] = ahora
            for vecino, relacion in sorted(self.vecinos[asn].items()):
                if ahora is None:
                    cola.append((vecino, asn, None))
                    continue
                desde, elegido = ahora
                nuevo = (asn,) + elegido                # el AS se añade al principio
                de_cliente = desde == asn or self.vecinos[asn][desde] == "cliente"
                exportar = (de_cliente or relacion == "cliente") and vecino not in nuevo
                cola.append((vecino, asn, nuevo if exportar else None))

    def camino(self, asn, prefijo):
        ruta = self.mejor[asn].get(ipaddress.ip_network(prefijo))
        return None if ruta is None else ruta[1]

    def destino(self, asn, ip):
        """AS al que llega un paquete enviado desde asn (prefijo más largo, capítulo 7)."""
        ip = ipaddress.ip_address(ip)
        candidatos = [p for p in self.mejor[asn] if ip in p]
        if not candidatos:
            return None
        camino = self.mejor[asn][max(candidatos, key=lambda p: p.prefixlen)][1]
        return camino[-1] if camino else asn
```

La topología: dos redes de nivel 1 (64496 y 64497) que son pares; dos proveedores regionales (64500 y 64501) que se conectan en un punto neutro; tu empresa (64510), con dos proveedores, uno al final de una cadena larga; y el proveedor de un usuario (64511):

![Grafo de sistemas autónomos. Arriba, las dos redes de nivel 1, 64496 y 64497, unidas por una doble línea de pares. Debajo de 64496 cuelga, como cliente, el regional 64500; de 64497 cuelgan el regional 64501 y 64503. 64500 y 64501 también son pares, con otra doble línea. Bajo 64501 está 64511, el proveedor del usuario. Bajo 64503 baja una cadena: 64504 y, debajo, 64502. Abajo del todo, 64510, tu empresa, tiene dos proveedores: 64500 por la izquierda y 64502, al final de la cadena larga, por la derecha. La leyenda dice que la doble línea une pares y que, en las líneas sencillas, el proveedor está arriba y el cliente abajo.](figures/10-as-topology.svg "La topología del simulador")

```python
def montar():
    red = Internet()
    red.pares(64496, 64497)
    red.proveedor_de(64496, 64500)
    red.proveedor_de(64497, 64501)
    red.pares(64500, 64501)
    red.proveedor_de(64500, 64510)
    red.proveedor_de(64501, 64511)
    red.proveedor_de(64497, 64503)
    red.proveedor_de(64503, 64504)
    red.proveedor_de(64504, 64502)
    red.proveedor_de(64502, 64510)
    return red

red = montar()
red.anunciar(64510, "203.0.113.0/24")
print(red.camino(64511, "203.0.113.0/24"))  # => (64501, 64500, 64510)
print(red.camino(64497, "203.0.113.0/24"))  # => (64503, 64504, 64502, 64510)
print(sorted(red.recibidas[64497][ipaddress.ip_network("203.0.113.0/24")]))  # => [64496, 64503]
```

El usuario (64511) llega por su proveedor y el punto neutro. Lo interesante es 64497: puede ir por su par 64496 (`64496 64500 64510`, tres AS) o por su cliente 64503 (cuatro). Elige la **más larga**, porque viene de un cliente que le paga: política antes que distancia. Y la última línea enseña la regla de exportación: a 64497 solo le han anunciado el prefijo 64496 y 64503. Su cliente 64501 también lo conoce, por su par 64500, pero no se lo cuenta a su proveedor: un par no da tránsito.

## Cuando BGP falla: secuestros, fugas y retiradas

BGP nació entre redes que se fiaban unas de otras: un router acepta lo que le anuncia su vecino, y si un AS anuncia un prefijo que no es suyo, nada en el protocolo lo impide. Es un **secuestro de prefijo**, y los ha habido por error y a propósito.

El caso clásico es el de **YouTube, el 24 de febrero de 2008** (lo documentó el RIPE NCC con datos de su servicio RIS). Para bloquear YouTube en el país, Pakistan Telecom (AS17557) anunció en su red el prefijo `208.65.153.0/24`, parte del /22 de YouTube. El anuncio se escapó a su proveedor de tránsito, PCCW (AS3491), que no filtraba lo que le anunciaban sus clientes, y de ahí a todo internet. Un /24 es **más específico** que un /22, y por la regla del prefijo más largo (capítulo 7) casi todo el mundo envió a Pakistán el tráfico de YouTube durante unas dos horas.

En el simulador, un AS malicioso (65551), cliente de 64501, anuncia primero el mismo /24 y después dos /25:

```python
red.proveedor_de(64501, 65551)
red.anunciar(65551, "203.0.113.0/24")
quien = {asn: red.destino(asn, "203.0.113.10") for asn in sorted(red.mejor)}
print(sorted(asn for asn, origen in quien.items() if origen == 65551))  # => [64497, 64501, 64511, 65551]
red.anunciar(65551, "203.0.113.0/25")
red.anunciar(65551, "203.0.113.128/25")
print({red.destino(asn, "203.0.113.10") for asn in red.mejor})  # => {65551}
```

Con el mismo prefijo, el secuestro es parcial: 64501 prefiere la ruta de su cliente, y 64497 la del suyo, más corta que la cadena de cuatro. Con los /25, todo internet, **incluido el legítimo 64510**, envía al atacante el tráfico para `203.0.113.10`: el prefijo más largo gana a cualquier política. Por eso muchos operadores rechazan prefijos IPv4 más largos que /24.

Otros dos tipos de desastre:

- **Fugas de rutas** (RFC 7908): un AS reanuncia rutas violando la regla de exportación. El 24 de junio de 2019, un pequeño cliente de Verizon (AS701) recibió de su otro proveedor, DQE (AS33154), rutas más específicas generadas por un «optimizador» de BGP y se las pasó a Verizon, que las aceptó sin filtrar. Parte del tráfico hacia Cloudflare, Amazon y otros pasó durante horas por esa red pequeña, que no daba abasto (lo contó Cloudflare en su blog ese día).
- **Retiradas**: el 4 de octubre de 2021, Facebook desapareció de internet unas seis horas. Según su propio informe, una orden de mantenimiento desconectó su red troncal; sus servidores DNS, al no ver los centros de datos, **retiraron** sus anuncios BGP, como estaban programados para hacer, y Facebook, Instagram y WhatsApp dejaron de resolverse en todo el mundo.

## RPKI: firmar quién puede anunciar qué

El remedio que se está desplegando es la **RPKI** (RFC 6480): una infraestructura de certificados, con los RIR como raíz, en la que el titular de un bloque firma una **ROA** (*Route Origin Authorization*): «`203.0.113.0/24`, con longitud máxima /24, solo puede originarlo el AS 64510». Los routers aplican la **validación de origen** (ROV, RFC 6811) a cada anuncio: **válida** si alguna ROA lo cubre con ese origen y una longitud permitida; **inválida** si hay ROA que lo cubren pero ninguna encaja (y quien aplica ROV la descarta); **desconocida** si ninguna lo cubre (se acepta: aún hay muchas direcciones sin ROA). Es la función `validar`:

```python
roas = [(ipaddress.ip_network("203.0.113.0/24"), 24, 64510)]
print(validar(roas, ipaddress.ip_network("203.0.113.0/24"), 64510))  # => válida
print(validar(roas, ipaddress.ip_network("203.0.113.0/25"), 64510))  # => inválida
print(validar(roas, ipaddress.ip_network("198.51.100.0/24"), 65551))  # => desconocida
```

La longitud máxima protege también contra los prefijos más específicos. El ataque, otra vez, con la ROA publicada y ROV solo en el proveedor del atacante:

```python
red = montar()
red.roas = roas
red.con_rov = {64501}
red.proveedor_de(64501, 65551)
red.anunciar(64510, "203.0.113.0/24")
for prefijo in ["203.0.113.0/24", "203.0.113.0/25", "203.0.113.128/25"]:
    red.anunciar(65551, prefijo)
print({red.destino(asn, "203.0.113.10") for asn in red.mejor if asn != 65551})  # => {64510}
```

Basta con que filtre el AS junto al atacante: los anuncios inválidos mueren ahí. Los grandes tránsitos ya aplican ROV, y en 2026 en torno a dos tercios de las rutas IPv4 están cubiertas por alguna ROA (las cifras varían según quién mida: Hurricane Electric, IPinfo o el monitor del NIST).

La RPKI solo valida el **origen**: un anuncio con un camino falso que **termine** en el AS legítimo (`65551 64510`) la pasa. Para eso está **ASPA** (cada AS publica quiénes son sus proveedores, para detectar caminos imposibles), en sus primeras fases de despliegue, y BGPsec (RFC 8205), que firma el camino completo pero apenas se usa por su coste.

## Anycast: la misma IP en muchos sitios

Lo que en un secuestro es un ataque es una técnica legítima si lo hace el dueño: anunciar **el mismo prefijo desde muchos lugares**. Cada AS elige el anuncio que le resulta mejor, normalmente el más cercano en la topología, y cada usuario llega a la copia más próxima. Es **anycast**. Cloudflare anuncia `1.1.1.1` desde todos sus centros, y su página de diagnóstico dice cuál te contesta (salida real, solo las líneas sin datos personales):

```bash
curl -sS https://1.1.1.1/cdn-cgi/trace | grep -E '^(colo|http|tls)='
```

```text
colo=MAD
http=http/2
tls=TLSv1.3
```

Desde Madrid contesta Madrid; desde Tokio, Tokio. El DNS raíz funciona igual: hay **13 identidades** de servidores raíz (de `a.root-servers.net` a `m.`), gestionadas por **12 organizaciones**, pero según root-servers.org había **2.047 instancias** en funcionamiento el 2 de diciembre de 2026. El límite de 13 viene de lo que cabía en una respuesta UDP de DNS (capítulos 12 y 18), no del número de máquinas.

Anycast da latencia, resiliencia (si un sitio cae, retira su anuncio y su tráfico va al siguiente) y reparte los ataques de denegación de servicio; lo usan también las CDN (capítulo 24). Funciona con TCP porque las rutas son estables durante segundos o minutos; si cambiaran a mitad de conexión, los paquetes llegarían a otro sitio, que no la conoce y respondería con un RST (capítulo 13). Y «más cercano» es en términos de BGP, no de kilómetros.

## Cables submarinos y la velocidad de la luz

Entre continentes, internet va por **cables submarinos** de fibra: el mapa de TeleGeography de 2026 recoge 694 sistemas activos o en construcción, entre ellos MAREA, entre Sopelana (Bizkaia) y Virginia Beach. En la fibra la luz va a unos 200.000 km/s (capítulo 1), y la distancia en línea recta desde Madrid a varios centros de datos de Wikimedia da el **mínimo físico** de ida y vuelta:

```python
import math

def distancia_km(a, b):
    """Distancia sobre la superficie de la Tierra (fórmula del haversine)."""
    (la1, lo1), (la2, lo2) = [(math.radians(x), math.radians(y)) for x, y in (a, b)]
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(h))

MADRID = (40.42, -3.70)
CENTROS = {"Marsella": (43.30, 5.37), "Ámsterdam": (52.37, 4.90),
           "Ashburn": (39.04, -77.49), "Singapur": (1.35, 103.82)}
minimos = {nombre: round(2 * distancia_km(MADRID, c) / 200) for nombre, c in CENTROS.items()}
print(minimos)  # => {'Marsella': 8, 'Ámsterdam': 15, 'Ashburn': 61, 'Singapur': 114}
```

Y lo medido desde la máquina del autor con `ping -c 3` (media real, en milisegundos):

```text
centro (ciudad)          mínimo físico   medido
drmrs (Marsella)               8 ms       45 ms
esams (Ámsterdam)             15 ms       56 ms
eqiad (Ashburn, EE. UU.)      61 ms      117 ms
eqsin (Singapur)             114 ms      256 ms
```

Lo medido siempre está bastante por encima: los cables no van en línea recta, cada equipo añade algo y el camino lo decide BGP por política. Ese suelo físico es la razón de ser de las CDN: si cada viaje de ida y vuelta a Singapur cuesta 250 ms y una página necesita varios (DNS, TCP, TLS, HTTP: capítulo 1), la única forma de que vaya rápido es tener una copia cerca.

## Resumen

- Internet es una red de **sistemas autónomos**, cada uno con su ASN y su política. Entre AS se habla **BGP**.
- Los AS se conectan por **tránsito** (el cliente paga para llegar a todo) o ***peering*** (intercambio gratuito entre sus clientes), a menudo en **puntos neutros** como DE-CIX o ESpanix.
- BGP (RFC 4271, TCP 179) anuncia prefijos con su **camino de AS**; quien se ve en el camino descarta el anuncio, y así no hay bucles.
- La elección es **política antes que distancia**: clientes, luego pares, luego proveedores; solo después, el camino más corto. Lo aprendido de pares y proveedores solo se reanuncia a clientes.
- BGP se fía de lo que oye: secuestros (YouTube 2008, con un prefijo más específico), fugas (2019) y retiradas (Facebook 2021).
- **RPKI** firma qué AS puede originar cada prefijo y con qué longitud máxima; ROV (RFC 6811) descarta lo inválido. No protege de caminos falsificados (ASPA).
- **Anycast** anuncia la misma IP desde muchos sitios: DNS raíz (13 identidades, más de 2.000 instancias), 1.1.1.1, CDN.
- La luz en la fibra pone un **suelo** a la latencia (unos 10 ms de ida y vuelta por cada 1.000 km); los caminos reales quedan muy por encima.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué BGP no elige el camino más corto, y por qué eso no es un fallo del diseño?</summary>

Porque cada AS es una empresa con costes: mandar tráfico a un cliente le da dinero, a un par no le cuesta y a un proveedor le cuesta. La preferencia local, lo primero que mira BGP, refleja esos contratos, y la longitud del camino solo desempata. No es un fallo porque BGP no intenta optimizar la latencia, sino que redes independientes se conecten respetando sus acuerdos; las condiciones de Gao y Rexford garantizan además que converja. La baja latencia se consigue por otros medios: anycast, CDN o *peering* directo.
</details>

<details class="ej" markdown="1">
<summary>2. Repite el secuestro con la ROA publicada, pero con ROV solo en 64497. ¿Quién queda a salvo y quién no? ¿Por qué cae el propio 64510?</summary>

```python
red = montar()
red.roas = roas
red.con_rov = {64497}
red.proveedor_de(64501, 65551)
red.anunciar(64510, "203.0.113.0/24")
for prefijo in ["203.0.113.0/24", "203.0.113.0/25", "203.0.113.128/25"]:
    red.anunciar(65551, prefijo)
print(sorted(a for a in red.mejor if red.destino(a, "203.0.113.10") == 65551))  # => [64500, 64501, 64510, 64511, 65551]
```

64497 descarta los anuncios inválidos, y con él se salvan sus clientes 64503, 64504 y 64502, que solo reciben lo que 64497 elige. 64496 también, porque 64500 aprendió los /25 de su par 64501 y no se los reanuncia a su proveedor. Pero 64501 los acepta de su cliente, 64500 los recibe por el *peering* y se los pasa a **su** cliente 64510, que por la regla del prefijo más largo envía al atacante el tráfico dirigido a su propio prefijo. ROV protege a quien lo aplica y a quien depende solo de él; por eso lo eficaz es que filtre la red junto al atacante.
</details>

<details class="ej" markdown="1">
<summary>3. Un cliente en Australia dice que tu API, alojada en Madrid, tarda más de 2 segundos en la primera petición, aunque el servidor responde en 20 ms. ¿Qué pasa y qué harías?</summary>

Madrid–Sídney son unos 17.600 km: el mínimo físico de ida y vuelta ronda los 176 ms y lo real suele andar por 250–300 ms. La primera petición necesita varios viajes: DNS (si no está en caché, puede ser más de uno), el *handshake* de TCP, el de TLS 1.3, la petición HTTP y, si la respuesta es grande, varios más mientras crece la ventana de congestión (capítulo 15). Con 5–8 RTT de 280 ms ya tienes 1,5–2,2 segundos sin que el servidor haga nada lento.

Hay que ahorrar viajes o acercar el servidor: una CDN o un proxy en Australia que termine TCP y TLS cerca del usuario y mantenga conexiones abiertas hacia Madrid (capítulo 24); reutilizar conexiones (keep-alive, HTTP/2); HTTP/3 o la reanudación de TLS; o, si el negocio lo justifica, una réplica de la API en la región. Optimizar el código del servidor no ayuda: el tiempo no está ahí.
</details>
