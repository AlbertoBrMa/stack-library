# Voraces y divide y vencerás

Hasta aquí has estudiado algoritmos concretos: ordenar, buscar, recorrer un grafo. En esta última parte del libro cambia la pregunta. Ya no es «¿cómo se hace X?», sino «tengo un problema nuevo que no sale en ningún libro: ¿por dónde empiezo?». Para eso hay **técnicas de diseño**, formas de atacar un problema que se repiten una y otra vez. Este capítulo presenta dos: la **voraz**, que en cada paso coge lo que mejor pinta ahora y no se arrepiente nunca, y **divide y vencerás**, que parte el problema en trozos más pequeños del mismo tipo.

Ya las has usado sin llamarlas así: Dijkstra y Prim son voraces (capítulos 20 y 21), y mergesort y quicksort son divide y vencerás (capítulo 11). Al terminar este capítulo sabrás cuándo una estrategia voraz da la respuesta óptima y cuándo da una que solo lo parece, cómo se **demuestra** que es correcta con el argumento de intercambio, cómo se construyen los códigos de Huffman que comprimen tus respuestas HTTP y por qué Python multiplica enteros enormes más deprisa de lo que permite el método del colegio.

## La estrategia voraz: decidir sin mirar atrás

Un algoritmo **voraz** (*greedy*) construye la solución paso a paso y, en cada paso, toma la opción que parece mejor en ese momento según una regla sencilla. No prueba alternativas ni deshace decisiones. Es rápido y fácil de escribir; su problema es que lo que parece mejor ahora no siempre lleva a lo mejor al final.

El ejemplo de siempre es dar el cambio con el mínimo de monedas. Con euros, lo natural es ir de la moneda mayor a la menor y usar cada una mientras quepa:

```python
def cambio_voraz(cantidad, monedas):
    usadas = []
    for m in sorted(monedas, reverse=True):
        while cantidad >= m:
            cantidad -= m
            usadas.append(m)
    return usadas

EUROS = [1, 2, 5, 10, 20, 50, 100, 200]          # en céntimos
print(cambio_voraz(289, EUROS))  # => [200, 50, 20, 10, 5, 2, 2]
```

Siete monedas para 2,89 €, y no hay forma de hacerlo con menos. Pero la regla no es una ley de la naturaleza: depende de las monedas. Con un sistema inventado de monedas de 1, 3 y 4:

```python
print(cambio_voraz(6, [1, 3, 4]))  # => [4, 1, 1]
```

Tres monedas, cuando 3 + 3 son dos. El voraz cogió el 4 porque era lo más grande que cabía, y esa decisión le obligó a rellenar con unos. Para estar seguros, una búsqueda exhaustiva que prueba primero con una moneda, luego con dos, y así hasta encontrar una combinación que sume la cantidad:

```python
from itertools import combinations_with_replacement

def cambio_exhaustivo(cantidad, monedas):
    for n in range(1, cantidad + 1):
        for combo in combinations_with_replacement(monedas, n):
            if sum(combo) == cantidad:
                return list(combo)

print(cambio_exhaustivo(6, [1, 3, 4]))  # => [3, 3]
```

Esto no es una curiosidad de examen. El sistema británico anterior a 1971 tenía monedas de 1, 3, 6, 12, 24 y 30 peniques, y el voraz daba 48 peniques como 30 + 12 + 6, cuando dos florines (24 + 24) bastaban:

```python
LIBRA_ANTIGUA = [1, 3, 6, 12, 24, 30]
print(cambio_voraz(48, LIBRA_ANTIGUA))  # => [30, 12, 6]
print(cambio_exhaustivo(48, LIBRA_ANTIGUA))  # => [24, 24]
```

## Cuándo funciona un voraz

Un sistema de monedas en el que el voraz siempre acierta se llama **canónico**. El euro y el dólar lo son; el de 1, 3 y 4 no. ¿Cómo se sabe sin probar todas las cantidades del universo? Hay un resultado que lo hace manejable (Kozen y Zaks, 1994): si el voraz falla en alguna cantidad, falla en alguna **menor que la suma de las dos monedas mayores**. Basta comparar el voraz con el óptimo hasta ese límite. El óptimo para todas las cantidades lo calcula una tabla, una idea que el capítulo 25 desarrolla a fondo; aquí basta con leerla así: la mejor forma de pagar `x` es una moneda `m` más la mejor forma de pagar `x - m`.

```python
def primer_fallo(monedas):
    limite = sorted(monedas)[-1] + sorted(monedas)[-2]
    mejor = [0] + [None] * limite          # mejor[x] = mínimo de monedas para x
    for x in range(1, limite):
        mejor[x] = min(mejor[x - m] + 1 for m in monedas if m <= x)
        if len(cambio_voraz(x, monedas)) != mejor[x]:
            return x
    return None

print(primer_fallo(EUROS), primer_fallo([1, 5, 10, 25]))  # => None None
print(primer_fallo([1, 3, 4]), primer_fallo(LIBRA_ANTIGUA))  # => 6 48
```

Lo que tiene que cumplir un problema para que un voraz sea correcto se resume en dos propiedades:

1. **Elección voraz**: existe una solución óptima que empieza por la decisión que toma el voraz. No hace falta que todas las óptimas empiecen así; basta con una.
2. **Subestructura óptima**: después de esa decisión, lo que queda es un problema del mismo tipo, más pequeño, y una solución óptima del total contiene una solución óptima de lo que queda.

La segunda la cumplen casi todos los problemas de optimización razonables (también la comparte la programación dinámica). La primera es la delicada, y es la que hay que **demostrar**. Las pruebas con ejemplos no bastan: el sistema británico funciona bien con todas las cantidades por debajo de 48.

## Planificación de intervalos

Un problema que sí admite voraz, y que aparece disfrazado en muchos sitios: tienes una sala y una lista de reuniones, cada una con hora de inicio y de fin. ¿Cuántas puedes meter como máximo sin que se solapen? Es el mismo problema que elegir qué trabajos de duración fija ejecuta un recurso exclusivo (una licencia, una GPU, un *lock*) para atender al máximo de peticiones.

Hay varias reglas voraces que suenan razonables:

- la reunión **más corta** primero (deja más hueco libre);
- la que **empieza antes** primero (aprovecha la mañana);
- la que **menos choca** con las demás primero;
- la que **termina antes** primero.

Las tres primeras fallan. Con `[(0, 5), (4, 7), (6, 11)]`, la más corta es `(4, 7)` y choca con las otras dos: se queda con una, cuando `(0, 5)` y `(6, 11)` caben juntas. Con `[(0, 10), (1, 2), (3, 4)]`, la que empieza antes ocupa todo el día. La cuarta regla, la de terminar antes, es la buena:

```python
def max_reuniones(intervalos):
    elegidas, libre_desde = [], float("-inf")
    for ini, fin in sorted(intervalos, key=lambda iv: iv[1]):   # por hora de fin
        if ini >= libre_desde:
            elegidas.append((ini, fin))
            libre_desde = fin
    return elegidas

REUNIONES = [(1, 4), (3, 5), (0, 6), (5, 7), (3, 9), (5, 9),
             (6, 10), (8, 11), (8, 12), (2, 14), (12, 16)]
print(max_reuniones(REUNIONES))  # => [(1, 4), (5, 7), (8, 11), (12, 16)]
```

![Diagrama de once intervalos dibujados como barras horizontales sobre un eje de tiempo de 0 a 16, ordenados por hora de fin: (1, 4), (3, 5), (0, 6), (5, 7), (3, 9), (5, 9), (6, 10), (8, 11), (8, 12), (2, 14) y (12, 16). Están destacados en azul los cuatro que elige el voraz: (1, 4), (5, 7), (8, 11) y (12, 16); los demás salen en gris porque empiezan antes de que termine el último elegido. Una línea discontinua vertical marca el fin de cada intervalo elegido.](figures/24-interval-scheduling.svg "Elegir siempre la reunión que termina antes deja la sala libre lo antes posible")

El coste es el de ordenar, O(n log n), más una pasada lineal. Para convencerte de que las otras reglas no son casos raros, compáralas con la respuesta exacta, que para ocho reuniones se puede sacar probando los 2⁸ = 256 subconjuntos:

```python
import random
from itertools import combinations

def solapan(a, b):
    return a[0] < b[1] and b[0] < a[1]

def compatibles(sub):
    return all(not solapan(a, b) for a, b in combinations(sub, 2))

def optimo(ivs):
    return max(len(s) for r in range(len(ivs) + 1)
               for s in combinations(ivs, r) if compatibles(s))

def voraz_con(ivs, clave):
    elegidas = []
    for iv in sorted(ivs, key=clave):
        if all(not solapan(iv, e) for e in elegidas):
            elegidas.append(iv)
    return len(elegidas)

reglas = {"más corta": lambda iv: iv[1] - iv[0], "empieza antes": lambda iv: iv[0],
          "termina antes": lambda iv: iv[1]}
rng = random.Random(24)
aciertos = dict.fromkeys(reglas, 0)
for _ in range(300):
    ivs = [(s, s + rng.randint(1, 6)) for s in (rng.randint(0, 15) for _ in range(8))]
    mejor = optimo(ivs)
    for nombre, clave in reglas.items():
        aciertos[nombre] += voraz_con(ivs, clave) == mejor
print(aciertos)  # => {'más corta': 281, 'empieza antes': 198, 'termina antes': 300}
```

La regla de la más corta acierta en 281 de 300 casos, más del 93 %, y eso es lo peligroso: pasaría muchas pruebas a mano. Un voraz sin demostración es un candidato, no un algoritmo.

## El argumento de intercambio

La forma estándar de demostrar que un voraz es correcto es el **argumento de intercambio**: tomas una solución óptima cualquiera, la comparas con la del voraz y demuestras que puedes cambiar la óptima, pieza a pieza, para que se parezca a la voraz **sin empeorarla**. Si siempre se puede, la voraz es tan buena como la óptima.

Para las reuniones, llama `g₁, g₂, …, g_k` a las que elige el voraz y `o₁, o₂, …, o_m` a las de una solución óptima, las dos ordenadas por hora de fin. Hay que ver que k = m.

1. **El primer paso.** `g₁` es la reunión que termina antes de todas, así que `fin(g₁) ≤ fin(o₁)`. Cambia `o₁` por `g₁` en la óptima. ¿Sigue siendo válida? `g₁` termina no más tarde que `o₁`, así que tampoco choca con `o₂`, que empezaba después de que acabara `o₁`. La solución sigue teniendo m reuniones: sigue siendo óptima, y ahora empieza como la voraz.
2. **El resto, por inducción** (la del capítulo 2). Supón que las primeras `i` reuniones de la óptima ya coinciden con las del voraz. La reunión `o_{i+1}` empieza después de `fin(g_i)`, así que era una candidata cuando el voraz eligió `g_{i+1}`, y el voraz se quedó con la que terminaba antes: `fin(g_{i+1}) ≤ fin(o_{i+1})`. El mismo cambio vale.
3. **No sobra nada.** Si m > k, tras k cambios la óptima tendría una reunión `o_{k+1}` que empieza después de `fin(g_k)`. Pero entonces el voraz la habría visto libre y la habría cogido. Contradicción: m = k.

La idea de fondo, que se repite en todas estas pruebas, es que **el voraz «va por delante»**: después de i pasos, ha dejado el recurso libre al menos tan pronto como cualquier otra solución. Fíjate en dónde falla la regla de la más corta: el paso 1 no se sostiene, porque la reunión más corta puede terminar más tarde que `o₁` y chocar con `o₂`.

## Variante: ¿cuántas salas hacen falta?

Cambia la pregunta: hay que celebrar **todas** las reuniones; ¿cuántas salas necesitas como mínimo? Es lo mismo que preguntar cuántos *workers* hacen falta para atender unos trabajos con hora fija sin retrasar ninguno. El voraz natural recorre las reuniones por hora de inicio y mete cada una en una sala que ya esté libre o, si no hay, abre una nueva. Para saber en O(log n) qué sala se libera antes, las horas de fin van en un montículo (capítulo 15):

```python
import heapq

def salas_necesarias(intervalos):
    libres_en = []                       # montículo: cuándo queda libre cada sala
    for ini, fin in sorted(intervalos):  # por hora de inicio
        if libres_en and libres_en[0] <= ini:
            heapq.heapreplace(libres_en, fin)   # reutiliza la que se libera antes
        else:
            heapq.heappush(libres_en, fin)      # abre una sala
    return len(libres_en)

print(salas_necesarias(REUNIONES))  # => 6
```

Esta vez la demostración es todavía más corta y no necesita intercambio: si el algoritmo abre la sala número `s` al llegar una reunión que empieza a la hora `t`, es porque las `s - 1` salas abiertas están ocupadas a esa hora. Hay `s` reuniones que se solapan en el instante `t`, y ninguna solución puede meterlas en menos de `s` salas. El voraz alcanza una **cota inferior** y, por tanto, es óptimo. Es otra forma habitual de demostrar un voraz: encontrar un número que ninguna solución puede mejorar y comprobar que el voraz lo alcanza.

## Códigos de Huffman

Un fichero de texto guarda cada carácter con el mismo número de bits. Si unos caracteres aparecen mucho más que otros, eso desperdicia espacio: sería mejor dar códigos cortos a los frecuentes y largos a los raros, como hace el Morse con la `E` (un punto). El problema es descodificar: si `a` fuera `0` y `b` fuera `01`, al leer `01` no sabrías si es `b` o `a` seguida de otra cosa. La solución es exigir un **código prefijo**: ningún código es el principio de otro. Entonces basta con leer bits hasta que lo leído coincida con un código.

Un código prefijo es un árbol binario: cada símbolo es una hoja, ir a la izquierda es un `0` y a la derecha un `1`, y el código de un símbolo es el camino desde la raíz. La longitud de un código es la profundidad de su hoja, y el tamaño del mensaje es la suma de frecuencia × profundidad. La pregunta es qué árbol la minimiza.

David Huffman encontró en 1952 el voraz que lo hace: mete todos los símbolos en una cola de prioridad por frecuencia; saca los dos **menos** frecuentes, cuélgalos de un nodo nuevo cuya frecuencia es la suma y vuelve a meterlo; repite hasta que solo quede uno, que es la raíz.

```python
import heapq
from collections import Counter

def huffman(frecuencias):
    # (frecuencia, desempate, nodo): el contador evita comparar nodos y fija el orden
    cola = [(f, i, s) for i, (s, f) in enumerate(sorted(frecuencias.items()))]
    heapq.heapify(cola)
    siguiente = len(cola)
    while len(cola) > 1:
        f1, _, izq = heapq.heappop(cola)
        f2, _, der = heapq.heappop(cola)
        heapq.heappush(cola, (f1 + f2, siguiente, (izq, der)))
        siguiente += 1
    codigos = {}
    def recorrer(nodo, camino):
        if isinstance(nodo, tuple):            # nodo interno: (izquierdo, derecho)
            recorrer(nodo[0], camino + "0")
            recorrer(nodo[1], camino + "1")
        else:
            codigos[nodo] = camino or "0"      # un único símbolo: código "0"
    recorrer(cola[0][2], "")
    return codigos

texto = "abracadabra"
frec = Counter(texto)
codigos = huffman(frec)
print(sorted(frec.items()))  # => [('a', 5), ('b', 2), ('c', 1), ('d', 1), ('r', 2)]
print(dict(sorted(codigos.items())))  # => {'a': '0', 'b': '110', 'c': '100', 'd': '101', 'r': '111'}
```

![Árbol de Huffman de la palabra abracadabra. La raíz tiene frecuencia 11. Su hijo izquierdo, por la arista 0, es la hoja a con frecuencia 5. Su hijo derecho, por la arista 1, es un nodo de frecuencia 6, que tiene a la izquierda (arista 0) un nodo de frecuencia 2 con las hojas c (1) por 0 y d (1) por 1, y a la derecha (arista 1) un nodo de frecuencia 4 con las hojas b (2) por 0 y r (2) por 1. Los códigos resultantes son a = 0, c = 100, d = 101, b = 110 y r = 111.](figures/24-huffman-tree.svg "El árbol de Huffman de «abracadabra»: el símbolo más frecuente queda a un bit de la raíz")

La `a`, que es casi la mitad del texto, se queda con un solo bit. Comprueba el ahorro y que el código prefijo se descodifica sin separadores:

```python
bits = "".join(codigos[c] for c in texto)
print(len(bits), len(texto) * 8, len(texto) * 3)  # => 23 88 33

def descodificar(bits, codigos):
    inverso = {c: s for s, c in codigos.items()}
    salida, actual = [], ""
    for b in bits:
        actual += b
        if actual in inverso:              # prefijo: la primera coincidencia es la buena
            salida.append(inverso[actual])
            actual = ""
    return "".join(salida)

print(descodificar(bits, codigos))  # => abracadabra
```

23 bits frente a 88 en ASCII, y frente a 33 de un código fijo de 3 bits (el mínimo para cinco símbolos). La demostración vuelve a ser un intercambio: en algún árbol óptimo, los dos símbolos menos frecuentes son hermanos en el nivel más profundo (si no lo fueran, cambiarlos por los que estén ahí no aumenta el coste, porque estarías bajando símbolos menos frecuentes y subiendo otros más frecuentes). Fusionarlos en un símbolo cuya frecuencia es la suma deja un problema del mismo tipo con un símbolo menos, y esa es la subestructura óptima.

Huffman está en todas partes, aunque no lo veas. **DEFLATE** (RFC 1951), el formato de gzip, zlib, los ZIP y los PNG, primero sustituye las repeticiones por referencias hacia atrás (LZ77) y luego codifica el resultado con códigos de Huffman. Cuando FastAPI sirve una respuesta con `Content-Encoding: gzip`, es esto. Las cabeceras de HTTP/2 usan una tabla de Huffman fija dentro de HPACK (capítulo 20 de *Redes*), y JPEG codifica sus coeficientes con Huffman. Dos límites que conviene conocer: Huffman es óptimo entre los códigos que asignan **un número entero de bits** a cada símbolo, y por eso los compresores modernos (zstd, por ejemplo) usan también codificación aritmética o ANS, que puede gastar fracciones de bit; y el árbol hay que mandarlo junto con los datos, así que para textos cortos no compensa.

## Divide y vencerás

La segunda técnica la conoces del capítulo 4 y del 11. Tiene tres pasos:

1. **Dividir** el problema en subproblemas del mismo tipo y más pequeños.
2. **Vencer** cada subproblema, de forma recursiva (o directamente, si es lo bastante pequeño).
3. **Combinar** las soluciones de los subproblemas en la del problema.

Mergesort divide la lista en dos mitades, ordena cada una y las fusiona en tiempo lineal: T(n) = 2T(n/2) + O(n), que el teorema maestro del capítulo 4 convierte en O(n log n). La fuerza de la técnica está en esa recurrencia: si dividir y combinar es barato, el trabajo se reparte en log n niveles en lugar de crecer como n². Su debilidad es que, si los subproblemas se **repiten**, divide y vencerás los resuelve una y otra vez; ese caso es el de la programación dinámica del capítulo 25.

Los dos ejemplos que siguen enseñan dos trucos distintos. Karatsuba no ahorra dividiendo, sino **haciendo menos subproblemas** de los que parece que hacen falta. El par más cercano demuestra que el paso de combinar, que parece cuadrático, se puede hacer lineal con un argumento geométrico.

## Karatsuba: multiplicar con tres productos en lugar de cuatro

Multiplicar dos números de n cifras como en el colegio cuesta n² productos de una cifra: cada cifra de uno por cada cifra del otro. Durante siglos se dio por hecho que no había otro modo. En 1960, Kolmogórov propuso en un seminario de Moscú que n² era el mínimo, y una semana después un estudiante, Anatoli Karatsuba, le enseñó que no.

Parte cada número en dos mitades de m cifras: x = x₁·10ᵐ + x₀ e y = y₁·10ᵐ + y₀. Entonces:

```text
x·y = x₁y₁·10²ᵐ + (x₁y₀ + x₀y₁)·10ᵐ + x₀y₀
```

Son cuatro productos de la mitad de tamaño: T(n) = 4T(n/2) + O(n), que vuelve a dar n². No se ha ganado nada. El truco de Karatsuba es obtener el término del medio con **un** producto en lugar de dos:

```text
(x₁ + x₀)(y₁ + y₀) = x₁y₁ + (x₁y₀ + x₀y₁) + x₀y₀
x₁y₀ + x₀y₁ = (x₁ + x₀)(y₁ + y₀) − x₁y₁ − x₀y₀
```

`x₁y₁` y `x₀y₀` ya hacía falta calcularlos, así que bastan **tres** productos y unas cuantas sumas, que son lineales. La recurrencia es T(n) = 3T(n/2) + O(n). Con el árbol de recursión del capítulo 4: en el nivel i hay 3ⁱ subproblemas de tamaño n/2ⁱ, y hay log n niveles, así que las hojas son 3^(log n) = n^(log 3) ≈ n^1,585. Dominan las hojas, y ese es el coste.

Para comprobarlo sin tiempos, cuenta los productos de una cifra. La versión que sigue para la recursión cuando uno de los factores tiene una sola cifra y cuenta ese caso como el colegio, cifra por cifra:

```python
productos = 0

def cifras(x):
    return len(str(x))

def karatsuba(x, y):
    global productos
    if x < 10 or y < 10:
        productos += cifras(x) * cifras(y)    # el caso base, a mano
        return x * y
    m = max(cifras(x), cifras(y)) // 2
    p = 10 ** m
    x1, x0 = divmod(x, p)
    y1, y0 = divmod(y, p)
    alto = karatsuba(x1, y1)
    bajo = karatsuba(x0, y0)
    medio = karatsuba(x1 + x0, y1 + y0) - alto - bajo
    return alto * p * p + medio * p + bajo

def contar(n, rng):
    global productos
    x = rng.randrange(10 ** (n - 1), 10 ** n)
    y = rng.randrange(10 ** (n - 1), 10 ** n)
    productos = 0
    assert karatsuba(x, y) == x * y
    return productos

rng = random.Random(7)
tamanos = [16, 64, 256, 1024]
print([n * n for n in tamanos])  # => [256, 4096, 65536, 1048576]
print([contar(n, rng) for n in tamanos])  # => [137, 1220, 11086, 99430]
```

Al multiplicar n por 4, el método del colegio multiplica el trabajo por 16, y Karatsuba por algo menos de 9: 4^1,585 ≈ 9. Con 1024 cifras hace diez veces menos productos de una cifra. El cociente no es exactamente 9 porque las sumas `x1 + x0` a veces tienen una cifra más que las mitades y porque la recursión se para en una cifra, pero se acerca:

```python
print(round(99430 / 11086, 2), round(4 ** 1.585, 2))  # => 8.97 9.0
```

Esta versión en Python es una demostración: en la práctica, una Karatsuba escrita en Python es muchísimo más lenta que el `*` de los enteros. Lo interesante es que **CPython hace exactamente esto** por dentro. Sus enteros se guardan en «dígitos» de 30 bits (`sys.int_info.bits_per_digit`), y `Objects/longobject.c` multiplica con el método del colegio hasta 70 dígitos (`KARATSUBA_CUTOFF`, unos 2100 bits o 630 cifras decimales) y con Karatsuba por encima; para elevar al cuadrado, el umbral es el doble. Por debajo del umbral, las sumas y la recursión cuestan más de lo que ahorran: es la lección de constantes del capítulo 3. Se ve midiendo el `*` de CPython 3.14 al doblar el tamaño de los factores (en la máquina del autor, la mejor de siete repeticiones de cinco productos; la máquina estaba cargada, así que fíjate en los cocientes):

```text
bits        tiempo por producto   cociente con la fila anterior
  100 000          1,2 ms
  200 000          3,5 ms                3,05
  400 000         10,7 ms                3,03
  800 000         32,3 ms                3,02
1 600 000         96,9 ms                3,00
```

Doblar el tamaño triplica el tiempo, que es justo lo que dice T(n) = 3T(n/2): 2^1,585 = 3. Con el método del colegio se cuadruplicaría.

![Gráfica con ejes logarítmicos. En horizontal, el número de cifras n de 16 a 1024; en vertical, los productos de una cifra, de 100 a más de un millón. Una recta, la del método del colegio, sube con pendiente 2 y pasa por 256, 4096, 65 536 y 1 048 576. Otra, la de Karatsuba, sube con pendiente de aproximadamente 1,585 y pasa por los valores contados 137, 1220, 11 086 y 99 430, marcados con puntos. La separación entre las dos crece con n.](figures/24-karatsuba-count.svg "Productos de una cifra contados: en escala logarítmica, la pendiente de cada recta es el exponente")

La idea se generaliza: Toom-Cook parte en tres o más trozos, y para números de millones de cifras se usa la transformada rápida de Fourier. Las bibliotecas como GMP (la que hay detrás de `gmpy2`) van cambiando de algoritmo según el tamaño. Hasta 2019 no se publicó un algoritmo de O(n log n), el de Harvey y van der Hoeven, que solo compensa para números astronómicos. Y la misma idea de «tres productos en vez de cuatro» es la de Strassen para multiplicar matrices: siete productos de bloques en vez de ocho.

## El par de puntos más cercano

Tienes n puntos en un plano (repartidores, antenas, coordenadas de clientes) y quieres los dos más cercanos. La fuerza bruta mira los n(n − 1)/2 pares. Divide y vencerás lo baja a O(n log n):

1. **Dividir**: ordena los puntos por x y pártelos por la mediana con una recta vertical.
2. **Vencer**: calcula la distancia mínima `d` en cada mitad, recursivamente.
3. **Combinar**: el par más cercano puede tener un punto a cada lado de la recta. Pero entonces los dos están a menos de `d` de ella: basta mirar la **franja** de anchura 2d alrededor de la recta.

Parece que la franja podría contener todos los puntos y volver a ser cuadrática. El argumento que lo evita: recorre la franja ordenada por y. Para cada punto, los que pueden estar a menos de `d` caben en un rectángulo de d × 2d por encima de él. Divide ese rectángulo en ocho cuadrados de lado d/2: en cada cuadrado hay como mucho un punto, porque dos puntos del mismo cuadrado estarían a menos de d y en el mismo lado, y `d` era la mínima de cada lado. Así que cada punto solo tiene que compararse con los **siete siguientes** de la franja. Combinar es lineal, y la recurrencia vuelve a ser la de mergesort.

![Diagrama de un conjunto de puntos en el plano partido por una recta vertical discontinua en x = 5. A cada lado, una arista azul une el par más cercano de esa mitad, a distancia d. Una franja sombreada de anchura 2d rodea la recta, desde x = 5 − d hasta x = 5 + d. Dentro de la franja hay un par de puntos, uno a cada lado de la recta, unidos por una arista amarilla más corta que d: es el par más cercano del total. Los puntos fuera de la franja salen en gris.](figures/24-closest-pair-strip.svg "El par más cercano puede cruzar la recta, pero entonces está dentro de la franja")

```python
import math

calculadas = 0

def distancia(p, q):
    global calculadas
    calculadas += 1
    return math.dist(p, q)

def cercano_fuerza_bruta(puntos):
    return min(distancia(p, q) for i, p in enumerate(puntos) for q in puntos[i + 1:])

def cercano(puntos):
    return _cercano(sorted(puntos), sorted(puntos, key=lambda p: p[1]))

def _cercano(por_x, por_y):
    if len(por_x) <= 3:
        return cercano_fuerza_bruta(por_x)
    mitad = len(por_x) // 2
    x_corte = por_x[mitad][0]
    izquierda = set(por_x[:mitad])
    d = min(_cercano(por_x[:mitad], [p for p in por_y if p in izquierda]),
            _cercano(por_x[mitad:], [p for p in por_y if p not in izquierda]))
    franja = [p for p in por_y if abs(p[0] - x_corte) < d]
    for i, p in enumerate(franja):
        for q in franja[i + 1:i + 8]:          # como mucho, los siete siguientes
            if q[1] - p[1] >= d:
                break
            d = min(d, distancia(p, q))
    return d

rng = random.Random(11)
puntos = [(rng.random(), rng.random()) for _ in range(2000)]
calculadas = 0
d_bruta = cercano_fuerza_bruta(puntos)
bruta = calculadas
calculadas = 0
d_dyv = cercano(puntos)
print(d_bruta == d_dyv, bruta, calculadas)  # => True 1999000 2307
```

Casi dos millones de distancias frente a unas 2300. La lista `por_y` ordenada por y se reparte en cada nivel en lugar de reordenarse; si la reordenaras en cada llamada, el coste subiría a O(n log² n). Es un detalle típico de divide y vencerás: **lo que se paga en cada nivel decide el resultado**, y el teorema maestro te dice cuánto puedes permitirte pagar.

## Qué técnica para qué problema

Con las dos técnicas de este capítulo y la del siguiente tienes un mapa para empezar:

| Técnica | Cuándo encaja | Qué hay que demostrar | Ejemplos |
|---|---|---|---|
| Voraz | Una regla local lleva a la solución global | La elección voraz (intercambio o cota) | Intervalos, Huffman, Dijkstra, Prim, Kruskal |
| Divide y vencerás | El problema se parte en trozos **independientes** | Que combinar es barato | Mergesort, Karatsuba, par más cercano, búsqueda binaria |
| Programación dinámica | Los subproblemas **se repiten** | La recurrencia | Mochila, distancia de edición, diff (capítulos 25 y 26) |

Una advertencia que vale para revisar código, tuyo o generado por una IA: un voraz es la solución que se le ocurre a cualquiera, y suele estar escrita con mucha seguridad. Antes de aceptarlo, pregunta qué propiedad garantiza que la decisión local no estropea el futuro. Si no hay respuesta, busca un contraejemplo pequeño con una fuerza bruta, como has hecho aquí con las monedas y las reuniones.

## Resumen

- Un algoritmo **voraz** decide en cada paso lo que parece mejor ahora y no lo deshace. Es correcto si el problema tiene **elección voraz** y **subestructura óptima**; la primera hay que demostrarla.
- El cambio de monedas voraz funciona con euros y falla con 1, 3 y 4 o con el sistema británico antiguo. Si falla, falla por debajo de la suma de las dos monedas mayores.
- En planificación de intervalos acierta la regla de **terminar antes**; la de la más corta acierta en más del 93 % de los casos aleatorios y falla en el resto: lo bastante poco como para pasar pruebas a mano.
- El **argumento de intercambio** transforma una solución óptima en la voraz sin empeorarla. La alternativa es una **cota inferior** que el voraz alcanza, como en el número de salas.
- **Huffman** construye el código prefijo óptimo fusionando los dos símbolos menos frecuentes; está dentro de DEFLATE (gzip, PNG), HPACK y JPEG.
- **Divide y vencerás** divide, resuelve recursivamente y combina; el coste lo decide la recurrencia.
- **Karatsuba** multiplica con tres productos de la mitad de tamaño: O(n^1,585). CPython lo usa por encima de 70 dígitos de 30 bits, y al doblar el tamaño el tiempo se triplica.
- El **par más cercano** se combina en tiempo lineal porque cada punto de la franja solo puede estar cerca de siete vecinos.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. En la mochila puedes llevar 10 kg. Hay un lingote de oro de 10 kg que vale 100 € y dos de plata de 6 kg que valen 66 € cada uno. ¿Qué hace el voraz que coge primero lo que más vale por kilo? ¿Y si los lingotes se pudieran cortar?</summary>

Valor por kilo: la plata vale 11 €/kg y el oro 10 €/kg. El voraz coge un lingote de plata (6 kg, 66 €) y ya no le cabe nada entero: el otro de plata pesa 6 kg y el oro 10. Se queda con 66 €, cuando llevarse el oro da 100 €. La elección voraz falla: no hay ninguna solución óptima que empiece por la plata.

Si los lingotes se pudieran cortar (la **mochila fraccionaria**), el voraz sí es óptimo: coge la plata entera (66 €) y llena los 4 kg que quedan con la otra plata (4 × 11 = 44 €), 110 € en total. El argumento de intercambio funciona: si una solución lleva un kilo de algo peor mientras queda plata fuera, cambiar ese kilo por plata no la empeora. Lo que rompe el intercambio en la versión 0/1 es que no puedes cambiar «un kilo»: los objetos van enteros. Esa versión se resuelve con programación dinámica en el capítulo 25, y en el 28 verás que en general es un problema difícil.
</details>

<details class="ej" markdown="1">
<summary>2. Tienes intervalos de tiempo en los que un servicio tuvo errores y quieres poner el mínimo número de «sondas» (instantes) de forma que cada intervalo contenga al menos una. Escribe un voraz y demuestra que es óptimo.</summary>

Ordena por hora de fin y, cada vez que encuentres un intervalo que ninguna sonda cubre, pon una sonda en **su fin**:

```python
def sondas(intervalos):
    puestas = []
    for ini, fin in sorted(intervalos, key=lambda iv: iv[1]):
        if not puestas or puestas[-1] < ini:     # la última sonda no lo cubre
            puestas.append(fin)
    return puestas

print(sondas([(1, 3), (2, 5), (4, 6), (7, 9), (8, 10)]))  # => [3, 6, 9]
```

Demostración por intercambio: la primera sonda tiene que caer dentro del intervalo que termina antes, `[a, f]`. Ponerla en `f` es lo mejor posible, porque cualquier otro intervalo termina en `f` o después, así que si empieza antes de `f` también lo cubre; moverla a la izquierda solo puede dejar de cubrir intervalos. Una solución óptima cuya primera sonda esté en `t ≤ f` se puede cambiar por una con la sonda en `f` sin perder nada. Lo que queda (los intervalos que empiezan después de `f`) es el mismo problema, más pequeño. Además, los intervalos en los que el algoritmo pone sonda son disjuntos entre sí, así que cualquier solución necesita al menos tantas sondas como ellos: es también una cota inferior.
</details>

<details class="ej" markdown="1">
<summary>3. Una cola de tareas tiene trabajos con duración y fecha límite y un solo worker. Quieres minimizar el retraso máximo (cuánto se pasa de su fecha el trabajo que más se pasa). ¿Qué orden propones? Compruébalo contra todas las permutaciones con cinco trabajos.</summary>

Ordena por **fecha límite más próxima** (*earliest deadline first*), sin dejar huecos. Llama a eso EDF. Lo intuitivo sería atender antes los más cortos, pero un trabajo corto con fecha lejana puede esperar.

```python
from itertools import permutations

def retraso_maximo(orden):
    t, peor = 0, 0
    for duracion, limite in orden:
        t += duracion
        peor = max(peor, t - limite)
    return peor

trabajos = [(3, 6), (2, 8), (1, 9), (4, 9), (3, 14)]
edf = retraso_maximo(sorted(trabajos, key=lambda tr: tr[1]))
mejor = min(retraso_maximo(p) for p in permutations(trabajos))
cortos = retraso_maximo(sorted(trabajos))
print(edf, mejor, cortos)  # => 1 1 4
```

El intercambio: supón que en un orden hay dos trabajos seguidos, `i` y después `j`, con `límite(i) > límite(j)` (una «inversión», como las del capítulo 10). Los dos juntos terminan en el mismo instante `T`, se pongan como se pongan. Antes del cambio, el segundo es `j`, con retraso `T − límite(j)`. Después del cambio, el segundo es `i`, con retraso `T − límite(i)`, que es menor porque su límite es mayor; y `j`, que ahora va primero, termina antes de `T`, así que su retraso también baja. Los demás trabajos no se mueven. Ningún retraso supera al peor de antes, y quitar inversiones una a una lleva a EDF sin empeorar nunca. Es la política que usan los planificadores de tiempo real (en Linux, `SCHED_DEADLINE`, capítulo 6 de *Sistemas operativos*) y la que te conviene en una cola de Celery cuando cada trabajo tiene un plazo.
</details>
