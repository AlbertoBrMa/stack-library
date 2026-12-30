# Proyecto: un motor de Monte Carlo

El capítulo 23 de *Cálculo* presentó el método de Monte Carlo como una forma de integrar sorteando: la integral de f sobre una región es su volumen por el valor medio de f, y la media de f en N puntos al azar estima ese valor medio con un error que baja como 1/√N, sin importar la dimensión. El capítulo 6 de *Fiabilidad y reparación* lo usó para las tolerancias de un circuito, y el 11 de ese libro comparó sus predicciones con piezas reales. En los dos casos, el Monte Carlo era **directo**: sortear piezas, calcular, contar. Funciona, pero tiene dos debilidades que este libro ya ha señalado: el 1/√N es lento (capítulo 10), y los sucesos raros casi nunca salen en el sorteo (el divisor del capítulo 9, con tolerancias normales, se sale de su peor caso unas dos veces cada cien mil divisores, y contarlo con un sorteo directo exige millones de simulaciones).

En este proyecto vas a construir un pequeño motor de Monte Carlo que ataca las dos: un **estimador con su error**, la **integración** en varias dimensiones, tres técnicas de **reducción de varianza** (variables **antitéticas**, variables **de control** y **muestreo por importancia**) con la mejora medida, y el **cuasi Monte Carlo** con la secuencia de **Halton**, que cambia el azar por puntos repartidos con cuidado. Repasa los capítulos 7 (esperanza y varianza), 8 (covarianza y correlación), 9 (la varianza de una suma, el divisor de referencia) y 10 (la ley de los grandes números y el teorema central del límite), y el capítulo 23 de *Cálculo*.

!!! nota "Cómo hacer este proyecto"
    Hazlo **sin IA**. Cada etapa tiene pistas plegadas: ábrelas solo si te atascas más de 15 minutos. La solución completa está al final, también plegada. Puedes preguntar dudas de conceptos con el botón de cada sección, pero escribe tú el código. Solo necesitas la biblioteca estándar (`math`, `random`, `statistics` para contrastar).

## Qué vas a construir

Siete funciones. Todas las que sortean reciben el generador `azar` (un `random.Random` con semilla) y devuelven la estimación con su **error típico**, la desviación típica estimada del resultado:

```py
import math
import random

azar = random.Random(2026)
estimar(lambda a: 4.0 * (a.random() ** 2 + a.random() ** 2 <= 1), 100_000, azar)
# (3.14…, 0.0052…)                  π con su error típico
integrar(lambda x: x[0] * x[1], [(0, 2), (0, 1)], 50_000, azar)
# (1.00…, 0.005…)                   ∫∫ x·y en [0, 2] × [0, 1] = 1
antiteticas(f, 5, 100_000, azar)    # la misma integral que con estimar, con menos error
con_control(muestra, 0.0, 100_000, azar)   # muestra devuelve (y, c) con E[c] = 0 conocida
importancia(sorteo_q, log_razon, g, 20_000, azar)   # P(fallo) del orden de 10⁻⁵ con un 2 % de error
halton(5, 3)                        # 0.777… = 7/9
cuasi(f, 5, 4096)                   # la integral con puntos de Halton, sin error típico
```

- `estimar(muestra, n, azar) -> (media, error)`: llama n veces a `muestra(azar)` y devuelve la media de los valores y su error típico s/√n, con s la desviación típica muestral (con n − 1).
- `integrar(f, caja, n, azar) -> (valor, error)`: integral de f sobre la caja (una lista de intervalos (a, b), uno por dimensión) con n puntos uniformes; `f` recibe una lista de coordenadas.
- `antiteticas(f, d, n, azar) -> (media, error)`: integral de f sobre el cubo unidad [0, 1]ᵈ con n evaluaciones de f, en n/2 parejas (**u**, **1** − **u**).
- `con_control(muestra, media_control, n, azar) -> (media, error)`: `muestra(azar)` devuelve una pareja (y, c), y se conoce exactamente E[c]; estima E[y] con la variable de control c y el coeficiente óptimo estimado con los mismos datos.
- `importancia(sorteo, log_razon, g, n, azar) -> (media, error)`: estima E_p[g(X)] sorteando X con `sorteo(azar)` de otra distribución q, y pesando cada valor con p(x)/q(x) = e^(log_razon(x)).
- `halton(k, base) -> float`: el k-ésimo elemento de la secuencia de van der Corput en esa base (el inverso radical de k).
- `cuasi(f, d, n) -> float`: integral de f sobre [0, 1]ᵈ con los n primeros puntos de Halton (k = 1…n), con las bases 2, 3, 5, 7, 11…

## Las pruebas

Cópialas a tu archivo y llama a `comprobar(estimar, integrar, antiteticas, con_control, importancia, halton, cuasi)` cuando creas que tienes una etapa terminada. Van en orden: hasta que no tengas una función, pasa otra cualquiera en su lugar y las pruebas fallarán al llegar a ella.

```python
import math
import random
from statistics import NormalDist


def comprobar(estimar, integrar, antiteticas, con_control, importancia, halton, cuasi):
    def dentro(estimacion, exacto, k=4):
        media, error = estimacion
        return abs(media - exacto) <= k * error

    def gauss5(u):
        return math.exp(-sum(x * x for x in u))

    exacta5 = (math.sqrt(math.pi) / 2 * math.erf(1)) ** 5

    # Etapa 1: el estimador y su error
    azar = random.Random(2026)
    pi = estimar(lambda a: 4.0 * (a.random() ** 2 + a.random() ** 2 <= 1), 100_000, azar)
    assert dentro(pi, math.pi) and 0.0045 < pi[1] < 0.0060, pi
    pocos = estimar(lambda a: 4.0 * (a.random() ** 2 + a.random() ** 2 <= 1), 1_000, azar)
    assert 7 < pocos[1] / pi[1] < 13, "con cien veces más puntos, el error baja unas diez veces"
    assert estimar(lambda a: 1e9 + 0.25, 1000, azar) == (1e9 + 0.25, 0.0), "valores constantes y grandes"

    # Etapa 2: integrar en varias dimensiones
    caja = integrar(lambda x: x[0] * x[1], [(0, 2), (0, 1)], 50_000, azar)
    assert dentro(caja, 1.0), caja
    cinco = integrar(gauss5, [(0, 1)] * 5, 100_000, azar)
    assert dentro(cinco, exacta5) and cinco[1] < 6e-4, cinco

    # Etapa 3: variables antitéticas
    anti = antiteticas(gauss5, 5, 100_000, azar)
    assert dentro(anti, exacta5) and (cinco[1] / anti[1]) ** 2 > 2.5, anti
    simetrica = lambda u: (u[0] - 0.5) ** 2
    directa = integrar(simetrica, [(0, 1)], 100_000, azar)
    assert (directa[1] / antiteticas(simetrica, 1, 100_000, azar)[1]) ** 2 < 0.7, "con f simétrica empeora"

    # Etapa 4: variables de control
    frecuencia = 2.5 * math.log(1.5)                    # E[1/(1 + u)] con u uniforme en ±0,2

    def rc(a):
        u = a.uniform(-0.2, 0.2)
        return 1 / (1 + u), u

    controlada = con_control(rc, 0.0, 100_000, azar)
    sin_control = estimar(lambda a: rc(a)[0], 100_000, azar)
    assert dentro(controlada, frecuencia) and (sin_control[1] / controlada[1]) ** 2 > 30, controlada

    # Etapa 5: muestreo por importancia
    normal = NormalDist()
    cola = importancia(lambda a: a.gauss(0, 1), lambda x: 0.0, lambda x: float(x > 1), 50_000, azar)
    assert dentro(cola, 1 - normal.cdf(1)), "con q = p es un Monte Carlo normal"
    desplazada = importancia(lambda a: a.gauss(4, 1), lambda x: 8 - 4 * x, lambda x: float(x > 4), 20_000, azar)
    assert dentro(desplazada, 1 - normal.cdf(4)) and desplazada[1] < 0.03 * desplazada[0], desplazada

    # Etapa 6: cuasi Monte Carlo con Halton
    assert [halton(k, 2) for k in range(1, 8)] == [0.5, 0.25, 0.75, 0.125, 0.625, 0.375, 0.875]
    assert abs(halton(5, 3) - 7 / 9) < 1e-15 and abs(halton(1, 3) - 1 / 3) < 1e-15
    errores = [abs(cuasi(gauss5, 5, n) - exacta5) for n in (1024, 16_384)]
    assert errores[1] < 4e-4 and errores[1] < errores[0] / 6, errores
    return "todas las pruebas superadas"
```

## Etapa 1: el estimador y su error

Un resultado de Monte Carlo sin su error no vale nada: «π ≈ 3,1421» no dice si la cuarta cifra es fiable. Por el capítulo 9, la media de n valores independientes con desviación típica σ tiene desviación típica σ/√n; no conoces σ, pero la desviación típica **muestral** de los propios valores la estima. Por el teorema central del límite (capítulo 10), con n grande la media es casi normal, y «media ± 2 errores típicos» contiene el valor verdadero en un 95 % de los casos (el capítulo 13 lo convertirá en un intervalo de confianza con todas las de la ley). Las pruebas aceptan diferencias de hasta 4 errores típicos, que con una normal solo se superan seis veces de cada cien mil.

`estimar` es la pieza sobre la que se construye todo lo demás: las otras funciones fabrican la función `muestra` adecuada y se la pasan.

<details class="ej" markdown="1">
<summary>Pista: la tercera prueba de la etapa</summary>

Con valores constantes, la desviación típica es cero y el error típico tiene que salir exactamente 0,0. Si calculas la varianza con la fórmula corta, E[X²] − x̄², con valores de 10⁹ los cuadrados valen 10¹⁸ y la resta pierde todas las cifras (capítulo 7): puede salir un número negativo minúsculo y `math.sqrt` falla, o un error típico absurdo. Resta primero la media (dos pasadas, guardando los valores) o usa el algoritmo de Welford, que actualiza la media y la suma de cuadrados de las desviaciones de una en una.
</details>

<details class="ej" markdown="1">
<summary>Pista: n − 1 y n</summary>

El error típico es s/√n, con s² = Σ(xᵢ − x̄)²/(n − 1). El n − 1 corrige que x̄ se ha calculado con los mismos datos (el capítulo 12 lo demuestra); con n = 100 000, la diferencia es invisible, pero con n = 10 no. Dividir entre n − 1 exige n ≥ 2: decide qué hacer si te piden una sola muestra.
</details>

## Etapa 2: integrar en varias dimensiones

Para integrar f sobre una caja de volumen V, sortea puntos uniformes en ella: la integral es V·E[f(**X**)], y su error, V veces el error típico de la media de f. La prueba de cinco dimensiones es la de *Cálculo* 23, ∫ e^(−(x₁² + … + x₅²)) sobre [0, 1]⁵, cuyo valor exacto es ((√π/2)·erf 1)⁵ ≈ 0,2324 porque la función se factoriza en cinco integrales iguales. Esa integral sirve de banco de pruebas en todo el proyecto: es suave y su valor exacto se conoce.

<details class="ej" markdown="1">
<summary>Pista: reutilizar estimar</summary>

`integrar` no necesita un bucle propio: construye una función `muestra(azar)` que sortee un punto en la caja (una coordenada `azar.uniform(a, b)` por cada intervalo) y devuelva V·f(punto). La media de esos valores es la integral y su error típico, el de la integral. Así el error sale escalado sin hacer nada más.
</details>

## Etapa 3: variables antitéticas

Las tres etapas siguientes reducen el error **sin** aumentar el número de evaluaciones de f, cambiando lo que se promedia. La primera idea es sencilla: si **u** es un punto uniforme en el cubo unidad, **1** − **u** también lo es, y si f es **monótona** en cada coordenada, f(**u**) y f(**1** − **u**) tienden a ir en sentidos contrarios: cuando una sale alta, la otra baja. Su media, (f(**u**) + f(**1** − **u**))/2, tiene la misma esperanza y, por la varianza de una suma (capítulo 9),

Var((Y₁ + Y₂)/2) = (Var(Y₁) + Var(Y₂) + 2·Cov(Y₁, Y₂))/4 = σ²·(1 + ρ)/2

Con correlación negativa (ρ < 0) entre las dos evaluaciones, cada pareja vale más que dos evaluaciones independientes, que darían σ²/2. Con n evaluaciones haces n/2 parejas, y la varianza del resultado es σ²·(1 + ρ)/n en lugar de σ²/n. La prueba exige que la varianza baje al menos a la mitad (una «mejora de 2,5 veces») para la integral de la etapa 2, y comprueba el aviso: si f es **simétrica** respecto al centro del cubo, como (u − 1/2)², entonces f(**1** − **u**) = f(**u**), ρ = 1, y las parejas son evaluaciones repetidas: la varianza **se duplica**.

<details class="ej" markdown="1">
<summary>Pista: qué se pasa a estimar</summary>

La unidad de muestreo es la **pareja**: una función que sortea **u**, evalúa f en **u** y en **1** − **u** y devuelve la media de las dos. Estima con n/2 de esas muestras; el error típico que devuelve `estimar` ya tiene en cuenta la correlación, porque las parejas sí son independientes entre sí. No calcules el error tratando las n evaluaciones como independientes: no lo son, y es justo el error que se comete al revisar código de Monte Carlo con variables antitéticas.
</details>

## Etapa 4: variables de control

Si junto a Y puedes calcular otra variable C muy correlacionada con ella **cuya media conoces exactamente**, cada muestra te dice cuánto se ha desviado C de su media, y puedes corregir Y en consecuencia. La variable corregida

Z = Y − β·(C − E[C])

tiene la misma esperanza que Y para cualquier β, y varianza Var(Y) − 2β·Cov(Y, C) + β²·Var(C), una parábola en β cuyo mínimo está en β* = Cov(Y, C)/Var(C). Con ese β, Var(Z) = Var(Y)·(1 − ρ²): con una correlación de 0,99, la varianza baja cincuenta veces. Es el coeficiente de una recta de regresión (capítulo 8, la condicionada de la normal bivariante, y capítulo 15): restas a Y la parte que «explica» C.

La prueba usa la frecuencia de corte de un filtro RC con un condensador al ±20 % (capítulo 9): Y = 1/(1 + u), con u uniforme en [−0,2; 0,2], y la propia desviación del condensador, C = u, como control, con E[u] = 0. Su media exacta es 2,5·ln 1,5. La aproximación lineal de 1/(1 + u) es 1 − u, así que Y y u están casi perfectamente correlacionadas (negativamente), y el control quita casi toda la varianza: queda solo la parte curva, la que el método delta no veía. Es el patrón general de las variables de control en ingeniería: la aproximación lineal (de la que sabes calcular todo) como control de la simulación no lineal.

<details class="ej" markdown="1">
<summary>Pista: β con los mismos datos</summary>

No conoces Cov(Y, C) ni Var(C) exactos: estímalos con las mismas n parejas, calcula β, y luego calcula Z para cada pareja y aplícale media y error típico. Usar los mismos datos para estimar β introduce un sesgo del orden de 1/n, despreciable con n grande; si quieres evitarlo del todo, estima β con una tanda piloto aparte. Como necesitas pasar dos veces por los datos (una para β, otra para Z), guarda las parejas en listas.
</details>

## Etapa 5: muestreo por importancia

Con las técnicas anteriores, el problema de los **sucesos raros** sigue igual. Si la probabilidad buscada es p = 2·10⁻⁵, un Monte Carlo directo con N muestras tiene un error relativo de √(p(1 − p)/N)/p ≈ 1/√(N·p) (capítulo 9): para un 10 % de error hacen falta N = 100/p = cinco millones de muestras, y la mayoría de ellas no aporta nada, porque caen lejos del suceso.

El **muestreo por importancia** sortea de otra distribución q que caiga a menudo donde importa, y corrige el sesgo con un peso. Para X con densidad p,

E_p[g(X)] = ∫ g(x)·p(x) dx = ∫ g(x)·(p(x)/q(x))·q(x) dx = E_q[g(X)·w(X)],  con w(x) = p(x)/q(x)

Así que basta con sortear X de q y promediar g(X)·w(X). La identidad vale para cualquier q que no se anule donde g·p no se anula; la elección de q decide la varianza. La mejor q posible es proporcional a |g|·p: para una probabilidad (g es una indicadora), la densidad p restringida al suceso. No se puede usar tal cual (para normalizarla habría que conocer la probabilidad buscada), pero indica la receta: **desplazar** la distribución hacia la parte del suceso donde p es más grande.

Los pesos se pasan en logaritmos, `log_razon(x) = ln p(x) − ln q(x)`, porque los cocientes de densidades en las colas son números como 10⁻³⁰⁰ que se salen de la coma flotante, y sus logaritmos, no. La prueba estima P(Z > 4) para una normal estándar, 3,2·10⁻⁵, sorteando de una normal centrada en 4: la mitad de las muestras caen en el suceso, y el peso de cada una es e^(−x²/2)/e^(−(x−4)²/2) = e^(8 − 4x). Con 20 000 muestras, el error relativo baja del 3 %, cuando un sorteo directo con las mismas muestras vería, de media, menos de una.

<details class="ej" markdown="1">
<summary>Pista: por qué desplazar al punto más probable del fallo</summary>

En la cola de una normal, la probabilidad se concentra muy cerca del borde del suceso: P(Z > 4) es 3,2·10⁻⁵, y P(Z > 5), 2,9·10⁻⁷, cien veces menos. Casi todas las veces que Z pasa de 4, pasa por poco. Centrar q en el punto del suceso donde p es máxima (aquí, x = 4) pone la mitad de las muestras dentro y hace que todas pesen parecido. Si la desplazas demasiado (a x = 8), casi todas caen dentro, pero con pesos minúsculos y muy distintos entre sí, y la varianza vuelve a crecer. En varias dimensiones, ese punto es el **punto de diseño** de los métodos de fiabilidad estructural: el punto del suceso más cercano al centro, medido en desviaciones típicas.
</details>

<details class="ej" markdown="1">
<summary>Pista: la prueba con q = p</summary>

Si q es la propia p, el logaritmo del cociente es 0, todos los pesos valen 1 y el muestreo por importancia es un Monte Carlo normal. La primera prueba de la etapa lo comprueba con P(Z > 1). Si falla, revisa el signo del logaritmo: el peso es p/q, no q/p.
</details>

## Etapa 6: cuasi Monte Carlo con Halton

El error 1/√N viene del **azar**: los puntos sorteados forman grumos y dejan huecos, y el error de la integral es el de esos grumos. Si en lugar de sortear repartes los puntos con cuidado, el error baja más deprisa. Una rejilla lo hace en una dimensión, pero en d dimensiones necesita nᵈ puntos y no se puede ampliar de uno en uno (capítulo 23 de *Cálculo*). Las secuencias de **baja discrepancia** cubren el cubo de forma uniforme a cualquier tamaño, añadiendo los puntos uno a uno.

La más sencilla es la de **van der Corput**: el k-ésimo término es el **inverso radical** de k en una base b: escribes k en base b y das la vuelta a sus cifras detrás de la coma. En base 2, 1 = 1₂ → 0,1₂ = 0,5; 2 = 10₂ → 0,01₂ = 0,25; 3 = 11₂ → 0,11₂ = 0,75; 4 = 100₂ → 0,001₂ = 0,125. Cada punto nuevo cae en el hueco más grande que dejaron los anteriores. La secuencia de **Halton** (John Halton, 1960) usa una base distinta en cada coordenada, los d primeros primos, para que las coordenadas no se repitan en sincronía. Para funciones suaves, el error del cuasi Monte Carlo baja como (log N)ᵈ/N, casi 1/N: con cuatro veces más puntos, el error se divide entre algo menos de 4, en lugar de entre 2.

El precio: los puntos no son aleatorios, así que no hay error típico. Para recuperarlo se usa el cuasi Monte Carlo **aleatorizado** (por ejemplo, sumar a todos los puntos un mismo desplazamiento aleatorio módulo 1 y repetir con varios desplazamientos), que queda en «Para ir más allá». Y la secuencia de Halton empeora en dimensiones altas, porque con bases grandes los primeros puntos se alinean; la de **Sobol**, que usa la base 2 en todas las coordenadas con unos números de dirección elegidos con cuidado, es la que usan las bibliotecas.

<details class="ej" markdown="1">
<summary>Pista: el inverso radical sin cadenas</summary>

No hace falta convertir k a texto. Con `divmod(k, base)` sacas la última cifra (el resto) y el resto del número (el cociente); esa cifra va en la primera posición tras la coma, con peso 1/base; la siguiente, con peso 1/base², y así hasta que el cociente sea 0. Acumula en un `float` y multiplica el peso por 1/base en cada vuelta. La prueba compara con igualdad exacta en base 2, donde todos los valores son exactos en binario; en base 3, con una tolerancia.
</details>

<details class="ej" markdown="1">
<summary>Pista: por qué empezar en k = 1</summary>

Con k = 0, el punto de Halton es el origen en todas las coordenadas, que es un punto legítimo pero está en una esquina: para funciones con mucha variación cerca del borde, añade un sesgo innecesario. Las pruebas usan k = 1…n. En las bibliotecas reales también se suelen descartar los primeros puntos de la secuencia.
</details>

La figura compara 256 puntos al azar con los 256 primeros de Halton, y la siguiente, los tres estimadores de la integral de cinco dimensiones al crecer el número de evaluaciones (con la solución de abajo).

![Dos cuadrados unidad, uno encima del otro, con 256 puntos cada uno y una rejilla de 16 por 16 celdas dibujada en gris claro. Arriba, puntos uniformes sorteados al azar, en gris: hay grumos de varios puntos juntos y huecos grandes; muchas celdas están vacías y otras tienen dos o tres puntos. Abajo, los 256 primeros puntos de Halton en las bases 2 y 3, en azul: cubren el cuadrado de forma regular sin formar una rejilla, con casi todas las celdas ocupadas por un punto.](figures/11-prob-halton-points.svg "256 puntos al azar frente a los 256 primeros de Halton: el azar forma grumos y huecos")

![Gráfica log-log del error de la integral de e^(−(x₁² + … + x₅²)) sobre el cubo unidad de cinco dimensiones, de 10⁻⁶ a 10⁻¹, frente al número de evaluaciones de f, de 2⁸ = 256 a 2¹⁸ = 262 144. Los puntos grises son el error típico estimado del Monte Carlo directo: forman una recta de pendiente −1/2 que baja de 9·10⁻³ a 3·10⁻⁴. Los azules, el error típico con variables antitéticas, forman una recta paralela, unas dos veces más baja. Los amarillos son el error real del cuasi Monte Carlo con Halton: bajan con una pendiente cercana a −1, quedan por debajo de las otras dos series a partir de unos 500 puntos y llegan a 10⁻⁵ con 262 144.](figures/11-prob-error-convergence.svg "El azar converge como 1/√N; las antitéticas bajan la recta; los puntos de Halton cambian la pendiente")

## Para ir más allá

- **Cuasi Monte Carlo aleatorizado.** Suma a todos los puntos de Halton un mismo vector **v** uniforme y quédate con la parte fraccionaria de cada coordenada (un desplazamiento de Cranley-Patterson). Cada desplazamiento da una estimación sin sesgo; con diez desplazamientos independientes tienes diez estimaciones y un error típico, y sigues teniendo la convergencia casi 1/N.
- **Antitéticas en el divisor.** Aplica variables antitéticas a la salida media del divisor de referencia con tolerancias uniformes. ¿Mejora? (Pista: la salida es casi lineal en las tolerancias, así que f(**u**) y f(**1** − **u**) son casi opuestas alrededor de la media.)
- **El divisor con su control.** Estima la fracción de divisores fuera de ±0,5 % con tolerancias uniformes usando como control la indicadora del mismo suceso con la salida **linealizada**, cuya probabilidad exacta, (1 − 0,5)², calculaste en el capítulo 9.
- **Importancia adaptativa.** En lugar de elegir a mano el desplazamiento, haz una tanda piloto, quédate con las muestras que caen en el suceso, centra q en su media ponderada y repite (la idea del método de entropía cruzada).

## Solución

<details class="ej" markdown="1">
<summary>Solución completa</summary>

```python
PRIMOS = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29)


def estimar(muestra, n, azar):
    valores = [muestra(azar) for _ in range(n)]
    media = sum(valores) / n
    if n < 2:
        return media, math.inf
    varianza = sum((v - media) ** 2 for v in valores) / (n - 1)
    return media, math.sqrt(varianza / n)


def integrar(f, caja, n, azar):
    volumen = math.prod(b - a for a, b in caja)
    return estimar(lambda a: volumen * f([a.uniform(lo, hi) for lo, hi in caja]), n, azar)


def antiteticas(f, d, n, azar):
    def pareja(a):
        u = [a.random() for _ in range(d)]
        return (f(u) + f([1 - x for x in u])) / 2

    return estimar(pareja, n // 2, azar)


def con_control(muestra, media_control, n, azar):
    parejas = [muestra(azar) for _ in range(n)]
    my = sum(y for y, _ in parejas) / n
    mc = sum(c for _, c in parejas) / n
    cov = sum((y - my) * (c - mc) for y, c in parejas)
    var_c = sum((c - mc) ** 2 for _, c in parejas)
    beta = cov / var_c
    corregidas = iter([y - beta * (c - media_control) for y, c in parejas])
    return estimar(lambda a: next(corregidas), n, azar)


def importancia(sorteo, log_razon, g, n, azar):
    def ponderada(a):
        x = sorteo(a)
        return g(x) * math.exp(log_razon(x))

    return estimar(ponderada, n, azar)


def halton(k, base):
    x, peso = 0.0, 1.0 / base
    while k:
        k, cifra = divmod(k, base)
        x += cifra * peso
        peso /= base
    return x


def cuasi(f, d, n):
    bases = PRIMOS[:d]
    return sum(f([halton(k, b) for b in bases]) for k in range(1, n + 1)) / n


print(comprobar(estimar, integrar, antiteticas, con_control, importancia, halton, cuasi))  # => todas las pruebas superadas
```

</details>

Detalles que merece la pena mirar:

- **Todo pasa por `estimar`.** Las técnicas de reducción de varianza no cambian el estimador: cambian **qué** se promedia (una pareja, una variable corregida, un valor ponderado). Por eso el error típico que devuelve `estimar` es correcto en todas: la unidad de muestreo es independiente de las demás aunque por dentro use valores correlacionados. `con_control` reutiliza `estimar` con un iterador sobre los valores ya calculados, para no repetir el cálculo de la media y del error.
- **La mejora, medida.** Con la semilla de las pruebas, para la integral de cinco dimensiones y 100 000 evaluaciones, las variables antitéticas dividen la varianza entre 3,7; el control de la frecuencia del RC, entre 92; el muestreo por importancia de P(Z > 4), entre unas 7000 respecto a un sorteo directo del mismo tamaño (cuya varianza por muestra es p·(1 − p)). El cociente de varianzas es la cifra que hay que dar siempre: una reducción de varianza de 4 equivale a cuatro veces más simulaciones, y es así como se compara con «comprar más máquinas».
- **El suceso raro del divisor.** El divisor de referencia, con tolerancias normales (σ = 1 %/3), se sale de ±25 mV (su peor caso con tolerancias uniformes, el 1 %) con probabilidad 2,21·10⁻⁵. Un sorteo directo de 100 000 divisores lo ve una o dos veces. Con el muestreo por importancia centrado en las dos esquinas del peor caso, (−1 %, +1 %) y (+1 %, −1 %), que son los puntos de diseño, 20 000 divisores lo estiman con un 1,5 % de error: una reducción de varianza de unas diez mil veces. Lo calcula el bloque de después de esta lista.
- **El cuasi Monte Carlo y su pendiente.** En cinco dimensiones, con 16 384 puntos de Halton, el error de la integral es de 1,4·10⁻⁴, unas nueve veces menos que el error típico de un Monte Carlo con los mismos puntos, y baja con una pendiente de −0,84 en log-log frente al −0,5 del azar. La figura del final compara los tres.

El divisor de referencia con su suceso raro, usando el motor. La probabilidad de referencia se calcula condicionando en R₁: para cada desviación e₁ de la primera resistencia, la salida pasa de 2,525 V si la segunda supera un umbral, cuya probabilidad da la normal; la integral sobre e₁ se hace con Simpson (capítulo 13 de *Cálculo*):

```python
S = 0.01 / 3                                  # σ de la tolerancia normal del 1 %
LIMITE = 0.025                                # V: el peor caso con tolerancias uniformes
A = (2.5 + LIMITE) / 5                        # cociente R₂/(R₁ + R₂) en el borde
normal_r = NormalDist(0, S)


def fuera(e1, e2):
    return float(abs(5 * (1 + e2) / (2 + e1 + e2) - 2.5) > LIMITE)


def referencia(m=2000):
    """2·∫ φ(e₁)·P(e₂ > umbral(e₁)) de₁ con Simpson: el suceso es simétrico."""
    lo, hi = -8 * S, 8 * S
    h = (hi - lo) / m
    total = 0.0
    for i in range(m + 1):
        e1 = lo + i * h
        peso = 1 if i in (0, m) else (4 if i % 2 else 2)
        total += peso * normal_r.pdf(e1) * (1 - normal_r.cdf((1 + e1) * A / (1 - A) - 1))
    return 2 * total * h / 3


ESQUINA = (-0.01, 0.01)                       # el punto de diseño: el peor caso


def log_normal2(e, centro):
    return -((e[0] - centro[0]) ** 2 + (e[1] - centro[1]) ** 2) / (2 * S * S)


def mezcla(a):
    signo = 1 if a.random() < 0.5 else -1
    return signo * ESQUINA[0] + a.gauss(0, S), signo * ESQUINA[1] + a.gauss(0, S)


def log_razon_mezcla(e):
    q = 0.5 * math.exp(log_normal2(e, ESQUINA)) + 0.5 * math.exp(log_normal2(e, (-ESQUINA[0], -ESQUINA[1])))
    return log_normal2(e, (0, 0)) - math.log(q)


azar = random.Random(2026)
directa = estimar(lambda a: fuera(a.gauss(0, S), a.gauss(0, S)), 100_000, azar)
dirigida = importancia(mezcla, log_razon_mezcla, lambda e: fuera(*e), 20_000, azar)
p_ref = referencia()
print(f"{p_ref:.3e}", f"{directa[0]:.1e}", round(directa[1] / directa[0], 2))  # => 2.211e-05 2.0e-05 0.71
print(f"{dirigida[0]:.3e}", round(dirigida[1] / dirigida[0], 3), abs(dirigida[0] - p_ref) < 3 * dirigida[1])  # => 2.233e-05 0.015 True
```

El sorteo directo de 100 000 divisores encuentra **dos** divisores fuera: estima 2·10⁻⁵ con un error relativo del 71 %, que es como no saber casi nada. El muestreo por importancia, con cinco veces menos divisores, da 2,233·10⁻⁵ con un 1,5 % de error, compatible con la referencia, 2,211·10⁻⁵. La mezcla de dos normales centradas en las dos esquinas cubre los dos lados del suceso (salida demasiado alta y demasiado baja), y el peso usa la densidad de la mezcla completa, no la de la normal que generó cada punto: si no, los puntos que caen cerca del otro lado tendrían un peso equivocado.

La figura muestra lo que hace el sorteo dirigido: en lugar de una nube centrada en el nominal que casi nunca toca el suceso, dos nubes centradas en sus bordes.

![Plano de las desviaciones relativas de las dos resistencias, e₁ en horizontal y e₂ en vertical, de −2 % a 2 %, con la misma escala. Dos zonas sombreadas en amarillo, arriba a la izquierda y abajo a la derecha, son el suceso de fallo: la salida se separa más de 25 mV de 2,5 V; sus bordes son casi rectas paralelas a la diagonal e₂ = e₁, que pasan por las esquinas (−1 %, 1 %) y (1 %, −1 %). En el centro, una nube gris de 2000 puntos del sorteo directo, de unos ±1 % de radio, que no llega a las zonas amarillas. Sobre cada esquina, una nube azul de 1000 puntos del sorteo por importancia, la mitad de cada una dentro de la zona de fallo.](figures/11-prob-importance-sampling.svg "El sorteo directo casi nunca toca el suceso raro; el sorteo por importancia se centra en sus esquinas y corrige con pesos")
