# Series de Fourier

El PWM del ATmega es una onda cuadrada de 0 a 5 V. Cuando lo pasas por un RC para hacer un DAC barato (capítulo 14 de *Electrónica digital*), sale una continua con un rizado pequeño; cuando lo aplicas a un motor, la corriente sale casi lisa; cuando lo miras con la FFT del osciloscopio, aparece un bosque de rayas a 3, 5, 7… veces su frecuencia. Las tres observaciones tienen la misma explicación: **una onda periódica es una suma de senoides**, y cada una de ellas atraviesa un sistema LTI sin deformarse, multiplicada por su H(jω) (capítulo 3).

Este capítulo convierte esa frase en cuentas. Vas a ver por qué las senoides de frecuencias distintas se pueden separar, cómo se calculan los coeficientes de la **serie de Fourier** con una media, cuál es el espectro de la onda cuadrada y del PWM con cualquier ciclo de trabajo, por qué la suma de senoides se pasa de frenada en los saltos (el **fenómeno de Gibbs**), dónde está la potencia de una señal (**Parseval**) y cómo se mide la deformación de una senoide con la **distorsión armónica total**. Al final sabrás leer el espectro de una cuadrada y diagnosticar con él un ciclo de trabajo que no es el que debería.

## La idea: una onda periódica es una suma de senoides

Una señal es **periódica** con periodo T si se repite: x(t + T) = x(t) para todo t. Su **frecuencia fundamental** es f₀ = 1/T y su pulsación, ω₀ = 2πf₀. Joseph Fourier propuso, a principios del siglo XIX y estudiando cómo se propaga el calor, que cualquier señal así se puede escribir como:

x(t) = a₀ + Σₙ [aₙ·cos(nω₀t) + bₙ·sin(nω₀t)],   n = 1, 2, 3…

Un término constante, a₀ (el valor medio), y una senoide en cada múltiplo entero de la fundamental: los **armónicos**. El armónico n = 1 es la fundamental; el n = 3, el tercer armónico, a 3f₀. No hay senoides a 1,5·f₀ ni a cualquier otra frecuencia: si la señal se repite cada T, todas sus componentes tienen que repetirse también cada T, y solo las de frecuencia n·f₀ lo hacen.

Antes de demostrar nada, mira el efecto. Una senoide de 1 kHz sola no se parece a una cuadrada; súmale un tercio de su tercer armónico y empieza a cuadrarse; añade el quinto, con un quinto de amplitud, y ya se adivinan los flancos:

```python
import cmath
import math


def suma_parcial(t, armonicos, f0=1000):
    """Suma de los armónicos impares hasta 'armonicos' con amplitud 4/(nπ)."""
    return sum(4 / (math.pi * n) * math.sin(2 * math.pi * n * f0 * t)
               for n in range(1, armonicos + 1, 2))


for arm in (1, 3, 5, 51):
    print(arm, round(suma_parcial(0.25e-3, arm), 3), round(suma_parcial(0.05e-3, arm), 3))
```

```text
1 1.273 0.393
3 0.849 0.737
5 1.103 0.991
51 0.988 1.033
```

En el centro del semiperiodo (t = 0,25 ms) la suma se va acercando a 1, oscilando alrededor; cerca del flanco (t = 0,05 ms), donde la fundamental sola apenas vale 0,39, los armónicos altos la empujan hacia 1. Con 26 armónicos impares, a poco más de un 1 % en el centro y a un 3 % junto al flanco, donde la suma se pasa de 1 (más abajo verás por qué no deja de pasarse nunca). Esa es la serie de la onda cuadrada de ±1, que deduciremos más abajo.

## Ortogonalidad: cómo se separan los armónicos

Si una señal es una suma de senoides, ¿cómo se averigua cuánto hay de cada una? La clave es una propiedad de las senoides de frecuencias múltiplo de f₀: **la media de su producto a lo largo de un periodo es cero, salvo que tengan la misma frecuencia**.

- media de sin(mω₀t)·sin(nω₀t) = 0 si m ≠ n, y 1/2 si m = n;
- media de cos(mω₀t)·cos(nω₀t) = 0 si m ≠ n, y 1/2 si m = n;
- media de sin(mω₀t)·cos(nω₀t) = 0 siempre.

La razón es trigonométrica: el producto de dos senoides es la suma de dos senoides, una a la frecuencia suma y otra a la diferencia (sin A·sin B = [cos(A − B) − cos(A + B)]/2). Si m ≠ n, las dos son de frecuencia múltiplo de f₀ y su media en un periodo es cero. Si m = n, la de la diferencia es cos(0) = 1, una constante, y queda 1/2. Se dice que las senoides son **ortogonales**, como dos ejes perpendiculares: la proyección de una sobre la otra es nula.

Compruébalo con muestras (con N muestras por periodo, la media es exacta para armónicos por debajo de N/2):

```python
def media_periodo(f, n_muestras=1000):
    """Media de f(θ) con θ = 2π·k/N, un periodo de la fundamental."""
    return sum(f(2 * math.pi * k / n_muestras) for k in range(n_muestras)) / n_muestras


def prod_sin(m, n):
    return round(media_periodo(lambda th: math.sin(m * th) * math.sin(n * th)), 12) + 0.0


print(prod_sin(3, 3), prod_sin(3, 5), prod_sin(1, 2))  # => 0.5 0.0 0.0
print(round(media_periodo(lambda th: math.sin(4 * th) * math.cos(4 * th)), 12))  # => 0.0
```

Con eso, los coeficientes salen solos. Multiplica la serie entera por sin(nω₀t) y haz la media: todos los términos se anulan menos el de bₙ, que da bₙ/2. Así:

- a₀ = media de x(t)
- aₙ = 2·media de x(t)·cos(nω₀t)
- bₙ = 2·media de x(t)·sin(nω₀t)

Es la misma cuenta que hiciste en el capítulo 9 de *Electrónica analógica* para medir la distorsión en ngspice («la amplitud del armónico k es el doble de la media del producto por sin(kωt) y por cos(kωt)»), y la que el capítulo 28 de *Circuitos* usó para sacar la amplitud de un tono de una grabación. Ahora sabes por qué funciona: el producto por la senoide de prueba deja una constante solo si la señal contiene esa frecuencia.

## Calcular coeficientes con Python

Una función que recibe la señal de un periodo (como función de θ = ω₀t, de 0 a 2π) y devuelve sus coeficientes:

```python
def coeficientes(x, n_max, n_muestras=4096):
    """a0 y listas a[n], b[n] (n = 1..n_max) de la serie de Fourier de x(θ)."""
    th = [2 * math.pi * (k + 0.5) / n_muestras for k in range(n_muestras)]   # puntos medios
    xs = [x(t) for t in th]
    a0 = sum(xs) / n_muestras
    a = [2 * sum(v * math.cos(n * t) for v, t in zip(xs, th)) / n_muestras for n in range(1, n_max + 1)]
    b = [2 * sum(v * math.sin(n * t) for v, t in zip(xs, th)) / n_muestras for n in range(1, n_max + 1)]
    return a0, a, b


def cuadrada(th):
    return 1.0 if (th % (2 * math.pi)) < math.pi else -1.0


a0, a, b = coeficientes(cuadrada, 7)
print(round(a0, 6), [round(v, 4) for v in b])  # => 0.0 [1.2732, 0.0, 0.4244, 0.0, 0.2546, 0.0, 0.1819]
print(round(4 / math.pi, 4), round(4 / (3 * math.pi), 4), max(abs(v) for v in a) < 1e-12)  # => 1.2732 0.4244 True
```

La cuadrada de ±1 tiene media cero, ningún coseno, ningún armónico par, y senos de amplitud 4/(nπ) en los impares: 1,273, 0,424, 0,255, 0,182… La integral exacta da lo mismo: en el primer semiperiodo x = 1 y en el segundo −1, así que bₙ = (2/π)·∫₀^π sin(nθ)dθ = (2/(nπ))·(1 − cos nπ), que vale 4/(nπ) si n es impar y 0 si es par.

Fíjate en el primer número: la **fundamental de una cuadrada de ±1 tiene 1,273 de amplitud**, más que la propia cuadrada. No es una paradoja: la cuadrada pasa todo el tiempo en ±1, y una senoide que la «ajuste» tiene que salirse por arriba en el centro para compensar lo que le falta cerca de los cruces.

## Amplitud y fase; la forma exponencial

Cada pareja aₙ·cos + bₙ·sin es una sola senoide con amplitud y fase, como en los fasores del capítulo 21 de *Circuitos*:

aₙ·cos(nω₀t) + bₙ·sin(nω₀t) = Aₙ·cos(nω₀t + φₙ),  Aₙ = √(aₙ² + bₙ²),  φₙ = −atan2(bₙ, aₙ)

La lista de amplitudes Aₙ frente a la frecuencia n·f₀ es el **espectro de amplitud**; la de fases, el **espectro de fase**. Es lo que dibuja la FFT de un osciloscopio (normalmente, solo la amplitud, en dB).

Hay una forma más compacta, que es la que usan los programas y la que llevará a la transformada del capítulo 5. Con la fórmula de Euler, cos θ = (e^(jθ) + e^(−jθ))/2, cada senoide se parte en dos exponenciales complejas que giran en sentidos opuestos, una de frecuencia +nf₀ y otra de −nf₀:

x(t) = Σₙ cₙ·e^(jnω₀t),  n = …, −2, −1, 0, 1, 2…,   cₙ = media de x(t)·e^(−jnω₀t)

Un solo coeficiente complejo por frecuencia, con módulo y fase dentro. Para una señal real, c₋ₙ es el conjugado de cₙ (las dos exponenciales se combinan en un coseno real), y la relación con la forma trigonométrica es c₀ = a₀ y |cₙ| = Aₙ/2. Ese «dividido entre dos» es la fuente de confusión número uno al leer espectros: el **espectro de dos caras** (frecuencias positivas y negativas) reparte la amplitud entre ±nf₀; el **de una cara**, el que mide un instrumento, la junta en +nf₀. En este libro, salvo que se diga lo contrario, los espectros son de una cara y con amplitudes de pico.

```python
def c_n(x, n, n_muestras=4096):
    th = [2 * math.pi * (k + 0.5) / n_muestras for k in range(n_muestras)]
    return sum(x(t) * cmath.exp(-1j * n * t) for t in th) / n_muestras


c1, cm1 = c_n(cuadrada, 1), c_n(cuadrada, -1)
print(round(abs(c1), 4), round(2 * abs(c1), 4), round(math.degrees(cmath.phase(c1)), 1))  # => 0.6366 1.2732 -90.0
print(abs(cm1 - c1.conjugate()) < 1e-12)  # => True
```

|c₁| = 0,637, la mitad de 1,273; la fase de −90° dice que la fundamental es un seno (un coseno retrasado un cuarto de periodo).

## La onda cuadrada y el PWM

El PWM de referencia vale 5 V durante una fracción D del periodo y 0 V el resto. Su media es 5·D, y sus armónicos salen de la integral de cₙ sobre el tramo alto, de θ = 0 a 2πD:

cₙ = (5/(2π))·∫₀^(2πD) e^(−jnθ)dθ  →  Aₙ = 2|cₙ| = (10/(nπ))·|sin(nπD)|

Tres consecuencias que se leen en la fórmula:

1. **La envolvente cae como 1/n**: el décimo armónico tiene, como mucho, una décima parte de la amplitud del primero. Es la huella de una señal con saltos (más abajo verás que una señal sin saltos cae más deprisa).
2. **El factor |sin(nπD)| abre huecos**: se anula cuando nD es entero. Con D = 0,5 desaparecen todos los pares; con D = 0,25, los múltiplos de 4; con D = 0,1, los múltiplos de 10.
3. **Con D pequeño, los armónicos bajos se igualan**: para nπD ≪ 1, sin(nπD) ≈ nπD y Aₙ ≈ 10·D, igual para todos. Un pulso muy estrecho tiene un espectro casi plano hasta n ≈ 1/(2D): es el anticipo del impulso, cuyo espectro es plano del todo (capítulo 5).

Compruébalo contra el cálculo numérico:

```python
def pwm(d, amplitud=5.0):
    return lambda th: amplitud if (th % (2 * math.pi)) < 2 * math.pi * d else 0.0


def amplitud_pwm(n, d, amplitud=5.0):
    return 2 * amplitud / (n * math.pi) * abs(math.sin(n * math.pi * d))


for d in (0.5, 0.25):
    a0, a, b = coeficientes(pwm(d), 8)
    numerico = [round(math.hypot(p, q), 3) for p, q in zip(a, b)]
    formula = [round(amplitud_pwm(n, d), 3) for n in range(1, 9)]
    print(d, round(a0, 3), numerico == formula, numerico)
```

```text
0.5 2.5 True [3.183, 0.0, 1.061, 0.0, 0.637, 0.0, 0.455, 0.0]
0.25 1.25 True [2.251, 1.592, 0.75, 0.0, 0.45, 0.531, 0.322, 0.0]
```

![Dos espectros de amplitud apilados, con el número de armónico n de 0 a 12 en el eje horizontal y la amplitud de pico en voltios, de 0 a 3,5 V, en el vertical. Arriba, el PWM de 5 V con D = 0,5: una raya de 2,5 V en n = 0 (la media) y rayas en los impares, 3,18 V en n = 1, 1,06 V en n = 3, 0,64 V en n = 5, 0,45 V en n = 7, 0,35 V en n = 9 y 0,29 V en n = 11; los pares valen cero. Una curva discontinua marca la envolvente 10/(nπ). Abajo, el mismo PWM con D = 0,25: 1,25 V en n = 0, 2,25 V en n = 1, 1,59 V en n = 2, 0,75 V en n = 3, cero en n = 4, 0,45 V en n = 5, 0,53 V en n = 6, 0,32 V en n = 7, cero en n = 8 y así sucesivamente, con huecos en los múltiplos de 4; la envolvente discontinua es la misma.](figures/04-pwm-spectrum.svg "Espectro del PWM de 5 V con D = 0,5 y D = 0,25: misma envolvente 10/(nπ), huecos distintos")

El retraso no cambia el espectro de amplitud: si desplazas el PWM en el tiempo un intervalo t₀, cada armónico n se retrasa también t₀, que para él son n·ω₀·t₀ radianes de fase. Las amplitudes son las mismas; solo giran las fases, más cuanto más alto es el armónico. Esto lo usa el capítulo 5: un retraso puro es un sistema con |H| = 1 y fase que crece en línea recta con la frecuencia.

## Simetrías: armónicos que faltan sin hacer cuentas

Algunos coeficientes se pueden anunciar mirando la forma de la onda:

- **Señal par**, x(−t) = x(t) (simétrica respecto al eje vertical): solo cosenos, todos los bₙ = 0. El producto por un seno, que es impar, tiene media cero.
- **Señal impar**, x(−t) = −x(t): solo senos y a₀ = 0. Es la cuadrada que empieza en t = 0 de los ejemplos.
- **Simetría de media onda**, x(t + T/2) = −x(t) (el segundo semiperiodo es el primero dado la vuelta): **solo armónicos impares**. Un armónico par completa un número entero de ciclos en T/2, así que vale lo mismo en t y en t + T/2; si la señal cambia de signo en ese medio periodo, la única forma de que el armónico encaje es que su amplitud sea cero. Un impar, en cambio, completa un número semientero de ciclos y cambia de signo, igual que la señal.

La tercera es la más útil en electrónica: cualquier deformación **simétrica** de una senoide (un recorte igual arriba y abajo, la distorsión de cruce del capítulo 13 de *Electrónica analógica*, la saturación de un transformador) solo genera armónicos impares; un armónico par en el espectro delata una **asimetría**. El PWM con D ≠ 0,5 no tiene simetría de media onda, y por eso aparecen los pares.

La otra regla mira la **suavidad**. Una señal con saltos (cuadrada, diente de sierra) tiene armónicos que caen como 1/n; una continua pero con esquinas (la triangular, cuya pendiente salta), como 1/n²; una con la pendiente continua pero con la curvatura a saltos, como 1/n³. Cada derivada continua de más divide la envolvente por otro n. La triangular de ±1 tiene armónicos impares de amplitud 8/(π²n²):

```python
def triangular(th):
    fase = (th % (2 * math.pi)) / (2 * math.pi)
    return 4 * fase - 1 if fase < 0.5 else 3 - 4 * fase


a0, a, b = coeficientes(triangular, 5)
print([round(math.hypot(p, q), 4) for p, q in zip(a, b)])  # => [0.8106, 0.0, 0.0901, 0.0, 0.0324]
print(round(8 / math.pi**2, 4), round(8 / (9 * math.pi**2), 4))  # => 0.8106 0.0901
```

El tercer armónico de la triangular es el 11 % de la fundamental; el de la cuadrada, el 33 %. Es la misma idea que el capítulo 26 de *Electrónica de potencia* y el 17 de *Diseño de placas* usaron con la envolvente del trapecio: los flancos más lentos solo mejoran las frecuencias altas, porque redondean la esquina y añaden un 1/n más a partir de cierta frecuencia.

## Sintetizar y el fenómeno de Gibbs

Si sumas los armónicos de la cuadrada hasta uno dado, obtienes una **suma parcial**: una aproximación que mejora con cada término añadido. En el centro de los semiperiodos converge sin problema, pero junto a cada salto aparece algo raro: un pico que se pasa del valor de la cuadrada y unas ondulaciones que lo siguen. Al añadir armónicos, el pico se estrecha y se acerca al salto, pero **no baja**: se queda en un 9 % del salto por encima. Es el **fenómeno de Gibbs**.

![Gráfica de un periodo de la onda cuadrada de ±1 a 1 kHz, con el tiempo de 0 a 1 ms en el eje horizontal y la amplitud de −1,4 a 1,4 en el vertical. En gris discontinuo, la cuadrada ideal. Superpuestas, tres sumas parciales de su serie de Fourier: con solo la fundamental (una senoide de amplitud 1,27, en gris claro), con los armónicos hasta el 7 (en amarillo, con cuatro ondulaciones por semiperiodo) y con los armónicos hasta el 39 (en azul, casi cuadrada, con ondulaciones finas). La curva azul se pasa de 1 justo después de cada salto hasta unos 1,18, y lo mismo por debajo de −1 después de la bajada; una nota marca ese pico del 9 % del salto.](figures/04-gibbs.svg "Sumas parciales de la cuadrada: más armónicos estrechan el pico de Gibbs, pero no lo bajan")

Mídelo: busca el máximo de la suma parcial justo después del flanco con cada vez más armónicos.

```python
def pico_gibbs(armonicos, puntos=4000):
    """Máximo de la suma parcial en el primer cuarto de periodo (1 kHz)."""
    return max(suma_parcial(k * 0.25e-3 / puntos, armonicos) for k in range(1, puntos))


for arm in (9, 39, 199):
    print(arm, round(pico_gibbs(arm), 4))
# El límite: (2/π)·Si(π), con Si(π) = ∫ sin(u)/u de 0 a π (regla del punto medio)
si_pi = sum(math.sin(u) / u for u in ((k + 0.5) * math.pi / 100000 for k in range(100000))) * math.pi / 100000
print(f"{2 / math.pi * si_pi:.4f}", round((2 / math.pi * si_pi - 1) / 2, 4))  # => 1.1790 0.0895
```

```text
9 1.1823
39 1.1792
199 1.179
```

1,179: el pico sobrepasa en 0,179 un salto de 2 (de −1 a +1), un 8,95 % del salto, y eso no cambia con más términos. Lo que sí cambia es la anchura: con más armónicos el pico se arrima al flanco, y la energía del error (su valor eficaz) tiende a cero. La serie converge «en media» aunque no converja uniformemente cerca del salto.

¿Importa en la práctica? Gibbs aparece cada vez que se **corta en seco** un espectro. Un filtro ideal que deja pasar hasta cierta frecuencia y nada por encima, aplicado a una cuadrada, da exactamente estas sumas parciales: sobrepasa un 9 % y ondula. Por eso los filtros digitales FIR diseñados truncando una respuesta ideal tienen rizado junto al corte, y se usan **ventanas** que suavizan el truncado (capítulo 14); por eso el capítulo 5 usará ventanas también para el espectro. Ojo con no confundirlo con el sobreimpulso de un sistema de segundo orden poco amortiguado (capítulo 9), que tiene otra causa y depende del amortiguamiento.

## Parseval: dónde está la potencia

El capítulo 2 definió la potencia media de una señal (normalizada a 1 Ω) como la media de x² y su valor eficaz como la raíz de eso; también viste que componentes de frecuencias distintas se suman en cuadratura. Con la ortogonalidad, eso se convierte en el **teorema de Parseval** para series de Fourier:

P = media de x(t)² = a₀² + Σₙ Aₙ²/2

Al elevar al cuadrado la serie aparecen productos cruzados entre armónicos distintos, pero su media es cero (ortogonalidad); solo sobreviven los cuadrados, cada uno con su media de 1/2. La potencia de la señal es la suma de las potencias de sus armónicos, y se puede repartir frecuencia a frecuencia.

Para la cuadrada de ±1, P = 1 (vale siempre ±1). La fundamental se lleva (4/π)²/2 = 8/π² = 0,811: el **81 % de la potencia** está en la fundamental, y los armónicos 1, 3 y 5 juntos suman el 93 %. Con el PWM, la potencia total es 25·D y la serie tiene que devolverla:

```python
print(round(8 / math.pi**2, 4), round(sum((4 / (math.pi * n)) ** 2 / 2 for n in (1, 3, 5)), 4))  # => 0.8106 0.9331
d = 0.25
serie = (5 * d) ** 2 + sum(amplitud_pwm(n, d) ** 2 / 2 for n in range(1, 200001))
print(25 * d, round(serie, 4))  # => 6.25 6.25
```

Con D = 0,25, la media aporta 1,25² = 1,5625 W (por ohmio) de los 6,25, el 25 %; el resto, el 75 %, está en los armónicos. Es la potencia que el RC de un DAC por PWM tiene que **tirar** como calor en su resistencia para dejar solo la media, y la razón de que un motor alimentado con PWM se caliente algo más que con continua de la misma media: la corriente de rizado también disipa en su resistencia.

## Por un sistema LTI: armónico a armónico

Aquí se juntan los dos últimos capítulos. Si un sistema LTI tiene respuesta en frecuencia H(jω), cada armónico de la entrada sale multiplicado por H(jnω₀): su amplitud por |H| y su fase desplazada por el argumento. La salida es la suma de los armónicos ya modificados:

y(t) = H(0)·a₀ + Σₙ |H(jnω₀)|·Aₙ·cos(nω₀t + φₙ + ∠H(jnω₀))

Ninguna convolución: un producto por armónico. Aplícalo al DAC por PWM del capítulo 14 de *Electrónica digital*: 62,5 kHz al 25 %, R = 10 kΩ, C = 100 nF (τ = 1 ms). Allí el rizado se estimó suponiendo una carga en línea recta (15,0 mV) y ngspice dio 15,5 mV. Con la serie se puede calcular la forma de onda entera:

```python
def salida_pwm_rc(t, d=0.25, f0=62_500, tau=1e-3, armonicos=400):
    """y(t) del PWM de 5 V por un RC paso bajo, sumando armónico a armónico."""
    y = 5 * d                                        # la media pasa con H(0) = 1
    for n in range(1, armonicos + 1):
        w = 2 * math.pi * n * f0
        cn = 5 / (2j * math.pi * n) * (1 - cmath.exp(-2j * math.pi * n * d))  # c_n del PWM
        hn = 1 / (1 + 1j * w * tau)
        y += 2 * (cn * hn * cmath.exp(1j * w * t)).real
    return y


ts = [k / 62_500 / 400 for k in range(400)]
ys = [salida_pwm_rc(t) for t in ts]
print(round(sum(ys) / len(ys), 4), round((max(ys) - min(ys)) * 1000, 2))  # => 1.25 14.98
h1 = 1 / abs(1 + 2j * math.pi * 62_500 * 1e-3)
print(round(amplitud_pwm(1, 0.25) * h1 * 2000, 2))  # => 11.46
```

Media 1,25 V y 15,0 mV de rizado de pico a pico: lo mismo que la estimación lineal del capítulo 14, como debe ser con un RC tan lento (la carga es casi una recta). La segunda cuenta muestra qué parte pone la fundamental sola: 11,5 mV de pico a pico; los armónicos 2, 3… completan la forma triangular hasta los 15. La simulación de ngspice dio 15,5 mV porque el pulso tenía flancos de 10 ns y algo más de duración.

Para un filtro tan lento, la estimación en línea recta basta. La serie se gana el sueldo cuando el filtro no es mucho más lento que el periodo, o cuando lo que importa es un armónico concreto. Ejemplo: la cuadrada de 0 a 5 V y 1 kHz por el RC de referencia (fc = 1592 Hz). Cada armónico impar baja según 1/√(1 + (n·1000/1592)²):

```python
FC = 1 / (2 * math.pi * 1e3 * 100e-9)


def armonico_rc(n, d=0.5, f0=1000):
    return amplitud_pwm(n, d) / math.sqrt(1 + (n * f0 / FC) ** 2)


print([round(armonico_rc(n), 3) for n in (1, 3, 5, 7)])  # => [2.695, 0.497, 0.193, 0.101]
print([round(armonico_rc(n) / armonico_rc(1), 3) for n in (3, 5, 7)])  # => [0.184, 0.072, 0.037]
```

A la entrada, el tercer armónico es un tercio de la fundamental (0,333); a la salida, un 18 %; el quinto ha pasado del 20 % al 7 %. El RC no ha cambiado la «receta» de la cuadrada por igual: ha recortado más los armónicos altos, y por eso la salida se parece cada vez más a una senoide redondeada (o a una triangular, si el corte es mucho más bajo, como en el capítulo 19 de *Circuitos*).

ngspice lo confirma con la técnica del capítulo 13 de *Electrónica analógica*: se guardan unos periodos ya en régimen permanente, se reparten los puntos a intervalos iguales con `linearize` y se calcula cada armónico como el doble de la media del producto por un seno y un coseno.

```spice
Cuadrada de 0 a 5 V y 1 kHz por el RC de referencia: armonicos de la salida
Vq in 0 PULSE(0 5 0 1n 1n 0.5m 1m)
R1 in out 1k
C1 out 0 100n
.control
tran 0.5u 10m 6m 0.5u
linearize v(out)
let w = 2*pi*1k*time
define arm(k) 2*sqrt(mean(v(out)*sin(k*w))^2 + mean(v(out)*cos(k*w))^2)
let a1 = arm(1)
let a3 = arm(3)
let a5 = arm(5)
let a2 = arm(2)
print a1  $ => 2,695 V
print a3  $ => 0,497 V
print a5  $ => 0,193 V
print a2  $ => 0 V ±0,005
.endc
.end
```

## La distorsión armónica total

Un amplificador ideal devuelve la senoide que recibe, más grande. Uno real la deforma un poco, y la senoide deformada, que sigue siendo periódica, tiene armónicos que antes no estaban. La medida estándar es la **distorsión armónica total** (THD), que ya usaste en los capítulos 1 y 13 de *Electrónica analógica*: el valor eficaz de todos los armónicos (n ≥ 2) dividido entre el de la fundamental.

THD = √(A₂² + A₃² + A₄² + …) / A₁

Con Parseval, el numerador es el valor eficaz de todo lo que no es fundamental ni continua, así que se puede calcular sin sumar armónicos uno a uno: THD = √(P − a₀² − A₁²/2)/(A₁/√2). Para la cuadrada, P = 1 y A₁ = 4/π: THD = √(π²/8 − 1) = 48,3 %. Para la triangular, √(π⁴/96 − 1) = 12,1 %. Una senoide recortada simétricamente al 80 % de su pico, como un amplificador que llega a la alimentación:

```python
def thd(x, n_muestras=4096):
    a0, a, b = coeficientes(x, 1, n_muestras)
    a1 = math.hypot(a[0], b[0])
    th = [2 * math.pi * (k + 0.5) / n_muestras for k in range(n_muestras)]
    p = sum(x(t) ** 2 for t in th) / n_muestras
    return math.sqrt(p - a0**2 - a1**2 / 2) / (a1 / math.sqrt(2))


def recortada(th, limite=0.8):
    return max(-limite, min(limite, math.sin(th)))


print(round(thd(cuadrada) * 100, 1), round(math.sqrt(math.pi**2 / 8 - 1) * 100, 1))  # => 48.3 48.3
print(round(thd(triangular) * 100, 2), round(thd(recortada) * 100, 2))  # => 12.12 8.98
print(round(20 * math.log10(thd(recortada)), 1))  # => -20.9
```

Un recorte que se come el 20 % de arriba y de abajo deja una THD del 9,0 %, −20,9 dB (la triangular sale con 12,12 % y no 12,11 % por las 4096 muestras: su quinto decimal ya nota el muestreo). Los fabricantes de audio dan la THD en tanto por ciento o en dB; un 0,01 % son −80 dB.

Dos matices al leer una hoja de datos:

- **THD frente a THD+N.** Un analizador real no separa los armónicos del ruido: filtra la fundamental y mide el valor eficaz de todo lo que queda, armónicos más ruido (capítulo 23 de *Analógica*). Eso es la **THD+N**, que siempre es mayor o igual que la THD y, a niveles bajos, la domina el ruido: con una señal pequeña, la «distorsión» que se lee es casi todo ruido.
- **Hasta qué armónico.** La suma es infinita en teoría, pero se mide en un ancho de banda (en audio, habitualmente hasta 20 kHz o hasta el quinto o décimo armónico). Dos THD solo se comparan si se midieron con la misma banda.

## En la mesa

Vas a medir el espectro de una onda cuadrada y a compararlo con la serie: amplitudes relativas de los armónicos, ausencia de pares y el efecto del RC de referencia.

Material: el generador de funciones, el RC de referencia (1 kΩ al 1 % y 100 nF al 5 %) y, para ver el espectro, la función FFT del osciloscopio o la tarjeta de sonido con el programa del capítulo 20 de *Circuitos* (a 48 kHz ve hasta 24 kHz, el armónico 23 de una cuadrada de 1 kHz). Con la tarjeta, nunca más de 1 V de pico en la entrada de línea.

1. Cuadrada de 1 kHz, ±0,5 V (1 V de pico a pico), ciclo de trabajo del 50 %. Lee en el espectro el nivel de cada armónico en dB respecto a la fundamental (la mayoría de FFT dan dBV; la diferencia entre dos rayas no depende de la referencia).
2. Pásala por el RC de referencia y repite la medida a la salida.
3. Cambia el ciclo de trabajo al 25 % (si tu generador lo permite) y busca qué armónicos desaparecen.

Los valores esperados, todos relativos a la fundamental:

```python
def db(r):
    return round(20 * math.log10(r), 2)


print([db(1 / n) for n in (3, 5, 7, 9)])  # => [-9.54, -13.98, -16.9, -19.08]
print([db(armonico_rc(n) / armonico_rc(1)) for n in (3, 5, 7, 9)])  # => [-14.68, -22.9, -28.54, -32.82]
print([db(amplitud_pwm(n, 0.25) / amplitud_pwm(1, 0.25)) for n in (2, 3, 5, 6)])  # => [-3.01, -9.54, -13.98, -12.55]
```

| Medida | Esperado (dB respecto a la fundamental) | Margen razonable |
|---|---|---|
| 3.º, 5.º, 7.º, 9.º armónico, cuadrada al 50 % | −9,5; −14,0; −16,9; −19,1 | ±0,5 dB |
| Armónicos pares, cuadrada al 50 % | ausentes (por debajo de −40 dB) | depende del generador |
| 3.º, 5.º, 7.º, 9.º a la salida del RC | −14,7; −22,9; −28,5; −32,8 | ±0,5 dB (tolerancias de R y C) |
| 2.º, 3.º, 5.º, 6.º con D = 25 % | −3,0; −9,5; −14,0; −12,6; el 4.º y el 8.º, ausentes | ±0,5 dB |

Los márgenes salen de las tolerancias: con R y C en sus extremos, la frecuencia de corte se mueve un ±6 %, y el tercer armónico a la salida cambia unos ±0,3 dB. Los generadores baratos tienen flancos de decenas de nanosegundos, que no afectan a estos armónicos, pero sí sus pequeñas asimetrías: los pares rara vez bajan de −40 o −50 dB.

## Avería

Mides la cuadrada de 1 kHz «al 50 %» de un generador antiguo y el espectro muestra una raya en 2 kHz que no debería estar: −16,1 dB respecto a la fundamental. El tercer armónico sale en −10,4 dB en lugar de −9,5, y hay también una raya en 4 kHz, a −16,6 dB. La forma en el osciloscopio parece una cuadrada normal y la tensión media que da el multímetro es −0,05 V con la cuadrada de ±0,5 V.

<details class="ej" markdown="1">
<summary>¿Qué le pasa a la onda?</summary>

Los armónicos pares solo aparecen si se rompe la simetría de media onda, y la media de −0,05 V, que debería ser 0, apunta a la causa: la onda pasa **menos tiempo arriba que abajo**. Con una cuadrada de ±0,5 V y ciclo de trabajo D, la media es 0,5·D − 0,5·(1 − D) = D − 0,5, así que −0,05 V son D = 0,45.

El espectro dice lo mismo sin necesidad del multímetro. Con la fórmula del PWM, el cociente entre el segundo armónico y la fundamental es |sin(2πD)|/(2·|sin(πD)|) = |cos(πD)|, y de ahí sale D:

```python
r2 = 10 ** (-16.1 / 20)
d_medido = math.acos(r2) / math.pi
print(round(r2, 4), round(d_medido, 3))  # => 0.1567 0.45
print([db(amplitud_pwm(n, 0.45) / amplitud_pwm(1, 0.45)) for n in (2, 3, 4)])  # => [-16.11, -10.44, -16.55]
```

Un 45 % explica las tres rayas: −16,1 dB en el segundo, −10,4 dB en el tercero y −16,6 dB en el cuarto. En el osciloscopio, un 45 % frente a un 50 % es medio milisegundo frente a 450 µs en el semiperiodo alto: fácil de pasar por alto si no se mide con los cursores.

Por qué importa: un ciclo de trabajo descentrado mete una continua (la media) en lo que debería ser alterna pura, y un armónico par que no debería estar. Ese mismo patrón, un segundo armónico que crece, es el que delata una asimetría en un amplificador (un transistor que satura antes por un lado) o una rectificación indeseada. Otra causa posible de pares, si la media fuera cero, son **flancos de subida y bajada distintos**: también rompen la simetría de media onda, pero con efecto solo en armónicos altos.
</details>

## Resumen

- Una señal **periódica** de periodo T es una suma de una constante y senoides en los múltiplos enteros de f₀ = 1/T: la **serie de Fourier**. Solo hay armónicos en n·f₀.
- Las senoides de frecuencias distintas son **ortogonales**: la media de su producto en un periodo es cero. Por eso cada coeficiente es una media: a₀ = media de x, aₙ = 2·media de x·cos, bₙ = 2·media de x·sin.
- La forma exponencial, cₙ = media de x·e^(−jnω₀t), da un complejo por frecuencia con frecuencias negativas; para señales reales |cₙ| = Aₙ/2. Los instrumentos muestran espectros de una cara.
- La cuadrada de ±1: armónicos impares de amplitud 4/(nπ); la fundamental, 1,273. El PWM de 5 V: media 5D y Aₙ = (10/(nπ))·|sin(nπD)|, con huecos en los n múltiplos de 1/D.
- **Simetrías**: par → cosenos; impar → senos; media onda → solo impares. Un armónico par delata una asimetría. **Suavidad**: saltos → 1/n; esquinas → 1/n²; cada derivada continua de más, otro 1/n.
- **Gibbs**: la suma parcial se pasa un 9 % del salto junto a cada discontinuidad, por muchos armónicos que se sumen. Aparece al cortar un espectro en seco.
- **Parseval**: la potencia media es a₀² + ΣAₙ²/2. La cuadrada tiene el 81 % en la fundamental.
- Por un sistema LTI, cada armónico sale multiplicado por H(jnω₀): el rizado de un PWM filtrado o la forma de una cuadrada por un RC se calculan armónico a armónico.
- **THD** = valor eficaz de los armónicos / valor eficaz de la fundamental: 48,3 % la cuadrada, 12,1 % la triangular. La THD+N incluye el ruido.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Sin calcular nada, ¿qué armónicos tiene un diente de sierra que sube de −1 a +1 en cada periodo y cae de golpe? ¿Cómo caen? Compruébalo después.</summary>

Tiene un salto en cada periodo, así que su envolvente cae como **1/n**. No tiene simetría de media onda (el segundo semiperiodo no es el primero invertido: la rampa sigue subiendo), así que tendrá **todos los armónicos**, pares e impares. Sí es impar si se centra la rampa en t = 0 (x(−t) = −x(t)), y por eso solo tendrá senos.

```python
def sierra(th):
    return (th % (2 * math.pi)) / math.pi - 1


a0, a, b = coeficientes(sierra, 5)
print([round(math.hypot(p, q), 4) for p, q in zip(a, b)])  # => [0.6366, 0.3183, 0.2122, 0.1592, 0.1273]
print([round(2 / (math.pi * n), 4) for n in range(1, 6)])  # => [0.6366, 0.3183, 0.2122, 0.1592, 0.1273]
```

Amplitudes 2/(nπ) para todo n. Comparado con la cuadrada de la misma amplitud, la fundamental es la mitad (0,637 frente a 1,273): el diente de sierra se parece menos a una senoide. Su THD, por Parseval: la potencia de una rampa de −1 a 1 es 1/3, la fundamental se lleva (2/π)²/2 = 0,203, y THD = √((1/3 − 0,203)/0,203) ≈ 80 %.
</details>

<details class="ej" markdown="1">
<summary>2. Un amplificador de auriculares recorta una senoide simétricamente. ¿A qué fracción del pico tiene que empezar a recortar para llegar a una THD del 1 %? ¿Por qué no aparece el segundo armónico?</summary>

Con la función `thd` del capítulo y una búsqueda por bisección sobre el límite del recorte (la THD baja al subir el límite):

```python
def thd_recorte(limite):
    return thd(lambda th: recortada(th, limite))


lo, hi = 0.5, 1.0
for _ in range(30):
    mid = (lo + hi) / 2
    lo, hi = (mid, hi) if thd_recorte(mid) > 0.01 else (lo, mid)
print(round(mid, 3), round(thd_recorte(mid) * 100, 2))  # => 0.971 1.0
a0, a, b = coeficientes(lambda th: recortada(th, 0.971), 3)
print(round(math.hypot(a[1], b[1]), 9))  # => 0.0
```

Basta con recortar el 3 % superior e inferior del pico para llegar al 1 % de THD, que ya se oye en un tono puro (capítulo 13 de *Electrónica analógica*). Por eso la distorsión de un amplificador sube de golpe cerca de su potencia máxima: hasta el recorte casi no hay distorsión, y unos pocos milivoltios más allá, mucha.

El segundo armónico es cero porque el recorte es **simétrico**: la senoide recortada sigue teniendo simetría de media onda, y entonces solo puede tener armónicos impares. Si la alimentación fuera asimétrica y el amplificador recortara antes por arriba que por abajo, aparecerían los pares, empezando por el segundo.
</details>

<details class="ej" markdown="1">
<summary>3. El motor de referencia (R = 4,33 Ω, L = 2,34 mH) recibe 12 V con PWM a 20 kHz y D = 0,5, con recirculación lenta (capítulo 9 de *Electrónica de potencia*). Calcula el rizado de corriente con la serie de Fourier, suponiendo interruptores ideales, y compáralo con la estimación lineal.</summary>

El motor, a la frecuencia del PWM, es una impedancia R + jωL; su fuerza contraelectromotriz es casi constante (la velocidad no cambia en 50 µs), así que solo afecta a la media y no al rizado. Con interruptores ideales, el motor ve una cuadrada de 0 a 12 V. Cada armónico de tensión produce un armónico de corriente Vₙ/(R + jnωL), y la corriente de rizado es su suma:

```python
R_M, L_M, F_PWM, V = 4.33, 2.34e-3, 20e3, 12.0


def rizado_motor(d, armonicos=400, puntos=400):
    def i_ac(t):
        total = 0.0
        for n in range(1, armonicos + 1):
            w = 2 * math.pi * n * F_PWM
            cn = V / (2j * math.pi * n) * (1 - cmath.exp(-2j * math.pi * n * d))
            total += 2 * (cn / (R_M + 1j * w * L_M) * cmath.exp(1j * w * t)).real
        return total
    muestras = [i_ac(k / F_PWM / puntos) for k in range(puntos)]
    return max(muestras) - min(muestras)


print(round(rizado_motor(0.5) * 1000, 1))  # => 64.0
print(round(V * 0.5 * 0.5 / (L_M * F_PWM) * 1000, 1))  # => 64.1
z1 = abs(R_M + 2j * math.pi * F_PWM * L_M)
print(round(z1), round(amplitud_pwm(1, 0.5, V) / z1 * 2000, 1))  # => 294 52.0
```

64,0 mA de pico a pico con la serie y 64,1 mA con la estimación lineal (V·D·(1 − D)/(L·f), que ignora R): casi lo mismo, porque a 20 kHz la reactancia del motor (294 Ω) es setenta veces su resistencia y la corriente sube y baja en rampas casi rectas. La fundamental sola daría 52 mA; los armónicos impares completan la forma triangular. El capítulo 9 de *Potencia* simuló 67,5 mA con el puente real: el diodo de cuerpo durante la recirculación hace que el motor vea algo menos de 0 V, y la rampa de bajada es más empinada.

La ventaja de la serie aparece cuando la pregunta es por frecuencias: si un sensor cercano es sensible a 40 kHz, la serie te dice que con D = 0,5 no hay corriente a 40 kHz (armónico par), y que con D = 0,3 sí la hay.
</details>
