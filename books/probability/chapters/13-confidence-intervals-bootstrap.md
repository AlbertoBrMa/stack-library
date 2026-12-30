# Intervalos de confianza y bootstrap

El capítulo 12 terminó con estimaciones y sus errores típicos: λ̂ = 62 s⁻¹, σ̂ = 0,295 ± 0,013 LSB. El «±» es una forma abreviada de decir que la estimación podría haber salido de otra manera, pero no dice cuánto te puedes fiar. Un **intervalo de confianza** lo dice con un número: «entre 2,4912 y 2,5088 V, con una confianza del 95 %». Es probablemente la herramienta estadística más usada en ingeniería y la peor entendida, porque su definición es sutil: la confianza no es de este intervalo, sino del método que lo fabrica.

En este capítulo vas a ver qué es (y qué no es) un intervalo de confianza, simulando cien y contando cuántos aciertan; por qué con pocas medidas hay que cambiar la normal por la **t de Student**, que programarás desde su densidad; por qué el intervalo de manual para una proporción falla justo donde más lo necesitas (tasas de defectos pequeñas) y qué usar en su lugar; el ***bootstrap***, que fabrica intervalos para cualquier estimador remuestreando los datos, y cuándo falla; y cuántas medidas hacen falta para una precisión dada. Al final, el percentil 99 de la latencia de un servicio con su intervalo.

## Qué es un intervalo de confianza

Vuelve a la referencia de 2,5 V del capítulo 12, con un ruido de σ = 10 mV que, de momento, supones conocido (lo da la hoja de datos del instrumento). Mides cinco veces y calculas x̄. Por el teorema central del límite (capítulo 10), o directamente porque la suma de normales es normal, x̄ ~ N(μ, σ²/n). Así que

P(−1,96 ≤ (x̄ − μ)/(σ/√n) ≤ 1,96) = 0,95

donde 1,96 es el cuantil 0,975 de la normal estándar (`NormalDist().inv_cdf(0.975)`, capítulo 5). Despejando μ de las dos desigualdades:

P(x̄ − 1,96·σ/√n ≤ μ ≤ x̄ + 1,96·σ/√n) = 0,95

Fíjate en qué es aleatorio en esa frase: μ es un número fijo que no conoces, y lo que varía de un experimento a otro son los extremos, porque dependen de x̄. El intervalo [x̄ − 1,96·σ/√n, x̄ + 1,96·σ/√n] es una **variable aleatoria**, y la frase dice que el 95 % de las veces que lo construyas contendrá a μ. Simula cien experimentos y cuenta (con una semilla propia, 2027, para que la figura dibuje los mismos):

```python
import math
import random
from statistics import NormalDist, fmean, stdev

MU, SIGMA, n = 2.5, 0.010, 5
z = NormalDist().inv_cdf(0.975)
semi = z * SIGMA / math.sqrt(n)
cien = random.Random(2027)
intervalos = []
for _ in range(100):
    m = fmean([cien.gauss(MU, SIGMA) for _ in range(n)])
    intervalos.append((m - semi, m + semi))
fallan = [k for k, (a, b) in enumerate(intervalos) if not a <= MU <= b]
print(round(z, 4), round(semi * 1e3, 2), len(fallan))  # => 1.96 8.77 4
```

Cuatro de los cien intervalos no contienen la tensión verdadera; los otros 96, sí. Con diez mil experimentos la proporción se acerca al 95 % que promete la teoría:

```python
azar = random.Random(2026)
N = 10000
aciertos = 0
for _ in range(N):
    m = fmean([azar.gauss(MU, SIGMA) for _ in range(n)])
    aciertos += m - semi <= MU <= m + semi
print(aciertos / N)  # => 0.9481
```

![Cien intervalos de confianza del 95 % para la tensión de la referencia, uno por experimento de cinco lecturas, dibujados como segmentos verticales: el número de experimento va de 1 a 100 en horizontal y la tensión de 2,480 a 2,520 V en vertical. Todos miden lo mismo, ±8,77 mV alrededor de su media, que es un punto. Una línea horizontal marca la tensión verdadera, 2,500 V. 96 segmentos, azules, la cruzan; 4, amarillos y más gruesos, quedan enteros por encima o por debajo de ella.](figures/13-prob-coverage.svg "Cien intervalos del 95 %: el método acierta 96 veces; cada intervalo concreto acierta o no")

La figura enseña lo que significa la confianza. Cada intervalo concreto contiene a μ o no lo contiene: no hay probabilidad que valga una vez calculado. Si te sale [2,4932; 2,5108], decir «μ está ahí con un 95 % de probabilidad» es incorrecto en la estadística de este capítulo (la llamada **frecuentista**), en la que μ no es aleatorio. Lo correcto es «este intervalo sale de un método que acierta el 95 % de las veces». La distinción parece pedante, pero tiene consecuencias: si eliges, entre veinte intervalos, el que te gusta, ya no es un intervalo del 95 % (el capítulo 14 lo convierte en un problema serio), y si sabes algo de μ antes de medir, el intervalo no lo usa. Dar a μ una distribución y hablar de la probabilidad de que esté en un intervalo es la estadística bayesiana del capítulo 16, y su intervalo **creíble** responde a la pregunta que todo el mundo cree que responde este.

Tampoco es un intervalo que contenga el 95 % de las **medidas**. Las lecturas individuales se dispersan con σ = 10 mV, y el 95 % de ellas cae en ±19,6 mV alrededor de μ; el intervalo de la media es √5 veces más estrecho. Uno es la incertidumbre de una estimación; el otro, la dispersión de los datos. El capítulo 15 vuelve sobre la diferencia con las bandas de confianza y de predicción de una recta.

## Muestras pequeñas: la t de Student

En la vida real casi nunca conoces σ. Lo natural es cambiarlo por la s de las cinco lecturas, con el mismo 1,96. Prueba:

```python
aciertos = 0
for _ in range(N):
    xs = [azar.gauss(MU, SIGMA) for _ in range(n)]
    aciertos += abs(fmean(xs) - MU) <= z * stdev(xs) / math.sqrt(n)
print(aciertos / N)  # => 0.8813
```

El «intervalo del 95 %» acierta el 88 % de las veces. El problema es el que vio la figura de la varianza del capítulo 12: con cinco datos, s se queda corto la mayoría de las veces, y un s corto da un intervalo estrecho que falla. El cociente

T = (x̄ − μ)/(s/√n)

ya no es una normal estándar: tiene colas más gruesas, porque al ruido de x̄ en el numerador se suma el de s en el denominador. William Gosset, que trabajaba en la cervecera Guinness con muestras pequeñas, encontró su distribución y la publicó en 1908 con el seudónimo «Student». Si los datos son normales e independientes, T sigue una **t de Student** con ν = n − 1 grados de libertad, de densidad

f(t) = Γ((ν + 1)/2) / (√(ν·π)·Γ(ν/2)) · (1 + t²/ν)^(−(ν + 1)/2)

(Γ es la función gamma, la generalización del factorial: Γ(k) = (k − 1)! para k entero; Python la tiene en `math.gamma` y su logaritmo en `math.lgamma`, que no se desborda.) La demostración pasa por la densidad del cociente de una normal entre la raíz de una χ² independiente, una integral doble del estilo del capítulo 23 de *Cálculo*; no la hago aquí. Lo que sí hago es usarla: la distribución se obtiene integrando la densidad con Simpson (capítulo 13 de *Cálculo*) y el cuantil, con bisección. No hace falta una tabla:

```python
def t_densidad(t, nu):
    c = math.exp(math.lgamma((nu + 1) / 2) - math.lgamma(nu / 2)) / math.sqrt(nu * math.pi)
    return c * (1 + t * t / nu) ** (-(nu + 1) / 2)


def t_distribucion(t, nu, pasos=2000):
    """P(T ≤ t) por la regla de Simpson entre 0 y |t|, aprovechando la simetría."""
    if t < 0:
        return 1 - t_distribucion(-t, nu, pasos)
    h = t / pasos
    suma = t_densidad(0, nu) + t_densidad(t, nu)
    suma += sum((4 if k % 2 else 2) * t_densidad(k * h, nu) for k in range(1, pasos))
    return 0.5 + suma * h / 3


def t_cuantil(p, nu):
    a, b = 0.0, 100.0
    for _ in range(60):
        m = (a + b) / 2
        a, b = (m, b) if t_distribucion(m, nu) < p else (a, m)
    return (a + b) / 2


print([round(t_cuantil(0.975, nu), 3) for nu in (1, 2, 4, 9, 29, 1000)])  # => [12.706, 4.303, 2.776, 2.262, 2.045, 1.962]
```

Son los números de cualquier tabla de la t: 2,776 para cuatro grados de libertad, 2,262 para nueve, y hacia 1,96 cuando ν crece, porque entonces s ya es casi σ. Con un solo grado de libertad (dos medidas) el cuantil es 12,7: la t con ν = 1 es la Cauchy del capítulo 10, sin media. Con el cuantil correcto, el intervalo

x̄ ± t(0,975; n − 1)·s/√n

vuelve a acertar el 95 % de las veces:

```python
t4 = t_cuantil(0.975, n - 1)
aciertos = 0
for _ in range(N):
    xs = [azar.gauss(MU, SIGMA) for _ in range(n)]
    aciertos += abs(fmean(xs) - MU) <= t4 * stdev(xs) / math.sqrt(n)
print(aciertos / N)  # => 0.9474
```

(El 94,7 % está a poco más de un error típico de la simulación, √(0,95·0,05/10.000) ≈ 0,2 %, del 95 %.)

![Densidades de probabilidad frente a t, de −5 a 5, con el eje vertical de 0 a 0,42. En tinta, la normal estándar, la más alta en el centro (0,399) y con las colas más finas. En azul, la t de Student con 4 grados de libertad, algo más baja en el centro (0,375) y con colas más gruesas. En amarillo, la t con 1 grado de libertad, la Cauchy, la más baja (0,318) y con las colas más gruesas. Debajo, el histograma en azul claro de 10.000 valores simulados de (x̄ − μ)/(s/√n) con cinco lecturas normales, que sigue a la curva azul y no a la normal. Marcas verticales en ±1,96 y ±2,776, los cuantiles del 97,5 % de la normal y de la t de 4 grados de libertad.](figures/13-prob-student-t.svg "La t de Student: con cinco medidas, el cociente con s tiene colas más gruesas que la normal")

La hipótesis de normalidad importa menos de lo que parece, gracias al teorema central del límite, pero importa más cuanto más pequeña es la muestra y más asimétricos son los datos. Con tiempos exponenciales (muy asimétricos), el mismo intervalo acierta el 88 % con cinco datos y el 93 % con treinta:

```python
for tam in (5, 30):
    cuantil = t_cuantil(0.975, tam - 1)
    aciertos = 0
    for _ in range(N):
        xs = [azar.expovariate(1.0) for _ in range(tam)]
        aciertos += abs(fmean(xs) - 1.0) <= cuantil * stdev(xs) / math.sqrt(tam)
    print(tam, aciertos / N)
```

```text
5 0.8834
30 0.9278
```

Con datos de ruido de un instrumento (casi normales) la t funciona muy bien incluso con tres medidas. Con datos de colas largas o asimétricos (latencias, tiempos de reparación, tamaños de ficheros) hace falta mucha más muestra, o un método que no suponga la forma, como el *bootstrap* de más abajo.

!!! nota "Con scipy"
    `scipy.stats` tiene la t y casi cualquier distribución, con sus cuantiles exactos:

    ```py
    from scipy import stats
    print(stats.t.ppf(0.975, [1, 2, 4, 9, 29]))
    ```

    ```text
    [12.70620474  4.30265273  2.77644511  2.26215716  2.04522964]
    ```

    Coinciden con los de `t_cuantil` hasta la tercera cifra, que es todo lo que esta usa. En un programa de verdad, usa la biblioteca; programarla una vez sirve para saber qué calcula.

## Intervalos para una proporción

Un lote de 200 placas de la línea del capítulo 3, en la que un 2 % salen defectuosas, tiene 3 defectuosas. ¿Qué tasa de defectos tiene el lote? La estimación es p̂ = 3/200 = 1,5 %, y el número de defectuosas es binomial (capítulo 4), con varianza n·p·(1 − p). El intervalo de manual, el de **Wald**, es la aproximación normal con p̂ en lugar de p:

p̂ ± 1,96·√(p̂·(1 − p̂)/n)

Da [−0,18 %, 3,18 %]: un extremo negativo, que es imposible. Y con un lote sin ninguna defectuosa da [0, 0], como si cero defectos en 200 placas demostrara que la tasa es exactamente cero. El problema es que la aproximación normal es mala cerca de 0 y de 1, y que el intervalo usa p̂ también para la anchura, con lo que un p̂ pequeño por casualidad da un intervalo estrecho que falla.

El intervalo de **Wilson** (1927) evita usar p̂ en la anchura: en lugar de sustituir, resuelve para p la desigualdad |p̂ − p| ≤ 1,96·√(p·(1 − p)/n), una ecuación de segundo grado en p. Sus raíces son

(p̂ + z²/(2n) ± z·√(p̂·(1 − p̂)/n + z²/(4n²))) / (1 + z²/n)

con z = 1,96. Como el número de defectuosas solo puede tomar n + 1 valores, la cobertura de cada método se puede calcular **exactamente**, sin simular: es la suma de las probabilidades binomiales de los k cuyos intervalos contienen el p verdadero.

```python
def wald(k, n, z=z):
    p = k / n
    h = z * math.sqrt(p * (1 - p) / n)
    return p - h, p + h


def wilson(k, n, z=z):
    p = k / n
    centro = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return centro - h, centro + h


def cobertura(metodo, n, p):
    return sum(math.comb(n, k) * p**k * (1 - p) ** (n - k)
               for k in range(n + 1) if metodo(k, n)[0] <= p <= metodo(k, n)[1])


print([round(x * 100, 2) for x in wald(3, 200) + wilson(3, 200) + wilson(0, 200)])  # => [-0.18, 3.18, 0.51, 4.32, 0.0, 1.88]
for p in (0.02, 0.05, 0.1, 0.3, 0.5):
    print(p, round(cobertura(wald, 50, p), 3), round(cobertura(wilson, 50, p), 3))
```

```text
0.02 0.635 0.922
0.05 0.92 0.962
0.1 0.879 0.97
0.3 0.935 0.957
0.5 0.935 0.935
```

Con 3 defectuosas de 200, Wilson da [0,51 %, 4,32 %]; con ninguna, [0, 1,88 %]. Con lotes de 50 y una tasa del 2 %, el «intervalo del 95 %» de Wald acierta el **63,5 %** de las veces: casi siempre hay cero o una defectuosa, y el intervalo sale ridículamente estrecho. Wilson acierta el 92 %. Ninguno da exactamente el 95 % (la binomial es discreta y la cobertura salta al mover p), pero Wilson se queda cerca para todo p, y Wald solo para p cerca de 0,5 y n grande.

![Cobertura exacta de los intervalos del 95 % para una proporción con n = 50, frente a la proporción verdadera p, de 0 a 0,5; el eje vertical va de 0 a 1. Una recta horizontal discontinua marca 0,95. La curva amarilla, de Wald, empieza casi en cero para p muy pequeño (0,22 con p = 0,005 y 0,39 con p = 0,01), sube deprisa hasta 0,94 en p = 0,06, cae de golpe a 0,80 y sigue en diente de sierra, entre 0,88 y 0,96 a partir de p = 0,1, casi siempre por debajo del 95 %. La curva azul, de Wilson, también en diente de sierra, oscila alrededor de 0,95, entre 0,90 y 0,98 para p desde 0,01, con una sola caída hasta 0,86 cerca de p = 0,003.](figures/13-prob-proportion-coverage.svg "Cobertura exacta de Wald y de Wilson con n = 50: Wald falla justo con tasas pequeñas")

Para el caso de cero fallos hay una regla rápida que *Fiabilidad y reparación* explica en su capítulo 2: con n unidades sin fallos, la tasa es menor que 3/n con un 95 % de confianza (la **regla del 3**). Es un intervalo unilateral exacto, el de Clopper-Pearson con k = 0: 1 − 0,05^(1/n) ≈ 3/n. El Wilson bilateral de arriba, 1,88 % con n = 200, va en la misma línea (3/200 = 1,5 % es unilateral del 95 %; el Wilson bilateral deja un 2,5 % a cada lado). El capítulo 16 vuelve a ese caso con la estadística bayesiana, que contesta directamente a «qué tasas son creíbles después de ver cero fallos».

## El bootstrap

Las fórmulas anteriores sirven para medias y proporciones. ¿Y si quieres un intervalo para la **mediana** de las latencias de un servicio, o para su percentil 95, o para el cociente de dos vidas B10? No hay fórmula sencilla, y la distribución muestral depende de la forma de los datos, que no conoces. Bradley Efron propuso en 1979 una salida que parece trampa y no lo es.

La distribución muestral es lo que verías si pudieras repetir el experimento: sacar muchas muestras de la población y calcular el estimador en cada una. No puedes, porque solo tienes una muestra. Pero esa muestra es tu mejor imagen de la población: su distribución empírica (cada dato con probabilidad 1/n) se parece a la verdadera, y se parece más cuanto mayor es n. El ***bootstrap*** sustituye la población por la muestra: saca de los n datos, **con reemplazamiento**, una remuestra de tamaño n (algunos datos saldrán dos veces y otros ninguna), calcula el estimador en ella, y repite B veces. La dispersión de esas B estimaciones imita la de la distribución muestral, y sus percentiles 2,5 y 97,5 dan un intervalo del 95 %: el **intervalo de percentiles**.

Cuarenta latencias de un servicio, en milisegundos, de una lognormal con mediana de 20 ms (capítulo 5):

```python
def mediana(xs):
    s = sorted(xs)
    k = len(s) // 2
    return s[k] if len(s) % 2 else (s[k - 1] + s[k]) / 2


def bootstrap(xs, estimador, b, azar):
    """Las b estimaciones de las remuestras, ordenadas."""
    tam = len(xs)
    return sorted(estimador([xs[azar.randrange(tam)] for _ in range(tam)]) for _ in range(b))


def percentiles(estimas, confianza=0.95):
    b = len(estimas)
    cola = round(b * (1 - confianza) / 2)
    return estimas[cola], estimas[b - 1 - cola]


latencias = random.Random(2028)
MEDIANA_REAL = 20.0
datos = [latencias.lognormvariate(math.log(MEDIANA_REAL), 0.6) for _ in range(40)]
estimas = bootstrap(datos, mediana, 2000, latencias)
inf, sup = percentiles(estimas)
print(round(mediana(datos), 1), round(inf, 1), round(sup, 1))  # => 25.7 19.8 31.5
```

La mediana de la muestra es 25,7 ms, bastante por encima de la verdadera, y el intervalo bootstrap del 95 %, de 19,8 a 31,5 ms: la contiene, por poco. Con cuarenta datos, una muestra que cae por encima es normal, y el intervalo lo refleja. ¿Acierta el 95 % de las veces? Se comprueba como siempre, repitiendo el experimento entero (con menos remuestras, para que no tarde):

```python
def cobertura_bootstrap(generar, estimador, verdad, repeticiones, b, azar):
    aciertos = 0
    for _ in range(repeticiones):
        inf, sup = percentiles(bootstrap(generar(azar), estimador, b, azar))
        aciertos += inf <= verdad <= sup
    return aciertos / repeticiones


def latencias_40(azar):
    return [azar.lognormvariate(math.log(MEDIANA_REAL), 0.6) for _ in range(40)]


cob = cobertura_bootstrap(latencias_40, mediana, MEDIANA_REAL, 400, 400, latencias)
print(cob, abs(cob - 0.95) < 3 * math.sqrt(0.95 * 0.05 / 400))  # => 0.9375 True
```

Con 400 experimentos, la cobertura medida tiene un error típico de √(0,95·0,05/400) ≈ 1,1 %, así que la comparación se hace con un margen de tres errores típicos: el 93,75 % medido es compatible con el 95 %, y el bootstrap de la mediana cumple, aproximadamente, lo que promete.

![Histograma de las 2000 medianas bootstrap de las 40 latencias, con el eje horizontal de 16 a 34 ms y el vertical en densidad, de 0 a 0,3. Las barras azules forman una distribución irregular, con picos y huecos porque la mediana de una remuestra solo puede tomar unos pocos valores cercanos al centro de los datos, concentrada entre 20 y 31 ms. Dos líneas verticales amarillas marcan los percentiles 2,5 y 97,5, en 19,8 y 31,5 ms; una tinta, la mediana de la muestra, 25,7 ms; y una discontinua gris, la mediana verdadera de la población, 20 ms, justo dentro del intervalo.](figures/13-prob-bootstrap-median.svg "Las medianas de 2000 remuestras: sus percentiles 2,5 y 97,5 son el intervalo bootstrap")

### Cuándo falla

El bootstrap supone que la muestra se parece a la población en lo que importa al estimador. Falla cuando eso no pasa:

- **Estimadores de los extremos.** El máximo de una remuestra nunca supera el máximo de la muestra, y lo iguala con probabilidad 1 − (1 − 1/n)ⁿ ≈ 63 %. Si quieres estimar el extremo superior de una uniforme (el problema de los números de serie del capítulo 12), el intervalo bootstrap queda siempre por debajo del valor verdadero: su cobertura es **cero**.
- **Muestras pequeñas.** Con cinco u ocho datos, la distribución empírica es una mala imagen de la población, y el intervalo de percentiles sale demasiado estrecho, como el de s con 1,96.
- **Datos dependientes.** Remuestrear datos sueltos rompe la correlación entre medidas consecutivas (una serie temporal, las latencias de un pico de carga). Hay variantes por bloques, que el capítulo 22 usa en su forma más simple con las medias por lotes.
- **Colas muy pesadas.** Si la varianza es infinita, el bootstrap de la media no converge.

```python
def uniformes_40(azar):
    return [azar.uniform(0.0, 1.0) for _ in range(40)]


def normales_8(azar):
    return [azar.gauss(0.0, 1.0) for _ in range(8)]


print(cobertura_bootstrap(uniformes_40, max, 1.0, 200, 400, latencias))  # => 0.0
print(cobertura_bootstrap(normales_8, fmean, 0.0, 400, 400, latencias))  # => 0.9025
```

El máximo no acierta nunca, y la media de ocho datos normales, que con la t acertaría el 95 %, acierta el 90 % (con un error típico de la simulación del 1,1 %). Hay versiones más refinadas del bootstrap que corrigen parte de esto (el *bootstrap-t* y el BCa, de sesgo corregido y acelerado), pero ninguna arregla el máximo ni los datos dependientes.

## Cuántas medidas hacen falta

La anchura de los intervalos de este capítulo baja como 1/√n, y eso permite planificar. Si quieres estimar una media con un margen de ±E al 95 % y conoces (o puedes acotar) σ, hace falta

n = (1,96·σ/E)²

Para la referencia, con σ = 10 mV y un margen de ±2 mV, n = 96 lecturas; para ±1 mV, 384. Cada cifra más de precisión cuesta cien veces más medidas. Si no conoces σ, una tanda piloto pequeña da una s para el cálculo (con la t, n sale algo mayor). Para una proporción, la varianza es p·(1 − p), máxima en p = 0,5:

n = 1,96²·p·(1 − p)/E²

```python
def medidas_media(sigma, margen, z=z):
    return math.ceil((z * sigma / margen) ** 2)


def medidas_proporcion(p, margen, z=z):
    return math.ceil(z * z * p * (1 - p) / margen**2)


print(medidas_media(0.010, 0.002), medidas_media(0.010, 0.001))  # => 97 385
print(medidas_proporcion(0.02, 0.005), medidas_proporcion(0.05, 0.005), medidas_proporcion(0.5, 0.01))  # => 3012 7299 9604
```

(97 y 385 en lugar de 96 y 384 porque se redondea hacia arriba.) Para estimar la tasa de defectos del 2 % de la línea con ±0,5 puntos hacen falta 3012 placas; para la tasa de conversión del 5 % de una web con ±0,5 puntos, 7299 visitas; y para una encuesta con ±1 punto en el peor caso, 9604 respuestas. Fíjate en que el margen es absoluto: ±0,5 puntos sobre un 2 % es un 25 % relativo. Para tasas pequeñas, lo que se suele querer es un margen relativo, y entonces n crece como 1/p: los sucesos raros son caros de medir, que es por lo que el capítulo 11 necesitaba muestreo por importancia.

## Con el ordenador: el percentil 99 de la latencia

Un servicio tiene un objetivo de nivel de servicio (SLO): el percentil 99 de la latencia, por debajo de 200 ms. Tienes 2000 latencias de la última hora (sintéticas, de una lognormal con mediana de 20 ms y σ = 0,9 en logaritmos: una cola larga, como la de casi cualquier servicio con base de datos detrás). ¿Se cumple? El percentil 99 de 2000 datos depende sobre todo de los 20 más altos, así que su estimación tiene mucha más incertidumbre de lo que sugiere el tamaño de la muestra. No hay fórmula sencilla; el bootstrap la da:

```python
def percentil(xs, q):
    s = sorted(xs)
    return s[min(len(s) - 1, int(q * len(s)))]


servicio = random.Random(2029)
latencias_hora = [servicio.lognormvariate(math.log(20.0), 0.9) for _ in range(2000)]
p99_real = 20.0 * math.exp(0.9 * NormalDist().inv_cdf(0.99))
p99 = percentil(latencias_hora, 0.99)
inf, sup = percentiles(bootstrap(latencias_hora, lambda xs: percentil(xs, 0.99), 1000, servicio))
print(round(p99_real, 1), round(p99, 1), round(inf, 1), round(sup, 1))  # => 162.3 149.0 136.2 189.6
```

El percentil 99 de la muestra es 149 ms, y el intervalo del 95 %, de 136 a 190 ms (el de la población, que aquí conoces porque los datos son sintéticos, es 162 ms). El SLO se cumple: incluso el extremo superior está por debajo de 200, aunque no con mucho margen. Ahora mira la misma hora como la vería un panel de monitorización que calcula el p99 de cada tanda de 200 peticiones (unos minutos de tráfico):

```python
print([round(percentil(latencias_hora[200 * k:200 * (k + 1)], 0.99)) for k in range(10)])  # => [148, 143, 181, 136, 154, 144, 139, 213, 195, 171]
```

El mismo servicio, sin cambiar nada, da un p99 que salta entre 136 y 213 ms, y una de las diez tandas incumple el SLO. Con 200 peticiones, el p99 depende de los dos o tres datos más altos, y sus saltos son ruido de estimación, no cambios del servicio. Es un error frecuente: alarmar por el p99 de cada minuto con poco tráfico. La regla práctica: para estimar el percentil q hacen falta bastantes más de 1/(1 − q) datos, y para el p99,9, diez veces más que para el p99. (Con tan pocos datos, tampoco el bootstrap del p99 es fiable: el p99 de 200 datos es casi el máximo, el caso en el que falla.)

## Resumen

- Un **intervalo de confianza** del 95 % sale de un método que acierta el 95 % de las veces; cada intervalo concreto contiene el parámetro o no. Lo aleatorio son los extremos, no el parámetro. Tampoco es el intervalo que contiene el 95 % de las medidas.
- Con σ conocida: x̄ ± 1,96·σ/√n. Con σ estimada y datos normales, **t de Student** con n − 1 grados de libertad: 2,776 con cinco datos, 2,262 con diez; con 1,96 y s, el «95 %» se queda en un 88 % con cinco datos. Con datos asimétricos y pocos, la t también se queda corta.
- Para proporciones, el intervalo de **Wald** falla con tasas pequeñas (63,5 % de cobertura real con n = 50 y p = 2 %) y da [0, 0] con cero fallos; el de **Wilson** se queda cerca del 95 % en todo el rango. Con cero fallos, la regla del 3.
- El ***bootstrap*** remuestrea los datos con reemplazamiento para imitar la distribución muestral de cualquier estimador; el intervalo de percentiles toma los percentiles 2,5 y 97,5. Funciona con la mediana (93,75 % medido, compatible con el 95 %) y falla con extremos (0 %), muestras pequeñas (90 % con ocho datos) y datos dependientes.
- La anchura baja como 1/√n: n = (1,96·σ/E)² para una media, n = 1,96²·p·(1 − p)/E² para una proporción. Las tasas pequeñas con margen relativo son caras.
- El p99 de una latencia necesita muchos más de 100 datos: con 2000, [136, 190] ms; con tandas de 200, salta entre 136 y 213 ms sin que el servicio cambie.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un informe dice: «la resistencia media del lote es 10,02 kΩ, con un intervalo de confianza del 95 % de [9,98; 10,06] kΩ, así que el 95 % de las resistencias del lote están entre 9,98 y 10,06 kΩ». ¿Qué está mal? Si el intervalo salió de 25 resistencias, ¿entre qué valores estarían aproximadamente el 95 % de las resistencias?</summary>

El intervalo de confianza es para la **media** del lote, no para las resistencias individuales: dice dónde está la media con la confianza del método, y su anchura baja como 1/√n. Las resistencias se dispersan con su propia desviación típica, que no baja con n. Con n = 25, la semianchura del intervalo es t·s/√25 = 0,04 kΩ, así que t·s = 0,2 kΩ y, con t(0,975; 24) = 2,064, s ≈ 0,097 kΩ. El 95 % de las resistencias (si son normales) estará en μ ± 1,96·σ, aproximadamente 10,02 ± 0,19 kΩ: de 9,83 a 10,21 kΩ, cinco veces más ancho. Ese intervalo para los valores individuales se llama **intervalo de tolerancia** (o de predicción, si es para una sola resistencia nueva), y su cálculo correcto también tiene en cuenta que μ y σ son estimados: el capítulo 15 hace la versión de una recta.

```python
t24 = t_cuantil(0.975, 24)
s_lote = 0.04 * 5 / t24
print(round(t24, 3), round(s_lote, 3), round(10.02 - 1.96 * s_lote, 2), round(10.02 + 1.96 * s_lote, 2))  # => 2.064 0.097 9.83 10.21
```
</details>

<details class="ej" markdown="1">
<summary>2. Calcula la cobertura exacta media de Wald y de Wilson para n = 50 y p de 0,01 a 0,50 en pasos de 0,01. ¿Cuál es la peor cobertura de Wilson en ese rango?</summary>

```python
ps = [0.01 * k for k in range(1, 51)]
media_wald = fmean([cobertura(wald, 50, p) for p in ps])
media_wilson = fmean([cobertura(wilson, 50, p) for p in ps])
peor_wilson = min(cobertura(wilson, 50, p) for p in ps)
print(round(media_wald, 3), round(media_wilson, 3), round(peor_wilson, 3))  # => 0.908 0.95 0.911
```

De media, Wald cubre un 90,8 % y Wilson un 95,0 %: Wilson acierta de media lo que promete, y Wald se queda cuatro puntos corto. La peor cobertura de Wilson en ese rango es del 91,1 %, por los saltos de la binomial; la de Wald, cerca de p = 0,01, baja del 40 %. Si necesitas que la cobertura nunca baje del 95 % (en un ensayo de cualificación, por ejemplo), el intervalo de Clopper-Pearson, que invierte las colas de la binomial exacta, lo garantiza a cambio de ser más ancho de media.
</details>

<details class="ej" markdown="1">
<summary>3. En un test de carga, el tiempo medio de respuesta de una API en 10 ejecuciones es de 182 ms, con s = 31 ms. Al día siguiente, tras un cambio, 10 ejecuciones dan 170 ms con s = 28 ms. El equipo concluye que el cambio mejora la latencia un 7 %. Calcula el intervalo del 95 % de cada media. ¿Es razonable la conclusión? ¿Cuántas ejecuciones harían falta para distinguir una mejora de 12 ms con un margen de ±6 ms en cada media?</summary>

Con nueve grados de libertad, t = 2,262, y los intervalos son 182 ± 2,262·31/√10 = [159,8; 204,2] ms y 170 ± 2,262·28/√10 = [150,0; 190,0] ms. Se solapan casi por completo: con diez ejecuciones, una diferencia de 12 ms está dentro del ruido. (Que dos intervalos se solapen no demuestra que no haya diferencia; la comparación correcta es un intervalo para la diferencia, o el contraste del capítulo 14. Pero aquí la diferencia es claramente pequeña frente a la incertidumbre.) Para un margen de ±6 ms con σ ≈ 30 ms, n = (1,96·30/6)² ≈ 97 ejecuciones por versión. Y conviene que las dos versiones se midan intercaladas en el mismo entorno y el mismo día: si el día siguiente la máquina estaba menos cargada, la diferencia no es del cambio, y ningún intervalo lo detecta.

```python
t9 = t_cuantil(0.975, 9)
for media, s in ((182, 31), (170, 28)):
    print(round(media - t9 * s / math.sqrt(10), 1), round(media + t9 * s / math.sqrt(10), 1))
print(medidas_media(30, 6))  # => 97
```
</details>
