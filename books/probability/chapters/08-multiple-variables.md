# Varias variables

Dos sensores de temperatura miden el mismo disipador. Cada uno tiene su ruido, y lo lógico parece promediarlos: con dos medidas independientes, el ruido del promedio baja. Pero los dos sensores comparten la alimentación, y cuando la alimentación tiembla, los dos se equivocan hacia el mismo lado. ¿Sigue mereciendo la pena promediar? ¿Cuánto? Con lo que sabes de una variable aleatoria no se puede contestar, porque la respuesta no está en cada sensor por separado sino en **cómo se mueven juntos**.

Este capítulo trata de dos (o más) variables aleatorias a la vez: la **distribución conjunta** y las **marginales**, la **independencia**, la **covarianza** y la **correlación** (y por qué una correlación no demuestra una causa), la **normal bivariante** con sus elipses, que enlazan con las formas cuadráticas y el PCA de *Álgebra lineal*, y las **distribuciones condicionadas**. Al final volverás a los dos sensores con números: promediar dos sensores correlacionados puede dar un resultado **peor** que usar solo el mejor.

## La distribución conjunta y las marginales

Empieza por algo que se puede contar entero. Tira dos dados; llama X al resultado del primero e Y al **mayor** de los dos. Cada par de valores (x, y) tiene su probabilidad, la **función de masa conjunta** p(x, y) = P(X = x, Y = y). Se obtiene recorriendo las 36 tiradas igual de probables:

```python
import math
import random
from collections import Counter
from fractions import Fraction

conjunta = Counter()
for a in range(1, 7):
    for b in range(1, 7):
        conjunta[(a, max(a, b))] += Fraction(1, 36)

for x in range(1, 7):
    print(x, " ".join(f"{str(conjunta[(x, y)]):>5}" for y in range(1, 7)))
```

```text
1  1/36  1/36  1/36  1/36  1/36  1/36
2     0  1/18  1/36  1/36  1/36  1/36
3     0     0  1/12  1/36  1/36  1/36
4     0     0     0   1/9  1/36  1/36
5     0     0     0     0  5/36  1/36
6     0     0     0     0     0   1/6
```

Cada fila es un valor del primer dado; cada columna, un valor del máximo. Bajo la diagonal todo es cero (el máximo no puede ser menor que el primer dado) y en la diagonal se acumula la probabilidad de que el segundo dado no supere al primero: con X = 4, el máximo es 4 si el segundo sale 1, 2, 3 o 4, cuatro casos de 36.

De la conjunta salen las distribuciones de cada variable por separado, las **marginales**, sumando lo que no interesa:

p_X(x) = Σᵧ p(x, y)        p_Y(y) = Σₓ p(x, y)

Se llaman así porque, en una tabla impresa, se escribían en los márgenes: las sumas de las filas y de las columnas.

```python
marg_x = {x: sum(conjunta[(x, y)] for y in range(1, 7)) for x in range(1, 7)}
marg_y = {y: sum(conjunta[(x, y)] for x in range(1, 7)) for y in range(1, 7)}
print([str(p) for p in marg_x.values()])  # => ['1/6', '1/6', '1/6', '1/6', '1/6', '1/6']
print([str(p) for p in marg_y.values()])  # => ['1/36', '1/12', '5/36', '7/36', '1/4', '11/36']
```

El primer dado sigue siendo un dado; el máximo se inclina hacia los valores altos, con P(Y = y) = (2y − 1)/36. La conjunta determina las marginales, pero **no al revés**: muchas conjuntas distintas tienen las mismas marginales, y lo que las distingue es justo cómo se relacionan las variables.

Con variables continuas, lo mismo con densidades. La **densidad conjunta** f(x, y) es una función de dos variables cuya integral doble sobre una región da la probabilidad de caer en ella (capítulo 23 de *Cálculo*):

P((X, Y) ∈ A) = ∬_A f(x, y) dx dy,        f_X(x) = ∫ f(x, y) dy

El ejemplo que más se usa en ingeniería es el de dos tolerancias. Si el error relativo de dos resistencias es uniforme en [−1 %, 1 %] para cada una, y no tienen nada que ver entre sí, el par (r₁, r₂) es uniforme en el cuadrado de lado 2 %: f vale 1/(0,02)² dentro y 0 fuera. La probabilidad de cualquier suceso sobre las dos, como «la segunda se desvía más que la primera», es el área de su región entre el área del cuadrado, aquí 1/2 por simetría.

## Independencia

Dos variables son **independientes** si la conjunta es el producto de las marginales:

p(x, y) = p_X(x)·p_Y(y) para todo x, y        (o f(x, y) = f_X(x)·f_Y(y))

Es la definición de sucesos independientes del capítulo 3 aplicada a todos los sucesos {X = x} y {Y = y} a la vez: saber el valor de una no cambia las probabilidades de la otra. Las dos resistencias del cuadrado lo son (1/(0,02)² es el producto de 1/0,02 por 1/0,02). El primer dado y el máximo, evidentemente no: basta una casilla que falle.

```python
independientes = all(conjunta[(x, y)] == marg_x[x] * marg_y[y] for x in range(1, 7) for y in range(1, 7))
print(independientes, conjunta[(6, 1)], marg_x[6] * marg_y[1])  # => False 0 1/216
```

Si el primer dado sale 6, el máximo no puede ser 1, aunque por separado las dos cosas sean posibles. La independencia es una hipótesis que aparece en casi todos los teoremas del libro, y casi nunca se puede comprobar del todo con datos: se razona desde cómo se generan (dos dados distintos, dos resistencias de fabricantes distintos, dos sensores con alimentaciones separadas) y se desconfía cuando hay una causa común.

## Covarianza y correlación

La conjunta lo dice todo, pero es una tabla (o una función de dos variables). Como la esperanza y la varianza para una variable (capítulo 7), hace falta un número que resuma cómo se mueven juntas. La **covarianza** es la esperanza del producto de las dos desviaciones:

Cov(X, Y) = E[(X − μ_X)·(Y − μ_Y)] = E[X·Y] − μ_X·μ_Y

(la segunda forma sale desarrollando el producto con la linealidad, como la de la varianza). Si cuando X está por encima de su media Y también lo suele estar, los productos son positivos casi siempre y la covarianza es positiva; si una sube cuando la otra baja, negativa. Cov(X, X) = Var(X). Y es **bilineal**: Cov(aX + b, Y) = a·Cov(X, Y), y Cov(X + Z, Y) = Cov(X, Y) + Cov(Z, Y).

Su defecto es que tiene unidades (grados por amperio, por ejemplo) y su tamaño depende de la escala: medir en milivoltios multiplica la covarianza por mil. La versión sin unidades es el **coeficiente de correlación**:

ρ = Cov(X, Y)/(σ_X·σ_Y)

que siempre está entre −1 y 1. La demostración es corta y enseña algo. Con las variables estandarizadas, U = (X − μ_X)/σ_X y V = (Y − μ_Y)/σ_Y, que tienen media 0 y varianza 1, E[U·V] = ρ, y una varianza nunca es negativa:

0 ≤ E[(U ± V)²] = E[U²] ± 2·E[U·V] + E[V²] = 2 ± 2ρ

De ahí −1 ≤ ρ ≤ 1. Y si ρ = 1, entonces E[(U − V)²] = 0, así que U = V con probabilidad 1: Y es una función **lineal** creciente de X. ρ = −1, lineal decreciente. Es la desigualdad de Cauchy-Schwarz del capítulo 2 de *Álgebra lineal*, con la esperanza del producto haciendo de producto escalar.

```python
def esperanza_conjunta(g):
    return sum(p * g(x, y) for (x, y), p in conjunta.items())


mx, my = esperanza_conjunta(lambda x, y: x), esperanza_conjunta(lambda x, y: y)
cov = esperanza_conjunta(lambda x, y: x * y) - mx * my
var_x = esperanza_conjunta(lambda x, y: x * x) - mx**2
var_y = esperanza_conjunta(lambda x, y: y * y) - my**2
rho = cov / math.sqrt(var_x * var_y)
print(my, cov, round(rho, 3))  # => 161/36 35/24 0.608
```

El máximo de dos dados vale de media 161/36 ≈ 4,47, y su correlación con el primero es 0,61: positiva (si el primero es alto, el máximo también) pero lejos de 1 (el segundo dado también cuenta).

### Independientes implica incorreladas, no al revés

Si X e Y son independientes, E[X·Y] = Σ x·y·p_X(x)·p_Y(y) = E[X]·E[Y], y la covarianza es cero. Lo contrario **no** es cierto, y es la confusión más frecuente con la correlación: ρ solo mide la parte **lineal** de la relación. El contraejemplo de siempre: X uniforme en [−1, 1] e Y = X². Y está completamente determinada por X, pero

Cov(X, X²) = E[X³] − E[X]·E[X²] = 0 − 0 = 0

porque la densidad de X es simétrica y x³ es impar. Las parábolas no tienen pendiente media. La figura muestra cuatro nubes de puntos: tres normales bivariantes con ρ de 0,9, 0 y −0,6, y la parábola, que tiene ρ ≈ 0 y es la más dependiente de las cuatro.

![Cuatro diagramas de dispersión de 300 puntos azules cada uno, en una cuadrícula de dos por dos, todos con los dos ejes de −3 a 3. Arriba a la izquierda, ρ = 0,9: una nube alargada y estrecha a lo largo de la diagonal que sube. Arriba a la derecha, ρ = 0: una nube redonda sin dirección. Abajo a la izquierda, ρ = −0,6: una nube ovalada inclinada hacia abajo a la derecha. Abajo a la derecha, Y = X² − 1 con X uniforme entre −1,73 y 1,73 (el −1 solo centra la nube en 0): los puntos dibujan una parábola perfecta en forma de U, y el coeficiente de correlación medido es prácticamente 0.](figures/08-prob-correlation-clouds.svg "La correlación mide solo la parte lineal: la parábola tiene ρ ≈ 0 y es la más dependiente de las cuatro")

```python
azar = random.Random(2026)
xs = [azar.uniform(-1, 1) for _ in range(100_000)]
pares = [(x, x * x) for x in xs]


def correlacion(pares):
    n = len(pares)
    mx = sum(x for x, _ in pares) / n
    my = sum(y for _, y in pares) / n
    sxy = sum((x - mx) * (y - my) for x, y in pares)
    sxx = sum((x - mx) ** 2 for x, _ in pares)
    syy = sum((y - my) ** 2 for _, y in pares)
    return sxy / math.sqrt(sxx * syy)


print(abs(correlacion(pares)) < 0.01)  # => True
```

`correlacion` calcula el coeficiente **muestral** con unos datos, la versión con sumas que ya usó el capítulo 21 de *Álgebra lineal* para su matriz de covarianza (allí con n − 1 en el denominador, que en el cociente se cancela; el capítulo 12 explica de dónde sale ese n − 1). Cuando los datos son una muestra de la conjunta, el muestral se acerca al ρ verdadero, como la media muestral a la esperanza.

## Correlación no es causa

Un equipo de fiabilidad revisa los registros de 400 armarios de electrónica repartidos por varias naves y encuentra que los armarios cuyo ventilador gira más deprisa tienen los componentes **más calientes**. ¿El ventilador calienta? Obviamente no: el controlador acelera el ventilador cuando hace calor en la nave, y la nave caliente calienta los componentes a pesar del ventilador. La temperatura ambiente es una **causa común** (un *factor de confusión*) que mueve las dos variables en el mismo sentido. Simúlalo con un modelo en el que el ventilador **enfría** de verdad: cada 100 rpm de más bajan el componente 1 °C.

```python
def armario(azar):
    """Temperatura ambiente (°C), velocidad del ventilador (rpm) y temperatura del componente (°C)."""
    ambiente = azar.uniform(15, 40)
    rpm = 2000 + 80 * (ambiente - 25) + azar.gauss(0, 150)
    componente = ambiente + 35 - 0.01 * (rpm - 2000) + azar.gauss(0, 1)
    return ambiente, rpm, componente


azar = random.Random(2026)
registros = [armario(azar) for _ in range(400)]
todos = correlacion([(r, c) for _, r, c in registros])
frescas = correlacion([(r, c) for a, r, c in registros if a < 20])
calientes = correlacion([(r, c) for a, r, c in registros if a > 35])
print(round(todos, 2), round(frescas, 2), round(calientes, 2))  # => 0.41 -0.5 -0.62
```

Con todos los armarios juntos, la correlación entre la velocidad y la temperatura del componente es positiva, 0,41. Dentro de cada grupo de naves con una temperatura ambiente parecida, es negativa, −0,5 y −0,62: a igual ambiente, más ventilador es componente más frío, que es la verdad del modelo. La figura muestra las dos lecturas sobre la misma nube.

![Diagrama de dispersión de 400 armarios con la velocidad del ventilador, de 800 a 3600 rpm, en horizontal y la temperatura del componente, de 50 a 70 °C, en vertical; los puntos van de unas 900 a unas 3500 rpm y de 54 a 68 °C. Los puntos de las naves frescas, con menos de 20 °C de ambiente, están en azul abajo a la izquierda; los de las naves calientes, con más de 35 °C, en amarillo arriba a la derecha; los demás, en gris, en medio. Una recta negra ajustada a todos los puntos sube de izquierda a derecha. Dos rectas cortas, una azul sobre el grupo fresco y otra amarilla sobre el caliente, bajan de izquierda a derecha: dentro de cada grupo, más velocidad va con menos temperatura.](figures/08-prob-confounder.svg "La misma nube leída de dos maneras: juntos, el ventilador «calienta»; a igual temperatura ambiente, enfría")

Es la **paradoja de Simpson** en versión continua: una relación que cambia de signo al separar los datos por una tercera variable. Las tres lecciones prácticas:

- Una correlación entre dos variables observadas es compatible con que X cause Y, con que Y cause X, con una causa común, o con una coincidencia en una muestra pequeña. Los datos solos no distinguen entre esas explicaciones; hace falta saber cómo se generan.
- Si conoces la causa común y la mides, puedes **controlarla**: comparar a igual ambiente, como aquí, o meterla en una regresión (capítulo 15). Si no la conoces, no hay método estadístico que te salve.
- La forma segura de saber si X causa Y es **intervenir**: fijar la velocidad del ventilador a mano en armarios elegidos al azar y medir. Es lo que hace un test A/B en una web (capítulo 14): el sorteo rompe cualquier causa común, porque ninguna puede influir en quién recibe qué.

Revisar código generado por una IA, o un informe de métricas, tiene la misma trampa: «los servicios con más reintentos tienen más errores» no dice que los reintentos causen errores (seguramente es al revés), y «los endpoints con caché son más lentos» puede significar que la caché se puso justo en los endpoints que ya eran lentos.

## La normal bivariante

Para dos variables continuas que se mueven juntas, el modelo de referencia es la **normal bivariante**, y se construye a partir de dos normales estándar independientes, Z₁ y Z₂. Si

X = μ₁ + σ₁·Z₁        Y = μ₂ + σ₂·(ρ·Z₁ + √(1 − ρ²)·Z₂)

X tiene media μ₁ y desviación σ₁; Y, media μ₂ y desviación σ₂ (la varianza de ρZ₁ + √(1 − ρ²)Z₂ es ρ² + 1 − ρ² = 1, porque Z₁ y Z₂ son independientes: capítulo 9), y Cov(X, Y) = σ₁σ₂·ρ·Var(Z₁) = ρσ₁σ₂. Escrito con matrices, con **z** = (Z₁, Z₂):

**x** = **μ** + L·**z**,  con  L = [[σ₁, 0], [ρσ₂, σ₂√(1 − ρ²)]]

y la **matriz de covarianza** Σ = [[σ₁², ρσ₁σ₂], [ρσ₁σ₂, σ₂²]] es L·Lᵀ: L es la **factorización de Cholesky** de Σ (capítulo 17 de *Álgebra lineal*). Así se generan normales correlacionadas en cualquier dimensión: se factoriza Σ y se multiplica por un vector de normales independientes. La densidad conjunta es

f(**x**) = exp(−½·(**x** − **μ**)ᵀ·Σ⁻¹·(**x** − **μ**)) / (2π·√det Σ)

El exponente es una **forma cuadrática** definida positiva (capítulo 17 de *Álgebra lineal*), así que las curvas de igual densidad son **elipses**: (**x** − **μ**)ᵀΣ⁻¹(**x** − **μ**) = r². Sus ejes apuntan en las direcciones de los autovectores de Σ y sus semiejes miden r·√λ, con λ los autovalores: las direcciones principales del PCA del capítulo 21 de *Álgebra lineal*, que allí salían de los datos y aquí del modelo. El número r es la **distancia de Mahalanobis**: cuántas «desviaciones típicas» separan un punto del centro teniendo en cuenta la forma de la nube.

Los dos sensores del principio miden el mismo disipador con un ruido de σ₁ = 0,3 °C y σ₂ = 0,4 °C, y correlación ρ = 0,6 por la alimentación compartida. Una pregunta con sorpresa: ¿qué fracción de las parejas de errores cae dentro de la elipse de r = 1, la «de una desviación típica»? En una variable, a ±1σ está el 68 %. En dos, con las variables estandarizadas y giradas a los ejes principales (**z** = L⁻¹(**x** − **μ**) son dos normales estándar independientes), la elipse se convierte en el círculo de radio r, y la probabilidad de caer dentro sale integrando en polares (el mismo cambio que calculó la integral de Gauss en el capítulo 23 de *Cálculo*):

P(R ≤ r) = ∫₀^2π ∫₀^r e^(−ρ²/2)/(2π)·ρ dρ dθ = 1 − e^(−r²/2)

Con r = 1, 39,3 %; con r = 2, 86,5 %. Para encerrar el 95 % hace falta r = √(−2·ln 0,05) ≈ 2,45. Compruébalo sorteando con Cholesky:

```python
S1, S2, RHO = 0.3, 0.4, 0.6                     # °C, °C y correlación del ruido de los sensores


def ruido_sensores(azar):
    z1, z2 = azar.gauss(0, 1), azar.gauss(0, 1)
    return S1 * z1, S2 * (RHO * z1 + math.sqrt(1 - RHO**2) * z2)


def mahalanobis2(e1, e2):
    """(x − μ)ᵀ·Σ⁻¹·(x − μ) con la inversa de 2 por 2 escrita a mano."""
    det = (S1 * S2) ** 2 * (1 - RHO**2)
    return (S2**2 * e1**2 - 2 * RHO * S1 * S2 * e1 * e2 + S1**2 * e2**2) / det


azar = random.Random(2026)
errores = [ruido_sensores(azar) for _ in range(100_000)]
for r in (1, 2, math.sqrt(-2 * math.log(0.05))):
    dentro = sum(mahalanobis2(*e) <= r * r for e in errores) / len(errores)
    print(round(r, 2), round(dentro, 3), round(1 - math.exp(-r * r / 2), 3))
print(round(correlacion(errores), 2))  # => 0.6
```

```text
1 0.395 0.393
2 0.867 0.865
2.45 0.95 0.95
```

La simulación reproduce las tres cifras, y la correlación medida, 0,6, es la del modelo. La figura muestra la nube con sus elipses de r = 1 y r = 2 y los ejes principales.

![Diagrama de dispersión de 2000 parejas de errores de los dos sensores, en puntos grises, con el error del sensor 1 en horizontal y el del sensor 2 en vertical, los dos de −1,4 a 1,4 °C con la misma escala. La nube es ovalada e inclinada hacia arriba a la derecha. Dos elipses azules centradas en el origen la rodean: la interior, de distancia de Mahalanobis 1, encierra el 39 % de los puntos; la exterior, de distancia 2, el 86 %, como dicen dos rótulos arriba a la izquierda. Dos segmentos amarillos marcan los ejes principales: el largo, inclinado unos 58 grados sobre la horizontal, y el corto, perpendicular a él.](figures/08-prob-bivariate-ellipses.svg "El ruido de los dos sensores: las elipses de una y dos «desviaciones típicas» encierran el 39 % y el 86 %, no el 68 % y el 95 %")

La lección práctica sirve para cualquier control de calidad en dos dimensiones (las coordenadas de un taladro en una placa, la ganancia y el desfase de un amplificador): un «±2σ en cada eje» no encierra el 95 % de las piezas, y una caja rectangular no es la región natural. La elipse de Mahalanobis con r = 2,45 sí lo hace, y es la que se usa para decidir si un punto es anómalo.

## Distribuciones condicionadas

Si sabes el valor de X, ¿qué queda de la incertidumbre sobre Y? La **distribución condicionada** es la definición de probabilidad condicionada del capítulo 3 aplicada a la conjunta:

p(y | x) = p(x, y)/p_X(x)        f(y | x) = f(x, y)/f_X(x)

Es la fila x de la tabla conjunta dividida por su total para que sume 1. Su esperanza es la **esperanza condicionada** E[Y | X = x], una función de x. Si el primer dado salió 4, el máximo es 4 con probabilidad 4/6 y 5 o 6 con 1/6 cada uno:

```python
def condicionada(x):
    return {y: conjunta[(x, y)] / marg_x[x] for y in range(1, 7) if conjunta[(x, y)]}


print({y: str(p) for y, p in condicionada(4).items()})  # => {4: '2/3', 5: '1/6', 6: '1/6'}
e_cond = {x: sum(y * p for y, p in condicionada(x).items()) for x in range(1, 7)}
print([str(e) for e in e_cond.values()])  # => ['7/2', '11/3', '4', '9/2', '31/6', '6']
```

Dos identidades unen las condicionadas con las marginales, y las dos se usan constantemente:

- **Esperanza total**: E[Y] = E[E[Y | X]]. La media de Y es la media de sus medias condicionadas, pesadas con la probabilidad de cada x. Es la probabilidad total del capítulo 3 con esperanzas.
- **Varianza total**: Var(Y) = E[Var(Y | X)] + Var(E[Y | X]). La dispersión de Y tiene dos partes: la que queda cuando conoces X (la media de las varianzas condicionadas) y la que explica X (cuánto se mueve la media condicionada). Es la base del análisis de la varianza y del R² de una regresión (capítulo 15).

```python
var_cond = {x: sum((y - e_cond[x]) ** 2 * p for y, p in condicionada(x).items()) for x in range(1, 7)}
media_de_medias = sum(marg_x[x] * e_cond[x] for x in range(1, 7))
explicada = sum(marg_x[x] * (e_cond[x] - my) ** 2 for x in range(1, 7))
no_explicada = sum(marg_x[x] * var_cond[x] for x in range(1, 7))
print(media_de_medias == my, no_explicada + explicada == var_y)  # => True True
print(round(float(explicada / var_y), 3))  # => 0.392
```

Las dos identidades se cumplen exactamente con fracciones. El primer dado explica el 39,2 % de la varianza del máximo, algo más que ρ² = 0,608² ≈ 0,370. La diferencia tiene explicación: la media condicionada no es una recta (sube 1/6, 1/3, 1/2, 2/3 y 5/6 de un valor de x al siguiente), y la fracción que explica la mejor función de X, E[Y | X], es siempre mayor o igual que ρ², que es lo que explica la mejor función **lineal**. Son iguales cuando la media condicionada es una recta, como en la normal bivariante de abajo.

Para la normal bivariante, las condicionadas son normales y tienen una forma que conviene recordar:

Y | X = x  ~  N(μ₂ + ρ·(σ₂/σ₁)·(x − μ₁),  σ₂²·(1 − ρ²))

La media condicionada es una **recta** en x, con pendiente ρσ₂/σ₁: es la recta de regresión que el capítulo 15 ajustará con datos. Y la varianza condicionada no depende de x: saber X quita una fracción ρ² de la varianza de Y, sea cual sea el valor. Con los sensores, si el sensor 1 se ha equivocado 0,5 °C por arriba, el error esperado del sensor 2 es 0,6·(0,4/0,3)·0,5 = 0,4 °C, con una desviación típica de 0,4·√(1 − 0,36) = 0,32 °C en lugar de 0,4:

```python
cerca = [e2 for e1, e2 in errores if abs(e1 - 0.5) < 0.02]
m = sum(cerca) / len(cerca)
s = math.sqrt(sum((e - m) ** 2 for e in cerca) / len(cerca))
print(len(cerca) > 1000, round(m, 2), round(s, 2))  # => True 0.41 0.32
```

Quedarse con los puntos de una franja estrecha alrededor de x es la forma más directa de ver una condicionada con datos, y funciona mientras la franja tenga puntos suficientes (aquí, más de mil).

## Con el ordenador: promediar dos sensores correlacionados

Ya puedes contestar la pregunta del principio. La lectura de cada sensor es la temperatura verdadera más su error, Sᵢ = T + Eᵢ. El promedio (S₁ + S₂)/2 tiene error (E₁ + E₂)/2, y la varianza de una suma de dos variables, que el capítulo 9 demuestra en general, es

Var(E₁ + E₂) = σ₁² + σ₂² + 2·Cov(E₁, E₂) = σ₁² + σ₂² + 2ρσ₁σ₂

(sale de desarrollar E[(E₁ + E₂)²]). Sin correlación, el término cruzado desaparece y promediar ayuda; con ρ = 0,6, el término cruzado suma. Y puedes elegir mejor que la media: una combinación w·S₁ + (1 − w)·S₂, con pesos que suman 1 para que la temperatura verdadera pase intacta, tiene un error de varianza

V(w) = w²σ₁² + (1 − w)²σ₂² + 2w(1 − w)ρσ₁σ₂

una parábola en w. Su mínimo, derivando e igualando a cero, está en w* = (σ₂² − ρσ₁σ₂)/(σ₁² + σ₂² − 2ρσ₁σ₂).

```python
def var_combinada(w):
    return w * w * S1**2 + (1 - w) ** 2 * S2**2 + 2 * w * (1 - w) * RHO * S1 * S2


w_opt = (S2**2 - RHO * S1 * S2) / (S1**2 + S2**2 - 2 * RHO * S1 * S2)
print(round(math.sqrt(var_combinada(0.5)), 3), round(w_opt, 3), round(math.sqrt(var_combinada(w_opt)), 3))  # => 0.314 0.83 0.295
sin_correlacion = math.sqrt((S1**2 + S2**2) / 4)
print(round(sin_correlacion, 3))  # => 0.25
```

El promedio simple tiene un error de 0,314 °C: **peor** que el sensor 1 solo (0,3 °C). La correlación hace que los dos errores no se compensen, y el sensor malo arrastra al bueno. La mejor combinación da al sensor 1 un peso de 0,83 y baja a 0,295 °C, una mejora pequeña. Si los errores fueran independientes, el promedio simple bajaría a 0,25 °C. Compruébalo con las lecturas simuladas:

```python
T = 50.0
lecturas = [(T + e1, T + e2) for e1, e2 in errores]


def error_tipico(w):
    return math.sqrt(sum((w * s1 + (1 - w) * s2 - T) ** 2 for s1, s2 in lecturas) / len(lecturas))


print(round(error_tipico(1.0), 3), round(error_tipico(0.5), 3), round(error_tipico(w_opt), 3))  # => 0.3 0.314 0.295
```

Dos consecuencias de ingeniería:

- Antes de promediar sensores, canales de un ADC o medidas repetidas, pregunta qué comparten: la alimentación, la referencia, la temperatura, el reloj. El error común no se promedia. Por eso el capítulo 19 avisa de que promediar N muestras mejora √N solo si el ruido es independiente entre muestras, y no con el ruido lento (1/f).
- La **diferencia** S₁ − S₂ elimina la temperatura verdadera y deja E₁ − E₂, con varianza σ₁² + σ₂² − 2ρσ₁σ₂: con ρ positivo, más pequeña que cada sensor. Es la idea de las medidas **diferenciales** (un puente de Wheatstone, una entrada diferencial, un par trenzado): si el ruido es común, se resta. También sirve de diagnóstico: si la diferencia entre dos sensores que miden lo mismo empieza a crecer, uno de los dos se está estropeando.

Elegir los pesos que minimizan la varianza, sabiendo las varianzas y la correlación, es el primer paso del estimador óptimo del capítulo 23, y el corazón del filtro de Kalman del capítulo 24.

## Resumen

- La **conjunta** p(x, y) (o f(x, y)) describe dos variables a la vez; las **marginales** salen sumando (o integrando) la otra. La conjunta determina las marginales, no al revés.
- **Independencia**: la conjunta es el producto de las marginales. Se razona desde cómo se generan los datos y se desconfía cuando hay una causa común.
- **Covarianza** Cov(X, Y) = E[XY] − μ_Xμ_Y, bilineal; **correlación** ρ = Cov/(σ_Xσ_Y), entre −1 y 1 (Cauchy-Schwarz), con |ρ| = 1 solo para relaciones lineales.
- Independientes implica incorreladas, pero no al revés: Y = X² con X simétrica tiene ρ = 0. ρ mide solo la parte lineal.
- **Correlación no es causa**: una causa común puede invertir el signo de una relación (paradoja de Simpson). Se controla midiéndola o se rompe interviniendo al azar.
- La **normal bivariante** se genera con **x** = **μ** + L**z**, con L la factorización de Cholesky de Σ. Sus curvas de nivel son elipses de Mahalanobis con ejes en los autovectores de Σ; la de r encierra 1 − e^(−r²/2): un 39,3 % para r = 1 y un 95 % para r = 2,45.
- **Condicionada** p(y | x) = p(x, y)/p_X(x). **Esperanza total** E[Y] = E[E[Y | X]] y **varianza total** Var(Y) = E[Var(Y | X)] + Var(E[Y | X]). En la normal bivariante, E[Y | X = x] es una recta de pendiente ρσ_Y/σ_X y la varianza condicionada es σ_Y²(1 − ρ²).
- Promediar dos medidas con errores correlacionados ayuda menos de lo esperado y puede empeorar el resultado; la diferencia, en cambio, cancela el error común.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Suma y diferencia de dos dados. Con dos dados independientes A y B, calcula Cov(A + B, A − B). ¿Son independientes A + B y A − B?</summary>

Por bilinealidad, Cov(A + B, A − B) = Cov(A, A) − Cov(A, B) + Cov(B, A) − Cov(B, B) = Var(A) − Var(B) = 0, porque los dos dados tienen la misma varianza. Están incorreladas. Pero **no** son independientes: si A + B = 12, los dos dados son 6 y A − B tiene que ser 0; si A + B = 7, A − B puede valer ±1, ±3, ±5. Saber la suma cambia lo que puede valer la diferencia. Con fracciones:

```python
sd = Counter()
for a in range(1, 7):
    for b in range(1, 7):
        sd[(a + b, a - b)] += Fraction(1, 36)
p_s = Counter()
p_d = Counter()
for (s, d), p in sd.items():
    p_s[s] += p
    p_d[d] += p
cov_sd = sum(p * s * d for (s, d), p in sd.items()) - sum(p * s for s, p in p_s.items()) * sum(p * d for d, p in p_d.items())
print(cov_sd, sd[(12, 0)], p_s[12] * p_d[0])  # => 0 1/36 1/216
```

P(S = 12, D = 0) = 1/36, mientras que P(S = 12)·P(D = 0) = 1/216: no factoriza. Es otro ejemplo de incorreladas y dependientes, esta vez sin parábolas: la relación entre suma y diferencia no es lineal (la diferencia se **dispersa** menos cuando la suma está en los extremos), y la covarianza no la ve. Curiosidad: si A y B fueran normales independientes con la misma varianza, A + B y A − B sí serían independientes; para la normal (y casi solo para ella), incorreladas y conjuntamente normales implica independientes.
</details>

<details class="ej" markdown="1">
<summary>2. Generar tres sensores correlacionados. Tres sensores tienen σ = 0,3, 0,4 y 0,5 °C, y correlaciones 0,6 entre el primero y el segundo, 0,3 entre el primero y el tercero y 0,5 entre el segundo y el tercero. Escribe la factorización de Cholesky de su matriz de covarianza a mano (sin bibliotecas), genera 50 000 tríos y comprueba las correlaciones medidas.</summary>

La factorización de Cholesky Σ = L·Lᵀ, con L triangular inferior, se calcula columna a columna (capítulo 17 de *Álgebra lineal*): el elemento de la diagonal es la raíz de lo que queda de Σᵢᵢ tras restar los cuadrados de la fila, y los de debajo, lo que queda de Σᵢⱼ dividido por ese elemento.

```python
def cholesky(m):
    n = len(m)
    l = [[0.0] * n for _ in range(n)]
    for j in range(n):
        l[j][j] = math.sqrt(m[j][j] - sum(l[j][k] ** 2 for k in range(j)))
        for i in range(j + 1, n):
            l[i][j] = (m[i][j] - sum(l[i][k] * l[j][k] for k in range(j))) / l[j][j]
    return l


sig = (0.3, 0.4, 0.5)
rhos = {(0, 1): 0.6, (0, 2): 0.3, (1, 2): 0.5}
cov3 = [[sig[i] * sig[j] * (1 if i == j else rhos[tuple(sorted((i, j)))]) for j in range(3)] for i in range(3)]
L = cholesky(cov3)
azar = random.Random(2027)
trios = []
for _ in range(50_000):
    z = [azar.gauss(0, 1) for _ in range(3)]
    trios.append([sum(L[i][k] * z[k] for k in range(3)) for i in range(3)])
medidas = [round(correlacion([(t[i], t[j]) for t in trios]), 2) for i, j in ((0, 1), (0, 2), (1, 2))]
print(medidas)  # => [0.6, 0.3, 0.51]
```

Las tres correlaciones salen como se pidieron, salvo una centésima en la última: la medida es 0,5059, que redondea a 0,51, y la diferencia con 0,5, unas 0,006, es del orden de dos errores típicos de una correlación estimada con 50 000 tríos, que es más o menos (1 − ρ²)/√n ≈ 0,003. Si alguna raíz de la diagonal hubiera salido de un número negativo, la matriz pedida no sería definida positiva: no existe ningún trío de variables con esas correlaciones (prueba con 0,9, −0,9 y 0,9, que son incompatibles: si el primero va con el segundo y con el tercero casi en lineal, el segundo y el tercero no pueden ir en sentidos contrarios). Cholesky falla justo cuando la matriz es imposible, y por eso es también la forma barata de comprobar que una matriz de covarianza inventada a mano tiene sentido.
</details>

<details class="ej" markdown="1">
<summary>3. El tiempo de respuesta y el tamaño de la respuesta. Un servicio web registra, para cada petición, el tamaño de la respuesta y el tiempo que tardó, y la correlación entre los dos es 0,8. Un compañero propone comprimir las respuestas para que el servicio sea más rápido. ¿Qué te dice esa correlación, y qué no? ¿Cómo lo comprobarías?</summary>

Dice que, en los datos registrados, las respuestas grandes suelen tardar más, y que la relación es bastante lineal. **No** dice que el tamaño sea la causa del tiempo. Hay explicaciones alternativas plausibles con una causa común: las peticiones que devuelven mucho (listados con muchos filtros, informes) son también las que hacen consultas caras a la base de datos, y el tiempo se va en la consulta, no en enviar los bytes. Si es así, comprimir no ahorrará casi nada (y gastará CPU). También puede pasar lo contrario en parte: un endpoint lento puede acumular más datos en su respuesta por cómo está programado.

Para distinguirlo:

- **Descomponer el tiempo**: medir por separado la consulta, la serialización y el envío (con trazas o con los tiempos de la propia aplicación). Si el envío es una fracción pequeña del total, la compresión no puede ayudar mucho, sea cual sea la correlación.
- **Controlar la causa común**: comparar el tiempo frente al tamaño **dentro de un mismo endpoint** y con la misma consulta. Si a igual consulta las respuestas más grandes no tardan más, el tamaño no es el problema.
- **Intervenir**: activar la compresión en una fracción de las peticiones elegidas al azar y comparar los tiempos de los dos grupos (un test A/B, capítulo 14). El sorteo hace que la causa común se reparta igual en los dos grupos, y la diferencia que quede es el efecto de la compresión.

Es la misma estructura que el ventilador del capítulo: dos variables que suben juntas porque las empuja una tercera. La correlación es una buena pista de dónde mirar, y una mala prueba de qué hacer.
</details>
