# Proyecto: un B-tree en Python

En este proyecto vas a construir un B+-tree en memoria, en Python puro: nodos de capacidad fija, búsqueda bajando desde la raíz, inserción con divisiones que suben hasta la raíz, recorrido por rango siguiendo los enlaces entre hojas y una función que comprueba todas las invariantes del árbol. Es la estructura del capítulo 6, la misma que usan los índices B-tree de PostgreSQL, el índice clusterizado de InnoDB y los ficheros de SQLite, sin la concurrencia ni el disco. Repasa antes el capítulo 6 (raíz, nodos internos, hojas, divisiones y enlaces entre hermanas) y el 7 (por qué un recorrido por rango es tan barato).

Al terminar entenderás por qué un índice sobre diez millones de filas tiene solo tres o cuatro niveles, por qué una búsqueda cuesta lo mismo esté la clave donde esté, por qué `WHERE id BETWEEN … ORDER BY id` no necesita ordenar nada y por qué insertar claves crecientes, como un `id` de `IDENTITY` o un `uuidv7()`, deja las páginas a medio llenar si el árbol no se defiende.

!!! nota "Cómo hacer este proyecto"
    Hazlo **sin IA**. Las pistas de cada etapa están plegadas; ábrelas solo si te atascas. La solución completa está al final. Las pruebas solo reciben tu clase `BTree` y miran sus nodos por dentro, así que respeta los nombres de atributos que se piden en cada etapa.

## Qué vas a construir

```py
t = BTree(capacidad=4)         # como mucho 4 claves por nodo
for k in range(1, 11):
    t.insertar(k, f"fila {k}")  # True si la clave es nueva; si ya estaba, sustituye el valor

t.buscar(8)                     # 'fila 8'   (None, o el defecto que pases, si no está)
list(t.rango(4, 7))             # [(4, 'fila 4'), (5, 'fila 5'), (6, 'fila 6')]  desde <= k < hasta
t.altura, len(t)                # (2, 10)
t.raiz                          # Interno([3, 5, 7])
t.raiz.hijos                    # [Hoja([1, 2]), Hoja([3, 4]), Hoja([5, 6]), Hoja([7, 8, 9, 10])]
t.lecturas                      # nodos leídos desde que se creó el árbol, como páginas
t.verificar()                   # AssertionError con un mensaje claro si algo no cuadra
```

Un **B+-tree** guarda todos los pares clave-valor en las hojas; los nodos internos solo tienen **separadores** para guiar la búsqueda. Cada nodo tiene una capacidad máxima de claves, que en una base de datos real sale del tamaño de la página: en PostgreSQL, 8 KB divididos entre lo que ocupa cada entrada (capítulo 6). Aquí será un número pequeño, para que el árbol crezca deprisa y puedas ver las divisiones.

## Las pruebas

Las pruebas inspeccionan los nodos (`raiz`, `es_hoja`, `claves`, `valores`, `hijos`, `siguiente`) y cuentan las lecturas de nodos con `lecturas`, que hace el papel de las páginas leídas en `EXPLAIN (BUFFERS)`. Así no solo comprueban que el árbol devuelve lo correcto, sino que **no hace más trabajo del necesario**: una búsqueda tiene que leer exactamente un nodo por nivel.

```python
def comprobar(BTree):
    import random

    # Etapa 1: una sola hoja
    t = BTree(capacidad=4)
    assert len(t) == 0 and t.altura == 1 and t.raiz.es_hoja
    assert t.buscar(10) is None and t.buscar(10, "no") == "no"
    for k in (30, 10, 20):
        assert t.insertar(k, f"v{k}") is True
    assert t.raiz.claves == [10, 20, 30] and t.raiz.valores == ["v10", "v20", "v30"]
    assert t.buscar(20) == "v20" and len(t) == 3
    assert t.insertar(20, "otro") is False and t.buscar(20) == "otro" and len(t) == 3, "clave repetida: se sustituye"
    t.insertar(40, "v40")
    assert t.altura == 1 and len(t.raiz.claves) == 4, "una hoja llena cabe justa"
    t.verificar()

    # Etapa 2: dividir una hoja
    t.insertar(25, "v25")
    assert t.altura == 2 and not t.raiz.es_hoja
    izq, der = t.raiz.hijos
    assert izq.claves == [10, 20] and der.claves == [25, 30, 40], (izq.claves, der.claves)
    assert t.raiz.claves == [25], "el separador es la primera clave de la hoja derecha"
    assert izq.siguiente is der and der.siguiente is None
    assert [t.buscar(k) for k in (10, 20, 25, 30, 40)] == ["v10", "otro", "v25", "v30", "v40"]
    t.verificar()

    # Etapa 3: divisiones hasta la raíz
    for orden in ("creciente", "decreciente", "aleatorio"):
        claves = list(range(1000))
        if orden == "decreciente":
            claves.reverse()
        elif orden == "aleatorio":
            random.Random(42).shuffle(claves)
        t = BTree(capacidad=4)
        for k in claves:
            t.insertar(k, k * 10)
        t.verificar()
        assert len(t) == 1000 and 5 <= t.altura <= 10, (orden, t.altura)
        assert all(t.buscar(k) == k * 10 for k in range(1000)) and t.buscar(1000) is None
        antes = t.lecturas
        t.buscar(777)
        assert t.lecturas - antes == t.altura, "una búsqueda lee un nodo por nivel"
    grande = BTree(capacidad=100)
    for k in random.Random(7).sample(range(10**6), 20000):
        grande.insertar(k, None)
    grande.verificar()
    assert grande.altura == 3, grande.altura

    # Etapa 4: recorrido por rango con los enlaces entre hojas
    t = BTree(capacidad=4)
    for k in random.Random(1).sample(range(0, 2000, 2), 1000):
        t.insertar(k, str(k))
    assert [k for k, _ in t.rango(10, 20)] == [10, 12, 14, 16, 18]
    assert list(t.rango(11, 15)) == [(12, "12"), (14, "14")]
    assert [k for k, _ in t.rango(None, 5)] == [0, 2, 4]
    assert [k for k, _ in t.rango(1995, None)] == [1996, 1998]
    assert list(t.rango(3000, None)) == [] and list(t.rango(20, 10)) == []
    assert [k for k, _ in t.rango()] == list(range(0, 2000, 2))
    antes = t.lecturas
    assert len(list(t.rango(500, 540))) == 20
    assert t.lecturas - antes <= t.altura + 20 // 2 + 1, "el rango baja una vez y sigue por las hojas"
    pasos = iter(t.rango(0, None))
    next(pasos)
    antes = t.lecturas
    next(pasos)
    assert t.lecturas == antes, "rango es perezoso: no lee nada que no se le pida"

    # Etapa 5: verificar detecta árboles rotos
    def roto(romper):
        t = BTree(capacidad=4)
        for k in range(50):
            t.insertar(k, k)
        t.verificar()
        romper(t)
        try:
            t.verificar()
        except AssertionError:
            return True
        return False

    def primera_hoja(t):
        n = t.raiz
        while not n.es_hoja:
            n = n.hijos[0]
        return n

    def desordenar(t):
        h = primera_hoja(t)
        h.claves[0], h.claves[1] = h.claves[1], h.claves[0]

    def separador_malo(t):
        t.raiz.claves[0] = t.raiz.claves[0] + 1

    def cortar_cadena(t):
        primera_hoja(t).siguiente = None

    def hoja_casi_vacia(t):
        h = primera_hoja(t)
        del h.claves[1:], h.valores[1:]

    def demasiadas(t):
        h = primera_hoja(t)
        h.claves[:] = [-5, -4, -3, -2, -1, 0]
        h.valores[:] = [0] * 6

    for romper in (desordenar, separador_malo, cortar_cadena, hoja_casi_vacia, demasiadas):
        assert roto(romper), f"verificar no detecta: {romper.__name__}"
    return "todas las pruebas superadas"
```

## Etapa 1: nodos y búsqueda en una hoja

Crea una clase `Nodo` con `es_hoja`, `claves` (lista ordenada), `valores` (solo en las hojas, en paralelo con `claves`), `hijos` (solo en los internos) y `siguiente` (solo en las hojas: la hoja de la derecha, o `None`). Dale un `__repr__` como `Hoja([10, 20])` o `Interno([25])`, que te ahorrará horas de depuración.

`BTree(capacidad)` empieza con una raíz que es una hoja vacía y `altura == 1`. En esta etapa implementa:

- `insertar(clave, valor)` en la única hoja, manteniendo las claves ordenadas. Si la clave ya existe, sustituye su valor y devuelve `False`; si es nueva, devuelve `True`.
- `buscar(clave, defecto=None)`.
- `__len__`, que cuenta claves, no nodos.
- `lecturas`: un contador que sube cada vez que lees un nodo. Haz que todo acceso a un nodo pase por un método como `_leer(nodo)`, que es lo que en un motor real sería pedir la página al buffer pool (capítulo 3).

Una hoja puede llegar a tener exactamente `capacidad` claves sin dividirse.

<details class="ej" markdown="1">
<summary>Pista: ¿cómo encuentro la posición de una clave sin recorrer la lista?</summary>

Con búsqueda binaria: el módulo `bisect`. `bisect_left(claves, k)` da la primera posición cuyo valor es `>= k`; si en esa posición está `k`, la clave existe; si no, es donde hay que insertarla para mantener el orden. Es lo que hace PostgreSQL dentro de cada página (`_bt_binsrch` en `nbtsearch.c`): los punteros de línea de la página están ordenados por clave y se buscan por bisección, sin recorrerlos.
</details>

## Etapa 2: dividir una hoja

Cuando una hoja supera la capacidad, se **divide** en dos:

- La hoja original se queda con la primera mitad de las claves (para 5 claves, las 2 primeras) y la nueva, con el resto.
- La nueva hoja se enlaza en la cadena: `nueva.siguiente` pasa a ser la antigua `siguiente`, y la original apunta a la nueva.
- La primera clave de la hoja nueva se **copia** hacia arriba como separador. En un B+-tree, todas las claves siguen estando en las hojas.

Si la hoja dividida era la raíz, crea una raíz interna con ese separador y las dos hojas como hijos, y suma uno a la altura. Las pruebas comprueban que, con capacidad 4, insertar 30, 10, 20, 40 y 25 deja `Interno([25])` con `Hoja([10, 20])` y `Hoja([25, 30, 40])`.

Y la búsqueda ya tiene que bajar: en un nodo interno con claves `[s1, s2, …]`, el hijo `0` tiene las claves menores que `s1`, el hijo `i` las que están entre `s(i)` y `s(i+1)`, y el último, las mayores o iguales que el último separador.

<details class="ej" markdown="1">
<summary>Pista: ¿<code>bisect_left</code> o <code>bisect_right</code> para elegir el hijo?</summary>

`bisect_right`. Si la clave buscada es igual a un separador, tienes que ir a la **derecha** de ese separador, porque el separador es la primera clave de la hoja de la derecha. `bisect_right([25], 25)` da 1 (el segundo hijo); `bisect_left` daría 0, y buscarías el 25 en una hoja donde no está. Es el error más típico de este proyecto, y tu `verificar` de la etapa 5 lo detectará.
</details>

## Etapa 3: divisiones hasta la raíz

Al dividirse una hoja, su padre recibe un separador y un hijo más, y puede llenarse a su vez. Un nodo interno que supera la capacidad también se divide, pero de otra manera: la clave del medio **sube** al padre y **no se queda** en ninguno de los dos nodos, porque en los internos los separadores solo guían. Las divisiones pueden propagarse hasta la raíz, y solo entonces crece la altura: el árbol crece por arriba, y por eso todas las hojas están siempre a la misma profundidad.

Las pruebas insertan mil claves en orden creciente, decreciente y aleatorio, comprueban que todas se encuentran y que una búsqueda lee exactamente `altura` nodos, y con capacidad 100 meten 20.000 claves en un árbol de altura 3.

<details class="ej" markdown="1">
<summary>Pista: ¿cómo sabe el padre que su hijo se ha dividido?</summary>

Haz la inserción recursiva y que devuelva, además de si la clave era nueva, la división que se ha producido: `None` o una tupla `(separador, nodo_derecho)`. El padre inserta el separador en la posición del hijo por el que bajó y el nodo derecho justo después en `hijos`, y si ahora le sobran claves, devuelve su propia división. En la raíz, una división es una raíz nueva. PostgreSQL no puede recurrir así, porque varios procesos modifican el árbol a la vez: baja recordando el camino en una pila (`BTStack`) y sube con ella para insertar en los padres, usando los enlaces a la derecha si alguien ha dividido un padre mientras tanto (el algoritmo de Lehman y Yao, capítulo 6).
</details>

<details class="ej" markdown="1">
<summary>Pista: al dividir un nodo interno, ¿cuántos hijos van a cada lado?</summary>

Con las claves `c` y los hijos `h` (siempre uno más que claves), si la clave que sube es `c[m]`, el nodo izquierdo se queda `c[:m]` y `h[:m + 1]`, y el derecho, `c[m + 1:]` y `h[m + 1:]`. Cuenta: cada lado tiene un hijo más que claves, y no se pierde ni se repite ningún hijo. Si te sale un hijo de más o de menos, `verificar` lo dirá.
</details>

## Etapa 4: recorrido por rango

`rango(desde=None, hasta=None)` es un **generador** de pares `(clave, valor)` con `desde <= clave < hasta`, en orden; `None` significa sin límite por ese lado. Baja **una vez** hasta la hoja donde estaría `desde` (o hasta la primera hoja, si no hay límite) y desde ahí avanza por `siguiente`, sin volver a subir. Para en cuanto encuentra una clave `>= hasta`.

Las pruebas comprueban los resultados, que un rango de 20 claves lea como mucho la altura más las hojas necesarias, y que el generador sea **perezoso**: entre dos `next()` que caen en la misma hoja no debe leer ningún nodo.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué no basta con un recorrido en orden del árbol?</summary>

Funcionaría, pero tendría que subir y bajar por los nodos internos y no sería perezoso de forma natural. La cadena de hojas convierte el rango en lo que ves en `EXPLAIN`: un descenso (`Index Searches: 1`, capítulo 7) y luego una lectura secuencial de hojas. Es también lo que permite el *index scan* en orden inverso, porque PostgreSQL enlaza las hojas en los dos sentidos. Aquí basta con uno.
</details>

## Etapa 5: verificar las invariantes

`verificar()` recorre todo el árbol y lanza `AssertionError` con un mensaje que diga qué está mal y dónde. Las invariantes:

1. En cada nodo, las claves están estrictamente ordenadas y no pasan de `capacidad`.
2. Todo nodo que no sea la raíz tiene al menos `capacidad // 2` claves.
3. Un nodo interno tiene un hijo más que claves; una hoja, tantos valores como claves.
4. Las claves de cada hijo están dentro de los límites que marcan los separadores del padre: `>=` el de la izquierda y `<` el de la derecha.
5. Todas las hojas están a la misma profundidad, igual a `altura`.
6. La cadena de `siguiente` recorre todas las hojas, de izquierda a derecha, y la última apunta a `None`.
7. El número total de claves en las hojas coincide con `len(t)`.

Las pruebas rompen el árbol de cinco maneras (desordenan una hoja, cambian un separador, cortan la cadena, vacían una hoja y la llenan de más) y esperan que `verificar` lo detecte cada vez.

<details class="ej" markdown="1">
<summary>Pista: ¿cómo compruebo la invariante 4 sin comparar cada nodo con todo el árbol?</summary>

Con una recursión que lleve los límites: `visitar(nodo, inferior, superior, nivel)`. La raíz se visita con `(None, None)`; el hijo `i` de un nodo interno, con los separadores que lo rodean. Si pones los límites en una lista `[inferior, *claves, superior]`, los de cada hijo son dos elementos consecutivos de esa lista. Las hojas visitadas en ese orden son, además, la secuencia correcta para comprobar la cadena de la invariante 6. Es lo que hace la extensión `amcheck` de PostgreSQL con `bt_index_check()`, que puedes ejecutar sobre los índices de tu base de datos si sospechas de corrupción.
</details>

## Para ir más allá

- **Borrado con fusión.** Implementa `borrar(clave)`: si una hoja baja de `capacidad // 2`, pide claves prestadas a una hermana o fusiónate con ella, y propaga hacia arriba. ¿Qué haces con un separador que ya no existe en ninguna hoja? Puedes dejarlo: sigue guiando bien. PostgreSQL, de hecho, no fusiona páginas a medio llenar; solo elimina las que quedan **completamente vacías**, en VACUUM (capítulo 19), y por eso un índice puede quedarse hinchado tras borrar muchas filas.
- **Divisiones asimétricas.** Con claves crecientes, tu árbol deja todas las hojas medio vacías (lo verás en la solución). PostgreSQL detecta que divide la página más a la derecha y deja la izquierda llena al `fillfactor` del índice (90 % por defecto en las hojas) en lugar de a la mitad. Impleméntalo y mide la ocupación antes y después.
- **Páginas de verdad.** Serializa cada nodo con `struct` en un bloque de 4.096 bytes de un fichero, con los hijos y el `siguiente` como números de bloque, y calcula la capacidad a partir del tamaño de la página y de la clave. Añade una caché de bloques con un tamaño máximo y cuenta aciertos y fallos: es un buffer pool en miniatura (capítulo 3).
- **Claves duplicadas y deduplicación.** Para un índice no único, guarda en cada hoja una clave con una lista de valores, como la deduplicación de PostgreSQL 13 (capítulo 6), y compara la ocupación con claves muy repetidas.
- **Claves compuestas.** Usa tuplas como claves (`(cliente_id, fecha)`): funcionan sin cambiar nada, porque Python compara tuplas por orden. Implementa `rango_prefijo(cliente_id)` y piensa por qué el mismo árbol no sirve para buscar solo por `fecha`, salvo que hagas un *skip scan* (capítulo 7).

## Solución

<details class="ej" markdown="1">
<summary>Ver una solución completa (intenta antes hacerlo tú)</summary>

```python
from bisect import bisect_left, bisect_right


class Nodo:
    def __init__(self, es_hoja):
        self.es_hoja = es_hoja
        self.claves = []
        self.valores = []      # solo en las hojas
        self.hijos = []        # solo en los nodos internos
        self.siguiente = None  # solo en las hojas

    def __repr__(self):
        tipo = "Hoja" if self.es_hoja else "Interno"
        return f"{tipo}({self.claves})"


class BTree:
    def __init__(self, capacidad=4):
        if capacidad < 3:
            raise ValueError("la capacidad mínima es 3")
        self.capacidad = capacidad
        self.raiz = Nodo(es_hoja=True)
        self.altura = 1
        self.lecturas = 0
        self._n = 0

    def __len__(self):
        return self._n

    def _leer(self, nodo):
        self.lecturas += 1
        return nodo

    def _hoja_para(self, clave):
        nodo = self._leer(self.raiz)
        while not nodo.es_hoja:
            nodo = self._leer(nodo.hijos[bisect_right(nodo.claves, clave)])
        return nodo

    def buscar(self, clave, defecto=None):
        hoja = self._hoja_para(clave)
        i = bisect_left(hoja.claves, clave)
        if i < len(hoja.claves) and hoja.claves[i] == clave:
            return hoja.valores[i]
        return defecto

    def insertar(self, clave, valor):
        nueva, division = self._insertar(self.raiz, clave, valor)
        if division is not None:
            separador, derecho = division
            raiz = Nodo(es_hoja=False)
            raiz.claves = [separador]
            raiz.hijos = [self.raiz, derecho]
            self.raiz = raiz
            self.altura += 1
        if nueva:
            self._n += 1
        return nueva

    def _insertar(self, nodo, clave, valor):
        self._leer(nodo)
        if nodo.es_hoja:
            i = bisect_left(nodo.claves, clave)
            if i < len(nodo.claves) and nodo.claves[i] == clave:
                nodo.valores[i] = valor
                return False, None
            nodo.claves.insert(i, clave)
            nodo.valores.insert(i, valor)
            return True, (self._dividir_hoja(nodo) if len(nodo.claves) > self.capacidad else None)
        i = bisect_right(nodo.claves, clave)
        nueva, division = self._insertar(nodo.hijos[i], clave, valor)
        if division is not None:
            separador, derecho = division
            nodo.claves.insert(i, separador)
            nodo.hijos.insert(i + 1, derecho)
            if len(nodo.claves) > self.capacidad:
                return nueva, self._dividir_interno(nodo)
        return nueva, None

    def _dividir_hoja(self, hoja):
        mitad = len(hoja.claves) // 2
        derecha = Nodo(es_hoja=True)
        derecha.claves, hoja.claves = hoja.claves[mitad:], hoja.claves[:mitad]
        derecha.valores, hoja.valores = hoja.valores[mitad:], hoja.valores[:mitad]
        derecha.siguiente, hoja.siguiente = hoja.siguiente, derecha
        return derecha.claves[0], derecha          # el separador se copia

    def _dividir_interno(self, nodo):
        mitad = len(nodo.claves) // 2
        separador = nodo.claves[mitad]
        derecho = Nodo(es_hoja=False)
        derecho.claves, nodo.claves = nodo.claves[mitad + 1:], nodo.claves[:mitad]
        derecho.hijos, nodo.hijos = nodo.hijos[mitad + 1:], nodo.hijos[:mitad + 1]
        return separador, derecho                  # el separador sube

    def rango(self, desde=None, hasta=None):
        if desde is None:
            hoja = self._leer(self.raiz)
            while not hoja.es_hoja:
                hoja = self._leer(hoja.hijos[0])
            i = 0
        else:
            hoja = self._hoja_para(desde)
            i = bisect_left(hoja.claves, desde)
        while hoja is not None:
            while i < len(hoja.claves):
                clave = hoja.claves[i]
                if hasta is not None and clave >= hasta:
                    return
                yield clave, hoja.valores[i]
                i += 1
            hoja = hoja.siguiente
            if hoja is not None:
                self._leer(hoja)
            i = 0

    def verificar(self):
        minimo = self.capacidad // 2
        hojas = []

        def visitar(nodo, inferior, superior, nivel):
            c = nodo.claves
            assert all(a < b for a, b in zip(c, c[1:])), f"claves desordenadas en {nodo}"
            assert len(c) <= self.capacidad, f"nodo demasiado lleno: {nodo}"
            assert all((inferior is None or k >= inferior) and (superior is None or k < superior) for k in c), \
                f"{nodo} se sale de [{inferior}, {superior})"
            if nodo is not self.raiz:
                assert len(c) >= minimo, f"nodo demasiado vacío: {nodo}"
            if nodo.es_hoja:
                assert len(nodo.valores) == len(c), f"claves y valores descuadrados en {nodo}"
                assert nivel == self.altura, f"hoja a profundidad {nivel}, altura {self.altura}"
                hojas.append(nodo)
                return
            assert len(nodo.hijos) == len(c) + 1, f"{nodo} tiene {len(nodo.hijos)} hijos"
            assert self.raiz is not nodo or len(c) >= 1, "raíz interna sin claves"
            limites = [inferior, *c, superior]
            for hijo, inf, sup in zip(nodo.hijos, limites, limites[1:]):
                visitar(hijo, inf, sup, nivel + 1)

        visitar(self.raiz, None, None, 1)
        for a, b in zip(hojas, hojas[1:]):
            assert a.siguiente is b, f"la cadena de hojas se rompe después de {a}"
        assert hojas[-1].siguiente is None, "la última hoja apunta a algo"
        assert sum(len(h.claves) for h in hojas) == self._n, "el número de claves no cuadra"


t = BTree(capacidad=4)
for k in range(1, 11):
    t.insertar(k, f"fila {k}")
print(t.raiz, t.raiz.hijos)  # => Interno([3, 5, 7]) [Hoja([1, 2]), Hoja([3, 4]), Hoja([5, 6]), Hoja([7, 8, 9, 10])]
print(t.buscar(8), list(t.rango(4, 7)))  # => fila 8 [(4, 'fila 4'), (5, 'fila 5'), (6, 'fila 6')]


def ocupacion(t):
    nodo = t.raiz
    while not nodo.es_hoja:
        nodo = nodo.hijos[0]
    llenas = []
    while nodo is not None:
        llenas.append(len(nodo.claves) / t.capacidad)
        nodo = nodo.siguiente
    return round(sum(llenas) / len(llenas), 2)


import random

ascendente, desordenado = BTree(capacidad=4), BTree(capacidad=4)
claves = list(range(1000))
for k in claves:
    ascendente.insertar(k, None)
random.Random(42).shuffle(claves)
for k in claves:
    desordenado.insertar(k, None)
print(ascendente.altura, ocupacion(ascendente), desordenado.altura, ocupacion(desordenado))  # => 7 0.5 6 0.72

print(comprobar(BTree))  # => todas las pruebas superadas
```

Detalles que merece la pena mirar:

- **La altura crece despacio.** Con capacidad 100 y 20.000 claves, tres niveles. Con las entradas de un índice real (unas 300 o 400 por página de 8 KB para claves enteras), tres niveles dan para decenas de millones de filas y cuatro para miles de millones. Cada búsqueda lee `altura` nodos, y como la raíz y los nodos internos se usan en todas, casi siempre están en el buffer pool: en la práctica, una búsqueda por clave cuesta una o dos lecturas de disco.
- **Copiar frente a subir.** Al dividir una hoja, el separador se **copia** (la clave sigue en la hoja derecha); al dividir un nodo interno, **sube** y desaparece de los dos lados. Si confundes las dos operaciones, o tienes claves repetidas en nodos internos que no guían a ningún sitio, o pierdes una clave. PostgreSQL añade a cada página un *high key*, el límite superior de lo que puede contener, que es la versión en disco de los límites que comprueba tu `verificar`.
- **Las claves crecientes dejan el árbol medio vacío.** Insertar 0, 1, 2… divide siempre la última hoja por la mitad, y la mitad izquierda ya no recibirá ninguna clave más: ocupación del 50 % y un nivel más que con claves desordenadas (`7 0.5 6 0.72` en la salida). Es el patrón de un `id` de `IDENTITY`, de un `created_at` o de `uuidv7()`. PostgreSQL lo evita con la división asimétrica de la página más a la derecha (`nbtsplitloc.c`). Con claves aleatorias, como `uuidv4()`, la ocupación ronda el 70 %, pero cada inserción cae en una hoja distinta: más páginas sucias, más WAL y peor uso de la caché que con claves crecientes.
- **El rango no vuelve a subir.** Tras el primer descenso, `rango` solo sigue `siguiente`. Por eso un `LIMIT` sobre un *index scan* puede parar en cuanto tiene sus filas (capítulo 7), y por eso un generador es la forma natural de escribirlo: el consumidor decide cuándo dejar de pedir.
- **`verificar` es tu red.** Sin ella, un error en la división puede pasar las pruebas de búsqueda con unas claves y fallar con otras. Lo mismo vale para PostgreSQL: un índice corrupto no avisa, solo devuelve filas de menos. `amcheck` existe por eso, y conviene pasarlo tras incidentes de disco o actualizaciones de la biblioteca de *collation* del sistema, que pueden cambiar el orden de las cadenas por debajo de un índice ya construido.
- **Lo que falta para un índice de verdad.** Concurrencia (bloqueos ligeros por página y los enlaces a la derecha de Lehman y Yao), WAL para cada división (capítulo 4), visibilidad (el índice apunta a versiones de filas que pueden estar muertas, capítulo 16) y borrado perezoso con VACUUM. La estructura, sin embargo, es esta.
</details>
