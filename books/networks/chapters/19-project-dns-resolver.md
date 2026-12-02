# Proyecto: un resolutor DNS

En el capítulo 18 viste lo que hace un resolutor recursivo cada vez que pides un nombre: pregunta a un raíz, sigue la referencia hasta el TLD y de ahí al autoritativo, persigue los CNAME y lo guarda todo en caché. En este proyecto lo escribes tú, desde los bytes del mensaje hasta la caché, en Python y solo con la biblioteca estándar, contra servidores autoritativos de juguete que corren en tu máquina. Repasa antes el capítulo 18 (formato del mensaje y compresión), el 12 (UDP) y el 16 (timeouts).

!!! nota "Cómo hacer este proyecto"
    Hazlo **sin IA**. Cada etapa tiene pistas plegadas: ábrelas solo si llevas más de 15 minutos atascado. La solución completa está al final, también plegada. Puedes preguntar dudas de conceptos con el botón de cada sección, pero escribe tú el código. Prohibido usar `socket.getaddrinfo`, `dnspython` o cualquier biblioteca de DNS: la gracia es hablar el protocolo a mano.

## Qué vas a construir

Cuatro funciones, una excepción y una clase:

- `construir_consulta(nombre, tipo, ident, recursion=False) -> bytes`: la consulta completa. Sin recursión por defecto: un resolutor iterativo no la pide.
- `parsear_mensaje(datos) -> dict`: con `id`, `flags`, `rcode`, `preguntas` (lista de `(nombre, tipo, clase)`) y `respuestas`, `autoridad` y `adicional` (listas de `(nombre, tipo, ttl, valor)`). Nombres en minúsculas y sin punto final; el valor es la IP como texto para A y AAAA, el nombre para NS y CNAME, y los bytes para el resto. Un mensaje mal formado lanza `ValueError`.
- `consultar(servidor, nombre, tipo, timeout=1.0, reintentos=2) -> dict`: pregunta por UDP a `servidor` (`(ip, puerto)`) y reintenta si no llega la respuesta; si no llega nunca, `TimeoutError`.
- `ErrorDNS(mensaje, rcode=2)`: una excepción con un atributo `rcode` (3 para NXDOMAIN).
- `Resolutor(raices, puerto, reloj=time.monotonic, timeout=1.0)`, con `resolver(nombre, tipo=1) -> list[str]`: la resolución iterativa con CNAME y caché. Devuelve la lista de valores (vacía si el nombre existe pero no tiene ese tipo) o lanza `ErrorDNS`.

```py
>>> res = Resolutor(["127.0.0.2"], puerto)
>>> res.resolver("www.ejemplo.prueba")
['192.0.2.10']
>>> res.resolver("cdn.ejemplo.prueba")          # CNAME a otra zona
['198.51.100.7']
>>> res.resolver("noexiste.ejemplo.prueba")
Traceback (most recent call last):
  ...
ErrorDNS: noexiste.ejemplo.prueba: no existe
```

El parámetro `puerto` es una concesión a las pruebas: un resolutor real usa siempre el 53, que en Linux pide privilegios (capítulo 12).

## Las pruebas

Las pruebas montan un internet en miniatura. Toda la red `127.0.0.0/8` es loopback en Linux (capítulo 5), así que cada servidor tiene su propia IP, todos en el mismo puerto efímero, y las IPs del *glue* son direcciones de verdad:

| IP | Papel | Zonas |
|---|---|---|
| `127.0.0.2` | raíz | delega `prueba` en `a.nic.prueba` (con *glue*) |
| `127.0.0.3` | TLD | `prueba`: delega `ejemplo.prueba` y `proveedor.prueba` con *glue*, y `cliente.prueba` en `dns.proveedor.prueba` **sin** *glue* |
| `127.0.0.4` | autoritativo | `ejemplo.prueba` (A, varios A, CNAME en la zona y hacia fuera, un bucle de CNAME) y `proveedor.prueba` |
| `127.0.0.5` | autoritativo | `cliente.prueba` (`tienda`, con TTL de 60 s) |
| `127.0.0.6–8` | trampas | uno pierde la primera consulta, otro manda antes una respuesta falsa con otro ID, otro no contesta nunca |

Responden como los de verdad: AA cuando la respuesta es suya, una referencia (NS en autoridad, *glue* en adicional) cuando el nombre está delegado, NXDOMAIN con el SOA cuando no existe, y **nombres comprimidos** siempre. Si un CNAME apunta dentro de su zona, incluyen también el destino; si apunta fuera, solo el CNAME.

Copia el bloque y llama a `comprobar(construir_consulta, parsear_mensaje, consultar, Resolutor, ErrorDNS)`. En macOS, `127.0.0.2` y siguientes no existen hasta que las añades con `sudo ifconfig lo0 alias 127.0.0.2` (hasta la 8). Y si tu parser no se protege de los bucles de punteros, la etapa 2 **se colgará** en vez de fallar.

```python
import socket
import struct
import threading
import time


def es_sub(nombre, zona):
    return zona == "" or nombre == zona or nombre.endswith("." + zona)


class ServidorJuguete:
    """Servidor DNS autoritativo de juguete: UDP, compresión de nombres y referencias."""

    def __init__(self, ip, zonas, pierde=0, suplanta=False):
        self.ip, self.zonas = ip, zonas
        self.pierde, self.suplanta = pierde, suplanta
        self.consultas = 0
        self.sock = None

    def arrancar(self, puerto):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            self.sock.bind((self.ip, puerto))
        except OSError:
            self.sock.close()
            raise
        self.sock.settimeout(0.05)
        self.parado = threading.Event()
        self.hilo = threading.Thread(target=self._bucle, daemon=True)
        self.hilo.start()

    def parar(self):
        self.parado.set()
        self.hilo.join(timeout=5)
        self.sock.close()

    def _bucle(self):
        while not self.parado.is_set():
            try:
                datos, cliente = self.sock.recvfrom(4096)
            except TimeoutError:
                continue
            self.consultas += 1
            if self.consultas <= self.pierde:
                continue                                 # simula un paquete perdido
            try:
                respuesta = self._responder(datos)
            except (IndexError, struct.error, UnicodeDecodeError):
                continue
            if self.suplanta:                            # antes, una falsa con otro ID
                falsa = bytearray(respuesta)
                falsa[0] ^= 0xFF
                falsa[-4:] = socket.inet_aton("203.0.113.66")
                self.sock.sendto(bytes(falsa), cliente)
            self.sock.sendto(respuesta, cliente)

    @staticmethod
    def _nombre(m, tabla, nombre):                       # codifica comprimiendo sufijos
        etiquetas = nombre.split(".") if nombre else []
        for i in range(len(etiquetas)):
            sufijo = ".".join(etiquetas[i:])
            if sufijo in tabla:
                m += struct.pack("!H", 0xC000 | tabla[sufijo])
                return
            tabla[sufijo] = len(m)
            m += bytes([len(etiquetas[i])]) + etiquetas[i].encode()
        m.append(0)

    def _rr(self, m, tabla, nombre, tipo, ttl, valor):
        self._nombre(m, tabla, nombre)
        m += struct.pack("!HHIH", tipo, 1, ttl, 0)
        inicio = len(m)
        if tipo == 1:
            m += socket.inet_aton(valor)
        elif tipo in (2, 5):
            self._nombre(m, tabla, valor)
        elif tipo == 6:
            self._nombre(m, tabla, valor[0])
            self._nombre(m, tabla, valor[1])
            m += struct.pack("!5I", *valor[2:])
        struct.pack_into("!H", m, inicio - 2, len(m) - inicio)

    def _responder(self, datos):
        ident, flags = struct.unpack_from("!HH", datos)
        etiquetas, pos = [], 12
        while datos[pos]:
            etiquetas.append(datos[pos + 1:pos + 1 + datos[pos]].decode().lower())
            pos += 1 + datos[pos]
        qnombre = ".".join(etiquetas)
        qtipo = struct.unpack_from("!H", datos, pos + 1)[0]
        resp, aut, adi, rcode, aa = [], [], [], 0, 0x0400
        apices = [z for z in self.zonas if es_sub(qnombre, z)]
        if not apices:
            rcode, aa = 5, 0                             # REFUSED: no es su zona
        else:
            apice = max(apices, key=len)
            zona = self.zonas[apice]
            regs, deleg = zona["registros"], zona.get("delegaciones", {})
            cortes = [c for c in deleg if es_sub(qnombre, c)]
            if cortes:                                   # referencia hacia la zona hija
                corte, aa = max(cortes, key=len), 0
                for ns in deleg[corte]:
                    aut.append((corte, 2, 86400, ns))
                    adi += [(ns, 1, ttl, ip) for ttl, ip in regs.get((ns, 1), [])]
            else:
                nombre = qnombre
                for _ in range(8):                       # sigue los CNAME de su zona
                    if (nombre, qtipo) in regs:
                        resp += [(nombre, qtipo, t, v) for t, v in regs[(nombre, qtipo)]]
                    elif (nombre, 5) in regs and qtipo != 5:
                        ttl, destino = regs[(nombre, 5)][0]
                        resp.append((nombre, 5, ttl, destino))
                        if es_sub(destino, apice):
                            nombre = destino
                            continue
                    elif not any(n == nombre for n, _ in regs) and nombre != apice:
                        rcode = 3                        # NXDOMAIN
                    break
                if not resp or rcode:
                    soa = ("ns." + apice, "admin." + apice, 1, 3600, 600, 86400, 60)
                    aut.append((apice, 6, 60, soa))
        m = bytearray(struct.pack("!6H", ident, 0x8000 | aa | (flags & 0x0100) | rcode,
                                  1, len(resp), len(aut), len(adi)))
        tabla = {}
        self._nombre(m, tabla, qnombre)
        m += struct.pack("!HH", qtipo, 1)
        for rr in resp + aut + adi:
            self._rr(m, tabla, *rr)
        return bytes(m)


def mundo_de_pruebas():
    """Raíz, TLD «prueba» y autoritativos, cada uno en su IP de loopback."""
    raiz = ServidorJuguete("127.0.0.2", {"": {
        "delegaciones": {"prueba": ["a.nic.prueba"]},
        "registros": {("a.nic.prueba", 1): [(172800, "127.0.0.3")]}}})
    tld = ServidorJuguete("127.0.0.3", {"prueba": {
        "delegaciones": {"ejemplo.prueba": ["ns1.ejemplo.prueba"],
                         "proveedor.prueba": ["ns1.proveedor.prueba"],
                         "cliente.prueba": ["dns.proveedor.prueba"]},   # sin glue
        "registros": {("ns1.ejemplo.prueba", 1): [(86400, "127.0.0.4")],
                      ("ns1.proveedor.prueba", 1): [(86400, "127.0.0.4")]}}})
    autoritativo = ServidorJuguete("127.0.0.4", {
        "ejemplo.prueba": {"registros": {
            ("www.ejemplo.prueba", 1): [(300, "192.0.2.10")],
            ("multi.ejemplo.prueba", 1): [(300, "192.0.2.20"), (300, "192.0.2.21")],
            ("web.ejemplo.prueba", 5): [(3600, "www.ejemplo.prueba")],
            ("cdn.ejemplo.prueba", 5): [(3600, "tienda.cliente.prueba")],
            ("bucle1.ejemplo.prueba", 5): [(3600, "bucle2.ejemplo.prueba")],
            ("bucle2.ejemplo.prueba", 5): [(3600, "bucle1.ejemplo.prueba")],
            ("ns1.ejemplo.prueba", 1): [(86400, "127.0.0.4")]}},
        "proveedor.prueba": {"registros": {
            ("dns.proveedor.prueba", 1): [(3600, "127.0.0.5")],
            ("ns1.proveedor.prueba", 1): [(86400, "127.0.0.4")]}}})
    cliente = ServidorJuguete("127.0.0.5", {"cliente.prueba": {"registros": {
        ("tienda.cliente.prueba", 1): [(60, "198.51.100.7")]}}})
    return raiz, tld, autoritativo, cliente


def levantar(servidores):
    """Arranca todos en el mismo puerto efímero (cada uno en su IP) y lo devuelve."""
    for _ in range(20):
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sondeo:
            sondeo.bind(("127.0.0.2", 0))
            puerto = sondeo.getsockname()[1]
        arrancados = []
        try:
            for s in servidores:
                s.arrancar(puerto)
                arrancados.append(s)
            return puerto
        except OSError:
            for s in arrancados:
                s.parar()
    raise OSError("no encuentro un puerto libre en todas las IPs")


def comprobar(construir_consulta, parsear_mensaje, consultar, Resolutor, ErrorDNS):
    # Etapa 1: la consulta
    q = construir_consulta("www.ejemplo.prueba", 1, 0x1234)
    esperado = (b"\x12\x34\x00\x00\x00\x01\x00\x00\x00\x00\x00\x00"
                b"\x03www\x07ejemplo\x06prueba\x00\x00\x01\x00\x01")
    assert q == esperado, q
    assert construir_consulta("www.ejemplo.prueba.", 1, 0x1234) == esperado
    assert construir_consulta("a.b", 28, 1, recursion=True)[2:4] == b"\x01\x00"
    for malo in ("a" * 64 + ".prueba", "a..prueba"):
        try:
            construir_consulta(malo, 1, 1)
            raise AssertionError(f"debería rechazar {malo!r}")
        except ValueError:
            pass

    # Etapa 2: parsear, con compresión, y no colgarse con mensajes maliciosos
    real = bytes.fromhex(
        "1a2b81800001000200000000037777770977696b697065646961036f72670000010001"
        "c00c0005000100001c0700110464796e610977696b696d65646961c01a"
        "c02f00010001000000830004b90f3ae0")
    m = parsear_mensaje(real)
    assert (m["id"], m["flags"], m["rcode"]) == (0x1a2b, 0x8180, 0)
    assert m["preguntas"] == [("www.wikipedia.org", 1, 1)]
    assert m["respuestas"] == [("www.wikipedia.org", 5, 7175, "dyna.wikimedia.org"),
                               ("dyna.wikimedia.org", 1, 131, "185.15.58.224")], m
    assert m["autoridad"] == [] and m["adicional"] == []
    cabecera = struct.pack("!6H", 1, 0x8000, 1, 0, 0, 0)
    for malo in (cabecera + b"\xc0\x0c\x00\x01\x00\x01",        # puntero a sí mismo
                 cabecera + b"\xc0\x0e\xc0\x0c\x00\x01\x00\x01",  # dos que se apuntan
                 real[:50], real[:8]):                           # mensajes cortados
        try:
            parsear_mensaje(malo)
            raise AssertionError(f"debería rechazar {malo!r}")
        except ValueError:
            pass

    raiz, tld, autoritativo, cliente = mundo_de_pruebas()
    perezoso = ServidorJuguete("127.0.0.6", autoritativo.zonas, pierde=1)
    tramposo = ServidorJuguete("127.0.0.7", autoritativo.zonas, suplanta=True)
    mudo = ServidorJuguete("127.0.0.8", {}, pierde=10**9)
    todos = [raiz, tld, autoritativo, cliente, perezoso, tramposo, mudo]
    puerto = levantar(todos)
    try:
        # Etapa 3: UDP con timeout y reintentos
        r = consultar(("127.0.0.4", puerto), "www.ejemplo.prueba", 1)
        assert r["flags"] & 0x0400 and r["respuestas"][0][3] == "192.0.2.10", r
        r = consultar(("127.0.0.6", puerto), "www.ejemplo.prueba", 1, timeout=0.3)
        assert r["respuestas"][0][3] == "192.0.2.10" and perezoso.consultas == 2
        r = consultar(("127.0.0.7", puerto), "www.ejemplo.prueba", 1, timeout=0.5)
        assert r["respuestas"][0][3] == "192.0.2.10", "aceptó una respuesta con otro ID"
        inicio = time.monotonic()
        try:
            consultar(("127.0.0.8", puerto), "x.prueba", 1, timeout=0.2, reintentos=2)
            raise AssertionError("un servidor mudo debería dar TimeoutError")
        except TimeoutError:
            assert 0.5 < time.monotonic() - inicio < 3 and mudo.consultas == 3

        # Etapa 4: resolución iterativa, con y sin glue
        ahora = [1000.0]
        res = Resolutor(["127.0.0.2"], puerto, reloj=lambda: ahora[0], timeout=0.5)
        assert res.resolver("www.ejemplo.prueba") == ["192.0.2.10"]
        assert sorted(res.resolver("multi.ejemplo.prueba")) == ["192.0.2.20", "192.0.2.21"]
        assert res.resolver("tienda.cliente.prueba") == ["198.51.100.7"]
        assert res.resolver("www.ejemplo.prueba", 28) == []             # NODATA
        try:
            res.resolver("noexiste.ejemplo.prueba")
            raise AssertionError("debería dar NXDOMAIN")
        except ErrorDNS as e:
            assert e.rcode == 3

        # Etapa 5: CNAME dentro de la zona, entre zonas y en bucle
        assert res.resolver("web.ejemplo.prueba") == ["192.0.2.10"]
        assert res.resolver("cdn.ejemplo.prueba") == ["198.51.100.7"]
        try:
            res.resolver("bucle1.ejemplo.prueba")
            raise AssertionError("un bucle de CNAME debería dar ErrorDNS")
        except ErrorDNS:
            pass

        # Etapa 6: caché con TTL
        res = Resolutor(["127.0.0.2"], puerto, reloj=lambda: ahora[0], timeout=0.5)
        total = lambda: sum(s.consultas for s in (raiz, tld, autoritativo, cliente))
        res.resolver("www.ejemplo.prueba")
        res.resolver("cdn.ejemplo.prueba")
        antes = total()
        assert res.resolver("www.ejemplo.prueba") == ["192.0.2.10"]
        assert res.resolver("cdn.ejemplo.prueba") == ["198.51.100.7"]
        assert total() == antes, "con la caché no hace falta preguntar"
        ahora[0] += 61                                  # caduca tienda (TTL 60)
        assert res.resolver("cdn.ejemplo.prueba") == ["198.51.100.7"]
        assert total() > antes
        antes = total()
        assert res.resolver("www.ejemplo.prueba") == ["192.0.2.10"]     # TTL 300: sigue
        assert total() == antes
        ahora[0] += 300
        assert res.resolver("www.ejemplo.prueba") == ["192.0.2.10"]
        assert total() > antes
    finally:
        for s in todos:
            s.parar()
    return "todas las pruebas superadas"
```

## Etapa 1: construir la consulta

Una consulta es una cabecera de 12 bytes y una pregunta (capítulo 18): ID, *flags*, cuatro contadores (una pregunta, cero de lo demás), el nombre en etiquetas, el tipo y la clase (1, `IN`). Las pruebas comparan byte a byte con lo esperado, así que no hay margen: orden de red, *flags* a 0 salvo el bit RD (`0x0100`) cuando se pide recursión.

Normaliza el nombre: el DNS no distingue mayúsculas en los nombres (RFC 4343), y `www.ejemplo.prueba.` con punto final es el mismo nombre que sin él. Y valida: una etiqueta vacía (`a..prueba`) o de más de 63 bytes no se puede codificar, porque el byte de longitud tiene dos bits reservados para los punteros.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué 63 y no 255?</summary>

Porque los dos bits altos del byte de longitud distinguen una etiqueta (`00`) de un puntero de compresión (`11`). Con seis bits quedan valores de 0 a 63, y el 0 es el final del nombre. Si dejas pasar una etiqueta de 64 bytes, su longitud (`0x40`) empieza por `01`, un valor reservado, y el servidor descartará la consulta o, peor, la leerá mal. El nombre completo, con sus bytes de longitud y el 0 final, tampoco puede pasar de 255 bytes.
</details>

## Etapa 2: parsear respuestas, compresión incluida

`parsear_mensaje` es lo que más trabajo da. Lee la cabecera, luego `QDCOUNT` preguntas y después tres secciones de registros, cada una con su contador. Para cada registro: nombre, tipo, clase, TTL (32 bits), longitud de los datos y los datos. Los nombres pueden estar comprimidos en cualquier sitio: en el propio registro, en la pregunta y **dentro de los datos** de un NS o un CNAME.

La primera prueba usa los 80 bytes reales de `www.wikipedia.org` del capítulo 18. Las siguientes son mensajes **maliciosos**: un puntero a sí mismo, dos que se apuntan entre sí y mensajes cortados. Un resolutor recibe paquetes de cualquiera, y un parser que se cuelga o revienta con `IndexError` es una denegación de servicio con un solo paquete: todo mensaje mal formado debe acabar en `ValueError`.

<details class="ej" markdown="1">
<summary>Pista: cómo seguir un puntero sin perder el sitio</summary>

Cuando encuentras un puntero, el nombre continúa en otra parte del mensaje, pero **el mensaje** continúa justo después de los dos bytes del puntero. Guarda esa posición la primera vez que saltas (solo la primera: los saltos siguientes ya están dentro de la «otra parte») y devuélvela al terminar. Si no has saltado, el mensaje sigue después del byte 0 final.

El destino son los 14 bits bajos de los dos bytes: `((primero & 0x3F) << 8) | segundo`.
</details>

<details class="ej" markdown="1">
<summary>Pista: dos formas de no entrar en un bucle</summary>

La sencilla: contar saltos y rendirse a partir de un número razonable (un nombre tiene como mucho 127 etiquetas). La elegante: exigir que cada puntero apunte **hacia atrás**, antes de donde empezó el trozo que estás leyendo. RFC 1035 dice que el puntero señala «una aparición anterior», así que un mensaje legítimo lo cumple, y si cada salto retrocede, el recorrido termina. Y comprueba antes de cada lectura que no te sales: `datos[pos]` fuera de rango es un `IndexError`, no un `ValueError`.
</details>

## Etapa 3: UDP con timeout y reintentos

UDP no garantiza nada (capítulo 12): la consulta o la respuesta se pueden perder, y nadie te avisa. Así que `consultar` manda el datagrama, espera como mucho `timeout` segundos y, si no llega nada, lo vuelve a mandar, hasta `1 + reintentos` veces. Usa un **ID aleatorio** (`secrets.randbits(16)`) en cada consulta.

Y **no te fíes de lo primero que llegue**. Acepta solo una respuesta que venga de la IP y el puerto a los que preguntaste, que se pueda parsear, que tenga el bit QR, tu ID y la misma pregunta. Todo lo demás se descarta y se sigue esperando, sin reiniciar el reloj. Es exactamente la defensa contra la suplantación del capítulo 18, y una de las trampas de las pruebas es un servidor que manda primero una respuesta falsa con otro ID y otra IP.

<details class="ej" markdown="1">
<summary>Pista: el timeout no se reinicia con cada paquete basura</summary>

Si haces `settimeout(timeout)` y `recvfrom` en un bucle, cada datagrama descartado vuelve a darte el timeout completo: un atacante que te mande basura cada 0,9 s te tiene esperando para siempre. Calcula el instante límite una vez por intento (`fin = time.monotonic() + timeout`) y, antes de cada `recvfrom`, pon como timeout lo que **queda** hasta `fin`. Usa `time.monotonic()` y no `time.time()`: el reloj de pared puede saltar hacia atrás si lo ajusta NTP.
</details>

## Etapa 4: resolución iterativa

Ahora el algoritmo del capítulo 18. Empieza con la lista de raíces y repite:

1. Pregunta a un servidor de la lista actual (si uno no responde, al siguiente).
2. Si el RCODE es 3, el nombre no existe: `ErrorDNS(..., 3)`. Otro RCODE distinto de 0, también error.
3. Si hay respuestas, o el *flag* AA está activo, has llegado: devuelve las respuestas. Con AA y sin respuestas es **NODATA** (el nombre existe pero no tiene ese tipo): devuelve una lista vacía.
4. Si no, es una referencia: los NS de la sección de autoridad son los servidores de la zona siguiente. Sus IPs están en la sección adicional (el *glue*). Si no hay *glue*, **resuelve el nombre del NS** con tu propio resolutor, empezando otra vez por la raíz, y sigue con esas IPs.

Limita el número de vueltas: una cadena de referencias que no avanza es un error de configuración o un ataque.

<details class="ej" markdown="1">
<summary>Pista: el NS sin glue y la recursión infinita</summary>

`cliente.prueba` está delegado en `dns.proveedor.prueba`, de fuera de la zona, así que el TLD no da su IP. Obtenla con `self.resolver("dns.proveedor.prueba")`, una resolución completa desde la raíz. El peligro: un NS que solo se resuelve preguntando a la propia zona (A necesita B, que necesita A). Lleva un contador de profundidad y ríndete a los pocos niveles.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿por qué hace falta mirar AA?</summary>

Porque una respuesta sin registros puede ser una **referencia** («no es mío, pregunta a estos») o un **NODATA** («es mío, existe, pero no tiene AAAA»). Las dos tienen RCODE 0 y respuestas vacías; las distingue el *flag* AA (y que la referencia trae NS y el NODATA, el SOA). Si confundes un NODATA con una referencia sin NS, darás un error raro en vez de «no hay».
</details>

## Etapa 5: CNAME

Si preguntas por un alias, la respuesta trae un **CNAME**, solo o con el destino si el servidor lo tiene (las pruebas tienen los dos casos). El algoritmo:

- Si entre las respuestas está el tipo que pediste para el nombre que pediste, devuélvelo.
- Si hay un CNAME para ese nombre, cambia de nombre al destino y busca **otra vez**, primero entre las respuestas que ya tienes y, si no está, empezando una resolución nueva desde la raíz (el destino puede estar en una zona totalmente distinta: `cdn.ejemplo.prueba` apunta a `tienda.cliente.prueba`).

Las pruebas incluyen un bucle (`bucle1` → `bucle2` → `bucle1`). Pon un límite de eslabones y lanza `ErrorDNS` al superarlo.

<details class="ej" markdown="1">
<summary>Pista: una sola estructura para las dos fuentes</summary>

Si en la etapa 6 vas a tener caché, puedes unificar: guarda en la caché **todos** los registros de cada respuesta final y escribe el bucle de CNAME solo contra la caché («¿tengo el tipo pedido para este nombre? ¿tengo un CNAME?»). Si no hay ni lo uno ni lo otro, resuelve desde la raíz, guarda lo que llegue y vuelve a mirar. Así no tienes dos caminos que mantener. Cuidado con un detalle: si un registro llega con TTL 0, caduca en el acto; devuelve lo que acabas de recibir en vez de volver a leerlo de la caché.
</details>

## Etapa 6: caché con TTL

Sin caché, cada `resolver` hace tres o cuatro viajes de red. Guarda cada conjunto de registros (mismo nombre y tipo) con su instante de caducidad: `reloj() + ttl`. Antes de preguntar a nadie, mira si lo tienes y no ha caducado.

El reloj es **inyectable**: las pruebas pasan `reloj=lambda: ahora[0]` y avanzan `ahora[0]` a mano para comprobar, sin esperar, que tras 61 segundos `tienda` (TTL 60) se vuelve a preguntar y `www` (TTL 300) no. Es la técnica del reloj lógico del capítulo 17: el tiempo como dependencia que se pasa.

<details class="ej" markdown="1">
<summary>Pista: varios registros con TTL distintos</summary>

Un conjunto de registros (los dos A de `multi`) debería tener el mismo TTL, pero no confíes: si difieren, quédate con el **menor**, que es lo que exige RFC 2181 y lo prudente. Y para un CNAME en caché más el A del destino, cada uno caduca por su cuenta: tras 61 segundos, el CNAME de `cdn` (TTL 3600) sigue sirviendo, pero el A de `tienda` hay que pedirlo otra vez.
</details>

## Para ir más allá

- **TCP si la respuesta viene truncada** (*flag* TC): repite por TCP con dos bytes de longitud delante (capítulo 18). Amplía `ServidorJuguete` para que trunque por encima de 512 bytes y escuche también por TCP.
- **EDNS(0)**: añade el registro OPT anunciando 1232 bytes.
- **Caché de referencias y negativa**: guarda los NS y el *glue* (con su TTL), para que `otro.ejemplo.prueba` vaya directo al autoritativo, y los NXDOMAIN durante el TTL del SOA (RFC 2308).
- **Comprobar el *bailiwick***: no aceptes en una referencia de los servidores de `prueba` registros de *glue* para nombres que no estén bajo `prueba`. Es la defensa contra el envenenamiento de Kaminsky que los resolutores reales añadieron en 2008.
- **0x20**: mezcla mayúsculas y minúsculas al azar en el nombre de la consulta y exige que la respuesta las copie igual; cada letra añade un bit de entropía contra la suplantación.
- **Los raíz de verdad**: `Resolutor(["198.41.0.4", "170.247.170.2"], 53)` (las IPv4 de `a` y `b.root-servers.net`), con un `print` en `consultar` para cada salto y pocas consultas. En mi red:

```py
>>> res = Resolutor(["198.41.0.4", "170.247.170.2"], 53, timeout=2)
>>> res.resolver("es.wikipedia.org")
198.41.0.4      es.wikipedia.org       -- resp=2 ns=0 glue=0
['185.15.58.224']
```

Un solo salto: «el raíz» contesta con el CNAME y la A, sin AA. Es la intercepción del puerto 53 de mi red (capítulo 18). Sin intercepción verás la referencia del raíz a `org`, la de `org` a `wikimedia.org` y la respuesta de Wikimedia. Si tu red también intercepta, tu resolutor te lo acaba de demostrar.

## Solución

<details class="ej" markdown="1">
<summary>Ver una solución completa (intenta antes hacerlo tú)</summary>

```python
import secrets
import socket
import struct
import time


class ErrorDNS(Exception):
    def __init__(self, mensaje, rcode=2):
        super().__init__(mensaje)
        self.rcode = rcode


# Etapa 1 ---------------------------------------------------------------
def codificar_nombre(nombre):
    salida = b""
    nombre = nombre.lower().rstrip(".")
    for etiqueta in nombre.split(".") if nombre else []:
        crudo = etiqueta.encode("ascii")
        if not 0 < len(crudo) <= 63:
            raise ValueError(f"etiqueta no válida en {nombre!r}")
        salida += bytes([len(crudo)]) + crudo
    if len(salida) + 1 > 255:
        raise ValueError("nombre demasiado largo")
    return salida + b"\x00"


def construir_consulta(nombre, tipo, ident, recursion=False):
    flags = 0x0100 if recursion else 0
    return (struct.pack("!6H", ident, flags, 1, 0, 0, 0)
            + codificar_nombre(nombre) + struct.pack("!HH", tipo, 1))


# Etapa 2 ---------------------------------------------------------------
def leer_nombre(datos, pos):
    etiquetas, siguiente, limite = [], None, pos
    while True:
        if pos >= len(datos):
            raise ValueError("nombre cortado")
        longitud = datos[pos]
        if longitud & 0xC0 == 0xC0:
            if pos + 1 >= len(datos):
                raise ValueError("puntero cortado")
            destino = ((longitud & 0x3F) << 8) | datos[pos + 1]
            if destino >= limite:                 # solo hacia atrás: no hay bucles
                raise ValueError("puntero hacia delante o en bucle")
            if siguiente is None:
                siguiente = pos + 2
            pos = limite = destino
        elif longitud & 0xC0:
            raise ValueError("tipo de etiqueta desconocido")
        elif longitud == 0:
            return ".".join(etiquetas).lower(), (siguiente or pos + 1)
        else:
            if pos + 1 + longitud > len(datos):
                raise ValueError("etiqueta cortada")
            etiquetas.append(datos[pos + 1:pos + 1 + longitud].decode("ascii"))
            pos += 1 + longitud


def leer_registro(datos, pos):
    nombre, pos = leer_nombre(datos, pos)
    if pos + 10 > len(datos):
        raise ValueError("registro cortado")
    tipo, _clase, ttl, largo = struct.unpack_from("!HHIH", datos, pos)
    pos += 10
    if pos + largo > len(datos):
        raise ValueError("datos cortados")
    crudo = datos[pos:pos + largo]
    if tipo == 1 and largo == 4:
        valor = socket.inet_ntop(socket.AF_INET, crudo)
    elif tipo == 28 and largo == 16:
        valor = socket.inet_ntop(socket.AF_INET6, crudo)
    elif tipo in (2, 5):                          # NS, CNAME
        valor = leer_nombre(datos, pos)[0]
    else:
        valor = crudo
    return (nombre, tipo, ttl, valor), pos + largo


def parsear_mensaje(datos):
    if len(datos) < 12:
        raise ValueError("mensaje más corto que la cabecera")
    ident, flags, qd, an, ns, ar = struct.unpack_from("!6H", datos)
    mensaje = {"id": ident, "flags": flags, "rcode": flags & 0xF, "preguntas": []}
    pos = 12
    for _ in range(qd):
        nombre, pos = leer_nombre(datos, pos)
        if pos + 4 > len(datos):
            raise ValueError("pregunta cortada")
        mensaje["preguntas"].append((nombre, *struct.unpack_from("!HH", datos, pos)))
        pos += 4
    for seccion, cuantos in (("respuestas", an), ("autoridad", ns), ("adicional", ar)):
        mensaje[seccion] = []
        for _ in range(cuantos):
            registro, pos = leer_registro(datos, pos)
            mensaje[seccion].append(registro)
    return mensaje


# Etapa 3 ---------------------------------------------------------------
def consultar(servidor, nombre, tipo, timeout=1.0, reintentos=2, recursion=False):
    ident = secrets.randbits(16)
    consulta = construir_consulta(nombre, tipo, ident, recursion)
    pregunta = (nombre.lower().rstrip("."), tipo, 1)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        for _ in range(1 + reintentos):
            s.sendto(consulta, servidor)
            fin = time.monotonic() + timeout
            while (queda := fin - time.monotonic()) > 0:
                s.settimeout(queda)
                try:
                    datos, origen = s.recvfrom(4096)
                except TimeoutError:
                    break
                if origen != servidor:
                    continue
                try:
                    respuesta = parsear_mensaje(datos)
                except ValueError:
                    continue
                if (respuesta["id"] == ident and respuesta["flags"] & 0x8000
                        and respuesta["preguntas"] == [pregunta]):
                    return respuesta
    raise TimeoutError(f"{servidor[0]} no responde a {nombre}")


# Etapas 4, 5 y 6 ------------------------------------------------------
class Resolutor:
    MAX_SALTOS = 16

    def __init__(self, raices, puerto, reloj=time.monotonic, timeout=1.0, reintentos=2):
        self.raices, self.puerto, self.reloj = list(raices), puerto, reloj
        self.timeout, self.reintentos = timeout, reintentos
        self.cache = {}                           # (nombre, tipo) -> (caduca, valores)
        self.profundidad = 0

    def _de_cache(self, nombre, tipo):
        entrada = self.cache.get((nombre, tipo))
        if entrada is None:
            return None
        caduca, valores = entrada
        if self.reloj() >= caduca:
            del self.cache[(nombre, tipo)]
            return None
        return valores

    def _guardar(self, registros):
        grupos = {}
        for nombre, tipo, ttl, valor in registros:
            caduca, valores = grupos.get((nombre, tipo), (float("inf"), []))
            grupos[(nombre, tipo)] = (min(caduca, self.reloj() + ttl), valores + [valor])
        self.cache.update(grupos)

    def resolver(self, nombre, tipo=1):
        nombre = nombre.lower().rstrip(".")
        for _ in range(self.MAX_SALTOS):         # cada vuelta: un eslabón de CNAME
            valores = self._de_cache(nombre, tipo)
            if valores is not None:
                return valores
            alias = self._de_cache(nombre, 5)
            if alias is None:
                registros = self._iterar(nombre, tipo)
                self._guardar(registros)
                directos = [v for n, t, _, v in registros if (n, t) == (nombre, tipo)]
                if directos:
                    return directos
                alias = [v for n, t, _, v in registros if (n, t) == (nombre, 5)]
                if not alias:
                    return []                     # NODATA: existe, pero sin ese tipo
            nombre = alias[0]
        raise ErrorDNS(f"demasiados CNAME (¿un bucle?) en {nombre}")

    def _preguntar(self, servidores, nombre, tipo):
        for ip in servidores:
            try:
                return consultar((ip, self.puerto), nombre, tipo,
                                 self.timeout, self.reintentos)
            except TimeoutError:
                continue
        raise ErrorDNS(f"ningún servidor responde para {nombre}")

    def _iterar(self, nombre, tipo):
        servidores = self.raices
        for _ in range(self.MAX_SALTOS):         # cada vuelta: una delegación
            r = self._preguntar(servidores, nombre, tipo)
            if r["rcode"] == 3:
                raise ErrorDNS(f"{nombre}: no existe", 3)
            if r["rcode"] != 0:
                raise ErrorDNS(f"{nombre}: error {r['rcode']}", r["rcode"])
            if r["respuestas"] or r["flags"] & 0x0400:
                return r["respuestas"]
            ns = [v for _, t, _, v in r["autoridad"] if t == 2]
            if not ns:
                raise ErrorDNS(f"{nombre}: ni respuesta ni delegación")
            servidores = [v for n, t, _, v in r["adicional"] if t == 1 and n in ns]
            if not servidores:                    # sin glue: resolver el NS aparte
                servidores = self._resolver_ns(ns[0])
        raise ErrorDNS(f"{nombre}: demasiadas delegaciones")

    def _resolver_ns(self, nombre_ns):
        if self.profundidad >= 4:
            raise ErrorDNS(f"no puedo resolver el servidor {nombre_ns}")
        self.profundidad += 1
        try:
            return self.resolver(nombre_ns)
        finally:
            self.profundidad -= 1


print(comprobar(construir_consulta, parsear_mensaje, consultar, Resolutor, ErrorDNS))  # => todas las pruebas superadas
```

Detalles que merece la pena mirar:

- `leer_nombre` exige que cada puntero vaya **estrictamente hacia atrás** respecto al inicio del trozo que se está leyendo (`limite`). No hace falta contador: cada salto reduce `limite`, así que el bucle termina siempre. Y comprueba los límites antes de cada lectura, para que cualquier mensaje cortado acabe en `ValueError` y no en un `IndexError` que rompa al llamante.
- `consultar` crea un socket por consulta, lo que da a cada una un **puerto de origen aleatorio** (el kernel lo elige entre los efímeros): la mitad de la defensa contra la suplantación. La otra mitad es el ID de `secrets`, no de `random`, que es predecible.
- El bucle de `consultar` usa el tiempo que **queda**, así que los paquetes descartados no alargan la espera, y compara también la pregunta, no solo el ID y el origen.
- `_iterar` decide entre respuesta y referencia con `respuestas or AA`, lo que cubre el NODATA. `_resolver_ns` limita la profundidad de las resoluciones anidadas de NS sin *glue*.
- `resolver` guarda en caché **todo** lo que llega en una respuesta final (el CNAME y el A del destino, si vienen juntos) y luego sigue la cadena desde la caché: un solo camino para los dos casos de la etapa 5. `MAX_SALTOS` corta tanto los bucles de CNAME como las cadenas de referencias que no avanzan.
- Lo que hace un resolutor real y este no: TCP y EDNS, caché de referencias y negativa, DNSSEC, el *bailiwick*, elegir el servidor más rápido de cada zona por su RTT y servir respuestas caducadas si los autoritativos no responden (RFC 8767). Unbound, el recursivo que usan muchas distribuciones y routers, tiene unas 200.000 líneas de C; ya sabes qué hace la mayoría.
</details>
