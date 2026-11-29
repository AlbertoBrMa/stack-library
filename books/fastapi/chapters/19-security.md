# Seguridad por dentro

La seguridad es la parte de una API donde más código se copia sin entender: un `OAuth2PasswordBearer` sacado del tutorial, un `jwt.decode` de un ejemplo de 2019, un `CORSMiddleware` con `allow_origins=["*"]` "porque si no, no funciona". Y es también donde un error no se nota hasta que alguien lo aprovecha.

En este capítulo vas a ver que `fastapi.security` no hace casi nada (y que eso es bueno), cómo se reparten el 401 y el 403, cómo guardar contraseñas con Argon2, qué es y qué no es un JWT, cómo funcionan los scopes y las API keys, y qué hace de verdad CORS, que no es lo que la mayoría cree. Termina con una lista de errores que verás una y otra vez en código generado por IA.

## Las clases de `fastapi.security` son dependencias

`OAuth2PasswordBearer`, `HTTPBearer`, `HTTPBasic`, `APIKeyHeader` y compañía son clases cuyas instancias son **invocables**: tienen un `async def __call__(self, request)`. Eso es exactamente lo que el sistema de dependencias sabe llamar (capítulo 12). Si lees `fastapi/security/oauth2.py`, el `__call__` de `OAuth2PasswordBearer` cabe en cinco líneas:

```py
async def __call__(self, request: HTTPConnection) -> str | None:
    authorization = request.headers.get("Authorization")
    scheme, param = get_authorization_scheme_param(authorization)
    if not authorization or scheme.lower() != "bearer":
        if self.auto_error:
            raise self.make_not_authenticated_error()
        return None
    return param
```

Lee la cabecera, separa `Bearer` del token y te lo devuelve. **No comprueba nada**: ni que el token sea válido, ni que no haya caducado, ni que el usuario exista. Eso lo haces tú.

¿Para qué sirven entonces? Para dos cosas:

1. **Extraer la credencial** del sitio correcto y responder 401 si falta.
2. **Documentarla en OpenAPI.** Todas heredan de `SecurityBase` y llevan un atributo `model` con la descripción del esquema. Cuando FastAPI genera el esquema (capítulo 16), busca en el árbol de dependencias las que son instancias de `SecurityBase` (`_is_security_scheme` en `fastapi/dependencies/models.py`) y las publica en `components/securitySchemes`. Por eso aparece el botón *Authorize* en `/docs`.

```python
from typing import Annotated
from fastapi import Depends, FastAPI
from fastapi.security import APIKeyHeader, HTTPBasic, HTTPBearer, OAuth2PasswordBearer
from fastapi.testclient import TestClient

oauth2 = OAuth2PasswordBearer(tokenUrl="token")
bearer = HTTPBearer()
basic = HTTPBasic()
clave = APIKeyHeader(name="X-API-Key")

app = FastAPI()

@app.get("/oauth2")
def con_oauth2(token: Annotated[str, Depends(oauth2)]):
    return {"token": token}

@app.get("/bearer")
def con_bearer(cred=Depends(bearer)):
    return {"token": cred.credentials}

@app.get("/basic")
def con_basic(cred=Depends(basic)):
    return {"usuario": cred.username}

@app.get("/clave")
def con_clave(k: Annotated[str, Depends(clave)]):
    return {"clave": k}

esquemas = app.openapi()["components"]["securitySchemes"]
print(esquemas["OAuth2PasswordBearer"]["flows"]["password"]["tokenUrl"])  # => token
print(esquemas["APIKeyHeader"])  # => {'type': 'apiKey', 'in': 'header', 'name': 'X-API-Key'}
```

## 401 frente a 403

Los dos códigos se confunden mucho, y FastAPI mismo los usó mal durante años:

- **401 Unauthorized** significa, pese al nombre, "**no sé quién eres**": faltan credenciales o no son válidas. La especificación de HTTP obliga a acompañarlo de una cabecera `WWW-Authenticate` que diga qué esquema usar.
- **403 Forbidden** significa "**sé quién eres y no puedes hacer esto**": el usuario está autenticado, pero no tiene permiso.

Hasta la 0.121, varias clases de seguridad (`HTTPBearer`, `APIKeyHeader`…) respondían **403** cuando faltaban las credenciales. La 0.122 lo corrigió: ahora todas responden **401** con su `WWW-Authenticate`. Compruébalo:

```python
cliente = TestClient(app)
for ruta in ["/oauth2", "/bearer", "/basic", "/clave"]:
    r = cliente.get(ruta)
    print(ruta, r.status_code, r.json()["detail"], r.headers["www-authenticate"])
```

```text
/oauth2 401 Not authenticated Bearer
/bearer 401 Not authenticated Bearer
/basic 401 Not authenticated Basic
/clave 401 Not authenticated APIKey
```

```python
print(cliente.get("/bearer", headers={"Authorization": "Token abc"}).status_code)  # => 401
print(cliente.get("/bearer", headers={"Authorization": "Bearer abc"}).json())  # => {'token': 'abc'}
```

Si tienes un frontend o unos tests que dependían del 403 antiguo, la documentación oficial propone heredar y sobrescribir `make_not_authenticated_error`, el método que construye la excepción:

```python
from fastapi import HTTPException

class BearerAntiguo(HTTPBearer):
    def make_not_authenticated_error(self) -> HTTPException:
        return HTTPException(status_code=403, detail="Not authenticated")

app_antigua = FastAPI()

@app_antigua.get("/")
def raiz(cred=Depends(BearerAntiguo())):
    return {}

print(TestClient(app_antigua).get("/").status_code)  # => 403
```

Con `auto_error=False`, la clase no lanza nada y devuelve `None`. Sirve para endpoints con autenticación **opcional** (contenido público con extras para usuarios registrados) o para combinar varios esquemas: pruebas el token y, si es `None`, la API key.

## Contraseñas: hash con Argon2

Una contraseña nunca se guarda: se guarda un **hash lento con sal**. Cada palabra importa:

- **Hash**: una función de un solo sentido. Para comprobar, se calcula el hash de lo que escribe el usuario y se compara.
- **Con sal**: un valor aleatorio distinto por usuario que entra en el hash. Dos usuarios con la misma contraseña tienen hashes distintos, y las tablas precalculadas no sirven.
- **Lento**: SHA-256 está diseñado para ser rápido; una GPU calcula miles de millones por segundo. Un hash de contraseñas está diseñado para ser **caro a propósito** en tiempo y memoria, de modo que probar millones de candidatas sea inviable.

Argon2 (en su variante `argon2id`) es el algoritmo recomendado hoy. La librería que usa la documentación de FastAPI es **pwdlib**, que sustituye a passlib (sin mantenimiento desde hace años):

```python
from pwdlib import PasswordHash

hasher = PasswordHash.recommended()
h1 = hasher.hash("correcto caballo pila grapa")
h2 = hasher.hash("correcto caballo pila grapa")

print(h1.startswith("$argon2id$v=19$m=65536,t=3,p=4$"))  # => True
print(h1 == h2)  # => False
print(hasher.verify("correcto caballo pila grapa", h1))  # => True
print(hasher.verify("otra", h1))  # => False
```

El hash es autodescriptivo: lleva el algoritmo, la versión, los parámetros (64 MiB de memoria, 3 pasadas, 4 hilos, los valores por defecto de pwdlib 0.4) y la sal. Por eso `verify` no necesita que le digas nada más, y por eso `h1 != h2` aunque la contraseña sea la misma.

Dos consecuencias para tu API:

- **Es trabajo de CPU que bloquea.** Unas decenas de milisegundos por hash. Hazlo en un endpoint o dependencia `def` (que va al pool de hilos, capítulo 4) o con `run_in_threadpool`; en un `async def` congelas el bucle de eventos durante ese tiempo.
- **Los parámetros cambian con los años.** `hasher.verify_and_update(contraseña, hash)` devuelve `(válida, hash_nuevo)`; si el hash guardado usa parámetros antiguos, `hash_nuevo` no es `None` y puedes actualizarlo en el login.

## JWT con pyjwt

Un JWT (JSON Web Token) son tres trozos en base64url separados por puntos: **cabecera** (algoritmo), **carga** (los *claims*: `sub`, `exp`…) y **firma**. Lo esencial:

- Está **firmado, no cifrado**. Cualquiera puede leer la carga; lo que no puede es cambiarla sin invalidar la firma. Nunca metas en él nada secreto.
- Con HS256, la firma es un HMAC con una **clave secreta** del servidor. Quien tenga la clave puede fabricar tokens válidos.
- No hay estado en el servidor: un token firmado es válido hasta su `exp`. **No se puede revocar** sin añadir algo (una lista de tokens revocados, tokens cortos con *refresh*).

```python
import jwt
from datetime import datetime, timedelta, timezone

CLAVE = "clave-de-ejemplo-de-al-menos-32-bytes!!"
ALGORITMO = "HS256"

ahora = datetime.now(timezone.utc)
token = jwt.encode({"sub": "ana", "exp": ahora + timedelta(minutes=15)}, CLAVE, algorithm=ALGORITMO)

print(token.count("."))  # => 2
print(jwt.decode(token, CLAVE, algorithms=[ALGORITMO])["sub"])  # => ana
print(jwt.decode(token, options={"verify_signature": False})["sub"])  # => ana
```

La última línea es la que debe quitarte la tentación de guardar datos sensibles en la carga: cualquiera la lee sin la clave.

`jwt.decode` comprueba la firma y, si están, `exp` y `nbf`. Cada fallo es una subclase de `jwt.InvalidTokenError`:

```python
def motivo(t, **kwargs):
    try:
        jwt.decode(t, CLAVE, **kwargs)
        return "válido"
    except jwt.InvalidTokenError as e:
        return type(e).__name__

caducado = jwt.encode({"sub": "ana", "exp": ahora - timedelta(seconds=1)}, CLAVE, algorithm=ALGORITMO)
falsificado = jwt.encode({"sub": "admin"}, "otra-clave-de-al-menos-32-bytes-xxxxx", algorithm=ALGORITMO)
sin_firma = jwt.encode({"sub": "admin"}, None, algorithm="none")

print(motivo(caducado, algorithms=[ALGORITMO]))  # => ExpiredSignatureError
print(motivo(falsificado, algorithms=[ALGORITMO]))  # => InvalidSignatureError
print(motivo(sin_firma, algorithms=[ALGORITMO]))  # => InvalidAlgorithmError
print(motivo(token))  # => DecodeError
```

El último caso es una protección de pyjwt: **exige** que pases `algorithms=`. Es la defensa contra el ataque clásico en el que el atacante pone `"alg": "none"` (o cambia RS256 por HS256) en la cabecera y la librería le hace caso. Pasa siempre una lista fija con el algoritmo que usas. Las versiones recientes de pyjwt (la 2.15 en mis pruebas) también avisan con `InsecureKeyLengthWarning` si la clave HMAC tiene menos de 32 bytes.

## Juntándolo todo: login y `get_current_user`

El flujo "password" de OAuth2 tiene dos partes: un endpoint que recibe usuario y contraseña **como formulario** y devuelve un token, y una dependencia que valida el token en el resto de endpoints. `OAuth2PasswordRequestForm` es una clase cuyos parámetros son `Form(...)`: `username`, `password`, `scope` (texto separado por espacios, que convierte en la lista `scopes`), `grant_type`, `client_id` y `client_secret`. Es un formulario y no JSON porque lo exige la especificación de OAuth2, y por eso necesita `python-multipart` (incluido en `fastapi[standard]`).

```python
from fastapi.security import OAuth2PasswordRequestForm

USUARIOS = {"ana": {"hash": hasher.hash("secreta"), "scopes": ["pedidos:leer"]}}
HASH_FALSO = hasher.hash("contraseña-que-nadie-usa")
oauth2 = OAuth2PasswordBearer(tokenUrl="token")
no_autenticado = HTTPException(401, "Credenciales no válidas", headers={"WWW-Authenticate": "Bearer"})

app = FastAPI()

@app.post("/token")
def login(form: Annotated[OAuth2PasswordRequestForm, Depends()]):
    usuario = USUARIOS.get(form.username)
    hash_guardado = usuario["hash"] if usuario else HASH_FALSO
    if not hasher.verify(form.password, hash_guardado) or usuario is None:
        raise no_autenticado
    permitidos = [s for s in form.scopes if s in usuario["scopes"]]
    carga = {"sub": form.username, "scope": " ".join(permitidos),
             "exp": datetime.now(timezone.utc) + timedelta(minutes=15)}
    return {"access_token": jwt.encode(carga, CLAVE, algorithm=ALGORITMO), "token_type": "bearer"}

def usuario_actual(token: Annotated[str, Depends(oauth2)]) -> str:
    try:
        carga = jwt.decode(token, CLAVE, algorithms=[ALGORITMO])
    except jwt.InvalidTokenError:
        raise no_autenticado
    if carga.get("sub") not in USUARIOS:
        raise no_autenticado
    return carga["sub"]

@app.get("/yo")
def yo(usuario: Annotated[str, Depends(usuario_actual)]):
    return {"usuario": usuario}

cliente = TestClient(app)
r = cliente.post("/token", data={"username": "ana", "password": "secreta", "scope": "pedidos:leer"})
token_ana = r.json()["access_token"]
print(r.json()["token_type"])  # => bearer
print(cliente.get("/yo", headers={"Authorization": f"Bearer {token_ana}"}).json())  # => {'usuario': 'ana'}
print(cliente.post("/token", data={"username": "ana", "password": "mal"}).status_code)  # => 401
print(cliente.post("/token", data={"username": "nadie", "password": "x"}).status_code)  # => 401
print(cliente.get("/yo", headers={"Authorization": "Bearer basura"}).status_code)  # => 401
```

Detalles que no son decorativos:

- **`HASH_FALSO`**: si el usuario no existe, se verifica igualmente contra un hash. Si no, "usuario inexistente" respondería en microsegundos y "contraseña incorrecta" en decenas de milisegundos, y un atacante podría averiguar qué usuarios existen midiendo tiempos.
- **El mismo mensaje** para usuario inexistente y contraseña incorrecta, por la misma razón.
- **`login` y `usuario_actual` son `def`**: Argon2 y la verificación del token son CPU; van al pool de hilos.
- **El token solo lleva los scopes que el usuario tiene**, no los que pide.
- **`usuario_actual` comprueba que el usuario sigue existiendo.** En una app real, consulta la base de datos (y si está activo): el token puede sobrevivir a la cuenta.

## Scopes con `Security`

Un *scope* es un permiso con nombre (`pedidos:leer`, `pedidos:escribir`). `Security` es una subclase de `Depends` con un campo más, `scopes`. FastAPI junta los scopes de toda la cadena de dependencias (`_get_oauth_scopes`) y se los pasa a cualquier dependencia que declare un parámetro de tipo `SecurityScopes`. Además, los publica en OpenAPI en el `security` de la operación.

```python
from fastapi import Security
from fastapi.security import SecurityScopes

def usuario_con_permisos(scopes_requeridos: SecurityScopes, token: Annotated[str, Depends(oauth2)]) -> str:
    try:
        carga = jwt.decode(token, CLAVE, algorithms=[ALGORITMO])
    except jwt.InvalidTokenError:
        raise no_autenticado
    concedidos = set(carga.get("scope", "").split())
    faltan = [s for s in scopes_requeridos.scopes if s not in concedidos]
    if faltan:
        raise HTTPException(403, f"Faltan permisos: {' '.join(faltan)}")
    return carga["sub"]

@app.get("/pedidos")
def pedidos(usuario: Annotated[str, Security(usuario_con_permisos, scopes=["pedidos:leer"])]):
    return {"pedidos": [], "de": usuario}

@app.delete("/pedidos/{pid}")
def borrar(pid: int, usuario: Annotated[str, Security(usuario_con_permisos, scopes=["pedidos:escribir"])]):
    return None

cabeceras = {"Authorization": f"Bearer {token_ana}"}
print(cliente.get("/pedidos", headers=cabeceras).json())  # => {'pedidos': [], 'de': 'ana'}
r = cliente.delete("/pedidos/1", headers=cabeceras)
print(r.status_code, r.json())  # => 403 {'detail': 'Faltan permisos: pedidos:escribir'}
```

Aquí el 403 es el código correcto: el token es válido, pero no da permiso para esto (la especificación de los tokens Bearer, RFC 6750, lo llama `insufficient_scope`). Fíjate en que **FastAPI no comprueba los scopes**: solo te dice cuáles se requieren. Si olvidas la comparación, `Security(..., scopes=[...])` no protege nada.

## API keys

Para integraciones entre servidores (un webhook, un cliente interno) un token de usuario es demasiado; basta una clave larga y aleatoria. `APIKeyHeader`, `APIKeyQuery` y `APIKeyCookie` la extraen y la documentan; la comprobación es tuya:

```python
import hashlib, secrets

clave_emitida = secrets.token_urlsafe(32)  # se le enseña al cliente una sola vez
CLAVES = {hashlib.sha256(clave_emitida.encode()).hexdigest(): "servicio-facturas"}

def cliente_api(k: Annotated[str, Depends(APIKeyHeader(name="X-API-Key"))]) -> str:
    resumen = hashlib.sha256(k.encode()).hexdigest()
    for guardado, nombre in CLAVES.items():
        if secrets.compare_digest(resumen, guardado):
            return nombre
    raise HTTPException(401, "API key no válida", headers={"WWW-Authenticate": "APIKey"})

@app.get("/interno")
def interno(quien: Annotated[str, Depends(cliente_api)]):
    return {"cliente": quien}

print(cliente.get("/interno", headers={"X-API-Key": clave_emitida}).json())  # => {'cliente': 'servicio-facturas'}
print(cliente.get("/interno", headers={"X-API-Key": "inventada"}).status_code)  # => 401
```

- **Guarda el hash, no la clave.** Aquí basta SHA-256: una clave de 32 bytes aleatorios no se puede adivinar, así que no hace falta un hash lento como con las contraseñas, que eligen personas.
- **`secrets.compare_digest`** compara en tiempo constante; `==` se detiene en el primer carácter distinto y filtra información por el tiempo.
- **Evita `APIKeyQuery`**: la URL acaba en logs de proxies, en el historial del navegador y en la cabecera `Referer`.

## CORS explicado de verdad

La **política del mismo origen** es una regla **del navegador**: el JavaScript de `https://app.ejemplo.com` no puede **leer** las respuestas de `https://api.ejemplo.com` (otro origen: cambia el esquema, el host o el puerto). CORS es el mecanismo para que el servidor diga "a este origen, sí". Tres ideas que lo aclaran todo:

1. **Quien aplica CORS es el navegador, no tu API.** `curl`, Postman, otro servidor o un script ignoran CORS por completo. No es una medida de seguridad de tu API; es una relajación controlada de una protección del navegador.
2. **Peticiones "simples" y *preflight*.** Un `GET` o un `POST` de formulario sin cabeceras raras se envía directamente; el navegador mira la respuesta y, si no trae `Access-Control-Allow-Origin` adecuado, impide que el JavaScript la lea. Cualquier otra cosa (`Authorization`, `Content-Type: application/json`, `PUT`, `DELETE`) dispara antes un **preflight**: un `OPTIONS` con `Origin`, `Access-Control-Request-Method` y `Access-Control-Request-Headers`. Solo si la respuesta lo autoriza se envía la petición real.
3. **La petición simple llega y se ejecuta.** CORS impide leer la respuesta, no que el servidor la procese.

`CORSMiddleware` hace exactamente eso:

```python
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=["https://app.ejemplo.com"],
                   allow_methods=["GET", "POST"], allow_headers=["Authorization"], allow_credentials=True)
contador = {"n": 0}

@app.post("/like")
def like():
    contador["n"] += 1
    return contador

c = TestClient(app)
pre = c.options("/like", headers={"Origin": "https://app.ejemplo.com", "Access-Control-Request-Method": "POST",
                                  "Access-Control-Request-Headers": "authorization"})
print(pre.status_code, pre.headers["access-control-allow-origin"])  # => 200 https://app.ejemplo.com
print(c.options("/like", headers={"Origin": "https://malo.com", "Access-Control-Request-Method": "POST"}).text)  # => Disallowed CORS origin
r = c.post("/like", headers={"Origin": "https://malo.com"})
print(r.status_code, r.json(), r.headers.get("access-control-allow-origin"))  # => 200 {'n': 1} None
```

La última línea es la importante: el origen no permitido **ha sumado un like**. El navegador no dejará al JavaScript de `malo.com` leer la respuesta, pero el efecto ya ha ocurrido. Por eso CORS **no protege contra CSRF**: si autenticas con cookies, necesitas además `SameSite` en la cookie, tokens CSRF o exigir un `Content-Type` JSON (que fuerza el *preflight*; recuerda el `strict_content_type` del capítulo 9).

Sobre la configuración:

- `allow_origins=["*"]` con `allow_credentials=True` no es "permitir todo": la especificación prohíbe `*` con credenciales, y Starlette lo resuelve **reflejando el origen de la petición**, sea cual sea. Es decir, cualquier web puede hacer peticiones con las cookies de tus usuarios y leer la respuesta. Lista los orígenes explícitamente.
- Si autenticas con `Authorization: Bearer` (no con cookies), no necesitas `allow_credentials`, pero sí `allow_headers=["Authorization"]`.
- Recuerda los dos fallos que parecen de CORS sin serlo: un 500 (sale de `ServerErrorMiddleware`, por encima de CORS, capítulo 17) y una respuesta de un middleware añadido después de CORS (capítulo 18).

## Errores típicos en código generado por IA

Al revisar código de autenticación generado, busca esto:

1. **`jwt.decode(token, CLAVE)` sin `algorithms=`** o con `options={"verify_signature": False}` "para depurar". El primero lo rechaza pyjwt 2; el segundo acepta cualquier token.
2. **Clave fija en el código** (`SECRET_KEY = "secret"`). Va en una variable de entorno (capítulo 25), larga y aleatoria (`secrets.token_urlsafe(32)`).
3. **Tokens sin `exp`**, o con caducidades de semanas sin forma de revocarlos.
4. **Contraseñas con SHA-256 o MD5**, o el `passlib` de ejemplos antiguos. Usa Argon2 con pwdlib.
5. **Hash de contraseñas en `async def`**, que bloquea el bucle en cada login.
6. **Mensajes distintos** para "usuario no existe" y "contraseña incorrecta", o ninguna verificación cuando el usuario no existe.
7. **`Security(..., scopes=...)` sin comparar los scopes** en la dependencia.
8. **Autenticación en un middleware** que lanza `HTTPException` (acaba en 500) y no aparece en OpenAPI (capítulo 18).
9. **Comparar claves con `==`** y guardarlas en claro.
10. **`allow_origins=["*"]` con `allow_credentials=True`**, o creer que CORS protege la API.
11. **Confiar en el token sin mirar la base de datos**: usuarios borrados o desactivados que siguen entrando hasta que caduca.
12. **403 para "no autenticado"** (o 401 para "sin permisos"), que confunde al frontend sobre si debe redirigir al login.

## Resumen

- Las clases de `fastapi.security` son dependencias que extraen la credencial, responden 401 si falta y la documentan en OpenAPI. No validan nada.
- 401 es "no sé quién eres" (con `WWW-Authenticate`); 403, "no puedes hacer esto". Desde la 0.122 todas las clases responden 401 si faltan credenciales; `make_not_authenticated_error` permite cambiarlo. `auto_error=False` las hace opcionales.
- Las contraseñas se guardan con un hash lento y con sal: Argon2id con pwdlib. Es CPU: hazlo en `def`.
- Un JWT está firmado, no cifrado, y no se puede revocar. Pasa siempre `algorithms=[...]`, pon `exp` y usa una clave larga fuera del código.
- `OAuth2PasswordRequestForm` lee un formulario. En el login, verifica contra un hash falso si el usuario no existe y usa el mismo mensaje.
- `Security(dep, scopes=[...])` acumula scopes que tu dependencia recibe en `SecurityScopes`; compararlos es tu trabajo, y el fallo es un 403.
- API keys: aleatorias, guardadas como hash, comparadas con `compare_digest`, en cabecera.
- CORS lo aplica el navegador, solo impide **leer** respuestas, y no sustituye a la protección CSRF.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un compañero dice: "He puesto `OAuth2PasswordBearer` en el endpoint, así que ya está protegido". ¿Qué le contestas?</summary>

Que solo ha conseguido que el endpoint exija una cabecera `Authorization: Bearer <algo>`. El `__call__` de `OAuth2PasswordBearer` devuelve lo que venga detrás de `Bearer` sin comprobarlo:

```python
demo = FastAPI()

@demo.get("/")
def raiz(token: Annotated[str, Depends(OAuth2PasswordBearer(tokenUrl="token"))]):
    return {"token": token}

print(TestClient(demo).get("/", headers={"Authorization": "Bearer hola"}).json())  # => {'token': 'hola'}
```

La protección real está en la dependencia que decodifica y verifica el token (firma, `exp`, algoritmo) y comprueba que el usuario existe y está activo, como `usuario_actual`.
</details>

<details class="ej" markdown="1">
<summary>2. Añade un endpoint `/admin` que exija el scope `admin` y comprueba que el token de Ana (que solo tiene `pedidos:leer`) recibe un 403 y una petición sin token, un 401.</summary>

Reutilizando `usuario_con_permisos` y la app del login:

```python
app = cliente.app

@app.get("/admin")
def admin(usuario: Annotated[str, Security(usuario_con_permisos, scopes=["admin"])]):
    return {"hola": usuario}

print(cliente.get("/admin", headers=cabeceras).status_code)  # => 403
print(cliente.get("/admin").status_code)  # => 401
```

El 401 lo produce `OAuth2PasswordBearer` antes de llegar a tu código (no hay cabecera). El 403 lo produce tu comprobación de scopes: el token es válido, pero no incluye `admin`. Ana no podría conseguir ese scope pidiéndolo en el login, porque `login` solo firma los scopes que el usuario tiene.
</details>

<details class="ej" markdown="1">
<summary>3. Tu API usa cookies de sesión y `CORSMiddleware(allow_origins=["*"], allow_credentials=True)`. Explica qué puede hacer una web maliciosa que visite uno de tus usuarios.</summary>

Con esa configuración, Starlette responde con `Access-Control-Allow-Origin` igual al **origen de la petición**, sea cual sea, más `Access-Control-Allow-Credentials: true`:

```python
app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True)
app.get("/perfil")(lambda: {"email": "ana@ejemplo.com"})
r = TestClient(app).get("/perfil", headers={"Origin": "https://malo.com"})
print(r.headers["access-control-allow-origin"], r.headers["access-control-allow-credentials"])  # => https://malo.com true
```

Así que el JavaScript de `malo.com` puede hacer `fetch("https://api.tuya.com/perfil", {credentials: "include"})`: el navegador adjunta la cookie del usuario y, como la respuesta autoriza a `malo.com`, le deja **leer** los datos. Puede leer cualquier cosa que el usuario pueda ver y, con *preflight* autorizado, también modificar.

(Si la cookie tiene `SameSite=Lax` o `Strict`, el navegador no la enviará en ese `fetch` entre sitios, lo que mitiga el ataque; pero no conviene depender solo de eso.)

La corrección: listar los orígenes reales del frontend en `allow_origins`, mantener `SameSite` en la cookie y, para peticiones que cambian datos, protección CSRF.
</details>
