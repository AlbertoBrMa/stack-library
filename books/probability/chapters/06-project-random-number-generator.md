# Proyecto: un generador de números aleatorios

Todo lo simulado en los capítulos 1 a 5 sale de `rng.random()`: las placas defectuosas, los dados, el Monty Hall, las resistencias normales, las esperas exponenciales. Y `random()` no tiene nada de aleatorio. Es un algoritmo determinista que, partiendo de una semilla, calcula cada número a partir del anterior. Que sus números se **comporten** como si fueran aleatorios es una promesa que hay que poder comprobar, porque hay generadores famosos que no la cumplían, y simulaciones enteras que estaban mal por su culpa.

En este proyecto vas a construir con tus manos los generadores que han marcado la historia del tema: el **congruencial lineal** (LCG) con constantes publicadas, **RANDU**, el generador de IBM cuyos números caen en 15 planos, el **xorshift** de Marsaglia y **PCG32**, el de O'Neill. Después, las **pruebas estadísticas** que distinguen un buen generador de uno malo (χ² de frecuencias, rachas y correlación serial), y por qué no bastan. Y, por último, cómo convertir números uniformes en cualquier otra distribución: **transformada inversa**, **Box-Muller** y **aceptación-rechazo**. Repasa los capítulos 1 (semillas y error de simulación), 4 y 5 (distribuciones, función de distribución y cuantiles), y el capítulo 5 de *Cómo funciona un ordenador* para los desplazamientos y el XOR.

!!! nota "Cómo hacer este proyecto"
    Hazlo **sin IA**. Cada etapa tiene pistas plegadas: ábrelas solo si te atascas más de 15 minutos. La solución completa está al final, también plegada. Puedes preguntar dudas de conceptos con el botón de cada sección, pero escribe tú el código. Solo necesitas la biblioteca estándar (`math`, `itertools` y `random` para comparar).

## Qué vas a construir

Cada generador es una función que recibe la semilla y devuelve un **iterador infinito** de enteros (con `yield`), y una función aparte los convierte en uniformes en [0, 1). Las pruebas y las transformaciones trabajan sobre listas de uniformes, así que valen para cualquier generador:

```py
from itertools import islice

print(list(islice(pcg32(42, 54), 3)))
# [2707161783, 2068313097, 3122475824]
u = uniformes(pcg32(2026, 54), 20_000, 32)       # 20.000 uniformes de 32 bits
print(chi2_frecuencias(u, 100))                   # (estadístico, p-valor)
print(rachas(u), correlacion_serial(u))           # cerca de 0 si el generador es bueno
print(planos_randu(10_000))                       # [-5, -4, ..., 9]: 15 planos
x = exponencial(u[0], 80.0)                       # transformada inversa
z1, z2 = box_muller(u[0], u[1])                   # dos normales estándar independientes
```

## Las pruebas

Cópialas a tu archivo y llama a `comprobar` con tus funciones cuando creas que tienes una etapa terminada. Van en orden: hasta que no tengas una función, pasa otra cualquiera en su lugar y las pruebas fallarán al llegar a ella.

```python
import math
import random
from itertools import islice


def comprobar(lcg, planos_randu, xorshift32, xorshift128, pcg32, uniformes,
              chi2_frecuencias, rachas, correlacion_serial,
              exponencial, box_muller, aceptacion_rechazo):
    def primeros(generador, n):
        return list(islice(generador, n))

    # Etapa 1: congruenciales lineales
    assert primeros(lcg(65539, 0, 2**31, 1), 3) == [65539, 393225, 1769499]
    assert primeros(lcg(16807, 0, 2**31 - 1, 1), 10_000)[-1] == 1043618065
    assert len(set(primeros(lcg(5, 3, 16, 0), 16))) == 16, "periodo completo"
    assert len(set(primeros(lcg(5, 2, 16, 0), 16))) == 8, "c par: periodo a medias"

    # Etapa 2: los planos de RANDU
    assert planos_randu(10_000) == list(range(-5, 10))

    # Etapa 3: xorshift
    assert primeros(xorshift32(2463534242), 3) == [723471715, 2497366906, 2064144800]
    semillas_128 = (123456789, 362436069, 521288629, 88675123)
    assert primeros(xorshift128(*semillas_128), 3) == [3701687786, 458299110, 2500872618]
    assert all(0 < x < 2**32 for x in primeros(xorshift32(1), 1000))

    # Etapa 4: PCG32
    assert primeros(pcg32(42, 54), 6) == [0xA15C02B7, 0x7B47F409, 0xBA1D3330,
                                          0x83D2F293, 0xBFA4784B, 0xCBED606E]
    assert primeros(pcg32(42, 54), 6) != primeros(pcg32(42, 55), 6), "otra secuencia"

    # Etapa 5: pruebas estadísticas
    n = 20_000
    u = uniformes(pcg32(2026, 54), n, 32)
    assert len(u) == n and all(0 <= x < 1 for x in u)
    mersenne = random.Random(2026)
    buenos = [u, uniformes(lcg(16807, 0, 2**31 - 1, 2026), n, 31),
              uniformes(xorshift32(2026), n, 32), [mersenne.random() for _ in range(n)]]
    for v in buenos:
        estadistico, p = chi2_frecuencias(v, 100)
        assert p > 0.001 and abs(rachas(v)) < 4 and abs(correlacion_serial(v)) < 4 / math.sqrt(n)
    assert chi2_frecuencias([0.05] * 100, 10)[1] < 1e-6, "todo en la misma clase"
    bits_bajos = [(x & 1) / 2 + 0.25 for x in islice(lcg(1664525, 1013904223, 2**32, 2026), n)]
    assert rachas(bits_bajos) > 10 and correlacion_serial(bits_bajos) < -0.9
    ordenados = [k / n for k in range(n)]
    assert chi2_frecuencias(ordenados, 10)[1] > 0.99 and correlacion_serial(ordenados) > 0.99

    # Etapa 6: transformaciones
    esperas = [exponencial(x, 80.0) for x in u]
    assert abs(sum(esperas) / n - 0.0125) < 3e-4
    assert abs(sum(t > 0.025 for t in esperas) / n - math.exp(-2)) < 0.0075
    v = uniformes(pcg32(2027, 54), n, 32)
    z = [w for a, b in zip(u, v) for w in box_muller(a, b)]
    media = sum(z) / len(z)
    varianza = sum((w - media) ** 2 for w in z) / (len(z) - 1)
    assert abs(media) < 0.02 and abs(varianza - 1) < 0.03
    assert abs(sum(abs(w) < 1.96 for w in z) / len(z) - 0.95) < 0.005
    assert abs(correlacion_serial(z)) < 0.03
    fuente = iter(v)
    muestras = [aceptacion_rechazo(lambda x: 6 * x * (1 - x), 1.5, lambda: next(fuente))
                for _ in range(5000)]
    valores = [x for x, _ in muestras]
    assert abs(sum(valores) / 5000 - 0.5) < 0.015
    assert abs(sum(k for _, k in muestras) / 5000 - 1.5) < 0.05
    assert abs(sum(x < 0.25 for x in valores) / 5000 - 0.15625) < 0.015
    return "todas las pruebas superadas"
```

## Etapa 1: el generador congruencial lineal

El generador más antiguo que se sigue usando es el **congruencial lineal** (LCG, *linear congruential generator*), que D. H. Lehmer propuso en 1949. Cada número sale del anterior con una multiplicación, una suma y un resto:

x_(k+1) = (a·x_k + c) mod m

con un multiplicador a, un incremento c, un módulo m y una semilla x₀. Los números son enteros entre 0 y m − 1, y dividiendo entre m se convierten en uniformes en [0, 1). Como el siguiente número solo depende del actual y solo hay m valores posibles, la secuencia acaba repitiéndose: su **periodo** es como mucho m. Con constantes mal elegidas es mucho menor. Para c ≠ 0, el **teorema de Hull y Dobell** (1962) dice exactamente cuándo el periodo es m: c y m sin factores comunes, a − 1 divisible por todos los primos que dividen a m, y a − 1 divisible por 4 si m lo es. Con m = 16, a = 5 cumple (4 divide a 4), y c = 3 da periodo 16; c = 2 comparte el factor 2 con m y da 8.

Escribe `lcg(a, c, m, semilla)`, un generador que devuelve x₁, x₂, … (no la semilla). Con él vas a tener tres generadores con constantes publicadas:

- **MINSTD**, el «estándar mínimo» de Park y Miller (*Random number generators: good ones are hard to find*, Communications of the ACM, 1988): a = 16807 = 7⁵, c = 0 y m = 2³¹ − 1, que es primo. Con c = 0, la semilla no puede ser 0. Park y Miller daban una comprobación para quien lo programara: empezando con x₀ = 1, el número 10.000 de la secuencia tiene que ser 1043618065. Es la primera prueba de esta etapa.
- **RANDU**: a = 65539 = 2¹⁶ + 3, c = 0 y m = 2³¹. Lo distribuyó IBM en los años sesenta con la biblioteca científica de sus System/360, y se usó en muchísimos programas. Elegir a cerca de una potencia de dos hacía la multiplicación barata. Es la etapa 2.
- El LCG de 32 bits que *Numerical Recipes* presenta como generador «rápido y sucio»: a = 1664525, c = 1013904223, m = 2³². Lo usarás en la etapa 5 para ver un defecto que tienen todos los LCG con m potencia de dos.

<details class="ej" markdown="1">
<summary>Pista: un generador infinito con <code>yield</code></summary>

Una función con `yield` dentro de un `while True` devuelve un iterador que calcula el siguiente valor solo cuando se le pide. El estado (el x actual) vive en una variable local que se conserva entre llamadas. `itertools.islice(gen, n)` toma los n primeros sin construir la secuencia infinita. Calcula el nuevo x **antes** del `yield`, porque las pruebas esperan que el primer valor sea x₁, no la semilla. En Python los enteros no se desbordan, así que `(a * x + c) % m` es exacto; en C, con m = 2³², el resto sale gratis del desbordamiento de un `uint32_t`.
</details>

<details class="ej" markdown="1">
<summary>Pista: por qué c par da medio periodo con m = 16</summary>

Si a es impar y c es par, a·x + c tiene la misma paridad que x, y el resto entre 16 (un número par) también. Empezando en 0, todos los valores son pares: como mucho 8 distintos. Es el caso más sencillo de la primera condición de Hull y Dobell (c y m sin factores comunes). Pruébalo a mano con los 8 primeros valores.
</details>

## Etapa 2: RANDU y sus 15 planos

RANDU pasa sin problemas las pruebas que mirarás en la etapa 5: sus números, de uno en uno, están bien repartidos. El problema aparece al mirarlos **de tres en tres**. Como a = 2¹⁶ + 3,

a² = 2³² + 6·2¹⁶ + 9 ≡ 6·2¹⁶ + 9 = 6·(2¹⁶ + 3) − 9 = 6a − 9     (mod 2³¹)

porque 2³² es múltiplo de 2³¹. Multiplicando por x_k: x_(k+2) = a²·x_k ≡ 6·a·x_k − 9·x_k = 6·x_(k+1) − 9·x_k (mod 2³¹). Es decir, **9·x_k − 6·x_(k+1) + x_(k+2) es siempre múltiplo de 2³¹**. Pasando a uniformes, u = x/2³¹:

9·u_k − 6·u_(k+1) + u_(k+2) = un entero

Y como cada u está en (0, 1), ese entero está entre −6 y 10, sin llegar: solo puede valer de −5 a 9. Todas las ternas consecutivas (u_k, u_(k+1), u_(k+2)), vistas como puntos del cubo unidad, caen en los **15 planos** paralelos 9x − 6y + z = entero, separados una distancia 1/√(9² + 6² + 1²) = 1/√118 ≈ 0,092. Una simulación que use tres números seguidos (un punto en el espacio, tres resistencias de un circuito) solo explora esos planos, y deja huecos de casi una décima entre ellos.

![Dos nubes de 2000 puntos, una encima de otra, cada una formada por ternas de números consecutivos de un generador vistas de canto: en el eje horizontal, la coordenada a lo largo de la dirección (9, −6, 1) normalizada, de −0,6 a 0,95; en el vertical, una coordenada perpendicular a esa dirección. Arriba, RANDU: los puntos caen exactamente en 15 líneas verticales igualmente espaciadas, una por plano, con huecos vacíos entre ellas. Abajo, PCG32 con la misma vista: los puntos forman una nube continua sin ninguna estructura.](figures/06-prob-randu-planes.svg "Las ternas de RANDU vistas de canto: caen en 15 planos; las de PCG32, con la misma vista, llenan el espacio")

Escribe `planos_randu(n, semilla=1)`: genera n + 2 valores de RANDU, calcula (9·x_k − 6·x_(k+1) + x_(k+2))/2³¹ para las n primeras ternas (con enteros: tiene que ser exacto) y devuelve la lista ordenada de los valores distintos que salen.

Esta es la idea de la **prueba espectral** (Knuth la trata a fondo en el volumen 2 de *The Art of Computer Programming*): las ternas, o en general las t-uplas, de cualquier LCG caen en un número finito de hiperplanos paralelos (forman un retículo), y lo que mide la calidad del generador es la mayor distancia entre ellos. En los buenos LCG es pequeña; en RANDU, enorme.

<details class="ej" markdown="1">
<summary>Pista: enteros, no uniformes</summary>

Si calculas 9·u − 6·v + w con `float`, el resultado sale 3,0000000000000004 o 2,9999999999999996 en lugar de 3, y contar valores distintos da basura. Trabaja con los enteros x_k: 9·x_k − 6·x_(k+1) + x_(k+2) es exactamente un múltiplo de 2³¹, y la división entera `// 2**31` da el número del plano sin error. Si el resto `% 2**31` no sale 0, tienes un error en el generador.
</details>

## Etapa 3: xorshift

George Marsaglia propuso en 2003 una familia de generadores que solo usan desplazamientos y XOR, sin multiplicaciones (*Xorshift RNGs*, Journal of Statistical Software, 8(14)). El más sencillo tiene 32 bits de estado y aplica tres veces «XOR consigo mismo desplazado»:

```text
y ^= y << 13
y ^= y >> 17
y ^= y << 5
```

con la semilla 2463534242 del artículo. Cada operación es lineal (sobre los bits, con el XOR como suma), invertible, y los desplazamientos (13, 17, 5) están elegidos para que la composición recorra los 2³² − 1 valores no nulos antes de repetir. El cero es un punto fijo: si el estado llega a 0, se queda ahí para siempre, así que la semilla no puede ser 0.

El de 128 bits del mismo artículo guarda cuatro palabras de 32 bits, x, y, z, w (con semillas 123456789, 362436069, 521288629 y 88675123), y en cada paso calcula t = x ^ (x << 11), desplaza las palabras (x ← y, y ← z, z ← w) y hace w ← (w ^ (w >> 19)) ^ (t ^ (t >> 8)), que es el número que devuelve. Su periodo es 2¹²⁸ − 1.

Escribe `xorshift32(semilla)` y `xorshift128(x, y, z, w)`. La dificultad es que en Python los enteros no tienen 32 bits: `y << 13` crece sin límite. Hay que recortar a 32 bits después de cada desplazamiento a la izquierda.

<details class="ej" markdown="1">
<summary>Pista: la máscara de 32 bits</summary>

`(y << 13) & 0xFFFFFFFF` se queda con los 32 bits bajos, que es lo que haría un `uint32_t` en C. El desplazamiento a la derecha no necesita máscara: `y >> 17` nunca crece. Tampoco el XOR de dos números de 32 bits. Si un valor de las pruebas sale mucho mayor que 2³², te has dejado una máscara; si sale distinto pero en rango, revisa el orden de las tres operaciones (cada una usa el y que dejó la anterior).
</details>

## Etapa 4: PCG32

Los LCG tienen un defecto que verás en la etapa 5: con m potencia de dos, sus bits bajos son muy poco aleatorios. Melissa O'Neill propuso en 2014 una solución elegante (*PCG: A family of simple fast space-efficient statistically good algorithms for random number generation*, informe técnico HMC-CS-2014-0905): usar un LCG de 64 bits como **estado**, pero no devolverlo tal cual, sino pasarlo por una **permutación** que mezcla los bits altos, los buenos, y descarta los bajos. De ahí el nombre, *permuted congruential generator*.

El paso del estado es un LCG con m = 2⁶⁴, a = 6364136223846793005 y un incremento impar que elige entre 2⁶³ secuencias distintas: inc = 2·secuencia + 1. La salida de 32 bits se calcula a partir del estado **anterior** al paso:

```text
xorshifted = ((viejo >> 18) ^ viejo) >> 27      (los 32 bits bajos)
rot = viejo >> 59                                (los 5 bits más altos: un giro de 0 a 31)
salida = (xorshifted >> rot) | (xorshifted << ((-rot) & 31))     (rotación a la derecha, 32 bits)
```

La inicialización de la implementación de referencia, `pcg32_srandom_r` en `pcg_basic.c`, es: estado = 0; un paso; estado += semilla; otro paso. Con semilla 42 y secuencia 54, que son las del programa de demostración de O'Neill, los seis primeros números son los de las pruebas (0xa15c02b7, 0x7b47f409…).

Escribe `pcg32(estado_inicial, secuencia)`.

<details class="ej" markdown="1">
<summary>Pista: el orden de las operaciones</summary>

En cada iteración: guarda el estado actual en `viejo`, avanza el estado con el LCG (máscara de 64 bits) y calcula la salida a partir de `viejo`. Calcular la salida desde el estado nuevo da números perfectamente razonables y distintos de los de las pruebas. La rotación necesita máscara de 32 bits en el desplazamiento a la izquierda, y `(-rot) & 31` es la forma de escribir 32 − rot que vale 0 cuando rot = 0 (desplazar 32 posiciones un número de 32 bits no está definido en C). En Python `-rot & 31` funciona igual porque los enteros negativos se comportan como si tuvieran infinitos unos a la izquierda.
</details>

<details class="ej" markdown="1">
<summary>Pista: por qué la permutación arregla el LCG</summary>

En un LCG con m = 2^b, el bit j del estado solo depende de los bits 0 a j del estado anterior (en la multiplicación y la suma, los acarreos van de abajo arriba). El bit 0 tiene periodo 2 (alterna), los dos bits bajos tienen periodo 4, y en general los j + 1 bits bajos tienen periodo 2^(j+1). Los bits altos, en cambio, dependen de todo y tienen periodo largo. PCG se queda con los altos y usa los 5 más altos de todos para decidir cuánto girar el resto, así que la salida depende de bits buenos de dos formas distintas.
</details>

## Etapa 5: las pruebas estadísticas

Un generador no se puede «demostrar» aleatorio: es determinista. Lo que se hace es buscar regularidades que un azar de verdad no tendría, con pruebas que miden alguna propiedad y calculan cómo de rara sería la medida si los números fueran uniformes e independientes. Vas a programar tres.

Primero, `uniformes(generador, n, bits)`: los n primeros enteros divididos entre 2^bits (31 para MINSTD y RANDU, 32 para los demás).

**χ² de frecuencias.** Divide [0, 1) en k clases iguales, cuenta cuántos valores caen en cada una (O_i) y compáralo con lo esperado, E = n/k:

χ² = Σ (O_i − E)²/E

Si los números son uniformes e independientes, el estadístico χ² sigue aproximadamente la distribución **chi-cuadrado** con k − 1 grados de libertad, cuya media es k − 1. Un valor mucho mayor indica que las frecuencias se separan demasiado de lo esperado; uno mucho **menor**, que se parecen demasiado (sospechoso también: el azar no es tan regular). El capítulo 14 trata el contraste χ² con todo detalle. Aquí, para calcular el **p-valor** (la probabilidad de un estadístico tan grande o más si el generador es bueno) usa la aproximación de Wilson y Hilferty, que convierte χ² en una normal estándar:

z = ((χ²/g)^(1/3) − (1 − 2/(9g)))/√(2/(9g)),     p ≈ 1 − Φ(z),     con g = k − 1

`chi2_frecuencias(u, clases)` devuelve `(estadístico, p_valor)`.

**Rachas.** Marca cada valor como «alto» (≥ 0,5) o «bajo», y cuenta las **rachas**: tramos seguidos del mismo tipo. Con n₁ altos y n₂ bajos (n = n₁ + n₂), si el orden es aleatorio el número de rachas R tiene media 2n₁n₂/n + 1 y varianza 2n₁n₂(2n₁n₂ − n)/(n²(n − 1)), y para n grande es casi normal (es la prueba de Wald y Wolfowitz; las fórmulas salen contando, pero no se demuestran aquí). `rachas(u)` devuelve z = (R − media)/√varianza. Un valor muy positivo significa que los valores alternan demasiado; muy negativo, que se agrupan.

**Correlación serial.** La correlación entre cada valor y el siguiente (el coeficiente de correlación del capítulo 8, entre la lista sin su último elemento y la lista sin el primero):

r = Σ (a_i − ā)(b_i − b̄)/√(Σ (a_i − ā)²·Σ (b_i − b̄)²)

Para valores independientes, r ronda 0 con una desviación típica de unos 1/√n; `correlacion_serial(u, retardo=1)` admite otros retardos (cada valor con el que está k puestos después).

Las pruebas comprueban que PCG32, MINSTD, xorshift32 y el Mersenne Twister de `random` pasan las tres; y que dos secuencias malas no: el **bit más bajo** del LCG de *Numerical Recipes*, que alterna 1, 0, 1, 0… (periodo 2, como explica la pista de la etapa 4), y una lista ordenada que tiene frecuencias perfectas y ningún azar. Fíjate en qué prueba caza a cada una: las frecuencias de la lista ordenada son **demasiado** buenas (p-valor casi 1), y solo la correlación la delata. RANDU pasa las tres pruebas: sus defectos están en tres dimensiones, y ninguna de estas mira tan lejos.

<details class="ej" markdown="1">
<summary>Pista: Φ con <code>math.erfc</code></summary>

El p-valor es la cola derecha de la normal: 1 − Φ(z) = ½·erfc(z/√2), con `math.erfc`, la función de error complementaria. Calcularlo como `1 - 0.5 * (1 + math.erf(...))` pierde todas las cifras cuando z es grande (restas un número casi igual a 1, el problema del capítulo 2), y la prueba «todo en la misma clase» necesita p-valores diminutos.
</details>

<details class="ej" markdown="1">
<summary>Pista: por qué no basta con pasar estas pruebas</summary>

Las tres pruebas miran propiedades de uno o dos números seguidos. RANDU las pasa y es pésimo en tres dimensiones; xorshift pasa muchas más, pero, como es lineal sobre los bits, falla las pruebas de rango de matrices binarias y de complejidad lineal de las baterías modernas. La batería de referencia hoy es TestU01 (L'Ecuyer y Simard, 2007), con sus niveles SmallCrush, Crush y BigCrush, que suman cientos de pruebas. Un generador «bueno» es uno que no ha fallado ninguna prueba razonable hasta ahora, no uno que se ha demostrado aleatorio. Y, en cualquier caso, un p-valor pequeño en una prueba no condena a un generador: con un generador perfecto, un 1 % de las veces el p-valor sale por debajo de 0,01 (el capítulo 14 vuelve sobre esto, con las comparaciones múltiples).
</details>

## Etapa 6: transformar uniformes

Con buenos uniformes se fabrica cualquier otra distribución. Tres métodos:

**Transformada inversa** (capítulo 5): si F es la función de distribución, F⁻¹(U) tiene distribución F. Para la exponencial de tasa λ, F⁻¹(u) = −ln(1 − u)/λ. Escribe `exponencial(u, lam)`. Con λ = 80 por segundo, las pruebas comprueban la media (12,5 ms) y que un 13,5 % pase de 25 ms.

**Box-Muller** (Box y Muller, 1958): la normal no tiene F⁻¹ con fórmula, pero dos normales independientes sí tienen una forma sencilla en polares. Si U₁ y U₂ son uniformes independientes,

R = √(−2·ln(1 − U₁)),     Θ = 2π·U₂,     Z₁ = R·cos Θ,     Z₂ = R·sin Θ

dan dos normales estándar **independientes**. El porqué, en una línea: la densidad conjunta de (Z₁, Z₂) es e^(−(z₁² + z₂²)/2)/(2π), que solo depende del radio, así que el ángulo es uniforme, y R² = Z₁² + Z₂² resulta ser exponencial de media 2 (sale de cambiar a polares la integral doble, capítulo 23 de *Cálculo*), que se genera por la inversa. Escribe `box_muller(u1, u2)`, que devuelve la pareja.

**Aceptación-rechazo** (von Neumann, 1951): para una densidad f en [0, 1] acotada por una constante M, genera un punto al azar en el rectángulo [0, 1] × [0, M] y quédate con su x si el punto cae **bajo la curva** de f; si no, repite. Los puntos aceptados están repartidos uniformemente bajo la curva, así que su x tiene densidad f. La fracción aceptada es el área bajo f dividida por la del rectángulo, 1/M. Con f(x) = 6x·(1 − x), que tiene máximo 1,5 en x = 1/2, se aceptan 2 de cada 3 puntos. Escribe `aceptacion_rechazo(densidad, cota, siguiente)`, donde `siguiente()` devuelve un uniforme; que devuelva el valor aceptado y el número de intentos que hicieron falta.

![Dos histogramas de densidad, uno encima de otro, hechos con 20.000 uniformes de PCG32 con la semilla 2026. Arriba, las esperas exponenciales obtenidas con la transformada inversa −ln(1 − u)/80, de 0 a 60 ms, con barras azules que bajan desde unas 0,08 por milisegundo (80 por segundo) y la curva negra de la densidad 80·e^(−80t) encima. Abajo, las 40.000 normales obtenidas con Box-Muller, de −4 a 4, con barras azules en forma de campana y la curva negra de la densidad normal estándar, con máximo 0,399, encima. En los dos, las barras siguen a la curva.](figures/06-prob-transforms.svg "Uniformes de PCG32 convertidos en exponenciales (transformada inversa) y en normales (Box-Muller)")

<details class="ej" markdown="1">
<summary>Pista: 1 − u y no u</summary>

−ln(u) también es exponencial si u es uniforme (1 − U es uniforme igual que U), pero `uniformes` puede devolver exactamente 0, y `math.log(0)` da error. Con `1 - u`, el argumento está en (0, 1]: nunca es 0. Es lo que hace `random.expovariate`, y por eso el capítulo 5 obtuvo exactamente las mismas esperas con las dos.
</details>

<details class="ej" markdown="1">
<summary>Pista: el bucle de aceptación-rechazo</summary>

En cada intento, x = siguiente() y y = siguiente()·M; acepta si y < f(x). Cuenta los intentos para poder comprobar que la media sale 1,5 (el número de intentos hasta el primer éxito es geométrico con p = 1/M = 2/3, capítulo 4, y su media es M). El método funciona con cualquier f que sepas evaluar, aunque no sepas integrarla, pero se vuelve caro si f tiene un pico estrecho: M grande, muchos rechazos. Las versiones serias usan como «sobre» otra densidad parecida a f en lugar de un rectángulo.
</details>

## Para ir más allá

- **La prueba espectral de verdad.** Calcula, para un LCG con m pequeño (por ejemplo m = 256), la distancia máxima entre las rectas en las que caen las parejas (x_k, x_(k+1)): es 1/ν, donde ν es la longitud del vector más corto (q₁, q₂) ≠ 0 con q₁ + a·q₂ ≡ 0 (mod m). Búscalo por fuerza bruta y compáralo con un dibujo de las parejas.
- **Pruebas en varias dimensiones.** Haz un χ² con las ternas de RANDU en 10 × 10 × 10 celdas. ¿Lo detecta con 10.000 ternas? ¿Y con celdas más finas? Compara con PCG32.
- **El Mersenne Twister es predecible.** Con 624 salidas seguidas de `getrandbits(32)` se puede reconstruir el estado completo (hay que invertir la etapa de «templado» de cada salida, que es invertible) y predecir todas las siguientes. Programarlo es el mejor argumento para usar `secrets` en todo lo que deba ser impredecible.
- **Saltar hacia delante.** Un LCG permite calcular x_(k+N) directamente, sin generar los N intermedios, componiendo la transformación afín consigo misma por cuadrados repetidos (como una potencia rápida). Sirve para dar a cada hilo de una simulación paralela un tramo distinto de la misma secuencia. PCG lo implementa como `pcg32_advance`.

## Solución

<details class="ej" markdown="1">
<summary>Solución completa</summary>

```python
import math
import random
from itertools import islice

MASCARA_32 = 0xFFFF_FFFF
MASCARA_64 = 0xFFFF_FFFF_FFFF_FFFF
PCG_MULT = 6364136223846793005


def lcg(a, c, m, semilla):
    x = semilla
    while True:
        x = (a * x + c) % m
        yield x


def planos_randu(n, semilla=1):
    xs = list(islice(lcg(65539, 0, 2**31, semilla), n + 2))
    combinaciones = [9 * xs[i] - 6 * xs[i + 1] + xs[i + 2] for i in range(n)]
    assert all(c % 2**31 == 0 for c in combinaciones)
    return sorted({c // 2**31 for c in combinaciones})


def xorshift32(semilla):
    y = semilla
    while True:
        y ^= (y << 13) & MASCARA_32
        y ^= y >> 17
        y ^= (y << 5) & MASCARA_32
        yield y


def xorshift128(x, y, z, w):
    while True:
        t = (x ^ (x << 11)) & MASCARA_32
        x, y, z = y, z, w
        w = (w ^ (w >> 19)) ^ (t ^ (t >> 8))
        yield w


def pcg32(estado_inicial, secuencia):
    incremento = ((secuencia << 1) | 1) & MASCARA_64

    def paso(estado):
        return (estado * PCG_MULT + incremento) & MASCARA_64

    estado = paso((paso(0) + estado_inicial) & MASCARA_64)
    while True:
        viejo, estado = estado, paso(estado)
        xorshifted = (((viejo >> 18) ^ viejo) >> 27) & MASCARA_32
        rot = viejo >> 59
        yield ((xorshifted >> rot) | (xorshifted << ((-rot) & 31))) & MASCARA_32


def uniformes(generador, n, bits):
    return [x / 2**bits for x in islice(generador, n)]


def p_valor_chi2(estadistico, grados):
    """Cola derecha de la chi-cuadrado con la aproximación de Wilson y Hilferty."""
    z = ((estadistico / grados) ** (1 / 3) - (1 - 2 / (9 * grados))) / math.sqrt(2 / (9 * grados))
    return 0.5 * math.erfc(z / math.sqrt(2))


def chi2_frecuencias(u, clases):
    cuenta = [0] * clases
    for x in u:
        cuenta[min(int(x * clases), clases - 1)] += 1
    esperado = len(u) / clases
    estadistico = sum((c - esperado) ** 2 / esperado for c in cuenta)
    return estadistico, p_valor_chi2(estadistico, clases - 1)


def rachas(u):
    altos = [x >= 0.5 for x in u]
    n1 = sum(altos)
    n2 = len(altos) - n1
    n = n1 + n2
    r = 1 + sum(a != b for a, b in zip(altos, altos[1:]))
    media = 2 * n1 * n2 / n + 1
    varianza = 2 * n1 * n2 * (2 * n1 * n2 - n) / (n * n * (n - 1))
    return (r - media) / math.sqrt(varianza)


def correlacion_serial(u, retardo=1):
    n = len(u) - retardo
    a, b = u[:n], u[retardo:]
    media_a, media_b = sum(a) / n, sum(b) / n
    cov = sum((x - media_a) * (y - media_b) for x, y in zip(a, b))
    var_a = sum((x - media_a) ** 2 for x in a)
    var_b = sum((y - media_b) ** 2 for y in b)
    return cov / math.sqrt(var_a * var_b)


def exponencial(u, lam):
    return -math.log(1 - u) / lam


def box_muller(u1, u2):
    r = math.sqrt(-2 * math.log(1 - u1))
    return r * math.cos(2 * math.pi * u2), r * math.sin(2 * math.pi * u2)


def aceptacion_rechazo(densidad, cota, siguiente):
    intentos = 0
    while True:
        intentos += 1
        x, y = siguiente(), siguiente() * cota
        if y < densidad(x):
            return x, intentos


FUNCIONES = (lcg, planos_randu, xorshift32, xorshift128, pcg32, uniformes,
             chi2_frecuencias, rachas, correlacion_serial,
             exponencial, box_muller, aceptacion_rechazo)
print(comprobar(*FUNCIONES))  # => todas las pruebas superadas
```

</details>

Detalles que merece la pena mirar:

- **Lo que dicen las pruebas sobre cada generador.** Con 100.000 valores y 100 clases, ninguno de los cuatro buenos se delata, ni tampoco RANDU:

```python
n = 100_000
for nombre, u in (("MINSTD", uniformes(lcg(16807, 0, 2**31 - 1, 2026), n, 31)),
                  ("RANDU", uniformes(lcg(65539, 0, 2**31, 2027), n, 31)),
                  ("xorshift32", uniformes(xorshift32(2026), n, 32)),
                  ("PCG32", uniformes(pcg32(2026, 54), n, 32))):
    estadistico, p = chi2_frecuencias(u, 100)
    print(nombre, round(estadistico, 1), round(p, 3), round(rachas(u), 2), round(correlacion_serial(u), 4))
```

```text
MINSTD 132.0 0.015 -0.09 0.0023
RANDU 109.2 0.227 2.09 -0.0008
xorshift32 88.0 0.778 1.96 -0.005
PCG32 96.2 0.561 -0.44 -0.0012
```

Los estadísticos χ² rondan los 99 grados de libertad; el p-valor de 0,015 de MINSTD con esta semilla es del tipo de los que salen un 1,5 % de las veces con un generador perfecto (con otra semilla sale otra cosa), y las rachas y correlaciones están todas dentro de lo normal (|z| < 3, |r| < 3/√n ≈ 0,0095). RANDU, que es el peor de la lista, sale tan limpio como los demás. Las pruebas de una dimensión detectan generadores **rotos**, no generadores **malos**.

- **Los bits bajos de un LCG.** El bit 0 del LCG de *Numerical Recipes* alterna sin excepción, y las rachas lo detectan con una z de más de 300: `print(list(islice((x & 1 for x in lcg(1664525, 1013904223, 2**32, 2026)), 8)))` da `[1, 0, 1, 0, 1, 0, 1, 0]`. Por eso no se debe hacer `x % 2` (o `x % 6` para un dado: el resto entre 6 depende del bit bajo) con la salida de un LCG de módulo potencia de dos, y por eso PCG se queda con los bits altos.
- **Semilla, secuencia y estado.** PCG32 separa dos cosas que en un LCG simple van juntas: la **semilla** decide en qué punto de la secuencia empiezas, y la **secuencia** (el incremento) decide qué secuencia recorres. Dos procesos con la misma semilla y secuencias distintas no se solapan, que es lo que necesita una simulación paralela.
- **PRNG frente a generador criptográfico.** Ninguno de estos generadores sirve para seguridad: con unas pocas salidas consecutivas se reconstruye el estado de un LCG (y de PCG32, con algo más de trabajo), y con 624 el de Mersenne Twister. Para contraseñas, *tokens*, claves o identificadores de sesión, Python tiene el módulo `secrets`, que usa el generador criptográfico del sistema operativo (`os.urandom`, que en Linux sale de la llamada al sistema `getrandom`; las llamadas al sistema son el capítulo 2 de *Sistemas operativos*): `secrets.token_hex(16)`, `secrets.randbelow(n)`, `secrets.choice(lista)`. Es más lento y **no se puede sembrar**, que es justo lo que quieres para seguridad y lo contrario de lo que quieres para una simulación reproducible.
- **Por qué Python usa Mersenne Twister.** Tiene un periodo enorme (2¹⁹⁹³⁷ − 1), está muy probado y es reproducible entre versiones con la misma semilla, lo que este libro ha usado en todos los capítulos. Matsumoto y Nishimura lo publicaron en 1998. Hoy hay generadores más pequeños y rápidos con mejores resultados en TestU01 (PCG, la familia xoshiro), y el generador por defecto de `numpy.random.default_rng` es PCG64 desde la versión 1.17 de numpy, pero para simular con la biblioteca estándar, `random.Random(semilla)` es una elección correcta.
