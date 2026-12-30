# Variables aleatorias discretas

Hasta ahora las preguntas han sido de sí o no: ¿sale defectuosa la placa?, ¿coinciden dos cumpleaños?, ¿marca la prueba? Pero casi siempre lo que interesa es un **número**: cuántas placas defectuosas trae un lote de 50, cuántos intentos necesita un mensaje para llegar por un enlace de radio con pérdidas, cuántas peticiones llegan a un servidor en los próximos 100 ms, cuántas placas malas encontrarás si pruebas 20 de un lote de 200. Esos números son **variables aleatorias**, y para cada una hay una tabla, su **función de masa**, que dice con qué probabilidad toma cada valor.

En este capítulo vas a ver qué es exactamente una variable aleatoria y cómo se describe (función de masa y **función de distribución**), y las cuatro familias discretas que más vas a encontrar, cada una con el problema que la origina: la **binomial** (éxitos en n intentos independientes), la **geométrica** (intentos hasta el primer éxito), la **Poisson** (sucesos raros en un intervalo, como límite de la binomial) y la **hipergeométrica** (muestrear sin reemplazo, la base del control de calidad por muestreo). Cada una sale de hipótesis concretas, y saber cuáles son es lo que te permite decidir si un modelo vale para tu problema.

## Variable aleatoria y función de masa

Una **variable aleatoria** es una regla que asigna un número a cada resultado del experimento: formalmente, una función X: Ω → ℝ. La suma de dos dados es una variable aleatoria sobre las 36 parejas: X((3, 5)) = 8. El número de placas defectuosas de un lote es una variable aleatoria sobre todas las secuencias posibles de buenas y malas. El nombre engaña un poco: X no es «una variable» que varía, sino una función, y lo aleatorio es el resultado al que se aplica.

Una variable es **discreta** si sus valores posibles se pueden poner en lista (finita o infinita: 0, 1, 2, …). Se describe con su **función de masa** p(k) = P(X = k), donde X = k es el suceso formado por los resultados en los que X vale k. Como los sucesos X = k para valores distintos son incompatibles y entre todos cubren Ω, los axiomas obligan a que p(k) ≥ 0 y Σ p(k) = 1.

```python
import math
import random
from collections import Counter
from fractions import Fraction

OMEGA = [(a, b) for a in range(1, 7) for b in range(1, 7)]
suma = Counter(a + b for a, b in OMEGA)
p_suma = {k: Fraction(n, 36) for k, n in sorted(suma.items())}
print(p_suma[7], sum(p_suma.values()))  # => 1/6 1
print(sum(p for k, p in p_suma.items() if 5 <= k <= 9))  # => 2/3
```

La probabilidad de cualquier suceso que dependa solo de X se calcula sumando la función de masa: P(5 ≤ X ≤ 9) = p(5) + … + p(9) = 2/3. Una vez que tienes p, puedes olvidarte de Ω: dos experimentos muy distintos con la misma función de masa son, para cualquier pregunta sobre X, el mismo problema. Por eso tiene sentido hablar de **distribuciones** con nombre propio, y la notación X ~ Bin(50; 0,02) se lee «X tiene distribución binomial de parámetros 50 y 0,02».

## Bernoulli: una sola prueba

La variable más sencilla vale 1 si ocurre un suceso y 0 si no: 1 si la placa es defectuosa, 1 si el paquete se pierde. Si el suceso tiene probabilidad p, se dice que X ~ Bernoulli(p), con p(1) = p y p(0) = 1 − p. Es el ladrillo de las demás: la binomial es una suma de Bernoulli, y la geométrica cuenta Bernoulli hasta el primer 1. En código, `rng.random() < p` es una Bernoulli, y `True` cuenta como 1 al sumar, que es lo que se ha estado haciendo desde el capítulo 1.

## La binomial: cuántos defectos trae un lote

Un lote tiene n = 50 placas, cada una defectuosa con probabilidad p = 0,02, independientemente de las demás (la hipótesis del capítulo 3, con la advertencia de los días malos). Sea X el número de defectuosas. ¿Cuánto vale P(X = k)?

Una secuencia concreta con k defectuosas en posiciones fijadas (por ejemplo, las k primeras malas y el resto buenas) tiene probabilidad p^k·(1 − p)^(n − k), por la independencia. Todas las secuencias con k defectuosas tienen la misma probabilidad, y hay C(n, k) de ellas, una por cada forma de elegir las posiciones de las malas (capítulo 2). Sumando sobre todas:

P(X = k) = C(n, k)·p^k·(1 − p)^(n − k),     k = 0, 1, …, n

Es la distribución **binomial**, X ~ Bin(n, p). El nombre viene del binomio: estos términos son los del desarrollo de (p + (1 − p))ⁿ = 1, que confirma que suman 1. Calculada y simulada:

```python
def binomial(n, p, k):
    return math.comb(n, k) * p**k * (1 - p) ** (n - k)


N_LOTE, P_DEF = 50, 0.02
print([round(binomial(N_LOTE, P_DEF, k), 4) for k in range(5)])  # => [0.3642, 0.3716, 0.1858, 0.0607, 0.0145]
p_tres_o_mas = 1 - sum(binomial(N_LOTE, P_DEF, k) for k in range(3))
print(round(p_tres_o_mas, 4))  # => 0.0784

rng = random.Random(2026)
N = 20_000
lotes = [sum(rng.random() < P_DEF for _ in range(N_LOTE)) for _ in range(N)]
print([round(lotes.count(k) / N, 4) for k in range(5)], sum(x >= 3 for x in lotes) / N)  # => [0.3584, 0.3805, 0.184, 0.059, 0.0151] 0.07705
```

El primer valor es el 0,98⁵⁰ = 0,3642 del capítulo 1, el lote limpio. Un lote con una placa defectuosa es incluso algo más probable (0,3716), y un 7,8 % de los lotes trae tres o más. Las frecuencias simuladas coinciden con la función de masa dentro de su error (con 20.000 lotes, el error típico de la frecuencia de un valor con probabilidad 0,37 es √(0,37·0,63/20.000) ≈ 0,0034).

### Cuándo no es binomial

La binomial exige tres cosas: un número **fijo** de pruebas, la **misma** probabilidad en todas y que sean **independientes**. Si alguna falla, la función de masa es otra, aunque la tasa media sea la misma. Con la línea de días malos del capítulo 3 (un 10 % de días con un 11 % de defectos y el resto con un 1 %), cada lote de un día:

```python
def lote_con_dias_malos(rng):
    p = 0.11 if rng.random() < 0.1 else 0.01
    return sum(rng.random() < p for _ in range(N_LOTE))


rng = random.Random(2026)
malos = [lote_con_dias_malos(rng) for _ in range(N)]
print([round(malos.count(k) / N, 4) for k in range(5)], sum(x >= 3 for x in malos) / N)  # => [0.5425, 0.2812, 0.0701, 0.0211, 0.0185] 0.1061
```

La proporción de placas defectuosas sigue siendo del 2 %, pero ahora hay más lotes limpios (54 % frente a 36 %) **y** más lotes con tres o más (10,6 % frente a 7,8 %). Los defectos vienen agrupados. Es la **sobredispersión**, la firma de una causa común: si cuentas defectos por lote en tu línea y ves demasiados ceros y demasiados lotes malos a la vez para una binomial, hay algo que cambia de lote a lote. El capítulo 14 enseña a contrastarlo formalmente.

## La geométrica: intentos hasta el primer éxito

Un sensor envía cada medida por un enlace de radio que pierde el 30 % de los mensajes. Si no recibe confirmación, reenvía. Cada intento llega con probabilidad p = 0,7, independientemente de los demás. ¿Cuántos intentos hacen falta?

Sea N el número de intentos hasta el primer éxito, incluido. N = k significa que los k − 1 primeros fallan y el k-ésimo llega, así que, por la independencia,

P(N = k) = (1 − p)^(k − 1)·p,     k = 1, 2, 3, …

Es la distribución **geométrica**, N ~ Geom(p). Sus valores no tienen techo: con mala suerte, el mensaje puede necesitar 10 o 100 intentos. Que las probabilidades sumen 1 requiere sumar infinitos términos, y aquí es donde hace falta el tercer axioma en su versión infinita (capítulo 1): Σ (1 − p)^(k − 1)·p = p/(1 − (1 − p)) = 1, la serie geométrica del capítulo 17 de *Cálculo*. Más útil que la función de masa es la **cola**: P(N > k) es la probabilidad de que los k primeros intentos fallen, (1 − p)^k.

```python
P_LLEGA = 0.7


def intentos(rng):
    k = 1
    while rng.random() >= P_LLEGA:
        k += 1
    return k


print([round((1 - P_LLEGA) ** (k - 1) * P_LLEGA, 4) for k in range(1, 6)])  # => [0.7, 0.21, 0.063, 0.0189, 0.0057]
rng = random.Random(2026)
envios = [intentos(rng) for _ in range(N)]
print([round(envios.count(k) / N, 4) for k in range(1, 6)], max(envios))  # => [0.7027, 0.2102, 0.0621, 0.0169, 0.0057] 9
print(round((1 - P_LLEGA) ** 3, 4))  # => 0.027
```

Si el protocolo se rinde tras 3 intentos, un 2,7 % de las medidas se pierden. En 20.000 envíos simulados, el peor necesitó 9 intentos. Hay dos convenios para la geométrica: contar los intentos (empieza en 1, el de aquí) o contar los fallos antes del éxito (empieza en 0). Las bibliotecas no se ponen de acuerdo, así que mira siempre cuál usa la tuya.

### Sin memoria

La geométrica tiene una propiedad que parece absurda: **no tiene memoria**. Si ya llevas 2 intentos fallidos, la probabilidad de necesitar más de 2 intentos adicionales es la misma que tenías al principio de necesitar más de 2:

P(N > 2 + 2 | N > 2) = P(N > 4)/P(N > 2) = (1 − p)⁴/(1 − p)² = (1 − p)² = P(N > 2)

```python
mas_de_2 = [v for v in envios if v > 2]
print(len(mas_de_2), round(sum(v > 4 for v in mas_de_2) / len(mas_de_2), 4), round(sum(v > 2 for v in envios) / N, 4))  # => 1743 0.0929 0.0872
```

Entre los 1743 envíos que pasaron de dos intentos, un 9,3 % necesitó más de cuatro, frente al 8,7 % de todos que necesitó más de dos; las dos cifras estiman (1 − p)² = 0,09, y su diferencia está dentro del error (con 1743 casos, unos ±0,7 puntos). Los fallos anteriores no «gastan» mala suerte ni la acumulan, porque los intentos son independientes. Creer lo contrario («ya ha fallado mucho, ahora le toca llegar») es la **falacia del jugador**. La geométrica es la única distribución discreta sin memoria, y su pareja continua, la exponencial, es la única continua (capítulo 5). Si en tu enlace real los fallos vienen a ráfagas (una interferencia que dura un rato), los intentos no son independientes, la geométrica no vale y reintentar inmediatamente es mala idea: por eso los protocolos esperan cada vez más entre intentos (el retroceso exponencial, o *backoff*, de TCP en el capítulo 14 de *Redes*, y el de Ethernet y el wifi).

## La Poisson: sucesos raros en un intervalo

Una placa tiene unas 800 soldaduras, y cada una puede salir mal con una probabilidad pequeñísima, independientemente de las demás. El número de soldaduras defectuosas es binomial con n = 800 y p diminuta. El servidor de referencia de este libro recibe peticiones de muchísimos clientes, cada uno de los cuales, en un milisegundo dado, manda una petición con probabilidad pequeñísima: el número de peticiones en un segundo es, otra vez, una binomial con n enorme y p diminuta. En los dos casos lo que se conoce no es n ni p, sino el **número medio** de sucesos por intervalo, λ = n·p: los defectos por placa, las peticiones por segundo.

La distribución de **Poisson** es el límite de la binomial cuando n crece y p = λ/n baja, con λ fija:

P(X = k) = λ^k·e^(−λ)/k!,     k = 0, 1, 2, …

La demostración es corta. Escribe la binomial con p = λ/n y agrupa:

C(n, k)·(λ/n)^k·(1 − λ/n)^(n − k) = (λ^k/k!) · [n·(n − 1)·…·(n − k + 1)/n^k] · (1 − λ/n)^n · (1 − λ/n)^(−k)

Con k fijo y n → ∞, el corchete tiende a 1 (son k factores, cada uno de la forma (n − j)/n), el último factor también tiende a 1, y (1 − λ/n)^n tiende a e^(−λ), el límite que define el número e (capítulo 3 de *Cálculo*). Queda λ^k·e^(−λ)/k!. Que sume 1 es la serie de Taylor de e^λ (capítulo 18 de *Cálculo*): Σ λ^k/k! = e^λ.

Con λ = 80 peticiones por segundo, el número de peticiones que llegan en 100 ms tiene media λ = 8. Compara la Poisson con binomiales de n creciente y la misma media:

```python
def poisson(lam, k):
    return lam**k * math.exp(-lam) / math.factorial(k)


LAM = 8
for n in (10, 100, 1000):
    diferencia = max(abs(binomial(n, LAM / n, k) - poisson(LAM, k)) for k in range(41))
    print(n, f"{diferencia:.1e}")
```

```text
10 1.6e-01
100 5.9e-03
1000 5.6e-04
```

La diferencia máxima entre las dos funciones de masa baja como 1/n: con mil «oportunidades» por intervalo ya no se distinguen en la tercera cifra. Lo bueno de la Poisson es que no necesitas saber n: basta con que haya muchas oportunidades independientes y raras, y con la media. Por eso describe tan bien las llegadas de peticiones a un servidor, los fotones a un sensor (el ruido de disparo del capítulo 18), las desintegraciones radiactivas o los defectos de soldadura.

![Diagrama de barras de la distribución de Poisson de media 8, con k de 0 a 20 en el eje horizontal y la probabilidad de 0 a 0,32 en el vertical: las barras azules suben desde casi 0 en k = 0 hasta un máximo de 0,140 en k = 7 y k = 8 y bajan despacio hacia la derecha. Encima, dos binomiales de la misma media dibujadas con puntos unidos: la de n = 10 y p = 0,8, en amarillo, muy apuntada, con un máximo de 0,302 en k = 8 y nada por encima de 10; y la de n = 40 y p = 0,2, en negro, ya muy parecida a la Poisson, algo más alta en el centro.](figures/04-prob-binomial-poisson.svg "La binomial con media 8 se acerca a la Poisson al aumentar n: con 10 intentos todavía es muy distinta; con 40, casi igual")

### Los defectos por placa

Para los defectos por placa, este libro usa una Poisson con la media que reproduce el 2 % de placas defectuosas del capítulo 1, si «defectuosa» quiere decir «con al menos un defecto». P(X ≥ 1) = 1 − e^(−λ) = 0,02 da λ = −ln 0,98:

```python
LAM_DEFECTOS = -math.log(0.98)
print(round(LAM_DEFECTOS, 5))  # => 0.0202
print([round(poisson(LAM_DEFECTOS, k), 6) for k in range(3)])  # => [0.98, 0.019799, 0.0002]
print(round(LAM_DEFECTOS / 800, 7))  # => 2.53e-05
```

λ = 0,0202 defectos por placa: con 800 soldaduras, cada una sale mal con probabilidad 2,5·10⁻⁵. De las placas defectuosas, casi todas tienen un solo defecto (0,0198 de 0,02); solo una de cada cien tiene dos. Esta tasa es la que usan todos los capítulos del libro que hablan de defectos por placa.

### Cuántas peticiones en 100 ms

Para simular una Poisson hay un algoritmo sencillo (atribuido a Knuth): multiplica números uniformes hasta que el producto baje de e^(−λ); el número de multiplicaciones antes de bajar es Poisson(λ). Por qué funciona se entiende en el capítulo 20 (los tiempos entre llegadas de un proceso de Poisson son exponenciales, y −ln U es una exponencial: multiplicar uniformes es sumar exponenciales). Con él, simula las llegadas de 20.000 ventanas de 100 ms:

```python
def poisson_knuth(lam, rng):
    limite, k, producto = math.exp(-lam), 0, rng.random()
    while producto > limite:
        k += 1
        producto *= rng.random()
    return k


rng = random.Random(2026)
llegadas = [poisson_knuth(LAM, rng) for _ in range(N)]
print(round(sum(llegadas) / N, 3), round(llegadas.count(8) / N, 4), round(poisson(LAM, 8), 4))  # => 7.946 0.1401 0.1396
```

La media de las ventanas simuladas es 7,946, cerca de 8, y la frecuencia de exactamente 8 llegadas, 0,1401 frente al 0,1396 de la fórmula. (El algoritmo hace unas λ + 1 multiplicaciones por muestra; para λ grandes hay métodos mejores, y el capítulo 6 enseña la idea general, la transformada inversa.)

## La hipergeométrica: muestrear sin reemplazo

El cliente del capítulo 1 recibe lotes de 200 placas y no puede probarlas todas: prueba 20 elegidas al azar. Si el lote tiene 4 defectuosas (el 2 %), ¿cuántas encontrará? No es binomial: las 20 placas se sacan **sin reemplazo**, así que no son independientes. Si la primera que sacas es mala, quedan 3 malas entre 199, y la segunda es mala con probabilidad 3/199 en lugar de 4/200.

La cuenta sale de combinaciones, como la de los aciertos de la Primitiva en el capítulo 2. De un lote de N placas con D defectuosas, una muestra de n es igual de probable que cualquier otra (eso significa «al azar»); hay C(N, n) muestras, y las que tienen exactamente k defectuosas eligen k de las D malas y n − k de las N − D buenas:

P(X = k) = C(D, k)·C(N − D, n − k)/C(N, n)

Es la distribución **hipergeométrica**. Comparada con la binomial de la misma proporción:

```python
def hipergeometrica(N_total, D, n, k):
    return math.comb(D, k) * math.comb(N_total - D, n - k) / math.comb(N_total, n)


print([round(hipergeometrica(200, 4, 20, k), 4) for k in range(5)])  # => [0.6539, 0.2955, 0.0473, 0.0032, 0.0001]
print([round(binomial(20, 0.02, k), 4) for k in range(5)])  # => [0.6676, 0.2725, 0.0528, 0.0065, 0.0006]

rng = random.Random(2026)
lote = [1] * 4 + [0] * 196
muestras = Counter(sum(rng.sample(lote, 20)) for _ in range(N))
print([round(muestras[k] / N, 4) for k in range(4)])  # => [0.6507, 0.3003, 0.0462, 0.0027]
```

La hipergeométrica es más estrecha que la binomial: sin reemplazo es más difícil encontrar muchas malas (si ya sacaste dos, quedan menos). Con una muestra del 10 % del lote la diferencia se ve en la tercera cifra; si la muestra es una fracción pequeña del lote, las dos coinciden, porque sacar una placa casi no cambia la proporción de las que quedan. `rng.sample(lote, 20)` elige 20 elementos distintos al azar, que es exactamente el muestreo sin reemplazo.

### El plan de muestreo

Lo interesante para el cliente es la pregunta inversa. Su **plan de muestreo** es: probar n placas y aceptar el lote si ninguna sale mala. ¿Qué n necesita para que un lote con un 10 % de defectuosas (20 de 200) se acepte como mucho el 5 % de las veces? P(aceptar) = P(X = 0) = C(180, n)/C(200, n), que baja al crecer n:

```python
n_plan = next(n for n in range(1, 201) if hipergeometrica(200, 20, n, 0) <= 0.05)
print(n_plan, round(hipergeometrica(200, 20, n_plan, 0), 4), round(binomial(n_plan, 0.1, 0), 4))  # => 27 0.0469 0.0581
print(round(hipergeometrica(200, 4, n_plan, 0), 4))  # => 0.5572
```

Hacen falta 27 placas (la binomial, que ignora que no hay reemplazo, pediría alguna más). Pero mira la última línea: un lote **bueno**, con el 2 % de defectuosas, también se rechaza el 44 % de las veces, porque basta con que la muestra pille una de sus 4 malas. Cualquier plan de muestreo tiene esos dos riesgos, el del cliente (aceptar un lote malo) y el del fabricante (rechazar uno bueno), y la curva de P(aceptar) frente a la calidad del lote, la **curva característica**, es la que se negocia en el contrato. Bajar los dos riesgos a la vez exige muestras más grandes o planes que admitan algún defecto. Es el mismo equilibrio entre errores de tipo I y II de los contrastes del capítulo 14.

![Curvas características de dos planes de muestreo para lotes de 200 placas: probabilidad de aceptar el lote, en el eje vertical de 0 a 1, frente al número de placas defectuosas del lote, de 0 a 40 en el eje horizontal. La curva azul es el plan de probar 27 placas y aceptar si ninguna sale mala: vale 1 con 0 defectuosas, 0,56 con 4 (el 2 %, marcado con una línea vertical) y 0,047 con 20 (el 10 %, otra línea vertical). La curva amarilla es el plan de probar 50 y aceptar con una mala como mucho: es más plana al principio (0,74 con 4 defectuosas) y cae más deprisa después (0,019 con 20).](figures/04-prob-operating-curve.svg "Curvas características de dos planes de muestreo: ninguno distingue perfectamente un lote bueno de uno malo")

## La función de distribución

La función de masa dice cuánto vale cada valor; muchas preguntas, en cambio, son de la forma «como mucho» o «más de». Para ellas está la **función de distribución** (o de distribución acumulada), definida para cualquier variable aleatoria, discreta o no:

F(x) = P(X ≤ x)

Para una variable discreta, F es una **escalera**: vale 0 a la izquierda del menor valor posible, salta p(k) en cada valor k y es constante entre valores. Sus propiedades salen de los axiomas: es no decreciente (si x ≤ y, el suceso X ≤ x está dentro de X ≤ y), tiende a 0 en −∞ y a 1 en +∞, y P(a < X ≤ b) = F(b) − F(a). Ojo con los extremos en las discretas: P(X ≤ 2) y P(X < 2) son distintas si p(2) > 0, y confundirlas es un error de una unidad clásico.

La operación inversa es igual de útil: el **cuantil** de orden u es el menor valor k con F(k) ≥ u. Con él se dimensiona. Si el servidor atiende las peticiones en lotes cada 100 ms y quieres que solo un 0,1 % de los lotes desborde la cola, ¿cuántos huecos necesita? El cuantil 0,999 de la Poisson(8):

```python
def cuantil_poisson(lam, u):
    k, acumulada = 0, poisson(lam, 0)
    while acumulada < u:
        k += 1
        acumulada += poisson(lam, k)
    return k, acumulada


huecos, F_huecos = cuantil_poisson(LAM, 0.999)
print(huecos, round(1 - F_huecos, 5))  # => 18 0.00065
print(sum(x > huecos for x in llegadas), round(N * (1 - F_huecos), 1))  # => 11 13.0
```

Con 18 huecos (más del doble de la media) desborda un 0,065 % de los lotes: en las 20.000 ventanas simuladas, 11 veces, cerca de las 13 esperadas. El margen sobre la media es grande porque te protege de la cola de la distribución, no del caso típico, y es la primera aparición de una idea que el capítulo 20 desarrolla: dimensionar por la media es dimensionar para desbordar.

![Función de distribución de la geométrica de parámetro 0,7 (intentos hasta que un mensaje llega por un enlace que pierde el 30 %), dibujada como escalera, con el número de intentos k de 0 a 8 en el eje horizontal y F(k) de 0 a 1 en el vertical. Vale 0 antes de k = 1, salta a 0,7 en k = 1, a 0,91 en k = 2, a 0,973 en k = 3 y a 0,9919 en k = 4, y después se pega a 1. Puntos llenos marcan el valor en cada salto y puntos huecos el límite por la izquierda. Una línea horizontal amarilla discontinua en 0,95 pasa entre el peldaño de 0,91 y el de 0,973: el primer k con F(k) ≥ 0,95 es 3, así que el cuantil 0,95 es 3 intentos.](figures/04-prob-geometric-cdf.svg "Función de distribución de los intentos de un mensaje: una escalera que salta en cada valor posible")

## Con el ordenador

Una suite de integración continua tiene 300 tests, y cada uno falla de forma intermitente (un test *flaky*, por una condición de carrera o un tiempo de espera justo) con probabilidad 0,01 en cada ejecución, independientemente de los demás. Cada ejecución de la suite, ¿cuántos fallos falsos hay? El número es Bin(300; 0,01), que con n grande y p pequeña es casi una Poisson de media 3:

```python
N_TESTS, P_FLAKY = 300, 0.01
print(round(1 - binomial(N_TESTS, P_FLAKY, 0), 4), round(1 - poisson(3, 0), 4))  # => 0.951 0.9502
print(round(binomial(N_TESTS, P_FLAKY, 3), 4), round(poisson(3, 3), 4))  # => 0.2252 0.224
```

El 95 % de las ejecuciones de la suite fallan por algún test intermitente, aunque cada test falle solo una vez de cada cien. Es la regla del complemento con 300 oportunidades. La política habitual es reintentar los tests que fallan: si un fallo intermitente se repite con probabilidad 0,01 (independiente de la primera vez), ¿cuántas ejecuciones siguen en rojo, y cuánto se tarda en ver un fallo **real** de un test que se rompe siempre?

```python
p_rojo_un_test = P_FLAKY * P_FLAKY
p_rojo = 1 - (1 - p_rojo_un_test) ** N_TESTS
print(f"{p_rojo:.4f}")  # => 0.0296


def ejecuciones_en_rojo(rng, ejecuciones=1000):
    rojas = 0
    for _ in range(ejecuciones):
        fallos = sum(rng.random() < P_FLAKY and rng.random() < P_FLAKY for _ in range(N_TESTS))
        rojas += fallos > 0
    return rojas


rng = random.Random(2026)
print(ejecuciones_en_rojo(rng), round(1000 * p_rojo, 1))  # => 24 29.6
```

Con un reintento, solo un 3 % de las ejecuciones queda en rojo por culpa de un test intermitente (24 de 1000 simuladas, frente a 29,6 esperadas: con tan pocos casos, el error típico es de unos 5), y un test realmente roto falla las dos veces y sigue en rojo, así que el reintento no lo esconde. Pero hay dos letras pequeñas. La primera: la independencia entre el fallo y su reintento es dudosa (un test que depende del reloj o de la carga de la máquina tiende a fallar en rachas, como los días malos de la línea), y con fallos correlacionados el reintento ayuda mucho menos. La segunda: un test que falla de forma intermitente **porque el código tiene una condición de carrera real** queda escondido por el reintento el 99 % de las veces. Reintentar convierte un problema de ruido en uno de detección, y la cuenta binomial te dice cuánto de cada uno estás comprando.

## Resumen

- Una **variable aleatoria** es una función X: Ω → ℝ; es **discreta** si sus valores se pueden poner en lista. Su **función de masa** p(k) = P(X = k) cumple p(k) ≥ 0 y Σ p(k) = 1, y basta para cualquier pregunta sobre X.
- **Bernoulli(p)**: 1 con probabilidad p, 0 si no. Es el ladrillo de las demás.
- **Binomial Bin(n, p)**: éxitos en n pruebas independientes con la misma p; p(k) = C(n, k)·p^k·(1 − p)^(n − k). Si la probabilidad cambia de lote a lote (causa común), hay sobredispersión: más ceros y más valores altos.
- **Geométrica Geom(p)**: intentos hasta el primer éxito; p(k) = (1 − p)^(k − 1)·p y P(N > k) = (1 − p)^k. No tiene memoria; si los fallos vienen a ráfagas, no vale.
- **Poisson(λ)**: límite de la binomial con n·p = λ fija; p(k) = λ^k·e^(−λ)/k!. Describe sucesos raros con muchas oportunidades independientes: peticiones a un servidor (λ = 8 en 100 ms con 80 por segundo), defectos por placa (λ = −ln 0,98 ≈ 0,0202 en este libro).
- **Hipergeométrica**: defectuosas en una muestra sin reemplazo; p(k) = C(D, k)·C(N − D, n − k)/C(N, n). Más estrecha que la binomial; coinciden si la muestra es pequeña frente al lote. Un plan de muestreo tiene dos riesgos, y su curva característica los muestra.
- **Función de distribución** F(x) = P(X ≤ x): una escalera para las discretas; P(a < X ≤ b) = F(b) − F(a). El **cuantil** u es el menor k con F(k) ≥ u, y sirve para dimensionar.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Con la función de distribución de la binomial Bin(50; 0,02), calcula P(1 ≤ X ≤ 3), P(1 < X < 3) y P(X > 2) usando solo F. Comprueba que coinciden con sumar la función de masa.</summary>

Con F(k) = P(X ≤ k), las tres se escriben como diferencias. Para variables enteras, «X ≥ 1» es «X > 0» y «X < 3» es «X ≤ 2»:

```python
def F_binomial(n, p, x):
    return sum(binomial(n, p, k) for k in range(0, math.floor(x) + 1)) if x >= 0 else 0.0


F = lambda x: F_binomial(N_LOTE, P_DEF, x)
pm = lambda k: binomial(N_LOTE, P_DEF, k)
print(round(F(3) - F(0), 4), round(pm(1) + pm(2) + pm(3), 4))  # => 0.6181 0.6181
print(round(F(2) - F(1), 4), round(pm(2), 4))  # => 0.1858 0.1858
print(round(1 - F(2), 4))  # => 0.0784
```

P(1 ≤ X ≤ 3) = F(3) − F(0): el extremo izquierdo cerrado obliga a restar F en el entero anterior. P(1 < X < 3) es solo p(2) = F(2) − F(1). Y P(X > 2) = 1 − F(2), el 7,8 % de lotes con tres o más defectuosas de antes. La regla general para enteros: P(a ≤ X ≤ b) = F(b) − F(a − 1). Equivocarse en ese −1 es el error de una unidad que mencionaba el texto, y en un cuantil puede costar un hueco de cola de menos.
</details>

<details class="ej" markdown="1">
<summary>2. Demuestra que si N ~ Geom(p), entonces P(N > m + n | N > m) = P(N > n) para todo m, n ≥ 0, y compruébalo exactamente con fracciones para p = 3/10, m = 5 y n = 3. ¿Tiene esta propiedad la binomial?</summary>

Por la definición de probabilidad condicionada, y porque el suceso N > m + n está dentro de N > m:

P(N > m + n | N > m) = P(N > m + n)/P(N > m) = (1 − p)^(m + n)/(1 − p)^m = (1 − p)^n = P(N > n)

```python
p = Fraction(3, 10)
cola = lambda k: (1 - p) ** k
print(cola(5 + 3) / cola(5) == cola(3), cola(3))  # => True 343/1000
cola_bin = lambda k: 1 - sum(Fraction(math.comb(10, j)) * p**j * (1 - p) ** (10 - j) for j in range(k + 1))
print(cola_bin(5 + 3) / cola_bin(5) == cola_bin(3), round(float(cola_bin(8) / cola_bin(5)), 4), round(float(cola_bin(3)), 4))  # => False 0.003 0.3504
```

La binomial no la tiene, y no puede tenerla: Bin(10; 0,3) no pasa de 10, así que saber que X > 5 cambia mucho lo que queda (solo hay 5 valores por encima). La falta de memoria exige que los valores no tengan techo y que «haber llegado hasta aquí» no dé información, y eso solo lo cumple la geométrica entre las discretas: cualquier distribución en los enteros positivos sin memoria tiene que cumplir P(N > m + n) = P(N > m)·P(N > n), y la única solución de esa ecuación es una potencia, P(N > k) = qᵏ.
</details>

<details class="ej" markdown="1">
<summary>3. Un fabricante de resistencias garantiza que como mucho el 1 % sale fuera de tolerancia. Recibes una bobina de 5000 y mides 200 al azar: 6 están fuera. ¿Es creíble la garantía? Calcula la probabilidad de encontrar 6 o más si de verdad hay un 1 % fuera, con la hipergeométrica, la binomial y la Poisson.</summary>

Si el 1 % de la bobina está fuera, hay 50 malas entre 5000. La muestra de 200 es un 4 % de la bobina, así que la binomial debería valer, y con n = 200 y p = 0,01, también la Poisson de media 2:

```python
def cola_desde(pmf, desde):
    return 1 - sum(pmf(k) for k in range(desde))


print(round(cola_desde(lambda k: hipergeometrica(5000, 50, 200, k), 6), 4))  # => 0.0139
print(round(cola_desde(lambda k: binomial(200, 0.01, k), 6), 4))  # => 0.016
print(round(cola_desde(lambda k: poisson(2, k), 6), 4))  # => 0.0166
```

Las tres dan entre un 1,4 % y un 1,7 %: si la garantía fuera cierta, encontrar 6 o más malas en 200 pasaría una vez de cada sesenta. Es poco probable, así que la garantía es dudosa, pero ojo con lo que **no** dice este número: no es la probabilidad de que la garantía sea falsa (esa sería la falacia del fiscal del capítulo 3; para calcularla haría falta una priori sobre el fabricante). Lo que has calculado es un **p-valor**, y el capítulo 14 explica cómo se usa, y cómo no, para tomar la decisión. Las tres aproximaciones casi coinciden porque la muestra es pequeña frente a la bobina (hipergeométrica ≈ binomial) y p es pequeña (binomial ≈ Poisson).
</details>
