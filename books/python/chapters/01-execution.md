# De tu archivo .py a algo que se ejecuta

Escribes `python app.py`, pulsas Enter y "funciona". Este capítulo abre esa caja negra. No hace falta memorizar nada: la idea es que cuando más adelante hablemos de objetos, memoria o el GIL, tengas una imagen clara de **quién** está haciendo el trabajo.

## Python es un lenguaje; CPython es un programa

"Python" es una especificación: unas reglas sobre qué significa cada línea de código. Lo que tú instalas es un **intérprete** que cumple esas reglas. El más usado, con diferencia, es **CPython**: un programa escrito en C que lee tu código y lo ejecuta. Cuando descargas Python de python.org, instalas CPython.

Hay otros intérpretes (PyPy, con compilador JIT; MicroPython, para microcontroladores…), y cada uno puede hacer las cosas por dentro de forma distinta. **Todo lo que este libro cuenta sobre memoria y rendimiento es de CPython**, porque es lo que usarás en el 99 % de los casos. Cuando algo sea un detalle de implementación y no una garantía del lenguaje, lo diré.

Puedes comprobar qué intérprete y versión estás usando:

```python
import sys
import platform

print(platform.python_implementation())  # => CPython
print(sys.version_info.major)  # => 3
```

!!! nota "Versiones"
    Los ejemplos están probados con CPython 3.14 y 3.15 (la versión estable más reciente, publicada en octubre de 2026). Cuando algo cambie entre versiones, lo indicaré.

## Las tres fases: leer, compilar, ejecutar

Mucha gente dice que Python "es interpretado, no compilado". Es una verdad a medias. CPython hace esto con tu código:

1. **Análisis léxico y sintáctico.** Lee el texto y lo convierte en un **árbol de sintaxis abstracta** (AST): una estructura que representa el programa ("aquí hay una asignación, a la izquierda un nombre, a la derecha una suma…"). Si hay un `SyntaxError`, salta aquí, antes de ejecutar nada.
2. **Compilación a bytecode.** El AST se traduce a **bytecode**: instrucciones sencillas para una máquina virtual, no para tu procesador.
3. **Ejecución.** Un bucle en C (el *evaluador*, en `Python/ceval.c`) va leyendo esas instrucciones una a una y ejecutándolas. Desde la 3.12, el código de cada instrucción se escribe en `Python/bytecodes.c`, y de ahí se generan automáticamente el intérprete y, como verás al final del capítulo, otras variantes.

Así que sí hay compilación, solo que no a código máquina sino a un lenguaje intermedio. Es el mismo esquema que Java, aunque la máquina virtual de Python es mucho más sencilla.

Puedes ver el árbol con el módulo `ast`:

```python
import ast

arbol = ast.parse("total = precio * 2")
print(ast.dump(arbol.body[0].value.op))  # => Mult()
print(type(arbol.body[0]).__name__)  # => Assign
```

## Ver el bytecode con `dis`

El módulo `dis` ("desensamblar") te enseña el bytecode de cualquier función. Es la herramienta más reveladora de este libro: cuando dudes de qué hace Python de verdad, mira el bytecode.

```python
import dis

def doble(x):
    return x * 2

dis.dis(doble)
```

La salida, en 3.14 y 3.15, es esta (en otras versiones cambian algunos nombres de instrucciones, pero la idea es la misma):

```text
  RESUME                   0
  LOAD_FAST_BORROW         0 (x)
  LOAD_SMALL_INT           2
  BINARY_OP                5 (*)
  RETURN_VALUE
```

Léelo así: "carga la variable local `x` en la pila", "carga el entero pequeño 2", "haz la operación binaria `*` con los dos de arriba de la pila", "devuelve lo que quede arriba". La máquina virtual de CPython es una **máquina de pila**: casi todas las instrucciones cogen valores de una pila y dejan el resultado en ella.

Dos nombres merecen explicación. `LOAD_SMALL_INT` (3.14+) mete en la pila un entero pequeño sin pasar por la tabla de constantes. Y el `_BORROW` de `LOAD_FAST_BORROW` (3.14+) significa que la referencia se **toma prestada**: el compilador ha demostrado que la variable local sigue viva mientras el valor esté en la pila, así que se ahorra subir y bajar el contador de referencias del objeto (capítulo 7). En la 3.13 verías `LOAD_FAST` y `LOAD_CONST`: el bytecode cambia de una versión a otra.

Fíjate también en el `FAST`. Las variables locales de una función se guardan en un array y se accede a ellas por posición. Las globales viven en el diccionario del módulo y se leen con `LOAD_GLOBAL`:

```python
import dis

contador = 0

def usa_global():
    return contador + 1

nombres = [i.opname for i in dis.get_instructions(usa_global)]
print("LOAD_GLOBAL" in nombres)  # => True
```

De ahí viene un truco clásico: copiar una global a una variable local antes de un bucle muy caliente. Hasta la 3.10 se notaba; hoy, mucho menos, porque `LOAD_GLOBAL` se especializa (lo verás dos secciones más abajo) y deja de buscar en el diccionario en cada ejecución. En mis pruebas con 3.14 y 3.15, un bucle de un millón de sumas con una global va solo un 3–7 % más lento que con una local. Si una IA te propone ese "truco" como optimización, pide una medición antes de aceptarlo (capítulo 22).

## El objeto código y los .pyc

El resultado de compilar una función no desaparece: se guarda en un **objeto código** (`types.CodeType`) que cuelga de la función en `__code__`. Ahí están el bytecode, los nombres de las variables, las constantes…

```python
def saluda(nombre):
    mensaje = "Hola, " + nombre
    return mensaje

codigo = saluda.__code__
print(codigo.co_varnames)  # => ('nombre', 'mensaje')
print(codigo.co_argcount)  # => 1
print("Hola, " in codigo.co_consts)  # => True
print(type(codigo.co_code))  # => <class 'bytes'>
```

Compilar cuesta tiempo, así que cuando **importas** un módulo, CPython guarda el bytecode en disco, en la carpeta `__pycache__`, con nombres como `utils.cpython-315.pyc`. La próxima vez, si el `.py` no ha cambiado, se salta la compilación. Para saber si ha cambiado, la cabecera del `.pyc` guarda por defecto la fecha de modificación y el tamaño del `.py` (también existen `.pyc` basados en un hash del contenido, PEP 552, útiles para builds reproducibles). Por eso:

- Ver `__pycache__` en tu proyecto es normal; no lo subas a git (va al `.gitignore`).
- El script que ejecutas directamente (`python app.py`) **no** genera `.pyc`; solo los módulos importados.
- Un `.pyc` no hace tu código más rápido al ejecutarse; solo ahorra la compilación al arrancar.
- El `.pyc` depende de la versión (`cpython-315`), porque el bytecode cambia entre versiones. **El bytecode no es una interfaz estable**: no escribas código que dependa de él.

## El intérprete que se especializa

Desde Python 3.11, CPython tiene un **intérprete adaptativo especializado** (PEP 659). Mientras ejecuta, observa los tipos reales que pasan por cada instrucción y, si son siempre los mismos, reemplaza la instrucción genérica por una especializada.

Por ejemplo, `BINARY_OP (+)` tiene que funcionar con enteros, cadenas, listas o tu propia clase. Si tras unas cuantas ejecuciones ve que siempre suma dos `int`, la cambia por `BINARY_OP_ADD_INT`, una versión que solo comprueba "¿son los dos `int`?" y suma directamente. Esa comprobación es una **guarda**: si un día llegan dos `float`, la guarda falla, la instrucción ejecuta el camino genérico y, si los fallos se repiten, vuelve a especializarse para lo que ve ahora (`BINARY_OP_ADD_FLOAT`). El resultado nunca cambia; solo la velocidad.

Puedes verlo con `dis` y `adaptive=True` después de calentar la función:

```python
import dis

def suma(a, b):
    return a + b

for _ in range(1000):
    suma(1, 2)

ops = [i.opname for i in dis.get_instructions(suma, adaptive=True)]
print(any(op.startswith("BINARY_OP_ADD") for op in ops))  # => True
```

La lección práctica: **el código "aburrido", donde una variable siempre tiene el mismo tipo, es el que mejor optimiza CPython**. Una función que unas veces recibe `int`, otras `str` y otras `None` le impide especializar.

### Las cachés en línea

¿Dónde guarda el intérprete lo que ha aprendido? En el propio bytecode. Detrás de muchas instrucciones hay huecos reservados, las **cachés en línea** (*inline caches*), que en `dis` aparecen como entradas `CACHE` si pasas `show_caches=True`. Ahí van el contador que decide cuándo especializar y los datos que la versión especializada necesita.

El mejor ejemplo es `LOAD_GLOBAL`. Tras calentarse, se convierte en `LOAD_GLOBAL_MODULE`, que guarda en su caché **la posición** de la global dentro del diccionario del módulo y la **versión de las claves** de ese diccionario. Mientras nadie añada ni borre globales, la versión no cambia y la instrucción va directa a esa posición, sin calcular ningún hash:

```python
import dis

contador = 0

def usa_global():
    return contador + 1

for _ in range(1000):
    usa_global()

instr = [i for i in dis.get_instructions(usa_global, adaptive=True)]
print(instr[1].opname)  # => LOAD_GLOBAL_MODULE
print([nombre for nombre, *_ in instr[1].cache_info])  # => ['counter', 'index', 'module_keys_version', 'builtin_keys_version']
```

Por eso leer globales ya no es caro, como viste antes. Y por eso el código que crea o borra globales en caliente (con `globals()[nombre] = ...`, por ejemplo) estropea la especialización: cambia la versión de las claves y obliga a empezar de nuevo.

## Excepciones de coste cero

Hasta la 3.10, entrar en un bloque `try` ejecutaba una instrucción (`SETUP_FINALLY`) que apuntaba en una pila dónde estaba el manejador. Era barato, pero no gratis, y se pagaba aunque nunca saltase ninguna excepción.

Desde la 3.11, CPython usa **excepciones de coste cero**: el compilador genera una **tabla de excepciones** aparte, guardada en el objeto código (`co_exceptiontable`), que dice "si salta una excepción entre la instrucción A y la B, salta al manejador C". Mientras no pase nada, el `try` no ejecuta nada; solo cuando hay una excepción el intérprete consulta la tabla.

```python
import dis

def lee(d):
    try:
        return d["x"]
    except KeyError:
        return None

nombres = [i.opname for i in dis.get_instructions(lee)]
print("SETUP_FINALLY" in nombres)  # => False
print(len(lee.__code__.co_exceptiontable) > 0)  # => True
```

Con `dis.dis(lee)` verás al final una sección `ExceptionTable:` con rangos de etiquetas (`L1 to L2 -> L3`). En el sitio del `try` solo queda un `NOP`.

Consecuencias prácticas:

- Un `try` alrededor del camino feliz es gratis. En mis pruebas con 3.14 y 3.15, la función anterior tarda lo mismo que sin `try` cuando la clave existe.
- **Lanzar** y capturar sí cuesta: hay que crear el objeto excepción, el *traceback*, consultar la tabla y desapilar. En la misma prueba, el camino con `KeyError` es unas 3–4 veces más lento que el feliz. Usar excepciones para casos raros está bien; usarlas como control de flujo en un bucle donde fallan la mitad de las veces, no.

Lo veremos a fondo en el capítulo 15.

## Más allá del intérprete: tail-calling, JIT y sin GIL

Todo lo anterior describe el intérprete "clásico": un bucle que despacha instrucción a instrucción. Las últimas versiones han añadido piezas que conviene conocer de nombre, porque las verás en notas de versión, en imágenes de Docker y en discusiones de rendimiento:

- **Intérprete *tail-calling*** (3.14). En lugar de un `switch` gigante en C, cada instrucción es una función pequeña que salta a la siguiente con una llamada final. Con Clang 19 o posterior da un 3–5 % de media en los *benchmarks* oficiales. Se elige al compilar CPython; en la 3.15, los binarios oficiales de Windows de 64 bits ya lo usan. No es "optimización de recursión de cola" para tus funciones: tu código se comporta igual.
- **Compilador JIT** (experimental desde la 3.13). Traduce a código máquina las trazas de bytecode especializado más usadas. Desde la 3.14 lo incluyen los binarios oficiales de Windows y macOS, y la 3.15 lo ha mejorado mucho (un 7–8 % de media en x86-64 Linux y un 11–12 % en macOS con ARM, según las notas de la versión). Sigue **desactivado por defecto**: se activa con `PYTHON_JIT=1`.
- **Compilación sin GIL** (*free-threaded*). Desde la 3.14 tiene soporte oficial (PEP 779), aunque sigue siendo una compilación aparte (`python3.15t`); en la 3.15, el instalador oficial de macOS la instala por defecto junto a la normal. Lo verás en el capítulo 20.

Puedes preguntar a tu intérprete qué tiene:

```py
import sys
print(sys._is_gil_enabled())   # False solo en una compilación sin GIL que lo tenga desactivado
print(sys._jit.is_available())  # 3.14+: ¿se compiló con JIT?
print(sys._jit.is_enabled())    # ¿está activo ahora mismo?
```

Ninguna de estas piezas cambia lo que significa tu código. Todas trabajan sobre el bytecode y las especializaciones que has visto en este capítulo, así que la lección de antes sigue valiendo: tipos estables, código predecible.

## Qué hace `if __name__ == "__main__"`

Esta línea aparece en casi todos los scripts y casi nadie la explica bien. Cuando CPython ejecuta un archivo, lo trata como un **módulo**, y todo módulo tiene una variable `__name__`:

- Si ejecutas el archivo directamente (`python app.py`), su `__name__` es `"__main__"`.
- Si otro archivo lo importa (`import app`), su `__name__` es `"app"`.

```py
# app.py
def main():
    print("Arrancando la app")

if __name__ == "__main__":
    main()
```

Así, el código de arranque solo se ejecuta cuando lanzas el archivo, y no cuando lo importas (por ejemplo, desde los tests). Importar un módulo **ejecuta todo su código de nivel superior**: las definiciones de funciones, las de clases y cualquier `print` que haya suelto. Lo veremos a fondo en el capítulo 17.

## Resumen

- CPython es el programa en C que ejecuta tu código; "Python" es el lenguaje.
- Tu código pasa por texto → AST → bytecode → ejecución en una máquina virtual de pila.
- `dis` te enseña el bytecode; úsalo cuando quieras saber qué pasa de verdad.
- Los `.pyc` en `__pycache__` cachean la compilación de los módulos importados.
- Desde la 3.11, el intérprete se especializa según los tipos que ve y guarda lo aprendido en cachés en línea dentro del bytecode: el código con tipos estables va más rápido, y leer una global ya casi no cuesta más que leer una local.
- El bytecode cambia entre versiones (en 3.14 aparecieron `LOAD_FAST_BORROW` y `LOAD_SMALL_INT`): no dependas de él.
- Un `try` no cuesta nada si no salta la excepción (tabla de excepciones, 3.11+); lanzarla sí cuesta.
- El intérprete *tail-calling*, el JIT (experimental y desactivado por defecto) y la compilación sin GIL cambian la velocidad, no el significado de tu código.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué un SyntaxError en la línea 200 impide que se ejecute la línea 1?</summary>

Porque el archivo entero se analiza y compila **antes** de ejecutar nada. Si el análisis falla, no hay bytecode que ejecutar. En cambio, un `NameError` en la línea 200 sí deja que se ejecuten las líneas 1 a 199, porque es un error de ejecución, no de compilación.
</details>

<details class="ej" markdown="1">
<summary>2. Usa <code>dis</code> para comparar <code>x = x + 1</code> y <code>x += 1</code>. ¿Son iguales?</summary>

Casi. Las dos acaban en un `BINARY_OP`, pero con operandos distintos: `+` (0) en un caso y `+=` (13) en el otro. La diferencia importa con objetos mutables: `+=` intenta primero `__iadd__`, que en una lista **modifica la lista en su sitio**, mientras que `+` crea una lista nueva. Lo verás en el capítulo 4.

```python
import dis

def a(x):
    x = x + 1
    return x

def b(x):
    x += 1
    return x

print([i.argrepr for i in dis.get_instructions(a) if i.opname == "BINARY_OP"])  # => ['+']
print([i.argrepr for i in dis.get_instructions(b) if i.opname == "BINARY_OP"])  # => ['+=']
```
</details>

<details class="ej" markdown="1">
<summary>3. Un asistente de IA te propone "optimizar" un endpoint de FastAPI copiando tres globales a variables locales al principio de la función y quitando un <code>try/except KeyError</code> "porque los try son lentos". ¿Lo aceptas?</summary>

Ninguno de los dos cambios se sostiene en una versión actual de CPython:

- Las globales se leen con `LOAD_GLOBAL_MODULE` especializado, que va directo a la posición cacheada. La diferencia con una local es de pocos puntos porcentuales en un bucle muy caliente, e irrelevante en un endpoint que espera a una base de datos.
- Desde la 3.11, el `try` no ejecuta nada si no hay excepción. Quitarlo no acelera el camino feliz y, si cambia el comportamiento ante una clave que falta, introduce un bug.

Pide que lo justifique con una medición (`timeit`, `perf_counter`, capítulo 22). Lo que sí cambia la velocidad es lo que hace el endpoint: consultas de más, serializar datos que no hacen falta, cálculos repetidos. Puedes comprobar lo del `try` tú mismo:

```python
import timeit

def con_try(d):
    try:
        return d["x"]
    except KeyError:
        return None

def sin_try(d):
    return d["x"]

d = {"x": 1}
t1 = timeit.timeit(lambda: con_try(d), number=200_000)
t2 = timeit.timeit(lambda: sin_try(d), number=200_000)
print(t1 < t2 * 1.5)  # => True
```
</details>
