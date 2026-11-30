# Proyecto: un MVCC de juguete

En este proyecto vas a construir, en Python puro y sin servidor, el corazón de la parte IV: un almacén clave-valor con **control de concurrencia multiversión**. Cada escritura crea una versión nueva marcada con `xmin` y `xmax`, un registro de estados (tu `pg_xact`) dice qué transacciones confirmaron y cuáles abortaron, cada lectura decide qué versión ve con un *snapshot*, dos transacciones que modifican la misma clave chocan con la regla *first-updater-wins*, y un VACUUM borra lo que ya nadie puede ver. Repasa antes los capítulos 16 (MVCC por dentro), 17 (niveles de aislamiento) y 19 (VACUUM); el 18 te servirá para entender qué hace PostgreSQL donde tu versión se simplifica.

Al terminar, frases como «un `UPDATE` es un `DELETE` más un `INSERT`», «en *read committed* cada sentencia ve un *snapshot* nuevo» o «una transacción abierta impide limpiar» dejarán de ser reglas que te aprendes y pasarán a ser consecuencias de veinte líneas de código que has escrito tú.

!!! nota "Cómo hacer este proyecto"
    Hazlo **sin IA**. Las pistas de cada etapa están plegadas; ábrelas solo si te atascas. La solución completa está al final. Las pruebas solo reciben tres piezas: la clase `BaseDeDatos` y las excepciones `ConflictoEscritura` y `ErrorSerializacion`. Todo lo demás (cómo guardas las versiones, cómo representas un *snapshot*) lo decides tú.

## Qué vas a construir

```py
db = BaseDeDatos()

t = db.begin()                      # read committed por defecto
t.leer("saldo")                     # None, y t.xid sigue siendo None: leer no gasta XID
t.escribir("saldo", 100)            # t.xid == 1: el XID se asigna en la primera escritura
t.commit()                          # db.estado(1) == "confirmada"

a = db.begin("repeatable read")
a.leer("saldo")                     # 100; a.snapshot() se fija aquí: "2:2:"
b = db.begin()
b.escribir("saldo", 70)             # nueva versión; la vieja queda con xmax = 2
db.versiones("saldo")               # [(100, 1, 2), (70, 2, None)]
a.leer("saldo")                     # 100: b no ha confirmado (y aunque lo hiciera)
b.commit()
a.escribir("saldo", 90)             # ErrorSerializacion: alguien la cambió después de mi foto

c, d = db.begin(), db.begin()
c.escribir("saldo", 60)
d.escribir("saldo", 50)             # ConflictoEscritura: c la está modificando
c.commit()

db.horizonte()                      # el XID más viejo que alguien puede necesitar
db.vacuum()                         # 2: borra las versiones que ya no ve nadie
```

La interfaz completa:

- `BaseDeDatos()`; `db.begin(aislamiento="read committed")`, que admite también `"repeatable read"` y lanza `ValueError` con cualquier otro nivel.
- `t.leer(clave)` (el valor visible o `None`), `t.escribir(clave, valor)` (inserta o actualiza), `t.borrar(clave)` (`True` si había algo visible que borrar), `t.commit()`, `t.rollback()`, `t.snapshot()` y el atributo `t.xid`.
- `db.estado(xid)` (`"en curso"`, `"confirmada"` o `"abortada"`), `db.versiones(clave)` (lista de tuplas `(valor, xmin, xmax)` de la más vieja a la más nueva, con `None` si no hay `xmax`; tu `pageinspect`), `db.horizonte()` y `db.vacuum()` (devuelve cuántas versiones ha borrado).

## Las pruebas

Las pruebas van por etapas, en orden. Intercalan varias transacciones a mano, como hiciste con dos conexiones de psycopg en los capítulos 16 a 19: no hay hilos, porque el MVCC no necesita paralelismo real para tener concurrencia. Basta con que dos transacciones estén abiertas a la vez.

```python
def comprobar(BaseDeDatos, ConflictoEscritura, ErrorSerializacion):
    def falla(excepcion, funcion, *args):
        try:
            funcion(*args)
        except excepcion:
            return True
        return False

    # Etapa 1: versiones, XID y CLOG
    db = BaseDeDatos()
    t = db.begin()
    assert t.leer("a") is None and t.xid is None, "leer no asigna XID"
    t.escribir("a", 10)
    assert t.xid == 1, "el primer XID es 1 y se asigna en la primera escritura"
    assert t.leer("a") == 10, "una transacción ve sus propios cambios"
    t.escribir("a", 11)
    assert t.leer("a") == 11
    assert db.versiones("a") == [(10, 1, 1), (11, 1, None)], db.versiones("a")
    assert db.estado(1) == "en curso"
    t.commit()
    assert db.estado(1) == "confirmada"
    assert falla(RuntimeError, t.leer, "a"), "una transacción terminada no admite más operaciones"
    u = db.begin()
    u.escribir("a", 12)
    u.commit()
    assert db.versiones("a") == [(10, 1, 1), (11, 1, 2), (12, 2, None)], db.versiones("a")
    assert falla(ValueError, db.begin, "read uncommitted")

    # Etapa 2: visibilidad entre transacciones
    db = BaseDeDatos()
    t = db.begin()
    t.escribir("x", 1)
    t.commit()
    escritor = db.begin()
    escritor.escribir("x", 2)
    lector = db.begin()
    assert lector.leer("x") == 1, "nada de lecturas sucias"
    assert str(lector.snapshot()) == "2:3:2", str(lector.snapshot())
    escritor.rollback()
    assert db.estado(2) == "abortada" and lector.leer("x") == 1
    assert str(lector.snapshot()) == "3:3:", "una transacción terminada ya no está en el snapshot"
    borrador = db.begin()
    assert borrador.borrar("x") is True
    assert borrador.leer("x") is None and lector.leer("x") == 1
    borrador.commit()
    assert lector.leer("x") is None, "el borrado confirmado ya se ve"
    vacia = db.begin()
    assert vacia.borrar("x") is False and vacia.borrar("nunca") is False
    assert vacia.xid is None, "borrar algo que no existe no escribe nada"
    vacia.escribir("x", 5)
    vacia.commit()
    assert db.begin().leer("x") == 5, "se puede volver a crear una clave borrada"

    # Etapa 3: snapshots y niveles de aislamiento
    db = BaseDeDatos()
    t = db.begin()
    t.escribir("saldo", 100)
    t.commit()
    rc = db.begin()
    rr = db.begin("repeatable read")
    assert rc.leer("saldo") == 100 and rr.leer("saldo") == 100
    otra = db.begin()
    otra.escribir("saldo", 50)
    otra.commit()
    assert rc.leer("saldo") == 50, "read committed: un snapshot por sentencia"
    assert rr.leer("saldo") == 100, "repeatable read: el snapshot de la primera sentencia"
    assert str(rr.snapshot()) == "2:2:"
    tarde = db.begin("repeatable read")
    otra = db.begin()
    otra.escribir("saldo", 40)
    otra.commit()
    assert tarde.leer("saldo") == 40, "el snapshot se toma en la primera sentencia, no en begin"
    rr.commit()
    tarde.commit()

    # Etapa 4: conflictos de escritura
    db = BaseDeDatos()
    t = db.begin()
    t.escribir("c", 100)
    t.commit()
    a, b = db.begin(), db.begin()
    a.escribir("c", 90)
    assert falla(ConflictoEscritura, b.escribir, "c", 80), "first-updater-wins"
    assert falla(RuntimeError, b.leer, "c"), "el error aborta la transacción"
    b.rollback()
    a.commit()
    assert db.versiones("c") == [(100, 1, 2), (90, 2, None)], "la escritura fallida no deja rastro"
    rr = db.begin("repeatable read")
    assert rr.leer("c") == 90
    o = db.begin()
    o.escribir("c", 70)
    o.commit()
    assert falla(ErrorSerializacion, rr.escribir, "c", 60)
    rr2 = db.begin("repeatable read")
    rr2.leer("c")
    o = db.begin()
    assert o.borrar("c")
    o.commit()
    assert falla(ErrorSerializacion, rr2.borrar, "c"), "un borrado concurrente también cuenta"
    t = db.begin()
    t.escribir("c", 70)
    t.commit()
    rc = db.begin()
    saldo = rc.leer("c")
    o = db.begin()
    o.escribir("c", o.leer("c") + 5)
    o.commit()
    rc.escribir("c", saldo - 10)
    rc.commit()
    assert db.begin().leer("c") == 60, "read committed permite la actualización perdida"
    a = db.begin()
    a.escribir("c", 1)
    a.rollback()
    b = db.begin("repeatable read")
    b.escribir("c", 2)
    b.commit()
    assert db.begin().leer("c") == 2, "una escritura abortada no bloquea a nadie"
    a, b = db.begin(), db.begin()
    a.escribir("nueva", 1)
    assert falla(ConflictoEscritura, b.escribir, "nueva", 2), "dos inserciones de la misma clave"
    a.commit()

    # Etapa 5: VACUUM y el horizonte
    db = BaseDeDatos()
    t = db.begin()
    for i in range(3):
        t.escribir("k", i)
    t.commit()
    assert db.horizonte() == 2
    assert db.vacuum() == 2 and db.versiones("k") == [(2, 1, None)]
    a = db.begin()
    a.escribir("k", 3)
    a.rollback()
    assert db.versiones("k") == [(2, 1, 2), (3, 2, None)]
    assert db.vacuum() == 1 and db.versiones("k") == [(2, 1, None)], "fuera lo abortado"
    rr = db.begin("repeatable read")
    assert rr.leer("k") == 2
    rc = db.begin()
    assert rc.leer("k") == 2
    w = db.begin()
    w.escribir("k", 4)
    w.commit()
    assert db.horizonte() == 3, "el snapshot de repeatable read retiene el horizonte"
    assert db.vacuum() == 0 and rr.leer("k") == 2
    rr.commit()
    assert db.horizonte() == 4, "un lector en read committed no retiene nada"
    assert db.vacuum() == 1 and rc.leer("k") == 4
    h = db.begin()
    h.escribir("otra", 1)
    w = db.begin()
    w.escribir("k", 5)
    w.commit()
    assert db.vacuum() == 0, "una transacción con XID retiene el horizonte"
    h.commit()
    assert db.vacuum() == 1
    d = db.begin()
    d.borrar("k")
    d.commit()
    assert db.vacuum() == 1 and db.versiones("k") == [], "una clave borrada desaparece"
    rc.commit()
    return "todas las pruebas superadas"
```

## Etapa 1: versiones, XID y el registro de estados

Empieza por lo que vive en la cabecera de cada tupla (capítulo 2) y en `pg_xact` (capítulo 16):

- Cada clave guarda una **lista de versiones**, de la más vieja a la más nueva. Una versión tiene su `valor`, el `xmin` de la transacción que la creó y el `xmax` de la que la borró o la reemplazó (`None` mientras nadie lo haya hecho).
- `db.begin()` crea una transacción **sin XID**. El XID (enteros desde 1) se asigna en la primera escritura, como hace PostgreSQL: una transacción que solo lee no gasta identificadores.
- Un registro `xid → estado` (el CLOG de juguete) apunta `"en curso"` al asignar el XID y `"confirmada"` o `"abortada"` al terminar. `commit()` y `rollback()` solo cambian ese estado: **no tocan ninguna versión**.
- `escribir` sobre una clave que la transacción ya ve pone su XID como `xmax` de esa versión y añade una nueva con su XID como `xmin`. Un `UPDATE` es un `DELETE` más un `INSERT`, también aquí.
- Una transacción terminada lanza `RuntimeError` en cualquier operación.

En esta etapa basta con que la transacción vea sus propias escrituras. La regla general llega en la siguiente.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué <code>commit</code> no recorre las versiones para marcarlas como confirmadas?</summary>

Porque una transacción puede haber escrito millones de filas, y confirmarlas una a una haría el `COMMIT` tan caro como la transacción entera. PostgreSQL resuelve la confirmación con dos bits por XID en `pg_xact`: `COMMIT` cambia esos dos bits (y escribe un registro en el WAL, capítulo 4) y nada más. Son los lectores los que, al encontrar un `xmin`, consultan su estado. Para no repetir la consulta, PostgreSQL apunta el resultado en la propia tupla con los *hint bits* (capítulo 16). Tu diccionario es ese `pg_xact` sin los *hint bits*.
</details>

<details class="ej" markdown="1">
<summary>Pista: la transacción ha escrito dos veces la misma clave. ¿Qué pasa con su primera versión?</summary>

Recibe como `xmax` el XID de la misma transacción: `(10, 1, 1)`. Para la propia transacción es invisible (la borró ella), y para las demás nunca llegará a ser visible (la creó y la borró la misma transacción). Es basura desde el momento en que nace, y la etapa 5 la recogerá. PostgreSQL hace lo mismo, y distingue el orden dentro de la transacción con el identificador de comando (`cmin`/`cmax`), que tu versión no necesita porque cada operación ve todo lo anterior.
</details>

## Etapa 2: las reglas de visibilidad

Ahora varias transacciones conviven. Una versión es visible para la transacción `t` con el *snapshot* `s` si su creación es visible y su borrado no:

- **lo que hizo `xid` es visible** si `xid` es el propio XID de `t`, o si `xid` está confirmado **y** había terminado cuando se tomó `s`;
- una versión es visible si su `xmin` es visible y su `xmax` no lo es (o no existe).

El *snapshot* es una foto de qué transacciones estaban en curso. Usa el formato de `pg_current_snapshot()` (capítulo 16), `xmin:xmax:activas`:

- `activas`: los XID de las **otras** transacciones en curso que tienen XID;
- `xmax`: el siguiente XID que se asignará; todo lo que sea igual o mayor aún no había empezado (PostgreSQL usa uno más que el último XID **terminado**, que puede ser menor, capítulo 16; para decidir la visibilidad da lo mismo, porque todo lo que no ha terminado es invisible);
- `xmin`: el menor de `activas` o, si no hay ninguna, `xmax`.

`t.snapshot()` devuelve un objeto cuyo `str` es esa cadena. De momento, toma un *snapshot* nuevo en cada operación. `leer` devuelve el valor de la versión visible más nueva (o `None`). `borrar` pone `xmax` en la versión visible y devuelve `True`, o `False` sin escribir nada (ni gastar XID) si no hay ninguna.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué no basta con mirar si el creador ha confirmado?</summary>

Porque «confirmado ahora» no es «confirmado cuando empecé a mirar». Si `t` toma su foto, otra transacción confirma un cambio y `t` lo viera de pronto a mitad de una lectura, una misma consulta mezclaría datos de antes y de después. El *snapshot* congela la respuesta a «¿había terminado ya?»: un XID que estaba en `activas` o que era mayor o igual que `xmax` sigue contando como en curso para esa foto, aunque haya confirmado después. Es lo que hace `XidInMVCCSnapshot` en `src/backend/utils/time/snapmgr.c`, y la regla completa (con *hint bits*, subtransacciones e identificadores de comando) está en `HeapTupleSatisfiesMVCC`, en `src/backend/access/heap/heapam_visibility.c`.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿y las escrituras de una transacción abortada?</summary>

No hace falta borrarlas: un `xmin` abortado nunca es visible, porque la regla pide «confirmado». Y un `xmax` abortado tampoco cuenta, así que la versión que esa transacción intentó borrar sigue viva. Por eso un `ROLLBACK` en PostgreSQL es instantáneo aunque la transacción hubiera escrito un millón de filas: cambia dos bits en `pg_xact` y deja la basura para VACUUM (capítulo 15).
</details>

## Etapa 3: *snapshots* y niveles de aislamiento

Añade el nivel de aislamiento (capítulo 17):

- En **read committed**, cada operación toma un *snapshot* nuevo. Una lectura ve todo lo confirmado antes de **esa** operación.
- En **repeatable read**, el *snapshot* se toma en la **primera** operación (no en `begin`) y se conserva hasta el final. La transacción ve la base de datos congelada en ese instante, más sus propios cambios.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué el <em>snapshot</em> se toma en la primera sentencia y no en <code>BEGIN</code>?</summary>

Porque así lo hace PostgreSQL: `BEGIN ISOLATION LEVEL REPEATABLE READ` no hace nada visible hasta la primera consulta, y es entonces cuando se fija el *snapshot*. Si tu aplicación abre la transacción, espera a otra cosa y luego lee, verá lo confirmado durante esa espera. Las pruebas lo comprueban con la transacción `tarde`. Guarda el *snapshot* en la transacción la primera vez que lo pidas, y solo en *repeatable read*: en la etapa 5 lo necesitarás para saber quién retiene el horizonte.
</details>

## Etapa 4: conflictos de escritura

Dos transacciones que escriben la misma clave no pueden crear dos versiones «nuevas» a la vez. Antes de escribir o borrar, mira la **cabeza** de la clave (la versión más nueva cuyo creador no abortó) y:

1. Si su `xmax` es de una transacción abortada, ignóralo: ese borrado nunca ocurrió.
2. Si su `xmin` o su `xmax` son de **otra** transacción **en curso**, lanza `ConflictoEscritura`: es la regla *first-updater-wins*, gana la primera que escribió.
3. En **repeatable read**, si su `xmin` o su `xmax` son de otra transacción que **confirmó después de tu *snapshot***, lanza `ErrorSerializacion`: alguien cambió la fila después de tu foto, y escribir encima sería basarte en datos viejos.
4. Si no hay conflicto, escribe como en la etapa 1. En *read committed*, el paso 3 no existe: el *snapshot* de la operación es nuevo y ve la última versión confirmada.

Cualquiera de los dos errores **aborta** la transacción: a partir de ahí, `leer`, `escribir` y `commit` lanzan `RuntimeError`, y `rollback` no hace nada. La escritura fallida no debe dejar rastro en las versiones.

<details class="ej" markdown="1">
<summary>Pista: PostgreSQL no lanza un error en el paso 2, ¿qué hace?</summary>

Espera. El segundo `UPDATE` se queda bloqueado en el bloqueo de fila del primero (capítulo 18) hasta que este termina. Si el primero aborta, el segundo sigue como si nada. Si confirma, en *repeatable read* el segundo falla con `could not serialize access due to concurrent update` (tu paso 3), y en *read committed* vuelve a leer la versión nueva, comprueba otra vez el `WHERE` sobre ella y la actualiza: es el mecanismo *EvalPlanQual*. Tu `ConflictoEscritura` equivale a lo que verías con `FOR UPDATE NOWAIT` o con un `lock_timeout` muy corto. Hacerlo sin esperas te ahorra los hilos y deja a la vista la regla.
</details>

<details class="ej" markdown="1">
<summary>Pista: en <em>read committed</em>, las pruebas acaban con una actualización perdida. ¿Es un fallo de mi código?</summary>

No: es exactamente lo que hace PostgreSQL. La transacción `rc` lee 70, otra suma 5 y confirma (75), y `rc` escribe `70 - 10`. El motor no puede saber que el 60 se calculó con un dato viejo: para él, `rc` escribió un valor y la versión que reemplaza estaba confirmada. Es la actualización perdida del capítulo 16 de *SQLAlchemy y Pydantic* vista desde dentro. En PostgreSQL la evitas con `UPDATE ... SET saldo = saldo - 10` (la resta se hace sobre la versión nueva, gracias a *EvalPlanQual*), con `SELECT ... FOR UPDATE` o subiendo a *repeatable read*, donde tu paso 3 la convierte en un `ErrorSerializacion` que la aplicación reintenta.
</details>

## Etapa 5: VACUUM y el horizonte

Por último, el capítulo 19 en miniatura:

- `db.horizonte()` devuelve el menor de: el siguiente XID que se asignará, el XID de cada transacción en curso que lo tenga y el `xmin` del *snapshot* guardado de cada transacción *repeatable read* en curso.
- `db.vacuum()` recorre todas las versiones y borra las que no puede ver nadie: las creadas por una transacción **abortada** y las borradas por una transacción **confirmada** con XID **menor que el horizonte**. De paso, limpia los `xmax` abortados. Si una clave se queda sin versiones, desaparece. Devuelve cuántas ha borrado.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué el horizonte basta para saber que una versión está muerta para todos?</summary>

Cualquier *snapshot* vivo tiene un `xmin` mayor o igual que el horizonte, y todo XID menor que el `xmin` de un *snapshot* había terminado cuando se tomó. Así que si `xmax` confirmó y es menor que el horizonte, todos los *snapshots* que existen, y los que se tomen en adelante, ven ese borrado: la versión no es visible para nadie. Es el mismo razonamiento de `ComputeXidHorizons` (en `src/backend/storage/ipc/procarray.c`) y de `HeapTupleSatisfiesVacuum`. En PostgreSQL el horizonte también lo retienen los *slots* de replicación y las transacciones preparadas, que tu versión no tiene.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿por qué un lector en <em>read committed</em> no retiene el horizonte y uno en <em>repeatable read</em> sí?</summary>

Porque en *read committed* el *snapshot* solo vive lo que dura cada operación, y entre operaciones no hay ninguno. Tu código no lo guarda, y PostgreSQL tampoco: lo viste en el capítulo 19, donde la sesión `idle in transaction` que solo había leído no tenía `backend_xmin`. En cambio, una transacción con XID retiene el horizonte aunque no tenga *snapshot*, porque sus escrituras siguen «en curso» para todos los demás. Las pruebas comprueban los tres casos.
</details>

## Para ir más allá

- **Serializable de verdad.** *Repeatable read* permite el *write skew* (capítulo 17): dos transacciones leen las dos claves, cada una escribe una distinta y ninguna choca. Anota qué claves lee cada transacción *serializable* y, al confirmar, aborta si otra concurrente escribió lo que tú leíste y tú escribiste lo que ella leyó (una versión simplificada de las dependencias `rw` de SSI).
- **Esperar en lugar de fallar.** Con hilos y un `threading.Condition` por clave, haz que la segunda escritura espere a que la primera termine, y aplica entonces la regla de *repeatable read* o la relectura de *read committed*. Así verás de dónde salen los *deadlocks* (capítulo 18) y por qué hace falta detectarlos.
- **Congelación y XID de 8 bits.** Haz que los XID den la vuelta en 256, compáralos en círculo como PostgreSQL y añade a `vacuum` la congelación de las versiones viejas. Provoca un *wraparound* con una versión sin congelar y mírala desaparecer (capítulo 19).
- ***Hint bits*.** Guarda en cada versión si su `xmin` ya se comprobó como confirmado y cuenta cuántas consultas al registro de estados te ahorras en una lectura repetida.
- **Índices y HOT.** Añade un índice sobre el valor (un diccionario `valor → claves`) y observa que cada versión nueva necesita su entrada, aunque el valor no cambie. Después, implementa la versión de juguete de un *HOT update* (capítulo 16).

## Solución

<details class="ej" markdown="1">
<summary>Ver una solución completa (intenta antes hacerlo tú)</summary>

```python
from dataclasses import dataclass

EN_CURSO, CONFIRMADA, ABORTADA = "en curso", "confirmada", "abortada"
NIVELES = ("read committed", "repeatable read")


class ConflictoEscritura(Exception):
    """Otra transacción en curso ya ha modificado la fila (PostgreSQL esperaría)."""


class ErrorSerializacion(Exception):
    """could not serialize access due to concurrent update"""


@dataclass
class Version:
    valor: object
    xmin: int
    xmax: int | None = None


@dataclass(frozen=True)
class Snapshot:
    xmin: int
    xmax: int
    activas: frozenset

    def terminada(self, xid):
        """¿Había terminado xid cuando se tomó la foto?"""
        return xid < self.xmax and xid not in self.activas

    def __str__(self):
        return f"{self.xmin}:{self.xmax}:{','.join(map(str, sorted(self.activas)))}"


class Transaccion:
    def __init__(self, db, aislamiento):
        self.db, self.aislamiento = db, aislamiento
        self.xid = None
        self._foto = None  # solo la guarda repeatable read
        self._activa = True

    def _comprobar(self):
        if not self._activa:
            raise RuntimeError("la transacción ya ha terminado")

    def snapshot(self):
        """El snapshot de la sentencia: nuevo en read committed, el primero en repeatable read."""
        self._comprobar()
        if self._foto is not None:
            return self._foto
        foto = self.db._tomar_snapshot(self)
        if self.aislamiento == "repeatable read":
            self._foto = foto
        return foto

    def leer(self, clave):
        foto = self.snapshot()
        for version in reversed(self.db._tabla.get(clave, [])):
            if self.db._visible(version, foto, self):
                return version.valor
        return None

    def escribir(self, clave, valor):
        self.db._modificar(self, clave, valor, borrar=False)

    def borrar(self, clave):
        return self.db._modificar(self, clave, None, borrar=True)

    def commit(self):
        self._comprobar()
        self.db._terminar(self, CONFIRMADA)

    def rollback(self):
        if self._activa:  # tras un error ya está abortada: ROLLBACK no hace nada
            self.db._terminar(self, ABORTADA)


class BaseDeDatos:
    def __init__(self):
        self._tabla = {}          # clave -> [Version, ...], de la más vieja a la más nueva
        self._clog = {}           # xid -> estado (el pg_xact de juguete)
        self._siguiente_xid = 1
        self._en_curso = set()    # transacciones abiertas, tengan XID o no

    def begin(self, aislamiento="read committed"):
        if aislamiento not in NIVELES:
            raise ValueError(f"nivel desconocido: {aislamiento}")
        t = Transaccion(self, aislamiento)
        self._en_curso.add(t)
        return t

    def estado(self, xid):
        return self._clog[xid]

    def versiones(self, clave):
        return [(v.valor, v.xmin, v.xmax) for v in self._tabla.get(clave, [])]

    # --- XID, snapshots y visibilidad ---------------------------------------

    def _asignar_xid(self, t):
        if t.xid is None:
            t.xid = self._siguiente_xid
            self._siguiente_xid += 1
            self._clog[t.xid] = EN_CURSO
        return t.xid

    def _tomar_snapshot(self, t):
        activas = frozenset(o.xid for o in self._en_curso if o.xid is not None and o is not t)
        return Snapshot(min(activas, default=self._siguiente_xid), self._siguiente_xid, activas)

    def _efecto_visible(self, xid, foto, t):
        """¿Ve t lo que hizo xid? Sí si es suyo, o si confirmó antes de la foto."""
        if xid is None:
            return False
        if xid == t.xid:
            return True
        return self._clog[xid] == CONFIRMADA and foto.terminada(xid)

    def _visible(self, version, foto, t):
        creada = self._efecto_visible(version.xmin, foto, t)
        return creada and not self._efecto_visible(version.xmax, foto, t)

    # --- escrituras ---------------------------------------------------------

    def _cabeza(self, clave):
        """La versión más nueva cuyo creador no abortó."""
        for version in reversed(self._tabla.get(clave, [])):
            if self._clog[version.xmin] != ABORTADA:
                return version
        return None

    def _comprobar_conflicto(self, t, cabeza, foto):
        if cabeza.xmax is not None and self._clog[cabeza.xmax] == ABORTADA:
            cabeza.xmax = None  # el borrado no llegó a ocurrir
        otros = [x for x in (cabeza.xmin, cabeza.xmax) if x is not None and x != t.xid]
        if any(self._clog[x] == EN_CURSO for x in otros):
            raise ConflictoEscritura("otra transacción en curso ha modificado la fila")
        if t.aislamiento == "repeatable read" and not all(foto.terminada(x) for x in otros):
            raise ErrorSerializacion("could not serialize access due to concurrent update")

    def _modificar(self, t, clave, valor, borrar):
        foto = t.snapshot()
        cabeza = self._cabeza(clave)
        if cabeza is not None:
            try:
                self._comprobar_conflicto(t, cabeza, foto)
            except (ConflictoEscritura, ErrorSerializacion):
                self._terminar(t, ABORTADA)
                raise
        existe = cabeza is not None and self._visible(cabeza, foto, t)
        if borrar and not existe:
            return False
        xid = self._asignar_xid(t)
        if existe:
            cabeza.xmax = xid
        if not borrar:
            self._tabla.setdefault(clave, []).append(Version(valor, xid))
        return True

    def _terminar(self, t, estado):
        if t.xid is not None:
            self._clog[t.xid] = estado
        t._activa, t._foto = False, None
        self._en_curso.discard(t)

    # --- VACUUM -------------------------------------------------------------

    def horizonte(self):
        """El XID más antiguo que alguien podría necesitar ver como «en curso»."""
        limite = self._siguiente_xid
        for t in self._en_curso:
            if t.xid is not None:
                limite = min(limite, t.xid)
            if t._foto is not None:
                limite = min(limite, t._foto.xmin)
        return limite

    def vacuum(self):
        limite, borradas = self.horizonte(), 0
        for clave in list(self._tabla):
            quedan = []
            for v in self._tabla[clave]:
                if self._clog[v.xmin] == ABORTADA:
                    borradas += 1
                    continue
                if v.xmax is not None and self._clog[v.xmax] == ABORTADA:
                    v.xmax = None
                if v.xmax is not None and self._clog[v.xmax] == CONFIRMADA and v.xmax < limite:
                    borradas += 1
                    continue
                quedan.append(v)
            if quedan:
                self._tabla[clave] = quedan
            else:
                del self._tabla[clave]
        return borradas


# La escena de "Qué vas a construir", con las salidas
db = BaseDeDatos()
t = db.begin()
t.escribir("saldo", 100)
t.commit()
a = db.begin("repeatable read")
print(a.leer("saldo"), a.snapshot())  # => 100 2:2:
b = db.begin()
b.escribir("saldo", 70)
print(db.versiones("saldo"))  # => [(100, 1, 2), (70, 2, None)]
otra = db.begin()
print(otra.snapshot())  # => 2:3:2
otra.commit()
b.commit()
print(a.leer("saldo"))  # => 100
try:
    a.escribir("saldo", 90)
except ErrorSerializacion as error:
    print(error)  # => could not serialize access due to concurrent update
c, d = db.begin(), db.begin()
c.escribir("saldo", 60)
try:
    d.escribir("saldo", 50)
except ConflictoEscritura as error:
    print(error)  # => otra transacción en curso ha modificado la fila
c.commit()
print(db.horizonte(), db.vacuum(), db.versiones("saldo"))  # => 4 2 [(60, 3, None)]

print(comprobar(BaseDeDatos, ConflictoEscritura, ErrorSerializacion))  # => todas las pruebas superadas
```

Detalles que merece la pena mirar:

- **Confirmar es cambiar un estado.** `commit` y `rollback` no tocan ninguna versión: escriben en `_clog`. Toda la inteligencia está en la lectura, que pregunta por el estado de `xmin` y `xmax` cada vez. Es el diseño de PostgreSQL, y explica a la vez por qué su `ROLLBACK` es instantáneo y por qué hace falta VACUUM: nadie limpia al terminar.
- **El *snapshot* no guarda datos, guarda quién estaba en curso.** Tres números y un conjunto bastan para decidir la visibilidad de cualquier versión, por vieja o nueva que sea. Por eso tomar un *snapshot* en PostgreSQL es barato (`GetSnapshotData`, en `procarray.c`, recorre las transacciones en curso) y por eso *repeatable read* no copia nada: solo conserva la foto.
- **La transacción `d` no gasta XID.** El conflicto se detecta antes de `_asignar_xid`, así que la escritura fallida no deja versiones ni entradas en el registro. La demostración lo enseña: tras `a` (sin XID) y `d` (sin XID), `c` recibió el 3. En PostgreSQL, en cambio, un `UPDATE` que espera ya tiene XID, porque se asigna antes de buscar la fila.
- **Las versiones viejas se quedan en su sitio.** Igual que el *heap* de PostgreSQL, la lista de cada clave crece hacia el final y las versiones viejas siguen ahí hasta VACUUM. `leer` recorre la lista desde la más nueva y `_cabeza` busca la más reciente no abortada. En PostgreSQL esa búsqueda sigue la cadena de `t_ctid` (capítulo 16), y en InnoDB es al revés: la fila del índice es la más nueva y las viejas se reconstruyen desde el *undo log* (capítulo 26).
- **`ConflictoEscritura` frente a `ErrorSerializacion`.** El primero dice «alguien está escribiendo ahora»; el segundo, «alguien escribió y confirmó después de tu foto». Solo el segundo depende del nivel de aislamiento. En PostgreSQL, el primero es una espera y el segundo un `SQLSTATE 40001`, el que deben capturar los reintentos de la aplicación (capítulo 17).
- **El horizonte es un mínimo global.** Una sola transacción vieja retiene la limpieza de **todas** las claves, aunque no haya tocado ninguna. Lo comprueban las pruebas con `h`, que solo escribió `otra`. Es el problema del capítulo 19 en dos líneas de código.
- **Lo que falta para ser PostgreSQL**: subtransacciones (los *savepoints* del capítulo 15 tienen su propio XID), identificadores de comando, *hint bits*, congelación, índices, bloqueos de fila con espera y SSI. Ninguno cambia las reglas de visibilidad: las refinan.
</details>
