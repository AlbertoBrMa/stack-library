# Estimación y máxima verosimilitud

Hasta aquí el libro ha ido en una dirección: conocías la distribución (una normal de media 2,5 V y σ = 10 mV, una Poisson de tasa 3) y calculabas qué datos cabía esperar. La estadística va en la contraria. Tienes cinco lecturas de un voltímetro, veinte tiempos entre peticiones de un servidor o doscientos códigos de un ADC, y quieres saber de qué distribución salieron: cuánto vale el ruido, cuál es la tasa, dónde está la tensión de verdad. Lo que calculas con los datos para contestar es un **estimador**, y la pregunta interesante no es qué número da, sino cuánto puede equivocarse.

En este capítulo vas a ver que un estimador es una variable aleatoria, qué son **sesgo**, **varianza** y **error cuadrático medio**, por qué la varianza muestral divide por n − 1, cómo se construyen estimadores con la **máxima verosimilitud** y con el **método de los momentos**, y cuánto se les puede pedir: la **información de Fisher** y la **cota de Cramér-Rao**. Al final estimarás el ruido de un ADC que cuantifica, donde la fórmula de siempre se equivoca y la verosimilitud no.

## Un estimador es una variable aleatoria

Una referencia de tensión da 2,5 V con un ruido gaussiano de σ = 10 mV, y la mides cinco veces. La media de las cinco lecturas, x̄, es la estimación natural de la tensión. Pero si repites las cinco medidas, sale otra x̄: el estimador depende de los datos, y los datos son aleatorios. Para ver cómo se reparte, simula el experimento muchas veces, como en el capítulo 10:

```python
import math
import random
from statistics import NormalDist, fmean

MU, SIGMA = 2.5, 0.010            # V: la referencia y su ruido
n, N = 5, 20000                    # lecturas por experimento y experimentos simulados
azar = random.Random(2026)

experimentos = [[azar.gauss(MU, SIGMA) for _ in range(n)] for _ in range(N)]
medias = [fmean(xs) for xs in experimentos]
centro = fmean(medias)
dispersion = math.sqrt(fmean([(m - centro) ** 2 for m in medias]))
print(abs(centro - MU) < 1e-4, round(dispersion * 1e3, 2), round(SIGMA / math.sqrt(n) * 1e3, 2))  # => True 4.47 4.47
```

Las 20.000 medias se reparten alrededor de 2,5 V con una desviación típica de 4,47 mV, que es σ/√n: la varianza de la media de n variables independientes es σ²/n (capítulo 9). Esa distribución de las estimaciones, la que verías si repitieras el experimento, se llama **distribución muestral** del estimador. Es la clave de todo el capítulo: no puedes saber si tu x̄ concreta acertó, pero sí cómo se comportan las x̄ en general.

Formalmente, un **estimador** θ̂ de un parámetro θ es cualquier función de la muestra, θ̂ = g(X₁, …, Xₙ). Ninguna definición dice que tenga que ser buena: «la primera lectura» o «2,5 siempre» también son estimadores. Por eso hacen falta criterios para compararlos.

## Sesgo, varianza y error cuadrático medio

Tres números describen lo bien que un estimador apunta al parámetro, y los tres son propiedades de su distribución muestral, no de una estimación concreta:

- El **sesgo** es b(θ̂) = E[θ̂] − θ: cuánto se desvía de media. Si es cero, el estimador es **insesgado**.
- La **varianza** Var(θ̂) dice cuánto se dispersan las estimaciones alrededor de su propia media.
- El **error cuadrático medio**, ECM(θ̂) = E[(θ̂ − θ)²], es el que importa al final: cuánto te equivocas, de media, al cuadrado.

Los tres se relacionan con una identidad que conviene demostrar, porque explica muchas decisiones. Suma y resta E[θ̂] dentro del cuadrado:

ECM = E[(θ̂ − E[θ̂] + E[θ̂] − θ)²] = E[(θ̂ − E[θ̂])²] + 2·(E[θ̂] − θ)·E[θ̂ − E[θ̂]] + (E[θ̂] − θ)²

El término del medio se anula, porque E[θ̂ − E[θ̂]] = 0, y queda

**ECM = Var(θ̂) + sesgo²**

Es la versión estadística de la puntería y la precisión de un tirador: puedes fallar por apuntar mal (sesgo) o por temblar (varianza). Un estimador insesgado no es necesariamente el mejor: si tiene mucha varianza, otro con un pequeño sesgo y mucha menos varianza puede equivocarse menos. Lo vas a ver en la sección siguiente con números.

## Por qué n − 1

Con las mismas lecturas quieres estimar el ruido σ², que es la varianza de la distribución. La idea natural es la varianza de los datos: la media de los cuadrados de las desviaciones respecto a la media. ¿Dividiendo por n o por n − 1? Prueba los dos, y uno más, sobre los 20.000 experimentos:

```python
def suma_cuadrados(xs):
    m = fmean(xs)
    return sum((x - m) ** 2 for x in xs)


ss = [suma_cuadrados(xs) for xs in experimentos]
for divisor in (n - 1, n, n + 1):
    estimas = [s / divisor for s in ss]
    media_rel = fmean(estimas) / SIGMA**2
    ecm_rel = fmean([(e - SIGMA**2) ** 2 for e in estimas]) / SIGMA**4
    print(divisor, round(media_rel, 2), round(ecm_rel, 2))
```

```text
4 0.99 0.48
5 0.79 0.35
6 0.66 0.33
```

Dividiendo por n − 1 = 4, la media de las estimaciones es σ² (el 0,99 de la primera fila: insesgado, salvo el error de la simulación). Dividiendo por n = 5, es 0,79·σ² (la teoría da (n − 1)/n = 0,8): el estimador subestima el ruido sistemáticamente un 20 %. La razón es que las desviaciones se miden respecto a x̄, no respecto a la μ verdadera, y x̄ está siempre en el centro de los datos: es el punto que hace mínima la suma de cuadrados (derivas Σ(xᵢ − c)² respecto a c, igualas a cero y sale c = x̄). Con cualquier otro centro, incluido μ, la suma sería mayor, y n − 1 corrige justo lo que falta. La demostración es de tres líneas. Escribe xᵢ − μ = (xᵢ − x̄) + (x̄ − μ), eleva al cuadrado y suma; el término cruzado es 2·(x̄ − μ)·Σ(xᵢ − x̄), y Σ(xᵢ − x̄) = 0:

Σ(xᵢ − μ)² = Σ(xᵢ − x̄)² + n·(x̄ − μ)²

Toma esperanzas. A la izquierda, cada término vale σ² y son n: n·σ². A la derecha, el último término es n·Var(x̄) = n·σ²/n = σ². Así que

E[Σ(xᵢ − x̄)²] = n·σ² − σ² = (n − 1)·σ²

y dividir por n − 1 da exactamente σ² de media. Solo se han usado dos hipótesis: las lecturas son independientes y tienen la misma varianza. No hace falta que sean normales.

La tabla tiene una sorpresa en la última columna: el error cuadrático medio es **menor** con el divisor sesgado. Con n = 5, el ECM relativo pasa de 0,48 con n − 1 a 0,33 con n + 1. Para datos normales se puede calcular exactamente: Σ(xᵢ − x̄)²/σ² sigue una distribución χ² con n − 1 grados de libertad, de varianza 2·(n − 1), y con un divisor d el ECM relativo es 2·(n − 1)/d² + ((n − 1)/d − 1)², que vale 0,50, 0,36 y 0,33 para d = 4, 5 y 6, y es mínimo con d = n + 1. Un divisor mayor encoge las estimaciones: pierdes algo de puntería y ganas estabilidad. Se usa n − 1 porque es insesgado y porque es lo que esperan las fórmulas de los capítulos siguientes (la t de Student del capítulo 13), no porque sea el que menos se equivoca.

![Histograma de las 20.000 estimaciones de la varianza dividiendo por n − 1, con n = 5 lecturas, en unidades de la varianza verdadera: el eje horizontal va de 0 a 4 y el vertical es la densidad, de 0 a 0,8. Las barras azules forman una campana muy asimétrica, con el máximo hacia 0,5 y una cola larga a la derecha que llega a más de 3. Encima, la densidad teórica, una χ² de 4 grados de libertad dividida entre 4, en tinta. Tres líneas verticales: en 1, la varianza verdadera y media del estimador con n − 1; en 0,79, discontinua amarilla, la media del estimador que divide por n; en 0,84, gris, la mediana de las estimaciones con n − 1. Un rótulo indica que el 59,6 % de las estimaciones queda por debajo de la varianza verdadera.](figures/12-prob-variance-estimates.svg "La varianza muestral con n = 5: insesgada de media, pero la mayoría de las estimaciones se quedan cortas")

La figura enseña otra cosa que la media sola esconde: con cinco lecturas, la distribución de s² es muy asimétrica, y la mayoría de las estimaciones (un 59,6 % en la simulación; la χ² da 1 − 3·e⁻² = 59,4 %) se quedan por debajo del σ² verdadero, compensadas por unas pocas muy altas. «Insesgado» dice que la media de las estimaciones acierta, no que tu estimación concreta tienda a acertar.

```python
print(round(fmean([s / (n - 1) < SIGMA**2 for s in ss]), 3), round(1 - 3 * math.exp(-2), 3))  # => 0.596 0.594
ss_raiz = fmean([math.sqrt(s / (n - 1)) for s in ss]) / SIGMA
print(round(ss_raiz, 3))  # => 0.937
```

Y s, la raíz, tampoco es insesgado para σ: la raíz es cóncava y, por la desigualdad de Jensen, E[s] < √E[s²] = σ. Con cinco lecturas normales, E[s] = 0,940·σ (la constante c₄ de las cartas de control de calidad); con unas decenas, la diferencia ya es menor que la incertidumbre del propio s.


## Máxima verosimilitud

La media y la varianza salen del sentido común; para un parámetro cualquiera hace falta un método, y el más usado es el de Fisher: elegir el valor del parámetro que hace **más probables los datos que has visto**.

Si las observaciones x₁, …, xₙ son independientes y cada una tiene densidad (o función de masa) f(x; θ), la probabilidad conjunta de la muestra, vista como función de θ con los datos fijos, es la **verosimilitud**:

L(θ) = f(x₁; θ)·f(x₂; θ)·…·f(xₙ; θ)

El **estimador de máxima verosimilitud** (MV) es el θ que la hace máxima. Casi siempre se trabaja con su logaritmo, ℓ(θ) = ln L(θ) = Σ ln f(xᵢ; θ): el logaritmo es creciente, así que el máximo está en el mismo sitio, convierte el producto en una suma (más fácil de derivar) y evita que el producto de cien densidades pequeñas se quede en cero en coma flotante (capítulo 3 de *Cómo funciona un ordenador*). Ojo con el nombre: L(θ) no es la probabilidad de θ. Los datos son los que tienen probabilidad; θ no es aleatorio aquí, y L(θ) ni siquiera integra 1 en θ. Darle a θ una distribución es lo que hace la estadística bayesiana del capítulo 16.

### La exponencial: el tiempo entre peticiones

Al servidor de referencia del capítulo 20 le llegan peticiones al azar a un ritmo de 80 por segundo; el tiempo entre una y la siguiente sigue una exponencial de tasa λ = 80 s⁻¹ (capítulo 5). Mides veinte de esos tiempos y quieres estimar λ. La densidad es f(x; λ) = λ·e^(−λx), así que

ℓ(λ) = Σ (ln λ − λ·xᵢ) = n·ln λ − λ·Σxᵢ

La derivada es n/λ − Σxᵢ, se anula en λ = n/Σxᵢ, y la segunda derivada, −n/λ², es negativa: es un máximo. El estimador es

λ̂ = 1/x̄

la inversa del tiempo medio, como dice la intuición. Compruébalo buscando el máximo a ciegas en una rejilla:

```python
LAMBDA = 80.0                      # peticiones por segundo
tiempos = [azar.expovariate(LAMBDA) for _ in range(20)]


def log_verosimilitud_exp(lam, xs):
    return len(xs) * math.log(lam) - lam * sum(xs)


rejilla = [20 + 0.01 * k for k in range(15000)]
mejor = max(rejilla, key=lambda lam: log_verosimilitud_exp(lam, tiempos))
print(round(mejor, 2), round(1 / fmean(tiempos), 2))  # => 61.96 61.96
```

Con estos veinte tiempos, λ̂ = 62 s⁻¹, bastante lejos de 80: veinte datos son pocos. Además, este estimador tiene sesgo. Para la exponencial se puede calcular: E[λ̂] = λ·n/(n − 1) (la suma de n exponenciales sigue una distribución gamma, y su inversa tiene esa media; la cuenta no enseña mucho y no la hago). Con cinco datos sobrestima λ un 25 %; con doscientos, un 0,5 %:

```python
for tam in (5, 20, 200):
    repeticiones = 20000 if tam < 200 else 2000
    estimas = [1 / fmean([azar.expovariate(LAMBDA) for _ in range(tam)]) for _ in range(repeticiones)]
    print(tam, round(fmean(estimas) / LAMBDA, 2), round(tam / (tam - 1), 2))
```

```text
5 1.26 1.25
20 1.06 1.05
200 1.0 1.01
```

La máxima verosimilitud no promete estimadores insesgados. Lo que sí garantiza (con condiciones de regularidad que se cumplen en todos los casos de este capítulo menos uno) es que el sesgo y la varianza bajan a cero al crecer n, y que la distribución de θ̂ se acerca a una normal con la varianza más pequeña posible; la sección de Fisher lo explica. Otra propiedad útil es la **invarianza**: si λ̂ es el MV de λ, el MV de cualquier función de λ es esa función de λ̂. El MV del tiempo medio entre peticiones, 1/λ, es directamente x̄, y ese sí es insesgado.

Con un ensayo de vida en el que no todas las unidades fallan, la verosimilitud cambia: un fallo en t aporta la densidad f(t) y una unidad que sigue viva al parar aporta la probabilidad de haber llegado hasta ahí, e^(−λt). El resultado, fallos entre tiempo acumulado, es el estimador del MTBF del capítulo 2 de *Fiabilidad y reparación*, y su capítulo 5 hace la misma cuenta con una Weibull.

### La normal y la Poisson

Con datos normales hay dos parámetros, μ y σ², y ℓ es una función de los dos:

ℓ(μ, σ²) = −(n/2)·ln(2π·σ²) − Σ(xᵢ − μ)²/(2σ²)

Para un σ² cualquiera, ℓ es máxima cuando Σ(xᵢ − μ)² es mínima, y eso ocurre en μ̂ = x̄ (la sección anterior). Con μ = x̄, la derivada respecto a σ² es −n/(2σ²) + Σ(xᵢ − x̄)²/(2σ⁴), que se anula en

σ̂² = Σ(xᵢ − x̄)²/n

dividiendo por n, no por n − 1: el MV de la varianza es el estimador sesgado de la tabla. No es una contradicción. La máxima verosimilitud busca el valor más compatible con los datos, no uno insesgado, y las dos cosas difieren en lo que difieren n y n − 1, que es poco cuando n es grande.

Con datos de recuento, la Poisson (capítulo 4) es f(k; λ) = e^(−λ)·λ^k/k!, y

ℓ(λ) = Σ (−λ + kᵢ·ln λ − ln kᵢ!) = −n·λ + (Σkᵢ)·ln λ − constante

La derivada, −n + Σkᵢ/λ, se anula en λ̂ = k̄, la media de los recuentos. Un enlace de datos registra los paquetes perdidos en cada minuto durante una hora; si la pérdida es de Poisson con λ = 3 por minuto, el estimador es la media de los sesenta recuentos. Para generar recuentos de Poisson basta contar cuántas llegadas exponenciales caben en un minuto (es el proceso de Poisson del capítulo 20):

```python
def poisson(azar, lam):
    k, t = 0, azar.expovariate(lam)
    while t < 1.0:
        k, t = k + 1, t + azar.expovariate(lam)
    return k


perdidos = [poisson(azar, 3.0) for _ in range(60)]
print(round(fmean(perdidos), 3), round(math.sqrt(fmean(perdidos) / 60), 3))  # => 3.217 0.232
```

La estimación es 3,22 paquetes por minuto, con una desviación típica de √(λ/n) ≈ 0,23: la varianza de una Poisson es igual a su media, y la de la media de sesenta, sesenta veces menor. Esa desviación típica del estimador, calculada con el propio λ̂, es su **error típico**, el número que acompaña a cualquier estimación seria.

## Información de Fisher y la cota de Cramér-Rao

¿Cuánto se puede pedir a un estimador? La verosimilitud contesta también a eso, y la respuesta está en su forma. Si ℓ(θ) tiene un pico estrecho, los datos descartan enseguida los valores que se alejan de θ̂; si es plana, muchos valores explican los datos casi igual de bien. La anchura del pico la mide la curvatura, −ℓ″(θ), que para la exponencial vale n/λ²: crece con n, así que más datos dan un pico más estrecho.

![Logaritmo de la verosimilitud de la tasa de una exponencial, relativo a su máximo, frente al cociente entre la tasa y su estimación, de 0,5 a 1,7 en horizontal; el eje vertical va de −6 a 0. Dos curvas con el máximo, cero, en 1: la azul, con n = 20 datos, es una campana ancha y asimétrica que cae hasta −1,92 en 0,62 y en 1,50; la amarilla, con n = 200, mucho más estrecha y casi simétrica, cae hasta −1,92 en 0,87 y 1,15. Una recta horizontal gris marca −1,92. Cada curva lleva, discontinua y de su color, la parábola −n·(r − 1)²/2 de su misma curvatura en el máximo: con n = 200 casi coincide con ella; con n = 20 se separa en cuanto te alejas del máximo.](figures/12-prob-log-likelihood.svg "La verosimilitud de la exponencial con 20 y con 200 datos: el pico se estrecha como 1/√n")

La **información de Fisher** es la curvatura esperada:

I(θ) = −E[ℓ″(θ)]

y el teorema que le da sentido es la **cota de Cramér-Rao**: si la familia de distribuciones es suficientemente regular (sobre todo, si el conjunto de valores posibles de X no depende de θ, para poder derivar dentro de la integral), cualquier estimador **insesgado** cumple

Var(θ̂) ≥ 1/I(θ)

No demuestro el teorema (es la desigualdad de Cauchy-Schwarz aplicada a la covarianza entre θ̂ y ℓ′), pero la idea se entiende: la información limita cuánto distinguen los datos un θ de su vecino, y ningún cálculo con esos datos puede distinguirlos mejor.

Para la exponencial, I(λ) = n/λ², y la cota es λ²/n. El MV no es insesgado, pero al crecer n su varianza se acerca a esa cota. Es la propiedad que anunciaba la sección anterior: para n grande, **θ̂ es aproximadamente normal con media θ y varianza 1/I(θ)**. En la práctica, como I depende del θ desconocido, se usa la curvatura en el máximo, −ℓ″(θ̂), la **información observada**, y su inversa da el error típico. Con la exponencial, 1/(−ℓ″(λ̂)) = λ̂²/n:

```python
for tam in (20, 200):
    estimas = [1 / fmean([azar.expovariate(LAMBDA) for _ in range(tam)]) for _ in range(10000)]
    media = fmean(estimas)
    var_rel = fmean([(e - media) ** 2 for e in estimas]) / (LAMBDA**2 / tam)
    print(tam, round(var_rel, 2), round(tam**3 / ((tam - 1) ** 2 * (tam - 2)), 2))
```

```text
20 1.23 1.23
200 1.01 1.02
```

Con veinte datos, la varianza del MV es un 23 % mayor que la cota (la fórmula exacta, n³/((n − 1)²·(n − 2)), da lo mismo); con doscientos, prácticamente la alcanza. La recta discontinua de la figura, en −1,92, anuncia el capítulo 13: los λ cuya verosimilitud cae menos de 1,92 respecto al máximo forman un intervalo de confianza del 95 % (1,92 es 1,96²/2).

La cota también sirve para comparar estimadores. Con datos normales, I(μ) = n/σ², la cota es σ²/n, y x̄ la alcanza exactamente. La **mediana** también es un estimador insesgado de μ (por simetría), pero usa menos información: solo el orden de los datos. Su varianza, para n grande, es π·σ²/(2n), un 57 % mayor:

```python
tam = 51
medias_n, medianas = [], []
for _ in range(10000):
    xs = sorted(azar.gauss(0.0, 1.0) for _ in range(tam))
    medias_n.append(fmean(xs))
    medianas.append(xs[tam // 2])
eficiencia = fmean([m * m for m in medias_n]) / fmean([m * m for m in medianas])
print(round(eficiencia, 2), round(2 / math.pi, 2))  # => 0.64 0.64
```

La mediana necesita un 57 % más de datos para dar la misma precisión que la media: su **eficiencia** es 2/π ≈ 0,64. ¿Por qué se usa? Porque la cota habla de datos normales. Si alguna lectura sale disparatada (un pico de interferencia, un bit que cambia en una transmisión), la media se va con ella y la mediana ni se entera; y con colas muy pesadas, como las de la Cauchy del capítulo 10, la media de n datos no mejora nada con n y la mediana sí. La eficiencia es una propiedad del estimador **y** del modelo.

## Cuando la derivada no sirve: los números de serie

Cada placa que sale de la línea lleva un número de serie correlativo, 1, 2, 3… Ves diez placas de un competidor en el mercado y quieres estimar cuántas ha fabricado. Si los números que ves son una muestra al azar sin repetición de 1…N, es el **problema de los tanques alemanes**, el que resolvieron los estadísticos aliados en la Segunda Guerra Mundial con los números de serie de los tanques capturados.

El **método de los momentos** es la forma más antigua de construir estimadores: igualar los momentos de la distribución (E[X], E[X²]…) con los de la muestra y despejar los parámetros. Con un parámetro basta el primero. Para una uniforme discreta en 1…N, E[X] = (N + 1)/2, así que igualando a x̄,

N̂_momentos = 2·x̄ − 1

La máxima verosimilitud se porta raro. La probabilidad de una muestra concreta de k números distintos es 1/(N·(N − 1)·…·(N − k + 1)) si N es al menos el mayor número visto, m, y 0 si no. Esa función de N es decreciente: no tiene un punto con derivada nula, y su máximo está en el borde, en el N más pequeño posible:

N̂_MV = m

Es el primer caso en el que la receta de derivar e igualar a cero no funciona. El conjunto de valores posibles depende del parámetro, que es justo lo que excluía Cramér-Rao. m tiene que ser demasiado pequeño (nunca puede pasarse de N), y la corrección clásica, que lo hace insesgado, es

N̂ = m·(1 + 1/k) − 1

La idea: los k números vistos parten 1…N en k + 1 huecos de tamaño medio parecido, y por encima de m falta, de media, un hueco más, m/k. Compara los tres con una simulación de N = 1000 placas y muestras de k = 10, con una semilla propia (2027) para que la figura la reproduzca:

```python
TOTAL, VISTAS = 1000, 10
series = random.Random(2027)
momentos, maximos, corregidos = [], [], []
for _ in range(10000):
    vistos = series.sample(range(1, TOTAL + 1), VISTAS)
    m = max(vistos)
    momentos.append(2 * fmean(vistos) - 1)
    maximos.append(m)
    corregidos.append(m * (1 + 1 / VISTAS) - 1)
for nombre, estimas in (("momentos", momentos), ("máximo", maximos), ("corregido", corregidos)):
    sesgo = fmean(estimas) - TOTAL
    ecm = fmean([(e - TOTAL) ** 2 for e in estimas])
    print(nombre, round(sesgo), round(math.sqrt(ecm)))
```

```text
momentos -2 183
máximo -91 123
corregido -1 91
```

El estimador de momentos es insesgado, pero se equivoca de media en 183 placas (la raíz del ECM). El máximo se queda corto en unas 91 placas, y aun así se equivoca menos: 123. El corregido es insesgado (el −1 es error de la simulación) y el mejor con diferencia: 91, la mitad que el de momentos. La lección es doble. El método de los momentos es fácil y casi siempre razonable como primera estimación (o como punto de partida para buscar el máximo de la verosimilitud), pero no usa toda la información: aquí, el dato decisivo es el máximo, y la media lo diluye con los otros nueve. Y cuando el soporte depende del parámetro, la varianza puede bajar como 1/n² en vez de 1/n: la cota de Cramér-Rao no se aplica y se puede batir.

![Tres histogramas apilados, con el mismo eje horizontal del número estimado de placas, de 400 a 1600, y una línea vertical en 1000, el número verdadero. Arriba, el estimador de momentos, dos veces la media menos uno: una campana ancha y simétrica centrada en 1000 que va de unas 500 a unas 1500. En el centro, el máximo visto: una distribución pegada por la derecha a 1000 que nunca pasa de ahí, con una cola larga hacia la izquierda hasta unas 600. Abajo, el máximo corregido, m·(1 + 1/k) − 1: la misma forma desplazada a la derecha, centrada en 1000, con el borde abrupto en 1099. Cada panel lleva su sesgo y la raíz de su error cuadrático medio: −2 y 183, −91 y 123, −1 y 91.](figures/12-prob-serial-estimators.svg "Tres estimadores del número de placas fabricadas a partir de diez números de serie: el que usa el máximo gana")

## Con el ordenador: el ruido de un ADC que cuantifica

Un ADC de 10 bits lee una tensión fija con un ruido gaussiano de σ = 0,3 LSB (el escalón del ADC). El ADC no ve la tensión más el ruido: ve el código entero más cercano. Si la tensión cae justo en el código 512, casi todas las lecturas son 512, con alguna 511 o 513; si cae en 512,5, entre dos códigos, salen 512 y 513 a partes iguales. La s de los códigos mide el ruido más la cuantificación, mezclados de un modo que depende de dónde caiga la tensión. La corrección de **Sheppard** resta a s² el ruido de un cuantificador uniforme, 1/12 de LSB² (el q²/12 del capítulo 24), pero supone un ruido bastante mayor que un LSB.

La máxima verosimilitud usa el modelo de verdad: la probabilidad de leer el código k es la de que la tensión con ruido caiga entre k − 0,5 y k + 0,5,

P(k; μ, σ) = Φ((k + 0,5 − μ)/σ) − Φ((k − 0,5 − μ)/σ)

con Φ la distribución de la normal estándar (`NormalDist().cdf`). Como solo hay unos pocos códigos distintos, la log-verosimilitud se calcula con sus recuentos. No hay fórmula para el máximo: se busca en una rejilla que se va estrechando alrededor del mejor punto. Prueba con la tensión en 512,0 y en 512,3, cada una con su propio generador (2028 y 2029):

```python
SIGMA_ADC, LECTURAS = 0.3, 400
normal = NormalDist()


def leer_adc(mu, semilla):
    adc = random.Random(semilla)
    codigos = [round(adc.gauss(mu, SIGMA_ADC)) for _ in range(LECTURAS)]
    return {k: codigos.count(k) for k in sorted(set(codigos))}


def log_ver_adc(recuentos, mu, sigma):
    total = 0.0
    for k, veces in recuentos.items():
        p = normal.cdf((k + 0.5 - mu) / sigma) - normal.cdf((k - 0.5 - mu) / sigma)
        if p <= 0.0:
            return -math.inf            # un código observado que el modelo da por imposible
        total += veces * math.log(p)
    return total


def maximo_rejilla(f, centro, ancho, pasos=10, rondas=12):
    """Máximo de f(mu, sigma) en rejillas de (2·pasos + 1)² puntos, cada vez tres veces más finas."""
    (mu, sigma), (a_mu, a_sigma) = centro, ancho
    for _ in range(rondas):
        candidatos = [(mu + a_mu * i / pasos, sigma + a_sigma * j / pasos)
                      for i in range(-pasos, pasos + 1) for j in range(-pasos, pasos + 1)
                      if sigma + a_sigma * j / pasos > 0]
        mu, sigma = max(candidatos, key=lambda c: f(*c))
        a_mu, a_sigma = a_mu / 3, a_sigma / 3
    return mu, sigma


def estimar(recuentos):
    total = sum(recuentos.values())
    media = sum(k * v for k, v in recuentos.items()) / total
    s = math.sqrt(sum(v * (k - media) ** 2 for k, v in recuentos.items()) / (total - 1))
    sheppard = math.sqrt(s * s - 1 / 12) if s * s > 1 / 12 else float("nan")
    mu, sigma = maximo_rejilla(lambda m, sg: log_ver_adc(recuentos, m, sg), (media, 0.5), (0.5, 0.4))
    return media, s, sheppard, mu, sigma


en_codigo, entre_codigos = leer_adc(512.0, 2028), leer_adc(512.3, 2029)
print(en_codigo, entre_codigos)
for recuentos in (en_codigo, entre_codigos):
    print([round(v, 3) for v in estimar(recuentos)])
```

```text
{511: 19, 512: 364, 513: 17} {511: 1, 512: 296, 513: 103}
[511.995, 0.3, 0.083, 511.992, 0.295]
[512.255, 0.442, 0.335, 512.312, 0.289]
```

Con la tensión en un código, 364 de las 400 lecturas son 512 y s = 0,300 LSB, que por casualidad es el ruido verdadero; con la tensión en 512,3, s = 0,442. El ruido es el mismo, pero lo que mide s depende de dónde caiga la tensión respecto a los códigos. Sheppard empeora las dos: 0,083 y 0,335. La máxima verosimilitud da σ̂ = 0,295 y 0,289, las dos cerca de 0,3, y también corrige la tensión: 512,312 frente a los 512,255 de la media de los códigos, que tira hacia el 512 porque el código redondea hacia él todo lo que cae por debajo de 512,5. ¿Cuánto cerca? El error típico sale de la curvatura en el máximo, como en la sección de Fisher. Con dos parámetros, la curvatura es la matriz de las segundas derivadas (la hessiana del capítulo 22 de *Cálculo*), y la inversa de su opuesta es la matriz de covarianza aproximada de (μ̂, σ̂). Con diferencias finitas centradas:

```python
def hessiana(f, x, h=1e-3):
    def segunda(i, j):
        def en(si, sj):
            p = list(x)
            p[i] += si * h
            p[j] += sj * h
            return f(*p)
        return (en(1, 1) - en(1, -1) - en(-1, 1) + en(-1, -1)) / (4 * h * h)
    return [[segunda(i, j) for j in range(2)] for i in range(2)]


for recuentos in (en_codigo, entre_codigos):
    _, _, _, mu_mv, sigma_mv = estimar(recuentos)
    (a, b), (_, d) = hessiana(lambda m, sg: log_ver_adc(recuentos, m, sg), (mu_mv, sigma_mv))
    det = a * d - b * b
    print(round(math.sqrt(-d / det), 3), round(math.sqrt(-a / det), 3))
```

```text
0.023 0.013
0.024 0.027
```

Los errores típicos de σ̂ son 0,013 y 0,027 LSB, y los valores verdaderos están a menos de una desviación típica de las estimaciones. En el segundo caso σ se determina peor porque se confunde con μ: el reparto entre 512 y 513 lo explican casi igual una tensión algo más alta con menos ruido que una algo más baja con más, y solo la única lectura de 511 ayuda a separarlas. La conclusión práctica: cuando el ruido es menor que un LSB, ni s ni Sheppard sirven para caracterizarlo, y la máxima verosimilitud con el modelo del cuantificador sí. El capítulo 16 calcula la distribución completa de (μ, σ) en el segundo caso sin la aproximación normal que hay detrás de esos errores típicos.

## Resumen

- Un **estimador** es una función de la muestra y, por tanto, una variable aleatoria: lo que importa es su **distribución muestral** (lo que daría si repitieras el experimento). La media de n datos independientes tiene desviación típica σ/√n.
- **Sesgo** = E[θ̂] − θ; **ECM** = Var(θ̂) + sesgo². Un estimador insesgado no es necesariamente el que menos se equivoca.
- La varianza muestral con **n − 1** es insesgada porque las desviaciones se miden respecto a x̄, que hace mínima la suma de cuadrados: E[Σ(xᵢ − x̄)²] = (n − 1)·σ². Con datos normales, el divisor n + 1 da menor ECM, y s sigue sesgado para σ (c₄ = 0,94 con n = 5).
- **Máxima verosimilitud**: el θ que hace máxima L(θ) = Π f(xᵢ; θ), buscado casi siempre con ℓ = ln L. Exponencial: λ̂ = 1/x̄ (sesgado: E = λ·n/(n − 1)); normal: x̄ y Σ(xᵢ − x̄)²/n; Poisson: k̄. Es invariante ante cambios de parámetro.
- **Información de Fisher** I(θ) = −E[ℓ″]: la curvatura de la verosimilitud. **Cramér-Rao**: un estimador insesgado no baja de 1/I(θ), si el soporte no depende de θ. El MV es asintóticamente normal con esa varianza; su error típico sale de la curvatura en el máximo. La mediana tiene eficiencia 2/π con datos normales.
- **Método de los momentos**: igualar momentos y despejar. Fácil, pero puede desperdiciar información: con los números de serie, 2x̄ − 1 se equivoca el doble que m·(1 + 1/k) − 1.
- Con un ADC que cuantifica y un ruido menor que un LSB, lo que mide s depende de dónde caiga la tensión y la corrección de Sheppard no lo arregla; la verosimilitud con el modelo del cuantificador recupera σ = 0,295 ± 0,013 y 0,289 ± 0,027 LSB frente a 0,3.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un compañero dice que, como x̄ es insesgado para μ, x̄² es insesgado para μ². ¿Tiene razón? Calcula el sesgo y propón un estimador insesgado de μ².</summary>

No. E[x̄²] = Var(x̄) + (E[x̄])² = σ²/n + μ²: el estimador sobrestima μ² en σ²/n. Es el mismo fenómeno que con s y σ, en el otro sentido: una función no lineal de un estimador insesgado casi nunca es insesgada (por la desigualdad de Jensen, una función convexa como x² lo sesga hacia arriba). Como s² es insesgado para σ², x̄² − s²/n tiene esperanza μ² + σ²/n − σ²/n = μ²: es insesgado. Compruébalo con los experimentos del capítulo:

```python
señal = random.Random(2030)
MU_S, tam = 0.005, 5                      # 5 mV de continua bajo 10 mV de ruido
muestras = [[señal.gauss(MU_S, SIGMA) for _ in range(tam)] for _ in range(N)]
sesgada = fmean([fmean(xs) ** 2 for xs in muestras])
corregida = fmean([fmean(xs) ** 2 - suma_cuadrados(xs) / (tam - 1) / tam for xs in muestras])
print(round((sesgada - MU_S**2) / (SIGMA**2 / tam), 1), round((corregida - MU_S**2) / (SIGMA**2 / tam), 1))  # => 1.0 0.0
```

El exceso de x̄² es una vez σ²/n, como dice la cuenta, y la versión corregida acierta. La señal es pequeña a propósito: con una grande, el sesgo quedaría enterrado en la incertidumbre de la simulación. Con una señal débil entre mucho ruido, la media al cuadrado es justo lo que se mide, y ese sesgo es el que hace que el «nivel de ruido» de un analizador no sea cero sin señal.

</details>

<details class="ej" markdown="1">
<summary>2. Los tiempos de vida de unos LED siguen una exponencial de media θ (no de tasa). Escribe la log-verosimilitud en función de θ, encuentra el MV y su información de Fisher, y comprueba que el MV alcanza la cota de Cramér-Rao exactamente.</summary>

Con f(x; θ) = (1/θ)·e^(−x/θ), ℓ(θ) = −n·ln θ − Σxᵢ/θ. La derivada, −n/θ + Σxᵢ/θ², se anula en θ̂ = x̄: la media de los tiempos (lo mismo que da la invarianza a partir de λ̂ = 1/x̄). La segunda derivada es n/θ² − 2·Σxᵢ/θ³, y su esperanza, con E[Σxᵢ] = n·θ, es n/θ² − 2n/θ² = −n/θ², así que I(θ) = n/θ² y la cota es θ²/n. x̄ es insesgado, y su varianza es Var(X)/n = θ²/n, porque la varianza de una exponencial es el cuadrado de su media: alcanza la cota exactamente, para cualquier n.

```python
theta, tam = 2000.0, 10
estimas = [fmean([azar.expovariate(1 / theta) for _ in range(tam)]) for _ in range(20000)]
print(round(fmean(estimas) / theta, 2), round(fmean([(e - theta) ** 2 for e in estimas]) / (theta**2 / tam), 1))  # => 1.0 1.0

```

La parametrización importa: con la tasa, el MV tiene sesgo y no alcanza la cota con n finito; con la media, sí, aunque el modelo y la información de los datos son los mismos.
</details>

<details class="ej" markdown="1">
<summary>3. Un servicio registra cuántas peticiones fallan cada hora. Durante 48 horas el recuento tiene media 2,1 y varianza muestral 6,3. Alguien ajusta una Poisson con λ̂ = 2,1 y calcula que una hora con 8 fallos o más ocurre una vez cada 670 horas, así que decide alarmar con 8. ¿Qué está mal y cómo lo detectarías?</summary>

Una Poisson tiene la varianza igual a la media: con 48 horas, la varianza muestral debería salir cerca de 2,1 (con un error típico de unos 0,5), y 6,3 es el triple. Los datos están **sobredispersos**: los fallos llegan en ráfagas (un despliegue malo, una dependencia caída), no de forma independiente, y la Poisson subestima mucho las colas. λ̂ = 2,1 es el mejor parámetro **dentro del modelo de Poisson**, pero el modelo es falso, y la máxima verosimilitud no avisa: siempre da el mejor parámetro de la familia que le das, sea buena o no. Con una Poisson de media 2,1, P(X ≥ 8) ≈ 0,0015, una vez cada 670 horas; con una distribución de la misma media y el triple de varianza, como una binomial negativa, esa probabilidad es varias veces mayor, y la alarma saltaría a menudo. Comprobar que el modelo se ajusta a los datos (comparar media y varianza, o la prueba de χ² del capítulo 14) es un paso que la estimación no hace por ti.

```python
p_cola = 1 - sum(math.exp(-2.1) * 2.1**k / math.factorial(k) for k in range(8))
print(round(p_cola, 4), round(1 / p_cola))  # => 0.0015 673
```
</details>
