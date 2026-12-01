# Proyecto: tu propia shell

La shell es el programa que más usas sin pensar en él. Cada vez que escribes `ls | grep py > lista.txt` y pulsas Intro, la shell parte la línea en palabras, crea tres procesos (`fork`), conecta dos de ellos con una tubería, redirige la salida del último a un fichero, convierte cada proceso en el programa que toca (`exec`), espera a que terminen (`wait`) y te enseña el código de salida. Todo eso son llamadas al sistema que ya conoces, y en este proyecto vas a escribirlas tú.

Construirás una shell pequeña en Python usando solo el módulo `os`, que expone las llamadas al sistema casi tal cual: `fork`, `execvp`, `waitpid`, `pipe`, `dup2`, `open`, `chdir`. Repasa antes el capítulo 4 (`fork`, `exec`, `wait`, zombis) y el capítulo 7 (señales, grupos de procesos y Ctrl+C). Los descriptores de fichero y `dup2` los verás a fondo en el capítulo 17; aquí basta con saber que los descriptores 0, 1 y 2 son la entrada, la salida y la salida de errores, y que `dup2(a, b)` hace que el descriptor `b` apunte a lo mismo que `a`.

!!! nota "Cómo hacer este proyecto"
    Hazlo **sin IA**. Cada etapa tiene pistas plegadas: ábrelas solo si te atascas más de 15 minutos. La solución completa está al final, también plegada. Puedes preguntar dudas de conceptos con el botón de cada sección, pero escribe tú el código. Prohibido usar `shlex` y `subprocess`: la gracia es hacerlo con las llamadas al sistema.

## Qué vas a construir

Dos funciones y un bucle interactivo:

- `partir(linea: str) -> list[str]`: parte la línea en palabras, respetando comillas simples (literales), comillas dobles (con `\"` y `\\` como escapes), la barra invertida fuera de comillas y la palabra vacía `''`. Los operadores `|`, `<`, `>` y `>>` sin comillas salen como piezas aparte, aunque vayan pegados (`cat<a` da `["cat", "<", "a"]`). Una comilla sin cerrar lanza `ValueError`.
- `ejecutar(linea: str) -> int`: ejecuta la línea y devuelve el código de salida, como `$?` en bash: el de la orden (el de la **última** en una tubería), 127 si la orden no existe, 128 + N si la mató la señal N y 2 si la línea está mal escrita. Las órdenes internas son `cd` (sin argumento, al `HOME`) y `exit [n]`, que lanza `SystemExit(n)`.
- Un bucle `principal()` que lee líneas con `input()`, llama a `ejecutar` y sale con Ctrl+D o `exit`.

```py
>>> ejecutar("echo hola mundo | tr a-z A-Z")
HOLA MUNDO
0
>>> ejecutar("ls /no/existe")
ls: cannot access '/no/existe': No such file or directory
2
>>> ejecutar("orden-inventada")
mishell: orden no encontrada: orden-inventada
127
>>> ejecutar("sort < nombres.txt | uniq -c > recuento.txt")
0
```

Y desde la terminal (`python3 mishell.py`), una sesión en la que Ctrl+C corta el `sleep` pero no la shell:

```text
mishell:/home/yo$ cd /tmp
mishell:/tmp$ sleep 100
^Cmishell:/tmp$ echo sigo viva
sigo viva
mishell:/tmp$ exit
```

## Las pruebas

Cópialas a tu archivo y llama a `comprobar(partir, ejecutar)` cuando creas que tienes una etapa terminada. Las pruebas ejecutan programas del sistema (`echo`, `tr`, `cat`, `wc`, `sh`, `true`, `false`) y comprueban sus resultados **leyendo ficheros** en un directorio temporal, porque la salida de un proceso hijo va directa al descriptor 1 y no pasa por el `print` de Python. Tres detalles para que las pruebas sean deterministas y no dejen basura aunque tu shell tenga fallos: una alarma (SIGALRM) corta a los 20 segundos si alguna orden se queda colgada, al final de cada etapa se comprueba que no queden hijos sin recoger (buscando en `/proc` los procesos cuyo padre es este) y, pase lo que pase, el bloque `finally` mata y recoge a los que queden, y restaura el directorio y las señales.

```python
def comprobar(partir, ejecutar):
    import os
    import signal
    import tempfile

    def hijos_sin_recoger():
        mios = []
        for nombre in os.listdir("/proc"):
            if nombre.isdigit():
                try:
                    with open(f"/proc/{nombre}/stat") as f:
                        campos = f.read().rsplit(")", 1)[1].split()
                except OSError:
                    continue
                if int(campos[1]) == os.getpid():
                    mios.append(int(nombre))
        return mios

    # Etapa 1: partir la línea en palabras
    assert partir("echo hola   mundo") == ["echo", "hola", "mundo"]
    assert partir("   ") == []
    assert partir("echo 'hola   mundo'") == ["echo", "hola   mundo"]
    assert partir('echo "di \\"hola\\"" fin') == ["echo", 'di "hola"', "fin"]
    assert partir("a'b c'\"d\"") == ["ab cd"]
    assert partir("echo '' x") == ["echo", "", "x"]
    assert partir(r"echo a\ b") == ["echo", "a b"]
    assert partir("cat<entrada>salida") == ["cat", "<", "entrada", ">", "salida"]
    assert partir("a|b>>c") == ["a", "|", "b", ">>", "c"]
    assert partir("echo 'a|b' \">\"") == ["echo", "a|b", ">"]
    for mala in ["echo 'sin cerrar", 'echo "tampoco']:
        try:
            partir(mala)
        except ValueError:
            pass
        else:
            raise AssertionError(f"debería fallar: {mala}")

    directorio = os.getcwd()
    sigint = signal.getsignal(signal.SIGINT)

    def colgada(numero, marco):
        raise AssertionError("una orden no termina: ¿cierras los extremos de las tuberías?")

    alarma = signal.signal(signal.SIGALRM, colgada)
    signal.setitimer(signal.ITIMER_REAL, 20)
    try:
        with tempfile.TemporaryDirectory() as tmp:
            def leer(nombre):
                with open(os.path.join(tmp, nombre)) as f:
                    return f.read()

            # Etapa 2: ejecutar una orden
            assert ejecutar("true") == 0
            assert ejecutar("false") == 1
            assert ejecutar("sh -c 'exit 42'") == 42
            assert ejecutar("") == 0
            assert ejecutar("orden-que-no-existe-xyz") == 127
            assert ejecutar("sh -c 'kill -TERM $$'") == 128 + signal.SIGTERM
            assert not hijos_sin_recoger(), "quedan hijos sin recoger (zombis)"

            # Etapa 3: órdenes internas
            assert ejecutar(f"cd '{tmp}'") == 0
            assert os.path.samefile(os.getcwd(), tmp)
            assert ejecutar("cd /no/existe/xyz") != 0
            assert os.path.samefile(os.getcwd(), tmp)
            try:
                ejecutar("exit 3")
            except SystemExit as e:
                assert e.code == 3
            else:
                raise AssertionError("exit debería lanzar SystemExit")

            # Etapa 4: redirecciones (rutas relativas: estamos en tmp)
            assert ejecutar("echo hola mundo > salida.txt") == 0
            assert leer("salida.txt") == "hola mundo\n"
            ejecutar("echo otra >> salida.txt")
            assert leer("salida.txt") == "hola mundo\notra\n"
            ejecutar("echo pisada > salida.txt")
            assert leer("salida.txt") == "pisada\n"
            assert ejecutar("tr a-z A-Z < salida.txt > mayus.txt") == 0
            assert leer("mayus.txt") == "PISADA\n"
            ejecutar("echo '>' 'no es redirección' > raro.txt")
            assert leer("raro.txt") == "> no es redirección\n"
            assert ejecutar("cat < no-existe.txt > nada.txt") != 0
            assert ejecutar("echo hola >") != 0
            assert not hijos_sin_recoger(), "quedan hijos sin recoger (zombis)"

            # Etapa 5: tuberías
            assert ejecutar("echo uno dos tres | tr ' ' '\\n' | wc -l > cuenta.txt") == 0
            assert leer("cuenta.txt").strip() == "3"
            assert ejecutar("true | false") == 1
            assert ejecutar("false | true") == 0
            assert ejecutar("cat < mayus.txt | tr P p | cat > tubo.txt") == 0
            assert leer("tubo.txt") == "pISADA\n"
            muchas = "sh -c 'i=0; while [ $i -lt 20000 ]; do echo linea; i=$((i+1)); done'"
            assert ejecutar(f"{muchas} | wc -l > grande.txt") == 0
            assert leer("grande.txt").strip() == "20000"
            assert ejecutar("| wc") != 0
            assert not hijos_sin_recoger(), "quedan hijos sin recoger (zombis)"

            # Etapa 6: Ctrl+C mata a la orden, no a la shell
            try:
                codigo = ejecutar("sh -c 'kill -INT $PPID; exit 7'")
            except KeyboardInterrupt:
                raise AssertionError("SIGINT ha llegado a la shell") from None
            assert codigo == 7
            assert signal.getsignal(signal.SIGINT) is sigint, "restaura SIGINT al terminar"
            assert ejecutar("sh -c 'kill -INT $$'") == 128 + signal.SIGINT, "el hijo debe restaurar SIGINT"
            assert ejecutar("sh -c 'kill -INT $$' | cat > nada.txt") == 0
            assert not hijos_sin_recoger(), "quedan hijos sin recoger (zombis)"
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, alarma)
        signal.signal(signal.SIGINT, sigint)
        os.chdir(directorio)
        for pid in hijos_sin_recoger():          # no dejar procesos vivos
            try:
                os.kill(pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            os.waitpid(pid, 0)
    return "todas las pruebas superadas"
```

## Etapa 1: partir la línea en palabras

Una shell no usa `str.split()`: `echo 'hola   mundo'` tiene **dos** palabras, y la segunda conserva sus tres espacios. Recorre la línea carácter a carácter con un pequeño autómata: fuera de comillas, un espacio **cierra** la palabra en curso; una comilla simple añade a la palabra todo lo que haya hasta la siguiente comilla simple, tal cual; una comilla doble hace lo mismo, salvo que `\"` y `\\` se convierten en `"` y `\`; una barra invertida fuera de comillas añade el carácter siguiente, sea cual sea. Las comillas no separan palabras: `a'b c'"d"` es una sola palabra, `ab cd`.

Los operadores son la parte delicada. `echo '>' x` debe imprimir `> x`, mientras que `echo > x` redirige. Así que `partir` tiene que devolver los operadores de forma que el resto de la shell los distinga de una palabra `">"` que venía entre comillas, y a la vez la prueba compara con cadenas normales.

<details class="ej" markdown="1">
<summary>Pista: ¿cómo distingo la palabra vacía <code>''</code> de «no hay palabra»?</summary>

Con una lista de caracteres acumulados no basta: tras `''` la lista está vacía, igual que tras un espacio. Lleva aparte un indicador, `hay_palabra`, que se pone a `True` en cuanto aparece cualquier cosa que forme parte de una palabra, comillas incluidas. Al cerrar, añades la palabra si el indicador está activo, aunque esté vacía. Es lo que permite `grep '' fichero`, que busca la cadena vacía.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿cómo marco un operador sin dejar de devolver cadenas?</summary>

Una subclase de `str`: `class Operador(str): pass`. `Operador(">") == ">"` es `True`, así que las pruebas pasan, pero `isinstance(p, Operador)` te dice si venía sin comillas. Reconoce `>>` antes que `>` (mira dos caracteres con `linea.startswith(">>", i)`), y cierra la palabra en curso antes de añadir el operador, para que `cat<a` dé tres piezas.
</details>

## Etapa 2: ejecutar una orden

Para ejecutar `ls -l` desde Python, la secuencia es la del capítulo 4:

1. `os.fork()`: ahora hay dos procesos idénticos. En el hijo, `fork` devuelve 0; en el padre, el PID del hijo.
2. En el hijo, `os.execvp(argv[0], argv)`: sustituye el programa del proceso (Python) por `ls`. La `p` significa que busca el programa en los directorios de `PATH`, como hace la shell. Si funciona, **no vuelve nunca**: el código Python del hijo ha desaparecido.
3. En el padre, `os.waitpid(pid, 0)`: espera a que el hijo termine y lo recoge (si no, se queda zombi). Devuelve un estado codificado que `os.waitstatus_to_exitcode` traduce: el código de salida, o −N si lo mató la señal N. Las shells devuelven 128 + N en ese caso.

Antes, parte la línea; si no hay palabras, devuelve 0 sin crear nada. Y separa ya el análisis en dos pasos: `partir` da palabras, y otra función las convierte en una lista de órdenes (cada una con su `argv` y, más adelante, sus redirecciones). Te ahorrará reescribir en las etapas 4 y 5.

<details class="ej" markdown="1">
<summary>Pista: el hijo ejecuta el resto de mi programa cuando la orden no existe</summary>

Si `execvp` falla (orden inexistente), lanza `FileNotFoundError` **en el hijo**, que es una copia completa de tu programa. Si dejas que la excepción suba, el hijo seguirá ejecutando tu código: tendrás dos shells leyendo de la misma terminal, o, en las pruebas, dos procesos ejecutando el resto de `comprobar`. En el hijo, captura el error, escribe un mensaje en el descriptor 2 con `os.write` y termina con `os._exit(127)`. Nunca `sys.exit`, que lanza una excepción que también puede ser capturada más arriba y además vacía los *buffers* de Python heredados del padre (capítulo 17). Una red de seguridad útil: envuelve todo el código del hijo en `try:` … `finally: os._exit(1)`.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿por qué 127?</summary>

Es el convenio de POSIX para «orden no encontrada»: lo usan `sh`, `bash` y `env`, y por eso `$?` vale 127 cuando escribes mal una orden. El 126 significa «encontrada, pero no se puede ejecutar» (sin permiso de ejecución, por ejemplo). Los valores por encima de 128 quedan para «muerto por una señal». Así, quien lea el código distingue los casos sin mirar mensajes.
</details>

## Etapa 3: órdenes internas `cd` y `exit`

Prueba a implementar `cd` como un programa externo: `fork`, el hijo hace `chdir` y termina. No sirve de nada, porque el directorio actual es un atributo **de cada proceso** (capítulo 4): el hijo cambia el suyo y muere, y el de la shell sigue igual. Por eso `cd` tiene que ser **interna**: la ejecuta la propia shell, sin `fork`, con `os.chdir`. Lo mismo pasa con `exit` (terminar a la shell, no a un hijo), `export` (cambiar el entorno de la shell, que heredarán los hijos futuros) o `ulimit`. Algunos sistemas (macOS, por ejemplo) incluyen un `/usr/bin/cd` externo por compatibilidad con POSIX, y solo puede cambiar su propio directorio.

Antes de hacer `fork`, mira si la primera palabra es una orden interna y, si lo es, llama a su función. `cd` sin argumentos va a `os.environ["HOME"]`; si `chdir` falla, mensaje y código 1. `exit` lanza `SystemExit(n)`, que el bucle principal convertirá en el final de la shell (así `ejecutar` se puede probar sin que termine el proceso).

<details class="ej" markdown="1">
<summary>Pista: ¿y si <code>cd</code> va en una tubería, como <code>cd /tmp | cat</code>?</summary>

En bash, cada parte de una tubería se ejecuta en un proceso hijo (salvo opciones especiales), así que `cd /tmp | cat` no cambia el directorio de la shell. Basta con tratar como internas las órdenes que van solas en la línea; si aparecen en una tubería, tu shell intentará ejecutar un programa llamado `cd`, igual que bash ejecutaría el `cd` interno en un subproceso sin efecto visible.
</details>

## Etapa 4: redirecciones `<`, `>` y `>>`

`sort < nombres.txt > ordenados.txt` ejecuta `sort` con la entrada y la salida cambiadas. `sort` no sabe nada de ficheros: lee del descriptor 0 y escribe en el 1. El truco está en el hueco entre `fork` y `exec`, y es la razón de que sean dos llamadas separadas: el hijo, todavía ejecutando tu Python, abre los ficheros y los coloca en los descriptores 0 y 1 con `dup2`; después hace `exec`, y el programa nuevo hereda esos descriptores sin enterarse.

- `< f`: `os.open(f, os.O_RDONLY)` y `dup2` sobre 0.
- `> f`: `os.open(f, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)` y `dup2` sobre 1.
- `>> f`: igual, con `O_APPEND` en lugar de `O_TRUNC`.

En el análisis, cada operador de redirección consume la palabra siguiente como nombre de fichero, que no forma parte del `argv`; si falta (`echo hola >`), es un error de sintaxis y se devuelve 2 sin ejecutar nada.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué abrir los ficheros en el hijo y no en el padre?</summary>

Si los abres en el padre, tienes que acordarte de cerrarlos después en el padre y, si la shell hace `dup2` sobre su propio descriptor 1, pierdes la salida de la shell. En el hijo todo es desechable: lo que abras y redirijas muere con él. Además, el fichero se abre con los permisos y el directorio del hijo, que son los de la shell en ese momento. Si `open` falla (no existe el fichero de entrada), el hijo escribe el error y termina con `os._exit(1)`; el padre ve el código 1, como en bash.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿qué hago con el descriptor que devuelve <code>open</code> tras el <code>dup2</code>?</summary>

Ciérralo. Tras `os.dup2(fd, 1)`, los descriptores `fd` y 1 apuntan al mismo fichero abierto; el programa nuevo solo necesita el 1, y un descriptor de más heredado por `exec` es un pequeño escape de recursos (y, con tuberías, algo peor: lo verás en la etapa 5).
</details>

## Etapa 5: tuberías `a | b | c`

Una tubería es un *buffer* del kernel con dos extremos (capítulo 16): `os.pipe()` devuelve dos descriptores, uno de lectura y otro de escritura. Para `a | b | c` necesitas dos tuberías y tres hijos: `a` con su salida en la escritura de la primera, `b` con su entrada en la lectura de la primera y su salida en la escritura de la segunda, y `c` leyendo de la segunda. Los tres se crean **antes** de esperar a ninguno: corren a la vez, y el código de salida es el del último.

Lo que hace que esto funcione, o que se cuelgue, es **cerrar los extremos que sobran**. Un lector de tubería solo recibe el fin de fichero (`read` devuelve 0) cuando **todos** los descriptores de escritura de esa tubería están cerrados, en todos los procesos. Si la shell, o el propio `wc`, conserva abierto un extremo de escritura, `wc` esperará para siempre más datos que nunca llegarán. Las pruebas lo detectan con una tubería de 20.000 líneas (más que los 64 KiB del *buffer*, para que además falle quien espere a `a` antes de lanzar `b`), y la alarma corta a los 20 segundos.

<details class="ej" markdown="1">
<summary>Pista: un orden para crear y cerrar sin perderse</summary>

Recorre las órdenes llevando `entrada`, el extremo de lectura de la tubería anterior (`None` para la primera). Para cada orden que no sea la última, crea una tubería nueva `(lectura, escritura)`. Haz `fork`. En el hijo: `dup2(entrada, 0)` si hay entrada, `dup2(escritura, 1)` si hay escritura, y cierra todos esos descriptores originales y también `lectura`, que es para el siguiente. En el padre, justo después del `fork`, cierra `entrada` y `escritura` (ya los tiene el hijo) y guarda `lectura` como `entrada` de la siguiente vuelta. Así el padre nunca tiene más de una tubería abierta, y cada hijo hereda solo lo que necesita.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿por qué espero a todos los hijos y no solo al último?</summary>

Porque cada hijo que no recojas con `waitpid` se queda zombi (capítulo 4) y las pruebas lo detectan. Además, el primero de la tubería puede terminar después que el último: en `yes | head -1`, `head` termina enseguida y `yes` muere después, por SIGPIPE, al escribir en una tubería sin lectores (capítulo 7). Recógelos a todos y quédate con el estado del último.
</details>

## Etapa 6: que Ctrl+C mate al hijo y no a la shell

Al pulsar Ctrl+C, el terminal envía SIGINT a todo el grupo de procesos en primer plano (capítulo 7). Tu shell no crea grupos propios, así que la shell y sus hijos están en el mismo grupo y reciben los dos la señal: el `sleep` muere, pero Python también recibe SIGINT y lanza `KeyboardInterrupt` en mitad del `waitpid`. La solución de las shells sencillas es que la shell **ignore** SIGINT mientras espera a sus hijos y que cada hijo vuelva a la acción por defecto antes de `exec`.

El orden importa en los dos lados. En la shell, ignora la señal **antes** del `fork` (si no, un Ctrl+C entre el `fork` y el cambio te mataría) y restaura la disposición anterior al terminar de esperar, en un `finally`: en el *prompt*, Ctrl+C debe seguir sirviendo para borrar la línea. En el hijo, restáurala a `signal.SIG_DFL` **antes** de `exec`, porque una señal ignorada **sigue ignorada** después de `exec` (las que tienen manejador vuelven a la acción por defecto, porque el código del manejador desaparece, pero `SIG_IGN` se hereda). Sin ese paso, ningún programa lanzado desde tu shell se podría parar con Ctrl+C.

<details class="ej" markdown="1">
<summary>Pista: ¿cómo comprueban esto las pruebas sin pulsar Ctrl+C?</summary>

Con `sh -c 'kill -INT $PPID; exit 7'`: el hijo envía SIGINT a su padre, tu shell, y termina con 7. Si la shell no la ignora, `ejecutar` lanza `KeyboardInterrupt`; si la ignora, devuelve 7. Y con `sh -c 'kill -INT $$'`, el hijo se la envía a sí mismo: si restauraste `SIG_DFL`, muere y la shell devuelve 130 (128 + 2); si heredó `SIG_IGN`, sobrevive y devuelve 0. Ninguna de las dos envía la señal al grupo entero, que incluiría al proceso que ejecuta las pruebas.
</details>

## Para ir más allá

- **Control de trabajos**: `orden &` para lanzar en segundo plano, y `jobs`, `fg` y `bg`. Hace falta poner cada tubería en su propio grupo de procesos (`os.setpgid`), decirle al terminal cuál está en primer plano (`os.tcsetpgrp`) y recoger con `waitpid(-1, os.WNOHANG)` los trabajos que terminen. Con grupos propios ya no necesitas ignorar SIGINT: el terminal solo se la manda al grupo en primer plano.
- **`2>`, `2>&1` y `&&`/`||`**: la redirección de errores es un `dup2` sobre el 2; `a && b` ejecuta `b` solo si `a` devuelve 0.
- **Variables y `export`**: expandir `$HOME` y `$?` en `partir` (fuera de comillas simples) y mantener un entorno propio que pasar con `os.execvpe`.
- **Búsqueda en `PATH` a mano**: sustituye `execvp` por `execv` y recorre `os.environ["PATH"]` tú mismo, comprobando con `os.access(ruta, os.X_OK)`, para distinguir 126 de 127.
- **Historial y edición de línea**: `import readline` antes de `input()` te da flechas e historial gratis.

## Solución

<details class="ej" markdown="1">
<summary>Ver una solución completa (intenta antes hacerlo tú)</summary>

```python
import os
import signal
import sys
from dataclasses import dataclass, field


class Operador(str):
    """Un |, <, > o >> escrito sin comillas. Compara igual que la cadena."""


def partir(linea):
    palabras = []
    actual = []
    hay_palabra = False                       # distingue '' (palabra vacía) de nada
    i = 0

    def cerrar():
        nonlocal actual, hay_palabra
        if hay_palabra:
            palabras.append("".join(actual))
        actual, hay_palabra = [], False

    while i < len(linea):
        c = linea[i]
        if c.isspace():
            cerrar()
            i += 1
        elif c == "'":                        # literal hasta la siguiente '
            fin = linea.find("'", i + 1)
            if fin < 0:
                raise ValueError("comilla simple sin cerrar")
            actual.append(linea[i + 1:fin])
            hay_palabra = True
            i = fin + 1
        elif c == '"':                        # literal salvo \" y \\
            i += 1
            while True:
                if i >= len(linea):
                    raise ValueError("comilla doble sin cerrar")
                c = linea[i]
                if c == '"':
                    break
                if c == "\\" and i + 1 < len(linea) and linea[i + 1] in '"\\':
                    i += 1
                    c = linea[i]
                actual.append(c)
                i += 1
            hay_palabra = True
            i += 1
        elif c == "\\":                       # escapa el carácter siguiente
            if i + 1 >= len(linea):
                raise ValueError("barra invertida al final")
            actual.append(linea[i + 1])
            hay_palabra = True
            i += 2
        elif c in "|<>":
            cerrar()
            op = ">>" if linea.startswith(">>", i) else c
            palabras.append(Operador(op))
            i += len(op)
        else:
            actual.append(c)
            hay_palabra = True
            i += 1
    cerrar()
    return palabras


@dataclass
class Orden:
    argv: list = field(default_factory=list)
    entrada: str | None = None
    salida: str | None = None
    anadir: bool = False


def analizar(palabras):
    ordenes = [Orden()]
    i = 0
    while i < len(palabras):
        p = palabras[i]
        if not isinstance(p, Operador):
            ordenes[-1].argv.append(p)
        elif p == "|":
            if not ordenes[-1].argv:
                raise ValueError("tubería sin orden delante")
            ordenes.append(Orden())
        else:
            if i + 1 == len(palabras) or isinstance(palabras[i + 1], Operador):
                raise ValueError(f"falta el fichero detrás de {p}")
            i += 1
            if p == "<":
                ordenes[-1].entrada = palabras[i]
            else:
                ordenes[-1].salida = palabras[i]
                ordenes[-1].anadir = p == ">>"
        i += 1
    if not ordenes[-1].argv:
        raise ValueError("falta una orden")
    return ordenes


def error(mensaje):
    os.write(2, f"mishell: {mensaje}\n".encode())


def interna_cd(argv):
    destino = argv[1] if len(argv) > 1 else os.environ.get("HOME", "/")
    try:
        os.chdir(destino)
    except OSError as e:
        error(f"cd: {destino}: {e.strerror}")
        return 1
    return 0


def interna_exit(argv):
    try:
        codigo = int(argv[1]) if len(argv) > 1 else 0
    except ValueError:
        error(f"exit: {argv[1]}: se esperaba un número")
        return 2
    raise SystemExit(codigo)


INTERNAS = {"cd": interna_cd, "exit": interna_exit}


def preparar_hijo(orden, entrada, salida, sobrante):
    """Se ejecuta en el hijo, entre fork y exec. Nunca vuelve."""
    signal.signal(signal.SIGINT, signal.SIG_DFL)      # Ctrl+C vuelve a matarlo
    if sobrante is not None:
        os.close(sobrante)
    try:
        if orden.entrada is not None:
            entrada = os.open(orden.entrada, os.O_RDONLY)
        if orden.salida is not None:
            modo = os.O_APPEND if orden.anadir else os.O_TRUNC
            salida = os.open(orden.salida, os.O_WRONLY | os.O_CREAT | modo, 0o644)
    except OSError as e:
        error(f"{e.filename}: {e.strerror}")
        os._exit(1)
    for fd, destino in ((entrada, 0), (salida, 1)):
        if fd is not None:
            os.dup2(fd, destino)
            os.close(fd)
    try:
        os.execvp(orden.argv[0], orden.argv)
    except FileNotFoundError:
        error(f"orden no encontrada: {orden.argv[0]}")
        os._exit(127)
    except OSError as e:
        error(f"{orden.argv[0]}: {e.strerror}")
        os._exit(126)


def lanzar(ordenes):
    anterior = signal.signal(signal.SIGINT, signal.SIG_IGN)   # antes del fork
    pids = []
    entrada = None                        # lectura de la tubería anterior
    try:
        for n, orden in enumerate(ordenes):
            lectura = escritura = None
            if n < len(ordenes) - 1:
                lectura, escritura = os.pipe()
            pid = os.fork()
            if pid == 0:
                try:
                    preparar_hijo(orden, entrada, escritura, lectura)
                finally:
                    os._exit(1)           # red de seguridad: el hijo no vuelve
            pids.append(pid)
            for fd in (entrada, escritura):   # el padre no los necesita
                if fd is not None:
                    os.close(fd)
            entrada = lectura
        estados = [os.waitpid(pid, 0)[1] for pid in pids]
    finally:
        signal.signal(signal.SIGINT, anterior)
    codigo = os.waitstatus_to_exitcode(estados[-1])
    return 128 - codigo if codigo < 0 else codigo


def ejecutar(linea):
    try:
        palabras = partir(linea)
        if not palabras:
            return 0
        ordenes = analizar(palabras)
    except ValueError as e:
        error(f"sintaxis: {e}")
        return 2
    if len(ordenes) == 1 and ordenes[0].argv[0] in INTERNAS:
        return INTERNAS[ordenes[0].argv[0]](ordenes[0].argv)
    sys.stdout.flush()
    return lanzar(ordenes)


def principal():
    codigo = 0
    while True:
        try:
            linea = input(f"mishell:{os.getcwd()}$ ")
        except EOFError:                  # Ctrl+D
            print()
            return codigo
        except KeyboardInterrupt:         # Ctrl+C en el prompt: línea nueva
            print()
            continue
        try:
            codigo = ejecutar(linea)
        except SystemExit as e:
            return e.code


print(comprobar(partir, ejecutar))  # => todas las pruebas superadas
```

Para usarla como programa, añade al final del fichero `if __name__ == "__main__": sys.exit(principal())` y ejecuta `python3 mishell.py`.

Detalles que merece la pena mirar:

- `partir` es un autómata de estados implícito: el estado es «dónde estoy» (fuera, dentro de comillas simples, dentro de dobles), y cada rama del `if` consume caracteres hasta cambiar de estado. Las shells reales hacen lo mismo con más estados (expansión de variables, `$(...)`, comentarios).
- `Operador(str)` resuelve el problema de las comillas sin cambiar la interfaz: el análisis pregunta `isinstance(p, Operador)`, y todo lo demás ve cadenas normales.
- `SIGINT` se ignora **antes** de cualquier `fork` y se restaura en un `finally`, para que ni un Ctrl+C a destiempo ni un error dejen a la shell en un estado raro. El hijo restaura `SIG_DFL` como primera instrucción.
- En `lanzar`, el padre cierra `entrada` y `escritura` justo después de cada `fork`: en ningún momento hay más de una tubería abierta en el padre, y ningún hijo hereda extremos de escritura ajenos. Por eso la tubería de 20.000 líneas termina.
- Cada hijo termina siempre con `exec` o `os._exit`, y el `try`/`finally` alrededor de `preparar_hijo` garantiza que, aunque haya un error inesperado, el hijo no vuelva al código del padre.
- Los mensajes de error van con `os.write(2, …)`, no con `print`: en el hijo no se usa el *buffer* de `sys.stdout` heredado del padre, y en el padre no se mezclan con la salida de las órdenes. Antes de `fork`, `ejecutar` vacía `sys.stdout` para que el texto pendiente de la shell no se copie en el hijo (capítulo 17).
- Lo que **no** hace esta shell y bash sí: grupos de procesos y control de trabajos, expansión de variables y comodines (`*.py`, que en Unix expande la shell, no el programa), `2>`, `&&`, *here documents*, funciones y *scripts*. Si quieres ver cuánto más hay, `man bash` tiene más de 7.000 líneas en mi máquina.
</details>
