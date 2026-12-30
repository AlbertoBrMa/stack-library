# Proyecto: un integrador para ecuaciones rígidas

En el capítulo 16 viste por qué un simulador de circuitos no puede usar Runge-Kutta: un condensador de desacoplo pequeño junto a uno grande, o un diodo que conduce, ponen en el sistema un modo rapidísimo que obliga a un método explícito a dar pasos absurdamente cortos. Viste también la salida: los métodos implícitos, Euler implícito y BDF2, que en cada paso resuelven un sistema de ecuaciones con Newton. Pero allí los probaste con paso fijo, y un paso fijo con Van der Pol se estrelló en el pliegue del ciclo. Lo que hace un SPICE de verdad, o el `BDF` de SciPy, es juntar las dos ideas de esta parte del libro: el método implícito del capítulo 16 con el **control del paso** del capítulo 15.

Vas a construir ese integrador, el corazón numérico de un SPICE: BDF de orden 1 y 2 con **paso variable**, Newton con el **jacobiano calculado por diferencias** (para no tener que derivar a mano cada modelo), una **estimación del error local** que decide si el paso se acepta y cuánto debe medir el siguiente, y **contadores** de evaluaciones de f, jacobianos y factorizaciones, que son lo que cuesta de verdad. Lo probarás con Robertson y con Van der Pol con μ = 1000, los dos problemas rígidos del capítulo 16, y con un rectificador de media onda con su condensador de filtro, que contrastarás con ngspice. Es distinto del proyecto del capítulo 17 de *Circuitos*, donde los métodos eran de paso fijo y lineales (modelos compañeros), y del simulador del capítulo 21 de *Electrónica analógica*, donde Newton resolvía el punto de trabajo en continua: aquí Newton corre dentro de cada paso de tiempo y el paso se adapta solo. Repasa los capítulos 15 y 16, el Newton del capítulo 8 de *Cálculo* y la LU del capítulo 6 de *Álgebra lineal*.

!!! nota "Cómo hacer este proyecto"
    Hazlo **sin IA**. Cada etapa tiene pistas plegadas: ábrelas solo si te atascas más de 15 minutos. La solución completa está al final, también plegada. Puedes preguntar dudas de conceptos con el botón de cada sección, pero escribe tú el código. Solo necesitas la biblioteca estándar (`math`).

## Qué vas a construir

Cuatro funciones. Las matrices son listas de filas y los vectores, listas; `cuenta` es un diccionario con contadores que las funciones incrementan si se lo pasas:

```py
a = [[0.0, 2.0, 1.0], [1.0, 1.0, 1.0], [2.0, 1.0, 0.0]]
factores = factorizar(a, cuenta)          # LU con pivoteo; cuenta["factorizaciones"] += 1
resolver(factores, [3.0, 3.0, 3.0])       # [1.0, 1.0, 1.0]
jacobiano(robertson, 0.0, y, robertson(0.0, y), cuenta)
# matriz de derivadas parciales por diferencias; cuenta["evaluaciones"] += 3

ts, ys, cuenta = bdf(robertson, (0.0, 40.0), [1.0, 0.0, 0.0], rtol=1e-6, atol=1e-10)
ys[-1]    # [0.71581..., 9.18...e-06, 0.28418...]
cuenta    # {'evaluaciones': 1400, 'jacobianos': 3, 'factorizaciones': 345, 'pasos': 341,
          #  'rechazos': 2, 'fallos_newton': 2}
```

- `factorizar(a, cuenta=None) -> factores`: la factorización LU con pivoteo parcial de una matriz cuadrada, en el formato que quieras (la solución devuelve `(lu, perm)`). Lanza `ValueError` si la matriz es singular.
- `resolver(factores, b) -> list`: la solución de A·x = b a partir de los factores.
- `jacobiano(f, t, y, fy, cuenta=None) -> list`: la matriz J_ij ≈ ∂f_i/∂y_j por diferencias hacia delante, sabiendo que `fy = f(t, y)`. Cuenta una evaluación de f por columna y un jacobiano.
- `bdf(f, intervalo, y0, rtol=1e-6, atol=1e-10, orden=2, h0=1e-6, h_max=math.inf, fijo=False) -> (ts, ys, cuenta)`: integra **y**′ = f(t, **y**) con BDF de orden `orden` (1 o 2), desde h0. Con `fijo=True` da pasos iguales de tamaño h0 sin controlar el error (y lanza `ArithmeticError` si Newton no converge). Devuelve los instantes aceptados, los estados y un diccionario con al menos las claves `evaluaciones`, `jacobianos`, `factorizaciones`, `pasos` y `rechazos`.

## Las pruebas

Cópialas a tu archivo y llama a `comprobar(factorizar, resolver, jacobiano, bdf)` cuando creas que tienes una etapa terminada. Van en orden: hasta que no tengas una función, pasa otra cualquiera en su lugar y las pruebas fallarán al llegar a ella.

```python
import math


def comprobar(factorizar, resolver, jacobiano, bdf):
    # Etapa 1: LU con pivoteo (el primer pivote es cero)
    cuenta = {"evaluaciones": 0, "jacobianos": 0, "factorizaciones": 0}
    a = [[0.0, 2.0, 1.0], [1.0, 1.0, 1.0], [2.0, 1.0, 0.0]]
    x = resolver(factorizar(a, cuenta), [7.0, 6.0, 4.0])
    assert all(abs(v - e) < 1e-12 for v, e in zip(x, (1.0, 2.0, 3.0))), x
    assert cuenta["factorizaciones"] == 1
    assert a[0] == [0.0, 2.0, 1.0], "factorizar no debe modificar la matriz"
    try:
        factorizar([[1.0, 2.0], [2.0, 4.0]])
        raise AssertionError("una matriz singular debe lanzar ValueError")
    except ValueError:
        pass

    # Etapa 2: el jacobiano de Robertson, frente al exacto
    k1, k2, k3 = 0.04, 3e7, 1e4

    def robertson(t, y):
        return [-k1 * y[0] + k3 * y[1] * y[2], k1 * y[0] - k3 * y[1] * y[2] - k2 * y[1] ** 2,
                k2 * y[1] ** 2]

    y = [0.9, 2e-5, 0.1]
    exacto = [[-k1, k3 * y[2], k3 * y[1]],
              [k1, -k3 * y[2] - 2 * k2 * y[1], -k3 * y[1]],
              [0.0, 2 * k2 * y[1], 0.0]]
    jac = jacobiano(robertson, 0.0, y, robertson(0.0, y), cuenta)
    for fila, fila_exacta in zip(jac, exacto):
        for v, e in zip(fila, fila_exacta):
            assert abs(v - e) <= 1e-3 * abs(e) + 1e-6, (jac, exacto)
    assert cuenta["evaluaciones"] == 3 and cuenta["jacobianos"] == 1

    # Etapa 3: paso fijo, orden 1 y 2 (y' = -2·(y - cos t), y(0) = 0)
    def g(t, y):
        return [-2 * (y[0] - math.cos(t))]

    exacta = 0.8 * math.cos(1) + 0.4 * math.sin(1) - 0.8 * math.exp(-2)
    for orden, esperado in ((1, 2), (2, 4)):
        errores = []
        for h in (0.01, 0.005):
            ts, ys, _ = bdf(g, (0.0, 1.0), [0.0], orden=orden, h0=h, fijo=True)
            assert len(ts) == round(1 / h) + 1 and abs(ts[-1] - 1) < 1e-12
            errores.append(abs(ys[-1][0] - exacta))
        assert abs(errores[0] / errores[1] - esperado) < 0.2 * esperado, (orden, errores)

    # Etapa 4: paso variable con Robertson
    ts, ys, cuenta = bdf(robertson, (0.0, 40.0), [1.0, 0.0, 0.0], rtol=1e-6, atol=1e-10)
    assert ts[-1] == 40.0
    assert abs(ys[-1][0] - 0.7158270688) < 1e-4, ys[-1]
    assert abs(sum(ys[-1]) - 1) < 1e-10, "la masa total tiene que conservarse"
    assert cuenta["evaluaciones"] < 3000 and cuenta["jacobianos"] < 20, cuenta
    assert cuenta["factorizaciones"] >= cuenta["pasos"] > 50
    pasos = [b - a for a, b in zip(ts, ts[1:])]
    assert max(pasos) > 1e5 * min(pasos), "el paso tiene que crecer muchísimo"

    # Etapa 5: Van der Pol con mu = 1000, el periodo de su ciclo
    def van_der_pol(t, y):
        return [y[1], 1000.0 * (1 - y[0] ** 2) * y[1] - y[0]]

    ts, ys, cuenta = bdf(van_der_pol, (0.0, 3000.0), [2.0, 0.0], rtol=1e-6, atol=1e-6)
    cruces = [t0 + (t1 - t0) * y0[0] / (y0[0] - y1[0])
              for t0, t1, y0, y1 in zip(ts, ts[1:], ys, ys[1:]) if y0[0] > 0 >= y1[0]]
    assert len(cruces) == 2, cruces
    assert abs((cruces[1] - cruces[0]) / 1614 - 1) < 0.01, cruces
    assert cuenta["evaluaciones"] < 50_000, cuenta

    # Etapa 6: el rectificador de media onda, contra ngspice
    def rectificador(t, y):
        u = 12.7279 * math.sin(100 * math.pi * t) - y[0]
        diodo = 1.2e-9 * (math.exp(u / (1.75 * 0.025865)) - 1) + 1e-12 * u
        return [(diodo - y[0] / 1e3) / 220e-6]

    ts, ys, cuenta = bdf(rectificador, (0.0, 0.2), [0.0], rtol=1e-6, atol=1e-8, h_max=1e-3)
    ultimo = [y[0] for t, y in zip(ts, ys) if t >= 0.18]
    assert abs(max(ultimo) - 11.954) < 0.01, max(ultimo)
    assert abs(max(ultimo) - min(ultimo) - 0.955) < 0.01, max(ultimo) - min(ultimo)
    return "todas las pruebas superadas"
```

## Etapa 1: LU con pivoteo

En cada paso, Newton resuelve un sistema lineal con la matriz M = I − h·γ·J. La herramienta es la factorización LU del capítulo 6 de *Álgebra lineal*: se factoriza una vez y cada solución con un vector nuevo cuesta solo dos sustituciones. Para un sistema de n ecuaciones, factorizar cuesta del orden de n³/3 operaciones y resolver, n²: en un circuito de mil nudos, factorizar mil veces más que resolver. Por eso Newton **simplificado** reutiliza la misma factorización en todas sus iteraciones, y por eso se cuentan las factorizaciones aparte.

El pivoteo parcial (en cada columna, intercambiar filas para dividir por el elemento de mayor valor absoluto) no es opcional: en la matriz de las pruebas el primer pivote es cero. Guarda la permutación para aplicarla al vector b antes de sustituir.

<details class="ej" markdown="1">
<summary>Pista: dónde guardar L y U</summary>

En la misma matriz: debajo de la diagonal, los multiplicadores de L (su diagonal es de unos y no hace falta guardarla); en la diagonal y encima, U. Copia antes la matriz, porque las pruebas comprueban que no la modificas: el integrador vuelve a usar el jacobiano después de factorizar. Si intercambias filas en la copia, intercambia también los índices de una lista `perm`; al resolver, el vector permutado es `[b[p] for p in perm]`.
</details>

## Etapa 2: el jacobiano por diferencias

Newton necesita la matriz de derivadas parciales de f. Escribirla a mano es posible para Robertson, pero no para un simulador que acepta cualquier circuito. La alternativa es aproximarla: la columna j es (f(t, **y** + δ·**e**_j) − f(t, **y**))/δ, una evaluación de f por columna. El precio son n evaluaciones por jacobiano, y por eso un integrador rígido **reutiliza** el jacobiano muchos pasos: solo lo recalcula cuando Newton deja de converger.

El valor de δ es un compromiso que ya viste en el capítulo 8 de *Cálculo*: demasiado grande y la diferencia no es la derivada (error de truncamiento, proporcional a δ); demasiado pequeño y la resta de dos valores casi iguales pierde cifras (error de redondeo, proporcional a ε/δ, con ε ≈ 2,2·10⁻¹⁶). El óptimo está hacia √ε ≈ 1,5·10⁻⁸, escalado con el tamaño de la componente.

<details class="ej" markdown="1">
<summary>Pista: el escalado de δ</summary>

Usa δ_j = 1,5·10⁻⁸·max(1, |y_j|). El `max` con 1 evita que δ sea ridículo cuando y_j es cero o diminuta y lo hace proporcional cuando es grande. Las pruebas comparan con el jacobiano exacto con una tolerancia relativa de 10⁻³, y no es por capricho: en Robertson, y2 vale 2·10⁻⁵, mucho menos que δ en proporción, y el término k2·y2², cuadrático, deja en la derivada un error de truncamiento k2·δ = 0,45 sobre un valor de 1200. A Newton le basta: solo necesita una aproximación razonable de la matriz, y la solución que encuentra no depende de ella.
</details>

## Etapa 3: Newton y BDF de paso fijo

Con paso h constante, BDF1 (Euler implícito) y BDF2 son las fórmulas del capítulo 16:

**y**_(n+1) = **y**_n + h·f(t_(n+1), **y**_(n+1))
**y**_(n+1) = (4/3)·**y**_n − (1/3)·**y**_(n−1) + (2/3)·h·f(t_(n+1), **y**_(n+1))

Las dos tienen la forma **y** = γ·h·f(t, **y**) + **ψ**, con **ψ** conocido (lo que depende de los pasos anteriores) y γ = 1 o 2/3. Newton busca el cero de **G**(**y**) = **y** − γ·h·f(t, **y**) − **ψ**: en cada iteración resuelve M·**Δ** = −**G** con M = I − γ·h·J y suma **Δ**. BDF2 necesita dos puntos anteriores: el primer paso se da con BDF1.

Newton necesita un punto de partida y un criterio de parada. El punto de partida, una extrapolación lineal desde los dos últimos puntos, ya está muy cerca de la solución. Para parar, mide **Δ** en las mismas unidades que la tolerancia del paso: con pesos w_i = atol + rtol·|y_i| y la norma RMS de Δ_i/w_i (la del capítulo 15). Si baja de 0,03, la corrección es una fracción pequeña del error que se tolera de todas formas. Si no baja de una iteración a otra, o tras seis iteraciones no ha convergido, Newton ha fallado.

<details class="ej" markdown="1">
<summary>Pista: el orden medido</summary>

Las pruebas integran y′ = −2·(y − cos t) con h = 0,01 y 0,005 y miden el error en t = 1: debe dividirse entre 2 con BDF1 y entre 4 con BDF2. Si BDF2 da un cociente de 2, el primer paso con BDF1 no tiene la culpa (su error local es O(h²), del mismo orden que el global de BDF2): mira los coeficientes. Calcula t_k como t0 + k·h o como t anterior + h, pero asegúrate de que el último instante cae en 1 sin dar un paso de más por el redondeo.
</details>

## Etapa 4: el paso variable y el error estimado

Con pasos distintos, h = t_(n+1) − t_n y h′ = t_n − t_(n−1), los coeficientes de BDF2 cambian. Salen de lo mismo que con paso fijo: derivar en t_(n+1) la parábola que pasa por los tres puntos e igualarlo a f. Con ω = h/h′:

**y**_(n+1) = ((1 + ω)²·**y**_n − ω²·**y**_(n−1))/(1 + 2ω) + h·(1 + ω)/(1 + 2ω)·f(t_(n+1), **y**_(n+1))

Con ω = 1 vuelven los 4/3, −1/3 y 2/3. El método es estable para cocientes ω < 1 + √2 ≈ 2,41; por eso el paso no debe crecer más del doble de una vez a la siguiente.

El error local sale de la misma parábola. La que interpola la solución exacta en los tres puntos se equivoca, al derivarla en t_(n+1), en y‴·h·(h + h′)/6; multiplicado por el coeficiente de f, el error local de BDF2 es

error ≈ y‴·h²·(h + h′)²/(6·(2h + h′))

que con pasos iguales es (2/9)·h³·y‴. Para estimar y‴ se usa la **diferencia dividida** de tercer orden con los cuatro últimos puntos, el nuevo incluido: y‴ ≈ 6·y[t_(n−2), t_(n−1), t_n, t_(n+1)]. Para BDF1, el error es h²·y″/2 con y″ ≈ 2·y[t_(n−1), t_n, t_(n+1)]. Mientras no haya puntos suficientes (los primeros pasos), acepta sin estimar y deja que el paso crezca.

El resto es el control del capítulo 15: la norma RMS del error con los pesos de Newton; si es ≤ 1, se acepta el paso; en los dos casos, el siguiente se multiplica por 0,9·norma^(−1/(q+1)), limitado entre 0,2 y 2, con q el orden. Si Newton falla con un jacobiano viejo, recalcúlalo y repite el paso; si falla con uno recién calculado, divide el paso entre 4 (ngspice, cuando Newton no converge en un paso de tiempo, lo divide entre 8).

<details class="ej" markdown="1">
<summary>Pista: las diferencias divididas</summary>

y[t0] = y0; y[t0, …, tk] = (y[t1, …, tk] − y[t0, …, t(k−1)])/(tk − t0). Con una tabla que se encoge en cada nivel salen en un bucle de tres líneas, componente a componente (capítulo 13 de *Cálculo*, en la interpolación). Si el paso no crece nunca o se rechaza sin parar, imprime la norma del error en un problema conocido, como y′ = −y con BDF2: con pasos iguales, la estimación tiene que valer (2/9)·h³·y.
</details>

<details class="ej" markdown="1">
<summary>Pista: la masa de Robertson</summary>

Las tres ecuaciones de Robertson suman cero, así que y1 + y2 + y3 = 1 para siempre. Los métodos BDF conservan exactamente esos invariantes lineales: cada paso es una combinación lineal de estados anteriores y de valores de f, y todos suman lo que deben. Si tu masa se aparta de 1 más de 10⁻¹⁰, algo rompe esa linealidad: lo habitual es aceptar un Newton que no ha convergido, o actualizar el punto con un **Δ** calculado con otro **ψ**.
</details>

## Etapa 5: Robertson y Van der Pol

Con la etapa 4 terminada, Robertson debería pasar sin tocar nada: unos 340 pasos para llegar a t = 40, con el paso creciendo desde 10⁻⁶ hasta casi 0,8, solo tres jacobianos y unas 1400 evaluaciones de f. El Dormand-Prince del capítulo 15 necesitaba 214.327 evaluaciones para lo mismo (capítulo 16): ciento cincuenta veces más.

Van der Pol con μ = 1000 es más difícil: en los tramos lentos el paso crece hasta decenas de unidades de tiempo, y en los saltos tiene que bajar a milésimas en pocos pasos. Es exactamente donde el Euler implícito de paso fijo del capítulo 16 fallaba: en el pliegue del ciclo, Newton no encuentra solución con un paso de 1. El control del paso lo resuelve sin que tengas que hacer nada especial: cuando Newton falla, el paso baja; cuando el error crece, el paso baja; cuando la solución se calma, el paso crece. El periodo que miden las pruebas, el tiempo entre dos cruces de x por cero hacia abajo, debe salir cerca de (3 − 2·ln 2)·μ ≈ 1614, la aproximación del capítulo 12 para μ grande.

![Dos gráficas, una encima de otra, de Van der Pol con μ = 1000 integrado con el BDF del proyecto, de t = 0 a 3000. Arriba, x(t) entre −2,5 y 2,5, en negro fino, con un punto azul cada 25 pasos aceptados: x baja despacio de 2 a 1 en unas 800 unidades de tiempo, con los puntos muy separados; salta casi en vertical a −2 hacia t ≈ 807, con los puntos amontonados en el salto; sube despacio hasta −1, salta a 2 hacia t ≈ 1614, y vuelve a bajar hasta el siguiente salto, hacia t ≈ 2421. Abajo, el paso h en escala logarítmica, de 10⁻⁶ a 10²: empieza en 10⁻⁶, sube en pocos pasos hasta unas 30 unidades de tiempo, baja poco a poco a lo largo de cada tramo lento y cae en vertical hasta unos 6·10⁻⁶ en cada salto, para volver a subir enseguida: tres pozos estrechos en t ≈ 807, 1614 y 2421.](figures/19-ode-vdp-steps.svg "El paso de BDF va de decenas de unidades de tiempo en los tramos lentos a microsegundos en los saltos")

<details class="ej" markdown="1">
<summary>Pista: si Van der Pol no termina</summary>

Mira el contador de fallos de Newton. Si crece sin parar, el paso se está dividiendo pero el jacobiano no se recalcula (o al revés): en un salto de Van der Pol la matriz cambia por completo en pocos pasos, y un jacobiano de hace cien pasos no sirve. Si son los rechazos los que crecen, revisa que el error se mide con los pesos del principio del paso y que el límite de 0,2 a 2 se aplica también tras un rechazo. Con la solución de abajo salen unos 4700 pasos, 32 jacobianos y unas 16.600 evaluaciones para dos periodos; el capítulo 16 estimaba unos nueve millones de evaluaciones para uno solo con Dormand-Prince.
</details>

## Etapa 6: un rectificador, contra ngspice

El circuito no lineal es el rectificador de media onda del capítulo 3 de *Electrónica analógica*: una fuente senoidal de 9 V eficaces (12,7279 V de pico) a 50 Hz, un diodo y, en la salida, un condensador de 220 µF en paralelo con una carga de 1 kΩ. El diodo es el modelo reducido del capítulo 21 de *Electrónica analógica*, solo con IS = 1,2 nA y N = 1,75, y con la conductancia `gmin` de 10⁻¹² S que ngspice pone en paralelo con cada unión. Con la tensión v del condensador como única incógnita, la ley de Kirchhoff en el nudo de salida da

C·v′ = IS·(e^(u/(N·VT)) − 1) + gmin·u − v/RL,   u = vs(t) − v

con VT = 25,865 mV, el valor de ngspice a su temperatura por defecto de 27 °C. Mientras el diodo conduce, su conductancia (la derivada de la corriente respecto a u) llega a varios siemens, y la constante de tiempo C/g baja a decenas de microsegundos; mientras no conduce, la única constante es RL·C = 0,22 s. El circuito alterna entre un régimen rígido y otro que no lo es cincuenta veces por segundo.

La misma simulación en ngspice, con el mismo diodo reducido, mide el valor máximo de la salida y el rizado (máximo menos mínimo) en el último periodo, de 0,18 a 0,2 s:

```spice
Rectificador de media onda con filtro
.model DR D(IS=1.2n N=1.75)
V1 in 0 SIN(0 12.7279 50)
D1 in out DR
C1 out 0 220u IC=0
RL out 0 1k
.tran 10u 0.2 0 10u uic
.control
run
meas tran vmax MAX v(out) from=0.18 to=0.2
meas tran vmin MIN v(out) from=0.18 to=0.2
meas tran ipico MIN i(V1) from=0.18 to=0.2
let rizado = vmax - vmin
print vmax  $ => 11,954 V
print rizado  $ => 0,955 V
print ipico  $ => -0,299 A
.endc
.end
```

11,954 V de pico y 0,955 V de rizado. El capítulo 3 de *Electrónica analógica* daba 11,73 V y 0,92 V con el D1N4148 completo y los 2 Ω del devanado: la resistencia que aquí falta se come algo más de 0,2 V en el pico de corriente, que con el modelo reducido llega a 0,3 A (el signo negativo es el convenio de ngspice para la corriente que sale de la fuente). Las pruebas exigen a tu integrador los mismos valores con 0,01 V de margen.

Hay una trampa: sin `h_max`, el control del paso, que ve una descarga suave y lenta mientras el diodo no conduce, alarga el paso hasta casi 4 ms, y alguna vez salta por encima del instante en que el diodo vuelve a conducir. Con la solución de abajo y sin límite, en algunos periodos el pico se queda casi un voltio por debajo (en mis pruebas, 11,02 V), y en cuáles depende de detalles tan pequeños como el último bit del seno. ngspice tiene el mismo problema y la misma defensa: el paso máximo (el cuarto parámetro de `.tran`, o por defecto el menor entre el paso de salida y la duración entre 50). Las pruebas pasan `h_max = 1e-3`, veinte pasos por periodo como mínimo.

![Gráfica de los primeros 60 ms del rectificador de media onda, con la tensión de −14 a 14 V en vertical. En gris discontinuo, la fuente senoidal de 12,7 V de pico y 50 Hz, tres periodos. En azul, la salida con un paso máximo de 1 ms: sube con la fuente hasta casi 12 V en el primer cuarto de periodo, baja despacio hasta unos 11 V mientras el diodo no conduce y vuelve a subir hasta casi 12 V en cada pico de la fuente, hacia los 25 y los 45 ms. En amarillo, con un punto en cada paso aceptado, la salida sin paso máximo: coincide con la azul en el primer periodo, pero durante la descarga los puntos se separan hasta casi 4 ms, y uno de los saltos pasa por encima del pico de los 25 ms sin verlo: la curva amarilla sigue bajando hasta unos 10,1 V y solo se recarga en el pico de los 45 ms, donde vuelve a coincidir con la azul.](figures/19-ode-rectifier.svg "Sin paso máximo, el control del paso se salta un pico de la fuente y el condensador no se recarga")

<details class="ej" markdown="1">
<summary>Pista: exponenciales que se disparan</summary>

Si Newton da una iteración mala, u puede salir de decenas de voltios y `math.exp` lanzar `OverflowError` (por encima de unos 709 en el exponente). No hace falta ningún truco: trátalo como un fallo de Newton, que hará bajar el paso. Los simuladores de verdad además **limitan** el cambio de tensión de las uniones entre iteraciones, como hacía el `limitar` del capítulo 21 de *Electrónica analógica*.
</details>

## Para ir más allá

- **No refactorizar en cada paso.** La solución factoriza M en cada paso porque h cambia. Si el factor del paso está cerca de 1 (entre 0,9 y 1,2, por ejemplo), conserva h y la factorización: en Robertson, el número de factorizaciones bajaría a una fracción. Es lo que hacen los integradores de la familia de Gear: el `BDF` de SciPy, con orden hasta 5 y la factorización reutilizada, resolvía Robertson hasta t = 40 con 366 evaluaciones y 33 factorizaciones (la nota del capítulo 16).
- **Orden variable.** Añade BDF3 a BDF5 con coeficientes de paso variable y elige en cada paso el orden que permite el paso más largo, comparando las estimaciones de error de q − 1, q y q + 1. El trapecio, que ngspice usa por defecto, también encaja: su error local se estima igual, con y‴.
- **Más de una incógnita.** Escribe las ecuaciones de un circuito con resistencias, condensadores y diodos por análisis nodal y deja que `jacobiano` haga el resto. Un nudo sin condensador no tiene derivada: el sistema pasa a ser algebraico-diferencial (las ecuaciones de un SPICE son de ese tipo), y BDF lo resuelve con un cambio mínimo, que la matriz de Newton sea C − γ·h·J en lugar de I − γ·h·J.
- **El rectificador, rígido de verdad.** Pon 10 Ω de resistencia en el transformador y un condensador parásito de 1 nF en su salida: la nueva constante de tiempo es de 10 ns, y Dormand-Prince tendría que dar decenas de millones de pasos en 0,2 s. Tu BDF, apenas unos cuantos más que ahora.

## Solución

<details class="ej" markdown="1">
<summary>Solución completa</summary>

```python
DELTA_JAC = 1.5e-8                       # ≈ √(épsilon de la máquina)
TOL_NEWTON = 0.03                        # en unidades de la tolerancia del paso
MAX_NEWTON = 6


def factorizar(a, cuenta=None):
    """LU con pivoteo parcial; devuelve (lu, perm) con L y U en la misma matriz."""
    n = len(a)
    lu, perm = [fila[:] for fila in a], list(range(n))
    for k in range(n):
        p = max(range(k, n), key=lambda i: abs(lu[i][k]))
        if lu[p][k] == 0.0:
            raise ValueError("matriz singular")
        lu[k], lu[p], perm[k], perm[p] = lu[p], lu[k], perm[p], perm[k]
        for i in range(k + 1, n):
            lu[i][k] /= lu[k][k]
            for j in range(k + 1, n):
                lu[i][j] -= lu[i][k] * lu[k][j]
    if cuenta is not None:
        cuenta["factorizaciones"] += 1
    return lu, perm


def resolver(factores, b):
    lu, perm = factores
    n = len(lu)
    x = [b[p] for p in perm]
    for i in range(n):
        x[i] -= sum(lu[i][j] * x[j] for j in range(i))
    for i in reversed(range(n)):
        x[i] = (x[i] - sum(lu[i][j] * x[j] for j in range(i + 1, n))) / lu[i][i]
    return x


def jacobiano(f, t, y, fy, cuenta=None):
    """Diferencias hacia delante: una evaluación de f por columna."""
    n = len(y)
    jac = [[0.0] * n for _ in range(n)]
    for j in range(n):
        d = DELTA_JAC * max(1.0, abs(y[j]))
        movido = list(y)
        movido[j] += d
        fd = f(t, movido)
        for i in range(n):
            jac[i][j] = (fd[i] - fy[i]) / d
    if cuenta is not None:
        cuenta["evaluaciones"] += n
        cuenta["jacobianos"] += 1
    return jac


def coeficientes(orden, h, h_ant):
    """(γ, a, b) de y_(n+1) = γ·h·f(t_(n+1), y_(n+1)) + a·y_n + b·y_(n-1)."""
    if orden == 1:
        return 1.0, 1.0, 0.0
    w = h / h_ant
    return (1 + w) / (1 + 2 * w), (1 + w) ** 2 / (1 + 2 * w), -w * w / (1 + 2 * w)


def diferencia_dividida(ts, ys):
    """f[t0, ..., tk] de cada componente."""
    tabla = [list(y) for y in ys]
    for k in range(1, len(ts)):
        tabla = [[(b - a) / (ts[i + k] - ts[i]) for a, b in zip(tabla[i], tabla[i + 1])]
                 for i in range(len(tabla) - 1)]
    return tabla[0]


def error_local(orden, ts, ys, t, y):
    """Error local estimado: h²·y''/2 (BDF1) o y'''·h²·(h + h')²/(6·(2h + h')) (BDF2)."""
    h = t - ts[-1]
    if orden == 1:
        d2 = diferencia_dividida(ts[-2:] + [t], ys[-2:] + [y])      # y'' ≈ 2·d2
        return [h * h * v for v in d2]
    h_ant = ts[-1] - ts[-2]
    d3 = diferencia_dividida(ts[-3:] + [t], ys[-3:] + [y])          # y''' ≈ 6·d3
    return [v * h * h * (h + h_ant) ** 2 / (2 * h + h_ant) for v in d3]


class Paso:
    """Estado compartido entre pasos: f, tolerancias, jacobiano guardado y contadores."""

    def __init__(self, f, rtol, atol):
        self.f, self.rtol, self.atol = f, rtol, atol
        self.jac, self.jac_reciente = None, False
        self.cuenta = dict.fromkeys(("evaluaciones", "jacobianos", "factorizaciones",
                                     "pasos", "rechazos", "fallos_newton"), 0)

    def evaluar(self, t, y):
        self.cuenta["evaluaciones"] += 1
        return self.f(t, y)

    def newton(self, t, inicio, psi, hg, pesos):
        """Resuelve y - hg·f(t, y) - psi = 0 con Newton simplificado; None si no converge."""
        n = len(inicio)
        if self.jac is None:
            self.jac = jacobiano(self.f, t, inicio, self.evaluar(t, inicio), self.cuenta)
            self.jac_reciente = True
        m = [[(i == j) - hg * self.jac[i][j] for j in range(n)] for i in range(n)]
        factores = factorizar(m, self.cuenta)
        y, anterior = list(inicio), math.inf
        try:
            for _ in range(MAX_NEWTON):
                fy = self.evaluar(t, y)
                d = resolver(factores, [psi[i] + hg * fy[i] - y[i] for i in range(n)])
                y = [a + b for a, b in zip(y, d)]
                norma = math.sqrt(sum((a / w) ** 2 for a, w in zip(d, pesos)) / n)
                if norma < TOL_NEWTON:
                    return y
                if norma > 0.9 * anterior:               # no se acerca: mejor rendirse
                    return None
                anterior = norma
        except OverflowError:                            # una exponencial disparada
            return None
        return None


def bdf(f, intervalo, y0, rtol=1e-6, atol=1e-10, orden=2, h0=1e-6, h_max=math.inf,
        fijo=False):
    """BDF de orden 1 o 2. Devuelve (ts, ys, cuenta)."""
    t0, t_fin = intervalo
    paso = Paso(f, rtol, atol)
    ts, ys, h = [t0], [list(y0)], h0
    while t_fin - ts[-1] > 1e-12 * abs(t_fin):
        h = min(h, h_max, t_fin - ts[-1])
        q = min(orden, len(ts))                          # BDF1 hasta tener dos puntos
        h_ant = ts[-1] - ts[-2] if len(ts) > 1 else h
        y_ant = ys[-2] if len(ys) > 1 else ys[-1]
        gamma, a, b = coeficientes(q, h, h_ant)
        psi = [a * u + b * v for u, v in zip(ys[-1], y_ant)]
        inicio = [u + (u - v) * h / h_ant for u, v in zip(ys[-1], y_ant)]
        pesos = [atol + rtol * abs(v) for v in ys[-1]]
        y = paso.newton(ts[-1] + h, inicio, psi, gamma * h, pesos)
        if y is None:
            paso.cuenta["fallos_newton"] += 1
            if fijo:
                raise ArithmeticError(f"Newton no converge en t = {ts[-1] + h}")
            if paso.jac_reciente:
                h /= 4
            paso.jac = None
            continue
        paso.jac_reciente = False
        if fijo or len(ts) < q + 1:
            norma, exponente = 0.0, 1
        else:
            error = error_local(q, ts, ys, ts[-1] + h, y)
            norma = math.sqrt(sum((e / w) ** 2 for e, w in zip(error, pesos)) / len(y))
            exponente = q + 1
        if norma <= 1.0:
            ts.append(ts[-1] + h)
            ys.append(y)
            paso.cuenta["pasos"] += 1
        else:
            paso.cuenta["rechazos"] += 1
        if not fijo:
            h *= min(2.0, max(0.2, 0.9 * max(norma, 1e-10) ** (-1 / exponente)))
    return ts, ys, paso.cuenta

print(comprobar(factorizar, resolver, jacobiano, bdf))  # => todas las pruebas superadas
```

</details>

Detalles que merece la pena mirar:

- **Lo que cuesta.** En Robertson, cada paso son tres o cuatro evaluaciones de f (una por iteración de Newton) y una factorización; los jacobianos casi no cuentan, porque solo hay tres. Con un sistema de mil ecuaciones, el reparto cambia: un jacobiano por diferencias son mil evaluaciones y una factorización densa, unos 3·10⁸ operaciones, y lo que manda es cuántas veces se factoriza. Por eso los simuladores usan matrices dispersas (en un circuito, cada nudo se conecta con unos pocos) y reutilizan las factorizaciones todo lo que pueden.
- **Contra el capítulo 15, en evaluaciones de f.** El Dormand-Prince de los capítulos 15 y 16, copiado y recortado, sobre los mismos problemas:

```python
DP_C = [0, 1 / 5, 3 / 10, 4 / 5, 8 / 9, 1, 1]
DP_A = [[], [1 / 5], [3 / 40, 9 / 40], [44 / 45, -56 / 15, 32 / 9],
        [19372 / 6561, -25360 / 2187, 64448 / 6561, -212 / 729],
        [9017 / 3168, -355 / 33, 46732 / 5247, 49 / 176, -5103 / 18656],
        [35 / 384, 0, 500 / 1113, 125 / 192, -2187 / 6784, 11 / 84]]
DP_E = [71 / 57600, 0, -71 / 16695, 71 / 1920, -17253 / 339200, 22 / 525, -1 / 40]


def dormand_prince(f, t, y, t_fin, rtol, atol, h=1e-6):
    """Devuelve el número de evaluaciones de f hasta t_fin."""
    ks, evaluaciones = [f(t, y)], 1
    while t < t_fin:
        h = min(h, t_fin - t)
        for fila, c in zip(DP_A[1:], DP_C[1:]):
            ks.append(f(t + c * h, [v + h * sum(a * k[j] for a, k in zip(fila, ks))
                                    for j, v in enumerate(y)]))
        evaluaciones += 6
        nuevo = [v + h * sum(a * k[j] for a, k in zip(DP_A[6], ks)) for j, v in enumerate(y)]
        err = math.sqrt(sum((h * sum(e * k[j] for e, k in zip(DP_E, ks))
                             / (atol + rtol * max(abs(y[j]), abs(nuevo[j])))) ** 2
                            for j in range(len(y))) / len(y))
        if err <= 1:
            t, y, ks = t + h, nuevo, [ks[-1]]
        else:
            ks = ks[:1]
        h *= min(5.0, max(0.2, 0.9 * err ** -0.2 if err > 0 else 5.0))
    return evaluaciones


def robertson(t, y):
    return [-0.04 * y[0] + 1e4 * y[1] * y[2],
            0.04 * y[0] - 1e4 * y[1] * y[2] - 3e7 * y[1] ** 2, 3e7 * y[1] ** 2]


def rectificador(t, y):
    u = 12.7279 * math.sin(100 * math.pi * t) - y[0]
    exponente = min(u / (1.75 * 0.025865), 700.0)    # las etapas de prueba pueden dispararse
    return [(1.2e-9 * (math.exp(exponente) - 1) + 1e-12 * u - y[0] / 1e3) / 220e-6]


rk_rob = dormand_prince(robertson, 0.0, [1.0, 0.0, 0.0], 40.0, 1e-6, 1e-10)
bdf_rob = bdf(robertson, (0.0, 40.0), [1.0, 0.0, 0.0])[2]["evaluaciones"]
rk_rect = dormand_prince(rectificador, 0.0, [0.0], 0.2, 1e-6, 1e-8)
bdf_rect = bdf(rectificador, (0.0, 0.2), [0.0], atol=1e-8, h_max=1e-3)[2]["evaluaciones"]
print(rk_rob, bdf_rob, rk_rect, bdf_rect)
print(rk_rob > 100 * bdf_rob, rk_rect < bdf_rect)  # => True True
```

```text
214327 1400 2563 6578
```

  En Robertson, ciento cincuenta veces menos evaluaciones. En el rectificador, en cambio, gana Dormand-Prince por más del doble. No es un fallo: el modo rápido solo existe mientras el diodo conduce, una pequeña parte de cada periodo, y durante el resto el problema no es rígido y lo que manda es la precisión, donde un método de orden 5 aventaja a uno de orden 2. La rigidez es una propiedad del problema, y del tramo. Lo que hace que un SPICE use siempre métodos implícitos es lo que este circuito no tiene: capacidades parásitas de picofaradios junto a condensadores de microfaradios (la ampliación del rectificador, rígido de verdad), y nudos sin condensador, que convierten el sistema en algebraico-diferencial y dejan a un método explícito sin nada que integrar.
- **Por qué Newton simplificado converge con un jacobiano viejo.** La iteración converge mientras M sea una aproximación razonable de I − γ·h·J; si no lo es, la convergencia pasa de cuadrática a lineal y luego a ninguna, que es justo lo que detecta la condición «la corrección no baja». En los tramos tranquilos, un jacobiano de hace cientos de pasos sigue valiendo, y no recalcularlo es la mayor parte del ahorro.
- **El error estimado es el del paso, no el global.** Con rtol = 10⁻⁶, el error de y1(40) en Robertson es de 1,8·10⁻⁵, veinte veces más. El control del paso acota el error que se comete en cada paso; los errores se acumulan y se propagan con la dinámica del sistema (en Robertson, con un modo lento que los conserva). Si necesitas una precisión final, comprueba con una tolerancia más estricta: con rtol = 10⁻⁸, el error baja a 9·10⁻⁷.
- **El límite de paso es parte del modelo.** El fallo del rectificador sin `h_max` no se ve en ninguna estimación de error: el integrador no puede saber que la fuente va a cambiar de comportamiento si nunca la mira en ese instante. Lo mismo pasa con un pulso corto en una fuente de un SPICE, y por eso ngspice fuerza un punto en cada esquina de una fuente `PULSE` (los *breakpoints*, como los cortes del capítulo 15).
