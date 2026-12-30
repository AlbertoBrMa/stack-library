# Contar

La regla de Laplace del capítulo 1 (casos favorables entre casos posibles, si todos los casos son igual de probables) convierte muchos problemas de probabilidad en problemas de **contar**. Con dos dados se cuenta a mano: 36 parejas. Pero ¿cuántas manos de cinco cartas hay? ¿Cuántas formas de elegir 4 placas de un lote de 20 para probarlas? ¿Cuántos identificadores aleatorios puedes generar antes de que dos coincidan? Ahí contar a mano no sirve, y contar mal es el error más común de toda la probabilidad elemental: el que cuenta dos veces lo mismo, o mezcla espacios en los que el orden importa con otros en los que no.

En este capítulo vas a ver las tres herramientas que resuelven casi todo: el **principio de multiplicación**, las **variaciones y permutaciones** (con orden) y las **combinaciones** (sin orden), siempre comprobadas por fuerza bruta con `itertools` antes de fiarte de la fórmula. Con ellas calcularás la probabilidad de un sorteo, el problema del cumpleaños completo, cuántos bits necesita un identificador aleatorio para no chocar nunca en la práctica, y por qué la **regla del complemento** («al menos uno» = 1 − «ninguno») es la forma más rápida de calcular casi cualquier cosa con «al menos».

## El principio de multiplicación

Un PIN de cuatro cifras: la primera cifra puede ser cualquiera de 10, y para cada elección de la primera, la segunda también puede ser cualquiera de 10, y así hasta la cuarta. En total, 10·10·10·10 = 10⁴ = 10.000 PIN. La regla general:

> Si una elección se hace en k pasos, el primero con n₁ opciones, el segundo con n₂ opciones **para cada** elección del primero, y así, el número total de resultados es n₁·n₂·…·n_k.

La condición importante es «para cada»: el número de opciones de un paso no puede depender de lo que elegiste antes (lo que sí puede depender es *cuáles* son esas opciones). `itertools.product` genera exactamente ese producto cartesiano, y contar lo que genera es la forma de comprobar cualquier fórmula en casos pequeños:

```python
import math
import random
from collections import Counter
from fractions import Fraction
from itertools import combinations, permutations, product

pines = list(product("0123456789", repeat=4))
print(len(pines), pines[0], pines[-1])  # => 10000 ('0', '0', '0', '0') ('9', '9', '9', '9')
print(sum(len(set(p)) == 4 for p in pines))  # => 5040
```

La segunda línea cuenta los PIN sin cifras repetidas: 5040. El principio de multiplicación lo da sin generarlos: la primera cifra tiene 10 opciones, la segunda 9 (cualquiera menos la primera), la tercera 8 y la cuarta 7, y 10·9·8·7 = 5040. Aquí *cuáles* son las opciones depende de lo elegido antes, pero *cuántas* no: siempre quedan 9 para la segunda.

Con el mismo principio, una contraseña de 12 caracteres elegidos al azar entre 62 (mayúsculas, minúsculas y cifras) tiene 62¹² ≈ 3,2·10²¹ posibilidades, unos 71 bits (log₂ 62¹² = 12·log₂ 62). Lo que la hace segura no es el número de caracteres, sino que se eligen **al azar y de forma independiente**: una contraseña de 12 caracteres que es una palabra con dos cifras al final tiene muchísimas menos opciones reales.

## Variaciones y permutaciones: cuando el orden importa

Elegir k elementos **distintos** de un conjunto de n, **en orden**, es lo que se llama una **variación** de n elementos tomados de k en k. Por el principio de multiplicación, su número es

V(n, k) = n·(n − 1)·…·(n − k + 1) = n!/(n − k)!

donde n! (n factorial) es el producto 1·2·…·n, con 0! = 1 por convenio (que hace que la fórmula valga también para k = n). El caso k = n, ordenar los n elementos, son las **permutaciones**: n! formas. Python tiene las dos cosas: `math.perm(n, k)` cuenta y `itertools.permutations(iterable, k)` genera:

```python
print(math.perm(10, 4), len(list(permutations(range(10), 4))))  # => 5040 5040
print(math.factorial(5), math.perm(5), math.factorial(0))  # => 120 120 1
print(math.factorial(20), math.factorial(52) > 10**67)  # => 2432902008176640000 True
```

El factorial crece más deprisa que cualquier potencia. Veinte elementos ya admiten 2,4·10¹⁸ órdenes distintos, y las 52 cartas de una baraja, más de 10⁶⁷. Dos consecuencias prácticas:

- Cualquier algoritmo que pruebe todos los órdenes (el viajante por fuerza bruta, los órdenes de ejecución de unos tests para buscar uno que falle) es inviable a partir de una docena de elementos. El capítulo 28 de *Estructuras de datos y algoritmos* trata los problemas que no tienen nada mejor.
- Mezclar una baraja al azar es elegir uno de 52! órdenes con la misma probabilidad. Un generador con 32 bits de estado solo puede producir 2³² ≈ 4·10⁹ secuencias distintas, así que la inmensa mayoría de los órdenes no saldrán jamás. El Mersenne Twister de `random` tiene un periodo de 2¹⁹⁹³⁷ − 1 (y casi 20.000 bits de estado), más que suficientes (52! necesita unos 226). El capítulo 6 vuelve sobre esto.

`random.shuffle` implementa la mezcla de Fisher-Yates: recorre la lista de atrás adelante y cambia cada posición i con una posición elegida al azar entre 0 e i. Por el principio de multiplicación, eso da n·(n − 1)·…·1 = n! caminos, uno por permutación, todos igual de probables. Una mezcla «casi igual» (elegir la posición entre 0 y n − 1 en cada paso, en lugar de entre 0 e i) da nⁿ caminos, que no se reparten por igual entre los n! órdenes, porque nⁿ no es múltiplo de n! para n ≥ 3. Con tres elementos se ve contando todos los caminos:

```python
def mezcla_sesgada(lista, elecciones):
    lista = list(lista)
    for i, j in zip(range(len(lista)), elecciones):
        lista[i], lista[j] = lista[j], lista[i]
    return tuple(lista)


caminos = Counter(mezcla_sesgada("abc", e) for e in product(range(3), repeat=3))
print(len(caminos), sorted(caminos.values()))  # => 6 [4, 4, 4, 5, 5, 5]
```

Veintisiete caminos repartidos entre seis órdenes: tres salen 5 veces y tres, 4. Unos órdenes son un 25 % más probables que otros. Es un fallo clásico de las mezclas escritas a mano (lo tenía el póker en línea de ASF Software a finales de los noventa), y solo se ve contando.

## Combinaciones: cuando el orden no importa

Para probar 4 placas de un lote de 20, lo que importa es **qué** placas, no en qué orden las sacaste. Un subconjunto de k elementos de un conjunto de n es una **combinación**, y su número se escribe C(n, k) («n sobre k»). Se cuenta a partir de las variaciones: cada subconjunto de 4 placas aparece en las variaciones 4! veces, una por cada orden de sus elementos. Así que

C(n, k) = V(n, k)/k! = n!/(k!·(n − k)!)

```python
print(math.comb(20, 4), math.perm(20, 4) // math.factorial(4))  # => 4845 4845
print(len(list(combinations(range(20), 4))))  # => 4845
print(math.comb(20, 4) == math.comb(20, 16), math.comb(5, 0), math.comb(5, 7))  # => True 1 0
```

C(n, k) = C(n, n − k), porque elegir las 4 placas que pruebas es lo mismo que elegir las 16 que no. Y `math.comb` devuelve 0 si k > n (no hay forma de elegir 7 de 5), lo cual ahorra casos especiales.

Los números C(n, k) también son los coeficientes de (a + b)ⁿ: al desarrollar el producto de n factores (a + b), cada término sale de elegir b en k de los factores y a en los demás, y hay C(n, k) formas de hacerlo. De ahí el nombre de **coeficientes binomiales** y la **identidad de Pascal**, C(n, k) = C(n − 1, k − 1) + C(n − 1, k): un subconjunto de k elementos contiene al último elemento (y entonces los otros k − 1 salen de los n − 1 restantes) o no lo contiene (y los k salen de los n − 1). Con a = b = 1, el binomio dice que la suma de C(n, k) para k de 0 a n es 2ⁿ, el número de subconjuntos de un conjunto de n elementos. Las tres cosas, comprobadas:

```python
n = 12
print(all(math.comb(n, k) == math.comb(n - 1, k - 1) + math.comb(n - 1, k) for k in range(1, n)))  # => True
print(sum(math.comb(n, k) for k in range(n + 1)) == 2**n)  # => True
a, b = 3, 5
print(sum(math.comb(n, k) * a ** (n - k) * b**k for k in range(n + 1)) == (a + b) ** n)  # => True
```

La identidad de Pascal es también la forma de calcular C(n, k) sin factoriales enormes, y es una relación de recurrencia como las de programación dinámica (capítulo 25 de *Estructuras de datos y algoritmos*). El capítulo 4 vuelve a los coeficientes binomiales con la distribución binomial: el número de placas defectuosas de un lote.

### El sorteo

En la Lotería Primitiva se extraen 6 bolas de 49, y aciertas el premio mayor si tus 6 números son los 6 extraídos (dejando aparte el número complementario y el reintegro, que no cambian la cuenta de los 6 aciertos). El orden de extracción no importa, así que los casos posibles son C(49, 6), todos igual de probables si el sorteo es limpio, y el favorable es uno:

```python
casos = math.comb(49, 6)
print(casos, Fraction(1, casos))  # => 13983816 1/13983816
print(math.comb(50, 5) * math.comb(12, 2))  # => 139838160
```

Una probabilidad entre catorce millones. La segunda línea es el Euromillones, que elige 5 números de 50 y, por separado, 2 estrellas de 12: por el principio de multiplicación, los casos son el producto, diez veces más que en la Primitiva.

¿Y la de acertar exactamente 3? Tus 6 números se dividen en los 6 premiados y los 43 que no. Una combinación con exactamente 3 aciertos elige 3 de tus 6 números entre los premiados (C(6, 3) formas) y los otros 3 entre los 43 no premiados (C(43, 3) formas). Para cada elección de lo primero valen todas las de lo segundo, así que se multiplican:

```python
def p_aciertos(k):
    return Fraction(math.comb(6, k) * math.comb(43, 6 - k), casos)


print(p_aciertos(3), round(float(p_aciertos(3)), 4))  # => 8815/499422 0.0177
print(sum(p_aciertos(k) for k in range(7)))  # => 1
```

Un 1,8 %, una de cada 57 apuestas. Las probabilidades de 0 a 6 aciertos suman exactamente 1, como deben (los siete sucesos son incompatibles y cubren Ω). Esta misma cuenta, con otros nombres, es la del control de calidad por muestreo: si un lote de 49 placas tiene 6 defectuosas y pruebas 6 al azar, ¿qué probabilidad hay de encontrar exactamente 3? Es la **distribución hipergeométrica** del capítulo 4.

## Contar mal

El error más frecuente al contar no es olvidar casos, sino contar dos veces el mismo. Tiene dos formas típicas.

### Pares ordenados contados como no ordenados

En una reunión de 10 personas, cada una da la mano a todas las demás. ¿Cuántos apretones hay? Cada persona da 9, así que 10·9 = 90… pero cada apretón lo has contado dos veces, una desde cada mano: son 45 = C(10, 2). Contar pares ordenados (variaciones) cuando el suceso no tiene orden (combinaciones) multiplica por 2! = 2, y con grupos de k, por k!.

El problema es que a veces el error no se nota, porque **si cuentas con orden en el numerador y en el denominador, el resultado es correcto**. Lo que no vale es mezclar. La probabilidad de que dos cartas sacadas de una baraja de 52 sean dos ases:

```python
baraja = [(valor, palo) for valor in range(1, 14) for palo in "OCEB"]
sin_orden = Fraction(math.comb(4, 2), math.comb(52, 2))
con_orden = Fraction(math.perm(4, 2), math.perm(52, 2))
mezclado = Fraction(math.perm(4, 2), math.comb(52, 2))
print(sin_orden, con_orden, mezclado)  # => 1/221 1/221 2/221
manos = list(combinations(baraja, 2))
print(Fraction(sum(all(c[0] == 1 for c in m) for m in manos), len(manos)))  # => 1/221
```

Las dos primeras cuentas son coherentes (todo sin orden, todo con orden) y dan 1/221; la fuerza bruta lo confirma. La tercera cuenta los pares de ases con orden (12) y las manos sin orden (1326), y sale el doble. Regla práctica: decide primero si tu espacio muestral tiene orden, y cuenta **todo** en ese espacio.

### «Al menos uno» contado por partes

¿Cuántas manos de dos cartas tienen al menos un as? El razonamiento tentador: elige el as (4 formas) y luego cualquier otra carta (51 formas): 4·51 = 204. La cuenta correcta da 198:

```python
print(math.comb(4, 1) * 51, sum(any(c[0] == 1 for c in m) for m in manos))  # => 204 198
print(math.comb(52, 2) - math.comb(48, 2))  # => 198
```

El fallo: una mano con **dos** ases (por ejemplo, as de oros y as de copas) se ha contado dos veces, una eligiendo como «el as» el de oros y otra eligiendo el de copas. Hay C(4, 2) = 6 manos así, y 204 − 6 = 198. Cuando un método de conteo puede llegar al mismo resultado por dos caminos, cuenta de más. La tercera línea es la forma limpia de hacerlo, y merece sección propia.

## La regla del complemento

«Al menos uno» es la unión de muchos sucesos que se solapan (al menos un as = el primero es as, o el segundo, o…), y contar uniones con solapes es lo que acaba de salir mal. Su complementario, «ninguno», es una intersección de sucesos (el primero no es as, y el segundo no, y…), que suele ser fácil. Con P(Aᶜ) = 1 − P(A) del capítulo 1:

P(al menos uno) = 1 − P(ninguno)

En el ejemplo, las manos sin ningún as eligen sus dos cartas entre las 48 que no son ases: C(52, 2) − C(48, 2) = 198 tienen al menos uno. Con cinco cartas, por partes sería un lío (uno, dos, tres o cuatro ases); por el complemento es una línea:

```python
print(1 - Fraction(math.comb(48, 5), math.comb(52, 5)))  # => 18472/54145
print(round(1 - math.comb(48, 5) / math.comb(52, 5), 4))  # => 0.3412
```

La regla del complemento resolvió también, a mediados del siglo XVII, el problema de un jugador francés, el caballero de Méré, que Pascal y Fermat discutieron por carta en 1654 y que suele contarse como el nacimiento de la teoría de la probabilidad: ¿qué es más probable, sacar al menos un seis en 4 tiradas de un dado, o al menos un doble seis en 24 tiradas de dos dados? Las tiradas son independientes (capítulo 3), así que «ningún seis en 4 tiradas» tiene probabilidad (5/6)⁴:

```python
seis_en_4 = 1 - Fraction(5, 6) ** 4
doble_en_24 = 1 - Fraction(35, 36) ** 24
print(round(float(seis_en_4), 4), round(float(doble_en_24), 4))  # => 0.5177 0.4914
```

La primera apuesta es favorable y la segunda no, aunque el razonamiento ingenuo («un doble seis es 6 veces menos probable que un seis, así que 6 veces más tiradas lo compensan») las iguala. Lo que falla en ese razonamiento es que las probabilidades de «al menos uno» no crecen proporcionalmente al número de intentos: 24 tiradas con probabilidad 1/36 no dan 24/36, porque los dobles seises de distintas tiradas se solapan (puede haber dos). El complemento lo tiene en cuenta sin esfuerzo.

## El cumpleaños, contado

El capítulo 1 simuló que con 23 personas es más probable que no que dos cumplan años el mismo día, y el capítulo 7 de *Estructuras de datos y algoritmos* lo calculó como el producto de las probabilidades de que cada persona nueva evite a las anteriores, para las colisiones de una tabla hash. Con lo de este capítulo sale contando, y salen además dos cosas que allí no estaban: una aproximación que dice cómo crece el número de personas necesario, y lo que falla al calcularla con `float`.

Con m días (o casillas, o identificadores posibles) igual de probables y n personas, el espacio muestral son las listas ordenadas de n cumpleaños: mⁿ casos, por el principio de multiplicación. Las listas **sin ninguna coincidencia** son variaciones: V(m, n) = m·(m − 1)·…·(m − n + 1). Por el complemento,

P(alguna coincidencia) = 1 − V(m, n)/mⁿ

```python
def p_coincidencia(n, m):
    return 1 - Fraction(math.perm(m, n), m**n)


for n in (10, 23, 50, 70):
    print(n, round(float(p_coincidencia(n, 365)), 4))
```

```text
10 0.1169
23 0.5073
50 0.9704
70 0.9992
```

Con 70 personas, la coincidencia es prácticamente segura, y con 366 lo es del todo (principio del palomar). ¿Por qué tan pronto? Porque lo que choca son **parejas**, y con n personas hay C(n, 2) = n·(n − 1)/2 parejas, que crecen como n². Cada pareja coincide con probabilidad 1/m. Si las parejas fueran independientes (no lo son del todo, pero casi, cuando n es mucho menor que m), la probabilidad de que no coincida ninguna sería (1 − 1/m)^C(n, 2) ≈ e^(−n·(n − 1)/(2m)), usando que 1 − x ≈ e^(−x) para x pequeño (capítulo 18 de *Cálculo*). Por tanto

P(alguna coincidencia) ≈ 1 − e^(−n·(n − 1)/(2m))

```python
def p_aprox(n, m):
    return -math.expm1(-n * (n - 1) / (2 * m))


print(round(p_aprox(23, 365), 4), round(float(p_coincidencia(23, 365)), 4))  # => 0.5 0.5073
n_mitad = math.sqrt(2 * math.log(2) * 365)
print(round(n_mitad, 2), round(math.sqrt(2 * math.log(2)), 4))  # => 22.49 1.1774
```

La aproximación se equivoca en menos de un punto con 23 personas, y dice algo que la fórmula exacta esconde: la probabilidad llega a 1/2 cuando n²/(2m) ≈ ln 2, es decir, con **n ≈ 1,1774·√m**. El número de elementos para que aparezcan colisiones no crece como m, sino como su **raíz cuadrada**. Con 365 días, unas 22,5 personas. Con un millón de casillas, unas 1177 claves, y por eso la tabla hash de *Estructuras de datos y algoritmos* tenía un 39 % de colisión con solo mil.

![Gráfica de la probabilidad de que al menos dos de n personas cumplan años el mismo día, con n de 0 a 80 en el eje horizontal y la probabilidad de 0 a 1 en el vertical. La curva exacta, en azul, empieza plana, sube en forma de S y pasa por 0,507 en n = 23, marcado con un punto y unas guías discontinuas; a partir de n = 60 está casi en 1. La aproximación 1 − e^(−n(n−1)/730), en amarillo discontinuo, va casi pegada a la exacta, ligeramente por debajo (menos de un punto de diferencia en todo el recorrido). Una línea horizontal fina marca la probabilidad 0,5.](figures/02-prob-birthday.svg "El problema del cumpleaños: la probabilidad exacta y su aproximación exponencial; 23 personas bastan para pasar del 50 %")

`math.expm1(x)` calcula eˣ − 1 sin restar dos números casi iguales; con probabilidades pequeñas la diferencia es enorme, como se verá enseguida.

## Colisiones de identificadores

El mismo cálculo responde una pregunta que aparece en cualquier sistema distribuido: si cada objeto (una petición, un fichero subido, una fila de una tabla) recibe un identificador aleatorio de b bits, ¿cuántos objetos puedes crear antes de que dos coincidan? Ahora m = 2^b.

Un **UUID versión 4** tiene 128 bits, de los que 6 son fijos (la versión y la variante, RFC 9562) y **122 aleatorios**. La mitad de probabilidad de colisión llega con 1,1774·√(2¹²²) ≈ 2,7·10¹⁸ identificadores, y con mil millones la probabilidad es del orden de 10⁻¹⁹:

```python
m_uuid = 2**122
print(f"{1.1774 * math.sqrt(m_uuid):.2e}")  # => 2.71e+18
n = 10**9
print(f"{p_aprox(n, m_uuid):.2e}")  # => 9.40e-20
print(1 - (1 - 1 / m_uuid) ** (n * (n - 1) // 2))  # => 0.0
```

La tercera línea es la misma aproximación escrita de forma ingenua, y da exactamente 0. El motivo es la coma flotante (capítulo 3 de *Cómo funciona un ordenador*): 1/2¹²² es menor que la mitad de la distancia entre 1 y el siguiente `float` (2⁻⁵³), así que 1 − 1/2¹²² se redondea a 1, y 1 elevado a lo que sea es 1. `math.expm1` (y su pareja `math.log1p`) existen para esto: calculan eˣ − 1 y ln(1 + x) con todas las cifras aunque x sea diminuto. Cuando una probabilidad es pequeña, calcúlala directamente, nunca como 1 menos algo casi igual a 1.

Con identificadores más cortos la historia cambia. Git abrevia los *hash* de los commits a 7 cifras hexadecimales, 28 bits: con unas 19.000 confirmaciones ya hay un 50 % de que dos abreviaturas coincidan, y por eso Git alarga la abreviatura automáticamente en los repositorios grandes y avisa cuando una es ambigua (tiene que ser única entre todos los objetos, no solo entre los commits). Un identificador de 32 bits (un `int` aleatorio) choca con un 50 % hacia los 77.000 objetos. La regla de la raíz cuadrada dice que **para tener colisiones con n objetos basta con unos 2·log₂ n bits**, y que para no tenerlas hace falta bastante más que eso.

![Gráfica en escala logarítmica en los dos ejes del número de identificadores aleatorios que se pueden generar antes de alcanzar una probabilidad de colisión dada, frente al número de bits del identificador, de 16 a 128. Hay tres rectas paralelas, para probabilidades de colisión de 0,5 (arriba), 10⁻⁶ y 10⁻¹² (abajo); cada 2 bits más multiplican por 2 el número de identificadores. Marcas verticales señalan dos casos: 28 bits (la abreviatura de 7 cifras de Git), donde la recta del 50 % está en unos 19.000 identificadores, y 122 bits (UUID versión 4), donde está en unos 2,7·10¹⁸ y la de 10⁻¹² en unos 3,3·10¹².](figures/02-prob-collision-bits.svg "Cuántos identificadores aleatorios caben antes de una colisión: crecen como la raíz cuadrada del número de valores posibles")

Fíjate en lo que **no** dice este cálculo. Supone que los identificadores son de verdad uniformes e independientes. Un UUID generado con un generador mal sembrado (dos contenedores arrancados desde la misma imagen con la misma semilla, por ejemplo) se repite con probabilidad 1, no 10⁻¹⁹. La probabilidad del cumpleaños es la del caso ideal; los fallos reales vienen de romper sus hipótesis (capítulo 6).

## Con el ordenador

Diseñas el identificador de los eventos de un sistema que guardará 10¹⁰ eventos a lo largo de su vida (mil millones al año durante diez años). Quieres que la probabilidad de que dos eventos compartan identificador sea menor que 10⁻⁹. ¿Cuántos bits aleatorios necesitas? Despejando de la aproximación, P ≈ n²/(2·2^b) para P pequeña, así que 2^b ≥ n²/(2P) y b ≥ log₂(n²/(2P)). Comprobado con la aproximación entera, sin restas peligrosas:

```python
EVENTOS = 10**10
P_MAX = 1e-9
bits = math.ceil(math.log2(EVENTOS**2 / (2 * P_MAX)))
print(bits, f"{p_aprox(EVENTOS, 2**bits):.2e}", f"{p_aprox(EVENTOS, 2 ** (bits - 1)):.2e}")  # => 96 6.31e-10 1.26e-09
print(p_aprox(EVENTOS, 2**64) > 0.9)  # => True
```

Con 96 bits la probabilidad es 6,3·10⁻¹⁰; con 95 ya pasa del límite. Un identificador aleatorio de 64 bits (un `BIGINT` de base de datos) es completamente insuficiente para este volumen: la colisión es casi segura (más del 90 %). Un UUID versión 4, con 122 bits, deja un margen de 2²⁶ ≈ 7·10⁷ sobre lo pedido. Esta cuenta es la que justifica los 122 bits de los UUID y los 128 de muchos *tokens*: la paradoja del cumpleaños se come la mitad de los bits.

La comprobación por simulación no es posible con 96 bits (habría que generar 10¹⁰ identificadores muchas veces), pero sí con un modelo a escala que tenga la misma n²/(2m). Con m = 2²⁰ casillas y n = 512 objetos, n²/(2m) = 1/8:

```python
def colision_simulada(n, m, rng):
    vistos = set()
    for _ in range(n):
        x = rng.getrandbits(m.bit_length() - 1)
        if x in vistos:
            return True
        vistos.add(x)
    return False


rng = random.Random(2026)
N = 4000
m, n = 2**20, 512
sim = sum(colision_simulada(n, m, rng) for _ in range(N)) / N
exacta = float(p_coincidencia(n, m))
error = math.sqrt(exacta * (1 - exacta) / N)
print(round(exacta, 4), round(p_aprox(n, m), 4), abs(sim - exacta) < 3 * error)  # => 0.1173 0.1173 True
```

La exacta y la aproximación coinciden en cuatro cifras (n es mucho menor que m) y la simulación cae dentro de tres errores típicos de las dos. Escalar el problema manteniendo el parámetro que importa, n²/(2m), es una técnica general para comprobar cálculos sobre sucesos demasiado raros para simularlos directamente; el capítulo 11 enseña otra, el muestreo por importancia.

## Resumen

- **Principio de multiplicación**: una elección en pasos con n₁, n₂, … opciones (para cada elección anterior) tiene n₁·n₂·… resultados. `itertools.product` los genera.
- **Variaciones** (con orden, sin repetición): V(n, k) = n!/(n − k)!, `math.perm`. **Permutaciones**: n!. **Combinaciones** (sin orden): C(n, k) = n!/(k!·(n − k)!), `math.comb`. Comprueba siempre una fórmula con fuerza bruta en un caso pequeño.
- Los coeficientes binomiales cumplen C(n, k) = C(n, n − k), la identidad de Pascal y Σ C(n, k) = 2ⁿ, y son los coeficientes de (a + b)ⁿ.
- **Contar mal**: decide si el espacio tiene orden y cuenta todo en ese espacio; un método que puede llegar al mismo resultado por dos caminos cuenta de más («elige el as y luego otra carta»).
- **Regla del complemento**: P(al menos uno) = 1 − P(ninguno). Convierte uniones con solapes en intersecciones fáciles.
- **Cumpleaños**: P(coincidencia) = 1 − V(m, n)/mⁿ ≈ 1 − e^(−n(n−1)/(2m)); el 50 % llega con n ≈ 1,1774·√m. Las colisiones aparecen con la raíz cuadrada del número de valores posibles.
- Un identificador aleatorio necesita unos 2·log₂ n bits solo para empezar a chocar; los 122 bits de un UUID v4 dan margen para 10¹⁰ objetos con probabilidad de colisión de 10⁻¹⁹ o menos, si el generador está bien sembrado.
- Las probabilidades pequeñas se calculan con `math.expm1` y `math.log1p`, nunca como 1 menos un número casi igual a 1.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Cuántas manos de póker (5 cartas de 52) tienen exactamente una pareja (dos cartas del mismo valor y las otras tres de valores distintos entre sí y del de la pareja)? Cuéntalo con el principio de multiplicación y compruébalo por fuerza bruta.</summary>

La cuenta, paso a paso, sin orden en ninguna parte: elige el valor de la pareja (13 formas) y sus dos palos (C(4, 2) = 6); elige los tres valores de las cartas sueltas entre los 12 restantes, **sin orden** (C(12, 3) = 220), y un palo para cada una (4³ = 64). El error típico aquí es elegir las tres cartas sueltas con orden (12·11·10), que cuenta cada mano 3! = 6 veces.

```python
pareja = 13 * math.comb(4, 2) * math.comb(12, 3) * 4**3
print(pareja, round(pareja / math.comb(52, 5), 4))  # => 1098240 0.4226


def una_pareja(mano):
    return sorted(Counter(v for v, _ in mano).values()) == [1, 1, 1, 2]


print(sum(una_pareja(m) for m in combinations(baraja, 5)) == pareja)  # => True
```

La fuerza bruta recorre las 2.598.960 manos posibles (tarda unos segundos) y confirma 1.098.240: un 42 % de las manos tiene exactamente una pareja. El criterio de `una_pareja` es el enunciado tal cual: los valores aparecen con multiplicidades 2, 1, 1, 1.
</details>

<details class="ej" markdown="1">
<summary>2. En un grupo de n personas, ¿cuántas hacen falta para que haya al menos un 50 % de probabilidad de que alguien cumpla años el mismo día que tú (no que dos cualesquiera coincidan)? Compáralo con las 23 del cumpleaños y explica la diferencia.</summary>

Ahora el suceso es que alguna de las n personas cumpla años un día concreto, el tuyo. Por el complemento, ninguna lo cumple con probabilidad (364/365)ⁿ (cada persona lo evita con probabilidad 364/365, independientemente de las demás):

```python
n_tuyo = next(n for n in range(1, 1000) if 1 - Fraction(364, 365) ** n >= Fraction(1, 2))
print(n_tuyo, round(365 * math.log(2), 1))  # => 253 253.0
```

Hacen falta 253 personas, once veces más que 23. En el problema del cumpleaños compiten todas las parejas, C(n, 2), que crecen como n²; aquí solo cuentan las n parejas que te incluyen a ti, que crecen como n. Por eso la solución es lineal en m (unas 0,693·m, porque (1 − 1/m)ⁿ ≈ e^(−n/m) = 1/2 da n = m·ln 2) y no proporcional a √m. La confusión entre las dos preguntas es lo que hace que la del cumpleaños parezca paradójica. En términos de seguridad, es la diferencia entre encontrar **una colisión cualquiera** de una función hash (cuesta unas 2^(b/2) pruebas) y encontrar otra entrada con **el mismo hash que una dada** (segunda preimagen: unas 2^b).
</details>

<details class="ej" markdown="1">
<summary>3. Los móviles modernos usan en cada red wifi una dirección MAC aleatoria, con 46 bits libres (los otros 2 marcan la dirección como local y de un solo destino). En una red de un recinto con 1000 dispositivos conectados, ¿qué probabilidad hay de que dos tengan la misma MAC? ¿Y en una red de un campus con 100.000? ¿Hace falta que el protocolo se preocupe?</summary>

Es el cumpleaños con m = 2⁴⁶ y la aproximación es excelente (n mucho menor que m):

```python
m_mac = 2**46
for n in (1000, 100_000):
    print(n, f"{p_aprox(n, m_mac):.1e}")
```

```text
1000 7.1e-09
100000 7.1e-05
```

Con mil dispositivos, unas siete probabilidades entre mil millones; con cien mil, siete entre cien mil. La segunda no es despreciable si piensas en todas las redes de ese tamaño que existen y en que cada dispositivo cambia de MAC a menudo: alguna colisión ocurrirá en algún sitio. Pero solo importa dentro del mismo dominio de difusión (la misma red de nivel 2, capítulo 2 de *Redes*), que rara vez tiene cien mil equipos, y una colisión produce un fallo de conexión que se resuelve al reconectar con otra MAC aleatoria. Es un ejemplo de la decisión de diseño habitual: con la cuenta del cumpleaños delante, se acepta una probabilidad pequeña y se prevé una recuperación barata, en lugar de pagar el coste de coordinar las direcciones.
</details>
