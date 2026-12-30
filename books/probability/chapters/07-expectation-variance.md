# Esperanza y varianza

Un enlace de radio pierde el 10 % de los paquetes, y cada paquete perdido se reenvía tras un tiempo de espera de 20 ms. ¿Cuánto tarda, en promedio, un mensaje en llegar? ¿Y cuánto puede llegar a tardar? La primera pregunta tiene una respuesta exacta de dos líneas; la segunda, si solo sabes la media y la dispersión, tiene una cota que vale para cualquier distribución. Las dos salen de los dos números que resumen una variable aleatoria: su **esperanza**, el centro, y su **varianza**, la dispersión alrededor de ese centro.

Los capítulos 4 y 5 describían una variable aleatoria entera, con su función de masa o su densidad. Casi nunca hace falta tanto: para dimensionar un búfer, para sumar tolerancias o para decidir cuántas medidas promediar bastan la media y la desviación típica, y lo que este capítulo enseña es a calcularlas y a saber hasta dónde llegan. Verás de dónde sale la esperanza y por qué la media de muchas tiradas se le acerca; la **linealidad**, la propiedad que resuelve problemas que parecen imposibles (cuántos cromos hacen falta para completar una colección); la varianza y su trampa numérica; los momentos de orden más alto, y las desigualdades de **Markov** y **Chebyshev**, que acotan las colas sin conocer la distribución.

## La media de muchas tiradas

Tira un dado muchas veces y haz la media de los resultados. Cada tirada es distinta, pero la media se estabiliza:

```python
import math
import random
from fractions import Fraction

azar = random.Random(2026)
tiradas = [azar.randint(1, 6) for _ in range(100_000)]
for n in (10, 100, 1000, 10_000, 100_000):
    print(n, sum(tiradas[:n]) / n)
```

```text
10 3.8
100 3.81
1000 3.609
10000 3.4689
100000 3.49083
```

¿A qué número se acerca? Si en n tiradas el valor k sale nₖ veces, la media es Σ k·nₖ/n, y la frecuencia nₖ/n se acerca a la probabilidad p(k) = 1/6 (es la idea de probabilidad como frecuencia del capítulo 1). Así que la media debería acercarse a Σ k·p(k). Ese número es la **esperanza** de la variable:

E[X] = Σ x·p(x)        (variable discreta, sumando sobre todos sus valores)

E[X] = ∫ x·f(x) dx        (variable continua con densidad f)

Es una **definición**: un promedio de los valores pesado con sus probabilidades, el centro de masas de la distribución si piensas en p(x) como masas puestas en cada x. Que la media de las tiradas se le acerque es un **teorema**, la ley de los grandes números del capítulo 10, que también dirá a qué velocidad. Para el dado, la esperanza exacta es 7/2:

```python
dado = {k: Fraction(1, 6) for k in range(1, 7)}


def esperanza(masa, g=lambda x: x):
    """E[g(X)] para una variable discreta dada como {valor: probabilidad}."""
    return sum(g(x) * p for x, p in masa.items())


print(esperanza(dado))  # => 7/2
```

Tres cosas que conviene tener claras desde el principio:

- La esperanza **no tiene por qué ser un valor posible**: ningún dado saca 3,5. Es un centro, no una predicción de la próxima tirada.
- Tiene las **unidades** de la variable: si X son milisegundos, E[X] también.
- **Puede no existir.** Si la suma o la integral no converge (absolutamente), la variable no tiene esperanza, y entonces la media de muchas tiradas no se estabiliza nunca. No es una curiosidad de libro: lo verás con los reintentos más abajo y con la distribución de Cauchy en el capítulo 10.

Para las continuas, la integral se calcula como en el capítulo 11 de *Cálculo*. Una uniforme entre a y b tiene f(x) = 1/(b − a) en ese tramo, y su esperanza es ∫ x/(b − a) dx = (a + b)/2, el punto medio. La exponencial de tasa λ (capítulo 5), con f(x) = λ·e^(−λx) para x ≥ 0, tiene E[X] = 1/λ, que sale integrando por partes (capítulo 12 de *Cálculo*): si las averías llegan a una tasa de 0,5 por año, el tiempo medio hasta la primera es de 2 años, el MTBF del capítulo 2 de *Fiabilidad y reparación*.

## La esperanza de una función

Muchas veces no interesa X sino algo que depende de ella: la potencia que disipa una resistencia cuando la tensión es aleatoria, el cuadrado de un error, el coste de un reintento. Para calcular E[g(X)] no hace falta la distribución de g(X): basta con pesar g(x) con las probabilidades de x,

E[g(X)] = Σ g(x)·p(x)        o        ∫ g(x)·f(x) dx

Parece obvio, pero es un resultado (a veces llamado, medio en broma, la «ley del estadístico inconsciente»): agrupando los x que dan el mismo valor de g, la suma es la definición de esperanza aplicada a g(X). Lo que **no** es cierto en general es E[g(X)] = g(E[X]):

```python
cuadrado = esperanza(dado, lambda x: x * x)
print(cuadrado, esperanza(dado) ** 2)  # => 91/6 49/4
```

El cuadrado medio de un dado, 91/6 ≈ 15,17, no es el cuadrado de la media, 12,25. Si g es **convexa** (curvada hacia arriba, como x²), E[g(X)] ≥ g(E[X]) siempre: es la **desigualdad de Jensen**, y la idea es que la cuerda entre dos puntos de una función convexa queda por encima de la curva. Su consecuencia práctica aparece en cuanto hay una potencia: una tensión de ruido de media cero calienta la resistencia igual, porque E[V²]/R no es E[V]²/R = 0. Es la razón por la que el ruido se mide en valor eficaz (capítulo 2 de *Señales y control*) y no en valor medio. El capítulo 9 vuelve sobre esto, porque es justo donde falla la propagación de errores linealizada.

## Linealidad: el atajo que no pide independencia

La propiedad más útil de la esperanza es esta: para dos variables cualesquiera X e Y y constantes a, b,

E[a·X + b·Y] = a·E[X] + b·E[Y]

La demostración, para variables discretas con probabilidades conjuntas p(x, y) (el capítulo 8 las presenta), es reordenar una suma:

E[X + Y] = Σₓ Σᵧ (x + y)·p(x, y) = Σₓ x·Σᵧ p(x, y) + Σᵧ y·Σₓ p(x, y) = Σₓ x·p(x) + Σᵧ y·p(y)

En ningún paso se ha usado que X e Y sean independientes. Eso es lo poderoso: **la esperanza de una suma es la suma de las esperanzas siempre**, aunque las variables dependan unas de otras de cualquier manera. Junto con un truco, las **indicadoras**, resuelve problemas que de frente serían durísimos. La indicadora de un suceso A vale 1 si A ocurre y 0 si no; su esperanza es 1·P(A) + 0·(1 − P(A)) = P(A).

El ejemplo clásico: tienes n placas y n bancos de prueba, y un operario despistado coloca cada placa en un banco al azar (una permutación aleatoria). ¿Cuántas placas acaban, en promedio, en su propio banco? Llamar Iₖ a la indicadora de «la placa k está en su banco»: P(Iₖ = 1) = 1/n, porque su banco es uno de los n posibles. El número de aciertos es la suma de las Iₖ, y su esperanza, n·(1/n) = 1, sea cual sea n. Las Iₖ no son independientes (si las n − 1 primeras aciertan, la última acierta seguro), y no importa:

```python
def aciertos(n, azar):
    bancos = list(range(n))
    azar.shuffle(bancos)
    return sum(placa == banco for placa, banco in enumerate(bancos))


azar = random.Random(2026)
medias = [sum(aciertos(n, azar) for _ in range(10_000)) / 10_000 for n in (3, 10, 1000)]
print([round(m, 1) for m in medias])  # => [1.0, 1.0, 1.0]
```

Calcular la distribución completa del número de aciertos es un ejercicio de combinatoria serio (el capítulo 2 tiene las herramientas); la esperanza sale en una línea. Lo mismo con un lote de 50 placas con un 2 % de defectuosas: el número esperado de defectuosas es 50·0,02 = 1 tanto si se fabrican de forma independiente (binomial) como si se sacan sin reemplazo de un almacén con exactamente un 2 % (hipergeométrica, capítulo 4): las distribuciones son distintas, la esperanza es la misma.

## El coleccionista de cromos

Un generador de pruebas aleatorias (*fuzzing*) elige en cada ejecución uno de n = 50 casos al azar, todos con la misma probabilidad. ¿Cuántas ejecuciones hacen falta, en promedio, para haber probado los 50? Es el problema del **coleccionista de cromos**, y aparece cada vez que se cubre algo al azar: llenar todas las cubetas de una tabla hash, recibir un paquete de cada uno de n emisores, ver todas las caras de un dado.

Parte el tiempo total T en tramos. T₁ es lo que tardas en ver el primer caso nuevo (1 ejecución, siempre). Con i casos ya vistos, cada ejecución da uno nuevo con probabilidad pᵢ = (n − i)/n, y el número de ejecuciones hasta el siguiente nuevo es **geométrico**: el número de intentos hasta el primer éxito, con probabilidad de éxito pᵢ en cada uno (capítulo 4). Su esperanza es 1/pᵢ. Una forma corta de verlo: para una variable N que toma valores 1, 2, 3…, E[N] = Σₖ≥₀ P(N > k) (cada valor k aparece contado k veces en esa suma, una por cada P(N > j) con j < k), y P(N > k) = (1 − p)ᵏ, porque los k primeros intentos fallan; la serie geométrica suma 1/p.

Por linealidad, sin preocuparte de cómo se relacionan los tramos:

E[T] = Σᵢ n/(n − i) = n·(1 + 1/2 + 1/3 + … + 1/n) = n·Hₙ

Hₙ es la suma armónica del capítulo 17 de *Cálculo*, que crece como ln n: para cubrir n casos hace falta del orden de n·ln n ejecuciones, no n. Los últimos casos son los caros: con 49 vistos, el que falta sale una vez de cada 50.

```python
def coleccionista(n):
    return n * sum(Fraction(1, k) for k in range(1, n + 1))


def ejecuciones_hasta_cubrir(n, azar):
    vistos, t = set(), 0
    while len(vistos) < n:
        vistos.add(azar.randrange(n))
        t += 1
    return t


exacta = coleccionista(50)
print(round(float(exacta), 2), round(50 * (math.log(50) + 0.5772), 1))  # => 224.96 224.5
azar = random.Random(2026)
muestra = [ejecuciones_hasta_cubrir(50, azar) for _ in range(10_000)]
media = sum(muestra) / len(muestra)
print(round(media, 1), abs(media - float(exacta)) < 2)  # => 225.0 True
```

La segunda cifra usa la aproximación Hₙ ≈ ln n + γ, con γ ≈ 0,5772 la constante de Euler-Mascheroni. La media de 10 000 simulaciones coincide con la esperanza exacta en la primera cifra decimal; la sección de la varianza dirá cuánto cabía esperar que se separase. La figura muestra el histograma de las 10 000: la media es 225, pero hay ejecuciones de más de 450, y la distribución es **asimétrica**, con una cola larga a la derecha. La esperanza sola no dice cuánto puede llegar a tardar una prueba concreta.

![Histograma del número de ejecuciones necesarias para cubrir los 50 casos, en 10 000 simulaciones, con el eje horizontal de 100 a 550 ejecuciones y barras azules de ancho 10. Las barras suben deprisa desde unas 120 ejecuciones, alcanzan el máximo hacia las 200 y bajan despacio, con una cola a la derecha que todavía tiene barras visibles pasadas las 450. Una línea vertical continua marca la esperanza exacta, 225 ejecuciones, a la derecha del máximo; dos líneas discontinuas marcan la esperanza menos y más una desviación típica, en unas 163 y 287.](figures/07-prob-coupon-collector.svg "Cubrir 50 casos al azar: la esperanza es 225 ejecuciones, pero la cola derecha es larga")

El mismo truco da la esperanza del problema del cumpleaños, que el capítulo 2 planteó como probabilidad: si van entrando personas en una sala, ¿cuántas entran, en promedio, hasta que dos comparten cumpleaños? Con N el número de personas cuando aparece la primera coincidencia, N > k significa que las k primeras tienen cumpleaños distintos, y E[N] = Σ P(N > k):

```python
def sin_coincidencia(k, dias=365):
    p = Fraction(1)
    for i in range(k):
        p *= Fraction(dias - i, dias)
    return p


e_cumple = sum(sin_coincidencia(k) for k in range(366))
print(round(float(e_cumple), 4))  # => 24.6166
```

Unas 24,6 personas, del orden de √(π·365/2) ≈ 23,9: la misma raíz que, en una tabla hash o en un identificador aleatorio de b bits, da la primera colisión tras unos 2^(b/2) elementos (capítulos 7 y 27 de *Estructuras de datos y algoritmos*).

## Cuando la esperanza no existe

Un cliente reintenta una petición que falla con probabilidad 1/2 en cada intento, y antes de cada reintento espera el doble que la vez anterior: 1 ms, 2 ms, 4 ms… (la **espera exponencial**, *exponential backoff*, que usan Ethernet, TCP y todos los clientes HTTP serios). Si el intento k es el primero que funciona, que pasa con probabilidad (1/2)ᵏ, ha esperado 1 + 2 + … + 2^(k−2) = 2^(k−1) − 1 ms. La esperanza del tiempo de espera es

Σₖ (1/2)ᵏ·(2^(k−1) − 1) = Σₖ (1/2 − 1/2ᵏ) = ∞

Cada término aporta casi medio milisegundo y hay infinitos. La variable es finita siempre (algún intento acaba funcionando), pero **no tiene esperanza**, y la media de las simulaciones no se estabiliza: cada vez que sale un caso raro con muchos fallos seguidos, la media da un salto.

```python
def espera(azar):
    total, retardo = 0, 1
    while azar.random() < 0.5:
        total += retardo
        retardo *= 2
    return total


azar = random.Random(2026)
esperas = [espera(azar) for _ in range(1_000_000)]
for n in (100, 10_000, 1_000_000):
    print(n, round(sum(esperas[:n]) / n, 1))
```

```text
100 1.9
10000 10.7
1000000 11.2
```

La media no se estabiliza. Tiende a crecer con el número de simulaciones, en promedio como (log₂ N)/2 (unos 3, 7 y 10 para estas tres N), y lo hace a saltos: la de 10 000 ya está en 10,7 porque entre esas tiradas cayó una racha larga de fallos. Con más simulaciones seguiría subiendo. Es la paradoja de San Petersburgo de Nicolas y Daniel Bernoulli con ropa de ingeniería, y explica dos decisiones de diseño reales: la espera exponencial siempre lleva un **máximo** (con el retardo limitado, la esperanza vuelve a ser finita) y un número máximo de reintentos. Y deja una advertencia general: si un modelo tiene colas tan gruesas que la esperanza no existe, ningún promedio de datos la estima, por muchos que tengas.

## La varianza

Dos variables con la misma esperanza pueden ser muy distintas: el tiempo de un mensaje puede valer siempre 7 ms o valer 2 ms casi siempre y 500 de vez en cuando. La medida de la dispersión que se usa en todas partes es la **varianza**, la esperanza del cuadrado de la distancia a la media:

Var(X) = E[(X − μ)²],  con μ = E[X]

y su raíz, la **desviación típica** σ = √Var(X), que tiene las unidades de X. ¿Por qué el cuadrado y no la distancia absoluta, E[|X − μ|]? Porque el cuadrado tiene álgebra: se desarrolla, se deriva, y la varianza de una suma de variables independientes es la suma de sus varianzas (capítulo 9), algo que la distancia absoluta no cumple. Desarrollando el cuadrado y usando la linealidad:

Var(X) = E[X² − 2μX + μ²] = E[X²] − 2μ·E[X] + μ² = E[X²] − μ²

Para el dado, 91/6 − 49/4 = 35/12, y σ ≈ 1,71. Dos propiedades salen igual de rápido: sumar una constante no cambia la dispersión, y multiplicar por a multiplica la varianza por a² (y σ por |a|):

Var(a·X + b) = a²·Var(X)

```python
def varianza(masa):
    mu = esperanza(masa)
    return esperanza(masa, lambda x: (x - mu) ** 2)


print(varianza(dado), round(math.sqrt(varianza(dado)), 4))  # => 35/12 1.7078
print(varianza({3 * x + 10: p for x, p in dado.items()}))  # => 105/4
```

Para el coleccionista, los tramos geométricos tienen varianza (1 − p)/p² (el ejercicio 1 te pide comprobarlo con la serie) y, como **sí** son independientes (lo que pase hasta ver el caso i + 1 no depende de cómo se vieron los anteriores), las varianzas se suman (es el resultado del capítulo 9). Eso responde a la pregunta pendiente:

```python
var_t = sum((1 - Fraction(50 - i, 50)) / Fraction(50 - i, 50) ** 2 for i in range(50))
sigma_t = math.sqrt(var_t)
print(round(sigma_t, 1), round(sigma_t / math.sqrt(10_000), 2))  # => 62.0 0.62
```

Con σ ≈ 62 ejecuciones, la media de 10 000 simulaciones tiene una desviación típica de 62/√10 000 ≈ 0,6 (el capítulo 9 demuestra esta división por √n): una diferencia de unas décimas con la esperanza exacta es lo normal, y la de antes, de menos de una décima, también.

### Las tolerancias como desviación típica

Una resistencia «10 kΩ al 1 %» promete que su error relativo está en [−1 %, +1 %]; para usar su varianza hay que suponer cómo se reparte dentro. Si es **uniforme** en [−t, t], su densidad vale 1/(2t) y

Var = ∫ x²/(2t) dx entre −t y t = t²/3,   así que   σ = t/√3

Con t = 1 %, σ = 0,577 %. Si es **normal con los límites en ±3σ** (lo que da un proceso centrado con un control que deja el 99,7 % dentro), σ = t/3 = 0,333 %. Son dos **hipótesis**, no hechos: el fabricante solo garantiza los límites, y el capítulo 6 de *Fiabilidad y reparación* enseña una tercera población, cribada, con un hueco en el centro. Las dos son las que usará el divisor de referencia de los capítulos 9 a 11: 10 kΩ y 10 kΩ al 1 % desde 5,000 V.

```python
azar = random.Random(2026)
uniformes = [azar.uniform(-0.01, 0.01) for _ in range(100_000)]
normales = [azar.gauss(0, 0.01 / 3) for _ in range(100_000)]
for nombre, xs, teorica in (("uniforme", uniformes, 0.01 / math.sqrt(3)), ("normal", normales, 0.01 / 3)):
    m = sum(xs) / len(xs)
    s = math.sqrt(sum((x - m) ** 2 for x in xs) / len(xs))
    print(nombre, round(100 * s, 3), round(100 * teorica, 3))
```

```text
uniforme 0.577 0.577
normal 0.333 0.333
```

### La fórmula corta y la coma flotante

La fórmula E[X²] − μ² es cómoda en papel y peligrosa en un programa. Si los datos son grandes y su dispersión pequeña, se restan dos números enormes casi iguales y se pierden todas las cifras (la **cancelación** del capítulo 3 de *Cómo funciona un ordenador*). Pasa con marcas de tiempo en nanosegundos, frecuencias de un oscilador, tensiones con un desplazamiento grande:

```python
def var_corta(xs):
    n = len(xs)
    return sum(x * x for x in xs) / n - (sum(xs) / n) ** 2


def var_dos_pasadas(xs):
    m = sum(xs) / len(xs)
    return sum((x - m) ** 2 for x in xs) / len(xs)


azar = random.Random(2026)
marcas = [1e9 + azar.random() for _ in range(10_000)]     # segundos desde 1970, más una fracción
print(abs(var_corta(marcas) - 1 / 12) > 1, round(var_dos_pasadas(marcas), 3))  # => True 0.082
```

La varianza de una uniforme en [0, 1] es 1/12 ≈ 0,083. La fórmula corta da basura (los cuadrados valen 10¹⁸ y la coma flotante solo guarda unas 16 cifras); la de dos pasadas, que resta primero la media, acierta. Si los datos llegan de uno en uno y no caben en memoria, el **algoritmo de Welford** actualiza la media y la suma de cuadrados de las desviaciones en una sola pasada, sin cancelación; es lo que hace `statistics.variance` por dentro con aritmética exacta, y lo que deberías usar en un firmware que calcule la dispersión de un sensor sobre la marcha.

## Momentos, asimetría y curtosis

La esperanza es el primer **momento** (E[X]), la varianza el segundo **centrado** (E[(X − μ)²]). Los siguientes describen la forma, y se dan normalizados por σ para que no tengan unidades:

- **Asimetría** (*skewness*): E[(X − μ)³]/σ³. Cero si la distribución es simétrica; positiva si tiene la cola larga a la derecha, como el coleccionista, los tiempos de respuesta de un servidor o la vida de un componente.
- **Curtosis**: E[(X − μ)⁴]/σ⁴. Vale 3 para la normal, y por eso se suele dar el **exceso de curtosis**, la curtosis menos 3. Positivo significa colas más gruesas que la normal: los valores extremos son más frecuentes de lo que haría pensar σ.

La figura compara cuatro densidades con la misma media (0) y la misma varianza (1): con dos números iguales, formas muy distintas.

![Gráfica de cuatro densidades de probabilidad entre x = −4 y x = 5, todas con media 0 y varianza 1. La uniforme, en gris, es un rectángulo de altura 0,29 entre −1,73 y 1,73, con asimetría 0 y exceso de curtosis −1,2. La normal, en negro, es la campana de altura 0,40 en el centro, con asimetría 0 y exceso de curtosis 0. La de Laplace, en azul, es un pico afilado de altura 0,71 en el cero con dos colas exponenciales a los lados que quedan por encima de la normal más allá de unos ±2,5, con asimetría 0 y exceso de curtosis 3. La exponencial desplazada, en amarillo, empieza en x = −1 con un salto vertical hasta 1 y baja como e elevado a menos (x + 1), con su cola larga a la derecha; tiene asimetría 2 y exceso de curtosis 6.](figures/07-prob-moments-shapes.svg "Cuatro distribuciones con media 0 y varianza 1: la asimetría y la curtosis cuentan lo que σ no dice")

```python
def forma(xs):
    n = len(xs)
    m = sum(xs) / n
    s = math.sqrt(sum((x - m) ** 2 for x in xs) / n)
    asimetria = sum(((x - m) / s) ** 3 for x in xs) / n
    exceso = sum(((x - m) / s) ** 4 for x in xs) / n - 3
    return round(asimetria, 1), round(exceso, 1)


azar = random.Random(2026)
print(forma([azar.uniform(-1, 1) for _ in range(100_000)]))  # => (0.0, -1.2)
print(forma([azar.expovariate(1.0) for _ in range(100_000)]))  # => (2.0, 6.0)
```

La uniforme sale con asimetría 0 y exceso −1,2 (colas «más finas que nada»: no tiene); la exponencial, con 2 y 6, los valores exactos que da su integral. Un aviso: las estimaciones de los momentos altos son **ruidosas**, porque elevar a la cuarta potencia hace que pocos valores extremos manden. Con colas gruesas, la curtosis estimada con mil datos puede salir a la mitad de la real. Por eso en la práctica se describen las colas con **cuantiles** (el p99 de una latencia, el capítulo 5) más que con la curtosis.

## Markov y Chebyshev: acotar sin conocer la distribución

Muchas veces solo tienes la media, o la media y la desviación típica: la hoja de datos de un sensor da su ruido como σ, un monitor da la latencia media. ¿Qué se puede afirmar entonces sobre los valores extremos? Más de lo que parece, y con una demostración de una línea cada una.

**Desigualdad de Markov.** Si X ≥ 0 y a > 0,

P(X ≥ a) ≤ E[X]/a

Demostración: la variable a·I, con I la indicadora de X ≥ a, vale a cuando X ≥ a (y entonces X ≥ a) y 0 cuando no (y X ≥ 0). Así que X ≥ a·I siempre, y tomando esperanzas, E[X] ≥ a·P(X ≥ a). Si la latencia media de un servicio es de 50 ms, como mucho el 10 % de las peticiones tarda 500 ms o más. Sea cual sea la distribución.

**Desigualdad de Chebyshev.** Para cualquier X con media μ y desviación típica σ, y k > 0,

P(|X − μ| ≥ k·σ) ≤ 1/k²

Demostración: aplica Markov a la variable (X − μ)², que es no negativa y tiene esperanza σ²: P((X − μ)² ≥ k²σ²) ≤ σ²/(k²σ²). A dos desviaciones típicas de la media está como mucho el 25 %; a tres, el 11,1 %; a diez, el 1 %.

```python
azar = random.Random(2026)
xs = [azar.expovariate(1.0) for _ in range(100_000)]     # media 1 y σ = 1
for k in (2, 3, 5):
    fuera = sum(abs(x - 1) >= k for x in xs) / len(xs)
    print(k, round(fuera, 4), round(math.exp(-(1 + k)), 4), round(1 / k**2, 4))
```

```text
2 0.0491 0.0498 0.25
3 0.0179 0.0183 0.1111
5 0.0025 0.0025 0.04
```

Para la exponencial de media 1, |X − 1| ≥ k solo puede pasar por arriba (X ≥ 1 + k), con probabilidad exacta e^(−(1 + k)), que la simulación reproduce. La cota de Chebyshev es cinco veces más grande con k = 2 y dieciséis con k = 5: es **muy prudente**. La figura lo muestra en escala logarítmica: las cotas bajan como potencias de a, y la cola real, exponencial, cae mucho más deprisa.

![Gráfica en escala logarítmica vertical, de 10⁻⁵ a 1, frente a a, de 1 a 10, para una variable exponencial de media 1. La curva negra es la probabilidad exacta P(X ≥ a) = e^(−a), una recta descendente en esta escala que pasa de 0,37 en a = 1 a 4,5·10⁻⁵ en a = 10. La curva azul es la cota de Markov, 1/a, que baja despacio hasta 0,1 en a = 10. La curva amarilla discontinua es la cota de Chebyshev, 1/(a − 1)², que empieza fuera de la gráfica por arriba, cruza la de Markov hacia a = 2,6 y llega a 0,012 en a = 10. Las dos cotas quedan siempre por encima de la curva negra, cada vez más lejos.](figures/07-prob-markov-chebyshev.svg "Las cotas de Markov y Chebyshev frente a la cola real de una exponencial: siempre por encima, y muy por encima")

¿Por qué usar una cota tan floja? Porque **vale para todas las distribuciones**, y no se puede mejorar sin saber más. La variable que vale −k o k con probabilidad 1/(2k²) cada uno y 0 en el resto tiene μ = 0 y σ = 1, y P(|X| ≥ k) = 1/k² exactamente:

```python
k = 4
extrema = {-k: Fraction(1, 2 * k * k), 0: 1 - Fraction(1, k * k), k: Fraction(1, 2 * k * k)}
print(esperanza(extrema), varianza(extrema), sum(p for x, p in extrema.items() if abs(x) >= k))  # => 0 1 1/16
```

Si sabes que la variable es normal, puedes decir mucho más: P(|X − μ| ≥ 2σ) = 4,6 %, no 25 %. Pero «suponer normal» es justo lo que no puedes hacer con una latencia o con un error con una pieza que domina (capítulo 9). Chebyshev sirve para dos cosas: dar una garantía cuando no conoces la distribución, y demostrar teoremas; con ella se demuestra en tres líneas la ley de los grandes números del capítulo 10.

## Con el ordenador: los reintentos de un enlace

Vuelve al enlace del principio: cada envío se pierde con probabilidad p = 0,1, de forma independiente; un envío que llega tarda 5 ms, y uno perdido se detecta por tiempo de espera a los 20 ms y se reenvía. Si K es el número de envíos perdidos antes del primero que llega, la latencia es L = 20·K + 5 ms. K cuenta los fallos antes del primer éxito, así que K + 1 es geométrica con probabilidad de éxito 1 − p: E[K] = 1/(1 − p) − 1 = p/(1 − p) y Var(K) = p/(1 − p)². Por linealidad y por la propiedad de la varianza con a = 20:

```python
p = Fraction(1, 10)
e_k, var_k = p / (1 - p), p / (1 - p) ** 2
e_l, sigma_l = 20 * e_k + 5, 20 * math.sqrt(var_k)
print(round(float(e_l), 3), round(sigma_l, 3), round(float(1 / (1 - p)), 4))  # => 7.222 7.027 1.1111
```

Un mensaje tarda de media 7,22 ms, con σ = 7,03 ms, y cada mensaje cuesta de media 1,11 envíos: el 11 % de ancho de banda extra que hay que reservar. Ahora la pregunta de la cola: ¿qué fracción de los mensajes tarda 50 ms o más? Con la distribución exacta, P(K ≥ k) = pᵏ, porque los k primeros envíos se pierden; tardar 50 ms o más es K ≥ 3, con probabilidad 0,001. Chebyshev, solo con la media y σ, dice que P(L ≥ 50) ≤ P(|L − 7,22| ≥ 42,78) ≤ (σ/42,78)²:

```python
cota = (sigma_l / (50 - float(e_l))) ** 2
azar = random.Random(2026)


def latencia(azar, p=0.1):
    k = 0
    while azar.random() < p:
        k += 1
    return 20 * k + 5


muestra = [latencia(azar) for _ in range(100_000)]
print(round(cota, 4), sum(x >= 50 for x in muestra) / len(muestra))  # => 0.027 0.00124
print(abs(sum(muestra) / len(muestra) - float(e_l)) < 3 * sigma_l / math.sqrt(len(muestra)))  # => True
```

La simulación da 0,00124 frente a la milésima exacta. ¿Es mucho? Una fracción estimada con n casos tiene un error típico de √(p·(1 − p)/n) (capítulo 9), aquí √(0,001·0,999/100 000) ≈ 0,0001: la diferencia es de 2,4 errores típicos, grande pero no rara (con un modelo normal del error, algo así pasa en uno de cada sesenta sorteos), y la media sí cae dentro de tres errores típicos de la exacta. Contar sucesos raros con pocos casos es impreciso, y el capítulo 11 enseña a hacerlo mejor. Chebyshev promete «como mucho un 2,7 %»: veintisiete veces más, pero sin saber nada de la distribución. Si mañana las pérdidas llegan **a ráfagas** (una interferencia que tumba diez envíos seguidos), K deja de ser geométrica y la milésima deja de valer; la cota de Chebyshev sigue valiendo con la media y la σ que midas, porque no depende de la forma. Esa es la elección real entre un modelo y una cota: el modelo da cifras ajustadas mientras sus hipótesis se cumplan; la cota da cifras flojas que no se rompen.

## Resumen

- La **esperanza** E[X] = Σ x·p(x) (o ∫ x·f(x) dx) es el centro de masas de la distribución; la media de muchas repeticiones se le acerca (capítulo 10). Puede no existir: la espera exponencial sin máximo tiene esperanza infinita, y entonces ningún promedio la estima.
- E[g(X)] = Σ g(x)·p(x), pero en general E[g(X)] ≠ g(E[X]); con g convexa, E[g(X)] ≥ g(E[X]) (Jensen): el ruido de media cero disipa potencia.
- **Linealidad**: E[aX + bY] = a·E[X] + b·E[Y] siempre, sin independencia. Con **indicadoras** (E[I] = P(A)) da en una línea el número medio de aciertos de una permutación (1), el coleccionista (n·Hₙ ≈ n·ln n) o el cumpleaños (24,6 personas).
- Para una variable con valores 1, 2, 3…, E[N] = Σₖ≥₀ P(N > k). La geométrica tiene esperanza 1/p y varianza (1 − p)/p².
- **Varianza**: Var(X) = E[(X − μ)²] = E[X²] − μ², σ = √Var; Var(aX + b) = a²·Var(X). Una tolerancia ±t uniforme tiene σ = t/√3; normal con los límites en ±3σ, σ = t/3 (hipótesis, no hechos).
- En el ordenador, la varianza se calcula restando primero la media (o con Welford): E[X²] − μ² pierde todas las cifras con datos grandes y poco dispersos.
- **Asimetría** y **exceso de curtosis** describen la forma (normal: 0 y 0; exponencial: 2 y 6); sus estimaciones son ruidosas, y las colas se describen mejor con cuantiles.
- **Markov**: P(X ≥ a) ≤ E[X]/a para X ≥ 0. **Chebyshev**: P(|X − μ| ≥ kσ) ≤ 1/k². Valen para cualquier distribución, no se pueden mejorar sin más información y son muy prudentes frente a una distribución concreta.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. La geométrica por dentro. Demuestra que si N es el número de intentos hasta el primer éxito, con probabilidad p en cada uno, Var(N) = (1 − p)/p². Pista: calcula E[N(N − 1)] derivando dos veces la serie geométrica.</summary>

Con q = 1 − p, P(N = k) = q^(k−1)·p. La serie geométrica Σₖ≥₀ qᵏ = 1/(1 − q), derivada dos veces respecto a q (capítulo 17 de *Cálculo*: una serie de potencias se deriva término a término dentro de su radio de convergencia), da Σₖ≥₂ k(k − 1)·q^(k−2) = 2/(1 − q)³. Entonces

E[N(N − 1)] = Σ k(k − 1)·q^(k−1)·p = p·q·Σ k(k − 1)·q^(k−2) = 2pq/p³ = 2q/p²

y como E[N(N − 1)] = E[N²] − E[N], E[N²] = 2q/p² + 1/p. Por último,

Var(N) = E[N²] − E[N]² = 2q/p² + 1/p − 1/p² = (2q + p − 1)/p² = q/p²

porque p − 1 = −q. Compruébalo con fracciones sumando la serie hasta un término grande:

```python
p = Fraction(1, 5)
masa_geo = {k: (1 - p) ** (k - 1) * p for k in range(1, 400)}
print(float(esperanza(masa_geo)), round(float(varianza(masa_geo)), 6))  # => 5.0 20.0
```

Con p = 1/5, E[N] = 5 y Var(N) = (4/5)/(1/25) = 20; la serie truncada en 400 términos coincide hasta la sexta cifra (lo que falta es del orden de 0,8⁴⁰⁰). La varianza es grande frente a la media: una geométrica con éxito poco probable es muy dispersa, que es lo que hace caros los últimos cromos.
</details>

<details class="ej" markdown="1">
<summary>2. Cubrir dos veces. En el generador de pruebas con n = 50 casos, ¿cuántas ejecuciones hacen falta, en promedio, para que cada caso haya salido al menos dos veces? Simúlalo y compáralo con n·Hₙ. ¿Cuánto más cuesta la segunda cobertura que la primera?</summary>

La linealidad por tramos ya no basta, porque el estado no es solo «cuántos casos he visto» sino cuántos llevan una y cuántos dos visitas. Pero la simulación es directa:

```python
def hasta_dos_veces(n, azar):
    cuenta, completos, t = [0] * n, 0, 0
    while completos < n:
        caso = azar.randrange(n)
        cuenta[caso] += 1
        completos += cuenta[caso] == 2
        t += 1
    return t


azar = random.Random(2027)
dobles = [hasta_dos_veces(50, azar) for _ in range(5_000)]
media_doble = sum(dobles) / len(dobles)
print(round(media_doble), round(media_doble - float(coleccionista(50))))  # => 325 100
```

Hacen falta unas 325 ejecuciones, unas 100 más que para la primera cobertura (225): un 44 % más, no el doble. Tiene explicación: cuando acabas la primera cobertura, casi todos los casos llevan ya varias visitas (la media es 225/50 = 4,5 por caso), y solo los últimos en aparecer necesitan su segunda. El resultado asintótico conocido (Newman y Shepp, 1960) es que cubrir m veces cuesta n·ln n + (m − 1)·n·ln ln n + O(n): el término de la segunda cobertura crece como n·ln ln n, mucho más despacio que el primero. Moraleja para el *fuzzing*: pasar de «cada caso al menos una vez» a «al menos dos» es barato; lo caro es la primera.
</details>

<details class="ej" markdown="1">
<summary>3. El margen de un búfer. Un microcontrolador recibe por la UART ráfagas de bytes cuyo tamaño tiene media 40 bytes y desviación típica 12 bytes; no se sabe nada más de la distribución. ¿Qué tamaño de búfer garantiza, con lo que sabes, que se desborda como mucho en el 1 % de las ráfagas? ¿Y si supieras que el tamaño es normal?</summary>

Sin la distribución, solo hay Chebyshev. P(|X − 40| ≥ 12k) ≤ 1/k², y para que sea ≤ 0,01 hace falta k = 10: un búfer de 40 + 10·12 = 160 bytes. Si te preocupa solo la cola de arriba, la versión unilateral de Chebyshev (desigualdad de Cantelli), P(X − μ ≥ kσ) ≤ 1/(1 + k²), afina un poco: 1/(1 + k²) = 0,01 da k = √99 ≈ 9,95, prácticamente lo mismo.

Si el tamaño fuera normal, el cuantil del 99 % está a 2,326 desviaciones típicas (capítulo 5):

```python
from statistics import NormalDist

z = NormalDist().inv_cdf(0.99)
print(round(z, 3), math.ceil(40 + z * 12), 40 + 10 * 12)  # => 2.326 68 160
```

68 bytes frente a 160: la hipótesis de normalidad «ahorra» 92 bytes. La pregunta de ingeniería es si te la puedes creer. Un tamaño de ráfaga es positivo, está acotado por el protocolo y suele tener asimetría positiva (de vez en cuando llega un paquete largo), así que la normal subestima la cola derecha. Lo razonable: medir la distribución real en el banco (un histograma de unos miles de ráfagas, con su percentil 99,9 %) y dimensionar con eso y un margen; y si no puedes medir, o el desbordamiento corrompe algo crítico, los 160 bytes de Chebyshev son la única cifra que puedes defender. En un ATmega328P, con 2 KB de RAM, la diferencia importa, y es exactamente la elección entre modelo y cota del final del capítulo.
</details>
