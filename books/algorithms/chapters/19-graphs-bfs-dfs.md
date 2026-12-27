# Grafos: recorrer en anchura y en profundidad

Hasta ahora, cada estructura del libro tenía una forma fija: una fila (array, lista), una jerarquía (árbol). Muchos problemas reales no tienen esa forma. Los paquetes de tu `pyproject.toml` dependen unos de otros en una red que puede tener rombos y hasta ciclos; los routers de internet se conectan como quiere la geografía y los contratos (capítulos 7 y 10 de *Redes*); las tablas de tu base de datos se referencian con claves ajenas; los usuarios de una red social se siguen entre ellos. Todo eso es un **grafo**: cosas y relaciones entre pares de cosas.

En este capítulo vas a ver cómo se guarda un grafo en memoria (y por qué la opción elegida decide el coste de todo lo demás) y los dos recorridos sobre los que se construye el resto de la parte: la **búsqueda en anchura** (BFS), que encuentra caminos con el menor número de pasos, y la **búsqueda en profundidad** (DFS), que es la base del orden topológico y la detección de ciclos del capítulo 22. Al terminar sabrás por qué los dos cuestan O(n + m), qué fallo típico convierte un BFS correcto en uno cuadrático y cómo recorrer grafos que no existen en memoria, como los estados de un puzle.

## Qué es un grafo

Un **grafo** es un par de conjuntos: los **vértices** (también *nodos*) y las **aristas**, cada una de las cuales une dos vértices. Por convención, `n` es el número de vértices y `m` el de aristas. Con eso se describen cosas muy distintas, según tres preguntas:

- **¿Tiene sentido la arista?** En un grafo **no dirigido**, la arista `A–B` vale en los dos sentidos (una amistad, un cable). En uno **dirigido**, `A → B` no implica `B → A` (seguir a alguien, «el paquete A depende de B»).
- **¿Tiene peso?** Una arista puede llevar un número: kilómetros, latencia, coste. Este capítulo trata grafos **sin pesos** (o, lo que es lo mismo, con todos los pesos iguales a 1); los pesos llegan en el capítulo 20.
- **¿Hay ciclos?** Un **camino** es una sucesión de vértices unidos por aristas; un **ciclo** es un camino que vuelve a su origen sin repetir aristas. Un árbol (parte IV) es justamente un grafo no dirigido, conexo y sin ciclos.

Dos definiciones más que vas a usar todo el rato. El **grado** de un vértice es el número de aristas que tocan en él (en un grafo dirigido se distingue el **grado de entrada** del **de salida**). Y un grafo no dirigido es **conexo** si hay camino entre cualquier par de vértices; si no, se parte en **componentes conexas**, los trozos que sí lo son.

Este es el grafo de ejemplo del capítulo, con ocho vértices y siete aristas, en dos componentes:

```python
aristas = [("A", "B"), ("A", "C"), ("B", "D"), ("C", "D"),
           ("D", "E"), ("E", "F"), ("G", "H")]
vertices = sorted({v for arista in aristas for v in arista})
print(vertices)  # => ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H']
print(len(vertices), len(aristas))  # => 8 7
```

## Contar aristas: grados y densidad

Antes de elegir cómo guardar un grafo conviene saber cuántas aristas puede tener, y aquí aparece un sumatorio. La notación Σ (la letra griega sigma) significa «suma de»: Σ grado(v) es la suma de los grados de todos los vértices. En un grafo no dirigido se cumple siempre:

> Σ grado(v) = 2m

La razón es un recuento doble: cada arista `A–B` suma uno al grado de `A` y uno al de `B`, así que al sumar los grados cuentas cada arista exactamente dos veces. Compruébalo:

```python
grado = {v: 0 for v in vertices}
for a, b in aristas:
    grado[a] += 1
    grado[b] += 1
print(grado["D"], sum(grado.values()), 2 * len(aristas))  # => 3 14 14
```

¿Y cuántas aristas caben como mucho? Si no hay aristas repetidas ni bucles (una arista de un vértice a sí mismo), cada vértice puede unirse a los otros `n − 1`, y cada arista se cuenta desde sus dos extremos: m ≤ n(n − 1)/2. Con 8 vértices, 28 aristas como mucho; con un millón, unos 5 × 10¹¹. Ese número casi nunca se alcanza: en una red social de un millón de usuarios, cada uno sigue a unos cientos, no a todos. Se dice que un grafo es **disperso** cuando `m` está más cerca de `n` que de `n²`, y **denso** en el caso contrario. Casi todos los grafos reales (carreteras, dependencias, enlaces web, redes de routers) son dispersos, y esa observación decide la representación.

## La matriz de adyacencia

La representación más directa numera los vértices de 0 a `n − 1` y guarda una tabla de `n × n`: la casilla `[i][j]` vale 1 si hay arista de `i` a `j`. En un grafo no dirigido la matriz es simétrica.

```python
indice = {v: i for i, v in enumerate(vertices)}
n = len(vertices)
matriz = [[0] * n for _ in range(n)]
for a, b in aristas:
    matriz[indice[a]][indice[b]] = matriz[indice[b]][indice[a]] = 1
print(matriz[indice["D"]])  # => [0, 1, 1, 0, 1, 0, 0, 0]
print(sum(map(sum, matriz)))  # => 14
```

La fila de `D` tiene unos en las columnas de `B`, `C` y `E`, y la suma de toda la matriz vuelve a ser 2m. Lo bueno: saber si existe la arista `(i, j)` es un acceso, O(1). Lo malo es todo lo demás:

- **Memoria**: n² casillas, haya las aristas que haya. Con un bit por casilla y un millón de vértices son 10¹² bits, 125 GB, para guardar quizá 10⁷ aristas.
- **Recorrer los vecinos** de un vértice obliga a leer su fila entera: O(n) aunque tenga dos vecinos. Un recorrido completo del grafo, que visita los vecinos de todos los vértices, cuesta O(n²).

La matriz tiene sentido en grafos densos y pequeños (unos pocos miles de vértices) y en algoritmos que de verdad preguntan por pares arbitrarios, como el de Floyd-Warshall para las distancias entre todos los pares, que verás de pasada en el capítulo 20.

## Las listas de adyacencia

La alternativa guarda, para cada vértice, solo la lista de sus vecinos. En Python, un diccionario de listas:

```python
def lista_adyacencia(aristas, dirigido=False):
    ady = {}
    for a, b in aristas:
        ady.setdefault(a, []).append(b)
        ady.setdefault(b, [])
        if not dirigido:
            ady[b].append(a)
    return ady

g = lista_adyacencia(aristas)
print(g["D"], g["H"])  # => ['B', 'C', 'E'] ['G']
print(sum(len(vecinos) for vecinos in g.values()))  # => 14
```

La memoria es proporcional a n + m (cada arista no dirigida aparece dos veces, una en cada extremo), y recorrer los vecinos de `u` cuesta O(grado(u)): justo lo que hay que leer. Preguntar «¿existe `u–v`?» sube a O(grado(u)), porque hay que buscar en la lista; si esa pregunta es frecuente, cambia las listas por conjuntos y vuelve a ser O(1) en promedio (capítulo 7), a cambio de más memoria y de perder el orden de los vecinos.

| Operación | Matriz | Listas |
|---|---|---|
| Memoria | n² | n + m |
| ¿Existe la arista `(u, v)`? | O(1) | O(grado(u)) |
| Recorrer los vecinos de `u` | O(n) | O(grado(u)) |
| Recorrer todo el grafo | O(n²) | O(n + m) |

Las listas de Python son cómodas pero dispersan la memoria: cada lista es un objeto aparte con su array de punteros, y cada vecino es un puntero a otro objeto (capítulo 8 de *Python por dentro*). Cuando el grafo es grande y no cambia, las bibliotecas numéricas usan el formato **CSR** (*compressed sparse row*, el de las matrices dispersas `csr_matrix` de SciPy): todas las listas de vecinos pegadas en un único array, `vecinos`, y un segundo array, `inicio`, con dónde empieza la lista de cada vértice. Los vecinos de `v` son `vecinos[inicio[v]]` hasta `vecinos[inicio[v + 1] − 1]`. Son dos arrays de enteros contiguos, sin un solo puntero, que el *prefetcher* recorre de maravilla (capítulo 12 de *Cómo funciona un ordenador*).

![Tres representaciones del mismo grafo dirigido de seis vértices, numerados del 0 al 5, con siete aristas: 0→1, 0→2, 1→3, 2→3, 3→4, 3→5 y 4→5. Arriba a la izquierda, el grafo dibujado. Arriba a la derecha, su matriz de adyacencia de 6 por 6, con unos (destacados) en las casillas fila 0 columna 1, fila 0 columna 2, fila 1 columna 3, fila 2 columna 3, fila 3 columna 4, fila 3 columna 5 y fila 4 columna 5, y ceros en las 29 restantes. Abajo, el formato CSR: el array inicio, de siete casillas, vale 0, 2, 3, 4, 6, 7, 7; el array vecinos, de siete casillas, vale 1, 2, 3, 3, 4, 5, 5. Unas flechas indican que los vecinos del vértice 3 son las casillas 4 y 5 de vecinos (los valores 4 y 5), de inicio[3] = 4 a inicio[4] − 1 = 5.](figures/19-adjacency.svg "Matriz, y listas pegadas en formato CSR")

En C, construir el CSR desde una lista de aristas son dos pasadas: contar cuántas aristas salen de cada vértice, acumular esos recuentos para obtener `inicio` (una **suma de prefijos**: cada posición es la suma de las anteriores) y colocar cada destino en su hueco. Después, el BFS de la sección siguiente se escribe con dos arrays de enteros como cola y distancias:

```c
#include <stdio.h>

#define N 6
#define M 7

int main(void) {
    int origen[M] = {0, 0, 1, 2, 3, 3, 4};
    int destino[M] = {1, 2, 3, 3, 4, 5, 5};
    int inicio[N + 1] = {0};
    for (int i = 0; i < M; i++) inicio[origen[i] + 1]++;      // contar salidas
    for (int v = 0; v < N; v++) inicio[v + 1] += inicio[v];   // suma de prefijos
    int vecinos[M], hueco[N];
    for (int v = 0; v < N; v++) hueco[v] = inicio[v];
    for (int i = 0; i < M; i++) vecinos[hueco[origen[i]]++] = destino[i];
    printf("%d %d %d %d %d %d %d\n", inicio[0], inicio[1], inicio[2], inicio[3],
           inicio[4], inicio[5], inicio[6]);  // => 0 2 3 4 6 7 7

    int dist[N], cola[N], cabeza = 0, fin = 0;   // cada vértice entra una vez: basta N
    for (int v = 0; v < N; v++) dist[v] = -1;
    dist[0] = 0;
    cola[fin++] = 0;
    while (cabeza < fin) {
        int u = cola[cabeza++];
        for (int k = inicio[u]; k < inicio[u + 1]; k++) {
            int v = vecinos[k];
            if (dist[v] < 0) {
                dist[v] = dist[u] + 1;
                cola[fin++] = v;
            }
        }
    }
    printf("%d %d %d %d %d %d\n", dist[0], dist[1], dist[2], dist[3], dist[4],
           dist[5]);  // => 0 1 1 2 3 3
    return 0;
}
```

Para el millón de vértices y diez millones de aristas no dirigidas de antes, con enteros de 4 bytes, el CSR ocupa (10⁶ + 1) × 4 + 2 × 10⁷ × 4 bytes, unos 84 MB, frente a los 125 GB de la matriz de bits: unas mil quinientas veces menos.

## Búsqueda en anchura

La primera pregunta que se le hace a un grafo es «¿desde aquí, adónde puedo llegar, y en cuántos pasos?». La **búsqueda en anchura** (*breadth-first search*, BFS) la responde explorando por capas: primero el origen, luego todos sus vecinos (a distancia 1), luego los vecinos de esos que aún no hayas visto (a distancia 2), y así. Para visitar en ese orden hace falta una **cola** (FIFO, capítulo 6): lo que se descubre antes se explora antes. En Python, `collections.deque`, que saca por la izquierda en O(1), y no una `list`, cuyo `pop(0)` desplaza todo el array.

```python
from collections import deque

def bfs(ady, origen):
    dist, padre = {origen: 0}, {origen: None}
    cola = deque([origen])
    while cola:
        u = cola.popleft()
        for v in ady[u]:
            if v not in dist:          # se marca al descubrirlo, no al sacarlo
                dist[v] = dist[u] + 1
                padre[v] = u
                cola.append(v)
    return dist, padre

dist, padre = bfs(g, "A")
print(dist)  # => {'A': 0, 'B': 1, 'C': 1, 'D': 2, 'E': 3, 'F': 4}
```

`dist` hace a la vez de conjunto de visitados: un vértice está en el diccionario desde que se descubre. `G` y `H` no aparecen porque no se puede llegar a ellos desde `A`. Esta es la evolución de la cola:

| Paso | Sale | Descubre | Cola después |
|---|---|---|---|
| 0 | — | `A` (0) | `A` |
| 1 | `A` | `B` (1), `C` (1) | `B C` |
| 2 | `B` | `D` (2) | `C D` |
| 3 | `C` | nada (`A` y `D` ya vistos) | `D` |
| 4 | `D` | `E` (3) | `E` |
| 5 | `E` | `F` (4) | `F` |
| 6 | `F` | nada | vacía |

![El grafo de ejemplo con sus ocho vértices colocados en columnas según su distancia a A en el BFS. Columna 0: A. Columna 1: B arriba y C abajo. Columna 2: D. Columna 3: E. Columna 4: F. Las aristas del árbol del BFS, que unen cada vértice con su padre, van gruesas y destacadas: A–B, A–C, B–D, D–E y E–F. La arista C–D, que no forma parte del árbol, va discontinua: une dos vértices de capas contiguas. Aparte, a la derecha y en gris, la otra componente: G unido a H, que el BFS desde A no alcanza.](figures/19-bfs-levels.svg "El BFS desde A: capas por distancia y árbol de padres")

El diccionario `padre` forma un árbol, el **árbol del BFS**: cada vértice apunta a aquel desde el que se descubrió. La arista `C–D` no está en él porque `D` ya se había descubierto desde `B`.

## Por qué BFS cuesta O(n + m)

Lee el bucle contando operaciones en lugar de mirar su anidamiento. Hay dos bucles, pero el interior no se ejecuta `n` veces por cada vuelta del exterior:

- Cada vértice alcanzable **entra en la cola una sola vez**, porque se marca en el momento de entrar y no vuelve a entrar. El `while` da, por tanto, una vuelta por vértice: n vueltas como mucho.
- Cuando un vértice `u` sale, el `for` recorre sus `grado(u)` vecinos. Sumando para todos los vértices, Σ grado(u) = 2m en un grafo no dirigido (m en uno dirigido).

En total, O(n + m). Instrumenta el BFS y compruébalo con un grafo aleatorio conexo de mil vértices: un anillo (cada `i` unido a `i + 1`, que garantiza que es conexo) más 4 000 aristas al azar.

```python
import random

def bfs_contado(ady, origen):
    visto = {origen}
    cola = deque([origen])
    sacados = examinadas = 0
    while cola:
        u = cola.popleft()
        sacados += 1
        for v in ady[u]:
            examinadas += 1
            if v not in visto:
                visto.add(v)
                cola.append(v)
    return sacados, examinadas

azar = random.Random(19)
anillo = [(i, (i + 1) % 1000) for i in range(1000)]
extra = []
while len(extra) < 4000:
    a, b = azar.randrange(1000), azar.randrange(1000)
    if a != b:
        extra.append((a, b))
grande = lista_adyacencia(anillo + extra)
print(bfs_contado(grande, 0))  # => (1000, 10000)
```

Mil vértices sacados y diez mil aristas examinadas: exactamente n y 2m. Con la matriz, cada vértice sacado leería su fila de mil casillas: un millón de lecturas para el mismo resultado, cien veces más. La diferencia no es una constante: crece con n, porque una es O(n + m) y la otra O(n²).

### El fallo que lo vuelve cuadrático

En revisiones de código (y en código generado por IA) aparece a menudo esta variante, que marca el vértice como visitado **al sacarlo** de la cola en lugar de al meterlo:

```python
def bfs_marcando_tarde(ady, origen):
    visto = set()
    cola = deque([origen])
    metidos = 1
    while cola:
        u = cola.popleft()
        if u in visto:
            continue
        visto.add(u)
        for v in ady[u]:
            if v not in visto:
                cola.append(v)
                metidos += 1
    return len(visto), metidos

completo = {u: [v for v in range(50) if v != u] for u in range(50)}
print(bfs_contado(completo, 0)[0], bfs_marcando_tarde(completo, 0))  # => 50 (50, 1226)
```

Da el mismo conjunto de vértices, así que las pruebas pasan, pero en el grafo completo de 50 vértices (todos unidos con todos) mete 1 226 elementos en la cola en lugar de 50: un vértice entra una vez por cada vecino que lo ve antes de que se procese. En el peor caso la cola crece hasta O(m) elementos; con distancias, además, la variante asigna `dist` varias veces si no se tiene cuidado. La regla: **marca al descubrir**.

## Caminos más cortos sin pesos

El BFS resuelve de paso el problema del camino con menos aristas. Para reconstruirlo, sigue los padres desde el destino hasta el origen y da la vuelta a la lista:

```python
def camino(padre, destino):
    if destino not in padre:
        return None
    ruta = []
    while destino is not None:
        ruta.append(destino)
        destino = padre[destino]
    return ruta[::-1]

print(camino(padre, "F"))  # => ['A', 'B', 'D', 'E', 'F']
print(camino(padre, "H"))  # => None
```

¿Por qué es el más corto? Por un **invariante** (capítulo 4) que se demuestra por inducción sobre los pasos del bucle: *en todo momento, las distancias de los vértices de la cola, de la cabeza al final, no decrecen y se diferencian en 1 como mucho*. Al principio solo está el origen, con 0. Si se cumple antes de un paso, sale la cabeza, con la distancia mínima `d`, y entran sus vecinos nuevos con `d + 1`, al final, detrás de vértices con `d` o `d + 1`: se sigue cumpliendo. Consecuencia: los vértices salen de la cola en orden de distancia no decreciente, como capas. Si un vértice `v` a distancia real `k` recibiera una distancia mayor, el vértice anterior a `v` en un camino óptimo (a distancia `k − 1`) habría salido antes que el que lo descubrió y lo habría descubierto él con `k`. Contradicción.

Esto solo vale si todas las aristas «miden» lo mismo. Con pesos distintos, el camino de menos aristas no es el más corto, y hará falta el algoritmo de Dijkstra (capítulo 20), que cambia la cola por una cola de prioridad.

## Búsqueda en profundidad

La **búsqueda en profundidad** (*depth-first search*, DFS) hace lo contrario: desde cada vértice, se adentra por el primer vecino no visitado tan lejos como puede y solo retrocede cuando se queda sin salidas, como quien recorre un laberinto con la mano en la pared. Lo natural es escribirla con recursión, que usa la pila de llamadas (capítulo 4) para recordar por dónde volver:

```python
def dfs(ady, origen):
    entrada, salida, reloj = {}, {}, [0]

    def visitar(u):
        entrada[u] = reloj[0]
        reloj[0] += 1
        for v in ady[u]:
            if v not in entrada:
                visitar(v)
        salida[u] = reloj[0]
        reloj[0] += 1

    visitar(origen)
    return entrada, salida

entrada, salida = dfs(g, "A")
print(list(entrada))  # => ['A', 'B', 'D', 'C', 'E', 'F']
print([(v, entrada[v], salida[v]) for v in "ABCD"])  # => [('A', 0, 11), ('B', 1, 10), ('C', 3, 4), ('D', 2, 9)]
```

(`reloj` es una lista de un elemento para que la función interior pueda modificarlo sin `nonlocal`; las dos opciones valen.)

El DFS apunta dos instantes por vértice: cuándo **entra** (se descubre) y cuándo **sale** (ha terminado con todos sus descendientes). Desde `A` baja a `B`, a `D` y a `C`; `C` no tiene vecinos nuevos y sale en el instante 4; se vuelve a `D`, que sigue por `E` y `F`, y todo se va cerrando hacia atrás.

![El grafo de ejemplo de la componente de A, con cada vértice anotado con su instante de entrada y de salida en el DFS desde A: A 0/11, B 1/10, D 2/9, C 3/4, E 5/8, F 6/7. Las aristas del árbol del DFS, por las que se descubrió cada vértice, van gruesas y destacadas: A–B, B–D, D–C, D–E y E–F. La arista A–C, que el DFS encuentra cuando C ya está visitado, va discontinua. Los intervalos están anidados: el de C, de 3 a 4, está dentro del de D, de 2 a 9, que está dentro del de B y del de A.](figures/19-dfs-times.svg "El DFS desde A: instantes de entrada y salida")

Los instantes forman intervalos que nunca se cruzan: o uno está dentro del otro (uno es descendiente del otro en el árbol del DFS) o son disjuntos. Es el **teorema del paréntesis**, y es lo que hace útil al DFS: en el capítulo 22, ordenar los vértices por instante de salida decreciente da un orden topológico, y una arista hacia un vértice que ha entrado pero aún no ha salido delata un ciclo. El coste es el mismo que el del BFS, O(n + m), por el mismo recuento: cada vértice se visita una vez y cada lista de vecinos se recorre una vez.

## DFS sin recursión

La versión recursiva tiene un límite muy concreto en Python: el intérprete corta la recursión a unas 1 000 llamadas de profundidad (`sys.getrecursionlimit()`), y un DFS sobre un grafo con forma de cadena larga baja tantos niveles como vértices tenga la cadena:

```python
cadena = {i: [i + 1] for i in range(4999)}
cadena[4999] = []
try:
    dfs(cadena, 0)
    resultado = "terminado"
except RecursionError:
    resultado = "RecursionError"
print(resultado)  # => RecursionError
```

Subir el límite con `sys.setrecursionlimit` es una tirita peligrosa: si la pila de C se agota antes que el límite, el proceso muere sin excepción. La solución robusta es llevar tú la pila. Pero cuidado con la versión que se escribe de memoria, «mete todos los vecinos en una pila y saca»: visita los vértices en otro orden y, sobre todo, no sabe cuándo termina un vértice, así que pierde los instantes de salida. Para imitar exactamente a la recursión, la pila guarda **un iterador por vértice**, el punto por el que iba su bucle `for`:

```python
def dfs_iterativo(ady, origen):
    orden, visto = [origen], {origen}
    pila = [iter(ady[origen])]
    while pila:
        for v in pila[-1]:            # continúa donde se quedó ese vértice
            if v not in visto:
                visto.add(v)
                orden.append(v)
                pila.append(iter(ady[v]))
                break                 # baja al hijo; el padre seguirá luego
        else:
            pila.pop()                # sin vecinos nuevos: el vértice sale
    return orden

print(dfs_iterativo(g, "A"))  # => ['A', 'B', 'D', 'C', 'E', 'F']
print(len(dfs_iterativo(cadena, 0)))  # => 5000
```

El `for … else` ejecuta el `else` solo si el bucle termina sin `break`: es decir, cuando el iterador de la cima se agota y ese vértice ha terminado. El punto donde se hace `pila.pop()` es el instante de salida. Es exactamente la técnica que usa `graphlib` de la biblioteca estándar para buscar ciclos: en su código fuente (Lib/graphlib.py, método `_find_cycle`) hay una pila paralela con el método `__next__` del iterador de los sucesores de cada vértice del camino. La memoria extra es O(n) en el peor caso, pero en el *heap*, no en la pila de C.

## Componentes conexas

Un BFS (o un DFS) desde un vértice encuentra su componente entera. Para encontrarlas todas, recorre los vértices y lanza un recorrido desde cada uno que aún no tenga componente:

```python
def componentes(ady):
    comp = {}
    for s in ady:
        if s in comp:
            continue
        comp[s] = s                      # cada componente se nombra por su primer vértice
        cola = deque([s])
        while cola:
            u = cola.popleft()
            for v in ady[u]:
                if v not in comp:
                    comp[v] = s
                    cola.append(v)
    return comp

comp = componentes(g)
grupos = {}
for v, raiz in comp.items():
    grupos.setdefault(raiz, []).append(v)
print(list(grupos.values()))  # => [['A', 'B', 'C', 'D', 'E', 'F'], ['G', 'H']]
```

Aunque haya un bucle exterior y BFS dentro, el total sigue siendo O(n + m): cada vértice entra en una cola una sola vez en toda la ejecución, no una vez por BFS. Es la misma lectura del coste que antes, aplicada a todo el grafo.

Aplicaciones directas: detectar que una red se ha partido en islas tras caer un enlace, agrupar registros duplicados que comparten un email o un teléfono (el capítulo 21 lo resuelve sin rehacer el recorrido cada vez que llega una arista nueva, con *union-find*), o encontrar los grupos de microservicios que nunca se hablan entre sí.

## Grafos implícitos

Hasta aquí el grafo estaba en memoria. Muchas veces no lo está, ni cabe: los vértices son **estados** y las aristas, **movimientos** que se calculan sobre la marcha. A BFS le basta con una función que dé los vecinos de un estado.

El clásico de las jarras: tienes una de 3 litros y otra de 5, sin marcas, y un grifo. ¿Cómo mides exactamente 4 litros? Un estado es el par `(litros en la de 3, litros en la de 5)`, y los movimientos son llenar una jarra, vaciarla o verter una en la otra hasta que la primera se vacíe o la segunda se llene:

```python
def movimientos(estado, capacidad=(3, 5)):
    a, b = estado
    ca, cb = capacidad
    vierte_ab = min(a, cb - b)
    vierte_ba = min(b, ca - a)
    return [(ca, b), (a, cb), (0, b), (a, 0),
            (a - vierte_ab, b + vierte_ab), (a + vierte_ba, b - vierte_ba)]

def bfs_estados(inicio, es_meta, vecinos):
    padre = {inicio: None}
    cola = deque([inicio])
    while cola:
        u = cola.popleft()
        if es_meta(u):
            return camino(padre, u), len(padre)
        for v in vecinos(u):
            if v not in padre:
                padre[v] = u
                cola.append(v)
    return None, len(padre)

ruta, explorados = bfs_estados((0, 0), lambda e: 4 in e, movimientos)
print(ruta)  # => [(0, 0), (0, 5), (3, 2), (0, 2), (2, 0), (2, 5), (3, 4)]
print(len(ruta) - 1, explorados)  # => 6 15
```

Seis movimientos, y es la solución más corta por lo que demostraste antes; para encontrarla, el BFS ha generado 15 de los estados posibles. El grafo no se ha construido nunca entero. Con este esquema se resuelven puzles, se buscan los pasos mínimos entre dos configuraciones (el número mínimo de cambios en una escalera de palabras, por ejemplo) y se recorren laberintos, donde los vértices son casillas y los vecinos, las casillas libres de alrededor:

```python
laberinto = ["S.#.....",
             ".##.###.",
             "....#...",
             ".##...#M"]

def casillas_vecinas(casilla):
    f, c = casilla
    for df, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        nf, nc = f + df, c + dc
        if 0 <= nf < len(laberinto) and 0 <= nc < len(laberinto[0]) \
                and laberinto[nf][nc] != "#":
            yield nf, nc

ruta, explorados = bfs_estados((0, 0), lambda e: laberinto[e[0]][e[1]] == "M",
                               casillas_vecinas)
print(len(ruta) - 1, explorados)  # => 12 22
```

![Un laberinto de 4 filas por 8 columnas. Las casillas oscuras son muros: fila 0, columna 2; fila 1, columnas 1, 2, 4, 5 y 6; fila 2, columna 4; fila 3, columnas 1, 2 y 6. Cada casilla libre lleva escrita su distancia en pasos desde la salida S, en la esquina superior izquierda (fila 0, columna 0). Fila 0: 0, 1, muro, 7, 8, 9, 10, 11. Fila 1: 1, muro, muro, 6, muro, muro, muro, 12. Fila 2: 2, 3, 4, 5, muro, 9, 10, 11. Fila 3: 3, muro, muro, 6, 7, 8, muro, 12 (la meta M, en la esquina inferior derecha). Las casillas de un camino mínimo de 12 pasos van destacadas, desde S: baja por la columna 0 hasta la fila 2, va a la derecha hasta la columna 3, baja a la fila 3, sigue a la derecha hasta la columna 5, sube a la fila 2, sigue a la derecha hasta la columna 7 y baja a la meta.](figures/19-maze-bfs.svg "BFS en un laberinto: la distancia de cada casilla a la salida")

La meta está a 12 pasos. Para encontrarla, el BFS ha descubierto las 22 casillas libres del laberinto, todas: explora cada capa entera antes de pasar a la siguiente, y la meta está entre las más lejanas. Es su forma de garantizar el mínimo, y su punto débil: no tiene ninguna idea de hacia dónde queda la meta. En el capítulo 20, A* usa una estimación de lo que falta para explorar primero hacia la meta.

## BFS o DFS

Los dos visitan lo mismo y cuestan O(n + m). Se eligen por lo que dejan de paso:

- **BFS** da **distancias en número de aristas** y caminos mínimos sin pesos. Úsalo para «a cuántos saltos está», «el menor número de movimientos», «los amigos de mis amigos» (dos capas y paras), o un rastreador web que quiere las páginas cercanas a la portada antes que las profundas.
- **DFS** da la **estructura**: instantes de entrada y salida, árbol de descendientes, ciclos, orden topológico (capítulo 22), componentes fuertemente conexas, puntos de articulación. Úsalo también cuando solo te importa si algo es alcanzable y prefieres no guardar una capa entera.

La memoria también los separa. El BFS guarda en la cola toda la frontera, que en un grafo muy ramificado puede ser enorme (en un árbol con 10 hijos por nodo, la capa 6 tiene un millón de vértices). El DFS guarda solo el camino actual, que en ese mismo árbol mide 6. En grafos implícitos gigantes (el ajedrez, un espacio de configuraciones) eso decide entre poder buscar o no, y lleva a la **profundización iterativa**: DFS limitados a profundidad 1, 2, 3…, que encuentran el camino más corto como el BFS con la memoria del DFS, a cambio de repetir el trabajo de las capas superiores.

## Resumen

- Un grafo son **vértices** y **aristas**, dirigidas o no, con o sin peso. Σ grado(v) = 2m en un grafo no dirigido. Los grafos reales casi siempre son **dispersos** (m mucho menor que n²).
- La **matriz de adyacencia** responde «¿existe la arista?» en O(1), pero ocupa n² y recorre vecinos en O(n). Las **listas de adyacencia** ocupan n + m y recorren vecinos en O(grado). El formato **CSR** pega todas las listas en dos arrays contiguos.
- **BFS** explora por capas con una cola: da la distancia en aristas y, con los padres, el camino mínimo. Cuesta O(n + m) porque cada vértice entra una vez en la cola y cada lista de vecinos se recorre una vez.
- Hay que **marcar al descubrir**: marcar al sacar mete un vértice en la cola una vez por cada vecino.
- **DFS** se adentra antes de retroceder. Sus instantes de entrada y salida forman intervalos anidados, la base del orden topológico y la detección de ciclos.
- La recursión de Python se corta hacia los 1 000 niveles: un DFS robusto usa una pila de **iteradores**, como `graphlib`.
- Un recorrido desde cada vértice no visitado encuentra las **componentes conexas** en O(n + m) en total.
- En un **grafo implícito**, los vecinos se calculan con una función: así se buscan soluciones mínimas a puzles y caminos en laberintos sin construir el grafo.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Tienes dos grafos: uno de carreteras con 10⁵ cruces y 3 × 10⁵ tramos, y otro con las 2 000 estaciones de una red de sensores en la que casi todas se ven entre sí (1,5 millones de pares). ¿Matriz o listas para cada uno? Calcula la memoria de cada opción con un bit por casilla de la matriz y 4 bytes por entero en un CSR no dirigido.</summary>

```python
def memoria(n, m):
    matriz_mb = n * n / 8 / 1e6
    csr_mb = ((n + 1) * 4 + 2 * m * 4) / 1e6
    return round(matriz_mb, 1), round(csr_mb, 1)

print(memoria(10**5, 3 * 10**5))  # => (1250.0, 2.8)
print(memoria(2000, 1_500_000))  # => (0.5, 12.0)
```

Las carreteras son un grafo muy disperso (cada cruce tiene unos 6 tramos de media, contando los dos sentidos): la matriz ocuparía 1,25 GB casi vacíos frente a 2,8 MB del CSR, y además cada recorrido de vecinos leería 10⁵ casillas. Listas sin dudarlo.

La red de sensores es densa: de los 2 000 × 1 999 / 2 ≈ 2 millones de pares posibles, están 1,5 millones. Aquí la matriz de bits (0,5 MB) ocupa **menos** que el CSR (12 MB), responde en O(1) si dos sensores se ven, y recorrer una fila de 2 000 bits cuando hay unos 1 500 vecinos no desperdicia casi nada. Es el caso en que la matriz gana: grafo denso y pequeño.
</details>

<details class="ej" markdown="1">
<summary>2. Un grafo es bipartito si puedes pintar sus vértices de dos colores de forma que toda arista una vértices de colores distintos (por ejemplo, alumnos y asignaturas). Escribe <code>bipartito(ady)</code> con BFS y pruébalo con un cuadrado y con un triángulo.</summary>

Pinta el origen de 0 y, al descubrir cada vecino, del color contrario al de quien lo descubre. Si alguna arista une dos vértices ya pintados del mismo color, no es bipartito. Hay que lanzarlo desde cada componente:

```python
def bipartito(ady):
    color = {}
    for s in ady:
        if s in color:
            continue
        color[s] = 0
        cola = deque([s])
        while cola:
            u = cola.popleft()
            for v in ady[u]:
                if v not in color:
                    color[v] = 1 - color[u]
                    cola.append(v)
                elif color[v] == color[u]:
                    return False
    return True

cuadrado = lista_adyacencia([(1, 2), (2, 3), (3, 4), (4, 1)])
triangulo = lista_adyacencia([(1, 2), (2, 3), (3, 1)])
print(bipartito(cuadrado), bipartito(triangulo), bipartito(g))  # => True False True
```

El color que da el BFS es la paridad de la distancia al origen. Una arista entre dos vértices del mismo color une dos vértices a la misma distancia o a distancias de la misma paridad, y eso cierra un ciclo de longitud impar (el triángulo tiene longitud 3). De hecho, un grafo es bipartito si y solo si no tiene ciclos impares. El grafo del capítulo lo es: su único ciclo, `A–B–D–C–A`, tiene cuatro aristas. El coste es el de un BFS por componente, O(n + m) en total.
</details>

<details class="ej" markdown="1">
<summary>3. En el sistema de permisos de tu empresa, un grupo puede contener usuarios y otros grupos. Alguien escribió <code>pertenece(usuario, grupo)</code> recursivo, sin conjunto de visitados, y la aplicación se cuelga desde que un administrador metió por error el grupo <code>devs</code> dentro de <code>backend</code>, que ya estaba dentro de <code>devs</code>. Explica qué pasa y escribe una versión correcta.</summary>

Los grupos y sus miembros forman un grafo dirigido (grupo → miembro). Mientras era un árbol, la recursión sin visitados funcionaba; el error del administrador creó un ciclo `devs → backend → devs`, y la función, si el usuario no está, da vueltas a ese ciclo hasta agotar la recursión (o, en un lenguaje sin límite, hasta agotar la pila). Es un recorrido de grafo, y necesita su conjunto de visitados:

```python
miembros = {
    "devs": ["ana", "backend"],
    "backend": ["luis", "devs"],      # el ciclo del error
    "ops": ["eva"],
}

def pertenece(usuario, grupo):
    visto = {grupo}
    pila = [grupo]
    while pila:
        actual = pila.pop()
        for m in miembros.get(actual, []):
            if m == usuario:
                return True
            if m in miembros and m not in visto:
                visto.add(m)
                pila.append(m)
    return False

print(pertenece("luis", "devs"), pertenece("eva", "devs"))  # => True False
```

Es un DFS con pila explícita: cada grupo se expande una vez, así que el coste es lineal en el número de pertenencias aunque haya ciclos, y no depende del límite de recursión. Dos mejoras de producción: avisar del ciclo (capítulo 22) en lugar de tolerarlo en silencio, y, si la consulta es muy frecuente, precalcular el cierre (todos los usuarios efectivos de cada grupo) al guardar los cambios en lugar de recorrer en cada petición.
</details>
