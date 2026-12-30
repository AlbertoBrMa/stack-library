# La ley de los grandes números y el teorema central del límite

Un firmware lee un sensor con ruido y promedia las lecturas para dar un valor estable. ¿Funciona siempre? ¿Cuántas lecturas hacen falta para ganar una cifra? Y cuando promedias, ¿por qué el error del promedio tiene siempre forma de campana, aunque el ruido del sensor no la tenga? Los capítulos anteriores han usado las respuestas sin demostrarlas: que la media de muchas tiradas se acerca a la esperanza (capítulo 7), que el error de la media baja como 1/√n (capítulo 9), que diez resistencias en serie dan una suma casi normal (ejercicio 2 del capítulo 9). Detrás hay dos teoremas, los más importantes de la probabilidad.

La **ley de los grandes números** dice que la media de muchas repeticiones independientes se acerca a la esperanza. El **teorema central del límite** dice **cómo** se reparte el error de esa media: como una normal, sea cual sea la distribución de partida, siempre que se cumplan unas hipótesis. En este capítulo verás los dos simulados y enunciados con sus hipótesis, demostrarás la ley débil con la desigualdad de Chebyshev, medirás la velocidad de convergencia, verás fallar los dos teoremas con la distribución de Cauchy, entenderás por qué el ruido térmico de una resistencia es gaussiano y aprenderás cuándo vale la aproximación normal a la binomial.

## La ley débil de los grandes números

Sean X₁, X₂, … variables **independientes** con la **misma distribución**, de media μ y varianza σ² finita (lo que se abrevia *i.i.d.*: independientes e idénticamente distribuidas), y x̄ₙ = (X₁ + … + Xₙ)/n su media. La **ley débil** dice que, para cualquier margen ε > 0,

P(|x̄ₙ − μ| ≥ ε) → 0  cuando n → ∞

La probabilidad de que la media se separe de μ más de lo que tú elijas acaba siendo tan pequeña como quieras. La demostración, con lo que ya tienes, es de dos líneas. Por el capítulo 9, E[x̄ₙ] = μ y Var(x̄ₙ) = σ²/n. Por Chebyshev (capítulo 7):

P(|x̄ₙ − μ| ≥ ε) ≤ Var(x̄ₙ)/ε² = σ²/(n·ε²) → 0

Esta versión pide varianza finita; existe una demostración más larga que solo pide que exista la media. Compruébala con uniformes en [0, 1] (μ = 1/2, σ² = 1/12) y un margen ε = 0,05: repite muchas veces el experimento de promediar n valores y cuenta qué fracción de las medias cae fuera del margen.

```python
import math
import random
from fractions import Fraction
from statistics import NormalDist

PHI = NormalDist()                       # normal estándar, para contrastar


def fuera_del_margen(n, repeticiones, eps, azar):
    fuera = 0
    for _ in range(repeticiones):
        media = sum(azar.random() for _ in range(n)) / n
        fuera += abs(media - 0.5) >= eps
    return fuera / repeticiones


azar = random.Random(2026)
for n in (10, 100, 1000):
    cota = (1 / 12) / (n * 0.05**2)
    print(n, fuera_del_margen(n, 2000, 0.05, azar), round(min(cota, 1), 3))
```

```text
10 0.592 1
100 0.091 0.333
1000 0.0 0.033
```

Con 10 valores, la media se sale del margen seis veces de cada diez; con 100, nueve de cada cien; con 1000, ninguna de las 2000 repeticiones. La cota de Chebyshev siempre está por encima, y muy por encima: sirve para demostrar que la probabilidad tiende a cero, no para calcularla. La cifra buena la dará el teorema central del límite.

## La ley fuerte y lo que significa «converger»

La ley débil habla de cada n por separado: para un n grande, es improbable que la media esté lejos. No dice nada de una **trayectoria** concreta: de si la media de **tu** secuencia de tiradas, mirada según crece n, acaba quedándose cerca de μ para siempre. Eso lo dice la **ley fuerte**:

P(x̄ₙ → μ cuando n → ∞) = 1

Con probabilidad 1, la sucesión de medias de una secuencia concreta converge a μ, en el sentido de los límites del capítulo 17 de *Cálculo*. Basta que las variables sean i.i.d. y tengan media finita (es el teorema de Kolmogórov; la demostración necesita herramientas de teoría de la medida que este libro no usa, y se omite). La diferencia con la débil es sutil: la débil permite, en principio, que una trayectoria se aleje de vez en cuando para siempre, siempre que esos alejamientos sean cada vez más raros; la fuerte lo descarta. Para ingeniería, la consecuencia es la que importa: **una sola simulación larga** converge, y no hace falta repetirla muchas veces para que su media valga.

La figura muestra cinco trayectorias de la media de uniformes, que se cierran alrededor de 1/2, y cinco de la distribución de Cauchy, que la sección de los contraejemplos explicará.

![Dos gráficas, una encima de otra, con el número de valores promediados n en escala logarítmica de 1 a 100 000 en horizontal. Arriba, cinco trayectorias azules de la media de n uniformes en [0, 1]: empiezan dispersas entre 0,1 y 1 y se van cerrando hasta quedar pegadas a la línea discontinua de 0,5; dos curvas grises finas, 0,5 ± 2·σ/√n, forman un embudo que las contiene casi siempre. Abajo, cinco trayectorias amarillas de la media de n variables de Cauchy, con el eje vertical de −10 a 10: no se cierran nunca, siguen dando saltos bruscos a n = 10 000 y a n = 50 000, y alguna se sale del recuadro.](figures/10-prob-running-means.svg "La media de uniformes converge con el embudo de σ/√n; la media de Cauchy no converge nunca")

## La velocidad: 1/√n

La ley de los grandes números dice que la media converge; el capítulo 9 dijo a qué ritmo: su desviación típica es σ/√n. Para dividir el error entre 10 hacen falta **100 veces** más datos. Es lento, y es la característica que define a todo lo que se basa en promediar: el Monte Carlo (capítulo 11), las encuestas, el promediado de un osciloscopio, el ruido de un ADC sobremuestreado. Se ve como una recta de pendiente −1/2 en escala log-log, la misma forma de medir el orden de un método numérico que usó el capítulo 13 de *Cálculo*:

```python
def error_cuadratico_medio(n, repeticiones, azar):
    total = 0.0
    for _ in range(repeticiones):
        media = sum(azar.random() for _ in range(n)) / n
        total += (media - 0.5) ** 2
    return math.sqrt(total / repeticiones)


def pendiente(xs, ys):
    """Pendiente de la recta de mínimos cuadrados de log(y) frente a log(x)."""
    lx, ly = [math.log(x) for x in xs], [math.log(y) for y in ys]
    mx, my = sum(lx) / len(lx), sum(ly) / len(ly)
    return sum((a - mx) * (b - my) for a, b in zip(lx, ly)) / sum((a - mx) ** 2 for a in lx)


azar = random.Random(2026)
ns = [10, 40, 160, 640, 2560]
errores = [error_cuadratico_medio(n, 300, azar) for n in ns]
print(round(pendiente(ns, errores), 2), round(errores[0] * math.sqrt(10) / math.sqrt(1 / 12), 2))  # => -0.5 1.05
```

La pendiente medida es −0,5 y, para n = 10, el error cuadrático medio es 1,05 veces el σ/√n teórico (con 300 repeticiones, la propia estimación del error tiene un error de alrededor del 4 %). Cada cifra decimal de más cuesta multiplicar los datos por cien. Hay técnicas para hacerlo mejor (reducir σ, que es lo que harán las técnicas de reducción de varianza del capítulo 11, o no promediar al azar, el cuasi Monte Carlo), pero ninguna cambia el exponente de un promedio de valores independientes.

## El teorema central del límite

La ley de los grandes números dice que el error de la media tiende a cero; la desviación típica, que es del orden de σ/√n. Falta la **forma**: si amplificas el error multiplicándolo por √n, ¿qué distribución tiene? El **teorema central del límite** responde:

Si X₁, X₂, … son i.i.d. con media μ y varianza σ² finita y positiva, entonces para todo z

P((x̄ₙ − μ)/(σ/√n) ≤ z) → Φ(z)  cuando n → ∞

donde Φ es la función de distribución de la normal estándar. Dicho de otra forma: para n grande, x̄ₙ es aproximadamente N(μ, σ²/n), y la suma X₁ + … + Xₙ, aproximadamente N(nμ, nσ²). **No importa la distribución de partida**: uniforme, exponencial, de Bernoulli, la que sea, mientras tenga varianza finita. Es la razón por la que la normal aparece en todas partes: cualquier magnitud que sea la suma de muchas contribuciones pequeñas e independientes es casi normal.

Las tres hipótesis importan, y cada una tiene su contraejemplo: la **independencia** (si las variables están correlacionadas, la varianza de la suma no es nσ² y la forma puede ser otra), la **misma distribución** (se puede relajar, con la condición de Lindeberg, que en esencia pide que ningún sumando domine a los demás; si una partida domina, la suma se parece a esa partida) y la **varianza finita** (la Cauchy de más abajo). La demostración clásica usa la función característica (la transformada de Fourier de la densidad, capítulo 5 de *Señales y control*): la de una suma de independientes es el producto de las de cada sumando, y con un desarrollo de Taylor de segundo orden se ve que tiende a la de la normal, e^(−t²/2). Se omite aquí; la idea es que, al sumar, solo sobreviven la media y la varianza de cada sumando, y la forma del resto se diluye.

### Simulado

¿Cuánto tiene que valer n? Depende de la distribución de partida, y se puede medir. Con la suma de n exponenciales de media 1, la distribución exacta de la suma es conocida (es la distribución gamma, la del tiempo hasta la n-ésima llegada de un proceso de Poisson): P(Sₙ ≤ x) = 1 − e^(−x)·Σₖ<ₙ xᵏ/k!. Con ella se calcula exactamente cuánto se separa de la normal, con la **distancia de Kolmogórov**: la mayor diferencia vertical entre las dos funciones de distribución.

```python
def gamma_cdf(x, n):
    """P(S ≤ x) para la suma S de n exponenciales de media 1."""
    if x <= 0:
        return 0.0
    termino = suma = 1.0
    for k in range(1, n):
        termino *= x / k
        suma += termino
    return 1 - math.exp(-x) * suma


def distancia_exponencial(n, puntos=4000):
    zs = [-5 + 10 * i / puntos for i in range(puntos + 1)]
    return max(abs(gamma_cdf(n + z * math.sqrt(n), n) - PHI.cdf(z)) for z in zs)


print([round(distancia_exponencial(n), 3) for n in (1, 2, 10, 30, 100)])  # => [0.159, 0.094, 0.042, 0.024, 0.013]
```

Una sola exponencial se separa de la normal 0,16 en su peor punto; la suma de 100, solo 0,013. La figura muestra cómo la forma se acerca a la campana: con n = 1, la exponencial con su cola derecha; con n = 2 y n = 10, cada vez más simétrica; con n = 50, casi indistinguible.

![Cuatro histogramas en una cuadrícula de dos por dos, de la suma estandarizada de n exponenciales de media 1, con 20 000 sumas cada uno y el eje horizontal de −3 a 4. Encima de cada uno, en negro, la densidad de la normal estándar. Con n = 1, las barras azules empiezan en −1 con un pico alto y caen con una cola larga a la derecha, muy distintas de la campana. Con n = 2, el pico se separa del borde pero la asimetría es clara. Con n = 10, la campana casi coincide, con el máximo algo desplazado a la izquierda y la cola derecha algo más gruesa. Con n = 50, las barras siguen la normal casi exactamente.](figures/10-prob-clt-exponential.svg "El teorema central del límite en acción: la suma estandarizada de exponenciales se acerca a la normal al crecer n")

La velocidad depende de la forma de partida. Con uniformes, que son simétricas, la convergencia es mucho más rápida; con sumandos de Bernoulli (cara o cruz), la suma es discreta y su función de distribución avanza a saltos que no pueden pegarse a una curva continua más que el tamaño del salto. La figura siguiente mide las tres distancias, calculadas de forma exacta con la distribución de cada suma, en escala log-log.

![Gráfica log-log de la distancia de Kolmogórov entre la suma estandarizada de n variables y la normal, frente a n de 1 a 100. Tres series de puntos unidos: Bernoulli con p = 1/2 en amarillo, que empieza en 0,34 y baja con pendiente −1/2 hasta 0,04; exponencial en azul, que empieza en 0,16 y baja también con pendiente −1/2 hasta 0,013; y uniforme en negro, que empieza en 0,057 y baja mucho más deprisa, con pendiente −1, hasta 0,0009 en n = 30. Una recta discontinua gris marca la cota de Berry-Esseen para la exponencial, 1,15/√n, que queda siempre por encima de la serie azul.](figures/10-prob-clt-distance.svg "Qué deprisa se acerca a la normal: como 1/√n con asimetría o con saltos, como 1/n con simetría")

La asimetría frena la convergencia: con sumandos asimétricos, la distancia baja como 1/√n, y con simétricos y continuos, como 1/n. Para la práctica, la regla útil es esta: la parte central de la distribución de una suma se vuelve normal enseguida (con diez sumandos de casi cualquier cosa), y las **colas** tardan mucho más, sobre todo con sumandos asimétricos. El p99 de los tres servicios del capítulo 9 era justo eso: con tres lognormales, la normal acertaba el centro y fallaba la cola.

## Berry-Esseen: cuánto falta

¿Hay una cota que diga cuánto puede separarse la suma de la normal con un n dado? La da el **teorema de Berry-Esseen** (Andrew Berry, 1941; Carl-Gustav Esseen, 1942): si además el tercer momento absoluto ρ₃ = E[|X − μ|³] es finito,

sup_z |P((x̄ₙ − μ)/(σ/√n) ≤ z) − Φ(z)| ≤ C·ρ₃/(σ³·√n)

con una constante C universal. Su valor exacto no se conoce; la mejor cota publicada para variables i.i.d. es C ≤ 0,4748 (Irina Shevtsova, 2011), y se sabe que no puede ser menor que 0,4097 (Esseen, 1956). Dos lecturas: la distancia baja **como 1/√n como mucho**, y el factor ρ₃/σ³ mide cuánto pesan las colas y la asimetría. Para la exponencial de media 1, ρ₃ = 12/e − 2 ≈ 2,41 (es una integral por partes):

```python
rho3_exp = 12 / math.e - 2
for n in (10, 100):
    print(n, round(0.4748 * rho3_exp / math.sqrt(n), 3), round(distancia_exponencial(n), 3))
```

```text
10 0.363 0.042
100 0.115 0.013
```

La cota se cumple con mucho margen: es una garantía para el peor caso de todas las distribuciones con ese ρ₃/σ³, no una estimación. Como Chebyshev, su valor está en que vale siempre.

## Cuando no hay convergencia: Cauchy

La distribución de **Cauchy** tiene densidad f(x) = 1/(π·(1 + x²)): una campana simétrica alrededor de 0 que se parece a la normal a primera vista, pero con colas que caen como 1/x², tan despacio que la integral de |x|·f(x) diverge (como la de 1/x, capítulo 15 de *Cálculo*). **No tiene esperanza**, y por tanto tampoco varianza. Aparece en física (el perfil de una línea espectral, la respuesta de un circuito resonante a una frecuencia aleatoria) y como cociente de dos normales independientes de media cero, que es lo que sale al dividir dos medidas con ruido cuando el denominador puede pasar por cero. Se genera con la transformada inversa del capítulo 6, X = tan(π·(U − 1/2)).

Su propiedad que lo rompe todo: la media de n variables de Cauchy independientes **es otra Cauchy igual de dispersa**. Promediar no reduce nada. Compruébalo con el rango intercuartílico (la distancia entre los cuantiles 25 % y 75 %, una medida de dispersión que existe aunque no exista la varianza), que para la Cauchy estándar vale exactamente 2:

```python
def cauchy(azar):
    return math.tan(math.pi * (azar.random() - 0.5))


def rango_intercuartilico(xs):
    xs = sorted(xs)
    return xs[3 * len(xs) // 4] - xs[len(xs) // 4]


azar = random.Random(2026)
rangos = [rango_intercuartilico([sum(cauchy(azar) for _ in range(n)) / n for _ in range(2000)])
          for n in (1, 10, 100, 1000)]
print([round(r, 1) for r in rangos])  # => [1.9, 2.1, 2.0, 2.0]
```

Con una variable o con la media de mil, la dispersión es la misma, unas 2 unidades. Ni ley de los grandes números ni teorema central del límite: falta la hipótesis de la media (y la de la varianza). La explicación intuitiva está en las colas: entre n valores de Cauchy, el más grande en valor absoluto es del orden de n, así que su contribución a la media, del orden de n/n = 1, no se diluye nunca. Es la trayectoria amarilla de la primera figura: cada salto es un valor gigante que llega y desplaza la media entera.

Entre la normal y la Cauchy hay un caso intermedio que aparece en la práctica: distribuciones con **media finita pero varianza infinita**, como una Pareto con exponente entre 1 y 2 (tamaños de ficheros, duraciones de algunas conexiones, el tamaño de los clientes de un servicio). La ley de los grandes números se cumple, pero despacio, y el teorema central del límite en su forma normal no: la suma, bien escalada, tiende a otras distribuciones (las **estables** de Lévy), con colas gruesas. La consecuencia práctica es la misma que con la espera exponencial del capítulo 7: antes de promediar datos, mira si sus colas son tan gruesas que la media que calculas está dominada por unos pocos valores.

## Por qué el ruido térmico es gaussiano

El capítulo 23 de *Electrónica analógica* dio el ruido térmico de una resistencia, v = √(4kTRB), y su valor eficaz. Falta su distribución: ¿por qué, si mides la tensión de ruido en instantes al azar, el histograma es una campana? La tensión en bornes en cada instante es la suma de las contribuciones de un número enorme de electrones (un cubo de cobre de un milímetro de lado tiene del orden de 10²⁰ electrones libres), cada uno moviéndose al azar por la agitación térmica y chocando con la red unas 10¹³ o 10¹⁴ veces por segundo, de forma prácticamente independiente de los demás. Ninguno domina. Son exactamente las condiciones del teorema central del límite, con un n tan grande que la normalidad es perfecta para cualquier fin práctico.

Con eso, el valor eficaz basta para dar probabilidades. Para la resistencia de 10 kΩ a 300 K en 20 kHz de ancho de banda (los datos de referencia del libro), con k = 1,380649·10⁻²³ J/K exacta desde la redefinición del SI de 2019:

```python
k_B = 1.380649e-23                      # J/K, exacta
q_e = 1.602176634e-19                   # C, exacta
sigma_v = math.sqrt(4 * k_B * 300 * 10e3 * 20e3)
p_fuera = 2 * (1 - PHI.cdf(3.3))
print(round(sigma_v * 1e6, 2), round(p_fuera * 100, 3))  # => 1.82 0.097
```

1,82 µV eficaces, que para ruido gaussiano son también su desviación típica (la media es cero). El convenio de contar el ruido pico a pico como 6,6 veces el eficaz que usó el capítulo 23 de *Electrónica analógica* sale de aquí: un valor gaussiano se sale de ±3,3σ solo el 0,097 % del tiempo, así que en un osciloscopio la banda de ruido ocupa unos 6,6σ de alto, salvo picos raros. El convenio es una consecuencia de la normalidad; con un ruido no gaussiano, la relación entre el eficaz y el pico a pico sería otra.

### Cuando el ruido no es gaussiano

El argumento pide **muchas** contribuciones por intervalo de observación, y eso no siempre se cumple. El **ruido de disparo** (capítulo 23 de *Electrónica analógica*) es el de una corriente que cruza una barrera electrón a electrón: el número de cargas que llega en un intervalo es una variable de Poisson (capítulo 4), de media λ = I·t/q y asimetría 1/√λ, que solo es casi normal cuando λ es grande. Con 1 nA y un intervalo de 1 µs llegan unos 6000 electrones y la asimetría es de 0,013: normal. Con 1 fA (la corriente de entrada de un operacional CMOS) y 1 ms llegan unos 6:

```python
for corriente, intervalo in ((1e-9, 1e-6), (1e-15, 1e-3)):
    lam = corriente * intervalo / q_e
    print(round(lam, 1), round(1 / math.sqrt(lam), 3))
```

```text
6241.5 0.013
6.2 0.4
```

Con seis cargas por intervalo, la distribución es una Poisson claramente asimétrica (asimetría 0,4), y el ruido no es gaussiano. Es lo que pasa en los detectores que cuentan fotones uno a uno o en las medidas de corrientes de femtoamperios: allí no vale «±3,3σ», y hay que trabajar con la distribución de Poisson directamente. La normalidad del ruido es una consecuencia de un teorema con hipótesis, y conviene comprobar que se cumplen.

## La aproximación normal a la binomial

El número de placas defectuosas en un lote de n placas, con un 2 % de defectuosas independientes (los datos de los capítulos 1 y 4), es binomial: la suma de n variables de Bernoulli. Por el teorema central del límite, para n grande es aproximadamente N(np, np(1 − p)). Con n = 500: media 10, varianza 9,8. ¿Qué probabilidad hay de encontrar 15 o más defectuosas, el umbral a partir del cual el control de calidad para la línea?

```python
n, p = 500, 0.02
exacta = 1 - sum(Fraction(math.comb(n, k)) * Fraction(1, 50) ** k * Fraction(49, 50) ** (n - k) for k in range(15))
aprox = NormalDist(n * p, math.sqrt(n * p * (1 - p)))
poisson = 1 - sum(math.exp(-10) * 10**k / math.factorial(k) for k in range(15))
print(round(float(exacta), 4), round(1 - aprox.cdf(15), 4), round(1 - aprox.cdf(14.5), 4), round(poisson, 4))  # => 0.0814 0.0551 0.0753 0.0835
```

La probabilidad exacta, calculada con fracciones, es del 8,14 %. La normal «tal cual» da 5,51 %: se equivoca un tercio. El motivo es que la binomial es discreta: P(X ≥ 15) es la masa de los valores 15, 16, …, y la normal reparte la masa del valor 15 entre 14,5 y 15,5. La **corrección de continuidad** consiste en evaluar la normal en el punto medio, 14,5: da 7,53 %, mucho mejor. Lo que queda de error es la asimetría: con p = 0,02 la binomial tiene la cola derecha más gruesa que la normal, y la normal la subestima. La aproximación de **Poisson** (capítulo 4), con λ = np = 10, da 8,35 %: para p pequeña es mejor que la normal, porque conserva la asimetría.

Las reglas prácticas que se repiten (la normal vale si np y n(1 − p) pasan de 5, o de 10) son orientativas; aquí np = 10 y la cola todavía se equivoca un 7 % incluso con la corrección. Hoy calcular la binomial exacta cuesta un milisegundo: usa la aproximación para entender el orden de magnitud y la exacta para decidir.

## Con el ordenador: el plazo de una tanda de trabajos

Un servidor de integración continua ejecuta cada noche una tanda de n trabajos, uno detrás de otro. Cada trabajo dura un tiempo lognormal de mediana 3 minutos y dispersión logarítmica 0,6 (media 3,59 min, σ = 2,36 min), independiente de los demás. ¿Qué plazo hay que dar a la tanda para que se cumpla el 99 % de las noches? Por el teorema central del límite, la duración total es aproximadamente normal con media n·μ y desviación típica σ·√n, y el plazo del 99 % es n·μ + 2,326·σ·√n. ¿Se cumple de verdad el 99 %?

```python
MEDIANA, DISPERSION = 3.0, 0.6
mu_t = MEDIANA * math.exp(DISPERSION**2 / 2)
sigma_t = mu_t * math.sqrt(math.exp(DISPERSION**2) - 1)
z99 = PHI.inv_cdf(0.99)
print(round(mu_t, 2), round(sigma_t, 2))  # => 3.59 2.36


def incumplimiento(n, noches, azar):
    plazo = n * mu_t + z99 * sigma_t * math.sqrt(n)
    tarde = 0
    for _ in range(noches):
        tarde += sum(azar.lognormvariate(math.log(MEDIANA), DISPERSION) for _ in range(n)) > plazo
    return round(plazo, 1), tarde / noches


azar = random.Random(2026)
for n in (5, 20, 100):
    print(n, incumplimiento(n, 20_000, azar))
```

```text
5 (30.3, 0.02365)
20 (96.4, 0.0205)
100 (414.2, 0.01455)
```

Con 5 trabajos, el plazo «del 99 %» se incumple el 2,4 % de las noches: más del doble de lo prometido. Con 20, el 2,05 %; con 100, el 1,46 %. El teorema central del límite funciona, en el sentido de que el incumplimiento se acerca al 1 %, pero en la **cola** se acerca despacio, porque los sumandos son asimétricos: es la distancia de Kolmogórov de antes, que con sumandos asimétricos baja como 1/√n, vista justo donde importa. Con 20 000 noches simuladas, el error típico de cada fracción es de un 0,1 % (√(0,02·0,98/20 000)): las diferencias son reales.

Tres maneras de hacerlo bien, de más a menos cómoda: simular la suma con la distribución medida de los trabajos (como aquí) y tomar su percentil 99; usar una aproximación que respete la asimetría (la suma de lognormales se aproxima mejor con otra lognormal con la misma media y varianza que con una normal); o, si solo tienes la media y la σ y no puedes suponer nada más, la cota de Cantelli (Chebyshev de un solo lado, ejercicio 3 del capítulo 7), que garantiza el 99 % con media + 9,95·σ·√n, un plazo mucho mayor. El teorema central del límite da la forma del centro gratis; las colas hay que ganárselas.

## Resumen

- **Ley débil**: con X₁, X₂, … i.i.d. de media μ y varianza finita, P(|x̄ₙ − μ| ≥ ε) → 0; la demostración es Chebyshev con Var(x̄ₙ) = σ²/n. **Ley fuerte**: la media de una trayectoria concreta converge a μ con probabilidad 1 (basta media finita): una simulación larga vale.
- El error de la media baja como **σ/√n**: cada cifra decimal más cuesta cien veces más datos. Se ve como pendiente −1/2 en log-log.
- **Teorema central del límite**: con i.i.d. de varianza finita y positiva, (x̄ₙ − μ)/(σ/√n) tiende a N(0, 1), sea cual sea la distribución de partida. Hipótesis: independencia, misma distribución (relajable si ningún sumando domina) y varianza finita.
- La convergencia es rápida en el centro y lenta en las colas: la distancia de Kolmogórov baja como 1/√n con sumandos asimétricos o discretos y como 1/n con simétricos y continuos. **Berry-Esseen** la acota por C·ρ₃/(σ³√n), con C ≤ 0,4748.
- La **Cauchy** no tiene media: la media de n Cauchy es otra Cauchy igual de dispersa, y ninguno de los dos teoremas se aplica. Con varianza infinita pero media finita, la ley se cumple despacio y el límite no es normal.
- El **ruido térmico** es gaussiano porque suma muchísimas contribuciones independientes; de ahí el pico a pico de unos 6,6σ. El ruido de disparo con pocas cargas por intervalo es Poisson, no gaussiano.
- La **normal aproxima la binomial** con la corrección de continuidad (evaluar en k − 1/2); con p pequeña, Poisson es mejor; y hoy la exacta es barata.
- Un plazo o un percentil calculado con la normal subestima las colas de sumas de pocos sumandos asimétricos: simula o usa aproximaciones que respeten la asimetría.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Cuántas lecturas promediar. Un sensor de presión da lecturas con ruido de σ = 0,8 kPa, independiente entre lecturas. ¿Cuántas lecturas hay que promediar para que, con un 95 % de probabilidad, el promedio esté a menos de 0,1 kPa del valor verdadero? Compara la respuesta del teorema central del límite con la de Chebyshev.</summary>

Con el teorema central del límite, el promedio es aproximadamente N(μ, σ²/n), y queremos 1,96·σ/√n ≤ 0,1, es decir, n ≥ (1,96·0,8/0,1)² ≈ 246. Con Chebyshev, que no supone nada de la forma, P(|x̄ − μ| ≥ 0,1) ≤ σ²/(n·0,01) ≤ 0,05 pide n ≥ 0,64/(0,05·0,01) = 1280.

```python
z = PHI.inv_cdf(0.975)
print(math.ceil((z * 0.8 / 0.1) ** 2), math.ceil(0.8**2 / (0.05 * 0.1**2)))  # => 246 1280
```

Cinco veces menos lecturas con el teorema central del límite. Aquí la aproximación normal es muy fiable: la media de 246 lecturas tiene mucho de suma, y además el ruido de un sensor suele ser casi gaussiano de partida (por el mismo argumento que el ruido térmico). Pero la cifra depende de una hipótesis que el teorema no cubre: la **independencia** entre lecturas. Si el ruido tiene componentes lentas (1/f, deriva térmica, capítulo 19), lecturas seguidas están correlacionadas, la varianza del promedio no baja como σ²/n y ni 246 ni 1280 lecturas garantizan nada. Antes de promediar, mide la autocorrelación del ruido (capítulo 17) o, al menos, comprueba que la dispersión de promedios de n lecturas baja como 1/√n al crecer n.
</details>

<details class="ej" markdown="1">
<summary>2. La suma de dados y la corrección de continuidad. Lanzas 100 dados. Calcula exactamente la probabilidad de que la suma pase de 370 (con convolución y fracciones) y compárala con la normal sin y con corrección de continuidad.</summary>

La suma de 100 dados tiene media 350 y varianza 100·35/12. La distribución exacta sale convolucionando la del dado consigo misma 100 veces (capítulo 9), con fracciones para que no haya redondeo:

```python
def convolucion(p, q):
    r = {}
    for a, pa in p.items():
        for b, pb in q.items():
            r[a + b] = r.get(a + b, 0) + pa * pb
    return r


dado = {k: Fraction(1, 6) for k in range(1, 7)}
suma = {0: Fraction(1)}
for _ in range(100):
    suma = convolucion(suma, dado)
exacta = float(sum(p for s, p in suma.items() if s > 370))
normal = NormalDist(350, math.sqrt(100 * 35 / 12))
print(round(exacta, 4), round(1 - normal.cdf(370), 4), round(1 - normal.cdf(370.5), 4))  # => 0.1152 0.1208 0.115
```

Exacta, 11,52 %; normal sin corrección, 12,08 %; con corrección (evaluar en 370,5, porque «pasar de 370» empieza en 371 y la normal reparte la masa de 371 entre 370,5 y 371,5), 11,50 %: dos centésimas de punto de diferencia. Con dados, que son simétricos, la convergencia es rápida y la única corrección que hace falta es la de la discretización. Compara con la binomial de p = 0,02 de la sección anterior, donde incluso con la corrección quedaba un error del 7 % en la cola: la diferencia es la asimetría de los sumandos.
</details>

<details class="ej" markdown="1">
<summary>3. Un cociente de medidas con ruido. Un medidor calcula una ganancia como el cociente de dos tensiones medidas, G = V_sal/V_ent, cada una con ruido gaussiano independiente de σ = 1 mV. Si V_ent = 100 mV, ¿qué pasa con la media de muchas medidas de G? ¿Y si V_ent = 0,5 mV? Simúlalo y explica la diferencia con lo que has visto de la Cauchy.</summary>

El cociente de dos normales independientes **de media cero** es exactamente una Cauchy. Con denominador de media lejos de cero, el cociente se parece mucho a una normal (el método delta del capítulo 9 funciona), pero en teoría sigue sin tener media: hay una probabilidad minúscula de que el denominador pase por cero y el cociente se dispare. Lo que importa es si esa probabilidad es apreciable con las medidas que vas a tomar.

```python
def ganancias(v_ent, n, azar, v_sal_nominal=None):
    v_sal = 2 * v_ent if v_sal_nominal is None else v_sal_nominal
    return [(v_sal + azar.gauss(0, 1)) / (v_ent + azar.gauss(0, 1)) for _ in range(n)]


azar = random.Random(2027)
for v_ent in (100.0, 0.5):
    medias = [sum(ganancias(v_ent, 1000, azar)) / 1000 for _ in range(5)]
    print(v_ent, [round(m, 2) for m in medias])
```

```text
100.0 [2.0, 2.0, 2.0, 2.0, 2.0]
0.5 [0.67, -2.1, 0.14, 0.65, -12.75]
```

Con 100 mV de entrada, el denominador está a 100σ del cero y la probabilidad de acercarse a él es astronómicamente pequeña: en la práctica, las medias de 1000 medidas salen todas 2,00, y la ley de los grandes números «funciona». Con 0,5 mV, el denominador está a medio σ del cero, cruza el cero a menudo, y las cinco medias de 1000 medidas salen dispersas entre −12,75 y 0,67, ninguna cerca de 2: promediar no estabiliza nada, como con la Cauchy. La lección de ingeniería: un cociente con un denominador ruidoso que puede acercarse a cero es peligroso. Si tienes que medir una ganancia con una señal de entrada pequeña, promedia **por separado** el numerador y el denominador y divide al final (la media del denominador sí converge y se aleja del cero), o usa una señal de prueba mayor. Es el mismo motivo por el que un analizador de redes promedia los espectros complejos antes de dividir, y no los cocientes.
</details>
