# Problemas difíciles

Durante todo el libro, cada problema ha acabado teniendo un algoritmo eficiente: ordenar en O(n log n), buscar en O(log n), caminos mínimos en O((n + m) log n), la distancia de edición en O(n·m). Es fácil sacar la conclusión de que todo problema tiene un algoritmo rápido y que solo hay que dar con él. No es así. Hay problemas, y muchos aparecen en el trabajo diario disfrazados de otra cosa, para los que nadie conoce un algoritmo que no tarde un tiempo exponencial en el peor caso, y casi todo el mundo cree que no existe.

Este capítulo cierra el libro con esa frontera. Vas a ver qué significa que un problema sea «difícil» con un poco de precisión (P, NP, reducciones y NP-completitud, sin el formalismo de las máquinas de Turing), por qué la mochila del capítulo 25 no contradice nada de esto, cómo reconocer un problema difícil cuando te lo encuentras en una tarea de *backend*, y qué hacer entonces, que es lo importante: acotar la fuerza bruta, usar programación dinámica exponencial pero mejor, aproximar con garantías, buscar localmente o dárselo a un *solver* SAT.

## Polinómico frente a exponencial

La frontera que importa no es entre O(n) y O(n²), sino entre los costes **polinómicos** (n, n², n³…, cualquier potencia fija de n) y los **exponenciales** (2ⁿ, n!). Con mil millones de operaciones por segundo, una cifra razonable para un núcleo moderno con operaciones sencillas:

```python
import math

def segundos(operaciones):
    return operaciones / 1e9

print([round(segundos(n ** 3), 3) for n in (10, 100, 1000)])  # => [0.0, 0.001, 1.0]
print(round(segundos(2 ** 40) / 60, 1), round(segundos(2 ** 60) / (3600 * 24 * 365)))  # => 18.3 37
print(f"{segundos(math.factorial(25)) / (3600 * 24 * 365):.1e}")  # => 4.9e+08
```

n³ con mil elementos es un segundo. 2⁴⁰ son 18 minutos, 2⁶⁰ son 37 años y 25! son quinientos millones de años. Y la diferencia no se arregla con hardware: si un ordenador mil veces más rápido te deja resolver un problema O(n³) con n diez veces mayor, en uno de O(2ⁿ) solo te deja sumar 10 a n (2¹⁰ ≈ 1000). Es la lección del capítulo 1 llevada al extremo.

Por eso, en teoría de la complejidad, «eficiente» significa **polinómico**, aunque un O(n¹⁰⁰) no tenga nada de eficiente en la práctica. La razón es que la clase de los problemas polinómicos es robusta: no cambia si cambias de lenguaje de programación o de modelo de máquina razonable, y componer algoritmos polinómicos da otro polinómico.

## Encontrar frente a comprobar

Para hablar con precisión, la teoría se limita a **problemas de decisión**, los que se responden con sí o no: «¿hay un camino de A a B de longitud menor que 100?» en lugar de «¿cuál es el camino más corto?». No se pierde mucho: si sabes responder la versión de decisión, sueles poder encontrar el óptimo con una búsqueda binaria sobre el umbral (capítulo 9).

- **P** es la clase de los problemas de decisión que se resuelven en tiempo polinómico. Ordenar, caminos mínimos, árboles de expansión mínima, la LCS: todo lo del libro hasta ahora.
- **NP** es la clase de los problemas cuyas respuestas «sí» se pueden **comprobar** en tiempo polinómico si alguien te da una prueba (un **certificado**). «¿Tiene este sudoku solución?» está en NP: si alguien te da el sudoku resuelto, compruebas filas, columnas y cajas en un momento. Encontrar la solución es otra historia.

El ejemplo central es **SAT**: dada una fórmula lógica con variables verdadero/falso, ¿hay alguna asignación que la haga verdadera? Se suele escribir en **forma normal conjuntiva**: una lista de **cláusulas**, cada una un «o» de literales (una variable o su negación), y la fórmula es el «y» de todas las cláusulas. Con la convención del formato DIMACS que usan los *solvers*, la variable 3 es `3` y su negación es `-3`:

```python
from itertools import product

# (x1 o x2) y (no x1 o x3) y (no x2 o no x3) y (x2 o x3)
FORMULA = [[1, 2], [-1, 3], [-2, -3], [2, 3]]

def satisface(formula, asignacion):          # comprobar: lineal en el tamaño
    return all(any(asignacion[abs(l)] == (l > 0) for l in clausula) for clausula in formula)

def sat_fuerza_bruta(formula, n):            # encontrar: 2ⁿ asignaciones
    probadas = 0
    for valores in product([False, True], repeat=n):
        probadas += 1
        asignacion = dict(zip(range(1, n + 1), valores))
        if satisface(formula, asignacion):
            return asignacion, probadas
    return None, probadas

print(sat_fuerza_bruta(FORMULA, 3))  # => ({1: False, 2: True, 3: False}, 3)
print(satisface(FORMULA, {1: True, 2: False, 3: True}))  # => True
```

Comprobar una asignación recorre la fórmula una vez. Encontrar una puede requerir probar las 2ⁿ: con 3 variables da igual; con las cientos de miles de variables de los problemas industriales, no.

Todo problema de P está en NP (si puedes resolverlo, no necesitas certificado). La pregunta abierta más famosa de la informática es si **P = NP**: si todo lo que se comprueba deprisa se puede también encontrar deprisa. Casi nadie lo cree, nadie ha sabido demostrarlo en más de cincuenta años, y el Instituto Clay ofrece desde el año 2000 un millón de dólares por la respuesta. La intuición de que encontrar es más difícil que comprobar (resolver un sudoku frente a corregirlo, escribir una demostración frente a leerla) es justo lo que nadie sabe convertir en teorema.

![Diagrama de conjuntos bajo la suposición de que P es distinto de NP. Un óvalo grande rotulado NP contiene a la izquierda un óvalo menor, P, con ejemplos: ordenar, caminos mínimos, LCS. A la derecha, dentro de NP y fuera de P, una región rotulada NP-completos con SAT, 3-SAT, coloreado, mochila (decisión) y viajante (decisión). Esa región se prolonga fuera de NP en una zona más amplia rotulada NP-difíciles, que también contiene problemas de optimización como el viajante (optimización) y problemas no decidibles como el de la parada. Una nota indica que, si P fuera igual a NP, los óvalos P, NP y NP-completos coincidirían.](figures/28-complexity-classes.svg "El mapa que casi todo el mundo cree correcto: P dentro de NP, y los NP-completos como los más difíciles de NP")

## Reducciones: «si supiera resolver esto…»

La herramienta para comparar la dificultad de dos problemas es la **reducción**. Reducir el problema A al problema B es transformar, en tiempo polinómico, cualquier caso de A en un caso de B con la misma respuesta. Si existe esa transformación, B es **al menos tan difícil como A**: un algoritmo rápido para B daría uno rápido para A (transformas y resuelves).

Una reducción sencilla entre tres problemas de grafos. En un grafo no dirigido:

- un **conjunto independiente** es un conjunto de vértices sin aristas entre ellos (personas que se pueden sentar juntas porque ninguna se lleva mal con otra);
- una **cobertura de vértices** es un conjunto de vértices que toca todas las aristas (en qué cruces poner cámaras para vigilar todas las calles);
- una **clique** es un conjunto de vértices todos unidos entre sí.

S es independiente si y solo si los demás vértices, V − S, forman una cobertura: si una arista no tocara V − S, sus dos extremos estarían en S, y S no sería independiente. Y S es independiente en G si y solo si es una clique en el **complementario** de G (el grafo con las aristas que G no tiene). Tres problemas que parecen distintos son el mismo, con la misma dificultad:

```python
from itertools import combinations

def es_independiente(aristas, s):
    return not any(u in s and v in s for u, v in aristas)

def max_independiente(n, aristas):           # fuerza bruta: de mayor a menor
    for k in range(n, -1, -1):
        for s in combinations(range(n), k):
            if es_independiente(aristas, set(s)):
                return set(s)

def min_cobertura(n, aristas):
    return set(range(n)) - max_independiente(n, aristas)

def max_clique(n, aristas):
    presentes = {frozenset(a) for a in aristas}
    complementario = [(u, v) for u, v in combinations(range(n), 2)
                      if frozenset((u, v)) not in presentes]
    return max_independiente(n, complementario)

G = [(0, 1), (0, 2), (1, 2), (1, 3), (2, 4), (3, 4), (3, 5), (4, 5)]
print(max_independiente(6, G), min_cobertura(6, G), max_clique(6, G))  # => {0, 3} {1, 2, 4, 5} {0, 1, 2}
```

La reducción tiene sentido: el problema que **sabes** que es difícil se transforma **en** el que quieres clasificar. Al revés no demuestra nada: reducir tu problema a SAT solo dice que tu problema no es más difícil que SAT, cosa que vale también para ordenar una lista.

## NP-completo: los más difíciles de NP

En 1971, Stephen Cook demostró (y Leonid Levin, de forma independiente, en la Unión Soviética) que **cualquier** problema de NP se puede reducir a SAT. La idea, sin los detalles: si un problema está en NP, hay un programa que comprueba certificados en tiempo polinómico, y la ejecución de ese programa, paso a paso y bit a bit, se puede describir con una fórmula lógica enorme pero polinómica, que es satisfacible justo cuando existe un certificado que el programa acepta. SAT es, por tanto, al menos tan difícil como todo NP. Un problema con esas dos propiedades (está en NP y todo NP se reduce a él) se llama **NP-completo**.

Una vez que tienes uno, los demás salen por reducción: si SAT se reduce a tu problema X, y X está en NP, X es NP-completo, porque todo NP se reduce a SAT y SAT a X. En 1972, Richard Karp publicó una lista de 21 problemas NP-completos con sus reducciones encadenadas, y desde entonces se han catalogado miles. Si cualquiera de ellos tuviera un algoritmo polinómico, todos lo tendrían, y P sería igual a NP.

![Diagrama de reducciones entre problemas NP-completos. En la raíz, SAT, con una flecha a 3-SAT. De 3-SAT salen flechas a conjunto independiente, a coloreado con 3 colores, a ciclo hamiltoniano y a suma de subconjuntos. De conjunto independiente salen flechas a cobertura de vértices y a clique. De ciclo hamiltoniano sale una flecha al viajante (decisión). De suma de subconjuntos, una flecha a la mochila (decisión). Una flecha discontinua de todo NP a SAT representa el teorema de Cook y Levin.](figures/28-reductions.svg "Una parte del árbol de reducciones: una flecha de A a B significa que A se reduce a B, así que B es al menos tan difícil como A")

Los problemas **NP-difíciles** son los que cumplen la segunda condición pero no necesariamente la primera: al menos tan difíciles como todo NP, estén o no en NP. Las versiones de optimización («¿cuál es la ruta más corta que visita todas las ciudades?») son NP-difíciles: no son de decisión, y no está claro cómo comprobar deprisa que una ruta es **la** más corta. Y hay problemas aún peores: el de la parada (decidir si un programa termina) no tiene ningún algoritmo, rápido o lento.

Algunos problemas NP-completos con los que te puedes cruzar: **3-SAT** (SAT con cláusulas de tres literales), **coloreado de grafos** con k colores (horarios, asignación de registros en un compilador), **ciclo hamiltoniano** y el **viajante** (rutas de reparto), **suma de subconjuntos** y la **mochila** (elegir qué cabe), **empaquetado en cajas** (*bin packing*: contenedores, máquinas virtuales en servidores), **cobertura de conjuntos** (elegir el mínimo de servidores, pruebas o proveedores que lo cubren todo) y la **planificación** de trabajos con dependencias en varias máquinas.

## La mochila, ¿no era fácil?

En el capítulo 25 resolviste la mochila 0/1 en O(n·C), y en esta sección aparece como NP-completa. No hay contradicción, y entender por qué aclara qué significa «polinómico». El coste se mide respecto al **tamaño de la entrada**, el número de bits que hace falta para escribirla. La capacidad C se escribe con unos log₂ C bits, así que O(n·C) es O(n·2^(bits de C)): **exponencial** en el tamaño de la entrada. Un algoritmo así se llama **pseudopolinómico**: rápido mientras los números sean pequeños.

```python
def celdas_mochila(n, capacidad):
    return n * (capacidad + 1)

print([f"{celdas_mochila(100, 2 ** bits - 1):.0e}" for bits in (10, 20, 30, 40)])  # => ['1e+05', '1e+08', '1e+11', '1e+14']
```

Con 100 objetos y una capacidad de 10 bits, cien mil casillas; de 40 bits, cien billones.

Cada bit más en la capacidad dobla la tabla. Con pesos en kilos y una capacidad de 1000, la programación dinámica es perfecta. Con pesos en gramos de cifras grandes o con números de 64 bits (presupuestos en céntimos, tamaños en bytes), la tabla no cabe en ninguna memoria. Por eso, en la práctica, la mochila es de los problemas NP-completos **más fáciles**: hay incluso algoritmos que dan una solución a un (1 − ε) del óptimo en tiempo polinómico en n y 1/ε, redondeando los valores. Otros, como el coloreado o el viajante, no admiten nada parecido.

## Cómo reconocer un problema difícil en el trabajo

Nadie te va a dar un problema rotulado como «NP-completo». Te van a pedir:

- «Asigna los turnos de guardia de forma que nadie tenga dos seguidos y se respeten las vacaciones» (coloreado y restricciones).
- «Mete estos contenedores en el mínimo de máquinas con su CPU y memoria» (empaquetado).
- «Calcula la ruta de los repartidores» (viajante con ventanas de tiempo).
- «Instala estas dependencias con versiones compatibles». Resolver dependencias con restricciones de versiones es NP-completo: lo demostraron para los paquetes de Debian en 2006 (Mancinelli y otros), y la documentación de uv dice que su resolución «es equivalente al problema SAT y por tanto NP-completa». Es lo que viste en el proyecto del capítulo 23: la vuelta atrás puede explotar.
- «Elige el orden de los joins» (capítulo 12 de *Bases de datos relacionales por dentro*): el número de órdenes crece como un factorial, y por eso PostgreSQL deja la programación dinámica y pasa a un algoritmo genético por encima de 12 tablas.

Las señales: tienes que **elegir un subconjunto, un orden o una asignación** entre una cantidad combinatoria de opciones, con **restricciones que interactúan** (meter un elemento cambia lo que cabe después), y no hay una estructura que permita decidir localmente, como el «termina antes» del capítulo 24. Si al intentar un voraz encuentras contraejemplos y al intentar una programación dinámica los subproblemas necesitan recordar subconjuntos, probablemente estás ante uno. Busca el nombre del problema: alguien lo habrá estudiado, y saber que es NP-difícil te ahorra semanas buscando un algoritmo exacto y rápido que no existe. Lo que sigue es qué hacer entonces.

## Estrategia 1: exacto, pero acotado

Exponencial no significa inútil. Si el tamaño es pequeño, la fuerza bruta es una respuesta perfectamente legítima: ocho reuniones son 256 subconjuntos. Y entre la fuerza bruta ingenua y nada hay mucho espacio.

La **vuelta atrás con poda** (capítulo 23) abandona una rama en cuanto viola una restricción o en cuanto una cota demuestra que no puede mejorar lo ya encontrado (*branch and bound*). La **programación dinámica sobre subconjuntos** baja de n! a 2ⁿ: en el viajante, Held y Karp (1962) guardan, para cada subconjunto de ciudades visitadas y cada ciudad final, el camino más corto que empieza en la ciudad 0, recorre ese subconjunto y acaba ahí. Son 2ⁿ·n subproblemas, cada uno con n opciones: O(n²·2ⁿ), frente a los (n − 1)! recorridos de la fuerza bruta.

```python
import random
from itertools import permutations

rng = random.Random(28)
CIUDADES = [(rng.random(), rng.random()) for _ in range(9)]
D = [[math.dist(p, q) for q in CIUDADES] for p in CIUDADES]

def longitud(ruta):
    return sum(D[ruta[i]][ruta[(i + 1) % len(ruta)]] for i in range(len(ruta)))

def viajante_fuerza_bruta(n):
    rutas = [(0, *resto) for resto in permutations(range(1, n))]
    return min(longitud(r) for r in rutas), len(rutas)

def viajante_held_karp(n):
    pasos = 0
    mejor = {(1 << k, k): D[0][k] for k in range(1, n)}    # (subconjunto, final) -> coste
    for tam in range(2, n):
        for sub in combinations(range(1, n), tam):
            bits = sum(1 << k for k in sub)
            for k in sub:
                sin_k = bits & ~(1 << k)
                opciones = [mejor[sin_k, m] + D[m][k] for m in sub if m != k]
                pasos += len(opciones)
                mejor[bits, k] = min(opciones)
    todos = (1 << n) - 2
    return min(mejor[todos, k] + D[k][0] for k in range(1, n)), pasos

(fb, rutas), (hk, pasos) = viajante_fuerza_bruta(9), viajante_held_karp(9)
print(round(fb, 4), round(hk, 4), rutas, pasos)  # => 2.5188 2.5188 40320 3584
```

Con 9 ciudades, 40 320 rutas frente a 3584 pasos. Con 20 ciudades serían 19! ≈ 1,2·10¹⁷ rutas frente a unos 400 millones de pasos (aunque con unos 10 millones de subproblemas guardados). Sigue siendo exponencial, y 40 ciudades ya no caben, pero es la diferencia entre imposible y una tarde. Los *solvers* exactos de verdad (Concorde, para el viajante) combinan cotas de programación lineal y poda y resuelven instancias de decenas de miles de ciudades: «NP-difícil» habla del peor caso, y los casos reales a menudo tienen estructura que se puede aprovechar.

## Estrategia 2: aproximar con garantía

Si no hace falta el óptimo, a veces se puede obtener en tiempo polinómico una solución que **se demuestra** a un factor del óptimo. El ejemplo más limpio es la cobertura de vértices: mientras quede una arista sin cubrir, mete **sus dos extremos** en la cobertura.

```python
def cobertura_aproximada(aristas):
    cobertura = set()
    for u, v in aristas:
        if u not in cobertura and v not in cobertura:
            cobertura |= {u, v}
    return cobertura

print(cobertura_aproximada(G), min_cobertura(6, G))  # => {0, 1, 2, 3, 4, 5} {1, 2, 4, 5}
```

![Dos copias del mismo grafo de seis vértices, 0 a 5, con aristas 0–1, 0–2, 1–2, 1–3, 2–4, 3–4, 3–5 y 4–5. En la copia de arriba, la cobertura aproximada: las aristas 0–1, 2–4 y 3–5 están destacadas como el emparejamiento que elige el algoritmo, y sus seis extremos forman la cobertura. En la copia de abajo, la cobertura mínima con los vértices 1, 2, 4 y 5 destacados, que tocan las ocho aristas.](figures/28-vertex-cover-approx.svg "La cobertura aproximada coge los dos extremos de aristas disjuntas; nunca usa más del doble de vértices que la mínima")

Seis vértices donde bastaban cuatro. La garantía es que **nunca** pasa del doble: las aristas que el algoritmo elige no comparten extremos (cuando elige una, sus extremos aún no estaban cubiertos), así que cualquier cobertura, incluida la óptima, necesita al menos un vértice distinto para cada una. Si eligió `a` aristas, el óptimo tiene al menos `a` vértices y el algoritmo usa `2a`. Compruébalo contra el exacto en grafos al azar:

```python
peor = 0
for _ in range(200):
    n = rng.randint(4, 10)
    aristas = [(u, v) for u, v in combinations(range(n), 2) if rng.random() < 0.35]
    if aristas:
        peor = max(peor, len(cobertura_aproximada(aristas)) / len(min_cobertura(n, aristas)))
print(peor <= 2, round(peor, 2))  # => True 2.0
```

La cota se alcanza (en un grafo con una sola arista, el óptimo es 1 y el algoritmo coge 2), pero no se pasa nunca. Para el viajante con distancias que cumplen la desigualdad triangular (ir directo nunca es más largo que dar un rodeo, como en un mapa), recorrer en preorden el árbol de expansión mínima que construyen Kruskal o Prim (capítulo 21) y saltarse las ciudades repetidas da una ruta que no supera el doble del óptimo, porque el árbol pesa menos que la ruta óptima y el recorrido pasa dos veces por cada arista del árbol. El algoritmo de Christofides (1976) baja la garantía a 1,5, y en 2020 Karlin, Klein y Oveis Gharan la mejoraron en una cantidad del orden de 10⁻³⁶: un avance teórico importante y una mejora práctica nula. No todos los problemas se dejan aproximar: para el viajante **sin** desigualdad triangular, aproximar a cualquier factor constante es tan difícil como resolverlo, salvo que P = NP.

## Estrategia 3: búsqueda local y heurísticas

Cuando no hay garantías útiles, queda la ingeniería: empezar con una solución razonable (la de un voraz) y **mejorarla** con cambios pequeños mientras se pueda. En el viajante, el movimiento clásico es **2-opt**: quitar dos aristas de la ruta y reconectar los dos trozos al revés, lo que equivale a invertir un tramo. Si la ruta se acorta, te quedas con el cambio.

![Dos versiones de una ruta por seis ciudades A, B, C, D, E y F colocadas en hexágono. Arriba, la ruta antes de 2-opt: A, B, E, D, C, F y vuelta a A, con las aristas B–E y C–F cruzándose en el centro, destacadas. Abajo, la ruta después de invertir el tramo E, D, C: A, B, C, D, E, F, en la que las aristas cruzadas se han sustituido por B–C y E–F y la ruta es el contorno del hexágono, más corta.](figures/28-two-opt.svg "Un movimiento 2-opt: quitar dos aristas que se cruzan e invertir el tramo entre ellas siempre acorta la ruta")

```python
def ruta_vecino_mas_cercano(n):
    ruta, pendientes = [0], set(range(1, n))
    while pendientes:
        siguiente = min(pendientes, key=lambda c: D[ruta[-1]][c])
        ruta.append(siguiente)
        pendientes.remove(siguiente)
    return ruta

def dos_opt(ruta):
    mejora = True
    while mejora:
        mejora = False
        for i in range(1, len(ruta) - 1):
            for j in range(i + 1, len(ruta)):
                nueva = ruta[:i] + ruta[i:j + 1][::-1] + ruta[j + 1:]
                if longitud(nueva) < longitud(ruta) - 1e-12:
                    ruta, mejora = nueva, True
    return ruta

voraz = ruta_vecino_mas_cercano(9)
pulida = dos_opt(voraz)
print(round(longitud(voraz), 4), round(longitud(pulida), 4), round(hk, 4))  # => 2.9204 2.5188 2.5188
```

El voraz del vecino más cercano se queda un 16 % por encima del óptimo; 2-opt lo baja hasta el óptimo en este caso pequeño. No siempre llega: la búsqueda local para en un **óptimo local**, una solución que ningún cambio pequeño mejora aunque no sea la mejor. Las metaheurísticas existen para escapar de ahí: el **recocido simulado** acepta a veces cambios que empeoran, con una probabilidad que va bajando; la **búsqueda tabú** prohíbe deshacer los últimos cambios; los **algoritmos genéticos**, como el GEQO de PostgreSQL, combinan soluciones. Ninguna garantiza nada, y todas funcionan sorprendentemente bien con tiempo y ajuste. En un sistema real, lo que importa es tener una forma de medir la calidad (una cota inferior, aunque sea mala, te dice cuánto podrías estar perdiendo) y un límite de tiempo.

## Estrategia 4: dáselo a un *solver*

La salida más práctica es a menudo no escribir el algoritmo: **traducir** tu problema a uno para el que existen herramientas muy optimizadas y dejar que lo resuelvan. Para eso sirve que SAT sea NP-completo: cualquier problema de NP se puede escribir como una fórmula. Los *solvers* SAT modernos (MiniSat, CaDiCaL, Kissat) resuelven fórmulas industriales con millones de cláusulas en segundos, aunque el peor caso siga siendo exponencial.

Su núcleo es el algoritmo DPLL (Davis, Putnam, Logemann y Loveland, 1962): elige una variable, prueba un valor, **propaga** las consecuencias (si una cláusula se queda con un solo literal, ese literal tiene que ser cierto) y, si llegas a una contradicción, vuelve atrás. Los *solvers* actuales añaden aprendizaje de cláusulas a partir de los conflictos (CDCL), reinicios y estructuras ingeniosas para la propagación, pero el esqueleto cabe aquí:

```python
decisiones = 0

def simplificar(clausulas, literal):
    """Hace cierto `literal`: quita las cláusulas que ya cumple y su negación de las demás."""
    resultado = []
    for c in clausulas:
        if literal in c:
            continue
        c = [x for x in c if x != -literal]
        if not c:
            return None                      # cláusula vacía: contradicción
        resultado.append(c)
    return resultado

def dpll(clausulas, asignacion=None):
    global decisiones
    asignacion = dict(asignacion or {})
    while (unitaria := next((c[0] for c in clausulas if len(c) == 1), None)) is not None:
        asignacion[abs(unitaria)] = unitaria > 0          # propagación unitaria
        clausulas = simplificar(clausulas, unitaria)
        if clausulas is None:
            return None
    if not clausulas:
        return asignacion
    literal = clausulas[0][0]
    for eleccion in (literal, -literal):                  # decisión y vuelta atrás
        decisiones += 1
        resto = simplificar(clausulas, eleccion)
        if resto is not None:
            solucion = dpll(resto, {**asignacion, abs(eleccion): eleccion > 0})
            if solucion is not None:
                return solucion
    return None

print(dpll(FORMULA))  # => {1: True, 3: True, 2: False}
```

Para usarlo, hay que **codificar** el problema. El coloreado de un grafo con k colores: una variable por pareja (vértice, color) que dice «este vértice tiene este color»; una cláusula por vértice que exige al menos un color; cláusulas que prohíben dos colores en el mismo vértice; y, por cada arista y cada color, una cláusula que prohíbe que los dos extremos lo compartan:

```python
def colorear(vertices, aristas, k):
    var = {(v, c): i * k + c + 1 for i, v in enumerate(vertices) for c in range(k)}
    clausulas = []
    for v in vertices:
        clausulas.append([var[v, c] for c in range(k)])                  # al menos uno
        clausulas += [[-var[v, a], -var[v, b]] for a, b in combinations(range(k), 2)]
    for u, v in aristas:
        clausulas += [[-var[u, c], -var[v, c]] for c in range(k)]        # vecinos distintos
    solucion = dpll(clausulas)
    if solucion is None:
        return None
    return {v: c for (v, c), i in var.items() if solucion.get(i)}

PETERSEN = ([(i, (i + 1) % 5) for i in range(5)] + [(5 + i, 5 + (i + 2) % 5) for i in range(5)]
            + [(i, i + 5) for i in range(5)])
colores = colorear(range(10), PETERSEN, 3)
print(all(colores[u] != colores[v] for u, v in PETERSEN), sorted(set(colores.values())))  # => True [0, 1, 2]
print(colorear(range(10), PETERSEN, 2))  # => None
```

El grafo de Petersen (diez vértices, quince aristas, un clásico de los contraejemplos) se colorea con tres colores y no con dos: el *solver* lo demuestra probando, sin que hayas escrito ningún algoritmo de coloreado. Cambiar las restricciones (este vértice no puede tener el color 2, estos dos tienen que coincidir) es añadir cláusulas, no rediseñar un algoritmo.

En Python, no escribas tu propio DPLL para producción: hay enlaces a *solvers* SAT serios (PySAT) y herramientas de más alto nivel. **OR-Tools** de Google (con su *solver* CP-SAT) y **MiniZinc** aceptan restricciones expresadas de forma natural (enteros, sumas, «todos distintos») y las traducen por dentro. Los *solvers* SMT como **Z3** añaden aritmética y otras teorías, y se usan para verificar programas y generar casos de prueba. Los *solvers* de programación lineal entera (HiGHS, CBC, Gurobi) son la herramienta habitual de la logística y la planificación. Y los gestores de paquetes también se apoyan en estas ideas: libsolv, el resolutor de dnf, zypper y del conda moderno, es un *solver* SAT especializado; uv usa PubGrub, una búsqueda con aprendizaje de conflictos de la misma familia, que además explica por qué no hay solución; pip usa la vuelta atrás de resolvelib. Cuando un resolutor tarda o falla, ahora sabes por qué es difícil.

## Fin del libro, y de los fundamentos

Este capítulo cierra el libro y la serie de fundamentos de informática. Merece la pena ver el camino entero, porque cada libro ha sido la base del siguiente.

*Cómo funciona un ordenador* bajó hasta los transistores para explicar qué es un bit, cómo una CPU ejecuta instrucciones y por qué la caché decide el rendimiento. *Sistemas operativos* explicó cómo un núcleo reparte esa máquina entre procesos, memoria y ficheros. *Redes* conectó muchas máquinas, de Ethernet a TLS. Y este libro ha tratado de lo que se construye encima de todo eso: cómo organizar los datos y cómo razonar sobre el coste de un programa antes de ejecutarlo. Las ideas se cruzan continuamente: el array dinámico es rápido por la caché del primer libro, la tabla hash se protege con SipHash de claves maliciosas que llegan por la red, el B-tree está diseñado para los bloques de disco del segundo, el *hash* consistente reparte la carga de los balanceadores del tercero y la programación dinámica elige el plan de tus consultas de PostgreSQL.

Lo que debería quedarte, más que cada algoritmo concreto, es una forma de mirar el código: preguntarte cuántas operaciones hace en función del tamaño de la entrada, desconfiar del bucle que parece inocente, saber que muchos problemas tienen una estructura conocida con un nombre y una solución estudiada, comprobar contando en lugar de suponer, y reconocer cuándo un problema no tiene solución rápida para cambiar de estrategia en lugar de seguir buscando. Es lo que vas a necesitar al revisar el código que te propone una IA, que escribe con la misma seguridad un O(n) que un O(n²) y un voraz correcto que uno incorrecto.

## Resumen

- La frontera útil está entre **polinómico** y **exponencial**: un ordenador mil veces más rápido multiplica por diez el n de un O(n³) y solo suma 10 al de un O(2ⁿ).
- **P**: problemas de decisión que se resuelven en tiempo polinómico. **NP**: los que se **comprueban** en tiempo polinómico con un certificado. Si P = NP es la gran pregunta abierta.
- Una **reducción** de A a B transforma casos de A en casos de B: B es al menos tan difícil como A. Conjunto independiente, cobertura de vértices y clique son el mismo problema.
- **NP-completo**: en NP y al menos tan difícil como todo NP. SAT lo es (Cook y Levin, 1971); Karp añadió 21 en 1972. **NP-difícil**: al menos tan difícil, esté o no en NP.
- La mochila en O(n·C) es **pseudopolinómica**: exponencial en los bits de C.
- Señales en el trabajo: elegir subconjuntos, órdenes o asignaciones con restricciones que interactúan (turnos, empaquetado, rutas, dependencias, orden de joins).
- Qué hacer: **exacto acotado** (poda, Held-Karp en O(n²·2ⁿ)), **aproximación con garantía** (cobertura de vértices ≤ 2 veces el óptimo; viajante métrico ≤ 2 o 1,5), **búsqueda local** (2-opt, recocido simulado) y **solvers** (SAT con DPLL/CDCL, CP-SAT, SMT, programación lineal entera).

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un compañero dice: «He escrito un programa que convierte nuestro problema de asignar aulas en una fórmula SAT, así que nuestro problema es NP-completo y no merece la pena buscar algo mejor». ¿Qué está mal en el razonamiento?</summary>

La dirección de la reducción. Reducir su problema **a** SAT demuestra que su problema no es más difícil que SAT, es decir, que está en NP (o, en la práctica, que se puede resolver con un *solver* SAT). Pero todo lo que está en P también se reduce a SAT: ordenar una lista se puede escribir como fórmula. Para demostrar que el problema de las aulas es NP-difícil, hay que reducir un problema NP-completo conocido (coloreado, por ejemplo) **al** de las aulas: transformar cualquier grafo en un caso de asignación de aulas cuya respuesta diga si el grafo se puede colorear.

Puede que el problema sea difícil (asignar aulas con incompatibilidades suele contener un coloreado), pero puede que su versión concreta tenga estructura: si las restricciones son solo «dos clases no pueden coincidir en el tiempo», es el problema de las salas del capítulo 24, que se resuelve con un voraz y un montículo. La pregunta correcta es si su caso contiene un problema difícil, no si cabe en uno.
</details>

<details class="ej" markdown="1">
<summary>2. Tienes que elegir el mínimo de regiones de una CDN de forma que cada país quede cubierto por al menos una. Escribe el voraz que elige siempre la región que cubre más países sin cubrir y compáralo con el óptimo en un caso pequeño.</summary>

Es la **cobertura de conjuntos**, NP-difícil. El voraz tiene una garantía conocida: nunca usa más de unas ln(n) + 1 veces el óptimo, con n el número de elementos a cubrir, y salvo que P = NP no se puede garantizar nada mucho mejor en tiempo polinómico.

```python
def cobertura_voraz(universo, conjuntos):
    sin_cubrir, elegidos = set(universo), []
    while sin_cubrir:
        mejor = max(conjuntos, key=lambda nombre: len(conjuntos[nombre] & sin_cubrir))
        elegidos.append(mejor)
        sin_cubrir -= conjuntos[mejor]
    return elegidos

def cobertura_exacta(universo, conjuntos):
    for k in range(1, len(conjuntos) + 1):
        for nombres in combinations(conjuntos, k):
            if set().union(*(conjuntos[x] for x in nombres)) >= set(universo):
                return list(nombres)

paises = range(1, 13)
regiones = {"centro": {3, 4, 5, 6, 7, 8, 9, 10}, "oeste": {1, 2, 3, 4, 5, 6},
            "este": {7, 8, 9, 10, 11, 12}, "sur": {1, 2}, "norte": {11, 12}}
print(cobertura_voraz(paises, regiones), cobertura_exacta(paises, regiones))  # => ['centro', 'oeste', 'este'] ['oeste', 'este']
```

El voraz coge primero la región más grande, `centro` (ocho países), y luego necesita otras dos para los bordes: `oeste` y `este`, que por sí solas ya cubrían todo. La óptima son esas dos, que se reparten el mapa sin solaparse: la primera decisión del voraz, la que parecía mejor, no forma parte de ninguna solución óptima. Con cinco regiones, la exacta es instantánea; con cien, 2¹⁰⁰ combinaciones no lo son, y ahí el voraz, o un *solver* de programación lineal entera, es lo razonable. La misma estructura aparece al elegir el mínimo de pruebas que cubren todas las funcionalidades, o el mínimo de proveedores que cubren todos los productos.
</details>

<details class="ej" markdown="1">
<summary>3. Hay que asignar franjas horarias a ocho reuniones; dos reuniones no pueden coincidir si comparten a alguien. Compara el voraz de coloreado que asigna a cada reunión la primera franja libre, en orden de grado decreciente, con el mínimo que encuentra el solver de este capítulo.</summary>

El coloreado voraz es rápido y no garantiza el mínimo; el orden en que se recorren los vértices cambia el resultado. Con el `colorear` de la sección de *solvers*, el mínimo se encuentra probando k = 1, 2, 3… hasta que haya solución:

```python
def colorear_voraz(n, aristas):
    vecinos = {v: set() for v in range(n)}
    for u, v in aristas:
        vecinos[u].add(v)
        vecinos[v].add(u)
    color = {}
    for v in sorted(vecinos, key=lambda x: -len(vecinos[x])):   # más conflictos primero
        usados = {color[w] for w in vecinos[v] if w in color}
        color[v] = next(c for c in range(n) if c not in usados)
    return color

def minimo_de_franjas(n, aristas):
    for k in range(1, n + 1):
        solucion = colorear(range(n), aristas, k)
        if solucion is not None:
            return k, solucion

conflictos = [(0, 1), (0, 2), (0, 3), (0, 5), (1, 5), (1, 7), (2, 5), (2, 6), (2, 7),
              (3, 4), (3, 7), (4, 5), (4, 7)]
voraz = colorear_voraz(8, conflictos)
k, exacta = minimo_de_franjas(8, conflictos)
print(len(set(voraz.values())), k)  # => 4 3
print(all(exacta[u] != exacta[v] for u, v in conflictos))  # => True
```

El voraz necesita cuatro franjas y el mínimo son tres. Empieza por los vértices con más conflictos (el 0, el 2, el 5 y el 7 tienen cuatro cada uno), y cada uno coge la primera franja libre; al llegar al 4 encuentra ocupadas las tres primeras por sus vecinos 3, 5 y 7 y abre una cuarta. El *solver* encuentra una asignación con tres y, al fallar con k = 2, demuestra que no hay nada mejor (el triángulo 0–1–5 ya obliga a usar tres). Esa es la ventaja práctica: el voraz da una respuesta en microsegundos y el *solver* te dice si se puede mejorar. En un sistema real (un calendario de equipo, los horarios de un instituto) se combinan: el voraz da una solución inicial y el *solver*, con un límite de tiempo, intenta mejorarla y añade las restricciones blandas (preferencias) que el voraz no sabe tratar.
</details>
