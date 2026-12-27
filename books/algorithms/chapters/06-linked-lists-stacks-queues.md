# Listas enlazadas, pilas y colas

El array dinámico del capítulo 5 tiene dos puntos débiles: meter o sacar por el principio obliga a desplazar todo lo demás, y crecer de vez en cuando obliga a copiarlo todo. La **lista enlazada** es la estructura que los evita: cada elemento vive en su propio trozo de memoria y apunta al siguiente, así que nada se desplaza ni se copia nunca. Los libros clásicos la presentan como la alternativa natural al array, con una tabla de costes en la que gana en inserciones y borrados.

Este capítulo la construye en Python y en C, con sus dos variantes (simple y doble) y el truco que la hace manejable, el **nodo centinela**. Con esas piezas monta las dos estructuras lineales que usarás siempre, la **pila** y la **cola**, y la alternativa que de verdad se usa para las colas, el **búfer circular**, que es también lo que hay dentro de `collections.deque`. Y termina con lo que la tabla de costes no cuenta: por qué, en un ordenador real, la lista enlazada pierde casi siempre, incluso donde la teoría dice que gana.

## Un nodo y un puntero

Una lista enlazada simple es una cadena de **nodos**. Cada nodo guarda un valor y una referencia al siguiente; el último apunta a nada (`None` en Python, `NULL` en C). De la lista solo se guarda la referencia al primero, la **cabeza**:

```python
class Nodo:
    __slots__ = ("valor", "siguiente")         # sin __dict__: menos memoria por nodo

    def __init__(self, valor, siguiente=None):
        self.valor, self.siguiente = valor, siguiente

def desde(valores):
    cabeza = None
    for v in reversed(valores):
        cabeza = Nodo(v, cabeza)               # meter por delante: O(1)
    return cabeza

def a_lista(cabeza):
    resultado = []
    while cabeza is not None:
        resultado.append(cabeza.valor)
        cabeza = cabeza.siguiente
    return resultado

lista = desde([3, 8, 1, 6])
print(a_lista(lista))  # => [3, 8, 1, 6]
print(lista.siguiente.siguiente.valor)  # => 1
```

Meter un elemento por delante es crear un nodo que apunte a la cabeza actual: O(1), sin tocar nada más. Por eso `desde` recorre los valores al revés: cada uno se pone delante del anterior.

Lo que se pierde es el acceso directo. En un array, el elemento `i` está en una dirección que se calcula; en una lista enlazada, para llegar al nodo `i` hay que seguir `i` referencias, una detrás de otra, porque la dirección de cada nodo solo se conoce leyendo el anterior:

```python
def iesimo(cabeza, i):
    pasos = 0
    while i > 0:
        cabeza, i, pasos = cabeza.siguiente, i - 1, pasos + 1
    return cabeza.valor, pasos

larga = desde(list(range(10_000)))
print(iesimo(larga, 9_999))  # => (9999, 9999)
```

`lista[i]` pasa de O(1) a O(i). Y buscar un valor sigue siendo O(n), como en un array desordenado.

![Dos listas enlazadas, una encima de otra. Arriba, una lista simple: un puntero llamado cabeza apunta al primer nodo, con valor 3; cada nodo tiene una casilla para el valor y otra para el puntero al siguiente; los nodos 3, 8, 1 y 6 se encadenan de izquierda a derecha, y el puntero del 6 apunta a None. Abajo, una lista doble circular con centinela: un nodo centinela sin valor, seguido de los nodos 3, 8 y 1. Cada nodo tiene un puntero al siguiente, dibujado arriba hacia la derecha, y otro al anterior, dibujado abajo hacia la izquierda. El siguiente del último nodo, el 1, vuelve al centinela por una línea que pasa por encima, y el anterior del centinela apunta al 1 por otra línea que pasa por debajo.](figures/06-linked-lists.svg "Una lista simple terminada en None y una lista doble circular con nodo centinela")

## La lista simple en C y el puntero al enlace

En C se ve lo que cuesta cada nodo. Un nodo con un `int` y un puntero ocupa 16 bytes: 4 del valor, 4 de relleno para que el puntero quede alineado a 8 y 8 del puntero. Y cada nodo es un `malloc` aparte, que en glibc ocupa como mínimo un *chunk* de 32 bytes (capítulo 10 de *Sistemas operativos*): **32 bytes de memoria para guardar 4 bytes de datos**. Un array de `int` gasta 4.

Borrar es la operación interesante. Para quitar un nodo hay que cambiar el puntero que apunta a él, que es el `sig` del nodo anterior… salvo que sea el primero, en cuyo caso es la propia cabeza. La versión ingenua lleva un `anterior` y un `if` para el caso especial. La versión elegante recorre la lista con un **puntero al enlace**, un `struct nodo **` que apunta al campo que habría que cambiar, sea la cabeza o un `sig`:

```c
#include <stdio.h>
#include <stdlib.h>

struct nodo {
    int valor;
    struct nodo *sig;
};

static struct nodo *meter_delante(struct nodo *cabeza, int valor) {
    struct nodo *n = malloc(sizeof *n);
    if (n == NULL) exit(1);
    n->valor = valor;
    n->sig = cabeza;
    return n;
}

static void borrar(struct nodo **enlace, int valor) {
    while (*enlace != NULL && (*enlace)->valor != valor)
        enlace = &(*enlace)->sig;          // ahora apunta al campo sig del nodo actual
    if (*enlace != NULL) {
        struct nodo *muerto = *enlace;
        *enlace = muerto->sig;             // quien apuntaba a él se lo salta
        free(muerto);
    }
}

static void imprimir(const struct nodo *n) {
    if (n == NULL) printf("(vacía)");
    for (; n != NULL; n = n->sig) printf(n->sig ? "%d -> " : "%d", n->valor);
    printf("\n");
}

int main(void) {
    struct nodo *cabeza = NULL;
    for (int v = 5; v >= 1; v--) cabeza = meter_delante(cabeza, v);
    imprimir(cabeza);                          // => 1 -> 2 -> 3 -> 4 -> 5
    borrar(&cabeza, 1);                        // la cabeza
    borrar(&cabeza, 3);                        // uno del medio
    borrar(&cabeza, 5);                        // el último
    borrar(&cabeza, 9);                        // uno que no está
    imprimir(cabeza);                          // => 2 -> 4
    printf("%zu bytes por nodo\n", sizeof(struct nodo));   // => 16 bytes por nodo
    while (cabeza != NULL) {
        struct nodo *s = cabeza->sig;
        free(cabeza);
        cabeza = s;
    }
    imprimir(cabeza);                          // => (vacía)
    return 0;
}
```

`borrar` no distingue casos: al principio `enlace` apunta a la variable `cabeza` y, en cada paso, al campo `sig` del nodo que acaba de mirar. Cuando encuentra el valor, escribe en ese campo, sea cual sea. Borrar sigue siendo O(n) por la búsqueda; lo que es O(1) es el enlace en sí, **una vez que sabes dónde**.

Esa es la letra pequeña de la tabla de costes: «insertar y borrar en O(1)» quiere decir «si ya tienes el nodo (o el enlace que apunta a él)». Si tienes que buscarlo, pagas O(n) igual que en un array.

## La lista doble y el nodo centinela

En la lista simple, quitar un nodo del que solo tienes la referencia exige recorrer desde la cabeza para encontrar el anterior. La **lista doblemente enlazada** añade a cada nodo un puntero al **anterior**: con el nodo en la mano, quitarlo es enganchar su anterior con su siguiente, O(1), sin recorrer nada. Cuesta un puntero más por nodo.

Los casos especiales se multiplican, eso sí: el nodo puede ser el primero (no tiene anterior), el último (no tiene siguiente) o el único. El truco que los elimina todos es el **nodo centinela**: un nodo falso, sin valor, que hace de principio y de final a la vez. La lista se cierra en un círculo: el siguiente del último es el centinela y el anterior del primero, también. Una lista vacía es el centinela solo, apuntándose a sí mismo. Como todos los nodos reales tienen siempre anterior y siguiente, no hay ni un `if`:

```python
class NodoDoble:
    __slots__ = ("valor", "ant", "sig")

    def __init__(self, valor=None):
        self.valor = valor
        self.ant = self.sig = self             # solo: se apunta a sí mismo

class ListaDoble:
    def __init__(self):
        self.centinela = NodoDoble()
        self.n = 0

    def insertar_antes(self, nodo, valor):
        nuevo = NodoDoble(valor)
        nuevo.ant, nuevo.sig = nodo.ant, nodo
        nodo.ant.sig = nuevo
        nodo.ant = nuevo
        self.n += 1
        return nuevo                           # el nodo, para poder quitarlo luego

    def añadir(self, valor):                   # al final: justo antes del centinela
        return self.insertar_antes(self.centinela, valor)

    def quitar(self, nodo):
        nodo.ant.sig = nodo.sig
        nodo.sig.ant = nodo.ant
        nodo.ant = nodo.sig = None             # que no sujete a sus vecinos
        self.n -= 1
        return nodo.valor

    def __iter__(self):
        nodo = self.centinela.sig
        while nodo is not self.centinela:
            yield nodo.valor
            nodo = nodo.sig

doble = ListaDoble()
nodos = [doble.añadir(v) for v in ["a", "b", "c", "d"]]
doble.quitar(nodos[0])                         # el primero
doble.quitar(nodos[3])                         # el último
print(list(doble), doble.n)  # => ['b', 'c'] 2
doble.quitar(nodos[1])
doble.quitar(nodos[2])                         # el único que quedaba
print(list(doble), doble.centinela.sig is doble.centinela)  # => [] True
```

`quitar` es el mismo código para el primero, el último y el único. `añadir` al final es insertar antes del centinela; meter al principio sería insertar antes de `centinela.sig`. Vas a usar justo esta estructura en el proyecto del capítulo 8, la caché LRU, donde cada acceso tiene que mover un nodo al final en O(1). `functools.lru_cache` usa exactamente esta estructura, con una lista de Python de cuatro casillas como nodo y una raíz que hace de centinela; el `OrderedDict` de CPython, una lista doble sin centinela, con referencias al primero y al último.

## La pila: lo último que entra, lo primero que sale

Una **pila** (*stack*, LIFO: *last in, first out*) solo admite dos operaciones: meter un elemento arriba (*push*) y sacar el de arriba (*pop*). Es la estructura de la pila de llamadas (capítulo 4): cada llamada mete su marco y cada `return` lo saca. También la de «deshacer» en un editor, la del botón Atrás del navegador y la que recorre un grafo en profundidad sin recursión (capítulo 19).

Con un array dinámico, la pila es perfecta: meter y sacar por el **final** de una `list` son `append` y `pop`, O(1) amortizado, con los elementos contiguos. No hace falta ninguna clase:

```python
PAREJA = {")": "(", "]": "[", "}": "{"}

def equilibrado(texto):
    pila = []
    for c in texto:
        if c in "([{":
            pila.append(c)
        elif c in PAREJA:
            if not pila or pila.pop() != PAREJA[c]:
                return False
    return not pila                            # sobra alguno abierto

pruebas = ["f(a[1], {'b': 2})", "f(a[1)]", "((x)", "x))"]
print([equilibrado(t) for t in pruebas])  # => [True, False, False, False]
```

El cierre tiene que corresponder al **último** abierto que queda sin cerrar: exactamente lo que da la cima de la pila. El segundo texto falla porque cierra `)` cuando lo último abierto era `[`; el tercero, porque acaba con un paréntesis abierto; el cuarto, porque cierra uno que nunca se abrió. Es lo primero que hace el analizador de cualquier lenguaje, y la razón de que los mensajes de error de paréntesis señalen el sitio exacto.

La lista enlazada también sirve de pila (meter y sacar por la cabeza es O(1) sin amortizar), y así las usan el *kernel* y los asignadores de memoria para sus listas de bloques libres (el `malloc` de juguete del capítulo 12 de *Sistemas operativos* es eso). Pero en un programa normal, la `list` gana: menos memoria y elementos contiguos.

## La cola y el búfer circular

Una **cola** (FIFO: *first in, first out*) mete por un extremo y saca por el otro: la cola de tareas de un *worker*, los mensajes pendientes de un *socket*, las peticiones esperando a un servidor. Con una `list`, meter al final es barato, pero sacar del principio, `pop(0)`, desplaza todos los demás un hueco: O(n). En la máquina del autor, vaciar con `pop(0)` una cola de 10 000 elementos tarda unos 3,6 ms, y una de 100 000, unos 350 ms: diez veces más elementos, casi cien veces más tiempo. Es el patrón cuadrático del capítulo 5 disfrazado.

La solución sin punteros es el **búfer circular** (*ring buffer*): un array de tamaño fijo en el que el principio de la cola **se mueve** en lugar de desplazar los datos. Se guarda el índice del primer elemento (`inicio`) y cuántos hay (`n`); el siguiente hueco libre está en `(inicio + n) % capacidad`, y el operador `%` hace que, al pasar del final del array, se vuelva a la casilla 0. Cuando se llena, crece como un array dinámico, copiando los elementos en orden:

```python
class ColaCircular:
    def __init__(self, capacidad=4):
        self.datos = [None] * capacidad
        self.inicio = 0                        # índice del primero
        self.n = 0

    def __len__(self):
        return self.n

    def encolar(self, x):
        if self.n == len(self.datos):
            self._crecer()
        self.datos[(self.inicio + self.n) % len(self.datos)] = x
        self.n += 1

    def desencolar(self):
        if self.n == 0:
            raise IndexError("cola vacía")
        x, self.datos[self.inicio] = self.datos[self.inicio], None
        self.inicio = (self.inicio + 1) % len(self.datos)
        self.n -= 1
        return x

    def _crecer(self):
        cap = len(self.datos)
        en_orden = [self.datos[(self.inicio + i) % cap] for i in range(self.n)]
        self.datos = en_orden + [None] * cap   # el doble, con el primero en la casilla 0
        self.inicio = 0

cola = ColaCircular()
for x in [1, 2, 3]:
    cola.encolar(x)
print(cola.desencolar(), cola.desencolar())  # => 1 2
for x in [4, 5, 6]:
    cola.encolar(x)
print(cola.datos, cola.inicio)  # => [5, 6, 3, 4] 2
cola.encolar(7)                                # lleno: crece y se desenrolla
print(cola.datos, cola.inicio)  # => [3, 4, 5, 6, 7, None, None, None] 0
print([cola.desencolar() for _ in range(len(cola))])  # => [3, 4, 5, 6, 7]
```

Tras sacar el 1 y el 2, el principio está en la casilla 2. Al meter el 5 y el 6 se llega al final del array y se sigue por la casilla 0: los datos quedan «dados la vuelta», `[5, 6, 3, 4]`, pero en orden desde `inicio`. Encolar y desencolar son O(1) (amortizado al crecer), sin desplazar nada.

![Búfer circular de 8 casillas, dibujado como un anillo y, debajo, como el array que lo guarda. Las casillas 6, 7, 0 y 1 contienen los valores 3, 4, 5 y 6, en ese orden de la cola; las casillas 2, 3, 4 y 5 están vacías. Una flecha marcada inicio señala la casilla 6, donde está el primero de la cola, el 3. Otra flecha marcada fin señala la casilla 2, el siguiente hueco libre. En el array de abajo, el 5 y el 6 aparecen en las casillas 0 y 1, antes que el 3 y el 4 en las 6 y 7: la cola da la vuelta al final del array.](figures/06-ring-buffer.svg "Un búfer circular: la cola empieza en inicio y da la vuelta al final del array")

Guardar `n` resuelve una ambigüedad clásica: si solo guardaras `inicio` y `fin`, una cola vacía y una llena tendrían los dos iguales. Las alternativas son dejar siempre un hueco sin usar (llena es `fin + 1 == inicio`) o, con capacidades potencia de dos, usar contadores que no se reducen módulo la capacidad y calcular la posición con una máscara, como hace el `kfifo` del *kernel* de Linux. Los búferes circulares de tamaño fijo, sin crecer, están por todas partes donde la memoria es fija: la UART de un microcontrolador (capítulo 20 de *Electrónica digital y microcontroladores*), los anillos de una tarjeta de red, los «últimos N eventos» de un registro.

## `deque` por dentro: bloques enlazados

`collections.deque` es la cola que usarás en Python: meter y sacar por los dos extremos en O(1). El capítulo 8 de *Python por dentro* cuenta que por dentro es una lista doblemente enlazada de bloques de 64 punteros. Con lo que llevas de capítulo puedes ver por qué ese diseño, y no otro.

Una lista doble con un nodo por elemento gastaría, por cada elemento, dos punteros de enlace y la cabecera de un `malloc`: cuatro veces lo que ocupa el puntero al objeto. Un búfer circular gastaría solo el puntero, pero al crecer tendría que copiar todo, y un `append` suelto podría tardar milisegundos. La `deque` de CPython es un híbrido: los elementos van en **bloques** de 64 casillas contiguas (el `BLOCKLEN` de `Modules/_collectionsmodule.c`), y los bloques se enlazan en una lista doble. Dos punteros de enlace por cada 64 elementos, nada que copiar nunca al crecer, y dentro de cada bloque, elementos contiguos para la caché.

![Diagrama de una deque de CPython con tres bloques enlazados. Cada bloque es una fila de casillas con un puntero leftlink a la izquierda y un puntero rightlink a la derecha; se dibujan 8 casillas por bloque para representar las 64. Los rightlink apuntan al bloque siguiente y los leftlink al anterior. En el bloque izquierdo, las primeras casillas están vacías y una flecha leftindex señala la primera ocupada; el bloque central está lleno; en el bloque derecho, solo las primeras casillas están ocupadas y una flecha rightindex señala la última ocupada. Dos punteros de la propia deque, leftblock y rightblock, apuntan al primer y al último bloque.](figures/06-deque-blocks.svg "Una deque de CPython: bloques de 64 casillas en una lista doble, con índices al primero y al último")

La `deque` guarda el bloque de la izquierda y el de la derecha, y el índice del primer y del último elemento dentro de ellos (`leftindex`, `rightindex`). Una `deque` vacía empieza con un solo bloque y los índices en el centro (`CENTER + 1` y `CENTER`), para poder crecer hacia los dos lados sin pedir otro bloque enseguida. `appendleft` decrementa `leftindex` y, si se sale del bloque, engancha uno nuevo por la izquierda; los bloques que se vacían se guardan (hasta 16) para reutilizarlos sin llamar a `malloc`.

El precio es el acceso por índice. `d[i]` tiene que saltar de bloque en bloque hasta el que contiene `i`: CPython empieza por el extremo más cercano (`deque_item_lock_held`), así que son como mucho n/128 saltos, O(n). En la máquina del autor, con un millón de elementos (mejor de siete repeticiones):

```text
d[0], d[-1]          ~15 ns
d[500_000]           ~9400 ns    (unos 7800 saltos de bloque)
lista[500_000]       ~9 ns
```

Y `del d[i]` en medio rota la `deque` hasta poner `i` en un extremo, lo saca y la rota de vuelta. Para colas por los extremos, `deque`; para acceso por posición, `list`. La biblioteca estándar la usa así: `asyncio.Queue` guarda sus elementos en una `deque`, y vaciar una cola de 100 000 elementos con `popleft` tarda unos 2,6 ms en la máquina del autor, frente a los ~350 ms de `list.pop(0)`.

## Por qué la lista enlazada pierde casi siempre

En el capítulo 11 de *Cómo funciona un ordenador* mediste el precio de seguir punteros: recorrer una lista con los nodos dispersos costaba ~73 ns por nodo, y con los mismos nodos en orden, 1,2 ns. Cada salto a un nodo que no está en caché es un viaje a la RAM, y el *prefetcher* no puede adelantarse porque la dirección del siguiente nodo está **dentro** del nodo que aún no ha llegado. Aquí toca la pregunta que eso deja abierta: ¿y en las operaciones donde la lista enlazada gana en la tabla de costes?

El caso de libro es mantener una secuencia ordenada metiendo elementos en su sitio. En un array hay que buscar la posición y desplazar todo lo que va detrás; en una lista enlazada, buscar la posición y enganchar el nodo, O(1). Cuenta los pasos de los dos con búsqueda lineal (comparar es un paso, desplazar un elemento o saltar a un nodo, otro):

```python
import random

def insercion_ordenada(n, semilla=7):
    azar = random.Random(semilla)
    array, pasos_array = [], 0
    cabeza, pasos_lista = None, 0
    for _ in range(n):
        x = azar.random()
        i = 0
        while i < len(array) and array[i] < x:
            i += 1
        pasos_array += i + (len(array) - i)          # comparar + desplazar el resto
        array.insert(i, x)
        anterior, nodo = None, cabeza
        while nodo is not None and nodo.valor < x:
            anterior, nodo = nodo, nodo.siguiente
            pasos_lista += 1                         # saltar al siguiente nodo
        nuevo = Nodo(x, nodo)
        if anterior is None:
            cabeza = nuevo
        else:
            anterior.siguiente = nuevo
    return pasos_array, pasos_lista

pasos_array, pasos_lista = insercion_ordenada(2000)
print(pasos_array, 2000 * 1999 // 2)  # => 1999000 1999000
print(round(pasos_lista / pasos_array, 2))  # => 0.51
```

El array hace exactamente n(n − 1)/2 pasos (en cada inserción, comparar hasta la posición más desplazar desde ella suman todo el array); la lista, la mitad, porque solo recorre hasta la posición. Los dos son Θ(n²), y la lista hace la mitad de trabajo. Ahora mídelo en C, donde no hay intérprete que lo enmascare:

```c
// cc: -O2
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

struct nodo {
    int valor;
    struct nodo *sig;
};

static unsigned estado;
static int aleatorio(void) {                 // congruencial: siempre la misma serie
    estado = estado * 1103515245u + 12345u;
    return (int)(estado >> 8);
}

static double segundos(void) {
    struct timespec t;
    timespec_get(&t, TIME_UTC);
    return t.tv_sec + t.tv_nsec / 1e9;
}

static double con_array(int n) {
    int *a = malloc(n * sizeof *a);
    estado = 1;
    double t0 = segundos();
    for (int k = 0; k < n; k++) {
        int x = aleatorio(), i = 0;
        while (i < k && a[i] < x) i++;                    // buscar
        memmove(&a[i + 1], &a[i], (k - i) * sizeof *a);   // desplazar el resto
        a[i] = x;
    }
    double t = segundos() - t0;
    free(a);
    return t;
}

static double con_lista(int n) {
    struct nodo *cabeza = NULL;
    estado = 1;
    double t0 = segundos();
    for (int k = 0; k < n; k++) {
        struct nodo *nuevo = malloc(sizeof *nuevo);
        if (nuevo == NULL) exit(1);
        nuevo->valor = aleatorio();
        struct nodo **enlace = &cabeza;
        while (*enlace != NULL && (*enlace)->valor < nuevo->valor)
            enlace = &(*enlace)->sig;                      // buscar
        nuevo->sig = *enlace;                              // enlazar: O(1)
        *enlace = nuevo;
    }
    double t = segundos() - t0;
    while (cabeza != NULL) {
        struct nodo *s = cabeza->sig;
        free(cabeza);
        cabeza = s;
    }
    return t;
}

int main(void) {
    int tamanos[] = {10000, 40000};
    for (int j = 0; j < 2; j++) {
        int n = tamanos[j];
        double ta = con_array(n), tl = con_lista(n);
        printf("n = %d: array %.0f ms, lista %.0f ms\n", n, ta * 1000, tl * 1000);
    }
    return 0;
}
```

En la máquina del autor (GCC con `-O2`, mejor de tres ejecuciones; con Clang sale lo mismo):

```text
n = 10000: array 6 ms, lista 64 ms
n = 40000: array 93 ms, lista 2003 ms
```

La lista hace la mitad de pasos y tarda **veinte veces más**. Las razones se suman:

- **Los pasos del array son baratos y predecibles.** Comparar `a[i]` con `x` en un recorrido secuencial lo sirve la caché (16 enteros por línea) y lo adelanta el *prefetcher*. Y `memmove` desplaza la memoria a bloques de 32 o 64 bytes con instrucciones vectoriales: mover un `int` cuesta una fracción de ciclo.
- **Cada paso de la lista espera al anterior.** Los nodos se crearon en el orden en que llegaron los números, pero se recorren en orden de valor: cada salto va a una dirección arbitraria, y no se puede pedir el siguiente nodo hasta tener el actual. El procesador no puede solapar nada (capítulo 3).
- **La lista ocupa ocho veces más.** 40 000 nodos son unos 1,2 MiB de *chunks* de 32 bytes, más que la L2 de esta máquina (1 MiB); el array, unos 156 KiB, cabe holgado.

Bjarne Stroustrup popularizó este experimento en sus charlas, y la conclusión que sacaba sigue valiendo: para secuencias que se recorren, el array gana casi siempre, incluso en los casos de libro de la lista enlazada, porque **encontrar** el sitio domina sobre **modificar** en el sitio, y encontrar es lo que la lista hace peor. Si además la búsqueda puede ser binaria (capítulo 9), el array baja a O(log n) para buscar y la ventaja crece.

¿Cuándo gana de verdad la lista enlazada? Cuando ya tienes el nodo en la mano y no hay que buscar nada:

- Quitar o mover un elemento del que guardas una referencia, como en la caché LRU del capítulo 8: la tabla hash te da el nodo y la lista doble lo mueve en O(1).
- **Listas intrusivas**, en las que los punteros de enlace van dentro del propio objeto: el *kernel* de Linux mete un `struct list_head` en sus estructuras para encadenar procesos, páginas o temporizadores sin reservar nodos aparte.
- Listas de bloques libres en un asignador, donde el «nodo» es el propio bloque libre y no ocupa memoria extra.
- Estructuras que no se pueden mover de sitio porque otros guardan punteros a sus elementos (justo lo que un array dinámico no puede prometer, capítulo 5).

## Resumen

- Una **lista enlazada** guarda cada elemento en un nodo con un puntero al siguiente. Meter por delante es O(1), pero llegar al elemento `i` cuesta i saltos, y buscar es O(n).
- «Insertar y borrar en O(1)» solo vale si ya tienes el nodo o el enlace que apunta a él. En C, recorrer con un puntero al enlace (`struct nodo **`) elimina el caso especial de la cabeza.
- La **lista doble** permite quitar un nodo en O(1) con solo su referencia. El **nodo centinela** cierra la lista en un círculo y elimina todos los casos especiales: vacía, primero, último.
- Una **pila** (LIFO) es una `list` con `append` y `pop`. Una **cola** (FIFO) no debe usar `list.pop(0)`, que es O(n): usa un **búfer circular** o `collections.deque`.
- `deque` en CPython es una lista doble de bloques de 64 casillas: O(1) por los extremos, sin copias al crecer, pero `d[i]` en medio cuesta O(n).
- En un ordenador real la lista enlazada pierde casi siempre: más memoria (32 bytes por nodo en glibc para un `int`) y cada salto espera al anterior. Insertar en orden en un array fue veinte veces más rápido aun haciendo el doble de pasos. Gana cuando ya tienes el nodo y no hay que buscar.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Qué casos especiales tendría <code>quitar</code> en una lista doble sin centinela, con referencias a la cabeza y a la cola? ¿Por qué desaparecen con el centinela?</summary>

Sin centinela, la lista guarda `cabeza` y `cola`, y los extremos tienen `ant = None` o `sig = None`. Al quitar un nodo hay que mirar los dos lados:

- Si `nodo.ant` es `None`, el nodo es el primero: hay que mover `cabeza` a `nodo.sig`; si no, `nodo.ant.sig = nodo.sig`.
- Si `nodo.sig` es `None`, es el último: hay que mover `cola` a `nodo.ant`; si no, `nodo.sig.ant = nodo.ant`.
- Si es el único, se cumplen los dos y la lista queda con `cabeza = cola = None`.

Cuatro combinaciones, y en cada una es fácil olvidarse de actualizar una de las dos referencias: es el tipo de error que solo aparece al borrar el último elemento en producción. Con el centinela, `nodo.ant` y `nodo.sig` siempre son nodos de verdad (en el peor caso, el propio centinela), y la cabeza y la cola no son variables aparte sino `centinela.sig` y `centinela.ant`: las dos líneas de `quitar` las actualizan solas cuando el nodo es el primero o el último. El precio es un nodo sin datos por lista.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe <code>invertir(cabeza)</code>, que dé la vuelta a una lista simple sin crear nodos nuevos, y justifica que es correcta con un invariante.</summary>

Se recorre la lista una vez, dando la vuelta a cada enlace. Hacen falta tres referencias: lo que ya está invertido (`hecho`), el nodo actual y el siguiente, que hay que guardar antes de cambiar el enlace del actual:

```python
def invertir(cabeza):
    hecho = None
    while cabeza is not None:
        siguiente = cabeza.siguiente
        cabeza.siguiente = hecho          # el actual pasa a apuntar hacia atrás
        hecho, cabeza = cabeza, siguiente
    return hecho

print(a_lista(invertir(desde([1, 2, 3, 4]))))  # => [4, 3, 2, 1]
print(a_lista(invertir(desde([7]))), a_lista(invertir(None)))  # => [7] []
```

El invariante (capítulo 4) es: «al principio de cada vuelta, `hecho` es la lista de los nodos ya visitados en orden inverso, y `cabeza` es el resto de la lista original sin tocar». Al empezar es cierta (`hecho` vacía, `cabeza` la lista entera). Cada vuelta pasa un nodo del principio del resto al principio de `hecho`, así que se mantiene. Cuando `cabeza` es `None` no queda resto, y `hecho` es la lista entera invertida. Es O(n) en tiempo y O(1) en memoria extra. Sin la variable `siguiente`, al cambiar `cabeza.siguiente` perderías la única referencia al resto de la lista.
</details>

<details class="ej" markdown="1">
<summary>3. Un <em>worker</em> que procesa trabajos de una cola en memoria se va volviendo lento cuando se acumulan cientos de miles de trabajos, aunque cada trabajo es rápido. El código hace <code>trabajo = pendientes.pop(0)</code>. Explica el problema y arréglalo.</summary>

`pendientes` es una `list` y `pop(0)` desplaza todos los elementos restantes un hueco hacia el principio: O(n) por trabajo. Con 300 000 trabajos acumulados, cada `pop(0)` mueve cientos de miles de punteros, y vaciar la cola entera cuesta del orden de n²/2 movimientos. Cuanto más retraso acumula el *worker*, más lento va, y más retraso acumula: un círculo vicioso que aparece justo en los picos de carga.

El arreglo es cambiar de estructura, no de algoritmo:

```python
from collections import deque

pendientes = deque()
for i in range(5):
    pendientes.append(f"trabajo-{i}")          # O(1) por la derecha
primero = pendientes.popleft()                 # O(1) por la izquierda
print(primero, len(pendientes))  # => trabajo-0 4
```

Si la cola la comparten varios hilos, usa `queue.Queue` (que añade cerrojos y espera bloqueante sobre una `deque`); con `asyncio`, `asyncio.Queue`. Y si la cola puede crecer sin límite porque los productores van más rápido que el *worker*, el problema de fondo es otro: ponle un tamaño máximo (`maxsize`) para que los productores esperen, en lugar de llenar la memoria.
</details>
