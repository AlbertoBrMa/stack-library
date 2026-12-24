# Qué es un sistema operativo

En *Cómo funciona un ordenador* bajaste hasta el fondo: bits, una CPU que ejecuta instrucciones, cachés, una MMU que traduce direcciones y dispositivos que avisan con interrupciones. Pero aquel libro dejaba a menudo una frase en el aire: «esto lo decide el sistema operativo». Quién elige qué programa usa la CPU, quién rellena la tabla de páginas, quién atiende el fallo de página o la interrupción del disco. Este libro sube un nivel y responde a esas preguntas: qué hace el **kernel** con el hardware que ya conoces.

En este capítulo verás qué problema resuelve un sistema operativo, por qué tu programa no puede tocar el hardware aunque quiera (lo comprobarás), qué partes son de verdad el sistema operativo, cómo se organizan los kernels de Linux, Windows y macOS, qué es una distribución y qué procesos hay vivos ahora mismo en tu máquina. Al final tienes el mapa del libro.

## El problema: muchos programas, un solo hardware

Mientras lees esto, en tu ordenador corren el navegador, el editor, quizá un `uvicorn` con tu API, un PostgreSQL en Docker y cientos de cosas que no lanzaste tú. Todos comparten **una** CPU con pocos núcleos, **una** RAM y **un** disco. Si cada programa manejara el hardware por su cuenta, habría tres problemas:

1. **Cada programa tendría que saber hablar con cada dispositivo**: tu API tendría que programar el controlador NVMe de cada fabricante.
2. **Nadie repartiría**: un bucle infinito se quedaría con la CPU para siempre; un programa que pide toda la RAM dejaría sin nada a los demás.
3. **Nadie protegería a unos de otros**: un puntero mal calculado en el navegador podría escribir en la memoria de PostgreSQL, y cualquier programa podría leer el disco entero.

El sistema operativo resuelve los tres con tres tareas:

- **Abstraer**: conceptos sencillos e iguales para todos (ficheros, procesos, *sockets*, memoria virtual) en lugar de registros de dispositivos. Tu `open("datos.csv")` funciona igual en un NVMe que en un *pendrive*.
- **Repartir**: decidir quién usa cada recurso y cuándo: la CPU (capítulo 6), la RAM (capítulos 9 a 11), el disco.
- **Aislar**: impedir que un programa lea o rompa lo de otro, o lo del sistema. La memoria virtual (capítulo 14 de *Cómo funciona un ordenador*) lo hace posible en hardware; el sistema operativo la programa.

Todo el libro son variantes de esas tres tareas: un contenedor de Docker es aislamiento y reparto llevados más lejos (capítulo 23); un descriptor de fichero, una abstracción (capítulo 17).

## El kernel y el espacio de usuario

«Sistema operativo» tiene dos significados. En sentido amplio, todo lo que viene instalado: escritorio, terminal, utilidades. En sentido estricto, el de este libro, el **kernel** (núcleo): el único programa que corre con todos los privilegios del hardware.

El kernel se carga al arrancar (capítulo 3) y se queda en memoria hasta que apagas. No es un proceso que «corre de fondo»: es código que se ejecuta cuando algo lo invoca, de tres maneras:

- Un programa le pide algo con una **llamada al sistema** (*system call*): abrir un fichero, reservar memoria, crear un proceso (capítulo 2).
- Un dispositivo lanza una **interrupción**: ha llegado un paquete de red, el disco ha terminado una lectura, el temporizador ha hecho tic (capítulo 21 de *Cómo funciona un ordenador*).
- La CPU lanza una **excepción** al ejecutar una instrucción: un fallo de página, una división por cero, una instrucción prohibida.

Todo lo demás, incluidos tus programas, corre en el **espacio de usuario** (*user space*), con privilegios reducidos. La memoria también se divide así: en x86-64, la mitad alta de las direcciones virtuales es del kernel (capítulo 14 del libro anterior), en páginas con el bit **usuario** a 0 que un programa no puede leer ni escribir.

![Diagrama de capas, de arriba abajo. Arriba, el espacio de usuario (anillo 3): tu API, PostgreSQL, bash, systemd… y, debajo, las bibliotecas glibc, libssl, libpython… En medio, el kernel (anillo 0): procesos, memoria, ficheros y red; planificador, drivers y seguridad. Abajo, el hardware: CPU, RAM, NVMe, red, GPU y teclado. Entre el espacio de usuario y el kernel, una flecha de doble sentido: las llamadas al sistema. Entre el kernel y el hardware, otra: interrupciones, MMU y E/S.](figures/01-os-layers.svg "Las tres capas y lo que las comunica")

## Los modos de la CPU: por qué tu programa no puede tocar el hardware

Que un programa «no pueda» tocar el hardware no es una norma de buena educación: lo impone la CPU con sus **modos de privilegio**. En x86-64 se llaman **anillos** (*rings*), del 0 (todo permitido) al 3 (lo mínimo). Hay cuatro, pero Linux, Windows y macOS usan dos: el **anillo 0** para el kernel y el **anillo 3** para los programas. ARM llama a lo mismo niveles de excepción: EL0 para los programas, EL1 para el kernel.

El anillo actual lo guardan los dos bits bajos del registro de segmento de código, `cs` (el *current privilege level*, CPL). En el anillo 3, la CPU se niega a ejecutar las **instrucciones privilegiadas**: las que paran el procesador (`hlt`), cambian la tabla de páginas (escribir en `cr3`), desactivan las interrupciones (`cli`) o hablan con puertos de E/S (`in`, `out`). Si un programa lo intenta, la CPU lanza una excepción de **protección general** (*general protection fault*), entra en el kernel, y el kernel decide qué hacer con el culpable: en Linux, enviarle la señal SIGSEGV (capítulo 7).

Compruébalo. Este programa lee su anillo y luego crea un proceso hijo (con `fork`, que verás en el capítulo 4) que intenta ejecutar `hlt`:

```c
#define _GNU_SOURCE                 // fork, waitpid, sigabbrev_np: POSIX y glibc
#include <signal.h>
#include <stdio.h>
#include <string.h>
#include <sys/wait.h>
#include <unistd.h>

int main(void) {
    unsigned short cs;
    __asm__("mov %%cs, %0" : "=r"(cs));          // copiar el registro cs a una variable
    printf("anillo actual: %d\n", cs & 3);  // => anillo actual: 3
    fflush(stdout);

    pid_t pid = fork();                          // un proceso hijo, copia de este
    if (pid == 0) {
        __asm__ volatile("hlt");                 // instrucción privilegiada
        _exit(0);                                // no se llega a ejecutar
    }
    int estado;
    waitpid(pid, &estado, 0);                    // esperar a que el hijo termine
    if (WIFSIGNALED(estado))
        printf("el hijo murió por: SIG%s\n", sigabbrev_np(WTERMSIG(estado)));  // => el hijo murió por: SIGSEGV
    return 0;
}
```

Dos novedades de C. `#define _GNU_SOURCE` tiene que ir **antes** de los `#include`: los ejemplos se compilan con `-std=c17`, que solo declara lo del estándar de C, y `fork`, `waitpid` o `sigabbrev_np` son de POSIX o de glibc; la macro pide a las cabeceras que las declaren. Y `__asm__` mete una instrucción de ensamblador (capítulo 9 del libro anterior) en el código C.

El hijo muere por SIGSEGV aunque no ha tocado ninguna dirección de memoria mala: el *segmentation fault* es la forma en que Linux comunica cualquier excepción de protección. El kernel deja constancia en su registro, que puedes leer con `journalctl -k` (capítulo 3). En mi máquina, tras ejecutarlo:

```bash
journalctl -k --since "-1min"
```

```text
dic 01 23:49:12 cachyOSberto kernel: traps: anillo[588511] general protection fault ip:558efd2f3213 sp:7fffa8c9d800 error:0 in anillo[1213,558efd2f3000+1000]
```

Entonces, ¿cómo escribe un programa en un fichero? Pidiéndoselo al kernel con la instrucción `syscall`, la puerta controlada del anillo 3 al 0: salta a una dirección fija que eligió el kernel, no el programa (capítulo 2).

!!! nota "Garantía frente a detalle"
    Cualquier sistema operativo con protección de memoria necesita un modo privilegiado; cuántos hay y cómo se llaman depende de la arquitectura. El CPL en `cs` y `hlt` son de x86-64, y la señal (SIGSEGV) es una decisión de Linux: otro sistema u otra arquitectura puede usar otra, como SIGILL.

## Qué hace el kernel y qué no

Mucho de lo que llamas «Linux» no es el kernel: si tiene PID y puedes matarlo con `kill`, es espacio de usuario.

| Pieza | ¿Es el kernel? | Qué es |
|---|---|---|
| Planificador, memoria virtual, VFS, pila TCP/IP, drivers | Sí | Código del kernel, anillo 0 |
| glibc (`printf`, `malloc`, `fopen`) | No | Biblioteca que se enlaza en tu proceso (capítulo 15 del libro anterior) |
| bash, zsh, fish | No | Un programa que lee órdenes y crea procesos (capítulo 8) |
| systemd | No | El primer proceso, PID 1 (capítulo 3) |
| Docker (`dockerd`, `containerd`) | No | Programas que configuran piezas del kernel (capítulo 23) |
| El intérprete de Python | No | Un programa más, que usa glibc |

glibc se confunde a menudo con el kernel. Cuando llamas a `write` en C (o Python escribe en un fichero), llamas a una **función de glibc** que prepara los registros y ejecuta `syscall`. Y glibc añade mucho por encima: `printf` acumula el texto en un *buffer*, `malloc` gestiona su propio montón y solo a veces pide memoria al kernel (capítulo 10). Puedes preguntar desde Python qué biblioteca de C usa tu proceso:

```python
import os

version = os.confstr("CS_GNU_LIBC_VERSION")   # None si la biblioteca de C no es glibc
print(version)
print(version is not None and version.startswith("glibc"))  # => True
```

En mi máquina imprime `glibc 2.44`. Hay otras: **musl** (la de Alpine Linux, base de muchas imágenes de Docker), Bionic en Android, libSystem en macOS. Por eso un paquete de Python con código compilado publica ruedas distintas para `manylinux` (glibc) y `musllinux`.

## Kernels monolíticos, micronúcleos e híbridos

¿Qué código debe correr en el anillo 0? Hay dos respuestas extremas y muchas intermedias.

En un **kernel monolítico**, todo el sistema operativo corre en el anillo 0 en un único espacio de direcciones: planificador, memoria, sistemas de ficheros, red y drivers. Pasar de una parte a otra es una llamada a función, y eso es rápido. El precio: un fallo en cualquier driver (la mayor parte del código) puede tumbar o comprometer el sistema entero. **Linux** es monolítico pero **modular**: carga y descarga *módulos* (como el driver de la tarjeta gráfica) mientras corre (capítulo 3). Un módulo corre en el anillo 0 con todos los privilegios: «modular» no quiere decir «aislado».

En un **micronúcleo** (*microkernel*), el anillo 0 se reduce a lo mínimo: espacios de direcciones, planificación básica y paso de mensajes. Drivers, sistemas de ficheros y red son procesos del anillo 3; si el driver del disco falla, se reinicia como cualquier programa. El precio es el rendimiento: lo que en Linux es una llamada a función aquí son mensajes y cambios de contexto. Ejemplos: MINIX 3, QNX (frecuente en coches y sistemas empotrados) y seL4, con corrección demostrada formalmente.

Los **híbridos** parten de un micronúcleo pero meten en el anillo 0 lo que debe ser rápido:

| Sistema | Kernel | Organización |
|---|---|---|
| Linux (y Android) | Linux | Monolítico con módulos cargables |
| Windows | NT | Híbrido: un núcleo pequeño al estilo de los micronúcleos, el «ejecutivo» y gran parte de los drivers y de los gráficos (`win32k`) en modo kernel |
| macOS, iOS | XNU | Híbrido: Mach (micronúcleo de Carnegie Mellon) más una capa BSD y el entorno de drivers I/O Kit, todo en modo kernel |
| FreeBSD | FreeBSD | Monolítico con módulos |

En la práctica, los grandes sistemas de escritorio y servidor ejecutan casi todo en el anillo 0: en ellos ganó el rendimiento; en los empotrados críticos, el aislamiento.

Para ti, la diferencia más visible es **la interfaz** con los programas. Linux, macOS y FreeBSD se parecen porque siguen **POSIX**, un estándar que define llamadas como `open`, `fork` o `kill` y su comportamiento. Windows tiene la suya, la API Win32 (por eso existe WSL). Cuando este libro diga «POSIX garantiza…», vale para los tres primeros; «en Linux…» es un detalle de este kernel.

## Qué es una distribución

Si el kernel es Linux, ¿qué son Ubuntu, Debian, Fedora, Arch o Alpine? Son **distribuciones**: el kernel más una selección de espacio de usuario (biblioteca de C, PID 1, shell, utilidades), un gestor de paquetes y unas decisiones por defecto. Mi máquina, la de las salidas reales de este libro, usa **CachyOS**, basada en Arch Linux, que compila el kernel con parches propios:

```bash
uname -sr && grep -E '^(NAME|ID_LIKE)=' /etc/os-release
```

```text
Linux 7.3.6-3-cachyos
NAME="CachyOS Linux"
ID_LIKE=arch
```

Un contenedor de Alpine en esa misma máquina trae su propia biblioteca (musl) y sus utilidades, pero el kernel es el mismo: un contenedor no tiene kernel propio (capítulo 23).

```bash
docker run --rm node:24-alpine sh -c 'uname -sr; grep PRETTY /etc/os-release'
```

```text
Linux 7.3.6-3-cachyos
PRETTY_NAME="Alpine Linux v3.24"
```

Consecuencia práctica: una imagen «de Ubuntu 22.04» usa el kernel del servidor donde corre, no el de Ubuntu 22.04. Si tu aplicación necesita una llamada al sistema reciente, lo que cuenta es el kernel del anfitrión.

## Un primer vistazo: los procesos de tu máquina

Un **proceso** es un programa en ejecución, con su memoria, sus ficheros abiertos y su identificador, el **PID** (capítulo 4). La herramienta clásica para verlos es `ps`:

```bash
ps -e -o pid,ppid,user,stat,comm | head -12
```

```text
    PID    PPID USER     STAT COMMAND
      1       0 root     Ss   systemd
      2       0 root     S    kthreadd
      3       2 root     S    pool_workqueue_release
      4       2 root     I<   kworker/R-rcu_gp
      5       2 root     I<   kworker/R-sync_wq
      …
     16       2 root     S    ksoftirqd/0
     17       2 root     I    rcu_preempt
     21       2 root     S    migration/0
```

(Recortada.) Ya se ve la estructura del resto del libro:

- **PID 1, `systemd`**: el primer proceso de espacio de usuario, que el kernel lanza al terminar de arrancar (capítulo 3). Todos los programas descienden de él.
- **PID 2, `kthreadd`**: un **hilo del kernel**. El kernel también trabaja «en segundo plano» (escribir cachés al disco, mover tareas entre núcleos, trabajo diferido de las interrupciones) con tareas que corren siempre en el anillo 0, sin memoria de usuario. Todos los de PPID 2 son hilos del kernel (`ps aux` los muestra entre corchetes).
- **STAT** es el estado: `S` dormido, `I` hilo del kernel ocioso, `R` ejecutándose, `s` líder de sesión… (capítulo 4).

En mi máquina, con el escritorio abierto, había 479 procesos, 308 de ellos hilos del kernel, y 1 711 hilos en total.

`ps` no tiene magia: lee **`/proc`**, un sistema de ficheros que no está en el disco. El kernel lo fabrica al vuelo cuando lo lees: cada número es un directorio con los datos de ese proceso, y `/proc/self` es siempre el proceso que lo lee (la idea de «todo es un fichero», capítulo 17). Un `ps` mínimo en Python:

```python
def info(pid):
    """(nombre, estado, PID del padre) leídos de /proc/<pid>/stat."""
    with open(f"/proc/{pid}/stat") as f:
        datos = f.read()
    # El nombre va entre paréntesis y puede contener espacios: se corta por el último ")".
    antes, _, despues = datos.rpartition(")")
    nombre = antes.split("(", 1)[1]
    estado, ppid = despues.split()[:2]
    return nombre, estado, int(ppid)

pids = sorted(int(n) for n in os.listdir("/proc") if n.isdigit())
print(os.getpid() in pids, 1 in pids)  # => True True
print(info("self")[1], info("self")[2] == os.getppid())  # => R True
```

El propio proceso sale en `R`: mientras lee su fichero, se está ejecutando. Ahora, todos (alguno puede terminar entre que listas `/proc` y lo abres):

```python
from collections import Counter

procesos = {}
for pid in pids:
    try:
        procesos[pid] = info(pid)
    except (FileNotFoundError, ProcessLookupError):
        pass                                   # terminó mientras mirábamos

hilos_kernel = sum(1 for p in procesos.values() if p[2] == 2)
estados = Counter(p[1] for p in procesos.values())
print(len(procesos), "procesos;", hilos_kernel, "hilos del kernel;", dict(estados))
```

La salida depende de la máquina y del momento. En la mía, un rato después del `ps` de antes:

```text
492 procesos; 321 hilos del kernel; {'S': 330, 'I': 160, 'R': 2}
```

Casi todo está dormido (`S`) u ocioso (`I`), esperando a que ocurra algo; solo dos están en `R`, uno de ellos el que pregunta. Repartir la CPU entre los pocos que quieren ejecutarse es el trabajo del planificador (capítulo 6).

Usarás a menudo otros ficheros de `/proc/<pid>/`: `status` (resumen legible), `maps` (zonas de memoria, capítulos 4 y 9), `fd/` (ficheros abiertos, capítulo 17) y `limits`. macOS no tiene `/proc`: sus herramientas usan llamadas propias como `sysctl`.

## El mapa del libro

El libro sigue las tres tareas del principio, de abajo arriba:

| Parte | Capítulos | Qué responde |
|---|---|---|
| I. Qué es un sistema operativo | 1 a 3 | Qué es el kernel, cómo se le pide algo (llamadas al sistema) y cómo arranca |
| II. Procesos e hilos | 4 a 8 | Qué es un proceso, `fork` y `exec`, hilos, el planificador, las señales; proyecto: tu propia shell |
| III. Memoria | 9 a 12 | La memoria virtual vista por el kernel, `malloc` por dentro, qué pasa cuando falta memoria; proyecto: un `malloc` |
| IV. Concurrencia | 13 a 16 | Carreras, cerrojos y *futex*, sincronización, interbloqueos, comunicación entre procesos |
| V. Ficheros y E/S | 17 a 21 | Descriptores, sistemas de ficheros, caché de páginas y `fsync`, `epoll` e `io_uring`; proyecto: un sistema de ficheros |
| VI. Seguridad, aislamiento y diagnóstico | 22 a 24 | Permisos, de `chroot` a los contenedores, y cómo diagnosticar un sistema lento |

La referencia es Linux, lo que corre en tus servidores y contenedores. Los ejemplos van en Python (el módulo `os` expone las llamadas al sistema casi tal cual) y en C; las salidas de `strace` o `perf` son reales, de mi máquina. Queda fuera lo que tiene libro propio: la red a fondo (el libro previsto *Redes*), Docker como herramienta (*Docker y contenedores*) y el uso diario de la terminal y de systemd (*Linux y la terminal*).

## Resumen

- Un sistema operativo **abstrae** el hardware (ficheros, procesos, memoria virtual), lo **reparte** entre los programas y los **aísla** entre sí.
- El **kernel** es el único código con todos los privilegios. Se entra en él por **llamadas al sistema**, **interrupciones** y **excepciones**; lo demás es **espacio de usuario**.
- La CPU impone la separación: en x86-64, kernel en el **anillo 0** y programas en el **anillo 3**. Una instrucción privilegiada en el anillo 3 provoca una excepción y Linux envía SIGSEGV.
- glibc, la shell, systemd, Docker y Python son **espacio de usuario**; `write` de C es una función de glibc que ejecuta `syscall`.
- Linux es **monolítico con módulos**; los micronúcleos (MINIX 3, QNX, seL4) sacan los drivers del anillo 0; Windows NT y XNU son **híbridos**. POSIX define la interfaz común de Linux, macOS y los BSD.
- Una **distribución** es el kernel más un espacio de usuario y un gestor de paquetes. Un contenedor trae su espacio de usuario, pero usa el kernel del anfitrión.
- `ps` lee **`/proc`**, un sistema de ficheros que el kernel genera al vuelo. PID 1 es systemd; PID 2, `kthreadd`, el padre de los hilos del kernel.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Clasifica en «se ejecuta en el anillo 0» o «en el anillo 3»: <code>malloc</code> de glibc, el driver NVMe, <code>dockerd</code>, el manejador de un fallo de página, el intérprete de Python, un módulo del kernel cargado con <code>modprobe</code>.</summary>

- `malloc`: **anillo 3**, código de glibc en tu proceso. Cuando pide memoria al kernel (`brk` o `mmap`, capítulo 10), solo esa llamada se ejecuta en el anillo 0.
- Driver NVMe: **anillo 0** (en mi máquina, el módulo `nvme`).
- `dockerd`: **anillo 3**: un proceso que configura el kernel con llamadas al sistema.
- Manejador del fallo de página: **anillo 0**; la CPU salta a él con la excepción.
- Intérprete de Python: **anillo 3**.
- Módulo cargado con `modprobe`: **anillo 0**. `modprobe` es un programa del anillo 3, pero el módulo se carga dentro del kernel con todos sus privilegios: por eso exige ser root y un módulo con fallos puede tumbar el sistema.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe una función que devuelva, para un PID, la cadena de antepasados hasta el PID 1 (por ejemplo, <code>[(4321, 'python'), (4300, 'zsh'), …, (1, 'systemd')]</code>), usando la función <code>info</code> del capítulo. Comprueba que el primero es tu proceso.</summary>

Basta con seguir el campo PPID hacia arriba hasta llegar a 0 (el «padre» del PID 1 y del 2, que no existe):

```python
def antepasados(pid):
    cadena = []
    while pid != 0:
        nombre, _, ppid = info(pid)
        cadena.append((pid, nombre))
        pid = ppid
    return cadena

cadena = antepasados(os.getpid())
print(cadena[0][0] == os.getpid(), cadena[-1][0] == 1)  # => True True
```

En mi máquina, lanzado desde la terminal integrada de VS Code, la cadena es `python3` → `zsh` → dos procesos del editor (`code`) → `systemd` (el de mi usuario, `systemd --user`, que gestiona los servicios de mi sesión) → `systemd` (PID 1). Dentro de un contenedor la cadena es cortísima: el proceso principal es el PID 1 de su propio espacio de PID (capítulos 3 y 23).
</details>

<details class="ej" markdown="1">
<summary>3. Tu equipo construye una imagen de Docker basada en <code>python:3.14-alpine</code> para ahorrar espacio, y la instalación de una dependencia con código en C empieza a tardar diez minutos y a veces falla. En la imagen basada en Debian iba bien. ¿Qué tiene que ver la biblioteca de C con esto?</summary>

Alpine usa **musl**, no glibc. Las extensiones compiladas de Python se publican como ruedas para plataformas concretas: `manylinux` (enlazadas contra glibc) y, si el autor las publica, `musllinux`. Sin rueda `musllinux`, `pip` no puede usar la de `manylinux` y **compila** el código fuente dentro de la imagen: necesita compilador y cabeceras, tarda mucho y falla si falta algo.

El kernel no tiene nada que ver: es el del anfitrión en los dos casos. La diferencia está en el espacio de usuario de cada imagen. Soluciones: una imagen `slim` basada en Debian (glibc), o comprobar que todas las dependencias publican ruedas `musllinux`. Y hay diferencias de comportamiento entre musl y glibc (resolución DNS, pila por defecto de los hilos, rendimiento de `malloc`) que conviene conocer antes de cambiar.
</details>
