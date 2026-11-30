# Compilar frente a interpretar

La CPU solo entiende su propio código máquina (capítulos 8 y 9). Todo lo demás, sea C, Python, JavaScript o Java, tiene que acabar convertido en esas instrucciones, y la pregunta es **cuándo** y **quién** hace la traducción. C la hace una vez, antes de ejecutar (capítulo 15). Python la hace a medias: traduce tu código a *bytecode* y luego un programa escrito en C lo recorre instrucción a instrucción. JavaScript en V8 empieza interpretando y, si una función se ejecuta mucho, la compila a código máquina sobre la marcha.

Este capítulo recorre ese espectro con código. Vas a escribir en Python un intérprete de árbol y una máquina de pila para expresiones aritméticas (la base del proyecto del capítulo 18), vas a comparar su *bytecode* con el de CPython, vas a ver qué hace un JIT y vas a medir, en la máquina de referencia, por qué un bucle de Python es decenas de veces más lento que el mismo bucle en C, y qué quiere decir eso de verdad.

## El espectro: de compilar todo a no compilar nada

«Compilado» e «interpretado» no son dos cajas, sino los extremos de un espectro. Lo que cambia es cuánto trabajo se hace **antes** de ejecutar y cuánto **durante**:

| Estrategia | Antes de ejecutar | Durante la ejecución | Ejemplos |
|---|---|---|---|
| Compilación anticipada (AOT) | fuente → código máquina | la CPU ejecuta directamente | C, C++, Go, Rust |
| Intérprete de árbol | fuente → árbol (AST) | un programa recorre el árbol | Ruby hasta la 1.8, muchas calculadoras y shells |
| Máquina virtual de *bytecode* | fuente → *bytecode* | un bucle ejecuta el *bytecode* | CPython, la JVM al arrancar, Ignition (V8) |
| JIT (*just in time*) | fuente → *bytecode* | intérprete + compila a máquina lo que más se usa | V8, la JVM HotSpot, PyPy |

El intercambio es siempre el mismo. Compilar antes da el código más rápido, pero hay que hacerlo para cada sistema y cada CPU (los *wheels* del capítulo 15) y sin ver datos reales. Interpretar arranca enseguida, es portable (el mismo *bytecode* sirve en cualquier sitio donde haya intérprete) y permite cosas muy dinámicas (cambiar una clase en marcha, `eval`), pero paga un sobrecoste en cada operación. El JIT intenta lo mejor de los dos: empieza interpretando y gasta tiempo de compilación solo en lo que de verdad se repite.

Ojo con decir «Python es interpretado»: es un detalle de la **implementación**, no del lenguaje. CPython compila a *bytecode* y lo interpreta; PyPy tiene un JIT; Cython y mypyc compilan a C.

## Un intérprete de árbol

Para entender un intérprete, lo mejor es escribir uno. El lenguaje será mínimo: expresiones con enteros, variables, `+`, `-` y `*`. El analizador que convierte el texto `(x + 1) * (y - 2)` en un árbol lo escribirás en el capítulo 18; aquí partimos del árbol ya hecho, el **AST** (*abstract syntax tree*). Lo representamos con lo más simple: un entero es un número, una cadena es una variable y una tupla `(op, izquierda, derecha)` es una operación.

```text
   (x + 1) * (y - 2)               ("*",
                                     ("+", "x", 1),
          *                          ("-", "y", 2))
        /   \
       +     -
      / \   / \
     x   1 y   2
```

Un **intérprete de árbol** es una función recursiva que mira el nodo y decide:

```python
def evaluar(nodo, entorno):
    if isinstance(nodo, int):
        return nodo
    if isinstance(nodo, str):
        return entorno[nodo]
    op, izq, der = nodo
    a = evaluar(izq, entorno)
    b = evaluar(der, entorno)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    if op == "*":
        return a * b
    raise ValueError(f"operador desconocido: {op}")

expr = ("*", ("+", "x", 1), ("-", "y", 2))
entorno = {"x": 3, "y": 10}
print(evaluar(expr, entorno))  # => 32
```

`entorno` es el diccionario que da valor a cada variable. Es sencilla y correcta. El problema aparece al repetir: si evalúas la misma expresión un millón de veces (dentro de un bucle), cada vez vuelves a recorrer el árbol, a preguntar «¿es un entero? ¿es una cadena?», a desempaquetar la tupla y a comparar el operador con cadenas. Además, cada nodo es un objeto suelto en memoria, enlazado con punteros: recorrerlo salta de un sitio a otro, lo peor para la caché (capítulo 11).

## Una máquina de pila

La alternativa es hacer parte del trabajo **una sola vez**: traducir el árbol a una lista plana de instrucciones sencillas y ejecutar luego esa lista. Las instrucciones serán para una **máquina de pila**: en vez de registros con nombre, todas las operaciones toman sus datos de lo alto de una pila y dejan ahí el resultado.

- `PUSH n` mete el número `n` en la pila.
- `LOAD x` mete el valor de la variable `x`.
- `ADD`, `SUB`, `MUL` sacan dos valores, operan y meten el resultado.

Traducir un árbol a esto es un recorrido en **postorden**: primero el código del hijo izquierdo (que deja su valor en la pila), luego el del derecho (que deja el suyo encima) y al final la operación, que encuentra los dos valores esperándola.

```python
OPERACIONES = {"+": "ADD", "-": "SUB", "*": "MUL"}

def compilar(nodo, codigo=None):
    if codigo is None:
        codigo = []
    if isinstance(nodo, int):
        codigo.append(("PUSH", nodo))
    elif isinstance(nodo, str):
        codigo.append(("LOAD", nodo))
    else:
        op, izq, der = nodo
        compilar(izq, codigo)
        compilar(der, codigo)
        codigo.append((OPERACIONES[op],))
    return codigo

codigo = compilar(expr)
print(len(codigo))  # => 7
print(codigo[:3])  # => [('LOAD', 'x'), ('PUSH', 1), ('ADD',)]
print(codigo[3:])  # => [('LOAD', 'y'), ('PUSH', 2), ('SUB',), ('MUL',)]
```

La máquina virtual es un bucle que recorre la lista. Es el corazón de cualquier intérprete de *bytecode*: leer la instrucción, decidir qué hacer según su nombre (*dispatch*) y hacerlo.

```python
def ejecutar(codigo, entorno):
    pila = []
    for instr in codigo:
        nombre = instr[0]
        if nombre == "PUSH":
            pila.append(instr[1])
        elif nombre == "LOAD":
            pila.append(entorno[instr[1]])
        else:
            b = pila.pop()
            a = pila.pop()
            if nombre == "ADD":
                pila.append(a + b)
            elif nombre == "SUB":
                pila.append(a - b)
            else:
                pila.append(a * b)
    return pila.pop()

print(ejecutar(codigo, entorno))  # => 32
```

Así evoluciona la pila con `x = 3` e `y = 10`:

```text
instrucción   pila después
LOAD x        [3]
PUSH 1        [3, 1]
ADD           [4]
LOAD y        [4, 10]
PUSH 2        [4, 10, 2]
SUB           [4, 8]
MUL           [32]
```

Fíjate en el orden de `SUB`: el último en entrar es el operando derecho (`b`), así que hay que sacarlo primero. Equivocarse ahí es el error clásico de quien escribe su primera máquina de pila.

¿Por qué una pila y no registros, como una CPU real? Porque las instrucciones no dicen dónde están sus operandos (siempre arriba), así que el compilador es trivial y el código, compacto. El precio es ejecutar más instrucciones, porque cada dato pasa por la pila; Lua eligió registros por eso.

## ¿Cuánto se gana? Medirlo con cuidado

Midamos las dos versiones y la que trae Python. `compile(..., "eval")` traduce el texto a *bytecode* de CPython y `eval` lo ejecuta con el intérprete de CPython, escrito en C.

```python
import timeit

def medir(funcion, veces=100_000):
    segundos = min(timeit.repeat(funcion, number=veces, repeat=5))
    return segundos / veces * 1e9

bytecode = compile("(x + 1) * (y - 2)", "<expr>", "eval")
print(f"árbol:            {medir(lambda: evaluar(expr, entorno)):4.0f} ns")
print(f"máquina de pila:  {medir(lambda: ejecutar(codigo, entorno)):4.0f} ns")
print(f"eval de CPython:  {medir(lambda: eval(bytecode, None, entorno)):4.0f} ns")
```

En mi máquina (Ryzen 7 7800X3D):

```text
                   Python 3.14   Python 3.15
árbol:              426–444 ns    374–385 ns
máquina de pila:    397–403 ns    345–349 ns
eval de CPython:    114–115 ns     93 ns
```

Dos lecciones. La primera: nuestra máquina de pila apenas gana al árbol (un 5–10 %). Las dos están escritas en Python, y en Python cada `if`, cada `append` y cada acceso a una tupla cuesta varias instrucciones de *bytecode*; el ahorro de no recorrer el árbol queda tapado por ese coste. La segunda: la misma idea, escrita en C, es casi cuatro veces más rápida. Lo que más pesa no es la estrategia, sino **cuánto trabajo cuesta cada instrucción** del intérprete. Es la idea que explica la lentitud de Python, al final del capítulo.

## El bytecode de CPython

CPython hace exactamente lo que acabas de programar: compila tu función a *bytecode* para una máquina de pila y lo ejecuta con un bucle en C. El módulo `dis` lo enseña (si has leído *Python por dentro*, capítulo 1, ya lo conoces):

```python
import dis

def f(x, y):
    return (x + 1) * (y - 2)

print([i.opname for i in dis.get_instructions(f)].count("BINARY_OP"))  # => 3
```

`dis.dis(f)` da esto en 3.14 y en 3.15 (los nombres cambian entre versiones; es un detalle de implementación de CPython):

```text
  RESUME                   0
  LOAD_FAST_BORROW         0 (x)
  LOAD_SMALL_INT           1
  BINARY_OP                0 (+)
  LOAD_FAST_BORROW         1 (y)
  LOAD_SMALL_INT           2
  BINARY_OP               10 (-)
  BINARY_OP                5 (*)
  RETURN_VALUE
```

Compáralo con tu lista: `LOAD x`, `PUSH 1`, `ADD`, `LOAD y`, `PUSH 2`, `SUB`, `MUL`. Es el mismo postorden, instrucción por instrucción. `LOAD_FAST_BORROW` lee una variable local por su posición (no por nombre en un diccionario, que es más lento), `LOAD_SMALL_INT` mete una constante pequeña y `BINARY_OP` hace la operación indicada por su argumento.

La JVM hace lo mismo con su propio *bytecode*, que `javap -c` enseña. No tengo Java instalado en la máquina de referencia, así que no te pongo su salida; la diferencia importante es que el *bytecode* de la JVM lleva **tipos** (`iadd` suma dos `int`, `dadd` dos `double`), porque Java es de tipado estático, mientras que `BINARY_OP` de CPython no sabe qué va a sumar hasta que lo ve.

## Qué hace un JIT

Un intérprete paga el *dispatch* en cada instrucción, una y otra vez, aunque el bucle sea el mismo durante millones de vueltas. Un **compilador JIT** (*just in time*, «justo a tiempo») ataca eso traduciendo a código máquina, mientras el programa corre, las partes que más se ejecutan. En líneas generales:

1. **Perfilar.** El intérprete cuenta cuántas veces se ejecuta cada función o cada bucle, y apunta qué tipos ve pasar por cada operación.
2. **Compilar lo caliente.** Cuando un trozo supera un umbral, se compila a código máquina. Lo que se ejecuta una vez no merece el coste de compilarlo.
3. **Especular.** Aquí está la ganancia de verdad. Si `a + b` siempre ha recibido dos enteros pequeños, el JIT genera un `add` de la CPU precedido de una comprobación barata («¿siguen siendo enteros pequeños?»), en lugar de toda la maquinaria de buscar qué significa `+` para esos objetos.
4. **Desoptimizar.** Si un día llega una cadena, la comprobación falla, se descarta el código especializado y se vuelve al intérprete, que siempre sabe hacerlo bien.

Así funcionan V8 (*JavaScript por dentro*, capítulo 2), la JVM HotSpot y PyPy. Dos consecuencias prácticas: el código que siempre recibe los mismos tipos es el que mejor optimiza un JIT, y un programa con JIT tiene **calentamiento** (las primeras llamadas van lentas), así que una medida que no lo tenga en cuenta engaña.

**CPython** tiene desde la 3.13 un JIT experimental (PEP 744), que no se parece a los anteriores en su forma de generar código: une plantillas de código máquina precompiladas para cada micro-instrucción (*copy-and-patch*). Según la documentación oficial, en la **3.14** los instaladores oficiales de Windows y macOS lo incluyen, pero **desactivado**: se prueba con la variable de entorno `PYTHON_JIT=1`, «no se recomienda en producción» y su efecto va de un 10 % más lento a un 20 % más rápido según la carga; no funciona con la versión *free-threaded*. En la **3.15** sigue siendo experimental, pero mejorado (nuevo *frontend* de trazas, asignación de registros básica), y la documentación habla de un 7–8 % de media geométrica sobre el intérprete en x86-64 Linux, con un rango que va de un 15 % más lento a más del doble de rápido según el programa. Al compilar CPython, `--enable-experimental-jit` decide si se incluye (por defecto, no). Tu Python te lo dice:

```python
import sys

print(hasattr(sys, "_jit"))  # => True
```

En mi máquina, `sys._jit.is_available()` da `False` en el Python 3.14 de la distribución (compilado sin JIT) y `True` en el 3.15 de `uv` (compilado con `--enable-experimental-jit=yes-off`); `sys._jit.is_enabled()` da `False` en los dos salvo con `PYTHON_JIT=1`. Comprueba siempre el tuyo antes de sacar conclusiones de una medida.

## Por qué Python es «lento», medido

Midamos el mismo bucle en los dos lenguajes. Hace algo que el compilador de C no puede resolver de antemano con una fórmula: sumar `i ^ (i >> 3)` para cada `i` (XOR y desplazamiento, capítulo 5).

```python
import time

def bucle(n):
    total = 0
    for i in range(n):
        total += i ^ (i >> 3)
    return total

n = 5_000_000
t0 = time.perf_counter()
total = bucle(n)
t1 = time.perf_counter()
print(f"{(t1 - t0) / n * 1e9:.2f} ns por vuelta")
```

Y en C. `int64_t` es un entero de 64 bits con signo (de `<stdint.h>`, capítulo 2) y `timespec_get`, de `<time.h>`, lee el reloj con precisión de nanosegundos en una estructura con segundos (`tv_sec`) y nanosegundos (`tv_nsec`):

```c
#include <stdint.h>
#include <stdio.h>
#include <time.h>

int main(void) {
    const int64_t n = 100000000;
    struct timespec t0, t1;
    timespec_get(&t0, TIME_UTC);
    int64_t total = 0;
    for (int64_t i = 0; i < n; i++) {
        total += i ^ (i >> 3);
    }
    timespec_get(&t1, TIME_UTC);
    double ns = (t1.tv_sec - t0.tv_sec) * 1e9 + (t1.tv_nsec - t0.tv_nsec);
    printf("total = %lld\n", (long long)total);
    printf("%.2f ns por vuelta\n", ns / n);
    return 0;
}
```

En mi máquina, dos ejecuciones de cada:

```text
Python 3.14                53–56 ns por vuelta
Python 3.15                43–46 ns por vuelta
Python 3.15, PYTHON_JIT=1  43–44 ns por vuelta
C, GCC 16 -O0              0,86 ns por vuelta
C, GCC 16 -O2              0,22–0,25 ns por vuelta
```

El C optimizado es unas 200 veces más rápido. Con la CPU a unos 5 GHz (el máximo que da `/sys/devices/system/cpu/cpu0/cpufreq/cpuinfo_max_freq` es 5,05 GHz), 0,23 ns es un ciclo de reloj por vuelta. El ensamblador que genera GCC con `-O2` (con las opciones del capítulo 9) explica por qué; el bucle entero son siete instrucciones, con `i` en `rax` y `total` en `rbx`:

```asm
.L2:
	mov	rdx, rax
	sar	rdx, 3
	xor	rdx, rax
	add	rax, 1
	add	rbx, rdx
	cmp	rax, 100000000
	jne	.L2
```

Ni un acceso a memoria: todo en registros. Y la CPU ejecuta varias de esas instrucciones a la vez (capítulo 19). Ahora mira lo que ejecuta CPython en cada vuelta (`dis.dis(bucle)`, solo el cuerpo del bucle):

```text
L1:  FOR_ITER                25 (to L2)
     STORE_FAST               2 (i)
     LOAD_FAST_BORROW_LOAD_FAST_BORROW 18 (total, i)
     LOAD_FAST_BORROW         2 (i)
     LOAD_SMALL_INT           3
     BINARY_OP                9 (>>)
     BINARY_OP               12 (^)
     BINARY_OP               13 (+=)
     STORE_FAST               1 (total)
     JUMP_BACKWARD           27 (to L1)
```

Diez instrucciones de *bytecode*, y cada una es un trozo de C de decenas o cientos de instrucciones de máquina. Lo que cuesta, en concreto:

- **El *dispatch*.** Leer la instrucción, decodificarla y saltar a su código, diez veces por vuelta. El salto es indirecto y difícil de predecir para la CPU (capítulo 19).
- **Objetos en el *heap*.** En Python, `i` no es un número en un registro: es un puntero a un objeto `int` en memoria, con su contador de referencias y su tipo. `sys.getsizeof(1)` da 28 bytes en CPython para guardar un entero pequeño. Cada resultado de `>>`, `^` y `+=` es, en general, un objeto nuevo que hay que reservar y luego liberar (*Python por dentro*, capítulos 2 y 6). Aquí `total` pasa enseguida de 2^30 y CPython lo guarda con dos «dígitos» internos, lo que añade trabajo.
- **El *dispatch* dinámico de tipos.** `BINARY_OP` no sabe si va a sumar enteros, flotantes, cadenas o un objeto tuyo con `__add__`. Tiene que mirar el tipo en cada ejecución. Desde la 3.11, CPython se «especializa»: si una instrucción ve siempre `int`, se reescribe a una variante para enteros que comprueba el tipo y va por el camino rápido, pero sigue trabajando con objetos.

«Python es lento» significa, por tanto, «cada operación elemental cuesta mucho»; no que el lenguaje no pueda hacer cosas rápidas. Por eso la estrategia de rendimiento en Python consiste en hacer **pocas operaciones de Python que hagan mucho trabajo cada una**: `sum()`, `sorted()`, `str.join`, una consulta SQL bien escrita o una operación de NumPy sobre un array entero ejecutan el bucle en C, con datos contiguos y sin objetos por elemento.

En una API con FastAPI, en cambio, el tiempo suele irse esperando a la base de datos o a la red: antes de culpar a Python, mide (*Python por dentro*, capítulo 22).

## WebAssembly: una ISA virtual

Hay un último punto del espectro que conviene conocer. **WebAssembly** (Wasm) es un formato de *bytecode* pensado como destino de compilación para C, C++, Rust o Go, que ejecutan los navegadores y también entornos fuera de ellos (Wasmtime, Node). Es una **máquina de pila** con tipos, como la JVM, pero más cercana al hardware: enteros de 32 y 64 bits, flotantes, una memoria lineal que es un array de bytes y nada de objetos ni recolector de basura en su núcleo. Una función que suma dos enteros, en su formato de texto:

```text
(module
  (func $suma (export "suma") (param $a i32) (param $b i32) (result i32)
    local.get $a
    local.get $b
    i32.add))
```

Es lo mismo que tu `LOAD`, `LOAD`, `ADD`. La idea es la de una **ISA virtual**: un juego de instrucciones que no existe en ningún chip, diseñado para traducirse rápido y con seguridad al código máquina de la CPU que lo ejecuta (normalmente con un compilador AOT o JIT en el propio navegador). El programa se compila una vez, a Wasm, y corre en x86-64, en ARM64 o donde haya un motor, aislado en su caja: solo puede tocar su memoria lineal y lo que el anfitrión le deje.

## Resumen

- Compilado e interpretado son extremos de un espectro: lo que cambia es cuánto trabajo se hace antes de ejecutar y cuánto durante.
- Un intérprete de árbol recorre el AST en cada evaluación; una máquina de *bytecode* traduce una vez a una lista plana de instrucciones y la ejecuta con un bucle de *dispatch*.
- Una máquina de pila toma los operandos de lo alto de la pila; compilar a ella es un recorrido en postorden. CPython, la JVM y WebAssembly son máquinas de pila.
- El coste de cada instrucción del intérprete pesa más que la estrategia: tu máquina de pila en Python apenas gana al árbol; `eval` en C es casi cuatro veces más rápido.
- Un JIT perfila, compila lo caliente, especula con los tipos que ha visto y desoptimiza si se equivoca. V8, HotSpot y PyPy lo hacen; el de CPython es experimental en 3.14 y 3.15, y viene desactivado (`PYTHON_JIT=1`).
- Un bucle de Python cuesta decenas de nanosegundos por vuelta frente a menos de uno en C: *dispatch*, objetos en el *heap* y tipos dinámicos en cada operación.
- La receta en Python es hacer pocas operaciones que trabajen mucho (funciones integradas, SQL, NumPy).
- WebAssembly es una ISA virtual de pila: se compila una vez y se traduce a la CPU real donde se ejecute.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Qué código genera <code>compilar</code> para <code>2 - (3 - x)</code> y cómo evoluciona la pila con <code>x = 10</code>? ¿Qué pasaría si <code>ejecutar</code> sacara los operandos en orden inverso?</summary>

El árbol es `("-", 2, ("-", 3, "x"))`. El postorden da:

```text
PUSH 2        [2]
PUSH 3        [2, 3]
LOAD x        [2, 3, 10]
SUB           [2, -7]      saca b=10, a=3: 3 - 10
SUB           [9]          saca b=-7, a=2: 2 - (-7)
```

El resultado es 9, que es `2 - (3 - 10)`. Si `ejecutar` hiciera `a = pila.pop()` antes que `b`, el primer `SUB` calcularía `10 - 3 = 7` y el segundo `7 - 2 = 5`: un resultado incorrecto. Con `+` y `*` no lo notarías nunca, porque son conmutativas; por eso este fallo sobrevive a las pruebas que solo usan sumas. Lo puedes comprobar:

```python
print(ejecutar(compilar(("-", 2, ("-", 3, "x"))), {"x": 10}))  # => 9
```
</details>

<details class="ej" markdown="1">
<summary>2. Añade a <code>compilar</code> y <code>ejecutar</code> una optimización: si los dos hijos de una operación son números, calcula el resultado al compilar y emite un solo <code>PUSH</code>.</summary>

Es el **plegado de constantes**, que hacen todos los compiladores (y el capítulo 18 te pide). Basta con compilar primero los hijos y mirar si las dos últimas instrucciones emitidas son `PUSH`:

```python
def compilar_plegando(nodo, codigo=None):
    if codigo is None:
        codigo = []
    if not isinstance(nodo, tuple):
        return compilar(nodo, codigo)
    op, izq, der = nodo
    compilar_plegando(izq, codigo)
    compilar_plegando(der, codigo)
    if len(codigo) >= 2 and codigo[-1][0] == "PUSH" and codigo[-2][0] == "PUSH":
        b = codigo.pop()[1]
        a = codigo.pop()[1]
        codigo.append(("PUSH", evaluar((op, a, b), {})))
    else:
        codigo.append((OPERACIONES[op],))
    return codigo

print(compilar_plegando(("+", "x", ("*", 2, 3))))  # => [('LOAD', 'x'), ('PUSH', 6), ('ADD',)]
print(compilar_plegando(("*", ("+", 1, 2), ("-", 10, 4))))  # => [('PUSH', 18)]
```

Mirar las dos últimas instrucciones es seguro porque, en postorden, el código de cada hijo termina justo antes de la operación: si un hijo es una constante (o se ha plegado a una), su código es exactamente un `PUSH`. Reutilizar `evaluar` para calcular el valor garantiza que el plegado da lo mismo que se calcularía en tiempo de ejecución. CPython hace este plegado al compilar: `dis` sobre `lambda: 2 * 3` muestra la constante 6 ya calculada.
</details>

<details class="ej" markdown="1">
<summary>3. Un compañero mide una función con un bucle en PyPy (con JIT): la primera llamada tarda 300 ms y las siguientes 20 ms. Saca la conclusión de que «PyPy es lento». ¿Qué le dices?</summary>

Lo que ve es el **calentamiento** del JIT. En las primeras vueltas, PyPy interpreta y perfila; cuando el bucle se calienta, lo traza y lo compila a código máquina, y ese trabajo de compilar también cuesta tiempo. A partir de ahí ejecuta el código ya compilado. La primera llamada mide «interpretar + perfilar + compilar»; las siguientes, el código optimizado.

Qué medida importa depende del uso. En un servidor que vive horas cuenta el estado caliente, y hay que descartar las primeras iteraciones. En un *script* que corre una vez, o en una función *serverless* que arranca en frío, el calentamiento es todo el tiempo, y un JIT puede salir peor que un intérprete simple. Y si los tipos cambian, el JIT desoptimiza y recompila: otra fuente de picos de latencia.
</details>
