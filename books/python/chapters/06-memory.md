# Cómo pide y guarda memoria Python

Este es uno de los capítulos centrales del libro: qué pasa en memoria cuando creas objetos. Vamos de fuera hacia dentro: primero la memoria de un proceso en general, después cómo la organiza CPython y, por último, cómo medirla tú mismo.

## La memoria de un proceso: pila y montón

Cuando el sistema operativo arranca un programa, le da un espacio de memoria dividido, a grandes rasgos, en:

- **El código** del programa (en nuestro caso, el ejecutable de CPython).
- **La pila** (*stack*): memoria rápida y ordenada que crece y decrece con las llamadas a funciones. Cada llamada reserva un trozo para sus variables locales, y se libera al volver. Es pequeña (unos pocos MB).
- **El montón** (*heap*): memoria grande para datos que viven lo que haga falta. Se pide y se devuelve explícitamente (en C, con `malloc` y `free`).

En C o en Rust decides tú qué va en la pila y qué en el montón. **En Python, todos los objetos viven en el montón.** Siempre. Un `int`, una lista, una función: todos. Lo que tienes en la "pila" de CPython son, sobre todo, referencias a esos objetos.

!!! nota "Dos pilas distintas"
    No confundas la pila del sistema (la de C, donde CPython ejecuta sus propias funciones) con la pila de valores del bytecode que viste en el capítulo 1. Desde la 3.11, las llamadas entre funciones Python ya no usan la pila de C de forma recursiva, lo que las hace más baratas.

## Los marcos de ejecución

Cada vez que llamas a una función, CPython crea un **marco** (*frame*) con todo lo que la función necesita para ejecutarse:

- el objeto código que está ejecutando,
- sus variables locales (el array al que accede `LOAD_FAST`),
- la pila de valores del bytecode,
- la instrucción por la que va,
- un enlace al marco de quien la llamó.

Esa cadena de marcos es lo que ves en un *traceback*: cada línea es un marco. Puedes inspeccionarla:

```python
import sys

def nivel_2():
    marco = sys._getframe()
    nombres = []
    while marco:
        nombres.append(marco.f_code.co_name)
        marco = marco.f_back
    return nombres

def nivel_1():
    return nivel_2()

pila = nivel_1()
print(pila[:3])  # => ['nivel_2', 'nivel_1', '<module>']
```

Cuando la función termina, su marco se descarta y sus variables locales sueltan sus referencias. Si nadie más apuntaba a esos objetos, se liberan (capítulo 7). Así es como "desaparecen" las variables locales.

¿Y dónde vive ese marco? Hasta la 3.10, cada llamada creaba un objeto `frame` de Python en el montón. Desde la 3.11, CPython usa una estructura de C más ligera (`_PyInterpreterFrame`) que se coloca en una **pila de datos** propia de cada hilo: trozos grandes de memoria reservados de antemano, donde los marcos se apilan y desapilan sin pasar por ningún asignador. El objeto `frame` que ves desde Python solo se crea **cuando alguien lo pide**: `sys._getframe()`, un *traceback*, un depurador. Es una de las razones por las que las llamadas a funciones son bastante más baratas desde la 3.11. Una consecuencia práctica: guardar marcos o *tracebacks* (por ejemplo, en un log en memoria) obliga a materializarlos y mantiene vivas todas sus variables locales.

Hay un límite de profundidad para evitar llenar la memoria con marcos: `sys.getrecursionlimit()`, por defecto 1000. Si lo superas, `RecursionError`.

## Tres capas de reserva

Pedir memoria al sistema operativo es caro, y Python crea y destruye objetos pequeños **constantemente** (cada suma de enteros grandes crea un objeto nuevo). Si cada objeto hiciera un `malloc` y un `free`, sería lentísimo. Por eso CPython organiza la memoria en capas:

1. **Sistema operativo.** Da grandes trozos de memoria al proceso.
2. **Asignador general** (`malloc` de la biblioteca de C). Lo usa CPython para objetos grandes.
3. **pymalloc**, el asignador propio de CPython, optimizado para objetos **pequeños, de 512 bytes o menos**, que son la inmensa mayoría.

Encima de esto, algunos tipos tienen sus propios trucos: listas de objetos libres (*free lists*) que guardan, por ejemplo, floats o tuplas recién liberados para reutilizarlos sin pasar por ningún asignador.

## pymalloc: arenas, pools y bloques

pymalloc organiza la memoria en tres niveles, como un almacén:

- **Arena**: un trozo grande pedido al sistema (en versiones actuales de 64 bits, 1 MiB). Es la única unidad que se pide y se devuelve al sistema operativo.
- **Pool**: una arena se divide en pools (16 KiB en versiones actuales). **Cada pool solo contiene bloques de un único tamaño.**
- **Bloque**: el hueco donde va un objeto. Los tamaños van en saltos de 16 bytes: 16, 32, 48… hasta 512.

Cuando creas un objeto de 40 bytes, pymalloc redondea a la clase de 48, busca un pool de bloques de 48 con hueco libre y te da uno. Al liberarlo, el bloque vuelve a la lista de huecos libres de su pool. No hay llamada al sistema operativo en ninguno de los dos pasos: por eso es rápido.

Puedes ver el estado de pymalloc (la salida es larga):

```py
import sys
sys._debugmallocstats()
```

Y puedes desactivarlo para depurar con herramientas como Valgrind, usando la variable de entorno `PYTHONMALLOC=malloc`.

!!! nota "Free-threaded"
    En la compilación sin GIL, CPython usa otro asignador, **mimalloc**, en lugar de pymalloc, porque necesita que varios hilos puedan reservar memoria a la vez de forma segura. Según las notas de la 3.15, mimalloc pasa a usarse también para las reservas "en bruto" (`PyMem_RawMalloc`), pensando sobre todo en esa compilación.

## Por qué tu proceso no "devuelve" la memoria

Esto sorprende a mucha gente con servicios en producción: creas una lista enorme, la borras, y el proceso sigue ocupando lo mismo según `top` o el panel de Docker.

```py
datos = [str(i) for i in range(5_000_000)]  # el proceso sube
del datos                                    # el proceso... apenas baja
```

Los objetos sí se liberaron, pero sus bloques vuelven a pymalloc, no al sistema operativo. **Una arena solo se devuelve al sistema cuando todos sus bloques están libres.** Si en cada arena queda aunque sea un objeto vivo (algo muy fácil cuando se mezclan objetos que viven poco con otros que viven mucho), la arena entera se queda. Es la **fragmentación**.

No es una fuga de memoria: esa memoria se reutilizará para los siguientes objetos. Pero sí explica por qué un worker que procesa una vez un archivo enorme se queda "gordo". Soluciones habituales en producción:

- Procesar en trozos (*streaming*, generadores: capítulo 14) en lugar de cargarlo todo.
- Hacer el trabajo pesado en un proceso hijo que muere al terminar.
- Reiniciar workers periódicamente (`max_requests` en Gunicorn, por ejemplo).

## Cuánto ocupa un objeto

`sys.getsizeof(obj)` devuelve el tamaño del objeto en sí, **sin contar los objetos a los que apunta**:

```python
import sys

vacia = []
llena = [list(range(1000))]
print(sys.getsizeof(vacia) == sys.getsizeof([[]]) - 8)  # => True
print(sys.getsizeof(llena) == sys.getsizeof([[]]))  # => True
```

Una lista con una lista enorme dentro "ocupa" lo mismo que una con una lista vacía: un puntero. Para medir el total hay que recorrer el contenido:

```python
import sys

def tamaño_total(obj, vistos=None):
    """Suma aproximada de obj y todo lo que contiene."""
    if vistos is None:
        vistos = set()
    if id(obj) in vistos:
        return 0
    vistos.add(id(obj))
    total = sys.getsizeof(obj)
    if isinstance(obj, dict):
        total += sum(tamaño_total(k, vistos) + tamaño_total(v, vistos) for k, v in obj.items())
    elif isinstance(obj, (list, tuple, set, frozenset)):
        total += sum(tamaño_total(x, vistos) for x in obj)
    return total

usuario = {"nombre": "Ana", "roles": ["admin", "editor"]}
print(tamaño_total(usuario) > sys.getsizeof(usuario))  # => True
```

El conjunto `vistos` evita contar dos veces un objeto compartido y entrar en bucles infinitos con ciclos.

Algunas cifras orientativas en CPython 3.14 y 3.15 de 64 bits:

```python
import sys

print(sys.getsizeof(0))  # => 28
print(sys.getsizeof(""))  # => 41
print(sys.getsizeof([]))  # => 56
print(sys.getsizeof({}))  # => 64
```

En los contenedores (tuplas, listas, diccionarios), `getsizeof` incluye también una pequeña cabecera extra que usa el recolector de ciclos (capítulo 7), y estas cifras cambian un poco entre versiones. No hace falta memorizarlas. La idea útil es el orden de magnitud: **cada objeto de Python cuesta decenas de bytes como mínimo**. Diez millones de objetos pequeños son, fácilmente, cientos de MB.

## Medir de verdad: `tracemalloc`

Para saber qué parte de tu código está reservando memoria, usa `tracemalloc`, de la biblioteca estándar. Registra cada reserva junto con la línea que la hizo:

```python
import tracemalloc

tracemalloc.start()

def carga():
    return [{"id": i, "nombre": f"usuario{i}"} for i in range(10_000)]

datos = carga()
actual, pico = tracemalloc.get_traced_memory()
print(actual > 1_000_000)  # => True

top = tracemalloc.take_snapshot().statistics("lineno")[0]
print(top.traceback[0].lineno > 0)  # => True
tracemalloc.stop()
```

En un caso real harías `for s in snapshot.statistics("lineno")[:10]: print(s)` para ver las diez líneas que más memoria reservan. También puedes tomar dos *snapshots* (antes y después de una petición) y compararlas con `snapshot2.compare_to(snapshot1, "lineno")` para cazar fugas.

## La memoria en producción: lo que ve Docker y lo que ve Python

Cuando un servicio "usa 2 GB", ese número casi siempre es el **RSS** (*resident set size*): las páginas de memoria del proceso que están en RAM. Es lo que enseñan `top`, `docker stats` o Kubernetes, y lo que provoca que el contenedor muera por falta de memoria. Pero el RSS incluye mucho más que tus objetos:

- El propio intérprete, las librerías cargadas y el bytecode de los módulos importados.
- Las arenas de pymalloc, con sus huecos libres.
- El montón de `malloc` de la biblioteca de C (glibc en casi todas las imágenes de Linux), donde van los objetos grandes, y sus propios huecos.
- La memoria que reservan por su cuenta las extensiones en C (drivers de bases de datos, NumPy, librerías de compresión…).

`tracemalloc` solo ve lo que pasa por los asignadores de Python. Si `tracemalloc` dice 200 MB y el RSS dice 2 GB, la diferencia está en la fragmentación o en código C. Para ver el RSS desde dentro, en Linux:

```python
import resource

pico_kb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss  # en Linux, en KiB
print(pico_kb > 0)  # => True
```

(`ru_maxrss` es el **pico**, no el valor actual; para el actual, lee la línea `VmRSS` de `/proc/self/status`.)

### Tres causas típicas y sus remedios

**1. Las arenas de glibc con muchos hilos.** Para que los hilos no se peleen por el mismo montón, glibc da a cada hilo que lo necesita su propia arena de `malloc`, hasta 8 por núcleo en sistemas de 64 bits. Cada arena fragmenta por su cuenta y retiene sus huecos. En un servicio con muchos hilos (los endpoints síncronos de FastAPI se ejecutan en un *pool* de hilos, por defecto de hasta 40), la memoria puede crecer mucho más que con un solo hilo. El remedio habitual es limitar las arenas con la variable de entorno `MALLOC_ARENA_MAX=2` en el contenedor, a cambio de algo más de contención.

**2. Huecos que glibc no devuelve.** glibc solo devuelve al sistema la memoria del final de su montón. Las reservas muy grandes van aparte, con `mmap`, y esas sí se devuelven al liberarlas (por encima de un umbral que glibc ajusta solo, entre 128 KiB y 32 MiB en 64 bits). Para lo demás puedes pedirle que recorte con `malloc_trim`:

```py
import ctypes
ctypes.CDLL("libc.so.6").malloc_trim(0)  # solo glibc; devuelve 1 si liberó algo
```

Algunos equipos cambian directamente de asignador (jemalloc o mimalloc cargados con `LD_PRELOAD`), que fragmentan menos en ciertos patrones. Es una decisión para tomar midiendo, no por defecto.

**3. Memoria fuera de Python.** Si el crecimiento está en una extensión en C, `tracemalloc` no lo verá. Para eso existe **memray** (de Bloomberg, se instala con `pip`): registra también las reservas de código nativo y genera gráficas de llamas con la línea de Python que las provocó (`memray run app.py` y después `memray flamegraph`).

La regla para investigar es siempre la misma: primero confirma **qué** crece (RSS frente a `tracemalloc`), después **si se estabiliza** (fragmentación) o **crece sin parar** (fuga, capítulo 7), y solo entonces cambia algo.

## `__slots__`: objetos más ligeros

En Python, una instancia normal guarda sus atributos en un diccionario, `__dict__`. Es flexible (puedes añadir atributos cuando quieras), pero un diccionario por objeto cuesta memoria. Por eso CPython hace trampa desde hace varias versiones: si la instancia solo tiene los atributos "de siempre" de su clase, los guarda **en línea** (*inline values*, 3.11–3.13), en un pequeño array pegado al objeto, con las claves compartidas por todas las instancias de la clase (capítulo 8). El diccionario `__dict__` **solo se crea si alguien lo pide**: `obj.__dict__`, `vars(obj)`, o ciertas operaciones que lo necesitan.

Con `__slots__` vas más allá: declaras los atributos de antemano y Python los guarda en posiciones fijas del objeto, sin diccionario posible. Mídelo con `tracemalloc`, que cuenta todo lo que se reserva, y no con `getsizeof`, que no ve las partes que cuelgan del objeto:

```python
import tracemalloc

class PuntoNormal:
    def __init__(self, x, y):
        self.x = x
        self.y = y

class PuntoSlots:
    __slots__ = ("x", "y")
    def __init__(self, x, y):
        self.x = x
        self.y = y

def bytes_por_objeto(crear):
    tracemalloc.start()
    objetos = crear()
    actual, _ = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return actual / len(objetos)

normal = bytes_por_objeto(lambda: [PuntoNormal(1, 2) for _ in range(100_000)])
slots = bytes_por_objeto(lambda: [PuntoSlots(1, 2) for _ in range(100_000)])
con_dict = bytes_por_objeto(lambda: [p for p in (PuntoNormal(1, 2) for _ in range(100_000)) if p.__dict__])
print(slots < normal < con_dict)  # => True
print(hasattr(PuntoSlots(1, 2), "__dict__"))  # => False
```

En mis pruebas con 3.14 y 3.15, cada `PuntoNormal` cuesta unos 96 bytes (contando su puntero en la lista), cada `PuntoSlots` unos 56, y un `PuntoNormal` al que se le ha pedido el `__dict__` pasa a unos 160: tocar `__dict__` (o `vars()`) en millones de objetos, por ejemplo para serializarlos, materializa un diccionario en cada uno.

`__slots__` merece la pena cuando creas **muchísimas** instancias (millones de puntos, filas, nodos), aunque la diferencia es menor que antes de las *inline values*. La contrapartida: no puedes añadir atributos nuevos. Las dataclasses lo hacen fácil con `@dataclass(slots=True)`. Volveremos a esto en el capítulo 12.

## Resumen

- Todos los objetos de Python viven en el montón; en los marcos de ejecución hay referencias a ellos.
- CPython usa pymalloc para objetos de hasta 512 bytes: arenas → pools de un solo tamaño → bloques.
- La memoria liberada vuelve a pymalloc, no al sistema operativo, salvo que una arena quede vacía del todo.
- `sys.getsizeof` no cuenta el contenido; `tracemalloc` te dice qué línea reserva memoria.
- Desde la 3.11, los marcos viven en una pila de datos por hilo y el objeto `frame` solo se crea si alguien lo pide.
- Las instancias guardan sus atributos en línea y solo crean `__dict__` si se lo pides; `__slots__` ahorra todavía más cuando hay muchas instancias.
- El RSS que ve Docker incluye fragmentación de pymalloc y de glibc y memoria de extensiones en C, que `tracemalloc` no ve. `MALLOC_ARENA_MAX`, `malloc_trim` y memray son las herramientas para eso.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un endpoint lee un CSV de 2 GB entero con <code>f.read()</code>, lo procesa y responde. Tras la petición, el contenedor sigue usando 3 GB. ¿Hay una fuga?</summary>

Probablemente no. La cadena de 2 GB, curiosamente, no es la culpable: una reserva tan grande va por `mmap` y glibc la devuelve al sistema en cuanto se libera. Lo que se queda son los millones de objetos pequeños que creó el procesado (líneas, campos, diccionarios por fila): se liberaron, pero sus arenas de pymalloc y los huecos del montón de glibc quedaron fragmentados y retenidos por el proceso. Para confirmarlo, repite la petición: si la memoria no sigue subiendo, no es una fuga. La solución es no cargarlo entero: lee línea a línea (`for linea in f:`) o con el módulo `csv`, que procesa de forma incremental.
</details>

<details class="ej" markdown="1">
<summary>2. ¿Por qué <code>sys.getsizeof(lista)</code> no cambia si cambias los elementos por otros mucho más grandes?</summary>

Porque la lista solo guarda punteros, y un puntero ocupa 8 bytes apunte a lo que apunte. `getsizeof` mide la estructura de la lista (cabecera más array de punteros), no los objetos referenciados.
</details>

<details class="ej" markdown="1">
<summary>3. Usa <code>tracemalloc</code> para comparar cuánta memoria reservan 100 000 instancias de <code>PuntoNormal</code> frente a <code>PuntoSlots</code>.</summary>

```python
import tracemalloc

class PuntoNormal:
    def __init__(self, x, y):
        self.x, self.y = x, y

class PuntoSlots:
    __slots__ = ("x", "y")
    def __init__(self, x, y):
        self.x, self.y = x, y

def mide(cls):
    tracemalloc.start()
    objetos = [cls(i, i) for i in range(100_000)]
    actual, _ = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return actual

print(mide(PuntoSlots) < mide(PuntoNormal))  # => True
```

La diferencia exacta depende de la versión, porque CPython ha optimizado mucho los `__dict__` de las instancias en las últimas versiones.
</details>

<details class="ej" markdown="1">
<summary>4. Un servicio FastAPI con endpoints síncronos (<code>def</code>, no <code>async def</code>) sube a 1,5 GB de RSS bajo carga, pero <code>tracemalloc</code> solo cuenta 300 MB y la cifra se estabiliza. Con un solo hilo de prueba, se queda en 500 MB. ¿Qué sospechas y qué pruebas?</summary>

Que no es una fuga (se estabiliza) y que la diferencia no está en tus objetos de Python (`tracemalloc` no la ve). La pista de los hilos apunta a las arenas de glibc: los endpoints síncronos se ejecutan en un *pool* de hilos, y cada hilo puede acabar con su propia arena de `malloc`, cada una con sus huecos. Pruebas, de una en una y midiendo el RSS bajo la misma carga:

1. Arrancar con `MALLOC_ARENA_MAX=2`.
2. Si sigue alto, llamar a `malloc_trim(0)` tras las peticiones pesadas, o probar jemalloc con `LD_PRELOAD`.
3. Si hay extensiones en C implicadas (drivers, procesamiento de imágenes), mirar con memray dónde se reserva la memoria nativa.

Y, por supuesto, reducir el pico de origen: procesar por trozos en lugar de cargarlo todo.
</details>
