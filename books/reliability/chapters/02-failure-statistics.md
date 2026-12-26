# La estadística del fallo

En el capítulo 1 las poblaciones de fallos venían dadas: mil placas con su tabla de fallos por año, una bañera con sus parámetros. En la realidad nadie te da la tabla. Tienes veinte unidades en un ensayo, dos han fallado y dieciocho siguen funcionando, y te preguntan cuánto va a durar el producto. O tienes un ensayo de mil horas sin ningún fallo y te preguntan si puedes prometer un MTBF de cien mil. O lees en una hoja de datos «MTBF > 1 000 000 h» y quieres saber de dónde sale semejante cifra, si nadie ha tenido un aparato encendido 114 años.

Este capítulo da las herramientas: las dos distribuciones que más se usan en fiabilidad, la **exponencial** (y su curiosa falta de memoria) y la de **Weibull**, con su forma β y su escala η; un vistazo a la **lognormal**; cómo estimar un MTBF con pocos fallos y, sobre todo, **cuánto te puedes fiar** de esa estimación (el intervalo de confianza con la distribución chi-cuadrado, programada desde cero); qué se puede decir cuando no ha fallado nada (la **regla del 3**); por qué no puedes tirar las unidades que sobreviven (los **datos censurados**), y de dónde salen los MTBF de un millón de horas: ensayos acelerados y bases de datos de predicción como MIL-HDBK-217F, SN 29500 o IEC 61709. El ajuste completo de una Weibull con datos censurados es el proyecto del capítulo 5.

## Por qué hace falta estadística

Lanza una moneda diez veces y sale cara siete. ¿Está trucada? Probablemente no: con diez lanzamientos, siete caras pasa con una moneda normal más de una vez de cada diez. Con los fallos ocurre lo mismo, pero peor, porque los fallos son **escasos**: un buen producto falla poco, y en un ensayo razonable verás dos, tres o ningún fallo. Con tan pocos sucesos, la estimación «puntual» (dividir horas entre fallos) puede estar lejísimos de la verdad, y lo que importa es saber **cuánto** puede estar de lejos.

La estadística del fallo contesta tres preguntas, y conviene no mezclarlas:

1. **¿Qué forma tiene la distribución?** ¿Tasa constante, que baja o que sube? Eso dice qué mecanismo domina (capítulo 1) y qué medidas tienen sentido: con desgaste, el MTBF no sirve de nada.
2. **¿Cuánto valen sus parámetros?** La tasa λ, o la β y la η de una Weibull.
3. **¿Con qué confianza?** Un intervalo que contenga el valor verdadero con una probabilidad elegida (el 90 %, el 95 %).

## La exponencial: un componente sin memoria

La distribución **exponencial** es la de la tasa de fallos constante: R(t) = e^(−λt), F(t) = 1 − e^(−λt), f(t) = λ·e^(−λt) y h(t) = λ. Su media es 1/λ (el MTBF del capítulo 1) y su mediana, ln 2/λ ≈ 0,693/λ: la mitad de la población ha fallado bastante antes de llegar a la media.

Su propiedad más rara es que **no tiene memoria**: la probabilidad de que un elemento que ha funcionado s horas funcione t horas más es la misma que la de uno nuevo. En fórmulas, P(T > s + t | T > s) = P(T > t). Para un componente con tasa constante, «usado» y «nuevo» son lo mismo. Suena absurdo para algo que envejece, y lo es: por eso la exponencial solo describe bien los **fallos aleatorios** del fondo de la bañera, los que vienen de fuera (una sobretensión, una descarga) y no de la edad. Con una simulación se ve, y se ve también lo que pasa con una distribución que sí envejece:

```python
import math
import random

random.seed(2)
N = 200_000
lam = 1 / 1000                                   # MTBF de 1000 h
exponencial = [random.expovariate(lam) for _ in range(N)]
desgaste = [random.weibullvariate(1000, 3.5) for _ in range(N)]   # η = 1000 h, β = 3,5

def sobreviven_mas(muestras, ya, mas):
    """Entre los que han llegado vivos a `ya`, fracción que aguanta `mas` horas más."""
    vivos = [t for t in muestras if t > ya]
    return sum(t > ya + mas for t in vivos) / len(vivos)

print(round(sobreviven_mas(exponencial, 0, 500), 3), round(sobreviven_mas(exponencial, 1500, 500), 3))  # => 0.606 0.604
print(round(sobreviven_mas(desgaste, 0, 500), 3), round(sobreviven_mas(desgaste, 800, 500), 3))  # => 0.916 0.129
print(round(math.exp(-500 * lam), 3))  # => 0.607
```

Con la exponencial, un componente nuevo y uno que lleva 1500 horas tienen la misma probabilidad (un 61 %) de aguantar 500 horas más. Con la Weibull de β = 3,5, uno nuevo la tiene del 92 % y uno que lleva 800 horas, solo del 13 %. **Si tu componente se gasta, la exponencial te engañará**: dirá que el usado es tan bueno como el nuevo. La consecuencia práctica más importante: con tasa constante, **cambiar piezas preventivamente no sirve de nada** (la nueva no es mejor que la vieja); con desgaste, sí.

## La distribución de Weibull

Para todo lo que no es tasa constante, la herramienta estándar es la distribución de **Weibull**, que tiene dos parámetros:

- F(t) = 1 − exp(−(t/η)^β), R(t) = exp(−(t/η)^β)
- h(t) = (β/η)·(t/η)^(β−1)

La **escala η** (*eta*) es un tiempo: el tiempo al que ha fallado el 63,2 % de la población, sea cual sea β, porque F(η) = 1 − e^(−1) = 0,632. Se la llama **vida característica**. La **forma β** (*beta*) dice cómo cambia la tasa de fallos con el tiempo, y es el parámetro que se interpreta:

- **β < 1**: la tasa **baja**. Mortalidad infantil: defectos de fabricación que se manifiestan pronto. Si un ensayo da β < 1, hay que buscar en el proceso (soldaduras, ESD al montar, un lote malo), no en el diseño.
- **β = 1**: tasa **constante**. Es la exponencial, con η = 1/λ. Fallos aleatorios, o una mezcla de muchos mecanismos distintos que se compensan.
- **β > 1**: la tasa **sube**. Desgaste. Con β entre 1 y 2, un envejecimiento suave; con β de 3 o 4, la distribución se parece a una campana (la fatiga de las soldaduras y el secado de los electrolíticos suelen dar betas así); con β muy alto, todos fallan casi a la vez.

![Dos gráficas, una encima de otra, con el tiempo en el eje horizontal de 0 a 2,5 veces la vida característica η. Arriba, la densidad de fallos f(t) para tres valores de β: con β igual a 0,5 es una curva que empieza muy alta y cae rápidamente; con β igual a 1 es una exponencial que baja desde 1; con β igual a 3,5 es una campana centrada algo por debajo de η. Abajo, la tasa de fallos h(t) para los mismos tres valores: con β igual a 0,5 baja con el tiempo, con β igual a 1 es una recta horizontal en 1 y con β igual a 3,5 sube cada vez más deprisa. Una línea vertical discontinua marca t igual a η, donde ha fallado el 63,2 % de la población en los tres casos.](figures/02-weibull-shapes.svg "La forma β decide si la tasa baja (β < 1), es constante (β = 1) o sube (β > 1)")

Tres cifras que se calculan a partir de β y η y que conviene saber sacar:

- La **media** (el MTTF): η·Γ(1 + 1/β), donde Γ es la función gamma (en Python, `math.gamma`). Con β = 1 vale η; con β entre 1 y 4, entre 0,89 y 1 veces η.
- La **mediana** (el 50 %): η·(ln 2)^(1/β).
- La **vida B10** (o L10): el tiempo al que ha fallado el 10 %, η·(−ln 0,9)^(1/β). Se usa mucho en rodamientos, ventiladores y relés, porque a un cliente le interesa más cuándo empiezan a fallar que cuándo ha fallado la media.

```python
def weibull_F(t, beta, eta):
    return 1 - math.exp(-((t / eta) ** beta))

def media(beta, eta):
    return eta * math.gamma(1 + 1 / beta)

def bx(x, beta, eta):
    """Tiempo al que ha fallado la fracción x (B10: x = 0,10)."""
    return eta * (-math.log(1 - x)) ** (1 / beta)

eta = 10_000
for beta in (0.5, 1, 3.5):
    print(f"β = {beta}: media {media(beta, eta):7.0f} h  mediana {bx(0.5, beta, eta):6.0f} h  B10 {bx(0.1, beta, eta):5.0f} h")
print(round(weibull_F(eta, 3.5, eta), 3))  # => 0.632
print(round(bx(0.1, 1, eta) / eta, 4))  # => 0.1054
```

```text
β = 0.5: media   20000 h  mediana   4805 h  B10   111 h
β = 1: media   10000 h  mediana   6931 h  B10  1054 h
β = 3.5: media    8997 h  mediana   9006 h  B10  5257 h
```

Las tres poblaciones tienen la misma vida característica, 10 000 h, y no se parecen en nada. Con β = 0,5, la media es el doble de η (unos pocos supervivientes muy longevos la estiran) y el 10 % ha fallado a las 111 horas. Con β = 3,5, media y mediana coinciden y hasta las 5257 horas no ha fallado el 10 %. Por eso **un MTBF sin la forma de la distribución no dice casi nada**: tres productos con la misma «vida» pueden tener garantías completamente distintas.

Fíjate también en la exponencial (β = 1): el B10 es el 10,5 % del MTBF. Un componente con un MTBF de 100 000 horas y tasa constante tiene un 10 % de fallos a las 10 500 horas, algo más de un año encendido.

## La lognormal, brevemente

La otra distribución habitual es la **lognormal**: el logaritmo del tiempo de fallo sigue una normal, con media μ y desviación σ. Aparece cuando el fallo es el resultado de **muchos pequeños daños que se multiplican**: una grieta que crece en proporción a su tamaño, una degradación química cuya velocidad depende de lo que ya se ha degradado. La fatiga de materiales y muchos mecanismos de semiconductores (la electromigración del capítulo 3 se suele describir con ella) dan lognormales.

Su tasa de fallos sube, llega a un máximo y luego baja despacio: los que sobreviven a la «zona peligrosa» quedan en una cola larga. Con pocos datos, una lognormal y una Weibull con β de 2 a 4 son casi imposibles de distinguir en la zona central; donde se separan es en las colas, que es justo donde no hay datos. La biblioteca estándar de Python tiene la normal (`statistics.NormalDist`), y con ella la lognormal sale en una línea:

```python
from statistics import NormalDist

def lognormal_F(t, mediana, sigma):
    """La mediana es e^μ; σ, la desviación del logaritmo."""
    return NormalDist(math.log(mediana), sigma).cdf(math.log(t))

def tasa(F, t, dt=1.0):
    """Tasa de fallos numérica: los que fallan en dt entre los que quedan."""
    return (F(t + dt) - F(t)) / dt / (1 - F(t))

F = lambda t: lognormal_F(t, 10_000, 0.8)
for t in (2000, 10_000, 20_000, 60_000, 150_000):
    print(f"{t:7d} h  h = {tasa(F, t) * 1e6:6.1f} por millón de horas")
print(round(F(10_000), 3))  # => 0.5
```

```text
   2000 h  h =   33.7 por millón de horas
  10000 h  h =   99.7 por millón de horas
  20000 h  h =   88.7 por millón de horas
  60000 h  h =   53.9 por millón de horas
 150000 h  h =   30.4 por millón de horas
```

La tasa sube hasta el entorno de la mediana y después baja despacio. Para una extrapolación a tiempos largos, elegir lognormal o Weibull cambia el resultado mucho más que cualquier detalle del ajuste: decídelo por el mecanismo físico, no por cuál ajusta mejor diez puntos.

## Estimar el MTBF con pocos datos

Vuelve al caso de la introducción. Pones 20 fuentes en ensayo durante 2000 horas: 40 000 horas acumuladas. Fallan 2, y las reparas o las sustituyes para que el ensayo siga con 20. Si la tasa es constante (y ese «si» hay que justificarlo), la estimación natural del MTBF es el tiempo acumulado entre los fallos: 40 000 / 2 = 20 000 horas.

Pero con dos fallos, ¿cuánto puede equivocarse esa cifra? Mucho. La clave para calcularlo es que, con tasa constante, **el número de fallos en un tiempo T sigue una distribución de Poisson** con media λT: la probabilidad de ver exactamente k fallos es e^(−λT)·(λT)^k/k!. Con 40 000 horas, un MTBF verdadero de 10 000 h (λT = 4) daría dos o menos fallos el 24 % de las veces; uno de 60 000 h (λT = 0,67), el 97 %. Los dos son compatibles con lo que has visto.

El intervalo de confianza se construye preguntando: ¿cuál es el MTBF más bajo para el que ver 2 fallos o menos todavía sería razonablemente probable (por ejemplo, un 5 %)? La respuesta se expresa con la distribución **chi-cuadrado** (χ²), porque la suma de Poisson y la χ² con un número par de grados de libertad son la misma cuenta: P(χ²₂ₘ > x) = Σ_{i<m} e^(−x/2)·(x/2)^i/i!. Eso permite programarla sin bibliotecas:

```python
def chi2_cdf_par(x, gl):
    """P(χ² ≤ x) con un número par de grados de libertad, vía la suma de Poisson."""
    m = gl // 2
    termino, suma = math.exp(-x / 2), 0.0
    for i in range(m):
        suma += termino
        termino *= (x / 2) / (i + 1)
    return 1 - suma

def biseccion(f, a, b, iteraciones=200):
    fa = f(a)
    for _ in range(iteraciones):
        m = (a + b) / 2
        if (f(m) > 0) == (fa > 0):
            a, fa = m, f(m)
        else:
            b = m
    return (a + b) / 2

def chi2_inv(p, gl):
    """El x tal que P(χ² ≤ x) = p, por bisección."""
    return biseccion(lambda x: chi2_cdf_par(x, gl) - p, 0.0, 1000.0)

print(round(chi2_inv(0.95, 2), 4), round(chi2_inv(0.95, 6), 4))  # => 5.9915 12.5916
```

Los valores coinciden con los de cualquier tabla de la χ² (5,991 y 12,592). Con ellos, los límites del MTBF para un ensayo **que se para a un tiempo fijado** T con r fallos (el caso habitual) son:

- Límite inferior, con confianza C: MTBF ≥ 2T / χ²(C; 2r + 2).
- Límite superior: MTBF ≤ 2T / χ²(1 − C; 2r).

Los grados de libertad son 2r + 2 en el inferior porque el ensayo pudo pararse justo antes del siguiente fallo. (Si el ensayo se para en el fallo r, los dos límites usan 2r.)

```python
def mtbf_intervalo(horas, fallos, confianza=0.90):
    """Intervalo bilateral del MTBF para un ensayo parado a un tiempo fijo."""
    a = (1 - confianza) / 2
    inferior = 2 * horas / chi2_inv(1 - a, 2 * fallos + 2)
    superior = 2 * horas / chi2_inv(a, 2 * fallos) if fallos > 0 else math.inf
    return inferior, superior

lo, hi = mtbf_intervalo(40_000, 2)
print(round(lo), round(hi))  # => 6353 112561
for horas, fallos in ((40_000, 2), (200_000, 10), (2_000_000, 100)):
    lo, hi = mtbf_intervalo(horas, fallos)
    print(f"{fallos:3d} fallos: MTBF {horas / fallos:6.0f} h, entre {lo:6.0f} y {hi:6.0f} h ({hi / lo:4.1f} veces)")
```

```text
  2 fallos: MTBF  20000 h, entre   6353 y 112561 h (17.7 veces)
 10 fallos: MTBF  20000 h, entre  11791 y  36864 h ( 3.1 veces)
100 fallos: MTBF  20000 h, entre  16938 y  23770 h ( 1.4 veces)
```

Con dos fallos, el MTBF verdadero está, con un 90 % de confianza, entre 6400 y 113 000 horas: casi un factor 18. **La estimación puntual de 20 000 h no vale casi nada sin su intervalo.** Con diez fallos el factor baja a 3, y con cien, a 1,4. La anchura depende del número de **fallos**, no del número de unidades ni de horas: diez unidades durante mucho tiempo o mil durante poco dan la misma precisión si producen los mismos fallos.

![Gráfica con el número de fallos observados en el eje horizontal, de 1 a 30, en escala logarítmica, y en el vertical el MTBF relativo a la estimación puntual, también logarítmico, de 0,1 a 20. Dos curvas: el límite superior del intervalo del 90 % baja desde casi 20 veces con un fallo hasta 1,4 veces con 30 fallos; el límite inferior sube desde 0,21 veces con un fallo hasta unas 0,74 con 30. Una línea horizontal en 1 marca la estimación puntual. El intervalo se estrecha deprisa al principio y despacio después.](figures/02-mtbf-interval.svg "El intervalo del 90 % del MTBF, relativo a la estimación puntual: con pocos fallos, abarca más de un orden de magnitud")

## Cero fallos: la regla del 3

¿Y si no falla nada? Es el caso más frecuente en un ensayo de un producto bueno, y la estimación puntual (horas entre cero fallos) es infinita. Lo que sí se puede dar es un **límite inferior**: con r = 0, el MTBF ≥ 2T/χ²(C; 2), y como χ²(C; 2) = −2·ln(1 − C), queda MTBF ≥ T/(−ln(1 − C)). Para C = 95 %, −ln(0,05) = 2,996 ≈ 3: **con cero fallos en T horas, la tasa es menor que 3/T con un 95 % de confianza**. Es la **regla del 3**.

Vale también para ensayos de tipo «pasa o no pasa»: si pruebas n unidades y no falla ninguna, la probabilidad de fallo por unidad es menor que 3/n con un 95 % de confianza. Cien placas sin fallo en la prueba final demuestran un rendimiento mejor del 97 %, no del 100 %.

```python
def mtbf_minimo_cero_fallos(horas, confianza=0.95):
    return horas / -math.log(1 - confianza)

print(round(-math.log(0.05), 3))  # => 2.996
print(round(mtbf_minimo_cero_fallos(10 * 1000)))  # => 3338
print(round(2 * 10_000 / chi2_inv(0.95, 2)))  # => 3338

# ¿Cuántas horas de ensayo sin fallos hacen falta para demostrar un MTBF de 10⁶ h?
horas = 1e6 * -math.log(0.05)
print(round(horas / 8766), "años-unidad")  # => 342 años-unidad
```

Diez unidades durante mil horas sin fallos solo demuestran un MTBF de 3300 horas. Para demostrar un millón de horas sin ningún fallo harían falta tres millones de horas de ensayo: 342 unidades durante un año entero, o 3420 unidades durante un mes. **Nadie demuestra un MTBF de un millón de horas a temperatura normal.** Se acelera (con temperatura, capítulo 4) o se calcula con una base de datos; las dos cosas, al final del capítulo.

## Datos censurados: no tires a los supervivientes

En un ensayo real casi nunca fallan todas las unidades: lo paras a las mil horas, o algunas se retiran para otra prueba, o el cliente devuelve unas y del resto no sabes nada. Esas unidades que **no han fallado todavía** son **datos censurados** (por la derecha): sabes que su tiempo de fallo es *mayor* que el que llevan, pero no cuánto.

La tentación es calcular la media de los tiempos de los que fallaron. Es un error grave: los que fallaron antes de parar el ensayo son, por definición, los que fallaron **pronto**. Su media subestima la vida, a veces muchísimo. Una simulación con 50 unidades de una Weibull conocida (β = 2, η = 5000 h, datos de muestra generados con semilla fija) y un ensayo que se para a las 3000 horas:

```python
random.seed(7)
beta_real, eta_real = 2.0, 5000
vidas = [random.weibullvariate(eta_real, beta_real) for _ in range(50)]
PARADA = 3000
fallos = [t for t in vidas if t <= PARADA]
censurados = [PARADA for t in vidas if t > PARADA]

print(len(fallos), "fallos y", len(censurados), "sin fallar a las", PARADA, "h")  # => 19 fallos y 31 sin fallar a las 3000 h
print(round(media(beta_real, eta_real)), "h de media verdadera")  # => 4431 h de media verdadera
print(round(sum(fallos) / len(fallos)), "h de media de los fallados")  # => 1908 h de media de los fallados
```

La media de los fallados, unas 1900 horas, es menos de la mitad de la verdadera. Los 31 supervivientes llevan información valiosísima: han aguantado al menos 3000 horas cada uno.

¿Cómo se usan? Con tasa constante es fácil: el estimador de máxima verosimilitud de λ es **fallos / tiempo acumulado por todas las unidades**, incluidos los supervivientes con el tiempo que llevan. Es exactamente lo que hizo la sección del MTBF (las 40 000 horas incluían las 18 fuentes que no fallaron). Con una Weibull hace falta más trabajo: un ajuste en papel de Weibull con rangos corregidos (método de Johnson) o la máxima verosimilitud con censura, que es el proyecto del capítulo 5. Lo que no se puede hacer es tirar los supervivientes, ni tratarlos como si hubieran fallado al parar el ensayo (eso también subestima).

![Diagrama de un ensayo de vida con diez unidades, una por fila, y el tiempo en horizontal de 0 a 3500 horas. Cada unidad es una barra que empieza en 0. Cuatro barras terminan antes de las 3000 horas con una cruz, que marca un fallo. Las otras seis llegan hasta la línea vertical discontinua de las 3000 horas, donde se para el ensayo, y terminan con un círculo hueco y una flecha hacia la derecha, que indica que la unidad no ha fallado y su vida real es mayor. Un rótulo explica que las cruces son fallos y los círculos, datos censurados.](figures/02-censored-timeline.svg "Un ensayo parado a las 3000 h: las cruces son fallos; los círculos, unidades que siguen vivas (censuradas)")

Dos condiciones para que la censura no sesgue el resultado. La primera, que la censura sea **independiente** del fallo: si retiras del ensayo las unidades que «empiezan a hacer cosas raras», estás censurando justo las que iban a fallar. La segunda, que todos los fallos sean **del mismo mecanismo**: si una unidad falla por algo ajeno al ensayo (se cayó de la mesa), para el mecanismo que estudias es una unidad censurada en ese momento, no un fallo. La avería de este capítulo va de eso.

## De dónde sale el MTBF de un millón de horas

Si nadie puede demostrar un millón de horas a temperatura ambiente, ¿cómo lo dan los fabricantes? De dos maneras.

**Con ensayos acelerados.** Los fabricantes de semiconductores ponen cientos de chips a funcionar a 125 o 150 °C durante mil horas o más (el ensayo HTOL, *high-temperature operating life*). A esa temperatura los mecanismos químicos van mucho más deprisa, y la ecuación de Arrhenius (capítulo 4) dice cuánto: es el **factor de aceleración** AF. Las horas del ensayo, multiplicadas por AF, equivalen a horas a la temperatura de uso. La nota de aplicación de Renesas «Calculation of Semiconductor Failure Rates» (W. J. Vigrass) da la cuenta completa: tasa en FIT = χ²(C; 2r + 2)/2 × 10⁹ / (unidades × horas × AF), con la constante de Boltzmann y una energía de activación de 0,7 eV «para un mecanismo desconocido»; y dice que la industria publica las tasas a 55 °C con un 60 % de confianza. Con 77 chips durante 1000 horas a 125 °C de unión y ningún fallo:

```python
K_BOLTZMANN = 8.617e-5          # eV/K

def aceleracion(ea, t_uso_c, t_ensayo_c):
    t_uso, t_ensayo = t_uso_c + 273.15, t_ensayo_c + 273.15
    return math.exp(ea / K_BOLTZMANN * (1 / t_uso - 1 / t_ensayo))

af = aceleracion(0.7, 55, 125)
horas_equivalentes = 77 * 1000 * af
fit_60 = chi2_inv(0.60, 2) / 2 * 1e9 / horas_equivalentes
fit_95 = chi2_inv(0.95, 2) / 2 * 1e9 / horas_equivalentes
print(round(af, 1))  # => 77.7
print(round(fit_60), "FIT al 60 %;", round(fit_95), "FIT al 95 %")  # => 153 FIT al 60 %; 501 FIT al 95 %
print(round(1e9 / fit_60 / 1e6, 1), "millones de horas de MTTF al 60 %")  # => 6.5 millones de horas de MTTF al 60 %
```

Mil horas de ensayo, cero fallos, y sale un MTTF de 6,5 millones de horas. La cifra es honesta en su contexto, pero hay que leer la letra pequeña: **un 60 % de confianza** (al 95 % la tasa es más del triple), una **energía de activación supuesta** (con 0,5 eV en lugar de 0,7, la aceleración baja de 78 a unas 22 y la tasa sube casi cuatro veces, ejercicio 2), y la **suposición de tasa constante** extrapolada desde mil horas. Y es la tasa del chip, en condiciones de laboratorio: no incluye las soldaduras, el condensador de al lado ni el rayo.

**Con bases de datos de predicción.** Para un equipo completo, se suman las tasas de fallos de sus componentes, sacadas de tablas, corregidas por la temperatura, la carga y el entorno. Las tres bases más citadas:

- **MIL-HDBK-217F**, el manual del Departamento de Defensa de EE. UU. Su última revisión es la Notice 2, de 28 de febrero de 1995. Da modelos por tipo de componente con factores de calidad, de entorno y de temperatura. Lleva tres décadas sin actualizarse, y sus modelos no reflejan las mejoras de la tecnología: el consorcio VITA publicó su propia corrección (ANSI/VITA 51.1), que, entre otras cosas, cambia el factor de calidad de los circuitos integrados comerciales, y solo con eso la tasa prevista para esos componentes se divide por diez.
- **SN 29500**, la norma de Siemens, organizada en partes por familias (integrados, discretos, pasivos, conectores, relés…), con tasas de referencia y modelos de conversión.
- **IEC 61709**, la norma internacional, cuya edición vigente es la tercera, de 2017 (adoptada en Europa como EN 61709). Lo importante es lo que **no** hace: no da tasas de fallos base. Da **condiciones de referencia** y **modelos de esfuerzo** para convertir una tasa conocida (de un fabricante, de tu propia experiencia en el campo) de unas condiciones a otras.

Las críticas a este enfoque son de fondo, no de detalle: suponen tasa constante para todo (es decir, ignoran el desgaste y la mortalidad infantil); tratan la fiabilidad como algo que depende del número y el tipo de componentes, cuando en la práctica la mayoría de los fallos de campo vienen del diseño (márgenes, capítulo 7), del montaje y del uso, que las tablas no ven; y sus cifras base, una vez desfasadas, dan resultados que pueden estar a un orden de magnitud de la realidad en cualquiera de los dos sentidos. Siguen siendo útiles para **comparar** dos diseños con la misma base, para encontrar el componente que más pesa en la suma, y porque algunos contratos las exigen. Para predecir cuántos aparatos te van a volver, valen mucho más los datos de campo de productos parecidos y los ensayos acelerados del mecanismo que te preocupa.

## En la mesa

Haz un ensayo de vida de verdad, con un mecanismo de desgaste real y en una noche: el de la **EEPROM del ATmega328P**. Cada escritura de una celda de EEPROM fuerza electrones a través de un óxido finísimo, y ese óxido se degrada un poco con cada ciclo (capítulo 3). La primera página de la hoja de datos garantiza 100 000 ciclos de escritura y borrado; cada escritura tarda unos 3,3 ms (capítulo 26 de *Electrónica digital*). Así que una celda escrita sin parar alcanza los 100 000 ciclos en unos seis minutos, y el millón en menos de una hora.

!!! nota "Lo que gastas"
    Este ensayo **destruye** las cuatro posiciones de EEPROM que usa (las direcciones 0, 64, 128 y 192), y conviene no usar después esas páginas para datos importantes. El resto del chip y de la EEPROM sigue funcionando. Usa una placa de pruebas, no la de un proyecto que tengas montado.

El programa escribe un patrón distinto en cada ciclo (0x55 y 0xAA, que invierten todos los bits) en cuatro bytes de páginas distintas, lo lee y apunta el ciclo en el que la lectura no coincide: ese es su fallo. Cada 100 000 ciclos informa por la UART, y al acabar resume. El bloque se ha comprobado en simavr con un tope de 3 ciclos (`CICLOS_MAX`); en tu placa, quita la directiva `cc` y déjalo una noche. El fichero `uart.h` es el de *Electrónica digital*:

```avr
// archivo: uart.h
// La UART como salida y entrada estándar: printf y fgets viajan por el cable USB-serie.
#ifndef UART_H
#define UART_H
#include <avr/io.h>
#include <stdio.h>
#define BAUD 9600
#include <util/setbaud.h>

static int uart_escribir(char c, FILE *flujo) {
    (void)flujo;
    while (!(UCSR0A & _BV(UDRE0))) {}
    UDR0 = c;
    return 0;
}

static int uart_leer(FILE *flujo) {
    (void)flujo;
    while (!(UCSR0A & _BV(RXC0))) {}
    return UDR0;
}

static FILE uart = FDEV_SETUP_STREAM(uart_escribir, uart_leer, _FDEV_SETUP_RW);

static inline void uart_iniciar(void) {
    UBRR0H = UBRRH_VALUE;
    UBRR0L = UBRRL_VALUE;
#if USE_2X
    UCSR0A |= _BV(U2X0);
#else
    UCSR0A &= ~_BV(U2X0);
#endif
    UCSR0B = _BV(TXEN0) | _BV(RXEN0);
    stdout = stdin = &uart;
}
#endif
```

```avr
// cc: -DCICLOS_MAX=3UL
// Ensayo de desgaste de la EEPROM: escribe y verifica cuatro bytes hasta que fallan.
#include <avr/eeprom.h>
#include <avr/interrupt.h>
#include <avr/sleep.h>
#include <stdint.h>
#include "uart.h"

#ifndef CICLOS_MAX
#define CICLOS_MAX 20000000UL      // tope de seguridad: unas 73 h con cuatro bytes
#endif
#define AVISO 100000UL
#define N 4

static uint8_t *const DIRECCION[N] = {(uint8_t *)0, (uint8_t *)64, (uint8_t *)128, (uint8_t *)192};

int main(void) {
    uart_iniciar();
    uint32_t fallo[N] = {0};       // ciclo del primer fallo; 0 = sigue vivo (censurado)
    uint8_t vivos = N;
    uint32_t ciclo = 0;
    while (ciclo < CICLOS_MAX && vivos > 0) {
        ciclo++;
        uint8_t patron = (ciclo & 1) ? 0x55 : 0xAA;
        for (uint8_t i = 0; i < N; i++) {
            if (fallo[i] != 0) continue;
            eeprom_write_byte(DIRECCION[i], patron);
            if (eeprom_read_byte(DIRECCION[i]) != patron) {
                fallo[i] = ciclo;
                vivos--;
                printf("byte %u: falla en el ciclo %lu\n", i, (unsigned long)ciclo);
            }
        }
        if (ciclo % AVISO == 0) {
            printf("%lu ciclos, %u vivos\n", (unsigned long)ciclo, vivos);
        }
    }
    printf("%u de %u bytes sin fallo tras %lu ciclos\n", vivos, N, (unsigned long)ciclo);  // => 4 de 4 bytes sin fallo tras 3 ciclos
    cli();
    sleep_mode();
}
```

Qué esperar: la hoja solo garantiza un mínimo, 100 000 ciclos, y es muy probable que tus cuatro bytes lo superen con mucho; no hay ningún valor «típico» publicado que puedas usar como predicción, así que el resultado es tuyo. Apunta, para cada byte, el ciclo del fallo o, si a la mañana siguiente sigue vivo, el ciclo al que paraste (es un dato censurado). Con cuatro datos podrás hacer muy poco más que decir «el peor de mis cuatro aguantó tantos ciclos»; si juntas los resultados de varias placas, el capítulo 5 te enseña a sacar β y η, y un β claramente mayor que 1 confirma que es desgaste.

Dos limitaciones del ensayo que conviene saber. Verifica la lectura **justo después** de escribir: una celda gastada puede leer bien en ese instante y perder el dato al cabo de días (la **retención**, que la hoja garantiza por separado), así que este ensayo sobrestima la vida útil. Y la temperatura importa: la degradación del óxido depende de ella, así que anota a cuántos grados estaba la placa.

## Avería

Juntas los resultados de tres placas del ensayo de la EEPROM: doce bytes. Once fallaron entre 1,9 y 4,6 millones de ciclos. El duodécimo «falló» en el ciclo 412. Al ajustar una Weibull con los doce datos, sale β = 0,6: mortalidad infantil, concluyes, la EEPROM tiene defectos de fabricación. Antes de escribirlo, repasas tus notas:

- El byte del ciclo 412 era el byte 0 de la placa C.
- Esa placa estaba conectada al ordenador portátil a través de un *hub* USB sin alimentación, junto con un disco externo.
- Al repetir el ensayo en ese mismo byte, con la placa conectada directamente al ordenador, el byte aguantó 3,1 millones de ciclos.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

El fallo del ciclo 412 **no es un fallo por desgaste**: un óxido que aguanta 3,1 millones de ciclos al repetir el ensayo no estaba gastado a los 412. Lo más probable es una caída de tensión: el disco externo, al arrancar, tira de la alimentación del *hub* sin alimentación propia, el ATmega se queda por debajo de lo que necesita durante una escritura, y el byte se graba mal o la lectura sale mal. El capítulo 26 de *Electrónica digital* explica por qué una escritura en EEPROM con la tensión baja corrompe datos, y para eso está el *brown-out*. Si la placa no tenía activado el BOD a 4,3 V, la CPU pudo seguir funcionando con una tensión insuficiente.

Para el análisis, ese dato es una unidad **censurada en el ciclo 412** para el mecanismo de desgaste (no sabes cuándo habría fallado por desgaste, solo que lo hizo más tarde), o se excluye del ensayo explicando por qué. Con los once fallos reales, la β sale claramente mayor que 1, como corresponde al desgaste. La lección es general: **antes de ajustar una distribución, clasifica cada fallo por su mecanismo**. Mezclar dos mecanismos en un ajuste da una β que no describe a ninguno, y una β < 1 que sale de un solo dato raro casi siempre es un fallo del ensayo, no del componente.
</details>

## Resumen

- La exponencial (tasa constante) no tiene memoria: un componente usado es tan bueno como uno nuevo. Solo describe fallos aleatorios; con desgaste, engaña.
- La Weibull tiene escala η (al llegar a η ha fallado el 63,2 %) y forma β: β < 1, mortalidad infantil; β = 1, exponencial; β > 1, desgaste. Media η·Γ(1 + 1/β), B10 = η·(−ln 0,9)^(1/β).
- La lognormal describe daños que se multiplican (fatiga, electromigración); en el centro se confunde con una Weibull, en las colas no.
- Con tasa constante, MTBF = tiempo acumulado / fallos, y su intervalo sale de la χ² (que equivale a una suma de Poisson): con 2 fallos, el intervalo del 90 % abarca un factor 18. La precisión depende del número de fallos.
- Con cero fallos en T horas, la tasa es menor que 3/T con un 95 % de confianza (regla del 3): demostrar 10⁶ h exige 3·10⁶ horas de ensayo.
- Los supervivientes de un ensayo (datos censurados) llevan información: tirarlos subestima la vida. Cada fallo, con su mecanismo, antes de ajustar.
- Los MTBF enormes salen de ensayos acelerados (con un 60 % de confianza y una Ea supuesta) o de bases de predicción (MIL-HDBK-217F, de 1995; SN 29500; IEC 61709:2017, que no da tasas base): útiles para comparar, malas para predecir.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un ventilador tiene, según su hoja, una vida L10 de 50 000 horas a 40 °C. Si su vida sigue una Weibull con β = 3, ¿cuánto vale η? ¿Qué fracción falla en 5 años encendido? ¿Y si fuera una exponencial con el mismo L10?</summary>

De B10 = η·(−ln 0,9)^(1/β), η = B10 / (−ln 0,9)^(1/β):

```python
b10, beta = 50_000, 3
eta_v = b10 / (-math.log(0.9)) ** (1 / beta)
print(round(eta_v))  # => 105863
print(round(100 * weibull_F(5 * 8766, beta, eta_v), 1))  # => 6.9
lam_v = -math.log(0.9) / b10            # exponencial con el mismo L10
print(round(100 * (1 - math.exp(-lam_v * 5 * 8766)), 1))  # => 8.8
```

Con β = 3, a los 5 años (43 830 h) ha fallado el 6,9 %; con una exponencial del mismo L10, el 8,8 %. Pero las dos curvas se separan mucho más después: con desgaste, a los 15 años habría fallado más de la mitad, y con la exponencial, solo un 24 %. El dato de la hoja (un solo punto, el 10 %) no basta para extrapolar: hace falta la forma.
</details>

<details class="ej" markdown="1">
<summary>2. Repite el cálculo del HTOL (77 chips, 1000 h a 125 °C, cero fallos) suponiendo una energía de activación de 0,5 eV en vez de 0,7 eV. ¿Cuánto cambia la tasa prevista a 55 °C?</summary>

```python
af_05 = aceleracion(0.5, 55, 125)
fit_05 = chi2_inv(0.60, 2) / 2 * 1e9 / (77 * 1000 * af_05)
print(round(af_05, 1), round(fit_05))  # => 22.4 531
print(round(fit_05 / fit_60, 1))  # => 3.5
```

La aceleración baja de 78 a 22 y la tasa prevista sube 3,5 veces, de 153 a 531 FIT, con los mismos datos. La energía de activación no se mide en ese ensayo (para medirla hacen falta ensayos a dos temperaturas, con fallos, capítulo 4): se supone. Por eso una tasa de un fabricante solo se puede comparar con otra si se conocen la Ea, la temperatura de referencia y la confianza con que se han calculado.
</details>

<details class="ej" markdown="1">
<summary>3. Un cliente te pide demostrar, antes de comprarte 5000 placas, que fallarán menos del 1 % en la prueba de entrada. ¿Cuántas placas tienes que probar sin ningún fallo para decirlo con un 95 % de confianza? ¿Y si se permite un fallo?</summary>

Con cero fallos, la regla del 3: n ≥ 3/0,01 = 300 placas (exactamente, n ≥ −ln(0,05)/0,01 ≈ 299,6, que con la binomial exacta, (1 − 0,01)ⁿ ≤ 0,05, da 299). Si se admite un fallo, hay que buscar el n más pequeño para el que ver uno o ningún fallo con p = 1 % sea improbable (menos del 5 %):

```python
def prob_como_mucho(fallos, n, p):
    return sum(math.comb(n, k) * p**k * (1 - p) ** (n - k) for k in range(fallos + 1))

n0 = next(n for n in range(1, 2000) if prob_como_mucho(0, n, 0.01) <= 0.05)
n1 = next(n for n in range(1, 2000) if prob_como_mucho(1, n, 0.01) <= 0.05)
print(n0, n1)  # => 299 473
```

299 placas sin fallos, o 473 con un fallo como mucho. Permitir un fallo encarece el ensayo un 58 %, pero evita que un solo fallo de mala suerte tumbe la demostración. Es el mismo razonamiento que la χ² con 2r + 2 grados de libertad, en versión discreta.
</details>
