# Aislamiento: de `chroot` a los contenedores

Cuando haces `docker run`, no arranca ningún sistema operativo: no hay firmware, ni gestor de arranque, ni kernel nuevo (capítulo 3). Hay un proceso normal del anfitrión al que el kernel enseña una versión recortada del mundo: otra raíz, otra lista de procesos, otra red, otro nombre de máquina, un tope de memoria y llamadas al sistema prohibidas. «Contenedor» no es un concepto del kernel: es un proceso al que se le aplican a la vez varias piezas que el kernel ofrece por separado.

Vas a ver esas piezas una a una (`chroot`, **namespaces**, **cgroups**, **seccomp** y *capabilities*), a montar un contenedor a mano, sin root ni Docker, sobre el sistema de ficheros de Alpine, y a compararlo con una máquina virtual. Docker como herramienta queda para el libro previsto *Docker y contenedores*.

## Qué hay que aislar

Un proceso normal ve y puede tocar muchas cosas compartidas. Para cada una, el kernel tiene una pieza:

| Qué ve o usa el proceso | Pieza del kernel |
|---|---|
| El árbol de ficheros, desde `/` | `chroot`/`pivot_root` y el namespace de montajes |
| Los demás procesos y sus PID | Namespace PID |
| Interfaces de red, puertos, rutas | Namespace de red |
| El nombre de la máquina | Namespace UTS |
| Memoria compartida y colas System V | Namespace IPC |
| Quién es root, qué UID son suyos | Namespace de usuario |
| Cuánta CPU, memoria y procesos gasta | cgroups |
| Qué llamadas al sistema puede hacer | seccomp |
| Qué partes del poder de root tiene | *Capabilities* (capítulo 22) |

Los namespaces controlan **qué ve** el proceso; los cgroups, **cuánto gasta**; seccomp y las *capabilities*, **qué puede hacer**. Un *runtime* como runc (el de Docker) es un programa que llama a todo esto en orden y luego hace `exec` de tu proceso.

## `chroot` y por qué no basta

La pieza más antigua es `chroot(2)` (de 1979, en Unix V7): cambia el directorio que el proceso considera `/`. Después, toda ruta absoluta se resuelve desde ahí, y `..` en la nueva raíz no sube más. Para probarlo necesitas un árbol de ficheros con programas dentro. Lo saco de la imagen oficial de Alpine (8,4 MB):

```bash
docker create --name exportar alpine
docker export exportar -o alpine.tar && docker rm exportar
mkdir raiz && tar -xf alpine.tar -C raiz
```

`chroot` necesita `CAP_SYS_CHROOT`. Sin ser root, la consigues dentro de un namespace de usuario (`unshare -r`, que verás enseguida):

```bash
unshare -r chroot raiz /bin/sh -c 'cat /etc/alpine-release; ls /'
```

```text
3.24.4
bin
dev
etc
…
```

Dentro, `/` es Alpine: sus programas, su `/etc`, su musl en vez de la glibc del anfitrión. Pero **solo** ha cambiado el sistema de ficheros. Si le dejo ver el `/proc` del anfitrión, el proceso «encerrado» ve todo lo demás:

```bash
unshare -rm sh -c 'mount --rbind /proc raiz/proc && chroot raiz /bin/sh -c "ps | wc -l; hostname; tail -n +3 /proc/net/dev | cut -d: -f1"'
```

```text
494
cachyOSberto
    lo
enp5s0
docker0
…
```

(Recortada.) Casi 500 procesos del anfitrión, su nombre y sus interfaces. Desde un `chroot` se puede mandar señales fuera (capítulo 7), usar la red y, siendo root, **escaparse** (`chroot(2)` explica cómo: hacer `chroot` en un subdirectorio sin `chdir` y subir con `..`). Nunca fue un mecanismo de seguridad. Los *runtimes* usan `pivot_root(2)`, que cambia la raíz de todo el namespace de montajes y permite desmontar la vieja.

## Namespaces: cada proceso, su propia vista

Un **namespace** envuelve un recurso global del kernel de forma que los procesos de dentro vean su propia copia. Cada proceso pertenece a exactamente un namespace de cada tipo, y al arrancar todos comparten los iniciales. Linux tiene ocho tipos, añadidos uno a uno (según `namespaces(7)`): montajes (2.4.19, en 2002), UTS e IPC (2.6.19), PID (2.6.24), red (2.6.24, completo en la 2.6.29), usuario (completo en la 3.8), cgroup (4.6) y tiempo (5.6, para que un contenedor migrado no vea saltar sus relojes monótonos).

Los de un proceso están en `/proc/<pid>/ns`, como enlaces simbólicos con el tipo y un número de inodo que identifica a cada namespace:

```bash
ls -l /proc/self/ns
```

```text
lrwxrwxrwx 1 bertobm bertobm 0 dic  1 23:58 cgroup -> cgroup:[4026531835]
lrwxrwxrwx 1 bertobm bertobm 0 dic  1 23:58 ipc -> ipc:[4026531839]
lrwxrwxrwx 1 bertobm bertobm 0 dic  1 23:58 mnt -> mnt:[4026531832]
lrwxrwxrwx 1 bertobm bertobm 0 dic  1 23:58 net -> net:[4026531833]
lrwxrwxrwx 1 bertobm bertobm 0 dic  1 23:58 pid -> pid:[4026531836]
…
```

Dos procesos están en el mismo namespace si esos números coinciden:

```python
import os

def espacios(pid="self"):
    return {n: os.readlink(f"/proc/{pid}/ns/{n}") for n in os.listdir(f"/proc/{pid}/ns")}

mios = espacios()
print(sorted(mios)[:5])  # => ['cgroup', 'ipc', 'mnt', 'net', 'pid']
print(mios == espacios(os.getppid()))  # => True
```

Tres llamadas los manejan: `clone` con banderas `CLONE_NEW*` crea un hijo en namespaces nuevos; `unshare` mete en ellos al propio proceso (el de PID, solo a sus hijos futuros); y `setns` entra en uno existente a través de su fichero en `/proc/<pid>/ns` (lo que hace `docker exec`). `lsns` los lista:

```bash
lsns -o NS,TYPE,NPROCS,PID,COMMAND
```

```text
        NS TYPE   NPROCS    PID COMMAND
4026531832 mnt       100    955 /usr/bin/startplasma-wayland
4026531833 net        82    955 /usr/bin/startplasma-wayland
4026531836 pid        82    955 /usr/bin/startplasma-wayland
…
4026532936 pid         1 545193 /opt/brave-bin/brave --type=
4026532937 pid         1 544551 /opt/brave-bin/brave --type=
```

(Recortada.) Aparece un cliente inesperado: el navegador, que encierra cada pestaña en sus propios namespaces y con un filtro seccomp.

## El namespace de usuario: root sin serlo

Crear un namespace de red o hacer `chroot` exige `CAP_SYS_ADMIN` o `CAP_SYS_CHROOT`. El namespace de **usuario** rompe ese círculo: un usuario normal puede crear uno, y dentro es root, con **todas** las *capabilities*, pero solo sobre lo que pertenece a ese namespace. El kernel traduce los UID con una tabla, `uid_map`:

```bash
unshare -r sh -c 'id; cat /proc/self/uid_map'
```

```text
uid=0(root) gid=0(root) grupos=0(root),65534(nobody)
         0       1000          1
```

`0 1000 1` significa: el 0 de dentro es el 1000 de fuera, para 1 UID. Lo que no está en el mapa sale como `nobody` (mis grupos del anfitrión). Y como el dueño real de un fichero es el UID de fuera, lo que «root» crea dentro es mío fuera:

```text
(dentro)  -rw-r--r--    1 root     root    0 Dec  1 22:59 /yo-estuve-aqui
(fuera)   -rw-r--r-- 1 1000 1000 0 dic  1 23:59 raiz/yo-estuve-aqui
```

Compáralo con el fichero de root que dejó Docker en el capítulo 22. Esta es la base de los contenedores **sin root** (Podman, Docker *rootless* o `userns-remap`). Sin privilegios solo puedes mapear tu propio UID; para tener dentro los 65.536 que espera una distribución, `/etc/subuid` y `/etc/subgid` reservan rangos por usuario, y `newuidmap` y `newgidmap` (con *capabilities* de fichero, capítulo 22) escriben mapas más grandes:

```bash
cat /etc/subuid; unshare --user --map-root-user --map-auto cat /proc/self/uid_map
```

```text
bertobm:100000:65536
         0       1000          1
         1     100000      65536
```

Que cualquiera pueda ser root dentro de un namespace abre superficie de ataque: código del kernel que antes solo alcanzaba root queda al alcance de cualquiera. Por eso Ubuntu, desde la 24.04, lo restringe con AppArmor, y el perfil seccomp de Docker prohíbe `unshare` en los contenedores.

## PID, UTS, red y montajes

El **UTS** (por la estructura `utsname` de `uname`) aísla el nombre de la máquina:

```bash
unshare -ru sh -c 'hostname cajita; hostname'; hostname
```

```text
cajita
cachyOSberto
```

El de **red** empieza con solo `lo`, apagada (Docker añade un par `veth`, un cable virtual con un extremo en el puente `docker0`; eso, en el libro previsto *Redes*):

```bash
unshare -rn ip -o link
```

```text
1: lo: <LOOPBACK> mtu 65536 qdisc noop state DOWN mode DEFAULT group default qlen 1000 …
```

El de **PID** da al primer proceso de dentro el PID 1, y `--mount-proc` monta un `/proc` nuevo (en un namespace de **montajes** nuevo) para que `ps` lo refleje:

```bash
unshare -rpf --mount-proc ps -ef
```

```text
UID          PID    PPID  C STIME TTY          TIME CMD
root           1       0  0 23:59 ?        00:00:00 ps -ef
```

Un proceso tiene un PID en cada namespace de su cadena (`NSpid` en `/proc/<pid>/status`: `653146 1`). El PID 1 de un namespace hace de `init` (capítulo 7): recoge a los huérfanos, si muere se lleva a todos los demás, y **no recibe las señales sin manejador**, ni desde fuera (salvo SIGKILL y SIGSTOP desde un namespace antepasado). Con un `sleep` como PID 1:

```text
$ kill -TERM 653371; ps -o pid,stat,args -p 653371
    PID STAT COMMAND
 653371 SN   /bin/sleep 300
$ kill -KILL 653371; ps -o pid,args -p 653371
    PID COMMAND
```

El SIGTERM no le hizo nada. Es el problema de `docker stop` con una aplicación como PID 1 que no maneja SIGTERM: a los 10 segundos llega SIGKILL. De ahí `tini` y `docker run --init` (capítulo 7).

## cgroups: cuánto puede gastar

Los namespaces no limitan nada: un proceso en su propio namespace PID puede crear procesos hasta tumbar la máquina. Los límites son cosa de los **cgroups** (*control groups*), que viste para la memoria en el capítulo 11 y para la CPU en el 6. En cgroups v2, son un árbol de directorios en `/sys/fs/cgroup`; cada proceso está en un nodo (`/proc/self/cgroup`) y cada nodo tiene ficheros de límites por controlador: `memory.max`, `cpu.max`, `pids.max`, `io.max`…

```python
with open("/proc/self/cgroup") as f:
    linea = f.read().strip()
print(linea.startswith("0::/"))  # => True
```

Una línea con `0::` indica cgroups v2. El controlador `pids` frena las «bombas de `fork`». Con `systemd-run` creo un cgroup sin root (10 tareas, 50 MB, media CPU) y dentro, un programa en Python que intenta crear 30 hijos que duermen 2 segundos:

```bash
systemd-run --user --scope -q -p TasksMax=10 -p MemoryMax=50M -p CPUQuota=50% python3 hijos.py
```

```text
cgroup: /user.slice/user-1000.slice/user@1000.service/app.slice/run-p653443-i672847.scope
pids.max 10
memory.max 52428800
cpu.max 50000 100000
hijos creados: 9 fallos: 21 BlockingIOError(11, 'Resource temporarily unavailable')
pids.current 10
```

Con 10 tareas (el propio Python y 9 hijos), `fork` falla con `EAGAIN` (`BlockingIOError` en Python). `cpu.max` es la cuota del capítulo 6: 50 ms de cada 100. Docker hace lo mismo con `--pids-limit`, `--memory` y `--cpus`. El namespace de **cgroup** hace que el proceso vea su nodo como raíz: dentro de un contenedor, `/proc/self/cgroup` dice `0::/`.

## seccomp: qué llamadas puede hacer

Un proceso de un contenedor sigue hablando con **el mismo kernel** que el anfitrión, por las mismas llamadas al sistema (capítulo 2): unas 380 en x86-64 con Linux 7.3, según las cabeceras de mi máquina. Cada una es superficie de ataque. **seccomp** (*secure computing*) permite instalar un filtro que el kernel ejecuta en **cada** llamada antes de atenderla, y que decide: permitirla, devolver un error, avisar o matar el proceso. El filtro es un pequeño programa de BPF clásico (el lenguaje de los filtros de paquetes) que recibe el número de llamada, la arquitectura y los argumentos. Este prohíbe `mkdir` y `mkdirat`:

```c
#define _GNU_SOURCE
#include <errno.h>
#include <linux/audit.h>
#include <linux/filter.h>
#include <linux/seccomp.h>
#include <stddef.h>
#include <stdio.h>
#include <string.h>
#include <sys/prctl.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <unistd.h>

#if defined(__x86_64__)
#define ARQUITECTURA AUDIT_ARCH_X86_64
#elif defined(__aarch64__)
#define ARQUITECTURA AUDIT_ARCH_AARCH64
#else
#error "añade aquí tu arquitectura"
#endif

int main(void) {
    struct sock_filter instrucciones[] = {
        // Si la llamada no viene de la arquitectura esperada, matar el proceso.
        BPF_STMT(BPF_LD | BPF_W | BPF_ABS, offsetof(struct seccomp_data, arch)),
        BPF_JUMP(BPF_JMP | BPF_JEQ | BPF_K, ARQUITECTURA, 1, 0),
        BPF_STMT(BPF_RET | BPF_K, SECCOMP_RET_KILL_PROCESS),
        // Cargar el número de la llamada: mkdir y mkdirat devuelven EPERM.
        BPF_STMT(BPF_LD | BPF_W | BPF_ABS, offsetof(struct seccomp_data, nr)),
#ifdef __NR_mkdir
        BPF_JUMP(BPF_JMP | BPF_JEQ | BPF_K, __NR_mkdir, 2, 0),
#endif
        BPF_JUMP(BPF_JMP | BPF_JEQ | BPF_K, __NR_mkdirat, 1, 0),
        BPF_STMT(BPF_RET | BPF_K, SECCOMP_RET_ALLOW),
        BPF_STMT(BPF_RET | BPF_K, SECCOMP_RET_ERRNO | EPERM),
    };
    struct sock_fprog programa = {
        .len = sizeof instrucciones / sizeof instrucciones[0],
        .filter = instrucciones,
    };

    printf("%d\n", mkdir("antes", 0700));               // => 0
    rmdir("antes");
    if (prctl(PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0) != 0 ||
        prctl(PR_SET_SECCOMP, SECCOMP_MODE_FILTER, &programa) != 0) {
        perror("seccomp");
        return 1;
    }
    int r = mkdir("despues", 0700);
    printf("%d %s\n", r, strerror(errno));             // => -1 Operation not permitted
    printf("%d\n", rmdir("no-existe") == -1 && errno == ENOENT);  // => 1
    return 0;
}
```

Los `BPF_JUMP` llevan dos desplazamientos (si es cierto y si es falso), contados en instrucciones. La comprobación de arquitectura no es paranoia: en x86-64 se pueden hacer llamadas de 32 bits, **con otra numeración**, que un filtro que solo mira `nr` dejaría pasar. `PR_SET_NO_NEW_PRIVS` es obligatorio sin privilegios: si no, podrías engañar con errores falsos a un programa setuid (capítulo 22). El filtro se hereda en `fork`, se conserva en `exec` y no se puede quitar.

El perfil por defecto de Docker, según su documentación, desactiva unas 44 llamadas de más de 300 (con `EPERM`): cargar módulos, `reboot`, `mount`, `unshare`, cambiar el reloj… Se ve en `/proc/self/status`:

```bash
grep Seccomp /proc/self/status; docker run --rm alpine grep Seccomp /proc/self/status
docker run --rm alpine unshare -r id
```

```text
Seccomp:	0
Seccomp_filters:	0
Seccomp:	2
Seccomp_filters:	1
unshare: unshare(0x10000000): Operation not permitted
```

`0` es sin filtro y `2`, modo filtro (el `1` es el modo estricto original, de 2005: solo `read`, `write`, `exit` y `sigreturn`). El `unshare` del anfitrión falla dentro.

## *Capabilities*

La última pieza la viste en el capítulo 22: Docker deja a root dentro del contenedor solo 14 de las 41 *capabilities*. Sin `CAP_SYS_ADMIN`, por ejemplo, root no puede montar nada:

```bash
docker run --rm alpine sh -c 'mkdir /x && mount -t tmpfs none /x'
```

```text
mount: permission denied (are you root?)
```

Lo es, pero ser root ya no es un todo o nada. `docker run --privileged` devuelve todas las *capabilities*, quita seccomp y da acceso a los dispositivos: a efectos prácticos, quita el aislamiento.

## Un contenedor a mano

Con todas las piezas, este es un contenedor completo, sin root ni Docker, sobre la raíz de Alpine de antes, con un namespace de cada tipo y un cgroup con límites:

```bash
systemd-run --user --scope -q -p MemoryMax=50M -p TasksMax=20 \
  unshare --user --map-root-user --pid --fork --mount --uts --ipc --net --cgroup \
          --mount-proc=raiz/proc \
  chroot raiz /bin/sh -c 'hostname cajita; hostname; id -u; ps -o pid,user,args;
                          tail -n +3 /proc/net/dev | cut -d: -f1; cat /proc/self/cgroup'
```

```text
cajita
0
PID   USER     COMMAND
    1 root     /bin/sh -c hostname cajita; hostname; id -u; ps -o pid,user,args; …
    5 root     ps -o pid,user,args
    lo
0::/
```

Dentro: otro nombre, root, dos procesos (el primero, PID 1), solo `lo` y el cgroup como raíz. Las piezas de Docker, salvo seccomp, `pivot_root` y la red. `strace -f` de un `unshare -rpfu --mount-proc true` enseña lo que hace (recortado):

```text
unshare(CLONE_NEWNS|CLONE_NEWUTS|CLONE_NEWUSER|CLONE_NEWPID) = 0
clone(child_stack=NULL, flags=CLONE_CHILD_CLEARTID|CLONE_CHILD_SETTID|SIGCHLD, …) = 655401
[pid 655401] write(3, "0 1000 1", 8)    = 8
[pid 655401] write(3, "deny", 4)        = 4
[pid 655401] write(3, "0 1000 1", 8)    = 8
[pid 655401] mount("none", "/", NULL, MS_REC|MS_PRIVATE, NULL) = 0
[pid 655401] mount("proc", "/proc", "proc", MS_NOSUID|MS_NODEV|MS_NOEXEC, NULL) = 0
[pid 655401] execve("/usr/bin/true", ["true"], …) = 0
```

`unshare`, un `fork` (para que el hijo sea el PID 1 del namespace nuevo), escribir los mapas de UID y GID (y `deny` en `setgroups`, que el kernel exige antes del mapa de GID a un proceso sin privilegios), hacer privados los montajes para que nada se propague al anfitrión, montar `/proc` y `exec`. Desde Python 3.12, `os.unshare` hace lo mismo, y con `os.fork`, `os.chroot` y `os.execv` puedes escribir este *runtime* en una veintena de líneas (inténtalo; necesitas un sistema que permita namespaces de usuario sin privilegios). Al terminar, borré `raiz` y `alpine.tar`.

## Un contenedor es un proceso

Desde fuera, un contenedor de Docker es lo mismo: un proceso del anfitrión.

```bash
docker run -d --name demo-libro alpine sleep 300
docker top demo-libro
ps -o pid,ppid,user,args -p 653941,653919
docker exec demo-libro ps
```

```text
UID     PID      PPID     C    STIME   TTY   TIME       CMD
root    653941   653919   14   00:00   ?     00:00:00   sleep 300
    PID    PPID USER     COMMAND
 653941  653919 root     sleep 300
 653919       1 root     /usr/bin/containerd-shim-runc-v2 -namespace moby -id c64c2e8c…
PID   USER     TIME  COMMAND
    1 root      0:00 sleep 300
    7 root      0:00 ps
```

(Recortada.) El `sleep` tiene PID 653941 fuera y 1 dentro, es de root (capítulo 22) y su padre es `containerd-shim-runc-v2`, que vigila el contenedor después de que runc lo cree y termine. Mi usuario no puede mandarle señales (`kill` da «operación no permitida»), pero sí pedírselo al demonio de Docker, que es root. Aparece en `top`, el planificador lo trata como a cualquier proceso y, si el kernel tiene un fallo explotable desde una llamada permitida, el contenedor no protege nada.

## Máquinas virtuales

Una **máquina virtual** no comparte kernel: el invitado arranca su propio kernel sobre un hardware simulado, y un **hipervisor** reparte la máquina real entre varios invitados. Desde 2005–2006, las CPU x86 tienen **virtualización por hardware**, Intel VT-x (`vmx`) y AMD-V (`svm`): el kernel invitado corre directamente en la CPU, en su propio anillo 0 (capítulo 1), y la CPU sale al hipervisor solo ante ciertas instrucciones o accesos. Las tablas de páginas anidadas (EPT, NPT) añaden un segundo nivel de traducción, de la física del invitado a la real (capítulo 14 de *Cómo funciona un ordenador*).

En Linux, el hipervisor es **KVM**, un módulo del kernel que convierte a Linux en hipervisor y se usa a través de `/dev/kvm`; un programa de espacio de usuario (QEMU, Firecracker, Cloud Hypervisor) simula los dispositivos:

```bash
grep -o -w 'svm\|vmx' /proc/cpuinfo | sort | uniq -c; lsmod | grep ^kvm; ls -l /dev/kvm
```

```text
     16 svm
kvm_amd               270336  0
kvm                  1601536  1 kvm_amd
crw-rw-rw- 1 root kvm 10, 232 nov 29 21:51 /dev/kvm
```

| | Contenedor | Máquina virtual |
|---|---|---|
| Kernel | El del anfitrión | Uno propio |
| Arranque | Lo que tarde el proceso | Segundos (un kernel entero) |
| Memoria extra | Casi ninguna | El kernel invitado y su caché |
| Frontera de aislamiento | Cientos de llamadas al sistema | La interfaz del hardware virtual |
| Otro sistema operativo | No (mismo kernel) | Sí (Windows sobre Linux) |

Por eso Docker Desktop, en macOS y Windows, ejecuta los contenedores dentro de una máquina virtual con Linux.

En medio, **gVisor** (de Google) atiende las llamadas al sistema del contenedor con un «kernel» escrito en Go en espacio de usuario, así que el código casi nunca llega al kernel real; y **Firecracker** (de AWS, el de Lambda) es un monitor de máquinas virtuales mínimo sobre KVM que, según su documentación, arranca una *microVM* en unos 125 ms.

## Resumen

- Un **contenedor** no es un objeto del kernel: es un proceso normal al que se le aplican a la vez namespaces, cgroups, seccomp y un recorte de *capabilities*, sobre otro sistema de ficheros raíz.
- `chroot` solo cambia la raíz del sistema de ficheros, y root puede escaparse. Los *runtimes* usan `pivot_root`.
- Los **namespaces** (montajes, UTS, IPC, PID, red, usuario, cgroup, tiempo) dan a cada proceso su propia vista de un recurso global: `/proc/<pid>/ns`, `lsns`, `clone`/`unshare`/`setns`.
- El namespace de **usuario** permite ser root dentro sin serlo fuera (`uid_map`): es la base de los contenedores sin root. Rangos mayores, con `/etc/subuid` y `newuidmap`.
- El PID 1 de un namespace no recibe señales sin manejador: por eso un contenedor puede ignorar `docker stop`.
- Los **cgroups** limitan lo que se gasta: `pids.max` frena las bombas de `fork`, `memory.max` y `cpu.max` el resto.
- **seccomp** filtra cada llamada al sistema con un programa BPF; Docker prohíbe unas 44 por defecto. Exige `no_new_privs` sin privilegios y no se puede quitar.
- Un contenedor comparte el **kernel** del anfitrión; una **máquina virtual** tiene el suyo, sobre virtualización por hardware (VT-x/AMD-V, KVM). gVisor y Firecracker están en medio.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué el namespace PID afecta a los hijos de quien llama a <code>unshare</code>, y no a él mismo, mientras que el de UTS cambia al propio proceso?</summary>

Porque el PID de un proceso no puede cambiar mientras vive: lo usan su padre para `waitpid`, otros para mandarle señales, ficheros de bloqueo… Así que el kernel apunta el namespace nuevo para los hijos (`pid_for_children` en `/proc/self/ns`), y el primero será su PID 1: por eso `unshare --pid` necesita `--fork`. El nombre de la máquina se consulta cada vez (`uname`), y cambiar la copia que ve el proceso no rompe nada.
</details>

<details class="ej" markdown="1">
<summary>2. Comprueba si dos procesos de tu sistema están en el mismo namespace de red y escribe una función que diga, para un PID, qué namespaces comparte contigo.</summary>

Basta con comparar los enlaces de `/proc/<pid>/ns`. Para procesos de otros usuarios, leerlos exige permisos (las mismas comprobaciones que `ptrace`, capítulo 24), así que la función devuelve `None` si no puede:

```python
def compartidos(pid):
    try:
        suyos = espacios(pid)
    except PermissionError:
        return None
    return sorted(n for n in mios if suyos.get(n) == mios[n])

print(compartidos(os.getpid()) == sorted(mios))  # => True
print(compartidos(os.getppid())[:3])  # => ['cgroup', 'ipc', 'mnt']
```

Prueba con el PID de una pestaña del navegador (`lsns -t pid`): comparte unos y no otros.
</details>

<details class="ej" markdown="1">
<summary>3. Un compañero quiere ejecutar en vuestro servidor de CI código que suben usuarios externos, «dentro de un contenedor de Docker, que ya está aislado». ¿Qué riesgos le señalas y qué alternativas?</summary>

El contenedor comparte el kernel: el código externo tiene delante cientos de llamadas al sistema que seccomp permite, y un fallo explotable en una da acceso al anfitrión y a los demás trabajos, con sus secretos. Por defecto corre como root sin namespace de usuario, así que una escapada da root en el anfitrión; y si alguien monta el socket de Docker dentro, no hay aislamiento (capítulo 22).

Lo mínimo: sin root dentro (`USER`), con namespace de usuario (*rootless* o `userns-remap`), `--cap-drop=ALL`, `--security-opt no-new-privileges`, límites (`--memory`, `--pids-limit`, `--cpus`) y sin red si no la necesita. Pero para código hostil lo habitual es poner una frontera de kernel por medio: gVisor o una microVM (Firecracker, Kata Containers), como hacen los proveedores que ejecutan código de terceros.
</details>
