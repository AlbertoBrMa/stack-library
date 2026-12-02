# Proyecto final: qué pasa al escribir una URL

El capítulo 1 empezó preguntando qué pasa entre que escribes una URL y ves la página, con un mapa de nombres y un `curl -w` que aún no sabías leer. Este último proyecto junta todas las piezas: un **navegador mínimo**, sin `urllib`, `http.client` ni `getaddrinfo`, que hace el camino a mano y mide cada fase.

Repasa los capítulos 3 (sockets), 12 (UDP), 16 (*framing* y timeouts), 18 y 19 (mensajes DNS), 20 (HTTP/1.1), 22 (TLS con `ssl`) y 25 (las fases de `curl -w`). Todo ocurre en localhost: las pruebas levantan un DNS, un servidor HTTP y uno HTTPS con una CA de juguete creada con `openssl`.

!!! nota "Cómo hacer este proyecto"
    Hazlo **sin IA**. Cada etapa tiene pistas plegadas: ábrelas solo si te atascas más de 15 minutos. La solución completa está al final, también plegada. Puedes preguntar dudas de conceptos con el botón de cada sección, pero escribe tú el código. Solo con la biblioteca estándar, y sin `urllib.parse`, `http.client`, `socket.getaddrinfo` ni `socket.gethostbyname`: la gracia es hacerlo con sockets.

## Qué vas a construir

Tres piezas con esta interfaz:

- `partir_url(url) -> (esquema, host, puerto, ruta)`: solo `http` y `https`, con el esquema y el host en minúsculas, el puerto por defecto si no lo hay, la ruta con su *query* y sin el fragmento. Una URL mal formada lanza `ValueError`.
- `resolver(nombre, servidor, timeout=1.0, intentos=3) -> str`: pregunta por UDP al servidor DNS `(ip, puerto)` el registro A del nombre, sigue los CNAME y devuelve la IPv4 como texto. Reintenta si no hay respuesta; un NXDOMAIN lanza `LookupError`.
- `Navegador(servidor_dns, contexto_tls=None, timeout=5.0)` con `obtener(url, max_redirecciones=5)` y `cerrar()`. `obtener` devuelve un objeto con `estado` (entero), `cabeceras` (diccionario con los nombres en minúsculas), `cuerpo` (`bytes`), `url` (la final, tras las redirecciones), `redirecciones` (las URL por las que pasó) y `fases` (diccionario ordenado de fase a segundos). Sigue como mucho `max_redirecciones` y después lanza `RuntimeError`; reutiliza las conexiones; deja pasar los errores de red (`ConnectionRefusedError`, `TimeoutError`, `ssl.SSLCertVerificationError`).

Contra los servidores de las pruebas, con una función `informe` que da formato a `fases` (tiempos de mi máquina):

```py
>>> nav = Navegador(dns.direccion, ssl.create_default_context(cafile=ca))
>>> r = nav.obtener(f"https://seguro.test:{seguro.puerto}/")
>>> r.estado, r.cuerpo
(200, b'hola, seguro.test:36849')
>>> print(informe(r))
200 https://seguro.test:36849/
  dns          0.12 ms
  tcp          0.97 ms
  tls          0.93 ms
  espera       0.22 ms
  descarga     0.01 ms
  total        2.25 ms
>>> nav.obtener(f"https://seguro.test:{seguro.puerto}/grande").fases.keys()
dict_keys(['espera', 'descarga', 'total'])
>>> r = nav.obtener(f"http://web.test:{web.puerto}/mover")
>>> r.redirecciones, r.url
(['http://web.test:46539/mover'], 'http://web.test:46539/')
```

La segunda petición no tiene `dns`, `tcp` ni `tls`: reutiliza la conexión de la primera.

## Las pruebas

Cópialas y llama a `comprobar(partir_url, resolver, Navegador)` al terminar cada etapa: se comprueban en orden. Antes vienen los servidores de juguete, ya hechos, que solo arranca `comprobar`:

- `ServidorDNS` contesta por UDP registros A y CNAME, con **punteros de compresión** (capítulo 18), y NXDOMAIN para lo demás. Con `perder=1` ignora la primera consulta.
- `ServidorWeb` habla HTTP/1.1 con keep-alive, con una ruta por caso: `/` contesta `hola, <Host>`, `/trozos` usa *chunked*, `/grande` manda 300 KB, `/vacio` es un 204, `/mover` y `/fuera` redirigen, `/bucle` redirige a sí misma, `/cerrar` avisa con `Connection: close`, `/cortar` cierra **sin avisar** (un keep-alive caducado, capítulo 24) y `/colgado` no contesta. Cuenta conexiones y guarda peticiones, SNI y ALPN.
- `crear_certificados` crea con `openssl` una CA de juguete y un certificado para `seguro.test`.

Todos usan el puerto 0 y se paran al salir de su `with`, aunque una prueba falle.

```python
import hashlib
import shutil
import socket
import ssl
import struct
import subprocess
import tempfile
import threading
from pathlib import Path


def nombre_dns(nombre):
    """'web.test' -> b'\\x03web\\x04test\\x00' (etiquetas con su longitud)."""
    return b"".join(bytes([len(e)]) + e.encode() for e in nombre.split(".")) + b"\x00"


class ServidorDNS:
    """DNS de juguete por UDP en 127.0.0.1 (puerto 0). Registros A y CNAME."""

    def __init__(self, registros, perder=0):
        self.registros = registros      # {"web.test": "127.0.0.1", "alias.test": ("CNAME", "web.test")}
        self.perder = perder            # cuántas consultas ignora al principio
        self.consultas = 0
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.bind(("127.0.0.1", 0))
        self.sock.settimeout(0.05)
        self.direccion = self.sock.getsockname()
        self._parar = threading.Event()
        self._hilo = threading.Thread(target=self._bucle)

    def __enter__(self):
        self._hilo.start()
        return self

    def __exit__(self, *error):
        self._parar.set()
        self._hilo.join(timeout=5)
        self.sock.close()

    def _bucle(self):
        while not self._parar.is_set():
            try:
                consulta, cliente = self.sock.recvfrom(512)
            except TimeoutError:
                continue
            self.consultas += 1
            if self.consultas > self.perder:
                self.sock.sendto(self._responder(consulta), cliente)

    def _responder(self, consulta):
        ident, banderas = struct.unpack("!HH", consulta[:4])
        i, etiquetas = 12, []
        while consulta[i]:
            etiquetas.append(consulta[i + 1:i + 1 + consulta[i]].decode())
            i += 1 + consulta[i]
        pregunta = consulta[12:i + 5]
        nombre = ".".join(etiquetas).lower()
        respuestas, puntero = [], 12              # el nombre de la pregunta está en el byte 12
        while nombre in self.registros:
            valor = self.registros[nombre]
            if isinstance(valor, tuple):          # CNAME: el siguiente registro apunta a sus datos
                datos = nombre_dns(valor[1])
                tipo, nombre = 5, valor[1]
            else:
                datos = socket.inet_aton(valor)
                tipo, nombre = 1, None
            cabecera = struct.pack("!HHHIH", 0xC000 | puntero, tipo, 1, 300, len(datos))
            puntero = 12 + len(pregunta) + sum(len(r) for r in respuestas) + len(cabecera)
            respuestas.append(cabecera + datos)
        rcode = 0 if respuestas else 3            # 3 = NXDOMAIN
        banderas = 0x8180 | (banderas & 0x0100) | rcode
        return (struct.pack("!HHHHHH", ident, banderas, 1, len(respuestas), 0, 0)
                + pregunta + b"".join(respuestas))


GRANDE = bytes(range(256)) * 1200                # 307.200 bytes


class ServidorWeb:
    """HTTP/1.1 de juguete con keep-alive en 127.0.0.1 (puerto 0); HTTPS si hay contexto."""

    def __init__(self, contexto_tls=None):
        self.contexto = contexto_tls
        self.conexiones = 0
        self.peticiones = []                      # (ruta, cabeceras)
        self.sni = []
        self.alpn = []
        self.otro = None                          # "host:puerto" para /fuera
        self.violaciones = 0                      # peticiones tras un Connection: close
        if contexto_tls is not None:
            contexto_tls.sni_callback = lambda s, nombre, c: self.sni.append(nombre)
        self.sock = socket.create_server(("127.0.0.1", 0))
        self.sock.settimeout(0.05)
        self.puerto = self.sock.getsockname()[1]
        self._parar = threading.Event()
        self._hilos = [threading.Thread(target=self._aceptar)]

    def __enter__(self):
        self._hilos[0].start()
        return self

    def __exit__(self, *error):
        self._parar.set()
        for hilo in list(self._hilos):
            hilo.join(timeout=5)
        self.sock.close()

    def _aceptar(self):
        while not self._parar.is_set():
            try:
                conexion, _ = self.sock.accept()
            except TimeoutError:
                continue
            self.conexiones += 1
            hilo = threading.Thread(target=self._atender, args=(conexion,))
            self._hilos.append(hilo)
            hilo.start()

    def _recibir(self, conexion, buffer):
        while not self._parar.is_set():
            try:
                datos = conexion.recv(65536)
            except TimeoutError:
                continue
            except (OSError, ssl.SSLError):
                return False
            if not datos:
                return False
            buffer += datos
            return True
        return False

    def _atender(self, conexion):
        conexion.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)   # capítulo 14
        conexion.settimeout(0.05)
        try:
            if self.contexto is not None:
                conexion.settimeout(5)
                conexion = self.contexto.wrap_socket(conexion, server_side=True)
                conexion.settimeout(0.05)
                self.alpn.append(conexion.selected_alpn_protocol())
            buffer, avisada = bytearray(), False
            while True:
                while b"\r\n\r\n" not in buffer:
                    if not self._recibir(conexion, buffer):
                        return
                cabecera, _, resto = bytes(buffer).partition(b"\r\n\r\n")
                buffer[:] = resto
                linea, *lineas = cabecera.decode("latin-1").split("\r\n")
                ruta = linea.split()[1]
                cabeceras = {k.strip().lower(): v.strip()
                             for k, v in (l.split(":", 1) for l in lineas)}
                self.peticiones.append((ruta, cabeceras))
                if avisada:                        # avisó de que cerraba y el cliente insiste
                    self.violaciones += 1
                    return
                seguir = self._responder(conexion, ruta, cabeceras["host"], buffer)
                if seguir is None:
                    avisada = True
                elif not seguir:
                    return
        except (OSError, ssl.SSLError):
            pass                                   # p. ej., el cliente rechaza el certificado
        finally:
            conexion.close()

    def _responder(self, conexion, ruta, host, buffer):
        def enviar(estado, cabeceras, cuerpo=b""):
            texto = f"HTTP/1.1 {estado}\r\n" + "".join(f"{k}: {v}\r\n" for k, v in cabeceras)
            conexion.sendall(texto.encode() + b"\r\n" + cuerpo)

        if ruta == "/":
            cuerpo = f"hola, {host}".encode()
            enviar("200 OK", [("Content-Length", len(cuerpo))], cuerpo)
        elif ruta == "/trozos":
            trozos = b"4\r\nuno \r\n4;nota=x\r\ndos \r\nA\r\ntres cuatr\r\n1\r\no\r\n0\r\nX-Fin: si\r\n\r\n"
            enviar("200 OK", [("Transfer-Encoding", "chunked")], trozos)
        elif ruta == "/grande":
            enviar("200 OK", [("Content-Length", len(GRANDE))], GRANDE)
        elif ruta == "/vacio":
            enviar("204 No Content", [])
        elif ruta == "/mover":
            enviar("301 Moved Permanently", [("Location", "/"), ("Content-Length", 0)])
        elif ruta == "/fuera":
            enviar("302 Found", [("Location", f"http://{self.otro}/"), ("Content-Length", 0)])
        elif ruta == "/bucle":
            enviar("302 Found", [("Location", "/bucle"), ("Content-Length", 0)])
        elif ruta == "/cerrar":
            enviar("200 OK", [("Content-Length", 5), ("Connection", "close")], b"adios")
            return None                            # tarda en cerrar: ¿la reutiliza el cliente?
        elif ruta == "/cortar":                    # no avisa, pero cierra (como un keep-alive caducado)
            enviar("200 OK", [("Content-Length", 5)], b"corte")
            return False
        elif ruta == "/colgado":
            while self._recibir(conexion, buffer):
                pass                               # no contesta nunca
            return False
        else:
            enviar("404 Not Found", [("Content-Length", 9)], b"no existe")
        return True


def crear_certificados(directorio, nombre):
    """CA de juguete y certificado para `nombre` firmado por ella, con openssl."""
    if shutil.which("openssl") is None:
        raise RuntimeError("las pruebas de TLS necesitan la orden openssl")
    d = Path(directorio)
    (d / "ca.cnf").write_text(
        "[req]\ndistinguished_name=dn\n[dn]\n[ca]\nbasicConstraints=critical,CA:TRUE\n"
        "keyUsage=critical,keyCertSign,cRLSign\nsubjectKeyIdentifier=hash\n"
        "[hoja]\nbasicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature\n"
        f"extendedKeyUsage=serverAuth\nsubjectAltName=DNS:{nombre}\n"
        "subjectKeyIdentifier=hash\nauthorityKeyIdentifier=keyid\n")
    clave = ["-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:P-256", "-nodes"]
    ordenes = [
        ["req", "-x509", *clave, "-keyout", "ca.key", "-out", "ca.pem", "-days", "2",
         "-subj", "/CN=CA de juguete", "-config", "ca.cnf", "-extensions", "ca"],
        ["req", *clave, "-keyout", "web.key", "-out", "web.csr", "-subj", f"/CN={nombre}",
         "-config", "ca.cnf"],
        ["x509", "-req", "-in", "web.csr", "-CA", "ca.pem", "-CAkey", "ca.key",
         "-CAcreateserial", "-out", "web.pem", "-days", "2", "-extfile", "ca.cnf",
         "-extensions", "hoja"],
    ]
    for orden in ordenes:
        subprocess.run([shutil.which("openssl"), *orden], cwd=d, check=True,
                       capture_output=True, timeout=30)
    return d / "ca.pem", d / "web.pem", d / "web.key"


def comprobar(partir_url, resolver, Navegador):
    # Etapa 1: partir la URL
    assert partir_url("http://web.test/") == ("http", "web.test", 80, "/")
    assert partir_url("https://Seguro.Test") == ("https", "seguro.test", 443, "/")
    assert partir_url("http://web.test:8080/a/b?x=1&y=2#arriba") == ("http", "web.test", 8080, "/a/b?x=1&y=2")
    assert partir_url("HTTP://web.test?q=1") == ("http", "web.test", 80, "/?q=1")
    assert partir_url("http://127.0.0.1:9/x") == ("http", "127.0.0.1", 9, "/x")
    for mala in ["ftp://web.test/", "web.test/x", "http://:80/", "http://web.test:abc/",
                 "http://web.test:70000/", "http:///x"]:
        try:
            partir_url(mala)
        except ValueError:
            pass
        else:
            raise AssertionError(f"debería fallar: {mala}")

    registros = {"web.test": "127.0.0.1", "otro.test": "127.0.0.1", "seguro.test": "127.0.0.1",
                 "impostor.test": "127.0.0.1", "alias.test": ("CNAME", "web.test")}
    with tempfile.TemporaryDirectory() as tmp, ServidorDNS(registros) as dns, \
            ServidorDNS(registros, perder=1) as dns_lento:
        # Etapa 2: resolver con un DNS mínimo
        assert resolver("web.test", dns.direccion) == "127.0.0.1"
        assert resolver("ALIAS.test", dns.direccion) == "127.0.0.1", "sigue el CNAME"
        try:
            resolver("no-existe.test", dns.direccion)
        except LookupError:
            pass
        else:
            raise AssertionError("NXDOMAIN debe lanzar LookupError")
        assert resolver("web.test", dns_lento.direccion, timeout=0.2) == "127.0.0.1"
        assert dns_lento.consultas >= 2, "reintenta tras el timeout"

        ca, cert, clave = crear_certificados(tmp, "seguro.test")
        servidor_tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        servidor_tls.load_cert_chain(cert, clave)
        servidor_tls.set_alpn_protocols(["http/1.1"])
        with ServidorWeb() as web, ServidorWeb() as otro, ServidorWeb(servidor_tls) as seguro:
            web.otro = f"otro.test:{otro.puerto}"
            base = f"http://web.test:{web.puerto}"
            nav = Navegador(dns.direccion, ssl.create_default_context(cafile=ca), timeout=1.0)
            try:
                # Etapa 3: TCP con timeout (y las fases, que se miran en la 4)
                cerrado = socket.socket()
                cerrado.bind(("127.0.0.1", 0))
                url_cerrada = f"http://web.test:{cerrado.getsockname()[1]}/"
                cerrado.close()
                try:
                    nav.obtener(url_cerrada)
                except ConnectionRefusedError:
                    pass
                else:
                    raise AssertionError("un puerto cerrado debe dar ConnectionRefusedError")

                # Etapa 4: HTTP/1.1 a mano
                r = nav.obtener(base + "/")
                assert (r.estado, r.cuerpo) == (200, f"hola, web.test:{web.puerto}".encode())
                assert r.cabeceras["content-length"] == str(len(r.cuerpo))
                assert r.url == base + "/"
                assert list(r.fases)[:2] == ["dns", "tcp"] and "total" in r.fases
                assert all(isinstance(t, float) and t >= 0 for t in r.fases.values())
                r = nav.obtener(base + "/trozos")
                assert (r.estado, r.cuerpo) == (200, b"uno dos tres cuatro")
                r = nav.obtener(base + "/grande")
                assert hashlib.sha256(r.cuerpo).digest() == hashlib.sha256(GRANDE).digest()
                r = nav.obtener(base + "/vacio")
                assert (r.estado, r.cuerpo) == (204, b"")
                r = nav.obtener(base + "/nada")
                assert (r.estado, r.cuerpo) == (404, b"no existe")
                antes = dns.consultas
                r = nav.obtener(f"http://127.0.0.1:{web.puerto}/")
                assert r.cuerpo == f"hola, 127.0.0.1:{web.puerto}".encode()
                assert dns.consultas == antes and "dns" not in r.fases, "una IP no se resuelve"
                try:
                    nav.obtener(base + "/colgado")
                except TimeoutError:
                    pass
                else:
                    raise AssertionError("/colgado debe acabar en TimeoutError")

                # Etapa 5: redirecciones y keep-alive
                r = nav.obtener(base + "/mover")
                assert (r.estado, r.url, r.redirecciones) == (200, base + "/", [base + "/mover"])
                r = nav.obtener(base + "/fuera")
                assert (r.estado, r.url) == (200, f"http://{web.otro}/")
                assert r.cuerpo == f"hola, {web.otro}".encode()
                try:
                    nav.obtener(base + "/bucle")
                except RuntimeError:
                    pass
                else:
                    raise AssertionError("un bucle de redirecciones debe lanzar RuntimeError")
                web.conexiones = 0
                nav.obtener(base + "/")
                r = nav.obtener(base + "/")
                assert web.conexiones <= 1, "reutiliza la conexión (keep-alive)"
                assert "tcp" not in r.fases, "una conexión reutilizada no tiene fase tcp"
                nav.obtener(base + "/cerrar")
                antes = web.conexiones
                nav.obtener(base + "/")
                assert web.conexiones == antes + 1, "tras Connection: close abre otra"
                assert web.violaciones == 0, "no reutilices una conexión tras Connection: close"
                nav.obtener(base + "/cortar")
                r = nav.obtener(base + "/")
                assert r.estado == 200, "si el servidor cerró la conexión reutilizada, reintenta"
                hosts = [c["host"] for ruta, c in web.peticiones]
                assert hosts.count(f"web.test:{web.puerto}") >= 10

                # Etapa 6: TLS (SNI, ALPN, verificación del nombre)
                r = nav.obtener(f"https://seguro.test:{seguro.puerto}/")
                assert (r.estado, r.cuerpo) == (200, f"hola, seguro.test:{seguro.puerto}".encode())
                assert list(r.fases)[:3] == ["dns", "tcp", "tls"]
                assert seguro.sni == ["seguro.test"] and seguro.alpn == ["http/1.1"]
                try:
                    nav.obtener(f"https://impostor.test:{seguro.puerto}/")
                except ssl.SSLCertVerificationError:
                    pass
                else:
                    raise AssertionError("un certificado de otro nombre debe fallar")
                desconfiado = Navegador(dns.direccion, ssl.create_default_context(), timeout=1.0)
                try:
                    desconfiado.obtener(f"https://seguro.test:{seguro.puerto}/")
                except ssl.SSLCertVerificationError:
                    pass
                else:
                    raise AssertionError("una CA desconocida debe fallar")
                finally:
                    desconfiado.cerrar()
            finally:
                nav.cerrar()
    return "todas las pruebas superadas"
```

## Etapa 1: partir la URL

`https://api.test:8443/v1/pedidos?estado=abierto#arriba` tiene cinco partes (RFC 3986): esquema, autoridad (host y puerto), ruta, *query* y fragmento. Al servidor viajan la ruta y la *query* en la línea de petición y el host en la cabecera `Host`; el fragmento **nunca sale del navegador**.

Separa por `://`, quita el fragmento y corta la autoridad donde empiece la ruta (`/`) **o la *query*** (`?`): la ruta de `http://web.test?q=1` es `/?q=1`. Valídalo todo: esta función también recibirá las cabeceras `Location` de servidores ajenos.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué no basta con <code>autoridad.split(":")</code>?</summary>

Por IPv6: en `http://[2001:db8::1]:8080/` la dirección lleva dos puntos dentro, y por eso va entre corchetes (capítulo 9). Si la autoridad empieza por `[`, el host es lo que hay hasta `]` y el puerto, lo que sigue al `:` de después. Las pruebas no lo exigen, pero tu navegador lo agradecerá. Para el puerto, `int("abc")` ya lanza `ValueError`, pero `int(" 80")` y `int("٨٠")` (cifras árabes) no: comprueba `isascii()` y `isdigit()`, y el rango 1–65535.
</details>

## Etapa 2: resolver el nombre

Lo del capítulo 19 en pequeño (puedes reutilizar tu resolutor): una consulta (cabecera de 12 bytes con identificador y bit RD, el nombre en etiquetas, tipo A y clase IN) por UDP con timeout, y una respuesta que recorrer, sin resolución iterativa. Las pruebas miran el **CNAME** (la respuesta a `alias.test` trae el CNAME y la A de `web.test`), el **NXDOMAIN** (código de respuesta 3, en los 4 bits bajos de las banderas) y el **reintento**: UDP no garantiza nada (capítulo 12), así que sin respuesta en `timeout` segundos se envía otra vez.

<details class="ej" markdown="1">
<summary>Pista: el nombre del segundo registro no está escrito, sino apuntado</summary>

En la respuesta a `alias.test`, el registro A no repite el nombre `web.test`: pone un **puntero** de dos bytes que empiezan por `11` en binario (`0xC0`) y cuyos 14 bits restantes son la posición del nombre dentro del mensaje, aquí los datos del CNAME. Escribe `leer_nombre(datos, posicion)` que devuelva el nombre y la posición **siguiente**, y que, al encontrar un puntero, lea el resto del nombre en esa posición y siga después de los dos bytes del puntero. Limita el número de saltos: un mensaje malicioso puede tener un puntero que apunte a sí mismo.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿cómo sé que la respuesta es la mía?</summary>

Por el identificador de 16 bits de la cabecera: genera uno aleatorio con `secrets.randbits(16)` y descarta las respuestas que no lo lleven. Y haz `connect` con el socket UDP (capítulo 12): así el kernel solo te entrega datagramas que vengan de ese servidor. Las dos cosas juntas son la defensa básica contra la suplantación de respuestas (capítulo 18): un atacante tendría que adivinar el identificador y tu puerto de origen.
</details>

## Etapa 3: abrir TCP con timeout y medir

`socket.create_connection((ip, puerto), timeout=...)` conecta y deja ese timeout para todas las operaciones siguientes; sin él, un servidor mudo te tendría dos minutos en el `connect` (capítulo 25) o para siempre en un `recv`. La prueba es la conexión rechazada: `ConnectionRefusedError`, sin capturarla.

Empieza también a medir con `time.perf_counter()` (monótono: `time.time()` salta si se ajusta la hora) y guarda las duraciones en un diccionario: `dns` y `tcp` aquí, `tls` en la etapa 6, y `espera` (de la petición al primer byte), `descarga` y `total` en la 4. Si el host ya es una IP (`ipaddress.ip_address` no falla), no hay fase `dns`.

## Etapa 4: HTTP/1.1 a mano

La petición es texto (capítulo 20): `GET /ruta HTTP/1.1`, `Host` (con el puerto si no es el de por defecto), una línea vacía y `sendall`. Lo difícil es la respuesta, porque TCP es un flujo (capítulo 16): un `recv` puede traer media línea o la respuesta entera y parte de la siguiente. Necesitas un lector con *buffer* y dos operaciones: «una línea» y «exactamente *n* bytes». Con ellas lees la línea de estado, las cabeceras hasta la línea vacía y el cuerpo, delimitado de tres formas:

- **`Content-Length`**: lees exactamente esos bytes.
- **`Transfer-Encoding: chunked`**: trozos con su tamaño en hexadecimal en una línea (que puede llevar extensiones tras un `;`), los datos, un `\r\n`; un trozo de tamaño 0 marca el final, seguido de cabeceras finales opcionales y una línea vacía.
- **Nada de lo anterior**: el cuerpo acaba cuando el servidor cierra. Esa conexión ya no se puede reutilizar.

Ojo: 1xx, 204 y 304 **nunca** llevan cuerpo (RFC 9112, sección 6.3); si esperas uno en `/vacio`, te colgarás hasta el timeout.

<details class="ej" markdown="1">
<summary>Pista: <code>recv</code> devuelve <code>b""</code></summary>

El otro lado ha cerrado su sentido de la conexión (un FIN, capítulo 13). A mitad de una línea o de un cuerpo con `Content-Length` es un error: lanza `ConnectionError`, que en la etapa 5 te dirá que una conexión reutilizada ya estaba cerrada. Solo es normal cuando el cuerpo va «hasta el cierre».
</details>

<details class="ej" markdown="1">
<summary>Pista: el <code>/colgado</code> no acaba nunca</summary>

Con el timeout de `create_connection`, `recv` lanza `TimeoutError` (`socket.timeout` es su alias desde la 3.10). Déjala subir, pero cierra antes la conexión (`except BaseException`: cerrar y relanzar): una conexión a medias de una respuesta no se puede reutilizar, porque lo siguiente que llegue sería el resto de la vieja.
</details>

## Etapa 5: redirecciones y keep-alive

Un 301, 302, 303, 307 o 308 con `Location` significa «pídelo allí». La ubicación puede ser absoluta (`http://otro.test:8000/`) o relativa (`/`), y entonces se combina con el esquema y la autoridad actuales. Cuenta los saltos: los navegadores cortan los bucles tras 20; tú, tras `max_redirecciones`.

En HTTP/1.1 la conexión **sigue abierta** tras la respuesta salvo `Connection: close`. Guarda las libres en un diccionario por `(esquema, host, puerto)` y úsalas antes de abrir otra: un *pool* de conexiones mínimo (capítulo 16).

<details class="ej" markdown="1">
<summary>Pista: la conexión reutilizada que ya no existe</summary>

Es `/cortar`, la carrera del keep-alive del capítulo 24: el servidor la cerró mientras estaba en tu *pool*. El `sendall` puede funcionar (los datos van al *buffer* del kernel) y el error llega al leer: `b""` o `ConnectionResetError`, los dos `ConnectionError`. Los clientes reales repiten **una vez**, con una conexión nueva, si falla una **reutilizada**; con una recién abierta, el error es de verdad. Y repetir solo es seguro porque `GET` es idempotente.
</details>

## Etapa 6: TLS

`contexto.wrap_socket(sock, server_hostname=host)` hace el handshake de TLS 1.3 (capítulo 22) y devuelve un socket con `sendall` y `recv`: el resto del código no cambia. `server_hostname` manda el nombre en el **SNI** y activa la **comprobación del nombre** contra el SAN. Las pruebas miran las dos: el servidor debe recibir `seguro.test` como SNI, e `impostor.test`, con la misma IP y el mismo certificado, debe fallar con `ssl.SSLCertVerificationError`. Pide además **ALPN** `http/1.1` (`set_alpn_protocols`): así anuncia un navegador qué versiones de HTTP habla, y el tuyo solo habla una.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué la prueba de la CA desconocida falla sin tocar la red?</summary>

Sin `cafile`, `ssl.create_default_context()` carga las CA raíz del sistema, y la tuya no está: la verificación falla con «unable to get local issuer certificate», el mismo error de un certificado autofirmado o de una intermedia que falta. Que funcione con `cafile=ca` y falle sin él demuestra que tu cliente **verifica**; nunca uses `CERT_NONE` para que «funcione».
</details>

## Para ir más allá

- **Contra internet**: pregunta a `1.1.1.1:53` y usa `ssl.create_default_context()`; compara tus fases con las de `curl -w` (capítulo 25), con pocas peticiones.
- **IPv6 y Happy Eyeballs**: pide también AAAA y conecta en paralelo, con 250 ms de ventaja para IPv6 (RFC 8305, capítulo 9).
- **Caché DNS con TTL** (capítulo 19), **sesiones TLS reutilizadas**, varias peticiones a la vez con `asyncio` y `Accept-Encoding: gzip` con `zlib`.

## Solución

<details class="ej" markdown="1">
<summary>Ver una solución completa (intenta antes hacerlo tú)</summary>

```python
import ipaddress
import secrets
import socket
import ssl
import struct
import time
from dataclasses import dataclass, field

PUERTOS = {"http": 80, "https": 443}


# Etapa 1: la URL
def partir_url(url):
    esquema, separador, resto = url.partition("://")
    esquema = esquema.lower()
    if not separador or esquema not in PUERTOS:
        raise ValueError(f"esquema no soportado: {url!r}")
    resto = resto.split("#", 1)[0]                       # el fragmento no viaja
    cortes = [i for i in (resto.find("/"), resto.find("?")) if i >= 0]
    fin = min(cortes, default=len(resto))
    autoridad, ruta = resto[:fin], resto[fin:]
    if not ruta.startswith("/"):
        ruta = "/" + ruta
    if autoridad.startswith("["):                        # IPv6 literal: [::1]:8080
        cierre = autoridad.find("]")
        if cierre < 0:
            raise ValueError(f"falta el corchete: {url!r}")
        host, puerto = autoridad[1:cierre], autoridad[cierre + 1:].removeprefix(":")
    else:
        host, _, puerto = autoridad.partition(":")
    if not host:
        raise ValueError(f"falta el host: {url!r}")
    if not puerto:
        return esquema, host.lower(), PUERTOS[esquema], ruta
    if not (puerto.isascii() and puerto.isdigit() and 0 < int(puerto) < 65536):
        raise ValueError(f"puerto no válido: {url!r}")
    return esquema, host.lower(), int(puerto), ruta


# Etapa 2: un DNS mínimo
def consulta_dns(nombre, ident):
    cabecera = struct.pack("!HHHHHH", ident, 0x0100, 1, 0, 0, 0)   # RD: recursión, por favor
    etiquetas = b"".join(bytes([len(e)]) + e.encode("ascii") for e in nombre.rstrip(".").split("."))
    return cabecera + etiquetas + b"\x00" + struct.pack("!HH", 1, 1)   # tipo A, clase IN


def leer_nombre(datos, i, saltos=0):
    """Devuelve (nombre, posición tras el nombre), siguiendo los punteros de compresión."""
    etiquetas = []
    while (n := datos[i]) != 0:
        if n >= 0xC0:                                    # puntero: 14 bits de posición
            if saltos >= 10:
                raise ValueError("demasiados punteros: ¿un bucle?")
            destino = struct.unpack_from("!H", datos, i)[0] & 0x3FFF
            sufijo, _ = leer_nombre(datos, destino, saltos + 1)
            return ".".join([*etiquetas, sufijo]), i + 2
        etiquetas.append(datos[i + 1:i + 1 + n].decode("ascii"))
        i += 1 + n
    return ".".join(etiquetas), i + 1


def preguntar(sock, consulta, ident, intentos):
    for _ in range(intentos):
        sock.send(consulta)
        try:
            while True:
                datos = sock.recv(4096)
                if len(datos) >= 12 and struct.unpack_from("!H", datos)[0] == ident:
                    return datos                         # las respuestas ajenas se ignoran
        except TimeoutError:
            continue                                     # UDP se pierde: reintenta
    raise TimeoutError("el servidor DNS no responde")


def resolver(nombre, servidor, timeout=1.0, intentos=3):
    ident = secrets.randbits(16)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.settimeout(timeout)
        sock.connect(servidor)                           # solo acepta datagramas de él
        datos = preguntar(sock, consulta_dns(nombre, ident), ident, intentos)
    banderas, preguntas, respuestas = struct.unpack_from("!HHH", datos, 2)
    if banderas & 0xF == 3:
        raise LookupError(f"{nombre}: no existe (NXDOMAIN)")
    if banderas & 0xF:
        raise LookupError(f"{nombre}: error DNS {banderas & 0xF}")
    i = 12
    for _ in range(preguntas):
        i = leer_nombre(datos, i)[1] + 4                 # nombre, tipo y clase
    buscado = nombre.lower().rstrip(".")
    for _ in range(respuestas):
        propietario, i = leer_nombre(datos, i)
        tipo, _, _, longitud = struct.unpack_from("!HHIH", datos, i)
        inicio, i = i + 10, i + 10 + longitud
        if propietario.lower() != buscado:
            continue
        if tipo == 5:                                    # CNAME: ahora buscamos el alias
            buscado = leer_nombre(datos, inicio)[0].lower()
        elif tipo == 1:
            return socket.inet_ntoa(datos[inicio:inicio + 4])
    raise LookupError(f"{nombre}: sin registro A")


# Etapa 4: leer HTTP/1.1 de un socket
class Conexion:
    """Un socket (TCP o TLS) con su buffer de lectura."""

    def __init__(self, sock):
        self.sock = sock
        self.buffer = bytearray()

    def _llenar(self):
        datos = self.sock.recv(65536)
        if not datos:
            raise ConnectionError("el servidor ha cerrado la conexión")
        self.buffer += datos

    def linea(self):
        while (fin := self.buffer.find(b"\r\n")) < 0:
            self._llenar()
        linea = bytes(self.buffer[:fin])
        del self.buffer[:fin + 2]
        return linea.decode("latin-1")

    def exactos(self, n):
        while len(self.buffer) < n:
            self._llenar()
        datos = bytes(self.buffer[:n])
        del self.buffer[:n]
        return datos

    def hasta_cierre(self):
        try:
            while True:
                self._llenar()
        except ConnectionError:
            pass
        datos = bytes(self.buffer)
        self.buffer.clear()
        return datos

    def cerrar(self):
        self.sock.close()


def leer_cuerpo(conexion, estado, cabeceras):
    """Devuelve (cuerpo, ¿se puede reutilizar la conexión?)."""
    if estado in (204, 304) or 100 <= estado < 200:
        return b"", True
    if "chunked" in cabeceras.get("transfer-encoding", "").lower():
        trozos = []
        while (tamano := int(conexion.linea().split(";")[0], 16)) > 0:
            trozos.append(conexion.exactos(tamano))
            if conexion.exactos(2) != b"\r\n":
                raise ValueError("trozo mal terminado")
        while conexion.linea():                          # cabeceras finales, hasta la vacía
            pass
        return b"".join(trozos), True
    if "content-length" in cabeceras:
        return conexion.exactos(int(cabeceras["content-length"])), True
    return conexion.hasta_cierre(), False                # el final lo marca el cierre


@dataclass
class Respuesta:
    estado: int
    cabeceras: dict
    cuerpo: bytes
    url: str
    fases: dict = field(default_factory=dict)
    redirecciones: list = field(default_factory=list)


def absoluta(base, ubicacion):
    if "://" in ubicacion:
        return ubicacion
    esquema, _, resto = base.partition("://")
    autoridad, _, ruta = resto.partition("/")
    if ubicacion.startswith("/"):
        return f"{esquema}://{autoridad}{ubicacion}"
    directorio = ("/" + ruta).rsplit("/", 1)[0]
    return f"{esquema}://{autoridad}{directorio}/{ubicacion}"


# Etapas 3, 5 y 6: conectar y medir, redirecciones, keep-alive y TLS
class Navegador:
    def __init__(self, servidor_dns, contexto_tls=None, timeout=5.0):
        self.dns = servidor_dns
        self.tls = contexto_tls or ssl.create_default_context()
        self.tls.set_alpn_protocols(["http/1.1"])
        self.timeout = timeout
        self.libres = {}                                 # (esquema, host, puerto) -> Conexion

    def cerrar(self):
        for conexion in self.libres.values():
            conexion.cerrar()
        self.libres.clear()

    def obtener(self, url, max_redirecciones=5):
        visitadas = []
        while True:
            respuesta = self._una(url)
            destino = respuesta.cabeceras.get("location")
            if respuesta.estado not in (301, 302, 303, 307, 308) or destino is None:
                respuesta.redirecciones = visitadas
                return respuesta
            if len(visitadas) == max_redirecciones:
                raise RuntimeError(f"más de {max_redirecciones} redirecciones")
            visitadas.append(url)
            url = absoluta(url, destino)

    def _conectar(self, esquema, host, puerto, fases):
        t = time.perf_counter()
        try:
            ipaddress.ip_address(host)
            ip = host                                    # ya es una dirección
        except ValueError:
            ip = resolver(host, self.dns, timeout=self.timeout)
            fases["dns"] = time.perf_counter() - t
            t = time.perf_counter()
        sock = socket.create_connection((ip, puerto), timeout=self.timeout)
        fases["tcp"] = time.perf_counter() - t
        if esquema == "https":
            t = time.perf_counter()
            try:
                sock = self.tls.wrap_socket(sock, server_hostname=host)   # SNI y nombre
            except BaseException:
                sock.close()
                raise
            fases["tls"] = time.perf_counter() - t
        return Conexion(sock)

    def _una(self, url):
        esquema, host, puerto, ruta = partir_url(url)
        clave = (esquema, host, puerto)
        nombre = f"[{host}]" if ":" in host else host
        if puerto != PUERTOS[esquema]:
            nombre += f":{puerto}"
        peticion = (f"GET {ruta} HTTP/1.1\r\nHost: {nombre}\r\nUser-Agent: navegador-de-juguete\r\n"
                    "Accept: */*\r\n\r\n").encode()
        inicio = time.perf_counter()
        conexion = self.libres.pop(clave, None)
        if conexion is not None:
            try:
                return self._intercambio(conexion, clave, peticion, url, {}, inicio)
            except ConnectionError:                      # el servidor la cerró mientras esperaba
                inicio = time.perf_counter()
        fases = {}
        conexion = self._conectar(esquema, host, puerto, fases)
        return self._intercambio(conexion, clave, peticion, url, fases, inicio)

    def _intercambio(self, conexion, clave, peticion, url, fases, inicio):
        try:
            t = time.perf_counter()
            conexion.sock.sendall(peticion)
            linea = conexion.linea()
            fases["espera"] = time.perf_counter() - t
            t = time.perf_counter()
            estado = int(linea.split()[1])
            cabeceras = {}
            while linea := conexion.linea():
                nombre, _, valor = linea.partition(":")
                cabeceras[nombre.strip().lower()] = valor.strip()
            cuerpo, reutilizable = leer_cuerpo(conexion, estado, cabeceras)
        except BaseException:
            conexion.cerrar()
            raise
        fases["descarga"] = time.perf_counter() - t
        fases["total"] = time.perf_counter() - inicio
        if reutilizable and cabeceras.get("connection", "").lower() != "close":
            self.libres[clave] = conexion                # keep-alive: para la próxima
        else:
            conexion.cerrar()
        return Respuesta(estado, cabeceras, cuerpo, url, fases)


def informe(respuesta):
    lineas = [f"{respuesta.estado} {respuesta.url}"]
    lineas += [f"  {fase:<9}{segundos * 1000:8.2f} ms" for fase, segundos in respuesta.fases.items()]
    return "\n".join(lineas)

print(comprobar(partir_url, resolver, Navegador))  # => todas las pruebas superadas
```

Detalles que merece la pena mirar:

- `leer_nombre` devuelve la posición siguiente **al puntero**, no al nombre apuntado, y limita los saltos: un puntero que apunta a sí mismo sería una recursión infinita.
- `resolver` combina tres defensas baratas: identificador aleatorio, `connect` en el socket UDP y descarte de respuestas ajenas.
- `Conexion` es el lector con *buffer* que pide el *framing* (capítulo 16); todo lo demás se escribe con `linea()` y `exactos(n)`.
- El reintento de `_una` solo cubre la conexión **reutilizada** y `ConnectionError`; un timeout o un error de TLS suben sin más. `_intercambio` cierra la conexión ante cualquier excepción y solo la devuelve al *pool* si el cuerpo estaba delimitado y nadie pidió `Connection: close`.
- Un detalle que salió al escribir las pruebas: sin `TCP_NODELAY` en el servidor de juguete, la primera respuesta HTTPS tardaba **40 ms** en mi máquina en lugar de 0,2. Era el algoritmo de Nagle esperando un ACK que el cliente retrasaba: el choque del capítulo 14, en directo. Con `TCP_NODELAY` desaparece, y por eso lo activan casi todos los servidores.
</details>

## El mapa, recorrido

Vuelve al `curl -w` del capítulo 1: cada línea tiene ahora un mecanismo detrás. La fase `dns` es una consulta UDP a systemd-resolved, que pregunta al router o recorre la jerarquía desde los servidores raíz, anycast incluido (capítulos 10, 18 y 19). Antes de que salga ningún paquete, el kernel ha elegido ruta con el prefijo más largo, ha preguntado por ARP la MAC de la puerta de enlace y ha montado una trama Ethernet con su CRC (capítulos 2, 6 y 7); el router de casa traduce la dirección con NAT (capítulo 8) y BGP lleva el paquete de red en red (capítulo 10). La fase `tcp` es el handshake de tres pasos, un RTT, con su cola de `listen` y sus números de secuencia aleatorios (capítulo 13). La fase `tls` es un intercambio X25519, una firma y una cadena de certificados verificada hasta una raíz del sistema (capítulos 21 y 22). La espera hasta el primer byte es la petición HTTP atravesando quizá una CDN y un proxy inverso hasta tu aplicación (capítulos 20 y 24), y la descarga es TCP abriendo su ventana de congestión mientras retransmite lo que se pierde (capítulos 14 y 15). Y cuando algo de eso falla, ya sabes en qué capa mirar (capítulo 25).

Quedan fuera, a propósito, tres temas con libro propio previsto: la **semántica de HTTP** (métodos, códigos, cabeceras, caché, diseño de APIs) en *HTTP y APIs*; **sesiones, tokens, OAuth y CORS** en *Autenticación y seguridad web*; y los contenedores como herramienta en *Docker y contenedores*. Los tres dan por sabido lo que has aprendido aquí.
