# Union-find y árboles de expansión mínima

En el capítulo 19 encontraste las componentes conexas de un grafo con un recorrido. Funciona si el grafo está quieto. Pero imagina que las aristas llegan de una en una: un servicio de cuentas recibe un flujo de eventos «estas dos cuentas comparten email» y, entre evento y evento, le preguntan «¿son la misma persona estas dos cuentas?». Repetir un BFS por pregunta cuesta O(n + m) cada vez. Lo que hace falta es una estructura que **una** grupos y responda **a qué grupo pertenece** un elemento casi en tiempo constante. Se llama *union-find* (o conjuntos disjuntos), y con dos trucos de pocas líneas consigue un coste por operación que, en la práctica, no pasa de 4 o 5 pasos.

Con ella llega el segundo tema del capítulo: el **árbol de expansión mínima**, la forma más barata de conectar todos los vértices de un grafo (cablear oficinas, tender tuberías, agrupar datos parecidos). Verás los dos algoritmos clásicos, **Kruskal**, que se apoya en union-find, y **Prim**, que se apoya en el montículo (capítulo 15), y por qué una estrategia voraz da aquí la solución óptima.

## El problema: conectividad que cambia

Una estructura *union-find* mantiene `n` elementos repartidos en grupos disjuntos (ningún elemento está en dos) y ofrece dos operaciones:

- `find(x)`: devuelve un **representante** del grupo de `x`. Dos elementos están en el mismo grupo si y solo si sus `find` coinciden.
- `union(a, b)`: junta el grupo de `a` con el de `b`.

Al principio, cada elemento está solo. Los grupos que forma son justamente las componentes conexas del grafo cuyas aristas son las `union` hechas hasta el momento, pero sin guardar las aristas: solo importa quién está con quién.

La representación es un **bosque**: cada grupo es un árbol y su raíz es el representante. Cada elemento solo guarda un puntero a su padre, así que todo cabe en un array de enteros, `padre`, donde `padre[x] == x` significa «`x` es una raíz». `find` sube por los padres hasta la raíz; `union` cuelga una raíz de la otra.

```python
class UnionFindIngenuo:
    def __init__(self, n):
        self.padre = list(range(n))
        self.pasos = 0                      # punteros seguidos en total

    def find(self, x):
        while self.padre[x] != x:
            x = self.padre[x]
            self.pasos += 1
        return x

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.padre[ra] = rb             # cuelga la raíz de a de la de b

uf = UnionFindIngenuo(8)
for a, b in [(0, 1), (2, 3), (1, 3), (4, 5)]:
    uf.union(a, b)
print(uf.padre)  # => [1, 3, 3, 3, 5, 5, 6, 7]
print(uf.find(0) == uf.find(2), uf.find(0) == uf.find(4))  # => True False
```

Tras las cuatro uniones hay cuatro grupos: `{0, 1, 2, 3}` con raíz 3, `{4, 5}` con raíz 5, y 6 y 7 solos. El 0 llega a su raíz en dos saltos: 0 → 1 → 3.

![Arriba, un bosque de cuatro árboles dibujado con flechas de hijo a padre. Primer árbol: la raíz 3, con dos hijos, 1 y 2; el 0 cuelga de 1. Segundo árbol: la raíz 5, con el 4 como hijo. Tercer y cuarto árbol: 6 y 7, solos. Las raíces van destacadas. Abajo, el array padre de ocho casillas, índices 0 a 7, con los valores 1, 3, 3, 3, 5, 5, 6, 7: las casillas 3, 5, 6 y 7 (las raíces, que apuntan a sí mismas) van destacadas.](figures/21-union-find-forest.svg "Los grupos como un bosque, guardado en un solo array")

## Por qué el ingenuo puede ser lento

El coste de `find` es la **altura** del árbol, y nada impide que el árbol degenere en una cadena. Basta con unir siempre el grupo grande bajo el pequeño:

```python
n = 1000
uf = UnionFindIngenuo(n)
for i in range(n - 1):
    uf.union(i, i + 1)        # la raíz de i (que es i) cuelga de i + 1
pasos_uniones = uf.pasos
for _ in range(n):
    uf.find(0)
print(pasos_uniones, uf.pasos - pasos_uniones)  # => 0 999000
```

Las uniones salen gratis (cada `i` todavía es raíz cuando se une), pero dejan una cadena 0 → 1 → … → 999, y cada `find(0)` recorre 999 punteros: casi un millón de pasos para mil consultas. Es el mismo problema que el árbol binario de búsqueda degenerado del capítulo 14, y se arregla con la misma idea: no dejar que la altura crezca.

## Unión por rango

La primera mejora decide **qué raíz cuelga de cuál**: el árbol más bajo bajo el más alto. Así, unir dos árboles no aumenta la altura salvo que los dos midan lo mismo, y en ese caso solo la aumenta en uno. Como medir la altura exacta es caro de mantener, se guarda una cota, el **rango** de cada raíz: empieza en 0 y sube en uno cuando se unen dos raíces del mismo rango.

¿Cuánto puede crecer la altura así? Vamos a demostrar por inducción que *un árbol cuya raíz tiene rango r tiene al menos 2ʳ elementos*.

- Con r = 0, un árbol tiene al menos 1 = 2⁰ elementos.
- Una raíz solo pasa a rango r + 1 al unir dos árboles de rango r. Por hipótesis, cada uno tiene al menos 2ʳ elementos; juntos, al menos 2ʳ + 2ʳ = 2ʳ⁺¹.

Como no hay más de n elementos, 2ʳ ≤ n, es decir, r ≤ log₂ n (el logaritmo en base 2 es el exponente al que hay que elevar 2 para obtener n, capítulo 2). Y la altura nunca supera el rango. Con un millón de elementos, ningún `find` sube más de 20 pasos (2²⁰ ≈ 1,05 millones).

El peor caso es unir árboles iguales una y otra vez: pares, luego pares de pares… Con 1 024 elementos la altura llega justo a 10 = log₂ 1 024:

```python
class UnionPorRango(UnionFindIngenuo):
    def __init__(self, n):
        super().__init__(n)
        self.rango = [0] * n

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return False
        if self.rango[ra] < self.rango[rb]:
            ra, rb = rb, ra                 # ra es ahora la de rango mayor o igual
        self.padre[rb] = ra
        if self.rango[ra] == self.rango[rb]:
            self.rango[ra] += 1
        return True

def altura(uf, x):
    h = 0
    while uf.padre[x] != x:
        x, h = uf.padre[x], h + 1
    return h

uf = UnionPorRango(1024)
paso = 1
while paso < 1024:
    for i in range(0, 1024, 2 * paso):
        uf.union(i, i + paso)               # une dos árboles de tamaño paso
    paso *= 2
print(max(altura(uf, x) for x in range(1024)), max(uf.rango))  # => 10 10
```

Ahora `union` devuelve si ha unido algo, que es justo lo que necesitará Kruskal. Con la cadena de antes, la unión por rango no deja crecer nada: cada `union(i, i + 1)` cuelga el elemento solo, de rango 0, bajo la raíz que ya existe, y todos los `find` dan un paso.

## Compresión de caminos

La segunda mejora aprovecha el trabajo de `find`: ya que has subido de `x` a la raíz, haz que todos los nodos del camino apunten **directamente** a la raíz. La próxima vez que preguntes por cualquiera de ellos, llegarás en un paso.

```python
class UnionFind(UnionPorRango):
    def find(self, x):
        raiz = x
        while self.padre[raiz] != raiz:
            raiz = self.padre[raiz]
            self.pasos += 1
        while self.padre[x] != raiz:                 # segunda pasada: aplanar
            self.padre[x], x = raiz, self.padre[x]
        return raiz

uf = UnionFind(6)
uf.padre = [1, 2, 3, 4, 5, 5]          # una cadena 0 → 1 → 2 → 3 → 4 → 5, a mano
print(uf.find(0), uf.padre)  # => 5 [5, 5, 5, 5, 5, 5]
```

La línea `self.padre[x], x = raiz, self.padre[x]` evalúa primero el lado derecho entero (la raíz y el padre **antiguo** de `x`) y luego asigna: apunta `x` a la raíz y avanza al que era su padre. Un solo `find` sobre la cadena la ha convertido en una estrella.

![Arriba, antes: una cadena vertical 0 → 1 → 2 → 3 → 4 → 5, con 5 como raíz destacada y el camino que sigue find(0) marcado. Abajo, después de find(0): un árbol con la raíz 5 y los cinco nodos 0, 1, 2, 3 y 4 colgando directamente de ella, todos a un salto.](figures/21-path-compression.svg "La compresión de caminos: find(0) deja todo el camino colgando de la raíz")

¿Cuánto se gana con las dos mejoras juntas? Ya no basta con mirar la altura, porque los árboles cambian de forma con cada `find`; hace falta un análisis **amortizado** (capítulo 5): cuánto cuesta una secuencia larga de operaciones, dividido entre su número. El resultado, que demostró Robert Tarjan en 1975 y cuya demostración no cabe aquí, es que m operaciones sobre n elementos cuestan O(m · α(n)), donde α es la **inversa de la función de Ackermann**. La función de Ackermann crece de forma tan bestial (una torre de potencias de dos cuya altura es otra torre de potencias…) que su inversa no llega a 5 para ningún n que puedas escribir con todos los átomos del universo. A efectos prácticos, cada operación cuesta una constante pequeña. Y se sabe que no se puede hacer mejor: Fredman y Saks demostraron en 1989 que cualquier estructura de este tipo necesita Ω(α(n)) por operación en el caso peor amortizado.

Compruébalo contando. Veinte mil operaciones al azar (mitad uniones, mitad consultas) sobre dos mil elementos, con las tres versiones:

```python
import random

def carga(clase, n=2_000, ops=20_000, semilla=21):
    azar = random.Random(semilla)
    uf = clase(n)
    for _ in range(ops):
        a, b = azar.randrange(n), azar.randrange(n)
        if azar.random() < 0.5:
            uf.union(a, b)
        else:
            uf.find(a)
    return uf.pasos

print([carga(c) for c in (UnionFindIngenuo, UnionPorRango, UnionFind)])  # => [5827092, 51582, 27794]
```

Cada unión hace dos `find`, así que las veinte mil operaciones son unos treinta mil `find`. La versión ingenua sigue casi seis millones de punteros (unos 190 por `find`: los árboles se alargan sin control); la unión por rango, unos cincuenta mil (menos de dos por `find`), y con la compresión, menos de veintiocho mil: **menos de un paso por `find`** de media. La diferencia entre las dos últimas parece pequeña aquí porque la unión por rango ya deja árboles muy bajos; la compresión es la que garantiza el α(n) en cualquier secuencia, por adversa que sea.

Existen variantes de la compresión que hacen una sola pasada, como la **división a la mitad** (*path halving*: cada nodo del camino pasa a apuntar a su abuelo), con la misma garantía y algo menos de código. Y la unión por **tamaño** (colgar el grupo con menos elementos del que tiene más) da la misma cota que la unión por rango, como verás en el primer ejercicio.

## Árboles de expansión mínima

Cambia de problema. Tienes siete oficinas y el coste de tender fibra entre cada par que admite conexión. Quieres que todas queden conectadas (directa o indirectamente) gastando lo mínimo. La solución no tiene ciclos (si los tuviera, podrías quitar una arista del ciclo y seguiría conectado, más barato), así que es un árbol que toca todos los vértices: un **árbol de expansión**. Con n vértices tiene exactamente n − 1 aristas. El de menor peso total es el **árbol de expansión mínima** (*minimum spanning tree*, MST).

![Grafo no dirigido con pesos de siete vértices, A a G. Aristas: A–B 7, A–D 5, B–C 8, B–D 9, B–E 7, C–E 5, D–E 15, D–F 6, E–F 8, E–G 9 y F–G 11. Las seis aristas del árbol de expansión mínima van gruesas y destacadas: A–D 5, C–E 5, D–F 6, A–B 7, B–E 7 y E–G 9, que suman 39. Las otras cinco (B–C 8, E–F 8, B–D 9, F–G 11 y D–E 15) van finas.](figures/21-mst.svg "El árbol de expansión mínima, de peso 39")

```python
oficinas = [("A", "B", 7), ("A", "D", 5), ("B", "C", 8), ("B", "D", 9), ("B", "E", 7),
            ("C", "E", 5), ("D", "E", 15), ("D", "F", 6), ("E", "F", 8), ("E", "G", 9),
            ("F", "G", 11)]
```

### La propiedad del corte

Los dos algoritmos que vas a ver son **voraces**: toman en cada paso la decisión que parece mejor y no la deshacen nunca. En general eso no da el óptimo (el capítulo 24 tiene contraejemplos), así que hay que demostrar que aquí sí. La herramienta es la **propiedad del corte**:

> Parte los vértices en dos grupos cualesquiera. La arista más barata que cruza de un grupo al otro pertenece a algún árbol de expansión mínima.

La demostración es un **argumento de intercambio**. Sea `e` la arista más barata que cruza el corte, y supón un MST `T` que no la contiene. Si añades `e` a `T`, se forma un ciclo (`T` ya conectaba sus dos extremos). Ese ciclo cruza el corte por `e` y tiene que volver a cruzarlo por otra arista `f` de `T` (para cerrar el ciclo hay que regresar al grupo de partida). Quita `f`: sigue siendo un árbol de expansión, y pesa `peso(T) + peso(e) − peso(f)`, que no es mayor que `peso(T)` porque `e` era la más barata del corte. Así que el árbol con `e` también es mínimo.

Cualquier algoritmo que solo añada aristas que sean «la más barata de algún corte que no cruce todavía ninguna arista elegida» construye un MST. Kruskal y Prim son dos formas de elegir ese corte.

## Kruskal: las aristas de menor a mayor

El algoritmo de Kruskal (1956) ordena todas las aristas por peso y las recorre de la más barata a la más cara: añade cada una **salvo que cierre un ciclo** con las ya elegidas. Y «¿cierra un ciclo `u–v`?» es «¿están ya `u` y `v` en el mismo grupo?»: exactamente la pregunta de union-find.

```python
def kruskal(vertices, aristas):
    numero = {v: i for i, v in enumerate(vertices)}
    uf = UnionFind(len(vertices))
    arbol = []
    for a, b, w in sorted(aristas, key=lambda e: (e[2], e[0], e[1])):
        if uf.union(numero[a], numero[b]):      # False si ya estaban unidos: ciclo
            arbol.append((a, b, w))
            if len(arbol) == len(vertices) - 1:
                break
    return arbol

mst = kruskal("ABCDEFG", oficinas)
print(mst)  # => [('A', 'D', 5), ('C', 'E', 5), ('D', 'F', 6), ('A', 'B', 7), ('B', 'E', 7), ('E', 'G', 9)]
print(sum(w for _, _, w in mst))  # => 39
```

¿Por qué es correcto? Cuando Kruskal acepta `u–v`, toma como corte «el grupo de `u` en union-find frente a todo lo demás». Ninguna arista elegida cruza ese corte (los grupos son justo las componentes de lo elegido), y cualquier arista más barata que lo cruzara ya se habría examinado antes y aceptado. Así que `u–v` es la más barata del corte.

La traza: entran `A–D` y `C–E` (5), `D–F` (6), `A–B` y `B–E` (7). `B–C` (8) se rechaza porque `B` y `C` ya están unidos por `B–E–C`; `E–F` (8) también, por `E–B–A–D–F`; `B–D` (9), igual. Entra `E–G` (9), y con seis aristas el árbol está completo: el `break` ahorra mirar `F–G` y `D–E`.

El coste lo domina la ordenación, O(m log m) (capítulos 10 y 11); las m llamadas a union-find suman O(m · α(n)), prácticamente lineal. Si las aristas ya vienen ordenadas, o se pueden ordenar por conteo (capítulo 12) porque los pesos son enteros pequeños, Kruskal es casi lineal.

## Prim: crecer desde un vértice

El algoritmo de Prim (1957, aunque Jarník lo había publicado en 1930) hace crecer un único árbol desde un vértice: en cada paso añade la arista más barata que sale del árbol hacia un vértice que aún no está en él. El corte es «vértices del árbol frente al resto», así que la propiedad del corte lo justifica directamente. Para encontrar esa arista rápido, un montículo con las aristas candidatas, con la misma técnica de entradas obsoletas que Dijkstra (capítulo 20): se descartan al sacarlas si su destino ya está en el árbol.

```python
import heapq

def prim(aristas, inicio):
    ady = {}
    for a, b, w in aristas:
        ady.setdefault(a, []).append((w, b))
        ady.setdefault(b, []).append((w, a))
    dentro, arbol = {inicio}, []
    monticulo = [(w, inicio, v) for w, v in ady[inicio]]
    heapq.heapify(monticulo)
    while monticulo and len(dentro) < len(ady):
        w, u, v = heapq.heappop(monticulo)
        if v in dentro:
            continue                            # obsoleta: ya se llegó a v
        dentro.add(v)
        arbol.append((u, v, w))
        for w2, x in ady[v]:
            if x not in dentro:
                heapq.heappush(monticulo, (w2, v, x))
    return arbol

arbol_prim = prim(oficinas, "A")
print(arbol_prim)  # => [('A', 'D', 5), ('D', 'F', 6), ('A', 'B', 7), ('B', 'E', 7), ('E', 'C', 5), ('E', 'G', 9)]
print(sum(w for _, _, w in arbol_prim))  # => 39
```

Las mismas seis aristas (con `C` alcanzado desde `E`), en otro orden: Prim las añade según el árbol crece desde `A`. Si todos los pesos son distintos, el MST es único; aquí hay empates (dos aristas de 5, dos de 7) y podría haber varios árboles de peso 39, pero todos pesan lo mismo. El coste es O(m log n), como Dijkstra. En un grafo **denso**, una versión de Prim con un array de «mejor arista hacia cada vértice» en lugar de montículo cuesta O(n²), y gana; es el mismo intercambio que viste con Dijkstra.

¿Cuál elegir? Kruskal es más natural cuando tienes una **lista de aristas** (de un fichero, de una consulta), y su union-find se reutiliza para otras cosas; Prim, cuando tienes **listas de adyacencia** y un grafo denso. Los dos dan un árbol de peso mínimo.

## Dónde aparecen

**Agrupar datos parecidos.** Si los vértices son puntos (clientes, documentos, trazas de error) y el peso de una arista es lo distintos que son, ejecutar Kruskal y **parar cuando quedan k grupos** da un agrupamiento: es el *clustering* jerárquico por enlace simple (*single linkage*). Equivale a construir el MST y quitar sus k − 1 aristas más caras. Lo verás en el tercer ejercicio.

**Laberintos.** Coge una cuadrícula, pon pesos al azar a las paredes entre casillas y ejecuta Kruskal: las aristas del MST son las paredes que derribas. El resultado es un laberinto perfecto: entre dos casillas cualesquiera hay exactamente un camino (porque es un árbol).

**Redes.** El diseño de redes físicas (cable, tuberías, la red eléctrica) es el uso original; Borůvka planteó el problema en 1926 para la red eléctrica de Moravia. Un matiz que conviene no confundir: el protocolo *spanning tree* de los switches Ethernet (capítulo 2 de *Redes*) también deja un árbol para evitar las tormentas de difusión, pero no minimiza el peso total: elige un switch raíz y se queda con el camino de menor coste de cada switch **hacia la raíz**. Es un árbol de caminos mínimos (capítulo 20), no un árbol de expansión mínima, y en general son árboles distintos.

**Aproximaciones.** El MST es la base de la aproximación clásica al problema del viajante con distancias que cumplen la desigualdad triangular: recorrer el MST en preorden da una ruta que cuesta como mucho el doble de la óptima. Es una de las aproximaciones a problemas difíciles del capítulo 28.

## Resumen

- **Union-find** mantiene grupos disjuntos con `find` (el representante) y `union` (juntar). Cada grupo es un árbol de punteros al padre, guardado en un solo array.
- Sin cuidado, los árboles degeneran en cadenas y `find` cuesta O(n).
- **Unión por rango**: cuelga el árbol de rango menor del mayor. Un árbol de rango r tiene al menos 2ʳ elementos, así que la altura es como mucho log₂ n.
- **Compresión de caminos**: `find` deja todo el camino apuntando a la raíz. Con las dos mejoras, m operaciones cuestan O(m · α(n)), y α(n) no pasa de 4 en la práctica. En el experimento, menos de un paso por `find`.
- Un **árbol de expansión mínima** conecta todos los vértices con n − 1 aristas y peso mínimo. La **propiedad del corte** (demostrada por intercambio) justifica los voraces.
- **Kruskal**: aristas de menor a mayor, descartando las que cierran ciclo (union-find). O(m log m) por la ordenación.
- **Prim**: crece desde un vértice con un montículo de aristas candidatas. O(m log n), u O(n²) con un array en grafos densos.
- Aplicaciones: agrupamiento por enlace simple, laberintos, diseño de redes. El *spanning tree* de Ethernet es un árbol de caminos mínimos hacia una raíz, no un MST.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. En lugar del rango, guarda el tamaño de cada grupo y cuelga siempre el grupo pequeño del grande (unión por tamaño). Demuestra que ningún elemento queda a más de log₂ n saltos de su raíz y compruébalo con el peor caso de antes.</summary>

Fíjate en un elemento `x`. Su profundidad solo aumenta cuando su grupo se cuelga de otro, y eso solo ocurre si su grupo es el **pequeño** (o igual). Entonces el grupo resultante tiene al menos el doble de elementos que el que tenía `x`. Empezando en un grupo de 1, tras k aumentos de profundidad el grupo de `x` tiene al menos 2ᵏ elementos; como no puede pasar de n, 2ᵏ ≤ n y k ≤ log₂ n.

```python
class UnionPorTamano(UnionFindIngenuo):
    def __init__(self, n):
        super().__init__(n)
        self.tamano = [1] * n

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return False
        if self.tamano[ra] < self.tamano[rb]:
            ra, rb = rb, ra
        self.padre[rb] = ra
        self.tamano[ra] += self.tamano[rb]
        return True

uf = UnionPorTamano(1024)
paso = 1
while paso < 1024:
    for i in range(0, 1024, 2 * paso):
        uf.union(i, i + paso)
    paso *= 2
print(max(altura(uf, x) for x in range(1024)), uf.tamano[uf.find(0)])  # => 10 1024
```

La altura máxima vuelve a ser 10 = log₂ 1 024. La unión por tamaño tiene una ventaja práctica: el tamaño de cada grupo es un dato útil por sí mismo (¿cuántas cuentas tiene esta persona?), mientras que el rango solo sirve para equilibrar.
</details>

<details class="ej" markdown="1">
<summary>2. Tu servicio de usuarios tiene cuentas duplicadas: cada cuenta es una lista de emails, y dos cuentas son de la misma persona si comparten algún email (directa o indirectamente). Escribe <code>fusionar(cuentas)</code>, que devuelva los grupos de índices de cuenta.</summary>

Cada cuenta es un elemento de union-find. Recorre las cuentas guardando en un diccionario la primera cuenta en la que has visto cada email; si un email ya estaba, une la cuenta actual con aquella.

```python
def fusionar(cuentas):
    uf = UnionFind(len(cuentas))
    primera = {}                          # email -> primera cuenta que lo tenía
    for i, emails in enumerate(cuentas):
        for email in emails:
            if email in primera:
                uf.union(i, primera[email])
            else:
                primera[email] = i
    grupos = {}
    for i in range(len(cuentas)):
        grupos.setdefault(uf.find(i), []).append(i)
    return sorted(grupos.values())

cuentas = [["ana@a.es", "ana.g@b.com"], ["luis@c.es"], ["ana.g@b.com", "ag@d.org"],
           ["ag@d.org"], ["luis@c.es", "lm@e.es"], ["eva@f.es"]]
print(fusionar(cuentas))  # => [[0, 2, 3], [1, 4], [5]]
```

Las cuentas 0, 2 y 3 son la misma persona aunque la 0 y la 3 no compartan ningún email: las une la 2. El coste es O(E · α(n)) para E emails en total, prácticamente lineal, y funciona igual si las cuentas llegan en un flujo: cada cuenta nueva solo hace unas pocas uniones, sin rehacer nada. La salida se ordena para que no dependa del orden de las raíces. En producción, cuidado con los emails genéricos (`info@`, `noreply@`): uno solo compartido por miles de cuentas lo fusionaría todo en una persona; conviene excluirlos antes de unir.
</details>

<details class="ej" markdown="1">
<summary>3. Tienes las latencias medias (en ms) de ocho endpoints de tu API y quieres agruparlos en tres familias de rendimiento para poner alertas distintas a cada una. Usa Kruskal con el peso «diferencia de latencia» y para cuando queden tres grupos.</summary>

Con puntos en una recta, el grafo completo tiene una arista entre cada par con peso |a − b|. Kruskal une primero los más parecidos; parar cuando quedan k grupos es quitar las k − 1 aristas más caras del MST.

```python
latencias = {"login": 12, "perfil": 15, "buscar": 95, "carrito": 18,
             "pagar": 240, "listar": 88, "informe": 260, "salud": 2}

def agrupar(puntos, k):
    nombres = list(puntos)
    uf = UnionFind(len(nombres))
    aristas = sorted((abs(puntos[a] - puntos[b]), i, j)
                     for i, a in enumerate(nombres) for j, b in enumerate(nombres) if i < j)
    grupos = len(nombres)
    for _, i, j in aristas:
        if grupos == k:
            break
        if uf.union(i, j):
            grupos -= 1
    familias = {}
    for i, nombre in enumerate(nombres):
        familias.setdefault(uf.find(i), []).append(nombre)
    return sorted(familias.values(), key=lambda f: puntos[f[0]])

print(agrupar(latencias, 3))  # => [['login', 'perfil', 'carrito', 'salud'], ['buscar', 'listar'], ['pagar', 'informe']]
```

Salen tres familias: las rápidas (2–18 ms), las de búsqueda (88–95 ms) y las lentas (240–260 ms). El enlace simple tiene un defecto conocido: el **encadenamiento**. Una serie de puntos intermedios a poca distancia entre sí une grupos cuyos extremos están muy lejos (si añadieras endpoints de 30, 45, 60 y 75 ms, las rápidas y las de búsqueda acabarían en la misma familia). Para métricas de producción con mucho ruido, conviene mirar el resultado, o usar otros criterios de enlace (la media, el máximo) que tienen ese problema en menor medida.
</details>
