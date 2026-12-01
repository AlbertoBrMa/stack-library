# Usuarios y permisos

Un Dockerfile con `RUN chmod -R 777 /app` «arregla» un `Permission denied`, la imagen se publica y nadie vuelve a mirarlo. Un contenedor corre como root porque nadie escribió `USER`, y un fichero que crea en un volumen aparece en el anfitrión como de root, sin que puedas modificarlo. Un servidor necesita el puerto 80 y alguien decide arrancarlo con `sudo`. Los tres problemas vienen de no saber qué comprueba exactamente el kernel cuando un proceso intenta abrir un fichero o hacer algo delicado.

Este capítulo responde a esa pregunta: quién eres para el kernel, qué significan los bits `rwx` en ficheros y directorios, la `umask`, setuid, setgid y *sticky*, los tres UID de un proceso, las *capabilities*, `sudo`, las ACL y qué cambia todo esto en un contenedor.

## Quién eres para el kernel: UID y GID

El kernel no sabe cómo te llamas. Para él, un usuario es un número, el **UID**, y un grupo, otro, el **GID**. Cada proceso lleva sus credenciales (una `struct cred` a la que apunta su `task_struct`, capítulo 4): UID, GID principal y **grupos suplementarios**, heredados en `fork` y conservados en `exec` salvo las excepciones de este capítulo. Cada inodo guarda un UID de dueño, un GID y los bits de permisos (capítulo 18).

```bash
id
```

```text
uid=1000(bertobm) gid=1000(bertobm) grupos=1000(bertobm),3(sys),90(network),956(docker),…,998(wheel)
```

(Recortada, de mi máquina.) Los nombres no vienen del kernel: `id` los busca en `/etc/passwd` y `/etc/group` con funciones de glibc (`getpwuid`, `getgrgid`), que según `/etc/nsswitch.conf` pueden consultar también LDAP. Cada línea de `/etc/passwd` tiene siete campos: nombre, contraseña (una `x`: la cifrada está en `/etc/shadow`), UID, GID, descripción, directorio personal y shell:

```text
root:x:0:0::/root:/usr/bin/bash
nobody:x:65534:65534:Kernel Overflow User:/:/usr/bin/nologin
```

Python te da las dos vistas:

```python
import errno
import grp
import os
import pwd
import shutil
import stat
import tempfile

print(pwd.getpwuid(0).pw_name, grp.getgrgid(0).gr_name)  # => root root
print(pwd.getpwuid(os.getuid()).pw_uid == os.getuid())  # => True
```

El **UID 0** es root, y para el kernel root es ese número, no un nombre. Los UID bajos (en la mayoría de distribuciones, por debajo de 1000) son **usuarios de sistema**: `nobody` (65534), `postgres`, `nginx`… Sin contraseña ni shell válida, existen para que cada servicio corra con su propia identidad. Y como los ficheros guardan números, el UID 1000 de tu portátil y el 1000 de un contenedor son el mismo dueño para el kernel aunque se llamen `bertobm` y `node`.

## Los nueve bits: `rwx`

Cada inodo tiene 12 bits de permisos. Los nueve de abajo son `rwx` (lectura, escritura, ejecución) para tres clases: **dueño**, **grupo** y **los demás**. `ls -l` los enseña como `-rw-r--r--`; en octal, una cifra por clase (`r` = 4, `w` = 2, `x` = 1): `644`.

Cuando un proceso abre un fichero, el kernel decide así (lo describe `path_resolution(7)` y lo implementa `generic_permission` en `fs/namei.c`):

1. Si el proceso es el dueño (su UID efectivo coincide con el del inodo), se usan **solo** los bits del dueño.
2. Si no, si el GID del fichero es el suyo o uno de sus grupos suplementarios, se usan **solo** los del grupo.
3. Si no, los de los demás.

El detalle está en «solo»: se elige **una** clase y no se mira ninguna otra. Un dueño puede tener menos permisos que el resto del mundo:

```python
dir_tmp = tempfile.mkdtemp()
ruta = os.path.join(dir_tmp, "secreto.txt")
with open(ruta, "w") as f:
    f.write("hola")
os.chmod(ruta, 0o077)                          # todos menos el dueño
print(stat.filemode(os.stat(ruta).st_mode))  # => ----rwxrwx
try:
    open(ruta)
except PermissionError as e:
    print(e.errno == errno.EACCES)  # => True
```

El dueño, eso sí, siempre puede volver a hacer `chmod`. Root se salta todo esto (salvo la `x`: para ejecutar, alguna clase tiene que tenerla) gracias a una *capability* que verás más abajo. En un fichero, `x` permite a `execve` ejecutarlo; un *script* necesita además `r`, porque el intérprete de la línea `#!` tiene que leerlo.

## `rwx` en un directorio

Un directorio es una tabla nombre → inodo (capítulo 18), y sus bits significan otras cosas:

| Bit | En un directorio permite |
|---|---|
| `r` | Leer la tabla: listar los nombres (`ls`, `os.listdir`) |
| `w` | Cambiar la tabla: crear, borrar y renombrar entradas (con `x`) |
| `x` | Atravesarlo: usar un nombre de dentro para llegar a su inodo |

La `x` (*search permission* en POSIX) es la que se olvida. Para abrir `/a/b/c.txt` necesitas `x` en `/`, `/a` y `/a/b`: el kernel recorre la ruta componente a componente (capítulo 18) y comprueba cada uno. Con `x` sin `r` abres lo que sabes que está, pero no listas; con `r` sin `x` ves los nombres, pero no llegas a nada:

```python
carpeta = os.path.join(dir_tmp, "carpeta")
os.mkdir(carpeta)
with open(os.path.join(carpeta, "dentro.txt"), "w") as f:
    f.write("dato")

def probar():
    resultado = []
    try:
        resultado.append(os.listdir(carpeta))
    except PermissionError:
        resultado.append("listar: no")
    try:
        with open(os.path.join(carpeta, "dentro.txt")) as f:
            resultado.append(f.read())
    except PermissionError:
        resultado.append("abrir: no")
    return resultado

os.chmod(carpeta, 0o700)
print(probar())  # => [['dentro.txt'], 'dato']
os.chmod(carpeta, 0o600)                       # r sin x
print(probar())  # => [['dentro.txt'], 'abrir: no']
os.chmod(carpeta, 0o300)                       # x sin r
print(probar())  # => ['listar: no', 'dato']
os.chmod(carpeta, 0o700)
```

Una consecuencia que sorprende: **borrar depende del directorio, no del fichero**. Borrar es `unlink`, quitar una entrada de la tabla (capítulo 18): basta con `w` y `x` en el directorio, aunque el fichero sea de otro. En un directorio compartido con `777`, cualquiera borra lo de cualquiera; lo arregla el bit *sticky* (más abajo).

## La `umask`: los permisos con los que nace un fichero

`open` con `O_CREAT` y `mkdir` reciben un modo (Python pide `0o666` para ficheros y `0o777` para directorios), pero el kernel le quita los bits de la **umask** del proceso: el modo final es `modo & ~umask`. Con la habitual, `022`, los ficheros nacen `644` y los directorios `755`. La umask se hereda en `fork`, así que la shell la pasa a todo lo que lanzas. `os.umask` la cambia y devuelve la anterior, que hay que restaurar:

```python
print(oct(0o666 & ~0o022), oct(0o777 & ~0o022))  # => 0o644 0o755
anterior = os.umask(0o077)
privado = os.path.join(dir_tmp, "privado.txt")
with open(privado, "w"):
    pass
os.umask(anterior)
print(oct(os.stat(privado).st_mode & 0o777))  # => 0o600
```

Los programas que crean ficheros sensibles no los crean para luego hacer `chmod` (entre una cosa y otra, otro proceso podría abrirlos): fijan la umask o pasan el modo `0o600` a `open` (ejercicio 2).

## `chmod` y `chown`

`chmod` cambia los bits de permisos y solo puede hacerlo el dueño (o root). `chown` cambia el dueño y, en Linux, **solo root** puede hacerlo: si cualquiera pudiera regalar ficheros, podría saltarse las cuotas de disco de otro usuario o dejarle un fichero que parezca suyo. El dueño sí puede cambiar el grupo, pero solo a uno de los suyos:

```python
try:
    os.chown(privado, 0, -1)                   # regalárselo a root
except PermissionError:
    print("chown: denegado")  # => chown: denegado
os.chown(privado, -1, os.getgid())             # a un grupo mío: permitido
print(os.stat(privado).st_gid == os.getgid())  # => True
shutil.rmtree(dir_tmp)
```

POSIX deja abierto si un usuario normal puede hacer `chown` (`_POSIX_CHOWN_RESTRICTED`); Linux, macOS y los BSD lo restringen.

## setuid, setgid y *sticky*

**setuid** (`4000`, una `s` en la `x` del dueño): al ejecutar el programa, el proceso toma como UID efectivo el **del dueño del fichero**, no el de quien lo ejecuta. Es la forma clásica de dejar que un usuario haga algo privilegiado de forma controlada. El ejemplo de siempre es `passwd`: tú cambias tu contraseña, pero el fichero que la guarda, `/etc/shadow`, solo lo puede escribir root.

```bash
ls -l /usr/bin/passwd /usr/bin/sudo; ls -ld /tmp
```

```text
-rwsr-xr-x 1 root root  88984 jul 31 21:08 /usr/bin/passwd
-rwsr-xr-x 1 root root 289976 nov 11 01:29 /usr/bin/sudo
drwxrwxrwt 361 root root 7680 dic  1 23:52 /tmp
```

Un programa setuid root es código con privilegios que cualquiera puede lanzar, y cualquier fallo suyo es una escalada a root. Por eso son pocos (19 en `/usr/bin` en mi máquina), Linux **ignora el bit en los *scripts*** y se puede desactivar por montaje (`nosuid`) o por proceso (`PR_SET_NO_NEW_PRIVS`, que activan `docker run --security-opt no-new-privileges` y la opción `NoNewPrivileges=` de systemd, para que nada gane privilegios con un `exec`).

**setgid** (`2000`) en un ejecutable hace lo mismo con el grupo (`wall` y `write` son setgid `tty` para poder escribir en los terminales de otros). En un **directorio** significa otra cosa: lo que se cree dentro hereda el grupo del directorio, en vez del grupo principal de quien lo crea. Es lo que quieres en una carpeta de equipo.

**sticky** (`1000`, una `t` en la `x` de los demás): en un directorio, solo el dueño de un fichero (o el del directorio, o root) puede borrarlo o renombrarlo, aunque los demás tengan `w`. Es lo que hace habitable `/tmp`, `1777`: todos pueden crear, nadie puede borrar lo ajeno. En C, con `stat`:

```c
#define _GNU_SOURCE
#include <stdio.h>
#include <sys/stat.h>
#include <unistd.h>

int main(void) {
    struct stat st;
    if (stat("/tmp", &st) != 0)
        return 1;
    printf("%o\n", st.st_mode & 07777);              // => 1777
    printf("%d\n", (st.st_mode & S_ISVTX) != 0);     // => 1
    printf("%d\n", access("/etc/shadow", R_OK) == 0);  // => 0
    return 0;
}
```

El `#define _GNU_SOURCE` antes de los `#include` hace falta porque compilamos con `-std=c17`, que solo declara lo del estándar de C; con él, glibc declara también lo de POSIX y lo propio de Linux. En Python, las constantes son `stat.S_ISUID`, `S_ISGID` y `S_ISVTX`:

```python
modo = os.stat("/usr/bin/passwd").st_mode
print(bool(modo & stat.S_ISUID), stat.filemode(modo)[3])  # => True s
print(stat.filemode(os.stat("/tmp").st_mode))  # => drwxrwxrwt
```

## UID real, efectivo y guardado

Si `passwd` corre con el UID de root, ¿cómo sabe a quién le está cambiando la contraseña? Porque un proceso no tiene un UID, sino **tres** (y tres GID):

- **Real** (*real*): quién lanzó el proceso. Lo usa, por ejemplo, para decidir a quién puede mandar señales (capítulo 7).
- **Efectivo** (*effective*): el que se usa para los permisos. Un programa setuid lo cambia en el `exec`.
- **Guardado** (*saved set-user-ID*): una copia del efectivo tras el `exec`, para poder soltar privilegios y recuperarlos después.

(Linux añade un cuarto, el de sistema de ficheros, que sigue al efectivo salvo que se cambie con `setfsuid`.) Puedes verlos mientras `passwd` espera tu contraseña actual (lo lancé desde Python con un pseudoterminal y lo maté después):

```text
    PID  RUID  EUID  SUID COMMAND
 639656  1000     0     0 passwd
```

Real 1000 (yo), efectivo y guardado 0 (root, por el bit setuid). `passwd` mira el real para saber de quién es la contraseña que cambia, y usa el efectivo para poder escribir `/etc/shadow`. En un proceso normal, los tres coinciden:

```python
real, efectivo, guardado = os.getresuid()
print(real == efectivo == guardado == os.getuid())  # => True
```

Las reglas para cambiarlos (`setuid(2)`, `setresuid`) son la base de cómo **sueltan privilegios** los servidores: sin privilegios, un proceso solo puede mover su efectivo entre su real y su guardado; root puede ponerlos a cualquier valor, y si pone los tres a un UID normal, no hay vuelta atrás. Así arranca nginx: el maestro corre como root para abrir el puerto 80 y leer los certificados, y los *workers* se cambian a un usuario sin privilegios nada más hacer `fork`. El orden importa:

```c
// solo-compilar
#define _GNU_SOURCE
#include <grp.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>

static void soltar_privilegios(uid_t uid, gid_t gid) {
    // Primero los grupos y el GID: después de setuid ya no tendríamos permiso.
    if (setgroups(0, NULL) != 0 || setresgid(gid, gid, gid) != 0 ||
        setresuid(uid, uid, uid) != 0) {
        perror("soltar privilegios");
        exit(1);                       // nunca sigas como root si esto falla
    }
    if (setuid(0) == 0) {              // comprobación: no debe poder volver
        fprintf(stderr, "seguimos siendo root\n");
        exit(1);
    }
}

int main(void) {
    soltar_privilegios(65534, 65534);  // nobody
    return 0;
}
```

Si cambias el UID antes que los grupos, ya no puedes cambiar los grupos y te quedas con los suplementarios de root (por ejemplo, `disk`, acceso directo a los discos).

## *Capabilities*: trocear a root

Unix tenía dos categorías: root, que se salta todas las comprobaciones, y el resto. Para abrir el puerto 80 había que ser root entero, con permiso para cargar módulos del kernel o leer cualquier fichero. Linux partió ese poder en **capabilities** (`capabilities(7)`), piezas independientes: el kernel 7.3 de mi máquina tiene 41 (`/proc/sys/kernel/cap_last_cap` = 40, contando desde 0). Algunas:

| *Capability* | Permite |
|---|---|
| `CAP_DAC_OVERRIDE` | Saltarse los permisos `rwx` (lo que hace root con los ficheros) |
| `CAP_CHOWN` | Cambiar el dueño de cualquier fichero |
| `CAP_NET_BIND_SERVICE` | Usar puertos por debajo de 1024 |
| `CAP_NET_RAW` | *Sockets* en bruto (`ping` clásico) |
| `CAP_SYS_PTRACE` | Depurar procesos ajenos (`strace -p`, capítulo 24) |
| `CAP_SYS_ADMIN` | Un cajón de sastre: montar, muchas operaciones de administración |

Cada proceso tiene varios conjuntos: **efectivo** (lo que puede hacer ahora), **permitido** (lo que puede activar), heredable, ambiente (se conserva en `exec`) y **límite** (*bounding*, el techo). Están en `/proc/<pid>/status` como máscaras de bits:

```python
def capacidades(clave):
    with open("/proc/self/status") as f:
        for linea in f:
            if linea.startswith(clave + ":"):
                return int(linea.split()[1], 16)

print(capacidades("CapEff"), capacidades("CapPrm"))  # => 0 0
```

Un proceso normal tiene el efectivo vacío. `capsh --decode` traduce las máscaras y `getcap` enseña las *capabilities* de fichero, la alternativa fina a setuid: el ejecutable gana solo las que necesita al hacer `exec`.

```bash
getcap /usr/bin/* 2>/dev/null
```

```text
/usr/bin/btop cap_dac_read_search,cap_perfmon=ep
/usr/bin/kwin_wayland cap_sys_nice=ep
/usr/bin/newgidmap cap_setgid=ep
/usr/bin/newuidmap cap_setuid=ep
/usr/bin/rcp cap_net_bind_service=ep
…
```

(Recortada.) `=ep` significa «en el efectivo y el permitido». `newuidmap` y `newgidmap` reaparecen en el capítulo 23: son los que permiten a un usuario normal crear contenedores sin root.

Para que un servidor en Python o Node use el puerto 80 sin ser root hay tres caminos: dar la *capability* al ejecutable (`setcap cap_net_bind_service=+ep`, que se la da a **todo** programa que use ese intérprete), arrancarlo desde systemd con `AmbientCapabilities=CAP_NET_BIND_SERVICE`, o bajar el límite `net.ipv4.ip_unprivileged_port_start` (desde Linux 4.11). Docker usa el último: dentro de un contenedor vale 0. Fuera, el límite manda:

```python
import socket

with open("/proc/sys/net/ipv4/ip_unprivileged_port_start") as f:
    inicio = int(f.read())
s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
try:
    s.bind(("127.0.0.1", 80))
    pudo = True
except PermissionError:
    pudo = False
except OSError:                                # ocupado: el permiso sí estaba
    pudo = True
finally:
    s.close()
print(pudo == (inicio <= 80 or capacidades("CapEff") >> 10 & 1 == 1))  # => True
```

En mi máquina `inicio` vale 1024 y el `bind` da `PermissionError`. (El 10 es el número de `CAP_NET_BIND_SERVICE`.)

## `sudo` y el grupo `docker`

`sudo` no es una función del kernel: es un programa setuid root, como `passwd`. Arranca con UID efectivo 0, comprueba en `/etc/sudoers` si puedes ejecutar esa orden, te pide **tu** contraseña (con PAM), lo registra y, si todo va bien, pone sus tres UID a 0 (o al usuario de `-u`), limpia el entorno y hace `exec` de la orden. `run0`, de systemd 256, evita el bit setuid: pide a systemd que lance la orden como un servicio, después de consultar a polkit.

Hay atajos a root que no lo parecen. El más común entre desarrolladores es el **grupo `docker`**: da acceso al socket `/var/run/docker.sock` (capítulo 16), y el demonio, que corre como root, hace lo que le pidas, como montar `/` del anfitrión en un contenedor. La documentación de Docker lo dice: el grupo concede privilegios equivalentes a root. Mi usuario está en él, como el de casi cualquier desarrollador que usa Docker sin `sudo`.

## ACL: cuando tres clases no bastan

Los nueve bits solo dan tres clases. Si quieres que un fichero lo lea tu usuario, el grupo `devs` y además `ana`, que no está en él, no hay forma. Las **ACL** POSIX (*access control lists*) añaden entradas por usuario o grupo concreto. Funcionan sobre ext4, btrfs, XFS y tmpfs (si el kernel se compiló con ello):

```bash
setfacl -m u:nobody:r informe.txt; ls -l informe.txt; getfacl informe.txt
```

```text
-rw-r-----+ 1 bertobm bertobm 0 dic  1 23:53 informe.txt
…
user::rw-
user:nobody:r--
group::r--
mask::r--
other::---
```

(Recortada.) El `+` de `ls -l` avisa de la ACL, y la **máscara** limita lo máximo que dan las entradas añadidas (con ACL, los bits de grupo de `ls` son la máscara). Complican razonar sobre quién puede qué: si basta con grupos, mejor.

## Contenedores: root, `777` y `USER`

Un contenedor no tiene usuarios propios para el kernel: tiene procesos con UID, como cualquiera (capítulo 23). Sin `USER` en el Dockerfile, ese UID es 0:

```bash
docker run --rm alpine id
docker run --rm -v "$PWD/vol":/datos alpine touch /datos/creado-en-contenedor
ls -l vol
```

```text
uid=0(root) gid=0(root) groups=0(root),1(bin),2(daemon),3(sys),4(adm),…
-rw-r--r-- 1 root root 0 dic  1 23:53 creado-en-contenedor
```

(Recortada.) El fichero es de root **en el anfitrión**: es el mismo UID 0. Sin *user namespaces* (capítulo 23), root dentro es root fuera con algo menos de poder: Docker deja 14 *capabilities* (`CapEff` = `a80425fb`: `cap_chown`, `cap_dac_override`, `cap_setuid`, `cap_net_bind_service`…) y añade un filtro seccomp (capítulo 23). Pero `CAP_DAC_OVERRIDE` sigue ahí: si alguien escapa del aislamiento o hay un volumen mal montado, es root.

Por eso las imágenes serias corren como un usuario normal. La imagen oficial de Node trae el usuario `node` (UID 1000), y la variante sin privilegios de nginx usa `nginx` (UID 101) y escucha en el 8080:

```text
$ docker run --rm --user node node:24-alpine id
uid=1000(node) gid=1000(node) groups=1000(node),1000(node)
$ docker run --rm --user 1000 alpine grep CapEff /proc/self/status
CapEff:	0000000000000000
```

Con un UID distinto de 0 no hay *capabilities* efectivas, aunque el límite tenga 14. En un Dockerfile:

```dockerfile
FROM python:3.14-slim
RUN useradd --system --uid 10001 app
WORKDIR /app
COPY --chown=app:app . .
USER app
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

¿Y `chmod -R 777`? Da escritura sobre tu código a cualquier UID: un proceso comprometido puede reescribir la aplicación. El `Permission denied` que intentaba arreglar casi siempre era otra cosa: el proceso corre con un UID que no es el dueño de los ficheros. Se arregla con `COPY --chown` (o un `chown`) al usuario concreto, con `644` y `755`.

## macOS y Windows

macOS es un Unix y tiene todo lo anterior, más capas encima: la Protección de Integridad del Sistema (SIP) impide incluso a root modificar partes del sistema. Windows usa otro modelo (Microsoft Learn, «Access Control»): cada usuario y grupo tiene un **SID**, cada proceso lleva un **token de acceso** con sus SID y privilegios, y cada objeto tiene una **DACL**, una lista de entradas que permiten o deniegan, más rica que los nueve bits. Por eso un fichero de Windows visto desde WSL puede aparecer como `777`: WSL tiene que inventarse los bits.

## Resumen

- Para el kernel, un usuario es un **UID** y un grupo un **GID**; los nombres los pone glibc con `/etc/passwd` y `/etc/group`.
- Los **nueve bits `rwx`** se aplican a una sola clase: dueño, si no grupo, si no los demás. En un directorio, `r` lista, `w` cambia la tabla y `x` permite atravesarlo; **borrar depende del directorio**.
- La **umask** quita bits a los ficheros nuevos (`022` → `644`/`755`). `chmod` lo hace el dueño; `chown`, solo root.
- **setuid** ejecuta con el UID del dueño (`passwd`, `sudo`); **setgid** en un directorio hereda el grupo; **sticky** protege los ficheros de cada uno en `/tmp`.
- Un proceso tiene UID **real** (quién eres), **efectivo** (qué puedes) y **guardado**. Soltar privilegios: grupos, GID y UID, en ese orden, y comprobar.
- Las **capabilities** trocean a root: `CAP_NET_BIND_SERVICE` para el puerto 80, `CAP_DAC_OVERRIDE` para saltarse permisos. Se ven en `/proc/<pid>/status` y en los ficheros con `getcap`.
- `sudo` es un programa setuid root; estar en el grupo **`docker`** equivale a ser root.
- Las **ACL** añaden permisos por usuario o grupo concreto (`setfacl`, el `+` de `ls -l`).
- En un contenedor, sin `USER` eres UID 0 también en el anfitrión. Corre como un usuario normal y no uses `chmod 777`: cambia el dueño.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Tienes <code>x</code> pero no <code>r</code> en <code>/srv/datos</code>, y <code>r</code> en <code>/srv/datos/informe.csv</code>. ¿Puedes leer el informe? ¿Y hacer <code>ls /srv/datos</code>? ¿Y borrar el informe?</summary>

Puedes **leerlo**: para llegar a su inodo basta con atravesar `/srv/datos` (`x`), y luego mandan los permisos del fichero (`r`). **No puedes listar** el directorio: `ls` necesita leer su tabla de nombres (`r`). Y **no puedes borrarlo**: borrar es quitar una entrada de la tabla del directorio, lo que exige `w` y `x` en el directorio; los permisos del fichero no cuentan.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe una función <code>crear_privado(ruta, datos)</code> que cree un fichero que nadie más que tú pueda leer en ningún momento, y comprueba sus permisos.</summary>

El error típico es crear el fichero y después hacer `chmod 600`: entre las dos llamadas existe con `644`, y otro proceso puede abrirlo (y su descriptor le sigue sirviendo después, porque el permiso se comprueba al abrir). Hay que pasar el modo en el mismo `open`, con `O_EXCL` para no reutilizar un fichero que alguien haya dejado preparado:

```python
def crear_privado(ruta, datos):
    fd = os.open(ruta, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "wb") as f:
        f.write(datos)

carpeta = tempfile.mkdtemp()
clave = os.path.join(carpeta, "clave")
crear_privado(clave, b"s3cr3to")
print(oct(os.stat(clave).st_mode & 0o777))  # => 0o600
shutil.rmtree(carpeta)
```

La umask solo puede quitar bits, nunca añadirlos, así que `0o600` queda en `0o600` con cualquier umask. Es lo que hacen `tempfile.mkstemp` y `ssh-keygen`.
</details>

<details class="ej" markdown="1">
<summary>3. Un compañero propone, para que la API pueda escuchar en el 80 dentro del contenedor, quitar <code>USER app</code> del Dockerfile. ¿Qué le dices?</summary>

Que no hace falta y que es peor. No hace falta porque Docker pone `net.ipv4.ip_unprivileged_port_start` a 0 dentro del contenedor, así que un proceso sin privilegios ya puede escuchar en el 80 (y lo habitual es escuchar en el 8000 y publicar con `-p 80:8000`). Es peor porque, sin `USER`, la aplicación corre como UID 0, con `CAP_DAC_OVERRIDE` y `CAP_CHOWN`: puede cambiar cualquier fichero del contenedor y de los volúmenes, y lo que escriba será de root en el anfitrión. Si un fallo permite ejecutar código, el atacante empieza siendo root, con menos barreras para salir (capítulo 23). Y si hiciera falta un puerto bajo sin ese ajuste, lo preciso sería `CAP_NET_BIND_SERVICE`, no root entero.
</details>
