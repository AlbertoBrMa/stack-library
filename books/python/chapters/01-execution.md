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
    Los ejemplos están probados con CPython 3.13 y 3.14, y revisados con la 3.15, la versión estable más reciente (publicada en octubre de 2026). Cuando algo cambie entre versiones, lo indicaré.

## Las tres fases: leer, compilar, ejecutar

Mucha gente dice que Python "es interpretado, no compilado". Es una verdad a medias. CPython hace esto con tu código:

1. **Análisis léxico y sintáctico.** Lee el texto y lo convierte en un **árbol de sintaxis abstracta** (AST): una estructura que representa el programa ("aquí hay una asignación, a la izquierda un nombre, a la derecha una suma…"). Si hay un `SyntaxError`, salta aquí, antes de ejecutar nada.
2. **Compilación a bytecode.** El AST se traduce a **bytecode**: instrucciones sencillas para una máquina virtual, no para tu procesador.
3. **Ejecución.** Un bucle en C (el *evaluador*, en `ceval.c`) va leyendo esas instrucciones una a una y ejecutándolas.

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

La salida, en 3.13, se parece a esto (en otras versiones cambian algunos nombres de instrucciones, pero la idea es la misma):

```text
  RESUME                   0
  LOAD_FAST                0 (x)
  LOAD_CONST               1 (2)
  BINARY_OP                5 (*)
  RETURN_VALUE
```

Léelo así: "carga la variable local `x` en la pila", "carga la constante 2", "haz la operación binaria `*` con los dos de arriba de la pila", "devuelve lo que quede arriba". La máquina virtual de CPython es una **máquina de pila**: casi todas las instrucciones cogen valores de una pila y dejan el resultado en ella.

Fíjate en un detalle: `LOAD_FAST`. Las variables locales de una función se guardan en un array y se accede a ellas por posición, lo cual es rápido. Las globales, en cambio, se buscan en un diccionario (`LOAD_GLOBAL`). Esto explica un truco clásico de rendimiento: dentro de un bucle muy caliente, una variable local es algo más rápida que una global. Lo veremos medido en el capítulo 22.

```python
import dis

contador = 0

def usa_global():
    return contador + 1

nombres = [i.opname for i in dis.get_instructions(usa_global)]
print("LOAD_GLOBAL" in nombres)  # => True
```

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

Compilar cuesta tiempo, así que cuando **importas** un módulo, CPython guarda el bytecode en disco, en la carpeta `__pycache__`, con nombres como `utils.cpython-313.pyc`. La próxima vez, si el `.py` no ha cambiado, se salta la compilación. Por eso:

- Ver `__pycache__` en tu proyecto es normal; no lo subas a git (va al `.gitignore`).
- El script que ejecutas directamente (`python app.py`) **no** genera `.pyc`; solo los módulos importados.
- Un `.pyc` no hace tu código más rápido al ejecutarse; solo ahorra la compilación al arrancar.
- El `.pyc` depende de la versión (`cpython-313`), porque el bytecode cambia entre versiones. **El bytecode no es una interfaz estable**: no escribas código que dependa de él.

## El intérprete que se especializa

Desde Python 3.11, CPython tiene un **intérprete adaptativo especializado** (PEP 659). Mientras ejecuta, observa los tipos reales que pasan por cada instrucción y, si son siempre los mismos, reemplaza la instrucción genérica por una especializada.

Por ejemplo, `BINARY_OP (+)` tiene que funcionar con enteros, cadenas, listas o tu propia clase. Si tras unas cuantas ejecuciones ve que siempre suma dos `int`, la cambia por una versión específica para enteros que se salta las comprobaciones. Si un día le llega un `float`, deshace la especialización.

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

Además, desde la 3.13 existe un compilador JIT (que traduce el bytecode más usado a código máquina) en fase experimental. Los instaladores oficiales de algunas plataformas ya lo incluyen, pero desactivado por defecto (se activa con la variable de entorno `PYTHON_JIT=1`). No cambia nada de lo que escribes, pero es la dirección hacia la que va el intérprete.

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
- Desde la 3.11, el intérprete se especializa según los tipos que ve: el código con tipos estables va más rápido.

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
<summary>3. Crea un módulo con un <code>print</code> suelto, impórtalo dos veces seguidas. ¿Cuántas veces se imprime?</summary>

Una. La primera importación ejecuta el módulo y lo guarda en `sys.modules`; la segunda encuentra el módulo ya cargado y no lo vuelve a ejecutar. Esto es la base de cómo funcionan los imports (capítulo 17).
</details>
