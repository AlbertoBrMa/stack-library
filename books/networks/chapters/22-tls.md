# TLS 1.3

Una petición HTTP (capítulo 20) es texto que puede leer y modificar cada router, Wi-Fi y proxy del camino, y un DNS falso (capítulo 18) puede mandarte a otra máquina sin que lo notes. **TLS** (*Transport Layer Security*) se mete entre TCP y HTTP para cerrar esos agujeros: es la «s» de `https`.

Verás qué protege y qué deja a la vista, el *handshake* de TLS 1.3 (RFC 8446) con las piezas del capítulo 21, los certificados y la **cadena de confianza**, SNI y ALPN, y el módulo `ssl` de Python con una autoridad de certificación de juguete con la que provocarás los errores que te encontrarás en producción.

## Qué protege TLS y qué no

TLS garantiza **confidencialidad** (nadie lee cabeceras, cookies, cuerpos ni la URL completa), **integridad** (un registro alterado rompe la conexión) y **autenticación del servidor** (hablas con quien tiene la clave privada de un certificado válido para ese **nombre**; el cliente suele autenticarse después, con contraseña o token). Y deja a la vista más de lo que se cree:

- **IP y puertos**, en las cabeceras IP y TCP.
- **El nombre del servidor**, en la extensión **SNI** del ClientHello (en claro: lo verás en bytes) y en la consulta DNS previa.
- **Tamaños y tiempos**, con los que se puede adivinar qué página de un sitio conocido estás viendo.
- Lo que pase **en los extremos**: un servidor comprometido o un log con la petición.

Para el SNI hay solución estandarizada: **ECH** (*Encrypted Client Hello*, RFC 9849, publicado en marzo de 2026), que cifra el ClientHello interior con una clave publicada en el registro DNS `HTTPS` del dominio. Su despliegue depende de que lo soporten navegador, DNS y servidor; en la salida de `openssl s_client` de más abajo verás `ECH: NOT CONFIGURED`.

## El *handshake* de TLS 1.3

TLS 1.2 necesitaba dos idas y vueltas (2 RTT) antes de enviar datos. TLS 1.3 (RFC 8446, de 2018) lo bajó a **una**, con una idea simple: el cliente **adivina** qué intercambio de claves aceptará el servidor y envía ya su parte en el primer mensaje.

![Diagrama de secuencia del handshake de TLS 1.3 entre cliente y servidor. El cliente envía ClientHello, con las versiones, las cipher suites, key_share, SNI, ALPN y los algoritmos de firma. El servidor responde ServerHello, con su key_share. Una línea discontinua marca que, a partir de aquí, todo va cifrado (los mensajes en azul): el servidor envía EncryptedExtensions (con el ALPN…), Certificate, CertificateVerify y Finished; el cliente responde Finished, y desde entonces los datos de la aplicación van en los dos sentidos.](figures/22-tls13-handshake.svg "El handshake de TLS 1.3: una ida y vuelta")

Cada mensaje usa una pieza del capítulo 21:

1. **ClientHello**: el cliente genera un par de claves X25519 efímero (o un híbrido con ML-KEM) y manda la pública en `key_share`, junto con un número aleatorio, las *cipher suites* AEAD que acepta, el SNI y la lista ALPN.
2. **ServerHello**: el servidor elige la *suite* y manda **su** `key_share`. Desde este momento los dos calculan el secreto Diffie-Hellman y, con **HKDF**, derivan las claves del *handshake*. Si el cliente adivinó mal el grupo, el servidor contesta con un HelloRetryRequest y se pierde un RTT.
3. **EncryptedExtensions** y **Certificate**: el ALPN elegido y la cadena de certificados, ya **cifrados** (en TLS 1.2 iban en claro).
4. **CertificateVerify**: una **firma** con la clave privada del certificado sobre el hash de toda la transcripción hasta aquí, que incluye los dos `key_share`. Esto es lo que derrota al atacante en medio: no puede sustituir el `key_share` del servidor sin invalidar la firma, y no tiene la clave para firmar otra.
5. **Finished**: un **HMAC** de la transcripción. Confirma que los dos vieron los mismos mensajes (nadie quitó, por ejemplo, la *suite* más fuerte de la lista del cliente).

Después, HKDF deriva una clave de tráfico por sentido, y cada registro va cifrado con AEAD y un nonce derivado de un contador. Con `openssl s_client -msg` contra un servidor de pruebas en localhost (`openssl s_server` con la CA de juguete de más abajo), sin las cabeceras de registro:

```bash
openssl s_client -connect 127.0.0.1:44331 -servername localhost -CAfile raiz.pem -msg -quiet
```

```text
>>> TLS 1.3, Handshake [length 062a], ClientHello
<<< TLS 1.3, Handshake [length 04ba], ServerHello
<<< TLS 1.3, ChangeCipherSpec [length 0001]
<<< TLS 1.3, Handshake [length 0006], EncryptedExtensions
<<< TLS 1.3, Handshake [length 0369], Certificate
<<< TLS 1.3, Handshake [length 0050], CertificateVerify
<<< TLS 1.3, Handshake [length 0034], Finished
>>> TLS 1.3, ChangeCipherSpec [length 0001]
>>> TLS 1.3, Handshake [length 0034], Finished
<<< TLS 1.3, Handshake [length 00e9], NewSessionTicket
…
```

El ClientHello mide 0x62a = 1.578 bytes y el ServerHello 1.210: es el precio del intercambio **híbrido poscuántico** `X25519MLKEM768`, que OpenSSL 4.1 negocia por defecto (la clave pública de ML-KEM-768 ocupa 1.184 bytes; con `-groups X25519`, el ClientHello mide 338 bytes y el ServerHello 122). Los `ChangeCipherSpec` no hacen nada: están para que TLS 1.3 se parezca a TLS 1.2 y no lo bloqueen *middleboxes* antiguas (RFC 8446, apéndice D.4).

## Reanudación y 0-RTT

El `NewSessionTicket` del final permite **reanudar** la sesión más tarde con una **clave precompartida** (PSK) derivada de esta, sin certificado ni firma. Y además enviar datos **en el primer vuelo**, junto al ClientHello, cifrados con esa PSK: el **0-RTT** (*early data*).

El precio: los datos de 0-RTT **se pueden repetir**. Un atacante que los grabe reenvía el mismo ClientHello y el servidor no puede distinguirlo, porque aún no ha aportado nada aleatorio. Para un `GET /` da igual; para un `POST /transferencias`, no. El RFC 8446 (sección 8) deja a la aplicación decidir qué acepta, y los servidores lo limitan a peticiones idempotentes o lo desactivan (nginx: `ssl_early_data off` por defecto).

## Certificados X.509

El `key_share` del servidor va firmado, pero ¿quién te dice que esa clave pública pertenece de verdad a `banco.example`? Un **certificado**: un documento que asocia una clave pública a un nombre, **firmado por una autoridad de certificación** (CA). El formato es **X.509** (RFC 5280), codificado en DER (ASN.1 binario) y normalmente guardado en PEM (DER en base64 entre `-----BEGIN CERTIFICATE-----`). Así es el de mi servidor de pruebas, recortado:

```bash
openssl x509 -in hoja.pem -text -noout
```

```text
Certificate:
    Data:
        Version: 3 (0x2)
        Serial Number: 3 (0x3)
        Signature Algorithm: ecdsa-with-SHA256
        Issuer: CN=CA intermedia de juguete
        Validity
            Not Before: Dec  2 19:56:47 2026 GMT
            Not After : Jan  1 19:56:47 2027 GMT
        Subject: CN=localhost
        Subject Public Key Info:
            Public Key Algorithm: id-ecPublicKey
                Public-Key: (256 bit field, 128 bit security level)
                …
        X509v3 extensions:
            X509v3 Basic Constraints: critical
                CA:FALSE
            X509v3 Key Usage: critical
                Digital Signature
            X509v3 Extended Key Usage:
                TLS Web Server Authentication
            X509v3 Subject Alternative Name:
                DNS:localhost, IP Address:127.0.0.1
            …
    Signature Algorithm: ecdsa-with-SHA256
    Signature Value:
        30:46:02:21:00:cd:9e:3b:f2:b6:04:79:aa:4b:a6:77:4d:06:8a:79:1f:83:de:24:…
```

Lo que importa: **Issuer** (quién lo firma), **Subject** y, sobre todo, **Subject Alternative Name** (SAN, para qué nombres vale), **Validity** (desde y hasta cuándo), la **clave pública** (aquí ECDSA P-256), las restricciones (**CA:FALSE**: no puede firmar otros certificados; **Extended Key Usage**: sirve para servidores TLS) y, al final, la **firma** de la CA sobre todo lo anterior.

## La cadena de confianza

El cliente no conoce a la «CA intermedia de juguete». Conoce una lista corta de **CA raíz**: en mi máquina, el paquete `ca-certificates` deja 113 en `/etc/ssl/certs/ca-certificates.crt`, las que usan OpenSSL, `curl` y el `ssl` de Python (Firefox y Chrome tienen las suyas). La verificación sube por una **cadena**:

![Diagrama de la cadena de confianza, de abajo arriba: la hoja (CN=localhost) está firmada por la intermedia (CN=CA intermedia), y esta, por la raíz (CN=CA raíz), que es autofirmada y está en el almacén de confianza. A la derecha se indica que la hoja y la intermedia las envía el servidor y que la raíz ya la tiene el cliente.](figures/22-cert-chain.svg "La cadena de confianza")

En cada eslabón, el cliente comprueba la firma con la clave del de arriba, las fechas y que el de arriba sea una CA (`CA:TRUE`). Las raíces se guardan desconectadas; las intermedias firman el día a día y, si una se compromete, se revoca sin tocar los almacenes de todo el mundo. El servidor debe enviar **la hoja y las intermedias** (la raíz ya la tiene el cliente):

```bash
openssl s_client -connect 127.0.0.1:44330 -servername localhost -CAfile raiz.pem -showcerts -alpn h2,http/1.1
```

```text
depth=2 CN=CA raiz de juguete
verify return:1
depth=1 CN=CA intermedia de juguete
verify return:1
depth=0 CN=localhost
verify return:1
---
Certificate chain
 0 s:CN=localhost
   i:CN=CA intermedia de juguete
   a:PKEY: EC, (prime256v1); sigalg: ecdsa-with-SHA256
   v:NotBefore: Dec  2 19:56:47 2026 GMT; NotAfter: Jan  1 19:56:47 2027 GMT
-----BEGIN CERTIFICATE-----
…
 1 s:CN=CA intermedia de juguete
   i:CN=CA raiz de juguete
…
Peer signature type: ecdsa_secp256r1_sha256
Negotiated TLS1.3 group: X25519MLKEM768
---
Verification: OK
---
New, TLSv1.3, Cipher is TLS_AES_256_GCM_SHA384
…
ALPN protocol: h2
Early data was not sent
Verify return code: 0 (ok)
---
ECH: NOT CONFIGURED: -103
```

`s:` es el sujeto e `i:` el emisor de cada certificado enviado. Contra un sitio público sale la misma estructura con una CA real. Esto es Wikipedia desde mi máquina el 02-12-2026 (recortado: solo las líneas de cada certificado y el resumen):

```bash
openssl s_client -connect es.wikipedia.org:443 -servername es.wikipedia.org -showcerts </dev/null
```

```text
 0 s:CN=*.wikipedia.org
   i:C=US, O=Let's Encrypt, CN=YE2
   v:NotBefore: Oct  4 18:34:51 2026 GMT; NotAfter: Jan  2 18:34:50 2027 GMT
 1 s:C=US, O=Let's Encrypt, CN=YE2
   i:C=US, O=ISRG, CN=Root YE
 2 s:C=US, O=ISRG, CN=Root YE
   i:C=US, O=Internet Security Research Group, CN=ISRG Root X2
 3 s:C=US, O=Internet Security Research Group, CN=ISRG Root X2
   i:C=US, O=Internet Security Research Group, CN=ISRG Root X1
…
New, TLSv1.3, Cipher is TLS_AES_128_GCM_SHA256
Verify return code: 0 (ok)
```

La hoja vale para `*.wikipedia.org` y dura 90 días; la firma la intermedia YE2 de Let's Encrypt. Los certificados 2 y 3 son **firmas cruzadas**: el servidor manda también el camino hasta una raíz antigua (ISRG Root X1), para que la acepten los sistemas que aún no tienen las raíces nuevas en su almacén. Cada cliente busca un camino que termine en alguna raíz de su almacén y le basta con uno.

El punto débil: cualquier CA de la lista puede emitir para cualquier dominio (en 2011, el asalto a la CA neerlandesa DigiNotar produjo certificados falsos de Google). Lo mitigan **Certificate Transparency** (RFC 6962), registros públicos donde las CA anotan cada certificado (busca los tuyos en crt.sh), y el registro DNS **CAA** (capítulo 18).

## Nombre, caducidad y revocación

Una cadena válida no basta: el certificado tiene que valer **para el nombre al que te conectas**, comparado con el **SAN** (`*.example.com` vale para `api.example.com`, no para `a.b.example.com` ni para `example.com`; el CN ya no se mira, RFC 9525). Si no, el certificado de *cualquier* dominio serviría para suplantar a cualquier otro. Luego, las **fechas**. Y la **revocación**, para un certificado cuya clave se ha filtrado, funciona mal:

- **CRL**: listas de números de serie revocados que crecen y los clientes descargan tarde o nunca.
- **OCSP**: preguntar a la CA por cada certificado. Añade latencia, falla en abierto (si la CA no contesta, se acepta) y le cuenta a la CA qué visitas. Let's Encrypt quitó las URL de OCSP de sus certificados en mayo de 2025 y apagó el servicio el 6 de agosto de 2025; publica solo CRL.

La tendencia es la contraria: **certificados cortos**, que caducan antes de que importe revocarlos. El CA/Browser Forum (el foro de CA y navegadores que fija las reglas) aprobó en abril de 2025 la votación SC-081v3: la validez máxima bajó de 398 a **200 días** el 15 de marzo de 2026, bajará a **100** el 15 de marzo de 2027 y a **47** el 15 de marzo de 2029. Let's Encrypt, que emite por defecto a 90 días, anuncia 64 días a partir del 10 de febrero de 2027 y 45 a partir del 16 de febrero de 2028, y desde enero de 2026 ofrece certificados de **seis días** (160 horas) a quien los pida. Renovar a mano deja de ser posible: **hay que automatizar**.

## SNI y ALPN

Una IP suele servir muchos dominios (un nginx con varios `server`, una CDN), y el servidor necesita saber cuál quiere el cliente **antes** de enviar el certificado: para eso está **SNI** (RFC 6066), el nombre en una extensión del ClientHello. Va en claro; lo comprobé capturando con `tcpdump` un `curl` a `https://banco.example:4433` en un namespace de red propio (el truco de *Sistemas operativos* 23 que te hace root dentro de una red vacía, porque sin root `tcpdump` no puede capturar en la red del anfitrión). Al final del ClientHello:

```text
0x0650:  0300 0000 1200 1000 000d 6261 6e63 6f2e  ..........banco.
0x0660:  6578 616d 706c 6500 1000 0e00 0c02 6832  example.......h2
0x0670:  0868 7474 702f 312e 31                   .http/1.1
```

`00 00` es el tipo de extensión `server_name`, `00 12` su longitud, `00 10` la de la lista, `00` «nombre de máquina» y `00 0d` = 13 bytes: `banco.example`. Justo después, `00 10` es la extensión **ALPN** (*Application-Layer Protocol Negotiation*, RFC 7301): una lista de protocolos con su longitud delante, `h2` y `http/1.1`. El servidor elige uno y lo devuelve en EncryptedExtensions. Así deciden cliente y servidor hablar HTTP/2 **sin un RTT extra** (capítulo 20); HTTP/3 no se negocia aquí, porque va sobre QUIC y UDP, sino que se anuncia con la cabecera `Alt-Svc` o el registro DNS `HTTPS`.

## Let's Encrypt y ACME

Hasta 2015, un certificado costaba dinero y trámites. **Let's Encrypt** emite certificados gratis y automáticamente con el protocolo **ACME** (RFC 8555). El cliente ACME (certbot, el que integra Caddy o Traefik, cert-manager en Kubernetes) genera la clave, pide un certificado para un nombre y demuestra que controla ese nombre con un **reto**:

- **HTTP-01**: servir un *token* en `http://<dominio>/.well-known/acme-challenge/…` por el puerto 80.
- **DNS-01**: publicar un registro TXT `_acme-challenge.<dominio>`. Admite comodines y máquinas no accesibles desde internet.

La CA solo comprueba que controlas el dominio (validación de dominio, DV); no quién eres. El candado significa «hablas con quien controla este nombre», no «este sitio es honrado».

## TLS en Python con `ssl`

Para probar todo sin red, crearás una CA raíz, una intermedia y un certificado para `localhost`, igual que en las salidas anteriores. Llamo a `openssl` con `subprocess` en un directorio temporal:

```python
import os
import shutil
import socket
import ssl
import subprocess
import tempfile
import threading

OPENSSL = shutil.which("openssl")
print(OPENSSL is not None)  # => True
pki = tempfile.mkdtemp()

def ossl(*args):
    subprocess.run([OPENSSL, *args], cwd=pki, check=True, capture_output=True)

def escribir(nombre, texto):
    with open(os.path.join(pki, nombre), "w") as f:
        f.write(texto)

EC = ["-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:P-256", "-nodes"]
CLAVES_ID = "subjectKeyIdentifier=hash\nauthorityKeyIdentifier=keyid:always\n"

def emitir(nombre, cn, emisor, extensiones, serie):
    escribir(f"{nombre}.ext", extensiones + CLAVES_ID)
    ossl("req", "-new", *EC, "-keyout", f"{nombre}.key", "-out", f"{nombre}.csr", "-subj", f"/CN={cn}")
    ossl("x509", "-req", "-in", f"{nombre}.csr", "-CA", f"{emisor}.pem", "-CAkey", f"{emisor}.key",
         "-out", f"{nombre}.pem", "-days", "30", "-extfile", f"{nombre}.ext", "-set_serial", serie)

ossl("req", "-x509", *EC, "-keyout", "raiz.key", "-out", "raiz.pem", "-days", "30",
     "-subj", "/CN=CA raiz de juguete", "-addext", "basicConstraints=critical,CA:TRUE",
     "-addext", "keyUsage=critical,keyCertSign,cRLSign")
emitir("inter", "CA intermedia de juguete", "raiz",
       "basicConstraints=critical,CA:TRUE,pathlen:0\nkeyUsage=critical,keyCertSign,cRLSign\n", "2")
emitir("hoja", "localhost", "inter",
       "basicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature\n"
       "extendedKeyUsage=serverAuth\nsubjectAltName=DNS:localhost,IP:127.0.0.1\n", "3")
with open(os.path.join(pki, "hoja.pem")) as h, open(os.path.join(pki, "inter.pem")) as i:
    escribir("cadena.pem", h.read() + i.read())          # hoja + intermedia
```

El servidor atiende una conexión en un hilo. Su `SSLContext` carga la cadena y la clave, anuncia ALPN y apunta el SNI que recibe; el cliente usa `create_default_context`, que activa la verificación de cadena y de nombre, con nuestra raíz como única CA de confianza:

```python
def servidor(cadena):
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(os.path.join(pki, cadena), os.path.join(pki, "hoja.key"))
    ctx.set_alpn_protocols(["h2", "http/1.1"])
    vistos = {}
    ctx.sni_callback = lambda sock, nombre, c: vistos.update(sni=nombre)
    escucha = socket.create_server(("127.0.0.1", 0))
    escucha.settimeout(5)

    def atender():
        with escucha:
            conn, _ = escucha.accept()
            conn.settimeout(5)
            try:
                with ctx.wrap_socket(conn, server_side=True) as tls:
                    tls.sendall(b"hola por TLS")
            except (ssl.SSLError, OSError):     # el cliente abortó el handshake
                conn.close()

    hilo = threading.Thread(target=atender)
    hilo.start()
    return escucha.getsockname()[1], hilo, vistos

def conectar(puerto, nombre, ctx):
    with socket.create_connection(("127.0.0.1", puerto), timeout=5) as s:
        with ctx.wrap_socket(s, server_hostname=nombre) as tls:
            return {"version": tls.version(), "alpn": tls.selected_alpn_protocol(),
                    "suite": tls.cipher()[0], "san": tls.getpeercert().get("subjectAltName"),
                    "datos": tls.recv(100)}

confia_en_raiz = ssl.create_default_context(cafile=os.path.join(pki, "raiz.pem"))
confia_en_raiz.set_alpn_protocols(["h2", "http/1.1"])

puerto, hilo, vistos = servidor("cadena.pem")
r = conectar(puerto, "localhost", confia_en_raiz)
hilo.join(5)
print(r["version"], r["alpn"], r["datos"])  # => TLSv1.3 h2 b'hola por TLS'
print(r["san"], vistos["sni"])  # => (('DNS', 'localhost'), ('IP Address', '127.0.0.1')) localhost
print(r["suite"] in {"TLS_AES_256_GCM_SHA384", "TLS_AES_128_GCM_SHA256", "TLS_CHACHA20_POLY1305_SHA256"})  # => True
```

`server_hostname` es a la vez el SNI enviado y el nombre comprobado contra el SAN. La *suite* depende de la versión de OpenSSL (en mi máquina, `TLS_AES_256_GCM_SHA384`). Ahora, los tres fallos clásicos: nombre equivocado, servidor que no envía la intermedia y CA desconocida:

```python
def fallo(cadena, nombre, ctx):
    puerto, hilo, _ = servidor(cadena)
    try:
        conectar(puerto, nombre, ctx)
        return 0
    except ssl.SSLCertVerificationError as e:
        return e.verify_code
    finally:
        hilo.join(5)

print(fallo("cadena.pem", "otro.test", confia_en_raiz))  # => 62
print(fallo("hoja.pem", "localhost", confia_en_raiz))  # => 20
print(fallo("cadena.pem", "localhost", ssl.create_default_context()))  # => 20
```

Los códigos son los de OpenSSL: 62 es `X509_V_ERR_HOSTNAME_MISMATCH` y 20, `X509_V_ERR_UNABLE_TO_GET_ISSUER_CERT_LOCALLY` («no encuentro quién firmó esto»). Fíjate en que **faltar la intermedia** y **CA desconocida** dan el mismo error: en los dos casos la cadena no llega a ninguna raíz de confianza. Y esto es lo que hace `verify=False` en `requests` o `httpx`:

```python
sin_verificar = ssl.create_default_context()
sin_verificar.check_hostname = False
sin_verificar.verify_mode = ssl.CERT_NONE
puerto, hilo, _ = servidor("cadena.pem")
r = conectar(puerto, "otro.test", sin_verificar)
hilo.join(5)
print(r["datos"], r["san"])  # => b'hola por TLS' None
shutil.rmtree(pki)
```

Conecta con un nombre que no es el suyo y una CA que nadie conoce. El cifrado sigue ahí, pero sin autenticación un atacante en medio presenta su propio certificado y lee todo: cifras **con él**.

## Errores típicos

Los mismos fallos, vistos con `curl` contra `openssl s_server` en localhost (recorto la explicación que añade `curl`):

```bash
curl -sS --cacert raiz.pem https://localhost:44334/                   # certificado caducado
curl -sS --cacert raiz.pem --resolve otro.test:44335:127.0.0.1 https://otro.test:44335/
curl -sS https://localhost:44335/                                     # raíz que no está en el sistema
```

```text
curl: (60) SSL certificate OpenSSL verify result: certificate has expired (10)
curl: (60) SSL: no alternative certificate subject name matches target hostname 'otro.test'
curl: (60) SSL certificate OpenSSL verify result: unable to get local issuer certificate (20)
```

Y su diagnóstico en el mundo real:

- **`CERTIFICATE_VERIFY_FAILED: unable to get local issuer certificate`** en Python o `curl` mientras el navegador abre la web: casi siempre el servidor **no envía la intermedia**. Los navegadores la descargan (de la URL del campo *Authority Information Access*) o la tienen en caché; OpenSSL no. Arreglo: servir la cadena completa (`fullchain.pem` en certbot, no `cert.pem`).
- **El mismo error solo en un contenedor**: la imagen no trae `ca-certificates` actualizado, o tu empresa intercepta TLS con su propia CA.
- **`certificate has expired`**: falló la renovación automática. Vigila el `notAfter` de lo que sirves (ejercicio 2).
- **`certificate is not yet valid`**, o caducado de repente: el **reloj** de la máquina está mal (una VM restaurada, una placa sin pila).
- **`Hostname mismatch`**: conectas por IP o por un nombre interno (`http://api:8000` dentro de Docker) que no está en el SAN.
- **`verify=False`** «para que funcione»: elimina la autenticación entera. Si la CA es interna, pásala con `verify="/ruta/ca.pem"` o la variable `SSL_CERT_FILE`.

## mTLS y terminación de TLS

En **TLS mutuo** (mTLS), el servidor pide también un certificado al cliente (CertificateRequest), que responde con su Certificate y CertificateVerify. Autentica máquinas entre sí: servicios internos, *service mesh* como Istio, APIs entre empresas. En Python, el servidor pone `verify_mode = ssl.CERT_REQUIRED` y carga la CA de los clientes; el cliente, `load_cert_chain`.

Y casi nunca habla TLS tu aplicación: lo **termina** un proxy delante (nginx, el balanceador, la CDN), que descifra y pasa la petición a uvicorn en HTTP plano por la red interna (o vuelve a cifrar si esa red no es de confianza). Por eso la aplicación necesita que el proxy le diga que el original era `https` (`X-Forwarded-Proto`) y desde qué IP vino (capítulo 24).

## Resumen

- TLS protege **confidencialidad, integridad y autenticidad del servidor**, pero deja a la vista IP, puertos, tamaños, tiempos y el **SNI** (salvo con ECH, RFC 9849).
- El *handshake* de TLS 1.3 tarda **1 RTT**: `key_share` en ClientHello y ServerHello (DH efímero), HKDF, **CertificateVerify** contra el atacante en medio y **Finished** contra la manipulación. Tras el ServerHello, todo va cifrado.
- El **0-RTT** ahorra un viaje al reanudar, pero sus datos se pueden repetir.
- Un **certificado X.509** une una clave pública a nombres (SAN) y fechas, firmado por una CA. La verificación sube por la **cadena** hoja → intermedias → raíz del almacén del sistema; el servidor debe enviar las intermedias.
- La revocación (CRL, OCSP) funciona mal; la respuesta son certificados cada vez más cortos (200 días desde marzo de 2026, 47 en 2029) y la **automatización** con ACME.
- **SNI** elige el certificado; **ALPN**, `h2` o `http/1.1`, sin RTT extra.
- `ssl.create_default_context()` verifica cadena y nombre; `verify=False` deja el cifrado sin autenticación, que es como no tenerlo.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un atacante en el Wi-Fi de un aeropuerto intercepta tu conexión a <code>banco.example</code> y responde él con un ServerHello y su propio <code>key_share</code>. ¿En qué paso del <em>handshake</em> lo detecta tu navegador si el atacante (a) presenta el certificado real del banco, (b) presenta un certificado válido para <code>atacante.example</code>, (c) presenta uno para <code>banco.example</code> firmado por su propia CA?</summary>

(a) El certificado real valida, pero el atacante no tiene la clave privada del banco: no puede producir un **CertificateVerify** válido sobre una transcripción que contiene **su** `key_share`. Y no puede reutilizar una firma del banco, porque la transcripción incluye los números aleatorios de esta conexión. Falla la firma.

(b) La cadena es válida y la firma también (el atacante tiene esa clave), pero falla la **comprobación del nombre**: `banco.example` no está en el SAN.

(c) Falla la **cadena**: la CA del atacante no está en el almacén del sistema (error 20). Si una CA de confianza se lo emitiera (DigiNotar), pasaría todo: por eso existe Certificate Transparency.
</details>

<details class="ej" markdown="1">
<summary>2. Con la PKI de juguete del capítulo, escribe una función que se conecte a un servidor TLS y devuelva cuántos días le quedan a su certificado. Pista: <code>getpeercert()</code> y <code>ssl.cert_time_to_seconds</code>.</summary>

`getpeercert()` trae `notAfter` en el formato de OpenSSL (`'Jan  1 19:56:47 2027 GMT'`) y `ssl.cert_time_to_seconds` lo pasa a segundos. Solo con la verificación activada: sin ella, `getpeercert()` no devuelve los campos.

```py
import time

def dias_restantes(host, puerto, ctx):
    with socket.create_connection((host, puerto), timeout=5) as s:
        with ctx.wrap_socket(s, server_hostname=host) as tls:
            fin = ssl.cert_time_to_seconds(tls.getpeercert()["notAfter"])
    return (fin - time.time()) / 86400

# Con el servidor del capítulo: dias_restantes("localhost", puerto, confia_en_raiz) ≈ 30
```

Lánzala contra lo que sirves de verdad (el nombre público, a través del balanceador), no contra los ficheros: pueden estar renovados sin que el proceso los haya recargado.
</details>

<details class="ej" markdown="1">
<summary>3. Tu API en FastAPI llama a un proveedor externo con <code>httpx</code>. Tras un cambio del proveedor, en producción (una imagen Docker) falla con <code>CERTIFICATE_VERIFY_FAILED: unable to get local issuer certificate</code>, pero desde tu portátil, con el navegador, la web del proveedor abre bien. Un compañero propone <code>verify=False</code>. ¿Qué compruebas y qué haces?</summary>

Mira qué cadena envía: `openssl s_client -connect proveedor.example:443 -servername proveedor.example -showcerts`. Dos causas probables:

1. **Falta la intermedia**: solo sale el certificado `0`. El navegador la descarga por AIA; OpenSSL no. Que el proveedor sirva la cadena completa; mientras, añade la intermedia a un fichero de CA propio y pásalo con `verify=`.
2. **Una raíz nueva** que tu imagen no tiene: actualiza `ca-certificates` o `certifi` (el almacén que usa `httpx` por defecto).

`verify=False` quita la autenticación: cualquiera en el camino podría leer y cambiar las llamadas, credenciales incluidas.
</details>
