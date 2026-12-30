# Integración numérica

El capítulo 12 terminó con dos casos en los que la regla de Barrow no sirve: funciones sin primitiva elemental, como e^(−x²), y funciones que no son fórmulas sino **medidas**. A eso se suma un tercer caso, el más frecuente en la práctica: integrales que sí tienen primitiva, pero tan complicada que nadie quiere buscarla, cuando lo único que hace falta es un número. En los tres casos se vuelve a la idea del capítulo 10, sumar trocitos, pero ahora con una pregunta de ingeniero: **¿cuántas evaluaciones de la función hacen falta para un error dado?**

La suma por la izquierda del capítulo 10 necesitaba 1000 trozos para tres cifras. Al terminar este capítulo sabrás conseguir doce cifras con una docena de evaluaciones. Verás las reglas del punto medio, del trapecio y de Simpson, y la cuadratura de Gauss-Legendre; sabrás **medir el orden** de cada una con una gráfica log-log y explicar de dónde sale; sabrás qué hipótesis necesita cada regla para cumplir lo que promete; y conocerás la extrapolación de Richardson, que convierte una regla mala en una buena y además estima su propio error, que es la pieza que el capítulo 16 usa para construir un integrador adaptativo.

## El banco de pruebas

Para medir el error hace falta conocer la respuesta exacta. El banco de pruebas es otra vez la carga del primer segundo del RC de referencia, ∫₀¹ 0,5·e^(−t) dt = 0,5·(1 − e^(−1)), que la regla de Barrow da con todas las cifras. Y la medida del coste es el número de veces que se evalúa la función, porque en los problemas reales eso es lo caro: cada evaluación puede ser una simulación, una consulta o una medida.

Las tres reglas «de trozos iguales» se escriben en pocas líneas. Con n trozos de anchura h = (b − a)/n y xₖ = a + k·h:

- **Punto medio**: h·(f en el centro de cada trozo, sumadas). n evaluaciones.
- **Trapecio**: une con una recta los valores de los extremos de cada trozo y suma las áreas de los trapecios. En la suma, cada punto interior aparece en dos trapecios y los extremos en uno: h·(f₀/2 + f₁ + … + fₙ₋₁ + fₙ/2). n + 1 evaluaciones. Es la media de la suma por la izquierda y la de la derecha.
- **Simpson**: con n par, une cada tres puntos seguidos con una parábola y suma las áreas bajo las parábolas. El resultado es (h/3)·(f₀ + 4f₁ + 2f₂ + 4f₃ + … + 4fₙ₋₁ + fₙ): pesos 1, 4, 2, 4, …, 2, 4, 1. n + 1 evaluaciones.

![Tres gráficas, una encima de otra, de la misma función curva entre 0 y 4, una onda que sube, baja y vuelve a subir, aproximada con 4 trozos. Arriba, la regla del punto medio: cuatro rectángulos azules cuya altura es la función en el centro de cada trozo; por cada lado sobresalen o les falta un poco. En el centro, la regla del trapecio: cuatro trapecios cuyo lado de arriba es la recta que une los valores de la función en los extremos de cada trozo; donde la función es curva, la recta se queda por encima o por debajo. Abajo, la regla de Simpson: dos piezas, cada una de dos trozos, cuyo borde de arriba es la parábola que pasa por los tres puntos de la función; las parábolas casi se confunden con la curva.](figures/13-rules-compared.svg "Punto medio, trapecio y Simpson con los mismos 4 trozos: rectángulos, rectas y parábolas")

```python
import math


def i(t):
    return 0.5 * math.exp(-t)


EXACTA = 0.5 * (1 - math.exp(-1))


def izquierda(f, a, b, n):
    h = (b - a) / n
    return h * sum(f(a + k * h) for k in range(n))


def punto_medio(f, a, b, n):
    h = (b - a) / n
    return h * sum(f(a + (k + 0.5) * h) for k in range(n))


def trapecio(f, a, b, n):
    h = (b - a) / n
    return h * ((f(a) + f(b)) / 2 + sum(f(a + k * h) for k in range(1, n)))


def simpson(f, a, b, n):
    """n tiene que ser par."""
    h = (b - a) / n
    impares = sum(f(a + k * h) for k in range(1, n, 2))
    pares = sum(f(a + k * h) for k in range(2, n, 2))
    return h / 3 * (f(a) + f(b) + 4 * impares + 2 * pares)


reglas = {"izquierda": izquierda, "medio": punto_medio, "trapecio": trapecio, "simpson": simpson}
for n in (4, 8, 16, 32, 64):
    print(n, " ".join(f"{regla(i, 0.0, 1.0, n) - EXACTA:+.2e}" for regla in reglas.values()))
```

```text
4 +4.12e-02 -8.22e-04 +1.64e-03 +6.81e-06
8 +2.02e-02 -2.06e-04 +4.11e-04 +4.28e-07
16 +9.98e-03 -5.14e-05 +1.03e-04 +2.68e-08
32 +4.96e-03 -1.29e-05 +2.57e-05 +1.67e-09
64 +2.48e-03 -3.22e-06 +6.43e-06 +1.05e-10
```

Lee la tabla por columnas. Cada vez que n se duplica, el error de la suma por la izquierda se divide entre 2; el del punto medio y el del trapecio, entre 4; el de Simpson, entre 16. Con 64 trozos, Simpson da diez cifras; la suma por la izquierda, dos. Y hay una regularidad más escondida: el error del trapecio es casi exactamente **el doble** que el del punto medio, **con el signo contrario**. Las dos secciones siguientes explican las dos cosas.

## El orden de una regla

Si el error se divide entre 2ᵖ al dividir h entre 2, es proporcional a hᵖ: error ≈ K·hᵖ. El exponente p es el **orden** de la regla. Con dos tamaños de paso se mide así: p ≈ log₂(error(h)/error(h/2)).

```python
def orden(regla, f, a, b, exacta, n):
    e1 = abs(regla(f, a, b, n) - exacta)
    e2 = abs(regla(f, a, b, 2 * n) - exacta)
    return math.log2(e1 / e2)


print({nombre: round(orden(r, i, 0.0, 1.0, EXACTA, 16), 2) for nombre, r in reglas.items()})  # => {'izquierda': 1.01, 'medio': 2.0, 'trapecio': 2.0, 'simpson': 4.0}
```

Orden 1, 2, 2 y 4. En una gráfica con los dos ejes logarítmicos (como las del capítulo 2 de *Estructuras de datos y algoritmos* para los costes), una ley error = K·hᵖ se convierte en una **recta**: log(error) = log K + p·log h. La pendiente es el orden. Como el número de evaluaciones es proporcional a 1/h, frente a las evaluaciones la pendiente sale con el signo cambiado.

![Gráfica log-log del error absoluto frente al número de evaluaciones de la función, de 1 a 2000 en horizontal y de 10⁻¹⁴ a 1 en vertical, para la carga del RC de referencia. La suma por la izquierda es una recta de pendiente −1 que baja despacio, de casi 10⁻¹ con 2 evaluaciones a unos 2·10⁻⁴ con mil. El punto medio y el trapecio son dos rectas paralelas de pendiente −2, la del trapecio un poco por encima (el doble de error). Simpson es una recta de pendiente −4 que baja hasta 10⁻¹⁰ con 65 evaluaciones. Gauss-Legendre, con puntos sueltos para 1 a 5 nodos, cae todavía más deprisa: con 5 evaluaciones llega a 10⁻¹³.](figures/13-error-loglog.svg "El orden se ve como la pendiente en una gráfica log-log: cuanto más inclinada, menos evaluaciones para el mismo error")

**De dónde sale el orden.** La idea es mirar un solo trozo, de anchura h, y lo que le pasa a la función dentro. Si la función es suave, en un trozo estrecho se parece mucho a una parábola: cerca del centro m del trozo,

f(x) ≈ f(m) + f′(m)·(x − m) + (1/2)·f″(m)·(x − m)²

Es la aproximación lineal del capítulo 8 con un término más, que tiene en cuenta la curvatura. Que esta aproximación es buena, y cuánto se equivoca, es el teorema de Taylor del capítulo 18; aquí se usa como intuición, y la tabla de arriba es la comprobación. Con ella:

- **Suma por la izquierda.** El rectángulo toma f en el extremo izquierdo y se pierde el triángulo que forma la pendiente: un error de (1/2)·f′·h² por trozo. Con n = (b − a)/h trozos, el total es del orden de h²·n = (b − a)·h: **orden 1**.
- **Punto medio.** El término de la pendiente, f′(m)·(x − m), es positivo a un lado del centro y negativo al otro, y se cancela exactamente: lo que el rectángulo sobresale por un lado le falta por el otro. Solo queda la curvatura: la integral de (1/2)·f″·(x − m)² sobre el trozo es f″·h³/24. El total, del orden de h³·n: **orden 2**.
- **Trapecio.** La recta también se ajusta a la pendiente, y también solo falla en la curvatura: la cuenta da −f″·h³/12 por trozo, el doble que el punto medio y con el signo contrario. Una función cóncava hacia arriba (como la exponencial) queda por debajo de su cuerda, así que el trapecio se pasa; el rectángulo del punto medio, que va por la tangente del centro, se queda corto.
- **Simpson.** La parábola se ajusta también a la curvatura, y por simetría también al término cúbico; el primer término que falla es el de cuarto grado: **orden 4**.

Sumando la curvatura de todos los trozos, f″·h sumado sobre los trozos es una suma de Riemann de f″, que se acerca a ∫ f″ = f′(b) − f′(a). Eso da las fórmulas del error con su constante:

punto medio − exacta ≈ −(h²/24)·(f′(b) − f′(a))  y  trapecio − exacta ≈ (h²/12)·(f′(b) − f′(a))

```python
n, h = 16, 1 / 16
d1 = (-i(1.0)) - (-i(0.0))                    # f′(b) − f′(a), con f′ = −f
print(f"{punto_medio(i, 0.0, 1.0, n) - EXACTA:.4e}", f"{-h * h / 24 * d1:.4e}")  # => -5.1436e-05 -5.1442e-05
print(f"{trapecio(i, 0.0, 1.0, n) - EXACTA:.4e}", f"{h * h / 12 * d1:.4e}")  # => 1.0288e-04 1.0288e-04
```

La fórmula predice el error con tres o cuatro cifras. Esto ya no es una cota, sino una **estimación asintótica**: es el término principal del error, y los términos siguientes (con h⁴) son tan pequeños que no se notan. Cuidado con la diferencia: la estimación dice cuánto vale el error cuando h es pequeño; una cota garantizada (que también existe, con el máximo de |f″| en lugar de la diferencia de derivadas) dice cuánto puede valer como mucho para cualquier h.

## Simpson es exacto con cúbicas

La regla de Simpson ajusta parábolas, así que es exacta con polinomios de grado 2: eso era de esperar. Lo sorprendente es que también es exacta con los de **grado 3**:

```python
cubo = lambda x: x ** 3
print(simpson(cubo, 0.0, 2.0, 2), 2 ** 4 / 4)  # => 4.0 4.0
cuarta = lambda x: x ** 4
print(simpson(cuarta, 0.0, 2.0, 2), 2 ** 5 / 5)  # => 6.666666666666666 6.4
```

Con un solo par de trozos, Simpson da exacta la integral de x³ entre 0 y 2, y falla con x⁴. La razón es la simetría: en un par de trozos centrado en m, el término cúbico (x − m)³ es impar respecto del centro, y su integral es cero; la regla, con pesos simétricos (1, 4, 1), también le da cero. Así que la regla y la integral coinciden en ese término «gratis», y por eso Simpson tiene orden 4 y no 3. El mismo argumento de la simetría explica que el punto medio, que solo pretendía acertar con constantes, acierte también con las rectas.

Esa propiedad, **ser exacta con todos los polinomios hasta cierto grado**, es la forma de medir la calidad de una regla: punto medio y trapecio, grado 1; Simpson, grado 3. Y sugiere una pregunta: si se pueden elegir no solo los pesos, sino también **dónde** evaluar la función, ¿hasta qué grado se puede llegar?

## Cuadratura de Gauss-Legendre

Toma el intervalo [−1, 1] y busca una regla de dos puntos, w₁·f(x₁) + w₂·f(x₂), que sea exacta con el mayor grado posible. Hay cuatro incógnitas (dos nodos y dos pesos), así que se pueden imponer cuatro condiciones: exacta con 1, x, x² y x³. Por simetría, prueba con x₂ = −x₁ y w₁ = w₂ = w. Con f = 1, la integral es 2, así que 2w = 2 y w = 1. Con x y x³, los dos lados valen cero por simetría. Con x², la integral es 2/3 y la regla da x₁² + x₁² = 2x₁²: x₁ = 1/√3.

∫₋₁¹ f(x) dx ≈ f(−1/√3) + f(1/√3)

Con **dos** evaluaciones, exacta hasta grado **3**, como Simpson con tres. En general, con n nodos bien elegidos se llega a grado 2n − 1: es la **cuadratura de Gauss-Legendre**, por Carl Friedrich Gauss, que la presentó en 1814. Los nodos son las raíces del polinomio de Legendre de grado n, Pₙ(x), y los pesos salen de una fórmula con su derivada, wₖ = 2/((1 − xₖ²)·Pₙ′(xₖ)²). Por qué precisamente esos polinomios es una historia de polinomios **ortogonales** (parecida a la ortogonalidad de las senoidales del capítulo 12) que no se demuestra aquí; lo que sí se puede hacer es calcularlos y comprobar la promesa.

Los polinomios de Legendre se generan con una recurrencia (P₀ = 1, P₁ = x, k·Pₖ = (2k − 1)·x·Pₖ₋₁ − (k − 1)·Pₖ₋₂), y sus raíces se buscan con el método de Newton del capítulo 8, empezando en una aproximación conocida, cos(π·(k − 1/4)/(n + 1/2)):

```python
def legendre(n, x):
    """Pn(x) y su derivada, con la recurrencia de tres términos."""
    anterior, actual = 1.0, x
    for k in range(2, n + 1):
        anterior, actual = actual, ((2 * k - 1) * x * actual - (k - 1) * anterior) / k
    derivada = n * (x * actual - anterior) / (x * x - 1)
    return actual, derivada


def nodos_pesos(n):
    resultado = []
    for k in range(1, n + 1):
        x = math.cos(math.pi * (k - 0.25) / (n + 0.5))
        for _ in range(50):
            p, dp = legendre(n, x)
            x -= p / dp
        p, dp = legendre(n, x)
        resultado.append((x, 2 / ((1 - x * x) * dp * dp)))
    return resultado


def gauss(f, a, b, n):
    """Cambio lineal de [-1, 1] a [a, b]: x = centro + radio·t, dx = radio·dt."""
    centro, radio = (a + b) / 2, (b - a) / 2
    return radio * sum(w * f(centro + radio * t) for t, w in nodos_pesos(n))


print([(round(x, 6), round(w, 6)) for x, w in nodos_pesos(2)])  # => [(0.57735, 1.0), (-0.57735, 1.0)]
print([(round(x, 6) + 0.0, round(w, 6)) for x, w in nodos_pesos(3)])  # => [(0.774597, 0.555556), (0.0, 0.888889), (-0.774597, 0.555556)]
for n in (2, 3, 4, 5):
    print(n, f"{gauss(i, 0.0, 1.0, n) - EXACTA:+.1e}")
```

```text
2 -7.1e-05
3 -1.5e-07
4 -1.7e-10
5 -1.2e-13
```

Con 5 evaluaciones, trece cifras: Simpson necesitaba 65 para diez. Cada nodo más gana unas tres cifras, porque el error de Gauss baja más deprisa que cualquier potencia de h cuando la función es muy suave (como la exponencial). En la gráfica log-log, sus puntos caen en picado.

¿Por qué no se usa siempre Gauss? Por tres razones prácticas:

- Los nodos son **irracionales** y cambian con n: al pasar de 4 a 5 nodos no se aprovecha ninguna evaluación anterior. Con el trapecio, al dividir h entre 2 se reutilizan todos los puntos.
- Necesita poder evaluar la función **donde quiera**. Con medidas tomadas a intervalos fijos (un registrador, un osciloscopio) no se puede: hay que usar trapecio o Simpson con los puntos que hay.
- Su gran precisión depende de que la función sea **suave** en todo el intervalo; con una esquina o un salto pierde la ventaja, como las demás.

Las bibliotecas serias (la clásica QUADPACK, de los años ochenta, que está detrás de muchas funciones de integración de otros lenguajes) usan parejas de reglas de Gauss y de Kronrod que comparten nodos, para tener a la vez una estimación y una medida de su error.

## Cuando la función no es suave

Todo lo anterior suponía que la función tiene derivadas tranquilas en todo el intervalo: la cancelación del punto medio necesita f′, la del trapecio f″, la de Simpson f⁽⁴⁾. Si una derivada explota, la regla pierde su orden. Con un **salto** de la propia función es peor: el trozo que lo contiene se equivoca en una cantidad proporcional a su anchura, así que el error de cualquier regla queda del orden de h (y sube y baja según dónde caiga el salto dentro del trozo). Prueba con ∫₀¹ √x dx = 2/3: √x es continua, pero su derivada, 1/(2√x), explota en 0.

```python
print({nombre: round(orden(r, math.sqrt, 0.0, 1.0, 2 / 3, 16), 2) for nombre, r in reglas.items()})  # => {'izquierda': 1.04, 'medio': 1.46, 'trapecio': 1.48, 'simpson': 1.5}
```

Todas se hunden hacia orden 1,5, y Simpson ya no es mejor que el trapecio. La razón es que casi todo el error se concentra en el primer trozo, donde la función no se parece a una parábola (tiene pendiente vertical en 0), y ese trozo aporta un error proporcional a h^1,5 haga lo que haga la regla en los demás. Los remedios son dos: quitar la singularidad con un cambio de variable (x = u², capítulo 12, convierte ∫₀¹ √x dx en ∫₀¹ 2u² du, que Simpson da exacta) o usar trozos más estrechos solo donde hacen falta, que es lo que hace un integrador **adaptativo** (capítulo 16).

El caso contrario también existe, y sorprende: **una función periódica integrada en un periodo entero**. Ahí, en la fórmula del error del trapecio, f′(b) − f′(a) = 0, y lo mismo pasa con todos los términos siguientes: el error baja más deprisa que cualquier potencia de h. Mira ∫₀^(2π) e^(cos x) dx, una integral que aparece en la distribución de von Mises (la campana de Gauss de los ángulos) y no tiene primitiva elemental. Su valor es 2π·I₀(1), donde I₀ es una función de Bessel que se calcula con la serie Σ 1/(4ᵏ·(k!)²) (las series son la parte IV):

```python
exacta_periodica = 2 * math.pi * sum(1 / (4 ** k * math.factorial(k) ** 2) for k in range(20))
f_periodica = lambda x: math.exp(math.cos(x))
for n in (4, 8, 16):
    print(n, f"{abs(trapecio(f_periodica, 0.0, 2 * math.pi, n) - exacta_periodica):.0e}")
```

```text
4 3e-02
8 1e-06
16 2e-15
```

Con 16 trozos, el trapecio llega al límite de la coma flotante. Por eso el capítulo 12 conseguía nueve cifras con 1000 trozos al integrar productos de senos en un periodo, y por eso la transformada discreta de Fourier (capítulo 5 de *Señales y control*), que es literalmente un trapecio sobre un periodo, funciona tan bien.

## Truncamiento y redondeo

Si con más trozos el error baja, ¿por qué no usar un millón? Por dos motivos. El primero es el coste. El segundo es que el error que has medido hasta ahora es el de **truncamiento** (el de cambiar la integral por una suma finita), y hay otro, el de **redondeo**: cada evaluación y cada suma en coma flotante se equivoca en torno a 10⁻¹⁶ relativo (capítulo 3 de *Cómo funciona un ordenador*). Con n trozos, esos errores se acumulan.

El error de truncamiento de Simpson tiene una fórmula como las de antes, −(h⁴/180)·(f‴(b) − f‴(a)), que con 64 trozos da los 1,05·10⁻¹⁰ de la tabla. Compara lo que predice con lo que sale al seguir aumentando n:

```python
d3 = (-i(1.0)) - (-i(0.0))                    # f‴(b) − f‴(a), con f‴ = −f
for n in (10 ** 2, 10 ** 3, 10 ** 4, 10 ** 5):
    h = 1 / n
    real = abs(simpson(i, 0.0, 1.0, n) - EXACTA)
    print(n, f"{h ** 4 / 180 * d3:.0e}", real < 1e-14)
```

```text
100 2e-11 False
1000 2e-15 True
10000 2e-19 True
100000 2e-23 True
```

A partir de unos mil trozos, la fórmula promete errores de 10⁻¹⁹ o 10⁻²³, pero un `float` cerca de 0,316 no puede distinguir números que se diferencien en menos de unos 5·10⁻¹⁷ (su ulp, capítulo 3 de *Cómo funciona un ordenador*). El error real se queda en el nivel del redondeo, en torno a 10⁻¹⁶, y ya no sigue la ley h⁴: sube o baja según cómo caigan los redondeos de cada suma. Añadir trozos solo añade coste. El paso óptimo es el que equilibra los dos errores, igual que en la derivada numérica del capítulo 5. La diferencia es que en la integral el redondeo crece despacio (las sumas tienden a compensar sus errores), mientras que en la derivada explota al dividir entre h; por eso integrar numéricamente es mucho más agradecido que derivar. Si hiciera falta sumar millones de términos con todas las cifras, la suma compensada de Kahan (capítulo 17) o `math.fsum` reducen el redondeo de la suma.

## Extrapolación de Richardson

La fórmula del error del trapecio dice algo muy útil: el error es casi exactamente K·h², con una K que no depende de h. Si conoces el resultado con dos pasos,

T(h) ≈ I + K·h²  y  T(h/2) ≈ I + K·h²/4

tienes dos ecuaciones con dos incógnitas, I y K. Multiplica la segunda por 4, réstale la primera y despeja:

I ≈ (4·T(h/2) − T(h))/3

Es la **extrapolación de Richardson** (por Lewis Fry Richardson, que la usó en un artículo de 1911 y la formuló en general en 1927): combinar dos resultados con distinto paso para eliminar el término principal del error. Con el trapecio, el resultado es exactamente la regla de Simpson:

```python
for n in (4, 16):
    combinado = (4 * trapecio(i, 0.0, 1.0, 2 * n) - trapecio(i, 0.0, 1.0, n)) / 3
    print(n, abs(combinado - simpson(i, 0.0, 1.0, 2 * n)) < 1e-15)
```

```text
4 True
16 True
```

Simpson es «el trapecio extrapolado». La receta vale para cualquier aproximación A(h) con un error de orden p conocido: (2ᵖ·A(h/2) − A(h))/(2ᵖ − 1). Sirve igual para la derivada centrada del capítulo 5, que tiene orden 2.

Y da algo todavía más valioso: **una estimación del error sin conocer la respuesta**. De las dos ecuaciones, T(h) − T(h/2) ≈ (3/4)·K·h² = 3·(error de T(h/2)). Así que el error de T(h/2) es aproximadamente (T(h/2) − T(h))/3:

```python
t8, t16 = trapecio(i, 0.0, 1.0, 8), trapecio(i, 0.0, 1.0, 16)
print(f"{(t16 - t8) / 3:.3e}", f"{EXACTA - t16:.3e}")  # => -1.029e-04 -1.029e-04
```

La estimación, hecha solo con los dos resultados numéricos, coincide con el error real en cuatro cifras. Esto es lo que permite a un programa decidir por sí solo cuándo ha terminado («el error estimado ya es menor que la tolerancia») o dónde hacen falta más puntos («en este tramo, la estimación es grande»): es la base del integrador adaptativo del capítulo 16. La condición, como siempre, es la hipótesis: que el error se comporte de verdad como K·hᵖ, lo que exige una función suave y un h suficientemente pequeño.

## Romberg: extrapolar una y otra vez

Si la fórmula del error del trapecio fuera solo K·h², una extrapolación lo eliminaría del todo. No lo es: hay términos con h⁴, h⁶, h⁸… Pero, para una función suave, **solo potencias pares** (es la fórmula de Euler-Maclaurin, que no se demuestra aquí). Así que se puede extrapolar otra vez: Simpson, con error ≈ K₂·h⁴, combinado consigo mismo con paso h/2, elimina el h⁴ con el factor 16 en vez de 4. Y otra, con 64. Ordenado en un triángulo, es el **método de Romberg** (Werner Romberg, 1955):

- La primera columna son trapecios con 1, 2, 4, 8… trozos. Al duplicar los trozos se reutilizan todos los puntos anteriores, así que cada fila solo cuesta las evaluaciones nuevas.
- Cada columna siguiente combina dos elementos de la anterior: R[k][j] = R[k][j−1] + (R[k][j−1] − R[k−1][j−1])/(4ʲ − 1).

```python
def romberg(f, a, b, filas):
    tabla = [[trapecio(f, a, b, 1)]]
    for k in range(1, filas):
        fila = [trapecio(f, a, b, 2 ** k)]
        for j in range(1, k + 1):
            fila.append(fila[j - 1] + (fila[j - 1] - tabla[k - 1][j - 1]) / (4 ** j - 1))
        tabla.append(fila)
    return tabla


for fila in romberg(i, 0.0, 1.0, 5):
    print(" ".join(f"{valor - EXACTA:+.0e}" for valor in fila))
```

```text
+3e-02
+7e-03 +1e-04
+2e-03 +7e-06 +2e-07
+4e-04 +4e-07 +3e-09 +6e-11
+1e-04 +3e-08 +4e-11 +2e-13 +6e-15
```

Cada columna gana orden: la primera baja con h², la segunda (Simpson) con h⁴, la tercera con h⁶… En la esquina, con 17 evaluaciones de la función (las del trapecio de 16 trozos), el error es de 6·10⁻¹⁵: catorce cifras. (Para la carga del condensador; con funciones menos suaves, menos.)

Romberg hereda la hipótesis de Richardson, y con la √x se ve lo que pasa cuando no se cumple:

```python
for fila in romberg(math.sqrt, 0.0, 1.0, 5)[-2:]:
    print(" ".join(f"{valor - 2 / 3:+.0e}" for valor in fila))
```

```text
-9e-03 -4e-03 -3e-03 -3e-03
-3e-03 -1e-03 -1e-03 -1e-03 -1e-03
```

Las columnas extrapoladas no mejoran casi nada: el error de √x no tiene la forma K·h² + K₂·h⁴ + … (tiene un término en h^1,5, que la extrapolación no sabe quitar), y las combinaciones no eliminan nada. Romberg es excelente con funciones suaves en intervalos finitos, y casi inútil fuera de ahí. Un buen programa comprueba que la extrapolación converge de verdad antes de fiarse de ella.

## Con el ordenador: integrar medidas

Un registrador mide la corriente de carga del RC de referencia cada 100 ms durante 5 s: 51 muestras. La carga es la integral de las muestras, y con medidas no hay elección de nodos: Gauss queda descartado, y Romberg pide 2ᵏ + 1 muestras exactas. Quedan el trapecio y Simpson (51 muestras son 50 trozos, un número par). Pero una medida real no es el valor exacto: pasa por un convertidor analógico-digital (capítulo 16 de *Electrónica digital y microcontroladores*) que la **redondea** a su paso de cuantificación. Supón un fondo de escala de 1 mA y compara las dos reglas con muestras exactas, con un ADC de 12 bits y con uno de 8:

```python
def trapecio_muestras(y, h):
    return h * (sum(y) - (y[0] + y[-1]) / 2)


def simpson_muestras(y, h):
    """len(y) tiene que ser impar (un número par de trozos)."""
    return h / 3 * (y[0] + y[-1] + 4 * sum(y[1:-1:2]) + 2 * sum(y[2:-1:2]))


PERIODO = 0.1                                       # s entre muestras
CARGA_5S = 0.5 * (1 - math.exp(-5))                 # mC, con la regla de Barrow
limpias = [i(k * PERIODO) for k in range(51)]
for bits in (None, 12, 8):
    if bits is None:
        y = limpias
    else:
        paso = 1.0 / 2 ** bits                      # mA por cuenta del ADC
        y = [round(v / paso) * paso for v in limpias]
    print(bits, f"{trapecio_muestras(y, PERIODO) - CARGA_5S:+.1e}", f"{simpson_muestras(y, PERIODO) - CARGA_5S:+.1e}")
```

```text
None +4.1e-04 +2.8e-07
12 +4.6e-04 +4.9e-05
8 +2.0e-03 +1.9e-03
```

Con muestras exactas, Simpson es mil quinientas veces mejor que el trapecio. Con el ADC de 12 bits, Simpson empeora cien veces y el trapecio casi no cambia: el error de Simpson ya no es su truncamiento, sino el **redondeo del convertidor**, que ninguna regla puede quitar. Con 8 bits, las dos reglas dan lo mismo, porque las dos están dominadas por la cuantificación (aquí sesgada: la cola de la exponencial, por debajo de medio paso, se redondea a cero o a un paso entero de forma sistemática).

La moraleja es la del capítulo 5 con la derivada: **el error total es el mayor de los errores**, y no tiene sentido pagar una regla de orden alto si los datos no tienen esas cifras. Antes de elegir la regla, estima el error de los datos (la resolución del ADC, el ruido, la incertidumbre del sensor) y elige la regla más sencilla cuyo truncamiento quede por debajo. Con este registrador, Simpson con 12 bits está bien equilibrado: su truncamiento (3·10⁻⁷) queda muy por debajo del error de los datos (5·10⁻⁵), así que medir más deprisa no mejoraría nada y un ADC mejor sí.

## Resumen

- La integración numérica se mide por el **error frente al número de evaluaciones** de la función.
- **Punto medio** y **trapecio** son de orden 2 (error ∝ h²) y exactos con rectas; el trapecio tiene el doble de error con el signo contrario. **Simpson** es de orden 4 y exacto con cúbicas, gracias a la simetría.
- El **orden** se mide con log₂(error(h)/error(h/2)), y se ve como la pendiente en una gráfica log-log. Sale de la curvatura dentro de cada trozo: punto medio − exacta ≈ −(h²/24)·(f′(b) − f′(a)).
- **Gauss-Legendre** elige nodos y pesos: con n nodos es exacta hasta grado 2n − 1, y con funciones suaves gana unas tres cifras por nodo. No reutiliza puntos ni sirve con medidas a intervalos fijos.
- Las reglas pierden su orden si una derivada explota (√x en 0). El trapecio en un periodo entero de una función periódica suave converge más deprisa que cualquier potencia de h.
- Con muchos trozos, el **redondeo** de la coma flotante pone un suelo al error; en la integral crece despacio, al contrario que en la derivada.
- **Richardson**: combinar dos pasos elimina el término principal del error, (2ᵖ·A(h/2) − A(h))/(2ᵖ − 1), y su diferencia **estima el error** sin conocer la respuesta. **Romberg** lo repite en un triángulo; necesita una función suave.
- Con medidas, el error de los datos (cuantificación, ruido) acaba dominando: elige la regla más sencilla cuyo truncamiento quede por debajo.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Explica sin cuentas por qué el trapecio y el punto medio cometen errores de signo contrario en una función cóncava hacia arriba, y por qué (2·punto medio + trapecio)/3 debería ser mucho mejor que los dos. Comprueba que esa combinación es Simpson.</summary>

En una función cóncava hacia arriba (con f″ > 0, como la exponencial), la cuerda que une dos puntos de la curva queda **por encima** de ella: el trapecio se pasa. Y la tangente en el centro queda **por debajo**: el rectángulo del punto medio, que tiene la misma área que el trapecio limitado por esa tangente (la tangente sube por un lado lo que baja por el otro), se queda corto. Los errores, −f″·h³/24 y +f″·h³/12 por trozo, son de signo contrario, y el del trapecio es el doble. Así que 2·(punto medio) + 1·(trapecio) cancela los dos términos de curvatura: 2·(−1/24) + 1·(1/12) = 0. Dividir entre 3 conserva la integral (2 + 1 = 3).

La combinación de un punto medio con n trozos y un trapecio con n trozos usa los extremos y los centros de cada trozo, que son los puntos de un Simpson con 2n trozos, con pesos (h/6)·(1, 4, 1) por trozo:

```python
for n in (3, 10):
    combinacion = (2 * punto_medio(i, 0.0, 1.0, n) + trapecio(i, 0.0, 1.0, n)) / 3
    print(n, abs(combinacion - simpson(i, 0.0, 1.0, 2 * n)) < 1e-15)
```

```text
3 True
10 True
```

Es otra forma de ver por qué Simpson tiene orden 4: está construido para que el término de curvatura se cancele.
</details>

<details class="ej" markdown="1">
<summary>2. La regla de Gauss-Legendre de 3 nodos tiene nodos 0 y ±√(3/5), con pesos 8/9 y 5/9. Comprueba que integra exactamente en [−1, 1] los polinomios 1, x, x², …, x⁵ y que falla con x⁶. ¿Coincide con los nodos que da `nodos_pesos(3)`?</summary>

La integral exacta de xᵏ en [−1, 1] es 0 si k es impar y 2/(k + 1) si es par.

```python
nodos3 = [(-math.sqrt(3 / 5), 5 / 9), (0.0, 8 / 9), (math.sqrt(3 / 5), 5 / 9)]
for k in range(7):
    regla = sum(w * x ** k for x, w in nodos3)
    exacta = 0.0 if k % 2 else 2 / (k + 1)
    print(k, abs(regla - exacta) < 1e-15, round(regla, 6) + 0.0, round(exacta, 6))
print(abs(math.sqrt(3 / 5) - nodos_pesos(3)[0][0]) < 1e-15)  # => True
```

```text
0 True 2.0 2.0
1 True 0.0 0.0
2 True 0.666667 0.666667
3 True 0.0 0.0
4 True 0.4 0.4
5 True 0.0 0.0
6 False 0.24 0.285714
```

Exacta hasta grado 5 = 2·3 − 1, como prometía la teoría, y falla con x⁶. Los nodos coinciden con las raíces de P₃(x) = (5x³ − 3x)/2, que son 0 y ±√(3/5): son los que encuentra el método de Newton. Con solo tres evaluaciones, la regla acierta con seis coeficientes de un polinomio; Simpson, con las mismas tres, acierta con cuatro.
</details>

<details class="ej" markdown="1">
<summary>3. Caso real: la función error erf(x) = (2/√π)·∫₀ˣ e^(−t²) dt da la probabilidad de que el ruido gaussiano de un circuito se quede dentro de un margen. Calcula erf(2) con Romberg y con Gauss-Legendre, y di cuántas evaluaciones necesita cada uno para un error menor que 10⁻¹² frente a `math.erf`.</summary>

La campana es muy suave en [0, 2], así que las dos reglas de alto orden deberían brillar.

```python
campana = lambda t: 2 / math.sqrt(math.pi) * math.exp(-t * t)
objetivo = math.erf(2.0)
for filas in range(1, 9):
    if abs(romberg(campana, 0.0, 2.0, filas)[-1][-1] - objetivo) < 1e-12:
        print("Romberg:", 2 ** (filas - 1) + 1, "evaluaciones")
        break
for n in range(1, 30):
    if abs(gauss(campana, 0.0, 2.0, n) - objetivo) < 1e-12:
        print("Gauss:", n, "evaluaciones")
        break
```

```text
Romberg: 65 evaluaciones
Gauss: 10 evaluaciones
```

Romberg necesita 7 filas: el trapecio con 64 trozos, 65 evaluaciones. Gauss, 10 nodos. Los dos son enormemente mejores que el punto medio, que para 10⁻¹² necesitaría del orden de cien mil evaluaciones. Gauss gana en número de evaluaciones, pero Romberg tiene una ventaja que este ejercicio esconde: cada fila reutiliza las anteriores y la diferencia entre dos filas **estima el error**, mientras que con Gauss, para saber si 10 nodos bastan, has tenido que comparar con `math.erf`, que en un problema real no tendrías. Es la razón por la que los integradores prácticos (el del capítulo 16, QUADPACK) combinan una regla precisa con una estimación de su error.
</details>
