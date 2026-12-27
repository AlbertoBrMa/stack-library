# Árboles para el disco: B-trees y LSM

Todo lo que has medido hasta ahora en este libro cuenta comparaciones, accesos a memoria o, como mucho, fallos de caché. Cuando los datos no caben en RAM, esa contabilidad deja de servir: una lectura aleatoria de un SSD cuesta decenas de microsegundos, cientos de veces más que un acceso a memoria, y en un disco duro, milisegundos (capítulo 11 de *Cómo funciona un ordenador*). Mientras esperas un bloque del disco, la CPU podría hacer cientos de miles de comparaciones. El coste de un algoritmo sobre datos en disco es, en primera aproximación, **cuántos bloques lee y escribe**, y todo lo demás es ruido.

En este capítulo cambias de unidad de medida y miras con ella dos familias de estructuras que dominan el almacenamiento. Los **B-trees**, que llevan medio siglo siendo el índice de casi todas las bases de datos relacionales: ya los abriste en el capítulo 6 de *Bases de datos relacionales por dentro* (páginas, divisiones, `pageinspect`) y construiste uno en su capítulo 9, así que aquí no se repite eso, sino que se explica por qué tienen esa forma contando lecturas. Y los **árboles LSM**, el diseño de RocksDB, Cassandra o LevelDB, que renuncian a actualizar en su sitio para escribir mucho más deprisa, y pagan por ello en otro lado.

## El modelo de memoria externa

El modelo que se usa para razonar sobre esto (Aggarwal y Vitter, 1988) es deliberadamente simple:

- Los datos están en un dispositivo dividido en **bloques** de *B* elementos. Leer o escribir un bloque entero cuesta 1; leer un elemento suelto cuesta lo mismo que leer su bloque.
- Hay una memoria rápida de *M* elementos (*M* bastante mayor que *B*), donde el cálculo es gratis.
- El coste de un algoritmo es el número de **transferencias de bloques**.

*B* no es un número abstracto: es la página de 8 KiB de PostgreSQL, la de 16 KiB de InnoDB, la de 4 KiB de SQLite o la del sistema de ficheros. Con claves de 8 bytes y un puntero de 8 bytes por entrada, en una página de 8 KiB caben unas 500 entradas. Y *M* es el *buffer pool* de la base de datos (capítulo 3 de *Bases de datos relacionales por dentro*) o la caché de páginas del sistema operativo (capítulo 19 de *Sistemas operativos*).

Para contar transferencias en Python basta con un «disco» que anote qué bloques se piden, con una caché LRU opcional delante:

```python
from collections import OrderedDict

class Disco:
    def __init__(self, cache=0):
        self.lecturas, self.cache, self.en_memoria = 0, cache, OrderedDict()

    def leer(self, bloque):
        if bloque in self.en_memoria:
            self.en_memoria.move_to_end(bloque)        # acierto: no cuesta
            return
        self.lecturas += 1
        if self.cache:
            self.en_memoria[bloque] = True
            if len(self.en_memoria) > self.cache:
                self.en_memoria.popitem(last=False)    # expulsa el menos reciente
```

Es la misma caché LRU del proyecto del capítulo 8, contando fallos.

## Búsqueda binaria en disco: log₂ lecturas

Empieza por lo que ya conoces: un array ordenado de *n* claves, guardado en bloques consecutivos de *B* claves, y una búsqueda binaria (capítulo 9). Cada paso de la búsqueda mira una posición, y su bloque hay que leerlo:

```python
from bisect import bisect_left

N_CLAVES, B = 2 ** 20, 512
claves = list(range(0, 2 * N_CLAVES, 2))          # las pares: la mitad de las búsquedas fallan

def binaria_en_disco(claves, x, disco):
    lo, hi, leidos = 0, len(claves), set()
    while lo < hi:
        m = (lo + hi) // 2
        if m // B not in leidos:                    # un bloque ya leído en esta búsqueda
            disco.leer(m // B)                      # sigue en memoria: no se cuenta otra vez
            leidos.add(m // B)
        if claves[m] < x:
            lo = m + 1
        else:
            hi = m
    return lo < len(claves) and claves[lo] == x

disco = Disco()
print(binaria_en_disco(claves, 777_778, disco), disco.lecturas)  # => True 11
```

Once lecturas para un millón de claves. La búsqueda hace 20 comparaciones, pero las últimas nueve se mueven dentro de un tramo de menos de 512 claves (2⁹ = 512), que cabe en un bloque ya leído. El coste es log₂(*n*/*B*) = log₂ 2048 = 11 bloques. Es mejor que una lectura por comparación, pero sigue siendo un logaritmo en base 2, de un número enorme. Y el array ordenado tiene además el problema que ya conoces: insertar en medio obliga a mover la mitad de los bloques.

Un árbol binario de búsqueda equilibrado (capítulo 14) sería peor todavía si cada nodo fuera a un bloque distinto: una lectura por nivel, unas log₂ n = 20, porque los nodos de un árbol de punteros acaban donde caen. El problema de fondo es el mismo en los dos casos: cada lectura de un bloque trae *B* elementos y **solo se aprovecha uno** para decidir hacia dónde seguir.

## El B-tree: un nodo por bloque

La idea del B-tree (Bayer y McCreight, 1970) es exprimir cada lectura. Si vas a pagar un bloque entero, que ese bloque contenga **cientos de claves separadoras**, y que una sola lectura decida entre cientos de caminos en vez de entre dos. Un nodo con *F* hijos (el **factor de ramificación**, o *fanout*) reduce el problema a 1/*F* en cada nivel, y la altura pasa a ser log_F n:

log_F n = log₂ n / log₂ F

Con *F* = 512, log₂ F = 9: el árbol es **nueve veces más bajo** que uno binario. Lo puedes comprobar con un B+tree estático, construido de golpe a partir de las claves ordenadas: las hojas son bloques de *B* claves consecutivas, y cada nivel de encima guarda la primera clave de cada nodo del nivel inferior, agrupadas de *B* en *B*.

```python
from bisect import bisect_right

def construir_bmas(claves, B):
    nivel = [claves[i:i + B] for i in range(0, len(claves), B)]       # las hojas
    niveles = [nivel]
    while len(nivel) > 1:
        primeras = [nodo[0] for nodo in nivel]
        nivel = [primeras[i:i + B] for i in range(0, len(primeras), B)]
        niveles.append(nivel)
    return niveles[::-1]                                                # la raíz, primero

def buscar_bmas(arbol, x, disco, B):
    i = 0                                         # número del nodo dentro de su nivel
    for profundidad, nivel in enumerate(arbol):
        nodo = nivel[i]
        disco.leer((profundidad, i))
        j = max(bisect_right(nodo, x) - 1, 0)     # el último separador <= x
        if profundidad == len(arbol) - 1:
            return nodo[j] == x
        i = i * B + j                             # los hijos del nodo i son i*B ... i*B+B-1

arbol = construir_bmas(claves, B)
print(len(arbol), [len(nivel) for nivel in arbol])  # => 3 [1, 4, 2048]
disco = Disco()
print(buscar_bmas(arbol, 777_778, disco, B), disco.lecturas)  # => True 3
```

Tres niveles (una raíz, 4 nodos internos, 2 048 hojas) y tres lecturas, frente a once. Dentro de cada nodo hay que buscar entre 512 claves, con una búsqueda binaria en memoria: nueve comparaciones que no cuestan nada comparadas con una lectura.

Y aún mejora con una caché, porque los niveles altos son pequeños y todas las búsquedas pasan por ellos. Con sitio para unos pocos bloques, la raíz y los nodos internos se quedan en memoria y cada búsqueda cuesta **una** lectura, la de la hoja:

```python
import random

azar = random.Random(7)
consultas = [azar.randrange(2 * N_CLAVES) for _ in range(10_000)]

for cache in (0, 16, 256):
    d_arbol, d_binaria = Disco(cache), Disco(cache)
    for x in consultas:
        buscar_bmas(arbol, x, d_arbol, B)
        binaria_en_disco(claves, x, d_binaria)
    print(cache, d_binaria.lecturas / 10_000, d_arbol.lecturas / 10_000)
```

```text
0 11.0006 3.0
16 9.0282 1.0353
256 4.1923 0.8756
```

Con 16 bloques de caché, el B+tree lee 1,04 bloques por búsqueda: la raíz y los cuatro nodos internos se quedan siempre en memoria, y solo se lee la hoja. La búsqueda binaria lee 9, porque solo sus primeros pasos se repiten entre búsquedas; los demás caen en bloques distintos según la clave, y no hay caché pequeña que los retenga. Ni con 256 bloques baja de 4. Es la diferencia entre un índice y un fichero ordenado.

La tabla para tamaños reales, con *F* = 500 (una página de 8 KiB con entradas de 16 bytes) muestra por qué en el capítulo 6 de *Bases de datos relacionales por dentro* la altura de un índice «casi nunca pasa de 4 o 5»:

```python
import math

def niveles(n, fanout):
    return math.ceil(math.log(n) / math.log(fanout))

for n in (10 ** 6, 10 ** 9, 10 ** 12):
    print(f"{n:.0e}", niveles(n, 2), niveles(n, 500))
```

```text
1e+06 20 3
1e+09 30 4
1e+12 40 5
```

Un billón de claves en 5 niveles. Y los dos primeros niveles de un árbol de mil millones de claves ocupan 1 + 500 páginas, unos 4 MB: siempre están en memoria, así que encontrar una fila entre mil millones cuesta dos lecturas de disco, o ninguna si las hojas calientes también están en caché.

![Gráfica del número de lecturas de bloque por búsqueda frente al número de claves, de mil a un billón en escala logarítmica. Tres rectas que crecen con el logaritmo de n: un árbol binario con un nodo por bloque (log2 n, hasta 40 lecturas), la búsqueda binaria en un array ordenado en bloques de 500 claves (log2(n/500), hasta 31) y un B-tree con factor de ramificación 500 (log500 n, que no llega a 5 lecturas). El B-tree está destacado en azul.](figures/16-block-reads.svg "Lecturas de bloque por búsqueda: todas crecen con log n, pero con bases muy distintas")

Las tres curvas son O(log n) y la notación asintótica no las distingue: la base del logaritmo es una constante. En disco, esa constante es la diferencia entre 5 y 40 lecturas.

## B-tree frente a B+tree

En el B-tree original, cada nodo, interno u hoja, guarda claves **con sus datos**. Casi todos los sistemas reales usan la variante **B+tree** (es la de PostgreSQL, InnoDB y SQLite para sus índices), con dos cambios que, vistos con la unidad de medida de este capítulo, son obvios:

1. **Los datos solo están en las hojas.** Los nodos internos guardan solo separadores y punteros. Si cada fila ocupa 200 bytes y la clave con su puntero 16, un nodo interno de un B-tree con datos tiene un *fanout* de unos 40; uno de un B+tree, de 500. Para mil millones de filas, 6 niveles frente a 4.
2. **Las hojas están enlazadas** en orden. Un rango `WHERE fecha BETWEEN …` baja una vez hasta la primera hoja y luego lee hojas seguidas por los enlaces, sin volver a subir: *k* resultados cuestan unas log_F n + *k*/*B* lecturas, y si las hojas están contiguas en disco, la lectura es secuencial, que en un disco duro es diez o cien veces más barata que la aleatoria.

![Un B+tree de dos niveles. La raíz tiene los separadores 20 y 40 y tres hijos. Las hojas, de izquierda a derecha, contienen las claves 5, 10 y 15; 20, 25 y 30; y 40, 45 y 50, y están unidas por flechas de una a la siguiente. Solo las hojas, destacadas en azul, guardan los datos; la raíz solo guía la búsqueda. Una búsqueda por rango de 25 a 45 baja de la raíz a la segunda hoja y sigue los enlaces hasta la tercera.](figures/16-bplus-tree.svg "B+tree: los datos solo en las hojas, enlazadas para recorrer rangos")

```python
print(niveles(10 ** 9, 8192 // 200), niveles(10 ** 9, 8192 // 16))  # => 6 4
```

El precio es que una búsqueda por igualdad siempre baja hasta una hoja, aunque la clave apareciera como separador más arriba; con nodos internos que caben en caché, no importa. Los detalles reales (claves altas, enlaces para la concurrencia, deduplicación, el *fillfactor* al dividir la página de más a la derecha) los tienes en el capítulo 6 de *Bases de datos relacionales por dentro*.

## Lo que cuesta escribir en un B-tree

Leer en un B-tree es casi óptimo. Escribir es otra historia. Insertar una fila de 100 bytes en un índice es:

1. Bajar hasta la hoja: log_F n lecturas (casi todas en caché).
2. Modificar la hoja **en su sitio** y, tarde o temprano, escribir la página entera: 8 KiB para cambiar 100 bytes.
3. Si la hoja está llena, dividirla: escribir dos páginas y modificar el padre.
4. Además, el WAL (capítulo 4 de *Bases de datos relacionales por dentro*): el registro del cambio y, la primera vez que se toca la página tras un *checkpoint*, su imagen completa.

A la relación entre los bytes que llegan al disco y los que de verdad cambiaron se le llama **amplificación de escritura** (*write amplification*). Para inserciones aleatorias en un índice grande, donde cada inserción toca una hoja distinta que acaba escribiéndose casi para ella sola, puede ser de decenas o cientos de veces. Y las escrituras son **aleatorias**: cada una va a una página cualquiera del fichero. Los SSD lo toleran mucho mejor que los discos duros, pero cada escritura desgasta las celdas de *flash*, y el propio SSD tiene su amplificación interna (borra en bloques grandes).

Para la mayoría de las aplicaciones, que leen mucho más de lo que escriben, el trato es bueno. Pero hay cargas que son casi solo escritura: métricas, logs, eventos, mensajería, series temporales, el historial de una red social. Para ellas, actualizar en su sitio es el problema.

## Árboles LSM: no actualizar nunca en su sitio

El **árbol LSM** (*log-structured merge-tree*; O'Neil y otros, 1996) parte de la idea del proyecto del capítulo 5 de *Bases de datos relacionales por dentro*: escribir solo al final, nunca en medio. Aquel almacén tipo Bitcask necesitaba tener **todas** las claves en un índice en memoria; el LSM lo evita guardando los datos **ordenados**:

1. Las escrituras van a una estructura ordenada en memoria, la **memtable** (un árbol equilibrado o una *skip list*, capítulo 27), y a un **log** de solo añadir para no perderlas en una caída.
2. Cuando la memtable llega a un tamaño (decenas de MB), se vuelca entera a disco como un fichero **ordenado e inmutable**: una **SSTable** (*sorted string table*). Escribirla es secuencial, la operación más barata de cualquier disco.
3. Para leer una clave, se mira la memtable y luego las SSTables, **de la más nueva a la más vieja**: la primera que tenga la clave tiene su valor vigente.
4. Borrar es escribir una **lápida** (*tombstone*), como en las tablas hash del capítulo 7: un valor especial que dice «esta clave ya no existe» y que tapa las versiones viejas.
5. De vez en cuando, varias SSTables se **compactan**: se fusionan en una sola (capítulo 15: fusionar *k* listas ordenadas), quedándose con la versión más nueva de cada clave y tirando lo tapado.

![Diagrama de bloques de un árbol LSM. Arriba, en memoria, la memtable ordenada recibe las escrituras; a su lado, el log de solo añadir en disco recibe una copia de cada escritura. Una flecha «volcar» baja de la memtable al nivel 0 del disco, que tiene tres SSTables pequeñas cuyos rangos de claves se solapan. Una flecha «compactar» baja del nivel 0 al nivel 1, con SSTables más grandes de rangos disjuntos, y otra del nivel 1 al nivel 2, diez veces mayor. Una lectura, en azul, consulta la memtable y después los niveles de arriba abajo, del más nuevo al más viejo.](figures/16-lsm-tree.svg "Un árbol LSM: escrituras en memoria, volcados secuenciales y compactaciones")

Un LSM de juguete con lo esencial: memtable, volcado, lecturas de nueva a vieja, lápidas y un contador de SSTables consultadas.

```python
from bisect import bisect_left

LAPIDA = object()

class SSTable:
    def __init__(self, pares):                    # pares ordenados por clave
        self.claves = [k for k, _ in pares]
        self.valores = [v for _, v in pares]

    def buscar(self, clave):
        i = bisect_left(self.claves, clave)
        if i < len(self.claves) and self.claves[i] == clave:
            return True, self.valores[i]
        return False, None

class LSM:
    def __init__(self, limite):
        self.limite, self.memtable, self.tablas = limite, {}, []   # tablas: la más nueva al final
        self.escritas = 0                                          # entradas escritas en disco
        self.consultadas = 0

    def poner(self, clave, valor):
        self.memtable[clave] = valor
        if len(self.memtable) >= self.limite:
            self.volcar()

    def borrar(self, clave):
        self.poner(clave, LAPIDA)

    def volcar(self):
        tabla = SSTable(sorted(self.memtable.items(), key=lambda kv: kv[0]))
        self.tablas.append(tabla)
        self.escritas += len(tabla.claves)
        self.memtable = {}

    def obtener(self, clave, defecto=None):
        if clave in self.memtable:
            valor = self.memtable[clave]
            return defecto if valor is LAPIDA else valor
        for tabla in reversed(self.tablas):           # de la más nueva a la más vieja
            self.consultadas += 1
            esta, valor = tabla.buscar(clave)
            if esta:
                return defecto if valor is LAPIDA else valor
        return defecto
```

La memtable es un `dict` que se ordena al volcar; uno real está siempre ordenado, para poder recorrer rangos sin volcar. Así se comporta:

```python
db = LSM(limite=100)
for k in range(1000):
    db.poner(k, f"v{k}")
db.poner(5, "nuevo")
db.borrar(7)
print(len(db.tablas), db.obtener(5), db.obtener(7), db.obtener(999))  # => 10 nuevo None v999
db.consultadas = 0
print(db.obtener(123_456), db.consultadas)  # => None 10
```

Las escrituras son baratísimas: van a memoria, y cada volcado es una escritura secuencial. El problema está en la otra línea: buscar una clave que no existe ha consultado las **diez** SSTables. Cada consulta es, como mínimo, una lectura de bloque (las SSTables reales tienen un índice disperso, con la primera clave de cada bloque, que sí está en memoria). Las lecturas empeoran con cada volcado, y de ahí salen las dos piezas que hacen práctico un LSM.

**Filtros de Bloom.** Cada SSTable lleva un filtro de Bloom (capítulo 27) con sus claves: unos pocos bits por clave que responden «seguro que no está» o «puede que esté». Si dice que no, la SSTable ni se abre. Con un 1 % de falsos positivos, buscar una clave inexistente en diez SSTables lee de media 0,1 bloques en lugar de 10. Lo que no arreglan son las consultas por rango, que tienen que mirar todas las SSTables cuyos rangos se solapen con el pedido.

**Compactación.** Fusionar SSTables reduce cuántas hay. La fusión es la del capítulo 15, con una regla extra: si la misma clave está en varias, gana la de la tabla más nueva, y una lápida solo puede tirarse cuando ya no queda ninguna tabla más vieja que pudiera resucitar la clave.

```python
import heapq

def entradas(tabla, edad):
    for k, v in zip(tabla.claves, tabla.valores, strict=True):
        yield k, -edad, v

def fusionar_tablas(tablas, quitar_lapidas):
    """tablas: de la más vieja a la más nueva. Gana la versión de la más nueva."""
    flujos = [entradas(t, edad) for edad, t in enumerate(tablas)]
    resultado, ultima = [], object()
    for clave, _, valor in heapq.merge(*flujos, key=lambda e: (e[0], e[1])):
        if clave == ultima:
            continue                                  # versión vieja: tapada por la nueva
        ultima = clave
        if not (quitar_lapidas and valor is LAPIDA):
            resultado.append((clave, valor))
    return SSTable(resultado)

def compactar_todo(db):
    db.tablas = [fusionar_tablas(db.tablas, quitar_lapidas=True)]
    db.escritas += len(db.tablas[0].claves)

db.volcar()                                           # la memtable también, para compactarlo todo
compactar_todo(db)
db.consultadas = 0
print(len(db.tablas), db.obtener(5), db.obtener(7), db.obtener(123_456), db.consultadas)  # => 1 nuevo None None 3
```

(El `-edad` en la clave de ordenación hace que, para claves iguales, la versión más nueva salga primero de `heapq.merge`. El generador va en una función aparte a propósito: escrito como expresión generadora dentro de la lista, todos los flujos leerían `edad` al consumirse, cuando ya vale la última, y la fusión daría por buena la versión vieja. Es la trampa de los *closures* tardíos del capítulo 10 de *Python por dentro*, y la encontré así, con este mismo ejemplo.) Tras compactar queda una sola tabla, la lápida del 7 ha desaparecido junto con la versión vieja, y cada búsqueda cuesta una consulta (tres búsquedas, tres consultas). Pero compactar lo ha reescrito **todo**. La pregunta de diseño de un LSM es cuándo y qué compactar.

## Compactación y las tres amplificaciones

Hay dos grandes políticas:

- **Por tamaños** (*size-tiered*): cuando se juntan varias SSTables de tamaño parecido (por ejemplo, 4), se fusionan en una del cuádruple. Cada entrada se reescribe una vez por escalón, unas log₄(N/memtable) veces en total. Escribe poco, pero en cada momento puede haber varias tablas por escalón cuyos rangos se solapan, y una clave puede estar repetida en muchas.
- **Por niveles** (*leveled*): el disco se organiza en niveles, cada uno unas 10 veces mayor que el anterior (es el valor por defecto de `max_bytes_for_level_multiplier` en RocksDB, que usa esta política por defecto), y dentro de cada nivel, salvo el 0, las SSTables tienen rangos **disjuntos**: una clave está como mucho en una tabla por nivel. Cuando un nivel se pasa de tamaño, una de sus tablas se fusiona con las del nivel siguiente que se solapan con ella. Lee mejor y ocupa menos, pero cada entrada se reescribe del orden de 10 veces por nivel: la wiki de RocksDB habla de una amplificación de escritura que «a menudo supera 10».

La compactación por tamaños de juguete es corta. Cada escalón guarda las tablas de su tamaño, y al juntar cuatro se fusionan en una que pasa al escalón siguiente:

```python
class LSMEscalones(LSM):
    def __init__(self, limite, por_escalon=4):
        super().__init__(limite)
        self.por_escalon, self.escalones = por_escalon, [[]]

    def volcar(self):
        super().volcar()
        self.escalones[0].append(self.tablas.pop())
        e = 0
        while len(self.escalones[e]) == self.por_escalon:
            fusion = fusionar_tablas(self.escalones[e], quitar_lapidas=False)
            self.escritas += len(fusion.claves)
            self.escalones[e] = []
            if e + 1 == len(self.escalones):
                self.escalones.append([])
            self.escalones[e + 1].append(fusion)
            e += 1
        # Para leer: de lo más nuevo (escalón 0, última tabla) a lo más viejo.
        self.tablas = [t for escalon in reversed(self.escalones) for t in escalon]

claves_azar = random.Random(11).sample(range(10_000_000), 64_000)
lsm = LSMEscalones(limite=1000)
for k in claves_azar:
    lsm.poner(k, k)
print(len(lsm.tablas), lsm.escritas / 64_000)  # => 1 4.0
```

Con 64 000 claves distintas y una memtable de 1 000, cada entrada se ha escrito 4 veces: una al volcarla y una por cada uno de los tres escalones que ha subido (64 tablas → 16 → 4 → 1). Para un B-tree que actualice una página de 8 KiB por cada fila de 100 bytes, la amplificación sería de 80. Por eso un LSM traga escrituras mucho mejor.

Esto se resume en tres magnitudes que ningún diseño puede minimizar a la vez:

| Amplificación | Qué mide | B-tree | LSM por tamaños | LSM por niveles |
|---|---|---|---|---|
| De **escritura** | bytes escritos en disco / bytes que cambian | alta (página entera por fila) | baja | media (~10 por nivel) |
| De **lectura** | bloques leídos por consulta | log_F n, casi todo en caché | varias tablas por escalón | ~una tabla por nivel |
| De **espacio** | bytes ocupados / bytes vivos | páginas a medio llenar | versiones viejas hasta compactar (puede doblar) | ~10 % de más |

Es la idea de la «conjetura RUM» (Athanassoulis y otros, 2016): de *Read*, *Update* y *Memory*, puedes optimizar dos a costa de la tercera. Los B-trees eligen leer bien; los LSM, escribir bien; y cada sistema afina dentro de su familia (RocksDB tiene políticas mixtas y decenas de parámetros, y PostgreSQL tiene `fillfactor`, HOT y VACUUM, capítulos 16 y 19 de *Bases de datos relacionales por dentro*).

## Quién usa cada uno

- **B+tree**: PostgreSQL, MySQL/InnoDB, SQLite, SQL Server, Oracle; los sistemas de ficheros como btrfs, XFS (para sus metadatos) o NTFS; LMDB. Cargas con muchas lecturas, consultas por rango y transacciones.
- **LSM**: RocksDB (y lo que se construye encima: MyRocks, el motor de almacenamiento de muchas bases de datos distribuidas), LevelDB, Cassandra, ScyllaDB, HBase; Pebble, el LSM en Go de CockroachDB. Cargas con muchísimas escrituras, claves que llegan en cualquier orden, y donde una lectura algo más cara es aceptable.

Para el trabajo diario, la consecuencia práctica es saber qué pregunta hacer. Si tu PostgreSQL sufre con un índice sobre una columna que se inserta al azar (el UUID v4 del capítulo 6 de *Bases de datos relacionales por dentro*), es la amplificación de escritura de un B-tree con inserciones dispersas. Si un Cassandra va lento leyendo datos recién borrados, son las lápidas que todavía no se han compactado. Si te ofrecen «una base de datos que escribe diez veces más rápido», la pregunta es en qué amplificación paga.

## Resumen

- Con datos en disco, el coste es el número de **bloques** leídos y escritos (modelo de memoria externa: bloques de *B* elementos y una memoria de *M*). Una comparación es gratis al lado de una lectura.
- La búsqueda binaria en un array por bloques lee unos log₂(*n*/*B*) bloques, y un árbol binario con un nodo por bloque, log₂ n: cada lectura aprovecha un elemento de *B*.
- Un **B-tree** pone un nodo por bloque con cientos de separadores: la altura es log_F n = log₂ n / log₂ F, nueve veces menor con *F* = 512. Un billón de claves caben en 5 niveles, y los de arriba siempre están en caché: una búsqueda cuesta una o dos lecturas.
- El **B+tree** guarda los datos solo en las hojas (más *fanout* en los nodos internos) y enlaza las hojas (rangos con lecturas secuenciales). Es el de PostgreSQL, InnoDB y SQLite.
- Escribir en un B-tree es actualizar en su sitio: páginas enteras por cambios pequeños y escrituras aleatorias, con mucha **amplificación de escritura**.
- Un **árbol LSM** escribe en una memtable y un log, vuelca SSTables ordenadas e inmutables con escrituras secuenciales, lee de lo más nuevo a lo más viejo, borra con lápidas y compacta fusionando. Los filtros de Bloom evitan abrir las SSTables que no tienen la clave.
- La compactación **por tamaños** escribe poco y lee peor; **por niveles** (la de RocksDB por defecto, niveles 10 veces mayores) lee mejor y escribe más. Escritura, lectura y espacio no se pueden optimizar a la vez.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Una tabla tiene 200 millones de filas y un índice B+tree con claves <code>bigint</code> en páginas de 8 KiB. Calcula su altura aproximada y cuántas páginas hay que tener en memoria para que una búsqueda lea como mucho una página del disco.</summary>

Cada entrada de un nodo interno ocupa la clave (8 bytes) y un puntero (en PostgreSQL, un `ctid` de 6 bytes más la cabecera de la tupla de índice; redondeando, unos 16 bytes). Con 8 192 bytes por página y algo de cabecera, el *fanout* ronda 400–500; las hojas, que llevan también el puntero a la fila, son de un tamaño parecido. Con *F* ≈ 400:

```python
hojas = math.ceil(200_000_000 / 400)
internos = math.ceil(hojas / 400)
print(hojas, internos, math.ceil(internos / 400), niveles(200_000_000, 400))  # => 500000 1250 4 4
```

Unas 500 000 hojas (unos 4 GB), 1 250 nodos internos encima, 4 nodos más arriba y la raíz: 4 niveles. Para que una búsqueda lea solo la hoja del disco, tienen que estar en memoria la raíz, los 4 nodos del segundo nivel y los 1 250 del tercero: unas 1 255 páginas, unos 10 MB. Cualquier *buffer pool* razonable los tiene siempre, porque todas las búsquedas pasan por ellos y la política de reemplazo los mantiene calientes. Que la hoja también esté en memoria depende de cuánto de los 4 GB de hojas sea «caliente»: si las consultas se concentran en las filas recientes, casi siempre lo estará.
</details>

<details class="ej" markdown="1">
<summary>2. Añade a <code>LSM</code> un filtro por SSTable (usa un <code>set</code> de sus claves como sustituto de un filtro de Bloom sin falsos positivos) y mide cuántas SSTables se consultan al buscar 1000 claves que no existen, antes y después.</summary>

El filtro se construye al crear la SSTable y se mira antes de buscar en ella. Solo cuenta como consulta si el filtro deja pasar la búsqueda:

```python
class SSTableConFiltro(SSTable):
    def __init__(self, pares):
        super().__init__(pares)
        self.filtro = set(self.claves)

class LSMConFiltro(LSM):
    def volcar(self):
        tabla = SSTableConFiltro(sorted(self.memtable.items(), key=lambda kv: kv[0]))
        self.tablas.append(tabla)
        self.escritas += len(tabla.claves)
        self.memtable = {}

    def obtener(self, clave, defecto=None):
        if clave in self.memtable:
            valor = self.memtable[clave]
            return defecto if valor is LAPIDA else valor
        for tabla in reversed(self.tablas):
            if clave not in tabla.filtro:
                continue                              # seguro que no está: ni se abre
            self.consultadas += 1
            esta, valor = tabla.buscar(clave)
            if esta:
                return defecto if valor is LAPIDA else valor
        return defecto

sin, con = LSM(100), LSMConFiltro(100)
for k in range(0, 2000, 2):                           # claves pares
    sin.poner(k, k)
    con.poner(k, k)
for x in range(1, 2001, 2):                           # buscamos impares: no existen
    sin.obtener(x)
    con.obtener(x)
print(len(sin.tablas), sin.consultadas, con.consultadas)  # => 10 10000 0
```

Sin filtro, cada búsqueda fallida abre las 10 tablas: 10 000 consultas. Con un filtro perfecto, ninguna. Un `set` no sirve de verdad, porque ocuparía tanta memoria como las propias claves; un filtro de Bloom (capítulo 27) ocupa unos 10 bits por clave para un 1 % de falsos positivos, y entonces serían unas 100 consultas en lugar de 0. En las búsquedas de claves que sí existen, el filtro también ahorra: deja pasar solo la tabla que tiene la clave (y los falsos positivos de las demás).
</details>

<details class="ej" markdown="1">
<summary>3. Tu equipo guarda eventos de telemetría (millones por hora, casi nunca se actualizan, se consultan por dispositivo y rango de fechas) en una tabla de PostgreSQL con un índice sobre <code>(dispositivo_id, fecha)</code>, y el disco no da abasto escribiendo. ¿Qué está pasando y qué opciones hay?</summary>

Cada evento inserta una fila en la tabla (al final, barato) y una entrada en el índice `(dispositivo_id, fecha)`. Con miles de dispositivos mandando a la vez, las entradas consecutivas en el tiempo caen en hojas **distintas** del índice: una por dispositivo. Es el caso de las inserciones dispersas: cada inserción modifica una hoja diferente, cada hoja modificada se escribe entera tarde o temprano (y en el WAL, con su imagen completa tras cada *checkpoint*), y la amplificación de escritura del índice se dispara. Además, si el índice no cabe en memoria, cada inserción puede necesitar *leer* antes la hoja.

Opciones, de menos a más cambio:

- **Particionar por tiempo** (capítulo 24 de *Bases de datos relacionales por dentro*): con una partición por día, el índice de la partición activa es pequeño y cabe en memoria, y las particiones viejas no se tocan. Borrar datos antiguos es tirar una partición, sin lápidas ni VACUUM.
- **Agrupar escrituras**: insertar por lotes (`COPY`, inserciones multifila) reduce el coste por fila del WAL y de las transacciones, aunque no cambia qué hojas se tocan.
- **Revisar el índice**: si las consultas son casi siempre «los últimos N minutos», un índice BRIN sobre `fecha` (diminuto, casi gratis de mantener) más el filtro por dispositivo puede bastar; si son por dispositivo, el índice compuesto es necesario, pero quizá no otros que haya.
- **Cambiar de familia**: una carga de solo añadir, consultada por clave y rango, es el caso ideal de un LSM (Cassandra o ScyllaDB, con `dispositivo_id` como clave de partición y `fecha` como clave de ordenación) o de una base de datos de series temporales. A cambio pagas en lecturas, en espacio hasta compactar y en todo lo que no te da (transacciones, *joins*, SQL completo).

La conclusión no es «LSM es mejor», sino que el síntoma (el disco escribiendo mucho más de lo que llega) es la amplificación de escritura, y se arregla o reduciendo cuántas páginas distintas toca cada inserción, o cambiando a una estructura que no actualice en su sitio.
</details>
