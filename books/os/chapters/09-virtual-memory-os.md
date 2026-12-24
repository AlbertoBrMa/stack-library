# La memoria virtual, del lado del sistema operativo

En *Cómo funciona un ordenador* (capítulo 14) viste la memoria virtual desde el hardware: la MMU traduce cada dirección con una tabla de páginas de cuatro niveles, la TLB cachea las traducciones, y cuando una entrada no está presente la CPU lanza un **fallo de página** y salta al kernel. Allí el kernel era una caja negra que «busca un marco», «lee de disco» o «manda SIGSEGV». Este capítulo abre esa caja.

Vas a ver cómo describe el kernel la memoria de un proceso (las **VMA**), qué hace en cada fallo de página, cómo consigue que `fork` de un proceso de varios GiB tarde milisegundos, qué es mapear un fichero, cómo comparten memoria dos procesos y por qué 20 procesos Python no ocupan 20 veces lo que uno.

## Dos capas: VMA y tablas de páginas

La tabla de páginas es lo que lee el hardware: para cada página virtual, un marco y unos bits (presente, escritura, NX). No dice **por qué** una página está ahí, de dónde salen sus datos ni qué hacer si falta. Y la mayor parte de la memoria de un proceso **no tiene entrada**, porque nunca se ha tocado.

Por eso el kernel lleva una segunda descripción: la lista de **áreas de memoria virtual** (*virtual memory areas*, VMA). Cada VMA es un rango contiguo de direcciones con las mismas propiedades: permisos (lectura, escritura, ejecución), si es **privada** o **compartida**, y de dónde salen los datos: un fichero con un desplazamiento, o nada (memoria **anónima**, que empieza a ceros). En el código de Linux es una `struct vm_area_struct`; las de un proceso cuelgan de su `struct mm_struct`, a la que apunta el `task_struct` (capítulo 4), y desde Linux 6.1 se guardan en un ***maple tree***, un árbol pensado para responder rápido a «qué VMA contiene esta dirección», la pregunta de cada fallo de página.

El reparto de papeles: las **VMA dicen lo que el proceso tiene derecho a usar**; la **tabla de páginas, lo que ya está en RAM**. `mmap`, `munmap`, `mprotect` o `brk` (capítulo 10) solo cambian VMA, sin reservar un solo marco. Los marcos llegan después, fallo a fallo.

![Diagrama de las dos capas sobre las direcciones virtuales, de izquierda a derecha. Arriba, las VMA, lo que el proceso puede usar: código (r-x, de un fichero), heap (rw-, anónima), un hueco sin VMA y la pila (rw-, anónima). Debajo, la tabla de páginas, lo que ya está en RAM: una casilla por página bajo cada VMA, y solo unas pocas tienen entrada presente con una flecha hacia su marco (tres del código, dos del heap y una de la pila); las demás están en discontinua, sin entrada, y la primera vez que se toquen darán un fallo de página. Bajo el hueco sin VMA no hay casillas.](figures/09-vma-page-table.svg "Las VMA dicen lo que el proceso puede usar; la tabla de páginas, lo que ya está en RAM")

## Leer las VMA: `/proc/<pid>/maps` y `smaps`

Cada línea de `/proc/<pid>/maps` es una VMA. Las de un `cat` en mi máquina (recortadas):

```bash
cat /proc/self/maps
```

```text
559796500000-559796502000 r--p 00000000 00:23 18643     /usr/bin/cat
559796502000-55979650c000 r-xp 00002000 00:23 18643     /usr/bin/cat
559796510000-559796511000 rw-p 00010000 00:23 18643     /usr/bin/cat
5597d0e07000-5597d0e28000 rw-p 00000000 00:00 0         [heap]
7f4748c24000-7f4748dc1000 r-xp 00024000 00:23 3760493   /usr/lib/libc.so.6
7f4748e3e000-7f4748e40000 rw-p 0023e000 00:23 3760493   /usr/lib/libc.so.6
7f4748e40000-7f4748e48000 rw-p 00000000 00:00 0
…
7f4748e87000-7f4748e89000 r-xp 00000000 00:00 0         [vdso]
7ffd0dedb000-7ffd0defd000 rw-p 00000000 00:00 0         [stack]
```

Columnas: rango, permisos (la cuarta letra, `p` privada o `s` compartida), desplazamiento en el fichero, dispositivo, inodo (capítulo 18) y nombre. El mapa ya lo conoces (*Cómo funciona un ordenador*, capítulo 13); lo nuevo es leerlo como el kernel: cada fichero aparece **varias veces**, una por segmento del ELF con permisos distintos; las zonas sin nombre son memoria anónima, y las de corchetes son VMA especiales (*heap*, pila, vDSO del capítulo 2).

`/proc/<pid>/smaps` repite cada VMA con su desglose: `Size` (el tamaño de la VMA), `Rss` (lo que está en RAM), `Shared_*`/`Private_*` (compartido o no; *clean* si es igual que en disco, *dirty* si se ha modificado), `Anonymous`, `AnonHugePages`, `Swap`… Estos ayudantes los usa el resto del capítulo:

```python
import ctypes, mmap, os, resource, sys

PAGINA, MiB = mmap.PAGESIZE, 1 << 20

def areas(pid="self"):
    """Lista de VMA: (inicio, fin, permisos, nombre)."""
    resultado = []
    with open(f"/proc/{pid}/maps") as f:
        for linea in f:
            partes = linea.split(maxsplit=5)
            inicio, fin = (int(x, 16) for x in partes[0].split("-"))
            nombre = partes[5].strip() if len(partes) == 6 else ""
            resultado.append((inicio, fin, partes[1], nombre))
    return resultado

def smaps_de(dir_):
    """Campos en KiB de la VMA de /proc/self/smaps que contiene la dirección."""
    campos, dentro = {}, False
    with open("/proc/self/smaps") as f:
        for linea in f:
            partes = linea.split()
            if "-" in partes[0] and not partes[0].endswith(":"):   # cabecera de VMA
                inicio, fin = (int(x, 16) for x in partes[0].split("-"))
                dentro = inicio <= dir_ < fin
            elif dentro and len(partes) == 3 and partes[2] == "kB":
                campos[partes[0].rstrip(":")] = int(partes[1])
    return campos

def direccion(zona):
    """Dirección del primer byte de un objeto mmap de Python."""
    puntero = ctypes.c_char.from_buffer(zona)
    try:
        return ctypes.addressof(puntero)
    finally:
        del puntero                       # si no, el mmap no se podría cerrar

print(any(nombre == "[stack]" for *_, nombre in areas()))  # => True
```

Como una VMA tiene propiedades uniformes, un `mprotect` que quite la escritura a una página en medio de una zona **la parte** en tres; y al revés, si una zona nueva queda pegada a otra anónima con los mismos permisos, el kernel **fusiona** las dos. El número de VMA por proceso tiene un límite, `vm.max_map_count` (65 530 por defecto; Elasticsearch, que mapea muchísimos ficheros, exige 262 144).

## Paginación bajo demanda

Reservar no es usar porque `mmap` solo crea una VMA. El primer acceso a cada página produce un fallo; el kernel encuentra la VMA, comprueba el permiso y, como es anónima, le da un marco a ceros. Es la **paginación bajo demanda** (*demand paging*), y se ve en el `smaps` de la propia VMA:

```python
zona = mmap.mmap(-1, 64 * MiB, flags=mmap.MAP_PRIVATE | mmap.MAP_ANONYMOUS)
zona.madvise(mmap.MADV_NOHUGEPAGE)       # páginas de 4 KiB, para contarlas
base = direccion(zona)
print(smaps_de(base)["Size"], smaps_de(base)["Rss"])  # => 65536 0

for i in range(0, 16 * MiB, PAGINA):    # un byte en cada página del primer cuarto
    zona[i] = 1
print(smaps_de(base)["Rss"], smaps_de(base)["Private_Dirty"])  # => 16384 16384
zona.close()
```

El `madvise` impide que el kernel use páginas grandes de 2 MiB (THP, en modo `always` en mi máquina). Sin él, un solo fallo puede traerse 2 MiB enteros. Con `perf stat -e minor-faults`, escribir en cada página de un `bytearray` de 100 MiB costó en mi máquina solo 570 fallos más que no hacer nada, en vez de 25 600.

## Cómo atiende el kernel un fallo de página

Cuando la MMU no puede traducir, la CPU deja la dirección culpable en el registro CR2 y salta a la rutina de fallo de página (en x86-64, `exc_page_fault`). Simplificando mucho, el kernel razona así:

![Diagrama de flujo de un fallo en la dirección D (de lectura, escritura o ejecución). Primera pregunta: ¿hay una VMA que contenga D? Si no, el proceso recibe SIGSEGV con SEGV_MAPERR. Si sí, segunda pregunta: ¿la VMA permite ese acceso? Si no, SIGSEGV con SEGV_ACCERR. Si sí, falta la página, y lo que hace el kernel depende del tipo: anónima y nunca tocada, un marco a ceros (fallo menor); de fichero y en la caché, enlazar el marco (menor); de fichero y no en caché, leer del disco (MAYOR); en swap (capítulo 11), leer del swap (MAYOR); escritura en una página COW, copiar el marco (menor).](figures/09-page-fault.svg "Cómo atiende el kernel un fallo de página, simplificado")

Un fallo es **mayor** si hay que esperar a un dispositivo y **menor** si se resuelve en memoria. En ambos casos el kernel rellena la entrada de la tabla y la CPU **repite la instrucción**: el programa solo nota el tiempo.

Y el tiempo cambia mucho. Este fragmento (no se ejecuta en el CI: necesita un disco de verdad, y en mi máquina `/tmp` es tmpfs, en RAM) lee un fichero de 64 MiB de mi `/home` (ext4) a través de `mmap`, una vez después de echarlo de la caché con `posix_fadvise` y otra con él ya en caché. `MADV_RANDOM` desactiva la lectura anticipada, para que cada página cueste su fallo:

```py
for ronda in ("fría", "caliente"):
    if ronda == "fría":
        os.posix_fadvise(f.fileno(), 0, 0, os.POSIX_FADV_DONTNEED)
    m = mmap.mmap(f.fileno(), 0, prot=mmap.PROT_READ)
    m.madvise(mmap.MADV_RANDOM)
    # ...lee un byte por página y cuenta ru_minflt y ru_majflt con getrusage
```

```text
lectura fría: 0 fallos menores, 16384 mayores, 338 ms
lectura caliente: 1024 fallos menores, 0 mayores, 3 ms
```

En frío, unos 20 µs por fallo: el viaje al SSD. En caliente, el fichero está en la **caché de páginas** (capítulos 11 y 19) y solo hay que enlazar marcos que ya existen, y de 16 en 16: en cada fallo de fichero el kernel enlaza también las páginas vecinas ya cacheadas (*fault-around*, 64 KiB por defecto).

El acceso ilegítimo acaba en **SIGSEGV**, pero con información: un manejador instalado con `sigaction` (capítulo 7) recibe en `siginfo_t` la dirección (`si_addr`) y el motivo (`si_code`). En C, con un `fork` por prueba para que cada fallo mate a un hijo:

```c
#define _GNU_SOURCE              // sigaction, mmap, fork... (POSIX, no C estándar)
#include <signal.h>
#include <stdio.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/wait.h>
#include <unistd.h>

static volatile char *esperada;  // la dirección que el hijo va a tocar

static void manejador(int sig, siginfo_t *info, void *contexto) {
    (void)sig; (void)contexto;
    // En un manejador, solo funciones seguras (capítulo 7): _exit lo es.
    _exit(info->si_addr == esperada ? info->si_code : 99);
}

static int probar(volatile char *destino) {
    fflush(stdout);
    pid_t pid = fork();
    if (pid == 0) {
        struct sigaction sa = {0};
        sa.sa_sigaction = manejador;
        sa.sa_flags = SA_SIGINFO;
        sigaction(SIGSEGV, &sa, NULL);
        esperada = destino;
        *destino = 1;            // fallo de página que el kernel no puede arreglar
        _exit(0);
    }
    int estado;
    waitpid(pid, &estado, 0);
    return WEXITSTATUS(estado);
}

int main(void) {
    char *pagina = mmap(NULL, 4096, PROT_READ, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    printf("MAPERR=%d ACCERR=%d\n", SEGV_MAPERR, SEGV_ACCERR);  // => MAPERR=1 ACCERR=2
    printf("dirección 8: %d\n", probar((char *)8));            // => dirección 8: 1
    printf("página de lectura: %d\n", probar(pagina + 8));      // => página de lectura: 2
    printf("%s\n", strsignal(SIGSEGV));                         // => Segmentation fault
    munmap(pagina, 4096);
    return 0;
}
```

Con `-std=c17`, las cabeceras solo declaran el C estándar; `#define _GNU_SOURCE`, **antes** de los `#include`, le pide a glibc que declare también POSIX (`fork`, `mmap`, `sigaction`) y las extensiones de Linux. `volatile` impide que el compilador elimine la escritura.

La dirección 8 no está en ninguna VMA (Linux no deja mapear por debajo de `vm.mmap_min_addr`, 64 KiB en mi máquina, para que los punteros nulos siempre fallen): `SEGV_MAPERR`. La página de solo lectura sí es una VMA, pero sin escritura: `SEGV_ACCERR`.

## Copia al escribir tras `fork`

`fork` (capítulo 4) crea una copia del proceso con toda su memoria. Copiarla página a página costaría mucho y a menudo para nada, porque el hijo suele hacer `exec` enseguida. Linux aplica la **copia al escribir** (*copy-on-write*, COW):

1. El hijo recibe una copia de las VMA y de las **tablas de páginas** del padre: sus entradas apuntan a los **mismos marcos**.
2. En las páginas privadas escribibles, el kernel quita el permiso de escritura en ambas tablas (la VMA sigue diciendo `rw-p`).
3. Cuando uno escribe, hay fallo de permisos; el kernel ve que la VMA sí lo permite, copia **esa página** a un marco nuevo, se la da a quien escribió y repite la instrucción.

![Diagrama de la copia al escribir en dos momentos. Justo después de fork, la tabla de páginas del padre y la del hijo tienen las páginas A y B sin permiso de escritura, y las dos apuntan a los mismos marcos de RAM: la página A al marco 1 y la página B al marco 2. Después de que el hijo escribe en B, la tabla del padre sigue igual, la página A del hijo sigue apuntando al marco 1, y su página B, ahora con permiso de escritura, apunta a un marco 3 nuevo con una copia de B. Una nota aclara que «r-» significa sin permiso de escritura en la tabla, aunque la VMA diga rw-p.](figures/09-fork-cow.svg "La copia al escribir: solo se copia la página que se escribe")

Se puede medir. El padre llena 64 MiB; el hijo lee todo, escribe la mitad, cuenta sus fallos y lee el `smaps` de la zona. El hijo no debe imprimir ni seguir ejecutando el capítulo: manda sus números por una tubería y termina con `os._exit`.

```python
import struct

zona = mmap.mmap(-1, 64 * MiB, flags=mmap.MAP_PRIVATE | mmap.MAP_ANONYMOUS)
zona.madvise(mmap.MADV_NOHUGEPAGE)
for i in range(0, len(zona), PAGINA):
    zona[i] = 1                            # 16 384 páginas en RAM, en el padre
base = direccion(zona)

def fallos_menores():
    return resource.getrusage(resource.RUSAGE_SELF).ru_minflt

lectura, escritura = os.pipe()
sys.stdout.flush()                         # nada pendiente en el buffer antes de fork
pid = os.fork()
if pid == 0:                               # hijo
    f0 = fallos_menores()
    suma = sum(zona[i] for i in range(0, len(zona), PAGINA))      # leer: todo
    f1 = fallos_menores()
    for i in range(0, 32 * MiB, PAGINA):                         # escribir: la mitad
        zona[i] = 2
    f2 = fallos_menores()
    campos = smaps_de(base)
    os.write(escritura, struct.pack("4q", f1 - f0, f2 - f1,
                                    campos["Shared_Dirty"], campos["Private_Dirty"]))
    os._exit(0)

os.close(escritura)
al_leer, al_escribir, compartida, privada = struct.unpack("4q", os.read(lectura, 32))
os.close(lectura)
os.waitpid(pid, 0)
print(al_leer < 100, 8192 <= al_escribir < 8400)  # => True True
print(compartida, privada)  # => 32768 32768
print(zona[0])  # => 1
zona.close()
```

Leer no causó fallos (el hijo heredó las entradas ya presentes); escribir en 32 MiB causó unos 8 192, uno por página copiada. Al final, en el hijo, 32 MiB siguen compartidos con el padre (`Shared_Dirty`) y 32 MiB son ya copias privadas. El padre sigue viendo su `1`.

Lo que `fork` sí copia son las VMA y las tablas de páginas. Midiendo la llamada desde Python, con páginas de 4 KiB, en mi máquina:

```text
    0 MiB tocados: fork() tarda   0.09 ms
  256 MiB tocados: fork() tarda   1.14 ms
 1024 MiB tocados: fork() tarda   3.78 ms
 4096 MiB tocados: fork() tarda  27.25 ms
```

4 GiB son un millón de entradas de 8 bytes. Milisegundos, no segundos; pero no es gratis, y por eso existen `vfork` y `posix_spawn` (capítulo 4).

**El caso de gunicorn.** Con `--preload`, gunicorn carga tu aplicación en el maestro antes de hacer `fork` de los *workers*, que comparten por COW el código y los datos de arranque. Con CPython, la teoría falla en parte: usar un objeto cambia su **contador de referencias** (*Python por dentro*, capítulo 7), que vive en la cabecera del objeto, y 8 bytes escritos copian 4 KiB. El recolector de ciclos, al recorrer objetos, empeora las cosas. `gc.freeze()` (Python 3.7) existe para eso: la documentación recomienda llamarlo en el padre justo antes de `fork`.

## `mmap` de ficheros: privado y compartido

`mmap` también **proyecta un fichero** en memoria: leer la memoria es leer el fichero, y los fallos los atiende la caché de páginas. Así carga el cargador dinámico las bibliotecas (*Cómo funciona un ordenador*, capítulo 15): las mapea, y solo llegan a RAM las páginas que se usan. Hay dos modos, que se distinguen al escribir:

- `MAP_SHARED`: las escrituras van a la caché del fichero, las ven los demás procesos y acaban en el disco.
- `MAP_PRIVATE`: la primera escritura en cada página hace una copia privada (COW); el fichero no cambia. Así se mapean los datos de un ejecutable.

```python
import tempfile

with tempfile.TemporaryDirectory() as directorio:
    ruta = os.path.join(directorio, "datos.txt")
    with open(ruta, "wb") as f:
        f.write(b"hola mundo")

    with open(ruta, "r+b") as f:
        privado = mmap.mmap(f.fileno(), 0, flags=mmap.MAP_PRIVATE)
        compartido = mmap.mmap(f.fileno(), 0, flags=mmap.MAP_SHARED)
        privado[0:4] = b"HOLA"                  # copia privada de la página
        print(compartido[:], privado[:])  # => b'hola mundo' b'HOLA mundo'
        compartido[5:10] = b"MUNDO"             # escribe en la caché del fichero
        compartido.flush()                      # msync: pide llevarlo al disco
        privado.close(); compartido.close()

    with open(ruta, "rb") as f:
        print(f.read())  # => b'hola MUNDO'
```

Un detalle: `mmap` trabaja por páginas, y tocar más allá de la última página del fichero da SIGBUS, no SIGSEGV.

## Memoria compartida entre procesos

Dos procesos no comparten memoria por defecto: es el aislamiento de la memoria virtual. Cuando se pide, la pieza es siempre una VMA `MAP_SHARED` en cada proceso con las páginas en los mismos marcos: sin copias, y con la sincronización de tu cuenta (capítulos 14 y 16).

Lo más simple es crearla **antes** de `fork` (`mmap.mmap(-1, n, flags=mmap.MAP_SHARED | mmap.MAP_ANONYMOUS)`): el hijo hereda la VMA compartida y el COW no se aplica. Entre procesos sin parentesco, hace falta un **nombre**. POSIX lo da con `shm_open`, que en Linux crea un fichero en `/dev/shm`, un tmpfs (sistema de ficheros en RAM, capítulo 18) que cada proceso mapea con `MAP_SHARED`. Es lo que usa `multiprocessing.shared_memory`:

```python
from multiprocessing import shared_memory

bloque = shared_memory.SharedMemory(create=True, size=PAGINA, track=False)
print(os.path.exists("/dev/shm/" + bloque.name))  # => True
sys.stdout.flush()
pid = os.fork()
if pid == 0:                         # el hijo lo abre por su nombre, como haría otro programa
    otro = shared_memory.SharedMemory(name=bloque.name, track=False)
    otro.buf[0:6] = b"compar"
    otro.close()
    os._exit(0)
os.waitpid(pid, 0)
print(bytes(bloque.buf[0:6]))  # => b'compar'
bloque.close()
bloque.unlink()                      # shm_unlink: borra el nombre de /dev/shm
print(os.path.exists("/dev/shm/" + bloque.name))  # => False
```

`track=False` (Python 3.13 o posterior) evita arrancar el proceso auxiliar `resource_tracker`; a cambio, el `unlink` es cosa tuya. Un bloque olvidado se queda en `/dev/shm` ocupando RAM hasta que alguien lo borre: `df -h /dev/shm` lo descubre. En Docker, `/dev/shm` mide 64 MiB por defecto (`--shm-size` lo cambia).

## RSS, PSS y USS

Con páginas compartidas, «cuánta memoria usa este proceso» deja de tener una respuesta única. Linux da tres cifras:

| Medida | Qué cuenta | Para qué sirve |
|---|---|---|
| **RSS** | todas las páginas residentes del proceso | lo que enseñan `ps` y `top`; sumarlo cuenta varias veces lo compartido |
| **PSS** | las privadas más cada compartida dividida entre quienes la usan | la suma de PSS es la memoria real |
| **USS** | solo las privadas (`Private_Clean` + `Private_Dirty`) | lo que se liberaría si el proceso muriera |

`/proc/<pid>/smaps_rollup` da la suma de todas las VMA ya hecha. Arranca 5 procesos Python y compara:

```python
import subprocess

def rollup(pid="self"):
    campos = {}
    with open(f"/proc/{pid}/smaps_rollup") as f:
        for linea in f:
            partes = linea.split()
            if len(partes) == 3 and partes[2] == "kB":
                campos[partes[0].rstrip(":")] = int(partes[1])
    return campos

orden = [sys.executable, "-c", "print('listo', flush=True); input()"]
hijos = [subprocess.Popen(orden, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
         for _ in range(5)]
for hijo in hijos:
    hijo.stdout.readline()               # espera a que haya arrancado del todo
medidas = [rollup(hijo.pid) for hijo in hijos]
for hijo in hijos:
    hijo.communicate("\n")               # termina el input() y espera al proceso

rss = sum(m["Rss"] for m in medidas)
pss = sum(m["Pss"] for m in medidas)
uss = sum(m["Private_Clean"] + m["Private_Dirty"] for m in medidas)
print(uss <= pss < rss, pss < 0.8 * rss)  # => True True
```

En mi máquina, con Python 3.14 (sumas de todos los procesos):

```text
 1 procesos: RSS   11.8 MiB, PSS    7.1 MiB, USS    4.8 MiB
 5 procesos: RSS   59.0 MiB, PSS   26.8 MiB, USS   22.6 MiB
20 procesos: RSS  236.2 MiB, PSS   95.5 MiB, USS   90.3 MiB
```

Sumar RSS dice 236 MiB; la realidad (PSS) es 95. La diferencia son las páginas del ejecutable y de las bibliotecas, en RAM una sola vez y mapeadas en los 20 procesos. Cada proceso nuevo añade, sobre todo, su USS: unos 4,5 MiB propios. Con `fork` sin `exec` se comparten además las páginas anónimas del padre que nadie escriba.

Para estimar cuántos *workers* caben, mide el **USS** de uno ya en marcha y suma una vez lo compartido. El límite de un contenedor, en cambio, cuenta cada marco de su cgroup una sola vez (capítulo 11).

## Resumen

- El kernel describe la memoria de un proceso con **VMA** (rangos con permisos, privados o compartidos, anónimos o de fichero); la **tabla de páginas** solo dice qué está ya en RAM. `mmap`, `munmap` y `mprotect` cambian VMA.
- `/proc/<pid>/maps` lista las VMA; `smaps` añade lo residente de cada una.
- **Paginación bajo demanda**: cada página llega a RAM en su primer acceso, con un fallo.
- En un fallo, sin VMA: `SIGSEGV` con `SEGV_MAPERR`; sin permiso: `SEGV_ACCERR`; si es legítimo, fallo **menor** (en memoria) o **mayor** (disco o *swap*: unos 20 µs en mi SSD).
- `fork` usa **copia al escribir**: comparte marcos y copia cada página al escribirla. Copia las tablas de páginas: 27 ms con 4 GiB tocados. En CPython, el contador de referencias rompe el COW; `gc.freeze()` lo mitiga.
- `mmap` de un fichero: `MAP_SHARED` escribe en el fichero; `MAP_PRIVATE` copia al escribir.
- La memoria compartida es una VMA `MAP_SHARED` en cada proceso: anónima antes de `fork`, o con nombre en `/dev/shm`.
- **RSS** cuenta lo compartido en cada proceso, **PSS** lo reparte, **USS** es lo privado.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un proceso escribe en 1 GiB de memoria anónima privada, hace <code>fork</code> y el hijo hace <code>exec</code> de <code>ls</code> enseguida. ¿Cuánta memoria física extra se gasta? ¿Y si el hijo, en vez de <code>exec</code>, escribe en todo el GiB?</summary>

Con `exec` inmediato, casi nada: el `fork` copia las tablas de páginas (unos 2 MiB por GiB con páginas de 4 KiB) y ninguna página de datos. El `exec` descarta el espacio de direcciones del hijo; cuando el padre vuelva a escribir en cada página, el fallo encontrará que nadie más usa ese marco y el kernel, en vez de copiar, le devolverá el permiso.

Si el hijo escribe en todo el GiB, cada página se copia: 262 144 fallos menores y **1 GiB más** de RAM. El COW retrasa la copia, no la evita. Le pasa a Redis con `BGSAVE`: hace `fork` para guardar una instantánea, y si mientras tanto se modifican muchos datos, la memoria puede acercarse al doble.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe <code>resumen_maps(pid)</code>, que agrupe las VMA de un proceso por nombre (el fichero, <code>[heap]</code>, <code>[stack]</code> o «anónima») y devuelva cuántas VMA hay y cuánto suman en memoria virtual.</summary>

Basta con recorrer `areas()` y acumular:

```python
from collections import defaultdict

def resumen_maps(pid="self"):
    resumen = defaultdict(lambda: [0, 0])
    for inicio, fin, _, nombre in areas(pid):
        clave = nombre or "anónima"
        resumen[clave][0] += 1
        resumen[clave][1] += fin - inicio
    return dict(resumen)

r = resumen_maps()
print(r["[stack]"][0])  # => 1
print(any(".so" in nombre for nombre in r))  # => True
```

Al imprimir `r` verás cada biblioteca con 4 o 5 VMA (sus segmentos) y muchas zonas anónimas: arenas de `malloc` y de pymalloc (capítulo 10).
</details>

<details class="ej" markdown="1">
<summary>3. Una API con gunicorn y 8 <i>workers</i> en un servidor de 4 GiB: al arrancar, <code>ps</code> da 300 MiB de RSS por <i>worker</i>; tras unas horas, 450 MiB, y la suma (3,6 GiB) asusta, aunque el servidor no usa <i>swap</i>. ¿Qué pasa y cómo lo medirías bien?</summary>

Sumar RSS cuenta varias veces lo compartido: con `--preload`, buena parte de los 300 MiB iniciales son páginas del maestro compartidas por COW, más las bibliotecas. Que no haya *swap* sugiere que la memoria real es bastante menor.

La subida suele ser el COW que se va rompiendo (contadores de referencias y recolector tocando objetos heredados) más el crecimiento propio de cada *worker* (cachés, fragmentación de `malloc`, capítulo 10).

Para medirlo: suma el **PSS** del maestro y los *workers* (`smaps_rollup`), que es la memoria real, y sigue el **USS** de cada *worker*, que es lo que cuesta cada uno de más. Remedios: `gc.freeze()` en el maestro antes del `fork` y `max_requests` para reciclar *workers* cada cierto número de peticiones.
</details>
