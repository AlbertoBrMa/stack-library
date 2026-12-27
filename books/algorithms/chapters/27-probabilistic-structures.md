# Estructuras probabilísticas

Todas las estructuras del libro hasta aquí responden **exactamente**: una tabla hash dice si una clave está o no, un B-tree devuelve todas las filas del rango y ninguna más. Esa exactitud se paga en memoria, porque para responder «¿he visto este elemento?» sin equivocarte tienes que guardar todos los elementos que has visto. Con mil millones de URLs, de direcciones IP o de identificadores de usuario, eso son decenas de gigabytes.

Las **estructuras probabilísticas** cambian exactitud por memoria, con un error que se puede calcular y elegir de antemano. Un filtro de Bloom te dice «seguro que no está» o «probablemente está» con un 1 % de falsos positivos y menos de diez bits por elemento, guarde lo que guarde. Un HyperLogLog cuenta cuántos elementos **distintos** hay en un flujo de miles de millones con un error del 0,8 % en 12 KB. Están dentro de Redis, de PostgreSQL, de RocksDB y de las CDN. En este capítulo vas a construir las cuatro más importantes (Bloom, HyperLogLog, *count-min sketch* y *skip list*), comprobar con recuentos que sus errores son los que promete la teoría y ver cómo el *hash* consistente que estudiaste en *Redes* tiene parientes más ligeros.

## La probabilidad que hace falta

Antes de empezar, tres ideas, con un ejemplo cada una. La **probabilidad** de un suceso es la fracción de veces que ocurre si repites el experimento muchas veces: al tirar una moneda, cara tiene probabilidad 1/2. Si dos sucesos son **independientes** (uno no influye en el otro), la probabilidad de que ocurran los dos es el producto: dos caras seguidas, 1/2 × 1/2 = 1/4. Y la probabilidad de que algo **no** ocurra es 1 menos la de que ocurra.

Con eso se calcula la pregunta que aparece una y otra vez en este capítulo: si lanzas `n` elementos al azar sobre `m` casillas, ¿qué probabilidad tiene una casilla concreta de quedarse vacía? Cada lanzamiento la evita con probabilidad 1 − 1/m, y los lanzamientos son independientes, así que la evitan todos con probabilidad (1 − 1/m)ⁿ. Para m grande, eso es casi exactamente e^(−n/m), donde e ≈ 2,718 es la base de los logaritmos naturales:

```python
import math

m, n = 1000, 100
print(round((1 - 1 / m) ** n, 5), round(math.exp(-n / m), 5))  # => 0.90479 0.90484
```

La tercera idea es la **esperanza** (o valor esperado): la media de un valor aleatorio si repites el experimento muchas veces. Su propiedad más útil es que la esperanza de una suma es la suma de las esperanzas, aunque los sumandos no sean independientes. Así, el número esperado de casillas vacías es m × (1 − 1/m)ⁿ, unas 905 de 1000 en el ejemplo, sin necesidad de pensar en cómo se relacionan unas casillas con otras. Compruébalo lanzando de verdad:

```python
import random

rng = random.Random(27)
vacias = []
for _ in range(200):
    ocupadas = {rng.randrange(m) for _ in range(n)}
    vacias.append(m - len(ocupadas))
print(round(sum(vacias) / len(vacias), 1), round(m * (1 - 1 / m) ** n, 1))  # => 904.8 904.8
```

Las funciones *hash* de este capítulo hacen de lanzamiento al azar: una buena función *hash* reparte las claves como si las casillas se eligieran al azar, pero de forma reproducible. Por eso aquí se usa `hashlib.blake2b` y no `hash()`, que para las cadenas cambia en cada ejecución de Python (capítulo 7).

## El filtro de Bloom por dentro

El capítulo 5 de *Cómo funciona un ordenador* presenta el filtro de Bloom como un truco con bits: un array de `m` bits y `k` funciones *hash*. Al añadir un elemento, pones a 1 los `k` bits que señalan sus *hashes*; al consultar, si alguno de sus `k` bits está a 0, el elemento **seguro que no está**; si todos están a 1, **probablemente está**, porque otros elementos pueden haber puesto esos bits. Nunca da falsos negativos y a veces da falsos positivos. Aquí vamos a la parte que allí quedaba pendiente: cuánto se equivoca y cómo se elige `m` y `k` para equivocarse lo que tú quieras.

![Diagrama de un filtro de Bloom de 16 bits con k = 3. Arriba, el elemento ana, con tres flechas a los bits 1, 6 y 11; y el elemento luis, con tres flechas a los bits 4, 6 y 14. Esos cinco bits distintos están a 1 y destacados; el bit 6 lo comparten los dos. Abajo, dos consultas. pepe apunta a los bits 1, 9 y 14: el bit 9 está a 0, así que pepe seguro que no está. sara apunta a los bits 4, 11 y 14, que están todos a 1 aunque sara nunca se añadió: es un falso positivo.](figures/27-bloom-filter.svg "Un filtro de Bloom: un bit a 0 basta para descartar, y varios elementos pueden encender por casualidad todos los bits de otro")

Para tener `k` funciones *hash* no hace falta calcular `k` *hashes*: basta con dos, h₁ y h₂, y usar h₁ + i·h₂ para i = 0, 1, …, k − 1. Kirsch y Mitzenmacher demostraron en 2006 que este **doble *hashing*** no empeora la tasa de falsos positivos de forma apreciable, y es lo que hacen casi todas las implementaciones:

```python
import hashlib

class Bloom:
    def __init__(self, m, k):
        self.m, self.k = m, k
        self.bits = bytearray((m + 7) // 8)

    def _posiciones(self, elemento):
        h = hashlib.blake2b(repr(elemento).encode(), digest_size=16).digest()
        h1 = int.from_bytes(h[:8], "little")
        h2 = int.from_bytes(h[8:], "little") | 1     # impar: recorre bien el array
        return [(h1 + i * h2) % self.m for i in range(self.k)]

    def add(self, elemento):
        for p in self._posiciones(elemento):
            self.bits[p >> 3] |= 1 << (p & 7)

    def __contains__(self, elemento):
        return all(self.bits[p >> 3] >> (p & 7) & 1 for p in self._posiciones(elemento))
```

`p >> 3` es el byte y `p & 7` el bit dentro del byte, las operaciones del capítulo 5 de *Cómo funciona un ordenador*.

## Cuánto se equivoca un Bloom

Después de añadir `n` elementos, cada uno con `k` posiciones, se han «lanzado» k·n posiciones sobre `m` bits. Por la cuenta de la sección anterior, un bit concreto sigue a 0 con probabilidad (1 − 1/m)^(kn) ≈ e^(−kn/m). Un elemento que no está da falso positivo si sus `k` bits están a 1, y tratando los bits como independientes (no lo son del todo, pero para m grande el error es despreciable):

```text
p ≈ (1 − e^(−kn/m))^k
```

Hay un compromiso en `k`: más funciones *hash* hacen que cada consulta mire más bits (más difícil acertar todos por casualidad), pero también llenan más el array. El mínimo está en k = (m/n)·ln 2, que deja el array medio lleno, y con ese `k` la fórmula se simplifica a p = (1/2)^k. Despejando, para una tasa `p` objetivo:

```text
bits por elemento  m/n = −ln p / (ln 2)²
funciones hash     k   = −ln p / ln 2 = log₂(1/p)
```

```python
def bits_por_elemento(p):
    return -math.log(p) / math.log(2) ** 2

tasas = (0.01, 0.001, 0.0001)
print([round(bits_por_elemento(p), 3) for p in tasas])  # => [9.585, 14.378, 19.17]
print([math.ceil(-math.log2(p)) for p in tasas])  # => [7, 10, 14]
```

Son las mismas cifras que da la documentación de Redis para su filtro de Bloom (9,585 bits y 7 funciones para el 1 %; 14,378 y 10 para el 0,1 %; 19,170 y 14 para el 0,01 %). Lo notable es lo que **no** aparece: el tamaño de los elementos. Un filtro para diez mil millones de URLs largas al 1 % ocupa lo mismo por elemento que uno para enteros: 1,2 bytes. Cada décima de error menos cuesta unos 4,8 bits más por elemento.

Toca comprobarlo. Diez mil usuarios al 1 % piden 95 851 bits y 7 funciones; luego se consultan cien mil que **no** están:

```python
n, p = 10_000, 0.01
filtro = Bloom(m=math.ceil(n * bits_por_elemento(p)), k=7)
for i in range(n):
    filtro.add(f"usuario:{i}")

print(filtro.m, len(filtro.bits), all(f"usuario:{i}" in filtro for i in range(n)))  # => 95851 11982 True
falsos = sum(f"intruso:{i}" in filtro for i in range(100_000))
teorica = (1 - math.exp(-filtro.k * n / filtro.m)) ** filtro.k
print(falsos, round(teorica * 100_000))  # => 1033 1004
```

Ningún falso negativo y 1033 falsos positivos donde la fórmula predice 1004: un 1,03 % frente a un 1,00 %, una diferencia del tamaño que cabe esperar del azar con cien mil consultas. El filtro ocupa 11 982 bytes; un `set` con las mismas diez mil cadenas ocupa, contando las cadenas, algo más de 1 MB en CPython 3.14, noventa veces más.

![Gráfica de la tasa de falsos positivos frente a los bits por elemento, de 2 a 20, con el eje vertical logarítmico de 0,0001 a 1. Hay tres curvas finas para k = 1, k = 3 y k = 7 funciones hash, y una curva gruesa para el k óptimo en cada punto. La curva óptima es una recta en escala logarítmica que pasa por el 1 % con 9,6 bits por elemento y por el 0,1 % con 14,4. La de k = 1 baja muy despacio; la de k = 7 es mala con pocos bits y casi óptima a partir de 10. Un punto marca la medida del ejemplo: 9,585 bits y 1,033 %.](figures/27-bloom-fp-curve.svg "Tasa de falsos positivos de un filtro de Bloom: con el k óptimo, cada 4,8 bits por elemento dividen el error por diez")

## Qué no sabe hacer un Bloom, y dónde se usa

Un Bloom no sabe **borrar**: poner a 0 los bits de un elemento puede borrar también otros que los compartían, y eso sí produciría falsos negativos. Si necesitas borrar, el **Bloom con contadores** sustituye cada bit por un contador de 4 bits (cuatro veces más memoria), y el **filtro cuco** (*cuckoo filter*) guarda huellas cortas en una tabla con dos posiciones posibles por elemento; Redis ofrece los dos tipos y su documentación resume el compromiso: el cuco admite borrados y es más rápido al consultar, el Bloom es mejor al insertar.

Tampoco sabe **crecer**: si añades más elementos de los previstos, la tasa de error sube sin avisar. La solución de los Bloom escalables, que es la de Redis, es apilar filtros: cuando uno se llena, crea otro mayor (el doble por defecto, `EXPANSION 2`) con algo más de exigencia, y consulta todos. Por eso `BF.EXISTS` en un filtro apilado cuesta más que en uno solo, y por eso la opción `NONSCALING` usa una función *hash* menos. Desde Redis 8, el filtro de Bloom, el cuco, el *count-min sketch*, el *top-k* y el *t-digest* vienen en la distribución Redis Open Source; antes eran el módulo RedisBloom de Redis Stack:

```text
> BF.RESERVE usuarios_vistos 0.01 1000000
OK
> BF.ADD usuarios_vistos "usuario:42"
(integer) 1
> BF.EXISTS usuarios_vistos "usuario:43"
(integer) 0
```

Donde más rinde un Bloom es **delante de algo caro**. Un árbol LSM (capítulo 16) guarda los datos en muchos ficheros ordenados, y buscar una clave que no existe obligaría a leerlos todos. Por eso RocksDB y Cassandra guardan un filtro de Bloom por fichero (LevelDB lo admite como opción): si dice «no está», ese fichero ni se abre. En PostgreSQL hay un índice `bloom` (extensión de `contrib`) para consultas de igualdad sobre muchas columnas a la vez, y desde la versión 14 los índices BRIN admiten resúmenes con Bloom. En una aplicación web, el patrón típico es «¿este nombre de usuario está cogido?» o «¿ya le enseñé este aviso?»: si el Bloom dice que no, respondes sin tocar la base de datos; si dice que sí, compruebas en la base de datos, y el 1 % de falsos positivos solo te cuesta un 1 % de consultas de más. Y la inversa también es un error clásico: nunca uses un Bloom para algo que no tolera falsos positivos, como «¿esta contraseña está en la lista de prohibidas?» sin comprobación posterior… salvo que equivocarte hacia el lado seguro (rechazar una contraseña buena de cada cien) te parezca aceptable.

## Contar distintos: HyperLogLog

Otra pregunta que a escala se vuelve cara: ¿cuántos usuarios **distintos** visitaron hoy esta página? La respuesta exacta exige recordar a todos los que ya has contado. HyperLogLog (Flajolet, Fusy, Gandouet y Meunier, 2007) la responde con un error del 1 % o menos usando unos pocos kilobytes, sea cual sea el número de usuarios.

La idea parte de una observación sobre bits aleatorios. En un *hash* bien repartido, cada bit es 0 o 1 con probabilidad 1/2, de forma independiente. Que el *hash* empiece por un 0 pasa la mitad de las veces; por dos ceros, una de cada cuatro; por `r` ceros, una de cada 2ʳ. Si de todos los elementos que has visto, el que más ceros iniciales tenía tenía 20, probablemente has visto del orden de 2²⁰ elementos distintos. Y los **repetidos no cuentan**: el mismo elemento da siempre el mismo *hash*, así que no mueve el máximo. Basta con guardar un número pequeño.

Un único máximo es un estimador malísimo: un solo elemento con suerte lo estropea todo. La solución es repartir: usa los primeros `b` bits del *hash* para elegir uno de m = 2ᵇ **registros** y guarda en cada registro el máximo de ceros iniciales (más uno) del resto del *hash*. Cada registro ve un m-ésimo de los elementos y hace su propia estimación, y se combinan con una **media armónica**, que no se deja arrastrar por los registros con mala suerte:

```text
E = α_m · m² / Σ 2^(−M[j])        con α_m ≈ 0,7213 / (1 + 1,079 / m)
```

Para cardinalidades pequeñas, con muchos registros todavía a cero, el estimador se corrige contando registros vacíos (es la cuenta de casillas vacías del principio del capítulo, al revés: si quedan V vacíos de m, se han lanzado unos m·ln(m/V) elementos). El **error estándar** es 1,04/√m: el error típico de la estimación, de modo que dos de cada tres estimaciones caen dentro de ese margen y casi todas dentro del triple.

```python
class HyperLogLog:
    def __init__(self, b=10):
        self.b, self.m = b, 1 << b
        self.registros = [0] * self.m

    def add(self, elemento):
        h = int.from_bytes(hashlib.blake2b(repr(elemento).encode(), digest_size=8).digest())
        j = h >> (64 - self.b)                          # los b bits de arriba: el registro
        resto = h & ((1 << (64 - self.b)) - 1)          # los otros 64 − b bits
        rango = (64 - self.b) - resto.bit_length() + 1  # ceros iniciales + 1
        self.registros[j] = max(self.registros[j], rango)

    def contar(self):
        alfa = 0.7213 / (1 + 1.079 / self.m)
        e = alfa * self.m ** 2 / sum(2.0 ** -r for r in self.registros)
        vacios = self.registros.count(0)
        if e <= 2.5 * self.m and vacios:                # corrección para pocos elementos
            e = self.m * math.log(self.m / vacios)
        return round(e)

    def unir(self, otro):                               # la unión: máximo registro a registro
        nuevo = HyperLogLog(self.b)
        nuevo.registros = [max(x, y) for x, y in zip(self.registros, otro.registros)]
        return nuevo

hll = HyperLogLog(b=10)                                 # 1024 registros
estimaciones = []
for i in range(1, 300_001):
    hll.add(f"ip:{i % 100_000}")                        # 100 000 distintas, vistas 3 veces
    if i in (1_000, 10_000, 100_000, 300_000):
        estimaciones.append(hll.contar())
print(estimaciones)  # => [1037, 9825, 105863, 105863]
print(round(1.04 / math.sqrt(1024) * 100, 2))  # => 3.25
```

Mil, diez mil y cien mil distintos se estiman con errores del 3,7 %, el 1,8 % y el 5,9 %. El último se sale del error estándar del 3,25 %, pero no de su doble, que es lo que dice la teoría: una de cada tres estimaciones cae fuera de un error estándar. Y las 200 000 visitas repetidas del final no mueven nada: el estimador da exactamente lo mismo. Para ver que el error estándar significa lo que dice, cuenta cuántas de cien estimaciones independientes, de diez mil elementos cada una, caen dentro de uno y de dos errores estándar:

```python
dentro_1 = dentro_2 = 0
for lote in range(100):
    h = HyperLogLog(b=10)
    for i in range(10_000):
        h.add(f"lote{lote}:{i}")
    error = abs(h.contar() / 10_000 - 1)
    dentro_1 += error <= 0.0325
    dentro_2 += error <= 0.065
print(dentro_1, dentro_2)  # => 67 93
```

67 y 93 de cada cien, muy cerca del 68 % y el 95 % que corresponden a uno y dos errores estándar en una distribución normal. Los registros caben en 6 bits (el rango no pasa de 64 − 10 + 1 = 55), así que el estado ocupa 1024 × 6 / 8 = 768 bytes.

La operación `unir` es lo que hace a HyperLogLog tan práctico: el máximo registro a registro de dos HLL es exactamente el HLL de la unión de sus flujos. Con un HLL por hora puedes calcular los distintos de cualquier día o semana sin volver a ver los datos, y en un sistema repartido cada servidor cuenta lo suyo y se combinan al final:

```python
lunes, martes = HyperLogLog(b=12), HyperLogLog(b=12)    # 4096 registros: 1,6 %
for i in range(50_000):
    lunes.add(f"usuario:{i}")                 # usuarios 0 a 49 999
    martes.add(f"usuario:{i + 30_000}")       # usuarios 30 000 a 79 999
print(lunes.contar(), martes.contar(), lunes.unir(martes).contar())  # => 49741 50894 81627
```

Lo que no se puede hacer bien es **restar** ni intersecar: la intersección se suele estimar como |A| + |B| − |A ∪ B|, que hereda el error de tres estimaciones y es inútil si la intersección es pequeña.

Redis lo incluye desde la versión 2.8.9 con `PFADD`, `PFCOUNT` y `PFMERGE` (las iniciales son de Philippe Flajolet). Usa 2¹⁴ = 16 384 registros de 6 bits, como se ve en `src/hyperloglog.c` (`HLL_P 14`): 12 288 bytes, los «12 KB» de su documentación, y un error estándar de 1,04/128 = 0,81 %. Para cardinalidades pequeñas guarda una representación dispersa mucho menor, y el HLL es un *string* de Redis, así que se copia con `GET` y `SET`. PostgreSQL lleva uno interno (`src/backend/lib/hyperloglog.c`) que no está expuesto en SQL: lo usa, por ejemplo, para decidir si merece la pena ordenar con claves abreviadas y para estimar cuántos grupos distintos se derraman a disco en una agregación por *hash* (`nodeAgg.c`).

## Frecuencias: el count-min sketch

HyperLogLog cuenta cuántos distintos hay; el *count-min sketch* (Cormode y Muthukrishnan, 2005) estima **cuántas veces** ha aparecido cada uno: qué URLs reciben más peticiones, qué IPs mandan más tráfico, qué búsquedas son tendencia. Es una tabla de `d` filas por `w` columnas de contadores, con una función *hash* por fila. Para contar un elemento, incrementas un contador en cada fila, el que dice su *hash*; para estimar su frecuencia, miras sus `d` contadores y te quedas con el **mínimo**.

![Diagrama de un count-min sketch de 4 filas por 10 columnas de contadores. Para el elemento /api/login, las cuatro funciones hash dan las columnas 2, 7, 0 y 5, una por fila, y esas casillas están destacadas con los valores 41, 38, 52 y 37. La estimación es el mínimo, 37. Una nota indica que cada contador también recoge las apariciones de otros elementos que caen en la misma casilla, así que todos son mayores o iguales que la frecuencia real.](figures/27-count-min.svg "Count-min sketch: cada fila sobrestima por las colisiones, y el mínimo de las filas es la estimación menos mala")

Cada contador recoge las apariciones del elemento más las de todos los que colisionan con él en esa fila, así que **nunca subestima**. Tomar el mínimo elige la fila con menos colisiones. Los autores demostraron que con w = ⌈e/ε⌉ columnas y d = ⌈ln(1/δ)⌉ filas, la estimación se pasa como mucho en ε·N (con N el total de apariciones contadas) con probabilidad 1 − δ. Fíjate en que el error es relativo al **total**, no a la frecuencia del elemento: los elementos frecuentes se estiman bien y los raros quedan enterrados en el ruido. Para encontrar los más frecuentes, que es lo que se suele querer, es perfecto.

```python
from collections import Counter

class CountMin:
    def __init__(self, ancho, filas):
        self.ancho, self.filas = ancho, filas
        self.tabla = [[0] * ancho for _ in range(filas)]

    def _columnas(self, elemento):
        h = hashlib.blake2b(repr(elemento).encode(), digest_size=16).digest()
        h1, h2 = int.from_bytes(h[:8]), int.from_bytes(h[8:]) | 1
        return [(h1 + f * h2) % self.ancho for f in range(self.filas)]

    def add(self, elemento, veces=1):
        for fila, col in zip(self.tabla, self._columnas(elemento)):
            fila[col] += veces

    def estimar(self, elemento):
        return min(fila[col] for fila, col in zip(self.tabla, self._columnas(elemento)))

rng = random.Random(5)
rutas = [f"/api/r{i}" for i in range(1, 2001)]
pesos = [1 / i for i in range(1, 2001)]                    # unas pocas rutas reciben casi todo
peticiones = rng.choices(rutas, weights=pesos, k=100_000)
exacto = Counter(peticiones)
cms = CountMin(ancho=272, filas=5)                         # ε = e/272 ≈ 1 %, δ = e⁻⁵ ≈ 0,7 %
for r in peticiones:
    cms.add(r)
muestra = ["/api/r1", "/api/r2", "/api/r10", "/api/r1500"]
print([exacto[r] for r in muestra])  # => [12197, 6013, 1249, 5]
print([cms.estimar(r) for r in muestra])  # => [12320, 6137, 1352, 36]
```

Con 1360 contadores para 2000 rutas, la ruta más visitada se estima con un 1 % de error y la segunda con un 2 %. La décima ya se pasa un 8 %, y la de la posición 1500, con 5 peticiones reales, sale con 36: es ruido, muy por debajo del margen ε·N ≈ 1000 que garantiza el *sketch*. Si te importan las raras, necesitas otra estructura (o una tabla exacta). Comprueba la garantía en todas las rutas:

```python
margen = math.e / cms.ancho * len(peticiones)
print(all(exacto[r] <= cms.estimar(r) <= exacto[r] + margen for r in rutas))  # => True
```

Redis lo ofrece con `CMS.INITBYPROB clave error probabilidad`. Su documentación explica la misma limitación con otras palabras: los recuentos por debajo de `error × total` hay que ignorarlos como ruido. Su ejemplo, con error 0,001 y probabilidad 0,002, crea un *sketch* de 2000 × 9, lo que cuadra con w = 2/ε y d = ⌈log₂(1/δ)⌉, unas constantes algo distintas de las del artículo original. Para los *k* más frecuentes, Redis tiene además `TOPK`, y la combinación clásica es un *count-min sketch* con un montículo de tamaño *k* (capítulo 15) que guarda los candidatos.

## Skip lists: un árbol equilibrado a cara o cruz

La última estructura de este capítulo no se equivoca nunca: lo probabilístico es su **coste**. Una *skip list* (Pugh, 1990) es una lista enlazada ordenada (capítulo 6) con «carriles rápidos»: cada nodo tiene, además del enlace al siguiente, enlaces en niveles superiores que saltan muchos nodos. El nivel 1 enlaza todos los nodos; el 2, más o menos uno de cada dos; el 3, uno de cada cuatro… Para buscar, empiezas arriba del todo, avanzas por el carril mientras no te pases y, cuando el siguiente se pasaría, bajas un nivel. Es una búsqueda binaria sobre una lista enlazada.

![Diagrama de una skip list con las claves 3, 7, 12, 19, 25, 31, 38 y 44 y cuatro niveles. En el nivel 1 están enlazados todos los nodos. En el nivel 2, los nodos 7, 19, 31 y 44. En el nivel 3, 19 y 44. En el nivel 4, solo 19. Una cabecera a la izquierda tiene enlaces en los cuatro niveles. Está destacado el camino de búsqueda de la clave 25: desde la cabecera en el nivel 4 hasta 19; en el nivel 3, el siguiente es 44, que se pasa, así que baja; en el nivel 2, el siguiente es 31, que se pasa, así que baja; en el nivel 1, avanza a 25 y lo encuentra.](figures/27-skip-list.svg "Buscar en una skip list: avanzar por el carril más alto mientras no te pases y bajar cuando el siguiente se pasaría")

Lo ingenioso es cómo se decide la altura de cada nodo: **al azar**. Al insertar, lanzas una moneda: con probabilidad `p` (1/2 o 1/4) el nodo sube un nivel, y vuelves a lanzar. Nadie reequilibra nada, y aun así, en promedio, cada nivel tiene una fracción `p` de los nodos del de abajo, hay unos log₁/ₚ n niveles y una búsqueda hace O(log n) comparaciones en promedio. Comparado con un árbol rojo-negro (capítulo 14), las garantías son peores (el peor caso es lineal, aunque su probabilidad es despreciable), pero el código es mucho más corto y las operaciones por rango son triviales: localizas el principio y avanzas por el nivel 1.

```python
class NodoSkip:
    def __init__(self, clave, altura):
        self.clave = clave
        self.siguientes = [None] * altura

class SkipList:
    def __init__(self, p=0.25, max_altura=32, semilla=0):
        self.p, self.max_altura = p, max_altura
        self.rng = random.Random(semilla)
        self.cabecera = NodoSkip(None, max_altura)
        self.altura = 1
        self.comparaciones = 0

    def _altura_al_azar(self):
        h = 1
        while h < self.max_altura and self.rng.random() < self.p:
            h += 1
        return h

    def _antecesores(self, clave):
        """El último nodo con clave menor que `clave` en cada nivel."""
        previos, nodo = [self.cabecera] * self.max_altura, self.cabecera
        for nivel in range(self.altura - 1, -1, -1):
            while True:
                siguiente = nodo.siguientes[nivel]
                if siguiente is None:
                    break
                self.comparaciones += 1
                if siguiente.clave >= clave:
                    break
                nodo = siguiente
            previos[nivel] = nodo
        return previos

    def insertar(self, clave):
        previos = self._antecesores(clave)
        nuevo = NodoSkip(clave, self._altura_al_azar())
        self.altura = max(self.altura, len(nuevo.siguientes))
        for nivel in range(len(nuevo.siguientes)):
            nuevo.siguientes[nivel] = previos[nivel].siguientes[nivel]
            previos[nivel].siguientes[nivel] = nuevo

    def contiene(self, clave):
        candidato = self._antecesores(clave)[0].siguientes[0]
        return candidato is not None and candidato.clave == clave

claves = random.Random(1).sample(range(10**6), 10_000)
sl = SkipList()
for c in claves:
    sl.insertar(c)
sl.comparaciones = 0
encontradas = sum(sl.contiene(c) for c in claves)
print(encontradas, sl.altura, round(sl.comparaciones / len(claves), 1))  # => 10000 7 23.5
print(round(math.log2(10_000), 1))  # => 13.3
```

Con p = 1/4 y diez mil claves salen 7 niveles (log₄ 10 000 ≈ 6,6) y unas 23 comparaciones por búsqueda, del orden de 1,8 veces log₂ n: un árbol perfectamente equilibrado haría unas 13. Es el precio en comparaciones de no reequilibrar nunca, a cambio de menos punteros por nodo: con p = 1/4, cada nodo tiene en promedio 1/(1 − p) ≈ 1,33 enlaces.

Esos son exactamente los parámetros de Redis. Sus conjuntos ordenados (`ZADD`, `ZRANGE`, `ZRANK`), que se usan para rankings, colas de prioridad por tiempo y ventanas deslizantes de *rate limiting*, se guardan como un *listpack* compacto mientras tienen pocas entradas (`zset-max-listpack-entries`, 128 por defecto) y cortas (`zset-max-listpack-value`, 64 bytes), y a partir de ahí como una *skip list* más un diccionario. En `src/server.h`, `ZSKIPLIST_P` es 0,25 y `ZSKIPLIST_MAXLEVEL` es 32. El diccionario da el `ZSCORE` en O(1) y la *skip list*, el orden; además, cada enlace guarda cuántos nodos salta (su *span*), y sumando los *spans* del camino de búsqueda se obtiene la posición de un elemento, que es como responde `ZRANK` en O(log n). También es una *skip list* la *memtable* de LevelDB y la de RocksDB por defecto (capítulo 16): admite inserciones concurrentes con poco bloqueo, algo mucho más difícil en un árbol que se reequilibra.

## *Hash* consistente: más allá del anillo

El capítulo 24 de *Redes* explica por qué repartir claves entre servidores con `hash(clave) % N` es mala idea para una caché (al pasar de N a N + 1 servidores se mueven casi todas las claves) y construye la solución clásica, el **anillo** de Karger y otros con nodos virtuales: al añadir un servidor solo se mueve más o menos 1/N de las claves, y todas al nuevo. El anillo necesita guardar y buscar cientos de puntos por servidor (con búsqueda binaria, capítulo 9), y su reparto es irregular salvo que pongas muchos nodos virtuales. Hay dos alternativas que conviene conocer.

**Hash de máxima puntuación** (*rendezvous hashing*, Thaler y Ravishankar, 1996): para cada clave, calcula un *hash* de la pareja (clave, servidor) para **todos** los servidores y quédate con el que dé el mayor. No hay que guardar nada salvo la lista de servidores, el reparto es uniforme y, si un servidor cae, solo se mueven sus claves, cada una al que quedaba segundo. El precio es O(N) por consulta, aceptable con decenas de servidores.

**Jump consistent hash** (Lamping y Veach, Google, 2014): cinco líneas sin memoria que dan el número de cubo, de 0 a N − 1, con reparto casi perfecto y el movimiento mínimo al añadir un cubo al final:

```python
MASCARA = (1 << 64) - 1

def mezclar(clave):                       # un hash de 64 bits determinista
    return int.from_bytes(hashlib.blake2b(repr(clave).encode(), digest_size=8).digest())

def jump(h, cubos):
    b, j = -1, 0
    while j < cubos:
        b = j
        h = (h * 2862933555777941757 + 1) & MASCARA     # generador congruencial lineal
        j = int((b + 1) * ((1 << 31) / ((h >> 33) + 1)))
    return b

def rendezvous(clave, servidores):
    return max(servidores, key=lambda s: mezclar((clave, s)))

claves_cache = [mezclar(f"sesion:{i}") for i in range(100_000)]
antes = [jump(h, 10) for h in claves_cache]
despues = [jump(h, 11) for h in claves_cache]
movidas = [(a, d) for a, d in zip(antes, despues) if a != d]
carga = Counter(despues)
print(len(movidas), all(d == 10 for _, d in movidas))  # => 9093 True
print(min(carga.values()), max(carga.values()))  # => 8955 9318
```

Pasar de 10 a 11 cubos mueve 9093 claves de 100 000, casi exactamente 1/11 (9091), todas al cubo nuevo, y la carga final de los once cubos va de 8955 a 9318, entre un 1,5 % por debajo y un 2,5 % por encima de la media: lo que da el azar con unas nueve mil claves por cubo, sin nodos virtuales. El truco: el algoritmo simula, con un generador pseudoaleatorio sembrado con la clave, en qué momentos «saltaría» la clave a un cubo nuevo al ir añadiendo cubos uno a uno, y se salta los pasos en que no se movería. Su limitación es que los cubos están numerados: solo puedes añadir o quitar **el último**. Sirve para repartir datos entre fragmentos (*shards*) que crecen, no para una caché en la que puede caer cualquier servidor; ahí encajan el anillo o *rendezvous*:

```python
servidores = ["cache-a", "cache-b", "cache-c", "cache-d"]
antes = {i: rendezvous(i, servidores) for i in range(20_000)}
despues = {i: rendezvous(i, ["cache-a", "cache-b", "cache-d"]) for i in range(20_000)}
movidas = [i for i in antes if antes[i] != despues[i]]
print(len(movidas), all(antes[i] == "cache-c" for i in movidas))  # => 5014 True
```

Cae `cache-c` y se mueven sus 5014 claves (una cuarta parte), y ninguna más. Los balanceadores de Google usan otra variante, Maglev (2016), que precalcula una tabla de consulta de tamaño fijo para responder en O(1) con poco movimiento. Las CDN que presenta *Redes* en su capítulo 24 combinan estas técnicas con filtros de Bloom: una forma conocida de no llenar la caché de objetos que solo se piden una vez es no guardar un objeto hasta su segunda petición, y para recordar «ya lo pidieron una vez» sin gastar memoria, un Bloom es perfecto.

## Resumen

- Las **estructuras probabilísticas** cambian exactitud por memoria con un error que se calcula y se elige. Con *hashes* deterministas (`hashlib`), sus resultados son reproducibles.
- Una casilla queda vacía tras `n` lanzamientos sobre `m` casillas con probabilidad (1 − 1/m)ⁿ ≈ e^(−n/m); la esperanza de una suma es la suma de esperanzas.
- **Filtro de Bloom**: sin falsos negativos, con falsos positivos p ≈ (1 − e^(−kn/m))^k. Con el k óptimo, −ln p/(ln 2)² bits por elemento: 9,585 para el 1 %, con 7 funciones, como en Redis. No borra ni crece (Bloom con contadores, filtro cuco, Bloom escalable).
- **HyperLogLog**: cuenta distintos con registros que guardan el máximo de ceros iniciales; error estándar 1,04/√m. Redis usa 16 384 registros de 6 bits, 12 KB y 0,81 %. Se une con el máximo registro a registro.
- **Count-min sketch**: frecuencias aproximadas que nunca subestiman, con error acotado por ε·N; útil para los frecuentes, ruido para los raros.
- **Skip list**: lista enlazada con niveles al azar; búsqueda O(log n) en promedio, rangos triviales. Es la estructura de los conjuntos ordenados de Redis (p = 1/4, 32 niveles) y de la *memtable* de LevelDB y RocksDB.
- **Hash consistente**: además del anillo, *rendezvous* (sin estado, O(N) por consulta, cualquier servidor puede caer) y *jump hash* (sin memoria, reparto casi perfecto, solo crece o decrece por el final).

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un compañero propone usar un filtro de Bloom de Redis para saber si un token JWT ha sido revocado: «si está en el filtro, lo rechazamos». ¿Qué pasa con los falsos positivos? ¿Y si lo plantea al revés, con los tokens válidos?</summary>

Con los tokens **revocados** en el filtro, un falso positivo hace que se rechace un token válido: un usuario sin culpa ve cómo le cierran la sesión. Con un 1 % de error, uno de cada cien usuarios. Lo que nunca pasa es lo grave, aceptar un token revocado, porque el Bloom no tiene falsos negativos. El patrón correcto es usar el filtro como primer paso: si dice «no está», el token no está revocado y se acepta sin más; si dice «está», se comprueba en la fuente de verdad (la tabla de revocados), que solo se consulta en los pocos casos de revocación real más el 1 % de falsos positivos.

Con los tokens **válidos** en el filtro y «si no está, rechazar», los falsos positivos son ahora tokens inventados o revocados que el filtro da por buenos: un agujero de seguridad, y además el filtro no puede borrar los tokens revocados. La regla general: un Bloom sirve para **descartar** deprisa, y la respuesta «sí» siempre necesita confirmación cuando equivocarse importa.
</details>

<details class="ej" markdown="1">
<summary>2. Calcula cuánta memoria necesita un filtro de Bloom para mil millones de URLs con un 0,1 % de falsos positivos, cuántas funciones hash usa y qué tasa tendría si por error metes dos mil millones.</summary>

Con la fórmula de la sección:

```python
n, p = 10**9, 0.001
bits = n * bits_por_elemento(p)
k = math.ceil(-math.log2(p))
print(round(bits / 8 / 2**30, 2), k)  # => 1.67 10
doble = (1 - math.exp(-k * 2 * n / bits)) ** k
print(round(doble * 100, 1))  # => 5.7
```

1,67 GiB y 10 funciones *hash*, frente a decenas de GiB para guardar las URLs. Si metes el doble de lo previsto, el array queda mucho más lleno que a la mitad y la tasa sube del 0,1 % al 5,7 %, más de cincuenta veces. Por eso hay que dimensionar con margen o usar un Bloom escalable como el de Redis, que al llenarse apila otro filtro en lugar de degradarse en silencio.
</details>

<details class="ej" markdown="1">
<summary>3. Quieres un panel con los usuarios activos únicos por día, por semana y por mes de una API con millones de usuarios, guardando en Redis lo mínimo. Diseña las claves y los comandos, y explica qué precisión tendrás.</summary>

Un HyperLogLog por día, `activos:2026-12-27`, al que el *middleware* de la API añade el identificador del usuario en cada petición con `PFADD activos:2026-12-27 usuario:42` (es O(1) y los repetidos no cambian nada, así que no hace falta comprobar si ya estaba). Los distintos del día son `PFCOUNT activos:2026-12-27`. Los de la semana **no** son la suma de los siete días (un usuario que entra todos los días contaría siete veces), sino la unión: `PFCOUNT` admite varias claves y devuelve la cardinalidad de su unión sin modificarlas (o `PFMERGE activos:semana-52 …` para guardarla). El mes, igual con 30 o 31 claves.

Cada clave ocupa como mucho 12 KB (menos en la representación dispersa, para días con pocos usuarios), así que un año de días son unos 4,4 MB. La precisión es un error estándar del 0,81 % en cada cifra, también en las uniones, porque el HLL unido es exactamente el que habrías obtenido con todos los datos juntos. Lo que no puedes calcular bien es «usuarios que entraron el lunes **y** el martes» (la intersección) si es pequeña comparada con los totales: para retención por cohortes necesitas otra cosa, como bitmaps por usuario (`SETBIT` con el identificador numérico como posición) si los identificadores son densos.
</details>
