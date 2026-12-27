# Árboles de búsqueda equilibrados

Una tabla hash (capítulo 7) responde «¿está esta clave?» en tiempo constante, pero no sabe nada del orden. No te dice cuál es la primera reserva después de las 17:00, ni te da los pedidos entre dos fechas, ni el usuario con el siguiente id, ni las claves en orden mientras sigues insertando. Una lista ordenada con `bisect` (capítulo 9) sí lo sabe, pero cada inserción desplaza la mitad de la lista. Lo que falta es una estructura que mantenga las claves ordenadas y permita buscar, insertar y borrar en O(log n): un **árbol de búsqueda equilibrado**.

En este capítulo construyes el árbol binario de búsqueda, ves cómo degenera en una lista con la entrada más inocente (claves crecientes, como un `id` autoincremental), y cómo lo arreglan las **rotaciones**: primero con los árboles AVL y después con los rojo-negro, que son un disfraz binario de los árboles 2-3-4. Al final, la pregunta incómoda: si son tan útiles, ¿por qué Python no trae ninguno?

## El árbol binario de búsqueda

Un **árbol binario de búsqueda** (ABB, o BST en inglés) es un árbol binario (capítulo 13) con un invariante: para cada nodo, todas las claves de su subárbol izquierdo son menores que la suya y todas las del derecho, mayores. Es la búsqueda binaria (capítulo 9) congelada en una estructura: la raíz hace de punto medio, y cada comparación descarta un subárbol entero.

```python
class NodoB:
    __slots__ = ("clave", "valor", "izq", "der")

    def __init__(self, clave, valor):
        self.clave, self.valor, self.izq, self.der = clave, valor, None, None

class ABB:
    def __init__(self):
        self.raiz, self.n, self.comparaciones = None, 0, 0

    def buscar(self, clave):
        n = self.raiz
        while n is not None:
            self.comparaciones += 1
            if clave == n.clave:
                return n.valor
            n = n.izq if clave < n.clave else n.der
        return None

    def insertar(self, clave, valor=None):
        padre, n = None, self.raiz
        while n is not None:                 # baja como si buscaras
            self.comparaciones += 1
            if clave == n.clave:
                n.valor = valor              # ya estaba: se sustituye el valor
                return
            padre, n = n, (n.izq if clave < n.clave else n.der)
        nuevo = NodoB(clave, valor)          # y cuelga el nodo donde acabó la búsqueda
        if padre is None:
            self.raiz = nuevo
        elif clave < padre.clave:
            padre.izq = nuevo
        else:
            padre.der = nuevo
        self.n += 1
```

Insertar es buscar y, cuando la búsqueda se cae del árbol, colgar ahí el nodo nuevo. Las dos operaciones recorren un camino de la raíz hacia abajo, así que cuestan O(h), donde *h* es la altura. Toda la historia de este capítulo está en esa *h*.

```python
t = ABB()
for k in [50, 30, 70, 20, 40, 60, 80]:
    t.insertar(k, f"pedido {k}")
t.comparaciones = 0
print(t.buscar(60), t.comparaciones)  # => pedido 60 3
print(t.buscar(65), t.comparaciones)  # => None 6
```

Encontrar el 60 cuesta 3 comparaciones (50, 70, 60); descubrir que el 65 no está, otras 3 (50, 70, 60, y el 60 no tiene hijo derecho).

## Lo que da el orden: sucesor, suelo y rangos

Si solo necesitaras buscar por igualdad, un `dict` sería mejor. El árbol se gana el sitio con las consultas que usan el orden:

- **Recorrido en orden** (capítulo 13): las claves de menor a mayor en Θ(n).
- **Mínimo y máximo**: bajar siempre a la izquierda (o a la derecha), O(h).
- **Suelo y techo** (*floor* y *ceiling*): la mayor clave ≤ x, o la menor ≥ x. Es «¿qué tramo de tarifa le toca a este importe?» o «¿cuál es la siguiente cita libre?».
- **Rango**: todas las claves entre `lo` y `hi`, en O(h + k), donde *k* es el número de resultados.

```python
def suelo(t, x):
    """La mayor clave <= x, o None."""
    n, mejor = t.raiz, None
    while n is not None:
        if n.clave == x:
            return x
        if n.clave < x:
            mejor, n = n.clave, n.der    # candidata; quizá haya otra mayor a la derecha
        else:
            n = n.izq
    return mejor

def rango(n, lo, hi, salida):
    """Claves en [lo, hi], en orden, sin entrar en subárboles que no pueden contener ninguna."""
    if n is None:
        return salida
    if lo < n.clave:
        rango(n.izq, lo, hi, salida)
    if lo <= n.clave <= hi:
        salida.append(n.clave)
    if n.clave < hi:
        rango(n.der, lo, hi, salida)
    return salida

print(suelo(t, 65), suelo(t, 50), suelo(t, 10))  # => 60 50 None
print(rango(t.raiz, 35, 65, []))  # => [40, 50, 60]
```

`rango` es un recorrido en orden con poda: si la clave del nodo ya es ≤ `lo`, a su izquierda no puede haber nada útil y no baja. Por eso cuesta O(h + k) en lugar de Θ(n). Es lo que hace un índice B-tree de una base de datos con un `WHERE fecha BETWEEN …` (capítulo 16).

## Borrar

Borrar tiene tres casos, según cuántos hijos tenga el nodo:

1. **Ninguno**: se quita y ya.
2. **Uno**: el hijo ocupa su lugar (el abuelo lo adopta).
3. **Dos**: no se puede quitar sin romper el árbol. Se busca su **sucesor** (la menor clave del subárbol derecho, que no tiene hijo izquierdo), se copia en el nodo y se borra el sucesor, que cae en el caso 1 o 2.

```python
def borrar(n, clave):
    """Borra clave del subárbol n y devuelve la nueva raíz del subárbol."""
    if n is None:
        return None
    if clave < n.clave:
        n.izq = borrar(n.izq, clave)
    elif clave > n.clave:
        n.der = borrar(n.der, clave)
    elif n.izq is None or n.der is None:      # casos 1 y 2
        return n.izq if n.izq is not None else n.der
    else:                                     # caso 3
        s = n.der
        while s.izq is not None:
            s = s.izq
        n.clave, n.valor = s.clave, s.valor
        n.der = borrar(n.der, s.clave)
    return n

def claves(n):
    return [] if n is None else claves(n.izq) + [n.clave] + claves(n.der)

t.raiz = borrar(t.raiz, 50)         # la raíz, con dos hijos
print(t.raiz.clave, claves(t.raiz))  # => 60 [20, 30, 40, 60, 70, 80]
```

La raíz 50 tenía dos hijos; su sucesor, el 60, ha subido a ocuparla. El patrón `n.izq = borrar(n.izq, clave)` (la función devuelve la nueva raíz del subárbol y el padre la reengancha) es el que usarán también las versiones equilibradas: así una función recursiva puede cambiar qué nodo cuelga de cada sitio.

## La degeneración: cuando el árbol es una lista

El árbol no decide su forma: la deciden los datos y su orden de llegada. Con las mismas siete claves, el orden lo cambia todo:

![Dos árboles binarios de búsqueda con las claves 1 a 7. Arriba, insertadas en el orden 4, 2, 6, 1, 3, 5, 7: un árbol perfecto de altura 2, con 4 en la raíz, 2 y 6 en el segundo nivel y 1, 3, 5 y 7 como hojas. Abajo, insertadas en orden creciente, 1, 2, 3, 4, 5, 6, 7: cada nodo es hijo derecho del anterior y el árbol es una cadena de altura 6, destacada en amarillo, idéntica a una lista enlazada.](figures/14-bst-shapes.svg "Mismas claves, distinto orden de llegada: altura 2 o altura 6")

Si las claves llegan en orden creciente, cada una es mayor que todas las anteriores y se cuelga a la derecha del último nodo: el árbol es una lista enlazada con un puntero inútil por nodo. Buscar cuesta O(n), y construirlo, 0 + 1 + 2 + … + (n − 1) = n(n − 1)/2 comparaciones, cuadrático. Y ese orden no es un caso raro: es lo que pasa al cargar un árbol con los `id` de una tabla, con marcas de tiempo, con un fichero que ya venía ordenado.

```python
import random

def altura_abb(n):
    alt, pila = -1, [(n, 0)]
    while pila:
        nodo, d = pila.pop()
        if nodo:
            alt = max(alt, d)
            pila += [(nodo.izq, d + 1), (nodo.der, d + 1)]
    return alt

ordenado = ABB()
for k in range(1000):
    ordenado.insertar(k)
print(altura_abb(ordenado.raiz), ordenado.comparaciones)  # => 999 499500

claves_mezcladas = list(range(1000))
random.Random(0).shuffle(claves_mezcladas)
mezclado = ABB()
for k in claves_mezcladas:
    mezclado.insertar(k)
print(altura_abb(mezclado.raiz), mezclado.comparaciones)  # => 20 10730
```

(La altura se calcula con una pila explícita: con la versión recursiva del capítulo 13, el árbol degenerado de 1000 niveles se toparía con el límite de recursión.)

Con las claves en orden aleatorio, el árbol sale razonable: altura 20 para 1000 claves, cuando el mínimo posible es 9. Se puede demostrar que, si todas las permutaciones son igual de probables, la profundidad media de un nodo es unas 2 ln n ≈ 1,39 log n comparaciones: casi como un árbol perfecto. Construir el árbol mezclado costó 10 730 comparaciones (la suma de las profundidades de todos los nodos: 10,7 de media) frente a 499 500. Es la misma intuición que el quicksort con pivote aleatorio (capítulo 11): la raíz hace de pivote y parte las claves en dos.

Pero no puedes elegir en qué orden te llegan los datos, y barajar solo sirve si los tienes todos de antemano. Hace falta un árbol que se **reequilibre solo** al insertar y al borrar, para garantizar O(log n) en el peor caso, venga como venga la entrada.

## Rotaciones: cambiar la forma sin cambiar el orden

La herramienta de todos los árboles equilibrados es la **rotación**: un cambio local de tres punteros que sube un nodo un nivel y baja otro, sin romper el invariante de búsqueda.

![Rotación de un árbol binario de búsqueda en dos estados, uno encima del otro. Arriba, el nodo y es la raíz, con hijo izquierdo x y subárbol derecho C; x tiene los subárboles A (izquierdo) y B (derecho). Abajo, tras la rotación a la derecha sobre y: x es la raíz, con el subárbol A a la izquierda e y a la derecha; y tiene los subárboles B (izquierdo) y C (derecho). Una flecha hacia abajo indica la rotación a la derecha, y una hacia arriba, la rotación a la izquierda, que la deshace. El subárbol B, destacado en amarillo, es el único que cambia de padre. En los dos estados, el recorrido en orden es A, x, B, y, C.](figures/14-rotation.svg "Una rotación cambia tres punteros y conserva el orden A < x < B < y < C")

En una rotación a la derecha sobre `y`, su hijo izquierdo `x` sube y `y` pasa a ser hijo derecho de `x`. El subárbol `B`, que estaba a la derecha de `x` (claves entre `x` e `y`), pasa a ser el hijo izquierdo de `y`, donde siguen estando entre los dos. El recorrido en orden no cambia, así que el árbol sigue siendo de búsqueda; lo que cambia son las alturas: el lado de `A` sube un nivel y el de `C` baja uno. Cuesta O(1), toque los subárboles que toque, porque no se mira dentro de ellos.

```python
def rotar_der(y):
    x = y.izq
    y.izq, x.der = x.der, y
    return x                     # la nueva raíz del subárbol

def rotar_izq(x):
    y = x.der
    x.der, y.izq = y.izq, x
    return y
```

Cada familia de árboles equilibrados es una regla para decidir **cuándo** rotar.

## Árboles AVL

Los **AVL** (Adelson-Velsky y Landis, 1962, los primeros) exigen que, en cada nodo, las alturas de los dos subárboles se diferencien como mucho en 1. A esa diferencia se le llama **factor de equilibrio**. Cada nodo guarda la altura de su subárbol, y tras insertar se recalcula de abajo arriba, por el camino de la búsqueda; si en algún nodo el factor llega a ±2, se arregla con una rotación o con dos:

- Si el exceso está en el hijo izquierdo y, dentro de él, en *su* lado izquierdo (izquierda-izquierda), basta una rotación a la derecha.
- Si está en el hijo izquierdo, pero en *su* lado derecho (izquierda-derecha), primero se rota a la izquierda el hijo, para convertirlo en el caso anterior, y luego a la derecha el nodo.
- Los otros dos casos son el espejo.

```python
class NodoAVL:
    __slots__ = ("clave", "izq", "der", "alt")

    def __init__(self, clave):
        self.clave, self.izq, self.der, self.alt = clave, None, None, 0

def alt(n):
    return -1 if n is None else n.alt

def actualizar(n):
    n.alt = 1 + max(alt(n.izq), alt(n.der))

rotaciones = {"n": 0}

def girar_der(y):
    x = rotar_der(y)
    actualizar(y)                # y ahora está debajo: se actualiza primero
    actualizar(x)
    rotaciones["n"] += 1
    return x

def girar_izq(x):
    y = rotar_izq(x)
    actualizar(x)
    actualizar(y)
    rotaciones["n"] += 1
    return y

def equilibrar(n):
    actualizar(n)
    factor = alt(n.izq) - alt(n.der)
    if factor > 1:                                   # sobra a la izquierda
        if alt(n.izq.izq) < alt(n.izq.der):          # izquierda-derecha
            n.izq = girar_izq(n.izq)
        return girar_der(n)
    if factor < -1:                                  # sobra a la derecha
        if alt(n.der.der) < alt(n.der.izq):          # derecha-izquierda
            n.der = girar_der(n.der)
        return girar_izq(n)
    return n

def insertar_avl(n, clave):
    if n is None:
        return NodoAVL(clave)
    if clave < n.clave:
        n.izq = insertar_avl(n.izq, clave)
    elif clave > n.clave:
        n.der = insertar_avl(n.der, clave)
    return equilibrar(n)
```

La recursión sube por el mismo camino que bajó la búsqueda, y en cada nodo `equilibrar` recalcula su altura y, si hace falta, rota. Ahora, el caso que destrozaba al árbol simple:

```python
avl = None
for k in range(1023):
    avl = insertar_avl(avl, k)
print(avl.alt, rotaciones["n"])  # => 9 1013
```

Mil veintitrés claves en orden creciente dan un árbol de altura 9, el mínimo posible (2¹⁰ − 1 = 1023 nodos caben justos en 10 niveles), a cambio de 1 013 rotaciones, menos de una por inserción. Insertando en un AVL basta como mucho con una rotación (simple o doble) por inserción; el borrado puede necesitar una por nivel.

¿Cuánto puede llegar a desequilibrarse un AVL? El árbol AVL más desequilibrado de altura *h* tiene un subárbol de altura *h* − 1 y otro de altura *h* − 2, cada uno a su vez lo más desequilibrado posible. Su número mínimo de nodos cumple N(h) = N(h − 1) + N(h − 2) + 1, la recurrencia de Fibonacci con un +1, que crece como φʰ, con φ ≈ 1,618 (la proporción áurea). Despejando, la altura de un AVL de *n* nodos nunca pasa de unas 1,44 log n:

```python
import math

minimos = [1, 2]                           # N(0) = 1, N(1) = 2
while len(minimos) < 30:
    minimos.append(minimos[-1] + minimos[-2] + 1)
h = next(i for i, m in enumerate(minimos) if m > 1_000_000) - 1
print(h, round(1.44 * math.log2(1_000_000), 1))  # => 27 28.7
```

Con un millón de claves, un AVL tiene como mucho altura 27 (28 niveles), frente a 19 del árbol perfecto; la fórmula aproximada da algo más porque es una cota. Esa es la garantía: O(log n) para buscar, insertar y borrar, en el peor caso.

## Árboles 2-3-4 y rojo-negro

Hay otra forma de mantener el equilibrio que, a primera vista, no tiene nada que ver con rotar: dejar que un nodo tenga **más de una clave**. En un **árbol 2-3-4**, cada nodo tiene 1, 2 o 3 claves (y, si no es una hoja, 2, 3 o 4 hijos), y todas las hojas están a la misma profundidad. Al insertar, la clave va a una hoja; si la hoja ya tiene 3, se **divide**: la clave del medio sube al padre y las otras dos se quedan en dos nodos. Si el padre también se llena, sube otra, y si se divide la raíz, el árbol crece un nivel **por arriba**. Como el árbol solo crece por la raíz, todas las hojas siguen a la misma profundidad: está perfectamente equilibrado siempre, por construcción.

Si eso te suena es porque es un **B-tree** de orden 4: la misma idea, con nodos de cientos de claves, es el índice de casi todas las bases de datos (capítulo 6 de *Bases de datos relacionales por dentro*, y el capítulo 16, desde el lado de la E/S). En disco, los nodos grandes son una ventaja; en memoria, manejar nodos de tamaño variable es incómodo. La solución, de Guibas y Sedgewick (1978), es codificar cada nodo de varias claves como un grupito de nodos binarios unidos por aristas especiales, que se pintan de **rojo**:

![Arriba, un árbol 2-3-4: la raíz tiene las claves 10 y 20; sus tres hijos son el nodo con la clave 5, el nodo con las claves 12, 15 y 17, y el nodo con las claves 25 y 30. Abajo, el árbol rojo-negro equivalente: la raíz negra 20 tiene como hijo izquierdo el rojo 10 y como hijo derecho el negro 30. El 10 rojo tiene como hijos el negro 5 y el negro 15; el 15 tiene dos hijos rojos, 12 y 17. El 30 tiene un hijo izquierdo rojo, 25. Los nodos rojos van en amarillo. Cada nodo de varias claves del árbol 2-3-4 corresponde a un nodo negro con sus hijos rojos.](figures/14-red-black-234.svg "Un árbol rojo-negro es un árbol 2-3-4 escrito con nodos binarios")

Un nodo negro con sus hijos rojos es un nodo del árbol 2-3-4: [10, 20] se escribe como un 20 negro con un 10 rojo, y [12, 15, 17], como un 15 negro con dos hijos rojos. De esa correspondencia salen las reglas de un **árbol rojo-negro**:

1. Cada nodo es rojo o negro, y la raíz es negra.
2. Un nodo rojo no tiene hijos rojos (un nodo 2-3-4 tiene como mucho 3 claves).
3. Todos los caminos de la raíz a un hueco vacío tienen el mismo número de nodos negros: la **altura negra** (todas las hojas del 2-3-4 están a la misma profundidad).

Las reglas 2 y 3 juntas acotan la altura: el camino más largo alterna negros y rojos y el más corto es todo negro, así que ninguno mide más del doble que otro, y la altura es como mucho 2 log(n + 1). Es una garantía más floja que la del AVL (1,44 log n), a cambio de reequilibrar menos: una inserción hace como mucho dos rotaciones, y un borrado, como mucho tres, más cambios de color que son baratos.

La versión más corta de programar es la de Sedgewick (2008), el **rojo-negro inclinado a la izquierda** (*left-leaning red-black*), que solo permite enlaces rojos a la izquierda y corresponde a los árboles 2-3 (sin nodos de 3 claves). Tres reglas locales, aplicadas al volver de la recursión, lo mantienen:

```python
class NodoRN:
    __slots__ = ("clave", "izq", "der", "rojo")

    def __init__(self, clave):
        self.clave, self.izq, self.der, self.rojo = clave, None, None, True

def es_rojo(n):
    return n is not None and n.rojo

def rn_izq(h):
    x = rotar_izq(h)
    x.rojo, h.rojo = h.rojo, True
    return x

def rn_der(h):
    x = rotar_der(h)
    x.rojo, h.rojo = h.rojo, True
    return x

def voltear(h):                    # dividir un nodo de 3 claves: el del medio sube
    h.rojo, h.izq.rojo, h.der.rojo = not h.rojo, not h.izq.rojo, not h.der.rojo

def insertar_rn(h, clave):
    if h is None:
        return NodoRN(clave)                        # todo nodo nuevo entra rojo
    if clave < h.clave:
        h.izq = insertar_rn(h.izq, clave)
    elif clave > h.clave:
        h.der = insertar_rn(h.der, clave)
    if es_rojo(h.der) and not es_rojo(h.izq):
        h = rn_izq(h)                               # rojo a la derecha: inclínalo
    if es_rojo(h.izq) and es_rojo(h.izq.izq):
        h = rn_der(h)                               # dos rojos seguidos: equilibra
    if es_rojo(h.izq) and es_rojo(h.der):
        voltear(h)                                  # dos hijos rojos: divide
    return h

def poner(raiz, clave):
    raiz = insertar_rn(raiz, clave)
    raiz.rojo = False
    return raiz
```

Una función que compruebe las reglas evita creerse el código a ciegas. Devuelve la altura negra o falla:

```python
def altura_negra(n):
    if n is None:
        return 0
    assert not (es_rojo(n) and (es_rojo(n.izq) or es_rojo(n.der))), "dos rojos seguidos"
    izq, der = altura_negra(n.izq), altura_negra(n.der)
    assert izq == der, "caminos con distinto número de negros"
    return izq + (0 if n.rojo else 1)

rn, avl_mezclado = None, None
for k in claves_mezcladas:                 # las mismas 1000 claves desordenadas de antes
    rn = poner(rn, k)
    avl_mezclado = insertar_avl(avl_mezclado, k)
print(altura_negra(rn), altura_abb(rn), avl_mezclado.alt)  # => 8 12 11
```

Con las mil claves en el orden aleatorio de antes, el ABB sencillo tenía altura 20; el rojo-negro tiene altura negra 8 y altura total 12, dentro del límite de 2 log(1001) ≈ 19,9, y el AVL, 11. El rojo-negro es un poco menos estricto con la forma, a cambio de menos trabajo en cada inserción. (Con las claves en orden creciente, los dos salen casi perfectos: es el caso fácil para cualquier árbol que se reequilibre.)

## Quién usa cuál

En la práctica, el rojo-negro es el árbol equilibrado de las bibliotecas estándar y de los núcleos de sistemas operativos:

- `std::map` y `std::set` de C++ (en libstdc++ son un `_Rb_tree`), y `TreeMap` de Java, cuya documentación dice literalmente que es «una implementación basada en un árbol rojo-negro».
- El núcleo de Linux trae su propia implementación, `lib/rbtree.c`, que usan el planificador EEVDF del capítulo 6 de *Sistemas operativos* (guarda ahí las tareas ejecutables, ordenadas por su tiempo virtual), los temporizadores de alta resolución y `epoll`, que guarda en uno los descriptores que vigila. (Las áreas de memoria virtual de cada proceso usaron un rojo-negro durante años; desde la 6.1 van en un *maple tree*, otro árbol, más ancho y amigable con la caché.)
- Los AVL, con su altura más ajustada, salen a cuenta cuando se busca mucho más de lo que se modifica.

Las dos familias tienen el mismo coste asintótico. La diferencia está en las constantes: el AVL busca algo más deprisa porque es más bajo; el rojo-negro inserta y borra con menos rotaciones. Y las dos comparten el mismo enemigo: un puntero por hijo, y cada puntero, un salto a otra parte de la memoria.

## El coste oculto: seguir punteros

En el capítulo 3 viste que una operación de la que el análisis asintótico no habla, un fallo de caché, puede costar cien veces más que una comparación. Un árbol es una cadena de esos saltos. Este programa en C construye un árbol perfectamente equilibrado de un millón de claves dos veces: con los nodos contiguos en memoria, en el orden en que se crean, y con los nodos repartidos al azar, como quedarían tras muchas reservas y liberaciones con `malloc` (capítulo 10 de *Sistemas operativos*). Hace las mismas búsquedas en los dos y cuenta las comparaciones:

```c
#define _POSIX_C_SOURCE 199309L  // clock_gettime
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

#define N 1000000
#define CONSULTAS (1 << 21)

typedef struct Nodo { int clave; struct Nodo *izq, *der; } Nodo;

static Nodo *pool;
static int orden[N];
static int usados = 0;
static long comparaciones = 0;

static unsigned long long estado = 88172645463325252ULL;
static unsigned long long azar(void) {      // xorshift64: determinista
    estado ^= estado << 13; estado ^= estado >> 7; estado ^= estado << 17;
    return estado;
}

// Árbol equilibrado con las claves 2*lo .. 2*(hi-1); cada nodo sale de pool[orden[k]].
static Nodo *construir(int lo, int hi) {
    if (lo >= hi) return NULL;
    int m = lo + (hi - lo) / 2;
    Nodo *n = &pool[orden[usados++]];
    n->clave = 2 * m;
    n->izq = construir(lo, m);
    n->der = construir(m + 1, hi);
    return n;
}

static int en_arbol(const Nodo *n, int x) {
    while (n) {
        comparaciones++;
        if (n->clave == x) return 1;
        n = n->clave < x ? n->der : n->izq;
    }
    return 0;
}

static double segundos(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec + t.tv_nsec / 1e9;
}

int main(int argc, char **argv) {
    pool = malloc(sizeof(Nodo) * N);
    for (int i = 0; i < N; i++) orden[i] = i;
    // Sin argumentos o con "t": nodos repartidos al azar, como tras muchos malloc.
    // Con "s": nodos contiguos, en el orden en que se crean (preorden).
    int medir = argc > 1, barajar = !(argc > 1 && strcmp(argv[1], "s") == 0);
    if (barajar)
        for (int i = N - 1; i > 0; i--) {
            int j = (int)(azar() % (unsigned)(i + 1));
            int t = orden[i]; orden[i] = orden[j]; orden[j] = t;
        }
    Nodo *raiz = construir(0, N);
    int *x = malloc(sizeof(int) * CONSULTAS);
    for (int q = 0; q < CONSULTAS; q++) x[q] = (int)(azar() % (2u * N));

    long hallados = 0;
    double t0 = segundos();
    for (int q = 0; q < CONSULTAS; q++) hallados += en_arbol(raiz, x[q]);
    double t1 = segundos();

    if (medir) printf("%.1f ns por búsqueda\n", (t1 - t0) / CONSULTAS * 1e9);
    printf("%.2f\n", (double)comparaciones / CONSULTAS);  // => 19.45
    printf("%ld\n", hallados % 2);  // => 0
    free(x); free(pool);
    return 0;
}
```

Las dos versiones hacen exactamente las mismas comparaciones: 19,45 por búsqueda de media, lo que predice log₂ de un millón (las claves son los pares, así que la mitad de las búsquedas fallan). En la máquina del autor, compilado con `gcc -O2` y con la mejor de cinco ejecuciones de cada modo (la máquina estaba cargada con otros trabajos, así que fíjate en el cociente, no en las cifras exactas):

```text
nodos contiguos (s):   44 ns por búsqueda
nodos al azar (t):     60 ns por búsqueda
```

Mismo algoritmo, mismo árbol y mismas comparaciones; solo cambia dónde están los nodos, y la versión desordenada es un 35 % más lenta. Y eso que aquí los 24 MB de nodos caben enteros en los 96 MB de L3 de este procesador: con más datos que caché, cada nivel del árbol por debajo de los primeros sería un viaje a la DRAM y la diferencia crecería mucho. La lección: el número de comparaciones no es el coste, y un árbol de punteros que ha vivido mucho (insertando y borrando) es justo el caso de los nodos dispersos.

## Por qué Python no trae un árbol equilibrado

Java tiene `TreeMap`, C++ tiene `std::map`, Rust tiene `BTreeMap`. La biblioteca estándar de Python no tiene ningún árbol de búsqueda. No es un despiste, y las razones dicen mucho del coste real:

- **Casi siempre basta con otra cosa.** Si solo buscas por igualdad, `dict`. Si los datos llegan de una vez y luego consultas, `sorted` y `bisect` (capítulo 9): Timsort ordena en O(n log n) y cada búsqueda es O(log n) sobre un array contiguo. Si necesitas el mínimo repetidamente, `heapq` (capítulo 15). El hueco real es el de «muchas inserciones y borrados mezclados con consultas por orden», y es más raro de lo que parece.
- **En Python, cada nodo es caro.** Un nodo con `__slots__` ocupa del orden de 50 bytes más el objeto clave, y cada paso por el árbol son varias instrucciones de bytecode y un acceso a atributo. Una `list` es un array de punteros contiguo cuyas operaciones grandes (desplazar elementos al insertar) se hacen en C con `memmove`.

Esto último es más importante de lo que parece. `bisect.insort` es O(n) por inserción, pero ese O(n) es un `memmove` de punteros, que se hace a muchos GB/s. En la máquina del autor, insertando *n* enteros en orden aleatorio, uno a uno (mejor de cinco repeticiones con `timeit.repeat`; la máquina estaba cargada, así que mira los cocientes):

```text
    n        bisect.insort en una list    AVL de este capítulo
  10.000            0,007 s                     0,028 s
  50.000            0,15 s                      0,15 s
 100.000            0,58 s                      0,31 s
 200.000            2,3 s                       0,67 s
```

Con diez mil elementos, la lista «cuadrática» gana por cuatro veces al árbol «logarítmico». Se empatan hacia los cincuenta mil, y a partir de ahí el crecimiento cuadrático se impone: con doscientos mil, cada inserción mueve de media 800 KB y el árbol ya es tres veces y media más rápido. Las dos curvas son las que predice el análisis; lo que el análisis no dice es dónde se cruzan, y ahí deciden las constantes del capítulo 3.

Si de verdad necesitas un contenedor ordenado mutable, la opción habitual es el paquete `sortedcontainers`, que es Python puro y no usa ningún árbol: según su documentación, `SortedList` guarda una **lista de listas** ordenadas de unos mil elementos cada una (su «factor de carga»). Buscar es un `bisect` sobre los máximos de cada sublista y otro dentro de la elegida; insertar es un `insort` en una lista corta, que se divide en dos cuando dobla el factor de carga. Es, en el fondo, un B-tree de dos niveles (capítulo 16) con nodos que son `list` de Python: aprovecha que mover mil punteros con `memmove` es casi gratis y que hay pocos objetos que seguir. Su propia documentación reconoce que los árboles tienen mejor notación O y defiende que, en la práctica, la memoria contigua compensa.

Cuando revises código generado por IA que implemente un AVL o un rojo-negro en Python para un problema de unos miles de elementos, la pregunta es esa: ¿no bastaba un `sorted` y un `bisect`?

## Resumen

- Un árbol binario de búsqueda guarda a la izquierda lo menor y a la derecha lo mayor. Buscar, insertar y borrar cuestan O(h), y el orden le da lo que no tiene una tabla hash: mínimo, sucesor, suelo, techo y rangos en O(h + k).
- Borrar un nodo con dos hijos se resuelve copiando su sucesor y borrando este, que tiene como mucho un hijo.
- La altura depende del orden de llegada: con claves aleatorias, la profundidad media es unas 1,39 log n; con claves ordenadas (ids, fechas), el árbol es una lista y construirlo cuesta n(n − 1)/2 comparaciones.
- Una **rotación** cambia tres punteros, sube un lado y baja otro sin alterar el recorrido en orden. Los árboles equilibrados son reglas para decidir cuándo rotar.
- **AVL**: los subárboles de cada nodo difieren como mucho en 1 de altura; altura ≤ 1,44 log n (la recurrencia de Fibonacci).
- **Rojo-negro**: la codificación binaria de un árbol 2-3-4 (un B-tree de orden 4); ningún rojo con hijos rojos y la misma altura negra en todos los caminos; altura ≤ 2 log(n + 1) y pocas rotaciones. Es el de `std::map`, `TreeMap` y el núcleo de Linux.
- Las comparaciones no son el coste: seguir punteros dispersos en memoria cuesta fallos de caché. Python no trae ningún árbol porque `dict`, `sorted` + `bisect` y `heapq` cubren casi todo, y una `list` con `memmove` gana a un árbol en Python puro hasta decenas de miles de elementos; `sortedcontainers` usa una lista de listas.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Inserta las claves 3, 1, 2 en un AVL vacío. ¿Qué rotaciones hacen falta y por qué una sola rotación no basta?</summary>

Tras insertar 3 y 1, el árbol es 3 con el 1 a la izquierda. Al insertar el 2, va a la derecha del 1. En el nodo 3, el subárbol izquierdo tiene altura 1 y el derecho −1 (vacío): factor de equilibrio 2. El exceso está en el hijo izquierdo, pero en *su* lado derecho: es el caso izquierda-derecha.

Si rotaras a la derecha sobre el 3 directamente, el 1 subiría a la raíz, el 3 bajaría a su derecha y el 2 (que estaba a la derecha del 1) pasaría a la izquierda del 3: obtendrías 1 → 3 → 2, otra vez una cadena de altura 2, ahora desequilibrada hacia el otro lado. La rotación a la derecha solo arregla el exceso si está en el lado *exterior*.

Por eso se rota primero a la izquierda el hijo (el 1), lo que deja 3 → 2 → 1 (caso izquierda-izquierda), y luego a la derecha la raíz: queda 2 con el 1 y el 3 como hijos, altura 1.

```python
rotaciones["n"] = 0
mini = None
for k in (3, 1, 2):
    mini = insertar_avl(mini, k)
print(mini.clave, mini.izq.clave, mini.der.clave, rotaciones["n"])  # => 2 1 3 2
```

Dos rotaciones (una doble). Es el caso que se olvida al implementar un AVL deprisa, y un árbol que «casi siempre» funciona.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe <code>es_abb(raiz)</code>, que diga si un árbol binario cumple el invariante de búsqueda. ¿Por qué no basta con comprobar que cada nodo es mayor que su hijo izquierdo y menor que el derecho?</summary>

Porque el invariante habla de **todo** el subárbol, no solo de los hijos. En el árbol 10 → (izquierdo 5 → (derecho 12)), cada nodo cumple la condición con sus hijos (5 < 10 y 12 > 5), pero el 12 está a la izquierda del 10, y buscar el 12 bajaría a la derecha y no lo encontraría.

La solución correcta pasa hacia abajo el **intervalo** de valores permitidos: al bajar a la izquierda, el nodo actual pasa a ser el máximo; a la derecha, el mínimo.

```python
def es_abb(n, minimo=None, maximo=None):
    if n is None:
        return True
    if (minimo is not None and n.clave <= minimo) or (maximo is not None and n.clave >= maximo):
        return False
    return es_abb(n.izq, minimo, n.clave) and es_abb(n.der, n.clave, maximo)

trampa = NodoB(10, None)
trampa.izq = NodoB(5, None)
trampa.izq.der = NodoB(12, None)
print(es_abb(trampa), es_abb(mezclado.raiz))  # => False True
```

Otra forma, igual de buena: recorrer en orden (capítulo 13) y comprobar que las claves salen estrictamente crecientes. Es el tipo de función que conviene tener en los tests de cualquier estructura propia (como `altura_negra` para el rojo-negro): comprueba el invariante después de cada operación, y los fallos aparecen donde se producen y no tres funciones más allá.
</details>

<details class="ej" markdown="1">
<summary>3. Un servicio guarda en memoria las reservas de salas como un ABB sencillo ordenado por hora de inicio, y va lento en producción aunque en las pruebas iba bien. Las reservas se cargan al arrancar desde la base de datos con <code>ORDER BY inicio</code>. ¿Qué pasa y qué harías?</summary>

La consulta devuelve las reservas ordenadas por hora, y al insertarlas en ese orden en un ABB sin equilibrar, cada una se cuelga a la derecha de la anterior: el árbol es una lista enlazada. Con 50 000 reservas, cargar cuesta unos 1 250 millones de comparaciones (n(n − 1)/2) y cada consulta posterior recorre de media 25 000 nodos. En las pruebas, con datos generados al azar o con pocas filas, la altura era logarítmica y no se notaba. Si además la altura se calcula con recursión, el servicio puede caerse con `RecursionError`.

Opciones, de la más simple a la más elaborada:

- **No usar un árbol.** Las reservas ya llegan ordenadas: guárdalas en una lista y consulta con `bisect` (capítulo 9). Si durante la vida del proceso se añaden pocas, `insort` basta.
- **Construir el árbol equilibrado desde la lista ordenada** (la raíz es el elemento central, y cada mitad se construye igual), sabiendo que las inserciones posteriores, si también llegan en orden, lo volverán a degenerar poco a poco.
- **Usar un árbol que se equilibre solo** o `sortedcontainers.SortedList`, si de verdad hay muchas inserciones y borrados mezclados con consultas por rango.

Y si lo que hace el servicio es buscar solapes entre reservas, hay una estructura específica, el árbol de intervalos (capítulo 17), o una restricción `EXCLUDE` de PostgreSQL que lo comprueba en la propia base de datos.
</details>
