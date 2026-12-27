# Árboles y recorridos

Llevas años trabajando con árboles aunque no los llames así. Un JSON anidado es un árbol; el DOM que React reconcilia, también; el sistema de ficheros, el árbol de componentes de tu aplicación, el AST que construye Python al leer tu código, el plan de una consulta que enseña `EXPLAIN`. Todos tienen la misma forma: un elemento de arriba del que cuelgan otros, de los que cuelgan otros, sin que nada cuelgue de dos sitios a la vez.

En este capítulo vas a ver qué es exactamente un árbol, las tres formas habituales de guardarlo en memoria y por qué cada una existe, y las maneras de recorrerlo: en profundidad (en preorden, en orden y en postorden) y en anchura, con recursión y sin ella. Terminarás con los árboles de expresiones, donde un recorrido en postorden es literalmente evaluar una fórmula. Todo lo que viene en la parte IV (árboles de búsqueda, montículos, B-trees, tries) se apoya en esto.

## Qué es un árbol

Un **árbol** es un conjunto de **nodos** unidos por **aristas** con tres reglas: hay un nodo especial, la **raíz**; cada uno de los demás tiene exactamente un **padre**; y siguiendo padres desde cualquier nodo se llega siempre a la raíz. De ahí sale todo el vocabulario:

- Los nodos que cuelgan de uno son sus **hijos**; los que tienen el mismo padre, **hermanos**.
- Un nodo sin hijos es una **hoja**; uno con hijos, un nodo **interno**.
- La **profundidad** de un nodo es el número de aristas desde la raíz hasta él (la raíz tiene profundidad 0).
- La **altura** del árbol es la profundidad máxima de sus nodos. Con esta convención, un árbol de un solo nodo tiene altura 0 y el árbol vacío, −1.
- Cada nodo, con todo lo que cuelga de él, es a su vez un árbol: un **subárbol**. Esta es la propiedad que hace que casi todo lo que se programa sobre árboles sea recursivo.

Una consecuencia que usarás a menudo: un árbol de *n* nodos tiene exactamente *n* − 1 aristas, porque cada nodo salvo la raíz aporta la arista que lo une con su padre.

En un **árbol binario** cada nodo tiene como mucho dos hijos, y además importa cuál es cuál: el **izquierdo** y el **derecho**. Un nodo con un único hijo a la derecha no es el mismo árbol que con ese hijo a la izquierda. Este es el árbol que usaremos de ejemplo en todo el capítulo:

![Árbol binario de nueve nodos con letras. La raíz F, en profundidad 0, tiene como hijos a B (izquierdo) y G (derecho). En profundidad 1, B tiene como hijos a A (izquierdo) y D (derecho); G solo tiene hijo derecho, I. En profundidad 2, D tiene como hijos a C y E; I solo tiene hijo izquierdo, H. C, E y H están en profundidad 3. La raíz F está destacada en azul y las hojas A, C, E y H en amarillo. A la izquierda, una escala marca las profundidades 0, 1, 2 y 3; la altura del árbol es 3.](figures/13-binary-tree-terms.svg "El árbol de ejemplo: raíz en azul, hojas en amarillo")

¿Cuántos nodos caben en un árbol binario de altura *h*? En la profundidad 0 hay como mucho 1, en la 1 como mucho 2, en la 2 como mucho 4: cada nivel puede doblar al anterior. Un árbol **perfecto** (todos los niveles llenos) de altura *h* tiene 1 + 2 + 4 + … + 2ʰ = 2ʰ⁺¹ − 1 nodos. Le das la vuelta y sale la cifra que domina toda esta parte del libro: con *n* nodos, la altura mínima es ⌊log n⌋. Un millón de nodos caben en 20 niveles; mil millones, en 30.

```python
import math

for h in (0, 1, 2, 9, 19):
    print(h, 2 ** (h + 1) - 1, math.floor(math.log2(2 ** (h + 1) - 1)))
```

```text
0 1 0
1 3 1
2 7 2
9 1023 9
19 1048575 19
```

Pero eso es el mínimo. Nada impide que un árbol binario de *n* nodos tenga altura *n* − 1: basta con que cada nodo tenga un solo hijo, y entonces es una lista enlazada disfrazada. Que la altura sea log n o n es *la* pregunta de los árboles de búsqueda (capítulo 14).

## La representación enlazada

La forma más directa de guardar un árbol binario es la misma que una lista enlazada (capítulo 6), con dos punteros en vez de uno:

```python
class Nodo:
    __slots__ = ("valor", "izq", "der")

    def __init__(self, valor, izq=None, der=None):
        self.valor, self.izq, self.der = valor, izq, der

arbol = Nodo("F",
             Nodo("B", Nodo("A"), Nodo("D", Nodo("C"), Nodo("E"))),
             Nodo("G", None, Nodo("I", Nodo("H"))))
```

`__slots__` evita el diccionario de atributos de cada objeto y ahorra memoria (capítulo 12 de *Python por dentro*), lo que se nota en árboles de millones de nodos. Con esta representación, las funciones sobre árboles se escriben siguiendo la definición recursiva: el caso base es el árbol vacío (`None`) y el caso general combina lo que dicen los dos subárboles.

```python
def tamano(n):
    return 0 if n is None else 1 + tamano(n.izq) + tamano(n.der)

def altura(n):
    return -1 if n is None else 1 + max(altura(n.izq), altura(n.der))

def hojas(n):
    if n is None:
        return []
    if n.izq is None and n.der is None:
        return [n.valor]
    return hojas(n.izq) + hojas(n.der)

print(tamano(arbol), altura(arbol))  # => 9 3
print(hojas(arbol))  # => ['A', 'C', 'E', 'H']
```

Cada función visita cada nodo una vez y hace trabajo constante en él, así que cuestan Θ(n). La recurrencia es T(n) = T(i) + T(n − 1 − i) + O(1), donde *i* es el tamaño del subárbol izquierdo: sea cual sea el reparto, la suma da lineal (lo puedes comprobar con el árbol de recursión del capítulo 4). La memoria extra es la pila de llamadas: una llamada abierta por nivel, Θ(h). En un árbol equilibrado son unas pocas decenas; en uno degenerado, *n*, y eso tiene consecuencias que verás enseguida.

En C, cada nodo sería un `struct` con dos punteros pedido con `malloc`, y su coste oculto es el mismo que el de la lista enlazada: los nodos acaban repartidos por el *heap* y seguir un puntero es, a menudo, un fallo de caché (capítulo 12 de *Cómo funciona un ordenador*). Lo medirás en el capítulo 14.

## La representación en array

Hay árboles que siempre tienen la misma forma: los **completos**, en los que todos los niveles están llenos salvo, quizá, el último, que se rellena de izquierda a derecha. Para ellos existe una representación sin ningún puntero: se numeran los nodos por niveles, de arriba abajo y de izquierda a derecha, y cada uno va en la posición de su número.

![Árbol binario completo de diez nodos con los valores 50, 30, 70, 20, 40, 60, 80, 10, 25 y 35, numerados por niveles del 0 al 9; junto a cada nodo, en pequeño, su índice. Debajo, el array de diez casillas con los mismos valores en ese orden. El nodo del índice 1 (30) está destacado en azul y sus hijos, en los índices 3 (20) y 4 (40), en amarillo; en el array están destacadas las mismas casillas. Bajo el array, la regla: los hijos de i están en 2i + 1 y 2i + 2, y su padre en (i − 1) // 2.](figures/13-array-layout.svg "Un árbol completo guardado por niveles en un array")

Con la numeración desde 0, las relaciones son aritmética:

- los hijos del nodo *i* están en 2*i* + 1 y 2*i* + 2;
- su padre, en (*i* − 1) // 2.

```python
completo = [50, 30, 70, 20, 40, 60, 80, 10, 25, 35]

def hijos(i, a):
    return [a[j] for j in (2 * i + 1, 2 * i + 2) if j < len(a)]

print(hijos(1, completo), hijos(4, completo), hijos(5, completo))  # => [20, 40] [35] []
print(completo[(9 - 1) // 2])  # => 40
```

Las ventajas son grandes: no se gasta memoria en punteros, los nodos están contiguos (los primeros niveles caben en unas pocas líneas de caché) y moverse al padre o a un hijo es una multiplicación. Por eso los montículos (capítulo 15) y los árboles de segmentos (capítulo 17) se guardan así. En C, `2*i + 1` es un desplazamiento y una suma; el compilador ni siquiera necesita multiplicar.

El precio aparece si el árbol no es completo: cada hueco ocupa una casilla igualmente. La altura manda: un árbol de altura *h* necesita hasta 2ʰ⁺¹ − 1 casillas, tenga los nodos que tenga.

```python
def a_array(raiz):
    a = []
    def poner(n, i):
        if n is None:
            return
        if i >= len(a):
            a.extend([None] * (i + 1 - len(a)))
        a[i] = n.valor
        poner(n.izq, 2 * i + 1)
        poner(n.der, 2 * i + 2)
    poner(raiz, 0)
    return a

print(a_array(arbol))  # => ['F', 'B', 'G', 'A', 'D', None, 'I', None, None, 'C', 'E', None, None, 'H']

cadena = None
for v in range(20):            # 20 nodos, cada uno hijo derecho del anterior
    cadena = Nodo(v, None, cadena)
print(len(a_array(cadena)))  # => 1048575
```

Nueve nodos piden 14 casillas; una cadena de 20 nodos pide más de un millón. La representación en array es para árboles cuya forma controlas tú, no para los que crecen al ritmo de los datos.

## Hijo izquierdo, hermano derecho

¿Y los árboles en los que un nodo puede tener cualquier número de hijos, como un directorio o un elemento HTML? Lo natural en Python es una lista de hijos por nodo, y casi siempre es lo que conviene. Pero hay una representación clásica que convierte cualquier árbol en uno binario: cada nodo guarda un puntero a su **primer hijo** y otro a su **siguiente hermano**.

![Dos dibujos del mismo árbol general. Arriba, el árbol normal: la raíz A tiene tres hijos, B, C y D; B tiene dos hijos, E y F; D tiene uno, G. Abajo, el mismo árbol en la representación hijo izquierdo, hermano derecho: cada nodo tiene una flecha vertical, en azul, hacia su primer hijo (A a B, B a E, D a G) y una flecha horizontal, en amarillo, hacia su siguiente hermano (B a C, C a D, E a F). Los nodos sin hijos o sin hermanos no tienen la flecha correspondiente.](figures/13-left-child-right-sibling.svg "Primer hijo hacia abajo, siguiente hermano hacia la derecha")

Cada nodo tiene dos punteros, sea cual sea su número de hijos: no hace falta una lista que crezca (capítulo 5), y añadir un hijo al principio es O(1). Es exactamente la interfaz del DOM del navegador: `firstChild`, `nextSibling` y `parentNode`. React, en su reconciliador (*Fiber*), guarda el árbol de componentes igual: cada *fiber* tiene `child`, `sibling` y `return` (el padre), y así puede recorrer el árbol con un bucle, sin recursión, y pausar el trabajo a mitad de recorrido para no bloquear el navegador.

```python
class NodoG:
    __slots__ = ("nombre", "primero", "siguiente")

    def __init__(self, nombre):
        self.nombre, self.primero, self.siguiente = nombre, None, None

    def anadir(self, hijo):            # O(1): el nuevo pasa a ser el primero
        hijo.siguiente, self.primero = self.primero, hijo
        return hijo

def construir(nombre, hijos=()):
    n = NodoG(nombre)
    for h in reversed(hijos):          # al revés, para que queden en orden
        n.anadir(h)
    return n

def hijos_de(n):
    h = n.primero
    while h is not None:
        yield h
        h = h.siguiente

general = construir("A", [construir("B", [construir("E"), construir("F")]),
                          construir("C"), construir("D", [construir("G")])])
print([h.nombre for h in hijos_de(general)])  # => ['B', 'C', 'D']
```

El precio: llegar al hijo *k* cuesta *k* pasos. Si tu código necesita «el tercer hijo» a menudo, una lista de hijos es mejor.

## Recorridos en profundidad

Recorrer un árbol es visitar todos sus nodos. En un array o en una lista el orden es obvio; en un árbol hay que elegirlo. Los recorridos **en profundidad** bajan por una rama hasta el fondo antes de pasar a la siguiente, y se distinguen por el momento en que se procesa el nodo respecto a sus subárboles:

- **Preorden**: el nodo, luego el subárbol izquierdo, luego el derecho.
- **En orden** (*inorder*): el izquierdo, el nodo, el derecho.
- **Postorden**: el izquierdo, el derecho, el nodo.

```python
def preorden(n, salida):
    if n is not None:
        salida.append(n.valor)
        preorden(n.izq, salida)
        preorden(n.der, salida)
    return salida

def en_orden(n, salida):
    if n is not None:
        en_orden(n.izq, salida)
        salida.append(n.valor)
        en_orden(n.der, salida)
    return salida

def postorden(n, salida):
    if n is not None:
        postorden(n.izq, salida)
        postorden(n.der, salida)
        salida.append(n.valor)
    return salida

print("".join(preorden(arbol, [])))  # => FBADCEGIH
print("".join(en_orden(arbol, [])))  # => ABCDEFGHI
print("".join(postorden(arbol, [])))  # => ACEDBHIGF
```

El en orden ha salido alfabético, y no es casualidad: el árbol de ejemplo es un **árbol binario de búsqueda** (todo lo que hay a la izquierda de un nodo es menor que él y todo lo de la derecha, mayor). Recorrerlo en orden da las claves ordenadas, y en eso se basa el capítulo 14.

Cada orden tiene sus usos, y saber cuál pide un problema ahorra mucho:

- **Preorden**: cuando el padre tiene que procesarse antes que los hijos. Copiar un árbol (hay que crear el padre para colgarle los hijos), serializarlo, imprimir un índice con sangrías, o un `find` que lista cada directorio antes que su contenido.
- **Postorden**: cuando el padre necesita el resultado de sus hijos. Calcular tamaños (`du` suma lo de los hijos antes de dar el total del directorio), borrar un árbol (no puedes liberar el padre antes de soltar los hijos), evaluar una expresión, o los efectos de React, que se ejecutan de los hijos al padre.
- **En orden**: solo tiene sentido en árboles binarios, y casi siempre se usa para sacar las claves de un árbol de búsqueda en orden.

Esto, con la representación de hijos en lista, es el cálculo de `du`:

```python
def du(nodo):
    """Tamaño total de un directorio: un recorrido en postorden."""
    nombre, propio, hijos = nodo
    return propio + sum(du(h) for h in hijos)

proyecto = ("proyecto", 4, [("src", 4, [("main.py", 12, []), ("api.py", 30, [])]),
                            ("tests", 4, [("test_api.py", 9, [])]),
                            ("README.md", 2, [])])
print(du(proyecto))  # => 65
```

Fíjate en que los tres recorridos visitan los mismos nodos el mismo número de veces: todos cuestan Θ(n) en tiempo y Θ(h) en memoria. Lo único que cambia es *cuándo* haces tu trabajo en cada nodo.

## Sin recursión: la pila explícita

Los recorridos recursivos son cortos y claros, pero tienen un límite: cada nivel del árbol es un marco en la pila de llamadas (capítulo 4, y capítulo 17 de *Cómo funciona un ordenador*). CPython corta en 1000 niveles por defecto (`sys.getrecursionlimit()`), y un árbol degenerado llega ahí enseguida:

```python
import sys

larga = None
for v in range(3000):
    larga = Nodo(v, larga)            # cada nodo, hijo izquierdo del anterior

print(sys.getrecursionlimit())  # => 1000
try:
    altura(larga)
except RecursionError:
    print("RecursionError")
```

```text
1000
RecursionError
```

Subir el límite con `sys.setrecursionlimit` funciona hasta cierto punto, pero en algunos casos (llamadas que pasan por código en C) cada nivel también consume la pila del hilo, que es finita, y el proceso puede morir sin excepción. Si tus árboles vienen de fuera (un JSON que te mandan, un HTML que parseas) y su profundidad no está acotada, la solución robusta es no depender de la pila de llamadas: gestionar tú una **pila explícita** (capítulo 6) en el *heap*, que puede crecer lo que quepa en memoria.

El preorden es inmediato: saca un nodo, procésalo y apila sus hijos, el derecho primero para que el izquierdo salga antes.

```python
def preorden_iter(raiz):
    salida, pila = [], [raiz] if raiz else []
    while pila:
        n = pila.pop()
        salida.append(n.valor)
        if n.der:
            pila.append(n.der)
        if n.izq:
            pila.append(n.izq)
    return salida

print("".join(preorden_iter(arbol)))  # => FBADCEGIH
```

El en orden es más sutil, porque el nodo se procesa *entre* sus dos subárboles. La pila guarda los antepasados cuyo lado izquierdo estás recorriendo: bajas a la izquierda apilando, y cuando no puedes bajar más, desapilas, procesas y te vas al hijo derecho.

```python
def en_orden_iter(raiz):
    salida, pila, n = [], [], raiz
    while pila or n:
        while n:                        # baja todo lo que puedas a la izquierda
            pila.append(n)
            n = n.izq
        n = pila.pop()                  # el menor que queda sin visitar
        salida.append(n.valor)
        n = n.der
    return salida

print("".join(en_orden_iter(arbol)))  # => ABCDEFGHI
print(len(en_orden_iter(larga)))  # => 3000
```

Este bucle es la base de los **iteradores** de los árboles de búsqueda de muchas bibliotecas: el estado del recorrido es la pila, y cada `next()` hace un trozo del bucle. Cada nodo entra y sale de la pila una vez, así que recorrer todo cuesta Θ(n), y cada `next()` cuesta O(1) amortizado (capítulo 5), aunque uno concreto pueda costar O(h).

El postorden iterativo tiene un truco: si haces un preorden «espejo» (nodo, derecho, izquierdo) y le das la vuelta al resultado, obtienes izquierdo, derecho, nodo.

```python
def postorden_iter(raiz):
    salida, pila = [], [raiz] if raiz else []
    while pila:
        n = pila.pop()
        salida.append(n.valor)
        if n.izq:
            pila.append(n.izq)
        if n.der:
            pila.append(n.der)
    return salida[::-1]

print("".join(postorden_iter(arbol)))  # => ACEDBHIGF
```

Sirve para sacar la lista completa, no para procesar en *streaming*, porque no da el primer elemento hasta haber visto todos. Si necesitas un postorden perezoso, la pila tiene que recordar, para cada nodo, si ya volviste de su hijo derecho (uno de los ejercicios).

Una advertencia sobre los generadores recursivos, tan cómodos en Python:

```py
def en_orden_gen(n):
    if n:
        yield from en_orden_gen(n.izq)
        yield n.valor
        yield from en_orden_gen(n.der)
```

Cada valor tiene que subir por toda la cadena de generadores anidados, uno por nivel (capítulo 14 de *Python por dentro*): en un árbol equilibrado son O(log n) saltos por elemento, aceptable; en uno degenerado, O(n) por elemento y O(n²) en total, además de chocar con el límite de recursión. La versión con pila explícita no tiene ninguno de los dos problemas.

## Recorrido en anchura

El otro gran recorrido no baja por ramas: visita el árbol **por niveles**, la raíz, luego todos los de profundidad 1, luego los de profundidad 2. Se llama recorrido **en anchura** (*breadth-first*, BFS) y cambia una sola cosa respecto al preorden iterativo: la pila por una **cola** (capítulo 6). Lo que se apila primero sale último; lo que se encola primero, sale primero, y así los nodos salen en el orden en que se descubrieron.

```python
from collections import deque

def por_niveles(raiz):
    niveles, cola = [], deque([(raiz, 0)]) if raiz else deque()
    while cola:
        n, d = cola.popleft()
        if d == len(niveles):
            niveles.append([])
        niveles[d].append(n.valor)
        for h in (n.izq, n.der):
            if h:
                cola.append((h, d + 1))
    return niveles

print(por_niveles(arbol))  # => [['F'], ['B', 'G'], ['A', 'D', 'I'], ['C', 'E', 'H']]
```

`deque` es imprescindible aquí: `list.pop(0)` desplaza todos los elementos y convertiría el recorrido en cuadrático. Las diferencias prácticas entre profundidad y anchura:

- **Memoria.** La pila de un recorrido en profundidad guarda del orden de la altura; la cola de uno en anchura guarda un nivel entero, que en un árbol equilibrado es la mitad de los nodos. En un árbol ancho y poco profundo (un sistema de ficheros con directorios de miles de entradas), la anchura gasta mucho más.
- **Lo más cercano primero.** Si buscas el nodo más cercano a la raíz que cumpla algo (el primer directorio que contenga `pyproject.toml`, el componente más externo con cierta propiedad), la anchura lo encuentra sin explorar nada más profundo que él. La profundidad puede perderse por una rama enorme antes de mirar la de al lado.

En los grafos, donde un nodo puede alcanzarse por varios caminos, estos dos mismos recorridos son la base de todo (capítulo 19): BFS da los caminos más cortos sin pesos, y DFS, los ciclos y el orden topológico.

Python trae un recorrido en anchura en su propia biblioteca: `ast.walk`, que recorre el árbol sintáctico de un programa. Su código en `Lib/ast.py` es exactamente el bucle de arriba, con una `deque`. Su documentación dice que el orden «no está especificado»; que hoy sea en anchura es un detalle de implementación en el que no debes apoyarte. Si necesitas un orden concreto, `ast.NodeVisitor` recorre en preorden: visita un nodo y, desde `generic_visit`, sus hijos.

## Árboles de expresiones

Una expresión como `3 + 4 * x` es un árbol: cada operador es un nodo interno y sus operandos, sus hijos; los números y las variables son hojas. La precedencia ya no hace falta, porque la estructura la contiene: `*` está más abajo que `+`, así que se calcula antes.

![Árbol de la expresión (3 + 4 * x) - 10 / 2. La raíz es el operador de resta. Su hijo izquierdo es una suma, con hijos 3 y una multiplicación; la multiplicación tiene hijos 4 y x. Su hijo derecho es una división con hijos 10 y 2. Los operadores están en azul y las hojas (números y la variable x) en blanco.](figures/13-expression-tree.svg "El árbol de (3 + 4 * x) - 10 / 2: los operadores son nodos internos")

En el capítulo 18 de *Cómo funciona un ordenador* construiste un analizador que convierte texto en este árbol (con tuplas como `("+", a, b)`) y un generador de código para una CPU de juguete. Aquí nos interesa otra cosa: que cada operación clásica sobre expresiones es un recorrido concreto.

```python
def hoja(v):
    return Nodo(v)

expr = Nodo("-", Nodo("+", hoja(3), Nodo("*", hoja(4), hoja("x"))),
                 Nodo("/", hoja(10), hoja(2)))

OPS = {"+": lambda a, b: a + b, "-": lambda a, b: a - b,
       "*": lambda a, b: a * b, "/": lambda a, b: a / b}

def evaluar(n, entorno):
    if n.valor in OPS:                         # postorden: primero los hijos
        return OPS[n.valor](evaluar(n.izq, entorno), evaluar(n.der, entorno))
    return entorno.get(n.valor, n.valor)

print(evaluar(expr, {"x": 5}))  # => 18.0
```

**Evaluar** es un postorden: un operador no puede calcularse hasta tener los valores de sus dos hijos. **Imprimir** en notación normal (infija) es un en orden con paréntesis. La versión ingenua pone paréntesis en cada operador; la buena solo los pone cuando el hijo tiene menos prioridad que el padre, o la misma prioridad y va a la derecha de un operador no asociativo (`8 - (2 - 1)` no es `8 - 2 - 1`):

```python
PRIORIDAD = {"+": 1, "-": 1, "*": 2, "/": 2}

def infija(n, padre=None, lado=None):
    if n.valor not in OPS:
        return str(n.valor)
    texto = f"{infija(n.izq, n.valor, 'izq')} {n.valor} {infija(n.der, n.valor, 'der')}"
    if padre and (PRIORIDAD[n.valor] < PRIORIDAD[padre] or
                  (PRIORIDAD[n.valor] == PRIORIDAD[padre] and lado == "der"
                   and padre in "-/")):
        texto = f"({texto})"
    return texto

print(infija(expr))  # => 3 + 4 * x - 10 / 2
print(infija(Nodo("*", Nodo("+", hoja(1), hoja(2)), hoja(3))))  # => (1 + 2) * 3
print(infija(Nodo("-", hoja(8), Nodo("-", hoja(2), hoja(1)))))  # => 8 - (2 - 1)
```

Y el **postorden** a secas da la notación polaca inversa (RPN), la de las calculadoras HP y la de las máquinas de pila: cada operando se apila y cada operador desapila dos y apila el resultado. Es exactamente lo que hace el bytecode de CPython (capítulo 1 de *Python por dentro*): `LOAD` de los operandos y `BINARY_OP` después.

```python
def rpn(n):
    return [str(v) for v in postorden(n, [])]

def evaluar_rpn(fichas, entorno):
    pila = []
    for f in fichas:
        if f in OPS:
            b, a = pila.pop(), pila.pop()      # el de arriba es el operando derecho
            pila.append(OPS[f](a, b))
        else:
            pila.append(entorno[f] if f in entorno else int(f))
    return pila.pop()

print(" ".join(rpn(expr)))  # => 3 4 x * + 10 2 / -
print(evaluar_rpn(rpn(expr), {"x": 5}))  # => 18.0
```

La pila de `evaluar_rpn` es la misma pila de llamadas de `evaluar`, puesta a la vista: dos formas de hacer el mismo postorden.

El módulo `ast` de Python te da el árbol de cualquier expresión real, con los mismos nodos internos y hojas:

```python
import ast

arbol_py = ast.parse("3 + 4 * x", mode="eval")
print([type(n).__name__ for n in ast.walk(arbol_py)])  # => ['Expression', 'BinOp', 'Constant', 'Add', 'BinOp', 'Constant', 'Mult', 'Name', 'Load']
```

`ast.walk` ha salido en anchura, como prometía su código: primero la suma, luego sus hijos (`3`, el operador `Add` y la multiplicación), luego los de la multiplicación. Las herramientas que revisan código (linters como Ruff, formateadores, los *codemods* que reescriben una API en todo un repositorio) son recorridos de árboles como este; cuando revises código generado por IA que manipule código con expresiones regulares, la pregunta que toca es si no sería mejor recorrer el árbol.

## Resumen

- Un árbol tiene una raíz y cada otro nodo, un único padre; con *n* nodos tiene *n* − 1 aristas. La altura es la profundidad máxima: entre ⌊log n⌋ (perfecto) y *n* − 1 (degenerado), y esa diferencia decide el coste de casi todo.
- **Enlazado**: un nodo con punteros a sus hijos; flexible, pero cada salto puede ser un fallo de caché. **En array**: para árboles completos, hijos en 2*i* + 1 y 2*i* + 2, sin punteros y contiguo (montículos, árboles de segmentos). **Hijo izquierdo, hermano derecho**: cualquier árbol con dos punteros por nodo (el DOM, las *fibers* de React).
- Los recorridos en profundidad cuestan Θ(n) y se distinguen por cuándo procesan el nodo: **preorden** (antes que los hijos: copiar, serializar), **en orden** (entre ellos: claves ordenadas de un árbol de búsqueda) y **postorden** (después: tamaños, borrado, evaluar).
- La recursión gasta un marco por nivel y choca con el límite de 1000 de CPython en árboles profundos; con una **pila explícita** el recorrido depende solo de la memoria. Los generadores con `yield from` cuestan O(h) por elemento.
- El recorrido **en anchura** cambia la pila por una `deque`: visita por niveles, encuentra primero lo más cercano a la raíz y gasta memoria del orden del nivel más ancho.
- En un árbol de expresiones, evaluar es un postorden, imprimir es un en orden con paréntesis y la notación polaca inversa es el postorden que ejecuta una máquina de pila. `ast.walk` recorre en anchura por detalle de implementación; `ast.NodeVisitor`, en preorden.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un árbol binario tiene el preorden <code>FBADCEGIH</code> y el en orden <code>ABCDEFGHI</code>. Explica por qué con estos dos recorridos se puede reconstruir el árbol entero y por qué con el preorden solo no.</summary>

El primer elemento del preorden es siempre la raíz: `F`. En el en orden, todo lo que está a la izquierda de `F` (`ABCDE`) es el subárbol izquierdo y todo lo de la derecha (`GHI`), el derecho. Ahora sabes cuántos nodos tiene cada subárbol, así que puedes partir también el preorden: tras `F` vienen los 5 del izquierdo (`BADCE`) y luego los 3 del derecho (`GIH`). Cada mitad es otra vez un preorden y un en orden del mismo subárbol, y se repite la operación hasta llegar a árboles vacíos.

```python
def reconstruir(pre, ino):
    if not pre:
        return None
    raiz = pre[0]
    k = ino.index(raiz)                 # tamaño del subárbol izquierdo
    return Nodo(raiz, reconstruir(pre[1:k + 1], ino[:k]), reconstruir(pre[k + 1:], ino[k + 1:]))

copia = reconstruir("FBADCEGIH", "ABCDEFGHI")
print("".join(postorden(copia, [])))  # => ACEDBHIGF
```

Con el preorden solo no basta porque no dice dónde acaba el subárbol izquierdo: `AB` en preorden puede ser `A` con `B` a la izquierda o `A` con `B` a la derecha. Necesitas la información que da el en orden (o marcar los huecos: un preorden que escriba `None` donde no hay hijo sí determina el árbol, y es como se serializan los árboles en la práctica). La versión de arriba cuesta O(n²) en el peor caso por los `index` y las copias de cadenas; con un diccionario de posiciones y índices en lugar de rebanadas baja a O(n). Exige además que los valores no se repitan.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe un generador <code>postorden_perezoso(raiz)</code> que dé los valores en postorden de uno en uno, sin recursión y sin construir antes la lista entera. Compruébalo con el árbol de ejemplo y con la cadena de 3000 nodos.</summary>

El nodo se procesa al volver de su hijo derecho, así que la pila tiene que saber si ya se ha bajado por ese lado. La forma más simple es guardar parejas `(nodo, visto)`: la primera vez que sale un nodo se vuelve a apilar marcado, seguido de sus hijos; la segunda vez se emite.

```python
def postorden_perezoso(raiz):
    pila = [(raiz, False)] if raiz else []
    while pila:
        n, visto = pila.pop()
        if visto:
            yield n.valor
            continue
        pila.append((n, True))          # volveremos a él después de sus hijos
        if n.der:
            pila.append((n.der, False))
        if n.izq:
            pila.append((n.izq, False))

print("".join(postorden_perezoso(arbol)))  # => ACEDBHIGF
gen = postorden_perezoso(larga)
print(next(gen), sum(1 for _ in gen) + 1)  # => 0 3000
```

Cada nodo entra dos veces en la pila, así que el total sigue siendo Θ(n), y la pila nunca pasa de unas 2h + 1 entradas. En la cadena de 3000 nodos, el primer valor (`0`, la hoja del fondo) sale tras bajar los 3000 niveles, pero sin `RecursionError`. Es el patrón general para convertir cualquier recursión en un bucle: la pila guarda «qué me queda por hacer» con este nodo.
</details>

<details class="ej" markdown="1">
<summary>3. Tu API recibe JSON de clientes externos y una función recursiva lo recorre para validar los campos. Un cliente manda <code>[[[[…]]]]</code> con 100 000 niveles. ¿Qué pasa y cómo lo arreglas?</summary>

Primero, quizá ni llegue a tu función: el propio `json.loads` de CPython es recursivo en C y tiene su propia protección. En mis pruebas con la 3.14, un `"[" * 100_000 + "]" * 100_000` lanza `RecursionError` dentro de `json.loads`, que el marco web convertirá en un error 500 si no lo capturas. Si el documento es menos profundo (por ejemplo, 5 000 niveles) y el parser lo acepta, tu validador recursivo en Python lanzará `RecursionError` al pasar de los 1000 marcos.

Las soluciones, de más a menos importante:

1. **Limita el tamaño y la profundidad en la entrada.** Un límite de tamaño del cuerpo de la petición en el proxy o en el servidor, y una comprobación de profundidad máxima razonable (por ejemplo, 64), devolviendo un 400 o un 422. Ningún dato legítimo de tu dominio tiene 5 000 niveles.
2. **Recorre con pila explícita**, como en este capítulo: el validador deja de depender de la pila de llamadas y su coste es lineal en el tamaño del documento.
3. **No subas `sys.setrecursionlimit` a lo loco** para «arreglarlo»: si la recursión pasa por funciones en C, cada nivel consume pila del hilo y puedes matar el proceso con una violación de segmento en lugar de una excepción, lo que es peor (y una forma de denegación de servicio).

Es un caso real de lo que hace un recorrido en producción: cuando la forma del árbol la decide otro, la altura puede ser *n*, y todo lo que cueste O(h) en memoria de pila es una puerta abierta.
</details>
