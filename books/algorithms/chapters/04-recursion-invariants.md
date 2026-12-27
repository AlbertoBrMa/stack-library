# Recursión, invariantes y recurrencias

Muchos de los algoritmos de este libro se describen mejor con recursión: ordenar una lista es ordenar sus dos mitades y fusionarlas; recorrer un árbol es recorrer sus subárboles; buscar en un array ordenado es buscar en una de sus mitades. Y muchos de los que no son recursivos son un bucle cuya corrección no es evidente a simple vista. Este capítulo reúne las tres herramientas que vas a usar para trabajar con unos y otros:

- la **recursión**: cómo pensarla, qué cuesta en la pila de llamadas y cómo convertirla en un bucle cuando hace falta;
- los **invariantes de bucle**: la forma de demostrar (y de depurar) que un bucle hace lo que debe;
- las **recurrencias**: las ecuaciones que da el coste de una función recursiva, y cómo resolverlas dibujando el **árbol de recursión**, que es todo lo que hay detrás del famoso teorema maestro.

Lo que pasa en la máquina en cada llamada (el marco en la pila, la dirección de vuelta, el *stack overflow*) está explicado en el capítulo 17 de *Cómo funciona un ordenador*. Aquí lo damos por visto y nos centramos en lo algorítmico.

## Pensar en recursivo

Una función **recursiva** se llama a sí misma con un problema más pequeño. Tiene siempre dos partes:

- **El caso base**: un problema tan pequeño que se resuelve directamente, sin volver a llamarse.
- **El paso recursivo**: reduce el problema a uno o varios más pequeños del mismo tipo, se llama para resolverlos y combina los resultados.

El ejemplo que vas a reutilizar todo el capítulo es la **potencia rápida**. Calcular `xⁿ` multiplicando `x` por sí mismo `n` veces cuesta `n` multiplicaciones. Pero si sabes `x^(n/2)`, te basta una multiplicación más: `xⁿ = x^(n/2) · x^(n/2)` cuando `n` es par, y una más por `x` cuando es impar:

```python
multiplicaciones = 0

def potencia(x, n):
    """x elevado a n, para n >= 0."""
    global multiplicaciones
    if n == 0:
        return 1                                  # caso base
    mitad = potencia(x, n // 2)                   # problema más pequeño
    multiplicaciones += 1 if n % 2 == 0 else 2
    return mitad * mitad if n % 2 == 0 else mitad * mitad * x

print(potencia(3, 13), 3**13)  # => 1594323 1594323
print(multiplicaciones)  # => 7
multiplicaciones = 0
potencia(3, 1_000_000)
print(multiplicaciones)  # => 27
```

Para `3¹³`, siete multiplicaciones en lugar de trece; para un exponente de un millón, 27 en lugar de un millón. Cada llamada divide `n` entre dos, así que hay unas `log₂ n` llamadas (capítulo 2), con una o dos multiplicaciones cada una. Es la misma idea que usa `pow(a, b, m)` de Python para la exponenciación modular de la criptografía (capítulo 21 de *Redes*), donde `b` tiene cientos de cifras y multiplicar `b` veces sería imposible.

(En el contador no se cuentan las multiplicaciones por 1 aparte: en la llamada con `n = 1`, `mitad` vale 1 y se cuentan dos, aunque una sea trivial. Lo que importa es la forma del crecimiento.)

La clave para escribir funciones recursivas sin perderse es **no seguir la ejecución mentalmente**. Al escribir el paso recursivo, supón que la llamada con el problema más pequeño **ya funciona** y pregúntate solo dos cosas: ¿combino bien su resultado?, ¿todas las cadenas de llamadas acaban en un caso base? Esa suposición no es un acto de fe: es exactamente la hipótesis de inducción del capítulo 2, y más abajo se usa para demostrar que `potencia` es correcta.

La recursión encaja de forma natural con los **datos recursivos**: una lista que contiene listas, un árbol de comentarios con respuestas, un JSON con objetos dentro de objetos, un sistema de ficheros. Sumar todos los números de una lista anidada:

```python
def suma_anidada(x):
    if isinstance(x, int):
        return x                                  # caso base: un número
    total = 0
    for elemento in x:                            # una lista: suma cada parte
        total += suma_anidada(elemento)
    return total

print(suma_anidada([1, [2, 3], [[4], [], 5]]))  # => 15
```

## La pila de llamadas, desde el algoritmo

Cada llamada que todavía no ha terminado ocupa un **marco** en la pila de llamadas, con sus variables locales y el punto al que debe volver (capítulo 17 de *Cómo funciona un ordenador*). Para `potencia(3, 13)`, en el momento más profundo hay cinco llamadas esperando, cada una con su `n`, y luego van volviendo de abajo arriba, cada una con su resultado:

![Pila de llamadas de potencia(3, 13) en su momento más profundo, dibujada con la llamada más reciente arriba. De abajo arriba: potencia(3, 13), que espera a potencia(3, 6), que espera a potencia(3, 3), que espera a potencia(3, 1), que espera a potencia(3, 0), la cima, destacada. A la derecha de cada marco, el valor que devuelve al terminar, con una flecha hacia el marco de debajo: potencia(3, 0) devuelve 1; potencia(3, 1) devuelve 1 · 1 · 3 = 3; potencia(3, 3) devuelve 3 · 3 · 3 = 27; potencia(3, 6) devuelve 27 · 27 = 729; potencia(3, 13) devuelve 729 · 729 · 3 = 1 594 323.](figures/04-call-stack.svg "La pila de potencia(3, 13): cinco marcos y lo que devuelve cada uno")

La consecuencia algorítmica: **la recursión gasta memoria proporcional a la profundidad**, aunque el código no cree ninguna estructura. La profundidad es la longitud de la cadena más larga de llamadas anidadas, y depende de cómo se reduce el problema. Para medirla, un decorador (capítulo 11 de *Python por dentro*) que lleve la cuenta de cuántas llamadas hay abiertas:

```python
import functools

def mide_pila(f):
    @functools.wraps(f)
    def envoltura(*args):
        envoltura.abiertas += 1
        envoltura.maxima = max(envoltura.maxima, envoltura.abiertas)
        try:
            return f(*args)
        finally:
            envoltura.abiertas -= 1
    envoltura.abiertas = envoltura.maxima = 0
    return envoltura

@mide_pila
def suma_desde(xs, i):
    """Suma de xs[i:], quitando un elemento en cada llamada."""
    return 0 if i == len(xs) else xs[i] + suma_desde(xs, i + 1)

@mide_pila
def suma_mitades(xs, lo, hi):
    """Suma de xs[lo:hi], partiendo el tramo por la mitad en cada llamada."""
    if hi - lo <= 1:
        return xs[lo] if hi > lo else 0
    medio = (lo + hi) // 2
    return suma_mitades(xs, lo, medio) + suma_mitades(xs, medio, hi)

datos = list(range(300))
print(suma_desde(datos, 0), suma_desde.maxima)  # => 44850 301
print(suma_mitades(datos, 0, len(datos)), suma_mitades.maxima)  # => 44850 10
```

Las dos hacen el mismo número de sumas, pero la primera llega a 501 llamadas abiertas (una por elemento, más la del caso base) y la segunda a 10 (`⌈log₂ 500⌉ + 1`). Con un millón de elementos, la primera necesitaría un millón de marcos; la segunda, 21. Es la diferencia entre la recursión que **quita un elemento** y la que **parte por la mitad**, y es la razón por la que mergesort o la búsqueda binaria se escriben sin problema de forma recursiva y un recorrido de una lista enlazada, no.

En CPython hay además un límite explícito: `sys.getrecursionlimit()`, 1000 por defecto. Al superarlo se lanza `RecursionError`. Desde la 3.11, las llamadas de Python a Python ya no gastan pila de C y se puede subir el límite con `sys.setrecursionlimit` sin riesgo de *segfault* en ese caso, pero cuando hay código C en medio (el codificador de `json`, `copy.deepcopy`, una comparación) la pila de C sigue mandando: el capítulo 17 de *Cómo funciona un ordenador* lo enseña con un JSON anidado. Subir el límite a ciegas no es la solución. La solución, cuando la profundidad depende de los datos, es la de la sección siguiente.

## Recursión frente a iteración

Todo algoritmo recursivo se puede escribir con un bucle y una **pila explícita**: una lista de Python donde guardas tú lo que el intérprete guardaba en sus marcos. La pila explícita vive en el *heap*, no tiene más límite que la memoria y cada entrada ocupa lo que guardas (unos bytes), no un marco entero.

```python
def suma_anidada_iterativa(x):
    total, pendientes = 0, [x]
    while pendientes:
        e = pendientes.pop()
        if isinstance(e, int):
            total += e
        else:
            pendientes.extend(e)                  # ya los sumaremos
    return total

profunda = 1
for i in range(5_000):
    profunda = [profunda, i]                      # 5.000 niveles de anidamiento

try:
    suma_anidada(profunda)
except RecursionError as error:
    print(type(error).__name__)  # => RecursionError
print(suma_anidada_iterativa(profunda))  # => 12497501
```

Con 5 000 niveles, la versión recursiva choca con el límite de 1000; la iterativa no se entera. Para la suma el orden da igual, pero si el orden importa (por ejemplo, para aplanar la lista conservando el orden de los elementos), hay que meter los hijos en la pila **al revés**, para que el primero salga antes: el ejercicio 2 lo pide.

¿Cuál conviene? Depende:

- **Recursión** cuando la profundidad está acotada por algo pequeño (un `log n`, la altura de un árbol equilibrado, el anidamiento de una gramática que controlas) y el código queda más claro. Es el caso de mergesort, quicksort bien hecho, los árboles equilibrados y la mayoría de los recorridos de este libro.
- **Iteración con pila explícita** cuando la profundidad la deciden los datos y puede ser grande: grafos (capítulo 19), listas enlazadas, árboles degenerados, y cualquier cosa que venga de fuera, como un JSON de un cliente.
- **Un bucle simple** cuando la recursión es **de cola**: la llamada recursiva es lo último que hace la función, y el resultado se devuelve tal cual (como en `mcd_euclides` escrito de forma recursiva). Muchos compiladores de otros lenguajes la convierten solos en un salto, sin gastar pila. **CPython no lo hace**, por decisión de diseño (conservar las trazas de error completas): en Python, una recursión de cola también gasta un marco por llamada, y conviene escribirla como un `while`.

## Invariantes de bucle

Un bucle que funciona con tres ejemplos puede fallar con el cuarto. Para saber que funciona siempre hace falta un argumento, y el que se usa con los bucles es el **invariante**: una afirmación sobre las variables que es verdadera **cada vez que el programa llega al principio de una vuelta**. Demostrar un bucle con un invariante tiene tres pasos, que son una inducción sobre el número de vueltas:

1. **Inicio**: el invariante es cierto antes de la primera vuelta.
2. **Mantenimiento**: si es cierto al empezar una vuelta, sigue siéndolo al empezar la siguiente.
3. **Final**: cuando el bucle termina, el invariante, junto con la condición de salida, implica lo que quieres demostrar.

El ejemplo más sencillo, el máximo de una lista no vacía. Invariante: «al empezar la vuelta `i`, `mejor` es el máximo de `xs[:i]`». Se puede escribir como un `assert`:

```python
def maximo(xs):
    mejor = xs[0]
    for i in range(1, len(xs)):
        assert mejor == max(xs[:i])               # el invariante
        if xs[i] > mejor:
            mejor = xs[i]
    return mejor

print(maximo([3, 9, 2, 9, 4]))  # => 9
```

- Inicio: con `i = 1`, `xs[:1]` es solo el primer elemento, y `mejor` es ese elemento.
- Mantenimiento: si `mejor` es el máximo de los `i` primeros, tras comparar con `xs[i]` es el máximo de los `i + 1` primeros.
- Final: el bucle acaba con `i = len(xs)`, y el máximo de `xs[:len(xs)]` es el de toda la lista.

El `assert` con `max(xs[:i])` hace el bucle cuadrático, así que no se deja en el código de producción, pero es una técnica de depuración excelente: escribir el invariante como código y ejecutarlo con muchas entradas al azar (como en el capítulo 1) encuentra justo la vuelta en que algo se estropea.

Un ejemplo con más sustancia, la ordenación por inserción del capítulo 2. Invariante: «al empezar la vuelta `i`, `a[:i]` está ordenado y contiene los mismos elementos que los `i` primeros de la lista original»:

```python
def insercion_comprobada(xs):
    a = list(xs)
    for i in range(1, len(a)):
        assert a[:i] == sorted(xs[:i])            # ordenado, y con los mismos elementos
        x, j = a[i], i - 1
        while j >= 0 and a[j] > x:
            a[j + 1] = a[j]
            j -= 1
        a[j + 1] = x
    return a

print(insercion_comprobada([5, 2, 4, 6, 1, 3]))  # => [1, 2, 3, 4, 5, 6]
```

Al terminar, con `i = len(a)`, el invariante dice que toda la lista está ordenada y es una permutación de la original: eso es exactamente «ordenar». El mantenimiento exige otro argumento sobre el `while` interno (que desplaza a la derecha los mayores que `x` y deja un hueco justo donde va `x`), y ese argumento es otro invariante. Así se demuestran los bucles anidados: de dentro afuera.

Y un tercero que ya conoces: el algoritmo de Euclides del capítulo 1. Su invariante es «`mcd(a, b)` no cambia», que es precisamente la propiedad de los divisores en la que se basaba:

```python
import math

def mcd_euclides(a, b):
    objetivo = math.gcd(a, b)                     # solo para comprobar el invariante
    while b != 0:
        assert math.gcd(a, b) == objetivo
        a, b = b, a % b
    return a                                      # mcd(a, 0) = a

print(mcd_euclides(1_071, 462))  # => 21
```

Al salir, `b = 0`, y el máximo común divisor de `a` y 0 es `a`: el invariante entrega el resultado.

Los invariantes son la herramienta principal de los capítulos de búsqueda binaria (capítulo 9, donde casi todos los errores por uno se arreglan escribiendo el invariante) y de partición en quicksort (capítulo 11). Y sirven al revisar código: si no eres capaz de decir qué es cierto al principio de cada vuelta, probablemente el autor tampoco lo sabía.

## Terminación: la variante

Un invariante demuestra que, **si** el bucle termina, el resultado es correcto. Que termina hay que demostrarlo aparte, y la herramienta es una **variante**: una cantidad entera, que nunca es negativa, y que **disminuye** en cada vuelta. Como no se puede bajar para siempre por los enteros no negativos, el bucle acaba.

En Euclides, la variante es `b`: el nuevo `b` es `a % b`, que siempre es menor que el `b` anterior, y nunca es negativo. En una función recursiva, la variante es el tamaño del problema: `n` en `potencia` (pasa a `n // 2`, que es menor si `n > 0`), la longitud del tramo en `suma_mitades`.

No siempre se encuentra. La **conjetura de Collatz** es un bucle de tres líneas: si `n` es par, divídelo entre 2; si es impar, multiplícalo por 3 y súmale 1; repite hasta llegar a 1.

```python
def pasos_collatz(n):
    pasos = 0
    while n != 1:
        n = n // 2 if n % 2 == 0 else 3 * n + 1
        pasos += 1
    return pasos

print(pasos_collatz(6), pasos_collatz(27))  # => 8 111
print(max(range(1, 10_000), key=pasos_collatz))  # => 6171
```

Con 27, el valor sube hasta 9 232 antes de bajar, y tarda 111 pasos. Nadie sabe si este bucle termina para todo `n`: está comprobado por ordenador hasta 2⁷¹ (unos 2,4 · 10²¹, según el trabajo publicado por David Barina en 2025), pero no hay demostración. Es uno de los problemas abiertos más famosos de las matemáticas, y un recordatorio de que «termina» no es una propiedad que se pueda dar por supuesta.

## Demostrar que una función recursiva es correcta

Con la inducción fuerte del capítulo 2 se demuestra que `potencia(x, n)` devuelve `xⁿ` para todo `n ≥ 0`:

- **Caso base**, `n = 0`: devuelve 1, y `x⁰ = 1`.
- **Paso**: sea `n > 0` y supón (hipótesis de inducción fuerte) que `potencia` es correcta para **todos** los valores menores que `n`. Como `n // 2 < n`, la llamada devuelve `mitad = x^(n // 2)`. Si `n` es par, `n = 2 · (n // 2)` y `mitad · mitad = x^n`. Si es impar, `n = 2 · (n // 2) + 1` y `mitad · mitad · x = xⁿ`.

Y termina porque `n` es una variante: baja en cada llamada y no puede ser negativa. Corrección y terminación, en seis líneas. Es el mismo esquema que en los bucles, con la recursión en el papel de la vuelta siguiente.

## Recurrencias: el coste de una función recursiva

Para un bucle, el coste se lee sumando vueltas (capítulo 2). Para una función recursiva, el coste con tamaño `n` depende del coste con tamaños menores, y se escribe como una **recurrencia**, una ecuación que define `T(n)` en función de `T` de valores más pequeños:

- `potencia`: una llamada con `n // 2` y trabajo constante. `T(n) = T(n/2) + 1`.
- `suma_desde`: una llamada con `n - 1` y trabajo constante. `T(n) = T(n - 1) + 1`.
- `suma_mitades`: dos llamadas con la mitad y trabajo constante. `T(n) = 2T(n/2) + 1`.
- mergesort (capítulo 11): dos llamadas con la mitad y una fusión que mueve los `n` elementos. `T(n) = 2T(n/2) + n`.

Cada una necesita además un caso base, normalmente `T(1) = 1`. Las dos primeras se resuelven desplegándolas: `T(n) = T(n/2) + 1 = T(n/4) + 2 = …`, y hay que dividir `log₂ n` veces para llegar a 1, así que `T(n) = log₂ n + 1`, Θ(log n); `T(n) = T(n - 1) + 1` da `n`, Θ(n). Para las que se ramifican hace falta algo mejor.

Cuenta los movimientos de un mergesort real, con `n` potencia de 2:

```python
movimientos = 0

def mergesort(xs):
    global movimientos
    if len(xs) <= 1:
        return list(xs)
    medio = len(xs) // 2
    izq, der = mergesort(xs[:medio]), mergesort(xs[medio:])
    res, i, j = [], 0, 0
    while i < len(izq) or j < len(der):
        if j == len(der) or (i < len(izq) and izq[i] <= der[j]):
            res.append(izq[i])
            i += 1
        else:
            res.append(der[j])
            j += 1
        movimientos += 1                          # un elemento colocado en la fusión
    return res

for k in (3, 10, 16):
    movimientos = 0
    n = 2**k
    mergesort(list(range(n, 0, -1)))
    print(n, movimientos, n * k)
```

```text
8 24 24
1024 10240 10240
65536 1048576 1048576
```

Exactamente `n · log₂ n` movimientos. La sección siguiente explica por qué, dibujando las llamadas.

## El árbol de recursión

Dibuja cada llamada como un nodo, con sus llamadas recursivas como hijos, y escribe en cada nodo el trabajo que hace **esa llamada sin contar sus hijas**. El coste total es la suma de todos los nodos, y la forma más fácil de sumarlo es **por niveles**.

![Árbol de recursión de mergesort con n = 8. En la raíz, un nodo que fusiona 8 elementos. En el segundo nivel, dos nodos de 4. En el tercero, cuatro nodos de 2. En el cuarto, ocho hojas de tamaño 1, que no fusionan nada. A la derecha de cada nivel, su trabajo total: 8 en el primero (1 × 8), 8 en el segundo (2 × 4), 8 en el tercero (4 × 2) y 0 en las hojas. Abajo, el total: 3 niveles con trabajo de 8 cada uno, 3 × 8 = 24 = n log₂ n.](figures/04-recursion-tree.svg "Árbol de recursión de mergesort: log₂ n niveles con n de trabajo cada uno")

Para mergesort con `n = 8`: la raíz fusiona 8 elementos; sus dos hijas fusionan 4 cada una, 8 en total; las cuatro nietas, 2 cada una, otra vez 8. **Cada nivel hace `n` de trabajo**, y hay `log₂ n` niveles con fusiones (en el último, las hojas, no hay nada que fusionar). Total: `n log₂ n`, justo lo que contó el programa.

El mismo dibujo resuelve cualquier recurrencia de la forma `T(n) = a · T(n/b) + f(n)`: `a` llamadas, cada una con un problema `b` veces más pequeño, y un trabajo `f(n)` en la propia llamada. En el nivel `i` (la raíz es el nivel 0):

- hay `aⁱ` nodos (cada nodo tiene `a` hijos);
- cada uno trabaja con un tamaño `n / bⁱ`, y hace `f(n / bⁱ)` de trabajo;
- así que el nivel entero cuesta `aⁱ · f(n / bⁱ)`;
- y hay `log_b n` niveles hasta que el tamaño llega a 1. En el último hay `a^(log_b n)` hojas, que, por las propiedades de los logaritmos, es lo mismo que `n^(log_b a)`.

El coste total es la suma de los niveles. Y aquí entra la suma geométrica del capítulo 2: si el coste de cada nivel es un múltiplo fijo del anterior, **la suma la decide el término más grande**, que es el primero (si los niveles se hacen más baratos al bajar) o el último (si se hacen más caros).

## El teorema maestro, sin magia

Compara el trabajo de un nivel con el del siguiente. Al bajar un nivel, el número de nodos se multiplica por `a` y el tamaño de cada uno se divide entre `b`. Si `f(n) = nᵈ` (un polinomio, que es lo habitual), el trabajo por nodo se divide entre `bᵈ`, así que **el trabajo por nivel se multiplica por `r = a / bᵈ`**. Tres casos:

1. **`r < 1`: los niveles se abaratan al bajar.** Domina la raíz: `T(n) = Θ(nᵈ)`. El trabajo de arriba es todo lo que importa.
2. **`r = 1`: todos los niveles cuestan lo mismo.** Hay `log_b n` niveles de `nᵈ`: `T(n) = Θ(nᵈ log n)`. Es el caso de mergesort (`a = 2`, `b = 2`, `d = 1`).
3. **`r > 1`: los niveles se encarecen al bajar.** Dominan las hojas: `T(n) = Θ(n^(log_b a))`. El trabajo está en el número de llamadas, no en lo que hace cada una.

![Tres diagramas de barras, uno encima de otro, con el trabajo de cada nivel de un árbol de recursión, del nivel 0 (la raíz) al nivel 5. En el primero, T(n) = 2T(n/2) + n², las barras se hacen la mitad de largas en cada nivel: domina la raíz, Θ(n²). En el segundo, T(n) = 2T(n/2) + n, todas las barras miden lo mismo: Θ(n log n). En el tercero, T(n) = 4T(n/2) + n, cada barra dobla a la anterior: dominan las hojas, Θ(n²).](figures/04-level-costs.svg "Los tres casos del teorema maestro: el trabajo se concentra arriba, se reparte o se concentra abajo")

Eso es el **teorema maestro**: no hay que memorizarlo, basta con preguntarse hacia dónde se va el trabajo en el árbol. Se puede comprobar calculando la recurrencia exacta y dividiéndola entre la solución que predice: si el cociente se estabiliza, la predicción es buena.

```python
import math
from functools import cache

def recurrencia(a, b, f):
    @cache
    def T(n):
        return 1 if n <= 1 else a * T(n // b) + f(n)
    return T

casos = [
    ("T(n/2) + 1", recurrencia(1, 2, lambda n: 1), lambda n: math.log2(n)),
    ("2T(n/2) + 1", recurrencia(2, 2, lambda n: 1), lambda n: n),
    ("2T(n/2) + n", recurrencia(2, 2, lambda n: n), lambda n: n * math.log2(n)),
    ("2T(n/2) + n²", recurrencia(2, 2, lambda n: n * n), lambda n: n * n),
    ("4T(n/2) + n", recurrencia(4, 2, lambda n: n), lambda n: n * n),
    ("3T(n/2) + n", recurrencia(3, 2, lambda n: n), lambda n: n ** math.log2(3)),
]
for nombre, T, g in casos:
    print(f"{nombre:>13}", [round(T(2**k) / g(2**k), 3) for k in (10, 20, 30)])
```

```text
   T(n/2) + 1 [1.1, 1.05, 1.033]
  2T(n/2) + 1 [1.999, 2.0, 2.0]
  2T(n/2) + n [1.1, 1.05, 1.033]
 2T(n/2) + n² [1.999, 2.0, 2.0]
  4T(n/2) + n [1.999, 2.0, 2.0]
  3T(n/2) + n [2.965, 2.999, 3.0]
```

Todos los cocientes se estabilizan en una constante (los que empiezan en 1,1 se acercan a 1 despacio, por los términos menores): las predicciones son correctas. La lista sirve de catálogo para el resto del libro:

- `T(n/2) + 1` → Θ(log n): la búsqueda binaria (capítulo 9) y la potencia rápida.
- `2T(n/2) + 1` → Θ(n): recorrer un árbol binario (capítulo 13). Muchas llamadas, poco trabajo en cada una: mandan las hojas, que son `n`.
- `2T(n/2) + n` → Θ(n log n): mergesort (capítulo 11).
- `2T(n/2) + n²` → Θ(n²): mandan la raíz y su trabajo cuadrático; partir no ayuda.
- `4T(n/2) + n` → Θ(n²): multiplicar dos números de `n` cifras partiéndolos en mitades, con cuatro productos de mitades. No mejora la multiplicación del colegio.
- `3T(n/2) + n` → Θ(n^1,585): el algoritmo de Karatsuba (capítulo 24) consigue la misma multiplicación con **tres** productos de mitades en lugar de cuatro, y baja el exponente de 2 a `log₂ 3 ≈ 1,585`. CPython lo usa para multiplicar enteros muy grandes. Reducir `a` en uno cambia el orden de crecimiento: así de sensible es el caso 3 al número de llamadas.

El teorema no cubre todo. Si la división no es en partes iguales, como `T(n) = T(n - 1) + n` (quicksort cuando el pivote es siempre el mínimo, capítulo 11), el árbol es una cadena de `n` niveles con trabajos `n, n - 1, n - 2…`, y la suma aritmética da Θ(n²). Si los trozos son desiguales pero proporcionales, como `T(n) = T(n/3) + T(2n/3) + n`, cada nivel completo sigue costando `n` y hay Θ(log n) niveles: Θ(n log n), el argumento de por qué quicksort aguanta pivotes regulares. En todos los casos, el método es el mismo: dibuja el árbol, suma por niveles.

## Cuando la recursión repite trabajo

Hay un caso en el que el árbol de recursión revela un desastre. La serie de Fibonacci del capítulo 1 se define recursivamente: `F(0) = 0`, `F(1) = 1` y `F(n) = F(n - 1) + F(n - 2)`. Escrita tal cual:

```python
llamadas = 0

def fib(n):
    global llamadas
    llamadas += 1
    return n if n < 2 else fib(n - 1) + fib(n - 2)

print(fib(20), llamadas)  # => 6765 21891
llamadas = 0
fib(25)
print(llamadas)  # => 242785
```

Para `F(20)`, casi 22 000 llamadas; para `F(25)`, un cuarto de millón: cada vez que `n` sube en 5, las llamadas se multiplican por unas once. El coste es **exponencial**, del orden de `1,618ⁿ` (1,618 es el número áureo, al que tiende el cociente entre dos números de Fibonacci seguidos). El árbol enseña por qué: `fib(n - 2)` se calcula entero dentro de `fib(n - 1)` y otra vez fuera, y lo mismo pasa con cada subárbol, a todos los niveles.

![Árbol de llamadas de fib(5), donde cada nodo fN representa la llamada fib(N). La raíz f5, destacada, llama a f4 y f3. f4 llama a f3 y f2; ese f3 llama a f2 y f1, y ese f2 a f1 y f0. El f2 hijo de f4 llama a f1 y f0. El f3 hijo de la raíz llama a f2 y f1, y su f2 a f1 y f0. Hay 15 nodos. En amarillo están las 9 llamadas que repiten un valor que ya se había calculado antes en el recorrido: el f3 de la derecha con todo su subárbol, el f2 hijo de f4 con sus dos hojas y el f1 hijo del primer f3. Solo 6 llamadas calculan un valor nuevo, de fib(5) a fib(0).](figures/04-fib-tree.svg "Las llamadas de fib(5): quince llamadas para seis valores distintos")

La solución es no calcular dos veces lo mismo: guardar cada resultado la primera vez y devolverlo directamente después. Es la **memoización**, y en Python es un decorador:

```python
from functools import cache

calculadas = 0

@cache
def fib_memo(n):
    global calculadas
    calculadas += 1
    return n if n < 2 else fib_memo(n - 1) + fib_memo(n - 2)

print(fib_memo(25), calculadas)  # => 75025 26
```

Veintiséis cálculos, uno por cada valor de 0 a 25: de exponencial a lineal. Es la puerta de entrada a la **programación dinámica** (capítulo 25), que consiste exactamente en esto: identificar los subproblemas que se repiten, resolver cada uno una vez y combinar. El árbol de recursión es la herramienta para detectarlo: si el mismo nodo aparece muchas veces, hay trabajo que memorizar.

## Resumen

- Una función recursiva tiene **caso base** y **paso recursivo**. Al escribirla, supón que la llamada con el problema más pequeño ya funciona: es la hipótesis de inducción.
- La recursión gasta pila en proporción a la **profundidad**. Quitar un elemento por llamada da profundidad `n`; partir por la mitad, `log n`. CPython limita la profundidad (1000 por defecto) y **no elimina la recursión de cola**.
- Cuando la profundidad la deciden los datos, se usa un bucle con una **pila explícita**.
- Un **invariante de bucle** es una afirmación cierta al principio de cada vuelta. Se demuestra con inicio, mantenimiento y final, y se puede escribir como `assert` para depurar. La **terminación** se demuestra con una **variante** que decrece (y a veces nadie sabe encontrarla: Collatz).
- El coste de una función recursiva es una **recurrencia**. El **árbol de recursión** la resuelve sumando por niveles.
- **Teorema maestro** para `T(n) = aT(n/b) + nᵈ`: el trabajo por nivel se multiplica por `r = a/bᵈ`. Si `r < 1` domina la raíz, Θ(nᵈ); si `r = 1`, Θ(nᵈ log n); si `r > 1`, dominan las hojas, Θ(n^(log_b a)).
- Si el árbol repite subproblemas, la recursión es exponencial; la **memoización** (`functools.cache`) lo arregla.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Resuelve con el árbol de recursión (o el teorema maestro): (a) <code>T(n) = 8T(n/2) + n²</code>; (b) <code>T(n) = 2T(n/4) + √n</code>; (c) <code>T(n) = T(n/2) + n</code>. Comprueba cada respuesta con la función <code>recurrencia</code>.</summary>

- (a) `a = 8`, `b = 2`, `d = 2`: `r = 8 / 2² = 2 > 1`, dominan las hojas: Θ(n^(log₂ 8)) = **Θ(n³)**. Es la multiplicación de matrices partiéndolas en cuatro bloques con ocho productos de bloques (el algoritmo de Strassen la hace con siete y baja a `n^2,81`).
- (b) `a = 2`, `b = 4`, `d = 1/2`: `r = 2 / 4^(1/2) = 1`, todos los niveles igual: **Θ(√n log n)**.
- (c) `a = 1`, `b = 2`, `d = 1`: `r = 1/2 < 1`, domina la raíz: **Θ(n)**. La suma `n + n/2 + n/4 + …` es menos de `2n` (la suma geométrica del capítulo 2). Es el coste medio de la selección rápida del capítulo 3 (el 12 la estudia a fondo): descarta en promedio una fracción fija de los datos en cada ronda.

```python
T = recurrencia(8, 2, lambda n: n * n)
print([round(T(2**k) / (2**k) ** 3, 3) for k in (10, 15, 20)])  # => [1.999, 2.0, 2.0]
T = recurrencia(2, 4, lambda n: math.sqrt(n))
print([round(T(4**k) / (2**k * k * 2), 3) for k in (5, 10, 15)])  # => [0.6, 0.55, 0.533]
T = recurrencia(1, 2, lambda n: n)
print([round(T(2**k) / 2**k, 3) for k in (10, 20, 30)])  # => [1.999, 2.0, 2.0]
```

En (b), con `n = 4ᵏ`, `√n = 2ᵏ` y `log₂ n = 2k`. El cociente baja despacio hacia 0,5: la parte de las hojas (`√n`, sin logaritmo) pesa cada vez menos frente a la de los niveles. Sigue siendo Θ(√n log n); las constantes y los términos menores se notan durante mucho tiempo cuando la diferencia es un logaritmo.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe <code>aplanar(x)</code>, que devuelva en una lista todos los enteros de una lista anidada <strong>en el orden en que aparecen</strong>, sin recursión (para que funcione con 100 000 niveles). ¿Cuál es su invariante?</summary>

Con una pila explícita, metiendo los hijos al revés para que el primero salga antes:

```python
def aplanar(x):
    resultado, pendientes = [], [x]
    while pendientes:
        e = pendientes.pop()
        if isinstance(e, int):
            resultado.append(e)
        else:
            pendientes.extend(reversed(e))        # el primero, arriba de la pila
    return resultado

print(aplanar([1, [2, [3, 4]], [], [[5]], 6]))  # => [1, 2, 3, 4, 5, 6]

muy_profunda = []
for i in range(100_000):
    muy_profunda = [i, muy_profunda]
print(len(aplanar(muy_profunda)), aplanar(muy_profunda)[:3])  # => 100000 [99999, 99998, 99997]
```

Invariante: «`resultado`, seguido de los enteros de los elementos de `pendientes` leídos **de la cima al fondo**, es el aplanado de `x`». Al principio, `resultado` está vacío y `pendientes` contiene solo `x`: cierto. En cada vuelta se saca la cima: si es un entero, pasa al final de `resultado`; si es una lista, se sustituye por sus elementos con el primero en la cima, y leídos de la cima al fondo dan los mismos enteros en el mismo orden. Al final, `pendientes` está vacía y `resultado` es el aplanado entero.

Sin el `reversed`, el resultado sale en otro orden (cada lista, del último elemento al primero), un error típico que el invariante detecta enseguida.
</details>

<details class="ej" markdown="1">
<summary>3. Tu API recibe hilos de comentarios en JSON, con respuestas anidadas dentro de respuestas, y una función recursiva <code>contar(comentario)</code> devuelve cuántos hay en un hilo. Un cliente envía un JSON con 50 000 niveles de anidamiento. ¿Qué pasa y cómo lo arreglas?</summary>

El primer paso, `json.loads`, sobrevive: en mis pruebas con 3.14 y 3.15, el decodificador de CPython parsea los 50 000 niveles (con 500 000 ya no: comprueba cuánta pila de C le queda y lanza `RecursionError: Stack overflow (used … kB) while decoding a JSON array…`). El que no sobrevive es `contar`: a los 1000 niveles choca con el límite de recursión y lanza `RecursionError`, que, si nadie lo captura, se convierte en un error 500. Y cualquier otro código recursivo en C por el que pase la estructura (un serializador, `copy.deepcopy`) puede agotar la pila de C del hilo. Es un ataque de denegación de servicio barato: el capítulo 17 de *Cómo funciona un ordenador* lo enseña con `json.dumps`.

El arreglo tiene dos partes:

1. **Validar en la entrada**: rechazar con un 422 cualquier hilo más profundo de lo razonable (nadie lee una conversación de 50 000 niveles). Si usas Pydantic con modelos recursivos, el anidamiento lo recorre el validador; conviene limitar el tamaño del cuerpo y comprobar la profundidad antes.
2. **No depender de la pila para recorrer datos de fuera**: contar con una pila explícita.

```python
def contar(comentario):
    total, pendientes = 0, [comentario]
    while pendientes:
        c = pendientes.pop()
        total += 1
        pendientes.extend(c.get("respuestas", []))
    return total

hilo = {"texto": "raíz", "respuestas": [{"texto": "a", "respuestas": []},
                                         {"texto": "b", "respuestas": [{"texto": "c"}]}]}
print(contar(hilo))  # => 4
```

La versión iterativa cuenta los 50 000 niveles sin problema, y su memoria es la de la pila explícita (como mucho, un elemento por comentario pendiente). Pero el primer punto sigue siendo necesario: aunque tu código aguante, aceptar estructuras arbitrariamente profundas de un cliente es invitar a que alguien encuentre el sitio de tu aplicación que no aguanta.
</details>
