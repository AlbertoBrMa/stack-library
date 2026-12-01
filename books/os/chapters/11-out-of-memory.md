# Cuando falta memoria

Abres `free` en un servidor y ves que la RAM libre es casi cero. ¿Hay que preocuparse? Normalmente no: Linux usa la memoria que sobra como caché de ficheros, y la devuelve en cuanto alguien la necesita. El problema de verdad llega cuando los procesos **tocan** más memoria de la que hay: el kernel empieza a recuperar páginas, recurre al *swap* y, si no basta, mata procesos. En un contenedor, todo eso pasa dentro de un límite propio, y el síntoma es el temido código de salida 137.

Este capítulo recorre ese camino: cómo leer las cifras de memoria sin engañarte, cómo recupera el kernel páginas, qué es el *swap* (y la zram de mi máquina), el *overcommit* y el **OOM killer**, los **límites de memoria de los cgroups** con una demostración real, por qué la caché de ficheros cuenta en el límite de un contenedor y cómo medir la presión de memoria con PSI.

## La memoria «usada» que no lo es

Esto dice `free` en mi máquina (con `LC_ALL=C` para que salga en inglés, como en la documentación):

```bash
LC_ALL=C free -h
```

```text
               total        used        free      shared  buff/cache   available
Mem:            30Gi       6.6Gi       6.0Gi       129Mi        18Gi        23Gi
Swap:           30Gi       3.4Gi        26Gi
```

Solo 6 GiB están libres, pero 18 GiB son `buff/cache`: la **caché de páginas**, copias en RAM de ficheros que se han leído o escrito (el capítulo 9 ya la usó para atender fallos de página, y el 19 la estudia a fondo). Una página de caché **limpia** (idéntica a su copia en disco) se puede tirar en cualquier momento; una **sucia** hay que escribirla antes. Por eso la columna que importa es `available`: una estimación del kernel de cuánta memoria podría obtener un programa nuevo sin recurrir al *swap*, sumando la libre y la parte de la caché y de otras estructuras del kernel que se puede recuperar. 23 GiB.

La RAM libre es RAM desperdiciada: un servidor con `free` cerca de cero y `available` alto está sano.

Las cifras salen de `/proc/meminfo`:

```python
import os

def meminfo():
    """Campos de /proc/meminfo en KiB."""
    campos = {}
    with open("/proc/meminfo") as f:
        for linea in f:
            clave, valor = linea.split(":")
            campos[clave] = int(valor.split()[0])
    return campos

m = meminfo()
print(m["MemFree"] <= m["MemTotal"] and m["MemAvailable"] <= m["MemTotal"])  # => True
print(all(k in m for k in ("Active(anon)", "Inactive(file)", "Dirty", "Committed_AS")))  # => True
```

Algunas líneas de mi `/proc/meminfo` (recortado):

```text
MemTotal:       31877296 kB
MemFree:         6285332 kB
MemAvailable:   24922520 kB
Cached:         18454956 kB
Active(anon):    3500428 kB
Active(file):    1399764 kB
Inactive(file): 17017012 kB
Dirty:             28124 kB
CommitLimit:    47815764 kB
Committed_AS:   34727084 kB
```

Fíjate en la división: memoria **anónima** (la de tus procesos) y **de fichero** (la caché), cada una en una lista activa y otra inactiva.

## Cómo recupera memoria el kernel

Cuando hace falta un marco y no hay libres, el kernel tiene que **recuperar** (*reclaim*) alguno que ya esté en uso. Las opciones dependen del tipo de página:

| Página | Qué hace el kernel para liberarla | Coste |
|---|---|---|
| de fichero, limpia | tirarla; si se vuelve a necesitar, se relee del disco | bajo |
| de fichero, sucia | escribirla al disco y luego tirarla | E/S |
| anónima | escribirla en el *swap* (si hay) | E/S, y releerla al tocarla |
| anónima sin *swap* | nada: no se puede recuperar | — |

Para elegir **cuáles**, Linux aproxima «la usada hace más tiempo» (LRU, *least recently used*) con listas. El hardware pone el bit *accedida* en la entrada de la tabla cada vez que se toca una página (*Cómo funciona un ordenador*, capítulo 14); el kernel lo revisa y lo borra periódicamente, y así sabe qué páginas siguen vivas. Las listas clásicas son dos por tipo, activa e inactiva, como las de `/proc/meminfo`: una página entra como inactiva, pasa a activa si se vuelve a usar y se recupera desde el final de la inactiva. Desde Linux 6.1 existe una variante con varias generaciones en vez de dos listas, **MGLRU** (*multi-gen LRU*), que en mi kernel está activada (`/sys/kernel/mm/lru_gen/enabled` vale `0x0007`). La idea es la misma: echar primero lo que lleva más tiempo sin usarse.

¿Y cuándo? El kernel mantiene tres **marcas de agua** (*watermarks*) de memoria libre por zona: `min`, `low` y `high` (puedes verlas en `/proc/zoneinfo`; en la zona principal de mi máquina, 15 780, 23 216 y 30 652 páginas).

- Si la memoria libre baja de `low`, se despierta **kswapd**, un hilo del kernel (`kswapd0` en `ps`, uno por nodo de memoria), que recupera páginas en segundo plano hasta volver a `high`. Los programas ni se enteran.
- Si un programa pide memoria y aun así se baja de `min`, ese programa hace **reclamación directa** (*direct reclaim*): en vez de recibir su página, se pone a recuperar memoria él mismo, dentro de su `malloc` o de su fallo de página. Es el momento en que una aplicación se vuelve lenta sin razón aparente.

`/proc/vmstat` cuenta todo esto desde el arranque. En mi máquina (recortado):

```bash
grep -E "^(pgscan|pgsteal|allocstall|pswp|workingset_refault|oom_kill)" /proc/vmstat
```

```text
workingset_refault_anon 3346262
workingset_refault_file 66907181
pgsteal_kswapd 192284515
pgsteal_direct 137664
pgscan_kswapd 204971249
pgscan_direct 142767
pswpin 3183853
pswpout 8631836
allocstall_normal 7
allocstall_movable 60
oom_kill 4
```

kswapd ha recuperado 192 millones de páginas y la reclamación directa, 137 664: un 0,07 %. `allocstall_*` cuenta cuántas veces un programa tuvo que pararse a recuperar memoria: 67 en total. Los ***refaults*** cuentan páginas echadas que hubo que volver a traer poco después: si crecen deprisa, el sistema tira memoria que necesita, el preludio del ***thrashing***. Los 4 `oom_kill` son las demostraciones de este capítulo.

## *Swap*, `swappiness` y zram

El *swap* es espacio (una partición, un fichero o, como verás, RAM comprimida) donde el kernel guarda páginas **anónimas** para poder recuperar su marco. Sin *swap*, la memoria anónima no se puede recuperar nunca, aunque sea la de un proceso que no la toca desde hace días, y toda la presión cae sobre la caché de ficheros, que a lo mejor sí se está usando.

`vm.swappiness` (0 a 200; 60 por defecto) le dice al kernel cuánto le cuesta, en relación, recuperar páginas anónimas (*swap*) frente a páginas de fichero. Con 100 los considera iguales; por debajo, prefiere tirar caché; por encima, prefiere mandar memoria anónima al *swap*. No es un porcentaje de RAM a partir del cual se empiece a usar el *swap*, como se lee a veces.

Mi máquina usa **zram**: un dispositivo de bloques en la propia RAM que comprime lo que se escribe en él. Mandar una página a zram no libera 4 KiB, pero libera la diferencia entre 4 KiB y su versión comprimida, y traerla de vuelta cuesta microsegundos de CPU en vez de una lectura de disco. Por eso tiene sentido subir `swappiness`: la documentación del kernel (`Documentation/admin-guide/sysctl/vm.rst`) sugiere valores por encima de 100 para el *swap* en memoria, como zram. En mi máquina, CachyOS lo deja en 150.

```bash
zramctl
```

```text
NAME       ALGORITHM DISKSIZE DATA  COMPR  TOTAL STREAMS MOUNTPOINT
/dev/zram0 zstd         30,4G 3,1G 697,1M 749,3M         [SWAP]
```

3,1 GiB de páginas en *swap* ocupan 749 MiB de RAM: una compresión de más de 4 a 1 con zstd.

## *Overcommit* y el OOM killer

Como reservar no es usar (capítulo 9), el kernel puede prometer más memoria de la que tiene: el ***overcommit***. Lo regula `vm.overcommit_memory`, con tres modos (documentados en `Documentation/mm/overcommit-accounting.rst` del kernel):

- **0, heurístico** (por defecto, y el de mi máquina): rechaza solo las peticiones claramente imposibles, como en el libro anterior, donde 64 GiB fallaban y 16 GiB se concedían.
- **1, siempre**: nunca rechaza. Lo usan algunas cargas científicas con matrices enormes casi vacías.
- **2, estricto**: no promete más de `CommitLimit` = *swap* + RAM × `overcommit_ratio` / 100 (50 por defecto). Pasado ese límite, `malloc` devuelve `NULL` y `mmap` falla con `ENOMEM`. Lo usan quienes prefieren un error controlado a un proceso muerto, como recomienda la documentación de PostgreSQL para servidores dedicados.

`/proc/meminfo` calcula `CommitLimit` siempre, aunque solo se aplique en el modo 2, y `Committed_AS` dice cuánto se ha prometido ya:

```python
with open("/proc/sys/vm/overcommit_memory") as f:
    modo = int(f.read())
with open("/proc/sys/vm/overcommit_ratio") as f:
    ratio = int(f.read())
print(modo in (0, 1, 2))  # => True

limite = m["SwapTotal"] + (m["MemTotal"] - m.get("Hugetlb", 0)) * ratio // 100
print(abs(limite - m["CommitLimit"]) <= 4)  # => True
```

En mi máquina, `Committed_AS` (33 GiB) ya supera la RAM, y es normal.

Cuando el kernel no puede atender un fallo de página porque no queda nada que recuperar, despierta al **OOM killer** (*out of memory*). Para cada proceso calcula una puntuación, la ***badness***: la memoria que liberaría al morir (RSS, páginas en *swap* y tablas de páginas) como proporción de la RAM más el *swap*, más el ajuste `oom_score_adj` (de −1000 a 1000). Mata al de mayor puntuación con SIGKILL, que no se puede capturar (capítulo 7).

`/proc/<pid>/oom_score` enseña la puntuación y `/proc/<pid>/oom_score_adj` permite ajustarla: un proceso puede subir la suya o la de otro proceso suyo, pero bajarla por debajo de lo que tenía (por ejemplo, a −1000, «no me mates nunca») requiere la *capability* `CAP_SYS_RESOURCE` (capítulo 22).

```python
import subprocess

def leer_entero(ruta):
    with open(ruta) as f:
        return int(f.read())

hijo = subprocess.Popen(["sleep", "30"])
try:
    with open(f"/proc/{hijo.pid}/oom_score_adj", "w") as f:
        f.write("1000")                       # «mátame a mí primero»
    print(leer_entero(f"/proc/{hijo.pid}/oom_score_adj"))  # => 1000
    print(leer_entero(f"/proc/{hijo.pid}/oom_score") > leer_entero("/proc/self/oom_score"))  # => True
    try:
        with open(f"/proc/{hijo.pid}/oom_score_adj", "w") as f:
            f.write("-1000")                  # «no me mates nunca»: hace falta privilegio
    except PermissionError:
        print("sin permiso para bajarla")  # => sin permiso para bajarla
finally:
    hijo.kill()
    hijo.wait()
```

Un detalle de mi máquina: los procesos de mi sesión tienen `oom_score_adj` = 200, porque systemd sube el de la sesión de usuario (`user@1000.service` tiene `OOMScoreAdjust=100`, y sus hijos acaban en 200) para que el OOM killer los prefiera antes que a los servicios del sistema. Y el valor de `oom_score` está reescalado en los kernels actuales: en mis pruebas, un proceso pequeño con ajuste 200 marcaba 800, y con ajuste 500, 1 000.

Cuando actúa, el OOM killer lo deja escrito en el registro del kernel (`dmesg` o `journalctl -k`), con la tabla de procesos candidatos y una línea final como esta (de una de mis pruebas de más abajo, recortada):

```text
python3 invoked oom-killer: gfp_mask=0xcc0(GFP_KERNEL), order=0, oom_score_adj=200
memory: usage 102400kB, limit 102400kB, failcnt 22
oom-kill:constraint=CONSTRAINT_MEMCG,…,task=python3,pid=655113,uid=1000
Memory cgroup out of memory: Killed process 655113 (python3) total-vm:146680kB,
  anon-rss:101404kB, file-rss:9476kB, shmem-rss:0kB, UID:1000 pgtables:304kB
  oom_score_adj:200
```

Busca `Killed process` cuando un proceso desaparece sin dejar rastro. `CONSTRAINT_MEMCG` dice que no faltaba memoria en la máquina, sino en un cgroup. El OOM killer del kernel actúa tarde, con el sistema ya arrastrándose; por eso hay demonios que actúan antes mirando la presión de memoria (PSI): `systemd-oomd`, activo en mi máquina, y `earlyoom`.

## Límites de memoria con cgroups

Un **cgroup** (*control group*) agrupa procesos para contar y limitar los recursos que consumen. En cgroups v2, la versión actual, son directorios bajo `/sys/fs/cgroup`, y cada proceso pertenece a uno (lo dice `/proc/<pid>/cgroup`). Los ficheros del controlador de memoria son la interfaz (documentados en `Documentation/admin-guide/cgroup-v2.rst`):

| Fichero | Qué es |
|---|---|
| `memory.current` | memoria cargada ahora al grupo: anónima, caché de ficheros, estructuras del kernel |
| `memory.max` | límite duro: superarlo dispara la recuperación y, si no basta, el OOM killer **dentro del grupo** |
| `memory.high` | límite blando: superarlo frena al grupo (lo obliga a recuperar memoria) pero no mata |
| `memory.swap.max` | cuánto *swap* puede usar el grupo |
| `memory.stat` | desglose: `anon`, `file`, `shmem`, `inactive_file`… |
| `memory.events` | contadores: veces que se superó `high` o `max`, OOM y muertes |

```python
with open("/proc/self/cgroup") as f:
    lineas = f.read().splitlines()
v2 = [l for l in lineas if l.startswith("0::")]      # en cgroups v2 hay una sola línea
if v2:
    directorio = "/sys/fs/cgroup" + v2[0][3:]
    if os.path.exists(directorio + "/memory.max"):    # puede no estar delegado
        with open(directorio + "/memory.max") as f:
            maximo = f.read().strip()
        print(maximo == "max" or maximo.isdigit())
```

`max` significa «sin límite». Crear un cgroup suele requerir privilegios, pero systemd delega en cada usuario una parte del árbol: `systemd-run --user --scope -p MemoryMax=…` ejecuta una orden en un cgroup nuevo con límite, sin `sudo`. Este programa reserva 10 MiB cada vez (escritos, para que sean páginas reales) e imprime su `memory.current`:

```py
import os

d = "/sys/fs/cgroup" + open("/proc/self/cgroup").read().strip().split("::")[1]
def leer(nombre):
    with open(f"{d}/{nombre}") as f:
        return f.read().strip()

print("memory.max =", leer("memory.max"), flush=True)
bloques = []
for i in range(1, 31):
    bloques.append(b"x" * (10 << 20))            # 10 MiB escritos
    actual = int(leer("memory.current")) >> 20
    print(f"{i * 10:4} MiB reservados, memory.current = {actual} MiB", flush=True)
```

No se ejecuta en el CI (necesita el systemd de usuario). En mi máquina, con un límite de 100 MiB y sin *swap* para el grupo:

```bash
systemd-run --user --scope -q -p MemoryMax=100M -p MemorySwapMax=0 python3 comilon.py
echo "código de salida: $?"
```

```text
memory.max = 104857600
  10 MiB reservados, memory.current = 13 MiB
  20 MiB reservados, memory.current = 23 MiB
  …
  80 MiB reservados, memory.current = 84 MiB
  90 MiB reservados, memory.current = 94 MiB
código de salida: 137
```

Al pedir el bloque que pasaba de 100 MiB, el kernel intentó recuperar memoria del grupo, no encontró nada (todo era anónimo y el grupo no podía usar *swap*) y el OOM killer mató a Python **aunque la máquina tenía 23 GiB disponibles**. El mensaje del registro es el de la sección anterior, con `CONSTRAINT_MEMCG`. Si el grupo contiene un `sh` que lanza el programa, el `sh` sobrevive y puede leer los contadores del grupo:

```text
max 39
oom 1
oom_kill 1
```

39 veces se tocó el límite (cada una con su intento de recuperación) y una muerte.

Con `memory.high` el comportamiento es otro: el grupo puede pasar del límite, pero cada vez que lo hace el kernel lo frena y lo obliga a recuperar memoria. Con `MemoryHigh=100M` y el *swap* permitido, reservando 200 MiB:

```text
200 MiB en 0.06 s; memory.current = 99 MiB, memory.swap.current = 105 MiB
eventos: high 43 max 0 oom_kill 0
```

Nadie muere: lo que sobraba fue a zram. (Tan rápido porque `b"x" * n` se comprime casi a nada; con datos reales y un *swap* en disco, el frenazo se notaría.) `memory.high` es la herramienta para avisar y frenar antes del límite duro; Kubernetes la usa con la funcionalidad *MemoryQoS* (aún experimental), y systemd con `MemoryHigh=`.

## El código 137 y la caché que cuenta

Docker y Kubernetes usan exactamente esto: `docker run -m 100m` crea el cgroup del contenedor con `memory.max` = 104 857 600, y dentro del contenedor ese fichero se ve en `/sys/fs/cgroup/memory.max`. Con una imagen de Node:

```bash
docker run --name libro-oom -m 100m --memory-swap 100m node:24-alpine \
    node -e "const a=[]; for(;;) a.push(Buffer.alloc(10<<20, 1))"
echo "código de salida: $?"
docker inspect -f '{{.State.OOMKilled}} {{.State.ExitCode}}' libro-oom
```

```text
código de salida: 137
true 137
```

137 = 128 + 9: muerto por SIGKILL. Sin *traceback*, sin excepción, sin mensaje en los registros de la aplicación: el proceso no tuvo ocasión de hacer nada. `docker inspect` (o el estado `OOMKilled` de Kubernetes) y el registro del kernel son las únicas pistas. (`--memory-swap` igual que `-m` impide que el contenedor use *swap*.)

Lo que cuenta en `memory.current` no es solo el RSS de los procesos: también la **caché de páginas** de los ficheros que el grupo ha leído o escrito, cargada al cgroup que la trajo a memoria. La buena noticia es que esa caché es recuperable. Este programa, en un grupo de 100 MiB, saca un fichero de 500 MiB de la caché con `posix_fadvise` y lo lee entero:

```text
leídos 500 MiB; memory.current = 99 MiB, de ellos caché de ficheros: 95 MiB
oom_kill = 0
```

El grupo está «lleno» (99 MiB de 100) y no pasa nada: el kernel recupera caché del propio grupo para hacer sitio. Por eso un `memory.current` pegado al límite no significa necesariamente peligro, y por eso las métricas de los contenedores restan la caché inactiva: el ***working set*** que usa Kubernetes para decidir es `memory.current` menos `inactive_file` de `memory.stat`.

La mala noticia son los ficheros en **tmpfs** (`/dev/shm`, o un `/tmp` en memoria): sus páginas son memoria compartida (`shmem`), que se carga al grupo y **no** se puede tirar, porque no hay disco detrás; solo puede ir al *swap*. En mi máquina:

```bash
systemd-run --user --scope -q -p MemoryMax=100M -p MemorySwapMax=0 \
    sh -c 'head -c 150M /dev/zero > /dev/shm/libro-prueba'
echo "código de salida: $?"
rm -f /dev/shm/libro-prueba
```

```text
código de salida: 137
```

Escribir 150 MiB en un fichero mató al grupo, y matar procesos no libera esa memoria: el fichero sigue existiendo.

## PSI: cuánto se está sufriendo

Las cifras de memoria dicen cuánto se usa, no cuánto **duele**. Para eso existe **PSI** (*pressure stall information*, desde Linux 4.20): el porcentaje de tiempo en que alguna tarea (`some`) o todas las tareas no ociosas a la vez (`full`) estuvieron paradas esperando memoria (reclamación directa, *refaults*, *swap*), en medias de 10, 60 y 300 segundos. Está en `/proc/pressure/memory` para todo el sistema y en `memory.pressure` para cada cgroup. En mi máquina, en reposo:

```text
some avg10=0.00 avg60=0.04 avg300=0.00 total=22387553
full avg10=0.00 avg60=0.04 avg300=0.00 total=22011549
```

```python
def presion(ruta="/proc/pressure/memory"):
    """Medias de 'some' y 'full' (porcentaje de tiempo parado)."""
    resultado = {}
    with open(ruta) as f:
        for linea in f:
            tipo, *campos = linea.split()
            resultado[tipo] = {k: float(v) for k, v in (c.split("=") for c in campos)}
    return resultado

if os.path.exists("/proc/pressure/memory"):      # el kernel puede no tener PSI
    p = presion()
    print(0 <= p["some"]["avg10"] <= 100)
```

`total` son microsegundos acumulados. Un `some avg10` de varias unidades ya es un aviso; un `full` sostenido significa que la máquina, o el contenedor, está casi parada por falta de memoria. Es mejor señal para una alerta que «RAM usada al 95 %», y es lo que mira `systemd-oomd`.

## Resumen

- La **caché de páginas** ocupa la RAM sobrante y se devuelve cuando hace falta. La cifra que importa es `available`, no `free`.
- El kernel recupera memoria eligiendo páginas poco usadas (LRU activa/inactiva, o MGLRU): tira caché limpia, escribe la sucia, manda lo anónimo al *swap*. **kswapd** lo hace en segundo plano entre las marcas `low` y `high`; por debajo de `min`, el programa que pide memoria hace **reclamación directa** y se frena.
- El ***swap*** permite recuperar memoria anónima; `swappiness` pondera *swap* frente a caché. **zram** es *swap* comprimido en RAM (más de 4 a 1 en mi máquina).
- `vm.overcommit_memory`: 0 heurístico, 1 siempre, 2 estricto (hasta `CommitLimit`).
- Sin nada que recuperar, el **OOM killer** mata con SIGKILL al proceso de mayor *badness* (memoria + `oom_score_adj`). Deja `Killed process` en el registro del kernel.
- **cgroups v2**: `memory.max` (límite duro, OOM dentro del grupo), `memory.high` (frena), `memory.current`, `memory.stat`, `memory.events`. `systemd-run --user --scope -p MemoryMax=…` los prueba sin root.
- Un contenedor que supera su límite muere con **137** (128 + SIGKILL) y `OOMKilled`. La caché de ficheros cuenta en el límite pero se recupera; los ficheros en **tmpfs** cuentan y no se recuperan.
- **PSI** (`/proc/pressure/memory`, `memory.pressure`) mide el tiempo perdido esperando memoria: la mejor señal para alertar.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un compañero ve en <code>top</code> que su servidor tiene 200 MiB libres de 16 GiB y quiere añadir RAM. <code>free</code> da 11 GiB en <code>available</code>, el <i>swap</i> está casi vacío y PSI marca <code>some avg60=0.00</code>. ¿Qué le dices?</summary>

Que no hace falta. La memoria «libre» baja porque Linux usa la sobrante como caché de ficheros; `available` (11 GiB) dice cuánto podría obtener un programa nuevo sin *swap*, y es mucho. El *swap* casi vacío y PSI a cero confirman que nadie está esperando memoria.

Las señales de que sí falta serían `available` bajo de forma sostenida, PSI por encima de cero, `allocstall` y `workingset_refault` creciendo y entradas `Killed process` en el registro del kernel.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe una función <code>uso_cgroup()</code> que devuelva, para el cgroup del proceso actual, el límite (<code>None</code> si es <code>max</code>), el uso actual y el <i>working set</i> (uso menos <code>inactive_file</code>), en bytes. Que devuelva <code>None</code> si no hay cgroups v2 o falta el controlador de memoria.</summary>

Todo sale de los ficheros del propio grupo; la ruta, de la línea `0::` de `/proc/self/cgroup`.

```python
def uso_cgroup():
    with open("/proc/self/cgroup") as f:
        linea = next((l for l in f.read().splitlines() if l.startswith("0::")), None)
    if linea is None:
        return None
    d = "/sys/fs/cgroup" + linea[3:]
    try:
        with open(d + "/memory.max") as f:
            maximo = f.read().strip()
        with open(d + "/memory.current") as f:
            actual = int(f.read())
        with open(d + "/memory.stat") as f:
            stat = dict(l.split() for l in f)
    except FileNotFoundError:
        return None
    limite = None if maximo == "max" else int(maximo)
    return limite, actual, actual - int(stat["inactive_file"])

uso = uso_cgroup()
print(uso is None or (uso[1] >= 0 and uso[2] <= uso[1]))  # => True
```

Dentro de un contenedor, la línea es `0::/` y el directorio es `/sys/fs/cgroup` directamente: la función sirve igual.
</details>

<details class="ej" markdown="1">
<summary>3. Un contenedor con una API de FastAPI y límite de 512 MiB muere con <code>OOMKilled</code> de vez en cuando. Las métricas de la aplicación nunca pasan de 250 MiB de RSS. El servicio procesa ficheros subidos que guarda en <code>/tmp</code> mientras los valida. ¿Qué mirarías?</summary>

Lo primero, qué es `/tmp` en el contenedor. Si es un tmpfs (lo es si se monta con `--tmpfs /tmp`, o en Kubernetes con un volumen `emptyDir` con `medium: Memory`), cada fichero subido ocupa memoria **del cgroup** sin aparecer en el RSS de ningún proceso: `memory.stat` lo mostraría en `shmem`. Unas cuantas subidas grandes a la vez, más los 250 MiB de la aplicación, pasan de 512 MiB, y el OOM killer mata a Python aunque la «culpa» sea de un fichero. Y matar a Python no libera esos ficheros.

Lo que miraría: `findmnt /tmp` dentro del contenedor; `memory.stat` (`anon`, `file`, `shmem`) y `memory.events` durante una subida; el registro del kernel del nodo (`Killed process`, con su `shmem-rss`). Si es eso, la solución es escribir los temporales en un volumen en disco, borrarlos siempre (`tempfile` con `with`) o, mejor, validar en *streaming* sin guardar el fichero entero. Si `/tmp` está en disco, busca picos de memoria anónima (el fichero entero leído con `await file.read()`).
</details>
