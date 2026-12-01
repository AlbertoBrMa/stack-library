# Proyecto: un sistema de ficheros de juguete

En el capítulo 18 viste qué guarda un sistema de ficheros (inodos, directorios, bloques, mapas de lo libre) y en el 19, por qué un corte de luz a mitad de una escritura puede dejarlo hecho un lío. Ahora vas a construir uno: un sistema de ficheros completo, con directorios, ficheros de hasta 69 KiB, enlaces duros y un **journal** que lo deja coherente pase lo que pase, dentro de un disco simulado en memoria. Las pruebas van a cortar la luz en **cada una** de las escrituras de cada operación y a comprobar que, al volver a montar, no ha quedado nada a medias.

Repasa antes el capítulo 18 (inodos, directorios, enlaces duros, el journal de ext4 y sus modos) y el 19 (la escritura atómica y qué se pierde en un corte). Vas a usar `struct` para empaquetar números en bytes, como en el capítulo 2 de *Cómo funciona un ordenador*.

!!! nota "Cómo hacer este proyecto"
    Hazlo **sin IA**. Cada etapa tiene pistas plegadas: ábrelas solo si te atascas más de 15 minutos. La solución completa está al final, también plegada. Puedes preguntar dudas de conceptos con el botón de cada sección, pero escribe tú el código.

## Qué vas a construir

Una clase `SistemaFicheros` que trabaja sobre un objeto `Disco` que solo sabe leer y escribir bloques de 512 bytes, igual que el kernel solo ve un dispositivo de bloques (capítulo 18):

```py
sf = SistemaFicheros.formatear(Disco(1024))     # como mkfs: 512 KiB de "disco"
sf.crear_directorio("/docs")
sf.crear("/docs/nota.txt")
sf.escribir("/docs/nota.txt", b"hola, disco")
sf.enlazar("/docs/nota.txt", "/atajo")          # enlace duro, como ln
print(sf.listar("/"))                           # ['atajo', 'docs']
print(sf.leer("/atajo"))                        # b'hola, disco'
print(sf.stat("/atajo"))                        # {'inodo': 3, 'tipo': 'fichero', 'tamaño': 11, 'enlaces': 2}
sf.borrar("/docs/nota.txt")                     # como rm: unlink
print(sf.libres())                              # (124, 970): inodos y bloques libres

sf2 = SistemaFicheros(sf.disco)                 # "montar" el mismo disco otra vez
print(sf2.leer("/atajo"))                       # b'hola, disco'
```

Los métodos imitan llamadas que ya conoces: `crear` y `crear_directorio` (`open` con `O_CREAT|O_EXCL` y `mkdir`), `escribir` (sustituye el contenido entero, como abrir con `"wb"`), `leer`, `listar` (`os.listdir`, ordenado), `enlazar` (`link`), `borrar` (`unlink`, o `rmdir` si es un directorio vacío), `stat` y `libres` (`df -i` y `df`). Los errores son las excepciones que lanza Python con un sistema de ficheros real: `FileNotFoundError`, `FileExistsError`, `NotADirectoryError`, `IsADirectoryError` y `OSError` con su `errno`.

## El disco simulado

El disco te lo doy hecho. Es un `bytearray` partido en bloques, con un contador de escrituras y un interruptor: si pones `cortar_tras = k`, las `k` escrituras siguientes salen bien y la siguiente lanza `CorteDeLuz` sin escribir nada, como si el disco se hubiera quedado sin corriente justo antes. Lo que ya estaba escrito se queda; lo que estaba solo en la memoria del programa se pierde.

```python
class CorteDeLuz(Exception):
    """Se va la luz: el disco deja de escribir."""


class Disco:
    TAM_BLOQUE = 512

    def __init__(self, n_bloques=1024):
        self.n_bloques = n_bloques
        self.datos = bytearray(n_bloques * self.TAM_BLOQUE)
        self.escrituras = 0      # escrituras de bloque terminadas
        self.cortar_tras = None  # si no es None, la escritura número cortar_tras no llega

    def leer(self, n):
        inicio = self._posicion(n)
        return bytes(self.datos[inicio:inicio + self.TAM_BLOQUE])

    def escribir(self, n, datos):
        inicio = self._posicion(n)
        if len(datos) > self.TAM_BLOQUE:
            raise ValueError("un bloque son 512 bytes")
        if self.cortar_tras is not None and self.escrituras >= self.cortar_tras:
            raise CorteDeLuz(f"se fue la luz antes de escribir el bloque {n}")
        self.datos[inicio:inicio + self.TAM_BLOQUE] = bytes(datos).ljust(self.TAM_BLOQUE, b"\0")
        self.escrituras += 1

    def _posicion(self, n):
        if not 0 <= n < self.n_bloques:
            raise IndexError(f"el bloque {n} no existe")
        return n * self.TAM_BLOQUE
```

Este disco garantiza algo que los reales no garantizan del todo: cada escritura de bloque es **atómica** (entera o nada). En un disco real, como mucho lo es un sector, y por eso los journals reales añaden sumas de comprobación (capítulo 18). Aquí lo damos por bueno.

## El formato en el disco

Las pruebas comprueban números exactos de bloques libres, así que el formato está fijado. Con un disco de 1024 bloques:

| Bloques | Contenido |
|---|---|
| 0 | Superbloque: la firma `b"JFS1"` y la geometría |
| 1 | Mapa de bits de inodos (1 = ocupado) |
| 2 | Mapa de bits de bloques (1 = ocupado) |
| 3–18 | Tabla de inodos: 128 inodos de 64 bytes, 8 por bloque |
| 19 | Cabecera del journal |
| 20–51 | Registro del journal: 32 bloques |
| 52–1023 | Datos: 972 bloques |

Los detalles:

- **Superbloque**: `struct.pack("<4s6I", b"JFS1", n_bloques, n_inodos, inicio_inodos, inicio_journal, tam_journal, inicio_datos)`. Montar es leerlo: si la firma no está, el disco no tiene este formato (`ValueError`).
- **Mapas de bits**: el bit `i % 8` del byte `i // 8`. En el de bloques, los bloques 0 a 51 se marcan ocupados al formatear (son del propio sistema). En el de inodos, el **inodo 0 está reservado** (un 0 en una entrada de directorio significa «hueco») y el **1 es la raíz**.
- **Inodo** (`"<BxHI10II"`, 52 bytes y relleno hasta 64): tipo (0 libre, 1 fichero, 2 directorio), número de enlaces, tamaño en bytes, **10 punteros directos** y **1 puntero indirecto** a un bloque con 128 punteros de 4 bytes. Un fichero puede tener como mucho 10 + 128 = 138 bloques: 70.656 bytes. Los ficheros vacíos no tienen bloques; el bloque indirecto solo existe si hace falta.
- **Directorio**: un fichero cuyo contenido son entradas de 32 bytes, `"<H30s"`: número de inodo y nombre en UTF-8 (hasta 30 bytes). Sin `.` ni `..`, para simplificar.

Es, en pequeño, la estructura de ext2 y ext4 (capítulo 18): mapas de bits, tabla de inodos de tamaño fijo, punteros directos e indirectos (ext4 usa *extents*, pero ext2 era así) y directorios que son ficheros con una tabla de nombres.

## Las pruebas

Cópialas a tu archivo, junto con el disco, y llama a `comprobar(SistemaFicheros, Disco)` cuando creas que tienes una etapa terminada. Usan la excepción `CorteDeLuz` del disco.

```python
def comprobar(SistemaFicheros, Disco):
    import errno

    def falla(error, funcion, *args):
        try:
            funcion(*args)
        except error as e:
            return e
        return None

    # Etapa 1: formatear y montar
    disco = Disco(1024)
    sf = SistemaFicheros.formatear(disco)
    assert sf.libres() == (126, 972)               # 128 inodos menos el 0 y la raíz
    assert sf.listar("/") == [] and sf.stat("/")["tipo"] == "directorio"
    assert sf.stat("/") == {"inodo": 1, "tipo": "directorio", "tamaño": 0, "enlaces": 1}
    assert SistemaFicheros(disco).libres() == (126, 972)
    assert falla(ValueError, SistemaFicheros, Disco(64))

    # Etapa 2: directorios y rutas
    sf.crear_directorio("/docs")
    sf.crear("/docs/a.txt")
    sf.crear("/b.txt")
    assert sf.listar("/") == ["b.txt", "docs"] and sf.listar("/docs") == ["a.txt"]
    estado = sf.stat("/docs/a.txt")
    assert estado["tipo"] == "fichero" and estado["tamaño"] == 0 and estado["enlaces"] == 1
    assert sf.stat("/")["tamaño"] == 64 and sf.libres() == (123, 970)
    assert falla(FileExistsError, sf.crear, "/docs")
    assert falla(FileNotFoundError, sf.crear, "/no/existe")
    assert falla(NotADirectoryError, sf.crear, "/b.txt/x")
    assert falla(NotADirectoryError, sf.listar, "/b.txt")
    assert falla(FileNotFoundError, sf.stat, "/docs/zzz")
    assert falla(OSError, sf.crear, "/" + "x" * 31).errno == errno.ENAMETOOLONG
    sf.crear_directorio("/muchos")
    nombres = [f"ñandú-{i:02}" for i in range(40)]  # 40 entradas: 3 bloques
    for nombre in nombres:
        sf.crear("/muchos/" + nombre)
    assert sf.listar("/muchos") == nombres and sf.stat("/muchos")["tamaño"] == 40 * 32

    # Etapa 3: el contenido de los ficheros
    sf.escribir("/b.txt", b"hola")
    assert sf.leer("/b.txt") == b"hola" and sf.stat("/b.txt")["tamaño"] == 4
    antes = sf.libres()[1]
    grande = bytes(range(256)) * 200               # 51.200 bytes: 100 bloques + el indirecto
    sf.escribir("/docs/a.txt", grande)
    assert sf.leer("/docs/a.txt") == grande and sf.libres()[1] == antes - 101
    sf.escribir("/docs/a.txt", b"x" * 5120)        # justo 10 bloques: sin indirecto
    assert sf.libres()[1] == antes - 10
    sf.escribir("/docs/a.txt", b"corto")
    assert sf.leer("/docs/a.txt") == b"corto" and sf.libres()[1] == antes - 1
    sf.escribir("/docs/a.txt", bytes(138 * 512))   # el máximo
    assert falla(OSError, sf.escribir, "/docs/a.txt", bytes(138 * 512 + 1)).errno == errno.EFBIG
    assert falla(IsADirectoryError, sf.escribir, "/docs", b"x")
    assert falla(IsADirectoryError, sf.leer, "/docs")
    assert falla(FileNotFoundError, sf.escribir, "/nada", b"x")
    pequeño = SistemaFicheros.formatear(Disco(128))  # 76 bloques de datos
    pequeño.crear("/f")
    assert falla(OSError, pequeño.escribir, "/f", bytes(80 * 512)).errno == errno.ENOSPC

    # Etapa 4: enlaces duros y borrar
    sf.enlazar("/b.txt", "/docs/otro")
    assert sf.stat("/b.txt")["enlaces"] == 2
    assert sf.stat("/docs/otro")["inodo"] == sf.stat("/b.txt")["inodo"]
    sf.escribir("/docs/otro", b"cambiado")
    assert sf.leer("/b.txt") == b"cambiado"
    inodos, bloques = sf.libres()
    sf.borrar("/b.txt")
    assert sf.leer("/docs/otro") == b"cambiado" and sf.stat("/docs/otro")["enlaces"] == 1
    assert sf.libres() == (inodos, bloques)       # aún queda un nombre: no se libera nada
    sf.borrar("/docs/otro")
    assert sf.libres() == (inodos + 1, bloques + 1)
    assert falla(OSError, sf.borrar, "/docs").errno == errno.ENOTEMPTY
    assert falla(PermissionError, sf.enlazar, "/docs", "/d2")
    assert falla(FileExistsError, sf.enlazar, "/docs/a.txt", "/muchos/ñandú-00")
    assert falla(FileNotFoundError, sf.borrar, "/nada")
    for nombre in nombres:
        sf.borrar("/muchos/" + nombre)
    for ruta in ["/muchos", "/docs/a.txt", "/docs"]:
        sf.borrar(ruta)
    assert sf.listar("/") == [] and sf.libres() == (126, 972)   # ni un bloque perdido

    # Etapa 5: el journal
    assert pequeño.libres() == (125, 75) and pequeño.leer("/f") == b""

    def foto(s, ruta="/"):
        resultado = []
        for nombre in s.listar(ruta):
            hija = ruta.rstrip("/") + "/" + nombre
            estado = s.stat(hija)
            if estado["tipo"] == "directorio":
                resultado += [(hija, estado["enlaces"], None)] + foto(s, hija)
            else:
                resultado.append((hija, estado["enlaces"], s.leer(hija)))
        return resultado

    def preparar():
        d = Disco(1024)
        s = SistemaFicheros.formatear(d)
        s.crear_directorio("/d")
        s.crear("/d/f")
        s.escribir("/d/f", b"viejo" * 300)
        return d, s

    operaciones = [
        lambda s: s.escribir("/d/f", b"nuevo" * 2000),
        lambda s: s.crear("/d/g"),
        lambda s: s.enlazar("/d/f", "/h"),
        lambda s: s.borrar("/d/f"),
    ]
    for operacion in operaciones:
        d, s = preparar()
        antes = (foto(s), s.libres())
        operacion(s)
        despues = (foto(s), s.libres())
        cortes = 0
        while True:
            d, s = preparar()
            d.cortar_tras = d.escrituras + cortes
            try:
                operacion(s)
                break                                   # esta vez no se cortó
            except CorteDeLuz:
                pass
            d.cortar_tras = d.escrituras + 1            # y otro corte al montar
            try:
                SistemaFicheros(d)
            except CorteDeLuz:
                pass
            d.cortar_tras = None
            montado = SistemaFicheros(d)
            assert (foto(montado), montado.libres()) in (antes, despues), cortes
            cortes += 1
        assert cortes >= 6
    return "todas las pruebas superadas"
```

La etapa 5 es la que importa: para cada operación, prueba **todos** los puntos de corte posibles (después de 0 escrituras, de 1, de 2…) hasta que la operación termina sin corte. Tras cada corte monta el disco (cortando otra vez la luz durante el montaje, por si acaso), lo vuelve a montar y exige que el sistema esté exactamente como antes de la operación o exactamente como después, **incluidos los contadores de libres**. Nada de estados intermedios.

## Etapa 1: formatear y montar

Escribe `SistemaFicheros.formatear(disco)`, un método de clase que escribe el superbloque, los dos mapas de bits y el inodo raíz (un directorio vacío con un enlace) y devuelve el sistema ya montado; el constructor `SistemaFicheros(disco)`, que lee el superbloque y lanza `ValueError` si no está la firma; `libres()`, que cuenta los bits a 0 de cada mapa; y `stat(ruta)`, de momento solo para `"/"`.

Te conviene, desde ya, una representación del inodo en memoria (un diccionario o una clase pequeña) y dos funciones, `_leer_inodo(n)` y `_guardar_inodo(n, inodo)`, que localicen su bloque y su posición dentro de él.

<details class="ej" markdown="1">
<summary>Pista: ¿dónde está el inodo 13?</summary>

Con 8 inodos por bloque, en el bloque `3 + 13 // 8 = 4`, a partir del byte `13 % 8 * 64 = 320`. Para guardarlo, lee el bloque entero, cambia esos 64 bytes con `struct.pack_into` y escribe el bloque: el disco no sabe escribir menos de un bloque. Es lo mismo que hace el kernel (capítulo 18): modificar un inodo es leer, cambiar y reescribir el bloque que lo contiene, junto con los otros 7 inodos que comparten bloque.
</details>

## Etapa 2: directorios y rutas

Ahora `crear(ruta)`, `crear_directorio(ruta)`, `listar(ruta)` y `stat` para cualquier ruta. Para eso necesitas:

- **Resolver rutas**: partir por `/` y bajar desde la raíz, buscando cada nombre en el directorio actual. Es lo que hace el kernel en cada `open` (*path walk*, capítulo 18), y por eso una ruta con muchos componentes cuesta más.
- **Reservar** un inodo libre en el mapa de bits.
- **Leer y reescribir** el contenido de un directorio: un directorio es un fichero, así que aquí ya necesitas leer y escribir bloques de datos a través del inodo (puedes adelantar parte de la etapa 3).

Los errores: `FileExistsError` si el nombre ya está, `FileNotFoundError` si falta un componente intermedio, `NotADirectoryError` si un componente intermedio es un fichero, y `OSError(errno.ENAMETOOLONG, …)` si el nombre ocupa más de 30 bytes en UTF-8.

<details class="ej" markdown="1">
<summary>Pista: ¿cómo cambio una entrada de un directorio?</summary>

La forma más sencilla: lee todas las entradas a un diccionario `nombre → inodo`, modifícalo y reescribe el directorio entero, compacto, sin huecos. Con directorios enormes sería lento; los sistemas reales modifican solo la entrada afectada (ext4, además, indexa los directorios grandes con un árbol de *hashes*).
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿por qué <code>"ñandú-00"</code> en las pruebas?</summary>

Porque el límite es de **bytes**, no de caracteres: «ñ» y «ú» ocupan 2 bytes en UTF-8. Mide con `len(nombre.encode())`. Linux hace lo mismo: el límite de 255 de ext4 es de bytes, y el kernel no sabe nada de codificaciones (capítulo 18).
</details>

## Etapa 3: el contenido de los ficheros

`escribir(ruta, datos)` sustituye el contenido entero y `leer(ruta)` lo devuelve. Con 10 punteros directos llegas a 5.120 bytes; a partir de ahí hace falta el bloque indirecto, que es un bloque de datos más (por eso un fichero de 100 bloques gasta 101). `EFBIG` si no cabe en 138 bloques, `ENOSPC` si no quedan bloques libres, `IsADirectoryError` si la ruta es un directorio.

<details class="ej" markdown="1">
<summary>Pista: ¿reutilizo los bloques viejos o pido nuevos?</summary>

Pide **bloques nuevos**, escribe en ellos y libera los viejos al final. Parece un desperdicio, pero tiene una ventaja enorme para la etapa 5: mientras escribes los datos nuevos, los viejos siguen intactos y el inodo sigue apuntando a ellos. Si se va la luz a mitad, el fichero viejo sigue entero. Es la idea de la copia al escribir de btrfs (capítulo 18). Importante: reserva los nuevos **antes** de liberar los viejos, o podrías recibir los mismos bloques que estás sustituyendo.
</details>

<details class="ej" markdown="1">
<summary>Pista: un fichero de 0 bytes, ¿cuántos bloques tiene?</summary>

Ninguno: `-(-tamaño // 512)` (división redondeando hacia arriba) da 0. Y si escribes exactamente 512 bytes, uno. Saca la lista de bloques de un inodo a partir de su tamaño y no al revés; así los punteros que sobran no importan.
</details>

## Etapa 4: enlaces duros y borrar

`enlazar(existente, nueva)` añade un nombre más para el mismo inodo y suma 1 a su contador de enlaces; `borrar(ruta)` quita el nombre, resta 1 y, **solo si llega a 0**, libera el inodo y sus bloques. Un directorio solo se puede borrar vacío (`OSError` con `ENOTEMPTY`) y no se puede enlazar (`PermissionError`, que es el `EPERM` que devuelve Linux en `link` sobre un directorio). La prueba final borra todo y exige volver a `(126, 972)`: si te falta liberar el bloque indirecto o un bloque de directorio, ahí lo verás.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué no se pueden enlazar directorios?</summary>

Porque podrías crear un ciclo (`/a/b` como enlace a `/a`): recorrer el árbol no terminaría nunca, y un directorio inalcanzable con contador mayor que 0 no se liberaría jamás. Los únicos «enlaces» a directorios en un sistema real son `.` y `..`, que crea el propio sistema de ficheros. Y recuerda el capítulo 18: en Linux, un inodo con 0 enlaces sigue vivo mientras algún proceso lo tenga abierto; aquí no hay ficheros abiertos.
</details>

## Etapa 5: el journal

Cada operación escribe varios bloques: `crear` toca el mapa de inodos, el inodo nuevo, el directorio y su inodo. Si la luz se va entre dos de esas escrituras, el disco queda incoherente: un inodo ocupado que nadie nombra (una fuga) o una entrada que apunta a un inodo libre, que se reutilizará para otro fichero (el peor caso). Ejecuta las pruebas de la etapa 5 sin journal y lo verás.

La solución es la de ext4 (capítulo 18), en su modo `data=ordered`:

1. Durante la operación, **no escribas los metadatos en su sitio**: guárdalos en un diccionario `bloque → contenido` de la transacción en curso, y haz que todas tus lecturas miren primero ahí. Los bloques de **datos** de los ficheros sí se escriben directamente (son bloques nuevos que nada apunta todavía, gracias a la etapa 3).
2. Al terminar la operación, **confirma**: copia cada bloque modificado al registro del journal (bloques 20 en adelante).
3. Escribe la **cabecera** del journal (bloque 19): una firma, el número de bloques y la lista de destinos. Esta escritura es el **punto de confirmación**: antes de ella, la operación no ha ocurrido; después, ha ocurrido aunque nada esté en su sitio.
4. **Aplica** (*checkpoint*): copia cada bloque del registro a su destino.
5. **Borra** la cabecera.

Al montar, si la cabecera dice que hay una transacción, repite los pasos 4 y 5. Y si la operación falla con una excepción normal (por ejemplo, `ENOSPC` a mitad), descarta la transacción: no se ha escrito ningún metadato, así que no hay nada que deshacer. Eso es lo que comprueba el `pequeño` del principio de la etapa.

<details class="ej" markdown="1">
<summary>Pista: ¿y si se va la luz mientras se reproduce el journal al montar?</summary>

No pasa nada, porque reproducir es **idempotente**: copiar el bloque 20 al bloque 7 dos veces deja lo mismo que una. La cabecera solo se borra después de aplicar todo, así que el siguiente montaje vuelve a empezar desde el principio. Es la diferencia entre un journal de **rehacer** (*redo*), que guarda los valores nuevos y se puede repetir, y uno de deshacer, que guarda los viejos. jbd2, el journal de ext4, es de rehacer, como el WAL de PostgreSQL (*Bases de datos relacionales por dentro*, capítulo 4).
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿por qué la cabecera se escribe después del registro y no antes?</summary>

Si la escribieras antes y se fuera la luz, al montar reproducirías bloques de registro con basura de otra transacción. La regla de cualquier journal: **primero el registro, luego la marca de confirmación**, y la marca tiene que caber en una escritura atómica. jbd2 hace lo mismo con su bloque de *commit*, al que puede añadir una suma de comprobación, y pone entre medias una barrera (un *flush* de la caché del disco: capítulo 19), que tu disco simulado no necesita porque escribe en orden.
</details>

## Para ir más allá

- Añade una comprobación al estilo de `fsck`: recorre el árbol desde la raíz, marca los inodos y bloques alcanzables y compáralos con los mapas de bits. Rompe el disco a mano (pon un bit a 0) y comprueba que lo detecta.
- Implementa `escribir_en(ruta, posicion, datos)` que modifique solo los bloques afectados. Verás que, para conservar la garantía de la etapa 5, tienes que decidir entre copiar al escribir o meter también los datos en el journal (`data=journal` en ext4).
- Guarda el disco en un fichero de verdad con `mmap` (capítulo 9) y haz que `escribir` llame a `os.fsync` en el punto de confirmación. Cuenta los `fsync` por operación: es el coste que pagan las bases de datos (capítulo 19).
- Agrupa varias operaciones en una sola transacción, como hace jbd2 (cada 5 segundos por defecto), y cuenta las escrituras que ahorras.

## Solución

<details class="ej" markdown="1">
<summary>Ver una solución completa (intenta antes hacerlo tú)</summary>

```python
import errno
import struct
from contextlib import contextmanager

TAM = 512
SUPER = struct.Struct("<4s6I")      # firma y geometría
INODO = struct.Struct("<BxHI10II")  # tipo, enlaces, tamaño, 10 directos, indirecto
ENTRADA = struct.Struct("<H30s")    # inodo (0 = hueco) y nombre
CABECERA = struct.Struct("<4sI")    # firma del journal y número de bloques
TAM_INODO, DIRECTOS, PUNTEROS = 64, 10, TAM // 4
POR_BLOQUE = TAM // TAM_INODO
LIBRE, FICHERO, DIRECTORIO = 0, 1, 2
RAIZ, MAPA_INODOS, MAPA_BLOQUES = 1, 1, 2


class SistemaFicheros:
    def __init__(self, disco):
        self.disco = disco
        firma, *geometria = SUPER.unpack_from(disco.leer(0))
        if firma != b"JFS1":
            raise ValueError("el disco no tiene un sistema de ficheros de juguete")
        (self.n_bloques, self.n_inodos, self.ini_inodos,
         self.ini_journal, self.tam_journal, self.ini_datos) = geometria
        self._tx = None
        self._reproducir()

    @classmethod
    def formatear(cls, disco, n_inodos=128, tam_journal=32):
        ini_inodos = 3
        ini_journal = ini_inodos + -(-n_inodos // POR_BLOQUE)
        ini_datos = ini_journal + 1 + tam_journal
        for n in range(ini_journal + 1):                  # metadatos y cabecera a cero
            disco.escribir(n, b"")
        disco.escribir(0, SUPER.pack(b"JFS1", disco.n_bloques, n_inodos,
                                     ini_inodos, ini_journal, tam_journal, ini_datos))
        disco.escribir(MAPA_INODOS, bytes([0b11]))        # inodo 0 reservado y raíz
        mapa = bytearray(TAM)
        for n in range(ini_datos):
            mapa[n // 8] |= 1 << n % 8
        disco.escribir(MAPA_BLOQUES, mapa)
        tabla = bytearray(TAM)
        INODO.pack_into(tabla, RAIZ * TAM_INODO, DIRECTORIO, 1, 0, *[0] * 11)
        disco.escribir(ini_inodos, tabla)
        return cls(disco)

    # --- bloques, transacciones y journal ---
    def _leer(self, n):
        if self._tx is not None and n in self._tx:
            return self._tx[n]
        return self.disco.leer(n)

    def _escribir(self, n, datos):                        # metadatos: a la transacción
        self._tx[n] = bytes(datos)

    @contextmanager
    def _transaccion(self):
        if self._tx is not None:                          # ya estamos dentro de una
            yield
            return
        self._tx = {}
        try:
            yield
            self._confirmar(self._tx)
        finally:
            self._tx = None

    def _confirmar(self, cambios):
        if not cambios:
            return
        destinos = list(cambios)
        if len(destinos) > min(self.tam_journal, (TAM - CABECERA.size) // 4):
            raise OSError(errno.ENOSPC, "la transacción no cabe en el journal")
        for i, n in enumerate(destinos):                  # 1. el registro
            self.disco.escribir(self.ini_journal + 1 + i, cambios[n])
        cabecera = CABECERA.pack(b"JRNL", len(destinos)) + struct.pack(f"<{len(destinos)}I", *destinos)
        self.disco.escribir(self.ini_journal, cabecera)   # 2. punto de confirmación
        self._reproducir()                                # 3. aplicar y borrar

    def _reproducir(self):
        cabecera = self.disco.leer(self.ini_journal)
        firma, n = CABECERA.unpack_from(cabecera)
        if firma != b"JRNL" or n == 0:
            return
        destinos = struct.unpack_from(f"<{n}I", cabecera, CABECERA.size)
        for i, destino in enumerate(destinos):
            self.disco.escribir(destino, self.disco.leer(self.ini_journal + 1 + i))
        self.disco.escribir(self.ini_journal, b"")

    # --- mapas de bits ---
    def _reservar(self, n_mapa, cuantos, limite):
        mapa = bytearray(self._leer(n_mapa))
        libres = [i for i in range(limite) if not mapa[i // 8] >> i % 8 & 1][:cuantos]
        if len(libres) < cuantos:
            raise OSError(errno.ENOSPC, "no queda espacio")
        for i in libres:
            mapa[i // 8] |= 1 << i % 8
        self._escribir(n_mapa, mapa)
        return libres

    def _liberar(self, n_mapa, numeros):
        mapa = bytearray(self._leer(n_mapa))
        for i in numeros:
            mapa[i // 8] &= ~(1 << i % 8)
        self._escribir(n_mapa, mapa)

    def libres(self):
        def contar(n_mapa, limite):
            mapa = self._leer(n_mapa)
            return sum(not mapa[i // 8] >> i % 8 & 1 for i in range(limite))
        return contar(MAPA_INODOS, self.n_inodos), contar(MAPA_BLOQUES, self.n_bloques)

    # --- inodos y contenido ---
    def _leer_inodo(self, ino):
        bloque = self._leer(self.ini_inodos + ino // POR_BLOQUE)
        tipo, enlaces, tamaño, *punteros = INODO.unpack_from(bloque, ino % POR_BLOQUE * TAM_INODO)
        return {"tipo": tipo, "enlaces": enlaces, "tamaño": tamaño,
                "directos": punteros[:DIRECTOS], "indirecto": punteros[DIRECTOS]}

    def _guardar_inodo(self, ino, nodo):
        n = self.ini_inodos + ino // POR_BLOQUE
        bloque = bytearray(self._leer(n))
        INODO.pack_into(bloque, ino % POR_BLOQUE * TAM_INODO, nodo["tipo"], nodo["enlaces"],
                        nodo["tamaño"], *nodo["directos"], nodo["indirecto"])
        self._escribir(n, bloque)

    def _bloques(self, nodo):                             # los de datos, en orden
        n = -(-nodo["tamaño"] // TAM)
        lista = nodo["directos"][:min(n, DIRECTOS)]
        if n > DIRECTOS:
            lista += struct.unpack_from(f"<{n - DIRECTOS}I", self._leer(nodo["indirecto"]))
        return lista

    def _ocupados(self, nodo):                            # los de datos y el indirecto
        extra = [nodo["indirecto"]] if nodo["tamaño"] > DIRECTOS * TAM else []
        return self._bloques(nodo) + extra

    def _contenido(self, nodo):
        datos = b"".join(self._leer(b) for b in self._bloques(nodo))
        return datos[:nodo["tamaño"]]

    def _guardar_contenido(self, ino, nodo, datos, metadatos):
        n = -(-len(datos) // TAM)
        if n > DIRECTOS + PUNTEROS:
            raise OSError(errno.EFBIG, "fichero demasiado grande")
        viejos = self._ocupados(nodo)
        nuevos = self._reservar(MAPA_BLOQUES, n + (n > DIRECTOS), self.n_bloques)
        nodo["indirecto"] = 0
        if n > DIRECTOS:
            nodo["indirecto"] = nuevos.pop()
            self._escribir(nodo["indirecto"], struct.pack(f"<{n - DIRECTOS}I", *nuevos[DIRECTOS:]))
        escribir = self._escribir if metadatos else self.disco.escribir
        for i, b in enumerate(nuevos):
            escribir(b, datos[i * TAM:(i + 1) * TAM])
        nodo["directos"] = (nuevos[:DIRECTOS] + [0] * DIRECTOS)[:DIRECTOS]
        nodo["tamaño"] = len(datos)
        self._liberar(MAPA_BLOQUES, viejos)               # después de reservar los nuevos
        self._guardar_inodo(ino, nodo)

    # --- directorios y rutas ---
    def _entradas(self, nodo):
        datos, entradas = self._contenido(nodo), {}
        for i in range(0, len(datos), ENTRADA.size):
            ino, nombre = ENTRADA.unpack_from(datos, i)
            if ino:
                entradas[nombre.rstrip(b"\0").decode()] = ino
        return entradas

    def _guardar_entradas(self, ino, nodo, entradas):
        datos = b"".join(ENTRADA.pack(i, nombre.encode()) for nombre, i in entradas.items())
        self._guardar_contenido(ino, nodo, datos, metadatos=True)

    def _buscar(self, ruta):
        if not ruta.startswith("/"):
            raise ValueError("las rutas empiezan por /")
        ino = RAIZ
        for nombre in filter(None, ruta.split("/")):
            nodo = self._leer_inodo(ino)
            if nodo["tipo"] != DIRECTORIO:
                raise NotADirectoryError(ruta)
            ino = self._entradas(nodo).get(nombre)
            if ino is None:
                raise FileNotFoundError(ruta)
        return ino

    def _padre(self, ruta):
        *camino, nombre = [""] + [p for p in ruta.split("/") if p]
        if not nombre:
            raise PermissionError(errno.EPERM, "la raíz no se toca", ruta)
        if len(nombre.encode()) > 30:
            raise OSError(errno.ENAMETOOLONG, "nombre demasiado largo", ruta)
        ino = self._buscar("/" + "/".join(camino))
        nodo = self._leer_inodo(ino)
        if nodo["tipo"] != DIRECTORIO:
            raise NotADirectoryError(ruta)
        return ino, nodo, nombre, self._entradas(nodo)

    # --- la interfaz ---
    def crear(self, ruta, tipo=FICHERO):
        with self._transaccion():
            ino_dir, nodo_dir, nombre, entradas = self._padre(ruta)
            if nombre in entradas:
                raise FileExistsError(ruta)
            [ino] = self._reservar(MAPA_INODOS, 1, self.n_inodos)
            self._guardar_inodo(ino, {"tipo": tipo, "enlaces": 1, "tamaño": 0,
                                      "directos": [0] * DIRECTOS, "indirecto": 0})
            entradas[nombre] = ino
            self._guardar_entradas(ino_dir, nodo_dir, entradas)

    def crear_directorio(self, ruta):
        self.crear(ruta, DIRECTORIO)

    def escribir(self, ruta, datos):
        with self._transaccion():
            ino = self._buscar(ruta)
            nodo = self._leer_inodo(ino)
            if nodo["tipo"] == DIRECTORIO:
                raise IsADirectoryError(ruta)
            self._guardar_contenido(ino, nodo, bytes(datos), metadatos=False)

    def leer(self, ruta):
        nodo = self._leer_inodo(self._buscar(ruta))
        if nodo["tipo"] == DIRECTORIO:
            raise IsADirectoryError(ruta)
        return self._contenido(nodo)

    def listar(self, ruta="/"):
        nodo = self._leer_inodo(self._buscar(ruta))
        if nodo["tipo"] != DIRECTORIO:
            raise NotADirectoryError(ruta)
        return sorted(self._entradas(nodo))

    def stat(self, ruta):
        ino = self._buscar(ruta)
        nodo = self._leer_inodo(ino)
        tipo = "directorio" if nodo["tipo"] == DIRECTORIO else "fichero"
        return {"inodo": ino, "tipo": tipo, "tamaño": nodo["tamaño"], "enlaces": nodo["enlaces"]}

    def enlazar(self, existente, nueva):
        with self._transaccion():
            ino = self._buscar(existente)
            if self._leer_inodo(ino)["tipo"] == DIRECTORIO:
                raise PermissionError(errno.EPERM, "no se enlazan directorios", existente)
            ino_dir, nodo_dir, nombre, entradas = self._padre(nueva)
            if nombre in entradas:
                raise FileExistsError(nueva)
            entradas[nombre] = ino
            self._guardar_entradas(ino_dir, nodo_dir, entradas)
            nodo = self._leer_inodo(ino)
            nodo["enlaces"] += 1
            self._guardar_inodo(ino, nodo)

    def borrar(self, ruta):
        with self._transaccion():
            ino_dir, nodo_dir, nombre, entradas = self._padre(ruta)
            if nombre not in entradas:
                raise FileNotFoundError(ruta)
            ino = entradas.pop(nombre)
            nodo = self._leer_inodo(ino)
            if nodo["tipo"] == DIRECTORIO and self._entradas(nodo):
                raise OSError(errno.ENOTEMPTY, "el directorio no está vacío", ruta)
            self._guardar_entradas(ino_dir, nodo_dir, entradas)
            nodo = self._leer_inodo(ino)
            nodo["enlaces"] -= 1
            if nodo["enlaces"] == 0:
                self._liberar(MAPA_BLOQUES, self._ocupados(nodo))
                self._liberar(MAPA_INODOS, [ino])
                nodo = {"tipo": LIBRE, "enlaces": 0, "tamaño": 0,
                        "directos": [0] * DIRECTOS, "indirecto": 0}
            self._guardar_inodo(ino, nodo)


print(comprobar(SistemaFicheros, Disco))  # => todas las pruebas superadas
```

Y el ejemplo del principio, para ver cuánto cuesta cada operación en escrituras:

```python
sf = SistemaFicheros.formatear(Disco(1024))
sf.crear_directorio("/docs")
sf.crear("/docs/nota.txt")
sf.escribir("/docs/nota.txt", b"hola, disco")
sf.enlazar("/docs/nota.txt", "/atajo")
print(sf.listar("/"), sf.leer("/atajo"))  # => ['atajo', 'docs'] b'hola, disco'
print(sf.stat("/atajo"))  # => {'inodo': 3, 'tipo': 'fichero', 'tamaño': 11, 'enlaces': 2}
antes = sf.disco.escrituras
sf.borrar("/docs/nota.txt")
print(sf.disco.escrituras - antes, sf.libres())  # => 6 (124, 970)
print(SistemaFicheros(sf.disco).leer("/atajo"))  # => b'hola, disco'
```

Borrar un nombre ha costado 6 escrituras de bloque, aunque solo cambian dos bloques de metadatos: el mapa de bloques (el directorio `/docs`, ya vacío, suelta su bloque) y el bloque 3 de la tabla de inodos, donde están a la vez el inodo de `/docs` y el del fichero. Los dos van al registro, luego la cabecera, luego los dos a su sitio y la cabecera otra vez. Cada metadato se escribe **dos veces**: es el precio del journal, y la razón de que ext4 por defecto no meta los datos en él.

Detalles que merece la pena mirar:

- **El orden de `_guardar_contenido`**: reservar los nuevos, escribir los datos, liberar los viejos. Si liberaras primero, la reserva podría devolverte los mismos bloques y sobrescribirías datos que el inodo confirmado todavía usa. Es exactamente la garantía de `data=ordered`: los datos llegan al disco **antes** que los metadatos que los apuntan.
- **Las lecturas miran la transacción primero**: sin eso, `crear` reservaría el mismo inodo dos veces dentro de una operación, porque el mapa de bits del disco aún no lo marca. Es lo que hace el kernel con la caché de páginas (capítulo 19): lo que lees es la versión en memoria, aunque no haya llegado al disco.
- **Los errores normales no dejan rastro**: el `finally` de `_transaccion` tira el diccionario, y como ningún metadato ha salido de él, no hay nada que deshacer. Los bloques de datos ya escritos ocupan sitio que el mapa confirmado sigue marcando como libre: se reutilizarán.
- **Simplificaciones honestas**: el sistema no es seguro con varios hilos (habría que poner un cerrojo por operación, capítulo 13), no tiene permisos (capítulo 22) ni fechas, y la búsqueda del primer bit libre es lineal (ext4 empieza a buscar cerca del inodo del directorio para que los bloques de un fichero queden juntos).
</details>
