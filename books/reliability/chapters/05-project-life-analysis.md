# Proyecto: análisis de vida de una población

En los capítulos 1 y 2 viste las funciones de la fiabilidad, la distribución de Weibull, los intervalos de confianza y por qué no se puede tirar a los supervivientes de un ensayo. En este proyecto vas a juntarlo todo en un pequeño programa de análisis de vida, como los que usan los ingenieros de fiabilidad, pero escrito desde cero y con la biblioteca estándar de Python: sin numpy ni scipy, para que cada cuenta quede a la vista.

El caso es real en su forma: un fabricante de fuentes de alimentación quiere cambiar de proveedor de condensadores electrolíticos por uno más barato. Antes de decidir, mete 40 fuentes con condensadores de cada proveedor en una cámara climática caliente, que acelera el secado del electrolito (capítulos 3 y 4), y las deja 2000 horas. Algunas fallan; otras siguen vivas cuando se para el ensayo. Con esos datos tienes que contestar tres preguntas: ¿qué forma tiene el fallo (β)?, ¿cuánto vale la vida B10 de cada lote? y ¿es el lote nuevo **peor** de verdad, o la diferencia puede ser mala suerte?

Por el camino vas a programar los **rangos medianos de Bernard**, el **ajuste lineal en papel de Weibull**, los **rangos ajustados de Johnson** para datos censurados, la **máxima verosimilitud** con censura (resolviendo la ecuación de β por bisección), la **vida B10** y una **comparación de lotes** con *bootstrap*. Repasa antes los capítulos 1 y 2, sobre todo «La distribución de Weibull», «Estimar el MTBF con pocos datos» y «Datos censurados».

!!! nota "Cómo hacer este proyecto"
    Hazlo **sin IA**. Cada etapa tiene pistas plegadas: ábrelas solo si te atascas más de 15 minutos. La solución completa está al final, también plegada. Puedes preguntar dudas de conceptos con el botón de cada sección, pero escribe tú el código. Las fórmulas que necesitas están en el texto de cada etapa: la gracia está en convertirlas en código y en entender por qué funcionan.

## Qué vas a construir

Seis funciones que, juntas, analizan un ensayo de vida con datos censurados:

```py
lote_a = generar_lote(40, 3.0, 2500, 2000, semilla=11)   # proveedor actual
lote_b = generar_lote(40, 3.0, 1800, 2000, semilla=12)   # proveedor nuevo

beta, eta = weibull_mv(lote_a)                  # máxima verosimilitud con censura
print(beta, eta)                                # ≈ 2,1 y 3200 h
print(bx(0.10, beta, eta))                      # vida B10 en horas
tiempos, F = rangos_johnson(lote_a)             # puntos para el papel de Weibull
print(ajuste_papel(tiempos, F))                 # (β, η) por regresión
print(comparar_lotes(lote_a, lote_b))           # intervalo del cociente de B10
```

Los datos son **de muestra**: los genera la función de la sección siguiente con `random` y una semilla fija, a partir de una Weibull conocida, para que puedas comprobar si tus estimaciones se acercan a la verdad. En un ensayo real no la conocerías.

## Los datos

Cada unidad del ensayo es una tupla `(tiempo, fallo)`: el tiempo en horas y `True` si falló en ese tiempo, o `False` si al parar el ensayo seguía viva (está **censurada** en ese tiempo). `generar_lote` sortea la vida de cada unidad con una Weibull de forma `beta` y escala `eta`, y la corta en `parada`: es un ensayo con **censura de tipo I** (se para a un tiempo fijado). Con `parada=math.inf` no hay censura. Copia esta función tal cual:

```python
import math
import random

def generar_lote(n, beta, eta, parada, semilla):
    """n unidades de una Weibull (β, η) en un ensayo que se para en `parada` horas."""
    rng = random.Random(semilla)
    datos = []
    for _ in range(n):
        t = rng.weibullvariate(eta, beta)
        datos.append((min(t, parada), t <= parada))
    return sorted(datos)

lote = generar_lote(50, 2.0, 5000, 3000, semilla=7)
print(sum(fallo for _, fallo in lote), "fallos de", len(lote))  # => 19 fallos de 50
```

Es el mismo lote de 50 unidades que el capítulo 2 usó para mostrar el sesgo de ignorar a los supervivientes: 19 fallos y 31 unidades censuradas a las 3000 horas.

## Las pruebas

Este es el banco de pruebas que tus funciones tienen que superar. Cópialo a tu archivo y llama a `comprobar(...)` con tus seis funciones cuando creas que tienes una etapa terminada. Al principio fallarán las pruebas de las etapas que aún no has hecho; es lo normal (puedes pasar funciones provisionales que lancen `NotImplementedError` para las que falten).

```python
def comprobar(rangos_bernard, ajuste_papel, rangos_johnson, weibull_mv, bx, comparar_lotes):
    # Etapa 1: rangos medianos de Bernard
    F = rangos_bernard(5)
    assert len(F) == 5
    assert abs(F[0] - 0.7 / 5.4) < 1e-12 and abs(F[2] - 0.5) < 1e-12
    assert all(a < b for a, b in zip(F, F[1:]))

    # Etapa 2: ajuste lineal en papel de Weibull, datos completos
    completo = generar_lote(200, 2.0, 1000, math.inf, semilla=1)
    assert all(fallo for _, fallo in completo)
    tiempos = [t for t, _ in completo]
    beta, eta = ajuste_papel(tiempos, rangos_bernard(len(tiempos)))
    assert abs(beta / 2.0 - 1) < 0.1 and abs(eta / 1000 - 1) < 0.1
    # Una recta exacta: puntos que caen sobre una Weibull (β = 3, η = 50) dan sus parámetros
    Fs = [0.1, 0.3, 0.5, 0.7, 0.9]
    ts = [50 * (-math.log(1 - f)) ** (1 / 3) for f in Fs]
    b, e = ajuste_papel(ts, Fs)
    assert abs(b - 3) < 1e-9 and abs(e - 50) < 1e-9

    # Etapa 3: rangos de Johnson con datos censurados
    sin_censura = [(t, True) for t in (10, 20, 30, 40, 50)]
    tj, Fj = rangos_johnson(sin_censura)
    assert tj == [10, 20, 30, 40, 50]
    assert all(abs(a - b) < 1e-12 for a, b in zip(Fj, rangos_bernard(5)))
    mixto = [(10, True), (15, False), (20, True), (25, False), (30, True)]
    tj, Fj = rangos_johnson(mixto)
    assert tj == [10, 20, 30]
    # rangos ajustados: 1, 2,25 y 4,125
    esperado = [(o - 0.3) / 5.4 for o in (1, 2.25, 4.125)]
    assert all(abs(a - b) < 1e-12 for a, b in zip(Fj, esperado))

    # Etapa 4: máxima verosimilitud con censura
    lote = generar_lote(50, 2.0, 5000, 3000, semilla=7)
    b_mv, e_mv = weibull_mv(lote)
    def logv(b, e):
        return sum((math.log(b / e) + (b - 1) * math.log(t / e) if f else 0) - (t / e) ** b
                   for t, f in lote)
    assert logv(b_mv, e_mv) >= max(logv(b_mv * k, e_mv * q) for k in (0.97, 1.03) for q in (0.97, 1.03))
    expo = [(100.0, True), (300.0, True), (500.0, False), (500.0, False)]
    b1, e1 = weibull_mv(expo, beta_fija=1.0)
    assert b1 == 1.0 and abs(e1 - 1400 / 2) < 1e-6
    grande = generar_lote(2000, 2.5, 800, 1000, semilla=3)
    bg, eg = weibull_mv(grande)
    assert abs(bg / 2.5 - 1) < 0.05 and abs(eg / 800 - 1) < 0.05

    # Etapa 5: vida Bx
    assert abs(bx(0.632120558828558, 2.0, 1000) - 1000) < 1e-6
    assert abs(bx(0.10, 1.0, 1000) - 1000 * -math.log(0.9)) < 1e-9

    # Etapa 6: comparar dos lotes
    a = generar_lote(40, 3.0, 2500, 2000, semilla=11)
    lo, hi = comparar_lotes(a, a, semilla=1)
    assert lo < 1 < hi
    b = generar_lote(40, 3.0, 1250, 2000, semilla=12)
    lo, hi = comparar_lotes(a, b, semilla=1)
    assert hi < 1
    return "todas las pruebas superadas"
```

## Etapa 1: rangos medianos de Bernard

Para dibujar los fallos en un papel de Weibull, cada fallo necesita un valor de F, la fracción de la población que ha fallado hasta ese momento. Si en un ensayo de n unidades el i-ésimo fallo (ordenados de menor a mayor) ocurre en tᵢ, la estimación ingenua es F = i/n. Pero con el último fallo de un lote de 10, i/n = 1: dirías que ha fallado el 100 % de la población, y una muestra de 10 no puede saber eso (y ln(−ln(1 − 1)) no existe). La estimación i/n está sesgada.

Lo correcto es preguntarse: si sacas muchas muestras de n unidades de la misma población, ¿qué valor de F tiene, **en mediana**, el i-ésimo fallo? Es el **rango mediano**, y tiene una expresión exacta con la distribución beta, pero hay una aproximación excelente y muy usada, la de **Bernard**:

F(i) ≈ (i − 0,3) / (n + 0,4)

Escribe `rangos_bernard(n)`, que devuelve la lista de los n valores, del primer fallo al último. Para n = 5, el tercero (la mediana) tiene que dar exactamente 0,5.

<details class="ej" markdown="1">
<summary>Pista</summary>

Es una línea con una lista por comprensión. Cuidado con el índice: i va de 1 a n, no de 0 a n − 1. Fíjate en que el primero no es 0 ni el último 1: con n = 5, van de 0,13 a 0,87. Eso refleja la incertidumbre: con cinco unidades no sabes qué pasa por debajo del 13 % ni por encima del 87 %.
</details>

## Etapa 2: el ajuste en papel de Weibull

La función de distribución de Weibull, F(t) = 1 − exp(−(t/η)^β), se convierte en una **recta** con dos logaritmos. Despeja: 1 − F = exp(−(t/η)^β), así que −ln(1 − F) = (t/η)^β, y tomando otra vez logaritmos:

ln(−ln(1 − F)) = β·ln t − β·ln η

Si llamas y = ln(−ln(1 − F)) y x = ln t, es una recta y = β·x + c, con pendiente **β** y ordenada en el origen c = −β·ln η, de donde η = exp(−c/β). El «papel de Weibull» es simplemente una gráfica con esos dos ejes: si los puntos (tᵢ, Fᵢ) caen sobre una recta, los datos son de una Weibull, y la pendiente es la forma.

Escribe `ajuste_papel(tiempos, F)`, que transforma los puntos y ajusta la recta por **mínimos cuadrados**: β = Σ(x − x̄)(y − ȳ) / Σ(x − x̄)², c = ȳ − β·x̄. Devuelve `(beta, eta)`. Las pruebas comprueban dos cosas: que cinco puntos sacados de una Weibull exacta devuelven sus parámetros, y que 200 fallos de una Weibull de β = 2 y η = 1000 h dan valores a menos de un 10 %.

<details class="ej" markdown="1">
<summary>Pista</summary>

Calcula primero las listas `xs` e `ys`, luego sus medias, luego las dos sumas. No necesitas nada más que `math.log`. Sobre la dirección de la regresión: aquí se ajusta y sobre x (se minimizan las distancias verticales), que es lo más sencillo. En fiabilidad también se usa la contraria, x sobre y, porque la incertidumbre está sobre todo en los tiempos; con muchos puntos bien alineados las dos dan casi lo mismo, y con pocos puntos dispersos, no. Ninguna de las dos es la mejor estimación posible: para eso está la etapa 4.
</details>

## Etapa 3: datos censurados con los rangos de Johnson

Con unidades censuradas, Bernard ya no vale tal cual: una unidad que se retiró viva a las 15 horas no es un fallo, pero tampoco se puede ignorar, porque si hubiera seguido podría haber fallado antes que algún fallo posterior. El **método de Johnson** reparte esa incertidumbre: en lugar de dar a cada fallo un número de orden entero (1, 2, 3…), le da un **orden ajustado** que tiene en cuenta las censuras anteriores.

Ordena todas las unidades por tiempo, fallos y censuradas juntas. Para cada **fallo**, calcula su número de unidades restantes contando la propia, el **rango inverso** (n para la primera de la lista, n − 1 para la segunda…, 1 para la última), y aplica:

incremento = (n + 1 − orden anterior) / (1 + rango inverso)
orden = orden anterior + incremento

empezando con orden anterior = 0. Las unidades censuradas no reciben orden, pero, como cuentan en el rango inverso, hacen que los incrementos posteriores sean mayores que 1. Después, el F de cada fallo sale de Bernard con el orden ajustado en lugar de i: F = (orden − 0,3)/(n + 0,4).

Escribe `rangos_johnson(datos)`, que recibe la lista de tuplas y devuelve dos listas: los tiempos de los fallos y su F. Sin censura tiene que dar lo mismo que Bernard. Las pruebas usan un ejemplo pequeño: fallos a 10, 20 y 30 horas, y censuras a 15 y 25; los órdenes ajustados son 1, 2,25 y 4,125.

![Papel de Weibull: el tiempo en horas en el eje horizontal, en escala logarítmica de 200 a 20 000 horas, y la fracción fallada en el vertical, en la escala de Weibull, de 1 % a 99 %, con una marca en 63,2 %. Diecinueve puntos azules, los fallos del lote de 50 unidades con sus rangos de Johnson, entre unas 1000 y 3000 horas, más o menos alineados. Tres rectas: una gris discontinua, la Weibull verdadera con la que se generaron los datos, beta 2 y eta 5000 horas; una amarilla, el ajuste por regresión sobre los puntos, con beta 2,43 y eta unas 3800 horas; y una negra, el ajuste por máxima verosimilitud, con beta 2,20 y eta unas 4200 horas. La línea vertical discontinua de las 3000 horas marca el final del ensayo; a su derecha no hay puntos.](figures/05-weibull-plot.svg "El lote de 50 unidades en papel de Weibull: los fallos con sus rangos de Johnson, el ajuste por regresión y el de máxima verosimilitud")

<details class="ej" markdown="1">
<summary>Pista</summary>

Recorre la lista ordenada con `enumerate`: si la unidad está en la posición i (empezando en 0), su rango inverso es n − i. Lleva una variable `orden` que solo cambia cuando la unidad es un fallo. Comprueba a mano el ejemplo de las pruebas: el primer fallo tiene rango inverso 5 y su incremento es (6 − 0)/6 = 1; el segundo fallo está en la posición 2, rango inverso 3, incremento (6 − 1)/4 = 1,25; el tercero, en la posición 4, rango inverso 1, incremento (6 − 2,25)/2 = 1,875. La censura de las 15 horas ha hecho que el segundo fallo cuente como el «2,25», no como el 2.
</details>

## Etapa 4: máxima verosimilitud con censura

El ajuste en papel es visual y útil para ver si los datos son una Weibull, pero no es la mejor estimación: pesa igual todos los puntos, y no usa bien la información de las unidades censuradas. La **máxima verosimilitud** responde a otra pregunta: ¿qué valores de β y η hacen **más probables** los datos que has visto?

Cada unidad aporta un factor a la verosimilitud. Un fallo en t aporta la **densidad** f(t) (la probabilidad de fallar justo ahí); una unidad censurada en t aporta la **fiabilidad** R(t) (la probabilidad de haber llegado viva hasta ahí). Con la Weibull, tomando logaritmos y sumando (r es el número de fallos):

ℓ(β, η) = Σ_fallos [ln β − β·ln η + (β − 1)·ln t] − Σ_todas (t/η)^β

El máximo se busca anulando las dos derivadas. La de η da directamente:

η^β = Σ_todas t^β / r

y sustituyéndola en la de β queda una ecuación con una sola incógnita:

g(β) = Σ_todas t^β·ln t / Σ_todas t^β − 1/β − (1/r)·Σ_fallos ln t = 0

g(β) es creciente, así que tiene una sola raíz y se encuentra por **bisección**: empieza con un intervalo amplio (de 0,05 a 20) y quédate cada vez con la mitad en la que g cambia de signo. Con β, η sale de la primera ecuación.

Escribe `weibull_mv(datos, beta_fija=None)`, que devuelve `(beta, eta)`. Si se le pasa `beta_fija`, no resuelve la ecuación y usa esa β (con β = 1 es la exponencial, y η debe salir igual a «tiempo acumulado / fallos», el estimador del capítulo 2). Las pruebas comprueban que la verosimilitud en tu solución es mayor que en los puntos de alrededor, el caso exponencial y que con 2000 unidades recuperas los parámetros verdaderos a menos de un 5 %.

<details class="ej" markdown="1">
<summary>Pista</summary>

Precalcula fuera de la función g lo que no depende de β: la lista de los tiempos de fallo, r y la media de sus logaritmos. Dentro de g, las dos sumas recorren **todas** las unidades, fallos y censuradas: así entran los supervivientes. Para la bisección basta con unas 60 o 100 iteraciones: cada una divide el intervalo por dos. Si g(m) < 0, la raíz está por encima de m. Fíjate en lo que pasa con el lote de 50: la regresión de la etapa 3 da β ≈ 2,4 y la máxima verosimilitud, ≈ 2,2, más cerca del 2 verdadero. Con solo 19 fallos, ninguna de las dos acierta, y el intervalo de β sería ancho; pero la segunda usa mejor la información.
</details>

## Etapa 5: la vida B10

Con β y η, cualquier percentil de la vida sale de despejar t en F(t) = x:

B_x = η·(−ln(1 − x))^(1/β)

Escribe `bx(x, beta, eta)`. Con x = 0,632… tiene que devolver η; con β = 1 y x = 0,1, el 10,5 % de η, como en el capítulo 2. Es una función de una línea, pero es la que contesta la pregunta del fabricante: **¿cuándo empieza a fallar el lote?**

<details class="ej" markdown="1">
<summary>Pista</summary>

No hay truco: `eta * (-math.log(1 - x)) ** (1 / beta)`. Lo interesante es lo que significa: el B10 depende muchísimo de β. Con la misma η, una β mal estimada mueve el B10 mucho más que la η, porque el 10 % está en la cola de la distribución. Por eso un ajuste con pocos fallos da un B10 con un intervalo enorme, y por eso hace falta la etapa 6.
</details>

## Etapa 6: ¿es peor el lote nuevo?

Ajustas los dos lotes y el B10 del nuevo sale más bajo. Pero con 12 fallos en uno y 32 en el otro, ¿puede ser casualidad? Necesitas un **intervalo de confianza** para el cociente B10(nuevo)/B10(actual). Con una exponencial había una fórmula (la χ² del capítulo 2); para el B10 de una Weibull con censura no hay una fórmula sencilla, pero hay un método general: el ***bootstrap***.

La idea: tu muestra es la mejor imagen que tienes de la población. Sacas de ella, **con reemplazamiento**, otra muestra del mismo tamaño (algunas unidades saldrán dos veces y otras ninguna), la ajustas y calculas el cociente. Repites cientos de veces. La dispersión de esos cocientes simulados es una estimación de la incertidumbre del cociente real, y sus percentiles 5 y 95 dan un intervalo del 90 %.

Escribe `comparar_lotes(a, b, repeticiones=300, confianza=0.90, semilla=0)`, que remuestrea cada lote por separado, ajusta con `weibull_mv` y devuelve el intervalo `(inferior, superior)` del cociente B10(b)/B10(a). Si el intervalo contiene el 1, los datos no permiten decir que los lotes sean distintos; si queda entero por debajo de 1, el lote b es peor. Las pruebas comparan un lote consigo mismo (el intervalo tiene que contener el 1) y con uno de vida característica mitad (tiene que quedar por debajo).

![Papel de Weibull con dos lotes de 40 fuentes ensayadas hasta 2000 horas. El tiempo en horas va de 200 a 10 000 en escala logarítmica y la fracción fallada, de 1 % a 99 %. Los fallos del lote A, del proveedor actual, son 12 puntos azules entre unas 600 y 1800 horas, con su recta de máxima verosimilitud, beta 2,15 y eta unas 3200 horas. Los fallos del lote B, del proveedor nuevo, son 32 puntos amarillos entre unas 400 y 1900 horas, con su recta, beta 2,62 y eta unas 1680 horas, desplazada a la izquierda. Una línea horizontal discontinua en el 10 % corta las dos rectas en sus vidas B10: unas 1120 horas para el lote A y unas 710 para el lote B.](figures/05-two-lots.svg "Los dos lotes en papel de Weibull: la recta del lote nuevo está a la izquierda y su B10 es un 36 % menor")

<details class="ej" markdown="1">
<summary>Pista</summary>

Usa un `random.Random(semilla)` propio para que el resultado sea reproducible, y `rng.choice(lote)` dentro de una lista por comprensión para remuestrear. Una remuestra puede salir sin ningún fallo (con lotes muy censurados pasa a veces) y entonces no se puede ajustar: descártala y saca otra. Ordena los cocientes y toma los de las posiciones del 5 % y del 95 %. Remuestrea cada lote **por separado**: son dos poblaciones distintas y no deben mezclarse. Y no remuestrees solo los fallos: la unidad censurada es parte del dato, y debe salir en la remuestra con su `False`.
</details>

## Para ir más allá

- **Intervalos para β y η**: aprovecha el *bootstrap* para dar un intervalo del 90 % de cada parámetro del lote de 50. Comprueba que el de β contiene el 2 verdadero, y mira lo ancho que es con 19 fallos.
- **Kaplan-Meier**: estima R(t) sin suponer ninguna distribución, con el estimador producto de Kaplan y Meier: en cada fallo, R se multiplica por (1 − 1/nᵢ), donde nᵢ son las unidades que siguen en riesgo justo antes (las censuradas salen del grupo en riesgo sin multiplicar). Dibuja la escalera junto a la Weibull ajustada.
- **Papel de Weibull de verdad**: dibuja los puntos y las rectas con los ejes transformados (con matplotlib si lo tienes, o escribiendo un SVG a mano con el mismo cambio de variable que el ajuste).
- **Mezcla de mecanismos**: genera un lote con un 10 % de unidades de una Weibull con β = 0,7 (defectos de fabricación) y el resto con β = 3, ajústalo y mira la forma de los puntos en el papel: una recta quebrada. Es la avería del capítulo 2 vista en el papel.
- **Prueba de razón de verosimilitudes**: en lugar del *bootstrap*, ajusta los dos lotes con una β común y η distintas, y compara la verosimilitud con la de dos ajustes separados.

## Solución

<details class="ej" markdown="1">
<summary>Solución completa</summary>

```python
import math
import random


def rangos_bernard(n):
    """Rango mediano aproximado de cada uno de los n fallos ordenados."""
    return [(i - 0.3) / (n + 0.4) for i in range(1, n + 1)]

def ajuste_papel(tiempos, F):
    """Recta de mínimos cuadrados de y = ln(-ln(1 - F)) sobre x = ln t: pendiente β."""
    xs = [math.log(t) for t in tiempos]
    ys = [math.log(-math.log(1 - f)) for f in F]
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    sxx = sum((x - mx) ** 2 for x in xs)
    beta = sxy / sxx
    corte = my - beta * mx
    return beta, math.exp(-corte / beta)

def rangos_johnson(datos):
    """Tiempos de los fallos y su F con el rango ajustado de Johnson (datos censurados)."""
    datos = sorted(datos)
    n = len(datos)
    orden, tiempos, F = 0.0, [], []
    for i, (t, fallo) in enumerate(datos):
        if fallo:
            inverso = n - i                     # unidades que quedan, contando esta
            orden += (n + 1 - orden) / (1 + inverso)
            tiempos.append(t)
            F.append((orden - 0.3) / (n + 0.4))
    return tiempos, F

def weibull_mv(datos, beta_fija=None):
    """Máxima verosimilitud con censura por la derecha: (β, η)."""
    fallos = [t for t, f in datos if f]
    r = len(fallos)
    media_log = sum(math.log(t) for t in fallos) / r
    def ecuacion(b):
        s = sum(t ** b for t, _ in datos)
        sl = sum(t ** b * math.log(t) for t, _ in datos)
        return sl / s - 1 / b - media_log
    if beta_fija is None:
        lo, hi = 0.05, 20.0                     # la ecuación crece con β: bisección
        for _ in range(100):
            m = (lo + hi) / 2
            if ecuacion(m) < 0:
                lo = m
            else:
                hi = m
        beta = (lo + hi) / 2
    else:
        beta = beta_fija
    eta = (sum(t ** beta for t, _ in datos) / r) ** (1 / beta)   # de ∂ℓ/∂η = 0
    return beta, eta

def bx(x, beta, eta):
    """Tiempo al que ha fallado la fracción x."""
    return eta * (-math.log(1 - x)) ** (1 / beta)

def comparar_lotes(a, b, repeticiones=300, confianza=0.90, semilla=0):
    """Intervalo bootstrap del cociente B10(b) / B10(a)."""
    rng = random.Random(semilla)
    cocientes = []
    while len(cocientes) < repeticiones:
        ra = [rng.choice(a) for _ in a]
        rb = [rng.choice(b) for _ in b]
        if not any(f for _, f in ra) or not any(f for _, f in rb):
            continue                            # una remuestra sin fallos no se puede ajustar
        cocientes.append(bx(0.1, *weibull_mv(rb)) / bx(0.1, *weibull_mv(ra)))
    cocientes.sort()
    k = int((1 - confianza) / 2 * repeticiones)
    return cocientes[k], cocientes[-k - 1]

print(comprobar(rangos_bernard, ajuste_papel, rangos_johnson, weibull_mv, bx, comparar_lotes))  # => todas las pruebas superadas
```

Y aplicada a los dos lotes del fabricante:

```python
lote_a = generar_lote(40, 3.0, 2500, 2000, semilla=11)
lote_b = generar_lote(40, 3.0, 1800, 2000, semilla=12)
for nombre, lote_x in (("A", lote_a), ("B", lote_b)):
    b_x, e_x = weibull_mv(lote_x)
    fallos_x = sum(f for _, f in lote_x)
    print(f"lote {nombre}: {fallos_x} fallos, β = {b_x:.2f}, η = {e_x:.0f} h, B10 = {bx(0.1, b_x, e_x):.0f} h")
lo, hi = comparar_lotes(lote_a, lote_b, semilla=1)
print(round(lo, 2), round(hi, 2))  # => 0.45 0.89
```

```text
lote A: 12 fallos, β = 2.15, η = 3197 h, B10 = 1121 h
lote B: 32 fallos, β = 2.62, η = 1684 h, B10 = 713 h
```

El lote nuevo tiene un B10 un 36 % menor, y el intervalo del 90 % del cociente, de 0,45 a 0,89, queda entero por debajo de 1: los datos dicen, con esa confianza, que los condensadores nuevos hacen que las fuentes empiecen a fallar antes. El ahorro en el condensador tendría que compararse con el coste de esas garantías (capítulo 1).

Detalles que merece la pena mirar:

- **Los parámetros verdaderos no se recuperan con pocos fallos.** El lote A se generó con β = 3 y η = 2500 h, y con solo 12 fallos el ajuste da β = 2,15 y η = 3200 h. No es un error del código: con 12 fallos, todos al principio de la distribución, la incertidumbre es así de grande. La prueba con 2000 unidades de la etapa 4 sí recupera los parámetros, y es la que demuestra que la función está bien.
- **La regresión y la máxima verosimilitud discrepan**, y más cuanto menos datos y más censura: en el lote de 50, β = 2,43 frente a 2,20. Con datos censurados, la máxima verosimilitud es la que se considera más fiable; el papel sirve para ver si la Weibull es razonable (una recta) o si hay dos mecanismos mezclados (un quiebro).
- **La ecuación de β no depende de η.** Haber despejado η de su derivada deja una ecuación en β sola, monótona: por eso basta una bisección y no hace falta un optimizador en dos dimensiones. Es el mismo truco que usan los programas profesionales.
- **El bootstrap tiene sus límites.** Con muy pocos fallos (menos de cinco o seis), las remuestras se parecen poco a la población y el intervalo es poco fiable. Y 300 repeticiones dan percentiles con su propio ruido: con otra semilla, los extremos cambian en la segunda cifra.
- **Todo esto supone que los fallos son del mismo mecanismo.** Una fuente que falla por un MOSFET en el ensayo de condensadores es, para este análisis, una unidad censurada en ese tiempo (capítulo 2).
</details>
