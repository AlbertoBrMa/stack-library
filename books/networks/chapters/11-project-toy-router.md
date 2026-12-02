# Proyecto: un router de juguete

Un router hace algo muy sencillo millones de veces por segundo: recibe un paquete, comprueba que no está corrupto, busca el destino en su tabla con la regla del prefijo más largo, resta 1 al TTL, recalcula el checksum y lo envía por la interfaz que toca. Si algo va mal (el TTL llega a cero, no hay ruta, el paquete no cabe en el siguiente enlace), lo descarta y, casi siempre, avisa al origen con un mensaje ICMP. Sobre ese aviso está construido `traceroute`.

En este proyecto vas a escribir todo eso en Python: una red simulada, sin sockets, en la que máquinas y routers se pasan **paquetes IPv4 de verdad** (bytes con la cabecera de 20 bytes del RFC 791 y su checksum correcto). Repasa antes el capítulo 4 (`struct` y el checksum de internet), el capítulo 5 (la cabecera IPv4 campo a campo) y el capítulo 7 (tabla de rutas, TTL, ICMP, traceroute y fragmentación).

!!! nota "Cómo hacer este proyecto"
    Hazlo **sin IA**. Cada etapa tiene pistas plegadas: ábrelas solo si te atascas más de 15 minutos. La solución completa está al final, también plegada. Puedes preguntar dudas de conceptos con el botón de cada sección, pero escribe tú el código. Solo biblioteca estándar: `struct` e `ipaddress` son todo lo que necesitas.

## Qué vas a construir

Funciones para los paquetes y tres clases para la red:

- `checksum(datos: bytes) -> int`: el checksum de internet (RFC 1071).
- `construir_ipv4(origen, destino, protocolo, carga, ttl=64, ident=0, df=False, mf=False, desplazamiento=0) -> bytes`: cabecera de 20 bytes más la carga, con el checksum ya calculado. `desplazamiento` va en bytes (múltiplo de 8).
- `parsear_ipv4(paquete) -> dict`: con las claves `version`, `ihl`, `longitud`, `ident`, `df`, `mf`, `desplazamiento` (en bytes), `ttl`, `protocolo`, `checksum`, `origen`, `destino` (como texto), `cabecera` (los bytes de la cabecera) y `carga`. Lanza `ValueError` si el paquete es demasiado corto, no es IPv4 o el checksum no cuadra.
- `Red()`: `conectar(nodo_a, interfaz_a, nodo_b, interfaz_b, mtu=1500)` une dos interfaces con un enlace punto a punto; `entregar(nodo, interfaz, paquete)` deja un paquete a la entrada de una interfaz; `ejecutar()` procesa la cola de paquetes en tránsito hasta que no queda ninguno; `traza` es la lista de `(nombre_del_emisor, interfaz, paquete)` de todo lo transmitido.
- `Router(nombre)`: `agregar_interfaz(nombre, "10.0.1.1/24")`, `agregar_ruta(prefijo, interfaz)`, `ruta(destino) -> interfaz | None`, un diccionario `descartes` con contadores `"checksum"`, `"sin_ruta"` y `"ttl"`, y un atributo `responde_icmp` (por defecto `True`).
- `Maquina(nombre, "10.0.1.10/24", puerta)`: una interfaz `eth0`, `enviar(paquete)`, `ping(destino, ttl=64, secuencia=1)` y la lista `recibidos` con los paquetes que le llegan, ya parseados (y reensamblados).
- `traceroute(red, maquina, destino, max_saltos=16) -> list`: la dirección de cada salto, o `None` si ese salto no contestó.

```py
>>> red = Red()
>>> a = Maquina("a", "10.0.1.10/24", "10.0.1.1")
>>> b = Maquina("b", "10.0.2.20/24", "10.0.2.1")
>>> r1, r2 = Router("r1"), Router("r2")
>>> r1.agregar_interfaz("eth0", "10.0.1.1/24"); r1.agregar_interfaz("eth1", "10.0.12.1/30")
>>> r1.agregar_ruta("10.0.2.0/24", "eth1")
>>> r2.agregar_interfaz("eth0", "10.0.12.2/30"); r2.agregar_interfaz("eth1", "10.0.2.1/24")
>>> r2.agregar_ruta("10.0.1.0/24", "eth0")
>>> red.conectar(a, "eth0", r1, "eth0"); red.conectar(r1, "eth1", r2, "eth0")
>>> red.conectar(r2, "eth1", b, "eth0")
>>> traceroute(red, a, "10.0.2.20")
['10.0.1.1', '10.0.12.2', '10.0.2.20']
>>> a.ping("10.0.2.20"); red.ejecutar()
>>> a.recibidos[-1]["origen"], a.recibidos[-1]["ttl"]
('10.0.2.20', 62)
```

La red es deliberadamente simple: todos los enlaces son punto a punto (como un cable entre dos equipos), así que no hace falta ARP (capítulo 6): lo que sale por una interfaz llega al otro extremo. La `puerta` de una máquina es informativa: con un único enlace, todo lo que no es para ella sale por `eth0` hacia el router.

## Las pruebas

Cópialas a tu archivo y llama a `comprobar(checksum, construir_ipv4, parsear_ipv4, Red, Router, Maquina, traceroute)` cuando creas que tienes una etapa terminada; con `fragmentacion=False` se salta la etapa 6, que es opcional. Las pruebas montan una red de tres routers en fila (`a — r1 — r2 — r3 — b`) y no usan la red real ni hilos: todo es determinista y tarda milisegundos. Para leer los mensajes ICMP que recibe la máquina, la función auxiliar `icmp` comprueba su checksum y devuelve tipo, código, los 4 bytes de «resto de la cabecera» y los datos.

```python
def comprobar(checksum, construir_ipv4, parsear_ipv4, Red, Router, Maquina, traceroute, fragmentacion=True):
    import ipaddress
    import struct

    def icmp(paquete):
        """(tipo, código, resto de la cabecera, datos) de un paquete ICMP ya parseado."""
        carga = paquete["carga"]
        assert paquete["protocolo"] == 1, "no es ICMP"
        assert checksum(carga) == 0, "checksum ICMP incorrecto"
        return carga[0], carga[1], carga[4:8], carga[8:]

    # Etapa 1: cabecera IPv4 y checksum
    assert checksum(bytes.fromhex("0001f203f4f5f6f7")) == 0x220D      # ejemplo del RFC 1071
    assert checksum(b"\x01") == 0xFEFF                                # longitud impar
    p = construir_ipv4("192.0.2.1", "198.51.100.7", 17, b"hola", ttl=9, ident=0x1234)
    assert len(p) == 24 and p[0] == 0x45 and p[8] == 9 and p[9] == 17
    assert struct.unpack("!H", p[2:4])[0] == 24
    assert checksum(p[:20]) == 0, "el checksum de la cabecera debe dar 0 al verificarlo"
    d = parsear_ipv4(p)
    assert (d["origen"], d["destino"], d["ttl"], d["ident"]) == ("192.0.2.1", "198.51.100.7", 9, 0x1234)
    assert d["carga"] == b"hola" and d["df"] is False and d["mf"] is False and d["desplazamiento"] == 0
    assert parsear_ipv4(construir_ipv4("192.0.2.1", "192.0.2.2", 1, b"", df=True))["df"] is True
    roto = bytearray(p)
    roto[8] ^= 0xFF
    for malo in (bytes(roto), p[:15], b"\x65" + p[1:]):
        try:
            parsear_ipv4(malo)
        except ValueError:
            pass
        else:
            raise AssertionError("parsear_ipv4 debe rechazar paquetes corruptos")

    # Etapa 2: tabla de rutas con el prefijo más largo
    r = Router("r")
    r.agregar_interfaz("eth0", "10.0.0.1/24")
    r.agregar_ruta("0.0.0.0/0", "eth0")
    r.agregar_interfaz("eth1", "10.1.0.1/30")
    r.agregar_ruta("172.16.0.0/12", "eth1")
    r.agregar_interfaz("eth2", "10.2.0.1/30")
    r.agregar_ruta("172.16.5.0/24", "eth2")
    assert r.ruta("172.16.5.9") == "eth2"
    assert r.ruta("172.16.6.9") == "eth1"
    assert r.ruta("8.8.8.8") == "eth0"
    assert r.ruta("10.2.0.2") == "eth2", "las redes de las interfaces son rutas directas"
    r2 = Router("sin_defecto")
    r2.agregar_interfaz("eth0", "10.0.0.1/24")
    assert r2.ruta("192.0.2.1") is None

    # La red de pruebas: a — r1 — r2 — r3 — b
    def montar(mtu_r2_r3=1500):
        red = Red()
        a = Maquina("a", "10.0.1.10/24", "10.0.1.1")
        b = Maquina("b", "10.0.2.20/24", "10.0.2.1")
        r1, r2, r3 = Router("r1"), Router("r2"), Router("r3")
        r1.agregar_interfaz("eth0", "10.0.1.1/24")
        r1.agregar_interfaz("eth1", "10.0.12.1/30")
        r1.agregar_ruta("10.0.2.0/24", "eth1")
        r1.agregar_ruta("10.0.23.0/30", "eth1")
        r2.agregar_interfaz("eth0", "10.0.12.2/30")
        r2.agregar_interfaz("eth1", "10.0.23.1/30")
        r2.agregar_ruta("10.0.1.0/24", "eth0")
        r2.agregar_ruta("10.0.2.0/24", "eth1")
        r3.agregar_interfaz("eth0", "10.0.23.2/30")
        r3.agregar_interfaz("eth1", "10.0.2.1/24")
        r3.agregar_ruta("10.0.0.0/8", "eth0")
        red.conectar(a, "eth0", r1, "eth0")
        red.conectar(r1, "eth1", r2, "eth0")
        red.conectar(r2, "eth1", r3, "eth0", mtu=mtu_r2_r3)
        red.conectar(r3, "eth1", b, "eth0")
        return red, a, b, r1, r2, r3

    # Etapa 3: reenviar
    red, a, b, r1, r2, r3 = montar()
    a.enviar(construir_ipv4("10.0.1.10", "10.0.2.20", 17, b"datos", ttl=64))
    red.ejecutar()
    assert len(b.recibidos) == 1, "el paquete no llega de a a b"
    llegado = b.recibidos[0]
    assert llegado["ttl"] == 61 and llegado["carga"] == b"datos", "cada router resta 1 al TTL"
    red.entregar(r1, "eth0", bytes(roto))
    red.ejecutar()
    assert r1.descartes["checksum"] == 1 and len(b.recibidos) == 1

    # Etapa 4: ICMP
    a.ping("10.0.2.20", secuencia=7)
    red.ejecutar()
    respuesta = a.recibidos[-1]
    tipo, codigo, resto, datos = icmp(respuesta)
    assert (tipo, codigo, respuesta["origen"]) == (0, 0, "10.0.2.20"), "b debe contestar al ping"
    assert struct.unpack("!H", resto[2:])[0] == 7
    a.ping("10.0.12.2")
    red.ejecutar()
    assert icmp(a.recibidos[-1])[0] == 0 and a.recibidos[-1]["origen"] == "10.0.12.2"
    a.ping("10.0.2.20", ttl=2, secuencia=8)
    red.ejecutar()
    error = a.recibidos[-1]
    tipo, codigo, _, datos = icmp(error)
    assert (tipo, codigo) == (11, 0), "TTL agotado: tiempo excedido"
    assert error["origen"] == "10.0.12.2", "lo envía r2, con la IP de la interfaz por la que llegó"
    assert len(datos) == 28, "cabecera original + 8 bytes de sus datos (RFC 792)"
    assert ipaddress.ip_address(datos[16:20]) == ipaddress.ip_address("10.0.2.20")
    assert datos[9] == 1 and datos[20] == 8 and struct.unpack("!H", datos[26:28])[0] == 8
    assert r2.descartes["ttl"] == 1
    a.ping("10.0.99.9")
    red.ejecutar()
    tipo, codigo, _, _ = icmp(a.recibidos[-1])
    assert (tipo, codigo, a.recibidos[-1]["origen"]) == (3, 0, "10.0.1.1"), "sin ruta: red inalcanzable"
    assert r1.descartes["sin_ruta"] == 1

    # Etapa 5: traceroute
    assert traceroute(red, a, "10.0.2.20") == ["10.0.1.1", "10.0.12.2", "10.0.23.2", "10.0.2.20"]
    assert traceroute(red, b, "10.0.1.10") == ["10.0.2.1", "10.0.23.1", "10.0.12.1", "10.0.1.10"]
    r2.responde_icmp = False
    assert traceroute(red, a, "10.0.2.20") == ["10.0.1.1", None, "10.0.23.2", "10.0.2.20"]
    assert traceroute(red, a, "10.0.2.20", max_saltos=2) == ["10.0.1.1", None]

    # Etapa 6 (opcional): fragmentación
    if fragmentacion:
        red, a, b, r1, r2, r3 = montar(mtu_r2_r3=600)
        carga = bytes(range(200)) * 7
        a.enviar(construir_ipv4("10.0.1.10", "10.0.2.20", 17, carga, ident=42))
        red.ejecutar()
        trozos = [parsear_ipv4(x) for emisor, interfaz, x in red.traza if (emisor, interfaz) == ("r2", "eth1")]
        assert len(trozos) == 3 and all(t["longitud"] <= 600 for t in trozos)
        assert all(t["desplazamiento"] % 8 == 0 and t["ident"] == 42 for t in trozos)
        assert [t["mf"] for t in trozos] == [True, True, False]
        assert len(b.recibidos) == 1 and b.recibidos[0]["carga"] == carga, "b debe reensamblar"
        a.enviar(construir_ipv4("10.0.1.10", "10.0.2.20", 17, carga, df=True))
        red.ejecutar()
        tipo, codigo, resto, _ = icmp(a.recibidos[-1])
        assert (tipo, codigo, a.recibidos[-1]["origen"]) == (3, 4, "10.0.12.2")
        assert struct.unpack("!H", resto[2:])[0] == 600, "fragmentation needed lleva la MTU"
        assert len(b.recibidos) == 1
    return "todas las pruebas superadas"
```

## Etapa 1: construir y parsear la cabecera IPv4

La cabecera es la del capítulo 5: versión e IHL en el primer byte (`0x45` para una cabecera sin opciones), DSCP/ECN, longitud total, identificación, *flags* y desplazamiento en 16 bits, TTL, protocolo, checksum y las dos direcciones. Con `struct` es una línea: `"!BBHHHBBH4s4s"`. El `!` es el orden de red (*big-endian*, capítulo 4), y `ipaddress.ip_address(texto).packed` te da los 4 bytes de cada dirección.

El checksum de la cabecera se calcula con el campo checksum a cero y después se coloca en su sitio. Para verificarlo al recibir, no hace falta extraerlo y compararlo: el checksum de una cabecera correcta, **con** su checksum dentro, da 0. Eso es lo que comprueban las pruebas.

<details class="ej" markdown="1">
<summary>Pista: el checksum de internet paso a paso</summary>

Trata los datos como una secuencia de números de 16 bits *big-endian* (si la longitud es impar, añade un byte a cero al final), súmalos todos, y luego «pliega» los acarreos: mientras la suma no quepa en 16 bits, suma la parte alta a la baja (`(total & 0xFFFF) + (total >> 16)`). Al final, el complemento a uno: `~total & 0xFFFF`. Es la suma en complemento a uno del RFC 1071; el `& 0xFFFF` es necesario porque `~` en Python da un entero negativo. La prueba usa el ejemplo del propio RFC: los bytes `00 01 f2 03 f4 f5 f6 f7` suman `ddf2` y el checksum es `220d`.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿cómo meto DF, MF y el desplazamiento en 16 bits?</summary>

El bit más alto está reservado, el siguiente es DF (*Don't Fragment*), el siguiente MF (*More Fragments*) y los 13 restantes son el desplazamiento **en unidades de 8 bytes**: `(df << 14) | (mf << 13) | (desplazamiento // 8)`. Al parsear, al revés: `bool(flags & 0x4000)`, `bool(flags & 0x2000)` y `(flags & 0x1FFF) * 8`. Por eso los fragmentos, salvo el último, tienen que llevar una carga múltiplo de 8: con 13 bits no se podría describir cualquier posición de un paquete de hasta 65.535 bytes.
</details>

## Etapa 2: la tabla de rutas

Cada router guarda una lista de pares `(red, interfaz)`. Las redes de sus propias interfaces son **rutas directas**: si el router tiene `10.0.12.1/30` en `eth1`, todo `10.0.12.0/30` está al otro lado de `eth1`, sin configurar nada más. Las demás se añaden con `agregar_ruta`, incluida la ruta por defecto `0.0.0.0/0`.

Para decidir, el router se queda con todas las rutas cuya red contiene el destino y elige la de **prefijo más largo** (capítulo 7): `172.16.5.9` encaja en `0.0.0.0/0`, en `172.16.0.0/12` y en `172.16.5.0/24`, y gana la última por ser la más específica. Si no encaja ninguna, `None`.

<details class="ej" markdown="1">
<summary>Pista: el prefijo más largo en una línea</summary>

`ipaddress` ya sabe si una dirección está en una red (`direccion in red`) y cuál es la longitud del prefijo (`red.prefixlen`). Haz la lista de `(red.prefixlen, interfaz)` de las rutas que encajan y quédate con el máximo. Los routers de verdad no recorren una lista: usan un *trie* (un árbol por bits del destino) o memoria TCAM, que compara con todas las rutas a la vez en hardware.
</details>

## Etapa 3: reenviar

Un router que recibe un paquete por una interfaz hace, en este orden:

1. **Parsear y verificar**. Si el checksum está mal, descartar en silencio (`descartes["checksum"] += 1`): no se avisa a nadie, porque no te puedes fiar de ningún campo, tampoco del origen.
2. Si el destino es una de **sus** direcciones, el paquete es para él (en la etapa 4, contestará a los *ping*).
3. Si el TTL es 1 o menos, no puede reenviarlo: al restarle 1 llegaría a 0 (en la etapa 4, avisará).
4. Buscar la ruta. Si no hay, descartar (`"sin_ruta"`).
5. Restar 1 al TTL, **recalcular el checksum** y transmitirlo por la interfaz de salida.

La `Red` es una cola: `transmitir` deja el paquete a la entrada del otro extremo y `ejecutar` los va sacando y llamando a `recibir` del nodo correspondiente, todo en el mismo bucle, sin hilos.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué recalcular el checksum en cada salto?</summary>

Porque el checksum cubre toda la cabecera, TTL incluido: si cambias el TTL y no lo recalculas, el siguiente router verá un checksum incorrecto y descartará el paquete. Para recalcularlo, pon a cero los bytes 10 y 11, calcula el checksum de la cabecera y escríbelo en su sitio. Los routers reales no recalculan desde cero: como solo ha cambiado un campo, el RFC 1624 permite actualizar el checksum de forma incremental con unas pocas operaciones. Es uno de los motivos por los que IPv6 eliminó el checksum de la cabecera (capítulo 9).
</details>

<details class="ej" markdown="1">
<summary>Pista: la red se queda colgada o no termina nunca</summary>

Si dos routers se apuntan mutuamente para un destino, el paquete rebota entre ellos hasta que el TTL lo mata: justo para eso existe el TTL (capítulo 7). Si tu red no termina, probablemente no estás restando el TTL o no compruebas que haya llegado a 1. Pon un límite de pasos en `ejecutar` y lanza una excepción si se supera: un bucle infinito se convierte así en un error con mensaje.
</details>

## Etapa 4: ICMP, eco y «tiempo excedido»

Un mensaje ICMP (RFC 792) va dentro de un paquete IP con protocolo 1. Su cabecera mide 8 bytes: tipo, código, checksum (calculado sobre **todo** el mensaje ICMP, no solo la cabecera) y 4 bytes cuyo significado depende del tipo. Necesitas tres tipos:

| Tipo | Código | Mensaje | Los 4 bytes | Datos |
|---|---|---|---|---|
| 8 / 0 | 0 | Petición / respuesta de eco | identificador y secuencia | se copian tal cual |
| 11 | 0 | Tiempo excedido (TTL agotado) | a cero | cabecera IP original + 8 bytes |
| 3 | 0 | Destino inalcanzable: red | a cero | cabecera IP original + 8 bytes |

Una máquina o un router que recibe una petición de eco dirigida a él responde con una respuesta de eco, con origen y destino intercambiados y los mismos identificador, secuencia y datos. Un router que descarta un paquete por TTL o por falta de ruta envía al **origen** del paquete un error con la cabecera original y los primeros 8 bytes de su carga: así el emisor sabe a qué paquete se refiere (8 bytes bastan para los puertos de TCP y UDP, o para el identificador y la secuencia de un eco). El error sale con la dirección de la interfaz **por la que llegó** el paquete, que es la que verás en `traceroute`.

<details class="ej" markdown="1">
<summary>Pista: ¿hay casos en que no se debe enviar un error ICMP?</summary>

Sí, y son importantes (RFC 1122 y RFC 1812): nunca se envía un error ICMP en respuesta a otro error ICMP, porque dos routers con un problema podrían bombardearse con errores sobre errores para siempre. Tampoco por un fragmento que no sea el primero (no tiene las cabeceras de transporte), ni por paquetes con origen de *broadcast*. Las respuestas a un eco no son errores, así que una respuesta de eco que agota su TTL sí provoca un «tiempo excedido». Además, los routers reales limitan cuántos errores ICMP generan por segundo, y por eso a veces ves `* * *` en un traceroute aunque el paquete haya pasado (capítulo 7).
</details>

<details class="ej" markdown="1">
<summary>Pista: el router no sabe por qué interfaz devolver el error</summary>

No necesita saberlo de antemano: construye un paquete IP nuevo, con origen en la dirección de la interfaz de entrada y destino en el origen del paquete descartado, y lo envía como cualquier otro paquete propio, buscando la ruta en su tabla. Si a la vuelta hace falta otro router, ese lo reenvía como cualquier paquete. Por eso la lógica de «enviar un paquete propio» (buscar ruta y transmitir) conviene tenerla en una clase base común a `Router` y `Maquina`.
</details>

## Etapa 5: `traceroute`

Con la etapa 4 hecha, `traceroute` es un bucle: envía un eco con TTL 1, ejecuta la red y mira qué ha llegado. Un «tiempo excedido» te dice quién es el primer salto. Después, TTL 2, y así hasta que llegue una respuesta de eco (has alcanzado el destino), un destino inalcanzable (no se puede seguir) o se acaben los saltos. Si para un TTL no llega nada, ese salto es `None`: el `* * *` de la herramienta real. Las pruebas lo provocan con un router que tiene `responde_icmp = False`, como los que filtran ICMP en internet.

El `traceroute` de Linux envía por defecto datagramas UDP a puertos altos y reconoce el final porque el destino devuelve un «puerto inalcanzable»; `traceroute -I` usa ecos ICMP, como el tuyo, y `tcptraceroute`, segmentos SYN. La idea es la misma en los tres: el TTL creciente.

<details class="ej" markdown="1">
<summary>Pista: ¿cómo sé qué respuesta corresponde a cada sonda?</summary>

En la simulación es fácil: `ejecutar` procesa todo antes de volver, así que basta con mirar los paquetes que se han añadido a `recibidos` desde que enviaste la sonda. La herramienta real no tiene ese lujo: las respuestas llegan cuando llegan, desordenadas o nunca, así que las empareja por el contenido. En un eco, por el identificador y la secuencia que viajan dentro de la cabecera original en el «tiempo excedido»; en UDP, por el puerto de destino de esos 8 bytes. Por eso el RFC exige incluirlos.
</details>

## Etapa 6 (opcional): fragmentar

Si el paquete no cabe en la MTU del enlace de salida, el router tiene dos opciones según el bit DF (capítulo 7):

- **DF a 1**: descartarlo y enviar al origen un destino inalcanzable de tipo 3, código 4, *fragmentation needed*, con la MTU del siguiente salto en los 2 últimos de los 4 bytes de «resto» (RFC 1191). Así funciona el *Path MTU Discovery*.
- **DF a 0**: partir la carga en fragmentos que quepan, cada uno con su cabecera completa, el **mismo** identificador, el desplazamiento de su trozo y MF a 1 en todos salvo el último.

El destino es quien reensambla: guarda los fragmentos por `(origen, ident, protocolo)` hasta tenerlos todos y entonces entrega el paquete completo. Los routers intermedios nunca reensamblan.

<details class="ej" markdown="1">
<summary>Pista: ¿cuánto cabe en cada fragmento?</summary>

La MTU incluye la cabecera, así que caben `mtu - 20` bytes de carga, redondeados **hacia abajo** a múltiplo de 8, porque el desplazamiento se mide en unidades de 8 bytes. Con MTU 600: 580 se queda en 576. Una carga de 1.400 bytes da tres fragmentos: 576, 576 y 248. Si refragmentas un fragmento (puede pasar si hay otro enlace aún más pequeño), suma el desplazamiento que ya traía y conserva su MF: el último trozo de un fragmento intermedio sigue teniendo MF a 1.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿cómo sé que tengo todos los fragmentos?</summary>

El último fragmento (MF a 0) te da la longitud total: su desplazamiento más el tamaño de su carga. Recorre desde el desplazamiento 0: si hay un fragmento en esa posición, añade su carga y avanza su longitud; si falta alguno, aún no está completo. Los fragmentos pueden llegar desordenados, y en internet algunos no llegan nunca: los sistemas reales descartan lo pendiente tras un temporizador (en Linux, `ipfrag_time`, 30 s) y limitan la memoria dedicada a reensamblar, porque los fragmentos son un vector clásico de ataques.
</details>

## Para ir más allá

- **Checksum incremental**: implementa la actualización del RFC 1624 al restar el TTL y comprueba que da lo mismo que recalcular.
- **Enlaces compartidos y ARP**: sustituye los enlaces punto a punto por segmentos con varias máquinas y añade un ARP mínimo (capítulo 6), de modo que la ruta tenga un siguiente salto además de la interfaz.
- **Puerto inalcanzable**: haz que las máquinas respondan a UDP sin escuchar con un tipo 3, código 3, y escribe el `traceroute` clásico con UDP.
- **Enrutamiento dinámico**: que los routers se intercambien sus tablas cada cierto número de pasos (un protocolo de vector de distancias, como RIP) en lugar de configurarlas a mano, y observa qué pasa al cortar un enlace.

## Solución

<details class="ej" markdown="1">
<summary>Ver una solución completa (intenta antes hacerlo tú)</summary>

```python
import ipaddress
import struct
from collections import deque


def checksum(datos):
    if len(datos) % 2:
        datos += b"\x00"
    total = sum(struct.unpack(f"!{len(datos) // 2}H", datos))
    while total >> 16:
        total = (total & 0xFFFF) + (total >> 16)
    return ~total & 0xFFFF


def construir_ipv4(origen, destino, protocolo, carga, ttl=64, ident=0,
                   df=False, mf=False, desplazamiento=0):
    flags = (df << 14) | (mf << 13) | (desplazamiento // 8)
    cabecera = struct.pack("!BBHHHBBH4s4s", 0x45, 0, 20 + len(carga), ident, flags,
                           ttl, protocolo, 0, ipaddress.ip_address(origen).packed,
                           ipaddress.ip_address(destino).packed)
    suma = checksum(cabecera)
    return cabecera[:10] + struct.pack("!H", suma) + cabecera[12:] + carga


def parsear_ipv4(paquete):
    if len(paquete) < 20:
        raise ValueError("paquete demasiado corto")
    (vihl, _, longitud, ident, flags, ttl, protocolo, suma,
     origen, destino) = struct.unpack("!BBHHHBBH4s4s", paquete[:20])
    ihl = (vihl & 0x0F) * 4
    if vihl >> 4 != 4 or ihl < 20 or longitud < ihl or longitud > len(paquete):
        raise ValueError("cabecera IPv4 no válida")
    if checksum(paquete[:ihl]) != 0:
        raise ValueError("checksum incorrecto")
    return {
        "version": 4, "ihl": ihl, "longitud": longitud, "ident": ident,
        "df": bool(flags & 0x4000), "mf": bool(flags & 0x2000),
        "desplazamiento": (flags & 0x1FFF) * 8, "ttl": ttl, "protocolo": protocolo,
        "checksum": suma, "origen": str(ipaddress.ip_address(origen)),
        "destino": str(ipaddress.ip_address(destino)),
        "cabecera": paquete[:ihl], "carga": paquete[ihl:longitud],
    }


def mensaje_icmp(tipo, codigo, resto, datos=b""):
    sin_suma = struct.pack("!BBH", tipo, codigo, 0) + resto + datos
    return sin_suma[:2] + struct.pack("!H", checksum(sin_suma)) + sin_suma[4:]


class Red:
    def __init__(self):
        self.enlaces = {}         # (nodo, interfaz) -> (otro nodo, su interfaz, mtu)
        self.cola = deque()
        self.traza = []           # (emisor, interfaz, paquete) de todo lo enviado

    def conectar(self, nodo_a, interfaz_a, nodo_b, interfaz_b, mtu=1500):
        self.enlaces[(nodo_a, interfaz_a)] = (nodo_b, interfaz_b, mtu)
        self.enlaces[(nodo_b, interfaz_b)] = (nodo_a, interfaz_a, mtu)
        nodo_a.red = nodo_b.red = self

    def mtu(self, nodo, interfaz):
        return self.enlaces[(nodo, interfaz)][2]

    def transmitir(self, nodo, interfaz, paquete):
        self.traza.append((nodo.nombre, interfaz, paquete))
        otro, su_interfaz, mtu = self.enlaces[(nodo, interfaz)]
        if len(paquete) <= mtu:            # lo que no cabe se pierde, como en un cable
            self.cola.append((otro, su_interfaz, paquete))

    def entregar(self, nodo, interfaz, paquete):
        self.cola.append((nodo, interfaz, paquete))

    def ejecutar(self, max_pasos=10_000):
        for _ in range(max_pasos):
            if not self.cola:
                return
            nodo, interfaz, paquete = self.cola.popleft()
            nodo.recibir(interfaz, paquete)
        raise RuntimeError("la red no se calma: ¿un bucle de enrutamiento?")


class Nodo:
    def __init__(self, nombre):
        self.nombre = nombre
        self.red = None
        self.interfaces = {}      # nombre -> IPv4Interface
        self.rutas = []           # (red, interfaz)
        self.ident = 0
        self.descartes = {"checksum": 0, "sin_ruta": 0, "ttl": 0}
        self.responde_icmp = True

    def agregar_interfaz(self, nombre, cidr):
        interfaz = ipaddress.ip_interface(cidr)
        self.interfaces[nombre] = interfaz
        self.rutas.append((interfaz.network, nombre))

    def agregar_ruta(self, prefijo, interfaz):
        self.rutas.append((ipaddress.ip_network(prefijo), interfaz))

    def ruta(self, destino):
        destino = ipaddress.ip_address(destino)
        validas = [(red.prefixlen, interfaz) for red, interfaz in self.rutas if destino in red]
        return max(validas)[1] if validas else None

    def es_mia(self, direccion):
        return any(str(i.ip) == direccion for i in self.interfaces.values())

    def nuevo_ident(self):
        self.ident = (self.ident + 1) & 0xFFFF
        return self.ident

    def enviar(self, paquete):
        datos = parsear_ipv4(paquete)
        interfaz = self.ruta(datos["destino"])
        if interfaz is None:
            self.descartes["sin_ruta"] += 1
            return
        self.salir(interfaz, paquete, datos)

    def salir(self, interfaz, paquete, datos):
        mtu = self.red.mtu(self, interfaz)
        if len(paquete) <= mtu:
            self.red.transmitir(self, interfaz, paquete)
        elif datos["df"]:
            self.error_icmp(datos, 3, 4, struct.pack("!HH", 0, mtu))
        else:
            for trozo in fragmentar(datos, mtu):
                self.red.transmitir(self, interfaz, trozo)

    def error_icmp(self, original, tipo, codigo, resto=b"\x00" * 4, entrada=None):
        es_error_icmp = original["protocolo"] == 1 and original["carga"][:1] not in (b"\x00", b"\x08")
        if not self.responde_icmp or es_error_icmp or original["desplazamiento"]:
            return              # nunca por otro error ICMP ni por fragmentos que no sean el primero
        if entrada is None:
            entrada = self.ruta(original["origen"])
        mensaje = mensaje_icmp(tipo, codigo, resto, original["cabecera"] + original["carga"][:8])
        origen = str(self.interfaces[entrada].ip)
        self.enviar(construir_ipv4(origen, original["origen"], 1, mensaje, ident=self.nuevo_ident()))

    def para_mi(self, datos):
        if datos["protocolo"] == 1 and datos["carga"][:1] == b"\x08" and self.responde_icmp:
            resto = datos["carga"][4:8]
            respuesta = mensaje_icmp(0, 0, resto, datos["carga"][8:])
            self.enviar(construir_ipv4(datos["destino"], datos["origen"], 1, respuesta,
                                       ident=self.nuevo_ident()))


def fragmentar(datos, mtu):
    tamano = (mtu - datos["ihl"]) // 8 * 8
    carga = datos["carga"]
    trozos = []
    for inicio in range(0, len(carga), tamano):
        parte = carga[inicio:inicio + tamano]
        ultimo = inicio + tamano >= len(carga)
        trozos.append(construir_ipv4(datos["origen"], datos["destino"], datos["protocolo"], parte,
                                     ttl=datos["ttl"], ident=datos["ident"],
                                     mf=datos["mf"] or not ultimo,
                                     desplazamiento=datos["desplazamiento"] + inicio))
    return trozos


class Router(Nodo):
    def recibir(self, interfaz, paquete):
        try:
            datos = parsear_ipv4(paquete)
        except ValueError:
            self.descartes["checksum"] += 1
            return
        if self.es_mia(datos["destino"]):
            self.para_mi(datos)
            return
        if datos["ttl"] <= 1:
            self.descartes["ttl"] += 1
            self.error_icmp(datos, 11, 0, entrada=interfaz)
            return
        salida = self.ruta(datos["destino"])
        if salida is None:
            self.descartes["sin_ruta"] += 1
            self.error_icmp(datos, 3, 0, entrada=interfaz)
            return
        nuevo = bytearray(paquete[:datos["longitud"]])
        nuevo[8] -= 1                                  # TTL
        nuevo[10:12] = b"\x00\x00"
        nuevo[10:12] = struct.pack("!H", checksum(bytes(nuevo[:datos["ihl"]])))
        datos["ttl"] -= 1
        self.salir(salida, bytes(nuevo), datos)


class Maquina(Nodo):
    def __init__(self, nombre, cidr, puerta):
        super().__init__(nombre)
        self.agregar_interfaz("eth0", cidr)
        self.agregar_ruta("0.0.0.0/0", "eth0")         # todo lo demás, a la puerta de enlace
        self.puerta = puerta
        self.direccion = str(self.interfaces["eth0"].ip)
        self.recibidos = []
        self.fragmentos = {}

    def recibir(self, interfaz, paquete):
        try:
            datos = parsear_ipv4(paquete)
        except ValueError:
            self.descartes["checksum"] += 1
            return
        if datos["destino"] != self.direccion:
            return
        if datos["mf"] or datos["desplazamiento"]:
            datos = self.reensamblar(datos)
            if datos is None:
                return
        self.recibidos.append(datos)
        self.para_mi(datos)

    def reensamblar(self, datos):
        clave = (datos["origen"], datos["ident"], datos["protocolo"])
        partes = self.fragmentos.setdefault(clave, {})
        partes[datos["desplazamiento"]] = datos
        ultimo = next((p for p in partes.values() if not p["mf"]), None)
        if ultimo is None:
            return None
        total = ultimo["desplazamiento"] + len(ultimo["carga"])
        carga, posicion = b"", 0
        while posicion < total:
            if posicion not in partes:
                return None                            # falta un trozo
            carga += partes[posicion]["carga"]
            posicion += len(partes[posicion]["carga"])
        del self.fragmentos[clave]
        completo = construir_ipv4(datos["origen"], datos["destino"], datos["protocolo"], carga,
                                  ttl=datos["ttl"], ident=datos["ident"])
        return parsear_ipv4(completo)

    def ping(self, destino, ttl=64, secuencia=1, ident=0x4D49):
        mensaje = mensaje_icmp(8, 0, struct.pack("!HH", ident, secuencia), b"abcdefgh")
        self.enviar(construir_ipv4(self.direccion, destino, 1, mensaje, ttl=ttl,
                                   ident=self.nuevo_ident()))


def traceroute(red, maquina, destino, max_saltos=16):
    saltos = []
    for ttl in range(1, max_saltos + 1):
        antes = len(maquina.recibidos)
        maquina.ping(destino, ttl=ttl, secuencia=ttl)
        red.ejecutar()
        respuesta = None
        for datos in maquina.recibidos[antes:]:
            if datos["protocolo"] == 1 and datos["carga"][0] in (0, 3, 11):
                respuesta = datos
        saltos.append(None if respuesta is None else respuesta["origen"])
        if respuesta is not None and respuesta["carga"][0] in (0, 3):
            break                                      # llegamos, o no se puede llegar
    return saltos

print(comprobar(checksum, construir_ipv4, parsear_ipv4, Red, Router, Maquina, traceroute))  # => todas las pruebas superadas
```

Detalles que merece la pena mirar:

- **Una clase base para los dos**. `Router` y `Maquina` comparten interfaces, tabla de rutas, envío de paquetes propios y errores ICMP. Una máquina también tiene tabla de rutas (la red de su interfaz y la ruta por defecto), exactamente como en `ip route` (capítulo 7): la diferencia real entre una máquina y un router es que la máquina **no reenvía** lo que no es para ella.
- **El orden de las comprobaciones en `Router.recibir`**: primero el checksum (si está mal, nada es fiable), luego «¿es para mí?» (un *ping* al router con TTL 1 debe contestarse, no dar tiempo excedido), luego el TTL y por último la ruta.
- **El error ICMP lleva la cabecera tal como llegó** (`original["cabecera"]`), con el TTL que tenía al llegar: es la que el emisor reconocerá.
- **`Red.transmitir` descarta lo que no cabe** en la MTU del enlace. El nodo debería haberlo fragmentado antes; si no lo hace, el paquete se pierde en silencio, que es lo que pasa en un cable real con una trama demasiado grande.
- **`parsear_ipv4` usa la longitud de la cabecera**, no el tamaño de los bytes recibidos, para separar la carga: en Ethernet una trama puede traer relleno al final (capítulo 2), y la longitud total de la cabecera IP es la que manda.
- **El límite de pasos en `Red.ejecutar`** convierte un bucle de enrutamiento mal configurado en una excepción con mensaje, en lugar de un programa colgado.
</details>
