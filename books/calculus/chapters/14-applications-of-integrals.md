# Aplicaciones de la integral

En los capítulos 10 a 13 la integral ha sido sobre todo un área: la de debajo de una curva, calculada con rectángulos, con una primitiva o con Simpson. Pero el área es solo la primera de muchas preguntas con la misma forma. ¿Cuánta energía saca un móvil de su batería si la tensión va bajando a lo largo de la descarga? ¿Por qué el enchufe «tiene 230 V» si la tensión sube hasta 325 V y baja hasta −325 V? ¿Cuánto mide una pista en zigzag de una placa? ¿Dónde está el punto de equilibrio de una pieza que pesa más por un lado? Todas se responden igual: se trocea el problema en pedazos tan pequeños que en cada uno la cuenta es fácil, y se suman los pedazos.

Este capítulo convierte esa receta en un método. Al terminar sabrás calcular valores medios y eficaces de cualquier señal, la energía que entra en un condensador (y la que se pierde por el camino, que sorprende), la longitud de una curva, el volumen de un sólido por rebanadas y el centro de masas de una pieza. En la última sección calcularás con datos tabulados la energía de una batería de iones de litio que se descarga a distintas corrientes.

## La receta: trocear, aproximar, sumar

Todas las aplicaciones de este capítulo siguen los mismos tres pasos, que son los de las sumas de Riemann del capítulo 10:

1. **Trocear**: divide el intervalo [a, b] en trozos de anchura Δx.
2. **Aproximar**: en cada trozo, la magnitud que te interesa casi no cambia, así que su aportación es una cuenta sencilla: «potencia por tiempo», «área de un disco por grosor», «masa por posición».
3. **Sumar** las aportaciones y hacer Δx cada vez más pequeño. Si la aportación de cada trozo es g(x)·Δx, el límite de la suma es la integral de g entre a y b.

El paso que piensa eres tú: decidir qué es la aportación de un trozo. El resto es el capítulo 13. Para calcular, este capítulo usa la regla de Simpson compuesta de ese capítulo (con n par):

```python
import math


def simpson(f, a, b, n=1000):
    """Regla de Simpson compuesta con n tramos (n par), la del capítulo 13."""
    h = (b - a) / n
    impares = sum(f(a + (2 * k - 1) * h) for k in range(1, n // 2 + 1))
    pares = sum(f(a + 2 * k * h) for k in range(1, n // 2))
    return (f(a) + f(b) + 4 * impares + 2 * pares) * h / 3


print(round(simpson(lambda x: x ** 2, 0, 3), 12))  # => 9.0
```

Simpson es exacta con polinomios de grado 3 o menos, así que el área bajo x² entre 0 y 3 sale 9 sin más error que el de redondeo.

## El valor medio de una función

Un registrador apunta la corriente de un circuito cada segundo durante una hora. ¿Cuál fue la corriente media? Sumas las 3600 lecturas y divides entre 3600. Si apuntara cada milisegundo, sumarías 3.600.000 lecturas y dividirías entre 3.600.000. En el límite, con lecturas infinitamente seguidas, esa media de muestras se convierte en una integral. Mira por qué: con n muestras separadas Δt = (b − a)/n,

media ≈ (f(t₁) + f(t₂) + … + f(tₙ))/n = (f(t₁)·Δt + … + f(tₙ)·Δt)/(b − a)

y el numerador es una suma de Riemann. Por eso se **define** el valor medio de f en [a, b] como

f̄ = (1/(b − a))·∫ₐᵇ f(x) dx

Geométricamente, es la altura del rectángulo de base b − a que tiene la misma área que la curva. Con números, para la corriente de carga del RC de referencia, i(t) = 0,5·e^(−t) mA, durante el primer segundo:

```python
def i_carga(t):
    return 0.5e-3 * math.exp(-t)             # A, RC de referencia (τ = 1 s)


def media_muestras(f, a, b, n):
    return sum(f(a + (k + 0.5) * (b - a) / n) for k in range(n)) / n


print(f"{media_muestras(i_carga, 0, 1, 10) * 1e3:.6f}")  # => 0.315929
print(f"{media_muestras(i_carga, 0, 1, 1000) * 1e3:.6f}")  # => 0.316060
media = simpson(i_carga, 0, 1) / (1 - 0)
print(f"{media * 1e3:.6f} {0.5 * (1 - math.exp(-1)):.6f}")  # => 0.316060 0.316060
```

La media de diez muestras ya acierta tres cifras, la de mil acierta seis y converge a 0,316 mA, que es la integral exacta 0,5·(1 − e^(−1)). Ese número tiene un significado físico: la carga que entra en el condensador en ese segundo es la media por la duración, 0,316 mC, y como q = C·v, la tensión al cabo de un segundo es 0,316 mC / 100 µF = 3,16 V, el 5·(1 − e^(−1)) que ya conocías.

### El teorema del valor medio para integrales

Si f es **continua** en [a, b], existe al menos un punto c del intervalo en el que f(c) es exactamente el valor medio. La idea de la demostración: una función continua en un intervalo cerrado alcanza un mínimo m y un máximo M; la media está entre los dos (porque el área está entre m·(b − a) y M·(b − a)); y por el teorema de los valores intermedios (el de Bolzano del capítulo 4, aplicado a f menos la media), f pasa por todos los valores entre m y M.

La continuidad importa. Un escalón que vale 0 en [0, 1) y 1 en [1, 2] tiene media 0,5 en [0, 2], pero no vale 0,5 en ningún punto (la media se calcula aquí con muestras en el centro de cada tramo, porque Simpson tropieza con el salto: el capítulo 13 explica por qué los saltos estropean su orden de error):

```python
escalon = lambda x: 0.0 if x < 1 else 1.0
print(media_muestras(escalon, 0, 2, 1000))  # => 0.5
```

Para la corriente del RC, que sí es continua, el punto existe: 0,5·e^(−c) = 0,316 da c = ln(0,5/0,316) ≈ 0,46 s. La corriente media del primer segundo es la que circulaba a los 0,46 s, un poco antes de la mitad, porque la exponencial baja más deprisa al principio.

### La media de una senoidal

La tensión del enchufe, v(t) = 325·sin(2π·50·t) V, tiene media **cero** en un periodo completo (20 ms): el área positiva de la primera mitad se cancela con la negativa de la segunda. En medio periodo no: con la primitiva −cos del capítulo 11,

(1/π)·∫₀^π sin x dx = (1/π)·(−cos π + cos 0) = 2/π ≈ 0,637

Así que la media de la onda rectificada |v(t)| es 2/π·325 ≈ 207 V. Es lo que mide en continua un multímetro detrás de un puente de diodos.

```python
v_red = lambda t: 325 * math.sin(2 * math.pi * 50 * t)
print(round(simpson(v_red, 0, 0.02) / 0.02, 9))  # => 0.0
print(round(simpson(lambda t: abs(v_red(t)), 0, 0.02) / 0.02, 2), round(2 / math.pi * 325, 2))  # => 206.9 206.9
```

## El valor eficaz, desde la integral

El capítulo 19 de *Circuitos* explica qué es el valor eficaz (el de la tensión continua que calienta lo mismo una resistencia) y lo calcula con rectángulos: V_ef = √(media de v²). Con lo de este libro puedes ver de dónde sale el factor 1/√2 de forma exacta. La media de sin² en un periodo es

(1/2π)·∫₀^(2π) sin²x dx

y la identidad sin²x = (1 − cos 2x)/2 (capítulo 3) la convierte en algo con primitiva: la media de 1/2 es 1/2, y la de cos 2x en un número entero de periodos es cero. Queda **exactamente 1/2**, así que V_ef = Vp/√2. Para la red, 325/√2 ≈ 229,8 V; los 325 V de pico son el redondeo de 230·√2 ≈ 325,3 V.

```python
cuadrado = lambda t: v_red(t) ** 2
v_ef = math.sqrt(simpson(cuadrado, 0, 0.02) / 0.02)
print(round(v_ef, 2), round(325 / math.sqrt(2), 2))  # => 229.81 229.81
```

La integral enseña dos propiedades que la tabla de formas de onda no dice:

- **El eficaz de una suma no es la suma de los eficaces.** La media de (a + b)² es la media de a² más la de b² más **dos veces la media de a·b**. Si ese término cruzado se anula, los cuadrados se suman: una continua de 3 V con una senoidal de 4 V eficaces da √(3² + 4²) = 5 V eficaces, no 7. Se anula entre una continua y una senoidal, y entre senoidales de frecuencias distintas en un periodo común (es la base de las series de Fourier del capítulo 4 de *Señales y control*).
- **Un pulso de anchura D·T** (la PWM, con ciclo de trabajo D) que vale A durante D·T y 0 el resto tiene media A·D, pero eficaz A·√D: con D = 0,25, la media es A/4 y el eficaz A/2. Las pérdidas de conducción de un MOSFET (capítulo 2 de *Electrónica de potencia*) van con el eficaz de la corriente, no con su media.

```python
continua_mas_senoidal = lambda t: 3 + 4 * math.sqrt(2) * math.sin(2 * math.pi * t)
print(round(math.sqrt(simpson(lambda t: continua_mas_senoidal(t) ** 2, 0, 1)), 9))  # => 5.0
pwm = lambda t: 1.0 if t % 1 < 0.25 else 0.0
print(round(simpson(pwm, 0, 1, 4000), 4), round(math.sqrt(simpson(lambda t: pwm(t) ** 2, 0, 1, 4000)), 4))  # => 0.25 0.5
```

Con el pulso, Simpson pierde su orden de error porque la función tiene saltos (el capítulo 13 lo explica), pero con 4000 tramos y los saltos cayendo justo en un nodo el resultado es exacto en cuatro cifras.

![Gráfica de una senoidal de 325 V de pico y 50 Hz durante un periodo de 20 ms y, debajo, su cuadrado. La senoidal, en azul, sube hasta 325 V a los 5 ms, cruza el cero a los 10 ms y baja hasta −325 V a los 15 ms. Su cuadrado, en amarillo, es siempre positivo: dos jorobas iguales con máximo en 105.625 V² a los 5 y a los 15 ms, y ceros a los 0, 10 y 20 ms. Una línea horizontal discontinua marca la media del cuadrado, 52.812,5 V², justo a la mitad del máximo, y un rótulo indica que su raíz cuadrada son 229,8 V eficaces; el área del cuadrado que sobresale por encima de esa línea rellena exactamente los huecos que quedan por debajo.](figures/14-rms-sine.svg "El cuadrado de la senoidal tiene media justo la mitad de su máximo: de ahí Vp/√2")

## Energía y trabajo

La energía es potencia por tiempo y el trabajo es fuerza por distancia, pero solo cuando la potencia o la fuerza son constantes. Si cambian, la receta de siempre: en un intervalo dt la potencia casi no cambia y la energía de ese trozo es p(t)·dt; sumando,

W = ∫ p(t) dt (energía) y W = ∫ F(x) dx (trabajo de una fuerza a lo largo de un camino recto)

### La energía de un condensador

Mientras el RC de referencia se carga, al condensador le entra en cada instante una potencia p = v·i. Con i = C·dv/dt (capítulo 5), el cambio de variable del capítulo 12 da la fórmula de una vez para cualquier forma de carga:

W = ∫ v·C·(dv/dt) dt = C·∫₀^V v dv = ½·C·V²

Para 100 µF y 5 V, ½·100·10⁻⁶·5² = 1,25 mJ. La fórmula no depende de cómo se cargue, rápido o lento, por una resistencia grande o pequeña: solo de la tensión final. Compruébalo con la carga exponencial del RC. La carga completa dura «para siempre» (esa integral hasta el infinito es la del capítulo 15), así que aquí se integra hasta 10 s, cuando falta un e^(−10) ≈ 0,005 % de la tensión:

```python
R, C, E = 10e3, 100e-6, 5.0
v_c = lambda t: E * (1 - math.exp(-t / (R * C)))
i_c = lambda t: E / R * math.exp(-t / (R * C))
w_condensador = simpson(lambda t: v_c(t) * i_c(t), 0, 10)
w_resistencia = simpson(lambda t: i_c(t) ** 2 * R, 0, 10)
w_fuente = simpson(lambda t: E * i_c(t), 0, 10)
print(round(w_condensador * 1e3, 4), round(0.5 * C * E ** 2 * 1e3, 4))  # => 1.2499 1.25
print(round(w_resistencia * 1e3, 4), round(w_fuente * 1e3, 4))  # => 1.25 2.4999
```

La segunda línea es la sorpresa que el capítulo 1 ya enseñó con sumas: la fuente entrega 2,5 mJ y la resistencia convierte en calor **la mitad**, 1,25 mJ. Y eso no depende de R: la potencia en la resistencia es (E/R)²·R·e^(−2t/RC) = (E²/R)·e^(−2t/RC), y su integral hasta el infinito es (E²/R)·(RC/2) = ½·C·E². Una resistencia diez veces menor da una corriente diez veces mayor durante un tiempo diez veces más corto, y el producto no cambia. Cargar un condensador desde una fuente de tensión fija pierde siempre el 50 %; por eso los convertidores que manejan condensadores con eficiencia (las bombas de carga del capítulo 16 de *Electrónica de potencia*) cuidan de que la tensión de cada condensador no salte de golpe.

### El trabajo de un muelle

La misma integral aparece con un muelle de constante k: la fuerza para estirarlo x metros es F = k·x (ley de Hooke), así que estirarlo de 0 a X cuesta ∫₀^X k·x dx = ½·k·X². No es casualidad que se parezca a ½·C·V² y a la energía de una bobina, ½·L·I² (capítulo 15 de *Circuitos*): en los tres casos el «esfuerzo» crece en proporción a lo que ya has acumulado, y la integral de una recta es un triángulo, de área base por altura entre dos.

## La longitud de una curva

Una pista en zigzag de una placa, un cable que cuelga entre dos postes, la trayectoria de una herramienta de corte: a veces hace falta saber **cuánto mide** una curva. La idea es aproximarla por segmentos rectos (una poligonal), medir cada uno con el teorema de Pitágoras y sumar. Un segmento que avanza Δx en horizontal y Δy en vertical mide √(Δx² + Δy²).

![Gráfica de y = sin x entre 0 y 2π, en azul, con dos poligonales encima. Una, gris y discontinua, tiene 2 segmentos con vértices en 0, π y 2π: como el seno vale cero en esos tres puntos, la poligonal es un segmento recto sobre el eje horizontal y mide 2π ≈ 6,28. La otra, amarilla, tiene 8 segmentos con vértices cada π/4 y sigue la curva de cerca; mide 7,58. Un rótulo da la longitud de la curva, 7,64.](figures/14-arc-length.svg "Una poligonal con pocos vértices puede quedarse muy corta; con más, se ciñe a la curva")

```python
def poligonal(f, a, b, n):
    """Longitud de la poligonal de n segmentos iguales en x que une puntos de la curva."""
    xs = [a + (b - a) * k / n for k in range(n + 1)]
    return sum(math.hypot(xs[k + 1] - xs[k], f(xs[k + 1]) - f(xs[k])) for k in range(n))


print(round(poligonal(math.sin, 0, 2 * math.pi, 2), 6))  # => 6.283185
print(round(poligonal(math.sin, 0, 2 * math.pi, 8), 6))  # => 7.580183
print(round(poligonal(math.sin, 0, 2 * math.pi, 100), 6))  # => 7.640001
print(round(poligonal(math.sin, 0, 2 * math.pi, 10_000), 6))  # => 7.640396
```

Con 2 segmentos la poligonal mide 2π: los tres puntos están sobre el eje y la poligonal ni se entera de que la curva sube y baja. Con 8 segmentos mide 7,58; con 100, 7,6400, y con 10.000 se estabiliza en 7,6404 (la poligonal siempre se queda corta, porque el segmento recto es el camino más corto entre sus dos extremos). Para convertir la suma en integral, saca Δx factor común: √(Δx² + Δy²) = √(1 + (Δy/Δx)²)·Δx. Cuando Δx tiende a cero, Δy/Δx tiende a la derivada f′(x), y queda

L = ∫ₐᵇ √(1 + f′(x)²) dx

Las hipótesis: f′ tiene que existir y ser continua en [a, b] (la curva es **suave**, sin esquinas ni saltos). Comprueba la fórmula con una curva cuya integral sí tiene primitiva, la parábola y = x² entre 0 y 1, cuya longitud exacta es (2√5 + asinh 2)/4 (sale con el cambio de variable 2x = sinh u, que el capítulo 12 no ve: aquí basta con creerla y comprobarla):

```python
L_parabola = simpson(lambda x: math.sqrt(1 + (2 * x) ** 2), 0, 1)
print(round(L_parabola, 10) == round((2 * math.sqrt(5) + math.asinh(2)) / 4, 10))  # => True
L_seno = simpson(lambda x: math.sqrt(1 + math.cos(x) ** 2), 0, 2 * math.pi)
print(round(L_seno, 6))  # => 7.640396
```

La longitud de un periodo de seno no tiene primitiva elemental (es una **integral elíptica**, como la del perímetro de una elipse): la mayoría de las longitudes de curva solo se pueden calcular numéricamente. Es la situación normal, no la excepción. Para la pista de una placa, el seno de este ejemplo dice que un serpentín de amplitud 1 y periodo 2π mide 7,64/6,28 ≈ 1,22 veces su recorrido en línea recta: con esa cuenta se alarga la pista corta de un par diferencial para que sus dos señales lleguen a la vez (capítulo 14 de *Diseño de placas*).

!!! nota "La paradoja de la escalera"
    Aproxima la diagonal de un cuadrado de lado 1 con una escalera de n peldaños. Cada peldaño avanza 1/n en horizontal y 1/n en vertical, así que la escalera mide 2 para cualquier n, aunque con n grande se pegue a la diagonal tanto como quieras. La diagonal mide √2 ≈ 1,414. La escalera se parece a la curva en sus **puntos**, pero no en su **pendiente** (sus tramos son horizontales o verticales, nunca de 45°), y la longitud depende de la pendiente: por eso la fórmula lleva f′. La poligonal sí funciona porque sus vértices están sobre la curva y la pendiente de cada segmento tiende a la de la curva.

## Volúmenes por rebanadas

¿Cuánto líquido cabe en un depósito cónico? ¿Qué volumen tiene una pieza torneada? Corta el sólido en rebanadas finas, perpendiculares a un eje x. Cada rebanada es casi un cilindro plano: su volumen es el área de su cara, A(x), por su grosor dx. Sumando,

V = ∫ₐᵇ A(x) dx

Es el **principio de Cavalieri** escrito como integral: dos sólidos con las mismas áreas de rebanada a cada altura tienen el mismo volumen, aunque uno esté torcido. Para un cono de radio r y altura h, la rebanada a distancia x del vértice es un círculo de radio r·x/h, de área π·r²·x²/h²:

V = (π·r²/h²)·∫₀^h x² dx = (π·r²/h²)·(h³/3) = π·r²·h/3

el famoso «un tercio del cilindro». Con rebanadas de verdad, cada una un cilindro con el radio de su punto medio:

```python
def volumen_rebanadas(area, a, b, n):
    dx = (b - a) / n
    return sum(area(a + (k + 0.5) * dx) * dx for k in range(n))


r, h = 1.0, 3.0
area_cono = lambda x: math.pi * (r * x / h) ** 2
print(round(volumen_rebanadas(area_cono, 0, h, 4), 6))  # => 3.092505
print(round(volumen_rebanadas(area_cono, 0, h, 40), 6))  # => 3.141102
print(round(volumen_rebanadas(area_cono, 0, h, 400), 6), round(math.pi * r ** 2 * h / 3, 6))  # => 3.141588 3.141593
```

Con cuatro rebanadas el error es del 1,6 %; con cuarenta, del 0,016 %: cien veces menos por diez veces más rebanadas, el error de orden h² de la regla del punto medio (capítulo 13).

Cuando el sólido se obtiene **girando** la curva y = f(x) alrededor del eje x (como una pieza en un torno), cada rebanada es un disco de radio f(x), y V = π·∫ f(x)² dx. La esfera de radio R es el giro de la semicircunferencia f(x) = √(R² − x²), y π·∫ (R² − x²) dx entre −R y R da 4/3·π·R³:

```python
R_esfera = 2.0
v_esfera = math.pi * simpson(lambda x: R_esfera ** 2 - x ** 2, -R_esfera, R_esfera)
print(round(v_esfera, 9) == round(4 / 3 * math.pi * R_esfera ** 3, 9))  # => True
```

## El centro de masas

Una varilla de 1 m pesa más por un extremo que por otro. ¿Por dónde hay que cogerla para que no se incline? Con masas sueltas, m₁ en x₁, m₂ en x₂…, el punto de equilibrio es la **media ponderada** de las posiciones: x̄ = Σ mₖ·xₖ / Σ mₖ. Con una distribución continua de densidad lineal ρ(x) (kg por metro), cada trocito dx tiene masa ρ(x)·dx, y la suma se convierte en

x̄ = ∫ x·ρ(x) dx / ∫ ρ(x) dx

Es el valor medio de x, pero pesando cada posición con su masa en lugar de darles a todas el mismo peso. Para una varilla de 1 m con ρ(x) = 1 + x kg/m (el doble de densa en un extremo), las integrales son 1/2 + 1/3 = 5/6 y 1 + 1/2 = 3/2, y x̄ = 5/9 ≈ 0,556 m: algo desplazado hacia el lado pesado.

```python
rho = lambda x: 1 + x
x_barra = simpson(lambda x: x * rho(x), 0, 1) / simpson(rho, 0, 1)
print(round(x_barra, 9), round(5 / 9, 9))  # => 0.555555556 0.555555556
```

Lo mismo vale para una placa plana: córtala en tiras horizontales y pesa cada tira por su altura. Un triángulo de base b y altura h tiene, a la altura y, una tira de anchura b·(1 − y/h). Su centro de masas está a ȳ = ∫ y·b(1 − y/h) dy / ∫ b(1 − y/h) dy = h/3 de la base, porque hay más material abajo:

```python
b, h = 4.0, 3.0
ancho = lambda y: b * (1 - y / h)
print(round(simpson(lambda y: y * ancho(y), 0, h) / simpson(ancho, 0, h), 9))  # => 1.0
```

El centro de masas es el punto en el que se puede imaginar concentrada toda la masa al calcular el equilibrio o el par que hace la gravedad, y su versión con la carga en vez de la masa reaparece en electromagnetismo.

## Con el ordenador: la energía de una batería

¿Cuánta energía da una celda 18650 de 3,35 Ah? La respuesta de etiqueta es capacidad por tensión nominal, 3,35 Ah · 3,6 V ≈ 12,1 Wh. Pero la tensión no es constante: empieza en 4,2 V, se queda un buen rato entre 3,6 y 3,9 V y se desploma al final. Y depende de la corriente, porque la resistencia interna se come una parte. La energía que llega al aparato es la integral de la potencia en bornes:

W = ∫ v(t)·i dt

Usa el modelo de celda de iones de litio del capítulo 23 de *Electrónica de potencia*: la tabla de tensión en vacío según el estado de carga, interpolada a trozos, y una caída fija de i·(R0 + R1) con los 35 + 25 mΩ de la celda de ese capítulo (es el modelo con la polarización ya asentada; el transitorio de 30 s del principio cambia el resultado en menos de una milésima). El programa hace lo que haría un registrador real: apunta la tensión cada minuto hasta que baja de 2,5 V (el corte de la celda) y luego integra la tabla con la regla del trapecio (capítulo 13), que es lo que se puede hacer con muestras.

```python
SOC = (0, 0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 1)
OCV = (2.50, 3.30, 3.45, 3.55, 3.62, 3.68, 3.74, 3.82, 3.90, 3.98, 4.07, 4.12, 4.20)
CAPACIDAD_AH, R_INTERNA, CORTE = 3.35, 0.035 + 0.025, 2.5


def ocv(soc):
    for k in range(len(SOC) - 1):
        if soc <= SOC[k + 1]:
            t = (soc - SOC[k]) / (SOC[k + 1] - SOC[k])
            return OCV[k] + t * (OCV[k + 1] - OCV[k])
    return OCV[-1]


def registrar(corriente, paso=60.0):
    """Tabla (tiempo en s, tensión en bornes) de una descarga a corriente constante."""
    tabla, t = [], 0.0
    while True:
        soc = 1 - corriente * t / (CAPACIDAD_AH * 3600)
        v = ocv(max(soc, 0.0)) - corriente * R_INTERNA
        if v < CORTE:
            return tabla
        tabla.append((t, v))
        t += paso


def trapecio_tabla(tabla, g):
    return sum((t1 - t0) * (g(v0) + g(v1)) / 2 for (t0, v0), (t1, v1) in zip(tabla, tabla[1:]))


for c in (0.2, 1.0, 2.0):
    i = c * CAPACIDAD_AH
    tabla = registrar(i)
    horas = tabla[-1][0] / 3600
    energia = trapecio_tabla(tabla, lambda v: v * i) / 3600
    print(f"{c}C: {i:.2f} A, {horas:.2f} h, {energia:.2f} Wh, media {energia / (i * horas):.3f} V")
print(round(trapecio_tabla(registrar(0.67), lambda v: v * 0.67) / 3600, 1))  # => 12.3
print(round(trapecio_tabla(registrar(6.7), lambda v: v * 6.7) / 3600, 1))  # => 10.9
```

```text
0.2C: 0.67 A, 4.98 h, 12.34 Wh, media 3.695 V
1.0C: 3.35 A, 0.98 h, 11.69 Wh, media 3.549 V
2.0C: 6.70 A, 0.48 h, 10.88 Wh, media 3.361 V
```

![Gráfica de la tensión en bornes de la celda de iones de litio frente a la carga entregada, de 0 a 3,35 Ah, para tres corrientes de descarga. A 0,2C, en azul, la curva empieza en 4,16 V, baja despacio y casi en línea recta hasta unos 3,4 V hacia los 3 Ah y luego cae en vertical hasta el corte de 2,5 V; el área bajo esta curva, desde 2,4 V, está rellena de azul claro. A 1C, en negro, la curva es la misma desplazada hacia abajo unos 0,16 V, empezando en 4,0 V. A 2C, en amarillo, empieza en 3,8 V y llega al corte un poco antes. Los rótulos dan la energía de cada descarga: 12,3 Wh a 0,2C, 11,7 Wh a 1C y 10,9 Wh a 2C, y un rótulo recuerda que el área bajo la curva, en voltios por amperios hora, es la energía en vatios hora.](figures/14-battery-discharge.svg "Con la carga entregada en el eje horizontal, la energía es el área bajo la curva de tensión")

La figura cambia de variable para que se vea la energía: como la corriente es constante, i·dt es la carga dq entregada, y W = ∫ v·i dt = ∫ v dq. Con la carga en amperios hora en el eje horizontal, el área bajo la curva de tensión es directamente la energía en vatios hora. Lo que dice la integral:

- A 0,2C, la celda da unos 12,3 Wh, un poco **más** que la cuenta de etiqueta: la tensión media de la descarga, que es el valor medio de v(t) en el sentido de la primera sección, es casi 3,7 V, por encima de los 3,6 V nominales.
- A 2C da 10,9 Wh, un 12 % menos. Parte es tiempo (el corte de 2,5 V llega antes, porque la caída i·R lo adelanta), y parte es que cada vatio-hora sale a menos tensión. La diferencia se ha ido en **calor** dentro de la celda, ∫ i²·R dt = i²·R·t, que a 2C son 6,7²·0,06·0,48 h ≈ 1,3 Wh.
- La tabla sale a un minuto porque así sale de un registrador real; con un modelo en la mano podrías integrar con Simpson, pero el trapecio sobre la tabla ya da tres cifras: la curva de descarga es suave salvo en los cambios de tramo de la interpolación, y el paso de 60 s es pequeño frente a las horas de la descarga.

La cuenta de la batería de un portátil o de un patinete es la misma, con la curva de su química y su resistencia interna. Muchos indicadores de batería no integran la tensión, sino la corriente (el «contador de culombios»), pero el principio es el mismo: acumular lo que pasa trocito a trocito.

## Resumen

- Las aplicaciones de la integral siguen una receta: trocear, aproximar la aportación de cada trozo por algo sencillo (g(x)·Δx) y sumar; la suma tiende a ∫ g(x) dx.
- El **valor medio** de f en [a, b] es (1/(b − a))·∫ f; es el límite de la media de muestras. Si f es continua, la función pasa por su media en algún punto (teorema del valor medio); con un salto, puede no pasar.
- El **valor eficaz** es la raíz de la media del cuadrado. La media de sin² es exactamente 1/2 por la identidad sin² = (1 − cos 2x)/2: de ahí Vp/√2. El eficaz de una suma solo se calcula sumando cuadrados si la media del producto cruzado es cero; el de un pulso de ciclo D es A·√D.
- La **energía** es la integral de la potencia y el **trabajo**, la de la fuerza. Un condensador guarda ½·C·V², y al cargarlo desde una tensión fija se pierde otro tanto en la resistencia, sea cual sea su valor.
- La **longitud de una curva** suave es ∫ √(1 + f′²) dx; casi nunca tiene primitiva, y una aproximación que se acerca a los puntos de la curva pero no a su pendiente (la escalera) da una longitud equivocada.
- Los **volúmenes** son la integral del área de las rebanadas; un sólido de revolución, π·∫ f².
- El **centro de masas** es la media de la posición ponderada por la densidad: ∫ x·ρ / ∫ ρ.
- La energía de una batería sale de integrar v·i a lo largo de la descarga; a más corriente, menos energía útil, porque una parte se queda como i²·R.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Una tensión vale 10 V durante el primer 20 % de cada periodo y −2,5 V el resto. Calcula su valor medio y su valor eficaz sin ordenador y di qué marcaría en continua un multímetro.</summary>

El valor medio es la integral en un periodo dividida por el periodo. Como la función es constante a trozos, la integral es una suma de rectángulos: 10·0,2 + (−2,5)·0,8 = 2 − 2 = **0 V**. En continua, el multímetro marca 0 V, aunque la señal llegue a 10 V.

El valor eficaz es la raíz de la media del cuadrado: 10²·0,2 + 2,5²·0,8 = 20 + 5 = 25, y √25 = **5 V**. No depende del signo, porque el cuadrado lo borra. Es la señal de un acoplamiento en alterna: una PWM de 12,5 V de pico a pico con un ciclo del 20 % a la que un condensador ha quitado la continua.

```python
onda = lambda t: 10.0 if t % 1 < 0.2 else -2.5
print(round(simpson(onda, 0, 1, 5000), 6), round(math.sqrt(simpson(lambda t: onda(t) ** 2, 0, 1, 5000)), 6))  # => 0.0 5.0
```
</details>

<details class="ej" markdown="1">
<summary>2. Calcula la longitud de la curva y = cosh x entre −1 y 1 (la forma de un cable colgado, la catenaria) con la fórmula de la longitud y Simpson, y compárala con el valor exacto 2·sinh 1.</summary>

La derivada de cosh x es sinh x, y por la identidad cosh² − sinh² = 1, el integrando √(1 + sinh² x) es justo cosh x: la catenaria es una de las pocas curvas cuya longitud tiene primitiva sencilla. ∫ cosh x dx = sinh x, y entre −1 y 1 da sinh 1 − sinh(−1) = 2·sinh 1 ≈ 2,3504.

```python
L_cable = simpson(lambda x: math.sqrt(1 + math.sinh(x) ** 2), -1, 1)
print(round(L_cable, 9) == round(2 * math.sinh(1), 9), round(L_cable, 4))  # => True 2.3504
```

Con una poligonal de 2 segmentos (vértices en −1, 0 y 1) saldría 2·√(1 + (cosh 1 − 1)²) ≈ 2,29: aquí la poligonal corta ya se acerca bastante, porque la curva no oscila.
</details>

<details class="ej" markdown="1">
<summary>3. Una resistencia de 1 Ω para medir corriente (shunt) lleva la corriente de carga de un condensador de 100 µF desde 5 V a 0 V en lugar de los 10 kΩ del RC de referencia. ¿Cuánto vale el pico de corriente y cuánta energía disipa la resistencia? ¿Hace falta un shunt de mucha potencia?</summary>

El pico es E/R = 5 A, en el primer instante. La energía disipada, por lo que viste en la sección de energía, es **la misma** que con 10 kΩ: ½·C·E² = 1,25 mJ, porque no depende de R. Lo que cambia es el tiempo: τ = 1 Ω · 100 µF = 100 µs, así que esa energía se suelta en unos pocos cientos de microsegundos, con una potencia de pico de E²/R = 25 W.

```python
R1, tau1 = 1.0, 1.0 * 100e-6
p_shunt = lambda t: (E / R1) ** 2 * R1 * math.exp(-2 * t / tau1)
print(round(simpson(p_shunt, 0, 20 * tau1, 4000) * 1e3, 4))  # => 1.25
```

Un shunt de 0,25 W aguanta sin problema 25 W durante 100 µs, porque la energía (1,25 mJ) es poca para su masa térmica: lo que hay que mirar en su hoja es la curva de **sobrecarga por pulsos**, no la potencia continua. Si la carga se repitiera mil veces por segundo, la potencia media sería 1,25 mJ · 1000/s = 1,25 W, y entonces sí haría falta otro shunt.
</details>
