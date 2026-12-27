# Programación dinámica

Divide y vencerás funciona cuando los trozos son independientes: las dos mitades de mergesort no tienen nada en común. Pero hay problemas que se descomponen en subproblemas que **se repiten**, y entonces la recursión directa resuelve lo mismo miles o millones de veces. La **programación dinámica** es la técnica para esos casos: resolver cada subproblema una sola vez, guardar el resultado y reutilizarlo. Así de simple, y así de potente: con ella se calcula la distancia de edición que hay detrás del «¿quisiste decir…?», el diff de git (capítulo 26), el orden de los joins del planificador de PostgreSQL y el alineamiento de secuencias de ADN.

El nombre no ayuda. Richard Bellman lo eligió en los años cincuenta, según contó él mismo, para que sonara bien ante un jefe que odiaba la palabra «investigación»: «programación» en el sentido de planificar (como en «programa de actos») y «dinámica» porque había etapas en el tiempo. No tiene nada que ver con programar ni con nada dinámico. En este capítulo vas a ver cómo se detectan los subproblemas repetidos, las dos formas de aprovecharlos (memoización y tabla), cómo se recupera la solución y no solo su valor, y cuatro problemas clásicos: el cambio de monedas que el voraz no sabía resolver, la mochila, la subsecuencia común más larga y la distancia de edición.

## Subproblemas que se repiten

La definición de Fibonacci es recursiva: F(0) = 0, F(1) = 1 y F(n) = F(n − 1) + F(n − 2). Traducida tal cual (*Python por dentro* la usa en el capítulo 11 para presentar `functools.cache`), y contando las llamadas:

```python
llamadas = 0

def fib(n):
    global llamadas
    llamadas += 1
    return n if n < 2 else fib(n - 1) + fib(n - 2)

def contar_llamadas(n):
    global llamadas
    llamadas = 0
    fib(n)
    return llamadas

print([contar_llamadas(n) for n in (10, 20, 30)])  # => [177, 21891, 2692537]
```

Casi 2,7 millones de llamadas para F(30), que solo depende de 31 valores distintos. El árbol de llamadas lo explica: `fib(5)` llama a `fib(4)` y a `fib(3)`, pero `fib(4)` vuelve a llamar a `fib(3)`, y cada una de ellas a `fib(2)`…

![Árbol de llamadas de fib(5). La raíz es fib(5), con hijos fib(4) y fib(3). fib(4) tiene hijos fib(3) y fib(2); fib(3) tiene hijos fib(2) y fib(1); cada fib(2) tiene hijos fib(1) y fib(0). En total hay 15 nodos. Los nodos que repiten un cálculo ya hecho están destacados: fib(3) aparece dos veces, fib(2) tres veces, fib(1) cinco veces y fib(0) tres veces. Con memoización, todo el subárbol de la segunda aparición de cada valor desaparece.](figures/25-fib-call-tree.svg "Las llamadas de fib(5): los nodos destacados repiten trabajo ya hecho")

El número de llamadas es 2·F(n + 1) − 1 (puedes demostrarlo por inducción, como en el capítulo 2: llamadas(n) = 1 + llamadas(n − 1) + llamadas(n − 2)), y F(n) crece como φⁿ con φ ≈ 1,618, la razón áurea. Es exponencial. Pero los subproblemas distintos son solo n + 1. Esa diferencia, **muchas llamadas y pocos subproblemas distintos**, es la señal de la programación dinámica. La otra condición ya la conoces del capítulo 24: la **subestructura óptima**, que la solución del problema se construya a partir de soluciones de los subproblemas.

## Memoización: recordar lo ya calculado

La primera forma de aprovecharlo es la más directa: deja la recursión como está, pero apunta cada resultado en un diccionario y, antes de calcular, mira si ya lo tienes. Se llama **memoización** (de *memo*, «nota»; no es una errata de «memorización»):

```python
def fib_memo(n, memo=None):
    if memo is None:
        memo = {}
    if n < 2:
        return n
    if n not in memo:
        memo[n] = fib_memo(n - 1, memo) + fib_memo(n - 2, memo)
    return memo[n]

print(fib_memo(90))  # => 2880067194370816120
```

Cada F(k) se calcula una vez y después se lee en O(1) de la tabla hash (capítulo 7): coste O(n). Es lo que hace `functools.cache`, que en `Lib/functools.py` es `lru_cache(maxsize=None)`: un diccionario cuya clave son los argumentos, sin límite de tamaño ni orden de uso (el proyecto del capítulo 8 y el capítulo 11 de *Python por dentro* lo abren por dentro):

```python
from functools import cache

@cache
def fib_c(n):
    return n if n < 2 else fib_c(n - 1) + fib_c(n - 2)

print(fib_c(90) == fib_memo(90), fib_c.cache_info())  # => True CacheInfo(hits=88, misses=91, maxsize=None, currsize=91)
```

91 fallos (uno por cada valor de 0 a 90) y 88 aciertos: cada `fib_c(k)` pide `fib_c(k − 1)`, que se calcula, y `fib_c(k − 2)`, que ya está.

La memoización tiene dos trampas en Python. La primera es la **profundidad**: la recursión sigue ahí, y `fib_c(3000)` en frío necesita tres mil llamadas anidadas antes de que nada esté en la caché. El límite de recursión de CPython es 1000 por defecto (`sys.getrecursionlimit()`):

```python
@cache
def fib_frio(n):
    return n if n < 2 else fib_frio(n - 1) + fib_frio(n - 2)

try:
    fib_frio(3000)
except RecursionError:
    print("RecursionError", fib_frio.cache_info().currsize)  # => RecursionError 0
```

La caché se queda **vacía**: la excepción salta en la llamada más profunda y sube por todas las demás antes de que ninguna haya guardado su resultado. Se arregla calentándola de abajo arriba (llamar a `fib_frio(500)`, luego a `fib_frio(1000)`…), pero si tienes que pensar en el orden de los subproblemas, estás a un paso de la segunda forma de hacerlo. No subas `sys.setrecursionlimit` a lo loco: la pila de C tiene un tamaño fijo y una recursión muy profunda puede tumbar el proceso en lugar de lanzar una excepción.

La segunda trampa es la **memoria**: una caché sin límite en una función de un servidor FastAPI que recibe argumentos distintos en cada petición es una fuga de memoria con buena intención. `@cache` es para funciones puras con un dominio acotado; para lo demás, `lru_cache(maxsize=…)`, el proyecto del capítulo 8.

## La tabla: de abajo arriba

La segunda forma invierte el orden: en vez de empezar por el problema grande y bajar, empieza por los subproblemas más pequeños y sube, rellenando una **tabla** en un orden en el que cada casilla solo depende de casillas ya rellenas. Sin recursión, sin límite de profundidad y, a menudo, más rápido, porque recorrer una lista es más barato que llamar a una función y buscar en un diccionario (capítulo 3):

```python
def fib_tabla(n):
    tabla = [0, 1] + [0] * (n - 1)
    for k in range(2, n + 1):
        tabla[k] = tabla[k - 1] + tabla[k - 2]
    return tabla[n]

def fib_dos(n):                      # solo hacen falta las dos últimas casillas
    a, b = 0, 1
    for _ in range(n):
        a, b = b, a + b
    return a

print(fib_tabla(3000) == fib_dos(3000), len(str(fib_dos(3000))))  # => True 627
```

`fib_dos` muestra una optimización que se repite: si cada fila de la tabla solo depende de la anterior, no hace falta guardarla entera. Es la diferencia entre O(n) y O(1) de memoria, y en la distancia de edición será la diferencia entre guardar n × m casillas o solo 2m.

¿Cuál usar? La tabla cuando el orden es evidente y vas a necesitar casi todos los subproblemas; la memoización cuando el espacio de subproblemas es grande pero solo se visitan unos pocos (como en un juego en el que la mayoría de las posiciones no se alcanzan), o cuando escribir el orden de la tabla es engorroso. Ambas hacen el mismo número de cálculos útiles.

## La receta

Todos los problemas de este capítulo se resuelven con los mismos cinco pasos. Escríbelos antes de programar:

1. **Define el subproblema** con una frase precisa y sus parámetros: «`mejor[x]` es el mínimo de monedas para pagar `x`». Es el paso difícil; si la frase es vaga, todo lo demás falla.
2. **Escribe la recurrencia**: cómo se obtiene un subproblema a partir de otros más pequeños. Suele ser «la mejor de unas cuantas opciones», y cada opción corresponde a una decisión (qué moneda pongo la última, si cojo este objeto o no).
3. **Los casos base**: los subproblemas que se responden sin recurrencia.
4. **El orden**: uno en el que cada subproblema se calcule después de aquellos de los que depende.
5. **La reconstrucción**: el valor óptimo casi nunca basta; quieres las monedas, los objetos, las operaciones. Guarda qué decisión ganó en cada casilla, o recórrela al revés.

El coste es siempre «número de subproblemas × trabajo por subproblema». Con eso calculas el coste antes de escribir una línea.

## El cambio de monedas, por fin bien

En el capítulo 24, el voraz daba 6 = 4 + 1 + 1 con monedas de 1, 3 y 4. La receta: `mejor[x]` es el mínimo de monedas para pagar `x`; la última moneda es alguna `m`, y lo que queda es pagar `x − m` de la mejor manera, así que `mejor[x] = 1 + min(mejor[x − m])` sobre las monedas que caben; `mejor[0] = 0`; se rellena de 0 hacia arriba. Para reconstruir, guarda en `ultima[x]` qué moneda ganó:

```python
def cambio_minimo(cantidad, monedas):
    INF = float("inf")
    mejor = [0] + [INF] * cantidad
    ultima = [None] * (cantidad + 1)
    for x in range(1, cantidad + 1):
        for m in monedas:
            if m <= x and mejor[x - m] + 1 < mejor[x]:
                mejor[x], ultima[x] = mejor[x - m] + 1, m
    if mejor[cantidad] == INF:
        return None                        # no se puede pagar
    usadas = []
    while cantidad > 0:                    # reconstrucción: sigue las decisiones
        usadas.append(ultima[cantidad])
        cantidad -= ultima[cantidad]
    return usadas

print(cambio_minimo(6, [1, 3, 4]), cambio_minimo(48, [1, 3, 6, 12, 24, 30]))  # => [3, 3] [24, 24]
print(cambio_minimo(7, [2, 4]))  # => None
```

Coste: `cantidad × len(monedas)` casillas-decisión. Para 2,89 € con euros, 289 × 8 = 2312 operaciones, una tontería. Pero fíjate en algo que volverá en el capítulo 28: el coste depende del **valor** de la cantidad, no de cuántas cifras tiene. Pagar mil millones de céntimos con esta tabla son ocho mil millones de pasos.

## La mochila 0/1

Tienes una mochila que aguanta un peso máximo y objetos con peso y valor; cada objeto se lleva entero o no se lleva. ¿Qué subconjunto da más valor sin pasarse? El nombre es de excursionista, pero el problema es de ingeniero: qué tareas meter en un *sprint* de 7 puntos, qué respuestas cachear en 7 MB de memoria, qué anuncios meter en un hueco de 7 segundos.

Con cuatro objetos de (peso, valor) = (1, 1), (3, 4), (4, 5) y (5, 7) y capacidad 7, el voraz del capítulo 24 (lo que más vale por kilo primero) coge el de peso 5 (1,4 por kilo) y luego el de peso 1: valor 8. Pero (3, 4) + (4, 5) pesan 7 y valen 9.

La receta: `t[i][c]` es el mejor valor usando solo los primeros `i` objetos con capacidad `c`. Para el objeto `i`, hay dos decisiones: **no cogerlo** (vale `t[i − 1][c]`) o **cogerlo**, si cabe (vale `t[i − 1][c − peso] + valor`). La tabla tiene una fila por objeto y una columna por capacidad:

```python
def mochila(objetos, capacidad):
    t = [[0] * (capacidad + 1)]
    for peso, valor in objetos:
        previa = t[-1]
        fila = list(previa)                              # no coger el objeto
        for c in range(peso, capacidad + 1):
            fila[c] = max(previa[c], previa[c - peso] + valor)   # cogerlo
        t.append(fila)
    # reconstrucción: si la casilla cambió respecto a la fila de arriba, se cogió
    elegidos, c = [], capacidad
    for i in range(len(objetos), 0, -1):
        if t[i][c] != t[i - 1][c]:
            elegidos.append(objetos[i - 1])
            c -= objetos[i - 1][0]
    return t[-1][capacidad], elegidos[::-1], t

OBJETOS = [(1, 1), (3, 4), (4, 5), (5, 7)]
valor, elegidos, tabla = mochila(OBJETOS, 7)
print(valor, elegidos)  # => 9 [(3, 4), (4, 5)]
print(tabla[-1])  # => [0, 1, 1, 4, 5, 7, 8, 9]
```

![Tabla de programación dinámica de la mochila con capacidad 7 y cuatro objetos de (peso, valor) (1, 1), (3, 4), (4, 5) y (5, 7). Las columnas son las capacidades de 0 a 7 y las filas, los objetos considerados. Fila 0 (ningún objeto): todo ceros. Fila (1, 1): 0 1 1 1 1 1 1 1. Fila (3, 4): 0 1 1 4 5 5 5 5. Fila (4, 5): 0 1 1 4 5 6 6 9. Fila (5, 7): 0 1 1 4 5 7 8 9. Están destacadas las casillas del camino de reconstrucción: la de la última fila en capacidad 7 (9), que es igual a la de arriba, así que el objeto (5, 7) no se coge; la de la fila (4, 5) en capacidad 7 (9), distinta de la de arriba (5), así que se coge y se pasa a capacidad 3; la de la fila (3, 4) en capacidad 3 (4), distinta de la de arriba (1), así que se coge y se pasa a capacidad 0.](figures/25-knapsack-table.svg "La tabla de la mochila: la reconstrucción sube desde la esquina y cambia de columna cada vez que el valor cambia respecto a la fila de arriba")

La tabla tiene (n + 1) × (C + 1) casillas y cada una se calcula en O(1): O(n·C). Como cada fila solo depende de la anterior, se puede hacer con una sola lista de C + 1 posiciones si recorres las capacidades **de mayor a menor**; de menor a mayor, la casilla `c − peso` ya estaría actualizada con el objeto actual y lo estarías cogiendo dos veces (eso resuelve otro problema, la mochila con objetos ilimitados). El precio de ahorrar memoria es perder la reconstrucción sencilla. Y la advertencia del cambio de monedas vale aquí también: O(n·C) es polinómico en C, que es un **número**, no en el tamaño de la entrada; con pesos en gramos y una capacidad de 10⁹ la tabla no cabe en ninguna memoria. El capítulo 28 explica por qué no se conoce nada fundamentalmente mejor.

## La subsecuencia común más larga

Una **subsecuencia** de una cadena se obtiene quitando elementos sin cambiar el orden de los que quedan: `ACE` es subsecuencia de `ABCDE`. La **subsecuencia común más larga** (LCS, *longest common subsequence*) de dos secuencias es la más larga que es subsecuencia de las dos. Si las secuencias son las líneas de dos versiones de un fichero, la LCS son las líneas que no han cambiado, y todo lo demás son líneas borradas o añadidas: es el corazón de cualquier `diff`.

`L[i][j]` es la longitud de la LCS de los primeros `i` elementos de `a` y los primeros `j` de `b`. Mira los últimos elementos, `a[i − 1]` y `b[j − 1]`:

- Si son **iguales**, forman parte de una LCS: `L[i][j] = L[i − 1][j − 1] + 1`.
- Si **no**, al menos uno de los dos sobra: `L[i][j] = max(L[i − 1][j], L[i][j − 1])`.
- Con una secuencia vacía, la LCS es vacía: `L[0][j] = L[i][0] = 0`.

```python
def lcs(a, b):
    L = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]
    for i in range(1, len(a) + 1):
        for j in range(1, len(b) + 1):
            if a[i - 1] == b[j - 1]:
                L[i][j] = L[i - 1][j - 1] + 1
            else:
                L[i][j] = max(L[i - 1][j], L[i][j - 1])
    comun, i, j = [], len(a), len(b)           # reconstrucción desde la esquina
    while i > 0 and j > 0:
        if a[i - 1] == b[j - 1]:
            comun.append(a[i - 1])
            i, j = i - 1, j - 1
        elif L[i - 1][j] >= L[i][j - 1]:
            i -= 1
        else:
            j -= 1
    return comun[::-1]

print("".join(lcs("ABCBDAB", "BDCABA")))  # => BCBA
v1 = ["import os", "def main():", "    print('hola')", "main()"]
v2 = ["import os", "import sys", "def main():", "    print('adiós')", "main()"]
print(lcs(v1, v2))  # => ['import os', 'def main():', 'main()']
```

Para `ABCBDAB` y `BDCABA` hay varias LCS de longitud 4 (`BCBA`, `BDAB`, `BCAB`); cuál sale depende de cómo se desempata al reconstruir. Con las dos versiones del programa, las líneas comunes son tres: se ha añadido `import sys` y se ha cambiado el `print`, que en un diff sale como una línea borrada y otra añadida. El coste es O(n·m) en tiempo y memoria: para dos ficheros de 10 000 líneas, cien millones de casillas. Eso es inaceptable para git, y es justo lo que resuelve el algoritmo de Myers del capítulo 26, que encuentra el mismo resultado mirando solo una franja de la tabla alrededor de la diagonal.

## La distancia de edición

¿Cuántas operaciones de una letra (insertar, borrar o sustituir) hacen falta para convertir una palabra en otra? Es la **distancia de Levenshtein** (1965), y es lo que hay detrás de las sugerencias de un corrector ortográfico, de la búsqueda tolerante a erratas y del «quizá quisiste decir» de muchas herramientas de línea de órdenes.

`D[i][j]` es la distancia entre los primeros `i` caracteres de `a` y los primeros `j` de `b`. Para el último carácter hay tres decisiones:

- **borrar** `a[i − 1]`: `D[i − 1][j] + 1`;
- **insertar** `b[j − 1]`: `D[i][j − 1] + 1`;
- **sustituir** `a[i − 1]` por `b[j − 1]` (gratis si ya son iguales): `D[i − 1][j − 1] + (a[i − 1] != b[j − 1])`.

Los casos base son las distancias a la cadena vacía: `D[i][0] = i` (borrarlo todo) y `D[0][j] = j` (insertarlo todo).

```python
def edicion(a, b):
    D = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]
    for i in range(len(a) + 1):
        D[i][0] = i
    for j in range(len(b) + 1):
        D[0][j] = j
    for i in range(1, len(a) + 1):
        for j in range(1, len(b) + 1):
            D[i][j] = min(D[i - 1][j] + 1, D[i][j - 1] + 1,
                          D[i - 1][j - 1] + (a[i - 1] != b[j - 1]))
    return D

def operaciones(a, b, D):
    ops, i, j = [], len(a), len(b)
    while i > 0 or j > 0:
        if i > 0 and j > 0 and D[i][j] == D[i - 1][j - 1] + (a[i - 1] != b[j - 1]):
            if a[i - 1] != b[j - 1]:
                ops.append(f"cambiar {a[i - 1]} por {b[j - 1]}")
            i, j = i - 1, j - 1
        elif i > 0 and D[i][j] == D[i - 1][j] + 1:
            ops.append(f"borrar {a[i - 1]}")
            i -= 1
        else:
            ops.append(f"insertar {b[j - 1]}")
            j -= 1
    return ops[::-1]

D = edicion("casa", "cosas")
print(D[-1][-1], operaciones("casa", "cosas", D))  # => 2 ['cambiar a por o', 'insertar s']
print(edicion("intención", "ejecución")[-1][-1], edicion("kitten", "sitting")[-1][-1])  # => 5 3
```

![Tabla de la distancia de edición entre casa (filas) y cosas (columnas). La fila de cabecera es la cadena vacía seguida de c, o, s, a, s, y la columna de cabecera, la cadena vacía seguida de c, a, s, a. Fila vacía: 0 1 2 3 4 5. Fila c: 1 0 1 2 3 4. Fila a: 2 1 1 2 2 3. Fila s: 3 2 2 1 2 2. Fila a: 4 3 3 2 1 2. Está destacado el camino de reconstrucción desde la esquina inferior derecha (2): un paso a la izquierda, que es insertar la s final, hasta el 1 de la fila a y columna a; luego en diagonal por a = a (1), s = s (1), a frente a o, que es una sustitución (de 0 a 1), y c = c (0), hasta el 0 de la esquina superior izquierda.](figures/25-edit-distance-table.svg "Distancia de edición de casa a cosas: las diagonales sin cambio de valor son letras que coinciden")

La tabla de `casa` y `cosas` se lee así: cada paso en diagonal consume una letra de cada palabra (gratis si coinciden, un cambio si no), cada paso vertical borra una letra de `casa` y cada paso horizontal inserta una de `cosas`. El camino de la figura es «c igual, cambiar a por o, s igual, a igual, insertar s».

Como cada fila solo depende de la anterior, bastan dos filas, O(min(n, m)) de memoria, si solo quieres la distancia. Y si solo te interesa saber si la distancia es menor que un umbral pequeño `k` (lo habitual al sugerir correcciones: nadie quiere sugerencias a distancia 6), basta rellenar la franja de anchura 2k + 1 alrededor de la diagonal, porque cualquier casilla más lejos ya vale más de `k`. Es la misma idea, llevada al extremo, que usa Myers.

Un apunte sobre la biblioteca estándar: `difflib.get_close_matches` también sugiere palabras parecidas, pero no usa Levenshtein, sino la medida `ratio()` de `SequenceMatcher`, basada en bloques comunes (el capítulo 26 la compara con Myers). Dan resultados parecidos y no idénticos: si tu aplicación promete «a una errata de distancia», calcula la distancia de verdad.

## Reconocer un problema de programación dinámica

Con la práctica, las señales se vuelven familiares:

- Te piden **el mejor** (mínimo, máximo, más largo) o **cuántas formas** hay de algo, no todas las soluciones.
- La solución se construye con una **secuencia de decisiones**, y después de cada una queda un problema del mismo tipo, más pequeño.
- Una recursión directa haría trabajo **exponencial**, pero los subproblemas distintos, identificados por unos pocos números (una posición, una capacidad, un par de índices), son **polinómicos**.

Y algunas trampas. La subestructura óptima no se cumple siempre: el camino **más corto** entre dos vértices está hecho de caminos más cortos, pero el camino simple **más largo** no está hecho de caminos simples más largos, porque los dos trozos pueden pisar los mismos vértices; para él no hay recurrencia útil (es uno de los problemas difíciles del capítulo 28). Y si el subproblema necesita recordar **qué** elementos has usado, y no solo cuántos, los subproblemas distintos son subconjuntos, 2ⁿ, y la tabla es exponencial aunque sea mejor que n!; el capítulo 28 lo usa con el viajante.

La técnica está en más sitios de los que parece. El planificador de PostgreSQL elige el orden de los joins con programación dinámica sobre subconjuntos de tablas hasta un límite y pasa a un algoritmo genético por encima de 12 (capítulo 12 de *Bases de datos relacionales por dentro*), precisamente porque la tabla de subconjuntos explota. TeX parte los párrafos en líneas minimizando un coste con programación dinámica (el algoritmo de Knuth y Plass), mientras que `textwrap` de Python mete en cada línea todas las palabras que caben, un voraz; por eso los párrafos de TeX tienen menos líneas muy flojas. El alineamiento de secuencias biológicas (Needleman-Wunsch, 1970) es una distancia de edición con costes distintos para cada sustitución. Y los compiladores eligen instrucciones para un árbol de expresiones (el del capítulo 18 de *Cómo funciona un ordenador*) con una tabla de mejores costes por subárbol.

## Resumen

- La **programación dinámica** sirve cuando un problema tiene **subestructura óptima** y sus subproblemas **se repiten**: resuelve cada uno una vez y guarda el resultado.
- `fib` recursivo hace 2·F(n + 1) − 1 llamadas (2,7 millones para n = 30) con solo n + 1 subproblemas distintos.
- **Memoización**: la recursión de siempre con un diccionario delante (`functools.cache`). Cuidado con la profundidad (el límite de 1000 y la caché que se queda vacía tras el `RecursionError`) y con la memoria sin límite.
- **Tabla**: de los subproblemas pequeños a los grandes, sin recursión; si cada fila depende solo de la anterior, basta guardar dos.
- La receta: subproblema con una frase precisa, recurrencia, casos base, orden y **reconstrucción**. El coste es subproblemas × trabajo por subproblema.
- El cambio de monedas y la mochila 0/1 se resuelven en O(n·C), polinómico en el **valor** C, no en su número de cifras.
- La **LCS** da las líneas comunes de dos ficheros y la **distancia de edición**, las operaciones mínimas entre dos cadenas; las dos cuestan O(n·m) con la tabla completa.
- Señales: «el mejor» o «cuántas formas», decisiones en secuencia, subproblemas identificados por pocos números.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Dijkstra (capítulo 20) aprovecha que un camino más corto está hecho de caminos más cortos. ¿Por qué no sirve el mismo razonamiento para el camino simple más largo? Busca un grafo pequeño que lo muestre.</summary>

En un grafo no dirigido con las aristas A–B, B–C y A–C (un triángulo), el camino simple más largo de A a C es A, B, C (dos aristas). Si la subestructura óptima se cumpliera, su trozo de A a B debería ser el camino simple más largo de A a B. Pero el más largo de A a B es A, C, B, también de dos aristas, y no se puede pegar con el trozo B–C, porque pasaría dos veces por C y dejaría de ser simple.

La diferencia con el camino más corto: si un camino más corto de A a C pasa por B, su trozo de A a B **tiene que** ser un camino más corto de A a B (si hubiera uno más corto, lo cambiarías y el total mejoraría), y los dos trozos nunca necesitan repetir vértices, porque repetir solo alarga. En el más largo, los subproblemas no son independientes: lo que usa un trozo restringe al otro. Para resolverlo habría que recordar qué vértices se han usado, y eso son subconjuntos: 2ⁿ subproblemas. Es un problema NP-difícil (capítulo 28). En un grafo **acíclico**, en cambio, no hay forma de repetir vértices y el más largo se resuelve con una tabla en orden topológico (capítulo 22): es el «camino crítico» de la planificación de proyectos.
</details>

<details class="ej" markdown="1">
<summary>2. ¿De cuántas formas se puede pagar 1 € (100 céntimos) con monedas de euro, sin importar el orden? Escribe la tabla y explica por qué el orden de los dos bucles cambia lo que cuentas.</summary>

`formas[x]` es el número de formas de pagar `x` con las monedas consideradas hasta ahora. Se recorren las **monedas por fuera**: al añadir la moneda `m`, cada forma de pagar `x` o no usa `m` (ya contada) o usa al menos una `m` y el resto es una forma de pagar `x − m` con monedas hasta `m`:

```python
def formas_de_pagar(cantidad, monedas):
    formas = [1] + [0] * cantidad          # una forma de pagar 0: no dar nada
    for m in monedas:                      # monedas por fuera: combinaciones
        for x in range(m, cantidad + 1):
            formas[x] += formas[x - m]
    return formas[cantidad]

def secuencias_de_pago(cantidad, monedas):
    formas = [1] + [0] * cantidad
    for x in range(1, cantidad + 1):       # cantidades por fuera: secuencias
        formas[x] = sum(formas[x - m] for m in monedas if m <= x)
    return formas[cantidad]

print(formas_de_pagar(100, [1, 2, 5, 10, 20, 50, 100]))  # => 4563
print(formas_de_pagar(5, [1, 2, 5]), secuencias_de_pago(5, [1, 2, 5]))  # => 4 9
```

Con las monedas por fuera, cada combinación se cuenta una sola vez, con sus monedas en un orden fijo (primero las pequeñas): 5 = 5, 2 + 2 + 1, 2 + 1 + 1 + 1, 1 + 1 + 1 + 1 + 1, cuatro formas. Con las cantidades por fuera, `formas[x]` suma «la última moneda es `m`» para cada `m`, así que cuenta secuencias: 2 + 2 + 1, 2 + 1 + 2 y 1 + 2 + 2 son tres distintas, y salen 9. Los dos programas son correctos; resuelven problemas distintos, y la frase del paso 1 de la receta es la que dice cuál quieres.
</details>

<details class="ej" markdown="1">
<summary>3. `textwrap.wrap` mete en cada línea todas las palabras que caben. Escribe un partidor de párrafos que minimice la suma de los cuadrados de los espacios sobrantes de cada línea (salvo la última) y compáralo con el voraz.</summary>

`coste[i]` es el mejor coste de colocar las palabras desde la `i` hasta el final. Para la línea que empieza en `i`, se prueba cada final `j` posible mientras quepa; si es la última línea, no paga nada:

```python
import textwrap

def partir(palabras, ancho):
    n = len(palabras)
    coste, corte = [0] * (n + 1), [n] * (n + 1)
    for i in range(n - 1, -1, -1):
        coste[i], largo = float("inf"), -1
        for j in range(i, n):
            largo += len(palabras[j]) + 1          # palabras i..j con espacios
            if largo > ancho:
                break
            sobra = 0 if j == n - 1 else (ancho - largo) ** 2
            if sobra + coste[j + 1] < coste[i]:
                coste[i], corte[i] = sobra + coste[j + 1], j + 1
    lineas, i = [], 0
    while i < n:
        lineas.append(" ".join(palabras[i:corte[i]]))
        i = corte[i]
    return lineas

def penalizacion(lineas, ancho):
    return sum((ancho - len(l)) ** 2 for l in lineas[:-1])

texto = "aaa bb cc ddddd"
voraz = textwrap.wrap(texto, 6)
optimo = partir(texto.split(), 6)
print(voraz, penalizacion(voraz, 6))  # => ['aaa bb', 'cc', 'ddddd'] 16
print(optimo, penalizacion(optimo, 6))  # => ['aaa', 'bb cc', 'ddddd'] 10
```

El voraz llena la primera línea del todo y deja la segunda con cuatro huecos (16); el óptimo reparte: tres huecos y uno (9 + 1 = 10). El cuadrado es lo que hace preferible repartir el espacio. El coste es O(n·w), con `w` el número de palabras que caben en una línea, porque el bucle interior se corta al llenarse. Es, en pequeño, el algoritmo de Knuth y Plass de TeX, que además estira y encoge espacios y penaliza guiones. En una web no lo vas a reimplementar (CSS tiene `text-wrap: pretty` en los navegadores que lo admiten), pero es un buen ejemplo de una decisión local, «llena esta línea», que estropea las siguientes.
</details>
