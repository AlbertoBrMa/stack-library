# Oscilaciones forzadas y resonancia

En el capítulo 6 el sistema se dejaba en paz: un escalón, un golpe, y a ver qué hacía. Casi nada en ingeniería funciona así. A un circuito le llega una señal que cambia todo el tiempo; una placa montada en un coche vibra mientras el motor gira; un transformador zumba a 100 Hz porque la red le empuja a 50; un puente se mueve con el paso de la gente. Son ecuaciones de segundo orden **forzadas**, con un término que depende del tiempo en el lado derecho, y casi siempre ese término es periódico.

Lo que vas a entender en este capítulo es qué hace un sistema de segundo orden cuando se le empuja con una senoide: por qué la respuesta tiene dos partes y solo una sobrevive, cómo se calcula esa parte (primero con el método de los coeficientes indeterminados y después, en una línea, con complejos), por qué la amplitud se dispara cerca de ω0 y cuánto, cuánto tarda en crecer, qué son las pulsaciones y qué mide de verdad el factor Q. El capítulo 23 de *Circuitos* ya midió la resonancia de un RLC en régimen permanente con impedancias y ngspice; aquí está la ecuación diferencial que hay debajo, con su transitorio, y un caso mecánico: el electrolítico del capítulo 6 en una placa que vibra.

## Transitorio y régimen permanente

La ecuación es la del capítulo 6 con un lado derecho que depende de t:

```text
y″ + 2ζω0·y′ + ω0²·y = f(t)
```

Supón que has encontrado una solución cualquiera, y_p, sin preocuparte de las condiciones iniciales; se llama **solución particular**. Si y es otra solución, la diferencia y − y_p cumple la ecuación con lado derecho cero, porque los f(t) se restan: es una solución de la **homogénea** del capítulo 6. Así que todas las soluciones son

```text
y = y_p + y_h        con y_h = A·e^(r₁t) + B·e^(r₂t) (o (A·t + B)·e^(rt))
```

y las dos constantes de y_h se ajustan a las dos condiciones iniciales. Es la linealidad otra vez, y tiene una consecuencia física enorme: con ζ > 0, y_h se apaga (sus raíces tienen parte real −ζω0 o menos), y lo que queda al cabo de un rato es y_p, **lo mismo empiece como empiece**. Por eso a y_h se le llama **transitorio** y a lo que queda, **régimen permanente**. Para un RLC de 20 Ω alimentado con una senoide de 1 V a la mitad de su ω0, dos arranques muy distintos:

```python
import cmath
import math

L, C = 10e-3, 1e-6
W0 = 1 / math.sqrt(L * C)


def rk4(f, t0, y0, h, pasos):
    """Puntos (t, y) de RK4 con paso fijo h para un sistema y′ = f(t, y) con y una tupla."""
    t, y, puntos = t0, tuple(y0), [(t0, tuple(y0))]
    for k in range(pasos):
        k1 = f(t, y)
        k2 = f(t + h / 2, tuple(a + h / 2 * b for a, b in zip(y, k1)))
        k3 = f(t + h / 2, tuple(a + h / 2 * b for a, b in zip(y, k2)))
        k4 = f(t + h, tuple(a + h * b for a, b in zip(y, k3)))
        y = tuple(a + h / 6 * (p + 2 * q + 2 * s + w) for a, p, q, s, w in zip(y, k1, k2, k3, k4))
        t = t0 + (k + 1) * h
        puntos.append((t, y))
    return puntos


def rlc(r, entrada):
    def f(t, estado):
        i, v = estado
        return ((entrada(t) - r * i - v) / L, i / C)
    return f


seno = lambda t: math.sin(0.5 * W0 * t)
reposo = rk4(rlc(20, seno), 0.0, (0.0, 0.0), 1e-6, 10000)
cargado = rk4(rlc(20, seno), 0.0, (5e-3, -2.0), 1e-6, 10000)
for desde in (0, 2000, 5000, 8000):
    tramo = range(desde, desde + 2000)
    print(desde // 1000, "ms", f"{max(abs(reposo[k][1][1] - cargado[k][1][1]) for k in tramo):.1e}")
```

```text
0 ms 2.0e+00
2 ms 2.3e-01
5 ms 1.3e-02
8 ms 5.6e-04
```

La diferencia entre las dos tensiones, el máximo en cada tramo de 2 ms, cae más o menos un factor e por milisegundo: es la envolvente e^(−σt) con σ = ζω0 = 1000 s⁻¹. A los 10 ms, cualquier memoria del arranque se ha perdido por debajo de un milivoltio.

## Coeficientes indeterminados

Encontrar y_p parece adivinar, pero hay un método sistemático para los lados derechos que aparecen en ingeniería: polinomios, exponenciales, senos y cosenos, y sus productos. La idea es la de la exponencial del capítulo 6: esas familias de funciones se transforman en sí mismas al derivar. La derivada de un polinomio de grado n es un polinomio de grado n − 1; la de A·cos ωt + B·sin ωt es otra combinación de cos ωt y sin ωt. Así que se prueba con una y_p **de la misma familia que f(t)**, con coeficientes desconocidos, se sustituye y se igualan coeficientes. El resultado es un sistema lineal.

| Lado derecho f(t) | Se prueba con |
|---|---|
| constante | una constante |
| polinomio de grado n | polinomio de grado n |
| e^(at) | A·e^(at) |
| cos ωt o sin ωt | A·cos ωt + B·sin ωt |
| e^(at)·cos ωt | e^(at)·(A·cos ωt + B·sin ωt) |

Un ejemplo con el RLC crítico (200 Ω): una rampa de 1 V/ms a la entrada, L·C·v″ + R·C·v′ + v = k·t con k = 1000 V/s. Probando v_p = a·t + b, v_p′ = a y v_p″ = 0: R·C·a + a·t + b = k·t. Igualando los términos en t, a = k; igualando los constantes, b = −k·R·C. La salida acaba siendo **la misma rampa retrasada R·C** = 0,2 ms, que es 2ζ/ω0: el retraso que el capítulo 9 de *Señales y control* llama error de seguimiento.

```python
rampa = lambda t: 1000.0 * t
t, (i, v) = rk4(rlc(200, rampa), 0.0, (0.0, 0.0), 1e-6, 5000)[-1]
print(round(t * 1e3, 3), round(v - 1000.0 * (t - 200 * C), 6))  # => 5.0 0.0
```

A los 5 ms, la tensión simulada y la rampa retrasada coinciden en seis cifras: el transitorio ya se ha ido.

Con una senoide, f(t) = F·cos ωt, se prueba y_p = A·cos ωt + B·sin ωt. Sustituyendo y agrupando los cosenos por un lado y los senos por otro sale un sistema de dos ecuaciones:

```text
(ω0² − ω²)·A + 2ζω0ω·B = F
−2ζω0ω·A + (ω0² − ω²)·B = 0
```

Su determinante, (ω0² − ω²)² + (2ζω0ω)², solo se anula si ζ = 0 y ω = ω0 a la vez. Fuera de ese caso tiene solución única, y por Cramer:

```python
def coeficientes_coseno(zeta, w0, w, fuerza):
    """A y B de y_p = A·cos ωt + B·sin ωt para y″ + 2ζω0·y′ + ω0²·y = fuerza·cos ωt."""
    d, e = w0 * w0 - w * w, 2 * zeta * w0 * w
    det = d * d + e * e
    return fuerza * d / det, fuerza * e / det


a, b = coeficientes_coseno(0.1, W0, 0.5 * W0, W0 * W0)
print(round(a, 4), round(b, 4), round(math.hypot(a, b), 4))  # => 1.31 0.1747 1.3216
```

Con el RLC de 20 Ω (ζ = 0,1) y una entrada de amplitud 1 a la mitad de su ω0, el condensador oscila con amplitud √(A² + B²) = 1,3216: más que la entrada, porque ya se nota la resonancia.

¿Y si el determinante se anula? Con ζ = 0 y ω = ω0, el lado derecho cos ω0·t es una solución de la homogénea, y probar con A·cos + B·sin da 0 = F: imposible. La regla es la misma que daba t·e^(rt) con la raíz doble del capítulo 6 (y por la misma razón: el operador tiene un factor que anula la familia de prueba): **se multiplica la prueba por t**. Para y″ + ω0²·y = ω0²·cos ω0·t sale y_p = (ω0·t/2)·sin ω0·t, una oscilación cuya amplitud **crece linealmente con el tiempo**, sin límite:

```python
def lc_en_resonancia(t, estado):
    y, dy = estado
    return (dy, -W0 * W0 * y + W0 * W0 * math.cos(W0 * t))


t, (y, dy) = rk4(lc_en_resonancia, 0.0, (0.0, 0.0), 1e-6, 3000)[-1]
print(round(y, 6), round(W0 * t / 2 * math.sin(W0 * t), 6))  # => -14.820474 -14.820474
```

Es la resonancia sin pérdidas: cada ciclo, la fuente empuja justo cuando el sistema va en su dirección, y la energía no tiene por dónde salir. En la realidad siempre hay algo que disipa, o algo que se rompe antes.

## Con complejos, en una línea

El sistema de dos ecuaciones tiene una forma más corta. Por la fórmula de Euler (capítulo 19 de *Cálculo*), F·cos ωt es la parte real de F·e^(jωt), y como la ecuación es lineal con coeficientes reales, basta resolverla con el lado derecho complejo y quedarse con la parte real. Y con una exponencial, la prueba es inmediata: si y_p = Y·e^(jωt), cada derivada multiplica por jω (capítulo 6), y la ecuación queda p(jω)·Y·e^(jωt) = F·e^(jωt), con p el polinomio característico. Así que Y = F/p(jω). Es el fasor del capítulo 22 de *Circuitos*: allí se dedujo de las impedancias; aquí sale directamente de la ecuación diferencial.

Normalizando con la entrada ω0²·cos ωt, para que en continua la salida valga 1, el cociente se llama **respuesta en frecuencia**:

```text
H(jω) = ω0² / (ω0² − ω² + j·2ζω0ω) = 1 / (1 − r² + j·2ζr)        r = ω/ω0
```

El régimen permanente es y_p = |H|·cos(ωt + φ), con φ = arg H: una senoide de la **misma frecuencia** que la entrada, multiplicada por |H| y desfasada φ. El módulo y la fase de A − j·B son los de H, que es lo que hacía la función de antes con más trabajo:

```python
def H(zeta, r):
    return 1 / complex(1 - r * r, 2 * zeta * r)


h = H(0.1, 0.5)
print(round(abs(h), 4), round(math.degrees(cmath.phase(h)), 2), round(math.degrees(math.atan2(-b, a)), 2))  # => 1.3216 -7.59 -7.59
```

La figura dibuja |H| y φ para varios amortiguamientos. Hay tres zonas, y cada una tiene una explicación física en el muelle:

- **r ≪ 1** (empujar despacio): |H| ≈ 1 y φ ≈ 0. La masa sigue a la fuerza como si no tuviera inercia; manda el **muelle**, y la deformación es la estática, F/k.
- **r = 1**: |H| = 1/(2ζ) y φ = −90° **para cualquier ζ**. Ahí los términos del muelle y de la masa se cancelan (ω0² − ω² = 0) y solo el **amortiguamiento** limita la amplitud. El desfase de −90° es una forma práctica de encontrar ω0 en un sistema real: no depende de cuánto amortigua.
- **r ≫ 1** (empujar deprisa): |H| ≈ 1/r² y φ → −180°. La masa no tiene tiempo de seguir y se mueve poco y a contrapié; manda la **inercia**.

![Dos gráficas apiladas con el cociente omega entre omega cero en horizontal, de 0 a 2,5. Arriba, la amplitud del módulo de H, de 0 a 10, para cuatro amortiguamientos: con zeta 0,05, en azul, un pico estrecho que llega a 10 en omega igual a omega cero; con zeta 0,1, en negro, un pico de 5; con zeta 0,3, en amarillo, un pico suave de 1,75 algo antes de omega cero, hacia 0,9; con zeta 0,707, en gris, ningún pico: la curva baja desde 1. Todas valen 1 en omega cero igual a cero y bajan como 1 entre r al cuadrado a la derecha. Abajo, la fase, de 0 a menos 180 grados: todas las curvas empiezan en 0, pasan por menos 90 grados en omega igual a omega cero y tienden a menos 180; cuanto menor es zeta, más brusco es el salto alrededor de omega cero.](figures/07-ode-resonance-curves.svg "Amplitud y fase del régimen permanente frente a ω/ω0: el pico crece y se estrecha al bajar ζ; la fase pasa siempre por −90° en ω0")

### Dónde está exactamente el pico

El máximo de |H| es el mínimo de su denominador al cuadrado, (1 − r²)² + 4ζ²r². Con u = r², es una parábola en u, (1 − u)² + 4ζ²u, cuya derivada, −2(1 − u) + 4ζ², se anula en u = 1 − 2ζ². Así que:

- El pico está en **r = √(1 − 2ζ²)**, un poco por debajo de ω0, y vale **1/(2ζ·√(1 − ζ²))**.
- Solo existe si 1 − 2ζ² > 0, es decir, si **ζ < 1/√2 ≈ 0,707**. Con más amortiguamiento, |H| baja desde r = 0 sin máximo: es la respuesta plana del filtro de Butterworth (capítulo 22 de *Electrónica analógica*).

```python
for zeta in (0.05, 0.1, 0.3, 0.5):
    r_pico = math.sqrt(1 - 2 * zeta * zeta)
    print(zeta, round(r_pico, 4), round(abs(H(zeta, r_pico)), 3), round(1 / (2 * zeta), 3))
```

```text
0.05 0.9975 10.013 10.0
0.1 0.9899 5.025 5.0
0.3 0.9055 1.747 1.667
0.5 0.7071 1.155 1.0
```

Con poco amortiguamiento, el pico está prácticamente en ω0 y vale 1/(2ζ); con ζ = 0,3 ya se nota la diferencia, y con 0,5 el pico es apenas un 15 % sobre la continua.

Un detalle que confunde al pasar de un libro a otro: **la frecuencia de resonancia depende de qué variable mires**. La tensión del condensador del RLC (la posición, en el muelle) tiene su pico en ω0·√(1 − 2ζ²). La corriente es C·v′, y su fasor es jω·C·V, con una ω más: su amplitud es proporcional a r·|H|, que tiene el máximo **exactamente en ω0** con cualquier ζ (ejercicio 1). Es el pico que midió el capítulo 23 de *Circuitos*, donde la impedancia se hacía real. Y la tensión de la bobina (la aceleración, con otra jω) tiene el pico por encima de ω0. Con Q alto, las tres frecuencias casi coinciden y nadie distingue; con Q bajo, la palabra «resonancia» necesita apellido.

## El factor Q, visto de cuatro maneras

El capítulo 23 de *Circuitos* definió el factor de calidad Q y su relación con el ancho de banda. En segundo orden, la definición más limpia es **Q = 1/(2ζ)**, y lo interesante es que el mismo número aparece en cuatro medidas distintas, unas exactas y otras aproximadas:

1. **Altura del pico**: |H(ω0)| = Q exactamente (la sección anterior). El máximo de verdad es algo mayor, 1/(2ζ·√(1 − ζ²)).
2. **Ancho de banda**: la curva de la corriente (r·|H|) cae a 1/√2 de su máximo en dos frecuencias separadas exactamente Δω = 2ζω0, así que **Q = ω0/Δω** sin aproximación para esa variable.
3. **Energía**: en resonancia, Q = 2π · (energía almacenada)/(energía disipada en un ciclo). En el RLC, con corriente de amplitud I, la energía almacenada es ½·L·I² (constante en resonancia: lo que pierde la bobina lo gana el condensador) y la disipada en un ciclo, ½·R·I²·(2π/ω0): el cociente es ω0·L/R = 1/(2ζ).
4. **Ciclos de la respuesta libre**: la envolvente e^(−σt), con σ = ω0/(2Q), cae un factor e^(−π) ≈ 4,3 % en t = 2πQ/ω0, que son **Q periodos**. Un diapasón que suena mil ciclos tiene un Q de orden mil.

Las dos primeras, medidas con números:

```python
def ancho_de_banda(zeta, n=200000):
    """Δr entre los puntos de −3 dB de la corriente (r·|H|), buscados en una rejilla fina."""
    rs = [3 * k / n for k in range(1, n)]
    pico = max(r * abs(H(zeta, r)) for r in rs)
    dentro = [r for r in rs if r * abs(H(zeta, r)) >= pico / math.sqrt(2)]
    return dentro[-1] - dentro[0]


for zeta in (0.1, 0.5):
    print(zeta, 1 / (2 * zeta), round(1 / ancho_de_banda(zeta), 2), round(abs(H(zeta, 1.0)), 4))
```

```text
0.1 5.0 5.0 5.0
0.5 1.0 1.0 1.0
```

Las cuatro coinciden con ζ = 0,1 y también con ζ = 0,5, porque son exactas para la variable adecuada. Lo que no se puede hacer es mezclar: medir el ancho de banda sobre la tensión del condensador con ζ = 0,5 da otra cosa, porque ahí la curva casi no tiene pico.

## Cuánto tarda en crecer, y las pulsaciones

El régimen permanente llega al cabo de un rato. ¿Cuánto? En resonancia, desde el reposo, el transitorio empieza valiendo justo lo contrario del permanente (para que la suma parta de cero) y se apaga como e^(−σt). La suma es una oscilación de ω0 con una envolvente que crece como **Q·(1 − e^(−σt))**: con constante de tiempo 1/σ = 2Q/ω0, que son Q/π periodos. Un sistema con Q alto amplifica mucho, pero tarda mucho en hacerlo; con Q = 25 hacen falta unos ocho ciclos para llegar al 63 % y unos treinta y siete para el 99 %. Con ζ = 0 la envolvente no se para nunca: es la rampa (ω0·t/2) de la sección de coeficientes indeterminados.

Fuera de resonancia el transitorio oscila a su propia frecuencia, ωd ≈ ω0, y el permanente a la de la fuerza, ω. Dos senoides de frecuencias próximas se refuerzan y se cancelan alternativamente, con la frecuencia de la diferencia: son las **pulsaciones** (*beats*). Sin amortiguamiento y desde el reposo, la solución es exactamente

```text
y = (ω0²/(ω0² − ω²))·(cos ωt − cos ω0·t) = (2ω0²/(ω0² − ω²))·sin((ω0 − ω)t/2)·sin((ω0 + ω)t/2)
```

una oscilación rápida, a la media de las dos frecuencias, dentro de una envolvente lenta, a la mitad de su diferencia. Es lo que oyes al afinar una guitarra contra un diapasón: el «uaua» se hace más lento al acercarte y desaparece cuando coinciden. Con amortiguamiento, las pulsaciones se apagan junto con el transitorio. La figura lo muestra con el electrolítico del capítulo 6 (151 Hz, ζ = 0,02, Q = 25), empujado por una fuerza senoidal desde el reposo.

![Dos gráficas apiladas del desplazamiento del electrolítico dividido entre su desplazamiento estático, frente al tiempo de 0 a 300 milisegundos. Arriba, con la fuerza a la frecuencia de resonancia: una oscilación azul de 151 hercios cuya amplitud crece desde cero siguiendo una envolvente gris discontinua Q por 1 menos e elevado a menos sigma t, que llega a unos 15 a los 50 milisegundos y se acerca a 25, marcado con dos líneas amarillas discontinuas en más y menos 25. Abajo, con la fuerza al 90 por ciento de la frecuencia de resonancia: la amplitud crece y decrece en pulsaciones, con un primer máximo de casi 8 hacia los 30 milisegundos y un mínimo de 4 hacia los 60, cada vez menos marcadas, y acaba en la amplitud del régimen permanente, 5,2, marcada con líneas amarillas.](figures/07-ode-buildup-beats.svg "El electrolítico forzado desde el reposo: en resonancia, la amplitud crece hasta Q en unos Q/π ciclos; fuera, pulsaciones que se apagan")

## Un caso mecánico: el electrolítico en una placa que vibra

El capítulo 4 de *Fiabilidad y reparación* explica que la vibración mata por fatiga a los componentes altos sujetos solo por sus patillas, y que lo peor es que el entorno excite su frecuencia de resonancia. Con lo que tienes ya puedes poner números.

Al condensador no le empuja una fuerza: es la placa, la **base**, la que se mueve con un desplazamiento y_b(t), y las patillas tiran de la masa. Si x es la posición de la cabeza del condensador, el muelle y el amortiguador se deforman en z = x − y_b, y Newton da m·x″ = −k·z − b·z′. Escrito para z, que es lo que dobla las patillas, aparece la ecuación de siempre con un lado derecho que es la aceleración de la base:

```text
m·z″ + b·z′ + k·z = −m·y_b″
```

Una placa que vibra con aceleración de amplitud a a la frecuencia ω produce, en régimen permanente, una flexión de amplitud z = (a/ω0²)·|H(ω/ω0)|: la deflexión estática que produciría esa aceleración constante, a/ω0² = m·a/k, multiplicada por la curva de resonancia. Con una vibración de 1 g (9,81 m/s²) y el electrolítico del capítulo 6:

```python
M, K, B = 0.010, 9000.0, 0.38
w0_cap = math.sqrt(K / M)
zeta_cap = B / (2 * math.sqrt(K * M))
G = 9.81
for f in (50, 100, 151, 200, 500):
    z = G / w0_cap ** 2 * abs(H(zeta_cap, 2 * math.pi * f / w0_cap))
    print(f, round(z * 1e6, 1), round(K * z / (M * G), 1))
```

```text
50 12.2 1.1
100 19.4 1.8
151 272.1 25.0
200 14.4 1.3
500 1.1 0.1
```

La segunda columna es la flexión en micrómetros; la tercera, la fuerza en las patillas, k·z, dividida entre la que harían con la placa quieta y la aceleración de 1 g aplicada de forma constante (m·g, el peso del condensador si la placa estuviera horizontal), que resulta ser |H|. A 50 Hz la flexión es poco más que la estática (11 µm); a 151 Hz, **25 veces más**: 0,27 mm y una fuerza de 2,4 N, 25 veces el peso del condensador, que cambia de sentido 151 veces por segundo, más de medio millón de ciclos por hora. Por encima de la resonancia la flexión cae: a 500 Hz la placa se mueve debajo de una masa que casi no la sigue.

Las defensas del capítulo 4 de *Fiabilidad y reparación* se leen en la fórmula. Un punto de adhesivo o silicona en la base aumenta la rigidez, y con ella ω0, y añade amortiguamiento. Supón (los dos números son supuestos, no medidas) que cuadruplica k, lo que dobla la frecuencia propia a 302 Hz, y sube ζ a 0,1. Si el aparato vibra por debajo de unos 200 Hz, el condensador pegado ya no tiene la resonancia dentro de esa banda y su flexión baja casi dos órdenes de magnitud en el peor caso; incluso a la frecuencia de su nueva resonancia, la flexión es veinte veces menor que antes, porque a/ω0² ha bajado a la cuarta parte y Q de 25 a 5.

![Gráfica con la frecuencia de la vibración de 20 a 500 hercios en horizontal y la flexión de las patillas en micrómetros en vertical, en escala logarítmica de 1 a 1000, con una vibración de 1 g. En azul, el condensador suelto, de 151 hercios y zeta 0,02: unos 11 micrómetros a baja frecuencia, un pico estrecho de 272 micrómetros en 151 hercios y una caída hasta 1,1 micrómetros a 500. En amarillo, el condensador pegado, de 302 hercios y zeta 0,1: 2,7 micrómetros a baja frecuencia, un pico suave de 13,6 micrómetros en 302 hercios y 1,5 micrómetros a 500. Por debajo de unos 240 hercios, la curva amarilla está siempre por debajo de la azul.](figures/07-ode-board-vibration.svg "La flexión de las patillas con la placa vibrando a 1 g: pegar el condensador sube su resonancia y la aplana")

```python
w0_pegado, zeta_pegado = 2 * w0_cap, 0.1
peor_suelto = G / w0_cap ** 2 * abs(H(zeta_cap, 1.0))
peor_pegado_200 = max(G / w0_pegado ** 2 * abs(H(zeta_pegado, 2 * math.pi * f / w0_pegado)) for f in range(20, 201))
print(round(w0_pegado / (2 * math.pi)), round(peor_suelto / peor_pegado_200), round(peor_suelto / (G / w0_pegado ** 2 * abs(H(zeta_pegado, 1.0)))))  # => 302 58 20
```

Hasta 200 Hz, el peor caso del condensador pegado es 58 veces menor que la resonancia del suelto. La regla de diseño que sale de aquí es la de cualquier estructura que vibra: **mantener la resonancia lejos de las frecuencias que la excitan**, por encima si se puede (subir la rigidez reduce además la flexión a baja frecuencia), y añadir amortiguamiento cuando no se puede.

## Con el ordenador: un barrido de frecuencia simulado

Un analizador de redes, o un banco de vibración, mide |H| y φ como acabas de calcularlos: excita con una senoide, espera a que el transitorio se apague y compara la salida con la entrada. Hacerlo con la ecuación diferencial enseña por qué un barrido de un sistema con Q alto es lento.

Para medir amplitud y fase de una salida que se sabe que es una senoide de frecuencia ω, se multiplica por sin ωt y por cos ωt y se promedia sobre un número entero de periodos. Si la salida es |H|·sin(ωt + φ), los promedios son (|H|/2)·cos φ y (|H|/2)·sin φ: la **detección síncrona** que hacen los amplificadores *lock-in*. Con el RLC de 20 Ω y una entrada sin ωt de 1 V, 200 pasos de RK4 por periodo, una espera de 5 ms (cinco veces 1/σ) y diez periodos de medida:

```python
def medir(r_ohm, w, pasos_por_periodo=200, espera=5e-3, periodos=10):
    periodo = 2 * math.pi / w
    h = periodo / pasos_por_periodo
    n_espera = math.ceil(espera / periodo) * pasos_por_periodo
    n_medida = periodos * pasos_por_periodo
    evaluaciones = 0
    circuito = rlc(r_ohm, lambda t: math.sin(w * t))

    def f(t, y):
        nonlocal evaluaciones
        evaluaciones += 1
        return circuito(t, y)

    tramo = rk4(f, 0.0, (0.0, 0.0), h, n_espera + n_medida)[n_espera:-1]
    en_fase = 2 / n_medida * sum(v * math.sin(w * t) for t, (i, v) in tramo)
    cuadratura = 2 / n_medida * sum(v * math.cos(w * t) for t, (i, v) in tramo)
    return complex(en_fase, cuadratura), evaluaciones


total = 0
for r in (0.5, 0.9, 1.0, 1.1, 2.0):
    g, n = medir(20, r * W0)
    total += n
    print(r, round(abs(g), 4), round(abs(H(0.1, r)), 4), round(math.degrees(cmath.phase(g)), 1), round(math.degrees(cmath.phase(H(0.1, r))), 1), n)
print(total)
```

```text
0.5 1.3216 1.3216 -7.6 -7.6 11200
0.9 3.8196 3.8208 -43.4 -43.5 14400
1.0 4.9951 5.0 -90.0 -90.0 14400
1.1 3.2853 3.288 -133.7 -133.7 15200
2.0 0.3304 0.3304 -172.4 -172.4 20800
76000
```

La medida simulada y |H| coinciden en tres o cuatro cifras. La diferencia que queda, más grande cerca de la resonancia (0,1 % en r = 1), no es del integrador: es el transitorio, que tras 5 ms sigue valiendo e^(−5) ≈ 0,7 % de su valor inicial. Se reduce esperando más, y aquí está el coste: la espera necesaria es unas cuantas veces 1/σ = 2Q/ω0, **proporcional a Q**. Con el electrolítico (Q = 25) habría que esperar cinco veces más ciclos que con el RLC de 20 Ω, y un cristal de cuarzo, con un Q de decenas de miles, es imposible de medir así en un tiempo razonable. De las 76.000 evaluaciones de la función, casi tres cuartas partes se gastan esperando.

Por eso el análisis `ac` de ngspice del capítulo 23 de *Circuitos* no simula nada en el tiempo: resuelve directamente el sistema lineal con s = jω, que es lo que hace la fórmula de H, con una factorización por frecuencia y sin transitorio. La simulación en el tiempo solo hace falta cuando el sistema no es lineal (un amplificador que satura, un núcleo magnético) y la «respuesta en frecuencia» deja de ser una sola senoide a la salida.

## Resumen

- La solución de una ecuación lineal forzada es una **particular** más la **homogénea**. Con amortiguamiento, la homogénea (el transitorio) se apaga como e^(−ζω0t) y queda el **régimen permanente**, que no depende de las condiciones iniciales.
- **Coeficientes indeterminados**: para polinomios, exponenciales y senoides, se prueba con la misma familia y se resuelve un sistema lineal. Si el lado derecho resuelve la homogénea, se multiplica la prueba por t; con ζ = 0 en resonancia, la amplitud crece linealmente sin límite.
- Con complejos, y_p = Re(F·e^(jωt)/p(jω)): **H(jω) = 1/(1 − r² + j·2ζr)**, r = ω/ω0. Por debajo de ω0 manda el muelle (|H| ≈ 1), en ω0 solo el amortiguamiento (|H| = Q, φ = −90°), por encima la inercia (|H| ≈ 1/r², φ → −180°).
- El pico de la posición está en ω0·√(1 − 2ζ²) y solo existe si ζ < 1/√2; el de la velocidad (la corriente), exactamente en ω0.
- **Q = 1/(2ζ)** es a la vez la altura en ω0, ω0/Δω de la velocidad, 2π por la energía almacenada entre la disipada en un ciclo y el número de periodos que tarda la respuesta libre en caer a e^(−π).
- La amplitud en resonancia crece como Q·(1 − e^(−σt)): unos Q/π ciclos para el 63 %. Fuera de resonancia, transitorio y permanente forman **pulsaciones** a la frecuencia de la diferencia.
- En una placa que vibra, la flexión de un componente es (a/ω0²)·|H|; subir su frecuencia propia y su amortiguamiento (pegarlo) la reduce en órdenes de magnitud.
- Medir H en el tiempo exige esperar el transitorio, un tiempo proporcional a Q; el análisis en frecuencia (`ac`) lo evita resolviendo con s = jω.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Demuestra que la amplitud de la corriente de un RLC serie alimentado con una senoide es máxima exactamente en ω0, con cualquier R, mientras que la de la tensión del condensador lo es por debajo.</summary>

La corriente es i = C·v′, así que su fasor es jω·C·V = jω·C·H(jω)·Vin. Con la entrada normalizada, su amplitud es proporcional a r·|H| = r/√((1 − r²)² + 4ζ²r²) = 1/√((1/r − r)² + 4ζ²). El único término que depende de r es (1/r − r)², que es mínimo, cero, en r = 1, sea cual sea ζ. Así que el máximo está en ω0 y vale 1/(2ζ), con la amplitud de la corriente igual a Vin/R: en ω0, la reactancia de la bobina y la del condensador se cancelan y solo queda R (capítulo 23 de *Circuitos*). Para la tensión del condensador, la sección del pico da r = √(1 − 2ζ²) < 1.

```python
zeta = 0.3
rs = [k / 10000 for k in range(1, 30000)]
print(max(rs, key=lambda r: r * abs(H(zeta, r))), max(rs, key=lambda r: abs(H(zeta, r))), round(math.sqrt(1 - 2 * zeta ** 2), 4))  # => 1.0 0.9055 0.9055
```
</details>

<details class="ej" markdown="1">
<summary>2. Calcula con coeficientes indeterminados la respuesta permanente del RLC de 200 Ω a la entrada vin = e^(−t/τ) con τ = 1 ms. ¿Qué pasa si τ = 0,1 ms?</summary>

Se prueba v_p = A·e^(−t/τ). Con a = −1/τ, v_p′ = a·v_p y v_p″ = a²·v_p, y la ecuación L·C·v″ + R·C·v′ + v = e^(at) da A·(L·C·a² + R·C·a + 1) = 1: A = 1/p(a), con p el polinomio de la ecuación. Con τ = 1 ms, a = −1000 s⁻¹ y p(a) = 10⁻⁸·10⁶ − 2·10⁻⁴·10³ + 1 = 0,01 − 0,2 + 1 = 0,81, así que A = 1,2346. Pero con τ = 0,1 ms, a = −10⁴ s⁻¹ es justo la raíz doble del RLC crítico: p(a) = 1 − 2 + 1 = 0 y la prueba falla. Hay que multiplicar por t, y como la raíz es doble, por t²: con v_p = A·t²·e^(at), al sustituir se anulan los términos en t²·e^(at) (porque p(a) = 0) y en t·e^(at) (porque p′(a) = 0, la raíz es doble), y queda L·C·2A = 1. Así que A = 1/(2·L·C) = ω0²/2 y v_p = (ω0²/2)·t²·e^(−ω0t): una entrada que «resuena» con el modo crítico.

```python
lc, rc = L * C, 200 * C
p = lambda a: lc * a * a + rc * a + 1
print(round(1 / p(-1000.0), 4), abs(p(-1e4)) < 1e-12)  # => 1.2346 True
entrada = lambda t: math.exp(-1e4 * t)
t, (i, v) = rk4(rlc(200, entrada), 0.0, (0.0, 0.0), 1e-7, 3000)[-1]
print(round(v, 5), round(W0 ** 2 / 2 * t ** 2 * math.exp(-W0 * t), 5))  # => 0.22404 0.22404
```

Aquí la particular coincide con la solución desde el reposo, porque t²·e^(at) y su derivada valen 0 en t = 0: no hace falta transitorio.
</details>

<details class="ej" markdown="1">
<summary>3. Un convertidor conmutado a 100 kHz tiene un filtro LC de salida con ω0 = 2π·5 kHz y ζ = 0,05 (Q = 10). Sin carga apenas hay amortiguamiento. ¿Cuánto atenúa el rizado de 100 kHz? ¿Qué pasaría si un cambio de diseño subiera la frecuencia propia a 100 kHz?</summary>

En el filtro, el rizado es la entrada y la tensión del condensador, la salida: se aplica H directamente. Con r = 100/5 = 20, |H| ≈ 1/r² = 1/400 (con el amortiguamiento, 1/399): el rizado se divide por unas 400 (−52 dB). Si la frecuencia propia subiera a 100 kHz, r = 1 y |H| = Q = 10: el filtro **amplificaría** el rizado diez veces, y la salida se llenaría de una oscilación de 100 kHz más grande que el rizado de entrada. Es la razón de que la frecuencia de corte de un filtro de salida se ponga una década o más por debajo de la de conmutación, y de que se cuide el amortiguamiento (la resistencia serie del condensador, o una red RC en paralelo) para que una perturbación de carga cerca de ω0 no lo haga sonar.

```python
print(round(1 / abs(H(0.05, 20.0))), round(abs(H(0.05, 1.0)), 1))  # => 399 10.0
```
</details>
