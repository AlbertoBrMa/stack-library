# Sumas de variables y propagación de errores

Un divisor de dos resistencias de 10 kΩ al 1 % baja una referencia de 5,000 V a 2,500 V para un ADC. ¿Cuánto puede equivocarse la salida? El capítulo 6 de *Fiabilidad y reparación* dio tres respuestas con un divisor parecido (12 V a 3 V): el **peor caso**, la **suma en cuadratura** y el **Monte Carlo**, y avisó de que las tres dan cifras distintas y de que la cuadratura pide condiciones. El capítulo 27 de *Electrónica analógica* hizo lo mismo con la ganancia de un amplificador. Este capítulo explica **por qué** funcionan esas herramientas y **cuándo** fallan, con la probabilidad que ya tienes.

Todo descansa en una pregunta: si conoces la distribución de unas variables, ¿qué sabes de su suma? La esperanza de la suma es fácil siempre; la varianza, solo si no hay covarianzas; la distribución completa es una **convolución**. Después, la **propagación de errores**: una función de varias variables con poca dispersión se parece a una suma (su aproximación lineal, la del capítulo 8 de *Cálculo*), y eso es el **método delta**, que da la suma en cuadratura y sus límites. Al final, una trampa clásica de software: sumar los percentiles 99 de varios servicios.

## La esperanza de una suma, siempre

Por la linealidad del capítulo 7, para cualesquiera variables X₁, …, Xₙ:

E[X₁ + X₂ + … + Xₙ] = E[X₁] + E[X₂] + … + E[Xₙ]

sin ninguna condición más que que las esperanzas existan. Si una petición pasa por tres servicios cuyas latencias medias son 22, 32 y 14 ms, la latencia media total es 68 ms, tanto si los servicios se frenan unos a otros como si no.

## La varianza de una suma

Con la varianza ya no basta. Desarrollando el cuadrado:

Var(X + Y) = E[(X − μ_X + Y − μ_Y)²] = Var(X) + Var(Y) + 2·Cov(X, Y)

y en general, para n variables,

Var(Σ Xᵢ) = Σ Var(Xᵢ) + 2·Σᵢ<ⱼ Cov(Xᵢ, Xⱼ)

Si las variables son **incorreladas** (en particular, si son independientes: capítulo 8), todas las covarianzas se anulan y **las varianzas se suman**. Es el resultado que hace funcionar casi todo lo que viene: las desviaciones típicas no se suman, se suman sus cuadrados.

```python
import math
import random
from collections import Counter
from fractions import Fraction
from statistics import NormalDist

dado = {k: Fraction(1, 6) for k in range(1, 7)}
media_dado = sum(k * p for k, p in dado.items())
var_dado = sum((k - media_dado) ** 2 * p for k, p in dado.items())

dos_dados = Counter()
for a, pa in dado.items():
    for b, pb in dado.items():
        dos_dados[a + b] += pa * pb
media_dos = sum(s * p for s, p in dos_dados.items())
var_dos = sum((s - media_dos) ** 2 * p for s, p in dos_dados.items())
print(var_dado, var_dos, var_dos == 2 * var_dado)  # => 35/12 35/6 True
```

### La media de n medidas: la raíz de n

La consecuencia más usada: si X₁, …, Xₙ son independientes y tienen todas la misma media μ y la misma desviación típica σ (n medidas repetidas de un sensor, n simulaciones), su media x̄ = (X₁ + … + Xₙ)/n tiene

E[x̄] = μ        Var(x̄) = n·σ²/n² = σ²/n        σ_x̄ = σ/√n

La media de n medidas se equivoca √n veces menos que una sola. Es la cifra que el capítulo 7 usó para decir que la media de 10 000 simulaciones del coleccionista tenía un error de σ/100, y la que hace que el Monte Carlo converja como 1/√N (capítulo 11). Un caso particular que aparecerá en todo el libro: la fracción de veces que ocurre un suceso de probabilidad p en n intentos independientes es la media de n indicadoras, cada una con varianza E[I²] − p² = p − p² = p·(1 − p). Así que una frecuencia estimada con n casos tiene un **error típico**

σ_p̂ = √(p·(1 − p)/n)

que es la fórmula del capítulo 6 de *Fiabilidad y reparación* para saber cuántas placas simuladas hacen falta, y la del capítulo 7 para juzgar la cola de los reintentos.

### La dependencia, en los dos sentidos

La covarianza puede sumar o restar, y eso tiene consecuencias de diseño. Dos resistencias de 10 kΩ del mismo rollo, o de la misma red integrada, tienden a desviarse juntas: sus errores están positivamente correlados. Con desviación típica relativa σ y correlación ρ:

- En **serie**, R₁ + R₂ tiene varianza σ²·R²·(2 + 2ρ): la correlación **empeora** la suma. Con ρ = 1, la desviación típica de la serie es la suma de las dos, como en el peor caso.
- En el **divisor**, la salida depende del cociente R₂/(R₁ + R₂). Una desviación común se cancela (si las dos suben un 1 %, el cociente no cambia), y la correlación **mejora** el resultado. Por eso las redes de resistencias integradas especifican la tolerancia del **cociente**, más fina que la de cada resistencia: el fabricante sabe que se mueven juntas.

```python
def varianza_muestral(xs):
    m = sum(xs) / len(xs)
    return sum((x - m) ** 2 for x in xs) / len(xs)


def resistencias_correladas(rho, sigma, azar):
    """Errores relativos de dos resistencias con correlación rho (la construcción del capítulo 8)."""
    z1, z2 = azar.gauss(0, 1), azar.gauss(0, 1)
    return sigma * z1, sigma * (rho * z1 + math.sqrt(1 - rho * rho) * z2)


azar = random.Random(2026)
sigma = 0.01 / 3
for rho in (0.0, 0.9):
    pares = [resistencias_correladas(rho, sigma, azar) for _ in range(50_000)]
    serie = [2 + e1 + e2 for e1, e2 in pares]                      # en unidades de 10 kΩ
    cociente = [(1 + e2) / (2 + e1 + e2) for e1, e2 in pares]
    print(rho, round(math.sqrt(varianza_muestral(serie)) / 2 * 100, 3),
          round(math.sqrt(varianza_muestral(cociente)) / 0.5 * 100, 3))
```

```text
0.0 0.235 0.235
0.9 0.325 0.074
```

Con resistencias independientes (σ = 1 %/3 cada una), la serie y el divisor tienen la misma dispersión relativa, 0,235 % (0,333 %/√2, más el error de muestreo). Con ρ = 0,9, la serie empeora hasta 0,325 % (la fórmula da 0,333 %·√((2 + 1,8)/4) = 0,325 %) y el divisor mejora hasta 0,074 % (la fórmula, que sale en la sección del método delta, da 0,333 %·√((1 − 0,9)/2) = 0,075 %). La misma correlación, efectos opuestos: no hay que preguntarse si la dependencia «es mala», sino en qué signo entra.

## La distribución de la suma: la convolución

La esperanza y la varianza de una suma son dos números; a veces hace falta la distribución entera (¿qué fracción de divisores sale de ±0,5 %?). Si X e Y son independientes y toman valores enteros, la suma vale s cuando X vale k e Y vale s − k, para algún k:

P(X + Y = s) = Σₖ P(X = k)·P(Y = s − k)

Esta operación entre dos funciones de masa es la **convolución**, la misma suma que calcula la salida de un sistema discreto a partir de su respuesta al impulso (capítulo 3 de *Señales y control*). Con densidades, la suma se convierte en integral:

f_(X+Y)(s) = ∫ f_X(x)·f_Y(s − x) dx

```python
def convolucion(p, q):
    r = Counter()
    for a, pa in p.items():
        for b, pb in q.items():
            r[a + b] += pa * pb
    return dict(sorted(r.items()))


print([str(p) for p in convolucion(dado, dado).values()])  # => ['1/36', '1/18', '1/12', '1/9', '5/36', '1/6', '5/36', '1/9', '1/12', '1/18', '1/36']
```

La suma de dos dados es triangular: un dado es plano, dos dados son un tejado. Con dos uniformes continuas en [0, 1] pasa lo mismo: la integral de la convolución cuenta la longitud del tramo de x en el que f_X(x) y f_Y(s − x) valen 1 a la vez, que crece de 0 a 1 entre s = 0 y s = 1 y vuelve a 0 en s = 2. La densidad de la suma es el **triángulo** f(s) = s para s ≤ 1 y 2 − s para s ≥ 1. Con tres uniformes salen tres trozos de parábola, y con más, trozos de polinomios de grado cada vez mayor (las densidades de Irwin-Hall) que se parecen cada vez más a una campana. La figura lo muestra; el capítulo 10 dirá por qué la campana es inevitable.

![Dos gráficas, una encima de otra. Arriba, la función de masa de la suma de dos dados: once barras azules de 2 a 12, que suben de 1/36 en el 2 a 6/36 en el 7 y bajan simétricas hasta 1/36 en el 12, formando un triángulo. Abajo, densidades entre 0 y 3: la de una uniforme en [0, 1], en gris, un rectángulo de altura 1 entre 0 y 1; la de la suma de dos, en azul, un triángulo con el vértice de altura 1 en s = 1 y base de 0 a 2; la de la suma de tres, en amarillo, una campana de tres trozos de parábola entre 0 y 3 con el máximo de 0,75 en s = 1,5. Una curva discontinua negra, la normal con la misma media 1,5 y varianza 1/4 que la suma de tres, casi se confunde con la amarilla.](figures/09-prob-convolution.svg "Sumar es convolucionar: un dado plano da un triángulo, y tres uniformes ya se parecen a una normal")

Tres sumas tienen forma cerrada y conviene conocerlas:

- **Normales independientes**: la suma de X ~ N(μ₁, σ₁²) e Y ~ N(μ₂, σ₂²) es N(μ₁ + μ₂, σ₁² + σ₂²). La normal es estable bajo sumas: por eso dos errores normales dan un error normal y la cuadratura es exacta para ellos.
- **Poisson independientes**: la suma de dos Poisson de tasas λ₁ y λ₂ es Poisson de tasa λ₁ + λ₂ (sale de la convolución con el binomio de Newton). Los defectos de dos zonas de una placa suman sus tasas.
- **Binomiales con la misma p**: Bin(n₁, p) + Bin(n₂, p) = Bin(n₁ + n₂, p): dos lotes juntos son un lote más grande.

Para lo demás, la convolución se calcula en una rejilla, o se simula.

## Propagación de errores: el método delta

Casi nunca interesa una suma de variables sino una **función** de ellas: la salida del divisor depende de R₁ y R₂ a través de un cociente; la frecuencia de corte de un filtro RC, de 1/(R·C). La idea que lo convierte en una suma es la del capítulo 8 de *Cálculo*: cerca de un punto, una función derivable se parece a su aproximación lineal. Si cada Xᵢ se mueve poco alrededor de su media μᵢ,

g(X₁, …, Xₙ) ≈ g(**μ**) + Σᵢ (∂g/∂xᵢ)·(Xᵢ − μᵢ)

y el lado derecho es una constante más una **suma** de variables multiplicadas por las derivadas parciales en **μ** (el gradiente del capítulo 22 de *Cálculo*). De ahí salen la media y la varianza aproximadas:

E[g] ≈ g(**μ**)        Var(g) ≈ Σᵢ (∂g/∂xᵢ)²·σᵢ² + 2·Σᵢ<ⱼ (∂g/∂xᵢ)(∂g/∂xⱼ)·Cov(Xᵢ, Xⱼ)

o, con matrices, Var(g) ≈ ∇gᵀ·Σ·∇g. Es el **método delta**, y es exactamente la suma en cuadratura: con variables independientes, la desviación típica de la salida es la raíz de la suma de los cuadrados de (sensibilidad × desviación típica). Las **sensibilidades** relativas del capítulo 6 de *Fiabilidad y reparación*, S = (∂g/∂x)·(x/g), son las mismas derivadas con las variables en tanto por uno.

Para el divisor, g(R₁, R₂) = V·R₂/(R₁ + R₂). En R₁ = R₂ = R:

∂g/∂R₁ = −V·R₂/(R₁ + R₂)² = −V/(4R)        ∂g/∂R₂ = V·R₁/(R₁ + R₂)² = V/(4R)

Las sensibilidades relativas son −1/2 y +1/2: si R₂ sube un 1 %, la salida sube un 0,5 %. Con errores relativos independientes de desviación típica σ_r, la salida tiene σ/g ≈ √(1/4 + 1/4)·σ_r = σ_r/√2, y con correlación ρ, σ_r·√((1 − ρ)/2), que con ρ = 0,9 da los 0,075 % que la simulación de antes reprodujo.

```python
V, R = 5.0, 10e3


def divisor(r1, r2, v=V):
    return v * r2 / (r1 + r2)


def gradiente(g, x, h=1e-6):
    """Derivadas parciales por diferencias centradas, con un paso relativo h."""
    grad = []
    for i, xi in enumerate(x):
        arriba, abajo = list(x), list(x)
        arriba[i], abajo[i] = xi * (1 + h), xi * (1 - h)
        grad.append((g(*arriba) - g(*abajo)) / (2 * h * xi))
    return grad


def sigma_delta(g, x, sigmas):
    """Desviación típica por el método delta con variables independientes."""
    return math.sqrt(sum((d * s) ** 2 for d, s in zip(gradiente(g, x), sigmas)))


uniforme = 0.01 / math.sqrt(3)            # tolerancia del 1 % uniforme
normal = 0.01 / 3                         # tolerancia del 1 % normal, con los límites en ±3σ
for nombre, s in (("uniforme", uniforme), ("normal", normal)):
    print(nombre, round(1000 * sigma_delta(divisor, [R, R], [s * R, s * R]), 2))
```

```text
uniforme 10.21
normal 5.89
```

Con tolerancias uniformes, σ ≈ 10,2 mV; con normales, 5,9 mV. Las dos son hipótesis sobre unas resistencias de las que el fabricante solo garantiza los límites (capítulo 7).

## El divisor de referencia: peor caso, cuadratura y simulación

Ahora las tres respuestas, con la teoría detrás de cada una:

- El **peor caso** pone cada resistencia en el extremo que más empuja: R₁ al −1 % y R₂ al +1 %. En la aproximación lineal es Σ |∂g/∂xᵢ|·tᵢ, la suma de las tolerancias pesadas, y con funciones monótonas en cada variable es exacto en las esquinas. Garantiza el resultado para cualquier combinación de piezas dentro de tolerancia, sin suponer nada sobre cómo se reparten.
- La **cuadratura** (el método delta) da la desviación típica, no un límite. Para convertirla en un margen («±3σ») hace falta además saber la **forma** de la distribución de la salida.
- El **Monte Carlo** sortea piezas según la distribución supuesta y calcula la salida exacta de cada divisor: no linealiza ni supone la forma, pero es tan bueno como la hipótesis de partida y tiene su propio error de muestreo (√(p(1 − p)/N) para una fracción).

```python
def montecarlo_divisor(sorteo, n, semilla=2026):
    azar = random.Random(semilla)
    return [divisor(R * (1 + sorteo(azar)), R * (1 + sorteo(azar))) - 2.5 for _ in range(n)]


peor = divisor(0.99 * R, 1.01 * R) - 2.5
uni = montecarlo_divisor(lambda a: a.uniform(-0.01, 0.01), 100_000)
nor = montecarlo_divisor(lambda a: a.gauss(0, 0.01 / 3), 100_000)
print(round(1000 * peor, 3))  # => 25.0
for nombre, errores in (("uniforme", uni), ("normal", nor)):
    s = math.sqrt(varianza_muestral(errores))
    fuera = sum(abs(e) > 0.0125 for e in errores) / len(errores)
    print(nombre, round(1000 * s, 2), round(1000 * max(abs(e) for e in errores), 1), round(fuera, 4))
```

```text
uniforme 10.22 24.9 0.2506
normal 5.88 25.8 0.0331
```

Lo que dicen estas cifras, con la teoría delante:

1. **La cuadratura acierta la σ**: 10,21 frente a 10,22 mV y 5,89 frente a 5,88. Con tolerancias del 1 %, el divisor es casi lineal y el método delta es casi exacto.
2. **El «3σ» de la cuadratura uniforme se sale del peor caso**: 3·10,2 = 30,6 mV frente a los 25 mV que ninguna combinación de piezas puede superar. No es un error de cuentas, es la hipótesis de forma: en la aproximación lineal, el error de salida es (r₂ − r₁)·V/4, la **suma de dos uniformes**, que es triangular (la convolución de la sección anterior). Un triángulo no tiene colas, y llamar «99,7 %» a ±3σ supone una normal. Con dos uniformes, incluso la fracción fuera de un margen se calcula a mano: el error relativo es triangular en [−1 %, 1 %], y P(|error| > a) = (1 − a/1 %)², que para a = 0,5 % da 0,25. La simulación, 0,2506.
3. **Con resistencias normales, la salida pasa del peor caso** (25,8 mV): la normal no tiene límites, y con σ = 1 %/3 un 0,27 % de las resistencias está fuera de su tolerancia. Es otra forma de ver que «normal con los límites en ±3σ» es un modelo, no la promesa del fabricante, que garantiza los límites y nada más.
4. **La media es exactamente 2,5 V** en los dos casos, aunque el divisor no sea lineal: como R₁ y R₂ tienen la misma distribución, R₁/(R₁ + R₂) y R₂/(R₁ + R₂) también, y suman 1, así que cada una tiene media 1/2. Las décimas de milivoltio de diferencia en una simulación son ruido de muestreo (10,2 mV/√100 000 ≈ 0,03 mV).

La figura compara los dos histogramas con sus densidades: el triángulo de la convolución para las uniformes y la normal del método delta para las normales.

![Dos histogramas, uno encima del otro, del error de salida del divisor en milivoltios, de −32 a 32 mV, con 100 000 divisores simulados cada uno. Arriba, con tolerancias uniformes del 1 %: barras azules que forman un triángulo con el vértice en 0 y la base entre −25 y 25 mV, y encima, en negro, el triángulo teórico de la convolución, que coincide con las barras. Abajo, con tolerancias normales: barras amarillas en forma de campana mucho más estrecha, con la normal teórica de σ = 5,9 mV en negro encima. En las dos gráficas, dos líneas verticales continuas marcan el peor caso, ±25 mV, y dos discontinuas grises, ±3σ de la cuadratura: ±30,6 mV arriba, fuera del peor caso, y ±17,7 mV abajo.](figures/09-prob-divider-histograms.svg "El mismo divisor con dos hipótesis de tolerancia: triangular sin colas, o normal estrecha con colas que pasan del peor caso")

Cuál de las tres respuestas usar depende de la pregunta. Si la salida alimenta una protección que no puede fallar, el peor caso, sin discusión. Si es un presupuesto de error estadístico con muchas partidas parecidas, la cuadratura, que el capítulo 10 justificará con el teorema central del límite (con muchas partidas, la suma sí es casi normal, aunque cada una sea uniforme). Si la función es no lineal, las piezas no son normales o te importa una cola concreta, el Monte Carlo. Y si la cola que te importa es muy fina (una placa de cada cien mil), el Monte Carlo directo ya no basta, y el capítulo 11 enseña a dirigir el sorteo hacia ella.

## Cuándo falla la linealización

El método delta se apoya en que la función es casi recta en la zona donde se mueven las variables. Cuando la curvatura importa, falla de dos maneras: **desplaza la media** y **se equivoca en la varianza**. El término siguiente del desarrollo de Taylor (capítulo 18 de *Cálculo*) da la primera corrección de la media, para una variable:

E[g(X)] ≈ g(μ) + ½·g″(μ)·σ²

Es Jensen (capítulo 7) con números: si la función es convexa, la media de la salida queda por encima del valor nominal.

**Un caso moderado: la frecuencia de un filtro RC.** La frecuencia de corte, f = 1/(2πRC), con un condensador al ±20 % (tolerancia típica de un cerámico de clase 2) uniforme y R exacta: en tanto por uno, f/f₀ = 1/(1 + u) con u uniforme en [−0,2; 0,2]. La función 1/(1 + u) es convexa. La esperanza exacta sale de una integral, E[1/(1 + u)] = (1/0,4)·∫ du/(1 + u) = 2,5·ln(1,2/0,8):

```python
exacta = 2.5 * math.log(1.2 / 0.8)
sigma_u = 0.2 / math.sqrt(3)
segundo_orden = 1 + sigma_u**2                    # g″(0) = 2 para g(u) = 1/(1 + u)
azar = random.Random(2026)
simulada = sum(1 / (1 + azar.uniform(-0.2, 0.2)) for _ in range(100_000)) / 100_000
print(round(exacta, 4), round(segundo_orden, 4), round(simulada, 4))  # => 1.0137 1.0133 1.014
var_exacta = 2.5 * (1 / 0.8 - 1 / 1.2) - exacta**2
print(round(math.sqrt(var_exacta), 4), round(sigma_u, 4))  # => 0.119 0.1155
```

La frecuencia media sale un 1,37 % por **encima** de la nominal, aunque el condensador medio sea el nominal; el método delta de primer orden dice 0 %, el de segundo orden 1,33 %. La desviación típica real es 0,119 frente a los 0,1155 de la linealización: un 3 % de error, aceptable. Con tolerancias del 20 %, el método delta todavía sirve si sabes que existe el sesgo.

**Un caso que rompe: la potencia del ruido.** La tensión en bornes de una resistencia es ruido de media cero y σ = 1 mV, y quieres la potencia media P = V²/R en 1 kΩ. En V = 0, la derivada de V² es cero, y el método delta dice que la potencia vale 0 ± 0. La verdad es E[V²]/R = σ²/R = 1 nW, toda ella en la curvatura, y la simulación da 0,99 nW (la diferencia es error de muestreo):

```python
azar = random.Random(2026)
tensiones = [azar.gauss(0, 1e-3) for _ in range(100_000)]
potencia = sum(v * v / 1e3 for v in tensiones) / len(tensiones)
print(round(potencia * 1e9, 2))  # => 0.99
```

La regla para reconocerlo: el método delta falla cuando la variable se mueve en una zona donde la función cambia de pendiente de forma apreciable (un mínimo, un máximo, una asíntota como 1/x cerca de 0, un umbral). En esos casos, simula. Y un aviso derivado: si alguien te da una cifra de incertidumbre calculada «propagando errores» para una función con un mínimo cerca del valor nominal (un puente equilibrado, el error de un ángulo cerca de cero), desconfía.

## Con el ordenador: los percentiles no se suman

Una petición a una API pasa en serie por tres servicios. Sus latencias son independientes y **lognormales** (capítulo 5), la forma habitual de una latencia: positiva y con cola a la derecha. Cada servicio tiene su mediana y su dispersión logarítmica: 20 ms y 0,5; 30 ms y 0,4; 10 ms y 0,8. El equipo de cada servicio publica su percentil 99 (p99), y alguien calcula el p99 de la API sumando los tres. ¿Es correcto?

La esperanza de una lognormal de mediana m y dispersión s es m·e^(s²/2), y su p99, m·e^(2,326·s), con 2,326 el cuantil 0,99 de la normal estándar. La media total sí es la suma de las medias; el p99, no:

```python
SERVICIOS = [(20.0, 0.5), (30.0, 0.4), (10.0, 0.8)]       # mediana (ms) y dispersión logarítmica
z99 = NormalDist().inv_cdf(0.99)
media_total = sum(m * math.exp(s * s / 2) for m, s in SERVICIOS)
var_total = sum((m * math.exp(s * s / 2)) ** 2 * (math.exp(s * s) - 1) for m, s in SERVICIOS)
suma_p99 = sum(m * math.exp(z99 * s) for m, s in SERVICIOS)
print(round(media_total, 1), round(math.sqrt(var_total), 1), round(suma_p99, 1))  # => 68.9 22.3 204.4

azar = random.Random(2026)
totales = sorted(sum(azar.lognormvariate(math.log(m), s) for m, s in SERVICIOS) for _ in range(100_000))
p99_real = totales[int(0.99 * len(totales))]
p99_normal = media_total + z99 * math.sqrt(var_total)
print(round(p99_real), round(p99_normal))  # => 138 121
```

![Histograma de la latencia total de 100 000 peticiones simuladas, de 0 a 220 ms, con barras azules de 2 ms de ancho: una campana asimétrica con el máximo hacia los 60 ms y una cola larga a la derecha que se adelgaza pasados los 130 ms. Tres líneas verticales: una discontinua gris en 121 ms, el p99 que da la aproximación normal con la media y la varianza totales; una negra continua en 138 ms, el p99 real de la simulación; y una amarilla en 204 ms, la suma de los p99 de los tres servicios, muy a la derecha, donde ya casi no quedan barras.](figures/09-prob-latency-p99.svg "El p99 de una cadena de servicios: la suma de los p99 exagera, la normal se queda corta")

Tres cifras para la misma pregunta:

- **La suma de los p99, 204 ms, exagera un 48 %.** Sumar percentiles es suponer que los tres servicios tienen su día malo **a la vez**, en la misma petición. Con latencias independientes, que los tres estén a la vez en su peor 1 % pasa una vez de cada millón. Es el peor caso disfrazado de estadística.
- **La aproximación normal, 121 ms, se queda corta.** Media y varianza se suman bien (68,9 ms y 22,3 ms de σ), pero la suma de tres lognormales sigue siendo asimétrica: tres sumandos no bastan para que la cola derecha se parezca a la de una normal. El capítulo 10 cuantifica cuántos hacen falta.
- **El p99 real, 138 ms,** solo sale de la distribución de la suma: simulada aquí, o calculada con una convolución numérica.

Si te piden un objetivo de latencia (un SLO) para la API, no lo construyas sumando los de las dependencias: mide el p99 de extremo a extremo, o simula la cadena con las distribuciones medidas de cada servicio. Y lo contrario también vale: si tu servicio llama en **paralelo** a diez dependencias y espera a la última, la latencia es el **máximo** de diez, no la suma, y un p99 del 1 % en cada una se convierte en un 9,6 % de peticiones lentas (1 − 0,99¹⁰): es la cola larga a escala de la que hablan las arquitecturas de servicios.

## Resumen

- E[Σ Xᵢ] = Σ E[Xᵢ] siempre. Var(Σ Xᵢ) = Σ Var(Xᵢ) + 2·Σ Cov(Xᵢ, Xⱼ): con variables incorreladas, **se suman las varianzas**, no las desviaciones típicas.
- La media de n medidas independientes con la misma σ tiene desviación típica σ/√n; una frecuencia estimada con n casos, √(p(1 − p)/n).
- La correlación empeora una suma (resistencias en serie) y mejora una diferencia o un cociente (el divisor, las redes de resistencias con tolerancia de cociente).
- La distribución de una suma de independientes es la **convolución** de las suyas: dos dados o dos uniformes dan un triángulo, y más sumandos se acercan a una campana. Normales, Poisson y binomiales con la misma p son estables bajo sumas.
- **Método delta**: g(**X**) ≈ g(**μ**) + Σ (∂g/∂xᵢ)(Xᵢ − μᵢ), así que Var(g) ≈ ∇gᵀΣ∇g. Con variables independientes es la suma en cuadratura de sensibilidad × σ.
- El **peor caso** garantiza límites sin hipótesis de forma; la **cuadratura** da la σ, y convertirla en «±3σ» supone normalidad (con dos uniformes, la salida es triangular y su 3σ pasa del peor caso); el **Monte Carlo** no linealiza, pero depende de las hipótesis y tiene error de muestreo.
- La linealización falla con curvatura: la media se desplaza ½·g″·σ² (la frecuencia de un RC con C al ±20 % sale un 1,37 % alta) y, en un extremo de la función, la varianza que predice puede ser cero (la potencia del ruido).
- Los percentiles no se suman: la suma de los p99 de una cadena exagera, y la normal con la media y la varianza totales subestima la cola si los sumandos son asimétricos y pocos.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. La varianza de una diferencia. Un sistema mide el tiempo entre dos flancos con dos marcas de tiempo, cada una con un error independiente de σ = 10 ns. ¿Cuál es la desviación típica del intervalo medido? ¿Y si los errores de las dos marcas tienen correlación 0,8, porque comparten el mismo reloj con fluctuación lenta?</summary>

El intervalo es T₂ − T₁, y Var(T₂ − T₁) = Var(T₂) + Var(T₁) − 2·Cov(T₁, T₂): la diferencia también **suma** las varianzas de las partes independientes (el signo menos entra al cuadrado), y la covarianza entra con signo menos.

- Independientes: σ = √(10² + 10²) = 14,1 ns. Una diferencia no cancela los errores independientes: los combina.
- Con ρ = 0,8: σ = √(100 + 100 − 2·0,8·100) = √40 = 6,3 ns. La parte común del error (la fluctuación lenta del reloj, que afecta igual a las dos marcas si están cerca en el tiempo) se cancela.

```python
for rho in (0.0, 0.8):
    print(rho, round(math.sqrt(100 + 100 - 2 * rho * 100), 1))
```

```text
0.0 14.1
0.8 6.3
```

Es la razón por la que medir intervalos cortos con un mismo reloj es más preciso de lo que harían pensar sus errores absolutos: la correlación entre marcas cercanas es alta. Para intervalos largos, la fluctuación del reloj ya no es común a las dos marcas, ρ baja y el error del intervalo sube hacia los 14,1 ns: es lo que mide la varianza de Allan de un oscilador.
</details>

<details class="ej" markdown="1">
<summary>2. Muchas resistencias en serie. Una cadena de 10 resistencias de 1 kΩ al 5 % uniforme forma una resistencia de 10 kΩ. Calcula su desviación típica, compara el peor caso con 3σ y simula qué fracción de cadenas sale fuera de ±2 %. ¿Se parece la distribución a una normal?</summary>

Cada resistencia tiene σ = 50 Ω/√3 = 28,9 Ω y la serie, por suma de varianzas, σ = √10·28,9 = 91,3 Ω, un 0,91 %. El peor caso es la suma de los límites: ±500 Ω, un 5 %. 3σ = 2,74 %: ahora **mucho menos** que el peor caso, al revés que con el divisor de dos resistencias.

```python
azar = random.Random(2027)
cadenas = [sum(1000 * (1 + azar.uniform(-0.05, 0.05)) for _ in range(10)) for _ in range(100_000)]
sigma_cadena = math.sqrt(varianza_muestral(cadenas))
fuera_2 = sum(abs(c / 10_000 - 1) > 0.02 for c in cadenas) / len(cadenas)
prevista = 2 * (1 - NormalDist(0, sigma_cadena).cdf(200))
print(round(sigma_cadena, 1), round(fuera_2, 4), round(prevista, 4))  # => 91.5 0.027 0.0288
```

La simulación da σ = 91,5 Ω y un 2,70 % de cadenas fuera de ±2 %; una normal con esa σ predice 2,88 %, y la diferencia es del orden del error de muestreo de la fracción, √(0,028·0,972/100 000) ≈ 0,05 %, más un poco de forma: la suma de uniformes tiene colas algo más finas que la normal. Con diez sumandos uniformes la suma ya es casi normal (la convolución de diez rectángulos es un polinomio de grado 9 que se confunde con la campana): es el teorema central del límite del capítulo 10 en acción. El peor caso de ±5 % es posible (diez resistencias en el mismo extremo), pero que las diez caigan siquiera en el 10 % más alto de su ventana tiene probabilidad 0,1¹⁰ = 10⁻¹⁰, y en la práctica no se ve nunca. Con muchas piezas independientes, el peor caso es tan pesimista que dimensionar con él encarece el diseño sin motivo; con pocas, como el divisor, la cuadratura no es fiable en las colas. Saber cuántas partidas hay y si alguna domina decide cuál usar.
</details>

<details class="ej" markdown="1">
<summary>3. La incertidumbre de una potencia medida. Un medidor calcula la potencia de una carga como P = V·I con V = 12,00 V (σ = 0,05 V) e I = 2,000 A (σ = 0,02 A), errores independientes. Propaga la incertidumbre con el método delta y compruébalo simulando. Después, ¿qué cambia si el medidor obtiene I midiendo la tensión en una resistencia de derivación con el mismo ADC y la misma referencia que V, de modo que un error de la referencia afecta a las dos medidas en el mismo sentido?</summary>

Con g(V, I) = V·I, ∂g/∂V = I = 2 y ∂g/∂I = V = 12. Por el método delta, σ_P = √((2·0,05)² + (12·0,02)²) = √(0,01 + 0,0576) = 0,26 W, sobre 24 W: un 1,08 %. En relativo es la suma en cuadratura de los errores relativos, √(0,417² + 1²) %: para productos y cocientes, se suman en cuadratura los errores **relativos**.

```python
sigma_p = math.sqrt((2 * 0.05) ** 2 + (12 * 0.02) ** 2)
azar = random.Random(2028)
potencias = [azar.gauss(12, 0.05) * azar.gauss(2, 0.02) for _ in range(100_000)]
print(round(sigma_p, 3), round(math.sqrt(varianza_muestral(potencias)), 3))  # => 0.26 0.259
```

La simulación coincide: con errores del 1 %, el producto es casi lineal. Si V e I salen del mismo ADC con la misma referencia, un error relativo ε de la referencia multiplica las dos lecturas por (1 + ε): la potencia queda multiplicada por (1 + ε)², y ese error entra **dos veces, correlado**, con sensibilidad relativa 2 en lugar de 1. Por ejemplo, con una referencia al 0,5 % (σ_ε = 0,5 %) y el resto de errores independientes despreciables, la potencia tendría σ ≈ 2·0,5 % = 1 %, no √2·0,5 % = 0,71 % como daría tratarlos como independientes. La covarianza aparece en el método delta como el término 2·(∂g/∂V)(∂g/∂I)·Cov(V, I), positivo aquí. Es un error frecuente en presupuestos de incertidumbre: listar las partidas como si fueran independientes cuando comparten una referencia, un reloj o una temperatura. La regla práctica: antes de sumar en cuadratura, agrupa lo que tenga una causa común y súmalo linealmente dentro del grupo.
</details>
