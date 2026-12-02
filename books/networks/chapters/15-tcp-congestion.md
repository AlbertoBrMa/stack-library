# TCP: el control de congestión

En el capítulo 14 viste cómo TCP entrega los datos enteros y en orden, y cómo el receptor frena al emisor con su ventana. Falta una pieza: nadie le ha preguntado a **la red** cuánto aguanta. Entre tu portátil y el servidor hay routers con colas finitas y enlaces compartidos con miles de conexiones. Si cada emisor mandara tan rápido como le deja su receptor, las colas se desbordarían y la red se dedicaría a retransmitir.

Este capítulo explica cómo TCP **adivina** la capacidad de un camino que no ve: la **ventana de congestión**, el *slow start*, AIMD, y los algoritmos de hoy (CUBIC, BBR). Con eso entenderás por qué la primera petición a un servidor lejano es lenta aunque tengas fibra, por qué un 1 % de pérdida parece una red rota y por qué una descarga dispara el *ping* de toda la casa.

## El colapso de 1986

En octubre de 1986, el caudal entre el laboratorio LBL y la Universidad de California en Berkeley, a unos 400 metros y tres saltos, cayó de **32 kbit/s a 40 bit/s**. No se había roto nada. Lo cuentan Van Jacobson y Michael Karels en «Congestion Avoidance and Control» (SIGCOMM 1988), el artículo del que sale casi todo este capítulo.

John Nagle había descrito el mecanismo en el RFC 896 (1984), el **colapso por congestión**: un router recibe más de lo que puede reenviar y tira paquetes; los emisores no reciben ACK y **retransmiten**; las retransmisiones son más tráfico sobre la misma cola llena, y muchas repiten paquetes que no se habían perdido, solo esperaban. Al final la red transporta casi solo duplicados.

El control de flujo protege al **receptor**, no a los routers. Faltaba que cada emisor **dedujera** la capacidad de la red por los ACK que llegan y los que no, y que ante una pérdida **frenara**. Esa regla, **una pérdida es una señal de congestión**, sigue en la base del RFC 5681, el control de congestión estándar de TCP.

## La ventana de congestión

El emisor mantiene una segunda ventana que no viaja en ninguna cabecera: la **ventana de congestión** (`cwnd`), su estimación de cuántos bytes pueden estar «en vuelo» (enviados y sin confirmar) sin saturar la red. Lo que puede tener sin confirmar es:

```text
ventana efectiva = min(cwnd, ventana anunciada por el receptor)
caudal ≈ ventana efectiva / RTT
```

La ventana anunciada (`rwnd`, capítulo 14) dice cuánto cabe en el receptor; `cwnd`, cuánto cabe en la red. Para llenar un enlace hace falta una ventana del tamaño del **producto ancho de banda por retardo** (BDP): lo que «cabe en el tubo». Linux cuenta `cwnd` en **segmentos** de tamaño MSS (1.448 bytes de datos en un camino Ethernet con la opción de marcas de tiempo, capítulo 13):

```python
import math

MSS = 1448

def bdp(mbit_s, rtt_ms):
    """Bytes que caben 'en vuelo' en un camino."""
    return mbit_s * 1_000_000 / 8 * rtt_ms / 1000

print(bdp(100, 100))  # => 1250000.0
print(math.ceil(bdp(100, 100) / MSS))  # => 864
print(round(64 * 1024 / 0.100 * 8 / 1e6, 2))  # => 5.24
```

Para aprovechar 100 Mbit/s hasta un servidor a 100 ms de RTT hacen falta 1,25 MB en vuelo, 864 segmentos. La última línea es el caso contrario: con la ventana máxima de 64 KiB que permite la cabecera sin *window scaling* (capítulo 14), no pasas de 5,24 Mbit/s a 100 ms, tengas la fibra que tengas.

El emisor **no conoce** ni el ancho de banda del camino ni lo que usan los demás. Tiene que encontrar `cwnd` tanteando, y seguir tanteando, porque los demás llegan y se van.

## *Slow start*: arrancar sin saber nada

Mandar de golpe la ventana del receptor podría desbordar el primer router lento; sumar un segmento por RTT tardaría siglos en llegar a 864. Jacobson propuso el ***slow start***, que de lento no tiene nada:

- `cwnd` empieza en la **ventana inicial** (IW).
- Por cada ACK que confirma datos nuevos, `cwnd` crece un segmento.

En un RTT salen `cwnd` segmentos y vuelven `cwnd` ACK: la ventana se **duplica** cada RTT. Sigue así hasta perder algo o hasta el umbral `ssthresh`, donde pasa a crecer despacio. En Linux, `ssthresh` empieza siendo «infinito»: lo fija la primera pérdida.

La ventana inicial ha crecido con los años: un segmento en los ochenta, unos 4 KB con el RFC 3390 (2002) y **10 segmentos** con el RFC 6928 (2013), tras medir en Google que la mayoría de respuestas web cabían ahí. Es lo que verás en `ss` en una conexión recién abierta: `cwnd:10`.

## Por qué la primera petición es lenta

Con *slow start* se puede contar cuántos RTT tarda una respuesta en una conexión nueva, si no se pierde nada:

```python
def rondas(total_bytes, iw=10, mss=MSS):
    """RTT que tarda una respuesta en slow start, y la ventana de cada uno."""
    segmentos = math.ceil(total_bytes / mss)
    cwnd, enviados, ventanas = iw, 0, []
    while enviados < segmentos:
        ventanas.append(cwnd)
        enviados += cwnd
        cwnd *= 2
    return len(ventanas), ventanas

print(rondas(14_000))  # => (1, [10])
print(rondas(15_000))  # => (2, [10, 20])
print(rondas(1_000_000))  # => (7, [10, 20, 40, 80, 160, 320, 640])
```

14 KB llegan en un RTT; 15 KB, en dos (de ahí el consejo de que lo imprescindible de una página quepa en ~14 KB). Y **1 MB necesita 7 RTT**, más el del *handshake* de TCP y, con HTTPS, otro de TLS (capítulo 22). A 100 ms de RTT es casi un segundo, aunque tengas 1 Gbit/s: manda la **latencia**.

Lo he medido. Sin root no puedo tocar la red del anfitrión, pero en un namespace de red propio (`unshare -rn`, *Sistemas operativos* 23) soy root de una red vacía y puedo añadir a `lo` 50 ms de retardo con `netem` (100 ms de RTT), con MTU 1.500 como Ethernet. `primera.py` pide por una conexión tres veces 1 MB, y antes de la tercera espera dos segundos:

```bash
for v in 1 0; do
  echo "-- tcp_slow_start_after_idle=$v"
  unshare -rn sh -c "ip link set lo mtu 1500 up
    sysctl -qw net.ipv4.tcp_slow_start_after_idle=$v
    tc qdisc add dev lo root netem delay 50ms limit 10000
    python3 primera.py"
done
```

```text
-- tcp_slow_start_after_idle=1
connect:               102 ms
petición 1 (1 MB):    701 ms
petición 2 (1 MB):    201 ms
(2 s sin tráfico)
petición 3 (1 MB):    600 ms
-- tcp_slow_start_after_idle=0
connect:               102 ms
petición 1 (1 MB):    701 ms
petición 2 (1 MB):    101 ms
(2 s sin tráfico)
petición 3 (1 MB):    101 ms
```

La primera petición tarda **7 RTT**, lo que predijo `rondas`. La segunda, uno o dos: la ventana ya ha crecido. La tercera enseña un detalle de Linux: con `tcp_slow_start_after_idle = 1` (por defecto, y en mi máquina), una conexión que pasa más de un RTO sin enviar **vuelve a la ventana inicial**, porque lo que sabía de la red puede haber caducado (RFC 5681, sección 4.1; `ip-sysctl`). Con 0, la conserva.

De ahí que **reutilizar conexiones** (capítulo 16) ahorre también *slow start*, y que un CDN (capítulo 24), al acercar el servidor, abarate cada ronda.

## Evitación de congestión: AIMD

Pasado `ssthresh`, el emisor está cerca del límite y entra en **evitación de congestión**: `cwnd` crece **un segmento por RTT**, y al detectar una pérdida se **divide entre dos**. Es **AIMD** (*additive increase, multiplicative decrease*).

¿Por qué así? Chiu y Jain demostraron en 1989 que es la combinación que lleva a varios emisores a un **reparto justo** sin comunicarse. Al sumar todos lo mismo, la diferencia entre dos flujos no cambia; al dividir todos entre dos, se reduce a la mitad. Dos flujos que comparten un enlace de 100 segmentos y pierden a la vez al saturarlo:

```python
def aimd(a, b, capacidad=100, rondas=200):
    for _ in range(rondas):
        if a + b > capacidad:          # cola llena: los dos ven pérdida
            a, b = a // 2, b // 2
        else:
            a, b = a + 1, b + 1
    return a, b

print(aimd(80, 2, rondas=40))  # => (38, 18)
print(aimd(80, 2))  # => (28, 28)
```

Empiezan 80 frente a 2; tras 40 rondas la diferencia es 20, y tras 200, cero.

## Pérdidas: *fast retransmit* frente a timeout

TCP detecta las pérdidas de dos maneras (capítulo 14), y el RFC 5681 reacciona distinto:

- **Tres ACK duplicados**: llegan segmentos posteriores al perdido, así que la red sigue entregando; es congestión leve. El emisor reenvía el segmento (*fast retransmit*), pone `ssthresh = cwnd / 2` y sigue con `cwnd = ssthresh` (*fast recovery*; su versión mejorada, NewReno, en el RFC 6582).
- **Vence el RTO**: no llega nada, quizá ni los ACK. Es grave. `ssthresh = cwnd / 2` y **`cwnd = 1`**: vuelta al *slow start*.

Esta combinación se conoce como **Reno**, por la versión de BSD de 1990. Una simulación por rondas de un RTT, con un enlace donde caben 60 segmentos (si `cwnd` pasa de ahí, se pierde algo) y un timeout forzado en la ronda 30:

```python
def reno(rondas, capacidad, iw=10, timeouts=(), beta=0.5):
    cwnd, ssthresh, traza = iw, math.inf, []
    for r in range(rondas):
        traza.append(cwnd)
        if r in timeouts:                     # RTO: de vuelta a 1
            ssthresh, cwnd = max(cwnd // 2, 2), 1
        elif cwnd > capacidad:                # 3 ACK duplicados: a la mitad
            ssthresh = max(int(cwnd * beta), 2)
            cwnd = ssthresh
        elif cwnd < ssthresh:                 # slow start
            cwnd = min(cwnd * 2, ssthresh)
        else:                                 # evitación de congestión
            cwnd += 1
    return traza

traza = reno(40, capacidad=60, timeouts={30})
print(traza[:7])  # => [10, 20, 40, 80, 40, 41, 42]
print(traza[24:28])  # => [60, 61, 30, 31]
print(traza[30:40])  # => [34, 1, 2, 4, 8, 16, 17, 18, 19, 20]

estable = reno(400, capacidad=60)[100:]
print(round(sum(estable) / len(estable) / 60, 2))  # => 0.76
```

Es el **diente de sierra** de cualquier gráfica de TCP: rampa, caída a la mitad, rampa. Tras el timeout, la ventana cae a 1 y repite el *slow start* hasta el nuevo `ssthresh` (17). La última línea es la ocupación media del enlace en régimen estable: 76 %, cerca del 75 % teórico (la ventana oscila entre W/2 y W). En una red real, la cola del router rellena parte de esos valles.

De este modelo sale una fórmula muy citada (Mathis y otros, 1997): con pérdida aleatoria de probabilidad `p`, el caudal de Reno es del orden de `MSS / RTT × 1,22 / √p`. **No depende del ancho de banda del enlace**, sino del RTT y de la pérdida:

```python
def mathis_mbit(rtt_ms, perdida, mss=MSS):
    return mss * 8 / (rtt_ms / 1000) * 1.22 / math.sqrt(perdida) / 1e6

print(round(mathis_mbit(50, 0.01), 1))  # => 2.8
```

Un 1 % de pérdida a 50 ms deja una conexión en unos 3 Mbit/s aunque el enlace sea de un gigabit: por eso una Wi-Fi con interferencias parece mucho peor de lo que «pierde».

## CUBIC: el de Linux

Reno sufre con BDP grandes: con 864 segmentos, tras una pérdida baja a 432 y recupera **uno por RTT**, más de 40 segundos a 100 ms. **CUBIC** (Ha, Rhee y Xu, 2008; RFC 9438, de 2023) es el algoritmo por defecto de Linux desde la 2.6.19 (2006) y el de Windows desde 2017. Tras una pérdida, la ventana crece en función del **tiempo**, con una cúbica centrada en `Wmax`, la ventana a la que se perdió:

```text
W(t) = C·(t − K)³ + Wmax        K = ∛(Wmax·(1 − β) / C)
```

con `β = 0,7` (tras una pérdida baja al 70 %, no al 50 %) y `C = 0,4`:

```python
def cubic(t, wmax, c=0.4, beta=0.7):
    k = (wmax * (1 - beta) / c) ** (1 / 3)
    return c * (t - k) ** 3 + wmax

print(round((864 * 0.3 / 0.4) ** (1 / 3), 1))  # => 8.7
print([round(cubic(t, 864)) for t in (0, 2, 4, 6, 8, 10, 12, 14)])  # => [605, 746, 824, 857, 864, 865, 879, 925]
```

Arranca en el 70 % de `Wmax`, **sube deprisa**, se **aplana** cerca de `Wmax` (entre los segundos 6 y 10 apenas se mueve: ahí perdió la última vez) y, si no pierde, **acelera** para buscar capacidad nueva. Como depende del tiempo y no de las rondas, dos flujos con RTT distintos crecen igual; Reno favorece al de RTT corto.

CUBIC tiene además una **región amistosa con Reno**: con BDP pequeños calcula la ventana que tendría Reno y usa la mayor. Y Linux le añade **HyStart**, que sale del *slow start* sin esperar a perder si nota que el RTT sube (una cola llenándose). En mi máquina:

```bash
grep . /sys/module/tcp_cubic/parameters/{beta,hystart}
sysctl net.ipv4.tcp_congestion_control net.ipv4.tcp_available_congestion_control
```

```text
/sys/module/tcp_cubic/parameters/beta:717
/sys/module/tcp_cubic/parameters/hystart:1
net.ipv4.tcp_congestion_control = cubic
net.ipv4.tcp_available_congestion_control = reno cubic
```

`beta` va en partes de 1.024: 717/1.024 ≈ 0,7. Cada socket puede elegir sin privilegios uno de los permitidos (`tcp_allowed_congestion_control`) con `setsockopt(IPPROTO_TCP, TCP_CONGESTION, b"reno")` (`man 7 tcp`).

## Medir Reno y CUBIC con pérdida

Con ese `setsockopt`, `durante.py` mide cuánto llega en 8 segundos con cada algoritmo, con 50 ms de RTT, 100 Mbit/s y pérdida aleatoria en los dos sentidos. `tcp_no_metrics_save = 1` evita que Linux recuerde el `ssthresh` entre conexiones. Cada caso, dos veces (mis pruebas con un 0,1 % dieron resultados intermedios, igual de dispersos):

```bash
for loss in 0% 1%; do
  echo "-- pérdida $loss"
  unshare -rn sh -c "ip link set lo mtu 1500 up
    sysctl -qw net.ipv4.tcp_no_metrics_save=1
    tc qdisc add dev lo root netem delay 25ms loss $loss rate 100mbit limit 10000
    for a in reno cubic reno cubic; do python3 durante.py \$a 8; done"
done
```

```text
-- pérdida 0%
reno    89.7 MB en  8.0 s ->  89.7 Mbit/s
cubic   79.7 MB en  8.0 s ->  79.7 Mbit/s
reno    89.7 MB en  8.0 s ->  89.7 Mbit/s
cubic   80.7 MB en  8.0 s ->  80.7 Mbit/s
-- pérdida 1%
reno     9.5 MB en  8.0 s ->   9.5 Mbit/s
cubic    2.8 MB en  8.0 s ->   2.8 Mbit/s
reno     4.7 MB en  8.0 s ->   4.7 Mbit/s
cubic    5.2 MB en  8.0 s ->   5.2 Mbit/s
```

Tres lecciones, y ninguna es «CUBIC es mejor»:

1. **Con un 1 % de pérdida la conexión se hunde** a unos pocos Mbit/s, del orden de lo que predice Mathis.
2. **Dos ejecuciones iguales dan resultados muy distintos** (9,5 frente a 4,7 Mbit/s): depende de cuándo caen las pérdidas, sobre todo si caen en el *slow start*. Una medida de red sin repetir dice poco.
3. **Con este BDP (unos 430 segmentos), CUBIC no gana a Reno**: está en su región amistosa con Reno, y sin pérdidas HyStart lo saca pronto del *slow start* (probablemente porque la cola de `netem` hace subir el RTT). Su ventaja aparece con BDP mucho mayores y pérdidas raras.

## Mirar la congestión con `ss -ti`

`ss -i` enseña lo que el kernel sabe de cada conexión (`man 8 ss`). Durante una transferencia con un 1 % de pérdida:

```bash
unshare -rn sh -c "ip link set lo mtu 1500 up
  tc qdisc add dev lo root netem delay 25ms loss 1% rate 100mbit limit 10000
  python3 durante.py cubic 4 & sleep 3; ss -tin state established; wait"
```

```text
Recv-Q Send-Q Local Address:Port  Peer Address:Port
…
0      974504     127.0.0.1:39584    127.0.0.1:34729
	 cubic wscale:10,10 rto:251 rtt:50.82/0.718 mss:1448 … cwnd:20 ssthresh:19 … bytes_retrans:28960 … send 4558835bps … retrans:0/20 … notsent:945544 minrtt:50 …
```

Dejo solo la conexión que envía, recortada (`…`):

- `cwnd:20 ssthresh:19`: evitación de congestión, lejísimos de los 430 segmentos del BDP.
- `rtt` (media/variación) y `rto:251`: el RTO del capítulo 14, con el mínimo de 200 ms de Linux.
- `retrans:0/20`: ninguna pendiente, 20 en total (20 × 1.448 = `bytes_retrans`).
- `send 4558835bps`: `cwnd × MSS / RTT`.
- `Send-Q` y `notsent`: casi 1 MB esperando en el *buffer* del socket.

En producción, `ss -ti dst <cliente>` responde a «¿es la red o soy yo?»: `cwnd` pequeño y `retrans` creciendo apuntan a la red; `Send-Q` vacío con `app_limited`, a tu aplicación, que no tiene nada que enviar.

## BBR: medir en vez de esperar a perder

Reno y CUBIC se basan en **pérdidas**: suben hasta que algo se tira, cuando la cola del cuello de botella ya está **llena**. Mantienen las colas llenas (latencia) y frenan sin motivo con pérdidas que no son de congestión (radio).

**BBR** (*Bottleneck Bandwidth and Round-trip propagation time*; Cardwell, Jacobson y otros, Google, 2016) **mide** en vez de esperar a perder:

- **BtlBw**: el máximo caudal de entrega de las últimas rondas.
- **RTprop**: el RTT mínimo de los últimos segundos (el retardo sin cola).

Envía a `BtlBw` con `BtlBw × RTprop` en vuelo: llenar el tubo sin llenar la cola. **Espacia** los paquetes (*pacing*) y de vez en cuando sube el ritmo para tantear o lo baja para volver a medir RTprop. Linux trae la primera versión desde la 4.9; las siguientes (v2, v3) se han discutido como borradores en el IETF, y se le critica que puede llevarse más de lo que le toca frente a CUBIC.

En mi máquina **no está cargado**. El kernel de CachyOS trae `tcp_bbr` y un `tcp_bbr3` que añade la distribución, pero cargarlos (`modprobe`) necesita root, y por eso solo hay `reno cubic`. No lo he medido.

## *Bufferbloat* y AQM

Al abaratarse la memoria, los fabricantes de routers hicieron sus colas enormes, y Jim Gettys bautizó el resultado en 2010: ***bufferbloat***. Un TCP basado en pérdidas **llena** la cola antes de ver la primera pérdida, y una cola de megabytes delante de un enlace lento son cientos de milisegundos de espera para **todos**, también para tu videollamada.

Lo reproduje en un namespace: un enlace de 20 Mbit/s con una cola grande (`tbf` con `limit 4mb`), *ping* antes y durante una transferencia de 15 MB; después, lo mismo con `fq_codel` gestionando la cola:

```text
qdisc tbf 800d: root refcnt 2 rate 20Mbit burst 4Kb lat 1.68s
rtt min/avg/max/mdev = 0.008/0.011/0.014/0.002 ms        ← sin carga
rtt min/avg/max/mdev = 71.201/100.214/115.827/12.773 ms  ← durante
cubic  15 MB en  6.42 s ->   18.7 Mbit/s
=====
qdisc tbf 1: root refcnt 2 rate 20Mbit burst 4Kb lat 300ms
qdisc fq_codel 800e: parent 1:1 limit 10240p flows 1024 … target 5ms interval 100ms … ecn …
rtt min/avg/max/mdev = 0.013/0.016/0.022/0.004 ms        ← sin carga
rtt min/avg/max/mdev = 0.136/0.464/1.095/0.288 ms        ← durante
cubic  15 MB en  6.45 s ->   18.6 Mbit/s
```

(Las flechas son mías.) **El mismo caudal**, pero con la cola tonta el *ping* sube a **100 ms**, y con `fq_codel` se queda en medio milisegundo. La solución es la **gestión activa de colas** (AQM, RFC 7567): tirar o marcar paquetes **antes** de que la cola se llene, para que TCP frene a tiempo.

- **CoDel** (RFC 8289) mide cuánto **espera** cada paquete en la cola. Si durante un intervalo (`interval 100ms`) la espera no baja del objetivo (`target 5ms`), empieza a descartar.
- **FQ-CoDel** (RFC 8290) reparte además los paquetes en colas por flujo (`flows 1024`) atendidas por turnos: el *ping* no espera detrás de la descarga. Por eso la mejora es tan grande.

`fq_codel` es el qdisc por defecto en mi máquina (`net.core.default_qdisc`, que fija systemd; `tc qdisc show dev enp5s0` lo confirma). Pero el *bufferbloat* de casa está en el **router o el módem**, donde la velocidad cae a la del proveedor; algunos permiten activar SQM con `fq_codel` o `cake`.

## ECN: avisar sin tirar

Tirar un paquete para avisar obliga a retransmitirlo. **ECN** (RFC 3168) permite **marcarlo**: los extremos lo negocian en el *handshake* con los *flags* ECE y CWR (capítulo 13) y envían con los dos bits ECN de la cabecera IP (capítulo 5) a `01` o `10`; un router con AQM que tiraría el paquete lo marca `11` (*congestion experienced*); el receptor lo refleja con ECE en sus ACK, y el emisor reduce `cwnd` como si hubiera perdido, sin perder nada. El `ecn` de la salida de `fq_codel` significa que marca cuando puede.

En Linux, `tcp_ecn = 2` (por defecto, y el de mi máquina) **acepta ECN si el otro lo pide, pero no lo pide** (`ip-sysctl`): durante años, algunos equipos intermedios tiraban los paquetes con esos bits. Su evolución es **L4S** (RFC 9330, 2023), con señales más finas para tener colas casi vacías.

## Resumen

- El **control de congestión** protege a la red, no al receptor. Nació del colapso de 1986 y lo define el RFC 5681.
- `cwnd` limita lo que está en vuelo: caudal ≈ ventana / RTT. Llenar un camino pide una ventana del tamaño del **BDP**.
- ***Slow start***: empieza en 10 segmentos (RFC 6928) y se duplica cada RTT. 1 MB en una conexión nueva cuesta 7 RTT; por eso reutilizar conexiones importa. Linux vuelve a la ventana inicial tras un rato inactivo.
- **AIMD** lleva a un reparto justo. Tres ACK duplicados dividen la ventana entre dos; un timeout la devuelve a 1.
- El caudal de un TCP basado en pérdidas cae con la **raíz de la pérdida** y con el **RTT**.
- **CUBIC** (RFC 9438), el de Linux, crece con el tiempo siguiendo una cúbica. **BBR** mide ancho de banda y RTT mínimo; aquí no está cargado.
- El ***bufferbloat*** son colas enormes que añaden latencia a todos; **AQM** (`fq_codel`) y **ECN** avisan antes de que se llenen.
- `ss -ti` enseña `cwnd`, `ssthresh`, `rtt` y `retrans`: el primer sitio donde mirar si una transferencia es lenta.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Una conexión tiene <code>rwnd</code> de 3 MB, <code>cwnd</code> de 200 segmentos de 1.448 bytes y 40 ms de RTT. ¿Qué la limita y cuál es su caudal máximo?</summary>

Manda la menor de las dos ventanas. `cwnd` son 289.600 bytes, mucho menos que 3 MB: **limita la red** (lo que el emisor cree de ella).

```python
ventana = min(3_000_000, 200 * 1448)
print(ventana)  # => 289600
print(round(ventana * 8 / 0.040 / 1e6, 1))  # => 57.9
```

Unos 58 Mbit/s. Si la pequeña fuera `rwnd`, el arreglo estaría en el receptor: leer más deprisa o *buffers* mayores (`tcp_rmem`, capítulo 14).
</details>

<details class="ej" markdown="1">
<summary>2. Con <code>reno</code>, cambia la caída a la mitad por una multiplicación por 0,7, como CUBIC. ¿Cómo cambia la ocupación media del enlace?</summary>

`reno` ya tiene el parámetro `beta` en la reducción por pérdida; basta con medir con los dos valores:

```python
def ocupacion(beta):
    t = reno(400, 60, beta=beta)[100:]
    return round(sum(t) / len(t) / 60, 2)

print(ocupacion(0.5), ocupacion(0.7))  # => 0.76 0.86
```

Del 76 % al 86 %: los valles son menos profundos y los ciclos más cortos (hay que subir menos para volver al límite), a cambio de más pérdidas por minuto y de ceder más despacio ante un flujo nuevo. Por eso el RFC 9438 acompaña `β = 0,7` con la región amistosa con Reno.
</details>

<details class="ej" markdown="1">
<summary>3. Tu API en Fráncfort tarda casi 2 s en devolver un JSON de 600 KB por HTTPS a usuarios de Buenos Aires (RTT ~240 ms) en una conexión nueva, aunque el servidor lo genera en 20 ms. ¿Qué pasa y qué probarías?</summary>

Cuenta rondas:

```python
print(rondas(600_000))  # => (6, [10, 20, 40, 80, 160, 320])
```

Seis RTT de *slow start*, más uno del *handshake* de TCP y otro de TLS 1.3: 8 × 240 ms = 1,92 s. Los 20 ms del servidor ni se notan: manda la **latencia** multiplicada por las rondas. Qué probar:

1. **Enviar menos**: comprimir (el JSON comprime muy bien) o paginar. 80 KB son 3 rondas en vez de 6.
2. **Reutilizar conexiones**: *keep-alive* en el cliente y, si las peticiones llegan espaciadas, `tcp_slow_start_after_idle = 0` en el servidor.
3. **Acercar el servidor** o un proxy (CDN o una región en Sudamérica, capítulo 24): cada ronda pasa de 240 a unos 20 ms. Ningún ajuste de TCP gana a la velocidad de la luz (capítulo 1).

Para confirmarlo, `ss -ti` en el servidor durante la respuesta: `cwnd` pequeño, sin `retrans` y `rtt:240` es este caso.
</details>
