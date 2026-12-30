# Variables aleatorias continuas

El número de placas defectuosas de un lote solo puede valer 0, 1, 2…, y su función de masa del capítulo 4 dice cuánto vale cada valor. Pero la resistencia real de una resistencia de 10 kΩ, el tiempo hasta que llega la siguiente petición al servidor o la tensión que mide un sensor pueden valer cualquier número de un intervalo. ¿Qué probabilidad hay de que una resistencia mida **exactamente** 10.000,000… Ω? Cero: hay infinitos valores posibles, y si cada uno tuviera una probabilidad positiva, por pequeña que fuera, la suma se pasaría de 1. Y sin embargo la probabilidad de que mida entre 9.990 y 10.010 Ω es un número perfectamente razonable.

Para esas variables, las **continuas**, la herramienta es la **función de densidad**: no da la probabilidad de un valor sino la probabilidad por unidad de longitud, y la probabilidad de un intervalo es el **área** bajo ella. En este capítulo vas a ver de dónde sale (de un histograma con clases cada vez más estrechas), las tres familias que más se usan, **uniforme**, **exponencial** y **normal**, y otras dos, la **lognormal** y la **Weibull**, como familias para cuando los datos no son simétricos; cómo cambia la densidad al transformar la variable (la **potencia** en una resistencia cuando la tensión es aleatoria) y qué son los **cuantiles**, con los que se escriben los objetivos de latencia de un servicio.

## Del histograma a la densidad

Genera cien mil números con `rng.random()`, uniformes en [0, 1), y haz un histograma con 10 clases de anchura 0,1. Cada clase recibe más o menos el 10 % de los valores. Con 100 clases de anchura 0,01, cada una recibe el 1 %: la **probabilidad** de cada clase baja con su anchura, y si sigues estrechando, tiende a 0, como la de un valor exacto. Lo que no baja es el cociente entre la probabilidad de la clase y su anchura:

```python
import math
import random
from statistics import NormalDist

rng = random.Random(2026)
N = 100_000
uniformes = [rng.random() for _ in range(N)]


def histograma_densidad(valores, lo, hi, clases):
    ancho = (hi - lo) / clases
    cuenta = [0] * clases
    for x in valores:
        if lo <= x < hi:
            cuenta[int((x - lo) / ancho)] += 1
    return [c / (len(valores) * ancho) for c in cuenta]


for clases in (10, 100):
    alturas = histograma_densidad(uniformes, 0.0, 1.0, clases)
    print(clases, round(min(alturas), 3), round(max(alturas), 3))
```

```text
10 0.979 1.011
100 0.911 1.093
```

Con alturas de recuento/(N·anchura), el histograma tiene área total 1 y sus barras rondan el valor 1 sea cual sea la anchura (con clases estrechas, cada barra tiene pocos valores y fluctúa más: el error relativo de una barra con c valores es del orden de 1/√c, como en el capítulo 1). Al estrechar las clases y aumentar N, ese **histograma de densidad** se acerca a una función, la **densidad** f(x), que aquí vale 1 en [0, 1) y 0 fuera. La definición precisa:

> Una variable aleatoria X es **continua** si existe una función f(x) ≥ 0, su **densidad**, tal que P(a ≤ X ≤ b) = ∫ₐᵇ f(x) dx para todo intervalo [a, b].

La probabilidad es el **área** bajo la densidad. Consecuencias inmediatas:

- ∫ f(x) dx sobre toda la recta vale 1 (es P(Ω)).
- P(X = a) = ∫ₐᵃ f = 0: un valor concreto tiene probabilidad cero, y por eso da igual escribir a ≤ X ≤ b o a < X < b. Probabilidad cero no es imposible: la resistencia mide algún valor, y ese valor tenía probabilidad cero.
- La función de distribución del capítulo 4, F(x) = P(X ≤ x) = ∫ f(t) dt desde −∞ hasta x, es ahora continua (sin escalones), y por el teorema fundamental del cálculo (capítulo 11 de *Cálculo*) **f = F′** donde f es continua. La densidad es la pendiente de la distribución: grande donde se acumula mucha probabilidad en poco espacio.
- f(x) **no es una probabilidad** y puede valer más de 1. Una variable uniforme en [0; 0,5] tiene densidad 2 en ese intervalo. Lo que no puede pasar de 1 es el área.
- f tiene **unidades**: si X está en ohmios, f(x) está en «probabilidad por ohmio», 1/Ω. Comprobar las unidades de una densidad detecta muchos errores al hacer un cambio de variable.

Con datos, la densidad se estima con un histograma de densidad, y es lo que hacen todas las figuras de este capítulo: la barra de la clase [x, x + Δx) estima f(x)·Δx/Δx ≈ f(x).

## La uniforme

X ~ U(a, b) reparte la probabilidad por igual en [a, b]: f(x) = 1/(b − a) dentro del intervalo y 0 fuera, y F(x) = (x − a)/(b − a). La probabilidad de un subintervalo es proporcional a su longitud. Aparece cuando no hay ningún motivo para preferir un valor a otro dentro de un rango:

- La **fase** de una senoidal que empiezas a observar en un instante cualquiera es uniforme en [0, 2π).
- El **error de cuantificación** de un convertidor analógico-digital: si el escalón (el LSB) es q y la señal es «activa» (varía muchos escalones), la diferencia entre la tensión real y el código es casi uniforme en [−q/2, q/2]. El filtro de Kalman del capítulo 24 modela así las cuentas del encoder del motor.
- `rng.random()` es U(0, 1), y `rng.uniform(a, b)` es a + (b − a)·U: de U(0, 1) sale cualquier uniforme con un cambio de escala, y, como verás en el capítulo 6, cualquier otra distribución con un cambio de variable.

## La exponencial: el tiempo hasta el siguiente suceso

El servidor de referencia recibe en promedio λ = 80 peticiones por segundo, como un proceso de Poisson (capítulo 4). ¿Cuánto falta para la siguiente petición? Piensa el tiempo dividido en ranuras de 1 ms: en cada ranura llega una petición con probabilidad 0,08, independientemente de las demás, y el número de ranuras hasta la primera llegada es geométrico. Con ranuras de Δt, la probabilidad de esperar más de t es la de que fallen las t/Δt primeras: (1 − λ·Δt)^(t/Δt), que al hacer Δt → 0 tiende a e^(−λt), el mismo límite que daba la Poisson. El tiempo T hasta la siguiente llegada cumple

P(T > t) = e^(−λt),     F(t) = 1 − e^(−λt),     f(t) = F′(t) = λ·e^(−λt),     t ≥ 0

Es la distribución **exponencial**, T ~ Exp(λ), la versión continua de la geométrica. Su media es 1/λ (capítulo 7): 12,5 ms entre peticiones. `rng.expovariate(lam)` la genera:

```python
LAM = 80.0
rng = random.Random(2026)
esperas = [rng.expovariate(LAM) for _ in range(N)]
print(round(sum(esperas) / N * 1000, 2))  # => 12.45
print(round(sum(t > 0.025 for t in esperas) / N, 4), round(math.exp(-LAM * 0.025), 4))  # => 0.1343 0.1353
viejas = [t - 0.010 for t in esperas if t > 0.010]
print(len(viejas), round(sum(t > 0.025 for t in viejas) / len(viejas), 4))  # => 44863 0.1336
```

Un 13,5 % de las esperas pasa de 25 ms, e^(−2). La última línea comprueba la **falta de memoria**: entre las esperas que ya pasaron de 10 ms, la probabilidad de durar 25 ms **más** es la misma, 0,134. La demostración es la de la geométrica, P(T > s + t | T > s) = e^(−λ(s + t))/e^(−λs) = e^(−λt), y la exponencial es la única distribución continua con esa propiedad. El capítulo 2 de *Fiabilidad y reparación* explica lo que significa para la vida de un componente (que uno usado es tan bueno como uno nuevo) y por qué solo describe bien los fallos aleatorios, no el desgaste. Aquí la consecuencia es para el servidor: si las llegadas son de Poisson, saber cuánto hace que llegó la última petición no dice nada de cuándo llegará la siguiente. El capítulo 20 construye todo el proceso de Poisson sobre esta idea.

![Dos gráficas, una encima de otra, de la exponencial de tasa 80 por segundo, con el tiempo de 0 a 60 ms en el eje horizontal. Arriba, la densidad f(t) = 80·e^(−80t), que empieza en 80 por segundo en t = 0 y baja en curva; el área bajo la curva a la derecha de 25 ms está sombreada en azul y rotulada P(T > 25 ms) = e^(−2) ≈ 0,135; una línea vertical discontinua marca la media, 12,5 ms. Abajo, la función de distribución F(t) = 1 − e^(−80t), que sube desde 0 y se acerca a 1; en t = 25 ms vale 0,865, marcado con un punto, y la distancia entre ese punto y 1 es la misma probabilidad de 0,135.](figures/05-prob-exponential.svg "La exponencial del servidor de referencia: la probabilidad de esperar más de 25 ms es un área bajo la densidad y una distancia en la distribución")

## La normal

La resistencia de una resistencia de 10 kΩ al 1 % no es exactamente 10 kΩ: varía de una a otra por pequeñas diferencias en el material, el grosor de la capa y el ajuste por láser. El histograma de las resistencias de un lote tiene casi siempre forma de campana. Esa campana es la distribución **normal** (o de Gauss), X ~ N(μ, σ²), con densidad

f(x) = 1/(σ·√(2π)) · e^(−(x − μ)²/(2σ²))

Tiene dos parámetros: μ, el centro (la media, capítulo 7), y σ > 0, la **desviación típica**, que mide la anchura (los puntos de inflexión están en μ ± σ). La notación N(μ, σ²) lleva la **varianza** σ², no σ; mira siempre cuál usa una biblioteca, porque `random.gauss(mu, sigma)` y `statistics.NormalDist(mu, sigma)` piden σ.

La normal aparece en todas partes por un motivo concreto: la suma de muchos efectos pequeños e independientes tiende a ser normal sea cual sea la distribución de cada efecto. Es el **teorema central del límite**, el capítulo 10, que también explica cuándo no vale. Aquí basta con saber usarla.

### La normal estándar y la tabla

Si X ~ N(μ, σ²), la variable Z = (X − μ)/σ es N(0, 1), la **normal estándar** (lo demostrarás con el cambio de variable de más abajo). Su función de distribución se llama Φ y no tiene fórmula con funciones elementales: la integral de e^(−z²/2) no se puede escribir con exponenciales, logaritmos ni potencias. Pero se relaciona con la **función de error**, erf(x) = (2/√π)·∫₀ˣ e^(−t²) dt, que `math.erf` calcula:

Φ(z) = ½·(1 + erf(z/√2))

Con Φ se calcula cualquier probabilidad normal: P(a ≤ X ≤ b) = Φ((b − μ)/σ) − Φ((a − μ)/σ). Las tres cifras que conviene saber de memoria son las probabilidades de caer a menos de 1, 2 y 3 desviaciones típicas de la media:

```python
def Phi(z):
    return 0.5 * (1 + math.erf(z / math.sqrt(2)))


print([round(Phi(k) - Phi(-k), 4) for k in (1, 2, 3)])  # => [0.6827, 0.9545, 0.9973]
Z = NormalDist()
print(round(Z.cdf(1) - Z.cdf(-1), 4), round(Z.inv_cdf(0.975), 4))  # => 0.6827 1.96
```

La **regla 68-95-99,7**: un 68 % de los valores a menos de σ de la media, un 95 % a menos de 2σ y un 99,7 % a menos de 3σ. `statistics.NormalDist` (de la biblioteca estándar desde Python 3.8) da lo mismo y además el cuantil, `inv_cdf`: el 97,5 % de la normal estándar queda por debajo de 1,96, y por eso aparece ese número en todos los intervalos de confianza del 95 % (capítulo 13).

### Las resistencias del 1 %

Un fabricante dice que sus resistencias de 10 kΩ son del 1 %: todas están entre 9900 y 10.100 Ω. Una hipótesis habitual, que este libro usará en los capítulos 7 a 11 y que hay que decir siempre que se usa, es que el valor es normal con media nominal y **σ = tolerancia/3**: así la tolerancia es el intervalo de ±3σ, que contiene el 99,73 % de las piezas. Con esa hipótesis, ¿cuántas se salen?

```python
R_NOM, TOL = 10_000.0, 0.01
SIGMA_R = R_NOM * TOL / 3
fuera_teorico = 2 * (1 - Phi(3))
rng = random.Random(2026)
resistencias = [rng.gauss(R_NOM, SIGMA_R) for _ in range(N)]
fuera = sum(abs(r - R_NOM) > R_NOM * TOL for r in resistencias) / N
print(round(SIGMA_R, 2), round(fuera_teorico, 5), fuera)  # => 33.33 0.0027 0.00236
print(round(NormalDist(R_NOM, SIGMA_R).inv_cdf(0.999), 1))  # => 10103.0
```

La normal da un 0,27 % fuera de la tolerancia, 270 de cada 100.000; la simulación da 236, a unos dos errores típicos (con una cifra así de pequeña, el error típico de la estimación es de unas 15). El cuantil 0,999 está en 10.103 Ω: una de cada mil piezas pasa de ese valor. Si el fabricante filtra las piezas antes de venderlas, la distribución real ya no es normal (está cortada en ±1 %), y el capítulo 6 de *Fiabilidad y reparación* enseña una población cribada, con un hueco en el centro, muy distinta de esta hipótesis. La sección «Con el ordenador» de este capítulo calcula qué le pasa a la distribución si se filtra.

![Histograma de densidad de 100.000 resistencias simuladas de 10 kΩ normales con σ = 33,3 Ω, con la resistencia de 9850 a 10.150 Ω en el eje horizontal y la densidad, de 0 a 0,013 por ohmio, en el vertical. Las barras azules forman una campana centrada en 10.000 Ω y la curva negra de la densidad normal pasa por encima de ellas, con su máximo de 0,012 por ohmio. Dos líneas verticales discontinuas marcan la tolerancia del 1 % en 9900 y 10.100 Ω, a tres desviaciones típicas del centro; fuera de ellas, las colas, sombreadas en amarillo, son casi invisibles: contienen el 0,27 % de las piezas.](figures/05-prob-normal-resistors.svg "Resistencias de 10 kΩ al 1 % con la hipótesis σ = tolerancia/3: el histograma de densidad sigue a la campana, y solo el 0,27 % cae fuera de la tolerancia")

## Lognormal y Weibull: familias para lo que no es simétrico

La normal es simétrica y admite valores negativos, y muchas magnitudes no son ni lo uno ni lo otro: el tiempo de respuesta de un servicio, el tiempo de reparación de una avería, la vida de un componente. Dos familias de dos parámetros cubren casi todos esos casos.

La **lognormal**: X es lognormal si ln X es normal, X = e^Y con Y ~ N(μ, σ²). Sale cuando un valor es el **producto** de muchos factores independientes (el logaritmo convierte el producto en una suma, y la suma tiende a normal). Es siempre positiva y tiene una cola larga a la derecha: unos pocos valores muy grandes. Las latencias de un servicio web suelen parecerse más a una lognormal que a una normal: la mayoría de las peticiones son rápidas y unas pocas tardan muchísimo más. Sus parámetros μ y σ son los del logaritmo, no los de X: la mediana de X es e^μ, y la media, mayor, e^(μ + σ²/2); su coeficiente de variación (desviación típica entre media) es √(e^(σ²) − 1).

La **Weibull**: con escala η y forma β, F(t) = 1 − e^(−(t/η)^β). Con β = 1 es la exponencial; con β > 1, la probabilidad de fallar en el instante siguiente crece con la edad (desgaste), y con β < 1, decrece (mortalidad infantil). El capítulo 2 de *Fiabilidad y reparación* la estudia a fondo, con su papel de Weibull, y el 5 ajusta sus parámetros con datos censurados.

Las dos están en `random`, con convenios de parámetros que conviene leer dos veces:

```python
rng = random.Random(2026)
lognormales = [rng.lognormvariate(0.0, 1.0) for _ in range(N)]
mediana = sorted(lognormales)[N // 2]
print(round(mediana, 2), round(sum(lognormales) / N, 2), round(math.exp(0.5), 2))  # => 0.99 1.63 1.65
weibull = [rng.weibullvariate(1000.0, 3.5) for _ in range(N)]
print(round(sum(t < 1000 for t in weibull) / N, 3), round(1 - math.exp(-1), 3))  # => 0.632 0.632
```

`lognormvariate(mu, sigma)` recibe los parámetros del logaritmo: con μ = 0 y σ = 1, la mediana es e⁰ = 1 y la media, e^0,5 ≈ 1,65, muy por encima (la cola arrastra la media); la simulación da 0,99 y 1,63. `weibullvariate(alpha, beta)` recibe primero la **escala** y luego la **forma**, al revés que otras bibliotecas: con η = 1000 h, sea cual sea β, el 63,2 % de las piezas ha fallado a las 1000 horas (1 − e^(−1)), que es la definición de la vida característica.

## Cambio de variable: la potencia en una resistencia

Una fuente mal regulada alimenta una carga de R = 10 Ω con una tensión que varía de un aparato a otro, uniforme entre 4,5 y 5,5 V. La potencia es P = V²/R. ¿Cómo se distribuye P? No es uniforme: el cuadrado estira los valores altos más que los bajos.

El método que siempre funciona es pasar por la función de distribución. Para p entre 2,025 W (4,5²/10) y 3,025 W (5,5²/10), como V es positiva y V²/R crece con V,

F_P(p) = P(V²/R ≤ p) = P(V ≤ √(p·R)) = F_V(√(p·R))

y derivando con la regla de la cadena (capítulo 6 de *Cálculo*),

f_P(p) = f_V(√(p·R)) · d√(p·R)/dp = f_V(v) · R/(2v),     con v = √(p·R)

En general, si Y = g(X) con g creciente (o decreciente) y derivable, **f_Y(y) = f_X(x)·|dx/dy|**, con x = g⁻¹(y). El factor |dx/dy| corrige el estiramiento: donde g estira mucho el eje (dy/dx grande), la misma probabilidad se reparte en más longitud y la densidad baja. Las unidades lo confirman: f_V está en 1/V, dx/dy = dv/dp en V/W, y f_P sale en 1/W.

```python
R_CARGA, V_LO, V_HI = 10.0, 4.5, 5.5


def densidad_potencia(p):
    v = math.sqrt(p * R_CARGA)
    if not V_LO <= v <= V_HI:
        return 0.0
    return 1 / (V_HI - V_LO) * R_CARGA / (2 * v)


rng = random.Random(2026)
potencias = [rng.uniform(V_LO, V_HI) ** 2 / R_CARGA for _ in range(N)]
print(round(densidad_potencia(2.03), 3), round(densidad_potencia(3.02), 3))  # => 1.11 0.91
area = sum(densidad_potencia(2.025 + (k + 0.5) * 0.001) * 0.001 for k in range(1000))
print(round(area, 6))  # => 1.0
print(round(sum(p <= 2.5 for p in potencias) / N, 4), round(math.sqrt(2.5 * R_CARGA) - V_LO, 4))  # => 0.502 0.5
print(round(sum(potencias) / N, 4), ((V_LO + V_HI) / 2) ** 2 / R_CARGA)  # => 2.5073 2.5
```

La densidad de P baja de 1,11 a 0,91 por vatio a lo largo del intervalo, y su área es 1 (la tercera línea la integra con la regla del punto medio). La mitad de los aparatos disipa menos de 2,5 W, porque P ≤ 2,5 W equivale a V ≤ 5 V, el centro del intervalo de la tensión. Pero la **potencia media** de la simulación es 2,507 W, no los 2,5 W que da la tensión media (5 V)²/10 Ω: la potencia de la tensión media no es la potencia media. Con una función que se curva hacia arriba, como el cuadrado, la media de la función es mayor que la función de la media (la **desigualdad de Jensen**). La diferencia aquí es pequeña (un 0,3 %), pero con variaciones más grandes no lo es, y el capítulo 9 la convierte en la corrección de segundo orden de la propagación de errores.

![Histograma de densidad de la potencia disipada en una carga de 10 Ω cuando la tensión es uniforme entre 4,5 y 5,5 V, con 100.000 valores simulados: la potencia va de 2,0 a 3,1 W en el eje horizontal y la densidad, de 0 a 1,6 por vatio, en el vertical. Las barras azules empiezan en 2,025 W y acaban en 3,025 W, y van bajando suavemente de izquierda a derecha. La curva negra de la densidad calculada con el cambio de variable, f(p) = 5/√(10p), pasa por encima de ellas, de 1,11 a 0,91. Una línea vertical discontinua marca la mediana, 2,5 W, y otra, apenas a su derecha, la media, 2,507 W.](figures/05-prob-power-density.svg "La potencia en la carga no es uniforme aunque la tensión lo sea: el cuadrado estira la parte alta, y la densidad baja")

Si g no es monótona, hay que sumar sobre todas las x que van a la misma y. El ejercicio 2 lo hace con una tensión de ruido de media cero, en la que +v y −v dan la misma potencia.

## Cuantiles

El **cuantil** de orden u de X es el valor x_u que deja una probabilidad u por debajo: F(x_u) = u, o x_u = F⁻¹(u). Para una variable continua con F creciente es exactamente la inversa de F; en general (discretas, F con tramos planos), es el menor x con F(x) ≥ u, como en el capítulo 4. La **mediana** es el cuantil 0,5; los cuartiles, 0,25 y 0,75; y los **percentiles** de latencia de un servicio (p50, p95, p99) son los cuantiles 0,50, 0,95 y 0,99 de su tiempo de respuesta.

Para la exponencial, F(t) = 1 − e^(−λt) = u se despeja: **t_u = −ln(1 − u)/λ**. El percentil 99 del tiempo entre peticiones del servidor de referencia es −ln(0,01)/80 = 57,6 ms, más de cuatro veces la media. Despejar F también sirve al revés: si U es uniforme en (0, 1), entonces −ln(1 − U)/λ es exponencial, porque P(−ln(1 − U)/λ ≤ t) = P(U ≤ 1 − e^(−λt)) = F(t). Es el método de la **transformada inversa**, que convierte uniformes en cualquier distribución cuya F se pueda invertir, y es una de las etapas del proyecto del capítulo 6:

```python
t99 = -math.log(1 - 0.99) / LAM
print(round(t99 * 1000, 1), round(sorted(esperas)[int(0.99 * N)] * 1000, 1))  # => 57.6 57.1
rng = random.Random(2026)
por_inversa = [-math.log(1 - rng.random()) / LAM for _ in range(N)]
print(round(sum(t > 0.025 for t in por_inversa) / N, 4), por_inversa == esperas)  # => 0.1343 True
```

El percentil 99 de las esperas simuladas (el valor que ocupa el puesto 99.000 de los 100.000 ordenados) queda a medio milisegundo de la fórmula, dentro de lo que cabe esperar con mil valores en la cola. Las exponenciales fabricadas con la inversa pasan de 25 ms un 13,4 % de las veces, y la comparación con `esperas` sale `True`: son exactamente las mismas, porque `expovariate` está programada así en CPython.

## Con el ordenador

Imagina un fabricante cuyo proceso produce resistencias de 10 kΩ con una desviación normal de σ = 1,5 % (sin filtrar), que mide cada pieza y vende como «1 %» las que caen dentro de ±1 % y como «5 %» las que caen entre el 1 % y el 5 %. (Si algún fabricante real hace exactamente esto es otra cuestión, y los que se han medido muestran de todo; el ejercicio es ver qué le hace el filtrado a la distribución.) ¿Qué fracción de la producción va a cada caja, y cómo se distribuyen las del 5 %?

```python
SIGMA_PROC = 1.5   # % de desviación del proceso
rng = random.Random(2026)
desviaciones = [rng.gauss(0.0, SIGMA_PROC) for _ in range(N)]
caja_1 = [d for d in desviaciones if abs(d) <= 1]
caja_5 = [d for d in desviaciones if 1 < abs(d) <= 5]
teorica_1 = Phi(1 / SIGMA_PROC) - Phi(-1 / SIGMA_PROC)
print(round(len(caja_1) / N, 4), round(teorica_1, 4), round(len(caja_5) / N, 4))  # => 0.4941 0.495 0.5051
dentro_2 = sum(abs(d) <= 2 for d in caja_5) / len(caja_5)
teorica_2 = (Phi(2 / SIGMA_PROC) - Phi(1 / SIGMA_PROC)) / (Phi(5 / SIGMA_PROC) - Phi(1 / SIGMA_PROC))
print(round(dentro_2, 3), round(teorica_2, 3))  # => 0.641 0.64
print(sum(abs(d) < 1 for d in caja_5))  # => 0
```

La mitad de la producción va a la caja del 1 % y la otra mitad a la del 5 %. La densidad de las del 5 % es la normal **condicionada** a 1 % < |d| ≤ 5 %: la densidad de la normal dentro de esa región, dividida por su probabilidad (la definición de probabilidad condicionada del capítulo 3, aplicada a densidades). Tiene un **agujero** en el centro: ninguna resistencia «del 5 %» está a menos del 1 % del nominal, y el 64 % está entre el 1 % y el 2 %. Si diseñas un circuito suponiendo que las resistencias del 5 % son normales centradas con σ = 5 %/3 ≈ 1,7 %, aciertas por casualidad la anchura, pero la forma es otra: un divisor con dos de estas resistencias no tiene la distribución que darían dos normales. El capítulo 9 calcula cómo se combinan las tolerancias, y el 11 de *Fiabilidad y reparación* compara un Monte Carlo como este con cinco copias reales de un circuito.

## Resumen

- Una variable **continua** tiene densidad f ≥ 0 con P(a ≤ X ≤ b) = ∫ₐᵇ f; la probabilidad es un área. Un valor concreto tiene probabilidad 0. f = F′ y F(x) = ∫ f desde −∞ hasta x.
- f no es una probabilidad: puede pasar de 1 y tiene unidades (1/unidad de x). Se estima con un histograma de densidad, recuento/(N·anchura).
- **Uniforme** U(a, b): f = 1/(b − a). Fases, error de cuantificación, `random()`.
- **Exponencial** Exp(λ): f = λe^(−λt), P(T > t) = e^(−λt). Tiempo hasta el siguiente suceso de un proceso de Poisson (media 12,5 ms con 80 peticiones por segundo). Sin memoria, como la geométrica.
- **Normal** N(μ, σ²) (con la varianza en la notación): Φ(z) = ½(1 + erf(z/√2)), regla 68-95-99,7, cuantil 1,96 para el 97,5 %. `statistics.NormalDist` para contrastar. Hipótesis del libro para tolerancias: σ = tolerancia/3, que deja fuera un 0,27 %.
- **Lognormal** (el logaritmo es normal; productos de factores; colas largas, latencias) y **Weibull** (escala η y forma β; fiabilidad). En `random`, los parámetros de `lognormvariate` son los del logaritmo y `weibullvariate` pide primero la escala.
- **Cambio de variable** con g monótona: f_Y(y) = f_X(x)·|dx/dy|. En general, pasa por la función de distribución. La función de la media no es la media de la función (Jensen).
- **Cuantil** x_u = F⁻¹(u): mediana, percentiles. Para la exponencial, −ln(1 − u)/λ. Si U es uniforme, F⁻¹(U) tiene distribución F (transformada inversa).

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Una variable tiene densidad f(x) = c·x en [0, 2] y 0 fuera. ¿Cuánto vale c? ¿Cuánto vale f(2), y por qué no es un problema que pase de 1? Calcula su función de distribución, su mediana y P(X > 1), y compruébalo generando valores con la transformada inversa.</summary>

El área tiene que valer 1: ∫₀² c·x dx = c·2 = 1, así que c = 1/2 y f(2) = 1. En este caso no pasa de 1, pero con el intervalo [0, 1] haría falta c = 2 y f(1) = 2; no es un problema porque f es una probabilidad **por unidad de longitud**, y lo que no puede pasar de 1 es la probabilidad de un intervalo, el área. La distribución es F(x) = ∫₀ˣ t/2 dt = x²/4 en [0, 2]. La mediana resuelve x²/4 = 1/2: x = √2 ≈ 1,414. Y P(X > 1) = 1 − F(1) = 3/4. Para generar, se invierte F: x²/4 = u da x = 2·√u.

```python
rng = random.Random(2026)
valores = [2 * math.sqrt(rng.random()) for _ in range(N)]
print(round(sum(v > 1 for v in valores) / N, 3), round(sorted(valores)[N // 2], 3))  # => 0.749 1.411
```

La simulación da P(X > 1) ≈ 0,749 y una mediana de 1,411, como la cuenta dentro de su error. Fíjate en que la mediana está por encima del centro del intervalo (1): la densidad crece hacia la derecha, y hay más probabilidad allí.
</details>

<details class="ej" markdown="1">
<summary>2. La tensión de ruido en bornes de una resistencia de 10 Ω es V ~ N(0, σ²) con σ = 1 mV. Calcula la densidad de la potencia instantánea P = V²/R (cuidado: +v y −v dan la misma P) y compruébala con un histograma simulado. ¿Qué probabilidad hay de que P pase de 4 veces su media?</summary>

g(v) = v²/R no es monótona, así que se pasa por la distribución. Para p > 0, P ≤ p equivale a −√(pR) ≤ V ≤ √(pR):

F_P(p) = F_V(√(pR)) − F_V(−√(pR)),     f_P(p) = [f_V(√(pR)) + f_V(−√(pR))]·R/(2√(pR)) = f_V(√(pR))·√(R/p)

usando que la normal es simétrica. Cada una de las dos ramas aporta su término con el factor |dv/dp|. La media de P es σ²/R (capítulo 7), y P > 4·σ²/R equivale a |V| > 2σ: un 4,55 %, por la regla 68-95-99,7.

```python
R_RUIDO, SIGMA_V = 10.0, 1e-3


def densidad_p_ruido(p):
    v = math.sqrt(p * R_RUIDO)
    return NormalDist(0, SIGMA_V).pdf(v) * math.sqrt(R_RUIDO / p)


rng = random.Random(2026)
pot = [rng.gauss(0, SIGMA_V) ** 2 / R_RUIDO for _ in range(N)]
media_p = SIGMA_V**2 / R_RUIDO
ancho = 0.1 * media_p
hist = histograma_densidad(pot, 0.0, 3 * media_p, 30)
print(all(abs(hist[k] - densidad_p_ruido((k + 0.5) * ancho)) < 0.1 * densidad_p_ruido((k + 0.5) * ancho) for k in range(2, 30)))  # => True
print(round(sum(p > 4 * media_p for p in pot) / N, 4), round(2 * (1 - Phi(2)), 4))  # => 0.0449 0.0455
```

El histograma coincide con la densidad dentro del 10 % en todas las clases salvo las dos primeras: la densidad tiende a infinito en p = 0 (como 1/√p), y una barra ancha cerca de ahí no la representa bien (es integrable, así que el área sigue siendo 1). Es la distribución **chi-cuadrado** con un grado de libertad, escalada, que reaparece en el ruido del capítulo 18 y en los contrastes del 14.
</details>

<details class="ej" markdown="1">
<summary>3. Dos servicios tienen el mismo tiempo medio de respuesta, 12,5 ms. El primero es exponencial y el segundo lognormal con σ = 1 (parámetro del logaritmo). Tu objetivo de servicio dice «p99 por debajo de 60 ms». ¿Cuál lo cumple? Calcula el p99 y la mediana de los dos.</summary>

Para la exponencial con media 12,5 ms, λ = 80/s y el p99 es −ln(0,01)/80. Para la lognormal, la media es e^(μ + σ²/2) = 0,0125, así que μ = ln 0,0125 − σ²/2, y el cuantil u es e^(μ + σ·z_u), con z_u el cuantil de la normal estándar (el logaritmo es monótono, así que los cuantiles pasan a través de él).

```python
media_t, sigma_log = 0.0125, 1.0
mu_log = math.log(media_t) - sigma_log**2 / 2
p99_exp = -math.log(0.01) / (1 / media_t)
p99_log = math.exp(mu_log + sigma_log * Z.inv_cdf(0.99))
print(round(p99_exp * 1000, 1), round(p99_log * 1000, 1))  # => 57.6 77.6
print(round(math.log(2) * media_t * 1000, 2), round(math.exp(mu_log) * 1000, 2))  # => 8.66 7.58
```

Con la misma media, la exponencial cumple (57,6 ms) y la lognormal no (77,6 ms). La lognormal tiene una mediana **menor** (7,6 ms frente a 8,7: la mayoría de sus peticiones son más rápidas) y una cola más pesada, que es la que manda en el p99. Por eso los objetivos de servicio se escriben con percentiles y no con medias: la media no distingue estos dos servicios, y los usuarios que esperan más de 60 ms sí. Y por eso conviene mirar la forma de la distribución de latencias (un histograma con eje logarítmico) antes de suponer cualquier modelo.
</details>
