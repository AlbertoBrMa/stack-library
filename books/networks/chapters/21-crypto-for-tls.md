# La criptografía que usa TLS

Cuando tu navegador abre `https://`, en unos milisegundos dos máquinas que nunca se han visto acuerdan una clave secreta **a través de una red que cualquiera puede escuchar**, comprueban que al otro lado está quien dice estar y cifran cada byte de forma que nadie pueda leerlo ni cambiarlo sin que se note. TLS (capítulo 22) no inventa nada de eso: combina unas pocas piezas criptográficas, cada una con un trabajo concreto.

Este capítulo es la caja de herramientas: **hashes**, **HMAC**, **HKDF**, **ChaCha20**, **AEAD**, **Diffie-Hellman** y **X25519**, **firmas** y números aleatorios. Implementarás varias en Python puro y las comprobarás con los **vectores de prueba oficiales** de sus RFC. Al terminar sabrás qué protege cada pieza y por qué TLS 1.3 tiene la forma que tiene.

## Los problemas y la regla de oro

Cualquiera en el camino (el Wi-Fi de una cafetería, un router, un proxy) puede **leer**, **modificar** o **suplantar**:

| Problema | Pregunta | Herramienta | En TLS 1.3 |
|---|---|---|---|
| Confidencialidad | ¿Lo puede leer otro? | Cifrado simétrico | AES-GCM o ChaCha20-Poly1305 |
| Integridad | ¿Lo ha cambiado alguien? | MAC (HMAC, Poly1305, GCM) | Dentro del AEAD |
| Autenticidad | ¿Hablo con quien creo? | Firmas y certificados | CertificateVerify |
| Acordar la clave | ¿Cómo compartimos un secreto? | Diffie-Hellman | *key share* con X25519 |

La regla de oro: **no implementes tu propia criptografía para producción**. El código de este capítulo da resultados correctos, pero no es seguro: los enteros de Python tardan distinto según sus valores, y ese tiempo puede filtrar la clave (**ataques de canal lateral**). OpenSSL, libsodium o el paquete `cryptography` trabajan en tiempo constante y están auditados. Aquí se implementa para **entender**.

## Hashes: la huella de unos bytes

Una **función hash criptográfica** convierte cualquier cantidad de bytes en un resumen de tamaño fijo: 32 bytes en **SHA-256** (FIPS 180-4 del NIST). Es determinista y rápida, y cumple tres propiedades: dado un resumen, no se puede encontrar un mensaje que lo produzca (**preimagen**); dado un mensaje, no se puede encontrar otro con el mismo resumen (**segunda preimagen**); y no se pueden encontrar dos mensajes cualesquiera que coincidan (**colisiones**). Por la **paradoja del cumpleaños**, buscar colisiones en 256 bits cuesta unos 2^128 intentos, no 2^256: por eso los resúmenes miden el doble que la seguridad buscada.

```python
import hashlib
import hmac
import secrets
import struct

h = hashlib.sha256(b"hola")
print(h.digest_size, h.hexdigest()[:16])  # => 32 b221d9dbb083a7f3

a = hashlib.sha256(b"hola").digest()
b = hashlib.sha256(b"hola.").digest()
distintos = bin(int.from_bytes(a) ^ int.from_bytes(b)).count("1")
print(distintos, "de 256 bits cambian")  # => 125 de 256 bits cambian
```

Un punto al final cambia casi la mitad de los bits: el **efecto avalancha**. Si mensajes parecidos dieran resúmenes parecidos, el resumen filtraría el mensaje. MD5 y SHA-1 están rotos: en 2004 se publicaron colisiones prácticas de MD5, y en 2017 Google y el CWI de Ámsterdam mostraron dos PDF distintos con el mismo SHA-1 (*SHAttered*).

En TLS, el hash resume la **transcripción** del *handshake* para que ambos lados comprueben que vieron lo mismo, y está dentro de HMAC, HKDF y las firmas. Para contraseñas, en cambio, un hash rápido es lo que **no** quieres (un atacante prueba miles de millones por segundo): para eso están Argon2 o bcrypt (`pwdlib` en *FastAPI por dentro*).

## HMAC: un hash con clave

Un hash da integridad solo si el resumen llega por un canal fiable: quien puede cambiar el mensaje también puede recalcular su SHA-256. Hace falta un resumen que solo calcule quien conoce una **clave**: un **MAC** (*message authentication code*).

La idea ingenua, `sha256(clave + mensaje)`, está rota. SHA-256 sigue la construcción de **Merkle-Damgård**: rellena el mensaje hasta un múltiplo de 64 bytes (un `0x80`, ceros y la longitud en bits) y lo procesa por bloques, actualizando un estado interno de 32 bytes. El resumen final **es** ese estado, así que quien lo ve puede seguir alimentándolo:

![Diagrama del ataque de extensión de longitud. Arriba, quien tiene la clave calcula sha256(clave + "importe=10") y obtiene el estado S, que es el resumen publicado. Una flecha baja desde S a un recuadro titulado «atacante, sin la clave»: el atacante arranca SHA-256 desde S y añade "&importe=9999", y obtiene sha256(clave + "importe=10" + relleno + "&importe=9999"), un resumen válido calculado sin conocer la clave.](figures/21-length-extension.svg "El ataque de extensión de longitud")

Es el **ataque de extensión de longitud** (basta adivinar la longitud de la clave para calcular el relleno); así cayó en 2009 la firma de la API de Flickr. **HMAC** (RFC 2104) lo evita hasheando dos veces, con la clave mezclada con dos constantes:

```text
HMAC(K, m) = H( (K ⊕ opad) ‖ H( (K ⊕ ipad) ‖ m ) )
ipad = 0x36 repetido, opad = 0x5c repetido (64 bytes en SHA-256)
```

El hash exterior recibe un resumen de tamaño fijo: no hay nada que extender. Así firman GitHub y Stripe sus *webhooks* (`X-Hub-Signature-256: sha256=<HMAC del cuerpo>`) y así se firma un JWT `HS256`. Al comprobar una firma, usa **`hmac.compare_digest`**, nunca `==`: `==` se detiene en el primer byte distinto, y el tiempo que tarda le dice al atacante cuántos ha acertado.

## HKDF: de un secreto a muchas claves

Tras el intercambio de claves, cliente y servidor comparten 32 bytes, pero TLS necesita **muchas** claves (una por sentido, para el *handshake* y para los datos), y reutilizar una para todo es un error clásico. Además, ese secreto no es uniforme: es un punto de una curva.

**HKDF** (RFC 5869) lo resuelve en dos pasos. **Extract**: `PRK = HMAC(sal, secreto)` concentra la entropía en 32 bytes uniformes. **Expand**: encadena HMAC con una etiqueta `info` distinta para cada uso (`T1 = HMAC(PRK, info ‖ 1)`, `T2 = HMAC(PRK, T1 ‖ info ‖ 2)`…) y saca claves independientes: conocer una no revela las demás. Con el **caso de prueba 1** del RFC:

```python
def hkdf_extract(sal, secreto):
    return hmac.digest(sal, secreto, "sha256")

def hkdf_expand(prk, info, longitud):
    bloque, salida, i = b"", b"", 1
    while len(salida) < longitud:
        bloque = hmac.digest(prk, bloque + info + bytes([i]), "sha256")
        salida += bloque
        i += 1
    return salida[:longitud]

prk = hkdf_extract(bytes(range(13)), b"\x0b" * 22)
okm = hkdf_expand(prk, bytes(range(0xF0, 0xFA)), 42)
print(prk.hex()[:32])  # => 077709362c2e32df0ddc3f0dc47bba63
print(okm.hex()[:32])  # => 3cb25f25faacd57a90434f64d0362f2a
```

Coincide con el RFC. El *key schedule* de TLS 1.3 (RFC 8446, sección 7.1) es un árbol de HKDF con etiquetas como `"c hs traffic"` o `"s ap traffic"` (capítulo 22).

## Cifrado simétrico: del *one-time pad* al cifrador de flujo

El cifrado **simétrico** usa la misma clave para cifrar y descifrar. La versión perfecta es sencillísima: el **one-time pad**, un XOR (*Cómo funciona un ordenador* 5) del mensaje con una clave aleatoria igual de larga. Shannon demostró en 1949 que es irrompible. La trampa está en el nombre: *one-time*. Si reutilizas la clave, se cancela al combinar dos cifrados:

```python
def xor(a, b):
    return bytes(x ^ y for x, y in zip(a, b))

clave = secrets.token_bytes(16)
c1 = xor(b"transferir 100 a", clave)
c2 = xor(b"usuario: maria  ", clave)
print(xor(xor(c1, c2), b"transferir 100 a"))  # => b'usuario: maria  '
```

`c1 ⊕ c2` es `m1 ⊕ m2`: quien conozca un mensaje (una cabecera HTTP fija, por ejemplo) obtiene el otro.

Y una clave tan larga como el mensaje no es práctica. Un **cifrador de flujo** genera, a partir de una clave corta y un **nonce** (*number used once*), un **keystream** pseudoaleatorio tan largo como haga falta, que se usa como un *pad*. La regla se hereda: **nunca repitas el par (clave, nonce)**. TLS deriva el nonce de cada registro de un contador que nunca se repite.

## ChaCha20 por dentro

**ChaCha20** (de Daniel J. Bernstein, RFC 8439) es uno de los dos cifradores de TLS 1.3. Su estado son 16 palabras de 32 bits: 4 constantes, 8 de clave, el contador de bloque y 3 de nonce. Para producir 64 bytes de *keystream* aplica 20 rondas de **cuartos de ronda** que solo usan sumas módulo 2^32, rotaciones y XOR (diseño ARX), alternando columnas y diagonales para que cada bit dependa de todos. Al final suma el estado inicial (si no, las rondas se podrían deshacer). El siguiente bloque usa el contador + 1.

```python
MASCARA = 0xFFFFFFFF

def rotar(x, n):
    return ((x << n) | (x >> (32 - n))) & MASCARA

def cuarto(s, a, b, c, d):
    s[a] = (s[a] + s[b]) & MASCARA; s[d] = rotar(s[d] ^ s[a], 16)
    s[c] = (s[c] + s[d]) & MASCARA; s[b] = rotar(s[b] ^ s[c], 12)
    s[a] = (s[a] + s[b]) & MASCARA; s[d] = rotar(s[d] ^ s[a], 8)
    s[c] = (s[c] + s[d]) & MASCARA; s[b] = rotar(s[b] ^ s[c], 7)

def bloque_chacha(clave, contador, nonce):
    inicial = [*struct.unpack("<4I", b"expand 32-byte k"),
               *struct.unpack("<8I", clave), contador, *struct.unpack("<3I", nonce)]
    s = inicial[:]
    for _ in range(10):                      # 10 dobles rondas = 20 rondas
        cuarto(s, 0, 4, 8, 12); cuarto(s, 1, 5, 9, 13)    # columnas
        cuarto(s, 2, 6, 10, 14); cuarto(s, 3, 7, 11, 15)
        cuarto(s, 0, 5, 10, 15); cuarto(s, 1, 6, 11, 12)  # diagonales
        cuarto(s, 2, 7, 8, 13); cuarto(s, 3, 4, 9, 14)
    return struct.pack("<16I", *((x + y) & MASCARA for x, y in zip(s, inicial)))

def chacha20(clave, contador, nonce, datos):
    salida = bytearray()
    for i in range(0, len(datos), 64):
        salida += xor(datos[i:i + 64], bloque_chacha(clave, contador + i // 64, nonce))
    return bytes(salida)
```

Los vectores del RFC 8439 para la función de bloque (sección 2.3.2) y el cifrado completo (2.4.2):

```python
clave_rfc = bytes(range(32))
bloque = bloque_chacha(clave_rfc, 1, bytes.fromhex("000000090000004a00000000"))
print(bloque.hex()[:32])  # => 10f1e7e4d13b5915500fdd1fa32071c4

texto = (b"Ladies and Gentlemen of the class of '99: If I could offer you "
         b"only one tip for the future, sunscreen would be it.")
nonce = bytes.fromhex("000000000000004a00000000")
cifrado = chacha20(clave_rfc, 1, nonce, texto)
print(cifrado.hex()[:32])  # => 6e2e359a2568f98041ba0728dd0d6981
print(chacha20(clave_rfc, 1, nonce, cifrado) == texto)  # => True
```

Cifrar y descifrar son la misma operación. El otro cifrador de TLS 1.3 es **AES** en modo contador, más rápido con las instrucciones AES-NI de los procesadores modernos; ChaCha20 va rápido **sin** hardware especial, y lo prefieren muchos móviles.

## AEAD: cifrar no basta

Un cifrador de flujo oculta el contenido, pero **no impide modificarlo**: cambiar un bit del cifrado cambia ese mismo bit del descifrado. Sin la clave, si sabes dónde está un dato, lo reescribes:

```python
mensaje = b"importe=100;destino=ES12"
c = bytearray(chacha20(clave_rfc, 1, nonce, mensaje))
c[8] ^= ord("1") ^ ord("9")              # sin la clave: 1 -> 9
print(chacha20(clave_rfc, 1, nonce, bytes(c)))  # => b'importe=900;destino=ES12'
```

Esta **maleabilidad** se evita no separando nunca cifrar y autenticar: un **AEAD** (*authenticated encryption with associated data*) cifra y calcula una **etiqueta** de 16 bytes sobre el cifrado y sobre unos **datos asociados** que viajan en claro pero no se pueden tocar (en TLS, la cabecera del registro). Si la etiqueta no cuadra, el receptor descarta el registro sin descifrarlo.

**ChaCha20-Poly1305** (RFC 8439, sección 2.8) usa el bloque de contador 0 como clave de un solo uso para **Poly1305**, un MAC que evalúa un polinomio módulo el primo 2^130 − 5, y cifra desde el contador 1:

```python
def poly1305(clave, msg):
    r = int.from_bytes(clave[:16], "little") & 0x0FFFFFFC0FFFFFFC0FFFFFFC0FFFFFFF
    s = int.from_bytes(clave[16:], "little")
    acum, p = 0, (1 << 130) - 5
    for i in range(0, len(msg), 16):
        acum = (acum + int.from_bytes(msg[i:i + 16] + b"\x01", "little")) * r % p
    return ((acum + s) & ((1 << 128) - 1)).to_bytes(16, "little")

def relleno16(b):
    return b"\x00" * (-len(b) % 16)

def etiqueta_aead(clave, nonce, cifrado, asociados):
    clave_poly = bloque_chacha(clave, 0, nonce)[:32]     # clave de un solo uso
    datos_mac = (asociados + relleno16(asociados) + cifrado + relleno16(cifrado)
                 + struct.pack("<QQ", len(asociados), len(cifrado)))
    return poly1305(clave_poly, datos_mac)

clave_aead = bytes(range(0x80, 0xA0))
nonce_aead = bytes.fromhex("070000004041424344454647")
asociados = bytes.fromhex("50515253c0c1c2c3c4c5c6c7")
cifrado = chacha20(clave_aead, 1, nonce_aead, texto)
etiqueta = etiqueta_aead(clave_aead, nonce_aead, cifrado, asociados)
print(etiqueta.hex())  # => 1ae10b594f09e26a7e902ecbd0600691

alterado = bytearray(cifrado)
alterado[0] ^= 1                           # el receptor recalcula la etiqueta
recalculada = etiqueta_aead(clave_aead, nonce_aead, bytes(alterado), asociados)
print(hmac.compare_digest(recalculada, etiqueta))  # => False
```

La etiqueta es la del vector de la sección 2.8.2 del RFC, y un solo bit cambiado la invalida. El otro AEAD de TLS es **AES-GCM** (AES en modo contador más un MAC llamado GHASH). TLS 1.3 **solo** admite AEAD: sus *cipher suites* (RFC 8446, apéndice B.4) son `TLS_AES_128_GCM_SHA256`, `TLS_AES_256_GCM_SHA384`, `TLS_CHACHA20_POLY1305_SHA256` y dos con AES-CCM; el SHA del nombre es el hash de su HKDF.

## Diffie-Hellman: acordar un secreto a la vista de todos

Todo lo anterior supone una clave compartida. ¿Cómo se acuerda si un espía lee cada mensaje? Whitfield Diffie y Martin Hellman publicaron la respuesta en 1976. Se fijan en público un primo `p` y una base `g`; cada lado elige un número secreto (`a`, `b`), envía `g^a mod p` o `g^b mod p`, y eleva lo que recibe a su secreto. Los dos llegan a `g^(ab) mod p`:

```python
p, g = 23, 5
a, b = 6, 15                               # secretos, nunca viajan
A, B = pow(g, a, p), pow(g, b, p)          # públicos, viajan por la red
print(A, B, pow(B, a, p), pow(A, b, p))  # => 8 19 2 2
```

El espía ve 23, 5, 8 y 19. Para llegar al 2 necesita resolver `5^a ≡ 8 (mod 23)`: el **logaritmo discreto**. Con 23 se hace a mano; con un primo de 2.048 bits no se conoce ningún algoritmo clásico que lo haga en un tiempo razonable. Dos consecuencias:

- **DH no autentica.** Un atacante en medio puede hacer un DH con cada lado y leerlo todo: faltan las **firmas**.
- **Secreto hacia delante** (*forward secrecy*). Si `a` y `b` son nuevos en cada conexión y se tiran después (DH **efímero**), robar más tarde la clave del servidor no descifra el tráfico grabado. TLS 1.2 permitía que el cliente enviara el secreto cifrado con la clave RSA del certificado; TLS 1.3 lo eliminó (ejercicio 1).

## Curvas elípticas y X25519

El DH clásico necesita primos de 2.048 a 3.072 bits. Con **curvas elípticas** se logra la misma seguridad con claves de 32 bytes. La idea, sin matemáticas: los puntos de una curva sobre un cuerpo finito se pueden «sumar», y calcular `k·G` (sumar `G` consigo mismo `k` veces) es fácil, pero recuperar `k` desde `k·G` es mucho más difícil que el logaritmo discreto clásico. El protocolo es el mismo: `A = a·G`, `B = b·G`, secreto `a·B = b·A`.

**X25519** (RFC 7748) es DH sobre **Curve25519**, de Bernstein, módulo el primo 2^255 − 19. Usa solo la coordenada x y calcula `k·P` con la **escalera de Montgomery**, que recorre los bits de `k` haciendo las mismas operaciones sea el bit 0 o 1 (en C, eso la hace de tiempo constante):

```python
P25519 = 2**255 - 19

def x25519(escalar, u):
    k = bytearray(escalar)
    k[0] &= 248; k[31] &= 127; k[31] |= 64          # "clamping" del RFC 7748
    k = int.from_bytes(k, "little")
    x1 = int.from_bytes(u, "little") & ((1 << 255) - 1)
    x2, z2, x3, z3, cambio = 1, 0, x1, 1, 0
    for t in reversed(range(255)):
        bit = (k >> t) & 1
        cambio ^= bit
        if cambio:
            x2, x3, z2, z3 = x3, x2, z3, z2
        cambio = bit
        A, B = x2 + z2, x2 - z2
        AA, BB = A * A, B * B
        E = AA - BB
        DA, CB = (x3 - z3) * A, (x3 + z3) * B
        x3, z3 = (DA + CB) ** 2 % P25519, x1 * (DA - CB) ** 2 % P25519
        x2, z2 = AA * BB % P25519, E * (AA + 121665 * E) % P25519
    if cambio:
        x2, z2 = x3, z3
    return (x2 * pow(z2, P25519 - 2, P25519) % P25519).to_bytes(32, "little")
```

El vector de la sección 6.1 del RFC 7748 es un intercambio completo entre Alicia y Benito, con el punto base `u = 9`:

```python
base = (9).to_bytes(32, "little")
priv_a = bytes.fromhex("77076d0a7318a57d3c16c17251b26645df4c2f87ebc0992ab177fba51db92c2a")
priv_b = bytes.fromhex("5dab087e624a8a4b79e17f8b83800ee66f3bb1292618b6fd1c2f8b27ff88e0eb")
pub_a, pub_b = x25519(priv_a, base), x25519(priv_b, base)
print(pub_a.hex()[:32])  # => 8520f0098930a754748b7ddcb43ef75a
print(pub_b.hex()[:32])  # => de9edb7d7b7dc1b4d35b61c2ece43537
compartido = x25519(priv_a, pub_b)
print(compartido == x25519(priv_b, pub_a), compartido.hex()[:32])  # => True 4a5d9d5ba4ce2de1728e3bf480350f25
```

Esos 32 bytes públicos son el *key share* que tu navegador mete en el ClientHello, y el secreto compartido entra en el HKDF de TLS 1.3.

Un ordenador cuántico grande rompería el logaritmo discreto (y RSA) con el algoritmo de Shor; no existe, pero el tráfico grabado hoy se podría descifrar entonces. Por eso ya se negocian intercambios **híbridos** como `X25519MLKEM768`: X25519 junto a ML-KEM (FIPS 203, del NIST, 2024), que resisten mientras resista uno de los dos. El OpenSSL 4.1 de mi máquina lo ofrece por defecto (capítulo 22).

## Firmas digitales

Una **firma digital** usa dos claves: la **privada** firma y solo la tiene su dueño; la **pública** verifica que el mensaje lo firmó ella y no ha cambiado.

**RSA** (1977) se entiende con números pequeños: dos primos `p` y `q`, un módulo público `n = p·q`, un exponente público `e` y uno privado `d`, inverso de `e` módulo `(p−1)(q−1)`. Firmar es elevar el hash a `d`; verificar, elevar la firma a `e` y comparar. Funciona porque `(h^d)^e ≡ h (mod n)`, y calcular `d` sin `p` y `q` exige factorizar `n`:

```python
p_rsa, q_rsa, e = 61, 53, 17
n = p_rsa * q_rsa
d = pow(e, -1, (p_rsa - 1) * (q_rsa - 1))
print(n, d)  # => 3233 2753

def resumen_pequeno(m):
    return int.from_bytes(hashlib.sha256(m).digest()) % n   # solo para el juguete

def firmar(m):
    return pow(resumen_pequeno(m), d, n)

def verificar(m, firma):
    return pow(firma, e, n) == resumen_pequeno(m)

firma = firmar(b"mi key share es 19")
print(verificar(b"mi key share es 19", firma), verificar(b"mi key share es 18", firma))  # => True False
```

Las reales usan módulos de 2.048 bits o más y un relleno aleatorizado (**RSA-PSS**, el único admitido con RSA para firmar el *handshake* de TLS 1.3); firmar el hash «a pelo» permite falsificaciones. Con curvas elípticas están **ECDSA** (sobre P-256, muy extendida en certificados) y **Ed25519** (RFC 8032, determinista y más difícil de usar mal: ECDSA necesita un número aleatorio nuevo por firma, y la PlayStation 3 cayó en 2010 porque Sony repetía siempre el mismo).

En TLS 1.3 hay dos firmas: el servidor firma la transcripción del *handshake* (que incluye su *key share*) con la clave de su certificado, en **CertificateVerify**; y la autoridad de certificación firmó ese certificado. Así se cierra el agujero del atacante en medio (capítulo 22).

## Números aleatorios

Si el generador de secretos es predecible, lo demás da igual: el OpenSSL de Debian generó durante casi dos años solo 32.768 claves posibles (CVE-2008-0166), porque un parche le quitó casi toda la entropía. En Python, **`random`** (Mersenne Twister) sirve para simulaciones y es **predecible**: con 624 salidas de 32 bits se reconstruye su estado. **`secrets`** y `os.urandom` piden los bytes al kernel con `getrandom(2)` (*Sistemas operativos* 2):

```python
token = secrets.token_urlsafe(32)          # enlaces de un solo uso, API keys…
print(len(secrets.token_bytes(32)), len(token) >= 43)  # => 32 True
```

Si el valor protege algo (tokens, claves, sesiones), `secrets`; nunca `random`.

## Resumen

- TLS combina cifrado simétrico, MAC, firmas y Diffie-Hellman. No implementes ninguna para producción.
- **SHA-256**: resumen de 32 bytes con efecto avalancha; MD5 y SHA-1 están rotos; para contraseñas, Argon2 o bcrypt.
- `sha256(clave + mensaje)` cae ante la **extensión de longitud**; **HMAC** no. Compara con `hmac.compare_digest`.
- **HKDF** convierte un secreto en muchas claves independientes; TLS 1.3 deriva todas sus claves así.
- El *one-time pad* no se puede reutilizar, y un cifrador de flujo como **ChaCha20** tampoco puede repetir clave y nonce.
- Cifrar no impide modificar: TLS 1.3 solo usa **AEAD** (AES-GCM, ChaCha20-Poly1305).
- **Diffie-Hellman** y **X25519** acuerdan un secreto en público; efímeros, dan secreto hacia delante. Los híbridos con ML-KEM preparan TLS para los ordenadores cuánticos.
- Las **firmas** (RSA-PSS, ECDSA, Ed25519) evitan al atacante en medio. Los secretos salen de `secrets`, nunca de `random`.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un atacante graba hoy el tráfico TLS de un servidor y dentro de dos años roba su clave privada. ¿Qué descifra si el servidor usaba TLS 1.2 con intercambio RSA? ¿Y con TLS 1.3?</summary>

Con **intercambio RSA**, el cliente enviaba el secreto de la sesión cifrado con la clave pública del certificado. Ese mensaje está en la grabación: con la clave robada, el atacante descifra el secreto de **cada** sesión y deriva sus claves. Dos años de tráfico expuestos.

En **TLS 1.3** el intercambio es siempre (EC)DH **efímero**, y la clave del certificado solo **firma**. Con ella el atacante podría suplantar al servidor a partir de ahora, pero el tráfico grabado dependía de escalares que ya no existen. Es el secreto hacia delante.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe <code>verificar_webhook(secreto, cuerpo, cabecera)</code> para una cabecera al estilo de GitHub, <code>sha256=&lt;hex&gt;</code>, y pruébala con un cuerpo correcto, uno alterado y una cabecera mal formada.</summary>

La firma es el HMAC-SHA256 de los **bytes exactos** recibidos: si parseas el JSON y lo vuelves a serializar, cambian espacios u orden y no cuadra. Y se compara con `compare_digest`.

```python
def verificar_webhook(secreto, cuerpo, cabecera):
    prefijo = "sha256="
    if not cabecera.startswith(prefijo):
        return False
    esperada = hmac.new(secreto, cuerpo, hashlib.sha256).hexdigest()
    return hmac.compare_digest(esperada, cabecera[len(prefijo):])

secreto = b"s3cr3t0"
cuerpo = b'{"action":"opened","number":7}'
firma_ok = "sha256=" + hmac.new(secreto, cuerpo, hashlib.sha256).hexdigest()
print(verificar_webhook(secreto, cuerpo, firma_ok))  # => True
print(verificar_webhook(secreto, cuerpo.replace(b"7", b"8"), firma_ok))  # => False
print(verificar_webhook(secreto, cuerpo, "md5=abc"))  # => False
```
</details>

<details class="ej" markdown="1">
<summary>3. En una revisión ves que un servicio cifra los tokens de recuperación de contraseña con ChaCha20, una clave de la configuración y el nonce fijo <code>b"\x00" * 12</code>, y los guarda en la base de datos. ¿Qué problemas tiene y cómo lo arreglarías?</summary>

1. **Nonce repetido**: todos los tokens comparten *keystream*. Con una copia de la base de datos y un token conocido (el suyo), el atacante obtiene los demás.
2. **Sin autenticación**: ChaCha20 solo es maleable.
3. **No hacía falta cifrar**: el token no necesita descifrarse. Genéralo con `secrets.token_urlsafe(32)`, envíalo y guarda solo su **SHA-256** y su caducidad. Aquí un hash rápido basta porque el token tiene 256 bits aleatorios, no es una contraseña que se pueda adivinar.

Si hay que cifrar, un AEAD de `cryptography` con un nonce aleatorio **por mensaje**, guardado junto al cifrado.
</details>
