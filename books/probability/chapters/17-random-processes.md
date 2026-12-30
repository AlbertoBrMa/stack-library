# Procesos aleatorios

Hasta aquí, una variable aleatoria era un número: la tensión de un divisor, el número de defectos de una placa, el tiempo hasta un fallo. Pero lo que sale de un sensor no es un número, es una **señal**: miles de muestras seguidas, cada una con su parte de ruido, y las muestras vecinas no son independientes entre sí. El ruido que filtra un RC cambia despacio; el de un ADC que lee a toda velocidad, deprisa; la deriva de un amplificador se arrastra durante minutos. Para hablar de eso hace falta una variable aleatoria **por cada instante** y, sobre todo, una forma de decir cómo se relacionan unas con otras.

Eso es un **proceso aleatorio**. En este capítulo vas a ver qué es (un conjunto de funciones, no una función), cómo se describe con su **media** y su **autocorrelación**, qué significa que sea **estacionario**, cuándo basta **una sola grabación** para conocerlo (la **ergodicidad**) y cómo se estima la autocorrelación a partir de una señal. Los ejemplos son tres procesos que reaparecerán en toda esta parte: el **ruido blanco**, el **paseo aleatorio** y el proceso **AR(1)**, el ruido que sale de un filtro RC muestreado. Al final sabrás por qué el intervalo de confianza del capítulo 13, aplicado a muestras seguidas de una señal, puede prometer un 95 % y cubrir un 25 %.

## Un conjunto de funciones

Imagina 500 placas de amplificador idénticas, todas con la entrada en cortocircuito, y en cada una grabas 200 muestras de la tensión de salida. Cada grabación es una señal distinta: el ruido de cada placa es suyo. El **proceso aleatorio** X[n] es el conjunto de todas esas señales posibles, junto con las probabilidades de obtener cada una. Hay dos maneras de mirarlo:

- **Fija el instante** n y mira todas las placas: X[n] es una variable aleatoria, con su media, su varianza y su histograma. Es un corte vertical del conjunto.
- **Fija la placa** y recorre el tiempo: tienes una **realización** o trayectoria, una función del tiempo concreta, la que verías en el osciloscopio. Es una fila del conjunto.

La notación es la de siempre: X[n] (mayúscula) es la variable aleatoria del instante n; x[n] (minúscula), el valor de una realización. Si el tiempo es continuo se escribe X(t); en este libro casi todo se simula, así que trabajarás con tiempo discreto, n = 0, 1, 2…, que es lo que da un ADC.

Para simular el ruido de las placas sirve un proceso que verás en detalle más abajo, el AR(1): cada muestra es 0,9 veces la anterior más un número gaussiano nuevo. Su desviación típica está ajustada para que cada muestra tenga σ = 1 mV:

```python
import itertools
import math
import random
import statistics


def ar1(n, a, sigma_w, gen):
    """n muestras de X[k] = a·X[k−1] + W[k], con W gaussiano de σ = sigma_w, ya en régimen."""
    x = gen.gauss(0, sigma_w / math.sqrt(1 - a * a))
    salida = []
    for _ in range(n):
        x = a * x + gen.gauss(0, sigma_w)
        salida.append(x)
    return salida


A = 0.9
SIGMA_W = math.sqrt(1 - A * A)          # para que cada muestra tenga σ = 1 mV
gen = random.Random(2026)
placas = [ar1(200, A, SIGMA_W, gen) for _ in range(500)]

corte = [p[100] for p in placas]        # todas las placas en el instante 100
print(round(statistics.fmean(corte), 3), round(statistics.pstdev(corte), 3))  # => 0.04 0.957
una = placas[0]                         # una placa a lo largo del tiempo
print(round(statistics.fmean(una), 3), round(statistics.pstdev(una), 3))  # => -0.355 0.834
```

El corte vertical da lo esperado: media 0,04 mV (con 500 placas, el error típico de esa media es 1/√500 ≈ 0,045 mV) y desviación 0,96 mV. La placa 0, en cambio, tiene una media temporal de −0,355 mV, ocho veces más lejos de cero, aunque ha aportado 200 muestras y no una. Las muestras de una misma placa se parecen a sus vecinas, y 200 muestras parecidas informan mucho menos que 200 independientes. ¿Cuánto menos? Repítelo en las 500 placas y mide cuánto bailan sus medias:

```python
medias = [statistics.fmean(p) for p in placas]
print(round(statistics.pstdev(medias), 3), round(math.sqrt((1 + A) / (1 - A) / 200), 3))  # => 0.308 0.308
```

0,308 mV, que es lo que predice una fórmula que demostrarás en la sección de la ergodicidad. Con 200 muestras independientes serían 1/√200 ≈ 0,071 mV: la dependencia entre muestras ha multiplicado el error de la media por más de cuatro. Para cuantificarlo hacen falta las dos herramientas siguientes.

![Gráfica de seis realizaciones del proceso AR(1) con a = 0,9 y σ = 1 mV durante 200 muestras, dibujadas en gris fino, con una de ellas destacada en azul. Detrás, una banda sombreada entre −1 y +1 mV y otra más clara entre −2 y +2 mV, la media del conjunto más y menos una y dos desviaciones típicas, que es igual en todos los instantes. Una línea vertical discontinua en el instante 100 marca un corte del conjunto, y a la derecha un histograma horizontal de los 500 valores de ese corte con la densidad normal de media 0 y σ = 1 superpuesta. Las trayectorias suben y bajan despacio, con tramos de decenas de muestras por encima o por debajo de cero.](figures/17-prob-ensemble.svg "Un proceso es un conjunto de trayectorias: cada corte vertical es una variable aleatoria")

## Media y autocorrelación

Describir un proceso por completo exigiría la distribución conjunta de cualquier grupo de instantes, algo que casi nunca se conoce. En ingeniería basta, la mayoría de las veces, con dos funciones:

- La **media**: μ_X[n] = E[X[n]], el valor medio en el instante n sobre todo el conjunto.
- La **autocorrelación**: R_X[n₁, n₂] = E[X[n₁]·X[n₂]], el valor medio del producto de dos instantes.

Restando las medias se obtiene la **autocovarianza**, C_X[n₁, n₂] = E[(X[n₁] − μ_X[n₁])·(X[n₂] − μ_X[n₂])] = R_X[n₁, n₂] − μ_X[n₁]·μ_X[n₂], que es la covarianza del capítulo 8 entre dos instantes del mismo proceso. Si el proceso tiene media cero, las dos coinciden. Con n₁ = n₂ = n, R_X[n, n] = E[X[n]²] es la **potencia media** en el instante n, el cuadrado del valor eficaz (capítulo 2 de *Señales y control*), y C_X[n, n] es la varianza.

El ejemplo clásico es una senoide de fase aleatoria: X[n] = cos(Ω·n + Φ), con Φ uniforme entre 0 y 2π. Cada realización es una senoide perfecta; lo aleatorio es solo dónde empieza, como la fase de un oscilador que arrancas en un momento cualquiera. La media es cero en cualquier instante, porque el coseno de un ángulo uniforme es cero en promedio. Para la autocorrelación, el producto de cosenos se convierte en suma, cos α·cos β = [cos(α − β) + cos(α + β)]/2:

R_X[n₁, n₂] = ½·cos(Ω·(n₁ − n₂)) + ½·E[cos(Ω·(n₁ + n₂) + 2Φ)] = ½·cos(Ω·(n₁ − n₂))

El segundo término es cero por la misma razón que la media. La autocorrelación depende solo de la **separación** n₁ − n₂, no de dónde estés. Compáralo con una senoide de **amplitud** aleatoria, X[n] = A·cos(Ω·n) con A ~ N(0, 1): media cero también, pero R_X[n₁, n₂] = E[A²]·cos(Ω·n₁)·cos(Ω·n₂) = cos(Ω·n₁)·cos(Ω·n₂), que sí depende de dónde estés (en los ceros del coseno, todas las realizaciones valen cero). Con 20.000 realizaciones de cada una:

```python
OMEGA = 2 * math.pi / 20                # 20 muestras por periodo


def media_conjunto(trayectorias, n):
    return statistics.fmean(x[n] for x in trayectorias)


def r_conjunto(trayectorias, n1, n2):
    return statistics.fmean(x[n1] * x[n2] for x in trayectorias)


gen = random.Random(2026)
fases = [gen.uniform(0, 2 * math.pi) for _ in range(20_000)]
fase = [[math.cos(OMEGA * k + phi) for k in range(40)] for phi in fases]
amplitudes = [gen.gauss(0, 1) for _ in range(20_000)]
amplitud = [[a * math.cos(OMEGA * k) for k in range(40)] for a in amplitudes]

print(round(media_conjunto(fase, 3), 2), round(0.5 * math.cos(OMEGA * 3), 3))  # => -0.01 0.294
print(round(r_conjunto(fase, 0, 3), 3), round(r_conjunto(fase, 4, 7), 3))  # => 0.294 0.294
print(round(r_conjunto(amplitud, 0, 3), 3), round(r_conjunto(amplitud, 4, 7), 3))  # => 0.578 -0.179
```

La fase aleatoria da 0,294 con la misma separación de 3 muestras en dos sitios distintos, lo mismo que la teoría (con 20.000 realizaciones, el error típico de cada estimación es de unas 0,0025). La amplitud aleatoria da 0,58 y −0,18 (la teoría, cos 0·cos 3Ω = 0,588 y cos 4Ω·cos 7Ω = −0,182): lo que se espera del producto de dos instantes depende de en qué instantes estés. Esa diferencia tiene nombre.

## Estacionariedad en sentido amplio

Un proceso es **estacionario en sentido amplio** (*wide-sense stationary*, WSS) si:

1. su media no depende del tiempo: μ_X[n] = μ_X para todo n, y
2. su autocorrelación depende solo de la separación: R_X[n + k, n] = R_X[k] para todo n.

La separación k se llama **retardo** (en tiempo continuo, τ). La senoide de fase aleatoria es estacionaria; la de amplitud aleatoria, no. Hay una definición más fuerte, la **estacionariedad estricta**, que exige que **todas** las distribuciones conjuntas sean invariantes al desplazar el tiempo; para procesos gaussianos (todas sus distribuciones conjuntas son normales) las dos coinciden, porque una normal conjunta queda fijada por sus medias y covarianzas (capítulo 8). En este libro, «estacionario» a secas quiere decir en sentido amplio.

Es una idealización, como la linealidad de un circuito: ningún ruido real lo es para siempre (la temperatura cambia, el componente envejece), pero muchos lo son durante el tiempo que dura una medida. Y tiene tres consecuencias que se usan constantemente:

- **R_X[0] = E[X²]** es la potencia media del proceso, la misma en todos los instantes. Si la media es cero, es la varianza σ².
- **R_X[−k] = R_X[k]**: la autocorrelación es par, porque E[X[n − k]·X[n]] es lo mismo que E[X[m]·X[m + k]] con m = n − k.
- **|R_X[k]| ≤ R_X[0]**: ningún retardo se parece más a la muestra actual que ella misma. La demostración cabe en una línea: E[(X[n + k] ± X[n])²] ≥ 0 porque es la media de un cuadrado; desarrollando, R_X[0] ± 2·R_X[k] + R_X[0] ≥ 0, es decir, ∓R_X[k] ≤ R_X[0] con los dos signos.

La autocorrelación normalizada, ρ_X[k] = C_X[k]/C_X[0], es el coeficiente de correlación ρ del capítulo 8 entre dos muestras separadas k: vale 1 en k = 0 y está siempre entre −1 y 1.

## Tres procesos de referencia

Tres procesos sencillos bastan para entender casi todo lo que viene. Los tres se construyen a partir del mismo ingrediente.

**Ruido blanco discreto.** Una sucesión W[n] de variables independientes (o al menos incorreladas) con media cero y varianza σ². Su autocorrelación es R_W[0] = σ² y R_W[k] = 0 para k ≠ 0: ninguna muestra dice nada de las demás. Es el modelo del ruido de cuantificación de un ADC (capítulo 2 de *Señales y control*) o del ruido térmico muestreado sin filtrar. El nombre viene de su espectro, plano como la luz blanca: lo verás en el capítulo 18. «Blanco» no dice nada de la distribución: puede ser gaussiano, uniforme o de ±1.

**Paseo aleatorio.** La suma acumulada del ruido blanco: S[n] = W[1] + W[2] + … + W[n], con S[0] = 0. Es la posición de alguien que da pasos al azar, el error acumulado de un integrador o la deriva de un oscilador. Su media es cero, pero su varianza crece: Var(S[n]) = n·σ², porque es una suma de n variables independientes (capítulo 9). Su autocorrelación, para n₁ ≤ n₂, sale de separar S[n₂] en lo que ya llevaba en n₁ más los pasos nuevos, que son independientes de lo anterior:

R_S[n₁, n₂] = E[S[n₁]·(S[n₁] + W[n₁ + 1] + … + W[n₂])] = E[S[n₁]²] + 0 = σ²·mín(n₁, n₂)

Depende de dónde estés, no solo de la separación: **el paseo aleatorio no es estacionario**. Es el ejemplo más importante de proceso no estacionario, y el capítulo 21 lo estudia a fondo.

**Proceso AR(1).** El de las placas: X[n] = a·X[n − 1] + W[n], con |a| < 1. «AR» es *autorregresivo*: cada muestra se explica por la anterior, con un coeficiente a que dice cuánto recuerda. Con a = 0 es ruido blanco; con a = 1, un paseo aleatorio. Es lo que sale de un filtro RC alimentado con ruido blanco y muestreado cada Δt: la tensión del condensador se descarga en un factor a = e^(−Δt/RC) de una muestra a la siguiente y recibe un empujón de ruido nuevo. Lo mismo es el filtro de suavizado exponencial de un firmware, y = y + α·(x − y), con a = 1 − α.

Si el proceso es estacionario, la varianza tiene que ser la misma en n y en n − 1. Como W[n] es independiente de X[n − 1], las varianzas se suman: σ_X² = a²·σ_X² + σ², de donde

σ_X² = σ²/(1 − a²)

Con a = 0,9, la varianza es 5,26 veces la del ruido de entrada; por eso las placas usaban σ = √(1 − 0,81) = 0,436 mV para llegar a 1 mV. Para la autocorrelación, multiplica la ecuación por X[n − k] con k ≥ 1 y toma esperanzas: E[W[n]·X[n − k]] = 0 porque el ruido nuevo no conoce el pasado, así que R_X[k] = a·R_X[k − 1], y aplicándolo k veces,

R_X[k] = σ_X²·a^|k|

Una exponencial que decae: la memoria se pierde a un ritmo fijo. El número de muestras en que cae un factor e es −1/ln a, unas 9,5 con a = 0,9; si el AR(1) viene de un RC, eso es justo RC/Δt, la constante de tiempo medida en muestras. Una simulación lo confirma con una sola trayectoria larga (por qué basta una, en la sección siguiente):

```python
gen = random.Random(2026)
blanco = [gen.gauss(0, 1) for _ in range(100_000)]
x = ar1(100_000, A, 1.0, gen)
paseos = [list(itertools.accumulate(gen.gauss(0, 1) for _ in range(400))) for _ in range(2000)]


def media_producto(señal, k):
    return statistics.fmean(señal[i] * señal[i + k] for i in range(len(señal) - k))


print([round(media_producto(blanco, k), 3) for k in range(3)])  # => [0.994, 0.001, 0.002]
print(round(media_producto(x, 0), 2), round(1 / (1 - A * A), 2))  # => 5.34 5.26
print(round(media_producto(x, 5) / media_producto(x, 0), 3), round(A ** 5, 3))  # => 0.596 0.59
print([round(statistics.pvariance(p[n - 1] for p in paseos)) for n in (100, 200, 400)])  # => [97, 188, 398]
```

La varianza del paseo crece como n: 97, 188 y 398 frente a 100, 200 y 400. Con 2000 trayectorias, cada estimación tiene un error típico de un 3 %, y las tres se equivocan en el mismo sentido porque salen de las mismas trayectorias.

![Tres gráficas apiladas con el mismo eje horizontal de 0 a 300 muestras. Arriba, ruido blanco gaussiano de σ = 1: una franja de puntos unidos que salta de un valor a otro sin relación, entre −3 y 3. En medio, un AR(1) con a = 0,9 construido con el mismo ruido: una curva que sube y baja más despacio, con tramos de unas diez muestras de un mismo signo y una amplitud de unas dos veces la del blanco. Abajo, el paseo aleatorio, la suma acumulada de ese mismo ruido: una curva que se aleja del cero, baja hasta −20 hacia la muestra 150 y sigue por ahí; unas líneas discontinuas en más y menos raíz de n marcan una desviación típica, y esta trayectoria va por debajo de la de abajo casi todo el tiempo desde la muestra 80.](figures/17-prob-three-processes.svg "El mismo ruido blanco, filtrado con memoria corta (AR(1)) y acumulado sin olvido (paseo aleatorio)")

## Ergodicidad: cuándo basta una grabación

En la realidad no tienes 500 placas: tienes una, y la grabas mucho rato. Calcular promedios del conjunto es imposible; lo que puedes calcular son **promedios temporales** sobre una realización. La pregunta es cuándo coinciden. Un proceso estacionario es **ergódico en la media** si la media temporal de una realización,

x̄_N = (1/N)·(x[0] + x[1] + … + x[N − 1]),

tiende a la media del conjunto μ_X cuando N crece (en media cuadrática: Var(x̄_N) → 0). La palabra viene de la física estadística, donde la hipótesis ergódica dice que un sistema recorre con el tiempo todos sus estados posibles.

La estacionariedad no basta. Piensa en el **offset** de un amplificador: cada placa tiene el suyo, sorteado en la fábrica, y encima el ruido. X[n] = C + W[n], con C ~ N(0, (2 mV)²) distinto en cada placa y W blanco. El proceso es estacionario (media cero, R_X[k] = 4 + σ²·δ[k] en mV²), pero la media temporal de una placa tiende a **su** C, no a cero. Ninguna grabación, por larga que sea, te dirá el offset medio de la producción: para eso hay que medir muchas placas. La autocovarianza delata el problema: C_X[k] = 4 mV² para todos los retardos, no decae nunca, porque C es una parte de la señal que todas las muestras comparten para siempre.

La condición exacta sale de calcular la varianza de la media temporal. Es una suma de N variables correladas, así que (capítulo 9) su varianza es la suma de todas las covarianzas:

Var(x̄_N) = (1/N²)·Σ_i Σ_j C_X[i − j] = (1/N)·Σ_(k = −(N−1))^(N−1) (1 − |k|/N)·C_X[k]

El segundo paso cuenta cuántas parejas (i, j) tienen la misma separación k: N − |k|. El proceso es ergódico en la media si esa suma va a cero, y una condición suficiente muy cómoda es que la autocovarianza sea **sumable**: Σ |C_X[k]| < ∞. Entonces, para N grande,

Var(x̄_N) ≈ (1/N)·Σ_k C_X[k]

En el AR(1), la suma de la geometría a^|k| en los dos sentidos es (1 + a)/(1 − a), de donde Var(x̄_N) ≈ σ_X²·(1 + a)/((1 − a)·N). Es la fórmula que acertó el 0,308 de las placas. Léela así: N muestras correladas valen lo que

N_ef = N·(1 − a)/(1 + a)

muestras independientes, el **tamaño efectivo** de la muestra. Con a = 0,9, N_ef = N/19: las 200 muestras de cada placa valían como 10,5 independientes. Con a = 0,99 (un RC de 100 muestras de constante de tiempo), N/199. La idea vale para cualquier proceso con autocorrelación sumable: el número de muestras independientes es, a grandes rasgos, la duración de la grabación dividida por el tiempo que tarda en olvidarse la correlación. Es lo que harás con los lotes del simulador de colas (capítulo 22) y lo que mide el diagnóstico de Metropolis-Hastings del capítulo 16.

La misma idea se aplica a la autocorrelación: un proceso es **ergódico en la autocorrelación** si el promedio temporal de x[n + k]·x[n] tiende a R_X[k]. Los procesos gaussianos estacionarios con autocovarianza sumable lo son, y por eso la simulación de la sección anterior podía estimar R_X[5] con una sola trayectoria. La sumabilidad es suficiente, no necesaria: la senoide de fase aleatoria tiene una autocovarianza que no decae nunca, ½·cos(Ω·k), y aun así es ergódica en la media y en la autocorrelación, porque los promedios temporales de cualquier senoide de esa frecuencia dan lo mismo que el conjunto. Lo que no puede ser ergódico es una magnitud que se sortea una vez por realización y no cambia, como el offset de las placas o la amplitud de la senoide de amplitud aleatoria.

## Estimar la autocorrelación desde una señal

Con una grabación x[0], …, x[N − 1] de un proceso que supones estacionario y ergódico, la autocovarianza se estima con

Ĉ[k] = (1/N)·Σ_(n=0)^(N−1−k) (x[n] − x̄)·(x[n + k] − x̄),       ρ̂[k] = Ĉ[k]/Ĉ[0]

Fíjate en el 1/N: la suma tiene N − k términos, y dividir entre N − k quitaría el sesgo. Se prefiere dividir entre N por dos razones. La primera: los retardos grandes se estiman con pocos términos y son muy ruidosos, y dividir entre N los encoge hacia cero, que es donde suelen estar. La segunda, más de fondo: con 1/N la sucesión Ĉ[k] es siempre una autocovarianza posible (forma una matriz semidefinida positiva, capítulo 17 de *Álgebra lineal*), y con 1/(N − k) no siempre, lo que puede dar espectros negativos en el capítulo 18.

¿Cuánto baila ρ̂[k] cuando el proceso es blanco y la verdad es cero? Para N grande, cada ρ̂[k] con k ≥ 1 es aproximadamente normal de media 0 y varianza 1/N (es una media de N productos de variables independientes, capítulo 10). De ahí sale la **prueba de blancura** más usada: si el ruido es blanco, unos 95 de cada 100 retardos caen dentro de ±1,96/√N; si caen fuera muchos más, hay correlación. El filtro de Kalman del capítulo 24 usará esta idea, a un paso, para comprobar que su innovación es blanca.

```python
def autocovarianza(x, k_max):
    n = len(x)
    media = sum(x) / n
    d = [v - media for v in x]
    return [sum(d[i] * d[i + k] for i in range(n - k)) / n for k in range(k_max + 1)]


def autocorrelacion(x, k_max):
    c = autocovarianza(x, k_max)
    return [v / c[0] for v in c]


gen = random.Random(2026)
w = [gen.gauss(0, 1) for _ in range(2000)]
x = ar1(2000, A, math.sqrt(1 - A * A), gen)
limite = 1.96 / math.sqrt(2000)
rho_w, rho_x = autocorrelacion(w, 40), autocorrelacion(x, 40)
print(round(limite, 4), sum(abs(r) > limite for r in rho_w[1:]))  # => 0.0438 2
print([round(r, 2) for r in rho_x[:4]], [round(A ** k, 2) for k in range(4)])  # => [1.0, 0.91, 0.84, 0.77] [1.0, 0.9, 0.81, 0.73]
print(round(rho_x[10], 2), round(A ** 10, 2))  # => 0.43 0.35
```

El ruido blanco tiene 2 retardos de 40 fuera de la banda: lo esperable es un 5 %, 2 de 40. El AR(1) se parece a a^k pero con errores que no son pequeños: 0,43 frente a 0,35 en k = 10. Los errores de ρ̂ en un proceso correlado son mayores que 1/√N, y además están **correlados entre retardos**: si ρ̂[1] sale alto, ρ̂[2] y los siguientes tienden a salir altos también, y la curva estimada se separa de la verdadera en ondas suaves en lugar de en puntos sueltos. No te fíes de un retardo grande aislado en una gráfica de autocorrelación.

El cociente ρ̂[1] = Ĉ[1]/Ĉ[0] estima a directamente: 0,91 aquí. Es el caso más sencillo de las **ecuaciones de Yule-Walker**, que estiman los coeficientes de un modelo autorregresivo de cualquier orden a partir de la autocorrelación, y son la base de muchos métodos para estimar espectros con pocas muestras.

![Dos gráficas de autocorrelación estimada frente al retardo, de 0 a 40. Arriba, la del ruido blanco: un palo de altura 1 en el retardo 0 y palos pequeños, positivos y negativos, en los demás, casi todos dentro de una banda sombreada entre −0,044 y +0,044; dos se salen por poco. Abajo, la del AR(1) con a = 0,9: palos que bajan desde 1 siguiendo de cerca una curva discontinua, la exponencial 0,9 elevado a k, aunque por encima de ella a partir del retardo 5: en el retardo 30, donde la curva vale 0,04, los palos siguen en 0,17, y bajan muy despacio hasta 0,1 en el retardo 40.](figures/17-prob-autocorrelation.svg "Autocorrelación estimada de 2000 muestras: el ruido blanco cae en la banda de ±1,96/√N; el AR(1) sigue a 0,9ᵏ con errores correlados")

## Con el ordenador: el intervalo que no cubre

Un caso real: mides la salida de un sensor de temperatura con un ADC rápido, 2000 lecturas, para estimar la tensión con su intervalo de confianza. El sensor lleva un filtro RC delante, y entre lectura y lectura el ruido apenas cambia: es un AR(1) con a = 0,95 y σ_X = 2 mV, alrededor de una tensión real de 1,2 V. El intervalo del capítulo 13, x̄ ± 1,96·s/√n, supone muestras independientes. ¿Cuántas veces cubre de verdad los 1,2 V? Repite la medida 1000 veces y cuéntalo, con el intervalo ingenuo y con el corregido por el tamaño efectivo, que estima a con ρ̂[1]:

```python
A_SENSOR = 0.95
SIGMA_X = 2e-3                              # V
SIGMA_W_SENSOR = SIGMA_X * math.sqrt(1 - A_SENSOR ** 2)
V_REAL = 1.2
N_LECTURAS = 2000


def cubren(gen, repeticiones):
    """Fracción de intervalos al 95 % que contienen V_REAL: (ingenuo, con N efectivo)."""
    ingenuo = corregido = 0
    for _ in range(repeticiones):
        x = [V_REAL + v for v in ar1(N_LECTURAS, A_SENSOR, SIGMA_W_SENSOR, gen)]
        media, s = statistics.fmean(x), statistics.stdev(x)
        a_est = autocorrelacion(x, 1)[1]
        n_ef = N_LECTURAS * (1 - a_est) / (1 + a_est)
        ingenuo += abs(media - V_REAL) < 1.96 * s / math.sqrt(N_LECTURAS)
        corregido += abs(media - V_REAL) < 1.96 * s / math.sqrt(n_ef)
    return ingenuo / repeticiones, corregido / repeticiones


print(cubren(random.Random(2027), 1000))  # => (0.24, 0.929)
```

(La semilla 2027 da una secuencia independiente de las anteriores.) El intervalo ingenuo dice «95 %» y cubre el 24 % de las veces: es seis veces demasiado estrecho, la raíz de (1 + a)/(1 − a) = 39. El corregido cubre el 92,9 %, con un error típico de la simulación de 0,8 puntos. No llega al 95 % porque a se estima con la misma grabación y ρ̂[1] tiende a salir algo bajo, lo que sobrestima N_ef; con a conocido de la física del filtro, o con un modelo más cuidadoso (lotes, capítulo 22), se acerca más.

La moraleja vale para cualquier medida que se repite deprisa: leer el ADC más veces no da más información si el ruido no ha tenido tiempo de cambiar. Lo que mejora la precisión es el **tiempo** de medida comparado con el tiempo de correlación, no el número de lecturas. Es la misma razón por la que promediar no quita una deriva lenta (capítulo 2 de *Señales y control*, y capítulo 19 de este libro con el ruido 1/f).

## Resumen

- Un **proceso aleatorio** es un conjunto de trayectorias: en cada instante, una variable aleatoria X[n]; para cada resultado del azar, una señal x[n].
- Se describe con la **media** μ_X[n] y la **autocorrelación** R_X[n₁, n₂] = E[X[n₁]·X[n₂]]; la autocovarianza resta las medias.
- **Estacionario en sentido amplio**: media constante y autocorrelación que solo depende del retardo k. Entonces R_X[0] es la potencia, R_X es par y |R_X[k]| ≤ R_X[0].
- **Ruido blanco**: R[k] = σ²·δ[k]. **Paseo aleatorio**: varianza n·σ², R = σ²·mín(n₁, n₂), no estacionario. **AR(1)**: varianza σ²/(1 − a²), R[k] = σ_X²·a^|k|; es el ruido de un RC muestreado.
- **Ergódico**: los promedios temporales de una realización tienden a los del conjunto. Exige que la autocovarianza decaiga (un offset aleatorio por placa lo rompe).
- La media de N muestras correladas vale como **N_ef** independientes; en un AR(1), N·(1 − a)/(1 + a). Ignorarlo hace intervalos demasiado estrechos.
- La autocorrelación se estima dividiendo entre N; para ruido blanco, ρ̂[k] cae dentro de ±1,96/√N el 95 % de las veces, y sus errores en procesos correlados están correlados entre retardos.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. X[n] = W[n] + W[n − 1], con W blanco de varianza σ². ¿Es estacionario? Calcula su autocorrelación y su N_ef para N grande.</summary>

Es una media móvil de dos muestras (un FIR). Media: 0 en todos los instantes. Para la autocorrelación, desarrolla el producto y quédate con las parejas del mismo instante, las únicas que no se anulan:

- k = 0: E[(W[n] + W[n − 1])²] = σ² + σ² = 2σ².
- k = 1: E[(W[n + 1] + W[n])·(W[n] + W[n − 1])] = E[W[n]²] = σ².
- |k| ≥ 2: no comparten ninguna muestra, R[k] = 0.

Depende solo de k: es estacionario. La suma de la autocovarianza es σ² + 2σ² + σ² = 4σ², así que Var(x̄_N) ≈ 4σ²/N y N_ef = N·C[0]/Σ C[k] = N·2σ²/(4σ²) = N/2: dos muestras seguidas solo aportan lo de una independiente. Con una simulación:

```python
gen = random.Random(2026)
w = [gen.gauss(0, 1) for _ in range(100_001)]
fir = [w[i] + w[i - 1] for i in range(1, len(w))]
print([round(media_producto(fir, k), 2) for k in range(3)])  # => [1.99, 1.0, 0.01]
```
</details>

<details class="ej" markdown="1">
<summary>2. Programa la media temporal de las placas con offset aleatorio (C ~ N(0, (2 mV)²) por placa, ruido blanco de 1 mV) y comprueba que no es ergódica: ¿a qué tiende la media temporal de cada placa y cuánto se dispersan las medias de 200 placas?</summary>

```python
gen = random.Random(2026)
offsets = [gen.gauss(0, 2.0) for _ in range(200)]
medias_placa = [statistics.fmean(c + gen.gauss(0, 1.0) for _ in range(5000)) for c in offsets]
errores = [m - c for m, c in zip(medias_placa, offsets)]
print(round(statistics.pstdev(errores), 3), round(1 / math.sqrt(5000), 3))  # => 0.014 0.014
print(round(statistics.pstdev(medias_placa), 2))  # => 2.09
```

La media temporal de cada placa se acerca a **su** offset con el error 1/√5000 de 5000 muestras blancas (0,014 mV), pero las medias de las placas se dispersan 2,09 mV, lo mismo que los offsets: alargar la grabación no acerca ninguna a la media del conjunto, que es cero. Para estimar el offset medio de la producción hay que medir placas distintas, y el error va con 2 mV/√(número de placas). Es la diferencia entre la **repetibilidad** de una medida (lo que baila en una placa) y la **dispersión entre unidades** (lo que bailan las placas), que es lo que importa para una tolerancia (capítulo 9).
</details>

<details class="ej" markdown="1">
<summary>3. Un firmware suaviza la lectura de un ADC con y = y + α·(x − y), α = 1/16, y la registra a 1 kHz. El ruido del ADC es blanco de 3 LSB eficaces. ¿Cuánto vale el ruido de y? Si registras 10 s de y para estimar el nivel medio, ¿cuántas muestras independientes tienes?</summary>

El filtro es un AR(1) con a = 1 − α = 15/16 y entrada α·x, es decir, con ruido de entrada de varianza α²·9 LSB². Su varianza en régimen es

σ_y² = α²·9/(1 − a²) = 9·α²/(α·(2 − α)) = 9·α/(2 − α)

```python
alfa = 1 / 16
a = 1 - alfa
print(round(math.sqrt(9 * alfa / (2 - alfa)), 3))  # => 0.539
print(round(10_000 * (1 - a) / (1 + a)))  # => 323
```

0,54 LSB eficaces: el filtro divide el ruido entre 5,6 (la raíz de (2 − α)/α = 31). Pero las 10.000 muestras de y valen como 323 independientes, y la media de esos 10 s tiene un error de 0,54/√323 ≈ 0,030 LSB, exactamente lo mismo que si hubieras promediado las 10.000 lecturas sin filtrar (3/√10.000 = 0,03 LSB): σ_y²/N_ef = 9·α/(2 − α)·(2 − α)/(α·N) = 9/N. El filtro no crea información: reparte la misma entre menos muestras útiles. Si después calculas el intervalo de confianza con las 10.000 muestras de y como si fueran independientes, será 5,6 veces demasiado estrecho.
</details>
