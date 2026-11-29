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

`contador += 1` es una asignación, así que `contador` es local. Al ejecutarse, Python intenta leer el `contador` local para sumarle 1, pero todavía no tiene valor. No busca el global, porque ya decidió al compilar que era local. Puedes verlo en el bytecode (`dis.dis(incrementa)`): la lectura es `LOAD_FAST_CHECK`, no `LOAD_GLOBAL`. `LOAD_FAST_CHECK` es la variante de `LOAD_FAST` que el compilador usa cuando no puede demostrar que la variable ya tiene valor; si no lo tiene, es la instrucción que lanza el `UnboundLocalError`. Donde sí puede demostrarlo (por ejemplo, después de una asignación), usa el `LOAD_FAST` normal, sin comprobación. Los nombres exactos son un detalle de CPython (desde la 3.12) y cambian entre versiones; la regla "local en toda la función" es una garantía del lenguaje.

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

### Las celdas en el bytecode

El compilador sabe, al analizar el archivo entero, qué variables de `multiplicador` usa alguna función interna. Esas variables aparecen en `co_cellvars` de la externa y en `co_freevars` de la interna, y se leen con instrucciones distintas:

```python
def multiplicador(factor):
    def aplica(x):
        return x * factor
    return aplica

print(multiplicador.__code__.co_cellvars)  # => ('factor',)
print(multiplicador(2).__code__.co_freevars)  # => ('factor',)
```

Con `dis` verás algo así en las versiones actuales (3.14 y 3.15):

```text
multiplicador: MAKE_CELL factor ... MAKE_FUNCTION ... SET_FUNCTION_ATTRIBUTE (closure)
aplica:        COPY_FREE_VARS ... LOAD_DEREF factor ... BINARY_OP (*)
```

- `MAKE_CELL` envuelve el argumento `factor` en una celda al empezar la función externa.
- `MAKE_FUNCTION` y `SET_FUNCTION_ATTRIBUTE` crean `aplica` y le enganchan la tupla de celdas (su `__closure__`).
- En `aplica`, `COPY_FREE_VARS` copia esas celdas a su marco y `LOAD_DEREF` lee **el contenido actual** de la celda, no un valor congelado.

Esa última instrucción es la que explica la trampa de la siguiente sección: si alguien cambia el contenido de la celda, todas las funciones que la comparten ven el cambio.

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

Antes de la 3.12, cada comprensión era por dentro una función oculta que se creaba y se llamaba en el momento. Desde la 3.12 (PEP 709), CPython ejecuta las comprensiones de lista, diccionario y conjunto **en línea**, sin crear esa función, por rendimiento, pero conserva el aislamiento de la variable del bucle. Las **expresiones generadoras** (`(x for x in …)`) no se insertan en línea: siguen siendo una función aparte, porque tienen que poder pausarse (capítulo 14). Casi nada de esto se nota desde fuera; lo único visible es que ya no aparece un marco `<listcomp>` en los tracebacks.

**El cuerpo de una clase no es un ámbito "enclosing" para sus métodos.** Desde un método no puedes acceder a una variable de clase por su nombre suelto; tienes que pasar por `self` o por la clase:

```python
class Config:
    prefijo = "api"
    def ruta(self, nombre):
        return f"/{self.prefijo}/{nombre}"  # no vale prefijo suelto

print(Config().ruta("usuarios"))  # => /api/usuarios
```

El motivo es que el cuerpo de la clase se ejecuta **una vez**, al crear la clase (capítulo 12), y su espacio de nombres acaba convertido en `Config.__dict__`. Los métodos se ejecutan mucho después, cuando la clase ya existe, y para entonces el acceso correcto es a través de la clase o la instancia, que respeta la herencia y los descriptores.

## La trampa de las comprensiones dentro de una clase

Juntando las dos reglas anteriores sale uno de los errores más desconcertantes de Python. Una comprensión tiene su propio ámbito, y ese ámbito, igual que un método, **no ve las variables del cuerpo de la clase**:

```python
try:
    class Rutas:
        prefijo = "/api"
        todas = [prefijo + r for r in ["/usuarios", "/pedidos"]]
except NameError as e:
    print(e)  # => name 'prefijo' is not defined
```

`prefijo` está justo encima, en el mismo bloque, y aun así `NameError`. La comprensión busca `prefijo` en su ámbito local (no está), salta el cuerpo de la clase y va al global (tampoco está). Esto sigue igual con las comprensiones en línea de la 3.12: PEP 709 conservó a propósito este comportamiento.

Hay una excepción que lo hace todavía más confuso: el **primer iterable** de la comprensión (lo que va detrás del primer `in`) sí se evalúa en el ámbito de la clase. Por eso esto funciona:

```python
class Rutas:
    secciones = ["usuarios", "pedidos"]
    todas = ["/api/" + s for s in secciones]  # secciones sí se ve

print(Rutas.todas)  # => ['/api/usuarios', '/api/pedidos']
```

La regla práctica: si una comprensión en el cuerpo de una clase necesita una variable de esa clase en la **expresión** o en el `if`, calcula el valor fuera (en el módulo) o en un método de clase. Lo verás en clases de configuración y en modelos de Pydantic o de SQLAlchemy, y es un error que el código generado por IA comete a menudo porque "parece" que debería funcionar.

## `locals()`: una foto, no una puerta trasera

`globals()` devuelve el diccionario real del módulo: si escribes en él, creas o cambias variables globales. Con `locals()` dentro de una función es distinto, porque las variables locales no viven en un diccionario sino en el array rápido del marco (capítulo 6).

Desde la 3.13 (PEP 667), el comportamiento está definido con precisión: dentro de una función, `locals()` devuelve **una instantánea nueva** cada vez que la llamas. Escribir en ella no cambia las variables, y no se actualiza sola:

```python
def ejemplo():
    x = 1
    foto = locals()
    foto["x"] = 99  # no toca la variable x
    x = 2
    return x, foto["x"], locals()["x"]

print(ejemplo())  # => (2, 99, 2)
```

Esto cierra una puerta que algunos intentaban usar: crear variables locales "al vuelo" con `exec` o escribiendo en `locals()`. No funciona, y la razón es la de antes: el compilador decidió **al compilar** qué nombres son locales y en qué posición del array van. Un nombre que no aparece asignado en el código de la función no tiene sitio:

```python
def crea_variable():
    exec("z = 3")
    try:
        return z  # z se compila como global: nadie lo asigna aquí
    except NameError:
        return "z no existe"

print(crea_variable())  # => z no existe
```

(Las depuradoras sí pueden cambiar variables de una función pausada: usan `frame.f_locals`, que desde la 3.13 es un objeto especial, `FrameLocalsProxy`, que escribe directamente en el marco. Es una herramienta para depuradores, no para tu código.)

En el nivel del módulo y en el cuerpo de una clase, `locals()` sí devuelve el diccionario real, porque ahí los nombres viven en un diccionario.

## Estado de módulo en un servidor

`global` y los diccionarios de módulo como `cache = {}` tienen una consecuencia práctica en un backend que conviene tener clara. Un servidor como Uvicorn o Gunicorn con varios *workers* arranca **varios procesos**, y cada uno importa tus módulos por su cuenta: cada proceso tiene su propio `cache`, su propio contador, sus propias "variables globales". Un contador de peticiones con `global` funciona en tu máquina con un solo proceso y da números absurdos en producción con cuatro.

Además, dentro de un mismo proceso, ese estado lo comparten todas las peticiones que atiende (hilos del threadpool de FastAPI o tareas de `asyncio`), así que modificarlo sin cuidado provoca condiciones de carrera (capítulo 20). La regla al revisar código: el estado de módulo solo para cosas que se calculan una vez y no cambian (configuración, clientes reutilizables); lo que cambia por petición va en argumentos, en dependencias o en una base de datos.

## Resumen

- Un espacio de nombres asocia nombres a objetos; los de módulos, clases e instancias son diccionarios.
- Python busca los nombres en orden LEGB: Local, Enclosing, Global, Built-in.
- Si una función asigna un nombre en cualquier parte, ese nombre es local en toda la función.
- `global` y `nonlocal` permiten reasignar nombres externos; para modificar objetos externos no hacen falta.
- Las closures recuerdan variables (no valores) mediante celdas: `MAKE_CELL` en la función externa, `LOAD_DEREF` en la interna.
- Las comprensiones tienen su propio ámbito y no ven las variables del cuerpo de una clase (salvo en su primer iterable).
- Desde la 3.13, `locals()` en una función es una instantánea: escribir en ella no crea ni cambia variables.
- Las variables de módulo son por proceso: con varios workers, cada uno tiene las suyas.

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

<details class="ej" markdown="1">
<summary>4. Una IA te propone esta clase de configuración y falla al importarla con <code>NameError</code>. ¿Por qué y cómo la arreglas?</summary>

```py
class Ajustes:
    entorno = "prod"
    urls = {s: f"https://{s}.{entorno}.ejemplo.com" for s in ("api", "auth")}
```

La comprensión de diccionario tiene su propio ámbito y no ve `entorno`, que vive en el cuerpo de la clase. Solo el primer iterable, `("api", "auth")`, se evalúa en la clase. Saca el valor al módulo:

```python
ENTORNO = "prod"

class Ajustes:
    entorno = ENTORNO
    urls = {s: f"https://{s}.{ENTORNO}.ejemplo.com" for s in ("api", "auth")}

print(Ajustes.urls["auth"])  # => https://auth.prod.ejemplo.com
```
</details>
