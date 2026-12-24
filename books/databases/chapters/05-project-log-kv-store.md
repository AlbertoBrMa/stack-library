# Proyecto: un almacén clave-valor con log

En este proyecto vas a construir en Python puro un almacén clave-valor que guarda todo en un único fichero de **solo añadir**: cada `poner` y cada `borrar` es un registro nuevo al final, con su *checksum*; un índice en memoria dice dónde está el valor vigente de cada clave; al abrir, el almacén **recupera** el fichero tras una caída descartando el registro final a medias, y de vez en cuando se **compacta** para tirar lo que ya no sirve. Es el diseño de Bitcask (el motor de almacenamiento de Riak) y, a la vez, una versión de bolsillo del WAL del capítulo 4: la misma regla de añadir antes de dar nada por hecho, el mismo `fsync` opcional que decide cuánto puedes perder y la misma recuperación que repite el log hasta el primer registro inválido.

Antes de empezar, repasa del capítulo 4 las secciones del WAL, de `synchronous_commit` y de la recuperación (fíjate en la línea `invalid record length` del log), y del capítulo 2 la idea de un formato binario con cabecera. Para el código vas a necesitar `struct` y `zlib` de la biblioteca estándar, y el modelo de ficheros de Python: `open` en modo binario, `seek`, `flush` y `os.fsync`.

!!! nota "Cómo hacer este proyecto"
    Hazlo **sin IA**. Las pistas de cada etapa están plegadas; ábrelas solo si te atascas. La solución completa está al final. Las pruebas reciben tu clase `Almacen` y trabajan en una carpeta temporal. Dos detalles del contrato: el formato del registro es obligatorio (las pruebas lo comprueban byte a byte) y tienes que llamar a `os.fsync(...)` a través del módulo `os`, no con `from os import fsync`, porque las pruebas lo sustituyen para contar las llamadas.

## Qué vas a construir

```py
with Almacen("datos.log") as db:          # crea el fichero o lo recupera si ya existe
    db.poner("usuario:1", b"Ana")         # añade un registro al final del fichero
    db.poner("usuario:1", b"Ana Ruiz")    # otro registro; el índice apunta al nuevo
    db.obtener("usuario:1")               # b'Ana Ruiz', leído del disco
    db.borrar("usuario:1")                # True: añade una lápida
    db.obtener("usuario:1")               # None
    len(db), "usuario:1" in db            # (0, False)

with Almacen("datos.log") as db:          # al reabrir, reconstruye el índice
    db.bytes_descartados                  # bytes del final que no eran registros válidos
    db.compactar()                        # reescribe el fichero solo con lo vivo

Almacen("pagos.log", fsync=True)          # cada poner y cada borrar esperan al disco
```

Cada registro tiene este formato, con los enteros sin signo de 32 bits en *little endian*:

![Diagrama del formato de un registro, de izquierda a derecha: crc (4 bytes, desde el byte 0), len_clave (4 bytes, desde el 4), len_valor (4 bytes, desde el 8), clave en UTF-8 (desde el byte 12, de longitud variable) y valor en bytes (desde 12 + len_clave, de longitud variable). Los tres primeros campos forman la cabecera de 12 bytes. El crc cubre todo lo que va detrás de él, de len_clave al final del valor: crc = zlib.crc32(len_clave + len_valor + clave + valor). Un len_valor de 0xFFFFFFFF marca una lápida (un borrado), sin bytes de valor.](figures/05-log-record.svg "El formato de cada registro del log")

La cabecera ocupa 12 bytes. Un registro de `poner("usuario:1", b"Ana")` ocupa 12 + 9 + 3 = 24 bytes. El *checksum* cubre todo lo que va detrás de él, así que un byte cambiado en cualquier parte del registro lo invalida.

## Las pruebas

Las pruebas no se fían de lo que diga tu objeto: miran el **fichero**. Comprueban su tamaño tras cada escritura (lo que obliga a que cada registro llegue al sistema operativo en el momento, no al cerrar), lo recortan, le añaden basura y le cambian bytes para simular caídas, y escriben un registro a mano con `struct` para asegurarse de que tu formato es el del contrato.

```python
def comprobar(Almacen):
    import os
    import shutil
    import stat
    import struct
    import tempfile
    import zlib

    carpeta = tempfile.mkdtemp()
    tamano = os.path.getsize

    def ruta(nombre):
        return os.path.join(carpeta, nombre)

    # Etapa 1: escribir y leer
    with Almacen(ruta("datos.log")) as db:
        assert db.obtener("nada") is None and len(db) == 0
        db.poner("usuario:1", b"Ana")
        assert tamano(ruta("datos.log")) == 12 + 9 + 3, "cada poner escribe su registro al momento"
        db.poner("usuario:2", b"Bea")
        db.poner("usuario:1", b"Ana Ruiz")
        db.poner("vacío", b"")
        assert db.obtener("usuario:1") == b"Ana Ruiz"
        assert db.obtener("vacío") == b"", "un valor vacío no es un borrado"
        assert len(db) == 3 and "usuario:2" in db and "otro" not in db
        assert sorted(db.claves()) == ["usuario:1", "usuario:2", "vacío"]
        for clave, valor in [(1, b"x"), ("k", "texto")]:
            try:
                db.poner(clave, valor)
            except TypeError:
                pass
            else:
                raise AssertionError("la clave es str y el valor, bytes")

    # Etapa 2: borrar y reabrir
    with Almacen(ruta("datos.log")) as db:
        assert db.obtener("usuario:1") == b"Ana Ruiz" and db.obtener("vacío") == b""
        antes = tamano(ruta("datos.log"))
        assert db.borrar("usuario:2") is True and db.borrar("usuario:2") is False
        assert tamano(ruta("datos.log")) == antes + 12 + 9, "un borrado es una lápida de 21 bytes"
        assert db.obtener("usuario:2") is None
    with Almacen(ruta("datos.log")) as db:
        assert db.obtener("usuario:2") is None and len(db) == 2
        assert db.bytes_descartados == 0

    resto = struct.pack("<II", len("año".encode()), 2) + "año".encode() + b"25"
    with open(ruta("ajeno.log"), "wb") as f:
        f.write(struct.pack("<I", zlib.crc32(resto)) + resto)
    with Almacen(ruta("ajeno.log")) as db:
        assert db.obtener("año") == b"25", "el formato del registro es el del contrato"

    # Etapa 3: recuperación tras una caída
    caida = ruta("caida.log")
    limites = []
    with Almacen(caida) as db:
        for i in range(5):
            db.poner(f"pedido:{i}", f"estado {i}".encode())
            limites.append(tamano(caida))
    with open(caida, "r+b") as f:
        f.truncate(limites[-1] - 3)
    with Almacen(caida) as db:
        assert db.bytes_descartados == limites[-1] - 3 - limites[-2]
        assert tamano(caida) == limites[-2], "el registro roto se recorta del fichero"
        assert db.obtener("pedido:4") is None and db.obtener("pedido:3") == b"estado 3"
        db.poner("pedido:4", b"otra vez")
    with Almacen(caida) as db:
        assert db.obtener("pedido:4") == b"otra vez", "lo escrito tras recuperar sobrevive"
    with open(caida, "ab") as f:
        f.write(b"\x00\x01basura")
    with Almacen(caida) as db:
        assert db.bytes_descartados == 8 and len(db) == 5
    with open(caida, "r+b") as f:
        f.seek(limites[1] + 14)
        byte = f.read(1)
        f.seek(limites[1] + 14)
        f.write(bytes([byte[0] ^ 0xFF]))
    with Almacen(caida) as db:
        assert sorted(db.claves()) == ["pedido:0", "pedido:1"], "se para en el primer registro inválido"
        assert tamano(caida) == limites[1]

    # Etapa 4: compactación
    comp = ruta("compactar.log")
    with Almacen(comp) as db:
        for i in range(100):
            db.poner("contador", str(i).encode())
        db.poner("bórrame", b"x")
        db.borrar("bórrame")
        db.poner("ñandú", b"ave")
        antes = tamano(comp)
        db.compactar()
        vivos = (12 + len("contador") + 2) + (12 + len("ñandú".encode()) + 3)
        assert tamano(comp) == vivos < antes, "tras compactar solo quedan los registros vivos"
        assert db.obtener("contador") == b"99" and db.obtener("bórrame") is None
        db.poner("después", b"ok")
    assert not os.path.exists(comp + ".compactando")
    with open(comp + ".compactando", "wb") as f:
        f.write(b"a medias")
    with Almacen(comp) as db:
        assert db.obtener("ñandú") == b"ave" and db.obtener("después") == b"ok" and len(db) == 3
    assert not os.path.exists(comp + ".compactando"), "un .compactando es de una compactación que no terminó"

    # Etapa 5: fsync opcional
    llamadas = []
    fsync_real = os.fsync

    def fsync_contado(fd):
        llamadas.append(stat.S_ISREG(os.fstat(fd).st_mode))   # True: fichero; False: directorio
        fsync_real(fd)

    os.fsync = fsync_contado
    try:
        with Almacen(ruta("sync.log")) as db:
            db.poner("a", b"1")
            db.borrar("a")
        assert llamadas == [], "sin fsync=True, poner y borrar no esperan al disco"
        with Almacen(ruta("sync.log"), fsync=True) as db:
            db.poner("b", b"2")
            db.poner("c", b"3")
            db.borrar("b")
            assert len(llamadas) >= 3, "con fsync=True, cada escritura llama a os.fsync"
        llamadas.clear()
        with Almacen(ruta("sync.log")) as db:
            db.compactar()
            assert True in llamadas, "compactar sincroniza siempre el fichero nuevo"
            assert db.obtener("c") == b"3"
    finally:
        os.fsync = fsync_real
        shutil.rmtree(carpeta)
    return "todas las pruebas superadas"
```

## Etapa 1: escribir y leer

Crea `Almacen(ruta, fsync=False)`, que abre el fichero (o lo crea si no existe) y lo mantiene abierto, con:

- `poner(clave, valor)`: la clave es `str` y el valor `bytes` (si no, `TypeError`). Construye el registro con el formato del contrato, añádelo **al final** del fichero y haz que llegue al sistema operativo antes de volver.
- Un **índice en memoria**, un diccionario `clave → (posición, longitud)` del valor vigente. El índice no guarda los valores: esa es la gracia del diseño, que el índice cabe en memoria aunque los datos no.
- `obtener(clave)`: si está en el índice, lee del fichero `longitud` bytes desde `posición`; si no, `None`.
- `claves()`, `len(db)` y `clave in db`, todos desde el índice.
- `cerrar()`, y `__enter__`/`__exit__` para usarlo con `with`.

<details class="ej" markdown="1">
<summary>Pista: ¿cómo monto la cabecera?</summary>

`struct.pack("<III", crc, len_clave, len_valor)`: `<` es *little endian* sin relleno y cada `I` es un entero sin signo de 4 bytes. Para el CRC necesitas antes el resto del registro, así que construye primero `resto = struct.pack("<II", len(bclave), len(valor)) + bclave + valor` y luego `struct.pack("<I", zlib.crc32(resto)) + resto`. La longitud de la clave es la de sus **bytes** en UTF-8 (`len(clave.encode())`), no la de la cadena: `"vacío"` tiene 5 caracteres y 6 bytes. Es el mismo error que en una columna `varchar` con límite en bytes, y la prueba de la etapa 2 con `"año"` lo pilla.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿por qué la prueba ve el tamaño del fichero sin cerrar?</summary>

Porque un objeto fichero de Python tiene su propio *buffer* en el proceso: `write` copia los bytes ahí y solo los pasa al sistema operativo cuando se llena o cuando llamas a `flush()`. Hasta entonces, para cualquier otro (incluida `os.path.getsize`), los bytes no existen, y si tu proceso muere, se pierden. Tras `flush()` ya están en la caché del sistema operativo: sobreviven a que muera tu proceso, pero no a un corte de luz. Para eso hace falta `os.fsync`, en la etapa 5. Son los mismos tres niveles que `insert_lsn`, `lsn` y `flush_lsn` del capítulo 4.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿qué posición guardo en el índice?</summary>

La del **valor**, no la del registro: la posición donde empieza el registro más 12 de la cabecera más la longitud en bytes de la clave. Así `obtener` es un `seek` y un `read` de exactamente `longitud` bytes, sin volver a leer la cabecera. Lleva la cuenta de dónde termina el fichero en un atributo, en lugar de preguntarlo cada vez, y haz `seek` a esa posición antes de escribir: las lecturas mueven el cursor del fichero.
</details>

## Etapa 2: borrar y reabrir

- `borrar(clave)`: si la clave existe, añade una **lápida** (un registro con `len_valor = 0xFFFFFFFF` y sin bytes de valor), la quita del índice y devuelve `True`; si no existe, no escribe nada y devuelve `False`.
- Al abrir un fichero que ya existe, **reconstruye el índice** leyendo los registros desde el principio: cada `poner` sustituye la entrada de su clave y cada lápida la elimina.
- `bytes_descartados` vale lo que sobraba al final del fichero tras el último registro válido (de momento, 0).

<details class="ej" markdown="1">
<summary>Pista: ¿por qué una lápida y no borrar el registro del fichero?</summary>

Porque el fichero es de solo añadir: borrar en medio obligaría a mover todo lo que va detrás, que es justo la escritura aleatoria que el diseño evita. Y si no escribieras nada, al reabrir, la reconstrucción del índice encontraría el último `poner` de la clave y la resucitaría. La lápida es el «esto ya no existe» que sobrevive al reinicio. La usan Bitcask, Cassandra o RocksDB, y PostgreSQL tiene su versión: un `DELETE` no quita la tupla, le pone un `xmax` (capítulo 16), y el espacio lo recupera más tarde `VACUUM` (capítulo 19), que hace de compactación.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿por qué <code>0xFFFFFFFF</code> y no longitud 0?</summary>

Porque `b""` es un valor legítimo y la prueba lo comprueba: «la clave existe y su valor está vacío» no es lo mismo que «la clave no existe». Hace falta un valor de la longitud que ningún `poner` pueda producir. Es el mismo problema que `NULL` frente a la cadena vacía en SQL.
</details>

## Etapa 3: recuperación tras una caída

Si el proceso o la máquina caen mientras se escribe un registro, el fichero puede acabar con un registro a medias, o con bytes que no son de ningún registro. Al abrir:

- Lee registros mientras sean **completos y válidos**: que haya bytes suficientes para la cabecera, para la clave y para el valor que dice la cabecera, y que el CRC coincida.
- En el **primer registro inválido, para**: todo lo que haya desde ahí hasta el final se descarta, aunque detrás hubiera registros que parezcan buenos.
- **Recorta el fichero** hasta el final del último registro válido y guarda en `bytes_descartados` cuánto has quitado.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué hay que recortar el fichero?</summary>

Porque si no, el siguiente `poner` se añade **detrás de la basura**. Funciona mientras el proceso sigue vivo (el índice apunta a la posición buena), pero en la siguiente apertura la recuperación se para en la basura y ese registro nuevo, que el usuario dio por guardado, desaparece. La prueba lo comprueba escribiendo tras recuperar y reabriendo. PostgreSQL resuelve lo mismo de otra forma: tras la recuperación empieza a escribir WAL justo en el punto donde se paró, sobrescribiendo lo que hubiera, y cada página de WAL lleva una cabecera con su dirección, de modo que un resto antiguo nunca pasa por válido.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿por qué parar en el primer error y no saltarlo?</summary>

Porque no sabes dónde empieza el siguiente registro: si la longitud de la cabecera está corrupta, cualquier intento de «saltar» lee basura como si fuera una cabecera. Y aunque pudieras, saltar un registro roto y aplicar los siguientes rompe el orden: si el roto era `borrar("x")` y detrás hay otra cosa, el resultado no corresponde a ningún momento real de la historia. Con «hasta el primer error», el almacén queda como estaba en un instante concreto, que es la misma promesa que hace la recuperación de PostgreSQL. Si el fichero tiene una corrupción en medio que no viene de una caída (un disco que falla), el remedio no es la recuperación, sino una copia de seguridad (capítulo 25).
</details>

<details class="ej" markdown="1">
<summary>Pista: la cabecera dice que la clave mide 3.000 millones de bytes</summary>

Con basura en la cabecera, `len_clave` puede valer cualquier cosa. `f.read(n)` no falla si pides más de lo que queda: devuelve lo que hay, así que basta con comparar la longitud de lo leído con la esperada. Si prefieres no intentar leer 3 GB, compara antes con lo que queda de fichero. Y no decodifiques la clave hasta haber comprobado el CRC: unos bytes al azar pueden no ser UTF-8 válido.
</details>

## Etapa 4: compactación

Tras cien `poner` de la misma clave, el fichero tiene cien registros y solo uno sirve. `compactar()`:

- Escribe en un fichero nuevo, `ruta + ".compactando"`, un registro por cada clave viva con su valor actual.
- Lo sincroniza con `os.fsync` **siempre**, tenga el almacén `fsync=True` o no.
- Lo pone en lugar del original de forma atómica y actualiza el índice con las posiciones nuevas.
- Al abrir, si existe un `.compactando`, es de una compactación que no terminó: bórralo y usa el original.

<details class="ej" markdown="1">
<summary>Pista: ¿cómo sustituyo el fichero sin que una caída me deje sin ninguno?</summary>

Con `os.replace(temporal, ruta)`, que en POSIX es un `rename`: atómico, de modo que cualquiera que abra `ruta` ve el fichero viejo entero o el nuevo entero, nunca una mezcla. Antes de cerrar el fichero abierto del almacén y renombrar, el nuevo tiene que estar **sincronizado**: si renombras y luego se va la luz, el sistema operativo podría haber guardado el cambio de nombre pero no el contenido, y te quedarías con un fichero vacío en lugar de los dos buenos. Para que el propio cambio de nombre sea durable, sincroniza también el directorio (`os.open(carpeta, os.O_RDONLY)` y `os.fsync` de ese descriptor, en Linux). Es el patrón «escribe aparte, sincroniza, renombra» que usan PostgreSQL para `postgresql.auto.conf` o los editores para guardar.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿por qué compactar sincroniza siempre?</summary>

Porque compactar **destruye** el original. Con `fsync=False` aceptas perder las últimas escrituras en un corte de luz, pero no todo el almacén. Es la diferencia del capítulo 4 entre `synchronous_commit = off`, que pierde lo último, y `fsync = off`, que puede perderlo todo.
</details>

## Etapa 5: `fsync` opcional

Con `fsync=True`, `poner` y `borrar` llaman a `os.fsync` sobre el fichero después de escribir el registro y antes de volver; con `fsync=False` (por defecto), no. Mide la diferencia: diez mil `poner` con y sin `fsync`.

<details class="ej" markdown="1">
<summary>Pista: ¿<code>flush</code> antes o después de <code>fsync</code>?</summary>

Antes. `os.fsync(f.fileno())` sincroniza lo que el **sistema operativo** tiene de ese fichero; lo que siga en el *buffer* de Python no lo ha visto todavía. Así que el orden es `write`, `flush`, `fsync`. En mis pruebas, en un SSD normal, cada `fsync` costaba unos milisegundos (lo mismo que medimos para el `COMMIT` en el capítulo 4), así que diez mil `poner` con `fsync=True` pasan de una fracción de segundo a decenas de segundos. Por eso nadie sincroniza registro a registro si puede evitarlo: o agrupa (el *group commit* de PostgreSQL), o sincroniza cada cierto tiempo (Bitcask y Redis con `appendfsync everysec`) y acepta perder ese intervalo.
</details>

## Para ir más allá

- **Ficheros de pistas (*hint files*)**: al compactar, escribe a la vez un fichero con `clave → posición` para que la siguiente apertura no tenga que leer todos los valores. Es lo que hace Bitcask. ¿Cómo sabes que el fichero de pistas corresponde al fichero de datos y no a uno anterior?
- **Segmentos**: en lugar de un único fichero, rota a uno nuevo cada N MB y compacta los viejos sin bloquear las escrituras, que siguen en el segmento activo. Es como los segmentos de 16 MB de `pg_wal/`.
- **Sincronización agrupada**: una opción `fsync="cada_100ms"` con un hilo que sincroniza periódicamente. Calcula cuánto puedes perder en el peor caso, como en `synchronous_commit = off`.
- **CRC-32C**: el WAL de PostgreSQL usa CRC-32C (Castagnoli), que tiene instrucción propia en las CPU modernas. Impleméntalo con una tabla de 256 entradas y compara su velocidad con `zlib.crc32`.
- **Concurrencia**: dos procesos abriendo el mismo fichero lo corromperían. Usa `fcntl.flock` para que el segundo falle, como el `postmaster.pid` impide arrancar dos servidores sobre el mismo directorio de datos.
- **Rangos**: el índice es un diccionario, así que no puedes pedir «todas las claves entre `pedido:100` y `pedido:200`». Para eso necesitas un índice ordenado: un B-tree, el tema del capítulo 6 y del proyecto del capítulo 9.

## Solución

<details class="ej" markdown="1">
<summary>Ver una solución completa (intenta antes hacerlo tú)</summary>

```python
import os
import struct
import zlib

CABECERA = struct.Struct("<III")          # crc, len_clave, len_valor
LONGITUDES = struct.Struct("<II")
CRC = struct.Struct("<I")
LAPIDA = 0xFFFFFFFF


def codificar(clave, valor):
    """Devuelve el registro completo; valor None significa lápida."""
    bclave = clave.encode()
    len_valor = LAPIDA if valor is None else len(valor)
    resto = LONGITUDES.pack(len(bclave), len_valor) + bclave + (valor or b"")
    return CRC.pack(zlib.crc32(resto)) + resto


def sincronizar_directorio(ruta):
    fd = os.open(os.path.dirname(os.path.abspath(ruta)), os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


class Almacen:
    def __init__(self, ruta, fsync=False):
        self.ruta = ruta
        self.fsync = fsync
        if os.path.exists(ruta + ".compactando"):
            os.remove(ruta + ".compactando")   # compactación que no terminó
        fd = os.open(ruta, os.O_RDWR | os.O_CREAT, 0o644)
        self._f = os.fdopen(fd, "r+b")
        self._indice = {}                      # clave -> (posición del valor, longitud)
        self._fin = self._recuperar()

    # --- recuperación -------------------------------------------------
    def _recuperar(self):
        f = self._f
        total = f.seek(0, os.SEEK_END)
        f.seek(0)
        pos = 0
        while pos + CABECERA.size <= total:
            cabecera = f.read(CABECERA.size)
            crc, len_clave, len_valor = CABECERA.unpack(cabecera)
            largo = len_clave + (0 if len_valor == LAPIDA else len_valor)
            if pos + CABECERA.size + largo > total:
                break                              # registro a medias
            cuerpo = f.read(largo)
            if zlib.crc32(cabecera[CRC.size:] + cuerpo) != crc:
                break                              # registro corrupto
            clave = cuerpo[:len_clave].decode()
            if len_valor == LAPIDA:
                self._indice.pop(clave, None)
            else:
                self._indice[clave] = (pos + CABECERA.size + len_clave, len_valor)
            pos += CABECERA.size + largo
        self.bytes_descartados = total - pos
        if self.bytes_descartados:
            f.truncate(pos)
            f.flush()
            if self.fsync:
                os.fsync(f.fileno())
        return pos

    # --- escritura ----------------------------------------------------
    def _anadir(self, registro):
        self._f.seek(self._fin)
        self._f.write(registro)
        self._f.flush()                            # al sistema operativo
        if self.fsync:
            os.fsync(self._f.fileno())             # al disco
        inicio = self._fin
        self._fin += len(registro)
        return inicio

    def poner(self, clave, valor):
        if not isinstance(clave, str) or not isinstance(valor, (bytes, bytearray)):
            raise TypeError("la clave tiene que ser str y el valor, bytes")
        valor = bytes(valor)
        inicio = self._anadir(codificar(clave, valor))
        self._indice[clave] = (inicio + CABECERA.size + len(clave.encode()), len(valor))

    def borrar(self, clave):
        if clave not in self._indice:
            return False
        self._anadir(codificar(clave, None))
        del self._indice[clave]
        return True

    # --- lectura ------------------------------------------------------
    def obtener(self, clave):
        if clave not in self._indice:
            return None
        pos, longitud = self._indice[clave]
        self._f.seek(pos)
        return self._f.read(longitud)

    def claves(self):
        return list(self._indice)

    def __len__(self):
        return len(self._indice)

    def __contains__(self, clave):
        return clave in self._indice

    # --- compactación -------------------------------------------------
    def compactar(self):
        temporal = self.ruta + ".compactando"
        nuevo_indice = {}
        pos = 0
        with open(temporal, "wb") as t:
            for clave in list(self._indice):
                valor = self.obtener(clave)
                registro = codificar(clave, valor)
                t.write(registro)
                nuevo_indice[clave] = (pos + CABECERA.size + len(clave.encode()), len(valor))
                pos += len(registro)
            t.flush()
            os.fsync(t.fileno())                   # siempre: vamos a destruir el original
        self._f.close()
        os.replace(temporal, self.ruta)            # atómico
        sincronizar_directorio(self.ruta)
        self._f = open(self.ruta, "r+b")
        self._indice = nuevo_indice
        self._fin = pos

    # --- ciclo de vida ------------------------------------------------
    def cerrar(self):
        if not self._f.closed:
            self._f.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.cerrar()


# Una sesión de ejemplo: una caída a mitad de registro
with Almacen("tienda.log") as db:
    db.poner("stock:boli", b"120")
    db.poner("stock:goma", b"35")
    db.poner("stock:boli", b"119")
    tamano_bueno = os.path.getsize("tienda.log")
    db.poner("stock:goma", b"34")

with open("tienda.log", "r+b") as f:       # la luz se va a mitad del último registro
    f.truncate(tamano_bueno + 10)

with Almacen("tienda.log") as db:
    print(db.bytes_descartados, db.obtener("stock:goma"), db.obtener("stock:boli"))  # => 10 b'35' b'119'
    print(os.path.getsize("tienda.log") == tamano_bueno)  # => True
    db.compactar()
    print(os.path.getsize("tienda.log"))  # => 49

print(comprobar(Almacen))  # => todas las pruebas superadas
```

Detalles que merece la pena mirar:

- **El índice guarda posiciones, no valores.** Por eso el almacén puede tener más datos que memoria: el límite es el número de claves. Bitcask hace lo mismo (su *keydir*) y tiene el mismo límite. PostgreSQL va un paso más allá: ni siquiera el índice tiene que caber en memoria, porque es un B-tree en páginas que pasan por el *buffer pool* (capítulos 3 y 6).
- **Tres niveles de «guardado».** Tras `write`, el registro está en tu proceso; tras `flush`, en el sistema operativo, y sobrevive a que tu proceso muera; tras `os.fsync`, en el disco, y sobrevive a un corte de luz. `fsync=False` es `synchronous_commit = off`: rápido y coherente, pero puede perder lo último. Pruébalo: un `kill -9` a tu proceso tras un `poner` no pierde nada con `fsync=False`, porque el sistema operativo ya tiene los bytes; es exactamente lo que viste con el contenedor del capítulo 4.
- **El final del log no está marcado: se descubre.** No hay un contador de registros ni un «fin» en la cabecera del fichero; la recuperación lee mientras los registros sean válidos. Es lo que significaba `invalid record length at 0/017C4568` en el log de PostgreSQL. Por eso el CRC no es opcional: sin él, un registro a medias cuya cabecera llegó entera se aceptaría con un valor truncado.
- **`zlib.crc32` frente a CRC-32C.** Los dos detectan con seguridad cualquier error de un byte y cualquier ráfaga de hasta 32 bits. No protegen contra alguien que modifique el fichero a propósito: para eso harían falta firmas, que no son el problema de un motor de almacenamiento.
- **La compactación es un VACUUM FULL de bolsillo.** Copia lo vivo a un fichero nuevo y lo cambia por el viejo, igual que `VACUUM FULL` y su sucesor de la 19, `REPACK` (capítulo 19), que reescriben la tabla. Y tiene su mismo problema: mientras dura, necesitas el doble de espacio, y en tu versión las escrituras esperan. `REPACK (CONCURRENTLY)` resuelve lo segundo aplicando al final los cambios que llegaron mientras copiaba.
- **Lo que tu almacén no tiene: transacciones.** Cada `poner` es atómico (un registro entero o nada), pero no puedes poner dos claves «a la vez». Para eso harían falta registros de inicio y fin de transacción y que la recuperación ignore las transacciones sin su fin. Es lo que hace el `COMMIT` del WAL de PostgreSQL, combinado con MVCC (capítulos 15 y 16).
- **El formato es un contrato.** Por eso las pruebas escriben un registro a mano: un fichero de datos dura más que el programa que lo escribió. PostgreSQL guarda en `pg_control` y en la cabecera de cada página la versión del formato, y por eso un servidor de la 19 se niega a arrancar sobre un directorio de datos de la 18 sin pasar por `pg_upgrade`. Si quisieras cambiar tu formato, empezarías por añadir una cabecera de fichero con un número de versión.
</details>
