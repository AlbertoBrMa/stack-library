# El proceso de Poisson y las colas

Un servicio web recibe de media 80 peticiones por segundo y tarda de media 10 ms en atender cada una. Echa la cuenta del jefe de proyecto: 80 por 10 ms son 800 ms de trabajo por segundo, el servidor está ocupado un 80 % del tiempo y le sobra un 20 %. ¿Cuánto tarda una petición? La respuesta intuitiva es «10 ms, quizá un poco más». La respuesta del modelo que vas a construir en este capítulo es **50 ms de media**, cinco veces más, y un percentil 99 de 230 ms. Si el tráfico sube un 19 %, hasta 95 peticiones por segundo, la media pasa a 200 ms. No es un fallo del servidor: es lo que hace el azar cuando las peticiones llegan cuando quieren.

Vas a ver el **proceso de Poisson**, el modelo de llegadas más sencillo que tiene sentido; la cola **M/M/1** como una cadena de Markov de tiempo continuo (la pariente de las del capítulo 18 de *Álgebra lineal*); la **ley de Little**, que vale para casi cualquier sistema; por qué a un 95 % de ocupación todo explota, y la **M/M/c**, con varios servidores, como adelanto del simulador del capítulo 22. El servidor de referencia del libro es el de arriba: llegadas de Poisson con λ = 80 por segundo y servicio exponencial de 10 ms de media (μ = 100 por segundo), ρ = λ/μ = 0,8.

## Llegadas al azar

¿Qué quiere decir que las peticiones «llegan al azar»? Miles de usuarios que deciden cada uno por su cuenta cuándo pulsar. Un modelo que recoge esa idea parte el tiempo en rendijas muy cortas, de longitud Δt, y supone tres cosas:

1. En cada rendija llega una petición con probabilidad λ·Δt, proporcional a su longitud.
2. La probabilidad de que lleguen dos en la misma rendija es despreciable frente a λ·Δt cuando Δt es pequeño.
3. Lo que pasa en una rendija es independiente de lo que pasa en las demás.

Con Δt = 0,1 ms, un segundo son 10.000 rendijas y cada una tiene una probabilidad de 80/10.000 = 0,008 de traer una petición. El número de peticiones en un segundo es entonces una binomial de n = 10.000 y p = 0,008, y el capítulo 4 enseñó que, con n grande y p pequeño, la binomial se parece a una Poisson de media n·p = 80. Simúlalo: mil segundos, contando llegadas rendija a rendija:

```python
import bisect
import math
import random
from collections import Counter

LAMBDA, MU = 80.0, 100.0          # el servidor de referencia: peticiones por segundo y servicio
azar = random.Random(2026)

RENDIJAS = 10_000                 # rendijas de 0,1 ms en un segundo
p = LAMBDA / RENDIJAS
cuentas = [sum(azar.random() < p for _ in range(RENDIJAS)) for _ in range(1000)]
media = sum(cuentas) / len(cuentas)
varianza = sum((c - media) ** 2 for c in cuentas) / (len(cuentas) - 1)
print(round(media, 2), round(varianza, 2))  # => 80.07 78.59
```

La media sale 80,07 y la varianza 78,59: en una Poisson las dos son iguales (capítulo 4), y en mil segundos el error típico de la media es √(80/1000) ≈ 0,28, así que la diferencia con 80 es ruido. En un segundo concreto no llegan 80 peticiones: llegan 80 ± 9 (σ = √80 ≈ 8,9), y uno de cada veinte segundos trae 95 o más.

**Definición.** Un **proceso de Poisson** de tasa λ es un proceso de llegadas N(t) (el número de llegadas hasta el instante t) que cumple: N(0) = 0; los números de llegadas en intervalos disjuntos son independientes, y el número de llegadas en cualquier intervalo de longitud t sigue una Poisson de media λ·t. Las rendijas son una forma de construirlo; el límite Δt → 0 de la simulación es exactamente este proceso. En el lenguaje del capítulo 17, es un proceso de incrementos independientes y estacionarios.

![Dos franjas horizontales de un cuarto de segundo, de 0 a 250 ms. En la de arriba, rotulada «Poisson, 80 por segundo», veintiuna marcas verticales azules colocadas al azar: hay parejas y tríos casi juntos (tres entre 44 y 49 ms, dos hacia 178 ms) y huecos de más de 20 ms sin ninguna. En la de abajo, rotulada «periódico, cada 12,5 ms», veinte marcas amarillas igual de separadas. Debajo, una gráfica del número de llegadas N(t) frente al tiempo, de 0 a 250 ms y de 0 a 25 llegadas: la escalera azul de las llegadas de Poisson, que sube de uno en uno en cada marca y termina en 21, va casi siempre una o dos llegadas por encima de la recta gris discontinua λ·t, que llega a 20 en 250 ms, y la cruza un par de veces](figures/20-prob-arrivals.svg "Las mismas 80 llegadas por segundo, al azar y a intervalos fijos: el azar forma grupos y huecos")

## El tiempo entre llegadas es exponencial

Al servidor le importa más el **hueco** entre una petición y la siguiente que el número de peticiones por segundo. Llama T al tiempo desde una llegada hasta la siguiente. Que T sea mayor que t es lo mismo que no llegue nada en un intervalo de longitud t, y eso, en una Poisson de media λ·t, tiene probabilidad p(0) = e^(−λ·t):

P(T > t) = e^(−λ·t)

Es la función de supervivencia de la exponencial de tasa λ (capítulo 5): el tiempo entre llegadas es **exponencial**, con media 1/λ = 12,5 ms y desviación típica también 1/λ. Y al revés: si los huecos son exponenciales independientes con tasa λ, las llegadas forman un proceso de Poisson de tasa λ. Este es el teorema que justifica la forma práctica de simular un proceso de Poisson: sumar huecos exponenciales. `random.expovariate(λ)` los genera con la transformada inversa del capítulo 6, −ln(1 − U)/λ con U uniforme:

```python
huecos = [azar.expovariate(LAMBDA) for _ in range(100_000)]
m = sum(huecos) / len(huecos)
s = math.sqrt(sum((h - m) ** 2 for h in huecos) / (len(huecos) - 1))
print(round(m * 1000, 2), round(s * 1000, 2))  # => 12.49 12.51
for t in (0.005, 0.0125, 0.025, 0.05):
    print(t, round(sum(h > t for h in huecos) / len(huecos), 4), round(math.exp(-LAMBDA * t), 4))
```

```text
0.005 0.6699 0.6703
0.0125 0.367 0.3679
0.025 0.1352 0.1353
0.05 0.0187 0.0183
```

Media y desviación típica, 12,49 y 12,51 ms (el error típico de la media de cien mil huecos es 12,5/√100.000 ≈ 0,04 ms), y la fracción de huecos más largos que t sigue a e^(−λ·t). Un tercio de los huecos dura menos de 5 ms, la mitad del servicio medio: las peticiones llegan **en grupos**, y es ahí donde se forma la cola.

### Sin memoria, y una paradoja

La exponencial **no tiene memoria** (capítulo 5, y capítulo 2 de *Fiabilidad y reparación*): si llevas 10 ms esperando la siguiente petición, lo que te queda sigue siendo exponencial de media 12,5 ms. P(T > s + t | T > s) = e^(−λ(s+t))/e^(−λs) = e^(−λt). Lo puedes ver en los huecos simulados: a los que pasan de 10 ms, quítales esos 10 ms, y lo que queda tiene la misma media que todos (el cálculo va en el bloque siguiente).

Y una paradoja que conviene haber visto una vez. Llegas a la parada en un instante al azar y los autobuses pasan como un proceso de Poisson con una media de 12,5 min entre uno y otro. ¿Cuánto mide, de media, el hueco entre autobuses en el que has caído? No 12,5: **25**.

```python
largos = [h - 0.010 for h in huecos if h > 0.010]
print(len(largos), round(sum(largos) / len(largos) * 1000, 2))  # => 44892 12.5

llegadas = []
t = 0.0
for h in huecos:
    t += h
    llegadas.append(t)
inspeccion = []
for _ in range(20_000):
    instante = azar.uniform(0, llegadas[-2])
    k = bisect.bisect(llegadas, instante)
    inspeccion.append(llegadas[k] - (llegadas[k - 1] if k else 0.0))
print(round(sum(inspeccion) / len(inspeccion) * 1000, 1))  # => 25.1
```

Un instante al azar cae más a menudo en los huecos largos, que ocupan más tiempo: es la **paradoja de la inspección**. Lo que queda hasta el siguiente autobús es exponencial de media 12,5 (falta de memoria), y lo que ha pasado desde el anterior, también: en total, 25. El mismo sesgo aparece al medir la duración de las conexiones «abiertas ahora»: salen más largas que la media de todas.

## Juntar flujos y quedarse con una parte

Un servicio recibe peticiones de dos clientes, uno a 50 por segundo y otro a 30, cada uno un proceso de Poisson independiente. En cada rendija llega alguna con probabilidad 50·Δt + 30·Δt (las dos a la vez es del orden de Δt², despreciable), y las rendijas siguen siendo independientes: la **superposición** de procesos de Poisson independientes es un proceso de Poisson con la suma de las tasas.

La operación contraria: si un 25 % de las peticiones fallan (o aciertan en la caché), cada una por su cuenta, las que fallan forman un proceso de Poisson de tasa 20 por segundo y las demás otro de 60, **independiente** del primero. Es el **adelgazamiento** (*thinning*): una rendija trae un fallo con probabilidad 80·Δt·0,25.

Una forma rápida de comprobar si unas llegadas se parecen a Poisson es el **índice de dispersión**: la varianza del número de llegadas por ventana dividida entre su media. En una Poisson vale 1; mayor que 1 indica ráfagas, y menor que 1, regularidad:

```python
def proceso(tasa, duracion, azar):
    t, tiempos = 0.0, []
    while True:
        t += azar.expovariate(tasa)
        if t > duracion:
            return tiempos
        tiempos.append(t)


def dispersion(tiempos, duracion, ventana=1.0):
    por_ventana = Counter(int(t / ventana) for t in tiempos)
    n = [por_ventana.get(k, 0) for k in range(int(duracion / ventana))]
    m = sum(n) / len(n)
    v = sum((x - m) ** 2 for x in n) / (len(n) - 1)
    return round(m, 2), round(v / m, 3)


juntos = sorted(proceso(50, 1000, azar) + proceso(30, 1000, azar))
print(dispersion(juntos, 1000))  # => (80.15, 1.072)
fallos = [t for t in juntos if azar.random() < 0.25]
print(dispersion(fallos, 1000))  # => (20.08, 1.013)


def periodico(periodo, fase, duracion):
    return [fase + k * periodo for k in range(int((duracion - fase) / periodo))]


regulares = sorted(periodico(1 / 50, 0.003, 1000) + periodico(1 / 30, 0.011, 1000))
print(dispersion(regulares, 1000))  # => (80.0, 0.0)
```

Los dos primeros dan índices de 1,072 y 1,013, compatibles con 1 (el error típico con mil ventanas es de unos √(2/1000) ≈ 0,045). El tercero es el contraejemplo: dos flujos **periódicos** juntos también dan 80 por segundo, pero con índice 0: siempre llegan exactamente 80 en cada segundo. La superposición no convierte cualquier cosa en Poisson. Lo que sí vale (el teorema de Palm-Khintchine, que aquí solo se enuncia) es que la superposición de **muchos** flujos independientes, cada uno con una parte pequeña del total, se parece cada vez más a un proceso de Poisson: por eso el modelo funciona para miles de usuarios que no se conocen, y falla cuando se coordinan (un cron que lanza mil tareas en punto, una notificación que hace que todos abran la aplicación a la vez, los reintentos tras un error). El proceso de Poisson es el punto de partida, no la última palabra.

## La cola M/M/1 como cadena de Markov

Ya hay llegadas. Ahora el servidor: atiende las peticiones de una en una, en orden de llegada (FIFO), y cada servicio dura un tiempo exponencial de media 1/μ = 10 ms, independiente de todo lo demás. Es la cola **M/M/1** en la notación de Kendall: llegadas sin memoria (M, de Markov), servicio sin memoria (M) y un servidor. El servicio exponencial es la hipótesis más dudosa, y el capítulo 22 la quitará; aquí permite resolverlo todo con lápiz.

El estado del sistema es un solo número: n, cuántas peticiones hay dentro, contando la que se está atendiendo. Con los dos tiempos sin memoria, el futuro solo depende de n, no de cuánto lleva atendiéndose la actual ni de cuándo llegó la última. En una rendija de longitud Δt:

- de n se pasa a n + 1 con probabilidad λ·Δt (llega una);
- de n ≥ 1 se pasa a n − 1 con probabilidad μ·Δt (termina la que se atiende);
- y en otro caso, se sigue en n.

Es una **cadena de Markov** como las del capítulo 18 de *Álgebra lineal*, con matriz de transición P = I + Q·Δt (por columnas), donde Q es la **matriz de tasas**: λ y μ fuera de la diagonal y, en la diagonal, menos lo que sale de cada estado. Cuando Δt → 0 la cadena pasa a ser de **tiempo continuo**, y las probabilidades evolucionan con la EDO lineal p′(t) = Q·p(t). Con Δt = 1 ms y la cadena cortada en 40 estados (la probabilidad de pasar de 40 es de 0,8⁴⁰ ≈ 10⁻⁴), se puede ver cómo se llena desde vacía:

![Diagrama de estados de la cola M/M/1: una fila de círculos con los números 0, 1, 2, 3 y unos puntos suspensivos que indican que sigue. De cada estado al siguiente, una flecha azul por arriba rotulada λ, la llegada de una petición; de cada estado al anterior, una flecha amarilla por abajo rotulada μ, el final de un servicio. Del 0 no sale ninguna flecha hacia la izquierda.](figures/20-prob-mm1-chain.svg "La M/M/1: el número de peticiones sube con las llegadas y baja con los servicios")

```python
ESTADOS, DT = 40, 1e-3
p = [1.0] + [0.0] * (ESTADOS - 1)                 # empieza vacía
for paso in range(1, 10_001):
    nuevo = [0.0] * ESTADOS
    for n, pn in enumerate(p):
        sube = LAMBDA * DT if n < ESTADOS - 1 else 0.0
        baja = MU * DT if n > 0 else 0.0
        nuevo[n] += pn * (1 - sube - baja)
        if sube:
            nuevo[n + 1] += pn * sube
        if baja:
            nuevo[n - 1] += pn * baja
    p = nuevo
    if paso in (100, 1000, 10_000):
        print(paso * DT, [round(x, 3) for x in p[:4]], round(sum(n * x for n, x in enumerate(p)), 2))
```

```text
0.1 [0.286, 0.221, 0.165, 0.118] 2.03
1.0 [0.204, 0.163, 0.13, 0.104] 3.79
10.0 [0.2, 0.16, 0.128, 0.102] 3.99
```

Una décima de segundo después de arrancar, la cola tiene de media 2,03 peticiones; al segundo, 3,79; a los diez segundos ya no cambia: 0,2 de probabilidad de estar vacía, 0,16 de tener una, 0,128 de tener dos, y 3,99 de media (4 sin el corte en 40 estados). Es el **reparto estacionario**, el autovector de autovalor 1 de P (capítulo 18 de *Álgebra lineal*), o lo que es lo mismo, la solución de Q·p = 0. Y en esta cadena se puede escribir sin resolver ningún sistema.

### Las ecuaciones de balance

En el estado estacionario, el flujo de probabilidad que cruza cualquier corte entre n y n + 1 tiene que ser el mismo en los dos sentidos: si no, la probabilidad se acumularía a un lado. Hacia arriba se cruza desde n, con tasa λ; hacia abajo, desde n + 1, con tasa μ:

λ·p(n) = μ·p(n + 1)  →  p(n + 1) = ρ·p(n)  →  p(n) = ρⁿ·p(0)

Sumando todas, p(0)·(1 + ρ + ρ² + …) = p(0)/(1 − ρ) = 1, que solo tiene solución si **ρ < 1** (la serie geométrica del capítulo 17 de *Cálculo* converge): con ρ ≥ 1 llegan más peticiones de las que el servidor puede despachar y la cola crece sin límite. Con ρ < 1:

p(n) = (1 − ρ)·ρⁿ

El número de peticiones en el sistema es geométrico. La probabilidad de encontrarlo vacío es 1 − ρ = 0,2 (la fracción de tiempo libre, como decía la cuenta del jefe) y la de encontrar 10 o más, ρ¹⁰ = 0,107: una de cada diez veces hay una cola de diez. La media de una geométrica así es

L = ρ/(1 − ρ) = 4  (en el sistema)  y  Lq = L − ρ = ρ²/(1 − ρ) = 3,2  (esperando)

donde ρ, la probabilidad de que el servidor esté ocupado, es el número medio de peticiones en servicio. El mismo razonamiento de cortes vale para cualquier cadena en la que solo se suba o baje de uno en uno (un proceso de **nacimiento y muerte**), con tasas que dependan del estado: p(n + 1) = p(n)·λ_n/μ_(n+1). Programado, sirve para todas las colas de este capítulo:

```python
def nacimiento_muerte(subida, bajada, estados):
    """Reparto estacionario de un proceso de nacimiento y muerte cortado en `estados` estados."""
    p = [1.0]
    for n in range(1, estados):
        p.append(p[-1] * subida(n - 1) / bajada(n))
    total = sum(p)
    return [x / total for x in p]


RHO = LAMBDA / MU
p = nacimiento_muerte(lambda n: LAMBDA, lambda n: MU, 200)
print([round(x, 4) for x in p[:4]], [round((1 - RHO) * RHO**n, 4) for n in range(4)])  # => [0.2, 0.16, 0.128, 0.1024] [0.2, 0.16, 0.128, 0.1024]
L = sum(n * x for n, x in enumerate(p))
print(round(L, 4), round(L - RHO, 4))  # => 4.0 3.2
```

## La ley de Little

Hay cuatro peticiones de media en el sistema. ¿Cuánto tiempo pasa cada una dentro? Lo dice la **ley de Little**:

L = λ·W

el número medio en el sistema es la tasa de llegadas por el tiempo medio dentro. Con L = 4 y λ = 80, **W = 50 ms**, y para la cola sin el servicio, Wq = Lq/λ = 40 ms. De los 50 ms que tarda una petición, 40 son de espera.

**Teorema (Little, 1961).** En un sistema en el que entran y salen clientes, si existen la tasa media de llegadas λ, el tiempo medio en el sistema W y el número medio en el sistema L, como límites de medias a lo largo del tiempo, entonces L = λ·W. No hace falta ninguna hipótesis sobre el reparto de las llegadas, ni de los servicios, ni sobre el orden en que se atienden.

La idea de la prueba cabe en un dibujo. Pinta N(t), el número de clientes dentro, frente al tiempo. El área bajo la curva hasta un instante T se puede contar de dos formas: por columnas, es ∫N(t) dt = L·T (la media de N por el tiempo); por filas, cada cliente aporta una franja de altura 1 y de longitud igual a su tiempo dentro, así que el área es la suma de los tiempos de todos los que han pasado, unos λ·T clientes por W cada uno. Igualando, L·T ≈ λ·T·W. Las franjas a medias del principio y del final se vuelven despreciables al dividir entre T. Por eso la ley sirve igual para un pool de conexiones (capítulo 25 de *SQLAlchemy y Pydantic*) o las peticiones en vuelo de un SSD (capítulo 21 de *Cómo funciona un ordenador*).

Compruébalo con una simulación de la cola. Con llegadas en los instantes A_k y servicios S_k, la salida del cliente k es D_k = max(A_k, D_(k−1)) + S_k: empieza cuando llega o cuando acaba el anterior, lo que pase más tarde. Es la **recursión de Lindley**, y basta para una cola FIFO con un servidor. Diez simulaciones independientes de 20.000 peticiones dan una media con su error típico:

```python
def mm1(lam, mu, clientes, azar):
    """Instantes de llegada y de salida de una M/M/1 FIFO que empieza vacía."""
    llegadas, salidas = [], []
    t = salida = 0.0
    for _ in range(clientes):
        t += azar.expovariate(lam)
        salida = max(t, salida) + azar.expovariate(mu)
        llegadas.append(t)
        salidas.append(salida)
    return llegadas, salidas


def media_y_error(valores):
    m = sum(valores) / len(valores)
    s = math.sqrt(sum((v - m) ** 2 for v in valores) / (len(valores) - 1))
    return m, s / math.sqrt(len(valores))


tiempos_w, tiempos_l, al_llegar = [], [], []
for _ in range(10):
    llegadas, salidas = mm1(LAMBDA, MU, 20_000, azar)
    w = [d - a for a, d in zip(llegadas, salidas)]
    tiempos_w.append(sum(w) / len(w))

    def dentro(t):
        return bisect.bisect(llegadas, t) - bisect.bisect(salidas, t)

    tiempos_l.append(sum(dentro(azar.uniform(0, llegadas[-1])) for _ in range(2000)) / 2000)
    al_llegar.append(sum(dentro(a) - 1 for a in llegadas[::10]) / len(llegadas[::10]))
for nombre, valores, escala in (("W (ms)", tiempos_w, 1000), ("L", tiempos_l, 1), ("al llegar", al_llegar, 1)):
    m, e = media_y_error(valores)
    print(nombre, round(m * escala, 2), round(e * escala, 2))
```

```text
W (ms) 50.62 1.3
L 3.98 0.12
al llegar 4.05 0.12
```

W = 50,6 ± 1,3 ms y L = 3,98 ± 0,12, compatibles con los 50 ms y las 4 peticiones de la teoría. L se ha medido mirando la cola en 2000 instantes al azar, sin usar los tiempos de cada petición, y λ·W = 4,05. La tercera fila mide otra cosa: cuántas peticiones encuentra **una que llega** (sin contarse a sí misma). Salen 4,05 ± 0,12: lo mismo que un observador en un instante al azar. No es evidente: es una propiedad de las llegadas de Poisson (PASTA, *Poisson arrivals see time averages*, demostrada por Wolff en 1982). Con llegadas periódicas cada 12,5 ms y servicio de 10 ms fijos, un observador al azar vería el servidor ocupado un 80 % del tiempo, y cada petición que llega lo encontraría libre.

### Cuánto tarda una petición, no solo de media

La media no basta: los acuerdos de servicio hablan de percentiles (capítulo 27 de *FastAPI por dentro*). En la M/M/1 hay fórmula para la distribución entera, y sale del adelgazamiento. Una petición que llega encuentra n dentro con probabilidad (1 − ρ)·ρⁿ (PASTA), y tiene que esperar n + 1 servicios: los n que tiene delante (el que está en marcha, por la falta de memoria, vuelve a empezar como un servicio nuevo) y el suyo. Imagina los finales de servicio como un proceso de Poisson de tasa μ, y que en cada uno se lanza una moneda: con probabilidad 1 − ρ, «es el tuyo». El número de finales hasta el tuyo es geométrico, P(n + 1 = k) = (1 − ρ)·ρ^(k−1), justo como pide el reparto de n. Así que el tiempo hasta tu salida es el primer instante de un proceso de Poisson adelgazado, de tasa μ·(1 − ρ) = μ − λ:

P(W > t) = e^(−(μ − λ)·t)

El tiempo en el sistema es **exponencial** de media 1/(μ − λ) = 1/20 s = 50 ms, y su percentil q es −ln(1 − q)/(μ − λ):

```python
llegadas, salidas = mm1(LAMBDA, MU, 200_000, azar)
ordenados = sorted(d - a for a, d in zip(llegadas, salidas))
for q in (0.5, 0.9, 0.99):
    print(q, round(ordenados[int(q * len(ordenados))] * 1000, 1), round(-math.log(1 - q) / (MU - LAMBDA) * 1000, 1))
```

```text
0.5 35.0 34.7
0.9 115.3 115.1
0.99 223.0 230.3
```

La mediana es 35 ms, el percentil 90 está en 115 ms y el 99 en **230 ms**, veintitrés veces el tiempo de servicio. En la simulación de 200.000 peticiones el percentil 99 sale 223 ms: las colas largas llegan en rachas que duran segundos, y una simulación de 40 s de tráfico solo ve unas pocas. Es un aviso para el capítulo 22: los clientes de una cola **no son independientes** (si el anterior esperó mucho, el siguiente también), y las cifras simuladas tienen más error del que haría pensar su número.

## Por qué a ρ = 0,95 todo explota

La fórmula del tiempo en el sistema, escrita con la ocupación, es

W = (1/μ)/(1 − ρ)

el tiempo de servicio multiplicado por 1/(1 − ρ). Con el servidor ocupado la mitad del tiempo, W es el doble del servicio; con un 80 %, cinco veces; con un 90 %, diez; con un 95 %, veinte, y con un 99 %, cien. De 0,80 a 0,95 hay un 19 % más de tráfico, y W pasa de 50 a 200 ms.

La razón está en el 1 − ρ: es la fracción de tiempo libre, el único margen que tiene el servidor para vaciar las colas que forman las ráfagas; con un 5 % de tiempo libre, la cola de cada ráfaga se suma a la de la siguiente. La simulación lo enseña en la media y también en su **ruido**: cinco simulaciones de 50.000 peticiones en cada ocupación, frente a la fórmula (con su propio generador, de semilla 2027, para que la figura de abajo pueda repetirlas).

```python
azar_carga = random.Random(2027)
for rho in (0.5, 0.8, 0.9, 0.95):
    medias = []
    for _ in range(5):
        llegadas, salidas = mm1(rho * MU, MU, 50_000, azar_carga)
        medias.append(sum(d - a for a, d in zip(llegadas, salidas)) / len(llegadas))
    print(rho, round(1000 / (MU * (1 - rho)), 1), [round(m * 1000, 1) for m in medias])
```

```text
0.5 20.0 [19.7, 19.6, 20.0, 20.1, 20.6]
0.8 50.0 [51.6, 50.7, 49.3, 52.2, 51.4]
0.9 100.0 [97.6, 116.4, 89.3, 102.3, 112.0]
0.95 200.0 [200.8, 160.8, 172.0, 188.0, 220.4]
```

Con ρ = 0,5, las cinco simulaciones están a un 3 % de la teoría; con 0,95, se dispersan entre 161 y 220 ms con el mismo número de peticiones. El tiempo que tarda la cola en «olvidar» su pasado crece como 1/(1 − ρ)² (un resultado clásico que aquí solo se cita): a un 95 % de ocupación, una ráfaga mala se nota durante cientos de servicios. Medir un sistema cargado exige medir mucho más tiempo, y un panel que enseña la latencia media del último minuto a un 95 % de ocupación es, en buena parte, ruido.

![Gráfica del tiempo medio en el sistema W, en milisegundos y de 0 a 400, frente a la ocupación ρ, de 0 a 1. La curva azul de la teoría, 10 ms dividido entre 1 menos ρ, sale de 10 ms en ρ igual a 0, pasa por 20 ms en 0,5, 50 ms en 0,8, 100 ms en 0,9 y 200 ms en 0,95, y se dispara hacia arriba cerca de 1, con una asíntota vertical gris discontinua en ρ igual a 1. Sobre la curva, en cada una de las ocupaciones 0,5, 0,8, 0,9 y 0,95, cinco puntos amarillos de las simulaciones de 50.000 peticiones: apiñados en 0,5 y 0,8, y cada vez más dispersos en 0,9 y 0,95, donde van de unos 161 a 220 ms.](figures/20-prob-load-curve.svg "W = (1/μ)/(1 − ρ): cerca de la ocupación total, el tiempo se dispara y la simulación se vuelve ruidosa")

## Varios servidores: la M/M/c

Con c servidores iguales y una sola cola (el primero que queda libre atiende a la primera de la fila), la cadena sigue siendo de nacimiento y muerte: sube con tasa λ y baja con tasa min(n, c)·μ, porque con n peticiones solo trabajan min(n, c) servidores. La probabilidad de que una petición que llega tenga que esperar, la de encontrar los c ocupados, es la **fórmula C de Erlang**, con la que el ingeniero danés Agner Krarup Erlang dimensionaba centralitas telefónicas a principios del siglo XX. Con `nacimiento_muerte` no hace falta la fórmula cerrada: la probabilidad de esperar es la suma de p(n) para n ≥ c, y la espera media sale de Lq con la ley de Little.

```python
def mmc(lam, mu, c, estados=2000):
    """Probabilidad de esperar, espera media en cola y tiempo medio en el sistema de una M/M/c."""
    p = nacimiento_muerte(lambda n: lam, lambda n: min(n, c) * mu, estados)
    espera = sum(p[c:])
    lq = sum((n - c) * pn for n, pn in enumerate(p) if n > c)
    return espera, lq / lam, lq / lam + 1 / mu


for nombre, (lam, mu, c) in (("dos M/M/1 separadas", (80, 100, 1)), ("una M/M/2", (160, 100, 2)), ("un servidor el doble de rápido", (160, 200, 1))):
    espera, wq, w = mmc(lam, mu, c)
    print(nombre, round(espera, 3), round(wq * 1000, 1), round(w * 1000, 1))
```

```text
dos M/M/1 separadas 0.8 40.0 50.0
una M/M/2 0.711 17.8 27.8
un servidor el doble de rápido 0.8 20.0 25.0
```

Las tres configuraciones tienen la misma capacidad, 200 peticiones por segundo, para el mismo tráfico total de 160, y la misma ocupación, ρ = 0,8. Dos servidores con una cola cada uno (cada petición se manda a uno de los dos y allí espera aunque el otro esté libre) dan 50 ms; los mismos dos servidores con **una cola compartida**, 27,8 ms, y uno solo el doble de rápido, 25 ms. Compartir la cola casi divide el tiempo por dos: ningún servidor está parado mientras alguien espera. Por eso un balanceador que reparte peticiones a ciegas entre servidores con cola propia es peor que uno que sabe quién está libre (el capítulo 22 lo mide).

## Con el ordenador: cuántos workers

¿Cuántos workers necesita el servicio de referencia para que el 99 % de las peticiones esperen en cola menos de 10 ms, con su tráfico de hoy y con 200 y 400 peticiones por segundo? En la M/M/c, la espera en cola de las que esperan es exponencial de tasa c·μ − λ (el mismo argumento de antes, con c servidores despachando a la vez), así que P(Wq > t) = C·e^(−(c·μ − λ)·t), donde C es la probabilidad de esperar, y el percentil 99 es el t que hace esa probabilidad 0,01 (cero si C ya es menor que 0,01):

```python
def p99_espera(lam, mu, c):
    espera, _, _ = mmc(lam, mu, c)
    return max(0.0, math.log(espera / 0.01) / (c * mu - lam))


for lam in (80, 200, 400):
    c = math.floor(lam / MU) + 1                      # el mínimo con ρ < 1
    while p99_espera(lam, MU, c) > 0.010:
        c += 1
    espera, wq, _ = mmc(lam, MU, c)
    print(lam, c, round(lam / (c * MU), 3), round(espera, 3), round(wq * 1000, 2), round(p99_espera(lam, MU, c) * 1000, 1))
```

```text
80 3 0.267 0.052 0.24 7.5
200 5 0.4 0.06 0.2 6.0
400 7 0.571 0.135 0.45 8.7
```

Para 80 peticiones por segundo hacen falta tres workers, con una ocupación del 27 %: el p99 manda mucho más que la media, que con dos ya sería de 2 ms. Para 400, siete, con un 57 % de ocupación. Fíjate en la tendencia: cuanto mayor es el sistema, más alta puede ser la ocupación con la misma calidad de servicio, porque con muchos servidores es raro que todos estén ocupados a la vez. Es la **economía de escala** de las colas, y la razón por la que un pool grande compartido aguanta más carga por servidor que muchos pequeños.

Las cifras valen lo que sus hipótesis: llegadas de Poisson, servicio exponencial (el capítulo 22 mide cuánto cambia con otro), servidores iguales con una cola común sin límite y, sobre todo, **estado estacionario**: un pico de tráfico de dos minutos no lo es. Lo que el modelo da sin discusión es el orden de magnitud y la forma de la curva.

## Resumen

- Un **proceso de Poisson** de tasa λ tiene llegadas independientes en intervalos disjuntos y un número de llegadas en un intervalo de longitud t que es Poisson de media λ·t. Los tiempos entre llegadas son **exponenciales** de media 1/λ, sin memoria.
- La **paradoja de la inspección**: un instante al azar cae en un hueco de longitud media 2/λ, el doble de la media, porque los huecos largos ocupan más tiempo.
- **Superposición** de procesos de Poisson independientes: Poisson con la suma de las tasas. **Adelgazamiento** al azar con probabilidad p: dos procesos de Poisson independientes, de tasas p·λ y (1 − p)·λ. El índice de dispersión (varianza/media de las cuentas) vale 1 en una Poisson.
- La **M/M/1** es una cadena de Markov de tiempo continuo de nacimiento y muerte. Con ρ = λ/μ < 1, las ecuaciones de balance dan p(n) = (1 − ρ)·ρⁿ, L = ρ/(1 − ρ) y, con la ley de Little, W = (1/μ)/(1 − ρ). Para el servidor de referencia: L = 4, W = 50 ms, Wq = 40 ms.
- La **ley de Little**, L = λ·W, vale para cualquier sistema estacionario, sin hipótesis sobre llegadas ni servicios. Con llegadas de Poisson, lo que ve una petición al llegar es lo que vería un observador al azar (PASTA).
- En la M/M/1, el tiempo en el sistema es **exponencial** de tasa μ − λ: p99 = ln(100)/(μ − λ) = 230 ms en el servidor de referencia.
- Cerca de ρ = 1, W crece como 1/(1 − ρ) y el ruido de las medidas, todavía más deprisa: de 0,8 a 0,95 de ocupación, el tiempo medio se multiplica por cuatro.
- **M/M/c**: una cola compartida entre c servidores espera mucho menos que c colas separadas, y los sistemas grandes aguantan más ocupación.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Con ρ = 1 el servidor tiene justo la capacidad que hace falta. ¿Por qué no hay reparto estacionario?</summary>

Las ecuaciones de balance dan p(n) = p(0) para todo n, y una suma infinita de términos iguales no puede valer 1 salvo con p(0) = 0. La cola no tiene ningún nivel al que volver: es un paseo aleatorio sin deriva con una pared en 0, y como el paseo del capítulo 21 vuelve al origen pero tarda cada vez más y llega cada vez más lejos, su longitud típica crece como √t. Sin tiempo libre no hay margen para deshacer las ráfagas.
</details>

<details class="ej" markdown="1">
<summary>2. Simula la cola del servidor de referencia con servicio fijo de 10 ms (una M/D/1) en lugar de exponencial, con la recursión de Lindley. ¿Cuánto vale W? ¿Se cumple que una petición que llega ve de media lo mismo que un observador al azar?</summary>

```python
def md1(lam, servicio, clientes, azar):
    llegadas, salidas = [], []
    t = salida = 0.0
    for _ in range(clientes):
        t += azar.expovariate(lam)
        salida = max(t, salida) + servicio
        llegadas.append(t)
        salidas.append(salida)
    return llegadas, salidas


medias = []
for _ in range(10):
    llegadas, salidas = md1(LAMBDA, 1 / MU, 20_000, azar)
    medias.append(sum(d - a for a, d in zip(llegadas, salidas)) / len(llegadas))
m, e = media_y_error(medias)
print(round(m * 1000, 1), round(e * 1000, 1))  # => 30.4 0.4
```

W = 30,4 ± 0,4 ms: sin la variabilidad del servicio, la espera en cola baja a la mitad (de 40 a unos 20 ms). Es un caso particular de la fórmula de Pollaczek-Khinchine para la M/G/1, Wq = ρ·(1 + c²)/(2·μ·(1 − ρ)), donde c es el coeficiente de variación del servicio (σ/media): 1 en la exponencial, 0 en el servicio fijo. El capítulo 22 la usa para validar el simulador. La respuesta a la segunda pregunta es sí: PASTA solo necesita que las **llegadas** sean de Poisson y que no puedan adivinar el futuro, sea cual sea el servicio.
</details>

<details class="ej" markdown="1">
<summary>3. Un pool de conexiones a una base de datos tiene 10 conexiones. Cada petición de la API retiene una conexión 40 ms de media, y llegan 150 peticiones por segundo. ¿Cuántas conexiones hay ocupadas de media? Modelándolo como una M/M/10, ¿qué fracción de peticiones tiene que esperar por una conexión, y cuánto, de media? ¿Qué pasa con 200 por segundo?</summary>

Por la ley de Little, las conexiones ocupadas de media son λ·W = 150 · 0,040 = 6, sin ninguna hipótesis más (es la cuenta del capítulo 25 de *SQLAlchemy y Pydantic*). Para la espera, hace falta el modelo: μ = 25 por segundo y conexión, c = 10.

```python
for lam in (150, 200):
    espera, wq, _ = mmc(lam, 25, 10)
    print(lam, round(lam / 250, 2), round(espera, 3), round(wq * 1000, 1))
```

```text
150 0.6 0.101 1.0
200 0.8 0.409 8.2
```

Con 150 peticiones por segundo, el pool está ocupado un 60 % del tiempo, solo un 10 % de las peticiones espera y la espera media es de 1,0 ms: el pool va holgado. Con 200, un 33 % más de tráfico, la ocupación pasa al 80 %, esperan un 41 % de las peticiones y la espera media se multiplica por ocho, hasta 8,2 ms (unos 20 ms entre las que esperan). Antes de agrandar el pool, conviene reducir los 40 ms que cada petición retiene la conexión: baja la ocupación igual que añadir conexiones, sin cargar más la base de datos.
</details>
