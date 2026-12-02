# Proyecto: TCP fiable sobre UDP

En los capítulos 13, 14 y 15 viste cómo TCP convierte una red que pierde, duplica y desordena paquetes en un flujo de bytes fiable: números de secuencia, ACK acumulativos, retransmisión por temporizador, ventana deslizante, control de flujo, *handshake* y cierre. Contado parece sencillo; programado, cada pieza tiene un caso raro que no se te había ocurrido. En este proyecto vas a escribir tú esas piezas: un protocolo fiable sobre un canal que se porta tan mal como la red real.

No usarás sockets: el canal es una **simulación** dentro del propio programa, con un generador de números aleatorios con semilla fija y un **reloj lógico** (*ticks*) en vez de tiempo real. Así cada prueba es reproducible (la misma semilla da las mismas pérdidas) y rápida (miles de *ticks* en milisegundos, sin `sleep`). Repasa antes el capítulo 4 (`struct` y orden de red), el 13 (cabecera, *handshake*, FIN), el 14 (ACK, RTO, ventana deslizante, control de flujo) y el 16 (*framing*). QUIC (capítulo 20) es, en el fondo, este mismo proyecto hecho en serio: fiabilidad propia sobre UDP.

!!! nota "Cómo hacer este proyecto"
    Hazlo **sin IA**. Cada etapa tiene pistas plegadas: ábrelas solo si te atascas más de 15 minutos. La solución completa está al final, también plegada. Puedes preguntar dudas de conceptos con el botón de cada sección, pero escribe tú el código. Dibuja en papel lo que pasa en cada *tick* cuando algo falle: con la semilla fija, el fallo se repite siempre igual, y eso es una ventaja enorme para depurar.

## Qué vas a construir

Dos funciones y dos clases:

- `empaquetar(seq, ack, flags, ventana, datos=b"") -> bytes` y `desempaquetar(paquete) -> tuple | None`: el formato del segmento. `desempaquetar` devuelve `(seq, ack, flags, ventana, datos)`, o `None` si el paquete es demasiado corto o su CRC-32 no cuadra.
- `Emisor(datos, ventana=1, timeout=10)`: envía `datos` (unos `bytes`). `ventana` es el máximo de segmentos sin confirmar; `timeout`, cuántos *ticks* espera un ACK antes de retransmitir. Tiene `tick(ahora) -> list[bytes]` (los paquetes que quiere enviar en ese *tick*), `recibir(paquete)` (un paquete del receptor) y el atributo `terminado`.
- `Receptor(capacidad=65535)`: recibe y reordena. `capacidad` es el tamaño de su *buffer* en bytes. Tiene `recibir(paquete) -> list[bytes]` (las respuestas que envía), `leer(n) -> bytes` (la aplicación se lleva hasta `n` bytes en orden), `ocupacion() -> int` (bytes guardados) y el atributo `cerrado`.

El protocolo, simplificado respecto a TCP:

- Los números de secuencia cuentan **bytes** desde 0, como en TCP, pero sin número inicial aleatorio y sin que el SYN ocupe un número.
- Cada segmento lleva como mucho `MSS = 1000` bytes de datos.
- El receptor responde a **cada** paquete válido con un ACK acumulativo: `ack` es el primer byte que le falta, y `ventana`, cuántos bytes más le caben.
- Conexión (etapa 5): el emisor envía SYN y el receptor responde SYN+ACK con su ventana. Cierre: con todo confirmado, el emisor envía FIN con `seq = len(datos)`, y el receptor lo confirma con `ack = len(datos) + 1`.

Con un bucle que mueve los paquetes por el canal, una transferencia se ve así:

```py
>>> datos = random.Random(42).randbytes(100_000)
>>> r = transferir(Emisor, Receptor, desempaquetar, datos, ventana=16, perdida=0.3)
>>> r["datos"] == datos, r["ticks"], r["enviados"]
(True, 825, 164000)
```

Cien kilobytes por un canal que tira el 30 % de los paquetes en cada sentido llegan intactos, a costa de enviar un 64 % más de datos (las retransmisiones). Con `ventana=1`, la misma transferencia tarda 1.641 *ticks* en vez de 825 (son los números de la solución del final; los tuyos serán parecidos, no iguales).

## Las pruebas

El bloque de pruebas trae ya hecho el **canal** y el **bucle de simulación**; tú escribes el protocolo.

- `Canal` es un sentido de la red. Al enviar un paquete, con ciertas probabilidades lo pierde, lo duplica o le cambia un byte (corrupción), y lo entrega tras un retardo aleatorio entre dos valores. Como el retardo de cada paquete es distinto, **se desordenan** solos. Tira con un error lo que pase de la MTU (1.100 bytes).
- `transferir` crea un emisor, un receptor y dos canales, y en cada *tick*: pide al emisor sus paquetes y los mete en el canal de ida, entrega al receptor lo que llega y mete sus respuestas en el canal de vuelta, entrega al emisor lo que llega de vuelta y deja que la aplicación lea del receptor (`lectura` bytes por *tick*). Termina cuando `emisor.terminado` es verdadero, y devuelve los datos leídos, los *ticks*, los bytes de datos enviados (con retransmisiones), los *flags* vistos y la ocupación máxima del receptor.

Cópialo en tu fichero y llama a `comprobar(empaquetar, desempaquetar, Emisor, Receptor)` cuando creas que tienes una etapa. Las etapas 2 a 4 funcionan sin *handshake*: hasta la etapa 5, tu emisor puede empezar ya «conectado», con la ventana del receptor a 65.535, y terminar cuando todos los datos estén confirmados; el receptor acepta datos aunque no haya visto un SYN.

```python
import hashlib
import heapq
import random
import struct
import zlib

SYN, ACK, FIN = 1, 2, 4
MSS = 1000                # bytes de datos como máximo por segmento
MTU = 1100                # el canal tira lo que sea más grande


class Canal:
    """Un sentido de la red: pierde, corrompe, duplica, retrasa y desordena."""

    def __init__(self, rnd, perdida=0.0, duplicado=0.0, corrupcion=0.0, retardo=(1, 3)):
        self.rnd, self.perdida, self.duplicado = rnd, perdida, duplicado
        self.corrupcion, self.retardo = corrupcion, retardo
        self.cola, self.orden = [], 0

    def enviar(self, paquete, ahora):
        assert isinstance(paquete, bytes) and len(paquete) <= MTU, "paquete inválido"
        copias = 2 if self.rnd.random() < self.duplicado else 1
        for _ in range(copias):
            if self.rnd.random() < self.perdida:
                continue
            p = paquete
            if self.rnd.random() < self.corrupcion:
                i = self.rnd.randrange(len(p))
                p = p[:i] + bytes([p[i] ^ 0x5A]) + p[i + 1:]
            llegada = ahora + self.rnd.randint(*self.retardo)
            heapq.heappush(self.cola, (llegada, self.orden, p))
            self.orden += 1

    def entregar(self, ahora):
        while self.cola and self.cola[0][0] <= ahora:
            yield heapq.heappop(self.cola)[2]


def transferir(Emisor, Receptor, desempaquetar, datos, *, ventana, timeout=10,
               perdida=0.0, duplicado=0.0, corrupcion=0.0, retardo=(1, 3),
               capacidad=65535, lectura=1 << 20, semilla=1, limite=100_000):
    rnd = random.Random(semilla)
    ida = Canal(rnd, perdida, duplicado, corrupcion, retardo)
    vuelta = Canal(rnd, perdida, duplicado, corrupcion, retardo)
    emisor = Emisor(datos, ventana=ventana, timeout=timeout)
    receptor = Receptor(capacidad=capacidad)
    recibido, info = [], {"enviados": 0, "flags": 0, "max_ocupacion": 0}
    ahora = 0
    while not emisor.terminado:
        assert ahora < limite, f"sin terminar tras {limite} ticks"
        for p in emisor.tick(ahora):
            seq, ack, flags, vent, carga = desempaquetar(p)
            info["enviados"] += len(carga)
            info["flags"] |= flags
            ida.enviar(p, ahora)
        for p in ida.entregar(ahora):
            for respuesta in receptor.recibir(p):
                vuelta.enviar(respuesta, ahora)
        for p in vuelta.entregar(ahora):
            emisor.recibir(p)
        recibido.append(receptor.leer(lectura))
        info["max_ocupacion"] = max(info["max_ocupacion"], receptor.ocupacion())
        ahora += 1
    recibido.append(receptor.leer(1 << 30))
    info.update(datos=b"".join(recibido), ticks=ahora, receptor=receptor)
    return info


def comprobar(empaquetar, desempaquetar, Emisor, Receptor):
    huella = lambda b: hashlib.sha256(b).hexdigest()
    datos = random.Random(42).randbytes(100_000)

    # Etapa 1: el segmento
    p = empaquetar(7, 3, ACK, 500, b"hola")
    assert isinstance(p, bytes) and len(p) == 20
    assert p[:4] == b"\x00\x00\x00\x07", "orden de red: big-endian"
    assert desempaquetar(p) == (7, 3, ACK, 500, b"hola")
    assert desempaquetar(empaquetar(0, 0, SYN | ACK, 65535)) == (0, 0, SYN | ACK, 65535, b"")
    for i in range(len(p)):
        roto = p[:i] + bytes([p[i] ^ 1]) + p[i + 1:]
        assert desempaquetar(roto) is None, f"byte {i} corrupto no detectado"
    assert desempaquetar(p[:10]) is None and desempaquetar(b"") is None

    # Etapa 2: stop-and-wait con retransmisión
    poco = datos[:20_000]
    r = transferir(Emisor, Receptor, desempaquetar, poco, ventana=1)
    assert r["datos"] == poco and r["enviados"] == len(poco)
    r = transferir(Emisor, Receptor, desempaquetar, poco, ventana=1, perdida=0.1, semilla=2)
    assert r["datos"] == poco
    assert r["enviados"] > len(poco), "con pérdidas hay que retransmitir"

    # Etapa 3: ventana deslizante
    parada = transferir(Emisor, Receptor, desempaquetar, datos, ventana=1)
    ventana = transferir(Emisor, Receptor, desempaquetar, datos, ventana=16)
    assert huella(ventana["datos"]) == huella(datos)
    assert ventana["ticks"] * 5 < parada["ticks"], (ventana["ticks"], parada["ticks"])
    assert ventana["enviados"] == len(datos), "sin pérdidas no se retransmite nada"

    # Etapa 4: reordenar y descartar duplicados
    rec = Receptor(capacidad=65535)
    seg = lambda seq, carga: empaquetar(seq, 0, ACK, 0, carga)
    acks = [desempaquetar(a)[1] for a in rec.recibir(seg(1000, b"B" * 1000))]
    assert acks == [0], "ACK acumulativo: aún falta el primero"
    acks = [desempaquetar(a)[1] for a in rec.recibir(seg(0, b"A" * 1000))]
    assert acks == [2000]
    acks = [desempaquetar(a)[1] for a in rec.recibir(seg(0, b"A" * 1000))]
    assert acks == [2000], "un duplicado se confirma otra vez, pero no se entrega"
    assert rec.leer(5000) == b"A" * 1000 + b"B" * 1000
    for semilla in (3, 4):
        r = transferir(Emisor, Receptor, desempaquetar, datos, ventana=16, perdida=0.1,
                       duplicado=0.1, corrupcion=0.05, retardo=(1, 15), semilla=semilla)
        assert huella(r["datos"]) == huella(datos)

    # Etapa 5: conexión y cierre
    e = Emisor(b"x" * 2500, ventana=4, timeout=10)
    primero = [desempaquetar(q) for q in e.tick(0)]
    assert len(primero) == 1 and primero[0][2] & SYN and primero[0][4] == b""
    assert all(e.tick(t) == [] for t in range(1, 10)), "sin respuesta, se espera al timeout"
    assert desempaquetar(e.tick(10)[0])[2] & SYN, "el SYN se retransmite"
    e.recibir(empaquetar(0, 0, SYN | ACK, 65535))
    datos_e = [desempaquetar(q) for q in e.tick(11)]
    assert [len(d[4]) for d in datos_e] == [1000, 1000, 500]
    rec = Receptor(capacidad=65535)
    respuesta = [desempaquetar(q) for q in rec.recibir(empaquetar(0, 0, SYN, 0))]
    assert respuesta[0][2] & SYN and respuesta[0][2] & ACK and respuesta[0][3] == 65535
    for perdida in (0.0, 0.1, 0.3):
        r = transferir(Emisor, Receptor, desempaquetar, datos, ventana=16, perdida=perdida,
                       duplicado=0.05, retardo=(1, 6), semilla=5)
        assert huella(r["datos"]) == huella(datos), perdida
        assert r["flags"] & SYN and r["flags"] & FIN and r["receptor"].cerrado

    # Etapa 6: control de flujo
    r = transferir(Emisor, Receptor, desempaquetar, datos, ventana=16, capacidad=4000,
                   lectura=300)
    assert huella(r["datos"]) == huella(datos)
    assert r["max_ocupacion"] <= 4000
    assert r["enviados"] <= len(datos) * 1.2, "respeta la ventana del receptor"
    r = transferir(Emisor, Receptor, desempaquetar, datos, ventana=16, capacidad=3000,
                   lectura=100, perdida=0.1, retardo=(1, 6), semilla=6)
    assert huella(r["datos"]) == huella(datos) and r["max_ocupacion"] <= 3000
    return "todas las pruebas superadas"
```

## Etapa 1: el segmento

La cabecera tiene 16 bytes en orden de red, al estilo de los RFC:

```text
 0                   1                   2                   3
 0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6 7 8 9 0 1
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|                      Número de secuencia                      |
+---------------------------------------------------------------+
|                         Número de ACK                         |
+-------------------------------+-------------------------------+
|     Flags (SYN=1 ACK=2 FIN=4) |    Ventana (bytes libres)     |
+-------------------------------+-------------------------------+
|                            CRC-32                             |
+---------------------------------------------------------------+
|                    Datos (0 a 1.000 bytes)                    |
```

El CRC-32 (`zlib.crc32`, el mismo de Ethernet, capítulo 2) se calcula sobre la cabecera **con el campo del CRC a cero** más los datos. TCP usa la suma de complemento a uno del capítulo 4, mucho más débil: un CRC-32 detecta con seguridad cualquier error en una ráfaga de hasta 32 bits, y las pruebas cambian cada byte del paquete por turnos para comprobarlo.

<details class="ej" markdown="1">
<summary>Pista: ¿cómo calculo un CRC que va dentro de lo que protege?</summary>

No puedes incluir el CRC en su propio cálculo, así que se reserva su hueco con un valor fijo (cero): empaquetas la cabecera con CRC 0, añades los datos, calculas, y vuelves a empaquetar con el CRC bueno. Para comprobar, el receptor hace lo mismo con los campos que ha leído y compara. `struct.Struct("!IIHHI")` te da los 16 bytes y su `size`; `unpack_from` lee la cabecera sin cortar antes los datos.
</details>

## Etapa 2: *stop-and-wait*

El protocolo fiable más sencillo: envía un segmento, espera su ACK, envía el siguiente. Si el ACK no llega en `timeout` *ticks*, retransmite. Es tu `Emisor` con `ventana=1`.

Piensa en el estado mínimo: `base` (el primer byte sin confirmar), `siguiente` (el primer byte nunca enviado) y un **temporizador**, el *tick* en que vence la espera. En cada `tick(ahora)`: si el temporizador ha vencido, retransmite el segmento que empieza en `base` y rearma; si cabe un segmento nuevo, envíalo. En `recibir`: si el `ack` es mayor que `base`, avanza `base` y para el temporizador.

En el receptor: guarda `siguiente`, el primer byte que le falta. Si llega un segmento que empieza justo ahí, añade los datos al *buffer* y avanza. Responde siempre con `ack = siguiente`.

<details class="ej" markdown="1">
<summary>Pista: el ACK se pierde, el segmento se retransmite, ¿y el receptor?</summary>

Es el caso clásico. El receptor recibió el segmento y lo confirmó, pero el ACK se perdió; el emisor, al vencer el plazo, lo reenvía. El receptor recibe un segmento que **ya tiene**: no debe entregarlo otra vez a la aplicación, pero **sí debe volver a confirmarlo**, o el emisor retransmitirá para siempre. Por eso el receptor responde a todo paquete válido con su `ack` actual, sea nuevo o repetido.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿por qué un único temporizador y no uno por segmento?</summary>

Es lo que hace TCP (RFC 6298, capítulo 14): un temporizador para el segmento más antiguo sin confirmar. Cuando llega un ACK que avanza `base`, el reloj vuelve a empezar para el nuevo más antiguo; cuando vence, se reenvía ese y se rearma. Con uno por segmento también funciona, pero es más estado y, con ACK acumulativos, aporta poco: un ACK confirma de golpe todo lo anterior.
</details>

## Etapa 3: la ventana deslizante

*Stop-and-wait* desperdicia casi todo el tiempo esperando: un segmento por RTT. Con una ventana de `n` segmentos, el emisor puede tener `n` sin confirmar, y el caudal se multiplica casi por `n` (capítulo 15: caudal ≈ ventana / RTT). Las pruebas lo comprueban: con ventana 16, 100 KB deben tardar menos de la quinta parte de *ticks* que con ventana 1.

Hay dos estrategias clásicas para las pérdidas:

- **Go-Back-N**: al vencer el plazo, se reenvía **todo** desde `base`. El receptor puede descartar lo que llegue desordenado. Sencillo, pero derrocha.
- **Repetición selectiva**: el receptor guarda lo que llega desordenado y el emisor reenvía solo lo que falta. Es lo que hace TCP con SACK.

Tu receptor de esta etapa puede ser aún el de la 2 (descarta lo desordenado) si el emisor hace Go-Back-N. La solución usa el camino de TCP sin SACK: reenviar solo el segmento de `base` y que el receptor guarde lo desordenado (etapa 4).

<details class="ej" markdown="1">
<summary>Pista: ¿qué cuenta como «en vuelo»?</summary>

Los bytes entre `base` y `siguiente`. Puedes enviar mientras `siguiente < base + ventana × MSS` (y queden datos). No cuentes segmentos enviados: cuenta bytes, porque en la etapa 6 la ventana del receptor llega en bytes y te tocará combinar las dos con un `min`, como `cwnd` y `rwnd` en TCP.
</details>

<details class="ej" markdown="1">
<summary>Pista: sin pérdidas, mis pruebas dicen que retransmito</summary>

La prueba exige que, en un canal perfecto, `enviados` sea exactamente el tamaño de los datos. Si retransmites, tu temporizador vence antes de tiempo. Dos sospechosos: rearmarlo en cada `tick` en vez de solo cuando se envía con él parado o cuando vence, y no pararlo (ni reiniciarlo) cuando un ACK avanza `base`. El retardo de ida y vuelta llega a 6 *ticks*; con `timeout=10`, un emisor correcto no retransmite nunca.
</details>

## Etapa 4: reordenar y descartar duplicados

Con retardos de 1 a 15 *ticks*, los segmentos llegan en cualquier orden, y el canal duplica algunos y corrompe otros. El receptor tiene que:

- **Guardar** los segmentos que llegan por delante de `siguiente` (en un diccionario `seq → datos`, por ejemplo).
- Cuando llega el que falta, **entregar** los adelantados que ya encajan, uno tras otro.
- **Ignorar** lo que ya tenía (todo lo que acaba antes de `siguiente`), pero confirmarlo otra vez.
- Responder siempre con el ACK **acumulativo**: aunque tenga guardados los bytes 1.000 a 5.000, si le falta el 0, su `ack` es 0.

Los paquetes corruptos no necesitan nada especial: `desempaquetar` devuelve `None` y el receptor los trata como perdidos (sin responder).

<details class="ej" markdown="1">
<summary>Pista: ¿y si un segmento retransmitido no coincide con el original?</summary>

Puede pasar: si el emisor parte los datos de otra forma al retransmitir (en la etapa 6, la ventana puede obligarle a enviar trozos menores), un segmento puede empezar **antes** de `siguiente` y acabar después. No compares por `seq` exacto: quédate con la parte que empieza en `siguiente` (`datos[siguiente - seq:]`). Al sacar los adelantados del diccionario, aplica la misma regla.
</details>

## Etapa 5: conexión y cierre

Ahora el emisor empieza **sin conectar**: su primer paquete es un SYN sin datos, que retransmite cada `timeout` *ticks* hasta recibir un SYN+ACK. Ese SYN+ACK trae la ventana del receptor, que es lo que el emisor necesita para empezar. Al final, cuando `base` llega a `len(datos)`, envía un FIN; el receptor lo confirma con `ack = len(datos) + 1` y se marca `cerrado`. El emisor está `terminado` al recibir esa confirmación.

Las pruebas comprueban el SYN paso a paso (que se reenvía al vencer el plazo y que, tras el SYN+ACK, salen los datos de golpe) y luego transfieren 100 KB con un 0 %, un 10 % y un 30 % de pérdida.

<details class="ej" markdown="1">
<summary>Pista: el SYN+ACK que llega dos veces</summary>

Si el SYN se retransmite, al receptor le llegan dos y responde dos SYN+ACK; también el canal puede duplicarlos. El segundo llega con el emisor ya conectado y enviando datos: si lo tratas como un ACK normal, su `ack = 0` no hace daño, pero su ventana podría pisar una más reciente. Lo más limpio es ignorar cualquier SYN+ACK una vez conectado. TCP tiene el mismo problema con paquetes viejos de conexiones anteriores, y por eso usa números de secuencia iniciales aleatorios (capítulo 13).
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿y si se pierde el ACK del FIN?</summary>

El receptor ya está `cerrado`, pero el emisor no lo sabe: al vencer el plazo, reenvía el FIN. El receptor debe confirmarlo otra vez, así que su respuesta a un FIN repetido tiene que ser la misma (`len(datos) + 1`). Por eso el emisor necesita un temporizador también para el FIN. En TCP, el último ACK puede perderse igual, y es una de las razones de `TIME_WAIT` (capítulo 13): el que cierra se queda un rato para poder repetirlo.
</details>

## Etapa 6: control de flujo

Hasta ahora, la aplicación del receptor lo leía todo al instante. En esta etapa lee despacio (300 o 100 bytes por *tick*) y el receptor tiene un *buffer* pequeño (4.000 o 3.000 bytes). El receptor tiene que:

- **Anunciar** en cada ACK su ventana: `capacidad` menos los bytes en orden que la aplicación aún no ha leído.
- **Descartar** la parte de un segmento que no quepa (lo que pase de `leido + capacidad`, donde `leido` son los bytes que ya se llevó la aplicación).

Y el emisor, **no enviar más** de lo que anuncia el receptor: el límite de lo que puede tener en vuelo pasa a ser el mínimo entre su propia ventana y `base + ventana anunciada`. Las pruebas comprueban que el receptor nunca guarda más de su capacidad y que, sin pérdidas, el emisor apenas retransmite (lo haría a lo loco si enviara más de lo que cabe).

<details class="ej" markdown="1">
<summary>Pista: la ventana se queda a cero y todo se para</summary>

Es el **interbloqueo de ventana cero**. El receptor anuncia ventana 0, el emisor deja de enviar y, como el receptor solo habla cuando recibe algo, nadie avisa cuando la aplicación lee y vuelve a haber sitio. TCP lo resuelve con el *persist timer* (RFC 9293): con ventana cero, el emisor envía cada cierto tiempo una **sonda** para provocar un ACK con la ventana actualizada. Aquí basta con que, si no hay nada en vuelo pero quedan datos, el temporizador siga armado y, al vencer, envíes un segmento vacío con `seq = base`.
</details>

## Para ir más allá

- **RTO adaptativo**: sustituye el `timeout` fijo por el cálculo del RFC 6298 que implementaste en el capítulo 14 (SRTT, RTTVAR y duplicar el RTO en cada retransmisión). Para medir el RTT, apunta el *tick* de envío de cada segmento y no midas los retransmitidos (algoritmo de Karn).
- ***Fast retransmit***: con tres ACK duplicados, reenvía el segmento de `base` sin esperar al temporizador. Compara los *ticks* con un 10 % de pérdida.
- **SACK**: añade al ACK los rangos que el receptor tiene guardados, para que el emisor reenvíe solo los huecos. Con un 30 % de pérdida es donde más se nota: ahora mismo, una ventana de 16 apenas mejora a una de 4 (825 frente a 943 *ticks* en la solución), porque cada hueco cuesta un temporizador entero.
- **Control de congestión**: una `cwnd` con *slow start* y AIMD (capítulo 15), limitando junto a las otras dos ventanas, y un canal con una cola de capacidad finita que tire cuando se llena.

Y para llevarlo a **sockets UDP de verdad**: tu `Emisor` y tu `Receptor` no saben nada del canal, así que basta con otro bucle que haga lo mismo que `transferir` con dos sockets UDP no bloqueantes en localhost y un *tick* de 2 ms:

```py
def drenar(sock):
    while True:
        try:
            yield sock.recvfrom(2048)
        except BlockingIOError:
            return

def por_udp(datos, ventana=16, timeout=20, tick=0.002):
    lado_r = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    lado_e = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    for s in (lado_r, lado_e):
        s.bind(("127.0.0.1", 0))
        s.setblocking(False)
    emisor, receptor = Emisor(datos, ventana=ventana, timeout=timeout), Receptor()
    recibido, ahora, inicio = bytearray(), 0, time.monotonic()
    while not emisor.terminado:
        for p in emisor.tick(ahora):
            lado_e.sendto(p, lado_r.getsockname())
        for p, origen in drenar(lado_r):
            for r in receptor.recibir(p):
                lado_r.sendto(r, origen)
        for p, _ in drenar(lado_e):
            emisor.recibir(p)
        recibido += receptor.leer(1 << 20)
        ahora += 1
        time.sleep(tick)
    lado_r.close()
    lado_e.close()
    return bytes(recibido), ahora, time.monotonic() - inicio
```

Lo probé (en `udp.py`, con los `import` y una llamada a `por_udp` con 1 MB aleatorio y ventanas 1 y 16) en un namespace de red (`unshare -rn`, *Sistemas operativos* 23) con `netem` añadiendo 2 ms de retardo y un 5 % de pérdida a `lo`, que afecta a los dos sentidos:

```bash
unshare -rn sh -c 'ip link set lo up
  tc qdisc add dev lo root netem delay 2ms loss 5%; python3 udp.py'
```

```text
ventana  1: 1000000 bytes, iguales: True, 5527 ticks, 11.5 s
ventana 16: 1000000 bytes, iguales: True, 1196 ticks, 2.5 s
```

El siguiente paso sería separar emisor y receptor en dos procesos y sustituir el `sleep` por `selectors` con un timeout igual al próximo vencimiento (*Sistemas operativos* 20).

## Solución

<details class="ej" markdown="1">
<summary>Ver una solución completa (intenta antes hacerlo tú)</summary>

```python
import struct
import zlib

CABECERA = struct.Struct("!IIHHI")       # seq, ack, flags, ventana, crc32


def empaquetar(seq, ack, flags, ventana, datos=b""):
    crc = zlib.crc32(CABECERA.pack(seq, ack, flags, ventana, 0) + datos)
    return CABECERA.pack(seq, ack, flags, ventana, crc) + datos


def desempaquetar(paquete):
    if len(paquete) < CABECERA.size:
        return None
    seq, ack, flags, ventana, crc = CABECERA.unpack_from(paquete)
    datos = paquete[CABECERA.size:]
    if zlib.crc32(CABECERA.pack(seq, ack, flags, ventana, 0) + datos) != crc:
        return None
    return seq, ack, flags, ventana, datos


class Emisor:
    def __init__(self, datos, ventana=1, timeout=10):
        self.datos, self.ventana, self.timeout = datos, ventana, timeout
        self.conectado = False
        self.base = 0                    # primer byte sin confirmar
        self.siguiente = 0               # primer byte nunca enviado
        self.ventana_receptor = 0        # la anunciada en el último ACK
        self.temporizador = None         # tick en que vence el más antiguo
        self.fin_enviado = False
        self.terminado = False

    def _datos(self, desde, hasta):
        return empaquetar(desde, 0, ACK, 0, self.datos[desde:hasta])

    def _mas_antiguo(self):
        if self.base == len(self.datos):                # solo falta el FIN
            return empaquetar(self.base, 0, FIN | ACK, 0)
        if self.base == self.siguiente:                 # ventana cerrada: sonda vacía
            return self._datos(self.base, self.base)
        return self._datos(self.base, min(self.base + MSS, self.siguiente))

    def tick(self, ahora):
        if self.terminado:
            return []
        if not self.conectado:
            if self.temporizador is None or ahora >= self.temporizador:
                self.temporizador = ahora + self.timeout
                return [empaquetar(0, 0, SYN, 0)]
            return []
        salida = []
        if self.temporizador is not None and ahora >= self.temporizador:
            salida.append(self._mas_antiguo())
            self.temporizador = ahora + self.timeout
        limite = min(len(self.datos), self.base + self.ventana * MSS,
                     self.base + self.ventana_receptor)
        while self.siguiente < limite:
            hasta = min(self.siguiente + MSS, limite)
            salida.append(self._datos(self.siguiente, hasta))
            self.siguiente = hasta
        if self.base == len(self.datos) and not self.fin_enviado:
            salida.append(empaquetar(self.base, 0, FIN | ACK, 0))
            self.fin_enviado = True
        pendiente = self.base < len(self.datos) or self.fin_enviado
        if self.temporizador is None and pendiente:
            self.temporizador = ahora + self.timeout
        return salida

    def recibir(self, paquete):
        segmento = desempaquetar(paquete)
        if segmento is None:
            return
        _, ack, flags, ventana, _ = segmento
        if flags & SYN:
            if flags & ACK and not self.conectado:
                self.conectado, self.ventana_receptor = True, ventana
                self.temporizador = None
            return
        if not self.conectado:
            return
        if self.fin_enviado and ack == len(self.datos) + 1:
            self.terminado = True
        elif ack > self.base:
            self.base, self.temporizador = ack, None    # avanza: el reloj vuelve a empezar
        if ack >= self.base:
            self.ventana_receptor = ventana


class Receptor:
    def __init__(self, capacidad=65535):
        self.capacidad = capacidad
        self.siguiente = 0               # primer byte que falta (lo que confirmo)
        self.leido = 0                   # bytes que ya se llevó la aplicación
        self.listo = bytearray()         # en orden, sin leer
        self.fuera = {}                  # seq -> datos que llegaron antes de tiempo
        self.fin_en = None
        self.cerrado = False

    def _ventana(self):
        return self.capacidad - len(self.listo)

    def ocupacion(self):
        total, hasta = len(self.listo), self.siguiente
        for seq in sorted(self.fuera):
            final = seq + len(self.fuera[seq])
            if final > hasta:
                total += final - max(seq, hasta)
                hasta = final
        return total

    def _colocar(self, seq, datos):
        final = min(seq + len(datos), self.leido + self.capacidad)   # lo que cabe
        if final <= self.siguiente:
            return                                      # repetido, o no cabe nada
        if seq > self.siguiente:
            self.fuera[seq] = datos[:final - seq]       # adelantado: a esperar
            return
        self.listo += datos[self.siguiente - seq:final - seq]
        self.siguiente = final
        while self.fuera and min(self.fuera) <= self.siguiente:   # ¿encajan ya?
            s = min(self.fuera)
            resto = self.fuera.pop(s)[self.siguiente - s:]
            self.listo += resto
            self.siguiente += len(resto)

    def recibir(self, paquete):
        segmento = desempaquetar(paquete)
        if segmento is None:
            return []                                   # corrupto: como si no llegara
        seq, _, flags, _, datos = segmento
        if flags & SYN:
            return [empaquetar(0, 0, SYN | ACK, self._ventana())]
        if flags & FIN:
            self.fin_en = seq
        elif datos:
            self._colocar(seq, datos)
        if self.fin_en is not None and self.siguiente == self.fin_en:
            self.cerrado = True
        ack = self.siguiente + 1 if self.cerrado else self.siguiente
        return [empaquetar(0, ack, ACK, self._ventana())]

    def leer(self, n):
        trozo = bytes(self.listo[:n])
        del self.listo[:n]
        self.leido += len(trozo)
        return trozo


print(comprobar(empaquetar, desempaquetar, Emisor, Receptor))  # => todas las pruebas superadas
```

Detalles que merece la pena mirar:

- `base`, `siguiente` y `len(datos)` describen todo el estado del emisor: lo confirmado, lo que está en vuelo y lo que queda. El FIN, la sonda de ventana cero y la retransmisión normal salen del mismo sitio, `_mas_antiguo`, según en cuál de esos casos estés.
- El temporizador se **para** (`None`) cuando un ACK avanza `base`, y `tick` lo rearma si queda algo pendiente. Así no hace falta pasar `ahora` a `recibir`, y el reloj cuenta siempre desde el último avance, como en TCP.
- El receptor no compara por `seq` exacto: `_colocar` recorta por los dos lados (lo ya entregado y lo que no cabe en la capacidad), y el bucle de los adelantados aplica el mismo recorte. Por eso aguanta retransmisiones con fronteras distintas a las originales.
- `ocupacion` cuenta la **unión** de los intervalos guardados, no la suma de sus longitudes: dos segmentos adelantados que se solapan no ocupan el doble.
- Un paquete corrupto o un SYN repetido no cambian nada: el receptor responde a lo válido con su estado actual, y eso hace idempotentes las retransmisiones. Es la misma idea que hace seguro reintentar una petición HTTP idempotente (capítulo 16).
- Lo que **no** hace: ventana de congestión, RTO adaptativo, SACK, números de secuencia que dan la vuelta al llegar a 2³² (TCP los compara con aritmética modular; RFC 9293, sección 3.4) ni proteger contra segmentos de una conexión anterior. Con 100 KB no hace falta; con un flujo de 5 GB, la vuelta de los números de secuencia sí aparecería.
</details>
