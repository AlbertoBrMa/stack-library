# Sistemas de ficheros por dentro

Un SSD solo sabe guardar bloques numerados: «escribe estos 4 KiB en el bloque 455.278.592». Tú, en cambio, piensas en `/home/ana/proyecto/main.py`, con un dueño, unos permisos y una fecha. Lo que convierte lo uno en lo otro es el **sistema de ficheros**: una estructura de datos guardada en el propio disco que reparte los bloques entre ficheros, recuerda los nombres y sobrevive a un corte de luz sin quedar corrupta.

Verás qué guarda (inodos, directorios, bloques), qué son de verdad los enlaces, por qué un fichero borrado puede seguir llenando el disco, cómo están hechos ext4, btrfs y tmpfs, cómo los une el kernel (el VFS) y dos fallos que parecen absurdos: «No queda espacio» con el disco medio vacío y un nombre de fichero que Python no sabe imprimir.

## Inodos: el fichero sin su nombre

En el capítulo 17 apareció el **inodo** como tercer nivel detrás de un descriptor. Es la pieza central: una estructura de tamaño fijo (256 bytes por defecto en ext4) que describe **un fichero**, con todo menos su nombre:

- Tipo (fichero normal, directorio, enlace simbólico, dispositivo, tubería con nombre, socket) y permisos.
- Dueño y grupo (capítulo 22).
- Tamaño y número de bloques ocupados.
- Fechas: último acceso (`atime`), última modificación del contenido (`mtime`), último cambio del inodo (`ctime`) y, en ext4 y btrfs, creación.
- **Número de enlaces**: cuántos nombres apuntan a él.
- **Dónde están los datos** en el disco.

Cada inodo tiene un **número** único dentro de su sistema de ficheros. `stat` enseña el inodo de un fichero del repositorio de este libro, en el ext4 de `/home`:

```bash
stat books/os/book.json
```

```text
  Fichero: books/os/book.json
  Tamaño: 1401      	Bloques: 8          Bloque E/S: 4096   fichero regular
Device: 259,4	Inode: 112751354   Links: 1
Acceso: (0644/-rw-r--r--)  Uid: ( 1000/ bertobm)   Gid: ( 1000/ bertobm)
      Acceso: 2026-12-01 23:43:36.475324853 +0100
Modificación: 2026-12-01 23:43:36.476064887 +0100
      Cambio: 2026-12-01 23:43:36.476109537 +0100
    Creación: 2026-12-01 23:43:36.475324853 +0100
```

1.401 bytes ocupan 8 «bloques» de 512 bytes (la unidad de `st_blocks`): un bloque real de 4 KiB. Desde Python:

```python
import errno
import os
import stat
import tempfile

base = tempfile.mkdtemp()
ruta = os.path.join(base, "informe.txt")
with open(ruta, "w") as f:
    f.write("ventas: 42\n")
os.chmod(ruta, 0o640)

info = os.stat(ruta)
print(info.st_size, info.st_nlink)  # => 11 1
print(stat.filemode(info.st_mode))  # => -rw-r-----
print(info.st_ino > 0)  # => True
```

Fíjate en lo que **no** está: el nombre `informe.txt`. El inodo no sabe cómo se llama.

## Directorios: tablas de nombre a inodo

El nombre vive en el **directorio**, que es un fichero más (con su inodo) cuyo contenido es una tabla de entradas «nombre → número de inodo». Abrir `/home/ana/main.py` es recorrer esas tablas: el inodo raíz (el 2 en ext4), buscar `home` en su tabla, ir a ese inodo, buscar `ana`, y así hasta llegar al inodo del fichero. El kernel guarda en memoria los resultados de esa búsqueda (la *dentry cache*), porque si no cada `open` leería media docena de directorios.

`os.scandir` lee la tabla tal cual, y cada entrada trae el número de inodo sin necesidad de un `stat`:

```python
with os.scandir(base) as entradas:
    for e in entradas:
        print(e.name, e.inode() == info.st_ino)  # => informe.txt True
```

ext4 indexa los directorios grandes con un *hash* (*htree*), así que buscar un nombre entre un millón es rápido; **listarlos** sigue siendo lento. Por eso Git y la caché de `pip` reparten sus ficheros en subdirectorios por prefijo (`ab/cdef…`).

Este modelo explica los permisos de un directorio (capítulo 22): `r` es listar la tabla, `w` es cambiarla (crear, borrar o renombrar entradas) y `x` es atravesarlo.

## Enlaces duros y simbólicos

Si el nombre es solo una entrada de directorio, nada impide que **dos entradas apunten al mismo inodo**. Eso es un **enlace duro** (`ln`, `os.link`): no es una copia ni un acceso directo, es el mismo fichero con dos nombres, a igual título los dos. El inodo cuenta cuántos tiene:

```python
enlace = os.path.join(base, "copia-dura.txt")
os.link(ruta, enlace)
print(os.stat(enlace).st_ino == info.st_ino, os.stat(ruta).st_nlink)  # => True 2

with open(enlace, "a") as f:            # escribes por un nombre…
    f.write("gastos: 7\n")
with open(ruta) as f:                   # …y lo lees por el otro
    print(f.read().splitlines())  # => ['ventas: 42', 'gastos: 7']
```

Y esto explica por qué en Unix **no existe la llamada «borrar fichero»**: existe `unlink`, que quita **un nombre** y resta uno al contador. El fichero desaparece solo cuando el contador llega a 0:

```python
os.unlink(ruta)
print(os.path.exists(ruta), os.stat(enlace).st_nlink)  # => False 1
```

Los enlaces duros solo funcionan **dentro de un mismo sistema de ficheros** (el número de inodo solo tiene sentido en el suyo) y no se permiten a directorios (crearían ciclos).

Un **enlace simbólico** (`ln -s`, `os.symlink`) es otra cosa: un inodo propio, de tipo «enlace», cuyo contenido es **una ruta** en texto. Al abrirlo, el kernel lee la ruta y sigue buscando desde ahí. Puede apuntar a otro sistema de ficheros, a un directorio o a nada:

```python
atajo = os.path.join(base, "atajo.txt")
os.symlink("copia-dura.txt", atajo)     # ruta relativa al directorio del enlace
print(os.readlink(atajo))  # => copia-dura.txt
print(os.lstat(atajo).st_size)  # => 14
print(os.path.exists(atajo))  # => True

os.rename(enlace, os.path.join(base, "otro.txt"))
print(os.path.exists(atajo), os.path.islink(atajo))  # => False True
```

Su tamaño es la longitud de la ruta que guarda (14 bytes). Al renombrar el destino, queda **colgando**. `os.stat` sigue los enlaces y `os.lstat` no (igual que `stat`/`lstat` en C).

## Borrado pero abierto: el disco que no se libera

El inodo tiene un segundo contador, que no se guarda en el disco: **cuántos ficheros abiertos lo usan** (el nivel 2 del capítulo 17). El kernel libera los bloques solo cuando **los dos** llegan a 0: sin nombres y sin nadie que lo tenga abierto. Mientras tanto, el fichero sigue vivo, sin nombre:

```python
temporal = os.path.join(base, "temporal.bin")
f = open(temporal, "w+b")
f.write(b"x" * 100_000)
f.flush()
os.unlink(temporal)

print(os.path.exists(temporal), os.fstat(f.fileno()).st_nlink)  # => False 0
f.seek(0)
print(len(f.read()))  # => 100000
print(os.readlink(f"/proc/self/fd/{f.fileno()}").endswith("(deleted)"))  # => True
f.close()                               # ahora sí se liberan los bloques
```

Es útil (los ficheros temporales que se abren y se borran enseguida desaparecen solos aunque el proceso muera), pero también el origen de un clásico de producción: **borras un log de 500 MB para liberar espacio y `df` no se mueve**, porque el servicio lo sigue teniendo abierto y escribiendo. En mi máquina, con un proceso de Python que tiene abierto un fichero que acabo de borrar:

```bash
df -B1M --output=used /home      # antes y después del rm: no cambia
lsof -a -p 639706 +L1             # ficheros abiertos con menos de 1 enlace
```

```text
31635
COMMAND    PID    USER FD   TYPE DEVICE  SIZE/OFF NLINK      NODE NAME
python3 639706 bertobm 3r   REG  259,4 524288000     0 111046550 /home/bertobm/cap18tmp/app.log (deleted)
```

`NLINK 0` y `(deleted)`: ahí están los 500 MB (también se ven con `ls -l /proc/<pid>/fd`). Hay dos salidas: reiniciar el proceso (o mandarle la señal con la que reabre sus logs, como el `SIGUSR1` de nginx), o vaciar el fichero a través del descriptor, que sigue accesible en `/proc`:

```bash
: > /proc/639706/fd/3    # trunca el fichero a 0 bytes
```

`df` bajó de 31.635 a 31.135 MiB. Moraleja: rota los logs con `copytruncate` o con una señal al servicio, no con `rm`.

## Bloques, *extents* y agujeros

¿Dónde están los datos? Los Unix clásicos guardaban en el inodo una lista de números de bloque (directos y, para ficheros grandes, punteros a bloques de punteros: lo harás en el capítulo 21). Para 1 GiB, 262.144 números.

ext4 usa **extents**: «desde el bloque lógico 0, 76.800 bloques seguidos a partir del bloque físico 455.278.592». Un extent cubre hasta 32.768 bloques (128 MiB con bloques de 4 KiB), el inodo guarda hasta cuatro, y si hacen falta más forman un árbol. `filefrag` los enseña (usa la llamada `FIEMAP`, sin privilegios); un fichero de 300 MiB recién escrito:

```bash
filefrag -v datos.bin
```

```text
Filesystem type is: ef53
File size of datos.bin is 314572800 (76800 blocks of 4096 bytes)
 ext:     logical_offset:        physical_offset: length:   expected: flags:
   0:        0..   76799:  455278592.. 455355391:  76800:             last,eof
datos.bin: 1 extent found
```

`filefrag` junta los extents contiguos en el disco: aquí son dos de 128 MiB y uno más corto, pero seguidos. No es casualidad: ext4 retrasa la asignación de bloques hasta escribir los datos (*delayed allocation*), cuando ya sabe cuánto ocupa el fichero.

Un rango de bloques lógicos **sin extent** es un **agujero**: se lee como ceros y no ocupa disco. Aparece cuando escribes más allá del final (`lseek` del capítulo 17):

```python
imagen = os.path.join(base, "disco.img")
fd = os.open(imagen, os.O_RDWR | os.O_CREAT, 0o644)
os.pwrite(fd, b"inicio", 0)
os.pwrite(fd, b"final", 100 * 1024 * 1024)        # 100 MiB más allá
info = os.fstat(fd)
print(info.st_size)  # => 104857605
print(info.st_blocks * 512 < 1024 * 1024)  # => True
print(os.pread(fd, 4, 50 * 1024 * 1024))  # => b'\x00\x00\x00\x00'
print(os.lseek(fd, 0, os.SEEK_HOLE) < 1024 * 1024)  # => True
os.close(fd)
```

`SEEK_HOLE` y `SEEK_DATA` (Linux desde la 3.1, y también en otros Unix) permiten a `cp` y `tar` saltarse los agujeros. Así ocupan poco las imágenes de disco de las máquinas virtuales:

```text
$ ls -lhs hueco.img
4,0K -rw-r--r-- 1 bertobm bertobm 1,1G dic  1 23:54 hueco.img
```

1,1 GB de tamaño, 4 KiB en el disco. Ojo al copiar ficheros así con herramientas que no conocen los agujeros: los rellenan de ceros de verdad.

## ext4: grupos de bloques y el *journal*

ext4 es el sistema de ficheros por defecto de la mayoría de distribuciones (Debian, Ubuntu) y el de mi `/home`. Su diseño viene de ext2 (1993), con el *journal* de ext3 y los extents de ext4:

- El disco se divide en **grupos de bloques** (32.768 bloques, 128 MiB, con bloques de 4 KiB). Cada grupo tiene su **mapa de bits** de bloques libres, su mapa de bits de inodos libres y su trozo de la **tabla de inodos**. Así, el inodo de un fichero y sus datos pueden quedar cerca.
- El **número de inodos se fija al crear el sistema de ficheros** (por defecto, uno por cada 16 KiB de disco). Mi `/home` tiene 122 millones: sobran. Pero ese número fijo tiene consecuencias, como verás.

El **journal** (diario) resuelve la consistencia. Crear un fichero toca varios bloques (mapas de bits, tabla de inodos, directorio, datos); si se va la luz a mitad, queda un inodo usado sin nombre o un bloque asignado a dos ficheros. Antes, la solución era recorrer el disco entero al arrancar (`fsck`), durante horas.

Con journal, ext4 escribe primero los **metadatos** que va a cambiar en un *log* circular aparte, más un registro de «transacción completa», y solo después en su sitio. Al montar tras un corte, reproduce las transacciones completas y descarta las incompletas: coherente en segundos. Es la misma idea que el WAL de una base de datos (*Bases de datos* 4) y el journal que escribirás en el capítulo 21.

¿Y los datos de los ficheros? Depende del **modo**, que se elige al montar:

| Modo | Qué va al journal | Qué puede pasar tras un corte |
|---|---|---|
| `data=journal` | Metadatos **y datos** | Nada incoherente, pero todo se escribe dos veces |
| `data=ordered` (por defecto) | Solo metadatos, pero los datos se escriben **antes** de confirmar los metadatos que los apuntan | Un fichero puede tener datos viejos o nuevos, pero no basura |
| `data=writeback` | Solo metadatos, sin orden | Un fichero puede contener basura de otro fichero borrado |

El mío, en `/proc/fs/ext4/<dispositivo>/options` (recortado):

```text
data=ordered
commit=5
delalloc
journal_checksum
barrier
auto_da_alloc
```

`commit=5` confirma una transacción del journal cada 5 segundos como mucho. Lo que el journal **no** garantiza es que tus datos estén en el disco cuando `write` vuelve, ni que sobrevivan los últimos segundos: eso es el capítulo 19.

## btrfs y tmpfs: otras formas de resolverlo

**btrfs**, el sistema de mi `/` (por defecto en Fedora y openSUSE), resuelve la consistencia de otra forma: **copia al escribir** (*copy-on-write*, CoW). Nunca sobrescribe un bloque: escribe la versión nueva en otro sitio, luego el nodo del árbol que lo apunta, y así hasta la raíz; el último paso es que el superbloque apunte a la raíz nueva. Hasta entonces, el disco tiene el árbol viejo, completo y coherente. Es la idea de la FTL del SSD (capítulo 21 de *Cómo funciona un ordenador*) llevada al sistema de ficheros.

De la copia al escribir salen gratis tres cosas:

- **Instantáneas** (*snapshots*): una instantánea es otra raíz que apunta al mismo árbol. No copia nada hasta que algo cambia. Las distribuciones las usan para volver atrás tras una actualización rota.
- **Copias instantáneas de ficheros** (*reflinks*): `cp --reflink` crea un fichero nuevo que comparte los bloques del original. En `/var/tmp` (btrfs en mi máquina), con un fichero de 64 MiB:

  ```text
  $ cp --reflink=always grande.bin copia.bin
  $ btrfs filesystem du -s grande.bin copia.bin
       Total   Exclusive  Set shared  Filename
    64.00MiB       0.00B    64.00MiB  grande.bin
    64.00MiB       0.00B    64.00MiB  copia.bin
  ```

  128 MiB de ficheros, 64 MiB en el disco, todos compartidos.
- **Sumas de comprobación** (*checksums*, crc32c por defecto) de datos y metadatos: btrfs detecta si el disco le devuelve bits cambiados, algo que ext4 solo hace con los metadatos.

El precio: un fichero que se reescribe mucho por dentro (una base de datos, una imagen de máquina virtual) se fragmenta, porque cada escritura va a un sitio nuevo. Por eso se suele desactivar la copia al escribir en esos directorios (`chattr +C`).

**tmpfs**, el de mi `/tmp`, no tiene disco: sus ficheros viven en la caché de páginas (capítulo 19) y, si falta memoria, en el swap. Tras un reinicio no queda nada. Ojo al medir: un benchmark de E/S en `/tmp` no mide el disco.

Hay diferencias de detalle: un directorio con dos subdirectorios tiene 4 enlaces en ext4 y tmpfs (`.`, su entrada en el padre y el `..` de cada hijo), pero 1 en btrfs. No escribas código que dependa de eso.

## El VFS: un mismo `open` para todos

¿Cómo hace el mismo `open` para funcionar en ext4, btrfs, tmpfs, `/proc` o una memoria USB en FAT? Con una capa de abstracción en el kernel, el **VFS** (*Virtual File System*). Define los objetos comunes (el *superblock* de cada sistema montado, el inodo, la *dentry* y el fichero abierto del capítulo 17) y, para cada uno, una tabla de punteros a funciones que cada sistema de ficheros rellena con las suyas: `.read_iter`, `.write_iter`, `.lookup`, `.create`… Es polimorfismo hecho a mano en C.

Los tipos que conoce este kernel están en `/proc/filesystems` (33 en mi máquina; recortado). Los marcados `nodev` no necesitan un dispositivo de bloques:

```text
nodev	sysfs
nodev	tmpfs
nodev	proc
nodev	cgroup2
nodev	overlay
	ext4
	btrfs
	vfat
	fuseblk
```

`overlay` es el de las capas de Docker (capítulo 23); `fuseblk`, un sistema de ficheros en espacio de usuario (FUSE).

### Montajes

Unix tiene **un solo árbol de directorios**, sin letras de unidad. Cada sistema de ficheros se **monta** en un directorio del árbol, que pasa a mostrar su contenido. `findmnt` dibuja el árbol de montajes (recortado):

```bash
findmnt -t ext4,btrfs,tmpfs -o TARGET,SOURCE,FSTYPE
```

```text
TARGET              SOURCE                  FSTYPE
/                   /dev/nvme0n1p2[/@]      btrfs
├─/dev/shm          tmpfs                   tmpfs
├─/run              tmpfs                   tmpfs
├─/tmp              tmpfs                   tmpfs
├─/var/cache        /dev/nvme0n1p2[/@cache] btrfs
├─/var/log          /dev/nvme0n1p2[/@log]   btrfs
└─/home             /dev/nvme1n1p1          ext4
```

`[/@cache]` son **subvolúmenes** de btrfs, árboles que se montan por separado (así una instantánea de `/` no incluye los logs). Montar necesita privilegios, salvo en un *namespace* propio (capítulo 23). Y `rename` entre montajes falla con `EXDEV`, porque solo cambia entradas de directorio dentro de un sistema de ficheros: `shutil.move` copia y borra en ese caso, y deja de ser atómico.

## Inodos agotados y nombres de fichero

Con este modelo se entienden dos fallos que desconciertan.

**«No queda espacio en el dispositivo» con el disco medio vacío.** En ext4, los inodos son finitos y se fijan al crear el sistema de ficheros. Un programa que crea millones de ficheros diminutos (una caché, sesiones de PHP, colas de correo) puede agotarlos antes que los bloques, y la llamada falla con el mismo `ENOSPC` que un disco lleno. Lo reproduzco sin privilegios con un tmpfs de 1.000 inodos dentro de un *namespace* de usuario (`unshare -rm`, capítulo 23):

```bash
unshare -rm sh -c 'mount -t tmpfs -o size=100M,nr_inodes=1000 none /mnt && cd /mnt &&
  i=0; while touch f$i 2>/dev/null; do i=$((i+1)); done; echo creados: $i;
  touch otro; df -h /mnt | tail -1; df -i /mnt | tail -1'
```

```text
creados: 999
touch: no se puede efectuar `touch' sobre 'otro': No queda espacio en el dispositivo
none             100M      0  100M   0% /mnt
none              1000    1000       0  100% /mnt
```

0 % de espacio usado y 100 % de inodos: `df -h` engaña y `df -i` lo explica (el directorio raíz se lleva el inodo que falta). En btrfs no pasa, porque crea inodos según los necesita: por eso su `df -i` enseña 0.

**Nombres que no son texto.** Para el kernel de Linux, un nombre de fichero es una secuencia de **bytes** cualquiera salvo `/` y el byte 0, de hasta 255 bytes (`NAME_MAX`). No hay codificación: que sea UTF-8 es un convenio. Un fichero creado por un programa antiguo en Latin-1 tiene bytes que no son UTF-8 válido, y Python los representa con «sustitutos» (*surrogateescape*) para no perderlos:

```python
open(os.path.join(os.fsencode(base), b"caf\xe9.txt"), "w").close()   # «café» en Latin-1
print([n for n in os.listdir(base) if n.startswith("caf")])  # => ['caf\udce9.txt']
print(b"caf\xe9.txt" in os.listdir(os.fsencode(base)))  # => True

try:
    open(os.path.join(base, "ñ" * 128), "w")        # 128 caracteres, 256 bytes
except OSError as e:
    print(e.errno == errno.ENAMETOOLONG)  # => True
```

El primer nombre no se puede imprimir tal cual (`print` lanzaría `UnicodeEncodeError`), y el segundo falla porque el límite es en bytes (capítulo 4 de *Cómo funciona un ordenador*): si tu API recibe nombres de fichero, valida la longitud en bytes. NTFS y APFS, en cambio, guardan nombres Unicode y por defecto no distinguen mayúsculas: `Foto.jpg` y `foto.jpg` son el mismo fichero en Windows y macOS, y dos en Linux.

```python
import shutil

shutil.rmtree(base)
```

## Resumen

- El **inodo** describe un fichero (tipo, permisos, dueño, tamaño, fechas, enlaces, dónde están los datos) **sin su nombre**. Los nombres están en los **directorios**, tablas de nombre → número de inodo.
- Un **enlace duro** es otro nombre para el mismo inodo; un **enlace simbólico** es un inodo que guarda una ruta y puede quedar colgando.
- Borrar es **`unlink`**: quita un nombre. Los bloques se liberan cuando no quedan nombres **ni** descriptores abiertos; un log borrado y abierto sigue ocupando disco (`lsof +L1`).
- ext4 localiza los datos con **extents** y deja **agujeros** sin bloques; agrupa el disco en grupos de bloques y fija el número de inodos al crearlo.
- El **journal** de ext4 escribe los metadatos primero en un log para recuperarse de un corte en segundos; `data=ordered` (por defecto) escribe además los datos antes que los metadatos que los apuntan.
- **btrfs** no sobrescribe nunca (copia al escribir): instantáneas, *reflinks* y *checksums*. **tmpfs** vive en memoria.
- El **VFS** da la misma interfaz a todos los sistemas de ficheros; cada uno se **monta** en un punto del único árbol. `rename` no cruza montajes.
- Un nombre de fichero son **bytes** (hasta 255, sin `/` ni el 0). `ENOSPC` puede ser falta de inodos (`df -i`).

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Haces <code>ln datos.csv respaldo.csv</code> como «copia de seguridad» antes de un script que modifica <code>datos.csv</code> en su sitio. ¿Te sirve? ¿Y si el script escribe un fichero nuevo y lo renombra sobre <code>datos.csv</code>?</summary>

En el primer caso, **no**: un enlace duro no es una copia, es otro nombre del mismo inodo. Cuando el script modifica `datos.csv` en su sitio, cambia el único contenido que hay, y `respaldo.csv` enseña los cambios.

En el segundo, **sí**, por accidente: `rename` hace que `datos.csv` apunte a un inodo **nuevo**, y el viejo sigue intacto con el nombre `respaldo.csv`. Que funcione depende de cómo escribe el script; para una copia de verdad, `cp` (o `cp --reflink` en btrfs, instantánea).
</details>

<details class="ej" markdown="1">
<summary>2. Escribe <code>ficheros_borrados_abiertos()</code>, que recorra <code>/proc/self/fd</code> y devuelva los descriptores del propio proceso que apuntan a ficheros borrados, con su tamaño. Pruébala con un fichero temporal.</summary>

Cada entrada de `/proc/self/fd` es un enlace cuyo destino acaba en ` (deleted)` si el fichero no tiene nombre; el tamaño sale de `os.fstat`. El `try` cubre descriptores que se cierran mientras recorres (el del propio `listdir`).

```python
import os, tempfile

def ficheros_borrados_abiertos():
    resultado = []
    for nombre in os.listdir("/proc/self/fd"):
        try:
            destino = os.readlink(f"/proc/self/fd/{nombre}")
            if destino.endswith(" (deleted)"):
                resultado.append((int(nombre), os.fstat(int(nombre)).st_size))
        except OSError:
            continue
    return resultado

with tempfile.TemporaryFile() as t:          # se crea ya sin nombre
    t.write(b"a" * 5000)
    t.flush()
    print([tam for fd, tam in ficheros_borrados_abiertos() if fd == t.fileno()])  # => [5000]
```

`tempfile.TemporaryFile` en Linux usa `O_TMPFILE`: el fichero nace sin nombre, así que no hay ni un instante en el que otro proceso pueda verlo.
</details>

<details class="ej" markdown="1">
<summary>3. Un servidor de subida de ficheros empieza a fallar con <code>OSError: [Errno 28] No space left on device</code>, pero <code>df -h</code> dice que el disco está al 40 %. Da tres causas posibles y cómo comprobar cada una.</summary>

1. **Inodos agotados**: muchos ficheros pequeños (miniaturas, sesiones). `df -i` al 100 %. Se limpia o se agrupa; más inodos exige recrear el sistema de ficheros.
2. **Otro sistema de ficheros**: las subidas grandes pasan primero por un temporal (Starlette las vuelca a `/tmp`), que puede ser un tmpfs pequeño o el *overlay* de un contenedor. `findmnt -T /tmp` y `df -h` de **ese** punto.
3. **Espacio ocupado por ficheros borrados y abiertos**, si el error es intermitente y `du` no cuadra con `df`: `lsof +L1` los lista. En btrfs hay una cuarta: los metadatos pueden llenarse antes que los datos (`btrfs filesystem df` lo enseña por separado).

`ENOSPC` dice «no puedo reservar lo que necesito»: bloques, inodos, cuota o metadatos.
</details>
