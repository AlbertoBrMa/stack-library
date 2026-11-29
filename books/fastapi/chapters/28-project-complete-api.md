# Proyecto final: una API completa

Este es el proyecto que junta el libro entero. Vas a construir, con FastAPI de verdad y sin atajos, una API de notas personales: usuarios que se registran, inician sesión y reciben un JWT; notas que solo ve su dueño, con listado paginado, actualización parcial y borrado; una exportación en streaming; y una batería de pruebas que la recorre de punta a punta sin red. Es pequeña, pero tiene las mismas decisiones que una API de empresa: dónde vive la sesión de la base de datos, qué se devuelve cuando algo no existe, cómo se separa el contrato de la API del modelo de la base de datos y qué hay que probar.

Repasa antes estos capítulos: rutas y su orden (capítulo 7), parámetros y cuerpo (capítulos 8 y 9), respuestas y filtrado (capítulo 11), dependencias y dependencias con `yield` (capítulos 12 y 13), lifespan (capítulo 14), seguridad (capítulo 19), streaming (capítulo 20), bases de datos (capítulo 23), testing (capítulo 24) y estructura del proyecto (capítulo 25).

!!! nota "Cómo hacer este proyecto"
    Hazlo **sin IA**. Pide ayuda solo para entender conceptos (con el botón de cada sección), no para escribir el código. Es el último proyecto del libro y el más parecido a tu trabajo diario: si lo escribes tú, sabrás explicar cada línea en una revisión de código. Las pistas están plegadas y la solución, al final.

## Qué vas a construir

Una función `crear_app(*, secreto, minutos_token=30)` que devuelve una app de FastAPI nueva, con su propia base de datos SQLite en memoria. Se usa así:

```py
import os

app = crear_app(secreto=os.environ["SECRETO_JWT"])  # en main.py; luego: fastapi run main.py
```

Y desde otra terminal:

```text
$ curl -X POST localhost:8000/usuarios -H 'Content-Type: application/json' \
       -d '{"email": "ana@example.com", "password": "contraseña-larga"}'
{"id":1,"email":"ana@example.com"}                                       ← 201

$ curl -X POST localhost:8000/token -d 'username=ana@example.com&password=contraseña-larga'
{"access_token":"eyJhbGciOiJIUzI1NiIs...","token_type":"bearer"}

$ curl -X POST localhost:8000/notas -H "Authorization: Bearer $TOKEN" \
       -H 'Content-Type: application/json' -d '{"titulo": "Comprar pan"}'
{"id":1,"titulo":"Comprar pan","contenido":"","hecha":false}             ← 201

$ curl localhost:8000/notas/exportar -H "Authorization: Bearer $TOKEN"
{"id":1,"titulo":"Comprar pan","contenido":"","hecha":false}
{"id":2,"titulo":"Llamar al banco","contenido":"","hecha":true}          ← JSON Lines
```

Los endpoints:

| Método y ruta | Qué hace | Respuestas |
|---|---|---|
| `POST /usuarios` | Registro con `email` y `password` (mínimo 8 caracteres) | 201, 409 si el email existe, 422 |
| `POST /token` | Login con formulario OAuth2 (`username`, `password`) | 200 con el token, 401 |
| `GET /usuarios/yo` | El usuario del token | 200, 401 |
| `POST /notas` | Crea una nota (`titulo` obligatorio y no vacío, `contenido` opcional) | 201, 401, 422 |
| `GET /notas?limit=&offset=` | Tus notas, por id; `limit` entre 1 y 100 (20 por defecto) | 200, 401, 422 |
| `GET /notas/exportar` | Todas tus notas en JSON Lines, en streaming | 200, 401 |
| `GET /notas/{id}` | Una nota tuya | 200, 401, 404 |
| `PATCH /notas/{id}` | Cambia solo los campos enviados (`null` no vale) | 200, 401, 404, 422 |
| `DELETE /notas/{id}` | Borra la nota | 204 sin cuerpo, 401, 404 |
| `GET /salud` | Comprobación de vida | 200 |

## Las pruebas

`comprobar` recibe tu función `crear_app` y crea varias apps independientes: así comprueba también que cada una tiene su propia base de datos y su propio secreto. Usa `TestClient` dentro de `with` para que se ejecute el lifespan (capítulo 24):

```python
import json

from fastapi.testclient import TestClient


def _registrar(c, email, password="contraseña-larga"):
    return c.post("/usuarios", json={"email": email, "password": password})


def _token(c, email, password="contraseña-larga"):
    r = c.post("/token", data={"username": email, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def comprobar(app_factory):
    # Etapa 1: usuarios y base de datos
    with TestClient(app_factory(secreto="s" * 32)) as c:
        r = _registrar(c, "ana@example.com")
        assert r.status_code == 201, r.text
        assert set(r.json()) == {"id", "email"}, "la respuesta no puede incluir la contraseña ni el hash"
        assert _registrar(c, "ana@example.com").status_code == 409, "email duplicado"
        assert _registrar(c, "no-es-un-email").status_code == 422
        assert _registrar(c, "corta@example.com", "123").status_code == 422
    with TestClient(app_factory(secreto="s" * 32)) as c:
        assert _registrar(c, "ana@example.com").status_code == 201, "cada app, su propia base de datos"

        # Etapa 2: contraseñas y JWT
        mal = c.post("/token", data={"username": "ana@example.com", "password": "otra-cosa"})
        assert mal.status_code == 401 and mal.headers.get("www-authenticate") == "Bearer"
        nadie = c.post("/token", data={"username": "nadie@example.com", "password": "otra-cosa"})
        assert nadie.status_code == 401 and nadie.json() == mal.json(), "no reveles qué usuarios existen"
        ana = _token(c, "ana@example.com")
        assert c.get("/usuarios/yo", headers=ana).json()["email"] == "ana@example.com"
        assert c.get("/usuarios/yo").status_code == 401
        assert c.get("/usuarios/yo", headers={"Authorization": "Bearer basura"}).status_code == 401

        # Etapa 3: CRUD de notas con propietario
        _registrar(c, "beto@example.com")
        beto = _token(c, "beto@example.com")
        r = c.post("/notas", json={"titulo": "Comprar pan"}, headers=ana)
        assert r.status_code == 201, r.text
        nota = r.json()
        assert nota["titulo"] == "Comprar pan" and nota["contenido"] == "" and nota["hecha"] is False
        for i in range(3):
            c.post("/notas", json={"titulo": f"Nota {i}", "contenido": "x"}, headers=ana)
        c.post("/notas", json={"titulo": "De Beto"}, headers=beto)
        assert len(c.get("/notas", headers=ana).json()) == 4
        assert [n["titulo"] for n in c.get("/notas?limit=2&offset=1", headers=ana).json()] == ["Nota 0", "Nota 1"]
        assert c.get("/notas?limit=500", headers=ana).status_code == 422
        assert c.get(f"/notas/{nota['id']}", headers=beto).status_code == 404, "la nota de otro no existe para ti"
        r = c.patch(f"/notas/{nota['id']}", json={"hecha": True}, headers=ana)
        assert r.status_code == 200 and r.json()["hecha"] is True and r.json()["titulo"] == "Comprar pan"
        assert c.patch(f"/notas/{nota['id']}", json={"titulo": None}, headers=ana).status_code == 422
        assert c.delete(f"/notas/{nota['id']}", headers=beto).status_code == 404
        r = c.delete(f"/notas/{nota['id']}", headers=ana)
        assert r.status_code == 204 and r.content == b""
        assert c.get(f"/notas/{nota['id']}", headers=ana).status_code == 404
        assert c.post("/notas", json={"titulo": ""}, headers=ana).status_code == 422

        # Etapa 4: exportar en streaming (JSON Lines)
        with c.stream("GET", "/notas/exportar", headers=ana) as r:
            assert r.status_code == 200
            assert r.headers["content-type"].startswith("application/jsonl")
            lineas = [json.loads(linea) for linea in r.iter_lines() if linea]
        assert [n["titulo"] for n in lineas] == ["Nota 0", "Nota 1", "Nota 2"]
        assert c.get("/notas/exportar").status_code == 401

    # Etapa 5: robustez del token y salud
    with TestClient(app_factory(secreto="a" * 32)) as c:
        _registrar(c, "eva@example.com")
        de_otra_app = _token(c, "eva@example.com")
    with TestClient(app_factory(secreto="b" * 32)) as c:
        _registrar(c, "eva@example.com")
        assert c.get("/usuarios/yo", headers=_token(c, "eva@example.com")).status_code == 200
        assert c.get("/usuarios/yo", headers=de_otra_app).status_code == 401, "firmado con otro secreto"
    with TestClient(app_factory(secreto="c" * 32, minutos_token=-1)) as c:
        _registrar(c, "eva@example.com")
        caducado = _token(c, "eva@example.com")
        assert c.get("/usuarios/yo", headers=caducado).status_code == 401, "token caducado"
        assert c.get("/salud").json() == {"estado": "ok"}
    return "todas las pruebas superadas"
```

## Etapa 1: la fábrica, la base de datos y los usuarios

Empieza por el esqueleto que usarás en todas las etapas:

- **Dos familias de modelos.** Los del ORM (`Usuario`, con `id`, `email` único y `hash_password`) describen tablas. Los de Pydantic describen el contrato de la API: `UsuarioNuevo` (entrada, con `EmailStr` y `Field(min_length=8)`) y `UsuarioPublico` (salida, **sin** contraseña ni hash). Mezclarlos es como acaba un hash de contraseña en una respuesta JSON (capítulos 11 y 23).
- **La fábrica.** `crear_app` crea la app con un lifespan (capítulo 14) que construye el motor de SQLAlchemy, crea las tablas, guarda una fábrica de sesiones en `app.state` y cierra el motor al apagarse. Los endpoints van en `APIRouter` de módulo que la fábrica incluye (capítulo 25).
- **La sesión por petición.** Una dependencia con `yield` (capítulo 13) que abre una sesión, hace `commit` si todo va bien y `rollback` si salta una excepción.
- **`POST /usuarios`**: guarda el hash (todavía puedes guardar la contraseña tal cual y cambiarlo en la etapa 2) y responde 201. Si el email ya existe, 409.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué <code>StaticPool</code> con SQLite en memoria?</summary>

Con `sqlite://`, **cada conexión** es una base de datos nueva y vacía. Si el pool abriera una conexión para crear las tablas y otra para la primera petición, la petición no vería ninguna tabla. `StaticPool` mantiene una única conexión y la reutiliza siempre. Como los endpoints `def` se ejecutan en el pool de hilos (capítulo 4), además necesitas `connect_args={"check_same_thread": False}`: por defecto, `sqlite3` no deja usar una conexión desde un hilo distinto del que la creó. Es una configuración para pruebas: en producción usarías PostgreSQL con un pool normal.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿cómo detecto el email duplicado sin una consulta previa?</summary>

Consultar primero ("¿existe este email?") y luego insertar tiene una carrera: dos peticiones simultáneas pueden pasar la consulta a la vez. Deja que lo decida la base de datos con la restricción `unique=True`. Para capturar el error **dentro** del endpoint, fuerza el `INSERT` con `sesion.flush()` en un `try`, y convierte el `IntegrityError` en una `HTTPException(409)`. Si esperases al `commit` de la dependencia, el error saltaría después del endpoint y acabaría en un 500.
</details>

## Etapa 2: contraseñas y JWT

- Guarda las contraseñas con `PasswordHash.recommended()` de pwdlib, que usa Argon2 (capítulo 19).
- `POST /token` recibe `OAuth2PasswordRequestForm` como dependencia (es un formulario, no JSON). Si el usuario no existe o la contraseña no coincide, 401 con la cabecera `WWW-Authenticate: Bearer` y **el mismo mensaje** en los dos casos. Si todo va bien, firma un JWT con `pyjwt` (HS256) que lleve `sub` (el id del usuario) y `exp` (ahora más `minutos_token`).
- Una dependencia `usuario_actual` usa `OAuth2PasswordBearer(tokenUrl="token")` para leer la cabecera, decodifica y valida el token, y carga el usuario. Cualquier problema, 401.
- `GET /usuarios/yo` devuelve el usuario de esa dependencia.

<details class="ej" markdown="1">
<summary>Pista: el login con un usuario inexistente responde más rápido</summary>

Si el usuario no existe y devuelves el 401 enseguida, la respuesta tarda unos milisegundos; si existe, tarda lo que tarda Argon2 en verificar (decenas de milisegundos, a propósito). Midiendo tiempos, un atacante puede averiguar qué emails están registrados. La solución es verificar **siempre** un hash: el del usuario o, si no existe, uno ficticio calculado una vez al importar el módulo.
</details>

<details class="ej" markdown="1">
<summary>Pista: <code>jwt.decode</code> lanza excepciones distintas</summary>

Todas las que interesan heredan de `jwt.InvalidTokenError`: firma incorrecta, token mal formado, `ExpiredSignatureError`… Captura esa base y convierte el error en 401. Pasa siempre `algorithms=["HS256"]` explícitamente: aceptar el algoritmo que diga el propio token es una vulnerabilidad clásica. Y guarda `sub` como **texto** (`str(usuario.id)`): la especificación de JWT dice que es una cadena, y las versiones recientes de pyjwt lo validan al decodificar.
</details>

## Etapa 3: CRUD de notas con propietario

- El modelo `Nota` del ORM lleva `propietario_id` (clave ajena a `usuarios.id`), `titulo`, `contenido` (`""` por defecto) y `hecha` (`False` por defecto).
- `POST /notas` crea la nota del usuario actual y responde 201. `GET /notas` lista solo sus notas, ordenadas por id, con `limit` y `offset` validados con `Query(ge=..., le=...)`.
- Una dependencia `nota_propia(nota_id, ...)` carga la nota y lanza 404 si no existe **o si es de otro**. Los endpoints de leer, cambiar y borrar la reciben ya cargada.
- `PATCH` cambia solo los campos enviados. `DELETE` responde 204 sin cuerpo.

<details class="ej" markdown="1">
<summary>Pista: ¿404 o 403 para la nota de otro usuario?</summary>

Un 403 confirma que la nota existe, y con ids consecutivos eso permite contar las notas de todo el sistema. Para quien no es su dueño, la nota no existe: 404. Poner la comprobación en una dependencia (`nota_propia`) y no repetirla en cada endpoint es lo que evita el fallo más común de las APIs, la autorización olvidada en un endpoint (lo que OWASP llama BOLA, *broken object level authorization*), muy frecuente en código generado por IA.
</details>

<details class="ej" markdown="1">
<summary>Pista: <code>PATCH</code> con campos omitidos frente a <code>null</code></summary>

Declara un modelo `NotaCambios` con todos los campos opcionales (`= None`) y aplica solo los que llegaron con `model_dump(exclude_unset=True)` (capítulo 11). Queda un hueco: `{"titulo": null}` pasaría la validación y dejaría la nota sin título. Un `field_validator` que rechace `None` lo cierra, porque Pydantic no valida los valores por defecto (salvo con `validate_default=True`, capítulo 9): el validador solo se ejecuta cuando el campo viene en el JSON.
</details>

## Etapa 4: exportar en streaming

`GET /notas/exportar` devuelve todas las notas del usuario como JSON Lines: un objeto JSON por línea, enviado según se lee de la base de datos, sin construir la lista entera en memoria.

<details class="ej" markdown="1">
<summary>Pista: no hace falta <code>StreamingResponse</code></summary>

Desde la 0.134, un endpoint que es un **generador** y declara como tipo de retorno `Iterator[NotaPublica]` (o `AsyncIterator`) se envía como JSON Lines con `media_type="application/jsonl"`: FastAPI valida y serializa cada elemento según sale del generador (capítulo 20). Para leer de la base de datos por tandas en lugar de cargarlo todo, `sesion.scalars(consulta).yield_per(100)`.
</details>

<details class="ej" markdown="1">
<summary>Pista: la prueba de exportar devuelve 422</summary>

Revisa el **orden** de las rutas (capítulo 7). Si `GET /notas/{nota_id}` está registrada antes que `GET /notas/exportar`, la plantilla `/notas/{nota_id}` encaja con `/notas/exportar` (el parámetro de ruta acepta cualquier texto), FastAPI intenta convertir `"exportar"` en `int` y responde 422. Registra antes la ruta fija.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿sigue abierta la sesión mientras el generador lee?</summary>

Sí. Desde la 0.118, la salida de una dependencia con `yield` de ámbito `"request"` (el de por defecto) se ejecuta **después de enviar la respuesta**, y eso incluye el cuerpo en streaming (capítulos 13 y 20). Si declarases la dependencia con `Depends(get_sesion, scope="function")`, la salida de la dependencia se ejecutaría al volver el endpoint, que en un generador es antes de producir el primer elemento. Lo peor es que puede pasar desapercibido: una `Session` de SQLAlchemy cerrada se puede volver a usar (abre otra transacción), así que el generador seguiría leyendo, pero ya fuera del `commit`/`rollback` de tu dependencia.
</details>

## Etapa 5: robustez y tus propias pruebas

Las últimas pruebas atacan el token: uno firmado con otro secreto y uno ya caducado (con `minutos_token=-1`, el token nace caducado) tienen que dar 401. Añade también `GET /salud`. Si has seguido las pistas, probablemente ya pasen.

Después, lleva las pruebas a pytest, que es donde vivirán en un proyecto real (capítulo 24). La fábrica hace que cada test tenga su app y su base de datos:

```py
# tests/conftest.py
import pytest
from fastapi.testclient import TestClient

from notas.app import crear_app


@pytest.fixture
def cliente():
    with TestClient(crear_app(secreto="secreto-de-pruebas" * 2)) as c:
        yield c


@pytest.fixture
def ana(cliente):
    cliente.post("/usuarios", json={"email": "ana@example.com", "password": "contraseña-larga"})
    r = cliente.post("/token", data={"username": "ana@example.com", "password": "contraseña-larga"})
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_no_veo_notas_ajenas(cliente, ana):
    ...
```

Divide `comprobar` en tests pequeños con nombres que expliquen la regla (`test_login_no_revela_si_el_email_existe`), y añade uno que cuente las consultas del listado como en el capítulo 23.

<details class="ej" markdown="1">
<summary>Pista: los tests tardan porque Argon2 es lento a propósito</summary>

Cada hash con los parámetros recomendados tarda decenas de milisegundos. En una suite con cientos de tests se nota. Una opción es hacer configurable el `PasswordHash` (por ejemplo, como dependencia que en los tests sustituyes con `dependency_overrides`, capítulo 13) y usar en las pruebas un Argon2 con parámetros mínimos. No lo hagas nunca con la configuración de producción.
</details>

## Para ir más allá

- Pasa a SQLAlchemy asíncrono con `aiosqlite` (capítulo 23): `create_async_engine`, `AsyncSession` y endpoints `async def`. Mide si cambia algo con 50 peticiones simultáneas, con `httpx2.AsyncClient` y `ASGITransport` como en el capítulo 4.
- Añade *refresh tokens* de larga duración guardados en la base de datos, para poder revocarlos (un JWT de acceso no se puede revocar hasta que caduca).
- Activa la telemetría nativa (capítulo 27) con un exportador en memoria y escribe un test que compruebe que `/salud` no genera spans.
- Añade un endpoint SSE (capítulo 20) que avise de las notas nuevas, y piensa qué falla con varios workers (capítulo 26).
- Escribe el `Dockerfile` del capítulo 26 para esta app, con la base de datos en PostgreSQL y migraciones con Alembic.
- Genera un cliente TypeScript desde `/openapi.json` (capítulo 16) y úsalo desde un frontend de React.

## Solución

<details class="ej" markdown="1">
<summary>Ver la solución completa (intenta antes hacerlo tú)</summary>

```python
from collections.abc import Iterator
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from typing import Annotated

import jwt
from fastapi import APIRouter, Depends, FastAPI, HTTPException, Query, Request, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pwdlib import PasswordHash
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator
from sqlalchemy import ForeignKey, String, create_engine, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker
from sqlalchemy.pool import StaticPool

# --- Modelos del ORM (la base de datos) ---

class Base(DeclarativeBase):
    pass


class Usuario(Base):
    __tablename__ = "usuarios"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(320), unique=True)
    hash_password: Mapped[str]


class Nota(Base):
    __tablename__ = "notas"
    id: Mapped[int] = mapped_column(primary_key=True)
    propietario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"), index=True)
    titulo: Mapped[str] = mapped_column(String(200))
    contenido: Mapped[str] = mapped_column(default="")
    hecha: Mapped[bool] = mapped_column(default=False)


# --- Esquemas de la API (el contrato) ---

class UsuarioNuevo(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)


class UsuarioPublico(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


Titulo = Annotated[str, Field(min_length=1, max_length=200)]


class NotaNueva(BaseModel):
    titulo: Titulo
    contenido: str = ""


class NotaCambios(BaseModel):
    titulo: Titulo | None = None
    contenido: str | None = None
    hecha: bool | None = None

    @field_validator("titulo", "contenido", "hecha")
    @classmethod
    def no_nulo(cls, valor):
        # Solo se ejecuta si el campo viene en el JSON: omitir vale, null no.
        if valor is None:
            raise ValueError("no puede ser null; omite el campo si no quieres cambiarlo")
        return valor


class NotaPublica(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    titulo: str
    contenido: str
    hecha: bool


# --- Seguridad ---

hasher = PasswordHash.recommended()
HASH_FICTICIO = hasher.hash("contraseña-que-nadie-usa")
oauth2 = OAuth2PasswordBearer(tokenUrl="token")

NO_AUTORIZADO = HTTPException(
    status.HTTP_401_UNAUTHORIZED,
    detail="Credenciales no válidas",
    headers={"WWW-Authenticate": "Bearer"},
)


# --- Dependencias ---

def get_sesion(request: Request) -> Iterator[Session]:
    with request.app.state.fabrica_sesiones() as sesion:
        try:
            yield sesion
            sesion.commit()
        except Exception:
            sesion.rollback()
            raise


SesionDep = Annotated[Session, Depends(get_sesion)]


def usuario_actual(request: Request, sesion: SesionDep,
                   token: Annotated[str, Depends(oauth2)]) -> Usuario:
    ajustes = request.app.state.ajustes
    try:
        datos = jwt.decode(token, ajustes["secreto"], algorithms=["HS256"])
        usuario_id = int(datos["sub"])
    except (jwt.InvalidTokenError, KeyError, ValueError):
        raise NO_AUTORIZADO from None
    usuario = sesion.get(Usuario, usuario_id)
    if usuario is None:
        raise NO_AUTORIZADO
    return usuario


UsuarioDep = Annotated[Usuario, Depends(usuario_actual)]


def nota_propia(nota_id: int, sesion: SesionDep, usuario: UsuarioDep) -> Nota:
    nota = sesion.get(Nota, nota_id)
    if nota is None or nota.propietario_id != usuario.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Nota no encontrada")
    return nota


NotaDep = Annotated[Nota, Depends(nota_propia)]


# --- Endpoints ---

usuarios = APIRouter(tags=["usuarios"])
notas = APIRouter(tags=["notas"])
sistema = APIRouter(tags=["sistema"])


@usuarios.post("/usuarios", status_code=201)
def registrar(datos: UsuarioNuevo, sesion: SesionDep) -> UsuarioPublico:
    usuario = Usuario(email=datos.email.lower(), hash_password=hasher.hash(datos.password))
    sesion.add(usuario)
    try:
        sesion.flush()  # fuerza el INSERT ahora para detectar el duplicado aquí
    except IntegrityError:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="Ese email ya está registrado") from None
    return UsuarioPublico.model_validate(usuario)


@usuarios.post("/token")
def login(request: Request, sesion: SesionDep,
          formulario: Annotated[OAuth2PasswordRequestForm, Depends()]) -> Token:
    usuario = sesion.scalar(select(Usuario).where(Usuario.email == formulario.username.lower()))
    # Verifica siempre un hash, exista o no el usuario: mismo tiempo de respuesta.
    hash_guardado = usuario.hash_password if usuario else HASH_FICTICIO
    if not hasher.verify(formulario.password, hash_guardado) or usuario is None:
        raise NO_AUTORIZADO
    ajustes = request.app.state.ajustes
    caduca = datetime.now(UTC) + timedelta(minutes=ajustes["minutos_token"])
    token = jwt.encode({"sub": str(usuario.id), "exp": caduca}, ajustes["secreto"], algorithm="HS256")
    return Token(access_token=token)


@usuarios.get("/usuarios/yo")
def yo(usuario: UsuarioDep) -> UsuarioPublico:
    return UsuarioPublico.model_validate(usuario)


@notas.post("/notas", status_code=201)
def crear_nota(datos: NotaNueva, sesion: SesionDep, usuario: UsuarioDep) -> NotaPublica:
    nota = Nota(propietario_id=usuario.id, **datos.model_dump())
    sesion.add(nota)
    sesion.flush()  # asigna el id
    return NotaPublica.model_validate(nota)


@notas.get("/notas")
def listar_notas(sesion: SesionDep, usuario: UsuarioDep,
                 limit: Annotated[int, Query(ge=1, le=100)] = 20,
                 offset: Annotated[int, Query(ge=0)] = 0) -> list[NotaPublica]:
    consulta = (select(Nota).where(Nota.propietario_id == usuario.id)
                .order_by(Nota.id).limit(limit).offset(offset))
    return [NotaPublica.model_validate(n) for n in sesion.scalars(consulta)]


@notas.get("/notas/exportar")
def exportar_notas(sesion: SesionDep, usuario: UsuarioDep) -> Iterator[NotaPublica]:
    consulta = select(Nota).where(Nota.propietario_id == usuario.id).order_by(Nota.id)
    for nota in sesion.scalars(consulta).yield_per(100):
        yield NotaPublica.model_validate(nota)


@notas.get("/notas/{nota_id}")
def leer_nota(nota: NotaDep) -> NotaPublica:
    return NotaPublica.model_validate(nota)


@notas.patch("/notas/{nota_id}")
def cambiar_nota(cambios: NotaCambios, nota: NotaDep, sesion: SesionDep) -> NotaPublica:
    for campo, valor in cambios.model_dump(exclude_unset=True).items():
        setattr(nota, campo, valor)
    sesion.flush()
    return NotaPublica.model_validate(nota)


@notas.delete("/notas/{nota_id}", status_code=204)
def borrar_nota(nota: NotaDep, sesion: SesionDep) -> None:
    sesion.delete(nota)


@sistema.get("/salud")
def salud() -> dict[str, str]:
    return {"estado": "ok"}


# --- La fábrica ---

def crear_app(*, secreto: str, minutos_token: int = 30) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        motor = create_engine("sqlite://", poolclass=StaticPool,
                              connect_args={"check_same_thread": False})
        Base.metadata.create_all(motor)
        app.state.fabrica_sesiones = sessionmaker(motor, expire_on_commit=False)
        yield
        motor.dispose()

    app = FastAPI(title="Notas", lifespan=lifespan)
    app.state.ajustes = {"secreto": secreto, "minutos_token": minutos_token}

    for router in (usuarios, notas, sistema):
        app.include_router(router)
    return app


print(comprobar(crear_app))  # => todas las pruebas superadas
```

Detalles que merece la pena mirar:

- **Tres capas de modelos con funciones distintas.** `Usuario` y `Nota` son tablas; `UsuarioNuevo` y `NotaNueva` validan lo que entra; `UsuarioPublico` y `NotaPublica`, con `from_attributes=True`, deciden lo que sale. El hash nunca puede acabar en una respuesta porque `UsuarioPublico` no tiene ese campo, y el tipo de retorno del endpoint lo impone (capítulo 11).
- **Las dependencias forman un grafo.** `nota_propia` depende de `get_sesion` y de `usuario_actual`, que a su vez depende de `get_sesion` y de `oauth2`. Gracias a la caché por petición (capítulo 12), `get_sesion` se ejecuta **una vez** y todos comparten la misma sesión y la misma transacción.
- **La transacción es de la petición, no del endpoint.** Los endpoints solo hacen `flush` (para obtener ids o detectar duplicados); el `commit` lo hace la dependencia al final, y si algo falla después, el `rollback` deshace todo. `expire_on_commit=False` evita que los objetos se "caduquen" tras el commit y disparen consultas al serializarlos.
- **Ningún endpoint repite la autorización.** La regla "solo el dueño ve su nota" está en un único sitio, `nota_propia`. Un endpoint nuevo que reciba `NotaDep` la hereda gratis.
- **El login no filtra información.** Mismo 401, mismo cuerpo y aproximadamente el mismo tiempo para un email inexistente y para una contraseña incorrecta, gracias a `HASH_FICTICIO`. La condición comprueba `usuario is None` **después** de verificar el hash para no saltarse ese trabajo.
- **El 401 lleva `WWW-Authenticate: Bearer`**, como pide la especificación, y la constante `NO_AUTORIZADO` garantiza que todas las respuestas 401 sean idénticas.
- **`/notas/exportar` va antes que `/notas/{nota_id}`** en el router, y es un generador con tipo de retorno `Iterator[NotaPublica]`: FastAPI lo detecta al registrar la ruta y lo convierte en JSON Lines. Es `def`, así que Starlette lo recorre en el pool de hilos y la lectura síncrona no bloquea el bucle.
- **Los ajustes viven en `app.state`**, no en variables globales. Por eso dos apps con secretos distintos conviven en el mismo proceso, que es justo lo que hacen las pruebas. En un proyecto real, `crear_app` recibiría un objeto de `pydantic-settings` (capítulo 25). ¿Por qué `app.state` y no el estado del lifespan que recomienda el capítulo 14? Porque aquí la fábrica crea apps independientes y el estado vive con cada instancia: `app.state` deja claro que los ajustes son de esa app, y los endpoints los leen con `request.app`. El estado del lifespan también serviría (devolver `{"fabrica_sesiones": ..., "ajustes": ...}` en el `yield` y leerlo de `request.state`), y ganarías el tipado; para un proyecto de este tamaño, la diferencia es de estilo.
- **Lo que esta solución no resuelve:** `StaticPool` comparte **una** conexión entre todos los hilos. Con peticiones concurrentes de verdad, dos hilos podrían usarla a la vez. Vale para pruebas; en producción, PostgreSQL con su pool (capítulo 23) y el número de conexiones calculado como en el capítulo 26.
</details>
