# Hilos, procesos y el GIL

"Python no puede hacer varias cosas a la vez por culpa del GIL" es una frase que habrás oído. Es una verdad a medias, y entender la mitad que es mentira te permite elegir bien entre hilos, procesos y `asyncio`. Además, el GIL está empezando a desaparecer, y conviene saber qué significa eso.

## Concurrencia y paralelismo

Dos conceptos que se confunden a menudo:

- **Concurrencia**: gestionar varias tareas a la vez, aunque se vayan turnando. Un camarero que atiende diez mesas: toma nota en una, va a otra mientras la cocina prepara el plato…
- **Paralelismo**: ejecutar varias tareas **en el mismo instante**, en varios núcleos de CPU. Diez camareros.

Y dos tipos de trabajo:

- **Limitado por E/S** (*I/O-bound*): la mayor parte del tiempo se pasa **esperando** (a la red, a la base de datos, al disco). Una API típica es así: de los 50 ms de una petición, 45 son esperar a PostgreSQL.
- **Limitado por CPU** (*CPU-bound*): la mayor parte del tiempo se pasa **calculando** (procesar imágenes, comprimir, entrenar un modelo, cálculos numéricos en Python puro).

Para trabajo de E/S basta con concurrencia: mientras una tarea espera, otra avanza. Para trabajo de CPU hace falta paralelismo.

## Hilos y procesos

- Un **proceso** es un programa en ejecución, con su propia memoria. Dos procesos no comparten variables: si quieren intercambiar datos, tienen que enviárselos (y eso implica copiarlos).
- Un **hilo** (*thread*) es una línea de ejecución **dentro** de un proceso. Todos los hilos de un proceso comparten la misma memoria: los mismos objetos, las mismas variables globales.

Compartir memoria hace los hilos baratos y cómodos, pero peligrosos: si dos hilos modifican el mismo objeto a la vez, pueden corromperlo.

## Qué es el GIL

El **GIL** (*Global Interpreter Lock*) es un candado dentro de CPython: **solo el hilo que lo tiene puede ejecutar bytecode de Python**. Aunque tengas 16 núcleos y 16 hilos, en cada instante solo uno ejecuta código Python.

¿Por qué existe? Sobre todo, por el conteo de referencias (capítulo 7). Cada vez que un objeto gana o pierde una referencia, su contador cambia. Si dos hilos modificaran el mismo contador a la vez sin protección, el valor podría quedar mal, y un objeto podría liberarse mientras alguien lo usa (o no liberarse nunca). Proteger cada contador con su propio candado sería lentísimo. Y lo mismo pasa con muchas otras estructuras internas del intérprete (las listas de objetos libres, las cachés, los propios diccionarios). Un candado global es la solución sencilla: hace seguro y rápido el intérprete con un solo hilo, a cambio de impedir el paralelismo entre hilos.

## Cuándo se suelta el GIL

Aquí está la mitad mentirosa de la frase del principio. El GIL **no** está bloqueado todo el tiempo:

1. **En las operaciones de E/S.** Cuando un hilo lee de un socket, espera a la base de datos o duerme (`time.sleep`), CPython suelta el GIL. Mientras ese hilo espera, otro puede ejecutar Python.
2. **Periódicamente.** Si un hilo lleva un rato calculando, CPython le pide que suelte el GIL para dar turno a los demás. Ese intervalo es configurable:

```python
import sys

print(sys.getswitchinterval())  # => 0.005
```

3. **En código C que lo suelta explícitamente.** NumPy, la compresión con `zlib`, el hashing con `hashlib` y muchas bibliotecas en C o Rust sueltan el GIL mientras hacen su trabajo pesado.

Por eso, **para trabajo de E/S, los hilos funcionan perfectamente en Python**:

```python
import time
from concurrent.futures import ThreadPoolExecutor

def consulta_lenta(n):
    time.sleep(0.2)  # simula esperar a una API; suelta el GIL
    return n * 2

inicio = time.perf_counter()
with ThreadPoolExecutor(max_workers=5) as pool:
    resultados = list(pool.map(consulta_lenta, range(5)))
duracion = time.perf_counter() - inicio

print(resultados)  # => [0, 2, 4, 6, 8]
print(duracion < 0.5)  # => True
```

Cinco esperas de 0,2 s en unos 0,2 s en total, no 1 s.

Con trabajo de CPU en Python puro, en cambio, los hilos se turnan el GIL y no ganas nada (incluso pierdes un poco por los cambios de turno).

## El GIL no te protege de las condiciones de carrera

Error frecuente: "como hay GIL, mi código con hilos es seguro". No. El GIL protege **el intérprete**, no **tu lógica**. Puede cambiar de hilo entre dos instrucciones de bytecode, y una sola línea de Python son varias instrucciones:

```python
import dis

contador = 0

def incrementa():
    global contador
    contador += 1

ops = [i.opname for i in dis.get_instructions(incrementa)]
print([op for op in ops if op in ("LOAD_GLOBAL", "BINARY_OP", "STORE_GLOBAL")])  # => ['LOAD_GLOBAL', 'BINARY_OP', 'STORE_GLOBAL']
```

Leer (`LOAD_GLOBAL`), sumar (`BINARY_OP`), guardar (`STORE_GLOBAL`), con una instrucción en medio que carga el `1` y cuyo nombre cambia según la versión. Si el hilo A lee `contador = 5`, CPython cambia al hilo B, que lee 5 y guarda 6, y luego vuelve el A y guarda 6, se ha perdido un incremento. Cualquier operación de "leer, decidir y escribir" sobre datos compartidos necesita un **candado** (`threading.Lock`):

```python
import threading

contador = 0
candado = threading.Lock()

def trabaja():
    global contador
    for _ in range(10_000):
        with candado:
            contador += 1

hilos = [threading.Thread(target=trabaja) for _ in range(4)]
for h in hilos:
    h.start()
for h in hilos:
    h.join()
print(contador)  # => 40000
```

Fíjate en el `with`: un `Lock` es un gestor de contexto (capítulo 15), así que se suelta aunque haya una excepción. Mejor aún que los candados: evita compartir estado mutable entre hilos. Pasa los datos por una `queue.Queue` o devuelve resultados en lugar de modificar variables globales.

Un aviso si intentas ver el fallo con tus propios ojos: quita el candado, sube a un millón de vueltas por hilo y lo más probable es que salga el número exacto. En mis pruebas con la 3.14 y la 3.15 (con GIL), 4 hilos × 1 000 000 de `contador += 1` dieron siempre 4 000 000. No es que sea seguro: CPython solo cede el GIL en ciertos puntos (saltos hacia atrás, llamadas), y en este bucle casi nunca caen entre la lectura y la escritura. Basta un cambio en tu código, en la versión de Python, o usar la versión sin GIL (donde el fallo aparece enseguida) para que se pierdan incrementos. Una condición de carrera que no se reproduce sigue siendo una condición de carrera.

## Más herramientas de `threading` y `queue`

El `Lock` es la pieza básica, pero rara vez la mejor. Las que resuelven los problemas habituales:

- **`queue.Queue`**: una cola segura entre hilos, con su candado dentro. Con `maxsize`, el productor se bloquea si los consumidores no dan abasto (contrapresión) en lugar de llenar la memoria.
- **`threading.Event`**: una bandera que un hilo activa (`set()`) y otros esperan (`wait()`). La forma habitual de decir "parad" a un grupo de hilos.
- **`threading.Semaphore(n)`**: deja pasar a `n` hilos a la vez. Sirve para no abrir más de 10 conexiones a un servicio externo aunque tengas 50 hilos.
- **`threading.RLock`**: un candado que el mismo hilo puede volver a adquirir (útil si una función con candado llama a otra que también lo toma).
- **`threading.local()`**: un objeto cuyos atributos son distintos en cada hilo; así guardaban las bibliotecas síncronas "la conexión de este hilo". En asyncio todas las tareas comparten hilo, así que allí no sirve: se usa `contextvars` (capítulo 21).

El patrón productor-consumidor con una cola:

```python
import queue
import threading

entrada, salida = queue.Queue(maxsize=5), queue.Queue()

def trabajador():
    while (n := entrada.get()) is not None:  # None: señal de parada
        salida.put(n * n)

hilos = [threading.Thread(target=trabajador) for _ in range(3)]
for h in hilos:
    h.start()
for n in range(10):
    entrada.put(n)  # espera si la cola está llena
for _ in hilos:
    entrada.put(None)  # una señal de parada por hilo
for h in hilos:
    h.join()
print(sorted(salida.get() for _ in range(salida.qsize())))  # => [0, 1, 4, 9, 16, 25, 36, 49, 64, 81]
```

Ningún hilo toca una variable compartida: todo pasa por las colas, que ya traen su sincronización.

## Procesos: paralelismo real

Para trabajo de CPU, la solución clásica es usar **varios procesos**. Cada uno tiene su propio intérprete y su propio GIL, así que sí se ejecutan en paralelo en varios núcleos:

```py
from concurrent.futures import ProcessPoolExecutor

def es_primo(n):
    if n < 2:
        return False
    return all(n % d for d in range(2, int(n ** 0.5) + 1))

if __name__ == "__main__":
    numeros = range(10_000_000, 10_000_200)
    with ProcessPoolExecutor() as pool:
        primos = sum(pool.map(es_primo, numeros, chunksize=20))
    print(primos)
```

El precio:

- **Arrancar un proceso cuesta** (decenas de milisegundos y memoria propia).
- **Los datos se copian**: los argumentos y los resultados se **serializan** con `pickle` para enviarlos de un proceso a otro. Si pasas datos enormes para hacer poco cálculo, pierdes más de lo que ganas. Por eso `chunksize` agrupa varias tareas por envío.
- Las funciones y los datos tienen que poder serializarse con `pickle` (una `lambda` no puede).
- El `if __name__ == "__main__":` es **obligatorio en todos los sistemas**: los procesos hijos importan tu módulo principal, y sin esa guarda volverían a lanzar procesos. Hasta la 3.13 en Linux podías olvidarlo sin consecuencias; desde la 3.14, ya no (lo ves en la sección siguiente).

Los servidores web hacen esto mismo: Gunicorn o Uvicorn con `--workers 4` lanzan cuatro **procesos**, cada uno con su intérprete. Por eso una variable global o una caché en memoria **no se comparte entre workers**: cada proceso tiene la suya. Si necesitas estado compartido, va a Redis o a la base de datos.

## Cómo nace un proceso hijo: `fork`, `spawn` y `forkserver`

`multiprocessing` tiene tres formas de crear los procesos, y cuál se usa cambia qué ve el hijo:

- **`fork`** (solo Unix): el sistema duplica el proceso entero. El hijo arranca con una copia de toda la memoria del padre (copia perezosa: solo se copian las páginas que alguien modifica). Es rápido y el hijo "ve" todo lo que el padre tenía cargado. El problema son los **hilos**: el hijo solo tiene el hilo que hizo el `fork`, y si otro hilo tenía tomado un candado (el de `logging`, el de un driver de base de datos), en el hijo queda cerrado para siempre y el proceso se cuelga. Desde la 3.12, Python avisa con un `DeprecationWarning` si haces `fork` en un proceso con varios hilos.
- **`spawn`**: arranca un intérprete nuevo y limpio, que **importa tu módulo principal** (de ahí la guarda) y recibe la función y los argumentos con `pickle`. Es más lento, pero no hereda estado roto. Es el método por defecto en Windows y en macOS (desde la 3.8).
- **`forkserver`**: al principio se arranca un proceso servidor limpio, sin hilos, y cada hijo nuevo es un `fork` de ese servidor, no de tu programa. Combina la seguridad de `spawn` con parte de la velocidad de `fork`. **Desde la 3.14 es el método por defecto en Linux** (antes era `fork`).

El cambio de la 3.14 rompe código que funcionaba "de casualidad":

```py
import multiprocessing as mp
from concurrent.futures import ProcessPoolExecutor

CACHE = {}

def tamano(_):
    return len(CACHE)

if __name__ == "__main__":
    CACHE.update(a=1, b=2)  # se rellena después de importar el módulo
    print(mp.get_start_method())  # forkserver (Linux, 3.14+)
    with ProcessPoolExecutor(2) as pool:
        print(list(pool.map(tamano, range(2))))  # [0, 0]: los hijos no lo ven
    ctx = mp.get_context("fork")  # pedir fork explícitamente
    with ProcessPoolExecutor(2, mp_context=ctx) as pool:
        print(list(pool.map(tamano, range(2))))  # [2, 2]
```

Con `fork`, el hijo copiaba el diccionario ya relleno; con `forkserver` o `spawn`, el hijo importa el módulo de nuevo y solo ve lo que se define al importarlo. Lo robusto es pasar los datos como argumentos o cargarlos en el hijo (`ProcessPoolExecutor(initializer=...)`). Si de verdad necesitas `fork`, pídelo con `get_context("fork")` y pásalo como `mp_context`, en lugar de cambiar el método global con `set_start_method()`, que afecta a todas las bibliotecas del proceso.

## Subintérpretes: varios GIL en un solo proceso

La 3.14 añade una tercera vía entre hilos y procesos (PEP 734): **varios intérpretes dentro del mismo proceso**, cada uno con sus propios módulos, sus objetos y **su propio GIL**. Se ejecutan en paralelo como los procesos, pero arrancan más rápido y gastan menos memoria, porque no duplican el proceso entero:

```python
from concurrent.futures import InterpreterPoolExecutor
from concurrent import interpreters

def suma_cuadrados(n):
    return sum(i * i for i in range(n))

with InterpreterPoolExecutor(max_workers=4) as pool:
    resultados = list(pool.map(suma_cuadrados, [10, 100, 1000]))
print(resultados)  # => [285, 328350, 332833500]

interp = interpreters.create()  # la API de bajo nivel
print(interp.call(suma_cuadrados, 10))  # => 285
interp.close()
```

`InterpreterPoolExecutor` tiene la misma interfaz que los otros dos ejecutores, así que cambiar de uno a otro es cambiar una línea. Las condiciones: los intérpretes **no comparten objetos** (los datos viajan copiados, como entre procesos, o por las colas de `concurrent.interpreters`), y cada extensión en C que importes tiene que admitir varios intérpretes, cosa que muchas todavía no hacen. En la 3.14 y la 3.15 es una herramienta nueva: úsala para cálculo en Python puro y comprueba antes que tus dependencias funcionan dentro.

## Python sin GIL

Desde la 3.13 existe una compilación **sin GIL** (*free-threaded*, PEP 703). En la 3.13 era experimental; desde la 3.14 está soportada oficialmente (PEP 779), y la 3.15 ha añadido una ABI estable para estas versiones (`abi3t`, PEP 803) para que las bibliotecas en C puedan publicar una sola wheel compatible (capítulo 18). Los instaladores oficiales de macOS de la 3.15 ya la instalan por defecto junto a la normal. Aun así:

- **No es la versión por defecto.** Es un ejecutable aparte, con una `t` al final: `python3.14t`, `python3.15t` (con uv, `uv python install 3.14t`). Sus paquetes necesitan wheels propias (`cp314t`).
- El código de un solo hilo va **algo más lento**, porque el conteo de referencias y otras estructuras necesitan mecanismos más caros para ser seguros entre hilos. Según el *What's New* de la 3.14, entre un 5 y un 10 %, según la plataforma.
- Si importas una extensión en C que no declara ser compatible, el intérprete **vuelve a activar el GIL** y te avisa con un `RuntimeWarning`. Puedes forzarlo a seguir sin GIL con `PYTHON_GIL=0` (o `-X gil=0`), bajo tu responsabilidad.
- Las condiciones de carrera de tu código siguen ahí, y además serán más fáciles de provocar, porque ahora los hilos sí corren a la vez de verdad.

Puedes comprobar en qué modo estás:

```python
import sys

gil = sys._is_gil_enabled() if hasattr(sys, "_is_gil_enabled") else True
print(gil)  # => True
```

Para trabajo de CPU con hilos, la versión sin GIL cambia las reglas del juego. Para una API web típica (limitada por E/S), cambia poco.

## Qué usar en cada caso

| Situación | Herramienta |
|---|---|
| Muchas esperas de red o disco, código síncrono | Hilos (`ThreadPoolExecutor`) |
| Muchísimas esperas de red, código asíncrono | `asyncio` (capítulo 21) |
| Cálculo pesado en Python puro | Procesos (`ProcessPoolExecutor`), subintérpretes (`InterpreterPoolExecutor`, 3.14+) o Python sin GIL |
| Cálculo numérico | NumPy, Polars… (ya sueltan el GIL y vectorizan) |
| Tareas largas en una API web | Cola de tareas en otro proceso (Celery, RQ, Arq…) |

## Resumen

- Concurrencia es turnarse; paralelismo es ejecutar a la vez. El trabajo de E/S necesita lo primero; el de CPU, lo segundo.
- El GIL deja ejecutar bytecode a un solo hilo cada vez; existe para proteger el conteo de referencias.
- Se suelta en la E/S, periódicamente y en muchas bibliotecas en C: los hilos sirven para E/S.
- El GIL no evita condiciones de carrera en tu código, aunque no consigas reproducirlas: usa candados o, mejor, colas y nada de estado compartido.
- Los procesos dan paralelismo real a cambio de memoria y de copiar datos con `pickle`.
- Desde la 3.14, Linux crea los procesos con `forkserver`: la guarda `__main__` es obligatoria en todas partes y los hijos no heredan lo que el padre cargó después de importar.
- Los subintérpretes (3.14) dan un GIL por intérprete dentro del mismo proceso.
- La compilación sin GIL está soportada desde la 3.14, pero es opcional y necesita wheels propias.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Tu API guarda en un diccionario global los intentos de login fallidos para bloquear usuarios. En producción usas 4 workers de Uvicorn. ¿Funciona?</summary>

No del todo. Cada worker es un proceso con su propio diccionario, así que un atacante puede tener hasta 4 veces más intentos (según a qué worker llegue cada petición), y al reiniciar se pierde todo. Ese estado tiene que vivir fuera del proceso: Redis (con `INCR` y caducidad) es la solución habitual.
</details>

<details class="ej" markdown="1">
<summary>2. Tienes que descargar 500 imágenes de URLs y después redimensionarlas con Pillow. ¿Hilos, procesos o los dos?</summary>

La descarga es E/S: hilos (o `asyncio`). El redimensionado es CPU: Pillow suelta el GIL en muchas operaciones, así que los hilos ayudan algo, pero para aprovechar todos los núcleos lo seguro es un `ProcessPoolExecutor`. Una opción razonable es un pool de hilos para descargar y un pool de procesos para procesar, pasándoles la **ruta** del fichero guardado en lugar de los bytes, para no copiar datos grandes entre procesos.
</details>

<details class="ej" markdown="1">
<summary>3. ¿Por qué falla <code>pool.map(lambda x: x * 2, datos)</code> con un <code>ProcessPoolExecutor</code> y no con un <code>ThreadPoolExecutor</code>?</summary>

Para enviar la función a otro proceso hay que serializarla con `pickle`, que guarda las funciones por su nombre (módulo y nombre) para que el otro proceso la importe. Una `lambda` no tiene un nombre importable. Con hilos no hay que enviar nada: todos comparten la misma memoria. Solución: define la función con `def` a nivel de módulo.

Los ejecutores serializan siempre la función, con cualquier método de arranque. Con `multiprocessing.Process(target=lambda: ...)`, en cambio, hasta la 3.13 en Linux la `lambda` funcionaba: con `fork`, el hijo ya tenía una copia de todo y no hacía falta enviarla. Con `forkserver` (por defecto desde la 3.14) falla con `PicklingError`, igual que en Windows y macOS. Mejor así: el comportamiento ya no depende del sistema operativo.
</details>
