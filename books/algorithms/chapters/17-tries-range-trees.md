# Tries y árboles para rangos

Los árboles de búsqueda del capítulo 14 responden preguntas sobre **claves**: ¿está esta?, ¿cuál es la siguiente? Pero muchas preguntas del trabajo diario tienen otra forma. «¿Qué palabras empiezan por `cola`?» es una pregunta sobre **prefijos**, la de un autocompletado o la de un router que decide adónde va `/api/v2/pedidos/17`. «¿Cuánto se facturó entre el día 10 y el 25?» o «¿cuál fue la latencia máxima entre las 14:00 y las 14:05?» son preguntas sobre **rangos de posiciones**, la de cualquier panel de métricas. «¿Qué reservas se solapan con esta?» es una pregunta sobre **intervalos**. Para cada una hay un árbol especializado que la responde en tiempo logarítmico, o mejor.

En este capítulo construyes un **trie** y su versión comprimida, el **árbol radix**, y ves cómo resuelven la búsqueda del prefijo más largo de las tablas de rutas. Después pasas a los rangos: sumas de prefijos, **árboles de segmentos** y **árboles de Fenwick**, que con un truco de bits caben en un array del mismo tamaño que los datos. Y terminas con los **árboles de intervalos**. El proyecto del capítulo 18 usará el trie de aquí.

## El trie: buscar por prefijos

Un **trie** (de *re**trie**val*; se pronuncia como *try* o como *tree*, según a quién preguntes) guarda un conjunto de cadenas repartiendo sus caracteres por un árbol: cada arista es un carácter, cada nodo representa el prefijo que se lee desde la raíz hasta él, y los nodos donde termina una palabra llevan una marca.

![Un trie con las palabras col, cola, colas, como y con. Desde la raíz sale una arista c hacia un nodo, y de ahí una arista o. Del nodo co salen tres aristas: l, m y n. La arista l lleva al nodo col, marcado como fin de palabra; de él sale una arista a al nodo cola, también marcado, y de este una arista s al nodo colas, marcado. La arista m lleva a un nodo del que sale una arista o hacia el nodo como, marcado. La arista n lleva al nodo con, marcado. Los nodos donde termina una palabra están destacados en azul.](figures/17-trie-words.svg "Un trie: cada arista es un carácter y los nodos azules terminan una palabra")

Las palabras que comparten prefijo comparten camino: `col`, `cola` y `colas` son el mismo camino con tres marcas. En Python, lo natural es que cada nodo guarde sus hijos en un diccionario de carácter a nodo:

```python
class NodoTrie:
    __slots__ = ("hijos", "fin")

    def __init__(self):
        self.hijos, self.fin = {}, False

class Trie:
    def __init__(self):
        self.raiz, self.nodos, self.pasos = NodoTrie(), 1, 0

    def insertar(self, palabra):
        n = self.raiz
        for c in palabra:
            if c not in n.hijos:
                n.hijos[c] = NodoTrie()
                self.nodos += 1
            n = n.hijos[c]
        n.fin = True

    def _bajar(self, prefijo):
        n = self.raiz
        for c in prefijo:
            self.pasos += 1
            n = n.hijos.get(c)
            if n is None:
                return None
        return n

    def contiene(self, palabra):
        n = self._bajar(palabra)
        return n is not None and n.fin

    def con_prefijo(self, prefijo):
        n = self._bajar(prefijo)
        salida, pila = [], [(n, prefijo)] if n else []
        while pila:                                     # preorden con pila (capítulo 13)
            nodo, texto = pila.pop()
            if nodo.fin:
                salida.append(texto)
            for c in sorted(nodo.hijos, reverse=True):  # al revés: sale primero la menor
                pila.append((nodo.hijos[c], texto + c))
        return salida

t = Trie()
for p in ["col", "cola", "colas", "como", "con", "sal"]:
    t.insertar(p)
print(t.contiene("cola"), t.contiene("co"), t.nodos)  # => True False 12
print(t.con_prefijo("co"))  # => ['col', 'cola', 'colas', 'como', 'con']
```

Recorrer los hijos en orden alfabético da las palabras ordenadas: un trie es otra forma de tener un conjunto ordenado de cadenas, con un recorrido en preorden en vez de en orden.

Lo interesante es el coste. Buscar una palabra de longitud *L* cuesta *L* pasos, uno por carácter, **independientemente de cuántas palabras haya**. En un árbol de búsqueda o con `bisect` (capítulo 9), buscar entre *n* cadenas cuesta unas log n comparaciones, y cada comparación de cadenas puede mirar hasta *L* caracteres: O(L log n). Y buscar por prefijo con `bisect` exige dos búsquedas (la primera cadena ≥ prefijo y la primera que ya no lo tiene), mientras que el trie llega al nodo del prefijo y todo lo que cuelga de él es la respuesta.

```python
import random

def palabra_azar(rnd):
    silabas = ["ca", "co", "la", "lo", "ma", "me", "pa", "pe", "ra", "re", "sa", "to"]
    return "".join(rnd.choice(silabas) for _ in range(rnd.randint(2, 4)))

rnd = random.Random(17)
vocabulario = sorted({palabra_azar(rnd) for _ in range(20_000)})
grande = Trie()
for p in vocabulario:
    grande.insertar(p)
grande.pasos = 0
print(len(vocabulario), grande.contiene("comapato"), grande.pasos)  # => 7455 True 8
```

Ocho pasos para una palabra de ocho letras entre más de siete mil. Con cien veces más palabras, seguirían siendo ocho.

## Lo que cuesta un trie y cómo se comprime

El precio está en la memoria. Cada nodo es un objeto y un diccionario, y un trie tiene del orden de un nodo por carácter distinto de cada prefijo:

```python
total_letras = sum(len(p) for p in vocabulario)
print(grande.nodos, total_letras, round(grande.nodos / len(vocabulario), 2))  # => 13583 55694 1.82
```

Unos 13 600 nodos para 7 455 palabras: comparte bastante (hay 55 700 letras en total), pero cada nodo en CPython es un objeto con un `dict` dentro, del orden de cientos de bytes. Unos MB para lo que en una lista ocupa unos cientos de KB. Hay tres formas clásicas de reducirlo:

- **Hijos en un array** de tamaño fijo (26 letras, 256 bytes): acceso directo por índice, pero casi todas las casillas vacías. Es lo que se hace en C cuando el alfabeto es pequeño.
- **Árbol ternario de búsqueda**: cada nodo tiene un carácter y tres hijos (menor, igual, mayor). Es un árbol binario de búsqueda de caracteres en cada nivel.
- **Comprimir las cadenas de nodos con un solo hijo**: el **árbol radix** (o *Patricia trie*). Si un nodo no es fin de palabra y tiene un único hijo, se fusiona con él, y la arista pasa a llevar una cadena en vez de un carácter.

```python
class NodoRadix:
    __slots__ = ("hijos", "fin")

    def __init__(self, fin=False):
        self.hijos, self.fin = {}, fin             # hijos: primer carácter -> (etiqueta, nodo)

def comprimir(n):
    """Árbol radix equivalente al subárbol del trie n."""
    r = NodoRadix(n.fin)
    for c, hijo in n.hijos.items():
        etiqueta = c
        while not hijo.fin and len(hijo.hijos) == 1:   # cadena de un solo hijo: se absorbe
            (c2, hijo), = hijo.hijos.items()
            etiqueta += c2
        r.hijos[etiqueta[0]] = (etiqueta, comprimir(hijo))
    return r

def contar(r):
    return 1 + sum(contar(hijo) for _, hijo in r.hijos.values())

print(contar(comprimir(t.raiz)), contar(comprimir(grande.raiz)))  # => 8 8936
```

El trie pequeño pasa de 12 nodos a 8 (`sal` queda como una sola arista, y `co` y `mo` también); el grande, de 13 583 a 8 936. En un radix, cada nodo interno sin marca tiene al menos dos hijos, así que nunca hay más de 2*n* nodos para *n* palabras, sea cual sea su longitud.

Los árboles radix están en sitios que usas a diario. La tabla de rutas IPv4 de Linux es un árbol de prefijos comprimido (un *LC-trie*, en `net/ipv4/fib_trie.c`, capítulo 7 de *Redes*). Muchos routers HTTP, como el de Fastify en Node o `httprouter` en Go, guardan las rutas en un radix y deciden en O(L) qué manejador toca a una URL. El de Starlette, y por tanto el de FastAPI, no: recorre las rutas **en orden** y prueba la expresión regular de cada una hasta que encaja, en O(número de rutas). Con decenas de rutas da igual; con miles, y en cada petición, se nota, y además explica por qué en FastAPI el orden de declaración importa (`/usuarios/yo` tiene que ir antes que `/usuarios/{id}`).

## El prefijo más largo

Un router que recibe un paquete para `10.1.2.3` busca, entre todas sus rutas, la **más específica** que lo contiene (capítulo 7 de *Redes*): si tiene `10.0.0.0/8` y `10.1.0.0/16`, gana la segunda. Recorrer todas las rutas es O(número de rutas); con un trie **binario** sobre los bits de la dirección es O(32), una vez por bit como mucho. Cada ruta `/k` se inserta como un camino de *k* bits con su destino al final, y para buscar se baja por los bits de la dirección recordando el último destino visto: el más largo que encaja.

```python
import ipaddress

class TrieRutas:
    def __init__(self):
        self.raiz = {}

    def anadir(self, red, destino):
        red = ipaddress.ip_network(red)
        bits = format(int(red.network_address), "032b")[:red.prefixlen]
        n = self.raiz
        for b in bits:
            n = n.setdefault(b, {})
        n["destino"] = destino

    def buscar(self, ip):
        bits = format(int(ipaddress.ip_address(ip)), "032b")
        n, mejor = self.raiz, self.raiz.get("destino")
        for b in bits:
            n = n.get(b)
            if n is None:
                break
            mejor = n.get("destino", mejor)     # cada destino visto es un prefijo más largo
        return mejor

rutas = TrieRutas()
rutas.anadir("0.0.0.0/0", "puerta de enlace")
rutas.anadir("10.0.0.0/8", "vpn")
rutas.anadir("10.1.0.0/16", "oficina")
rutas.anadir("10.1.2.0/24", "laboratorio")
print(rutas.buscar("10.1.2.3"), rutas.buscar("10.1.9.9"), rutas.buscar("10.7.0.1"), rutas.buscar("8.8.8.8"))
```

```text
laboratorio oficina vpn puerta de enlace
```

El trie binario sin comprimir es el más sencillo, y también el más lento: hasta 32 saltos por paquete. El LC-trie de Linux comprime las cadenas de un solo hijo y, además, sustituye los subárboles casi completos por un nodo con 2ᵏ hijos que consume *k* bits de golpe (*level compression*), así que en la práctica baja muy pocos niveles. Los routers de núcleo de internet no usan árboles en software, sino memorias TCAM que comparan la dirección con todas las rutas a la vez en hardware.

## Rangos: el problema de las sumas

Cambia de pregunta. Tienes un array con las ventas de cada día del año y quieres responder muchas consultas del tipo «suma de los días *i* a *j*». Sumar cada vez cuesta O(j − i), hasta O(n) por consulta. La primera idea buena son las **sumas de prefijos**: precalculas `P[k]` = suma de los *k* primeros elementos, y entonces la suma de `i` a `j` es `P[j + 1] − P[i]`, en O(1).

```python
from itertools import accumulate

ventas = [5, 3, 7, 2, 8, 6, 1, 4]
P = [0, *accumulate(ventas)]
print(P)  # => [0, 5, 8, 15, 17, 25, 31, 32, 36]
print(P[6] - P[2], sum(ventas[2:6]))  # => 23 23
```

El problema llega cuando los datos **cambian**. Si el día 3 se corrige una venta, hay que recalcular todos los prefijos desde el 3: O(n) por actualización. Las dos opciones extremas son malas: sin precalcular, actualizar es O(1) y consultar O(n); con prefijos, al revés. Lo que hace falta es algo intermedio, O(log n) para las dos operaciones. Esa es la utilidad de los dos árboles que siguen, y vale para cualquier operación que se pueda combinar por trozos: suma, mínimo, máximo, máximo común divisor.

## El árbol de segmentos

Un **árbol de segmentos** es un árbol binario completo cuyas hojas son los elementos del array y en el que cada nodo interno guarda el resultado de la operación (aquí, la suma) sobre el tramo que cubren sus hojas. La raíz cubre todo el array; sus hijos, cada mitad; y así hasta los elementos sueltos.

![Árbol de segmentos sobre el array de ocho ventas 5, 3, 7, 2, 8, 6, 1, 4. Las hojas, de izquierda a derecha, tienen esos valores. Encima, cada nodo guarda la suma de sus dos hijos: 8, 9, 14 y 5 en el nivel de encima de las hojas; 17 y 19 en el siguiente; y 36 en la raíz. Junto a cada hoja, su posición, del 0 al 7; cada nodo interno cubre las posiciones de las hojas que cuelgan de él (la raíz, de la 0 a la 7; el nodo de valor 9, la 2 y la 3). Para la consulta de las posiciones 2 a 5 están destacados en azul los dos nodos que la cubren justos: el de 9 (posiciones 2–3) y el de 14 (posiciones 4–5), que suman 23.](figures/17-segment-tree.svg "Un árbol de segmentos: cada nodo guarda la suma de su tramo")

Como es un árbol completo, se guarda en un array con la aritmética del capítulo 13. La versión iterativa más compacta usa un array de 2*n* posiciones: las hojas en `n … 2n − 1`, y cada nodo interno *i* (de 1 a *n* − 1) con sus hijos en 2*i* y 2*i* + 1, numerando desde 1. Para *n* que no sea potencia de dos, la estructura ya no es exactamente el dibujo de arriba, pero las operaciones siguen siendo correctas.

```python
class Segmentos:
    def __init__(self, datos):
        self.n = len(datos)
        self.t = [0] * self.n + list(datos)
        for i in range(self.n - 1, 0, -1):
            self.t[i] = self.t[2 * i] + self.t[2 * i + 1]
        self.visitados = 0

    def cambiar(self, i, valor):
        i += self.n
        self.t[i] = valor
        while i > 1:                                  # sube recalculando los padres
            i //= 2
            self.t[i] = self.t[2 * i] + self.t[2 * i + 1]

    def suma(self, i, j):
        """Suma de las posiciones i..j-1 (semiabierto, como range)."""
        total, i, j = 0, i + self.n, j + self.n
        while i < j:
            if i % 2 == 1:                            # i es hijo derecho: su padre se sale
                total += self.t[i]
                i += 1
                self.visitados += 1
            if j % 2 == 1:                            # j - 1 es hijo izquierdo: ídem
                j -= 1
                total += self.t[j]
                self.visitados += 1
            i //= 2
            j //= 2
        return total

seg = Segmentos(ventas)
print(seg.t[1], seg.suma(2, 6))  # => 36 23
seg.cambiar(3, 10)
print(seg.suma(2, 6), seg.suma(0, 8))  # => 31 44
```

`cambiar` sube de la hoja a la raíz recalculando cada padre: log n pasos. `suma` trabaja de abajo arriba con dos índices: en cada nivel, si el extremo izquierdo es un hijo derecho, su nodo entra en el resultado entero (su padre cubriría también cosas a su izquierda que no se piden) y el índice pasa al siguiente; con el extremo derecho, lo simétrico. Como mucho se suman dos nodos por nivel, así que una consulta cuesta O(log n) independientemente de lo ancho que sea el rango:

```python
azar = random.Random(3)
millon = [azar.randrange(1000) for _ in range(1_000_000)]
grande_seg = Segmentos(millon)
grande_seg.visitados = 0
print(grande_seg.suma(12_345, 987_654) == sum(millon[12_345:987_654]), grande_seg.visitados)  # => True 17
```

Diecisiete nodos para sumar casi un millón de números. El precio es la memoria (2*n* posiciones) y que todo se paga en la construcción, que es O(n).

Basta con cambiar `+` por `min` (y el 0 del total por infinito) para tener el mínimo de cualquier rango, que es lo que necesita, por ejemplo, un panel que pinta la latencia mínima y máxima por intervalos. La condición es que la operación sea **asociativa**: el resultado de un tramo se puede calcular combinando los de sus dos mitades.

## El árbol de Fenwick

El **árbol de Fenwick** (o *binary indexed tree*, Fenwick, 1994) resuelve el mismo problema para sumas con un array de *n* + 1 posiciones y unas pocas líneas, apoyándose en un truco de bits. Cada posición *i* (numerando desde 1) guarda la suma de un tramo que **termina en i** y cuya longitud es el bit más bajo a 1 de *i*. En complemento a dos (capítulo 2 de *Cómo funciona un ordenador*), ese bit se obtiene con `i & -i`:

```python
for i in (1, 2, 3, 4, 6, 8, 12):
    print(i, format(i, "04b"), i & -i)
```

```text
1 0001 1
2 0010 2
3 0011 1
4 0100 4
6 0110 2
8 1000 8
12 1100 4
```

Así, la posición 8 guarda la suma de los 8 primeros; la 12, la de las posiciones 9 a 12; la 6, la de 5 y 6; y cada impar, solo la suya.

![Árbol de Fenwick para 16 posiciones, dibujado como barras horizontales: para cada posición i del 1 al 16, una barra que cubre el tramo cuya suma guarda, de longitud igual al bit más bajo de i. Las posiciones impares cubren solo a sí mismas; la 2 cubre 1–2; la 4, 1–4; la 6, 5–6; la 8, 1–8; la 10, 9–10; la 12, 9–12; la 14, 13–14; y la 16, 1–16. Destacadas en azul, las tres barras que suman el prefijo hasta la 13: la 13 (13), la 12 (9–12) y la 8 (1–8), que juntas cubren de la 1 a la 13 sin solaparse.](figures/17-fenwick-ranges.svg "Cada posición i guarda un tramo de longitud i & -i que termina en i")

Para sumar el prefijo hasta *i*, se suma el tramo de *i* y se salta al principio de ese tramo, quitando el bit más bajo (`i -= i & -i`): 13 → 12 → 8 → 0. Cada salto quita un bit a 1, así que hay como mucho log n saltos. Para sumar algo a la posición *i*, hay que actualizar todos los tramos que la contienen, que se encuentran sumando el bit más bajo (`i += i & -i`): 5 → 6 → 8 → 16.

```python
class Fenwick:
    def __init__(self, n):
        self.t = [0] * (n + 1)                   # la posición 0 no se usa

    def sumar(self, i, delta):                   # i desde 1
        while i < len(self.t):
            self.t[i] += delta
            i += i & -i

    def prefijo(self, i):                        # suma de las posiciones 1..i
        total = 0
        while i > 0:
            total += self.t[i]
            i -= i & -i
        return total

    def rango(self, i, j):                       # suma de i..j, ambos incluidos
        return self.prefijo(j) - self.prefijo(i - 1)

fw = Fenwick(len(ventas))
for pos, v in enumerate(ventas, start=1):
    fw.sumar(pos, v)
print(fw.rango(3, 6), fw.prefijo(8))  # => 23 36
fw.sumar(4, 8)                               # el día 4 (posición 3 desde 0) pasa de 2 a 10
print(fw.rango(3, 6))  # => 31
```

Comparado con el árbol de segmentos, el de Fenwick ocupa la mitad, tiene menos código y suele ser más rápido. A cambio, es menos general: funciona con operaciones que tengan inversa (la suma se deshace restando, y por eso un rango es la diferencia de dos prefijos), así que no sirve para el mínimo de un rango cualquiera. Un uso típico, además de las sumas: contar **inversiones** (capítulo 10) en O(n log n), recorriendo el array y preguntando cuántos de los ya vistos son mayores que el actual (es uno de los ejercicios).

## Árboles de intervalos

Última pregunta: tienes un conjunto de intervalos (reservas de salas, turnos, franjas de mantenimiento, vigencias de precios) y quieres saber **cuáles se solapan** con uno dado. Dos intervalos [a, b) y [c, d) se solapan si a < d y c < b. Comprobarlos todos es O(n) por consulta.

Un **árbol de intervalos** es un árbol binario de búsqueda ordenado por el **inicio** de cada intervalo, en el que cada nodo guarda además el **mayor final** de todo su subárbol. Es un ejemplo de **árbol aumentado**: un dato extra por nodo que se mantiene al insertar (y al rotar, si el árbol es equilibrado) y que permite podar la búsqueda. Si el mayor final de un subárbol es ≤ que el inicio de la consulta, nada de ahí dentro puede solaparse, y no se entra.

```python
class NodoIntervalo:
    __slots__ = ("ini", "fin", "max_fin", "izq", "der")

    def __init__(self, ini, fin):
        self.ini, self.fin, self.max_fin, self.izq, self.der = ini, fin, fin, None, None

def insertar_intervalo(n, ini, fin):
    if n is None:
        return NodoIntervalo(ini, fin)
    if ini < n.ini:
        n.izq = insertar_intervalo(n.izq, ini, fin)
    else:
        n.der = insertar_intervalo(n.der, ini, fin)
    n.max_fin = max(n.max_fin, fin)               # el dato aumentado
    return n

def solapes(n, a, b, salida, visitas):
    if n is None or n.max_fin <= a:               # nada aquí acaba después de a: poda
        return salida
    visitas[0] += 1
    solapes(n.izq, a, b, salida, visitas)
    if n.ini < b and a < n.fin:
        salida.append((n.ini, n.fin))
    if n.ini < b:                                 # a la derecha todo empieza en >= n.ini
        solapes(n.der, a, b, salida, visitas)
    return salida

reservas = None
for ini, fin in [(900, 1000), (930, 1100), (1200, 1300), (800, 845), (1400, 1530), (1030, 1045)]:
    reservas = insertar_intervalo(reservas, ini, fin)
print(sorted(solapes(reservas, 1000, 1200, [], [0])))  # => [(930, 1100), (1030, 1045)]
```

(Los tiempos van en formato `HHMM` como números, para que se lean bien; con `datetime` funciona igual porque solo se usan comparaciones.) La consulta de 10:00 a 12:00 encuentra la reserva de 9:30 a 11:00 y la de 10:30 a 10:45, pero no la de 9:00 a 10:00 (acaba justo cuando empieza la consulta) ni la de 12:00 a 13:00 (empieza justo cuando acaba).

Con muchas reservas, la poda se nota. Para diez mil reservas cortas repartidas a lo largo de un año, una consulta de una hora visita unos pocos nodos en lugar de los diez mil:

```python
azar = random.Random(8)
agenda = None
for _ in range(10_000):
    ini = azar.randrange(525_600)                         # minutos de un año
    agenda = insertar_intervalo(agenda, ini, ini + azar.randrange(15, 120))
visitas = [0]
encontrados = solapes(agenda, 300_000, 300_060, [], visitas)
print(len(encontrados), visitas[0] < 100)  # => 3 True
```

El coste es O(log n + k) si el árbol está equilibrado, donde *k* es el número de solapes; aquí el árbol no se reequilibra y depende, como en el capítulo 14, de que los inicios lleguen desordenados. Para producción, el mismo dato aumentado se mantiene en un rojo-negro (es lo que hace el núcleo de Linux con su *interval tree*, construido sobre su rojo-negro, en `include/linux/interval_tree_generic.h`). En una base de datos, no hace falta programarlo: PostgreSQL tiene tipos de rango (`tstzrange`) con el operador de solape `&&`, indexables con GiST (capítulo 8 de *Bases de datos relacionales por dentro*), y una restricción `EXCLUDE USING gist (sala WITH =, franja WITH &&)` impide en la propia base de datos que se inserten dos reservas solapadas de la misma sala, algo que con comprobaciones en la aplicación se escapa en cuanto hay dos peticiones a la vez.

## Resumen

- Un **trie** guarda cadenas carácter a carácter: buscar una palabra o un prefijo de longitud *L* cuesta O(L), sin depender de cuántas haya, y el preorden en orden alfabético da las palabras ordenadas. Su coste es la memoria: del orden de un nodo por carácter de cada prefijo distinto.
- El **árbol radix** comprime las cadenas de nodos de un solo hijo en aristas con cadenas: como mucho 2*n* nodos para *n* palabras. Lo usan la tabla de rutas de Linux (LC-trie) y muchos routers HTTP; el de Starlette, en cambio, prueba las rutas en orden.
- Un trie **binario** sobre los bits de la dirección resuelve el **prefijo más largo** en como mucho 32 pasos, recordando el último destino visto al bajar.
- Las **sumas de prefijos** responden rangos en O(1) pero actualizar cuesta O(n). Los **árboles de segmentos** (2*n* posiciones, cualquier operación asociativa: suma, mínimo, máximo) y los **de Fenwick** (*n* + 1 posiciones, `i & -i`, operaciones con inversa) hacen las dos cosas en O(log n).
- Un **árbol de intervalos** es un ABB por inicio aumentado con el mayor final de cada subárbol, que permite podar: los solapes con una consulta salen en O(log n + k) si está equilibrado. En PostgreSQL, rangos con GiST y `EXCLUDE`.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Explica por qué en un árbol de Fenwick la secuencia de saltos de <code>prefijo(i)</code> cubre exactamente las posiciones 1 a i, sin huecos ni solapes. Hazlo con i = 13.</summary>

13 en binario es `1101`. `prefijo(13)` suma:

- `t[13]`: su bit más bajo es 1, así que guarda el tramo de longitud 1 que acaba en 13: la posición 13. Quitando ese bit, salta a 12 (`1100`).
- `t[12]`: bit más bajo 4; guarda las posiciones 9 a 12. Quitando ese bit, salta a 8 (`1000`).
- `t[8]`: bit más bajo 8; guarda las posiciones 1 a 8. Quitando ese bit, llega a 0 y termina.

Los tramos son [13, 13], [9, 12] y [1, 8]: cada uno empieza justo después de donde acaba el siguiente, porque el tramo de *i* empieza en *i* − (*i* & −*i*) + 1 y el salto va precisamente a *i* − (*i* & −*i*). Se van quitando los bits a 1 de menor a mayor, y la suma de las longitudes es la suma de esos bits, que es 13. Por eso son como mucho log n saltos: uno por cada bit a 1 de *i*.

```python
saltos, i = [], 13
while i > 0:
    saltos.append((i - (i & -i) + 1, i))
    i -= i & -i
print(saltos)  # => [(13, 13), (9, 12), (1, 8)]
```
</details>

<details class="ej" markdown="1">
<summary>2. Usa un árbol de Fenwick para contar las inversiones de una lista de números distintos (pares i &lt; j con a[i] &gt; a[j]) en O(n log n). Compruébalo contra la versión cuadrática.</summary>

Se recorre la lista de izquierda a derecha y se lleva en el Fenwick qué valores se han visto ya (un 1 en su posición). Al llegar a `x`, los vistos que son mayores que `x` forman inversión con él: son los vistos en total menos los vistos ≤ `x`, que es un `prefijo`. Para que los valores sirvan de posiciones (de 1 a *n*), primero se sustituyen por su **rango** dentro de la lista ordenada (compresión de coordenadas).

```python
def inversiones(a):
    rango_de = {v: r for r, v in enumerate(sorted(a), start=1)}
    fw, total = Fenwick(len(a)), 0
    for vistos, x in enumerate(a):
        r = rango_de[x]
        total += vistos - fw.prefijo(r)          # vistos mayores que x
        fw.sumar(r, 1)
    return total

def inversiones_lento(a):
    return sum(1 for i in range(len(a)) for j in range(i + 1, len(a)) if a[i] > a[j])

muestra = random.Random(5).sample(range(10_000), 2000)
print(inversiones([3, 1, 2]), inversiones(muestra) == inversiones_lento(muestra))  # => 2 True
```

Cada elemento hace un `prefijo` y un `sumar`, O(log n) cada uno, más la ordenación inicial: O(n log n). El número de inversiones mide lo desordenada que está una lista (capítulo 10: es exactamente el número de intercambios que hace la ordenación por inserción), y en la práctica sirve para comparar dos rankings (la distancia de Kendall entre la ordenación que da tu buscador y la que esperaba el usuario).
</details>

<details class="ej" markdown="1">
<summary>3. Un panel muestra el número de peticiones por minuto de las últimas 24 horas, y el usuario puede elegir cualquier ventana para ver el total y el pico. Cada minuto llega un dato nuevo y el más viejo sale. ¿Qué estructura usarías?</summary>

Son 1 440 minutos. Los datos forman un **búfer circular** (capítulo 6): el minuto nuevo sobrescribe la posición del más viejo. Las consultas son sumas y máximos sobre un rango de posiciones (que puede dar la vuelta al final del búfer, en cuyo caso se parte en dos rangos), y hay una actualización por minuto.

- Para el **total**, un árbol de Fenwick o uno de segmentos de 1 440 posiciones: actualizar el minuto que entra es cambiar una posición (con el Fenwick, sumar la diferencia entre el valor nuevo y el viejo), y cada consulta, O(log 1440) ≈ 11 pasos.
- Para el **pico**, el Fenwick no sirve (el máximo no tiene inversa), pero un árbol de segmentos con `max` sí.
- Un único árbol de segmentos cuyos nodos guarden la pareja (suma, máximo) resuelve las dos a la vez.

Con 1 440 posiciones, también es razonable recorrer la ventana entera en cada consulta: 1 440 operaciones son microsegundos en C y decenas de microsegundos en Python. El árbol empieza a merecer la pena cuando hay muchos paneles, muchas series (una por endpoint, por cliente…) o resolución de segundos (86 400 posiciones al día). Y si la ventana siempre es «los últimos N minutos», hay algo aún más sencillo: una suma acumulada que suma el que entra y resta el que sale, en O(1), y para el máximo, una cola monótona (una `deque` que guarda solo los candidatos a máximo).
</details>
