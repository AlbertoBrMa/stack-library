# Caminos mínimos

El BFS del capítulo 19 encuentra el camino con menos aristas. En cuanto las aristas tienen un coste distinto (kilómetros entre cruces, milisegundos entre routers, euros de una conversión de divisas), ese camino deja de ser el bueno: tres tramos cortos pueden costar menos que uno largo. Es el problema del **camino mínimo**, y lo resuelven algoritmos que usas a diario sin verlos: la app de mapas que te lleva al trabajo, el protocolo OSPF que reparte las rutas dentro de la red de tu proveedor (capítulo 7 de *Redes*) o el planificador de un videojuego que mueve a un personaje esquivando paredes.

En este capítulo vas a ver la idea común a todos, la **relajación**, y tres algoritmos con garantías distintas: **Dijkstra**, rápido pero solo con pesos no negativos; **Bellman-Ford**, más lento pero capaz de manejar pesos negativos y de detectar ciclos negativos (con los que se encuentran oportunidades de arbitraje); y **A\***, que usa una estimación de la distancia que falta para explorar mucho menos. Por el camino verás por qué el enrutamiento de internet se divide entre protocolos de **estado de enlace** y de **vector de distancias**: son Dijkstra y Bellman-Ford, repartidos entre routers.

## Por qué el BFS ya no basta

El grafo de ejemplo del capítulo es dirigido y con pesos: cada lista de adyacencia guarda pares `(vecino, peso)`.

```python
import heapq
import math
import random

red = {"S": [("A", 1), ("B", 4), ("C", 9)], "A": [("B", 2), ("C", 6)],
       "B": [("C", 3), ("D", 5)], "C": [("T", 2)], "D": [("T", 1)], "T": []}

def coste(g, ruta):
    pesos = {(u, v): w for u in g for v, w in g[u]}
    return sum(pesos[a, b] for a, b in zip(ruta, ruta[1:]))

print(coste(red, ["S", "C", "T"]), coste(red, ["S", "A", "B", "C", "T"]))  # => 11 8
```

El BFS desde `S` daría `S → C → T`, con dos aristas, pero cuesta 11; `S → A → B → C → T` tiene el doble de aristas y cuesta 8. Hace falta otra forma de explorar.

![Grafo dirigido con pesos de seis vértices: S, A, B, C, D y T. Aristas: S→A con peso 1, S→B con 4, S→C con 9, A→B con 2, A→C con 6, B→C con 3, B→D con 5, C→T con 2 y D→T con 1. Junto a cada vértice, su distancia mínima desde S: S 0, A 1, B 3, C 6, D 8, T 8. Las aristas del árbol de caminos mínimos van gruesas y destacadas: S→A, A→B, B→C, B→D y C→T. Las demás (S→B, S→C, A→C y D→T) van finas.](figures/20-dijkstra-graph.svg "El grafo de ejemplo y su árbol de caminos mínimos desde S")

## La relajación

Todos los algoritmos de este capítulo comparten una pieza. Guardan para cada vértice `v` una **estimación** `dist[v]` de su distancia desde el origen, que empieza en infinito (salvo el origen, en 0) y solo baja. La operación que la baja se llama **relajar** la arista `u → v` de peso `w`:

> si dist[u] + w < dist[v], entonces dist[v] = dist[u] + w y padre[v] = u

Es decir: «si llegar a `u` y dar el salto a `v` es mejor que lo que sabía de `v`, me lo apunto». Dos hechos sostienen todo lo demás:

- **La estimación nunca baja de la distancia real**, porque cada valor que toma es el coste de un camino que existe (el que forman los padres). Relajar de más no estropea nada.
- **Los caminos mínimos están hechos de caminos mínimos.** Si el mejor camino de `S` a `T` pasa por `C`, su tramo de `S` a `C` es el mejor camino de `S` a `C` (si hubiera uno mejor, lo usarías y mejorarías el de `T`). Por eso basta con relajar las aristas «en el orden adecuado»: si relajas las aristas de un camino mínimo en su orden, aunque sea con otras relajaciones intercaladas, el último vértice acaba con su distancia exacta.

Los algoritmos se distinguen por cómo eligen ese orden. Dijkstra lo adivina con una cola de prioridad; Bellman-Ford no lo intenta y relaja todo varias veces.

## El algoritmo de Dijkstra

Edsger Dijkstra lo publicó en 1959 con una idea voraz (el capítulo 24 estudia estos algoritmos): de todos los vértices aún no cerrados, el que tiene la estimación más pequeña ya tiene su distancia definitiva. Así que lo **cierras**, relajas sus aristas y repites. Para encontrar en cada paso el vértice con menor estimación, una **cola de prioridad**: el montículo binario de `heapq` (capítulo 15), que saca el mínimo en O(log n).

Hay una complicación. Cuando la estimación de `v` baja, su entrada en el montículo debería subir de prioridad, y `heapq` no tiene esa operación (*decrease-key*): solo mete y saca. La solución que propone su propia documentación, en las notas sobre colas de prioridad, es meter una entrada nueva y dejar la antigua dentro, marcada como obsoleta. En Dijkstra ni siquiera hace falta marcarla: cuando salga, el vértice ya estará cerrado y basta con descartarla.

```python
def dijkstra(g, origen):
    dist, padre = {origen: 0}, {origen: None}
    cerrados = set()
    monticulo = [(0, origen)]
    cuenta = {"metidas": 1, "sacadas": 0, "obsoletas": 0}
    while monticulo:
        d, u = heapq.heappop(monticulo)
        cuenta["sacadas"] += 1
        if u in cerrados:                    # entrada antigua: ya se cerró con menos
            cuenta["obsoletas"] += 1
            continue
        cerrados.add(u)
        for v, w in g[u]:
            nueva = d + w
            if v not in cerrados and nueva < dist.get(v, math.inf):
                dist[v], padre[v] = nueva, u     # relajar
                heapq.heappush(monticulo, (nueva, v))
                cuenta["metidas"] += 1
    return dist, padre, cuenta

dist, padre, cuenta = dijkstra(red, "S")
print(dist)  # => {'S': 0, 'A': 1, 'B': 3, 'C': 6, 'D': 8, 'T': 8}
print(cuenta)  # => {'metidas': 9, 'sacadas': 9, 'obsoletas': 3}
```

Esta tabla sigue la ejecución:

| Saca | ¿Cierra? | Relaja | Montículo después |
|---|---|---|---|
| `(0, S)` | sí | A = 1, B = 4, C = 9 | `(1,A) (4,B) (9,C)` |
| `(1, A)` | sí | B = 3, C = 7 | `(3,B) (4,B) (7,C) (9,C)` |
| `(3, B)` | sí | C = 6, D = 8 | `(4,B) (6,C) (7,C) (8,D) (9,C)` |
| `(4, B)` | no: obsoleta | — | `(6,C) (7,C) (8,D) (9,C)` |
| `(6, C)` | sí | T = 8 | `(7,C) (8,D) (8,T) (9,C)` |
| `(7, C)` | no: obsoleta | — | `(8,D) (8,T) (9,C)` |
| `(8, D)` | sí | T: 8 + 1 = 9, no mejora | `(8,T) (9,C)` |
| `(8, T)` | sí | — | `(9,C)` |
| `(9, C)` | no: obsoleta | — | vacío |

Nueve entradas metidas para seis vértices: las tres de más son las obsoletas, una por cada vez que una estimación bajó después de haber entrado en el montículo.

Para reconstruir el camino, los padres, como en el BFS:

```python
def camino(padre, destino):
    ruta = []
    while destino is not None:
        ruta.append(destino)
        destino = padre[destino]
    return ruta[::-1]

print(camino(padre, "T"), dist["T"])  # => ['S', 'A', 'B', 'C', 'T'] 8
```

### Por qué es correcto

El invariante es: *cuando un vértice se cierra, su estimación es su distancia real*. Supón que falla por primera vez con un vértice `u`: se cierra con `dist[u]` mayor que la distancia real. Toma un camino mínimo de `S` a `u` y sea `y` el primer vértice de ese camino que aún no está cerrado, y `x` el anterior (cerrado, y por tanto con su distancia exacta, porque `u` es el primer fallo). Al cerrar `x` se relajó `x → y`, así que `dist[y]` ya es la distancia real de `y`. Como los pesos son **no negativos**, el resto del camino de `y` a `u` no resta: distancia(y) ≤ distancia(u) < dist[u]. Entonces `y` tenía una estimación menor que `u` y el montículo lo habría sacado antes. Contradicción.

La frase clave es «los pesos no negativos no restan». Con una arista negativa, el resto del camino podría abaratar lo ya cerrado, y Dijkstra no vuelve atrás. Lo verás enseguida.

### Lo que cuesta

Cuenta operaciones: cada vértice se cierra una vez; cada arista se relaja como mucho una vez (cuando se cierra su origen) y, si mejora, mete una entrada. Hay como mucho m + 1 entradas en total, y cada una se mete y se saca una vez con coste O(log m) = O(log n) (porque m ≤ n², log m ≤ 2 log n). Total: **O((n + m) log n)**.

La alternativa sin montículo busca el mínimo recorriendo todos los vértices no cerrados: n pasadas de hasta n vértices, O(n²). En un grafo denso, donde m ronda n², esa versión **gana** (O(n²) frente a O(n² log n)); en uno disperso, pierde por mucho. Cuéntalo sobre una cuadrícula de 50 × 50 con pesos al azar, un grafo disperso típico (cada vértice tiene como mucho 4 vecinos):

```python
def cuadricula(lado, semilla):
    azar = random.Random(semilla)
    g = {}
    for f in range(lado):
        for c in range(lado):
            g[f, c] = [((f + df, c + dc), azar.randint(1, 9))
                       for df, dc in ((-1, 0), (1, 0), (0, -1), (0, 1))
                       if 0 <= f + df < lado and 0 <= c + dc < lado]
    return g

def dijkstra_sin_monticulo(g, origen):
    dist, cerrados, examinados = {origen: 0}, set(), 0
    while len(cerrados) < len(g):
        candidatos = [v for v in g if v not in cerrados and v in dist]
        examinados += len(g) - len(cerrados)      # mirar todos los no cerrados
        if not candidatos:
            break
        u = min(candidatos, key=dist.get)
        cerrados.add(u)
        for v, w in g[u]:
            if v not in cerrados and dist[u] + w < dist.get(v, math.inf):
                dist[v] = dist[u] + w
    return dist, examinados

malla = cuadricula(50, 20)
d1, _, cuenta_malla = dijkstra(malla, (0, 0))
d2, examinados = dijkstra_sin_monticulo(malla, (0, 0))
print(d1 == d2, cuenta_malla["metidas"], examinados)  # => True 3126 3126250
```

Las dos versiones coinciden. La del montículo mete 3 126 entradas y las saca (cada operación, de unos log₂ 3 126 ≈ 12 pasos); la otra examina más de tres millones de vértices: n(n + 1)/2 con n = 2 500. En la máquina del autor (CPython 3.14, la mejor de 5 repeticiones con `timeit.repeat`, con la máquina cargada por otros procesos, así que vale el orden de magnitud y no la cifra):

```text
dijkstra con heapq:       1.9 ms
dijkstra sin montículo: 136   ms
```

Unas setenta veces. Y la distancia crece con n: con 10⁵ vértices, la versión cuadrática haría unos 5 × 10⁹ pasos.

## Pesos negativos

¿Para qué querría nadie un peso negativo? Aparecen en cuanto el peso no es una distancia física: un descuento, una devolución, un beneficio. Con uno solo, Dijkstra puede equivocarse sin avisar:

```python
negativo = {"S": [("A", 2), ("B", 3)], "A": [("T", 1)], "B": [("A", -2)], "T": []}
print(dijkstra(negativo, "S")[0])  # => {'S': 0, 'A': 2, 'B': 3, 'T': 3}
```

Dijkstra cierra `A` con 2 (era el mínimo) y `T` con 3, y cuando por fin saca `B` y ve que `S → B → A` cuesta 3 − 2 = 1, `A` ya está cerrado: la mejora no se aplica ni se propaga a `T`, cuya distancia real es 2. Es exactamente el paso de la demostración que necesitaba pesos no negativos.

Peor todavía: si hay un **ciclo de peso negativo** alcanzable, la pregunta deja de tener respuesta. Cada vuelta al ciclo abarata el camino, así que no existe un «camino más barato». Lo único sensato es detectarlo y avisar.

## Bellman-Ford

Richard Bellman y Lester Ford (en trabajos de los años cincuenta) propusieron la estrategia opuesta: no adivinar el orden, sino **relajar todas las aristas** una y otra vez. ¿Cuántas veces? Un camino mínimo sin ciclos visita cada vértice una vez como mucho, así que tiene como mucho n − 1 aristas. Por inducción sobre k: *tras la ronda k, todo vértice cuyo camino mínimo tenga k aristas o menos tiene ya su distancia exacta*. Para k = 0 es el origen. Si vale para k, un vértice con camino mínimo de k + 1 aristas tiene su penúltimo vértice ya exacto tras la ronda k, y la ronda k + 1 relaja la última arista. Con n − 1 rondas, todos.

Si tras esas rondas **todavía** se puede relajar alguna arista, la única explicación es un ciclo negativo.

```python
def bellman_ford(g, origen):
    dist = {v: math.inf for v in g}
    dist[origen] = 0
    padre = {origen: None}
    relajaciones = 0
    for ronda in range(len(g) - 1):
        cambio = False
        for u in g:
            for v, w in g[u]:
                relajaciones += 1
                if dist[u] + w < dist[v]:
                    dist[v], padre[v] = dist[u] + w, u
                    cambio = True
        if not cambio:                 # nada ha cambiado: ya no cambiará
            break
    for u in g:
        for v, w in g[u]:
            if dist[u] + w < dist[v]:
                return None, (padre, v), relajaciones
    return dist, padre, relajaciones

print(bellman_ford(negativo, "S")[0])  # => {'S': 0, 'A': 1, 'B': 3, 'T': 2}
dist_bf, _, relajaciones = bellman_ford(red, "S")
print(dist_bf == dist, relajaciones)  # => True 18
```

Con el grafo negativo da las distancias buenas. Con el de ejemplo coincide con Dijkstra tras 18 relajaciones: nueve aristas por ronda, dos rondas (la segunda solo para comprobar que nada cambia), gracias a la salida temprana y a que el orden del diccionario coincide con el de los caminos. En el peor caso son (n − 1) × m relajaciones: **O(n·m)**, frente al O((n + m) log n) de Dijkstra. Esa es la factura de admitir negativos.

### Arbitraje: un ciclo negativo que vale dinero

Con tipos de cambio entre divisas, un **arbitraje** es una cadena de conversiones que te devuelve más de lo que tenías: cambiar 1 € a dólares, los dólares a yenes y los yenes a euros y acabar con más de 1 €. Eso es un ciclo cuyo **producto** de tipos es mayor que 1. Los algoritmos de caminos suman, no multiplican, pero el logaritmo convierte productos en sumas: log(a·b) = log a + log b. Si cada arista pesa −log(tipo), un producto mayor que 1 se vuelve una suma negativa (porque log x > 0 cuando x > 1). El arbitraje es un **ciclo negativo**.

```python
tipos = {("EUR", "USD"): 1.10, ("USD", "EUR"): 0.90, ("USD", "JPY"): 150.0,
         ("JPY", "USD"): 0.0066, ("JPY", "EUR"): 0.0062, ("EUR", "JPY"): 160.0}
divisas = {}
for (a, b), t in tipos.items():
    divisas.setdefault(a, []).append((b, -math.log(t)))

def ciclo_negativo(g, origen):
    dist, (padre, v), _ = bellman_ford(g, origen)
    for _ in range(len(g)):            # retroceder n pasos asegura caer dentro del ciclo
        v = padre[v]
    ciclo, u = [v], padre[v]
    while u != v:
        ciclo.append(u)
        u = padre[u]
    ciclo.reverse()
    return ciclo + [ciclo[0]]

ciclo = ciclo_negativo(divisas, "EUR")
print(ciclo)  # => ['JPY', 'EUR', 'USD', 'JPY']
print(round(1.10 * 150.0 * 0.0062, 3))  # => 1.023
```

El ciclo `JPY → EUR → USD → JPY` es el mismo que empieza en euros: 1 € da 1,10 $, que dan 165 ¥, que dan 1,023 €. Un 2,3 % de beneficio por vuelta, que en un mercado real duraría milisegundos. ¿Por qué retroceder n pasos? El vértice `v` que aún se podía relajar puede estar *colgando* del ciclo, no dentro; pero sus padres llevan hacia el ciclo, y tras n pasos (más que vértices hay) es seguro que estás dando vueltas dentro.

## Del algoritmo al protocolo: OSPF y RIP

En el capítulo 7 de *Redes* viste que los routers aprenden sus rutas con protocolos dinámicos, y que dentro de una organización hay dos familias. Ahora puedes ver qué algoritmo hay debajo de cada una.

- **Estado de enlace** (OSPF, IS-IS): cada router difunde a todos el estado de sus enlaces con su coste, así que todos acaban con el **mapa completo**, y cada uno ejecuta **Dijkstra** desde sí mismo (la especificación de OSPF, RFC 2328, lo nombra así en su sección 16.1). Cuando un enlace cae, la noticia se inunda por la red y todos recalculan. Converge rápido, a cambio de que cada router guarde el grafo entero.
- **Vector de distancias** (RIP): nadie tiene el mapa. Cada router solo sabe lo que le cuentan sus vecinos («llego a tal red con coste N») y se queda con el mejor `coste del enlace + lo que dice el vecino`. Es **Bellman-Ford distribuido**: cada intercambio de mensajes es una ronda de relajaciones, hecha a la vez por todos los routers.

El precio del vector de distancias es un problema famoso, la **cuenta a infinito**. Tres routers en fila, `A – B – C`, con enlaces de coste 1; `A` llega a `C` en 2 saltos a través de `B`. Si cae el enlace `B – C`, `B` pierde su ruta, pero `A` le sigue anunciando «llego a `C` con coste 2»… sin decir que esa ruta pasa por el propio `B`. `B` se la cree (1 + 2 = 3), `A` se actualiza con lo que dice `B` (4), y así:

```python
INFINITO = 16                     # en RIP, la métrica 16 significa «inalcanzable»
a = 2                             # A llega a C a través de B, en 2 saltos
rondas = []
while True:
    b = min(INFINITO, 1 + a)      # B ha perdido su enlace: solo oye a A
    a = min(INFINITO, 1 + b)      # A sigue creyendo a B
    rondas.append((b, a))
    if a == b == INFINITO:
        break
print(len(rondas), rondas[:3])  # => 8 [(3, 4), (5, 6), (7, 8)]
```

Ocho rondas de mensajes hasta que los dos se dan por vencidos, y mientras tanto los paquetes hacia `C` rebotan entre `A` y `B` hasta que su TTL se agota (capítulo 7 de *Redes*). RIP (RFC 2453) pone el infinito en 16 precisamente para que la cuenta termine pronto, lo que limita el diámetro de una red RIP a 15 saltos. Y añade el **horizonte dividido** (*split horizon*): no anuncies una ruta al vecino por el que la aprendiste. Con esa regla, `A` no le cuenta a `B` su ruta a `C`, y `B` pasa a 16 en la primera ronda. Eso cubre el caso de dos routers, no todos los bucles posibles con tres o más.

BGP, entre organizaciones, no busca el camino mínimo: es un protocolo de **vector de caminos** que antepone la política (quién te paga) a la longitud, como viste con el simulador del capítulo 10 de *Redes*. Guardar el camino completo, y no solo su coste, es lo que le permite descartar bucles sin contar a infinito.

## A*: explorar hacia la meta

Dijkstra, como el BFS, se expande en todas direcciones: para encontrar un camino de Madrid a Valencia, cierra antes todo lo que esté más cerca de Madrid que Valencia, incluido Toledo, Segovia y medio Guadalajara. Si sabes hacia dónde está la meta, puedes aprovecharlo. **A\*** (Hart, Nilsson y Raphael, 1968) ordena el montículo por

> f(v) = g(v) + h(v)

donde `g(v)` es el coste conocido desde el origen (la `dist` de Dijkstra) y `h(v)` una **heurística**: una estimación de lo que falta desde `v` hasta la meta. Con h = 0, A* es Dijkstra.

La heurística no puede ser cualquiera. Es **admisible** si nunca sobreestima el coste real que falta; con una heurística admisible, A* devuelve un camino mínimo. Si además es **consistente** (h(u) ≤ w(u, v) + h(v) para toda arista: la estimación no baja más de lo que cuesta el paso), cada vértice se cierra una sola vez, como en Dijkstra, y el código de antes sirve casi sin cambios. En una cuadrícula con movimientos en cruz y coste 1, la **distancia Manhattan** (|Δfila| + |Δcolumna|) cumple las dos: ningún camino puede ser más corto que ir en línea recta por filas y columnas ignorando las paredes.

```python
mapa = ["..............",
        ".......#......",
        ".....#.#......",
        ".....#.#......",
        ".S...#.#....M.",
        ".....#.#......",
        ".....#........",
        ".....#........",
        ".....#........"]

def a_estrella(mapa, h):
    filas, columnas = len(mapa), len(mapa[0])
    celdas = [(f, c) for f in range(filas) for c in range(columnas)]
    inicio = next(p for p in celdas if mapa[p[0]][p[1]] == "S")
    meta = next(p for p in celdas if mapa[p[0]][p[1]] == "M")
    g, cerrados = {inicio: 0}, set()
    monticulo = [(h(inicio, meta), h(inicio, meta), inicio)]   # (f, h, celda)
    while monticulo:
        _, _, u = heapq.heappop(monticulo)
        if u in cerrados:
            continue
        cerrados.add(u)
        if u == meta:
            return g[meta], len(cerrados)
        f, c = u
        for v in ((f - 1, c), (f + 1, c), (f, c - 1), (f, c + 1)):
            libre = 0 <= v[0] < filas and 0 <= v[1] < columnas and mapa[v[0]][v[1]] != "#"
            if libre and v not in cerrados and g[u] + 1 < g.get(v, math.inf):
                g[v] = g[u] + 1
                heapq.heappush(monticulo, (g[v] + h(v, meta), h(v, meta), v))
    return None, len(cerrados)

def cero(a, b):
    return 0

def manhattan(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])

print(a_estrella(mapa, cero), a_estrella(mapa, manhattan))  # => (19, 101) (19, 50)
```

Los dos encuentran el camino de 19 pasos, pero Dijkstra (h = 0) cierra 101 casillas, casi todo el mapa, y A* con Manhattan, 50. Un detalle del montículo: las entradas llevan `h` como segundo elemento para desempatar; a igual `f`, se prefiere la casilla que parece más cerca de la meta, que es lo que hace que A* avance «recto» en lugar de abrir en abanico todas las casillas con la misma `f`.

![Dos copias del mismo mapa de 9 filas por 14 columnas, una encima de otra, con la salida S en la fila 4, columna 1, y la meta M en la fila 4, columna 12. Hay dos paredes verticales: la columna 5, de la fila 2 a la 8, y la columna 7, de la fila 1 a la 5. Arriba, Dijkstra: 101 casillas cerradas, sombreadas, que cubren casi todo el mapa, a los dos lados de las paredes; solo quedan sin cerrar las casillas de la esquina inferior derecha, alrededor de la meta. Abajo, A* con la distancia Manhattan: 50 casillas cerradas, casi todas a la izquierda de la primera pared y en el pasillo de la columna 6, entre las dos paredes; la mitad derecha del mapa queda sin tocar. Los dos encuentran un camino de 19 pasos, destacado, que cruza por la fila 0, por encima de las dos paredes: el de Dijkstra sube desde S por la columna 1 hasta la fila 0, la recorre hacia la derecha hasta la columna 12 y baja hasta M; el de A* avanza primero hacia la derecha por la fila 4 hasta la columna 4, sube a la fila 1, sigue hasta la columna 6, sube a la fila 0, la recorre hasta la columna 12 y baja hasta M.](figures/20-astar-grid.svg "Casillas cerradas por Dijkstra y por A* para el mismo camino")

### Si la heurística exagera

¿Y si multiplicas la heurística por 3 para que A* sea aún más «ansioso»? Explora menos, pero deja de ser admisible:

```python
def triple(a, b):
    return 3 * manhattan(a, b)

print(a_estrella(mapa, triple))  # => (21, 33)
```

33 casillas en vez de 50, pero un camino de 21 pasos en vez de 19: la heurística exagerada lo ha empujado contra la primera pared y no ha vuelto a por el camino bueno. A veces es un trato aceptable (los videojuegos usan variantes de este *weighted A\** cuando un camino un poco peor encontrado antes es mejor que el óptimo encontrado tarde), pero tiene que ser una decisión, no un accidente. El fallo típico es el contrario de lo que parece: en un mapa de carreteras, estimar el tiempo que falta como «distancia en línea recta dividida entre la velocidad **media**» sobreestima en cuanto hay autovías más rápidas que esa media, y la heurística deja de ser admisible sin que nadie lo note. La versión admisible divide entre la velocidad **máxima** de la red.

Los servicios de mapas reales van todavía más lejos y precalculan estructuras sobre el grafo de carreteras (atajos entre cruces importantes, por ejemplo) para responder en milisegundos sobre redes de decenas de millones de vértices; pero todo se apoya en lo de este capítulo: relajación, una cola de prioridad y cotas inferiores admisibles.

## Todos los pares

Si necesitas la distancia entre **todos** los pares de vértices (una tabla de distancias entre almacenes, la latencia entre todos tus centros de datos), puedes lanzar Dijkstra desde cada vértice, o usar el algoritmo de **Floyd-Warshall**, que es programación dinámica (capítulo 25) en tres bucles sobre una matriz: «¿mejora el camino de `i` a `j` si permito pasar por `k`?», para cada `k`.

```python
def floyd_warshall(g):
    nodos = list(g)
    d = {(i, j): 0 if i == j else math.inf for i in nodos for j in nodos}
    for u in g:
        for v, w in g[u]:
            d[u, v] = min(d[u, v], w)
    for k in nodos:
        for i in nodos:
            for j in nodos:
                if d[i, k] + d[k, j] < d[i, j]:
                    d[i, j] = d[i, k] + d[k, j]
    return d

todas = floyd_warshall(red)
print(todas["S", "T"], todas["A", "T"], todas["T", "S"])  # => 8 7 inf
```

Es O(n³) y usa una matriz de n², así que solo vale para grafos de unos pocos miles de vértices; admite pesos negativos y, si queda algún `d[i, i] < 0` al final, hay un ciclo negativo. En un grafo disperso grande, n Dijkstras (O(n·(n + m) log n)) le ganan.

## Cuál usar

| Situación | Algoritmo | Coste |
|---|---|---|
| Sin pesos (o todos iguales) | BFS (capítulo 19) | O(n + m) |
| Pesos no negativos, un origen | Dijkstra con montículo | O((n + m) log n) |
| Pesos no negativos, grafo denso | Dijkstra con array | O(n²) |
| Pesos negativos o detectar ciclos negativos | Bellman-Ford | O(n·m) |
| Un destino concreto y una cota admisible | A* | depende de la heurística; nunca peor que Dijkstra con una consistente |
| Todos los pares, grafo pequeño | Floyd-Warshall | O(n³) |
| Grafo dirigido sin ciclos | relajar en orden topológico (capítulo 22) | O(n + m) |

La última fila adelanta el capítulo 22: si el grafo no tiene ciclos, basta con relajar las aristas en orden topológico, una sola pasada, incluso con pesos negativos. Es el cálculo del camino crítico de un proyecto.

## Resumen

- Con pesos, el camino de menos aristas no es el más barato. Todos los algoritmos se basan en **relajar** aristas: bajar `dist[v]` si llegar por `u` es mejor.
- **Dijkstra** cierra en cada paso el vértice con menor estimación, sacado de un montículo. Con `heapq`, que no tiene *decrease-key*, se meten entradas nuevas y se descartan las **obsoletas** al sacarlas. Cuesta O((n + m) log n) y **exige pesos no negativos**: con uno negativo puede dar distancias falsas sin avisar.
- **Bellman-Ford** relaja todas las aristas n − 1 veces (un camino mínimo tiene como mucho n − 1 aristas). Cuesta O(n·m), admite negativos y detecta **ciclos negativos**, como un arbitraje entre divisas con pesos −log(tipo).
- **OSPF** (estado de enlace) es Dijkstra en cada router con el mapa completo; **RIP** (vector de distancias) es Bellman-Ford distribuido, con el problema de la **cuenta a infinito** (16 en RIP) y el horizonte dividido como remedio parcial.
- **A\*** ordena por g + h. Con una heurística **admisible** (no sobreestima) el camino es óptimo; con una **consistente**, cada vértice se cierra una vez. La distancia Manhattan redujo a la mitad las casillas cerradas; triplicarla redujo más, pero dio un camino peor.
- **Floyd-Warshall** da todos los pares en O(n³).

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Se suele decir que basta con sumar una constante a todos los pesos para quitar los negativos y poder usar Dijkstra. Con el grafo <code>negativo</code>, suma 2 a cada peso y comprueba si el camino mínimo de S a T sigue siendo el mismo. ¿Por qué falla el truco?</summary>

```python
desplazado = {u: [(v, w + 2) for v, w in vecinos] for u, vecinos in negativo.items()}
d_desp, p_desp, _ = dijkstra(desplazado, "S")
print(camino(p_desp, "T"), camino(bellman_ford(negativo, "S")[1], "T"))  # => ['S', 'A', 'T'] ['S', 'B', 'A', 'T']
```

Con los pesos desplazados, Dijkstra elige `S → A → T` (4 + 3 = 7 frente a 5 + 0 + 3 = 8), pero en el grafo original el mejor es `S → B → A → T` (3 − 2 + 1 = 2 frente a 3). Sumar una constante `c` a cada arista suma `c × (número de aristas)` a cada camino, y eso **penaliza los caminos largos**: cambia cuál es el mínimo. El truco correcto existe, pero es más fino: el algoritmo de Johnson calcula con Bellman-Ford un «potencial» p(v) por vértice y repondera cada arista como w + p(u) − p(v), que es no negativo y suma lo mismo (p(origen) − p(destino)) a todos los caminos entre dos vértices, así que no cambia cuál es el mínimo.
</details>

<details class="ej" markdown="1">
<summary>2. En una red de enlaces, cada arista tiene una probabilidad de entregar el paquete sin pérdida, y quieres el camino más fiable (el de mayor producto de probabilidades). Adapta Dijkstra sin tocar su código.</summary>

Como en el arbitraje, el logaritmo convierte el producto en suma. Maximizar el producto de probabilidades es minimizar la suma de −log(p). Y como una probabilidad está entre 0 y 1, −log(p) ≥ 0: los pesos son **no negativos** y Dijkstra es válido (en el arbitraje no lo era, porque los tipos de cambio pueden ser mayores que 1).

```python
fiabilidad = {"S": [("A", 0.99), ("B", 0.90)], "A": [("T", 0.80)],
              "B": [("T", 0.95)], "T": []}
pesos_log = {u: [(v, -math.log(p)) for v, p in vec] for u, vec in fiabilidad.items()}
d_log, p_log, _ = dijkstra(pesos_log, "S")
print(camino(p_log, "T"), round(math.exp(-d_log["T"]), 4))  # => ['S', 'B', 'T'] 0.855
```

`S → A → T` empieza con un enlace casi perfecto (0,99) pero sigue con uno malo (0,80): 0,792 en total. `S → B → T` da 0,90 × 0,95 = 0,855. La conversión de vuelta, `exp(−d)`, recupera el producto.
</details>

<details class="ej" markdown="1">
<summary>3. En una app de reparto, el tiempo entre dos cruces depende de la vía, con velocidades de 30 a 120 km/h. Para acelerar las rutas, alguien propone usar A* con la heurística «distancia en línea recta hasta el cliente dividida entre 50 km/h, la velocidad media de la ciudad». ¿Qué le dirías en la revisión?</summary>

Que la heurística **no es admisible**. Si hay una vía rápida a 120 km/h, el tiempo real que falta puede ser bastante menor que «distancia / 50», así que la heurística lo **sobreestima**, y A* puede cerrar la meta por un camino peor sin haber mirado el de la autovía, como el `triple` de antes. La versión admisible divide entre la velocidad **máxima** de la red (120 km/h): ningún camino puede tardar menos que recorrer la línea recta a la máxima velocidad.

Con 120 km/h, la heurística es más pequeña y A* explora más que con 50, pero garantiza el óptimo. Si de verdad interesa ir más rápido a cambio de rutas algo peores, que sea explícito (A* ponderado, con un factor y un margen de error conocidos), con una prueba que compare con Dijkstra en un conjunto de rutas reales. Y si el problema es el rendimiento a gran escala, el siguiente paso no es una heurística más agresiva sino preprocesar el grafo de calles.
</details>
