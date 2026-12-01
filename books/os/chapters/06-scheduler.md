# El planificador

Mientras lees esto, en mi máquina hay unas 1.700 tareas (procesos e hilos) y 16 CPU lógicas. Casi todas duermen esperando algo: una tecla, un paquete de red, un temporizador. Pero cuando hay más tareas listas para ejecutarse que núcleos, alguien tiene que decidir cuál corre, en qué núcleo y durante cuánto tiempo. Ese alguien es el **planificador** (*scheduler*) del kernel, y sus decisiones explican cosas que ves a diario: por qué un servidor responde lento aunque «la CPU está al 50 %», por qué un contenedor limitado a 1 CPU tiene picos de latencia o por qué `nice` no parece hacer nada.

Verás cómo el kernel le quita la CPU a un programa que no la suelta, cuánto cuesta un cambio de contexto, los algoritmos clásicos con un simulador, cómo funciona el planificador actual de Linux (EEVDF), las clases de planificación, la afinidad, qué significa de verdad la carga del sistema y cómo limitan la CPU los contenedores.

## El problema: más tareas que núcleos

Recuerda los estados de una tarea (capítulo 4): **R** (*running* o *runnable*: ejecutándose o lista para hacerlo), **S** (durmiendo, interrumpible), **D** (durmiendo sin poder interrumpirse, casi siempre esperando E/S). Al planificador solo le interesan las tareas en R: cada CPU tiene una **cola de ejecución** (*runqueue*) con las suyas, y en cada momento elige una.

```bash
cat /proc/loadavg
```

```text
1.00 1.04 0.90 2/1727 650960
```

El cuarto campo dice que, en ese instante, había **2 tareas ejecutables de 1.727**. El planificador importa cuando eso cambia (un pico de peticiones, una compilación con 32 procesos en 16 CPU) y tiene que repartir con objetivos que chocan entre sí: **rendimiento** (*throughput*, cuánto trabajo total), **latencia** (que una tarea interactiva responda enseguida), **equidad** (que nadie se quede sin CPU) y eficiencia (no gastar el tiempo decidiendo).

## Tiempo compartido y expulsión

Si un programa entra en un bucle infinito, ¿cómo recupera el kernel la CPU? Con el hardware: un **temporizador** genera interrupciones periódicas (capítulo 21 de *Cómo funciona un ordenador*) que llevan a la CPU al código del kernel, que comprueba si la tarea actual lleva demasiado tiempo. Si es así, al volver de la interrupción cambia a otra. Eso es la **expulsión** (*preemption*), y el reparto que produce, el **tiempo compartido**.

Mi kernel tiene `CONFIG_HZ=1000` (un *tick* por milisegundo, que `NO_HZ` apaga en las CPU ociosas) y `PREEMPT_DYNAMIC`: cuánto se puede expulsar a una tarea **dentro del kernel** se elige al arrancar (`preempt=none`, `voluntary`, `full`…).

Una tarea deja la CPU de dos maneras, y el kernel las cuenta por separado:

- **Voluntaria**: se bloquea esperando algo (leer de un socket, `sleep`, un cerrojo ocupado).
- **Involuntaria**: la expulsan porque se le acabó el turno o porque despertó alguien con más derecho.

```python
import time

def cambios():
    with open("/proc/thread-self/status") as f:
        return {k: int(v) for k, v in (l.split(":\t") for l in f if "ctxt" in l)}

antes = cambios()
for _ in range(20):
    time.sleep(0.001)            # cada sleep bloquea: un cambio voluntario
despues = cambios()
print(sorted(antes))  # => ['nonvoluntary_ctxt_switches', 'voluntary_ctxt_switches']
print(despues["voluntary_ctxt_switches"] - antes["voluntary_ctxt_switches"] >= 20)  # => True
```

Es un diagnóstico barato: muchos cambios **voluntarios**, el proceso espera E/S; muchos **involuntarios**, quiere más CPU de la que le dan.

## El cambio de contexto

Cambiar de tarea es un **cambio de contexto**. El kernel guarda el estado de la saliente en su `task_struct` y su pila del kernel (los registros generales, el puntero de pila, el contador de programa, los registros de coma flotante y vectoriales) y carga el de la entrante. Si las dos tareas son de **procesos distintos**, además cambia el espacio de direcciones: carga en el registro `CR3` la tabla de páginas del otro proceso (capítulo 14 de *Cómo funciona un ordenador*). Entre dos **hilos** del mismo proceso ese paso sobra, y es una de las razones por las que cambiar entre hilos es algo más barato.

Al coste directo se suma el indirecto: la tarea entrante encuentra cachés y TLB llenas de datos de la otra. Para medirlo, dos procesos atados a la misma CPU se pasan un byte por dos tuberías (capítulo 16): cada uno se bloquea leyendo hasta que el otro escribe, así que cada paso obliga a cambiar de tarea.

```c
#define _GNU_SOURCE
#include <sched.h>
#include <stdio.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

#define VUELTAS 100000

int main(void) {
    cpu_set_t mias, una;
    sched_getaffinity(0, sizeof mias, &mias);
    CPU_ZERO(&una);
    for (int c = 0; c < CPU_SETSIZE; c++)    // la primera CPU permitida
        if (CPU_ISSET(c, &mias)) { CPU_SET(c, &una); break; }
    sched_setaffinity(0, sizeof una, &una);  // padre e hijo, en la misma CPU

    int ida[2], vuelta[2];
    char b = 'x';
    if (pipe(ida) < 0 || pipe(vuelta) < 0) return 1;
    fflush(stdout);
    pid_t pid = fork();
    if (pid == 0) {                          // hijo: devuelve cada byte
        close(ida[1]);
        close(vuelta[0]);
        while (read(ida[0], &b, 1) == 1 && write(vuelta[1], &b, 1) == 1) {}
        _exit(0);
    }
    close(ida[0]);
    close(vuelta[1]);
    struct timespec t0, t1;
    clock_gettime(CLOCK_MONOTONIC, &t0);
    for (int i = 0; i < VUELTAS; i++)
        if (write(ida[1], &b, 1) != 1 || read(vuelta[0], &b, 1) != 1) break;
    clock_gettime(CLOCK_MONOTONIC, &t1);
    close(ida[1]);                           // el hijo lee 0 (fin) y termina
    waitpid(pid, NULL, 0);
    double ns = (t1.tv_sec - t0.tv_sec) * 1e9 + (t1.tv_nsec - t0.tv_nsec);
    printf("%.0f ns por paso\n", ns / VUELTAS / 2);   // dos pasos por vuelta
    sched_setaffinity(0, sizeof mias, &mias);
    return 0;
}
```

Cada lado cierra los extremos que no usa, y no es decoración: si el hijo conservara abierto el de escritura de `ida`, su `read` nunca vería el fin de fichero y el `waitpid` del padre esperaría para siempre (me pasó al escribir este ejemplo; lo verás de nuevo en el capítulo 8). En mi máquina salen unos 1.700–2.000 ns por paso, que incluyen un `write`, un `read` y el cambio de tarea.

Lo natural sería medirlo con `perf stat -e context-switches`, pero aquí sale `0 context-switches:u`: con `perf_event_paranoid` = 2, `perf` solo cuenta lo que pasa en espacio de usuario, y los cambios de contexto ocurren en el kernel. Sin permisos, usa los contadores de `/proc`.

## Algoritmos clásicos, con un simulador

Este simulador reparte una CPU entre tareas que llegan en momentos distintos (cada vuelta, 1 ms). La política elige la siguiente tarea de la cola; con `quantum`, la tarea en marcha vuelve al final de la cola al agotar su turno. Devuelve el diagrama de Gantt y el **tiempo de espera** medio.

```python
def simular(tareas, politica, quantum=None):
    """tareas: (nombre, llegada, duración, prioridad). Una vuelta = 1 ms."""
    restante = {n: d for n, _, d, _ in tareas}
    prio = {n: p for n, _, _, p in tareas}
    cola, actual, usado, t, gantt, fin = [], None, 0, 0, "", {}
    while len(fin) < len(tareas):
        cola += [n for n, llegada, _, _ in tareas if llegada == t]
        if actual and quantum and usado == quantum:   # se acabó su turno
            cola.append(actual)
            actual = None
        if actual is None and cola:
            actual = politica(cola, restante, prio)
            cola.remove(actual)
            usado = 0
        gantt += actual or "."
        t += 1
        if actual:
            restante[actual] -= 1
            usado += 1
            if restante[actual] == 0:
                fin[actual] = t
                actual = None
    espera = [fin[n] - llegada - dur for n, llegada, dur, _ in tareas]
    return gantt, sum(espera) / len(espera)

def fifo(cola, restante, prio):
    return cola[0]

def mas_corta(cola, restante, prio):
    return min(cola, key=lambda n: restante[n])

def por_prioridad(cola, restante, prio):
    return min(cola, key=lambda n: prio[n])          # 1 es la más urgente

tareas = [("A", 0, 8, 3), ("B", 1, 3, 1), ("C", 2, 1, 2), ("D", 3, 2, 1)]
print(simular(tareas, fifo))  # => ('AAAAAAAABBBCDD', 6.25)
print(simular(tareas, mas_corta))  # => ('AAAAAAAACDDBBB', 5.5)
print(simular(tareas, mas_corta, quantum=1))  # => ('ABCBBDDAAAAAAA', 2.25)
print(simular(tareas, fifo, quantum=2))  # => ('AABBCAADDBAAAA', 4.5)
print(simular(tareas, por_prioridad, quantum=1))  # => ('ABBDBDCAAAAAAA', 3.0)
```

Lo que enseña cada línea:

- **FIFO** (*first come, first served*): sencillo y sin expulsión, pero A, larga, llega primero y las cortas esperan detrás: el **efecto convoy**.
- **SJF** (*shortest job first*) sin expulsión apenas ayuda: cuando llegan las cortas, A ya ha empezado. **Con expulsión** (SRTF) da el mínimo posible, 2,25 ms, pero exige conocer el futuro: el kernel no sabe cuánto durará una tarea.
- ***Round robin*** (turnos de 2 ms): nadie espera mucho, sin saber duraciones. Con un *quantum* corto hay más cambios de contexto; con uno largo, degenera en FIFO.
- **Prioridades** fijas: B y D van primero, pero una tarea poco prioritaria puede no ejecutarse nunca: la **inanición**. El remedio es el **envejecimiento**, subir la prioridad de quien espera mucho.

Las **colas multinivel con realimentación** (MLFQ) combinan estas ideas: varias colas de prioridad con *quantum* creciente; una tarea nueva entra arriba, si agota su turno baja un nivel y, si se bloquea antes (interactiva), se queda. El planificador **aprende** quién es interactivo. El clásico de 4.4BSD seguía esa idea.

## De O(1) a CFS y a EEVDF

Linux ha tenido tres planificadores para tareas normales en veinte años:

| Versión | Planificador | Idea |
|---|---|---|
| 2.6.0 (2003) | O(1) | colas por prioridad y heurísticas de interactividad |
| 2.6.23 (2007) | CFS | reparto justo según el tiempo virtual |
| 6.6 (2023) | EEVDF | CFS con plazos virtuales para la latencia |

Las heurísticas del O(1) para adivinar qué tarea era interactiva fallaban en casos raros. **CFS** (*Completely Fair Scheduler*) dejó de adivinar y pasó a **repartir con justicia**: cada tarea acumula un **tiempo virtual** (`vruntime`), la CPU que ha usado dividida por su **peso**, y corre siempre la de menor `vruntime`, la más retrasada. Un editor que duerme mucho tiene poco `vruntime` y, al despertar, pasa delante.

El peso sale de **`nice`**, de −20 (más CPU) a 19 (menos): la tabla `sched_prio_to_weight` del kernel da 1024 a `nice` 0 y cada paso multiplica o divide por 1,25, así que cada punto cambia en torno a un 10 % la CPU relativa de dos tareas.

**EEVDF** (*Earliest Eligible Virtual Deadline First*), de un artículo de 1995 adaptado por Peter Zijlstra en 2023 (`Documentation/scheduler/sched-eevdf.rst`), mantiene los pesos y añade dos conceptos:

- El **retraso** (*lag*): la CPU que una tarea debería haber recibido menos la que ha recibido. Las de retraso mayor o igual que cero son **elegibles**: se les debe CPU.
- El **plazo virtual**: `vruntime` más la **rodaja** (*slice*) que pide la tarea, dividida por su peso. Entre las elegibles, corre la de **plazo más temprano**.

Una tarea que pide rodajas cortas (con `sched_setattr`) tiene plazos más tempranos y pasa antes, sin recibir más CPU en total: latencia sin heurísticas. Este modelo simplificado (sin dormir ni llegadas, con rodaja fija) reproduce el reparto por pesos:

```python
PESO = {-5: 3121, 0: 1024, 5: 335, 19: 15}          # de sched_prio_to_weight

def eevdf(tareas, ms, rodaja=3.0):
    v = dict.fromkeys(tareas, 0.0)                   # tiempo virtual
    usado = dict.fromkeys(tareas, 0.0)
    peso = {n: PESO[nice] for n, nice in tareas.items()}
    t = 0.0
    while t < ms:
        media = sum(v[n] * peso[n] for n in v) / sum(peso.values())
        elegibles = [n for n in v if v[n] <= media + 1e-9]   # retraso >= 0
        plazo = {n: v[n] + rodaja * 1024 / peso[n] for n in elegibles}
        n = min(elegibles, key=lambda x: (plazo[x], x))
        v[n] += rodaja * 1024 / peso[n]              # pesada: avanza más despacio
        usado[n] += rodaja
        t += rodaja
    return {n: round(100 * usado[n] / t) for n in usado}

print(eevdf({"web": 0, "copia": 5}, 3000))  # => {'web': 75, 'copia': 25}
print(eevdf({"web": 0, "lote": 19}, 3000))  # => {'web': 98, 'lote': 2}
print(eevdf({"a": 0, "b": 0, "c": -5}, 3000))  # => {'a': 20, 'b': 20, 'c': 60}
```

1024 / (1024 + 335) es un 75 %. Lo comprobé con dos procesos de Python reales, atados a la misma CPU durante 3 segundos, uno con `nice` 0 y otro con `nice` 5: recibieron 2,22 s y 0,73 s de CPU, el 75 % y el 25 %.

!!! nota "Qué planificador usa mi máquina"
    CachyOS ofrece varios kernels: con EEVDF, con BORE (un parche que favorece a las tareas que se ejecutan en ráfagas cortas) o con BMQ. El paquete `linux-cachyos` que uso es el de **EEVDF**, según su descripción («The Linux EEVDF … Cachy Sauce Kernel»), y su configuración no tiene opciones de BORE. `/sys/kernel/sched_ext/state` dice `disabled`: ningún planificador de sched_ext está cargado. Lo que sí cambia CachyOS es el ajuste: `/proc/<pid>/sched` muestra `se.slice : 1600000` (1,6 ms), cuando en el código actual de Linux (`kernel/sched/fair.c`) la rodaja base es 0,70 ms multiplicados por 1 + log₂ de las CPU (con un máximo de 8), es decir, 2,8 ms aquí. Y el servicio `ananicy-cpp` ajusta el `nice` de los programas según unas reglas: mi shell corre con `nice` −4 sin que yo lo haya pedido.

Dos detalles que confunden con `nice`. Con el **autogrupo** (`/proc/sys/kernel/sched_autogroup_enabled`, activo aquí), el reparto se hace primero entre sesiones: un `nice 19` en una terminal solo compite con las tareas de su sesión. Y un usuario puede **subir** su `nice`, pero bajarlo solo hasta donde permita `RLIMIT_NICE`.

## Clases de planificación

EEVDF es solo para las tareas normales. Linux tiene **clases** con prioridad estricta entre ellas: si hay una tarea ejecutable de una clase superior, ninguna de una inferior toca la CPU.

| Clase | Políticas | Para qué |
|---|---|---|
| *deadline* | `SCHED_DEADLINE` | tiempo real con plazos (tiempo, periodo) |
| tiempo real | `SCHED_FIFO`, `SCHED_RR` | prioridad fija de 1 a 99 |
| justa (EEVDF) | `SCHED_OTHER`, `SCHED_BATCH`, `SCHED_IDLE` | todo lo demás |
| ext | `SCHED_EXT` | planificadores cargados como BPF (sched_ext) |

`SCHED_FIFO` corre hasta que se bloquea o llega otra de más prioridad: en un bucle infinito, se queda la CPU. `SCHED_RR` añade turnos de 100 ms entre tareas de igual prioridad. `SCHED_IDLE` solo corre cuando no hay otra cosa. **sched_ext** (desde la 6.12) carga un planificador entero escrito en BPF. Lo que hay en mi máquina, hilo a hilo (`TS` es `SCHED_OTHER`, `FF` FIFO, `B` *batch*, `IDL` *idle*):

```bash
ps -eLo cls --no-headers | sort | uniq -c
```

```text
     15   B
     59  FF
     12  RR
   1574  TS
     69 IDL
```

Los FIFO son sobre todo hilos del kernel (`migration/N`, prioridad 99) y el bucle de audio de PipeWire (`data-loop`, 83 a 88): el audio no puede esperar a una compilación. Pasar a tiempo real exige `CAP_SYS_NICE` o un `RLIMIT_RTPRIO` mayor que 0; en mi máquina, el grupo `audio` lo tiene a 99 (`/etc/security/limits.d/20-audio.conf`), y `chrt -f 10 orden` funciona sin root.

En Python, el cambio de clase lo hace un hijo, para no tocar al proceso que ejecuta el ejemplo:

```python
import os
import sys

print(os.sched_getscheduler(0) == os.SCHED_OTHER)  # => True

sys.stdout.flush()
pid = os.fork()
if pid == 0:                                         # hijo
    try:
        antes = os.nice(0)
        despues = os.nice(5)                         # subir nice: siempre se puede
        os.sched_setscheduler(0, os.SCHED_IDLE, os.sched_param(0))
        bien = despues - antes == 5 and os.sched_getscheduler(0) == os.SCHED_IDLE
        os._exit(0 if bien else 1)
    except BaseException:
        os._exit(2)
_, estado = os.waitpid(pid, 0)
print(os.waitstatus_to_exitcode(estado))  # => 0
```

## Afinidad: en qué CPU corre cada tarea

El planificador mueve tareas entre CPU para equilibrar la carga, aunque intenta no hacerlo (la caché se queda atrás) y conoce la topología (hilos SMT, L3 compartida). La **afinidad** restringe en qué CPU puede correr una tarea: `taskset -c 0-3 orden` en la terminal, `sched_setaffinity` en C y en Python. En Linux, la afinidad es **de cada hilo**: el PID 0 se refiere al hilo que llama.

```python
mias = os.sched_getaffinity(0)
una = min(mias)
os.sched_setaffinity(0, {una})
print(os.sched_getaffinity(0) == {una})  # => True
os.sched_setaffinity(0, mias)                        # restaurar
print(os.process_cpu_count() == len(mias))  # => True
```

`os.cpu_count()` dice cuántas CPU tiene la máquina; `os.process_cpu_count()` (Python 3.13) cuántas puede usar **este proceso** según su afinidad. Ninguna de las dos ve la cuota de CPU de un contenedor, como verás al final.

## La carga del sistema no es el % de CPU

Los tres primeros números de `/proc/loadavg` (y de `uptime` y `top`) son la **carga media** de 1, 5 y 15 minutos: una media con decaimiento exponencial del **número de tareas** que quieren CPU, no un porcentaje. Una carga de 16 en mi máquina de 16 CPU lógicas es plena ocupación; en un servidor de 4, son 12 tareas esperando turno.

En Linux hay un matiz importante: la carga cuenta las tareas en **R y también en D** (dormidas sin interrupción, normalmente esperando al disco o a un sistema de ficheros de red). Un servidor con un NFS colgado puede tener carga 50 y la CPU al 0 %: 50 procesos atascados en estado D. Otros Unix solo cuentan R. Para la CPU usada, mira `top` o `/proc/stat`; para cuánto **esperan** las tareas por CPU, `/proc/pressure/cpu` (capítulo 24).

## Límites de CPU en contenedores

Un contenedor con `--cpus=1.5` no tiene 1,5 CPU: tiene una **cuota** en su cgroup (`cpu.max`), con el formato `cuota periodo`. `150000 100000` significa «150 ms de CPU cada 100 ms de reloj, sumando todos sus hilos». Si los gasta antes de que acabe el periodo, el kernel **lo congela** (*throttling*) hasta el siguiente. Lo probé con un bucle de Python de 2 s en un cgroup del 25 %:

```bash
systemd-run --user --scope -q -p CPUQuota=25% python3 quemar.py
```

```text
reloj: 2.07 s   CPU: 0.51 s
25000 100000
usage_usec 512547
…
nr_periods 21
nr_throttled 21
throttled_usec 1559044
```

(Salida recortada; `quemar.py` gira 2 s y luego imprime su `cpu.max` y su `cpu.stat`.) Consiguió 0,51 s de CPU en 2,07 s y fue congelado en los 21 periodos.

Para un servidor, las consecuencias son poco intuitivas. Con 8 hilos activos, una cuota de 100 ms se gasta en 12,5 ms y el resto del periodo el proceso está parado: **picos de latencia** con la CPU media al 30 %. Y `os.cpu_count()` dentro del contenedor dice las CPU de la máquina, no la cuota. Configura los *workers* según la cuota, vigila `nr_throttled` y, si se puede, usa `cpu.weight` (reparto proporcional) en vez de cuotas duras. Los cgroups por dentro, en el capítulo 23.

## Resumen

- El planificador decide qué tarea ejecutable corre en cada CPU y cuánto, equilibrando rendimiento, latencia y equidad.
- El temporizador permite **expulsar** a quien no suelta la CPU. `/proc/<pid>/status` cuenta los cambios voluntarios e involuntarios.
- Un cambio de contexto guarda y carga registros y, entre procesos, la tabla de páginas: microsegundos más cachés frías.
- FIFO sufre el efecto convoy; SJF exige conocer el futuro; *round robin* reparte turnos; las prioridades fijas causan inanición; MLFQ aprende quién es interactivo.
- Linux pasó de O(1) a CFS (tiempo virtual y pesos) y a **EEVDF** (6.6: retraso, elegibilidad y plazos según la rodaja). `nice` cambia el peso.
- Las clases (*deadline*, FIFO/RR, normal, sched_ext) tienen prioridad estricta entre sí. La afinidad ata hilos a CPU.
- La carga media cuenta tareas en R y en D: no es un % de CPU.
- La cuota de CPU de un cgroup congela al contenedor cuando la gasta: picos de latencia y `nr_throttled`.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un servidor de 8 CPU muestra una carga de 40 y <code>top</code> dice que la CPU está ociosa al 95 %. ¿Qué puede estar pasando y cómo lo confirmas?</summary>

La carga de Linux cuenta las tareas ejecutables (R) **y** las que duermen sin interrupción (D). Si la CPU está ociosa, esas 40 tareas no esperan CPU: casi seguro están en D, bloqueadas en E/S que no avanza, típicamente un disco saturado o un sistema de ficheros de red (NFS, un volumen remoto) que no responde.

Para confirmarlo, busca procesos en estado D (`ps -eo state,pid,wchan:30,cmd | awk '$1=="D"'`): `wchan` dice en qué función del kernel duermen. Añadir CPU no arreglaría nada.
</details>

<details class="ej" markdown="1">
<summary>2. Añade al simulador el <b>tiempo de respuesta</b> medio (desde que llega una tarea hasta que se ejecuta por primera vez) y compara FIFO con <i>round robin</i> de 2 ms.</summary>

El diagrama de Gantt ya tiene la información: la primera aparición de cada tarea es el momento en que empieza.

```python
def respuesta(tareas, gantt):
    tiempos = [gantt.index(n) - llegada for n, llegada, _, _ in tareas]
    return sum(tiempos) / len(tiempos)

gantt_fifo, _ = simular(tareas, fifo)
gantt_rr, _ = simular(tareas, fifo, quantum=2)
print(respuesta(tareas, gantt_fifo))  # => 6.25
print(respuesta(tareas, gantt_rr))  # => 1.75
```

Con FIFO, C y D esperan a que acaben A y B; con *round robin*, cada tarea empieza tras pocos turnos. El tiempo total es el mismo, pero la respuesta mejora: es lo que evita que una petición lenta deje a las demás sin atender.
</details>

<details class="ej" markdown="1">
<summary>3. Una API con uvicorn corre en Kubernetes con un límite de 1 CPU. Arranca con <code>--workers $(nproc)</code> en un nodo de 32 CPU y tiene picos de p99 de 100 ms con la CPU media al 40 %. Explica qué pasa.</summary>

`nproc` (y `os.cpu_count()`) dentro del contenedor dice 32, porque el límite de Kubernetes no es una afinidad sino una **cuota** del cgroup: `cpu.max` vale `100000 100000`. Se arrancan 32 *workers* que compiten por 100 ms de CPU cada 100 ms. En un pico, varios *workers* trabajan a la vez, gastan la cuota en unos milisegundos y el kernel congela el cgroup entero hasta el siguiente periodo: las peticiones que llegan en ese hueco esperan hasta 100 ms, aunque la media de CPU sea baja. Además, 32 procesos de Python ocupan memoria para nada.

Lo confirman `nr_throttled` y `throttled_usec` en `/sys/fs/cgroup/cpu.stat` dentro del contenedor, si crecen con los picos. El arreglo: *workers* según la cuota (uno o dos con 1 CPU, y más réplicas), y plantearse si basta con una petición (`requests`, que se traduce en `cpu.weight`) en lugar de un límite duro.
</details>
