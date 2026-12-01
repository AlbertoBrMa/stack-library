# La caché de páginas y la durabilidad

En el capítulo 21 de *Cómo funciona un ordenador* mediste que `write` tarda 2 µs y `write + fsync`, casi 5 ms. Esa diferencia de dos mil veces es una decisión de diseño del kernel: `write` no escribe en el disco, sino en la **caché de páginas**, y el disco se entera más tarde. Es lo que hace rápido a tu sistema y, a la vez, lo que hace que un fichero «guardado» pueda desaparecer en un corte de luz.

Verás cómo funciona esa caché, cuándo baja al disco lo que escribes, qué garantizan `fsync`, `fdatasync`, `O_SYNC` y `O_DIRECT`, cómo se guarda un fichero para que nunca quede a medias y qué pasó cuando PostgreSQL descubrió que llevaba años interpretando mal un `fsync` fallido.

## Por qué `write` vuelve antes de llegar al disco

El SSD tarda decenas de microsegundos en leer y milisegundos en confirmar una escritura duradera; la RAM, nanosegundos. Si todo fuera al disco, todo iría a su ritmo.

La solución del kernel es la **caché de páginas** (*page cache*): una caché, en la RAM libre, de las páginas de 4 KiB de los ficheros. Cada fichero abierto tiene su árbol de páginas en memoria, indexado por la posición dentro del fichero, y todo pasa por ahí:

- `read` busca la página en la caché; si no está (un fallo, como en el capítulo 9), la pide al disco, la guarda y copia de ella a tu búfer.
- `write` copia tus bytes a la página de la caché, la marca como **sucia** (*dirty*) y vuelve. El disco no se ha enterado.
- `mmap` de un fichero (capítulo 9) **proyecta esas mismas páginas** en tu espacio de direcciones.

Que haya una sola copia en memoria tiene una consecuencia que se puede comprobar: lo que escribes por una proyección lo ve inmediatamente un `read`, sin pasar por el disco. Y `mincore` dice qué páginas de una proyección están en la RAM:

```c
#define _GNU_SOURCE
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <unistd.h>

int main(void) {
    char ruta[] = "/tmp/cap19-XXXXXX";
    int fd = mkstemp(ruta);
    size_t tam = 256 * 4096;                          // 1 MiB: 256 páginas
    char *buf = malloc(tam);
    memset(buf, 'a', tam);
    if (write(fd, buf, tam) != (ssize_t)tam) return 1;    // a la caché de páginas
    char *mapa = mmap(NULL, tam, PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
    unsigned char vec[256];
    mincore(mapa, tam, vec);                          // ¿qué páginas están en RAM?
    int residentes = 0;
    for (int i = 0; i < 256; i++) residentes += vec[i] & 1;
    printf("en la caché: %d de 256 páginas\n", residentes);  // => en la caché: 256 de 256 páginas
    memcpy(mapa, "HOLA", 4);                          // escribo por la proyección…
    char leido[5] = {0};
    if (pread(fd, leido, 4, 0) != 4) return 1;        // …y lo leo con pread
    printf("pread ve: %s\n", leido);  // => pread ve: HOLA
    munmap(mapa, tam);
    close(fd);
    unlink(ruta);
    free(buf);
    return 0;
}
```

Todo el fichero está en RAM nada más escribirlo, y la proyección y `pread` ven los mismos bytes. Es la memoria «usada» que no lo es del capítulo 11 (`buff/cache` en `free -h`), y la razón de que en un servidor la memoria «libre» tienda a cero sin que pase nada. Las bases de datos que usan la E/S normal, como PostgreSQL, se apoyan en ella como una segunda caché por debajo de la suya (*Bases de datos* 3).

## Páginas sucias y escritura diferida

Una página sucia tiene que acabar en el disco. ¿Cuándo? Unos hilos del kernel (los *flushers*, que aparecen en `ps` como `kworker/u…:…-flush-…` mientras trabajan) las escriben en segundo plano según unos ajustes de `/proc/sys/vm/`. Los de mi máquina:

| Ajuste | Valor | Significado |
|---|---|---|
| `dirty_writeback_centisecs` | 500 | Los *flushers* se despiertan cada 5 s |
| `dirty_expire_centisecs` | 3000 | Una página sucia de más de 30 s se escribe en la siguiente pasada |
| `dirty_background_ratio` | 3 | Con más de un 3 % de la memoria disponible sucia, empiezan a escribir ya |
| `dirty_ratio` | 10 | Con más de un 10 %, **el proceso que escribe** se frena y escribe él |

Los porcentajes son de CachyOS (`/usr/lib/sysctl.d/70-cachyos-settings.conf`); los del kernel son 10 y 20. Con 30 GiB, un 20 % son 6 GiB todavía fuera del disco: bajarlo acorta las pausas de escritura y lo que se pierde en un corte.

El último explica por qué un programa que escribe mucho va rapidísimo los primeros gigas y de repente se frena al ritmo del disco. Las páginas sucias se ven en `/proc/meminfo`. Con un script que escribe 1 GiB en el ext4 de `/home`, mira la línea `Dirty` y luego hace `fsync` (en un bloque ```` ```py ````, porque depende del sistema de ficheros):

```py
import os, sys, time

def sucias_mib():
    with open("/proc/meminfo") as f:
        for linea in f:
            if linea.startswith("Dirty:"):
                return int(linea.split()[1]) // 1024

ruta = os.path.join(sys.argv[1], "grande.bin")
bloque = os.urandom(1 << 20)
print(f"antes:            Dirty = {sucias_mib()} MiB")
fd = os.open(ruta, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)
t0 = time.perf_counter()
for _ in range(1024):                       # 1 GiB
    os.write(fd, bloque)
t1 = time.perf_counter()
print(f"tras 1 GiB de write ({t1 - t0:.2f} s): Dirty = {sucias_mib()} MiB")
os.fsync(fd)
print(f"tras fsync ({time.perf_counter() - t1:.2f} s):     Dirty = {sucias_mib()} MiB")
os.close(fd)
```

```text
antes:            Dirty = 9 MiB
tras 1 GiB de write (0.13 s): Dirty = 953 MiB
tras fsync (0.35 s):     Dirty = 9 MiB
```

1 GiB «escrito» en 0,13 s, más rápido de lo que da el SSD: estaba sucio en la RAM, y el `fsync` tardó casi el triple en bajarlo. En `/tmp` (tmpfs), `Dirty` no se mueve: sus páginas no tienen un disco al que volver, así que nunca están «sucias» (cuentan como `Shmem`).

## Leer en frío y en caliente

La caché también hace que **la segunda lectura** de un fichero sea mucho más rápida que la primera. Medirlo tiene la trampa de que el fichero suele estar ya en la caché. Sin privilegios no puedes vaciar la caché entera (`echo 3 > /proc/sys/vm/drop_caches` es de root), pero sí decirle al kernel que **un fichero** ya no te interesa con `posix_fadvise(POSIX_FADV_DONTNEED)`, que descarta sus páginas limpias. Continuando el script anterior:

```py
def leer_todo():
    t0 = time.perf_counter()
    fd = os.open(ruta, os.O_RDONLY)
    while os.read(fd, 1 << 20):
        pass
    os.close(fd)
    return time.perf_counter() - t0

fd = os.open(ruta, os.O_RDONLY)
os.posix_fadvise(fd, 0, 0, os.POSIX_FADV_DONTNEED)   # «ya no lo necesito en caché»
os.close(fd)
print(f"lectura en frío:     {leer_todo():.3f} s")
print(f"lectura en caliente: {leer_todo():.3f} s")
```

En `/home` (ext4):

```text
lectura en frío:     0.267 s
lectura en caliente: 0.033 s
```

Y en `/tmp` (tmpfs):

```text
lectura en frío:     0.095 s
lectura en caliente: 0.094 s
```

En ext4, 4 GB/s desde el SSD frente a 30 GB/s desde la caché: ocho veces más. En tmpfs, `DONTNEED` no hace nada, porque la caché **es** el fichero. Por eso un benchmark de E/S hay que hacerlo en el sistema de ficheros de verdad y declarando si la caché estaba fría o caliente. `posix_fadvise` sirve también para lo contrario: `POSIX_FADV_SEQUENTIAL` pide más lectura anticipada (*readahead*) y `POSIX_FADV_WILLNEED` carga el fichero por adelantado.

Recuerda el capítulo 11: en un contenedor, esta caché **cuenta en su `memory.current`**, y las páginas sucias no se descartan sin escribirlas.

## `fsync` y `fdatasync`: qué garantizan

Si `write` deja los datos en la RAM, ¿cómo sabe una base de datos que un `COMMIT` sobrevivirá a un corte de luz? Pidiéndolo:

- **`fsync(fd)`**: no vuelve hasta que los datos **y los metadatos** del fichero (tamaño, fechas, dónde están los bloques) estén en almacenamiento persistente, incluida la orden al disco de vaciar su propia caché de escritura (capítulo 21 de *Cómo funciona un ordenador*).
- **`fdatasync(fd)`**: lo mismo, pero solo con los metadatos **necesarios para leer los datos** (el tamaño, sí; la fecha de modificación, no).

POSIX lo define de forma algo vaga; la página `fsync(2)` de Linux promete lo de arriba. Una cosa que **no** hace: asegurar la **entrada de directorio**. Si acabas de crear el fichero, `fsync` del fichero no garantiza que su nombre sobreviva; para eso hay que hacer `fsync` del directorio, como verás en el patrón de escritura atómica.

El coste lo marca el disco. Con un script que escribe 500 líneas de 100 bytes al final de un fichero con `O_APPEND`, una a una, y la mediana de cada escritura, en mis tres sistemas de ficheros (en esta salida y las dos siguientes he cambiado las rutas por el nombre del sistema de ficheros):

```text
/home (ext4)
  write              mediana      0.8 µs
  write + fdatasync  mediana   4798.0 µs
  write + fsync      mediana   4797.2 µs
/var/tmp (btrfs)
  write              mediana      1.9 µs
  write + fdatasync  mediana   4878.8 µs
  write + fsync      mediana   4886.5 µs
/tmp (tmpfs)
  write              mediana      0.8 µs
  write + fdatasync  mediana      1.0 µs
  write + fsync      mediana      1.0 µs
```

Unos 5 ms por `fsync` en el SSD, igual en ext4 que en btrfs, y nada en tmpfs, donde no hay disco al que esperar (ni durabilidad). Aquí `fdatasync` no gana nada: cada línea **cambia el tamaño** del fichero, y eso es metadato necesario. Pero si el fichero ya tiene su tamaño final y sobrescribes páginas dentro de él (lo que hace una base de datos con sus ficheros de datos, o PostgreSQL con los segmentos de WAL, que crea de 16 MiB por adelantado):

```text
/home (ext4)
  pwrite + fdatasync mediana   1173.3 µs
  pwrite + fsync     mediana   4797.7 µs
/var/tmp (btrfs)
  pwrite + fdatasync mediana   5022.7 µs
  pwrite + fsync     mediana   5105.1 µs
```

En ext4, `fdatasync` se ahorra la transacción del journal (solo cambiaría la fecha) y baja a 1,2 ms. En btrfs no: con la copia al escribir, cada sobrescritura va a bloques nuevos y eso sí es metadato. Una optimización que depende del sistema de ficheros: mídela en el tuyo.

Con 5 ms por `fsync`, un servicio que confirme cada operación por separado no pasa de 200 por segundo. La solución de las bases de datos es el ***group commit***: juntar en un solo `fsync` las transacciones que llegan en esos milisegundos (*Bases de datos* 4).

## `O_SYNC`, `O_DIRECT` y `sync_file_range`

- **`O_SYNC`** y **`O_DSYNC`** al abrir: cada `write` se comporta como `write` + `fsync` (o + `fdatasync`). Cómodo para un log que debe ser duradero línea a línea, pero no permite agrupar.
- **`O_DIRECT`**: pide **saltarse la caché de páginas**; el DMA va directo de tu búfer al disco. Lo usan las bases de datos que tienen su propia caché y no quieren los datos dos veces en RAM. Exige búferes, posiciones y tamaños alineados (normalmente a 512 bytes o 4 KiB) y **no implica durabilidad**: sigue haciendo falta `fsync` para los metadatos y la caché del disco. El comportamiento varía mucho entre sistemas de ficheros. Escribiendo 100 bytes sin alinear:

  ```text
  /home (ext4)      100 bytes: Invalid argument
  /var/tmp (btrfs)  100 bytes: bien
  /tmp (tmpfs)      100 bytes: bien
  ```

  ext4 lo rechaza con `EINVAL`; btrfs y tmpfs (que acepta `O_DIRECT` desde Linux 6.6, como un «no hacer nada») lo aceptan. Un programa con `O_DIRECT` probado solo en uno de ellos puede romperse en otro.
- **`sync_file_range`**: específica de Linux, empieza a escribir un rango sucio sin esperar. Útil para repartir la escritura en el tiempo, pero la página `sync_file_range(2)` avisa de que **no** es durabilidad (ni metadatos ni caché del disco).

## El patrón de escritura atómica

Tu programa guarda su configuración, un índice o el estado de un trabajo. Si se va la luz mientras escribe, ¿qué queda? Con `open(ruta, "w")` y `write`, lo primero que hace es **truncar** el fichero; un corte entre medias deja un fichero vacío o a medias. El patrón correcto, en cinco pasos:

```python
import os
import tempfile

def escribir_atomico(ruta, datos):
    directorio = os.path.dirname(os.path.abspath(ruta))
    temporal = ruta + ".tmp"                      # 1. en el MISMO directorio
    fd = os.open(temporal, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)
    try:
        os.write(fd, datos)                       # 2. escribir el contenido nuevo
        os.fsync(fd)                              # 3. que esté en el disco
    finally:
        os.close(fd)
    os.replace(temporal, ruta)                    # 4. cambiar el nombre: atómico
    dfd = os.open(directorio, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(dfd)                             # 5. que el cambio de nombre persista
    finally:
        os.close(dfd)

base = tempfile.mkdtemp()
config = os.path.join(base, "config.json")
escribir_atomico(config, b'{"version": 1}\n')
escribir_atomico(config, b'{"version": 2}\n')
with open(config, "rb") as f:
    print(f.read())  # => b'{"version": 2}\n'
print(os.listdir(base))  # => ['config.json']
```

Por qué cada paso:

1. **El temporal, en el mismo directorio**: `rename` solo es atómico dentro de un sistema de ficheros (capítulo 18). Un temporal en `/tmp` podría estar en otro (en mi máquina lo está: tmpfs).
2. **Escribir en el temporal**: si el proceso muere aquí, el fichero original está intacto; solo queda basura en `.tmp`, que se limpia al arrancar. En código real, usa un nombre único (ejercicio 2).
3. **`fsync` del temporal antes del `rename`**: sin él, el kernel podría persistir el `rename` (metadatos, en el journal) **antes** que los datos, y tras un corte tendrías el nombre nuevo apuntando a un fichero vacío. Es exactamente lo que pasó con muchos programas al llegar ext4 en 2009, con su asignación diferida (capítulo 18).
4. **`os.replace`** (`rename` en el kernel): POSIX garantiza que, para cualquier otro proceso, el nombre apunta al fichero viejo o al nuevo, nunca a ninguno.
5. **`fsync` del directorio**: el `rename` cambió la tabla del directorio, que es otro fichero. Sin este paso, tras un corte el directorio puede volver a tener el nombre apuntando al fichero viejo. No pierdes datos, pero tu escritura «confirmada» se deshace.

Con `strace`, la secuencia es exactamente esa (recortado):

```text
openat(AT_FDCWD, "config.json.tmp", O_WRONLY|O_CREAT|O_TRUNC|O_CLOEXEC, 0644) = 3
write(3, "{\"version\": 2}\n", 15)      = 15
fsync(3)                                = 0
close(3)                                = 0
rename("config.json.tmp", "config.json") = 0
openat(AT_FDCWD, "/home/bertobm/cap19tmp", O_RDONLY|O_CLOEXEC|O_DIRECTORY) = 3
fsync(3)                                = 0
close(3)                                = 0
```

Y si algo falla a mitad, el original sigue ahí. Simulo un proceso que muere entre el `write` y el `rename`:

```python
def escritura_cortada(ruta, datos):
    with open(ruta + ".tmp", "wb") as f:
        f.write(datos)
    raise RuntimeError("se fue la luz")           # nunca llega al rename

try:
    escritura_cortada(config, b"{roto")
except RuntimeError:
    pass
with open(config, "rb") as f:
    print(f.read())  # => b'{"version": 2}\n'

import shutil
shutil.rmtree(base)
```

## Qué se pierde en un corte de luz

Con todo esto se puede responder a la pregunta con precisión. Lo que **no** se ha confirmado con `fsync` está en manos del sistema de ficheros:

| Sistema | Tras un corte, sin `fsync` |
|---|---|
| ext4, `data=ordered` | Metadatos coherentes (journal). Se pueden perder los últimos segundos de escrituras (hasta `commit=5` más lo que esperaba en la caché). Como heurística (`auto_da_alloc`), al **reemplazar** un fichero con `rename` o al truncarlo, ext4 fuerza a escribir antes los datos: protege a los programas que olvidan el paso 3, pero no es una garantía documentada en POSIX |
| btrfs | Siempre un árbol coherente (copia al escribir); vuelve a la última transacción confirmada (cada 30 s por defecto, o antes si alguien hace `fsync`) |
| tmpfs | Todo: no hay disco |
| Cualquiera, si el SSD miente | Si el disco confirma vaciados de caché que no hace, ni `fsync` sirve. Los SSD de centro de datos llevan condensadores para vaciarla ante un corte |

Y lo que **sí** se ha confirmado con `fsync` (y `fsync` del directorio) sobrevive, en los tres que tienen disco. Esa es toda la garantía: el sistema de ficheros asegura **su** coherencia; la de **tus** datos es cosa tuya, con `fsync` en los puntos correctos. Por eso las bases de datos llevan un WAL (*Bases de datos* 4): escriben primero en un log, hacen `fsync` de ese log al confirmar, y aplican los cambios a los ficheros de datos con calma.

## Cuando `fsync` falla: *fsyncgate*

Queda un caso: ¿qué pasa si `fsync` devuelve un error (`EIO`, porque el disco falló al escribir)? Durante años, PostgreSQL lo trataba como algo transitorio: registraba el error y reintentaba el `fsync` en el siguiente *checkpoint*, confiando en que las páginas sucias seguirían en la caché para volver a escribirlas.

En 2018, en la lista de correo de PostgreSQL (y en el artículo de LWN «PostgreSQL's fsync() surprise»), se vio que en Linux eso no se cumplía: tras un error de escritura, el kernel **marcaba las páginas como limpias** (o las descartaba), así que el segundo `fsync` devolvía éxito sin haber escrito nada. Además, según la versión del kernel, el error podía notificarse solo a uno de los descriptores del fichero, y PostgreSQL abre y cierra los ficheros desde procesos distintos. Resultado posible: datos perdidos sin un solo error visible.

Linux mejoró la notificación de errores de escritura a partir de la 4.13 (un contador por fichero, `errseq_t`, de Jeff Layton), de modo que cada descriptor abierto recibe el error una vez. Pero lo esencial no cambió: **tras un `fsync` fallido no se sabe qué hay en el disco, y reintentar no es seguro**. PostgreSQL cambió de criterio: desde las versiones de mantenimiento de 2019 (y en todas las actuales), un fallo de `fsync` en los ficheros de datos provoca un **PANIC**: el servidor se para y, al arrancar, se recupera desde el WAL. El parámetro `data_sync_retry` (por defecto, `off`) existe para volver al comportamiento antiguo, y la documentación pide no tocarlo sin saber cómo trata tu sistema operativo los errores de escritura.

La lección vale para tu código: si un `fsync` falla, **no lo reintentes como si nada**. Trata el fichero como corrupto y recupéralo desde una fuente fiable (un log, una réplica, el original).

## Resumen

- `write` copia a la **caché de páginas** y vuelve; `read` lee de ella si puede. `mmap` proyecta esas mismas páginas.
- Las páginas **sucias** las escriben los *flushers* según `vm.dirty_*` (5 s, 30 s, y los porcentajes que frenan al que escribe). En `/proc/meminfo`: `Dirty` y `Writeback`.
- La segunda lectura de un fichero sale de la caché: mide en frío y en caliente (`posix_fadvise` para vaciar un fichero) y nunca en tmpfs.
- **`fsync`** espera a datos, metadatos y caché del disco (unos 5 ms en mi SSD); **`fdatasync`** omite los metadatos innecesarios (gana al sobrescribir en ext4, no en btrfs). Ninguno persiste la entrada de directorio: eso es `fsync` del directorio.
- `O_SYNC`/`O_DSYNC` sincronizan cada `write`; `O_DIRECT` se salta la caché pero no da durabilidad y cambia entre sistemas de ficheros.
- **Escritura atómica**: temporal en el mismo directorio, `write`, `fsync`, `rename`, `fsync` del directorio.
- El sistema de ficheros garantiza su coherencia; tus datos, solo lo que confirmaste con `fsync`.
- Un `fsync` fallido no se reintenta: PostgreSQL hace PANIC y se recupera del WAL desde *fsyncgate* (2018).

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un programa hace <code>write</code> de 2 GiB, imprime «guardado» y termina con <code>exit(0)</code>. Un segundo después se va la luz. ¿Qué hay en el disco? ¿Cambia algo si el programa hubiera llamado a <code>close</code>?</summary>

Probablemente, una parte o nada de los datos: `write` los dejó en la caché de páginas, y terminar el proceso no los escribe (las páginas son del kernel, no del proceso, y siguen sucias tras su muerte). Se escribirían cuando los *flushers* llegasen a ellos: empezando ya, porque 2 GiB superan el `dirty_background_ratio`, pero no en un segundo. En ext4 con `data=ordered`, los metadatos serán coherentes: el fichero puede aparecer más corto, pero no con basura de otro.

`close` no cambia nada: no implica escribir en el disco (`close(2)` lo dice expresamente). Lo único que asegura «guardado» es un `fsync` antes de imprimirlo (y, si el fichero es nuevo, `fsync` del directorio).
</details>

<details class="ej" markdown="1">
<summary>2. Haz <code>escribir_atomico</code> robusta frente a dos escritores a la vez: que use un temporal de nombre único y que lo borre si algo falla antes del <code>rename</code>.</summary>

`tempfile.mkstemp(dir=directorio)` crea un fichero de nombre único **en el mismo directorio** (con `O_EXCL`, así que nadie más puede tenerlo). Si algo falla antes del `rename`, se borra en el `except` y se relanza el error. Con dos escritores a la vez, el último `rename` gana, pero el fichero final es siempre uno de los dos completo, nunca una mezcla.

```python
import os, tempfile

def escribir_atomico(ruta, datos):
    directorio = os.path.dirname(os.path.abspath(ruta))
    fd, temporal = tempfile.mkstemp(dir=directorio, prefix=".tmp-")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(datos)
            f.flush()
            os.fsync(f.fileno())
        os.replace(temporal, ruta)
    except BaseException:
        os.unlink(temporal)
        raise
    dfd = os.open(directorio, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(dfd)
    finally:
        os.close(dfd)

with tempfile.TemporaryDirectory() as d:
    destino = os.path.join(d, "estado.json")
    escribir_atomico(destino, b"[1, 2, 3]")
    print(open(destino, "rb").read(), os.listdir(d))  # => b'[1, 2, 3]' ['estado.json']
```

Ojo: `mkstemp` crea el fichero con permisos `0600`; si debe ser legible por otros, `os.fchmod(fd, 0o644)`.
</details>

<details class="ej" markdown="1">
<summary>3. Tu API guarda cada pedido con un <code>INSERT</code> en PostgreSQL y va a 300 pedidos por segundo. Alguien propone poner <code>fsync = off</code> en PostgreSQL «porque los SSD ya son rápidos». ¿Qué le contestas?</summary>

Que `fsync = off` no hace más rápido el disco: hace que PostgreSQL **deje de pedir** que los datos lleguen a él. Las escrituras se quedan en la caché de páginas, y un corte de luz o un *kernel panic* puede dejar no solo transacciones perdidas, sino la base de datos **corrupta** (el WAL y los ficheros de datos dejan de estar en orden). La documentación de PostgreSQL lo desaconseja salvo para datos que puedes regenerar enteros.

300 por segundo con *commit* individual es razonable: unos 3 ms por `fsync`, y PostgreSQL ya agrupa los *commits* concurrentes. Si hace falta más, hay opciones con un coste conocido: agrupar varios pedidos en una transacción; `synchronous_commit = off` en las transacciones que puedan perder los últimos milisegundos sin corromper nada (la base de datos sigue coherente, solo «olvida» los últimos *commits*); o un disco con caché protegida ante cortes, que confirma el `fsync` en microsegundos. La decisión es cuánta durabilidad compras, y debe ser explícita.
</details>
