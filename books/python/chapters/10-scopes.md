# Espacios de nombres, ámbitos y closures

Ya sabes que una variable es un nombre pegado a un objeto. Pero ¿dónde vive ese nombre? ¿Por qué una función ve unas variables y otras no? ¿Por qué a veces salta un `UnboundLocalError` que parece absurdo? Este capítulo responde a eso.

## Un espacio de nombres es un diccionario

Un **espacio de nombres** (*namespace*) es una correspondencia de nombres a objetos. En la mayoría de casos es, literalmente, un diccionario:

- Cada **módulo** tiene el suyo: sus variables globales. Lo ves con `globals()` o `modulo.__dict__`.
- Cada **clase** y cada **instancia** tienen el suyo: `Clase.__dict__` y `obj.__dict__`.
- Los **built-ins** (`print`, `len`, `int`…) viven en el módulo `builtins`.
- Cada **llamada a una función** tiene sus variables locales. Aquí CPython hace trampa por rendimiento y no usa un diccionario, sino el array rápido de `LOAD_FAST`.

```python
import builtins

tasa = 0.21
print(globals()["tasa"])  # => 0.21
print(builtins.len is len)  # => True
```

## La regla LEGB

Cuando escribes un nombre, Python lo busca en este orden y se queda con el primero que encuentra:

1. **L**ocal: las variables de la función actual.
2. **E**nclosing: las de las funciones que contienen a la actual (si está anidada).
3. **G**lobal: las del módulo.
4. **B**uilt-in: las predefinidas.

Si no está en ninguno, `NameError`.

```python
x = "global"

def exterior():
    x = "enclosing"
    def interior():
        x = "local"
        return x
    return interior()

print(exterior())  # => local
```

Quita el `x = "local"` y devolverá `"enclosing"`; quita también ese y devolverá `"global"`.

Esto explica un error clásico: si llamas `list` o `id` a una variable, **tapas** el built-in en ese ámbito.

```python
def procesa(datos):
    list = [d * 2 for d in datos]  # tapa al built-in list
    try:
        return list(range(3))
    except TypeError:
        return "list ya no es la función"

print(procesa([1]))  # => list ya no es la función
```

## Lo local se decide al compilar

Aquí está la clave que casi nadie explica: **Python decide qué nombres son locales al compilar la función, no al ejecutarla**. La regla: si en cualquier parte de la función hay una asignación a un nombre (`x = …`, `x += …`, `for x in …`, `import x`, `def x`…), ese nombre es local **en toda la función**, también en las líneas anteriores a la asignación.

```python
contador = 0

def incrementa():
    contador += 1  # contador es local porque se asigna aquí...
    return contador

try:
    incrementa()
except UnboundLocalError as e:
    print(type(e).__name__)  # => UnboundLocalError
```

`contador += 1` es una asignación, así que `contador` es local. Al ejecutarse, Python intenta leer el `contador` local para sumarle 1, pero todavía no tiene valor. No busca el global, porque ya decidió al compilar que era local. Puedes verlo en el bytecode: es `LOAD_FAST`, no `LOAD_GLOBAL`.

## `global` y `nonlocal`

Para decirle a Python "este nombre no es local, aunque lo asigne", existen dos declaraciones:

- `global x`: `x` es la variable del módulo.
- `nonlocal x`: `x` es la de la función que contiene a esta.

```python
contador = 0

def incrementa():
    global contador
    contador += 1

incrementa()
incrementa()
print(contador)  # => 2

def crea_contador():
    total = 0
    def siguiente():
        nonlocal total
        total += 1
        return total
    return siguiente

c = crea_contador()
c()
print(c())  # => 2
```

Usa `global` lo mínimo posible: el estado global hace el código difícil de probar y peligroso con hilos. Casi siempre hay una alternativa mejor (pasar el valor como argumento, usar una clase).

Ojo: solo hace falta `global` para **reasignar** el nombre. Para **modificar** el objeto al que apunta, no:

```python
cache = {}

def guarda(k, v):
    cache[k] = v  # no reasigna cache: modifica el diccionario

guarda("a", 1)
print(cache)  # => {'a': 1}
```

## Closures: funciones que recuerdan

En `crea_contador`, la función `siguiente` sigue accediendo a `total` **después** de que `crea_contador` haya terminado. Su marco debería haber desaparecido. ¿Cómo es posible?

Porque `siguiente` es una **closure** (clausura): una función que lleva consigo las variables de su ámbito exterior que utiliza. CPython lo implementa con **celdas** (*cells*): cuando el compilador ve que una función interna usa una variable de la externa, no la guarda en el array local normal, sino en un pequeño objeto celda. La función interna guarda una referencia a esa celda en `__closure__`. Así, la celda sobrevive aunque el marco exterior muera.

```python
def multiplicador(factor):
    def aplica(x):
        return x * factor
    return aplica

doble = multiplicador(2)
triple = multiplicador(3)
print(doble(5), triple(5))  # => 10 15
print(doble.__code__.co_freevars)  # => ('factor',)
print(doble.__closure__[0].cell_contents)  # => 2
```

Cada llamada a `multiplicador` crea una celda nueva, por eso `doble` y `triple` no se pisan. Las closures son la base de los decoradores (capítulo 11) y de muchas fábricas de funciones.

## La trampa del late binding

Las closures guardan **la variable**, no su valor en el momento de crearse. El valor se lee cuando la función se **ejecuta**:

```python
funciones = []
for i in range(3):
    funciones.append(lambda: i)

print([f() for f in funciones])  # => [2, 2, 2]
```

Las tres lambdas comparten la misma variable `i`, y cuando las llamas el bucle ya terminó con `i = 2`. La solución clásica es capturar el valor actual como valor por defecto (que, como ya sabes, se evalúa al definir):

```python
funciones = []
for i in range(3):
    funciones.append(lambda i=i: i)

print([f() for f in funciones])  # => [0, 1, 2]
```

Este bug aparece en la vida real al crear callbacks o handlers en un bucle (por ejemplo, botones en una interfaz o rutas generadas dinámicamente).

## Comprensiones y clases: dos casos especiales

**Las comprensiones tienen su propio ámbito.** La variable del bucle no se escapa fuera:

```python
x = "fuera"
cuadrados = [x * x for x in range(3)]
print(x)  # => fuera
```

(Desde la 3.12, CPython ejecuta las comprensiones en línea, sin crear una función aparte, por rendimiento. Pero conserva este aislamiento: para ti, el comportamiento es el mismo.)

**El cuerpo de una clase no es un ámbito "enclosing" para sus métodos.** Desde un método no puedes acceder a una variable de clase por su nombre suelto; tienes que pasar por `self` o por la clase:

```python
class Config:
    prefijo = "api"
    def ruta(self, nombre):
        return f"/{self.prefijo}/{nombre}"  # no vale prefijo suelto

print(Config().ruta("usuarios"))  # => /api/usuarios
```

## Resumen

- Un espacio de nombres asocia nombres a objetos; los de módulos, clases e instancias son diccionarios.
- Python busca los nombres en orden LEGB: Local, Enclosing, Global, Built-in.
- Si una función asigna un nombre en cualquier parte, ese nombre es local en toda la función.
- `global` y `nonlocal` permiten reasignar nombres externos; para modificar objetos externos no hacen falta.
- Las closures recuerdan variables (no valores) mediante celdas.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué falla este código y cómo lo arreglas sin <code>global</code>?</summary>

```py
total = 0
def suma_carrito(precios):
    for p in precios:
        total += p
    return total
```

`total += p` hace que `total` sea local, y al leerla no tiene valor: `UnboundLocalError`. Además, acumular en una global es mala idea (la segunda llamada sumaría sobre la primera). Lo correcto es una variable local:

```python
def suma_carrito(precios):
    total = 0
    for p in precios:
        total += p
    return total

print(suma_carrito([10, 5]))  # => 15
```
</details>

<details class="ej" markdown="1">
<summary>2. Escribe <code>crea_limitador(n)</code> que devuelva una función que devuelve <code>True</code> las primeras <code>n</code> veces y luego <code>False</code>.</summary>

```python
def crea_limitador(n):
    usados = 0
    def permitido():
        nonlocal usados
        if usados < n:
            usados += 1
            return True
        return False
    return permitido

limite = crea_limitador(2)
print([limite() for _ in range(4)])  # => [True, True, False, False]
```
</details>

<details class="ej" markdown="1">
<summary>3. Genera un diccionario de funciones <code>{"x2": ..., "x3": ..., "x4": ...}</code> en un bucle sin caer en el late binding.</summary>

```python
ops = {f"x{n}": (lambda v, n=n: v * n) for n in (2, 3, 4)}
print(ops["x3"](10))  # => 30
```

También funciona con `functools.partial` o llamando a una fábrica como `multiplicador(n)`, que crea una celda distinta en cada llamada.
</details>
