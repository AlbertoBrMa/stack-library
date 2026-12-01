# El arranque

Pulsas el botón de encendido y, unos segundos después, tienes una pantalla de login. En medio, la máquina pasa de no tener nada en la RAM a tener un kernel en el anillo 0, cientos de procesos en el anillo 3 y los discos montados. Cada etapa es un programa que sabe lo justo para cargar la siguiente, como quien se levanta tirando de sus propios cordones (de ahí *bootstrap*, *boot*).

Entender esa cadena explica qué es el PID 1 y por qué es especial, qué es la línea de órdenes del kernel, para qué sirve un `initramfs`, de dónde salen los mensajes de `dmesg`, qué es un módulo del kernel y por qué un contenedor «arranca» en una fracción de segundo. Las salidas son de mi máquina: un PC con UEFI, el gestor de arranque Limine, CachyOS y systemd.

## La cadena completa, en una tabla

Antes de entrar en cada etapa, el mapa. Cada fila carga y entrega el control a la siguiente:

| Etapa | Quién | Dónde vive | Qué deja hecho |
|---|---|---|---|
| 1. Firmware | UEFI (antes, BIOS) | Memoria flash de la placa | Hardware inicializado, gestor de arranque cargado |
| 2. Gestor de arranque | Limine, GRUB, systemd-boot | Partición EFI (FAT32) | Kernel e `initramfs` en RAM, línea de órdenes |
| 3. Kernel | Linux | Fichero `vmlinuz` | Memoria, CPU, drivers internos, primer proceso |
| 4. `initramfs` | Un sistema mínimo (aquí, con systemd) | Archivo `cpio` en RAM | El disco raíz encontrado y montado |
| 5. PID 1 | systemd | `/usr/lib/systemd/systemd` | Servicios, montajes, login |

Y cuánto tardó cada una la última vez que arranqué, según `systemd-analyze`:

```bash
systemd-analyze
```

```text
Startup finished in 14.482s (firmware) + 5.505s (loader) + 2.341s (kernel) + 1.190s (initrd) + 9.500s (userspace) = 33.020s 
graphical.target reached after 9.464s in userspace.
```

33 segundos, y casi 20 se van antes de que el kernel empiece (el firmware y el gestor dejan anotados sus tiempos en variables UEFI que systemd lee).

## Firmware: UEFI

Al encenderse, la CPU ejecuta desde una dirección fija que apunta a la memoria flash de la placa, donde está el **firmware**: en un PC actual, **UEFI**, que sustituyó a la BIOS. Su trabajo:

1. **Inicializar el hardware** (el POST): la RAM (con DDR5, el *entrenamiento* de la memoria puede llevar varios segundos), PCIe, USB, la gráfica.
2. **Elegir qué arrancar**: en una memoria no volátil (NVRAM) guarda entradas de arranque que apuntan a ficheros `.efi` de la **ESP** (*EFI system partition*), una partición FAT32 que el firmware sabe leer sin entender ext4 ni btrfs.
3. **Cargar y ejecutar** ese `.efi` (un ejecutable en formato PE, el de Windows).

Linux expone esa lista en `/sys/firmware/efi/efivars`:

```bash
efibootmgr
```

```text
BootCurrent: 0001
Timeout: 1 seconds
BootOrder: 0001,0007
Boot0001* Limine	HD(1,GPT,0740e4c7-…,0x800,0x800000)/\EFI\limine\limine_x64.efi
Boot0007* UEFI OS	HD(1,GPT,0740e4c7-…,0x800,0x800000)/\EFI\BOOT\BOOTX64.EFI…
```

(Identificadores recortados.) La primera del orden es `\EFI\limine\limine_x64.efi`, en la partición 1, la que Linux monta en `/boot` (4 GiB, `vfat`). Los 14,5 s de firmware son el POST de una placa con DDR5.

Con la BIOS clásica, el firmware leía los primeros 512 bytes del disco (el MBR), con un programa minúsculo que cargaba el resto. UEFI añade **Secure Boot**: solo ejecuta `.efi` firmados con claves de confianza, y cada etapa comprueba la firma de la siguiente (en mi máquina está desactivado).

## El gestor de arranque

El gestor de arranque (*bootloader*) es el primer programa que «sabe» de Linux. Enseña un menú si lo hay (varios kernels, un modo de rescate), carga en RAM el **kernel** (`vmlinuz`, una imagen comprimida que se descomprime sola) y el **`initramfs`**, y salta al kernel pasándole una **línea de órdenes**, como a un programa.

GRUB es el más extendido; systemd-boot, el más sencillo; mi máquina usa **Limine** (`bootctl status` dice `Product: Limine 12.11.1`). Los 5,5 s de «loader» incluyen, probablemente, la espera del menú; no he podido comprobarlo, porque `/boot` solo lo lee root. También se puede prescindir del gestor: el kernel puede compilarse como programa `.efi` (el *EFI stub*), y las **imágenes unificadas** (UKI) empaquetan kernel, `initramfs` y línea de órdenes en un solo `.efi` firmado.

## La línea de órdenes del kernel

El kernel recibe parámetros como cualquier programa, y puedes ver los del arranque actual en `/proc/cmdline`:

```bash
cat /proc/cmdline
```

```text
quiet nowatchdog splash rw rootflags=subvol=/@ root=UUID=cb7ae3f1-c738-44c1-b341-23d04b63f607
```

Cada palabra es un parámetro: `quiet` reduce los mensajes del kernel en la consola; `nowatchdog` desactiva los *watchdogs* del kernel (los vigilantes que detectan núcleos bloqueados); `rw` monta la raíz en lectura y escritura; `root=UUID=…` dice **qué partición es la raíz**, por su identificador y no por su nombre (`/dev/nvme0n1p2` podría cambiar si añades un disco); `rootflags=subvol=/@` es una opción de montaje de btrfs (la raíz es el subvolumen `@`). Y `splash`, que el kernel no conoce, se pasa al espacio de usuario para la pantalla de carga, como avisa el propio kernel en su registro: `Unknown kernel command line parameters "splash", will be passed to user space`.

El formato es sencillo: palabras separadas por espacios, `clave=valor` o una clave sola. Una versión mínima en Python (sin comillas, que también se admiten):

```python
def parsear_cmdline(texto):
    """'a b=1 c=x=y' -> {'a': True, 'b': '1', 'c': 'x=y'}"""
    parametros = {}
    for palabra in texto.split():
        clave, igual, valor = palabra.partition("=")   # solo el primer '='
        parametros[clave] = valor if igual else True
    return parametros

ejemplo = parsear_cmdline("quiet rw root=UUID=cb7a rootflags=subvol=/@")
print(ejemplo)  # => {'quiet': True, 'rw': True, 'root': 'UUID=cb7a', 'rootflags': 'subvol=/@'}

with open("/proc/cmdline") as f:
    reales = parsear_cmdline(f.read())
print(sorted(reales))
```

En mi máquina, la última línea imprime `['nowatchdog', 'quiet', 'root', 'rootflags', 'rw', 'splash']`. Fíjate en el `partition("=")`: corta solo por el primer igual, porque el valor de `root` contiene otro.

Es la palanca de emergencia de Linux: desde el menú del gestor puedes editarla para un arranque: `systemd.unit=rescue.target` arranca en modo de rescate, `init=/bin/sh` pone una shell como PID 1 y `mitigations=off` quita las mitigaciones del capítulo 2. La lista completa está en `Documentation/admin-guide/kernel-parameters.txt`, en la documentación del kernel.

## El kernel arranca

El kernel se descomprime y, a grandes rasgos:

1. Lee el **mapa de memoria** que le pasa el firmware (qué rangos de direcciones físicas son RAM y cuáles están reservados), crea sus propias tablas de páginas y arranca su gestor de memoria.
2. Configura las **interrupciones** y los temporizadores, y arranca el planificador (capítulo 6).
3. Despierta a los **demás núcleos** de la CPU: hasta aquí, todo corría en uno solo.
4. Inicializa los drivers **compilados dentro** del kernel (en mi caso, ext4 y btrfs, entre otros 250).
5. Desempaqueta el **`initramfs`** en memoria y ejecuta su `/init` como primer proceso de espacio de usuario, con PID 1.

Todo eso queda en el **registro del kernel** (*kernel ring buffer*), un *buffer* circular en memoria donde el kernel escribe sus mensajes desde el primer instante. La herramienta clásica para leerlo es `dmesg`, pero en mi máquina:

```bash
dmesg
```

```text
dmesg: fallo al leer el «buffer» del núcleo: Operación no permitida
```

Muchas distribuciones activan `kernel.dmesg_restrict = 1` (en mi máquina, `/proc/sys/kernel/dmesg_restrict` vale 1): el registro puede contener direcciones del kernel, útiles para un atacante, así que solo root lo lee. Pero systemd copia esos mensajes en su **diario** (*journal*), que mi usuario puede leer por estar en el grupo `wheel`. `journalctl -k` muestra los mensajes del kernel; `-b`, solo los del arranque actual:

```bash
journalctl -b -k -o short-precise | grep -E 'Linux version|Command line|efi: EFI|Memory:|smpboot: Total|Freeing initrd|Run /init'
```

```text
nov 29 21:51:56.385770 cachyos kernel: Linux version 7.3.6-3-cachyos (linux-cachyos@cachyos) (clang version 23.1.5, LLD 23.1.5) #1 SMP PREEMPT_DYNAMIC …
nov 29 21:51:56.385801 cachyos kernel: Command line: quiet nowatchdog splash rw rootflags=subvol=/@ root=UUID=cb7ae3f1-…
nov 29 21:51:56.385972 cachyos kernel: efi: EFI v2.9 by American Megatrends
nov 29 21:51:56.387491 cachyos kernel: smpboot: Total of 16 processors activated (134394.17 BogoMIPS)
nov 29 21:51:56.387496 cachyos kernel: Memory: 31717048K/32565176K available (23670K kernel code, 2970K rwdata, …)
nov 29 21:51:56.417570 cachyos kernel: Freeing initrd memory: 21672K
nov 29 21:51:56.433824 cachyos kernel: Run /init as init process
```

(Filtrada y recortada; las horas del kernel se reconstruyen al copiarlas al diario: tómalas como aproximadas.) Se ven las etapas: la versión (compilada con Clang), la línea de órdenes, UEFI, los 16 hilos de CPU activados, la memoria (lo que falta hasta 32,6 GB es del firmware y del propio kernel), la liberación del `initramfs` ya desempaquetado y **`Run /init as init process`**: el primer proceso.

## initramfs: un sistema mínimo para encontrar la raíz

Para montar la raíz, el kernel necesita el driver del disco y el del sistema de ficheros. Una distribución no puede compilar dentro del kernel los drivers de todos los discos posibles (NVMe, SATA, RAID, cifrados, en red…): los tiene como **módulos**, ficheros que se cargan después. Pero los módulos están… en el disco raíz, aún sin montar.

La solución es el **`initramfs`**: un archivo `cpio` (un empaquetado tan simple como `tar`), comprimido, que el gestor carga junto al kernel. El kernel lo desempaqueta en un sistema de ficheros en RAM y ejecuta su `/init`. Contiene lo justo para encontrar la raíz: los módulos del disco, herramientas para descifrarlo o ensamblar un RAID y un programa que la monta.

En mi máquina lo genera `mkinitcpio` (la herramienta de Arch), con esta configuración en `/etc/mkinitcpio.conf`:

```text
MODULES=()
HOOKS=(base systemd autodetect microcode kms modconf block keyboard sd-vconsole plymouth filesystems)
```

Cada *hook* añade una pieza: `systemd` (systemd también dentro del `initramfs`), `autodetect` (solo los módulos de este hardware), `block` (discos), `filesystems`. El driver de mis discos NVMe es un módulo (`nvme`, en `lsmod` más abajo): sin `initramfs`, el kernel no vería la raíz. El `initramfs` ocupa 21 MiB (el `Freeing initrd memory` de antes). El diario muestra al systemd del `initramfs` en acción:

```bash
journalctl -b -o short-precise | grep -E 'Initrd|Switching root|BTRFS info.*first mount|systemd 262'
```

```text
nov 29 21:51:56.433859 cachyos systemd[1]: systemd 262.2-1-arch running in system mode (…)
nov 29 21:51:56.599113 cachyos systemd[1]: Reached target Initrd Root Device.
nov 29 21:51:57.391328 cachyos kernel: BTRFS info (device nvme0n1p2): first mount of filesystem cb7ae3f1-…
nov 29 21:51:57.398275 cachyos systemd[1]: Reached target Initrd Root File System.
nov 29 21:51:57.483101 cachyos systemd[1]: Switching root.
nov 29 21:51:57.789979 cachyOSberto systemd[1]: systemd 262.2-1-arch running in system mode (…)
```

(Recortada.) La raíz aparece, se monta en `/sysroot` y llega el **cambio de raíz** (*switch root*): el PID 1 borra el `initramfs` para liberar la RAM, convierte `/sysroot` en `/` y se **reemplaza a sí mismo** por el systemd del disco con `execve` (capítulo 4), sin cambiar de PID. El nombre de la máquina cambia de `cachyos` (el de por defecto) a `cachyOSberto` (el configurado en el disco), y la línea de órdenes del PID 1 conserva la huella:

```bash
tr '\0' ' ' < /proc/1/cmdline
```

```text
/usr/lib/systemd/systemd --switched-root --system --deserialize=60 splash
```

## PID 1: systemd

El primer proceso de espacio de usuario tiene un papel que ningún otro tiene:

- **Es el antepasado de todos.** Todo proceso nace de otro con `fork` (capítulo 4), así que todos descienden de él.
- **Adopta a los huérfanos.** Cuando un proceso muere y deja hijos vivos, el kernel se los asigna al PID 1 (o al antepasado que se haya declarado «recolector», capítulo 4), que debe recoger sus códigos de salida para que no se queden como zombis.
- **No puede morir.** Si el PID 1 termina, el kernel entra en pánico (`Attempted to kill init!`): sin él no hay sistema.
- **Está protegido de las señales.** El kernel no le entrega señales cuyo efecto por defecto sería matarlo, salvo que haya instalado un manejador. Este detalle tiene consecuencias importantes en los contenedores (capítulo 7).

En casi todas las distribuciones, el PID 1 es **systemd**. Organiza el sistema en **unidades**: servicios (`.service`), montajes (`.mount`), *sockets*, temporizadores… Cada una declara sus dependencias y su orden, y systemd arranca en paralelo lo que puede. El servicio de `cron` de mi máquina:

```bash
systemctl cat cronie.service
```

```text
# /usr/lib/systemd/system/cronie.service
[Unit]
Description=Command Scheduler
After=auditd.service nss-user-lookup.target systemd-user-sessions.service time-sync.target …

[Service]
ExecStart=/usr/sbin/crond -n $CRONDARGS
ExecReload=/bin/kill -URG $MAINPID
KillMode=process
Restart=on-failure
RestartSec=30s

[Install]
WantedBy=multi-user.target
```

(Recortada.) `ExecStart` es el programa (`-n`: sin irse a segundo plano, systemd ya lo vigila), `Restart=on-failure` lo relanza si muere y `WantedBy` dice cuándo arrancarlo. Los **targets** no hacen nada: agrupan unidades y marcan hitos (`local-fs.target`: discos montados; `network-online.target`: hay red; `multi-user.target`: sistema completo; `graphical.target`: con escritorio, el de mi máquina según `systemctl get-default`).

`systemd-analyze` explica en qué se fueron los 9,5 s de espacio de usuario. `critical-chain` enseña la cadena de dependencias que determinó la hora de llegada al *target* final:

```bash
systemd-analyze critical-chain
```

```text
graphical.target @9.464s
└─multi-user.target @9.464s
  └─docker.service @8.631s +832ms
    └─network-online.target @8.630s
      └─NetworkManager-wait-online.service @3.847s +4.782s
        └─NetworkManager.service @2.637s +920ms
          └─basic.target @2.635s
…
```

(Recortada; `@` es cuándo estuvo listo, `+` cuánto tardó.) El cuello de botella es **esperar a la red**: Docker pide `network-online.target`, y `NetworkManager-wait-online` tardó 4,8 s en darla por buena.

`systemd-analyze blame` lista cuánto tardó cada unidad, y aquí conviene no sacar conclusiones precipitadas:

```text
1min 26.482s plocate-updatedb.service
     28.759s fstrim.service
      4.782s NetworkManager-wait-online.service
…
```

`plocate-updatedb` tardó minuto y medio, pero no retrasó nada: lo lanza un temporizador en segundo plano. `blame` dice cuánto tardó cada cosa, no cuánto retrasó el arranque. Cómo se escriben unidades y temporizadores es tema del libro previsto *Linux y la terminal*.

## Módulos del kernel

Un **módulo** es un trozo de kernel compilado aparte (un fichero `.ko`, de *kernel object*) que se puede cargar mientras el sistema corre. Una vez cargado, es kernel a todos los efectos: anillo 0, mismo espacio de direcciones, mismos privilegios (capítulo 1). `lsmod` lista los cargados (lee `/proc/modules`):

```bash
lsmod | grep -E '^(Module|nvidia|amdgpu|kvm_amd|kvm|nvme|zram|bluetooth) '
```

```text
Module                  Size  Used by
nvidia              17252352  867 nvidia_uvm,nvidia_modeset
amdgpu              19324928  7
kvm_amd               270336  0
kvm                  1601536  1 kvm_amd
bluetooth            1204224  44 btrtl,btmtk,btintel,btbcm,bnep,btusb,rfcomm
zram                   81920  1
nvme                   77824  3
```

(Filtrada.) Hay 146 cargados, de los 6 599 `.ko` que trae este kernel en `/usr/lib/modules/7.3.6-3-cachyos/`. «Used by» cuenta los usos y los módulos que dependen de él; con usuarios, no se puede descargar. Están las gráficas, la virtualización (`kvm_amd`), el disco (`nvme`) y el *swap* comprimido (`zram`). ext4 y btrfs no aparecen porque están compilados dentro (lista en `modules.builtin`).

¿Quién los carga? Al detectar un dispositivo, el kernel publica un evento con su identificador (`modalias`) y `systemd-udevd` carga con `modprobe` el módulo que lo maneja. Cargar módulos exige privilegios (`CAP_SYS_MODULE`, capítulo 22): meter código en el anillo 0 es lo máximo que se puede hacer en una máquina. En Python:

```python
def modulos():
    """[(nombre, tamaño en bytes, usos)] de los módulos cargados."""
    resultado = []
    with open("/proc/modules") as f:
        for linea in f:
            nombre, tamano, usos = linea.split()[:3]
            resultado.append((nombre, int(tamano), int(usos)))
    return resultado

cargados = modulos()
print(all(tamano > 0 for _, tamano, _ in cargados))  # => True
mayores = sorted(cargados, key=lambda m: m[1], reverse=True)[:3]
print([nombre for nombre, _, _ in mayores])
```

En mi máquina, los tres mayores son `amdgpu` (la gráfica integrada del Ryzen), `nvidia` y `nvidia_uvm` (la tarjeta gráfica dedicada). Un contenedor no tiene `/proc/modules` propio: ve el del anfitrión, porque el kernel es el mismo (capítulo 23).

## ¿Y un contenedor? No arranca

Con todo lo anterior se entiende por qué un contenedor «arranca» en una fracción de segundo. **No hay arranque**: ni firmware, ni gestor, ni kernel, ni `initramfs`. El kernel ya está corriendo; Docker solo le pide que cree un proceso con una vista aislada del sistema (su propio árbol de PID, sus propios montajes, su propio nombre de máquina: capítulo 23) y ejecuta en él el programa de la imagen. Ese programa es el **PID 1 de su espacio de PID**:

```bash
docker run --rm node:24-alpine ps -o pid,ppid,comm
```

```text
PID   PPID  COMMAND
    1     0 ps
```

Dentro del contenedor solo existe `ps`, y es el PID 1. Desde fuera es un proceso normal con otro PID, hijo de `containerd-shim`, el proceso que Docker deja vigilando cada contenedor:

```bash
docker run --rm --name demo-sleep -d node:24-alpine sleep 30
ps -o pid,ppid,comm -p "$(docker inspect -f '{{.State.Pid}}' demo-sleep)"
```

```text
    PID    PPID COMMAND
 587730  587708 sleep
```

(Y `587708` es `containerd-shim`, hijo a su vez del PID 1 del anfitrión.) La orden completa, `docker run` de una imagen ya descargada, tardó 0,9 s en mi máquina, casi todo en preparar el aislamiento y no en arrancar nada. Una máquina virtual, en cambio, sí repite toda la cadena con un firmware virtual y su propio kernel.

Esto tiene una consecuencia que verás en el capítulo 7: tu aplicación Python, dentro del contenedor, **es el PID 1**, con las responsabilidades de un PID 1 (adoptar huérfanos, el tratamiento especial de las señales) aunque no se escribió para ello. Por eso existen `tini` y la opción `docker run --init`.

## Resumen

- El arranque es una cadena: **firmware** (UEFI) → **gestor de arranque** → **kernel** → **`initramfs`** → **PID 1**. Cada etapa carga la siguiente.
- UEFI inicializa el hardware y ejecuta un `.efi` de la **partición EFI** (FAT32) según sus entradas de NVRAM (`efibootmgr`). Secure Boot verifica firmas.
- El gestor (Limine en mi máquina; GRUB y systemd-boot son los más comunes) carga el kernel y el `initramfs` y pasa la **línea de órdenes** (`/proc/cmdline`), donde `root=` dice cuál es la raíz.
- El kernel inicializa memoria, interrupciones, CPU y drivers internos, y lanza **`/init`**. Sus mensajes van al registro del kernel: `dmesg` (puede necesitar root) o `journalctl -k`.
- El **`initramfs`** es un sistema mínimo en RAM con los módulos para encontrar y montar la raíz; después llega el **cambio de raíz** y el systemd del disco sustituye al del `initramfs` sin cambiar de PID.
- El **PID 1** es antepasado de todos, adopta huérfanos, no puede morir y está protegido de señales. systemd organiza el sistema en **unidades** y **targets**; `systemd-analyze` (con `critical-chain` y `blame`) explica el tiempo de arranque.
- Un **módulo** (`.ko`) es código del kernel cargado en caliente, con todos los privilegios (`lsmod`, `/proc/modules`); `udev` los carga al detectar dispositivos.
- Un **contenedor no arranca**: es un proceso aislado sobre el kernel que ya corre, y su programa es el PID 1 de su espacio de PID.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un servidor con la raíz en un RAID por software y discos cifrados se actualiza y, al reiniciar, se queda en una consola que dice que no encuentra el dispositivo raíz. El kernel ha arrancado bien. ¿Qué etapa de la cadena es la sospechosa y por qué?</summary>

El **`initramfs`**. El kernel arrancó (llegó a ejecutar `/init`), así que firmware, gestor y kernel funcionan. Encontrar la raíz es justo el trabajo del `initramfs`: cargar los módulos del controlador, ensamblar el RAID, pedir la clave y descifrar. Si la actualización cambió el kernel pero el `initramfs` no se regeneró (o se regeneró sin el *hook* del RAID o del cifrado), los módulos que contiene no son los de la nueva versión del kernel, o faltan herramientas, y nadie monta la raíz.

Lo habitual es arrancar el kernel anterior desde el menú, regenerar el `initramfs` (`mkinitcpio -P` en Arch, `update-initramfs -u` en Debian y Ubuntu, `dracut` en Fedora) y comprobar sus *hooks*. La consola en la que se queda suele ser la shell de emergencia del propio `initramfs`.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe una función que devuelva la hora a la que arrancó la máquina (un <code>datetime</code>) a partir de <code>/proc/uptime</code>, cuyo primer número son los segundos desde el arranque. Comprueba que es anterior a la hora actual y posterior al año 2000.</summary>

```python
import datetime
import time

def hora_de_arranque():
    with open("/proc/uptime") as f:
        segundos = float(f.read().split()[0])
    return datetime.datetime.fromtimestamp(time.time() - segundos)

arranque = hora_de_arranque()
print(datetime.datetime(2000, 1, 1) < arranque < datetime.datetime.now())  # => True
```

`/proc/uptime` cuenta desde que el kernel empezó a llevar el tiempo, así que excluye el firmware y el gestor de arranque: en mi máquina, la hora que sale (21:51:54) es unos 20 s posterior a cuando pulsé el botón, justo lo que `systemd-analyze` atribuía al firmware y al *loader*. El segundo número de `/proc/uptime` es el tiempo total que han pasado ociosos los núcleos, sumados: puede ser mayor que el primero en una máquina con varios núcleos.
</details>

<details class="ej" markdown="1">
<summary>3. Tu API arranca en un contenedor con <code>CMD ["python", "main.py"]</code>. Según este capítulo, ¿qué papel tiene ese proceso de Python dentro del contenedor, y qué dos responsabilidades le caen encima sin que lo hayas pedido?</summary>

Es el **PID 1** del espacio de PID del contenedor: no hay systemd ni ningún otro proceso por encima dentro del contenedor (desde fuera, su padre es `containerd-shim`).

Las dos responsabilidades del PID 1 que hereda:

1. **Adoptar huérfanos y recoger sus códigos de salida.** Si tu aplicación lanza subprocesos (con `subprocess`, o una biblioteca que lo hace por debajo) y alguno deja nietos que quedan huérfanos, el kernel se los asigna a tu proceso de Python. Si nadie llama a `wait` por ellos, se quedan como **zombis** ocupando entradas de la tabla de procesos (capítulo 4).
2. **El trato especial de las señales.** El kernel no entrega al PID 1 las señales cuyo efecto por defecto es terminar, salvo que tenga manejador. Un `docker stop` envía SIGTERM; si tu programa no la maneja, no pasa nada, Docker espera 10 segundos y lo mata con SIGKILL (capítulo 7). Por eso los contenedores tardan a veces exactamente 10 s en pararse.

La solución estándar es poner un PID 1 mínimo que haga esas dos cosas y lance tu programa como hijo: `docker run --init` (que usa `tini`) o `tini` en el `ENTRYPOINT` de la imagen.
</details>
