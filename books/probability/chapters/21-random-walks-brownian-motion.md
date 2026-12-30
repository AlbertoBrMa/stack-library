# Paseos aleatorios y movimiento browniano

El paseo aleatorio apareció en el capítulo 17 como el ejemplo de proceso no estacionario: la suma acumulada de un ruido blanco, con una varianza que crece sin parar. Merece un capítulo propio porque es mucho más que un ejemplo. Es la deriva de un giróscopo y la de un reloj, el error acumulado de un integrador digital, el nivel de un búfer entre un productor y un consumidor, el saldo de un jugador, la posición de una molécula en un líquido y, llevado al límite de pasos infinitamente pequeños, el **movimiento browniano**, el objeto sobre el que se construyen las ecuaciones diferenciales con ruido. Y la difusión del calor, que el capítulo 20 de *Ecuaciones diferenciales* resolvió como una ecuación en derivadas parciales, resulta ser la descripción de muchos paseos aleatorios a la vez.

En este capítulo vas a ver la distancia típica √n del paseo y por qué siempre vuelve al origen (en una y dos dimensiones, no en tres); el problema de la **ruina del jugador**; el paso al límite que da el movimiento browniano y sus propiedades raras (continuo y sin derivada en ningún punto); el método de **Euler-Maruyama** para integrar ecuaciones con ruido, con el RC excitado por el ruido térmico de su resistencia, que recupera el kT/C del capítulo 19; y la conexión entre difusión, paseos y la ecuación del calor, que acaba resolviendo un problema de temperaturas con paseos aleatorios.

## El paseo aleatorio simple

El modelo más sencillo: en cada paso, avanzas +1 o −1 con probabilidad ½, independientemente de lo anterior. Tras n pasos estás en S_n = X₁ + X₂ + … + X_n, con X_i = ±1. Cada paso tiene media 0 y varianza 1, así que (capítulo 9)

E[S_n] = 0,       Var(S_n) = n,       σ(S_n) = √n

La distancia típica crece como la **raíz** del número de pasos, no como el número de pasos: tras 10.000 pasos de un metro, estás a unos 100 m de donde empezaste, no a 10 km. Es la misma raíz de la propagación de errores (capítulo 9) y del promedio (capítulo 19), y por el mismo motivo: los pasos independientes se compensan en parte. La distribución exacta se cuenta con combinaciones (capítulo 2): para acabar en k hay que dar (n + k)/2 pasos hacia arriba, así que P(S_n = k) = C(n, (n + k)/2)/2ⁿ, y por el teorema central del límite (capítulo 10) es casi una normal de media 0 y varianza n. De ella sale también la distancia media, E[|S_n|] ≈ √(2n/π) ≈ 0,8·√n.

Para simular solo el punto final hay un atajo: los n pasos son n bits al azar, y S_n = 2·(número de unos) − n. `getrandbits(n)` da los n bits de una vez como un entero y `bit_count()` los cuenta:

```python
import itertools
import math
import random
import statistics
from fractions import Fraction


def final_del_paseo(n, gen):
    return 2 * gen.getrandbits(n).bit_count() - n


gen = random.Random(2026)
for n in (100, 1000, 10_000):
    finales = [final_del_paseo(n, gen) for _ in range(10_000)]
    eficaz = math.sqrt(statistics.fmean(s * s for s in finales))
    distancia = statistics.fmean(abs(s) for s in finales)
    print(n, round(eficaz, 1), round(math.sqrt(n), 1), round(distancia, 1), round(math.sqrt(2 * n / math.pi), 1))
```

```text
100 10.0 10.0 8.0 8.0
1000 31.6 31.6 25.2 25.2
10000 99.6 100.0 79.6 79.8
```

El valor eficaz de la posición final es √n, y la distancia media, √(2n/π). El paseo es también una **cadena de Markov** (capítulo 18 de *Álgebra lineal*): el estado es la posición, y la probabilidad del siguiente estado solo depende del actual. Muchas de las preguntas que siguen son preguntas sobre cadenas de Markov con infinitos estados.

![Gráfica de 30 trayectorias del paseo aleatorio simple durante 1000 pasos, en gris fino, con una destacada en azul. Las trayectorias salen todas de 0 y se abren en abanico: a los 1000 pasos, la mayoría están entre −60 y 60. Dos curvas discontinuas, más y menos raíz de n, y otras dos, más y menos dos veces raíz de n, forman la envolvente: unas dos terceras partes de las trayectorias quedan dentro de la primera en cada instante y casi todas dentro de la segunda. La azul ronda el cero los primeros 300 pasos, pasa unos 300 por debajo, con un mínimo cerca de −20, y termina unos 12 por encima.](figures/21-prob-random-walks.svg "Trayectorias del paseo aleatorio: se separan como √n")

## ¿Vuelve al origen?

Si el paseo se aleja como √n, ¿vuelve alguna vez al punto de partida? Solo puede estar en 0 tras un número par de pasos, y

u_2n = P(S_2n = 0) = C(2n, n)/4ⁿ ≈ 1/√(π·n)

por la fórmula de Stirling. La probabilidad de estar en el origen en un instante dado tiende a cero, pero despacio: la suma de las u_2n, que es el **número esperado de visitas** al origen, diverge (es como la suma de 1/√n). Un número esperado infinito de visitas obliga a que el paseo vuelva con probabilidad 1: si volviera solo con probabilidad r < 1, el número de visitas sería geométrico (capítulo 4), con media finita r/(1 − r). El paseo simple en una línea es **recurrente**: vuelve siempre, y por tanto infinitas veces.

Hay una identidad exacta que lo hace más concreto: la probabilidad de **no** haber vuelto en los primeros 2n pasos es exactamente u_2n. Con fracciones, y comparándola con una simulación que para cada paseo en cuanto vuelve:

```python
def u(pasos):
    """P(S = 0 tras un número par de pasos)."""
    return Fraction(math.comb(pasos, pasos // 2), 2 ** pasos)


def vuelta(gen, tope, dimension=1):
    """Paso en que el paseo vuelve al origen por primera vez, o None si no vuelve antes del tope."""
    posicion = [0] * dimension
    for paso in range(1, tope + 1):
        eje = gen.randrange(dimension)
        posicion[eje] += 1 if gen.getrandbits(1) else -1
        if not any(posicion):
            return paso
    return None


print([round(float(u(p)), 4) for p in (10, 100, 1000)])  # => [0.2461, 0.0796, 0.0252]
print([round(1 / math.sqrt(math.pi * p / 2), 4) for p in (10, 100, 1000)])  # => [0.2523, 0.0798, 0.0252]
vueltas = [vuelta(gen, 1000) for _ in range(4000)]
print(sum(v is not None for v in vueltas) / 4000, round(1 - float(u(1000)), 4))  # => 0.97625 0.9748
print(statistics.median(v for v in vueltas if v is not None))  # => 2
```

El 97,6 % de los paseos ha vuelto antes del paso 1000, frente al 97,48 % exacto (el error típico de 4000 paseos es 0,25 puntos). La mitad vuelve en dos pasos (ir y volver), pero los que tardan, tardan mucho: la probabilidad de no haber vuelto a los n pasos cae solo como 1/√n, y el **tiempo medio de vuelta es infinito** (la suma de n·P(primera vuelta en n) diverge, porque esa probabilidad cae como n^(−3/2)). Es la primera de varias sorpresas: un suceso seguro cuyo tiempo de espera no tiene media.

En dos dimensiones (pasos en las cuatro direcciones de una cuadrícula) u_2n cae como 1/n, cuya suma también diverge: recurrente. En tres, cae como n^(−3/2), la suma converge y el paseo puede no volver nunca. Es el **teorema de Pólya** (George Pólya, 1921), y la probabilidad de volver alguna vez en tres dimensiones es de 0,34. Con un tope de 1000 pasos:

```python
vueltas_3d = [vuelta(gen, 1000, dimension=3) for _ in range(2000)]
print(sum(v is not None for v in vueltas_3d) / 2000)  # => 0.325
```

0,325: un tercio, algo menos que 0,34 porque el tope corta las vueltas tardías (y con un error típico de 1 punto). La frase que se atribuye a Shizuo Kakutani lo resume así: un borracho siempre encuentra el camino a casa, un pájaro borracho puede perderse para siempre.

La otra sorpresa es la **ley del arcoseno**. En un juego justo de cara o cruz entre dos personas, ¿qué fracción del tiempo va ganando cada una? La intuición dice «la mitad, más o menos». El paseo dice lo contrario: lo más probable es que una de las dos vaya por delante casi todo el tiempo. La fracción del tiempo que el paseo pasa por encima de cero tiene, para n grande, la distribución F(x) = (2/π)·arcsen(√x), con la densidad en forma de U: alta en 0 y en 1, mínima en ½. Con 2000 partidas de 1000 jugadas, la probabilidad de que una de las dos personas vaya en cabeza más del 90 % del tiempo es 2·(2/π)·arcsen(√0,1) = 0,41, y la de un reparto equilibrado (entre el 40 % y el 60 %), 0,13:

```python
def fraccion_por_encima(n, gen):
    s, encima = 0, 0
    for _ in range(n):
        anterior = s
        s += 1 if gen.getrandbits(1) else -1
        encima += s > 0 or (s == 0 and anterior > 0)
    return encima / n


fracciones = [fraccion_por_encima(1000, gen) for _ in range(2000)]
extremas = sum(f <= 0.1 or f >= 0.9 for f in fracciones) / 2000
repartidas = sum(0.4 <= f <= 0.6 for f in fracciones) / 2000
teoria_extremas = 2 * (2 / math.pi) * math.asin(math.sqrt(0.1))
teoria_repartidas = (2 / math.pi) * (math.asin(math.sqrt(0.6)) - math.asin(math.sqrt(0.4)))
print(extremas, round(teoria_extremas, 3), repartidas, round(teoria_repartidas, 3))  # => 0.408 0.41 0.135 0.128
```

(Un tramo que toca el cero cuenta del lado del que viene.) Es un buen antídoto contra la tentación de ver «rachas» con significado en una serie aleatoria: una métrica que es un paseo aleatorio, como el saldo acumulado de un test A/B sin efecto real (capítulo 14), pasará largas temporadas a un lado del cero sin que eso indique nada.

## La ruina del jugador

Un jugador tiene k euros y apuesta 1 euro cada vez: gana con probabilidad p y pierde con q = 1 − p. Se retira si llega a N euros o si se arruina. ¿Con qué probabilidad llega a N? Es un paseo aleatorio con dos **barreras absorbentes**, en 0 y en N, y la misma cadena modela un búfer de N paquetes entre un productor y un consumidor que se vacía (0) o se desborda (N), o un protocolo que cuenta aciertos y fallos hasta un umbral.

Llama P_k a la probabilidad de llegar a N desde k. Tras la primera apuesta estás en k + 1 o en k − 1, y desde ahí todo empieza de nuevo (la propiedad de Markov), así que

P_k = p·P_(k+1) + q·P_(k−1),       P_0 = 0,  P_N = 1

Es una **ecuación en diferencias** lineal, la versión discreta de una ecuación diferencial de segundo orden (capítulo 6 de *Ecuaciones diferenciales*), y se resuelve igual: con P_k = r^k, la ecuación característica p·r² − r + q = 0 tiene las raíces 1 y q/p. Si p ≠ q, P_k = A + B·(q/p)^k, y las dos condiciones de contorno dan

P_k = (1 − (q/p)^k)/(1 − (q/p)^N)

Si p = q = ½, las dos raíces coinciden y la solución es lineal: P_k = k/N. Con el juego justo, tu probabilidad de doblar es tu fracción del total. Con el mismo razonamiento, la **duración** media del juego justo, D_k = 1 + ½·D_(k+1) + ½·D_(k−1) con D_0 = D_N = 0, es D_k = k·(N − k): empezando en la mitad de 10, 25 apuestas.

La ruleta europea tiene 37 casillas, 18 rojas: apostar al rojo gana con p = 18/37 = 0,486. Parece casi justo, y no lo es en absoluto cuando se juega muchas veces:

```python
def ruina(k, n, p):
    """Probabilidad de llegar a n antes que a 0 desde k, ganando cada apuesta con p."""
    q = 1 - p
    if p == q:
        return Fraction(k, n)
    r = q / p
    return (1 - r ** k) / (1 - r ** n)


def jugar(k, n, p, gen):
    apuestas = 0
    while 0 < k < n:
        k += 1 if gen.random() < p else -1
        apuestas += 1
    return k == n, apuestas


ROJO = Fraction(18, 37)
print(round(float(ruina(10, 20, ROJO)), 4), round(float(ruina(100, 200, ROJO)), 4))  # => 0.368 0.0045
partidas = [jugar(10, 20, float(ROJO), gen) for _ in range(4000)]
print(statistics.fmean(g for g, _ in partidas))  # => 0.3715
justas = [jugar(5, 10, 0.5, gen) for _ in range(4000)]
print(statistics.fmean(g for g, _ in justas), statistics.fmean(a for _, a in justas))  # => 0.50625 24.5955
```

Con 10 euros para llegar a 20, la probabilidad es 0,368 en lugar de 0,5 (la simulación da 0,372; la del juego justo, 0,506 y 24,6 apuestas de media, frente a 0,5 y 25). Con 100 para llegar a 200, 0,0045: la desventaja de un 2,7 % por apuesta, acumulada a lo largo de las miles de apuestas que dura el juego, es casi una sentencia. Por eso la banca no necesita una gran ventaja, solo jugar muchas veces; y por eso una estrategia de apuestas no cambia nada: ningún sistema de decidir cuánto apostar convierte una sucesión de juegos desfavorables en uno favorable (es un teorema de la teoría de martingalas que aquí solo se enuncia).

## Del paseo al movimiento browniano

En 1827, el botánico Robert Brown observó al microscopio que las partículas diminutas que suelta el polen en el agua se mueven sin parar, en zigzag, sin causa aparente. En 1905, Albert Einstein lo explicó: cada partícula recibe millones de choques de las moléculas del agua por segundo, y su posición hace un paseo aleatorio. Jean Perrin lo midió hacia 1908 y obtuvo de ahí el número de Avogadro, una de las pruebas definitivas de que los átomos existen. Norbert Wiener construyó en 1923 el objeto matemático, que por eso se llama también **proceso de Wiener**.

El paso al límite es una cuestión de escalas. Da un paso de tamaño Δx cada Δt. Tras un tiempo t llevas t/Δt pasos y una varianza (t/Δt)·Δx². Para que el límite Δt → 0 no se quede quieto ni explote, la varianza tiene que seguir siendo finita: **Δx² tiene que ir como Δt**, es decir, Δx = √Δt (por unidad de varianza). El **movimiento browniano estándar** W(t) es el límite, y queda definido por cuatro propiedades:

1. W(0) = 0.
2. **Incrementos independientes**: lo que pasa en intervalos que no se solapan es independiente.
3. **Incrementos normales**: W(t) − W(s) ~ N(0, t − s) para s < t (el teorema central del límite: es la suma de muchos pasos pequeños).
4. Trayectorias **continuas**.

Que el paseo escalado converja a este objeto es el **teorema de Donsker** (1951), que aquí solo se enuncia. Las consecuencias son extrañas:

- **No es derivable en ningún punto.** El incremento en un intervalo Δt es de tamaño √Δt, así que el cociente ΔW/Δt es de tamaño 1/√Δt, que explota al reducir Δt. Una trayectoria es continua pero tan rugosa a cualquier escala que no tiene tangente.
- **Es autosemejante**: W(c·t)/√c es otro movimiento browniano. Si amplías un trozo de duración 1/100 y estiras su altura por 10, tiene el mismo aspecto que el todo.
- **Su longitud es infinita**, pero la suma de los **cuadrados** de sus incrementos en [0, t] tiende exactamente a t: la variación cuadrática. Es la razón técnica de que el cálculo con ruido sea distinto del ordinario: (dW)² no es despreciable frente a dt, se comporta como dt.

```python
for n in (100, 10_000):
    incrementos = [gen.gauss(0, math.sqrt(1 / n)) for _ in range(n)]
    cuadrados = sum(d * d for d in incrementos)
    longitud = sum(abs(d) for d in incrementos)
    print(n, round(cuadrados, 2), round(longitud, 1), round(math.sqrt(2 * n / math.pi), 1))
```

```text
100 1.05 7.9 8.0
10000 1.01 80.5 79.8
```

Con 100 tramos en [0, 1], la suma de los cuadrados es 1,05 y la de los valores absolutos, 7,9; con 10.000 tramos, la de los cuadrados se acerca más a 1 y la «longitud» se ha multiplicado por 10, como √n: la media de |ΔW| es √(2Δt/π), y hay n tramos.

Einstein dio también el puente con la física: el desplazamiento de una partícula en una dirección cumple E[x²] = 2·D·t, con un **coeficiente de difusión** D = k·T/(6π·η·r) para una esfera de radio r en un líquido de viscosidad η. Para una esfera de 1 µm de diámetro en agua a 20 °C (η = 1,002 mPa·s):

```python
K = 1.380649e-23              # J/K, exacta
T_AGUA = 293.15               # K
ETA_AGUA = 1.002e-3           # Pa·s, agua a 20 °C
RADIO = 0.5e-6                # m
D = K * T_AGUA / (6 * math.pi * ETA_AGUA * RADIO)
print(f"{D:.3e} m²/s, {math.sqrt(2 * D * 1.0) * 1e6:.2f} um en 1 s")  # => 4.286e-13 m²/s, 0.93 um en 1 s
```

Algo menos de una micra por segundo en cada dirección: lo que se ve sin esfuerzo en un microscopio, y lo que Perrin midió. La difusión es lenta a escalas grandes porque crece como √t: para recorrer 1 mm, la misma esfera tardaría (10⁻³)²/(2·D) ≈ 10⁶ s, casi dos semanas.

![Tres gráficas apiladas de la misma trayectoria de movimiento browniano. Arriba, de t = 0 a 1, una curva rugosa que sube y baja sin pauta. En medio, el trozo de t = 0,4 a 0,5 ampliado diez veces en el tiempo y raíz de diez veces en la altura: igual de rugoso que el todo. Abajo, el trozo de t = 0,45 a 0,46 ampliado otra vez del mismo modo: de nuevo con el mismo aspecto. Un rectángulo en cada gráfica marca el trozo que se amplía en la siguiente.](figures/21-prob-brownian-zoom.svg "El movimiento browniano es autosemejante: cada trozo ampliado (×10 en t, ×√10 en altura) se parece al todo")

## Ecuaciones con ruido: Euler-Maruyama

Una ecuación diferencial con un término de ruido blanco se escribe, para evitar la derivada de W que no existe, con incrementos:

dX = f(X)·dt + g·dW

Se lee: en un intervalo dt, X cambia lo que dice la parte determinista, f(X)·dt, más un incremento de ruido de varianza g²·dt. Es una **ecuación diferencial estocástica**. El método de Euler del capítulo 5 de *Ecuaciones diferenciales* se generaliza de la manera obvia, con un cuidado: el incremento de W en un paso Δt es una normal de varianza Δt, así que se sortea como √Δt·Z con Z ~ N(0, 1). Es el método de **Euler-Maruyama**:

X_(n+1) = X_n + f(X_n)·Δt + g·√Δt·Z_n

El error típico al programarlo es escribir g·Δt·Z en lugar de g·√Δt·Z. Con ese error, la parte aleatoria se hace proporcionalmente más pequeña al reducir el paso, y la solución converge a la ecuación **sin ruido**: el ruido desaparece al «mejorar» la precisión, justo al revés de lo que debería.

El ejemplo es el RC del capítulo 19 visto desde dentro. La resistencia tiene un ruido térmico de corriente de densidad unilateral 4kT/R, bilateral 2kT/R, en paralelo con el condensador:

C·dv = −(v/R)·dt + √(2kT/R)·dW,       es decir,       dv = −v/(RC)·dt + (√(2kT/R)/C)·dW

Aquí la densidad que va en la ecuación es la **bilateral**: un ruido blanco de densidad bilateral S tiene, integrado en un tiempo dt, una varianza S·dt, que es la del incremento g²·dt (otra vez el factor dos del capítulo 18). Es el **proceso de Ornstein-Uhlenbeck**: una vuelta a cero con constante de tiempo RC más un empujón aleatorio. Su varianza en régimen sale de igualar lo que el ruido mete con lo que la descarga saca: d(E[v²])/dt = −2·E[v²]/(RC) + g² = 0, así que E[v²] = g²·RC/2 = (2kT/(R·C²))·RC/2 = **kT/C**. El mismo resultado que con densidades espectrales, por un camino completamente distinto.

Euler-Maruyama no lo da exacto. La recurrencia v_(n+1) = (1 − Δt/RC)·v_n + g·√Δt·Z_n es un AR(1) (capítulo 17) con a = 1 − Δt/RC, cuya varianza estacionaria es g²·Δt/(1 − a²) = (kT/C)/(1 − Δt/(2RC)): el método **sobrestima** el ruido en un factor que solo se va con pasos pequeños.

```python
T = 300.0
R_RC, C_RC = 10e3, 1e-12
TAU = R_RC * C_RC
G = math.sqrt(2 * K * T / R_RC) / C_RC
KTC = K * T / C_RC


def euler_maruyama(n, paso, gen, v0, raiz=True):
    """n pasos de dv = −v/TAU·dt + G·dW; con raiz=False, el error típico (Δt en lugar de √Δt)."""
    escala = math.sqrt(paso) if raiz else paso
    v, salida = v0, []
    for _ in range(n):
        v += -v / TAU * paso + G * escala * gen.gauss(0, 1)
        salida.append(v)
    return salida


for divisor in (2, 10):
    paso = TAU / divisor
    v = euler_maruyama(100_000, paso, gen, gen.gauss(0, math.sqrt(KTC)))
    print(divisor, round(statistics.pvariance(v) / KTC, 3), round(1 / (1 - paso / (2 * TAU)), 3))
for divisor in (10, 100):
    v = euler_maruyama(20_000, TAU / divisor, gen, 0.0, raiz=False)
    print(divisor, f"{statistics.pvariance(v[1000:]) / KTC:.1e}")
```

```text
2 1.337 1.333
10 1.039 1.053
10 1.0e-09
100 8.8e-11
```

Con un paso de RC/2, la varianza sale un 34 % alta, lo que predice la fórmula; con RC/10, un 3,9 %, frente al 5,3 % de la fórmula (100.000 pasos con a = 0,9 valen como unos 5000 independientes, y la varianza estimada tiene un error de un 2 %). Con el error de Δt en lugar de √Δt, la varianza es mil millones de veces menor y se divide entre diez cada vez que el paso se divide entre diez: el ruido desaparece al refinar. Para el Ornstein-Uhlenbeck hay una discretización exacta, la que usó el capítulo 19: a = e^(−Δt/RC) y la varianza del ruido de cada paso elegida para que la estacionaria sea justo kT/C. Cuando la ecuación no es lineal no la hay, y se usa Euler-Maruyama o algún refinamiento.

Sobre la precisión: Euler-Maruyama tiene **orden fuerte** ½ en general (el error de cada trayectoria baja como √Δt) y orden 1 cuando g no depende de X, como aquí; y **orden débil** 1 (el error de las medias y varianzas baja como Δt, que es lo que ha medido la simulación). El paso adaptativo del capítulo 15 de *Ecuaciones diferenciales* no se puede aplicar tal cual: rechazar un paso y repetirlo con otro más corto exige subdividir el mismo incremento de ruido que ya se había sorteado (con un **puente browniano**), no sortear uno nuevo, o la estadística sale sesgada.

![Gráfica de tres trayectorias del proceso de Ornstein-Uhlenbeck, la tensión de ruido en un condensador de 1 pF con una resistencia de 10 kΩ, durante 100 constantes de tiempo (1 µs), en microvoltios. Las trayectorias oscilan irregularmente alrededor de cero, sin alejarse como un paseo aleatorio: unas dos terceras partes del tiempo dentro de una banda sombreada entre −64 y +64 µV, más y menos raíz de kT/C, y casi siempre dentro de una banda más clara de más y menos 3 veces ese valor (193 µV). A la derecha, el histograma de 100.000 valores de una trayectoria larga, con la densidad normal de σ = 64,4 µV superpuesta.](figures/21-prob-ou-rc.svg "El ruido en el condensador de un RC: un paseo que vuelve a cero, con σ = √(kT/C)")

## Difusión y la ecuación del calor

Suelta muchos caminantes en el mismo sitio y deja que cada uno haga su paseo. ¿Cómo evoluciona la **densidad** p(x, t) de caminantes? En la red con pasos Δx cada Δt, un caminante está en x en el instante t + Δt si en t estaba en x − Δx y saltó a la derecha, o en x + Δx y saltó a la izquierda:

p(x, t + Δt) = ½·p(x − Δx, t) + ½·p(x + Δx, t)

Desarrolla con Taylor (capítulo 18 de *Cálculo*): a la izquierda, p + Δt·∂p/∂t; a la derecha, los términos de primer orden en Δx se anulan entre sí y queda p + ½·Δx²·∂²p/∂x². Dividiendo entre Δt:

∂p/∂t = D·∂²p/∂x²,       D = Δx²/(2·Δt)

Es la **ecuación del calor** del capítulo 20 de *Ecuaciones diferenciales*, con la difusividad en el papel de D. Y no es una analogía: el calor en un sólido es energía de vibración que pasa de un átomo a otro sin dirección preferida, una difusión, y la ley de Fourier es la descripción macroscópica de muchos paseos. La solución que empieza con todos los caminantes en x = 0 es la normal de varianza 2·D·t, que es lo que da el teorema central del límite para la posición de cada uno: la ecuación del calor dice, con derivadas, lo mismo que el paseo con probabilidades.

Las condiciones de contorno también se traducen. Un extremo a temperatura fija cero es una **barrera absorbente**: el caminante que llega se sale (la ruina del jugador). Un extremo aislado es una barrera reflectante. Así que la aleta del capítulo 20 de *Ecuaciones diferenciales* enfriándose por sus dos extremos es lo mismo que caminantes repartidos por una barra con los extremos absorbentes, y la fracción de supervivientes debería seguir el decaimiento del primer modo, (8/π²)·e^(−π²·D·t/L²). En una red de 40 tramos (D = ½ en unidades de tramos y pasos):

```python
TRAMOS = 40
vidas = []
for _ in range(4000):
    x, pasos = gen.randrange(1, TRAMOS), 0
    while 0 < x < TRAMOS:
        x += 1 if gen.getrandbits(1) else -1
        pasos += 1
    vidas.append(pasos)

for t in (200, 400, 800):
    supervivientes = sum(v > t for v in vidas) / 4000
    modo = 8 / math.pi ** 2 * math.exp(-math.pi ** 2 * 0.5 * t / TRAMOS ** 2)
    print(t, supervivientes, round(modo, 3))
print(round(statistics.fmean(vidas)), round((TRAMOS ** 2 + TRAMOS) / 6))  # => 277 273
```

```text
200 0.46575 0.437
400 0.24925 0.236
800 0.0665 0.069
```

La fracción de caminantes que siguen en la barra decae como el primer modo de la ecuación del calor (con t = 200 aún pesan los modos superiores, que decaen más deprisa; con 800, solo queda el primero). La vida media de un caminante es la duración de la ruina del jugador, k·(N − k), promediada sobre los puntos de salida k = 1…N − 1: (N² + N)/6 = 273 pasos, frente a los 277 de la simulación (las vidas se dispersan mucho, y el error típico de la media es de unos 3 pasos).

![Tres gráficas apiladas, con el mismo eje horizontal de posiciones de −70 a 70, de la densidad de 20.000 caminantes que salen de x = 0, en tres instantes: 25, 100 y 400 pasos. Cada una es un histograma de barras y una curva normal superpuesta de varianza igual al número de pasos (2·D·t con D = ½): la de 25 pasos, estrecha y alta, con un máximo cerca de 0,08; la de 100, el doble de ancha y la mitad de alta; la de 400, el doble de ancha otra vez. Las barras siguen a las curvas en los tres instantes.](figures/21-prob-diffusion.svg "La densidad de caminantes es la solución de la ecuación del calor: una normal que se ensancha como √t")

## Con el ordenador: temperaturas con paseos aleatorios

La equivalencia funciona también al revés: un problema de calor se puede resolver con paseos aleatorios. En régimen estacionario, la temperatura de una placa cumple la ecuación de Laplace (capítulo 22 de *Ecuaciones diferenciales*), y en una rejilla eso dice que cada punto vale la media de sus cuatro vecinos. Un caminante que sale de un punto y anda al azar hasta tocar el borde cumple la misma regla: el valor esperado de la temperatura del borde donde acaba, visto desde un punto, es la media de los valores esperados desde sus cuatro vecinos. Y en el borde, el caminante acaba ahí mismo. Las dos cosas cumplen la misma ecuación con las mismas condiciones de contorno, así que coinciden: **la temperatura en un punto es el valor medio del borde en el que acaba un paseo que sale de él** (Kakutani, 1944).

La placa: un cuadrado de 20 × 20 tramos con el lado de arriba a 100 °C y los otros tres a 0 °C. En el centro, la respuesta exacta es 25 °C sin hacer ninguna cuenta: si pones a 100 °C los cuatro lados de uno en uno y sumas las cuatro soluciones (la ecuación es lineal), tienes la placa con todo el borde a 100 °C, que vale 100 en todas partes; por simetría, las cuatro contribuciones al centro son iguales. Para otro punto, la referencia es la relajación de Gauss-Seidel:

```python
LADO = 20


def temperatura_borde(i, j):
    return 100.0 if j == LADO else 0.0


def paseo_hasta_el_borde(i, j, gen):
    while 0 < i < LADO and 0 < j < LADO:
        direccion = gen.getrandbits(2)
        if direccion == 0:
            i += 1
        elif direccion == 1:
            i -= 1
        elif direccion == 2:
            j += 1
        else:
            j -= 1
    return temperatura_borde(i, j)


def gauss_seidel(iteraciones):
    u = [[temperatura_borde(i, j) if i in (0, LADO) or j in (0, LADO) else 0.0
          for j in range(LADO + 1)] for i in range(LADO + 1)]
    for _ in range(iteraciones):
        for i in range(1, LADO):
            for j in range(1, LADO):
                u[i][j] = (u[i + 1][j] + u[i - 1][j] + u[i][j + 1] + u[i][j - 1]) / 4
    return u


placa = gauss_seidel(500)
for punto in ((10, 10), (5, 15)):
    muestras = [paseo_hasta_el_borde(*punto, gen) for _ in range(10_000)]
    media = statistics.fmean(muestras)
    error = statistics.stdev(muestras) / math.sqrt(len(muestras))
    print(punto, round(media, 1), round(error, 1), round(placa[punto[0]][punto[1]], 2))
```

```text
(10, 10) 25.2 0.4 25.0
(5, 15) 43.2 0.5 43.19
```

Los dos puntos caen dentro de dos errores típicos de la solución por relajación (el centro, de los 25 exactos), con 10.000 paseos y un error de medio grado. Comparado con la relajación es un método lento para la placa entera, pero tiene dos virtudes que lo hacen útil en la práctica: calcula **un solo punto** sin resolver todos los demás, y no necesita una malla del interior, solo saber cuándo se ha llegado al borde. Por eso se usa en geometrías complicadas en tres dimensiones; algunos programas que calculan las capacidades parásitas entre las pistas de un circuito integrado usan paseos aleatorios de este tipo, porque la ecuación del potencial eléctrico en un dieléctrico homogéneo es la misma de Laplace. El precio es el de todo Monte Carlo (capítulo 11): el error baja como 1/√N, y para una cifra más hacen falta cien veces más paseos.

## Resumen

- El **paseo aleatorio simple** tiene media 0 y varianza n: se aleja como √n, con una distancia media √(2n/π). Es una cadena de Markov.
- En una y dos dimensiones es **recurrente** (vuelve siempre, infinitas veces), pero el tiempo medio de vuelta es infinito; en tres dimensiones vuelve con probabilidad 0,34 (Pólya). La **ley del arcoseno**: en un juego justo, lo típico es que uno vaya en cabeza casi todo el tiempo.
- **Ruina del jugador**: con barreras en 0 y N, P_k = k/N si el juego es justo y (1 − (q/p)^k)/(1 − (q/p)^N) si no; duración k·(N − k). Una desventaja pequeña repetida es casi segura ruina.
- El **movimiento browniano** es el límite del paseo con Δx = √Δt: incrementos independientes N(0, t − s), trayectorias continuas, sin derivada en ningún punto, autosemejantes y con variación cuadrática t.
- **Euler-Maruyama**: X += f·Δt + g·√Δt·Z (√Δt, no Δt). El RC con el ruido de su resistencia es un **Ornstein-Uhlenbeck** con varianza kT/C; el método la sobrestima en 1/(1 − Δt/(2RC)).
- La densidad de muchos caminantes cumple la **ecuación del calor** con D = Δx²/(2Δt); temperatura fija es una barrera absorbente. Al revés, un paseo hasta el borde resuelve la ecuación de Laplace en un punto.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un paseo aleatorio con pasos de ±1 y probabilidad p = 0,6 de subir. ¿Cuánto vale E[S_n] y Var(S_n)? ¿Sigue siendo la distancia típica √n?</summary>

Cada paso tiene media p − q = 0,2 y varianza E[X²] − 0,2² = 1 − 0,04 = 0,96. Así que E[S_n] = 0,2·n y Var(S_n) = 0,96·n. La **deriva** crece como n y la dispersión alrededor de ella como √n: para n grande, la deriva domina. Con 10.000 pasos, la posición es 2000 ± 98; la incertidumbre relativa baja como 1/√n. Es la misma estructura que una medida con un sesgo sistemático y ruido: el ruido se promedia, el sesgo no.

```python
finales = [sum(1 if gen.random() < 0.6 else -1 for _ in range(10_000)) for _ in range(500)]
print(round(statistics.fmean(finales)), round(statistics.stdev(finales)), round(math.sqrt(0.96 * 10_000)))  # => 2003 97 98
```
</details>

<details class="ej" markdown="1">
<summary>2. Un búfer de un reproductor de vídeo tiene sitio para 20 bloques y empieza con 10. En cada intervalo llega un bloque con probabilidad 0,5 y se consume uno con probabilidad 0,5 (nunca las dos cosas a la vez). ¿Qué probabilidad hay de que se vacíe antes de llenarse, y cuántos intervalos dura de media hasta uno de los dos? ¿Y si la red entrega con probabilidad 0,52?</summary>

Es la ruina del jugador con k = 10, N = 20. Con p = 0,5, vaciarse antes de llenarse tiene probabilidad 1 − 10/20 = 0,5, y la duración media es 10·10 = 100 intervalos. Con p = 0,52:

```python
p_lleno = ruina(10, 20, Fraction(52, 100))
print(round(1 - float(p_lleno), 3))  # => 0.31
```

Un 4 % más de caudal que de consumo baja la probabilidad de vaciarse de 0,5 a 0,31. La moraleja para dimensionar: lo que decide el riesgo es la relación entre la deriva (p − q, el exceso de caudal) y el tamaño del búfer; con deriva nula, solo un búfer mayor reduce las interrupciones, y lo hace despacio (con k = N/2, la probabilidad sigue siendo ½, solo tarda más). El simulador de colas del capítulo 22 trata el caso con llegadas y servicios continuos en el tiempo.
</details>

<details class="ej" markdown="1">
<summary>3. Un giróscopo MEMS mide una velocidad de giro con un ruido blanco de 0,01 °/s eficaces por muestra a 100 Hz. Integrando para obtener el ángulo, ¿cuánto se desvía el ángulo al cabo de 1 minuto y de 1 hora, si el giróscopo no tuviera ningún otro error?</summary>

Integrar es sumar: el ángulo es Σ ω_k·Δt, un paseo aleatorio con pasos de desviación 0,01·0,01 = 10⁻⁴ grados. Tras n muestras, la desviación es 10⁻⁴·√n. En 1 minuto, n = 6000; en 1 hora, 360.000:

```python
for segundos in (60, 3600):
    print(segundos, round(1e-4 * math.sqrt(100 * segundos), 4))
```

```text
60 0.0077
3600 0.06
```

0,008° en un minuto y 0,06° en una hora: crece como √t. Es el **paseo aleatorio angular** (*angle random walk*), una de las cifras de las hojas de datos de los giróscopos, que se da en °/√h justamente porque crece con la raíz del tiempo; aquí, 0,06 °/√h. En la práctica manda otra cosa: la deriva del **sesgo**, que también es un paseo aleatorio pero sobre la velocidad, y al integrarla da un ángulo que crece como t^(3/2). Es el mínimo de la desviación de Allan del capítulo 19, y la razón por la que la navegación inercial necesita corregirse con otra medida (un GPS, un magnetómetro): el filtro de Kalman del capítulo 24.
</details>
