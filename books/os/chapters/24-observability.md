# Observar el sistema

«La API va lenta.» La tentación es adivinar: subir la memoria, añadir *workers*, cambiar de servidor. A veces funciona y casi nunca se sabe por qué. Todo lo de este libro (procesos, planificador, memoria, cerrojos, `fsync`) deja huellas que el kernel publica en `/proc` y `/sys`, y que leen `top`, `vmstat`, `strace` o `perf`. Diagnosticar es saber qué mirar y en qué orden.

Este capítulo da un método (USE), recorre las herramientas por recurso (CPU, memoria, E/S y llamadas al sistema), presenta eBPF y termina con un caso completo: un servidor de juguete que va lento, diagnosticado paso a paso hasta encontrar la causa y medir el arreglo. Al final, un repaso del libro.

## Un método: USE

Brendan Gregg propuso el método **USE** (*Utilization, Saturation, Errors*, descrito en su web, brendangregg.com): para **cada recurso** (CPU, memoria, discos, red, y también cerrojos o *pools* de conexiones), mira tres cosas:

- **Utilización**: qué fracción del tiempo está ocupado (o qué parte de su capacidad se usa).
- **Saturación**: cuánto trabajo **espera** porque el recurso no da abasto. Suele ser una cola.
- **Errores**: cuántas operaciones fallan.

La saturación es la que más se olvida y la que más explica: un disco al 60 % puede tener una cola enorme si las peticiones llegan a ráfagas, y una CPU al 100 % no es un problema si nada espera. Es una lista de comprobación: descartas recursos enteros en vez de perseguir la primera hipótesis.

| Recurso | Utilización | Saturación | Errores |
|---|---|---|---|
| CPU | `%Cpu` de `top`, `/proc/stat` | Carga, cola `r` de `vmstat`, PSI de CPU | — |
| Memoria | `free`, `MemAvailable` | *swap* (`si`/`so`), PSI de memoria, OOM | `dmesg` (OOM killer) |
| Disco | `/proc/diskstats` (tiempo ocupado) | Cola, PSI de E/S, `wa` | Errores de E/S en `dmesg` |
| Cerrojo | Tiempo con el cerrojo cogido | Hilos esperando (`futex`) | *Timeouts* |

## CPU

`top` (o `htop`/`btop`) es lo primero. La cabecera resume el sistema entero:

```text
top - 00:06:04 up 2 days,  2:14,  1 user,  load average: 0,64, 0,85, 0,86
Tareas: 487 total, 1 running, 486 sleep, 0 d-sleep, 0 stopped, 0 zombie
%Cpu(s):  2,4 us,  0,3 sy,  0,0 ni, 96,7 id,  0,0 wa,  0,3 hi,  0,3 si,  0,0 st
MiB Mem :  31130,2 total,  10090,4 libre,   6718,0 usado,  14885,6 búf/caché
```

`us` es tiempo en espacio de usuario, `sy` en el kernel (llamadas al sistema, fallos de página), `wa` esperando E/S con la CPU ociosa, `hi`/`si` atendiendo interrupciones (capítulo 21 de *Cómo funciona un ordenador*) y `st` robado por el hipervisor (en una máquina virtual de la nube, si es alto, tu vecino te está quitando CPU). La carga (capítulo 6) cuenta las tareas ejecutables **y** las bloqueadas en estado D: no es un porcentaje de CPU. Con `H`, `top` muestra hilos en vez de procesos.

Todo eso sale de `/proc/stat`: una línea por CPU con los *ticks* (`USER_HZ`, 100 por segundo) acumulados en cada estado desde el arranque. La utilización es la diferencia entre dos lecturas:

```python
import os
import time

def ticks():
    with open("/proc/stat") as f:
        campos = [int(x) for x in f.readline().split()[1:]]
    return sum(campos), campos[3] + campos[4]          # total, ocioso + iowait

total0, ocioso0 = ticks()
time.sleep(0.3)
total1, ocioso1 = ticks()
uso = 100 * (1 - (ocioso1 - ocioso0) / max(total1 - total0, 1))
print(0 <= uso <= 100)  # => True
with open("/proc/loadavg") as f:
    print(len(f.read().split()))  # => 5
```

`mpstat` y `pidstat` (del paquete sysstat) hacen esto por CPU y por proceso; aquí no están instalados, y lo mismo se lee en `/proc/<pid>/stat` (campos 14 y 15: `utime` y `stime`).

¿**En qué** gasta la CPU un proceso? Eso lo responde un **perfilador de muestreo**: `perf record` interrumpe el programa unas mil veces por segundo, apunta qué función se estaba ejecutando (y la pila de llamadas) y al final cuenta. En esta máquina, `perf_event_paranoid` vale 2: un usuario normal solo puede medir **su propio** código de espacio de usuario (de ahí el `:u` de los eventos y `--user-callchains`); para el kernel o para otros procesos hacen falta `CAP_PERFMON` o root. Desde Python 3.12, la opción `-X perf` hace que CPython publique sus funciones para que `perf` las vea con nombre. Con un programa que busca primos de forma ingenua y genera JSON:

```bash
perf stat -e task-clock,context-switches,page-faults,cycles,instructions python3 cpu.py
perf record -e cycles:u -g --user-callchains -F 999 python3 -X perf cpu.py
perf report --stdio --children --sort symbol | grep py::
```

```text
            707,78 msec task-clock:u
                 0      context-switches:u
            29.286      page-faults:u
     3.138.267.553      cycles:u
    13.932.055.623      instructions:u
…
    99.10%     0.00%  [.] py::<module>:…/cpu.py
    78.70%     0.00%  [.] py::es_primo:…/cpu.py
    40.44%     1.27%  [.] py::es_primo.<locals>.<genexpr>:…/cpu.py
    18.71%     0.00%  [.] py::informe:…/cpu.py
    11.21%     0.00%  [.] py::dumps:…/json/__init__.py
```

(Recortada.) 4,4 instrucciones por ciclo, sin cambios de contexto (con `:u` no se cuentan los del kernel) y casi el 80 % del tiempo en `es_primo`: ahí hay que optimizar, no en el JSON. Sin `--children`, `perf report` enseña las funciones del intérprete (`_PyEval_EvalFrameDefault` y compañía), que es donde está físicamente la CPU. `perf top` hace lo mismo en vivo para todo el sistema, y por eso necesita permisos.

## Memoria

Para la memoria, lo que importa ya lo viste en los capítulos 9 y 11: `MemAvailable` (no `MemFree`), la caché de páginas como memoria recuperable, el *swap* y la presión.

```text
$ free -h
               total       usado       libre  compartido   búf/caché  disponible
Mem:            30Gi       6,6Gi       9,8Gi       112Mi        14Gi        23Gi
Inter:          30Gi       3,4Gi        26Gi
$ vmstat 1 3
procs ----------memoria---------- ---inter-- -----io---- -sistema- -------cpu-------
 r  b   swpd   free   buff  cache   si   so    bi    bo   in   cs us sy id wa st gu
 8  0 3575768 10332532 91612 15151200 70 190 3479   838 45075  64 11  2 87  0  0  0
 2  0 3575748 10363976 91612 15151428 24  0    24     0 22664 31327 2 1 97  0  0  0
```

`vmstat` es la herramienta USE más compacta: `r` (ejecutables, saturación de CPU si supera los núcleos), `b` (bloqueadas en E/S), `si`/`so` (páginas que entran y salen del *swap* por segundo: si son altas y sostenidas, falta memoria), `bi`/`bo` (bloques leídos y escritos), `in` y `cs` (interrupciones y cambios de contexto por segundo). **La primera línea es la media desde el arranque**; las siguientes, cada intervalo. Aquí, con zram (capítulo 11), hay 3,4 GiB en *swap* sin que el sistema sufra: `si`/`so` están casi a 0.

La medida de saturación más directa es **PSI** (*pressure stall information*, desde Linux 4.20): qué porcentaje del tiempo alguna tarea (`some`) o todas (`full`) estuvieron paradas esperando un recurso, en medias de 10, 60 y 300 segundos.

```text
$ cat /proc/pressure/memory
some avg10=0.00 avg60=0.00 avg300=0.00 total=22407861
full avg10=0.00 avg60=0.00 avg300=0.00 total=22031616
```

Hay ficheros iguales para `cpu` e `io`, y cada cgroup tiene los suyos (`memory.pressure`), que es lo que usan `systemd-oomd` o Kubernetes para actuar antes de que llegue el OOM killer. Desde un programa, `/proc/meminfo` se lee igual que `/proc/stat`:

```python
def meminfo():
    with open("/proc/meminfo") as f:
        return {linea.split(":")[0]: int(linea.split()[1]) for linea in f}

m = meminfo()
print(0 < m["MemAvailable"] <= m["MemTotal"])  # => True
```

## E/S

Para los discos, `iostat -x` (también de sysstat, no instalado aquí) da utilización, cola y latencia por dispositivo. Todo sale de `/proc/diskstats`: una línea por dispositivo con contadores acumulados (lecturas, sectores, milisegundos, peticiones en curso, milisegundos ocupado…; el significado de cada campo está en `Documentation/admin-guide/iostats.rst`):

```text
 259       0 nvme1n1 615298 116334 59182815 184699 819958 954296 73915458 1779784 0 993091 2074428 …
```

El campo 10 (aquí, 993.091 ms) es el tiempo con al menos una petición en curso: su diferencia entre dos lecturas, dividida por el intervalo, es la **utilización**. El 9, peticiones en curso ahora mismo, es la **cola**. En los SSD NVMe, que atienden muchas peticiones en paralelo, una utilización del 100 % no significa que el disco esté saturado: mira la latencia y la cola.

```python
with open("/proc/diskstats") as f:
    lineas = [linea.split() for linea in f]
print(all(len(campos) >= 14 for campos in lineas))  # => True
```

¿Qué proceso escribe? `iotop` lo dice, pero necesita root (`CAP_NET_ADMIN`, para leer *taskstats*); sin root, `/proc/<pid>/io` de tus procesos tiene `read_bytes` y `write_bytes`. Y el `wa` de `top` engaña: es CPU ociosa con E/S pendiente, así que con 16 hilos un proceso atascado en el disco apenas lo mueve. Para eso está la PSI de `io`.

## Llamadas al sistema y esperas

Cuando un proceso **no gasta CPU** y aun así va lento, está esperando algo. Las preguntas son: ¿en qué estado está?, ¿en qué llamada al sistema?, ¿esperando a qué?

El **estado** está en `/proc/<pid>/status` (o en la columna `S` de `ps`): R ejecutable, S durmiendo de forma interrumpible (esperando a un *socket*, un `futex`, un temporizador), D durmiendo sin poder interrumpirse (casi siempre E/S de disco), Z zombi (capítulo 4). Y `/proc/<pid>/wchan` dice **en qué función del kernel** duerme. Para cada hilo, en `/proc/<pid>/task/<tid>/`:

```python
import threading

cerrojo = threading.Lock()
cerrojo.acquire()
hilo = threading.Thread(target=cerrojo.acquire)    # se quedará esperando
hilo.start()
time.sleep(0.2)
with open(f"/proc/self/task/{hilo.native_id}/stat") as f:
    estado = f.read().rsplit(")", 1)[1].split()[0]
print(estado)  # => S
cerrojo.release()
hilo.join()
```

(El nombre del hilo va entre paréntesis y puede contener espacios; por eso se corta por el último `)`.) En mi máquina, el `wchan` de ese hilo es `futex_wait` (capítulo 13). La pila completa del kernel está en `/proc/<pid>/stack`, pero solo la puede leer root: a mí me da `PermissionError`.

**strace** te dice la llamada exacta (capítulo 2). Dos modos importan para diagnosticar: `strace -c`, que resume cuántas llamadas, cuántos errores y cuánto tiempo (con `-w`, tiempo de reloj y no de CPU), y `strace -p <pid>`, que se engancha a un proceso que ya corre. Este último choca con un detalle de seguridad de muchas distribuciones: el módulo Yama, con `kernel.yama.ptrace_scope = 1`, solo deja depurar a los **descendientes**:

```text
$ strace -p 658052
strace: attach: ptrace(PTRACE_SEIZE, 658052): Operación no permitida
strace: sysctl kernel.yama.ptrace_scope = 1 may be restricting this attach
```

Las salidas son lanzar el programa bajo `strace` desde el principio, tener `CAP_SYS_PTRACE` (root, o un contenedor con `--cap-add SYS_PTRACE`), o que el propio programa lo permita con `prctl(PR_SET_PTRACER, …)`. Con esto último, un proceso de Python colgado leyendo de una tubería en la que nadie escribe:

```text
$ cat /proc/670064/wchan; ls -l /proc/670064/fd | tail -2
anon_pipe_read.cold
lr-x------ 1 bertobm bertobm 64 dic  2 00:09 4 -> pipe:[13118596]
l-wx------ 1 bertobm bertobm 64 dic  2 00:09 5 -> pipe:[13118596]
$ strace -p 670064
strace: Process 670064 attached
read(4
```

La llamada sin terminar dice exactamente dónde está: `read` sobre el descriptor 4, que `/proc/<pid>/fd` revela como el extremo de lectura de una tubería cuyo extremo de escritura (el 5) tiene **él mismo**. Es el error del capítulo 16: un extremo sin cerrar hace que la lectura nunca vea el final.

## eBPF

`strace` es caro en producción: `ptrace` detiene al proceso en **cada** llamada al sistema, y puede multiplicar su coste. **eBPF** permite cargar en el kernel pequeños programas (la evolución del BPF clásico de seccomp, capítulo 23) que un verificador comprueba antes de aceptarlos y que se enganchan a puntos de traza o a funciones del kernel o de tus programas. Se ejecutan dentro del kernel, agregan allí los datos (histogramas, contadores) y solo pasan el resultado.

`bpftrace` es su lenguaje de una línea, al estilo de `awk`. Por ejemplo, para ver qué ficheros abre cada proceso del sistema, o un histograma de la latencia de `fsync`:

```bash
bpftrace -e 'tracepoint:syscalls:sys_enter_openat { printf("%s %s\n", comm, str(args.filename)); }'
bpftrace -e 'tracepoint:syscalls:sys_enter_fsync { @t[tid] = nsecs; }
             tracepoint:syscalls:sys_exit_fsync /@t[tid]/ { @us = hist((nsecs - @t[tid]) / 1000); delete(@t[tid]); }'
```

No está instalado en mi máquina y necesita root (o `CAP_BPF` y `CAP_PERFMON`), así que no hay salida real. Las herramientas de BCC (`execsnoop`, `opensnoop`, `biolatency`) y muchas plataformas de observabilidad modernas se basan en eBPF.

## Un caso completo: el servidor lento

Un servicio de pedidos escribe una línea en un fichero de registro por cada petición y, para no perder ninguna si se va la luz, hace `fsync` antes de responder (capítulo 19). Para que las líneas no se mezclen, protege la escritura con un cerrojo. Es un servidor HTTP con un hilo por petición:

```py
import faulthandler, http.server, os, signal, sys, threading

faulthandler.register(signal.SIGUSR1, all_threads=True)    # volcado de pilas a demanda
cerrojo = threading.Lock()
log = open(sys.argv[1], "a")

class Manejador(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        with cerrojo:                        # un registro por petición, en orden
            log.write(f"{self.path}\n")
            log.flush()
            os.fsync(log.fileno())           # que llegue al disco antes de responder
        cuerpo = b"ok\n"
        self.send_response(200)
        self.send_header("Content-Length", str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo)

    def log_message(self, *args):
        pass

http.server.ThreadingHTTPServer(("127.0.0.1", 8000), Manejador).serve_forever()
```

El registro está en `/home` (ext4 sobre un SSD NVMe). Con 16 clientes que hacen 50 peticiones seguidas cada uno:

```text
800 peticiones en 3.93 s: 203/s, mediana 76.8 ms, p99 148.8 ms
```

77 ms por petición para escribir una línea. Vamos por recursos.

**1. CPU.** `ps` y `top -H` durante la carga:

```text
    PID STAT %CPU NLWP COMMAND
 659941 SNl   5.7   17 python3 servidor_lento… /home/…/pedidos.log …
```

5,7 % de CPU con 17 hilos. No es CPU: el proceso está esperando. (No es el GIL tampoco: un hilo esperando el GIL tampoco consume CPU, pero el volcado de abajo lo descarta.)

**2. ¿Esperando a qué?** El estado y el `wchan` de cada hilo:

```text
$ ps -L -o tid,stat,wchan:28,comm -p 659941
    TID STAT WCHAN                        COMMAND
 659941 SNl  x64_sys_ppoll                python3
 660267 DNl  jbd2_log_wait_commit         Thread-305 (pro
 660268 SNl  futex_wait                   Thread-306 (pro
 660269 SNl  futex_wait                   Thread-307 (pro
…
```

(Recortada.) El hilo principal espera conexiones en `ppoll` (capítulo 20). **Uno** está en estado D esperando a que jbd2, el journal de ext4, confirme una transacción: es el `fsync` (capítulos 18 y 19). **Todos los demás** duermen en un `futex`: esperan un cerrojo. Las dos piezas del método USE aparecen a la vez: el disco tiene saturación (una cola de peticiones que esperan su `fsync`), pero la cola no está en el disco, sino delante del cerrojo.

**3. ¿Qué cerrojo, en qué línea?** `kill -USR1` dispara el volcado de `faulthandler` (el sustituto de `py-spy dump`, capítulo 15). Resumido, contando hilos por línea (los números de línea son los de mi fichero):

```text
     15 line 17 in do_GET          ← with cerrojo:
      1 line 21 in do_GET          ← os.fsync(log.fileno())
      1 line 232 in serve_forever
```

Quince hilos en `with cerrojo:` y uno dentro, en `os.fsync`.

**4. Cuánto cuesta cada cosa.** El servidor arrancado bajo `strace -f -c -w` (tiempo de reloj sumado de todos los hilos), con la misma carga:

```text
% time     seconds  usecs/call     calls    errors syscall
------ ----------- ----------- --------- --------- ------------------
 66,45  123,209216      118470      1040         1 ppoll
 31,38   58,177248        4441     13098      2097 futex
  2,07    3,839586        4799       800           fsync
  0,01    0,026825          16      1601           sendto
…
```

(Recortada.) `ppoll` es el hilo principal esperando, sin importancia. Lo revelador es la última línea con la primera de la prueba: 800 `fsync` de **4,8 ms** cada uno suman 3,84 s, y la prueba entera duró 3,93 s. Los `fsync` se hicieron **uno detrás de otro**, porque el cerrojo los serializa, y los 58 s de `futex` son los hilos esperando su turno. Con `strace -T -e trace=fsync` cada llamada sale con su duración, `<0.004755>`, `<0.004765>`…, siempre unos 4,8 ms: lo que tarda ext4 en confirmar su journal y el SSD en vaciar su caché (capítulo 21 de *Cómo funciona un ordenador*).

**5. El arreglo.** El cerrojo hace falta para que las líneas no se mezclen, pero el `fsync` no tiene por qué ir dentro: basta con que cada petición espere a que **su** línea esté en el disco, y un `fsync` hecho por cualquier hilo después de escribirla también la cubre. Sacando `os.fsync` del `with`:

```py
        with cerrojo:
            log.write(f"{self.path}\n")
            log.flush()
        os.fsync(log.fileno())               # fuera del cerrojo
```

```text
800 peticiones en 1.23 s: 652/s, mediana 23.9 ms, p99 32.3 ms
```

Tres veces más peticiones por segundo y un tercio de la latencia, sin perder la garantía. ¿Por qué mejora si cada `fsync` sigue costando lo mismo? Porque ahora varios hilos llaman a `fsync` a la vez, y jbd2 los atiende con **una sola** confirmación del journal: es la **confirmación en grupo** (*group commit*), la misma técnica que usan PostgreSQL y las demás bases de datos con su WAL (*Bases de datos relacionales por dentro*, capítulo 4). El siguiente paso sería hacerlo a propósito: un único hilo escritor que acumula líneas, hace un `fsync` cada pocos milisegundos y despierta a todos los que esperaban.

Fíjate en el orden: descartar la CPU, ver **dónde** esperaban los hilos (`wchan`, estado D), **qué línea** (`faulthandler`), **cuánto** (`strace -c`, `-T`) y medir el arreglo con la misma carga. Ninguna herramienta sola daba la respuesta.

## Repaso del libro

El caso práctico ha tocado casi todo el libro. Empezaste por la frontera entre tu programa y el kernel: modos de la CPU, **llamadas al sistema**, arranque (capítulos 1–3). Luego **procesos**, **hilos**, el **planificador** y las **señales**, juntos en tu shell (4–8); la **memoria** desde el kernel, con `malloc` por dentro y el OOM killer (9–12); la **concurrencia**, de los *futex* a los interbloqueos y la comunicación entre procesos (13–16); los **ficheros**, de los descriptores a `fsync` y `epoll`, con tu sistema de ficheros con journal (17–21); y quién puede hacer qué, cómo se aíslan los procesos y cómo se observa todo (22–24).

Una idea se repite: el kernel **reparte** recursos escasos, los **abstrae** para que cada programa crea tenerlos para sí y **aísla** a unos programas de otros. Y casi todo lo que parecía magia en tu trabajo diario (`await`, un contenedor, un *worker* de gunicorn, `Ctrl+C`, un `COMMIT` que tarda) es alguna de esas piezas: ahora sabes dónde mirar.

El siguiente libro del área, el previsto *Redes*, sigue desde aquí: lo que hay detrás de un *socket* de red (TCP/IP, el camino de un paquete hasta tu `recv`, DNS, TLS, HTTP), cómo se conectan los namespaces de red de los contenedores y cómo diagnosticar una conexión lenta con las ideas de este capítulo.

## Resumen

- **USE**: para cada recurso, utilización, saturación y errores. La saturación (colas, esperas) es la que más explica y la que más se olvida.
- **CPU**: `top` (`us`, `sy`, `wa`, `st`), `/proc/stat`, la carga (que incluye las tareas en D). Para saber en qué se gasta, un perfilador de muestreo: `perf record` + `perf report`; con `-X perf`, Python enseña sus funciones. Sin privilegios, solo tu espacio de usuario.
- **Memoria**: `MemAvailable`, `vmstat` (`si`/`so`, `r`, `b`; la primera línea es la media desde el arranque) y **PSI** (`/proc/pressure/*`).
- **E/S**: `/proc/diskstats` (tiempo ocupado y cola), `/proc/<pid>/io`, PSI de `io`; `iostat` e `iotop` (este, con root).
- **Esperas**: estado (S, D), `wchan`, `/proc/<pid>/fd`; `strace -c` para el resumen, `strace -T` para la duración y `strace -p` para un proceso colgado (Yama puede impedirlo: `ptrace_scope`).
- **eBPF** ejecuta programas verificados dentro del kernel y agrega allí los datos: traza en producción con poco coste (`bpftrace`, BCC; necesita privilegios).
- Diagnosticar es descartar recursos, localizar la espera, encontrar la línea, medir y volver a medir tras el arreglo.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un servidor tiene una carga de 30 en una máquina de 8 núcleos, pero <code>top</code> dice que la CPU está ociosa al 90 %. ¿Cómo es posible y qué miras después?</summary>

La carga de Linux cuenta las tareas ejecutables **y** las que están en estado D (sueño no interrumpible, casi siempre E/S de disco o de red de un sistema de ficheros como NFS), capítulo 6. Con la CPU ociosa, esas 30 tareas no esperan CPU: esperan E/S. Lo siguiente es confirmar el estado con `ps -eo stat,wchan:30,comm | grep '^D'`, ver qué función del kernel esperan (`wchan`), mirar la PSI de `io` y `vmstat` (columna `b`), y `/proc/diskstats` del disco implicado. Un NFS colgado o un disco que se ha quedado lento son los sospechosos habituales.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe una función que, para un PID tuyo, devuelva cuántos de sus hilos hay en cada estado (R, S, D…).</summary>

Cada hilo tiene su directorio en `/proc/<pid>/task/`, y el estado es el primer campo después del nombre entre paréntesis de `stat`:

```python
from collections import Counter

def estados(pid):
    cuenta = Counter()
    for tid in os.listdir(f"/proc/{pid}/task"):
        try:
            with open(f"/proc/{pid}/task/{tid}/stat") as f:
                cuenta[f.read().rsplit(")", 1)[1].split()[0]] += 1
        except FileNotFoundError:      # el hilo terminó mientras mirábamos
            pass
    return cuenta

evento = threading.Event()
hilos = [threading.Thread(target=evento.wait) for _ in range(3)]
for h in hilos:
    h.start()
time.sleep(0.2)
print(estados(os.getpid())["S"] >= 3)  # => True
evento.set()
for h in hilos:
    h.join()
```

El `try` no es un adorno: un hilo puede desaparecer entre `listdir` y `open`, y `/proc` es una foto que cambia mientras la miras. Para el servidor del caso práctico, esta función habría dado `{'S': 16, 'D': 1}`.
</details>

<details class="ej" markdown="1">
<summary>3. Tras un despliegue, la API tarda el doble. <code>perf</code> enseña lo mismo que antes y la CPU está al 15 %. El cambio fue pasar los <i>logs</i> a un fichero en un volumen de red. ¿Qué hipótesis tienes y cómo la confirmas sin root?</summary>

Con la CPU baja y el perfil de CPU igual, el tiempo nuevo es **espera**, y el cambio apunta a la E/S: escribir en un volumen de red (NFS, un disco en red de la nube) tiene mucha más latencia que un disco local, y si cada escritura de *log* es síncrona (o hay un `flush`/`fsync` por línea, o el *logger* usa un cerrojo como el del caso práctico), las peticiones se ponen en cola detrás de ella.

Sin root: `ps -L -o tid,stat,wchan` de los *workers* durante la carga (¿hilos en D o en `futex_wait`?), un volcado de pilas para ver si están en el *handler* de *logging*, y relanzar un *worker* bajo `strace -f -c -w` y `strace -T -e trace=write,fsync` para medir cada escritura. Si se confirma: *logs* a la salida estándar (que los recoja otro proceso) o un `QueueHandler` de `logging`, para que un solo hilo escriba fuera del camino de la petición.
</details>
