# TCP: la fiabilidad

IP no promete nada: un paquete puede perderse en un router con la cola llena, llegar dos veces o adelantar a otro que salió antes (capítulo 7). Y aun así, cuando descargas un fichero de 1 GB por TCP, llega idéntico, byte a byte. ¿Cómo se construye algo fiable sobre algo que no lo es?

Con pocas piezas: confirmaciones acumulativas, retransmisión con un temporizador que se ajusta solo al RTT, retransmisión rápida y SACK, y una ventana deslizante que además impide ahogar al receptor. Verás también por qué dos optimizaciones causan los famosos 40 ms de espera (Nagle y el ACK retrasado), el *keepalive* y qué le pasa a una transferencia real cuando la red pierde paquetes. El control de congestión tiene su propio capítulo (15).

## Secuencia y ACK acumulativos

TCP numera **bytes** (capítulo 13), y el receptor responde con un **ACK acumulativo**: el siguiente byte que espera, que significa «tengo **todo** lo anterior». Eso ya resuelve el **desorden** (cada segmento va a su sitio y solo se entregan bytes contiguos), los **duplicados** (se descartan, pero se confirman, por si el ACK anterior se perdió) y la **pérdida de ACK** (el siguiente confirma lo mismo y más). Lo que no resuelve es la pérdida de datos: si falta un segmento, el ACK se atasca en él. Este receptor de juguete recibe segmentos de 100 bytes desordenados (el de la posición 200 se retrasa):

```python
class Receptor:
    def __init__(self):
        self.esperado = 0          # siguiente byte que falta
        self.fuera_de_orden = {}   # posición -> longitud

    def llega(self, seq, longitud):
        if seq + longitud <= self.esperado:
            return self.esperado                     # duplicado: se vuelve a confirmar
        self.fuera_de_orden[seq] = longitud
        while self.esperado in self.fuera_de_orden:  # avanzar por lo contiguo
            self.esperado += self.fuera_de_orden.pop(self.esperado)
        return self.esperado

r = Receptor()
acks = [r.llega(seq, 100) for seq in (0, 100, 300, 400, 500, 200, 100)]
print(acks)  # => [100, 200, 200, 200, 200, 600, 600]
```

Al llegar 300, 400 y 500, el receptor los guarda pero no avanza: repite `ack 200`, los **ACK duplicados**. Cuando llega el 200, el ACK salta a 600. El 100 repetido se confirma con el ACK actual. Mientras tanto, la aplicación no ha recibido nada desde el byte 200: es el **bloqueo de cabeza de línea** (*head-of-line blocking*) de TCP, que reaparecerá con HTTP/2 y QUIC (capítulo 20).

## Retransmisión por temporizador: el RTO

El emisor guarda cada segmento hasta que se confirma y arranca un **temporizador de retransmisión**: si vence sin ACK, reenvía. Lo difícil es **cuánto esperar**. Con poco, retransmites segmentos que solo iban lentos, cargando una red quizá ya saturada; con mucho, cada pérdida congela la conexión. Y el RTT va de 0,1 ms en localhost a cientos de milisegundos, y cambia con la carga.

El **RFC 6298** fija cómo calcular el **RTO** (*retransmission timeout*) a partir de muestras del RTT: una media móvil (**SRTT**) y una medida de cuánto varía (**RTTVAR**), y un RTO de la media más cuatro veces la variación:

```text
primera muestra R:   SRTT = R          RTTVAR = R / 2
siguientes R':       RTTVAR = 3/4 · RTTVAR + 1/4 · |SRTT − R'|
                     SRTT   = 7/8 · SRTT   + 1/8 · R'
siempre:             RTO = SRTT + max(G, 4 · RTTVAR)     (mínimo 1 s)
```

(`G` es la granularidad del reloj.) Implementado tal cual, con un mínimo configurable para ver la dinámica:

```python
class EstimadorRTO:
    def __init__(self, minimo=1.0, maximo=60.0, granularidad=0.001):
        self.srtt = self.rttvar = None
        self.rto = 1.0                       # antes de medir nada: 1 s
        self.minimo, self.maximo, self.g = minimo, maximo, granularidad

    def muestra(self, r):
        if self.srtt is None:
            self.srtt, self.rttvar = r, r / 2
        else:                                # RTTVAR se actualiza con el SRTT viejo
            self.rttvar = 0.75 * self.rttvar + 0.25 * abs(self.srtt - r)
            self.srtt = 0.875 * self.srtt + 0.125 * r
        rto = self.srtt + max(self.g, 4 * self.rttvar)
        self.rto = min(max(rto, self.minimo), self.maximo)

    def vencido(self):                       # tras un timeout, se dobla
        self.rto = min(self.rto * 2, self.maximo)

e = EstimadorRTO(minimo=0)
for r in (0.100, 0.104, 0.098, 0.101, 0.300, 0.102):
    e.muestra(r)
    print(f"{r * 1000:.0f} ms -> srtt {e.srtt * 1000:.1f}, rto {e.rto * 1000:.1f}")
```

```text
100 ms -> srtt 100.0, rto 300.0
104 ms -> srtt 100.5, rto 254.5
98 ms -> srtt 100.2, rto 218.2
101 ms -> srtt 100.3, rto 189.6
300 ms -> srtt 125.3, rto 391.9
102 ms -> srtt 122.3, rto 345.6
```

```python
print(round(e.rto * 1000, 1))  # => 345.6
e.vencido()
e.vencido()
print(round(e.rto * 1000, 1))  # => 1382.5
```

Con un RTT estable, la variación se encoge y el RTO se acerca al RTT. Una muestra rara (300 ms) dispara la variación y el RTO sube enseguida; luego baja despacio. Cada vez que el temporizador vence, el RTO se **dobla** (retroceso exponencial: si la red está colapsada, retransmitir cada vez más despacio es lo sensato). Y no se toman muestras de segmentos retransmitidos, porque no se sabe si el ACK responde al original o a la copia (algoritmo de Karn; las marcas de tiempo del RFC 7323 resuelven la ambigüedad).

Linux se aparta del RFC en el mínimo: **200 ms**, no 1 s (`TCP_RTO_MIN`; en mi máquina, `net.ipv4.tcp_rto_min_us` = 200.000), aplicado a la parte de la variación, así que el RTO ronda el RTT + 200 ms. `ss -ti` lo enseña por conexión; durante una transferencia con 50 ms de RTT en un namespace (al final del capítulo verás cómo):

```text
cubic wscale:10,10 rto:251 rtt:50.109/0.153 mss:1448 pmtu:1500 … cwnd:17 ssthresh:11
bytes_sent:1812896 bytes_retrans:13032 bytes_acked:1775249 … retrans:0/9 …
snd_wnd:243712 rcv_wnd:64512
```

(Recortado.) `rtt:50.109/0.153` es el SRTT y la variación; `rto:251`, el RTO resultante en milisegundos; `retrans:0/9`, segmentos retransmitidos ahora mismo / en total.

## Retransmisión rápida y SACK

Esperar al RTO es lento: con 50 ms de RTT, 250 ms parado por cada pérdida. Pero el emisor tiene una pista antes: los **ACK duplicados** significan que siguen llegando segmentos **detrás** de un hueco. La **retransmisión rápida** (*fast retransmit*, RFC 5681) reenvía el segmento que falta al recibir **3 ACK duplicados**, sin esperar al temporizador. No basta uno porque un ligero desorden en la red también los genera. Con los ACK del receptor de juguete, el emisor reenviaría el segmento 200 al ver el tercer `ack 200`.

Queda un problema: el ACK acumulativo solo dice dónde está el **primer** hueco. Si se perdieron varios segmentos de la misma ventana, el emisor tiene que descubrirlos de uno en uno, a un RTT por hueco. **SACK** (*selective acknowledgment*, RFC 2018) añade una opción al ACK con **bloques** de lo recibido más allá del hueco: «espero el 200, pero tengo del 300 al 600». Se negocia en el saludo (el `sackOK` del capítulo 13) y Linux lo activa por defecto (`net.ipv4.tcp_sack = 1`). Con SACK, la regla de los tres duplicados se convierte en «hay tres segmentos confirmados por SACK más allá del hueco» (RFC 6675), y Linux añade una detección basada en tiempo, **RACK** (RFC 8985; `net.ipv4.tcp_recovery = 1`).

Esta captura es de una transferencia en un namespace con 50 ms de RTT en la que una regla de `nftables` tira un solo segmento, el que empieza en el byte 28961. Recortada, con `>` para los datos y `<` para los ACK:

```text
0.100168 > seq 28961:30409, length 1448      (este se pierde)
0.100169 > seq 30409:31857, length 1448
   …
0.100176 > seq 41993:43441, length 1448
0.125172 < ack 28961
0.125189 < ack 28961, sack 1 {30409:43441}
0.150163 > seq 43441:44889, length 1448      (datos nuevos)
   …
0.150218 > seq 28961:30409, length 1448      (retransmisión)
0.175178 < ack 28961, sack 1 {30409:44889}
   …
0.175228 < ack 72401
```

El receptor dice «espero el 28961, pero tengo del 30409 al 43441». El emisor reenvía justo lo que falta 25 ms después del aviso, sin esperar al RTO de 250 ms, y sigue enviando datos nuevos. Cuando llega la retransmisión, el ACK salta a 72401. (Hay un solo ACK con SACK por ráfaga porque Linux agrupa los segmentos que llegan juntos.)

## La ventana deslizante y el control de flujo

Si el emisor esperase el ACK de cada segmento antes de enviar el siguiente (*stop-and-wait*), enviaría un segmento por RTT: con 1.448 bytes y 50 ms, 29 KB/s. Por eso TCP mantiene una **ventana**: puede tener en vuelo, sin confirmar, todos los bytes que quepan en ella. Cada ACK desliza la ventana hacia delante y deja enviar más:

![El flujo de bytes del emisor como una tira de casillas, dividida en cuatro zonas de izquierda a derecha: confirmados, enviados sin ACK, se pueden enviar y no aún. Tres flechas debajo marcan las fronteras: el último ACK (entre confirmados y enviados sin ACK), el siguiente byte que se enviará (entre enviados sin ACK y los que se pueden enviar) y ACK + ventana (el límite de lo que se puede enviar). Una llave encima de las dos zonas centrales es la ventana, que avanza hacia la derecha con cada ACK.](figures/14-sliding-window.svg "La ventana deslizante del emisor")

Para llenar el camino, la ventana tiene que cubrir el **producto ancho de banda × retardo** (BDP): con 100 Mbit/s y 100 ms de RTT, 1,25 MB en vuelo. El tamaño de la ventana lo limitan dos cosas: la **red** (la ventana de congestión, capítulo 15) y el **receptor**, que es el **control de flujo**.

Cada segmento lleva en el campo **ventana** cuántos bytes más puede aceptar el receptor: el espacio libre en su *buffer* de recepción. Si la aplicación no lee, el *buffer* se llena, la ventana anunciada baja a **cero**, y el emisor deja de enviar. Sus datos se acumulan en **su** *buffer* de envío, y cuando también se llena, `send` se bloquea (o, en un socket no bloqueante, falla con `EAGAIN`). La contrapresión viaja así desde la aplicación lenta hasta la que escribe, igual que en una tubería (*Sistemas operativos*, capítulo 16):

```python
import errno
import socket
import time

servidor = socket.create_server(("127.0.0.1", 0))
emisor = socket.create_connection(servidor.getsockname(), timeout=2)
receptor, _ = servidor.accept()

emisor.setblocking(False)
enviado = 0
try:
    while True:                                   # el receptor no lee nunca
        enviado += emisor.send(b"x" * 65536)
except BlockingIOError as e:
    print("lleno:", e.errno == errno.EAGAIN)  # => lleno: True
print(enviado > 65536)  # => True
print(f"{enviado / 1e6:.1f} MB")

leido = 0
receptor.settimeout(2)
while leido < min(enviado, 1_000_000):            # el receptor lee hasta 1 MB
    leido += len(receptor.recv(65536))
time.sleep(0.05)
print(emisor.send(b"y" * 1000) > 0)  # => True
for s in (emisor, receptor, servidor):
    s.close()
```

El emisor metió 2,6 MB en mi máquina (el *buffer* de recepción del otro lado más el suyo de envío, que Linux agranda solo) y se atascó. En cuanto el receptor lee, `send` vuelve a funcionar. Es lo que pasa cuando un cliente lento descarga una respuesta grande de tu servidor, y una razón para poner un proxy delante de uvicorn (capítulo 24). Con `tcpdump`, el receptor anuncia `win 0` y el emisor le envía **sondeos de ventana cero**, cada vez más espaciados, para saber cuándo se reabre:

```text
00:00:00.082856 8000 > 57372: Flags [.], ack 127106, win 0, length 0
00:00:00.297861 57372 > 8000: Flags [.], ack 1, win 64, length 0
00:00:00.297865 8000 > 57372: Flags [.], ack 127106, win 0, length 0
00:00:03.345860 57372 > 8000: Flags [.], ack 1, win 64, length 0
00:00:03.345863 8000 > 57372: Flags [.], ack 127106, win 0, length 0
```

(Recortada.) Sin sondeos, si se perdiera el ACK que reabre la ventana, los dos extremos se esperarían para siempre.

### La escala de ventana

El campo ventana tiene 16 bits: 65.535 bytes como mucho, que con 100 ms de RTT limitan cualquier conexión a ≈ 5 Mbit/s. La **escala de ventana** (RFC 7323) multiplica el campo por 2ⁿ (hasta n = 14, 1 GiB): es el `wscale 10` del capítulo 13. Linux ajusta solo el *buffer* de recepción de cada conexión (*autotuning*) entre los límites de `net.ipv4.tcp_rmem` (de 4 KiB a 32 MiB aquí); fijar `SO_RCVBUF` a mano desactiva ese ajuste.

## Nagle y el ACK retrasado: los 40 ms

Dos optimizaciones de los años 80, cada una razonable por separado:

- El **algoritmo de Nagle** (RFC 896, 1984) evita llenar la red de segmentos diminutos (una tecla de telnet por paquete, con 40 bytes de cabecera): **mientras haya datos sin confirmar, no envíes un segmento pequeño**; acumúlalo hasta que llegue el ACK.
- El **ACK retrasado** (RFC 1122; RFC 9293, sección 3.8.6.3) evita un ACK vacío por segmento: **espera un poco** por si puede ir con la respuesta. El RFC permite hasta 500 ms; Linux espera de 40 ms (`TCP_DELACK_MIN`) a 200 ms.

Juntas, en el patrón **escribir-escribir-leer**, se bloquean. El cliente envía la petición en dos `send` (cabecera y cuerpo). El primero sale; el segundo espera, por Nagle, al ACK del primero. El servidor, que necesita los dos para responder, no tiene nada que enviar y retrasa el ACK. Nadie se mueve hasta que vence ese temporizador: 40 ms por petición. Este programa lo mide:

```python
import threading

def servidor_eco(srv, n):
    conexion, _ = srv.accept()
    with conexion:
        for _ in range(n):
            datos = b""
            while len(datos) < 2000:
                trozo = conexion.recv(4096)
                if not trozo:                 # el cliente se fue
                    return
                datos += trozo
            conexion.sendall(b"ok")

def medir(nodelay, n=10):
    with socket.create_server(("127.0.0.1", 0)) as srv:
        hilo = threading.Thread(target=servidor_eco, args=(srv, n))
        hilo.start()
        with socket.create_connection(srv.getsockname(), timeout=5) as c:
            c.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, nodelay)
            inicio = time.perf_counter()
            for _ in range(n):
                c.sendall(b"c" * 1000)      # cabecera
                c.sendall(b"d" * 1000)      # cuerpo
                c.recv(10)
            total = time.perf_counter() - inicio
        hilo.join(timeout=5)
    return total / n * 1000

print(f"con Nagle: {medir(0):.1f} ms por petición")
print(f"con TCP_NODELAY: {medir(1):.2f} ms por petición")
```

```text
con Nagle: 37.2 ms por petición
con TCP_NODELAY: 0.02 ms por petición
```

En localhost, una petición de 20 µs tarda 37 ms de media (la primera va rápida: Linux empieza las conexiones con ACK inmediatos). La captura muestra el hueco:

```text
00:00:00.000008 42256 > 33637: Flags [P.], seq 2001:3001, ack 3, length 1000
00:00:00.040198 33637 > 42256: Flags [.], ack 3001, length 0
00:00:00.000005 42256 > 33637: Flags [P.], seq 3001:4001, ack 3, length 1000
```

(Con `-ttt`: tiempo desde la línea anterior.) El cliente envía la cabecera; 40 ms de silencio; el ACK retrasado del servidor; y solo entonces sale el cuerpo.

La solución es **`TCP_NODELAY`**, que desactiva Nagle. Lo activan `asyncio` en todas sus conexiones (y por tanto uvicorn), `http.client`, curl, nginx (`tcp_nodelay on`) y el paquete `net` de Go. A cambio, la aplicación no debe escribir en trozos diminutos: mejor juntar la petición y hacer un solo `send`. Por defecto está desactivado:

```python
with socket.socket() as s:
    antes = s.getsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY)
    s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    print(antes, s.getsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY))  # => 0 1
```

## *Keepalive*: ¿sigue ahí el otro?

Una conexión TCP inactiva no envía **nada**. Si el otro extremo desaparece de golpe (corte de luz, una VM destruida) sin FIN ni RST, tu lado no se entera: la conexión sigue `ESTABLISHED`, y en un *pool* espera a fallar cuando alguien la use. Además, los NAT y cortafuegos olvidan las conexiones inactivas (capítulo 8). El ***keepalive*** de TCP (`SO_KEEPALIVE`, RFC 1122, sección 4.2.3.6) envía, tras un rato de inactividad, sondeos vacíos que obligan al otro a responder; si no responde, el kernel cierra con `ETIMEDOUT`. Se activa por socket (`man 7 tcp`):

```python
with socket.socket() as s:
    s.setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)
    s.setsockopt(socket.IPPROTO_TCP, socket.TCP_KEEPIDLE, 60)   # inactividad antes del 1.er sondeo
    s.setsockopt(socket.IPPROTO_TCP, socket.TCP_KEEPINTVL, 10)  # entre sondeos
    s.setsockopt(socket.IPPROTO_TCP, socket.TCP_KEEPCNT, 5)     # sondeos sin respuesta
    valores = [s.getsockopt(socket.IPPROTO_TCP, o) for o in
               (socket.TCP_KEEPIDLE, socket.TCP_KEEPINTVL, socket.TCP_KEEPCNT)]
    print(valores)  # => [60, 10, 5]
```

Así, un extremo muerto se detecta en 60 + 5 × 10 = 110 s. Sin ajustarlos, Linux usa 7.200 s (¡dos horas!) de inactividad, 75 s entre sondeos y 9 sondeos (`net.ipv4.tcp_keepalive_time`, `_intvl`, `_probes`). Cambia entre distribuciones: Arch Linux, en mi máquina, pone 120 s (`/usr/lib/sysctl.d/10-arch.conf`), y un namespace de red nuevo vuelve a los 7.200 del kernel. Dos horas superan lo que un NAT o un balanceador en la nube guarda una conexión inactiva, así que los *pools* fijan valores propios (`keepalives_idle` en libpq, por ejemplo). El *keepalive* solo prueba que el **kernel** del otro lado responde; por eso WebSocket y HTTP/2 tienen sus propios *ping* (*FastAPI por dentro*, capítulo 21). Y con datos sin confirmar manda otro límite: `tcp_retries2` (unos 15 minutos) o `TCP_USER_TIMEOUT` por socket.

## Pérdidas de verdad: una transferencia con `netem`

Para ver todo esto en el rendimiento, transfiero 10 MiB por TCP en un namespace de red (como en el capítulo 12: `unshare -rn` te hace root de una red vacía; *Sistemas operativos*, capítulo 23), con `lo` a MTU 1.500 y sin segmentación por hardware (cada paquete, un segmento real), 25 ms de retardo en cada sentido con `tc netem` (RTT de 50 ms) y una regla de `nftables` que tira al azar una fracción de los segmentos que llegan. (`netem` también pierde paquetes con `loss`, pero aplicado en la máquina que envía me dio resultados poco fiables.)

```bash
unshare -rn sh -c '
  ip link set lo up mtu 1500
  ethtool -K lo tso off gso off
  tc qdisc add dev lo root netem limit 10000 delay 25ms
  nft add table inet f
  nft add chain inet f entrada "{ type filter hook input priority 0; }"
  nft add rule inet f entrada tcp dport 8000 numgen random mod 1000 lt 5 counter drop
  python3 transfer.py'
```

Con distintos porcentajes de pérdida (control de congestión `cubic`, el de Linux por defecto):

```text
pérdida    tiempo    caudal          retransmitidos
0          0,51 s    166,3 Mbit/s     0
0,1 %      0,69 s    122,2 Mbit/s     5
0,1 %      2,11 s     39,8 Mbit/s     6
0,5 %     18,67 s      4,5 Mbit/s    32
0,5 %     20,42 s      4,1 Mbit/s    42
1 %       15,32 s      5,5 Mbit/s    71
```

(Cada fila es una ejecución; las pérdidas son aleatorias y el resultado varía mucho.) Sin pérdidas, medio segundo: unos 10 RTT mientras la ventana crece. Con un **0,5 %** (1 segmento de cada 200), el caudal cae a **la treintava parte** o menos, aunque solo se retransmitió un 0,5 % de los datos. El problema no son los datos: cada pérdida hace que el **control de congestión** reduzca la ventana (capítulo 15). En el `ss -ti` de antes, de esta misma prueba, se veía `cwnd:17` (17 segmentos en vuelo) mientras el receptor ofrecía `snd_wnd:243712`: no limitaba el receptor, sino la red. La fórmula de Mathis y otros (1997) lo resume: el caudal de TCP Reno es proporcional a MSS / (RTT · √p), con p la tasa de pérdida; para el 0,5 % y 50 ms da unos 4 Mbit/s, lo que medí. Consecuencias: un Wi-Fi con interferencias o un enlace móvil son mucho peores de lo que sugiere su porcentaje de pérdidas; el mismo porcentaje duele más cuanto mayor es el RTT; y las retransmisiones se miden (`retrans` en `ss -ti`, `TcpRetransSegs` en `nstat`) antes de culpar al ancho de banda.

## Resumen

- **Secuencia** de bytes y **ACK acumulativos**: ordenan, descartan duplicados y toleran ACK perdidos. Un hueco bloquea la entrega de lo que viene detrás.
- Lo no confirmado se **retransmite** al vencer el **RTO** (SRTT + 4·RTTVAR, RFC 6298), que se dobla tras cada vencimiento. Linux usa un mínimo de 200 ms.
- **Retransmisión rápida** con 3 ACK duplicados; **SACK** dice qué bloques llegaron.
- La **ventana deslizante** debe cubrir ancho de banda × RTT. El **control de flujo** la limita al espacio libre del receptor: con ventana 0, el emisor sondea y `send` acaba bloqueándose. La **escala de ventana** supera los 64 KiB.
- **Nagle + ACK retrasado** = 40 ms en el patrón escribir-escribir-leer. **`TCP_NODELAY`** lo evita.
- El ***keepalive*** detecta extremos muertos; por defecto, tras 2 horas en Linux (tu distribución puede cambiarlo).
- Un 0,5 % de pérdida con 50 ms de RTT divide el caudal por treinta: por el control de congestión, no por los datos retransmitidos.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Si el ACK es acumulativo, ¿por qué un receptor no puede simplemente confirmar cada segmento que le llega, aunque esté fuera de orden? ¿Qué problema tendría el emisor?</summary>

Porque el ACK no identifica segmentos, sino una **posición** del flujo: «tengo todo hasta aquí». Confirmar el final de un segmento fuera de orden diría que también tiene los bytes del hueco; el emisor los borraría de su *buffer*, nunca los retransmitiría y el flujo quedaría corrupto. Para informar de lo que hay más allá del hueco está **SACK**, que es solo una pista: el RFC 2018 permite al receptor descartar datos ya informados por SACK, así que el emisor no los borra hasta que el ACK acumulativo los cubre.
</details>

<details class="ej" markdown="1">
<summary>2. Con el <code>EstimadorRTO</code> del capítulo (con mínimo 0), alimenta 20 muestras de 100 ms y luego una de 400 ms. ¿Cuánto vale el RTO antes y después de la muestra lenta? ¿Qué habría pasado si el RTO fuera simplemente el último RTT medido?</summary>

```python
e = EstimadorRTO(minimo=0)
for _ in range(20):
    e.muestra(0.100)
antes = e.rto
e.muestra(0.400)
print(round(antes * 1000, 1), round(e.rto * 1000, 1))  # => 101.0 438.1
```

Con 20 muestras iguales, RTTVAR se encoge casi a cero (se multiplica por 3/4 cada vez) y el RTO baja a 101 ms. Si entonces un segmento tarda 400 ms (una cola que se llena, un Wi-Fi que reintenta), el temporizador vence antes y el emisor retransmite un segmento que no se había perdido. Tras esa muestra, RTTVAR salta (suma un cuarto de 300 ms) y el RTO sube a 438 ms. Con el último RTT como RTO, **cualquier** variación al alza provocaría retransmisiones falsas; el margen de cuatro veces la variación crece cuando la red es irregular. Y el mínimo de 200 ms de Linux evita que, en redes muy estables, un retraso puntual (un ACK retrasado de 40 ms) dispare retransmisiones inútiles.
</details>

<details class="ej" markdown="1">
<summary>3. Tu API en FastAPI tarda 2 ms en responder en el servidor, pero un cliente interno escrito con sockets a mano ve unos 40 ms por petición, y solo cuando reutiliza la conexión. ¿Qué sospechas y cómo lo confirmas?</summary>

Encaja con **Nagle + ACK retrasado**: el cliente escribe cada petición en varios `send` (cabeceras y cuerpo) sin `TCP_NODELAY`. En una conexión nueva va rápido porque Linux empieza con ACK inmediatos; al reutilizarla, el servidor ya retrasa sus ACK. uvicorn no tiene la culpa: su `TCP_NODELAY` solo afecta a lo que **envía** el servidor, y aquí quien retiene datos es el cliente.

Para confirmarlo, `strace -e trace=sendto,write` en el cliente (dos escrituras por petición) y una captura con `tcpdump -ttt`: el segundo trozo sale 40 ms después del primero, justo tras un ACK vacío del servidor. Solución: `TCP_NODELAY` en el cliente y, mejor, la petición entera en un solo `sendall`. `http.client`, por ejemplo, ya hace las dos cosas.
</details>
