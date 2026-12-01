# Señales

Pulsas Ctrl+C y el programa se para. Haces `docker stop` y el contenedor tarda exactamente diez segundos en morir. Un servidor muere con «Broken pipe» al escribir en una conexión cerrada, y otro con «Segmentation fault». Detrás de todo eso hay el mismo mecanismo: las **señales**, la forma más antigua y más tosca que tiene Unix de avisar a un proceso de que ha pasado algo, interrumpiendo lo que estuviera haciendo.

Verás qué son y cómo las entrega el kernel, las que importan en el día a día, cómo se manejan en C y en Python (y cuándo se ejecuta de verdad un manejador en CPython), por qué dentro de un manejador casi no se puede hacer nada, qué pasa con una llamada al sistema que se interrumpe, cómo se apaga con orden un servidor y por qué el PID 1 de un contenedor ignora tu `docker stop`.

## Qué es una señal

Una señal es un **aviso asíncrono** que el kernel entrega a un proceso (o a un hilo): puede llegar entre dos instrucciones cualesquiera. Es solo un número, sin datos (con `SA_SIGINFO` llegan además el PID de quien la envió y poco más). Las envía:

- **Otro proceso**, con la llamada `kill(pid, señal)`: la orden `kill`, `docker stop`, systemd al parar un servicio.
- **El kernel por un error** del propio proceso: acceder a una dirección no mapeada (SIGSEGV, capítulo 9), dividir un entero por cero (SIGFPE), escribir en una tubería sin lector (SIGPIPE).
- **El kernel por un suceso**: un hijo que termina (SIGCHLD), un temporizador que vence (SIGALRM), el terminal que detecta Ctrl+C (SIGINT).

Enviar una señal es marcarla como **pendiente** en la tarea destino. Se entrega cuando esa tarea vuelve del kernel al espacio de usuario (tras una llamada al sistema o una interrupción): en lugar de continuar donde estaba, el kernel ejecuta la **acción** de la señal.

## Las señales que importan

`man 7 signal` las lista todas. Estas son las que te encontrarás:

| Señal | Nº | Quién la envía | Acción por defecto |
|---|---|---|---|
| SIGHUP | 1 | el terminal se cierra; por convenio, «recarga la configuración» | terminar |
| SIGINT | 2 | Ctrl+C en el terminal | terminar |
| SIGQUIT | 3 | Ctrl+\ | terminar con volcado (*core*) |
| SIGKILL | 9 | `kill -9`; el OOM killer | terminar (**no se puede evitar**) |
| SIGSEGV | 11 | acceso a memoria inválido | terminar con volcado |
| SIGPIPE | 13 | escribir en tubería o socket sin lector | terminar |
| SIGTERM | 15 | `kill`, `docker stop`, systemd | terminar |
| SIGCHLD | 17 | un hijo termina o se para | ignorar |
| SIGCONT | 18 | `fg`, `bg`, `kill -CONT` | continuar si estaba parado |
| SIGSTOP | 19 | `kill -STOP` | parar (**no se puede evitar**) |
| SIGTSTP | 20 | Ctrl+Z | parar |

Los números son los de Linux en x86-64; POSIX fija los nombres y pocos números (el 9 y el 15, entre ellos). Un hijo que se envía una señal a sí mismo muestra la acción por defecto:

```python
import os
import signal
import sys
import time

def muere_con(senal):
    sys.stdout.flush()                    # que el hijo no herede texto pendiente
    pid = os.fork()
    if pid == 0:                          # hijo
        try:
            os.kill(os.getpid(), senal)
            time.sleep(0.2)               # tiempo para que actúe la señal
        finally:
            os._exit(0)                   # si sobrevive, termina con 0
    _, estado = os.waitpid(pid, 0)
    return os.waitstatus_to_exitcode(estado)

print(muere_con(signal.SIGTERM))  # => -15
print(muere_con(signal.SIGKILL))  # => -9
print(muere_con(signal.SIGCHLD))  # => 0
print(128 + signal.SIGKILL, 128 + signal.SIGTERM)  # => 137 143
```

Python representa «muerto por la señal N» con −N; las shells y Docker, con **128 + N**. Por eso un contenedor que muere por el OOM killer o tras agotar el plazo de `docker stop` termina con **137** (128 + 9), y uno que se deja matar por SIGTERM, con **143**. SIGCHLD se ignora por defecto: el hijo salió con 0.

## Ignorar, manejar o bloquear

Para cada señal, un proceso elige su **disposición**: la acción por defecto (`SIG_DFL`), ignorarla (`SIG_IGN`) o un **manejador**, una función propia que el kernel llamará al entregarla. En C se instala con `sigaction` (`signal()` existe, pero su comportamiento varió entre sistemas y POSIX recomienda `sigaction`). Además, cada hilo tiene una **máscara** de señales bloqueadas: una señal bloqueada no se pierde, se queda pendiente hasta que se desbloquea.

```c
#define _GNU_SOURCE
#include <signal.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>

static volatile sig_atomic_t llegadas = 0;

static void manejador(int senal) {
    (void)senal;
    llegadas++;              // tocar solo variables volatile sig_atomic_t
}

static void instalar(int senal) {
    struct sigaction sa;
    memset(&sa, 0, sizeof sa);
    sa.sa_handler = manejador;
    sigemptyset(&sa.sa_mask);         // qué más bloquear mientras corre
    sa.sa_flags = SA_RESTART;         // reanudar llamadas interrumpidas
    sigaction(senal, &sa, NULL);
}

static int tres_veces_bloqueada(int senal) {
    sigset_t m;
    sigemptyset(&m);
    sigaddset(&m, senal);
    llegadas = 0;
    sigprocmask(SIG_BLOCK, &m, NULL);     // quedan pendientes, no se entregan
    for (int i = 0; i < 3; i++) kill(getpid(), senal);
    sigprocmask(SIG_UNBLOCK, &m, NULL);   // ahora se entregan
    return llegadas;
}

int main(void) {
    instalar(SIGUSR1);
    instalar(SIGRTMIN);
    raise(SIGUSR1);
    printf("una entrega: %d\n", llegadas);  // => una entrega: 1
    printf("SIGUSR1 x3 bloqueada: %d\n", tres_veces_bloqueada(SIGUSR1));  // => SIGUSR1 x3 bloqueada: 1
    printf("SIGRTMIN x3 bloqueada: %d\n", tres_veces_bloqueada(SIGRTMIN));  // => SIGRTMIN x3 bloqueada: 3
    return 0;
}
```

La segunda línea es la sorpresa: tres SIGUSR1 enviadas mientras estaba bloqueada, **una** entrega. Para el kernel, una señal estándar pendiente es un bit, no un contador: si llega otra igual antes de entregarse, se funde con la primera (`man 7 signal`: *standard signals do not queue*). Las **señales de tiempo real** (`SIGRTMIN` a `SIGRTMAX`) sí se encolan, y llegaron las tres. Moraleja: una señal dice «ha pasado algo al menos una vez», nunca cuántas. Por eso, al recibir SIGCHLD, hay que recoger hijos en un bucle con `waitpid(-1, …, WNOHANG)` hasta que no quede ninguno: puede que hayan terminado varios.

### Por qué SIGKILL y SIGSTOP no se pueden capturar

Si todas se pudieran ignorar, un programa podría hacerse inmortal. Por eso el kernel ejecuta siempre él mismo SIGKILL (terminar) y SIGSTOP (parar), sin consultar al proceso; cambiar su disposición da `EINVAL`:

```python
import errno

try:
    signal.signal(signal.SIGKILL, signal.SIG_IGN)
except OSError as e:
    print(e.errno == errno.EINVAL)  # => True
```

El precio: con SIGKILL el proceso **no se entera** (no vacía *buffers* ni cierra transacciones). Por eso primero se manda SIGTERM, y SIGKILL como último recurso.

## Señales en Python: cuándo corre de verdad el manejador

`signal.signal(señal, función)` instala un manejador y devuelve el anterior, que conviene guardar para restaurarlo. Pero CPython no ejecuta tu función dentro del manejador del sistema operativo. Lo que instala a bajo nivel es un manejador en C mínimo que solo **apunta** que llegó la señal y activa un aviso en el intérprete. El bucle de evaluación consulta ese aviso entre instrucciones de *bytecode* y, cuando lo ve, ejecuta tu función de Python. Dos consecuencias que documenta el módulo `signal`:

- Los manejadores de Python se ejecutan **siempre en el hilo principal**, aunque la señal la reciba otro hilo. Y `signal.signal` solo se puede llamar desde el hilo principal.
- Si el hilo principal está metido en un cálculo largo en C (una expresión regular enorme, una operación de NumPy), el manejador espera a que termine.

```python
import threading

recibidas = []

def manejador(numero, marco):
    recibidas.append((signal.Signals(numero).name, threading.current_thread().name))

anterior = signal.signal(signal.SIGUSR1, manejador)
os.kill(os.getpid(), signal.SIGUSR1)
print(recibidas)  # => [('SIGUSR1', 'MainThread')]
signal.signal(signal.SIGUSR1, anterior)                  # restaurar
print(anterior == signal.SIG_DFL)  # => True
```

CPython también cambia dos disposiciones al arrancar: SIGINT tiene un manejador que lanza `KeyboardInterrupt` (por eso Ctrl+C es una excepción que puedes capturar) y SIGPIPE se **ignora**, de modo que escribir en una tubería sin lector no mata al proceso, sino que la llamada falla con `EPIPE` y Python lanza `BrokenPipeError`:

```python
print(signal.getsignal(signal.SIGINT) is signal.default_int_handler)  # => True
print(signal.getsignal(signal.SIGPIPE) == signal.SIG_IGN)  # => True

lectura, escritura = os.pipe()
os.close(lectura)                       # nadie leerá nunca
try:
    os.write(escritura, b"hola")
except BrokenPipeError as e:
    print(e.errno == errno.EPIPE)  # => True
os.close(escritura)
```

Un programa en C que no haga nada con SIGPIPE muere en silencio en ese mismo caso. Es lo que pasa con `cat fichero_enorme | head -1`: cuando `head` termina, `cat` recibe SIGPIPE y muere, que es justo lo que se quiere. Un servidor, en cambio, debe ignorarla y tratar `EPIPE` como «el cliente se ha ido».

## Qué se puede hacer dentro de un manejador

En C, el manejador **interrumpe** al programa en cualquier punto, quizá en mitad de un `malloc` que modificaba sus listas o de un `printf` con el cerrojo de `stdout` cogido. Si el manejador llama a su vez a `malloc` o `printf`, encuentra estructuras a medio actualizar o un cerrojo que ya tiene el mismo hilo: corrupción o bloqueo eterno. Es un problema de **reentrada**, no de hilos.

POSIX define una lista de funciones ***async-signal-safe***, las únicas que se pueden llamar desde un manejador (`man 7 signal-safety`). Están `write`, `read`, `_exit`, `kill`, `waitpid` y otras llamadas al sistema casi directas; **no** están `printf`, `malloc`, `free` ni casi nada de la biblioteca estándar. Por eso el manejador del ejemplo solo incrementa una `volatile sig_atomic_t`, un tipo que se lee y escribe de una vez. El patrón sano: **el manejador anota y el programa principal actúa**. Pero si el programa está bloqueado en `epoll_wait`, no mirará la variable hasta que llegue tráfico. Dos soluciones clásicas:

- El **truco de la tubería consigo mismo** (*self-pipe trick*): el proceso crea una tubería, el manejador escribe un byte en ella (`write` es seguro) y el bucle de eventos vigila el extremo de lectura junto a los sockets. Python lo trae hecho: `signal.set_wakeup_fd(fd)` hace que su manejador de C escriba el número de la señal en ese descriptor, y es lo que usa asyncio en `loop.add_signal_handler`.
- **`signalfd`** (específico de Linux): bloqueas la señal y pides un descriptor del que se **leen** las señales como datos. Ya no hay manejador ni código asíncrono.

```c
#define _GNU_SOURCE
#include <signal.h>
#include <stdio.h>
#include <string.h>
#include <sys/signalfd.h>
#include <unistd.h>

int main(void) {
    sigset_t m;
    sigemptyset(&m);
    sigaddset(&m, SIGTERM);
    sigprocmask(SIG_BLOCK, &m, NULL);         // que no se entregue a la antigua
    int fd = signalfd(-1, &m, SFD_CLOEXEC);   // sino como datos en un descriptor
    kill(getpid(), SIGTERM);
    struct signalfd_siginfo si;
    if (read(fd, &si, sizeof si) != sizeof si) return 1;
    printf("leída: %s\n", strsignal((int)si.ssi_signo));  // => leída: Terminated
    printf("enviada por mí: %d\n", si.ssi_pid == (unsigned)getpid());  // => enviada por mí: 1
    close(fd);
    return 0;
}
```

Ese descriptor se mete en `epoll` como un socket más (capítulo 20). Con hilos hay una tercera vía: bloquear las señales en todos los hilos y dedicar uno a esperarlas con `sigwait`. En Python, `signal.pthread_sigmask` y `signal.sigtimedwait` hacen lo mismo:

```python
signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGUSR2})
os.kill(os.getpid(), signal.SIGUSR2)
print(signal.sigpending())  # => {<Signals.SIGUSR2: 12>}
info = signal.sigtimedwait({signal.SIGUSR2}, 1)
print(info.si_signo == signal.SIGUSR2, info.si_pid == os.getpid())  # => True True
signal.pthread_sigmask(signal.SIG_UNBLOCK, {signal.SIGUSR2})
```

## Llamadas al sistema interrumpidas: `EINTR` y PEP 475

Si llega una señal mientras el proceso está bloqueado en una llamada lenta (`read` de un socket, `sleep`), el kernel lo despierta para ejecutar el manejador y luego **reanuda** la llamada (con `SA_RESTART`, si la llamada lo admite) o la hace **fallar** con `EINTR`. Durante décadas, todo programa en C serio rodeaba cada `read` con un bucle «si `errno == EINTR`, repite».

Python 3.5 lo resolvió con la **PEP 475**: si una llamada al sistema falla con `EINTR`, CPython ejecuta los manejadores de Python pendientes y, si ninguno ha lanzado una excepción, **reintenta** la llamada él mismo (en las que tienen un plazo, como `sleep`, con el tiempo que quedaba). Lo ves con un temporizador que envía SIGALRM a los 50 ms de empezar un `sleep` de 200 ms:

```python
anterior = signal.signal(signal.SIGALRM, manejador)
recibidas.clear()
signal.setitimer(signal.ITIMER_REAL, 0.05)    # SIGALRM dentro de 50 ms
t0 = time.monotonic()
time.sleep(0.2)
print(recibidas, time.monotonic() - t0 >= 0.2)  # => [('SIGALRM', 'MainThread')] True
```

El manejador corrió a mitad del `sleep` y, aun así, el `sleep` duró sus 200 ms. Si el manejador **lanza una excepción**, en cambio, la llamada no se reintenta y la excepción sale por ella. Así se implementa un tiempo límite para cualquier código bloqueante:

```python
class TiempoAgotado(Exception):
    pass

def cortar(numero, marco):
    raise TiempoAgotado

signal.signal(signal.SIGALRM, cortar)
signal.setitimer(signal.ITIMER_REAL, 0.05)
t0 = time.monotonic()
try:
    time.sleep(5)
except TiempoAgotado:
    print("cortado a tiempo:", time.monotonic() - t0 < 1)  # => cortado a tiempo: True
signal.setitimer(signal.ITIMER_REAL, 0)       # desarmar por si acaso
signal.signal(signal.SIGALRM, anterior)
```

## Apagado ordenado: SIGTERM, `docker stop` y los servidores

systemd, Kubernetes y `docker stop` siguen el mismo protocolo: **SIGTERM**, un plazo de gracia (10 s en Docker, `docker stop -t`; 30 en Kubernetes, `terminationGracePeriodSeconds`) y, si sigue vivo, **SIGKILL**. Un buen servidor usa el plazo para dejar de aceptar conexiones, terminar lo que tiene en curso y cerrar la base de datos. El esqueleto, con «el manejador anota»:

```python
parar = threading.Event()
anterior = signal.signal(signal.SIGTERM, lambda numero, marco: parar.set())

atendidas = 0
while not parar.is_set():
    atendidas += 1                            # «atender una petición»
    if atendidas == 3:
        os.kill(os.getpid(), signal.SIGTERM)  # alguien hace docker stop
print(f"cierre limpio tras {atendidas} peticiones")  # => cierre limpio tras 3 peticiones
signal.signal(signal.SIGTERM, anterior)
```

Uvicorn hace exactamente eso. Le mandé SIGTERM mientras atendía una petición de 3 segundos (uvicorn 0.55):

```text
INFO:     Uvicorn running on http://127.0.0.1:18765 (Press CTRL+C to quit)
INFO:     Shutting down
INFO:     Waiting for connections to close. (CTRL+C to force quit)
INFO:     127.0.0.1:59420 - "GET /lenta HTTP/1.1" 200 OK
INFO:     Waiting for application shutdown.
INFO:     Application shutdown complete.
INFO:     Finished server process [655818]
```

Dejó de aceptar conexiones, esperó a que la petición en curso terminara (el cliente recibió su respuesta), ejecutó el *lifespan* de apagado y salió con código 143. Gunicorn distingue más, según su documentación: SIGTERM es apagado ordenado (espera a los *workers* hasta `graceful_timeout`, 30 s por defecto), SIGINT y SIGQUIT son apagado rápido, y SIGHUP recarga la configuración y renueva los *workers*.

### El problema del PID 1 en un contenedor

Prueba esto con Docker:

```bash
docker run -d --name sin-init alpine sleep 1000
docker run -d --init --name con-init alpine sleep 1000
for c in sin-init con-init; do
  t0=$(date +%s%N); docker stop $c > /dev/null; t1=$(date +%s%N)
  echo "$c: $(( (t1 - t0) / 1000000 )) ms, código $(docker inspect -f '{{.State.ExitCode}}' $c)"
done
docker rm sin-init con-init
```

```text
sin-init: 10199 ms, código 137
con-init: 165 ms, código 143
```

`sleep` no instala ningún manejador: con SIGTERM debería morir al instante, y fuera de un contenedor lo hace. Pero en el contenedor `sin-init`, `sleep` es el **PID 1** de su *namespace* de PID (capítulo 23), y el kernel trata al PID 1 de forma especial: **no le aplica las acciones por defecto** de las señales que le envían desde su *namespace*. Solo recibe las señales para las que ha instalado un manejador (`man 2 kill`, `man 7 pid_namespaces`). La protección tiene sentido para el `init` de verdad: si systemd muriera por un SIGTERM despistado, caería todo el sistema. Desde fuera, el kernel sí fuerza SIGKILL, así que Docker esperó sus 10 segundos y lo mató: código 137.

Con `--init`, Docker pone como PID 1 un `init` diminuto (`docker-init`, que es **tini**) que reenvía las señales a tu proceso y recoge los zombis (capítulo 4), y tu programa pasa a ser un proceso normal. Las alternativas: usar `--init`, poner `tini` o `dumb-init` como `ENTRYPOINT`, o asegurarte de que tu proceso maneja SIGTERM (Python con uvicorn ya lo hace). Y un error clásico en un Dockerfile: `CMD uvicorn app:app` en forma *shell* arranca `/bin/sh -c "uvicorn …"`, y el PID 1 es la shell, que no reenvía SIGTERM; la forma *exec*, `CMD ["uvicorn", "app:app"]`, ejecuta uvicorn directamente.

## `kill`, grupos de procesos y Ctrl+C

`kill` con un PID **negativo** envía a un **grupo de procesos** entero. Cada proceso pertenece a un grupo (`pgid`), y los grupos, a una **sesión** por terminal. La shell pone cada orden o tubería (`cat x | grep y | wc`) en su propio grupo y le dice al terminal cuál está **en primer plano**. Al pulsar Ctrl+C, es el *driver* del terminal, en el kernel, quien envía SIGINT a **todo el grupo en primer plano**. Por eso Ctrl+C para la tubería entera, y no solo el último programa. La herramienta `timeout` hace algo parecido:

```bash
strace -f -e trace=kill,wait4 -e signal=SIGTERM,SIGCHLD,SIGALRM timeout 1 sleep 5
```

```text
655461 --- SIGALRM {si_signo=SIGALRM, si_code=SI_TIMER, …} ---
655461 kill(655462, SIGTERM)            = 0
655462 --- SIGTERM {si_signo=SIGTERM, si_code=SI_USER, si_pid=655461, …} ---
655461 kill(0, SIGTERM)                 = 0
…
655462 +++ killed by SIGTERM +++
655461 --- SIGCHLD {si_signo=SIGCHLD, si_code=CLD_KILLED, si_pid=655462, …} ---
655461 wait4(655462, [{WIFSIGNALED(s) && WTERMSIG(s) == SIGTERM}], WNOHANG, NULL) = 655462
655461 +++ exited with 124 +++
```

(Salida recortada.) `timeout` (PID 655461) arma un temporizador; al recibir SIGALRM, manda SIGTERM a `sleep` y luego `kill(0, SIGTERM)`, que significa «a todo mi grupo», por si `sleep` hubiera creado hijos. El kernel avisa a `timeout` con SIGCHLD, que recoge el estado con `wait4` y sale con 124. En Python, `os.setpgid` mete un proceso en un grupo y `os.killpg` envía a todo el grupo:

```python
sys.stdout.flush()
hijos = []
for _ in range(3):
    pid = os.fork()
    if pid == 0:
        try:
            signal.pause()                # esperar una señal
        finally:
            os._exit(0)
    os.setpgid(pid, hijos[0] if hijos else pid)   # el primero es el líder
    hijos.append(pid)
os.killpg(hijos[0], signal.SIGTERM)       # una llamada, tres procesos
estados = [os.waitpid(pid, 0)[1] for pid in hijos]
print([os.WTERMSIG(e) == signal.SIGTERM for e in estados])  # => [True, True, True]
```

En el capítulo 8 lo usarás desde el otro lado: tu shell tendrá que ignorar SIGINT para que Ctrl+C mate a la orden que se está ejecutando y no a la shell.

## Resumen

- Una señal es un aviso asíncrono: la envía otro proceso (`kill`), el kernel por un error (SIGSEGV, SIGPIPE) o por un suceso (SIGCHLD, Ctrl+C). Se entrega al volver al espacio de usuario.
- Cada señal tiene una acción por defecto, que se puede cambiar por `SIG_IGN` o un manejador; la máscara la deja pendiente. Las estándar no se encolan; las de tiempo real, sí.
- SIGKILL y SIGSTOP no se pueden capturar. Muerto por la señal N: −N en Python, 128 + N en la shell y en Docker.
- En CPython, los manejadores corren en el hilo principal, entre instrucciones de *bytecode*; SIGINT lanza `KeyboardInterrupt` y SIGPIPE se ignora.
- En C, un manejador solo puede usar funciones *async-signal-safe*: que anote y actúe el programa. *Self-pipe*, `set_wakeup_fd`, `signalfd` y `sigwait` convierten señales en eventos.
- Una llamada interrumpida falla con `EINTR` o se reanuda; Python la reintenta (PEP 475).
- Apagado ordenado: SIGTERM, plazo de gracia y SIGKILL. El PID 1 de un contenedor ignora las señales sin manejador: `--init` y `CMD` en forma *exec*.
- Ctrl+C llega a todo el grupo de procesos en primer plano.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un manejador de SIGCHLD hace un solo <code>waitpid(-1, &amp;estado, WNOHANG)</code>. En producción, a veces quedan zombis. ¿Por qué?</summary>

Porque SIGCHLD es una señal estándar y **no se encola**. Si dos hijos terminan casi a la vez, o uno termina mientras el manejador ya está corriendo (durante el manejador, la propia señal está bloqueada), las dos notificaciones se funden en una sola entrega. El manejador recoge un hijo y el otro se queda zombi hasta que llegue otra SIGCHLD, que quizá nunca llega.

La solución es recoger en bucle hasta que no quede nadie: `while (waitpid(-1, &estado, WNOHANG) > 0) {}`. La señal significa «al menos un hijo ha cambiado de estado», no «exactamente uno». Es el mismo motivo por el que un `init` como tini recoge zombis en bucle.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe una función <code>con_limite(segundos, funcion)</code> que ejecute <code>funcion()</code> y lance <code>TimeoutError</code> si tarda más, usando SIGALRM. Déjala restaurando todo lo que toca.</summary>

```python
import signal
import time

def con_limite(segundos, funcion):
    def vencido(numero, marco):
        raise TimeoutError(f"más de {segundos} s")
    anterior = signal.signal(signal.SIGALRM, vencido)
    signal.setitimer(signal.ITIMER_REAL, segundos)
    try:
        return funcion()
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)        # desarmar
        signal.signal(signal.SIGALRM, anterior)        # restaurar

print(con_limite(1, lambda: "rápida"))  # => rápida
try:
    con_limite(0.05, lambda: time.sleep(3))
except TimeoutError as e:
    print(e)  # => más de 0.05 s
```

El `finally` es imprescindible: si la función acaba antes, hay que desarmar el temporizador, o la alarma lanzaría la excepción más tarde en cualquier otro punto. Limitaciones: solo en el hilo principal, no se puede anidar (hay un solo `ITIMER_REAL` por proceso) y no corta un cálculo largo dentro de una extensión en C. Por eso se prefieren los plazos de cada operación (`timeout=` en sockets, `asyncio.wait_for`).
</details>

<details class="ej" markdown="1">
<summary>3. Tu imagen de Docker termina con <code>CMD python main.py</code> y un compañero se queja de que cada despliegue tarda 10 segundos más de lo necesario y de que las conexiones a la base de datos no se cierran bien. Diagnostica y propone dos arreglos.</summary>

Con la forma *shell* de `CMD`, Docker ejecuta `/bin/sh -c "python main.py"` y el PID 1 es la shell (algunas hacen `exec` de la última orden, pero no hay que fiarse). SIGTERM va al PID 1: la shell no lo reenvía y, como PID 1 sin manejador, tampoco muere. A los 10 s, SIGKILL: Python muere sin código de cierre, las conexiones se cortan a lo bruto y el contenedor termina con 137.

Arreglos: la forma *exec*, `CMD ["python", "main.py"]`, para que Python sea el PID 1 y maneje SIGTERM (uvicorn ya lo hace; un script propio, con un manejador que active un `Event`); y `docker run --init` (o `tini` como `ENTRYPOINT`) para un PID 1 que reenvíe señales y recoja zombis. Compruébalo con `docker exec <contenedor> ps -o pid,comm` y con el código tras `docker stop`: 143 o 0 bien; 137, hubo que matarlo.
</details>
