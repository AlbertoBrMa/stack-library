# Tolerancias y peor caso

Diseñas una fuente de 5 V con un regulador ajustable, la montas, mides 5,03 V y das el diseño por bueno. Seis meses después, de un lote de quinientas placas vuelven once porque el sensor que alimentan se reinicia: en esas placas la salida está en 5,28 V, y el sensor admite 5,25 como máximo. Ninguna pieza estaba rota. Cada una cumplía su tolerancia; lo que falló fue el diseño, que funcionaba con *tus* piezas y no con todas las piezas que el fabricante podía mandarte. La fiabilidad empieza aquí: un aparato que funciona solo con componentes afortunados ya viene averiado de fábrica, aunque nadie lo sepa todavía.

El capítulo 27 de *Electrónica analógica* hizo esta cuenta para la ganancia de un amplificador: peor caso, suma en cuadratura y Monte Carlo, con resistencias al 1 %. Este capítulo convierte esas tres ideas en herramientas generales de diseño y va más allá: qué distribución hay de verdad detrás de un «±5 %», cuándo el peor caso no está en las esquinas, cómo encontrar la pieza que manda con las **sensibilidades**, cuántas simulaciones hacen falta, cómo hacer el Monte Carlo en ngspice con el circuito completo, y cómo sumar la **deriva con la temperatura** y el **envejecimiento** que citan las hojas de datos para saber si el aparato seguirá cumpliendo dentro de diez años. Tres ejemplos te acompañan: un divisor, un regulador ajustable y un filtro.

## Qué promete una tolerancia

«10 kΩ ± 5 %» es una **promesa sobre los límites**: el fabricante garantiza que la resistencia estará entre 9,5 y 10,5 kΩ. No dice nada de cómo se reparten los valores dentro de esa ventana, y eso importa, porque toda la estadística que vas a hacer depende de ello. Tres poblaciones posibles, todas «al 5 %»:

- **Uniforme**: cualquier valor de la ventana es igual de probable. Es la suposición prudente cuando no sabes nada (la que usó el capítulo 27 de *Analógica*). Su desviación típica es la tolerancia entre √3.
- **Normal centrada**, con los límites en ±3σ: la mayoría de las piezas cerca del nominal. Es lo que da un proceso bien centrado con un control estadístico que deja los límites a tres desviaciones típicas.
- **Cribada**: el fabricante produce con una dispersión del 2 %, mide cada pieza, vende como «1 %» las que caen dentro de ±1 % y como «5 %» el resto. Las del 5 % tienen entonces un **hueco en el centro**: ninguna está a menos del 1 % del nominal.

```python
import math
import random
import statistics

azar = random.Random(6)
N = 20_000

uniforme = [azar.uniform(-0.05, 0.05) for _ in range(N)]
normal = [azar.gauss(0, 0.05 / 3) for _ in range(N)]


def lote_cribado(n, sigma=0.02, fino=0.01, grueso=0.05):
    """Se fabrica con σ = 2 % y se venden como «5 %» las que no entran en el 1 %."""
    vendidas = []
    while len(vendidas) < n:
        x = azar.gauss(0, sigma)
        if fino < abs(x) <= grueso:
            vendidas.append(x)
    return vendidas


cribada = lote_cribado(N)
for nombre, xs in (("uniforme", uniforme), ("normal", normal), ("cribada", cribada)):
    sigma = 100 * statistics.pstdev(xs)
    dentro_1 = 100 * sum(abs(x) <= 0.01 for x in xs) / len(xs)
    print(f"{nombre:9s} σ = {sigma:.2f} %   dentro de ±1 %: {dentro_1:.1f} %")

print(round(100 * 0.05 / math.sqrt(3), 2))  # => 2.89
proceso = statistics.NormalDist(0, 0.02)
print(round(100 * (proceso.cdf(0.01) - proceso.cdf(-0.01)), 1))  # => 38.3
```

```text
uniforme  σ = 2.90 %   dentro de ±1 %: 20.1 %
normal    σ = 1.66 %   dentro de ±1 %: 44.9 %
cribada   σ = 2.40 %   dentro de ±1 %: 0.0 %
```

Los datos son de muestra, generados con semilla fija. La uniforme da σ ≈ 2,89 %, como dice la fórmula; la normal, 1,67 % (5 %/3); y la cribada, 2,4 %, sin una sola pieza dentro del 1 %. En el proceso cribado, el 38,3 % de lo fabricado se vende como 1 % y el resto como 5 %.

![Tres histogramas apilados, con el mismo eje horizontal del error relativo de −5 % a +5 % y 20 000 resistencias de muestra cada uno. Arriba, la población uniforme: barras de la misma altura en toda la ventana. En medio, la normal con los límites en ±3σ: una campana alta en el centro que se apaga hacia los bordes. Abajo, la cribada: dos jorobas entre el 1 % y el 5 % a cada lado y un hueco vacío entre −1 % y +1 %, sombreado y rotulado «vendidas como 1 %». Las tres cumplen la misma tolerancia del 5 %.](figures/06-tolerance-populations.svg "Tres poblaciones que cumplen el mismo «±5 %»: la tolerancia es un límite, no una distribución")

¿Cuál es la de tus resistencias? No lo sabes sin medir. La cribada tiene mala fama en los foros y aparece en textos clásicos, pero la fabricación actual de resistencias de película suele **ajustar con láser** cada pieza hacia su valor nominal, y entonces las «del 5 %» salen casi tan centradas como las del 1 %: lo que cambia es cuánto se esmera el ajuste. Una pista en la hoja de datos de la serie RC_L de Yageo (resistencias de chip de película gruesa, especificación V.12 de agosto de 2022): para una 0603 de entre 10 Ω y 10 MΩ da el mismo coeficiente de temperatura, ±100 ppm/°C, para las del 5 % y las del 1 %. Es el mismo material con otro ajuste o con otra selección, y la hoja no dice cuál. La sección «En la mesa» te pide medir veinte resistencias para averiguarlo con las tuyas.

La consecuencia práctica es doble. Para un cálculo que tiene que **garantizar** algo, solo vale el límite, y por eso existe el peor caso. Para un cálculo estadístico, la distribución que supongas cambia el resultado, y tienes que decir cuál has supuesto.

## El peor caso extremo

El **análisis de peor caso extremo** (*extreme value analysis*) pone cada componente en el extremo de su tolerancia que más empuja la salida en una dirección, y luego en la otra. Si la salida cumple en los dos extremos, cumple con cualquier combinación de piezas que respete sus tolerancias. Es la única garantía que existe sin medir.

El primer ejemplo es un divisor que lleva 12 V nominales a la entrada de un ADC: R1 = 30 kΩ arriba y R2 = 10 kΩ abajo, 3 V a la salida. Con n componentes hay 2ⁿ combinaciones de extremos (las **esquinas**), y con pocos componentes basta con probarlas todas:

```python
import itertools


def divisor(vin, r1, r2):
    return vin * r2 / (r1 + r2)


def peor_caso(f, nom, tol):
    """Evalúa f en las 2^n esquinas: cada parámetro en su mínimo o en su máximo."""
    salidas = []
    for signos in itertools.product((-1, 1), repeat=len(nom)):
        x = {k: v * (1 + s * tol[k]) for (k, v), s in zip(nom.items(), signos)}
        salidas.append(f(**x))
    return min(salidas), max(salidas)


DIV = {"vin": 12.0, "r1": 30e3, "r2": 10e3}
TOL_DIV = {"vin": 0.0, "r1": 0.01, "r2": 0.01}
bajo, alto = peor_caso(divisor, DIV, TOL_DIV)
print(divisor(**DIV), round(bajo, 4), round(alto, 4))  # => 3.0 2.9552 3.0452
print(round(100 * (alto / 3 - 1), 2))  # => 1.51
```

Con resistencias al 1 %, la salida puede separarse un 1,51 % del nominal: el peor caso es R2 alta y R1 baja (o al revés), no las dos altas. Esto es lo que se equivoca a mano con frecuencia: subir las dos resistencias a la vez no mueve un divisor, porque el cociente no cambia. Por eso se prueban las esquinas con un programa y no con la intuición.

Las esquinas bastan cuando la salida es **monótona** en cada parámetro: si subir R2 siempre sube la salida, el extremo está en un borde. No siempre es así. Hay circuitos cuya salida tiene un máximo o un mínimo en el interior de la ventana, y entonces el peor (o el mejor) caso no está en ninguna esquina. El ejemplo de este capítulo es el filtro de doble T de más abajo: su atenuación es infinita con los valores nominales exactos y empeora en cuanto cualquier componente se mueve, en cualquier dirección. Las esquinas te dirán cuánto empeora, pero nunca verán el valor del centro. Si sospechas que la función no es monótona, recorre también el interior (una rejilla o un Monte Carlo) o estudia la función.

El peor caso tiene un defecto conocido: supone que todas las piezas conspiran a la vez, algo que casi nunca ocurre con muchas piezas independientes. Con veinte componentes, el peor caso puede pedirte piezas cinco veces mejores de lo necesario. Por eso se reserva para lo que **no se puede permitir fallar** (una protección, un umbral de seguridad, un margen de tensión que destruye algo) o para circuitos con pocas piezas, donde tampoco sale tan caro.

## Sensibilidades

Antes de comprar piezas mejores hay que saber **cuál** pieza importa. La **sensibilidad** de una salida y a un parámetro x es el cambio relativo de y por cada cambio relativo de x:

S = (∂y/∂x)·(x/y)

Una sensibilidad de 0,75 significa que si x sube un 1 %, y sube un 0,75 %; una de −1, que y baja lo mismo que x sube. Se calcula a mano derivando, o, para cualquier función, con un cambio pequeño:

```python
def sensibilidades(f, nom, h=1e-6):
    """S = (∂f/∂x)·(x/f) para cada parámetro, con una diferencia finita relativa h."""
    y0 = f(**nom)
    s = {}
    for k in nom:
        x = dict(nom)
        x[k] *= 1 + h
        s[k] = (f(**x) / y0 - 1) / h
    return s


S_DIV = sensibilidades(divisor, DIV)
print({k: round(v, 3) for k, v in S_DIV.items()})  # => {'vin': 1.0, 'r1': -0.75, 'r2': 0.75}
lineal = sum(abs(S_DIV[k]) * TOL_DIV[k] for k in DIV)
print(round(100 * lineal, 2))  # => 1.5
```

Para el divisor, S(R2) = R1/(R1 + R2) = 0,75 y S(R1) = −0,75: a mano sale igual. La suma de |S|·tolerancia, 1,5 %, es la **aproximación lineal** del peor caso; con tolerancias pequeñas coincide con las esquinas (1,51 %), y con tolerancias grandes se separa porque la función se curva. Dos lecturas útiles:

- La sensibilidad a la tensión de entrada es 1: un divisor no corrige nada de lo que le llega. Si los 12 V vienen de una batería que va de 10,5 a 14,4 V, las resistencias al 1 % son irrelevantes al lado de eso, y lo que hay que hacer es medir la batería con una referencia, no comprar resistencias al 0,1 %.
- Un divisor con R2 ≫ R1 (un cociente cercano a 1) tiene sensibilidades pequeñas: S(R2) = R1/(R1 + R2) tiende a cero. Los divisores que dividen mucho son los sensibles.

Las sensibilidades también son la herramienta del capítulo 27 de *Analógica* para la ganancia de un amplificador. Su mejor uso es el de **ordenar**: calcula todas, multiplica cada una por la tolerancia de su pieza y mira cuál manda. Casi siempre una o dos partidas se comen el presupuesto entero.

## El regulador ajustable: cuando la referencia manda

El segundo ejemplo es el regulador ajustable de tres patillas de toda la vida, el LM317 (el capítulo 5 de *Electrónica de potencia* explica cómo funciona por dentro un regulador lineal en serie). La hoja de datos de Texas Instruments (SLVS044Z, revisión de abril de 2025) da su salida como

V_OUT = 1,25 V·(1 + R2/R1) + I_ADJ·R2

y, en la tabla de características eléctricas, la tensión de referencia entre 1,2 y 1,3 V (1,25 típica) en todo el margen de tensión entre entrada y salida (3 a 40 V), de corriente (10 mA a 1,5 A) y de potencia (hasta 20 W); y la corriente de la patilla de ajuste, I_ADJ, de 50 µA típica y 100 µA máxima. La referencia es, por tanto, un ±4 %. Con R1 = 240 Ω y R2 = 720 Ω, la cuenta ingenua da 1,25·4 = 5 V:

```python
def lm317(vref, iadj, r1, r2):
    return vref * (1 + r2 / r1) + iadj * r2


REG = {"vref": 1.25, "iadj": 50e-6, "r1": 240.0, "r2": 720.0}
TOL_REG = {"vref": 0.04, "iadj": 1.0, "r1": 0.01, "r2": 0.01}   # I_ADJ de 0 a 100 µA
print(round(lm317(**REG), 3))  # => 5.036
print([round(v, 3) for v in peor_caso(lm317, REG, TOL_REG)])  # => [4.729, 5.352]
S_REG = sensibilidades(lm317, REG)
print({k: round(v, 3) for k, v in S_REG.items()})  # => {'vref': 0.993, 'iadj': 0.007, 'r1': -0.745, 'r2': 0.752}
sin_resistencias = dict(TOL_REG, r1=0.0, r2=0.0)
print([round(v, 3) for v in peor_caso(lm317, REG, sin_resistencias)])  # => [4.8, 5.272]
```

Tres cosas que no se ven con la fórmula ingenua:

- El nominal no es 5 V sino 5,036 V: los 50 µA típicos de I_ADJ por los 720 Ω de R2 suman 36 mV. Y como I_ADJ puede llegar a 100 µA, el borde superior se va 72 mV por encima.
- La sensibilidad a la referencia es casi 1 y su tolerancia es el 4 %: es la partida que manda. Las resistencias pesan 0,75 cada una con su 1 %.
- Con resistencias **perfectas**, el peor caso sigue entre 4,80 y 5,27 V. Si el sensor que alimentas admite 5 V ± 5 % (4,75 a 5,25 V), este diseño no lo garantiza ni con resistencias de laboratorio. Comprar resistencias al 0,1 % no arregla nada.

El primer paso barato es **centrar** el diseño: elegir R2 para que el centro de la ventana caiga en 5 V. Con I_ADJ entre 0 y 100 µA, el centro es 50 µA, y R2 sale de 1,25·(1 + R2/240) + 50 µA·R2 = 5:

```python
r2_ideal = (5 - 1.25) / (1.25 / 240 + 50e-6)
print(round(r2_ideal, 1))  # => 713.2
CENTRADO = dict(REG, r2=715.0)                                    # el valor E96 más cercano
print(round(lm317(**CENTRADO), 3))  # => 5.01
print([round(v, 3) for v in peor_caso(lm317, CENTRADO, TOL_REG)])  # => [4.704, 5.323]
```

Centrado (5,01 V con el valor E96), el peor caso queda casi simétrico, de 4,70 a 5,32 V: algo más de un ±6 %. Sigue sin caber en ±5 %, y no cabrá nunca mientras la referencia tenga un ±4 % y las resistencias añadan su parte. Ese es el veredicto honesto del peor caso. Las salidas son tres: una referencia mejor (otro regulador, o un regulador fijo de 5 V con mejor tolerancia), un ajuste en fábrica con un trimmer (que quita la tolerancia inicial, pero no la deriva ni el envejecimiento, más abajo), o aceptar que una fracción pequeña de placas se salga si la estadística dice que es lo bastante pequeña. Para eso hace falta la estadística.

## La suma en cuadratura

Si los errores son **independientes**, no se suman sus límites sino sus varianzas. Cada componente aporta a la salida su desviación típica multiplicada por su sensibilidad, y la desviación típica de la salida es

σ_y/y = √( Σ (Sᵢ·σᵢ)² )

Es la **suma en cuadratura** o RSS (*root sum of squares*). Viene de que la varianza de una suma de variables independientes es la suma de sus varianzas, y la aproximación lineal (las sensibilidades) convierte la salida en esa suma. Tres condiciones, que conviene decir siempre que se usa:

1. **Independencia**: dos resistencias del mismo rollo, o de la misma red, pueden estar correladas. Si derivan juntas con la temperatura, el cociente de un divisor no se mueve y la cuadratura exagera; si un error común las empuja en contra de lo que esperas, la cuadratura se queda corta.
2. **Linealidad**: las sensibilidades valen para cambios pequeños. Con tolerancias grandes o funciones muy curvas, se separa del resultado real.
3. **Muchos términos parecidos**, si además quieres decir «el 99,7 % está dentro de ±3σ»: eso supone que la salida es normal, lo que el teorema central del límite da cuando muchas contribuciones parecidas se suman. Con una partida dominante uniforme, la salida es casi uniforme, y sus «3σ» caen fuera de la ventana real.

```python
def rss(s, sigmas):
    return math.sqrt(sum((s[k] * sigmas[k]) ** 2 for k in s))


SIGMA_DIV = {k: t / math.sqrt(3) for k, t in TOL_DIV.items()}     # uniformes
print(round(100 * rss(S_DIV, SIGMA_DIV), 3), round(300 * rss(S_DIV, SIGMA_DIV), 2))  # => 0.612 1.84

S_CEN = sensibilidades(lm317, CENTRADO)
SIGMA_REG = {"vref": 0.04 / 3, "iadj": 1.0 / math.sqrt(3), "r1": 0.01 / math.sqrt(3), "r2": 0.01 / math.sqrt(3)}
print(round(100 * rss(S_CEN, SIGMA_REG), 2))  # => 1.51
```

En el divisor, 3σ = 1,84 %, **más** que el peor caso de 1,51 %. No es un error de cuentas: con dos resistencias uniformes, la salida no es normal sino triangular, sin colas, y su «3σ» se sale de lo que físicamente puede pasar. Es la tercera condición incumplida. Para el LM317 centrado, suponiendo la referencia normal con los límites en ±3σ, sale σ = 1,51 %: 3σ = 4,5 %, justo dentro del ±5 %. Pero esa cifra depende entera de la suposición sobre la referencia, que la hoja de datos no da.

## Monte Carlo en Python

El Monte Carlo no aproxima nada: monta en el ordenador miles de circuitos con piezas sorteadas según la distribución que supongas, calcula la salida exacta de cada uno y cuenta. No necesita linealidad, ni normalidad, ni que la función sea monótona; solo necesita que le digas cómo se reparte cada pieza, y ahí está su debilidad: el resultado no es mejor que esas suposiciones.

Para el LM317 centrado, con las resistencias uniformes en ±1 %, I_ADJ uniforme entre 0 y 100 µA (prudente: la hoja solo da típica y máxima) y dos hipótesis para la referencia: normal con los límites a ±3σ, o uniforme en toda su ventana:

```python
def montecarlo(f, sorteos, n, semilla):
    """n circuitos al azar: sorteos es un diccionario de funciones que reciben el generador."""
    azar = random.Random(semilla)
    return [f(**{k: sortea(azar) for k, sortea in sorteos.items()}) for _ in range(n)]


def resistencia(nominal, tol):
    return lambda azar: nominal * (1 + azar.uniform(-tol, tol))


BASE = {
    "iadj": lambda azar: azar.uniform(0, 100e-6),
    "r1": resistencia(240.0, 0.01),
    "r2": resistencia(715.0, 0.01),
}
vref_normal = dict(BASE, vref=lambda azar: azar.gauss(1.25, 0.05 / 3))
vref_uniforme = dict(BASE, vref=lambda azar: azar.uniform(1.2, 1.3))


def informe(salidas, lo=4.75, hi=5.25):
    fuera = sum(not lo <= v <= hi for v in salidas)
    salidas = sorted(salidas)
    n = len(salidas)
    return round(salidas[n // 1000], 3), round(salidas[-n // 1000 - 1], 3), fuera


normal_ref = montecarlo(lm317, vref_normal, 20_000, semilla=317)
uniforme_ref = montecarlo(lm317, vref_uniforme, 20_000, semilla=317)
print(informe(normal_ref))  # => (4.778, 5.255, 32)
print(informe(uniforme_ref))  # => (4.747, 5.279, 183)
```

Cada `informe` da el percentil 0,1 %, el 99,9 % y cuántas de las 20 000 placas simuladas se salen de 4,75–5,25 V. Con la referencia normal, 32 de 20 000 (0,16 %); con la referencia uniforme, 183 (0,9 %). Las dos hipótesis son compatibles con la hoja de datos, y el resultado cambia casi seis veces. Fíjate también en que ninguna de las dos da cero: el diseño centrado con resistencias al 1 % pierde entre dos y nueve placas de cada mil. El Monte Carlo no te salva de saber de dónde salen tus números: te obliga a decirlos.

![Dos histogramas, uno encima del otro, de la tensión de salida de 20 000 reguladores LM317 simulados con R1 = 240 Ω y R2 = 715 Ω al 1 %, con el mismo eje de 4,65 a 5,35 V. Arriba, en azul, con la referencia normal: una campana centrada en 5,0 V cuyas colas llegan, muy finas, hasta unos 4,78 y 5,26 V. Abajo, en amarillo, con la referencia uniforme: una meseta casi plana entre unos 4,83 y 5,17 V con bordes inclinados que bajan hasta unos 4,74 y 5,29 V. En los dos, dos líneas verticales continuas marcan la especificación del sensor, 4,75 y 5,25 V, y dos discontinuas, más afuera, el peor caso, 4,70 y 5,32 V. Los bordes de la meseta cruzan los límites de la especificación; de la campana solo asoman fuera unas pocas piezas](figures/06-regulator-mc.svg "El mismo regulador con dos suposiciones para la referencia: la hoja de datos solo da los límites")

Un aviso sobre cuántas simulaciones hacen falta. Una fracción estimada contando, p = k/n, tiene un error típico de √(p·(1 − p)/n). Con 32 fallos en 20 000, el resultado es «0,16 % más o menos 0,03 %», no «exactamente 0,16 %»; con 2 fallos sería «entre 0 y unos 5 por cada 20 000». Para afirmar que fallan menos de una placa por millón, necesitarías varios millones de simulaciones, o, mejor, un cálculo analítico de la cola o una técnica de muestreo dirigida a los extremos. Para la mayoría de los diseños, lo que el Monte Carlo te da bien es la **forma** de la distribución y su parte central; las colas extremas, mal.

```python
for k, n in ((32, 20_000), (183, 20_000)):
    p = k / n
    print(f"{100 * p:.3f} % ± {100 * math.sqrt(p * (1 - p) / n):.3f} %")
```

```text
0.160 % ± 0.028 %
0.915 % ± 0.067 %
```

El mismo Monte Carlo deja ver lo que pasa con la población cribada de antes. En el divisor de 12 V a 3 V, con dos resistencias «al 5 %» cribadas, el error de la salida nunca puede ser pequeño si las dos se equivocan en el mismo sentido relativo… pero sí cuando se compensan. La salida es una mezcla rara que ninguna fórmula de cuadratura describe:

```python
def divisor_con(poblacion, n, semilla):
    azar = random.Random(semilla)
    salidas = []
    for _ in range(n):
        r1 = 30e3 * (1 + azar.choice(poblacion))
        r2 = 10e3 * (1 + azar.choice(poblacion))
        salidas.append(divisor(12.0, r1, r2) / 3 - 1)
    return salidas


for nombre, poblacion in (("uniforme", uniforme), ("normal", normal), ("cribada", cribada)):
    errores = divisor_con(poblacion, 20_000, semilla=7)
    dentro = sum(abs(e) <= 0.01 for e in errores) / len(errores)
    print(f"{nombre:9s} σ = {100 * statistics.pstdev(errores):.2f} %   dentro de ±1 %: {100 * dentro:.1f} %")
```

```text
uniforme  σ = 3.04 %   dentro de ±1 %: 25.0 %
normal    σ = 1.76 %   dentro de ±1 %: 42.5 %
cribada   σ = 2.55 %   dentro de ±1 %: 34.7 %
```

Con la población cribada, el 34,7 % de los divisores sale dentro del ±1 % aunque ninguna de sus resistencias lo esté, más que con las uniformes: son los casos en que las dos se equivocan en el mismo sentido y el cociente se conserva, y con el hueco central esos casos abundan. Por eso un histograma de la salida no se parece al de las piezas, y por eso la σ de las piezas no basta para predecir la salida.

## Monte Carlo en ngspice

Cuando la salida no tiene una fórmula cómoda, se simula el circuito entero. El capítulo 22 de *Analógica* hizo el Monte Carlo de un Sallen-Key en ngspice: `alter` cambia un componente, `sunif(0)` da un número uniforme entre −1 y 1, `sgauss(0)` uno normal de desviación típica 1, y `set rndseed` fija la semilla para que la simulación se pueda repetir. Aquí el filtro es otro, elegido porque es **extremadamente sensible**: el **doble T**, un filtro de rechazo de banda pasivo con dos ramas en forma de T. Una rama tiene R, R y 2C a masa; la otra, C, C y R/2 a masa. Con los valores exactos, a la frecuencia f₀ = 1/(2πRC) las dos ramas entregan señales iguales y opuestas que se anulan del todo: atenuación infinita. Se usa para quitar una frecuencia concreta, como el zumbido de 50 Hz o la portadora de un convertidor.

Con R = 10 kΩ y C = 10 nF, f₀ = 1591,5 Hz. R/2 y 2C se hacen con dos piezas iguales en paralelo, así que el filtro tiene ocho componentes. Las resistencias al 1 % y los condensadores al 5 %, con distribución normal y los límites en ±3σ; se mide la atenuación exactamente a f₀, que es lo que importa si lo que quieres quitar está en esa frecuencia:

```spice
Monte Carlo del doble T de 1,59 kHz: resistencias al 1 %, condensadores al 5 %
Vin in 0 dc 0 ac 1
R1 in a 10k
R2 a out 10k
R3a b 0 10k
R3b b 0 10k
C1 in b 10n
C2 b out 10n
C3a a 0 10n
C3b a 0 10n
Rcarga out 0 10meg
.control
set rndseed=6
let const.at = vector(200)
let const.k = 0
dowhile const.k < 200
  alter R1 = 10k*(1 + 0.01/3*sgauss(0))
  alter R2 = 10k*(1 + 0.01/3*sgauss(0))
  alter R3a = 10k*(1 + 0.01/3*sgauss(0))
  alter R3b = 10k*(1 + 0.01/3*sgauss(0))
  alter C1 = 10n*(1 + 0.05/3*sgauss(0))
  alter C2 = 10n*(1 + 0.05/3*sgauss(0))
  alter C3a = 10n*(1 + 0.05/3*sgauss(0))
  alter C3b = 10n*(1 + 0.05/3*sgauss(0))
  ac lin 1 1591.549 1591.549
  let const.at[const.k] = vdb(out)[0]
  let const.k = const.k + 1
  destroy
end
setplot const
let peor = vecmax(at)
let mediana_aprox = mean(at)
let mejores_40 = 100*mean(at lt -40)
print peor  $ => -37,2 ±0,1
print mediana_aprox  $ => -48,2 ±0,1
print mejores_40  $ => 96 ±0,5
.endc
.end
```

De 200 filtros simulados, el peor solo atenúa 37 dB a f₀, la media de las atenuaciones en dB es de unos −48 dB y el 96 % pasa de 40 dB. La atenuación «infinita» de la teoría se queda en algo entre 40 y 70 dB en la práctica, porque cualquier desajuste hace que las dos ramas ya no se anulen del todo y, además, mueve la frecuencia del mínimo. La figura lo enseña con las curvas de treinta de esos filtros, calculadas con las mismas tolerancias.

![Gráfica de la atenuación del filtro de doble T, en dB de −80 a 0, frente a la frecuencia de 1200 a 2100 Hz en escala logarítmica. La curva nominal, en azul y más gruesa, baja desde unos −17 dB en los bordes hasta un pico estrecho y profundo que se sale del eje por abajo justo en 1591 Hz. Treinta curvas grises más finas, una por filtro con componentes al azar, coinciden con ella lejos del mínimo, pero sus mínimos quedan entre unos −40 y −78 dB y desplazados alrededor de un 1 % a izquierda y derecha de 1591 Hz. Una línea vertical discontinua marca f₀ = 1591 Hz](figures/06-twin-t-mc.svg "Treinta filtros de doble T con resistencias al 1 % y condensadores al 5 %: el mínimo se queda en unas decenas de dB y se desplaza")

Esta es la situación en la que el peor caso por esquinas engaña dos veces. Por un lado, el valor nominal (atenuación infinita) es inalcanzable en la práctica, y ningún análisis de esquinas lo pone en duda porque ni siquiera mira el centro. Por otro, la atenuación es una función con un máximo en el centro y **no monótona**: nada garantiza que la peor combinación de piezas esté en una esquina, y para saberlo habría que recorrer también el interior. Para un circuito así, Monte Carlo o nada.

Dos consejos de ngspice para estos bucles. Las variables que tienen que sobrevivir a cada `ac` o `tran` van al plot `const` (`let const.at = …`), porque cada análisis crea un plot nuevo y los `let` normales se quedan en el anterior. Y `destroy` borra el plot del análisis al terminar cada vuelta, para que doscientas simulaciones no llenen la memoria.

## La deriva con la temperatura

Una tolerancia es lo que vale la pieza **el día que la compras, a 25 °C**. Luego cambia con la temperatura, y la hoja de datos lo dice con un coeficiente en partes por millón por grado (ppm/°C, a veces ppm/K, que es lo mismo). 100 ppm/°C significan un 0,01 % por grado: un 0,4 % con 40 °C de diferencia. Algunas cifras reales:

| Componente | Coeficiente de temperatura | Fuente |
|---|---|---|
| Resistencia de película de carbono, 5 %, CFR-25 de Yageo, por debajo de 100 kΩ | de −500 a +350 ppm/°C | hoja de la serie CFR, V.2, septiembre de 2023, tabla 2 |
| La misma, de 100 kΩ a 1 MΩ | de −700 a 0 ppm/°C | la misma tabla |
| Resistencia de chip de película gruesa, RC0603 de Yageo, 10 Ω–10 MΩ | ±100 ppm/°C | serie RC_L, V.12, tabla 2 |
| Resistencia de película metálica MBB 0207 de Vishay, 1 % | ±50 ppm/K (o ±25 por encargo) | documento 28766, revisión de julio de 2018 |
| Cerámico de clase 1, C0G (NP0) | 0 ± 30 ppm/°C | definición de la clase en la norma EIA |
| Cerámico de clase 2, X7R | ±15 % entre −55 y 125 °C | definición de la clase en la norma EIA |

Fíjate en el formato de la de carbono: no es simétrico («de −500 a +350») y empeora con el valor. Y en el X7R: no es un coeficiente, es una banda entera. Un X7R puede perder casi todo su 15 % en cualquier punto de su rango; si un filtro necesita estabilidad, va con C0G o con condensadores de película (el capítulo 22 de *Analógica*).

Lo que importa en un circuito es otra vez la sensibilidad. En el divisor, si las dos resistencias tuvieran exactamente el mismo coeficiente, el cociente no se movería: el cambio común se cancela. Pero una ventana de «−500 a +350» no promete que dos piezas tengan el mismo; en el peor caso, una está en un extremo y la otra en el otro:

```python
def deriva_divisor(tc1, tc2, dt):
    """Cambio relativo de la salida del divisor de 30 k/10 k con coeficientes tc (por °C)."""
    return divisor(12.0, 30e3 * (1 + tc1 * dt), 10e3 * (1 + tc2 * dt)) / 3 - 1


for nombre, lo, hi in (("carbono", -500e-6, 350e-6), ("película", -50e-6, 50e-6)):
    peor = max(abs(deriva_divisor(a, b, 40)) for a in (lo, hi) for b in (lo, hi))
    print(f"{nombre}: {100 * peor:.2f} % con 40 °C")
print(round(100 * deriva_divisor(350e-6, 350e-6, 40), 3))  # => 0.0
```

```text
carbono: 2.58 % con 40 °C
película: 0.30 % con 40 °C
```

Con resistencias de carbono, 40 °C de calentamiento pueden mover la salida del divisor un 2,6 %, más que la tolerancia inicial del 1 %. Con película metálica de ±50 ppm/K, un 0,3 %. Si las dos derivan igual, cero: por eso las **redes de resistencias** (varias resistencias en el mismo sustrato, fabricadas a la vez) especifican aparte un coeficiente de *seguimiento* entre ellas, mucho menor que el absoluto.

En el LM317, la tabla da la «estabilidad con la temperatura» de la salida en todo el rango de temperatura de la unión: un 1 % típico en la versión nueva del chip y un 0,7 % en la antigua, sin máximo. Una cifra típica sin máximo no sirve para el peor caso; solo para hacerse una idea.

## El envejecimiento

Las piezas también cambian con el tiempo, sobre todo con calor y con carga. Tampoco aquí hay que inventar: las hojas de datos lo dan, pero hay que leer las condiciones.

- La MBB 0207 de Vishay da el **cambio máximo de resistencia a la potencia nominal** (0,4 W a 70 °C de ambiente, con la película a 125 °C): 0,25 % a las 1000 h, 0,5 % a las 8000 h y 1,5 % a las 225 000 h, en el modo estándar. La propia hoja aclara que estas resistencias no tienen una vida limitada: lo que define su «vida funcional» es cuánta deriva admite tu circuito. Y a una fracción de su potencia, con la película más fría, derivan mucho menos.
- La CFR-25 de carbono da los ensayos de la norma IEC 60115-1 con el cambio que admite cada uno: tras 1000 h a 70 °C con la tensión nominal, hasta ±(3 % + 0,05 Ω); tras 56 días a 40 °C y 90–95 % de humedad con carga, lo mismo. Son límites de aceptación de un ensayo duro, no una deriva típica, pero son lo que el fabricante garantiza.
- El LM317 da una **estabilidad a largo plazo** del 0,3 % típico y el 1 % máximo por cada 1000 h, con la unión a 25 °C.

Los números de Vishay tienen una forma interesante: de 1000 a 8000 h (ocho veces más tiempo), la deriva se duplica; de 8000 a 225 000 h (28 veces más), se triplica. No es una recta. Si la deriva sigue una ley de potencia, ΔR ∝ tⁿ, el exponente sale de cualquiera de los dos tramos:

```python
for (t1, d1), (t2, d2) in (((1000, 0.25), (8000, 0.5)), ((8000, 0.5), (225_000, 1.5))):
    n = math.log(d2 / d1) / math.log(t2 / t1)
    print(round(n, 3))
deriva_10_anos = 0.25 * (87_660 / 1000) ** (1 / 3)
print(round(deriva_10_anos, 2))  # => 1.11
```

```text
0.333
0.329
```

Las dos dan n ≈ 1/3: la deriva crece con la raíz cúbica del tiempo, rápida al principio y cada vez más lenta. Es la forma que se espera de un proceso que se frena solo, como una capa de óxido que crece y protege lo que tiene debajo, aunque la hoja no dice cuál es el mecanismo. Diez años a potencia nominal (87 660 h) dan, con esa ley, 1,1 %. Úsalo con cuidado: es una interpolación de tres puntos de una tabla, no una ley que el fabricante garantice, y fuera de su rango no hay nada que la respalde. Las reglas de temperatura que aceleran el envejecimiento (Arrhenius) las explica el capítulo 4.

## El presupuesto de fin de vida

Ahora se puede contestar a la pregunta de verdad: ¿el regulador de 5 V centrado cumple **durante toda su vida**? Hay que sumar tres familias de errores: la tolerancia inicial, la deriva con la temperatura y el envejecimiento. Para el LM317 con resistencias de película metálica al 1 % de ±50 ppm/K, 40 °C por encima de la temperatura de referencia y 1000 h de funcionamiento:

```python
partidas = [
    # (nombre, error relativo máximo de la salida, ¿lo quita un ajuste en fábrica?)
    ("referencia, ±4 % (incluye línea, carga y potencia)", 0.04 * abs(S_CEN["vref"]), True),
    ("I_ADJ, de 0 a 100 µA", 50e-6 * 715 / 5.004, True),
    ("tolerancia de R1 y R2, ±1 %", 0.01 * (abs(S_CEN["r1"]) + abs(S_CEN["r2"])), True),
    ("temperatura de R1 y R2, ±50 ppm/K × 40 K", 2 * 0.75 * 50e-6 * 40, False),
    ("envejecimiento del LM317, máx. 1 %/1000 h", 0.01, False),
    ("envejecimiento de R1 y R2, máx. 0,25 %/1000 h", 2 * 0.75 * 0.0025, False),
]
for nombre, e, ajustable in partidas:
    print(f"{nombre:52s} {100 * e:5.2f} %  {'ajuste' if ajustable else ''}")


def totales(errores):
    return round(100 * sum(errores), 2), round(100 * math.sqrt(sum(e * e for e in errores)), 2)


print(totales([e for _, e, _ in partidas]))  # => (7.85, 4.44)
print(totales([e for _, e, a in partidas if not a]))  # => (1.68, 1.11)
```

```text
referencia, ±4 % (incluye línea, carga y potencia)    3.97 %  ajuste
I_ADJ, de 0 a 100 µA                                  0.71 %  ajuste
tolerancia de R1 y R2, ±1 %                           1.49 %  ajuste
temperatura de R1 y R2, ±50 ppm/K × 40 K              0.30 %  
envejecimiento del LM317, máx. 1 %/1000 h             1.00 %  
envejecimiento de R1 y R2, máx. 0,25 %/1000 h         0.38 %  
```

Sin ajustar, el peor caso suma un ±7,9 % (±4,4 % en cuadratura, que aquí es optimista porque la referencia domina). Con un trimmer que ajuste cada placa a 5,00 V en fábrica, desaparecen las tres primeras partidas y quedan ±1,7 % en el peor caso: cabe de sobra en ±5 %, incluso sumando la resolución del ajuste y el propio trimmer. Falta una partida que la tabla no puede dar: la deriva del LM317 con la temperatura, que solo tiene un valor típico (1 %). Si la sumas como si fuera un máximo, el total sigue en ±2,7 %.

Dos detalles de esta tabla que se olvidan con facilidad:

- Las partidas de envejecimiento son **por cada 1000 h**, y un aparato encendido siempre suma 8766 h al año. Con la ley de la raíz cúbica, las resistencias llegarían a algo más del 1 % en diez años a potencia nominal; trabajando con milivatios, mucho menos. El LM317 solo da la cifra de 1000 h, y extrapolarla es una suposición que hay que declarar.
- Un ajuste en fábrica con un trimmer mete una pieza mecánica nueva, que también deriva, vibra y se oxida (el capítulo 3 cuenta cómo mueren los contactos). Para muchos productos es mejor una referencia más precisa que un trimmer.

## Diseñar contra las tolerancias

Lo que deja todo esto, como lista para cuando diseñes:

- **Encuentra la partida que manda** con las sensibilidades antes de comprar nada. En el LM317, la referencia; en el divisor de la batería, la batería. Mejorar lo que no manda es tirar el dinero.
- **Centra** el diseño en la ventana real, no en la fórmula ingenua: I_ADJ, corrientes de polarización, caídas en conectores.
- **Prefiere los cocientes**: un circuito que depende de R2/R1 se puede hacer con una red de resistencias de buen seguimiento; uno que depende de R·C absoluto necesita piezas buenas de verdad.
- **Elige topologías poco sensibles**. El doble T pasivo es el ejemplo de lo contrario; un filtro de segundo orden activo con Q baja apenas nota sus tolerancias (el capítulo 22 de *Analógica*).
- **Separa lo que se calibra de lo que no**: la tolerancia inicial se quita con un ajuste o con una calibración en el firmware (el capítulo 27 de *Analógica*); la deriva y el envejecimiento, no. Para estos últimos, el coeficiente de temperatura y la estabilidad a largo plazo pesan más que la tolerancia del 1 % o del 0,1 %.
- **Deja margen en la prueba de producción**: si tu multímetro de fábrica tiene un ±0,5 % de incertidumbre, el límite de aceptación de una salida de 5 V ± 5 % es 5 V ± 4,5 %, o aceptarás placas malas que midieron bien por suerte.
- **Escribe las suposiciones**: «referencia normal con los límites en ±3σ», «resistencias uniformes», «40 °C por encima de 25 °C». Un número de fiabilidad sin sus suposiciones no se puede revisar.

## En la mesa

Averigua qué distribución tienen **tus** resistencias. Toma veinte resistencias de 10 kΩ al 5 % de la misma bolsa (de película de carbono, las baratas) y mide cada una con el multímetro en la escala de 20 kΩ, con las puntas bien apretadas y sin tocar las patillas con los dedos (tu cuerpo, en paralelo, se nota a partir de unos cientos de kilohmios). Antes, mide la resistencia de las propias puntas en cortocircuito y réstala. Apunta los veinte valores y deja las resistencias ordenadas y etiquetadas: el proyecto del capítulo 11 las usa.

La precisión de tu multímetro importa: si su hoja dice ±(0,8 % + 2 dígitos) en esa escala, un error común del 0,8 % desplaza todas tus medidas a la vez (no cambia la forma del histograma, sí su centro). Por eso lo que interesa aquí es la dispersión entre piezas, no el valor absoluto.

Analízalas con este programa. Los valores del bloque son **de muestra** (generados con semilla fija para que el código se pueda comprobar); pon los tuyos:

```python
azar_muestra = random.Random(2026)
medidas = [round(10_000 * (1 + azar_muestra.gauss(0.004, 0.006)), 0) for _ in range(20)]
errores = [100 * (m / 10_000 - 1) for m in medidas]
media = statistics.mean(errores)
s = statistics.stdev(errores)
print(round(media, 2), round(s, 2))  # => 0.32 0.65
print(round(min(errores), 2), round(max(errores), 2))  # => -0.79 1.25
print(sum(abs(e) <= 1 for e in errores), "de 20 dentro del ±1 %")  # => 17 de 20 dentro del ±1 %

azar_u = random.Random(1)
veces = 0
for _ in range(10_000):
    simuladas = [azar_u.uniform(-5, 5) for _ in range(20)]
    if max(abs(x) for x in simuladas) <= max(abs(e) for e in errores):
        veces += 1
print(veces)  # => 0
```

La muestra se comporta como suelen comportarse las resistencias de película modernas: centradas un poco por encima del nominal (+0,3 %) y con una dispersión de 0,65 %, muy por dentro de su 5 %; 17 de 20 caen en el 1 %. La última parte contesta a «¿podrían ser uniformes en ±5 %?»: de 10 000 lotes de veinte resistencias uniformes simulados, ninguno queda tan concentrado. Con tus datos, mira tres cosas: si hay un hueco en el centro (población cribada), si la dispersión es mucho menor que la tolerancia (ajuste con láser) y si el centro está desplazado (un error del multímetro o del proceso). Una bolsa de otra compra puede dar otra cosa: no generalices a partir de un lote.

## Avería

Revisas un diseño que ya está en producción: un LM317 con R1 = 240 Ω y R2 = 720 Ω, ambas de carbono al 5 %, que alimenta un sensor que admite de 4,75 a 5,25 V. En las pruebas de fábrica, de las primeras 500 placas, 54 dan más de 5,25 V y 22 menos de 4,75 V. El diseñador defiende que «1,25 · (1 + 720/240) son 5,00 V justos, así que tiene que ser un lote malo de reguladores». Mides cinco de las placas malas: la tensión entre las patillas OUT y ADJ es de 1,25 a 1,29 V en todas, dentro de la hoja de datos.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

No hay un lote malo: es lo que el diseño produce. Tres errores se suman. El nominal no es 5,00 V sino 5,036, por los 50 µA de I_ADJ en 720 Ω. Las resistencias al 5 % pesan 0,75 cada una: hasta un ±7,5 % en el peor caso, el doble que la referencia. Y la referencia aporta su ±4 %. La medida de 1,25 a 1,29 V entre OUT y ADJ confirma que los reguladores cumplen su hoja.

Un Monte Carlo con las suposiciones del capítulo (resistencias uniformes en su tolerancia, referencia normal con los límites a ±3σ, I_ADJ uniforme entre 0 y 100 µA) predice lo que se ha visto:

```python
original = {
    "vref": lambda azar: azar.gauss(1.25, 0.05 / 3),
    "iadj": lambda azar: azar.uniform(0, 100e-6),
    "r1": resistencia(240.0, 0.05),
    "r2": resistencia(720.0, 0.05),
}
v = montecarlo(lm317, original, 20_000, semilla=500)
altas = sum(x > 5.25 for x in v) / len(v)
bajas = sum(x < 4.75 for x in v) / len(v)
print(round(500 * altas), round(500 * bajas))  # => 59 19
```

Unas 59 placas altas y 19 bajas de cada 500, frente a 54 y 22 en la fábrica: con 500 placas, una diferencia así es puro azar (el error típico de una cuenta de 59 es de unas 8). Y el desequilibrio hacia arriba sale del nominal descentrado.

El arreglo, de más barato a más caro: centrar R2 (715 Ω) y cambiar las dos resistencias por película metálica al 1 %, con lo que el Monte Carlo baja de un 15 % de placas fuera a entre un 0,16 % y un 0,9 %, según la forma de la referencia (más arriba); o ajustar cada placa con un trimmer; o cambiar de regulador. La primera opción cuesta céntimos. Lo que no arregla nada es «cambiar de proveedor de reguladores».
</details>

## Resumen

- Una tolerancia es un límite, no una distribución: uniforme (σ = t/√3), normal centrada (σ = t/3) o cribada con un hueco en el centro cumplen todas el mismo «±5 %». Sin medir, no sabes cuál tienes.
- El peor caso por esquinas es la única garantía sin medir, pero solo vale si la salida es monótona en cada pieza; el doble T es el contraejemplo.
- La sensibilidad S = (∂y/∂x)·(x/y) ordena las piezas por lo que importan. En el LM317 manda la referencia (S ≈ 1 con ±4 %): resistencias al 0,1 % no arreglan nada.
- La suma en cuadratura exige independencia, linealidad y muchos términos parecidos; con una partida uniforme dominante, sus «3σ» pueden salirse de lo físicamente posible.
- El Monte Carlo no aproxima, pero depende de las distribuciones que supongas: la misma hoja de datos da un 0,16 % o un 0,9 % de placas fuera según la forma de la referencia. Estima bien el centro y mal las colas extremas.
- En ngspice: `alter`, `sgauss(0)`/`sunif(0)`, `set rndseed`, resultados en `const.` y `destroy` en cada vuelta.
- La deriva con la temperatura (ppm/°C) y el envejecimiento (por 1000 h, con sus condiciones) se suman en un presupuesto de fin de vida. Un ajuste en fábrica quita la tolerancia inicial, no las derivas.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. En el divisor de 30 kΩ y 10 kΩ, la suma en cuadratura con 3σ dio un 1,84 % y el peor caso un 1,51 %. ¿Cómo puede la estadística dar más que el peor caso? ¿Qué pasaría con veinte resistencias?</summary>

La cuadratura calcula bien la desviación típica, 0,612 %, pero el paso a «el 99,7 % está en ±3σ» supone que la salida es normal. Con dos resistencias uniformes, la salida es la suma de dos variables uniformes, que tiene forma de triángulo: no tiene colas y su valor máximo posible es la suma de los dos extremos, el 1,5 %. Su «3σ» cae fuera de lo que puede pasar. El teorema central del límite necesita muchos términos de tamaño parecido. Con veinte contribuciones parecidas, la distribución de la salida ya es casi normal, el peor caso crece como la suma de las veinte (proporcional a 20) y la desviación típica como √20: 3σ queda muy por debajo del peor caso, y ahí es donde la estadística ahorra dinero. Puedes comprobarlo cambiando `divisor` por una función que sume veinte errores uniformes y comparando `peor_caso` con `rss`.
</details>

<details class="ej" markdown="1">
<summary>2. Diseña un LM317 para 3,3 V con R1 = 240 Ω: elige R2 en la serie E96 para centrar la salida y calcula el peor caso con resistencias al 1 %.</summary>

Con I_ADJ en el centro de su ventana, 50 µA: R2 = (3,3 − 1,25)/(1,25/240 + 50 µA) = 2,05/0,0052583 ≈ 389,9 Ω. El valor E96 más cercano es 390 Ω. Con las funciones del capítulo:

```python
r2 = (3.3 - 1.25) / (1.25 / 240 + 50e-6)
print(round(r2, 1))  # => 389.9
TRES = {"vref": 1.25, "iadj": 50e-6, "r1": 240.0, "r2": 390.0}
print(round(lm317(**TRES), 3), [round(v, 3) for v in peor_caso(lm317, TRES, TOL_REG)])  # => 3.301 [3.111, 3.495]
```

3,30 V nominales y un peor caso de 3,11 a 3,50 V, entre un −5,8 % y un +5,9 %. La referencia sigue mandando y, como con 5 V, el diseño no garantiza ±5 % sin ajuste. Con 3,3 V hay otro detalle: el LM317 necesita unos 3 V entre entrada y salida para que valga la tabla, así que con 5 V a la entrada no sirve. Un regulador de baja caída fijo de 3,3 V suele ser mejor elección.
</details>

<details class="ej" markdown="1">
<summary>3. Un asistente de IA te propone, para leer una batería de 12 V con el ADC del ATmega, un divisor de 30 kΩ y 10 kΩ «al 0,1 % para que la medida sea exacta», con AVCC (5 V del USB) como referencia. ¿Qué le contestas?</summary>

Que ha mejorado la partida que no manda. La lectura del ADC es V_bat·R2/(R1 + R2)/V_ref·1024: la sensibilidad a la referencia es −1, y AVCC tomada del USB puede ir de 4,75 a 5,25 V (±5 %), con ruido y caídas en el cable. El divisor con resistencias al 1 % aporta un ±1,5 % como mucho; al 0,1 %, ±0,15 %. El error total lo fija la referencia: comprar resistencias al 0,1 % baja el peor caso de un 6,5 % a un 5,15 %, nada que justifique el precio. Lo sensato es usar la referencia interna del ATmega o una externa y calibrar una vez la ganancia en el firmware (capítulo 27 de *Analógica*), con lo que la tolerancia del divisor desaparece también. Lo que sí importa de las resistencias es su **coeficiente de temperatura** y su estabilidad, que la calibración no quita: película metálica de ±50 ppm/K antes que carbono. Y, ya que estamos, que 30 kΩ y 10 kΩ dan 7,5 kΩ de impedancia de salida, por debajo de los 10 kΩ que pide el ADC (capítulo 16 de *Electrónica digital*): eso está bien.
</details>
