# Sistemas lineales e invariantes

En el capítulo 1 viste que un sistema puede ser lineal o no, y variar con el tiempo o no. Parecen dos casillas de una clasificación, pero cuando un sistema cumple las dos, pasa algo que sostiene todo este libro: **basta una sola medida para predecir su respuesta a cualquier entrada**. Esa medida es la respuesta a un golpe muy corto, la **respuesta al impulso**, y la operación que la combina con la entrada para dar la salida se llama **convolución**.

En este capítulo vas a construir esa idea primero en discreto, donde se ve con sumas y una lista de Python; después pasarás al continuo con el RC de referencia (1 kΩ y 100 nF, el del capítulo 23 de *Circuitos*), verás por qué en la práctica se mide la respuesta al escalón y no la del impulso, y terminarás descubriendo por qué las senoides son especiales: atraviesan un sistema lineal e invariante sin deformarse, y eso es la puerta de entrada a Fourier (capítulos 4 y 5) y a Laplace (capítulo 7).

## La idea: una señal hecha de impulsos

Empieza por el caso discreto, el de un microcontrolador que lee el ADC cada milisegundo. La señal es una lista de números, x[0], x[1], x[2]… Ahora mira esa lista de otra manera: como una suma de **impulsos** desplazados y escalados. El impulso discreto δ[n] vale 1 en n = 0 y 0 en todas las demás muestras; δ[n − k] es el mismo impulso movido a la muestra k. Cualquier señal se escribe así:

x[n] = x[0]·δ[n] + x[1]·δ[n − 1] + x[2]·δ[n − 2] + … = Σₖ x[k]·δ[n − k]

No hay ningún truco: en cada instante n solo sobrevive el término con k = n, que vale x[n].

Ahora supón que conoces la salida del sistema cuando la entrada es un único impulso en n = 0. Esa salida es la **respuesta al impulso**, h[n]. Con las dos propiedades del capítulo 1:

- **Invariancia en el tiempo**: si el impulso llega en la muestra k en lugar de en la 0, la respuesta es la misma, solo que empieza k muestras más tarde: h[n − k].
- **Linealidad**: si el impulso vale x[k] en lugar de 1, la respuesta se escala: x[k]·h[n − k]. Y la respuesta a una suma de impulsos es la suma de las respuestas.

Juntando las dos, la salida es la suma de una copia de h por cada muestra de la entrada, cada una retrasada a su sitio y escalada por su valor:

y[n] = Σₖ x[k]·h[n − k]

Eso es la **convolución discreta**, y se escribe y = x ∗ h. La figura lo muestra con tres muestras de entrada: cada una lanza su propia copia de la respuesta, y la salida es la suma de las tres.

![Gráfica en tres paneles apilados con el índice de muestra n de 0 a 9 en el eje horizontal. Arriba, la entrada x[n] como tres líneas verticales rematadas con un punto: x[0] = 1, x[1] = 0,5 y x[2] = 0,8, y cero en el resto. En el centro, las tres respuestas parciales: la respuesta al impulso h[n] = 0,5·0,5ⁿ escalada por 1 y empezando en n = 0 (en azul), escalada por 0,5 y empezando en n = 1 (en amarillo) y escalada por 0,8 y empezando en n = 2 (en gris); cada una decae a la mitad en cada muestra. Abajo, la salida y[n], la suma de las tres respuestas muestra a muestra: 0,5; 0,5; 0,65; 0,325; 0,163… que sube en las tres primeras muestras y después decae a la mitad en cada paso.](figures/03-impulse-superposition.svg "Cada muestra de la entrada lanza una copia retrasada y escalada de h[n]; la salida es la suma de todas")

Detente un momento en lo que significa: si conoces h[n], ya no necesitas saber qué hay dentro del sistema. Puede ser un filtro RC, un motor o un programa con un `for`; si es lineal e invariante, h lo describe entero. Los ingenieros escriben LTI (*linear time-invariant*) para abreviar, y así lo haremos.

## La convolución, a mano

La fórmula se convierte en dos bucles. Si x tiene M muestras y h tiene L, la salida tiene M + L − 1: la última muestra de la entrada todavía lanza una respuesta de L muestras.

```python
import cmath
import math


def convolucion(x, h):
    """y[n] = suma de x[k]·h[n−k] para las listas finitas x y h."""
    y = [0.0] * (len(x) + len(h) - 1)
    for k, xk in enumerate(x):
        for m, hm in enumerate(h):
            y[k + m] += xk * hm
    return y


h = [0.5 * 0.5**n for n in range(10)]
y = convolucion([1, 0.5, 0.8], h)
print([round(v, 4) for v in y[:6]])  # => [0.5, 0.5, 0.65, 0.325, 0.1625, 0.0813]
```

Son los números de la figura. El bucle está escrito «desde la entrada»: cada muestra x[k] reparte su respuesta hacia el futuro. Se puede escribir también «desde la salida», calculando cada y[n] con las muestras pasadas de la entrada; da lo mismo, y es la forma que usa un microcontrolador, que no conoce el futuro.

Un ejemplo que verás mucho en firmware: la **media móvil** de cuatro muestras, y[n] = (x[n] + x[n − 1] + x[n − 2] + x[n − 3])/4. Su respuesta al impulso se lee directamente de la fórmula: un impulso en la entrada aparece en la salida durante cuatro muestras, con peso 1/4 cada vez.

```python
media4 = [0.25] * 4
escalon = [1.0] * 8
print(convolucion(escalon, media4)[:8])  # => [0.25, 0.5, 0.75, 1.0, 1.0, 1.0, 1.0, 1.0]
```

La respuesta al escalón sube en cuatro pasos iguales hasta 1: la media tarda cuatro muestras en «enterarse» del cambio. Cada salida cuesta L multiplicaciones y sumas, así que una media de 64 muestras a 10 kHz son 640.000 multiplicaciones por segundo; por eso en un ATmega se calcula con una suma acumulada que suma la muestra nueva y resta la que sale. Es el mismo sistema, con la misma h, calculado de otra forma: una idea que volverá en los filtros FIR e IIR (capítulos 14 y 15).

## El RC, en discreto

En el capítulo 1 discretizaste el RC con el método de Euler: con un paso T mucho menor que τ, cada muestra nueva de la salida se acerca a la entrada una fracción a = T/τ de lo que le falta:

y[n] = y[n − 1] + a·(x[n] − y[n − 1]) = (1 − a)·y[n − 1] + a·x[n]

¿Cuál es su respuesta al impulso? Con x = δ y el sistema en reposo: y[0] = a, y[1] = (1 − a)·a, y[2] = (1 − a)²·a… Es decir, h[n] = a·(1 − a)ⁿ: una exponencial decreciente que no se acaba nunca. La recursión y la convolución con esa h tienen que dar lo mismo:

```python
def rc_recursivo(x, a):
    y, salida = 0.0, []
    for xn in x:
        y = (1 - a) * y + a * xn
        salida.append(y)
    return salida


a = 0.1                                      # T = τ/10
h_rc = [a * (1 - a) ** n for n in range(200)]
entrada = [math.sin(0.3 * n) + (1 if n > 20 else 0) for n in range(60)]
y1 = rc_recursivo(entrada, a)
y2 = convolucion(entrada, h_rc)[:60]
print(max(abs(p - q) for p, q in zip(y1, y2)) < 1e-12)  # => True
```

Iguales, con una entrada cualquiera (una senoide con un escalón en medio). Fíjate en la diferencia de coste: la recursión hace dos multiplicaciones por muestra; la convolución, tantas como muestras tenga h, y aquí la hemos cortado en 200 porque la de verdad es infinita. Los sistemas con respuesta al impulso infinita (IIR) se calculan con recursión; los de respuesta finita (FIR), como la media móvil, con la suma directa. Las dos descripciones son la misma cosa; la convolución es la que explica **qué hace** el sistema y la recursión, **cómo calcularlo barato**.

## Del sumatorio a la integral

En continuo la señal no es una lista sino una función, y el impulso no puede ser «un 1 en un instante», porque un instante no dura nada. La salida es la del capítulo 1: un pulso rectangular muy estrecho, de duración Δ y altura 1/Δ, con **área 1**. Cuando Δ se hace mucho más corto que cualquier cosa que el sistema pueda distinguir, la respuesta deja de depender de Δ: es la respuesta al impulso h(t). El impulso límite se llama **delta de Dirac**, δ(t), y lo único que hay que recordar de él es que tiene área 1 y está concentrado en t = 0.

Con el mismo razonamiento de antes (trocear la entrada en pulsos estrechos de anchura Δλ, cada uno con área x(λ)·Δλ), la suma se convierte en una integral:

y(t) = ∫ x(λ)·h(t − λ) dλ

He llamado λ a la variable de integración, el instante en que «nace» cada trozo de la entrada, porque τ ya es la constante de tiempo del RC. La respuesta al impulso del RC es:

h(t) = (1/τ)·e^(−t/τ) para t ≥ 0, y 0 antes

Tiene sentido: el impulso mete de golpe una carga en el condensador que lo deja a 1/τ voltios por voltio-segundo de área, y después se descarga por la resistencia con su constante de tiempo (capítulo 14 de *Circuitos*). Su área total es 1, que es la ganancia en continua del RC: en régimen permanente, la salida copia la entrada.

La integral se puede calcular numéricamente con el mismo `convolucion`, multiplicando por el paso Δt (cada muestra representa un trozo de área x·Δt). Con un escalón unidad a la entrada, la salida debería ser la carga del capítulo 14 de *Circuitos*, 1 − e^(−t/τ):

```python
TAU = 1e-3 * 0.1                         # R = 1 kΩ, C = 100 nF: τ = 100 µs
DT = 1e-6                                # paso de 1 µs, cien veces menor que τ


def h_rc_continua(t):
    return math.exp(-t / TAU) / TAU if t >= 0 else 0.0


n = 500                                  # 500 µs = 5τ
h_mues = [h_rc_continua((k + 0.5) * DT) for k in range(n)]   # punto medio de cada trozo
x_mues = [1.0] * n                       # escalón de 1 V
y_num = [v * DT for v in convolucion(x_mues, h_mues)[:n]]
for k in (100, 200, 499):
    t = (k + 1) * DT
    print(f"{t * 1e6:.0f} µs: {y_num[k]:.5f} frente a {1 - math.exp(-t / TAU):.5f}")
```

```text
101 µs: 0.63578 frente a 0.63578
201 µs: 0.86601 frente a 0.86601
500 µs: 0.99326 frente a 0.99326
```

La convolución numérica y la fórmula coinciden en las cinco cifras: a los 100 µs (más el microsegundo del primer trozo), el 63,2 %; a 5τ, el 99,3 %.

## La respuesta al escalón: lo que se mide

En el laboratorio no se puede dar un impulso: un pulso de área 1 V·s concentrado en 1 µs serían un millón de voltios. Lo que sí se puede dar es un **escalón**: el generador de funciones con una onda cuadrada lenta, o un relé que conecta la alimentación de un horno. Y no se pierde nada, porque el escalón y el impulso están unidos por una integral.

El escalón unidad u(t) vale 0 antes de t = 0 y 1 después. Metido en la convolución, el producto x(λ)·h(t − λ) solo es distinto de cero entre λ = 0 y λ = t, así que la **respuesta al escalón** s(t) es la integral de la respuesta al impulso:

s(t) = ∫₀ᵗ h(λ) dλ    y, al revés,    h(t) = ds/dt

La respuesta al impulso es la **pendiente** de la respuesta al escalón. Con el RC, la pendiente de 1 − e^(−t/τ) es (1/τ)·e^(−t/τ), que es h(t), como debe ser. La figura las pone juntas: donde el escalón sube más deprisa, al principio, la respuesta al impulso es máxima.

![Gráfica con el tiempo en el eje horizontal, de 0 a 500 µs, y dos curvas del RC de 1 kΩ y 100 nF. En azul, la respuesta al escalón s(t) = 1 − e^(−t/τ), que sube desde 0 y pasa por 0,632 en t = τ = 100 µs, marcado con una línea discontinua, para acercarse a 1 a los 500 µs. En amarillo, la respuesta al impulso multiplicada por τ, τ·h(t) = e^(−t/τ), que empieza en 1 y baja a 0,368 en t = τ. Las dos curvas se cruzan en 0,5 a unos 69 µs. Una nota indica que h(t) es la pendiente de s(t).](figures/03-rc-step-impulse.svg "Respuesta al escalón y al impulso del RC de referencia: la segunda es la derivada de la primera")

En la práctica se hace al revés de como lo has visto: se registra la respuesta al escalón con el osciloscopio (o, con el horno del capítulo 19, la temperatura minuto a minuto) y, si hace falta h, se deriva numéricamente. Derivar amplifica el ruido, así que casi nunca se deriva: se ajusta un modelo a la respuesta al escalón (eso hará el capítulo 19 con la planta térmica), o se trabaja directamente con s(t). El cálculo con muestras:

```python
s = [1 - math.exp(-(k * DT) / TAU) for k in range(301)]          # escalón «medido» cada 1 µs
h_der = [(s[k + 1] - s[k - 1]) / (2 * DT) for k in range(1, 300)]  # derivada centrada
print(round(h_der[99] * TAU, 4), round(math.exp(-1), 4))  # => 0.3679 0.3679
```

A los 100 µs, τ·h = 0,368 = e⁻¹, igual que la fórmula. Con medidas reales llenas de ruido, esa derivada saldría mucho peor: al restar dos muestras vecinas casi iguales, la diferencia es pequeña y el ruido de las dos no se cancela, así que domina el resultado.

Una consecuencia útil: la ganancia en continua de un sistema es el valor final de su respuesta al escalón, que es el área total de h. Con el RC, 1. Con la planta térmica de la parte IV, 5 K/W: un vatio sostenido acaba subiendo la temperatura cinco grados.

## Convolución gráfica: invertir y deslizar

La integral se entiende mejor dibujada. Para calcular y en un instante t concreto:

1. Dibuja la entrada x(λ) en función de λ.
2. Dibuja h(t − λ): es h **invertida** en el tiempo (h(−λ)) y **desplazada** hasta t. El extremo que en h era t = 0 queda ahora en λ = t, y la cola de la exponencial se extiende hacia el pasado, hacia la izquierda.
3. Multiplica las dos curvas punto a punto y calcula el área del producto. Esa área es y(t).
4. Repite para cada t: la curva invertida se desliza hacia la derecha y va barriendo la entrada.

La h invertida es un **peso de memoria**: dice cuánto cuenta en la salida de ahora lo que entró hace un rato. El RC recuerda con peso 1/τ lo que acaba de entrar y con un peso que cae exponencialmente lo que entró antes; la media móvil de cuatro muestras recuerda con el mismo peso las cuatro últimas y olvida por completo la quinta.

La figura lo hace con un pulso de 1 V y 200 µs a la entrada del RC, en el instante t = 150 µs, a mitad del pulso:

![Gráfica en dos paneles apilados, con el tiempo de 0 a 600 µs en el eje horizontal. Arriba, la entrada x(λ), un pulso rectangular de 1 V entre 0 y 200 µs dibujado en negro; la respuesta al impulso invertida y desplazada, h(t − λ) para t = 150 µs, dibujada en azul, que vale su máximo en λ = 150 µs y decae exponencialmente hacia la izquierda, y vale cero a la derecha de 150 µs; y la zona entre 0 y 150 µs bajo el producto de las dos, sombreada en amarillo claro, cuya área es la salida. Abajo, la salida y(t) del RC: sube como 1 − e^(−t/τ) hasta 0,865 V en t = 200 µs y después decae exponencialmente; un punto marca y(150 µs) = 0,777 V, el área sombreada de arriba.](figures/03-convolution-steps.svg "Convolución gráfica: el área bajo el producto de x(λ) y h(t − λ) es la salida en el instante t")

En t = 150 µs el producto solo existe entre 0 y 150 µs (antes no había entrada y después h vale cero, porque el RC no adivina el futuro), y su área es 1 − e^(−1,5) = 0,777 V. Cuando t pasa de 200 µs, la h invertida ya ha dejado atrás el final del pulso y el área se va reduciendo: la descarga.

```python
def y_pulso(t, ancho=200e-6):
    """Salida del RC con un pulso de 1 V entre 0 y ancho: la integral de la figura."""
    if t <= 0:
        return 0.0
    if t <= ancho:
        return 1 - math.exp(-t / TAU)
    return (1 - math.exp(-ancho / TAU)) * math.exp(-(t - ancho) / TAU)


x_pulso = [1.0 if k < 200 else 0.0 for k in range(600)]
h_mues = [h_rc_continua((k + 0.5) * DT) for k in range(600)]
y_graf = [v * DT for v in convolucion(x_pulso, h_mues)]
print(round(y_graf[149], 3), round(y_pulso(150e-6), 3))  # => 0.777 0.777
print(round(y_graf[349], 3), round(y_pulso(350e-6), 3))  # => 0.193 0.193
```

Que el sistema no pueda reaccionar antes de que llegue la entrada se lee en h: un sistema es **causal** si h(t) = 0 para t < 0. Todo circuito real lo es. Un filtro que procesa una grabación entera, en cambio, puede usar muestras «del futuro» del fichero, y los filtros de fase cero del capítulo 14 lo aprovechan.

## Propiedades que se usan sin pensar

La convolución tiene tres propiedades algebraicas que convierten diagramas de bloques en cuentas:

- **Conmutativa**: x ∗ h = h ∗ x. Da igual qué señal se invierta y se deslice. Es la razón de que, en un sistema LTI, entrada y respuesta al impulso jueguen papeles intercambiables.
- **Asociativa**: (x ∗ h₁) ∗ h₂ = x ∗ (h₁ ∗ h₂). Dos sistemas en cadena equivalen a uno solo con respuesta al impulso h₁ ∗ h₂. Y por la conmutativa, **el orden de la cadena no importa**: un filtro seguido de un amplificador es lo mismo que el amplificador seguido del filtro (siempre que los dos sean LTI y el segundo no cargue al primero).
- **Distributiva**: x ∗ (h₁ + h₂) = x ∗ h₁ + x ∗ h₂. Dos sistemas en paralelo cuyas salidas se suman equivalen a uno con h₁ + h₂. El PID de la parte IV es exactamente eso: tres sistemas en paralelo (proporcional, integral y derivada) sumados.

Comprobado con dos RC discretos en cadena, separados por un seguidor ideal para que el segundo no cargue al primero:

```python
x_prueba = [math.cos(0.2 * n) * (n % 7) for n in range(80)]
cadena = rc_recursivo(rc_recursivo(x_prueba, a), a)
h_doble = convolucion(h_rc, h_rc)[:200]
de_golpe = convolucion(x_prueba, h_doble)[:80]
print(max(abs(p - q) for p, q in zip(cadena, de_golpe)) < 1e-12)  # => True
print([round(v, 4) for v in h_doble[:4]])  # => [0.01, 0.018, 0.0243, 0.0292]
```

La respuesta al impulso de la cadena, h₁ ∗ h₂, ya no empieza en su máximo como la de un RC: empieza en 0,01, sube y luego baja. En continuo es (t/τ²)·e^(−t/τ): dos RC iguales responden con retraso, porque el segundo necesita que el primero se cargue antes de empezar. Es la forma típica de un sistema de **segundo orden sobreamortiguado**, la del horno con su sensor lento de la parte IV.

### Estabilidad: el área de |h|

El capítulo 1 definió la estabilidad BIBO: toda entrada acotada da una salida acotada. En un sistema LTI se comprueba con h sola. Si la entrada nunca pasa de M en valor absoluto, la convolución da |y[n]| ≤ M·Σ|h[k]|. Así que:

**Un sistema LTI es estable si y solo si Σ|h[n]| (o ∫|h(t)|dt en continuo) es finita.**

El RC lo cumple: Σ a·(1 − a)ⁿ = 1. El ejemplo opuesto es el **acumulador**, y[n] = y[n − 1] + x[n], cuya respuesta al impulso es un escalón que no se apaga nunca: h[n] = 1 para todo n ≥ 0. La suma de |h| es infinita, y basta un escalón (acotado) a la entrada para que la salida crezca sin límite, como una rampa:

```python
def acumulador(x):
    y, salida = 0.0, []
    for xn in x:
        y += xn
        salida.append(y)
    return salida


print(acumulador([1.0] * 5), sum(abs(v) for v in h_rc) < 1.0001)  # => [1.0, 2.0, 3.0, 4.0, 5.0] True
```

No es un ejemplo de laboratorio: la **posición** de un motor es la integral de su velocidad, así que de tensión a posición el motor de referencia es inestable en este sentido; una tensión constante lo hace girar sin parar y el ángulo crece sin límite. Por eso el control de posición del capítulo 28 necesita realimentación sí o sí, y por eso el término integral de un PID, que es un acumulador, tiene sus propios problemas (el *windup* del capítulo 24).

## Las senoides atraviesan sin deformarse

En el capítulo 19 de *Circuitos* viste, con ngspice, que una senoide sale de un RC como senoide, más pequeña y retrasada, mientras que una cuadrada sale deformada. Con la convolución se puede demostrar por qué, y la demostración sirve para cualquier sistema LTI.

La cuenta es más limpia con la exponencial compleja e^(jωt), que por la fórmula de Euler (capítulo 21 de *Circuitos*) contiene un coseno y un seno a la vez. Métela en la convolución, escrita con la h fija y la entrada desplazada (la forma conmutada):

y(t) = ∫ h(λ)·e^(jω(t − λ)) dλ = e^(jωt) · ∫ h(λ)·e^(−jωλ) dλ

El factor e^(jωt) sale fuera de la integral, porque no depende de λ, y lo que queda dentro **no depende de t**: es un número complejo fijo para cada frecuencia, que se llama la **respuesta en frecuencia** del sistema:

H(jω) = ∫ h(λ)·e^(−jωλ) dλ

La salida es la misma exponencial de la entrada multiplicada por H(jω): su módulo escala la amplitud y su argumento la desfasa. La forma no cambia. En lenguaje de álgebra lineal, las exponenciales complejas son **autofunciones** de los sistemas LTI: el sistema solo las multiplica por un número. Ninguna otra señal tiene esa propiedad.

Para el RC, la integral se hace a mano: ∫₀^∞ (1/τ)·e^(−λ/τ)·e^(−jωλ) dλ = 1/(1 + jωτ), justo el H del divisor de impedancias del capítulo 23 de *Circuitos*. Dos caminos muy distintos (impedancias con jω o la integral de h) llevan al mismo sitio. Numéricamente, en fc = 1/(2πτ):

```python
def respuesta_frecuencia(h_func, f, t_max=2e-3, dt=1e-7):
    """H(jω) = ∫ h(λ)·e^(−jωλ) dλ con la regla del punto medio."""
    w = 2 * math.pi * f
    n = round(t_max / dt)
    return sum(h_func((k + 0.5) * dt) * cmath.exp(-1j * w * (k + 0.5) * dt) for k in range(n)) * dt


fc = 1 / (2 * math.pi * TAU)
H = respuesta_frecuencia(h_rc_continua, fc)
print(round(fc), round(H.real, 4), round(H.imag, 4))  # => 1592 0.5 -0.5
print(round(20 * math.log10(abs(H)), 2), round(math.degrees(cmath.phase(H)), 1))  # => -3.01 -45.0
```

0,5 − 0,5j: −3,01 dB y −45°, el punto de corte de siempre, obtenido solo a partir de la respuesta al impulso.

Eso tiene dos consecuencias que organizan el resto del libro:

1. **El dominio de la frecuencia es otra forma de ver lo mismo.** h(t) y H(jω) contienen la misma información: una describe el sistema en el tiempo y la otra en frecuencia, y la integral de arriba pasa de una a otra. Esa integral es la **transformada de Fourier** de h (capítulo 5); la versión con s = σ + jω en lugar de jω es la **transformada de Laplace** (capítulo 7).
2. **Una convolución en el tiempo es un producto en frecuencia.** Si la entrada se puede escribir como suma de senoides, cada una atraviesa el sistema multiplicada por su H(jω), y la salida es la suma de los resultados: multiplicar es mucho más fácil que convolucionar. El capítulo 4 hace exactamente eso con la onda cuadrada del PWM.

En discreto pasa lo mismo, con una suma en lugar de una integral: H = Σ h[n]·e^(−jΩn), donde Ω es la frecuencia en radianes por muestra (Ω = 2π·f/fs). La media de cuatro muestras, por ejemplo, anula por completo la frecuencia fs/4, porque sus cuatro muestras de un periodo suman cero:

```python
def H_discreta(h, f, fs):
    omega = 2 * math.pi * f / fs
    return sum(hn * cmath.exp(-1j * omega * n) for n, hn in enumerate(h))


fs = 1000
for f in (0, 50, 125, 250):
    print(f, round(abs(H_discreta(media4, f, fs)), 3))
```

```text
0 1.0
50 0.939
125 0.653
250 0.0
```

Una media de cuatro lecturas tomadas cada milisegundo deja pasar la continua entera, el 94 % de una interferencia de 50 Hz y nada de 250 Hz. Si lo que querías era quitar los 50 Hz de la red, te has equivocado de filtro: hace falta una media de 20 lecturas, que dura exactamente un periodo de red (ejercicio 2). La transformada Z (capítulo 13) generaliza esta cuenta.

## Cuando el sistema no es LTI

Casi nada real es LTI del todo, y casi todo lo es lo bastante en algún sentido:

- **No lineal, pero suave**: un transistor, un motor con fricción seca o la planta térmica con radiación. Se **linealiza** alrededor del punto de trabajo, como el modelo de pequeña señal del capítulo 9 de *Electrónica analógica*: para variaciones pequeñas, la curva es una recta y el sistema es LTI. El modelo promediado del capítulo 18 de *Electrónica de potencia* hizo eso con un convertidor que conmuta. La respuesta al impulso y la H(jω) que se obtienen valen solo cerca de ese punto.
- **No lineal de verdad**: la saturación (un operacional que llega a la alimentación, un PWM que no pasa del 100 %), la zona muerta o la histéresis. No se pueden linealizar alrededor de la discontinuidad; se analizan aparte o se evitan. El *windup* del capítulo 24 es el lazo que deja de ser lineal porque el actuador se satura.
- **Variante en el tiempo**: el más curioso es el propio **muestreo**. Muestrear es lineal (la muestra del doble de señal es el doble), pero no invariante: si retrasas la entrada media muestra, las muestras nuevas no son las viejas retrasadas, sino valores distintos. Por eso el paso del continuo al discreto necesita su propia teoría (capítulo 12).

```python
def muestrear(señal, t_retraso=0.0, T=1e-3, n=4):
    return [round(señal(k * T - t_retraso), 3) for k in range(n)]


def onda(t):
    return math.sin(2 * math.pi * 200 * t)


print(muestrear(onda), muestrear(onda, 1e-3))  # => [0.0, 0.951, 0.588, -0.588] [-0.951, 0.0, 0.951, 0.588]
print(muestrear(onda, 0.5e-3))  # => [-0.588, 0.588, 0.951, 0.0]
```

Con un retraso de un periodo de muestreo entero, las muestras son las mismas corridas un puesto (la primera, −0,951, es la que la señal tenía un milisegundo antes de empezar). Con medio periodo, salen otros números que no son ningún desplazamiento de los primeros.

## En la mesa

Vas a comprobar con el RC de referencia que la respuesta al escalón y la respuesta en frecuencia son dos caras del mismo sistema: medirás τ con una cuadrada y predecirás con ella lo que hace una senoide.

Material: una resistencia de 1 kΩ al 1 %, un condensador de 100 nF (de película, al 5 %), la placa de prototipos, el generador de funciones y un osciloscopio de dos canales (o la tarjeta de sonido del capítulo 20 de *Circuitos* para la parte senoidal, aunque la cuadrada se ve mejor con el osciloscopio). Pon el generador en *High Z* para que la amplitud que marca sea la real sobre el circuito.

1. **Respuesta al escalón.** Onda cuadrada de 0 a 1 V (amplitud 0,5 V con 0,5 V de *offset*) a 500 Hz: cada semiperiodo dura 1 ms, diez constantes de tiempo, así que el condensador se carga del todo. Canal 1 en la entrada, canal 2 en el condensador, disparo en el flanco de subida del canal 1. Con los cursores, mide el tiempo hasta que la salida llega a 0,632 V (eso es τ) y el tiempo de subida del 10 % al 90 % (2,2·τ).
2. **Respuesta en frecuencia.** Senoide de 1 V de pico a 1592 Hz. Mide el cociente de amplitudes y el retraso de la salida respecto a la entrada en el cruce por cero.
3. **Comprueba la coherencia.** Con el τ medido en el paso 1, calcula 1/(1 + j2πfτ) y compáralo con lo medido en el paso 2. Si el sistema es LTI, tienen que coincidir.

Los valores esperados, calculados y simulados:

```python
R, C = 1e3, 100e-9
tau = R * C
f = 1592
Hm = 1 / (1 + 2j * math.pi * f * tau)
retraso = -cmath.phase(Hm) / (2 * math.pi * f)
print(round(tau * 1e6), round(2.2 * tau * 1e6), round(abs(Hm), 3), round(retraso * 1e6, 1))  # => 100 220 0.707 78.5
# Con las tolerancias (R ±1 %, C ±5 %), τ entre:
print(round(0.99 * 0.95 * tau * 1e6, 1), round(1.01 * 1.05 * tau * 1e6, 1))  # => 94.0 106.0
```

```spice
RC de referencia: escalon y senoide en fc
Vq inq 0 PULSE(0 1 10u 10n 10n 1m 2m)
Rq inq outq 1k
Cq outq 0 100n
Vs ins 0 AC 1
Rs ins outs 1k
Cs outs 0 100n
.control
tran 0.1u 1.5m
meas tran t63 when v(outq)=0.632 rise=1
meas tran t10 when v(outq)=0.1 rise=1
meas tran t90 when v(outq)=0.9 rise=1
let tau = t63 - 10u
let tsub = t90 - t10
print tau  $ => 100 µs
print tsub  $ => 220 µs
ac lin 1 1592 1592
let g = vm(outs)
let fase = 180/pi*cph(outs)
print g  $ => 0,7071
print fase  $ => -45,0
.endc
.end
```

Lo que deberías ver: τ entre 94 y 106 µs según las tolerancias de tus componentes, un tiempo de subida de 2,2 veces ese valor, y en la senoide una amplitud de salida de unos 0,707 V retrasada unos 78,5 µs. Si tu τ medido es, por ejemplo, 103 µs, la senoide debería dar |H| = 1/√(1 + (2π·1592·103·10⁻⁶)²) ≈ 0,697 y un desfase de −45,9°: la medida del escalón predice la de la senoide. Esa coherencia es la prueba práctica de que el RC es LTI; con un circuito no lineal (prueba a poner un LED en paralelo con el condensador y a subir la amplitud a 3 V), la predicción falla.

## Avería

Montas el RC, mides con la cuadrada de 0 a 1 V y obtienes τ = 105 µs, un 5 % más de lo previsto, aunque has medido la resistencia (1,000 kΩ) y el condensador (100,0 nF) con el multímetro. La senoide confirma el error: la frecuencia de −3 dB sale en 1516 Hz en lugar de 1592. Mirando con más zoom la tensión en la salida del generador (canal 1) justo en el flanco de subida, ves que no salta de 0 a 1 V, sino a 0,952 V, y después sube despacio hasta 1 V en unos 500 µs. El generador está en *High Z*.

<details class="ej" markdown="1">
<summary>¿Qué está pasando?</summary>

El generador tiene una resistencia interna de 50 Ω (capítulo 20 de *Circuitos*), y está **en serie** con la resistencia del RC: el condensador se carga a través de 1050 Ω, no de 1000. La constante de tiempo es 1050 Ω · 100 nF = 105 µs y la frecuencia de corte, 1/(2π·105 µs) = 1516 Hz.

El escalón en el canal 1 lo delata: en el instante del flanco, el condensador está descargado y actúa como un cortocircuito, así que la salida del generador forma un divisor de 50 Ω con 1000 Ω y cae a 1 V · 1000/1050 = 0,952 V. A medida que el condensador se carga, la corriente baja y la caída en los 50 Ω desaparece. El ajuste *High Z* solo cambia el número que muestra la pantalla; la resistencia interna sigue ahí.

```python
tau_real = (1e3 + 50) * 100e-9
print(round(tau_real * 1e6), round(1 / (2 * math.pi * tau_real)), round(1e3 / 1050, 3))  # => 105 1516 0.952
```

```spice
RC con la resistencia interna del generador
Vg g 0 PULSE(0 1 10u 10n 10n 1m 2m)
Rint g gen 50
R1 gen out 1k
C1 out 0 100n
.control
tran 0.1u 1.5m
meas tran t63 when v(out)=0.632 rise=1
meas tran vgen find v(gen) at=10.1u
let tau = t63 - 10u
print tau  $ => 105 µs
print vgen  $ => 0,952 V
.endc
.end
```

Desde el punto de vista de los sistemas, el «sistema» que estás midiendo no es el RC, sino el RC más la fuente que lo excita. La lección es general: la respuesta al impulso o al escalón describe **todo** lo que hay entre el punto donde inyectas y el punto donde mides. Arreglos: usa una resistencia diez veces mayor (10 kΩ y 10 nF dan el mismo τ con un error del 0,5 %), mide la entrada del RC en el propio circuito y no en el mando del generador, o resta los 50 Ω en las cuentas.
</details>

## Resumen

- Un sistema **lineal e invariante en el tiempo** (LTI) queda descrito entero por su **respuesta al impulso** h: la salida a cualquier entrada es la **convolución** y = x ∗ h, la suma (o integral) de copias de h retrasadas y escaladas por cada trozo de la entrada.
- En discreto, y[n] = Σ x[k]·h[n − k]: dos bucles. La media móvil tiene h finita (FIR); el RC discretizado, h[n] = a·(1 − a)ⁿ infinita (IIR), que se calcula barato con recursión.
- En continuo, y(t) = ∫ x(λ)·h(t − λ) dλ. El RC tiene h(t) = (1/τ)·e^(−t/τ).
- Lo que se mide es la **respuesta al escalón** s(t), que es la integral de h; h es su pendiente. La ganancia en continua es el valor final de s, el área de h.
- **Convolución gráfica**: invertir h, deslizarla hasta t y calcular el área del producto. h invertida es el peso con que el sistema recuerda el pasado; un sistema causal tiene h = 0 para t < 0.
- Cadena de sistemas: h₁ ∗ h₂, en cualquier orden. Paralelo: h₁ + h₂. **Estable** si y solo si ∫|h| es finita; el acumulador (y la posición de un motor) no lo es.
- Las exponenciales complejas y las senoides son **autofunciones**: salen multiplicadas por H(jω) = ∫ h(λ)·e^(−jωλ) dλ, la respuesta en frecuencia. Para el RC, 1/(1 + jωτ). Convolución en el tiempo es producto en frecuencia.
- Lo que no es LTI se linealiza alrededor del punto de trabajo; el muestreo es lineal pero no invariante.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Dos RC de referencia en cadena, sin seguidor entre ellos: ¿es la respuesta al impulso del conjunto h ∗ h? ¿Es LTI el conjunto?</summary>

El conjunto **sí es LTI**: es un circuito de resistencias y condensadores, todo lineal y con valores fijos. Pero su respuesta al impulso **no** es h ∗ h, porque la regla de la cadena (asociativa) supone que la salida del primer bloque es la misma esté o no conectado el segundo. Aquí no: el segundo RC, a frecuencias altas, es casi su resistencia de 1 kΩ en paralelo con el primer condensador, y lo descarga. Es el efecto de carga del capítulo 23 de *Circuitos*.

Se ve en la frecuencia: con seguidor, H = 1/(1 + jωτ)², que en fc vale (1/√2)² = 0,5. Sin seguidor, el análisis nodal da H = 1/(1 + 3jωτ − (ωτ)²):

```python
w = 2 * math.pi * fc
con_seguidor = 1 / (1 + 1j * w * TAU) ** 2
sin_seguidor = 1 / (1 + 3j * w * TAU - (w * TAU) ** 2)
print(round(abs(con_seguidor), 3), round(abs(sin_seguidor), 3))  # => 0.5 0.333
```

0,333 en lugar de 0,5: el conjunto atenúa más. Sigue siendo un sistema de segundo orden con una h que empieza en cero y sube, pero distinta. La regla práctica para poder multiplicar (o convolucionar) bloques: impedancia de entrada de cada etapa al menos diez veces mayor que la de salida de la anterior, o un seguidor.
</details>

<details class="ej" markdown="1">
<summary>2. Quieres eliminar del todo el zumbido de 50 Hz en una lectura del ADC tomada cada milisegundo. ¿De cuántas muestras tiene que ser la media móvil? ¿Qué le pasa a una señal de 25 Hz?</summary>

Una media de L muestras anula una frecuencia cuando esas L muestras cubren un número entero de periodos de ella: la suma de un seno a lo largo de periodos completos es cero. Con fs = 1 kHz, un periodo de 50 Hz son 20 muestras, así que hace falta L = 20 (o 40, 60…). Con la H discreta de la sección de las senoides:

```python
media20 = [1 / 20] * 20
for f in (50, 100, 150, 25, 10):
    print(f, round(abs(H_discreta(media20, f, 1000)), 4))
```

```text
50 0.0
100 0.0
150 0.0
25 0.6373
10 0.9356
```

Elimina los 50 Hz y también todos sus armónicos (100, 150 Hz…), porque también completan un número entero de periodos en 20 ms: justo lo que hace falta con el zumbido de la red, que nunca es una senoide pura. El precio: una señal de 25 Hz baja al 64 % y una de 10 Hz al 94 %; y la respuesta al escalón tarda 20 ms en completarse. Para la temperatura de un horno, que cambia en minutos, ese retraso no importa nada.

Es el mismo principio que usan los multímetros de sobremesa: integran la medida durante un número entero de ciclos de red (lo llaman NPLC, *number of power line cycles*) para rechazar el zumbido.
</details>

<details class="ej" markdown="1">
<summary>3. Un firmware de termostato filtra la lectura del NTC cada 100 ms con y = y + (x − y)/16. ¿Cuál es su respuesta al impulso? ¿Cuánto tarda en llegar al 95 % tras un escalón? ¿A qué RC equivale?</summary>

Es el RC discreto con a = 1/16: y[n] = (15/16)·y[n − 1] + (1/16)·x[n], así que h[n] = (1/16)·(15/16)ⁿ. La respuesta al escalón es la suma de h, 1 − (15/16)ⁿ⁺¹, y llega al 95 % cuando (15/16)ⁿ⁺¹ = 0,05:

```python
a_ntc, T = 1 / 16, 0.1
n95 = math.log(0.05) / math.log(1 - a_ntc) - 1
tau_eq = -T / math.log(1 - a_ntc)
print(round(n95, 1), round((n95 + 1) * T, 2), round(tau_eq, 2))  # => 45.4 4.64 1.55
s_ntc = acumulador([a_ntc * (1 - a_ntc) ** n for n in range(47)])
print(round(s_ntc[45], 3), round(s_ntc[46], 3))  # => 0.949 0.952
```

Unas 46 lecturas, 4,6 s. Cada muestra multiplica lo que falta por 15/16, que es lo mismo que e^(−T/τ) con τ = −T/ln(15/16) = 1,55 s: el filtro equivale a un RC de 1,55 s de constante de tiempo (la aproximación de Euler, τ ≈ T/a = 1,6 s, se queda cerca porque a es pequeño). El 95 % de un RC llega en 3τ = 4,6 s, que coincide.

¿Importa? El disipador de la planta térmica tiene τ = 300 s y el sensor 15 s (capítulo 19): 1,55 s más de retraso no cambian casi nada. Pero en un lazo de control rápido, como el de velocidad del motor, un filtro así en la medida añade un retraso que se come margen de fase (capítulo 21). Cada filtro que pones en la realimentación forma parte del sistema que controlas.
</details>
