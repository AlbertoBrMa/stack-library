# Medir antes de optimizar

Este capítulo cierra la parte teórica del libro juntando todo lo anterior en una habilidad práctica: encontrar por qué algo es lento o gasta memoria, y arreglarlo. La regla de oro es sencilla y casi todo el mundo la incumple: **no optimices lo que no has medido**. La intuición sobre dónde está el cuello de botella falla muchísimo, también la de los programadores con experiencia (y la de las IA).

## El orden correcto

Cuando algo va lento, en este orden:

1. **Mide** dónde se va el tiempo de verdad (perfilado).
2. **Revisa el algoritmo y las estructuras de datos** de esa parte. Pasar de O(n²) a O(n) gana más que cualquier truco.
3. **Revisa la E/S**: consultas a base de datos dentro de un bucle (el famoso problema N+1), llamadas de red en serie que podrían ir en paralelo, ficheros leídos enteros.
4. Solo entonces, **micro-optimizaciones** de Python.
5. Si sigue sin bastar, **saca la parte caliente de Python**: NumPy, Polars, una extensión en Rust o C.

En una API web típica, el paso 3 resuelve la gran mayoría de los problemas: el código Python rara vez es el primer culpable; la base de datos y la red, casi siempre. Rara vez no es nunca: serializar respuestas enormes, validar listas de miles de modelos o hashear contraseñas sí aparecen en los perfiles.

## Cronometrar: `perf_counter` y `timeit`

Para medir un trozo de código, `time.perf_counter()` es el reloj correcto (el más preciso; no uses `time.time()` para esto):

```python
import time

inicio = time.perf_counter()
total = sum(i * i for i in range(100_000))
transcurrido = time.perf_counter() - inicio
print(transcurrido > 0)  # => True
```

Para comparar dos alternativas pequeñas, usa `timeit`: repite el código muchas veces y reduce el ruido.

```python
import timeit

lista = list(range(10_000))
conjunto = set(lista)

t_lista = timeit.timeit(lambda: 9_999 in lista, number=1_000)
t_set = timeit.timeit(lambda: 9_999 in conjunto, number=1_000)
print(t_lista > t_set * 10)  # => True
```

Desde la terminal es aún más cómodo: `python -m timeit -s "datos = list(range(1000))" "sum(datos)"`. Ojo: un *microbenchmark* mide un caso aislado. Que algo sea 3 veces más rápido en `timeit` no importa si ese código representa el 0,1 % del tiempo total.

## Perfilar: `cProfile`

Un **perfilador** te dice en qué funciones se va el tiempo. `cProfile`, de la biblioteca estándar, registra cada llamada a cada función:

```python
import cProfile
import pstats
import io

def lenta():
    return sum(i ** 2 for i in range(200_000))

def rapida():
    return 42

def programa():
    for _ in range(3):
        lenta()
        rapida()

perfil = cProfile.Profile()
perfil.enable()
programa()
perfil.disable()

salida = io.StringIO()
stats = pstats.Stats(perfil, stream=salida).sort_stats("cumulative")
stats.print_stats(5)
print("lenta" in salida.getvalue())  # => True
```

Desde la terminal: `python -m cProfile -s cumulative mi_script.py`. Las columnas clave:

- `ncalls`: cuántas veces se llamó la función. Un número inesperadamente alto suele ser la pista (¡una consulta a base de datos llamada 10 000 veces!).
- `tottime`: tiempo dentro de la función, sin contar las que llama.
- `cumtime`: tiempo total, incluidas las que llama. Ordena por esta para ver qué rama del programa es la cara.

En la 3.15 el perfilador cambia de casa (PEP 799): ahora vive en `profiling.tracing`, y `cProfile` se mantiene como alias (`cProfile.Profile is profiling.tracing.Profile`), así que el código anterior sigue funcionando. El módulo `profile`, la versión antigua en Python puro, está obsoleto y desaparece en la 3.17.

`cProfile` tiene un inconveniente: es un perfilador **determinista** (de *tracing*): mide **cada** llamada, lo que ralentiza el programa y distorsiona los resultados, sobre todo en código con muchas funciones pequeñas. No lo usarías en producción.

## Perfiladores por muestreo

Un perfilador **por muestreo** no intercepta las llamadas: mira muchas veces por segundo qué está ejecutando el programa (la pila de cada hilo) y hace estadística. Si una función aparece en el 40 % de las muestras, se lleva más o menos el 40 % del tiempo. Apenas lo ralentiza, así que se puede usar incluso en producción, y puede **engancharse a un proceso que ya está corriendo**: justo lo que necesitas cuando una API se pone lenta y no quieres reiniciarla.

Python 3.15 trae uno en la biblioteca estándar, `profiling.sampling` (llamado Tachyon), que puede muestrear a frecuencias muy altas con un coste mínimo:

```bash
python -m profiling.sampling run --flamegraph app.py                 # lanza y perfila
python -m profiling.sampling attach --mode cpu --flamegraph 12345    # proceso ya en marcha
python -m profiling.sampling attach --live 12345                     # vista tipo "top"
python -m profiling.sampling dump 12345                              # pila actual de cada hilo
```

Antes de la 3.15, la herramienta habitual es `py-spy` (`py-spy record -o perfil.svg --pid 12345`), que hace lo mismo desde fuera.

¿Cómo lee un proceso la pila de otro sin que este colabore? Leyendo su memoria con los permisos de depuración del sistema operativo (en Linux, `ptrace`; de ahí que pueda hacer falta `sudo`, o la capacidad `SYS_PTRACE` en Docker). CPython publica dónde están sus estructuras internas para que las herramientas no tengan que adivinarlo, y la 3.14 dio un paso más con la PEP 768: `sys.remote_exec(pid, script)`, que pide a otro proceso de Python que ejecute un script en el siguiente punto seguro, y `python -m pdb -p PID`, que abre el depurador en un proceso en marcha. Sobre esa misma base funcionan `python -m asyncio ps` (capítulo 21) y el `attach` del perfilador. Se puede desactivar con `PYTHON_DISABLE_REMOTE_DEBUG` o `-X disable-remote-debug`.

Para visualizar perfiles, los **flame graphs** (gráficos de llama) son la forma más clara: cada barra es una función, su anchura es el tiempo, y las que llama van encima. La barra ancha es tu problema. `profiling.sampling` los genera con `--flamegraph`; también exporta para el Firefox Profiler (`--gecko`) o como mapa de calor por línea (`--heatmap`).

## Tiempo de reloj y tiempo de CPU

Hay dos preguntas distintas: "¿por qué tarda este endpoint?" y "¿qué está quemando la CPU?". La primera se mide en **tiempo de reloj** (*wall time*), que incluye las esperas; la segunda, en **tiempo de CPU**, que solo cuenta cuando el proceso está calculando:

```python
import time

def espera_bd():
    time.sleep(0.1)  # simula esperar a la base de datos

reloj, cpu = time.perf_counter(), time.process_time()
espera_bd()
reloj, cpu = time.perf_counter() - reloj, time.process_time() - cpu
print(reloj >= 0.1)  # => True
print(cpu < 0.05)  # => True
```

Una décima de segundo de reloj, casi nada de CPU. En una API, ambas importan: si el endpoint tarda pero apenas gasta CPU, el problema son las esperas (consultas, red); si gasta mucha CPU, es cálculo, y además está quitándole el bucle de eventos a las demás peticiones. Por eso `profiling.sampling` tiene `--mode wall` (por defecto), `--mode cpu` y también `--mode gil`, que muestra quién tiene el GIL (capítulo 20).

### Perfilar código asíncrono

Con asyncio, un perfilador "normal" confunde. Mientras una corrutina espera, su marco no está en la pila: ves `select()` y el bucle de eventos, no tu endpoint. Y `cProfile` suma las esperas al tiempo de las corrutinas, porque mide reloj entre la entrada y la salida. Dos remedios:

- Para saber **qué bloquea el bucle**, perfila en modo CPU: lo que aparezca es cálculo o llamadas bloqueantes ejecutándose en el hilo del bucle, justo lo que no debería estar ahí. El modo de depuración de asyncio (capítulo 21) te da además el nombre de la tarea culpable.
- Para saber **en qué espera cada petición**, `profiling.sampling run --async-aware` reconstruye las pilas por tarea (la cadena de `await` que viste con `python -m asyncio pstree`), no por hilo. Aun así, para "esta petición tardó 2 s, ¿en qué?", lo habitual en producción son las trazas (OpenTelemetry), que miden cada consulta y cada llamada externa.

## Medir memoria

Recapitulando lo que viste en los capítulos 6 y 7:

- `sys.getsizeof(obj)`: el tamaño de un objeto, sin su contenido.
- `tracemalloc`: qué líneas reservan memoria; compara *snapshots* para encontrar fugas.
- `gc.get_referrers(obj)`: quién mantiene vivo un objeto.

Y para la memoria total del proceso desde dentro, el módulo `resource` (en Linux y macOS):

```python
import resource

pico_kb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
print(pico_kb > 0)  # => True
```

(En Linux, `ru_maxrss` viene en KB; en macOS, en bytes.)

Para una fuga (la memoria de un worker crece petición tras petición), compara dos fotos de `tracemalloc`: la diferencia te dice qué línea ha reservado lo que no se libera.

```python
import tracemalloc

cache = []

def endpoint_con_fuga():
    cache.append("x" * 10_000)  # nadie vacía esta lista

tracemalloc.start()
antes = tracemalloc.take_snapshot()
for _ in range(100):
    endpoint_con_fuga()
despues = tracemalloc.take_snapshot()
tracemalloc.stop()

mayor = despues.compare_to(antes, "lineno")[0]
print(mayor.size_diff > 900_000)  # => True
print("cache.append" in mayor.traceback.format()[-1])  # => True
```

La línea que más ha crecido es el `append` sobre una lista global: el patrón clásico de una caché sin límite. En producción, cuando no puedes tocar el código, herramientas externas como `memray` hacen lo mismo con menos esfuerzo.

## Optimizaciones que sí merecen la pena

Por orden de impacto habitual:

**1. La estructura de datos correcta** (capítulo 8). `set` o `dict` para búsquedas; `deque` para colas; `heapq` para prioridades.

**2. No repetir trabajo.** Saca del bucle lo que no cambia en cada vuelta y memoriza resultados caros con `functools.cache`.

```python
import re

textos = ["pedido-123", "factura-9", "pedido-77"] * 1000

# Bien: compilar el patrón una vez, fuera del bucle
patron = re.compile(r"pedido-(\d+)")
ids = [m.group(1) for t in textos if (m := patron.match(t))]
print(len(ids))  # => 2000
```

(El módulo `re` ya guarda en caché los patrones recientes, pero compilar fuera deja claro que es trabajo que se hace una sola vez.)

**3. Usar lo que viene hecho en C.** Las funciones integradas (`sum`, `min`, `sorted`, `str.join`, `any`) y la biblioteca estándar están escritas en C y se ejecutan sin pasar por el bucle de bytecode en cada elemento.

```python
import timeit

datos = list(range(10_000))

def a_mano():
    total = 0
    for x in datos:
        total += x
    return total

t_mano = timeit.timeit(a_mano, number=200)
t_sum = timeit.timeit(lambda: sum(datos), number=200)
print(t_mano > t_sum)  # => True
```

**4. Comprensiones en lugar de bucles con `append`**: son más rápidas y más claras.

**5. Evitar la E/S en bucles.** Una consulta por elemento es el error de rendimiento número uno en backends. Trae todos los datos con una consulta (`WHERE id IN (...)`, `selectinload` en SQLAlchemy) y crúzalos en memoria con un diccionario.

```python
pedidos = [{"id": 1, "cliente_id": 10}, {"id": 2, "cliente_id": 20}, {"id": 3, "cliente_id": 10}]
clientes = [{"id": 10, "nombre": "Ana"}, {"id": 20, "nombre": "Luis"}]

# una "consulta" de clientes, indexada por id: O(1) por búsqueda
por_id = {c["id"]: c for c in clientes}
nombres = [por_id[p["cliente_id"]]["nombre"] for p in pedidos]
print(nombres)  # => ['Ana', 'Luis', 'Ana']
```

**6. Micro-optimizaciones** (variables locales en bucles muy calientes, evitar atributos repetidos con `.`…). Ganan poco, y el intérprete especializado de las versiones modernas (capítulo 1) ya hace buena parte de este trabajo por ti. Solo si el perfilador señala ese bucle concreto.

## Cuando Python no basta

Si después de todo, el cuello de botella es cálculo puro en Python, la solución no es exprimir Python, sino **no ejecutarlo en Python**:

- **NumPy** y **Polars**: operaciones vectorizadas sobre arrays y tablas, escritas en C y Rust, que además pueden usar varios núcleos.
- **Procesos** o Python **sin GIL** para repartir el trabajo entre núcleos (capítulo 20).
- **Cython**, o extensiones en **Rust** con **PyO3**, para escribir la parte crítica en un lenguaje compilado. Muchas bibliotecas modernas (Pydantic v2, Polars, `ruff`, `uv`) están hechas así.

Con esto termina la parte teórica. Solo queda ponerlo todo junto en el proyecto final (capítulo 23).

## Resumen

- Mide antes de optimizar: la intuición falla.
- Orden: perfilar → algoritmo y estructuras → E/S → micro-optimizaciones → salir de Python.
- `perf_counter` y `timeit` para cronometrar; `cProfile` (`profiling.tracing` en la 3.15) mide cada llamada, y un perfilador por muestreo (`profiling.sampling` en la 3.15, `py-spy` antes) apenas molesta y se engancha a procesos en marcha.
- Distingue tiempo de reloj (incluye esperas) y tiempo de CPU (cálculo); en código asíncrono, el modo CPU encuentra lo que bloquea el bucle.
- La 3.14 abrió una puerta oficial para inspeccionar procesos en marcha (PEP 768): `sys.remote_exec`, `pdb -p`, `asyncio ps` y el `attach` del perfilador.
- En backends, el culpable más habitual es la E/S en bucles (el problema N+1).
- Para cálculo intensivo, usa bibliotecas en C o Rust en lugar de exprimir Python.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un endpoint que lista 100 pedidos con su cliente tarda 2 segundos. El perfilador muestra que <code>execute</code> de la base de datos se llama 101 veces. ¿Qué pasa?</summary>

Es el problema N+1: una consulta para los pedidos y una más por cada pedido para traer su cliente. La solución es traer los clientes en una sola consulta (`WHERE id IN (...)` o un `JOIN`; en SQLAlchemy, `selectinload` o `joinedload`) y cruzarlos en memoria con un diccionario.
</details>

<details class="ej" markdown="1">
<summary>2. Mide con <code>timeit</code> la diferencia entre construir una cadena con <code>+=</code> y con <code>"".join()</code> para 10 000 trozos. ¿Es tan grande como esperabas?</summary>

```python
import timeit

trozos = [str(i) for i in range(10_000)]

def con_mas():
    s = ""
    for t in trozos:
        s += t
    return s

def con_join():
    return "".join(trozos)

print(con_mas() == con_join())  # => True
t1 = timeit.timeit(con_mas, number=50)
t2 = timeit.timeit(con_join, number=50)
print(t1 > t2)  # => True
```

Probablemente la diferencia sea menor de lo que esperabas, porque CPython tiene una optimización para `+=` sobre cadenas cuando nadie más las referencia. Pero esa optimización no está garantizada (no existe en otros intérpretes y se pierde fácilmente), y `join` es siempre la opción predecible. Medir te enseña cosas que la teoría no.
</details>

<details class="ej" markdown="1">
<summary>3. Elige un endpoint real de tu trabajo y perfílalo. ¿Dónde se va el tiempo?</summary>

No hay solución única. Con la 3.15, arranca la aplicación como siempre, busca su PID y engánchate con `python -m profiling.sampling attach --flamegraph <PID>` mientras le lanzas unas cuantas peticiones (con `--mode cpu` si sospechas que algo bloquea el bucle). Con versiones anteriores, `py-spy record -o perfil.svg -- uvicorn app:app` hace lo mismo. Abre el flame graph y busca la barra ancha. Si casi todo el tiempo de reloj se va en esperas y apenas hay CPU, la respuesta no está en tu código Python, sino en las consultas: mira cuántas haces (ejercicio 1). Si no tienes claro cómo interpretarlo, pregunta usando el botón de esta sección y describe lo que ves.
</details>
