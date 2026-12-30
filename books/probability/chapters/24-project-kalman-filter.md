# Proyecto final: un filtro de Kalman para el motor

El motor de referencia de *Señales y control* lleva un encoder de 2000 cuentas por vuelta, y el firmware lo lee cada milisegundo. La velocidad que necesita el lazo no se mide: se calcula. Restar las cuentas de dos lecturas seguidas da saltos de 3,14 rad/s, una cuenta por milisegundo, que a 30 rad/s son un 10 %. El capítulo 26 de *Señales y control* lo resolvió con un observador: un modelo de la mecánica que corre al lado del motor, alimentado con la corriente medida y corregido con la posición. Funcionaba, pero tenía dos peajes: hacía falta un sensor de corriente, y los polos del error se elegían a ojo («unos 10 ms»). Si la carga fluctúa, esa elección deja de ser buena, y nada te avisa.

En este proyecto vas a construir un **filtro de Kalman** que estima la posición, la velocidad y una perturbación desconocida a partir de solo dos cosas que el firmware ya tiene: la tensión que aplica y las cuentas del encoder. El modelo es el primer orden identificado en el capítulo 19 de *Señales y control* (K = 45,3 rad/s/V, τ = 13,8 ms); el ruido de medida, la cuantificación del encoder, uniforme y de varianza q²/12; y la ganancia, la que sale de Q y R con las ecuaciones del capítulo 23. Lo compararás con derivar las cuentas y con el observador de *Señales y control*, y aprenderás a sintonizar Q **sin conocer la velocidad real**, mirando solo la innovación. Al final, el filtro extendido (EKF) con un péndulo y un sensor no lineal. Repasa el capítulo 23 (el filtro de Kalman como LMMSE repetido), el 8 (la covarianza de una transformación lineal), el 5 (el error de cuantificación uniforme) y el 17 (autocorrelación y ruido blanco).

!!! nota "Cómo hacer este proyecto"
    Hazlo **sin IA**. Cada etapa tiene pistas plegadas: ábrelas solo si te atascas más de 15 minutos. La solución completa está al final, también plegada. Puedes preguntar dudas de conceptos con el botón de cada sección, pero escribe tú el código. Solo necesitas la biblioteca estándar (`math` y `random`); las matrices son listas de listas, de 3×3 como mucho.

## Qué vas a construir

Las piezas, de abajo arriba:

- `discretizar(ganancia, tau, periodo)`: las matrices A (3×3) y B (3 elementos) del modelo del motor con estado x = [θ, ω, d], exactas para una tensión constante durante el periodo.
- `predecir(x, P, A, B, u, Q)` y `corregir(x, P, H, y, R)`: los dos pasos del filtro para cualquier número de estados y una medida escalar. `corregir` devuelve también la **innovación** e y su varianza predicha S.
- `medir(theta)`: el centro de la cuenta del encoder, y `diferencias(medidas)`: la velocidad por diferencias, la referencia que hay que batir.
- `estimar(medidas, tensiones, q_d)`: el filtro sobre un registro (estados, innovaciones y varianzas), y `diagnostico(innovaciones, varianzas)`, que dice si está bien sintonizado.
- `ekf_pendulo(medidas, lineal=False)`: el filtro extendido de la etapa 6.

```py
tensiones, cargas = perfil()
motor = simular_motor(tensiones, cargas)
medidas = [medir(theta) for theta, _, _ in motor]
estados, innovaciones, varianzas = estimar(medidas, tensiones, q_d=1e-4)
print(estados[-1])                                  # [θ, ω, d]: posición, velocidad y perturbación
print(diagnostico(innovaciones, varianzas))         # (1,07, 0,01): bien sintonizado
```

## El banco: el motor y su encoder

Para saber si un estimador acierta hace falta la verdad, y el banco la da: simula el motor con el modelo físico del capítulo 26 de *Señales y control* (devanado, inercia, fricción seca suavizada con una tangente hiperbólica, fricción viscosa y carga a través de la reductora), con pasos de 10 µs, y devuelve cada milisegundo la posición, la velocidad y la corriente reales. Es más rico que el modelo del filtro, a propósito: el filtro no conoce la fricción seca, ni la inductancia, ni la carga.

La carga tiene dos partes: un escalón de 0,2 N·m en el eje de salida entre el segundo 1 y el 2, y una fluctuación de 0,02 N·m eficaces con 20 ms de correlación, un AR(1) como los del capítulo 17, generada con `random.Random(2026)`. La tensión es de 1,5 V durante dos segundos y de 0,8 V en el último.

`observador_senales` es el observador de tres estados del capítulo 26 de *Señales y control* pasado a Python tal cual: el par sale de la corriente medida con ±10 mA de ruido (de `random.Random(2027)`) y una fricción del modelo un 30 % más baja que la real, con los tres polos del error en p. Con la prueba de allí (1,5 V, 0,2 N·m desde el principio, sin fluctuación), el banco reproduce sus 32,1 rad/s y el 1,32 rad/s de error de las diferencias; el observador da 0,21 en lugar de 0,23 porque el ruido de la corriente sale de otro generador. `simular_pendulo` es para la etapa 6.

```python
import math
import random

R_M, L_M, K_M, J_M = 4.33, 2.34e-3, 0.0218, 1.6e-6     # Ω, H, V·s/rad, kg·m²
TF_M, D_M, REDUCTORA, RENDIMIENTO = 2.5e-3, 1.4e-6, 187.7, 0.72
CUENTAS, PERIODO, SUBPASOS = 2000, 1e-3, 100
Q_ENC = 2 * math.pi / CUENTAS                           # una cuenta, en rad
SIGMA_CARGA, TAU_CARGA = 0.02, 0.02                     # N·m eficaces y s


def perfil():
    tensiones = [1.5] * 2000 + [0.8] * 1000
    cargas = [0.2 if 1000 <= k < 2000 else 0.0 for k in range(3000)]
    return tensiones, cargas


def simular_motor(tensiones, cargas, semilla=2026):
    azar = random.Random(semilla)
    i = w = theta = fluctuacion = 0.0
    alfa = math.exp(-PERIODO / TAU_CARGA)
    h = PERIODO / SUBPASOS
    salida = []
    for v, carga in zip(tensiones, cargas):
        fluctuacion = alfa * fluctuacion + SIGMA_CARGA * math.sqrt(1 - alfa**2) * azar.gauss(0, 1)
        par_carga = (carga + fluctuacion) / (REDUCTORA * RENDIMIENTO)
        for _ in range(SUBPASOS):
            roce = TF_M * math.tanh(w / 2) + D_M * w + par_carga
            i += (v - R_M * i - K_M * w) / L_M * h
            w += (K_M * i - roce) / J_M * h
            theta += w * h
        salida.append((theta, w, i))
    return salida


def observador_senales(medidas, corrientes, p, semilla=2027):
    azar = random.Random(semilla)
    c, q = PERIODO**2 / (2 * J_M), 1 - p
    l1, l3 = 3 * q, q**3 * J_M / PERIODO**2
    l2 = (3 * q * q - c * l3) / PERIODO
    theta = w = d = 0.0
    velocidades = []
    for y, i in zip(medidas, corrientes):
        par = K_M * (i + 0.01 * azar.uniform(-1, 1)) - 0.7 * TF_M * math.tanh(w / 2) - D_M * w
        e, total = y - theta, par + d
        theta += PERIODO * w + c * total + l1 * e
        w += PERIODO / J_M * total + l2 * e
        d += l3 * e
        velocidades.append(w)
    return velocidades


G_PENDULO, LONGITUD, ROCE_PENDULO = 9.81, 0.5, 0.05     # m/s², m, 1/s
T_PENDULO, SUBPASOS_PENDULO = 0.01, 20
SIGMA_POSICION, SIGMA_EMPUJON = 0.02, 0.01              # m y rad/s por muestra


def simular_pendulo(n, angulo, semilla=2026):
    azar = random.Random(semilla)
    w, h, angulos = 0.0, T_PENDULO / SUBPASOS_PENDULO, []
    for _ in range(n):
        for _ in range(SUBPASOS_PENDULO):
            w += (-G_PENDULO / LONGITUD * math.sin(angulo) - ROCE_PENDULO * w) * h
            angulo += w * h
        w += azar.gauss(0, SIGMA_EMPUJON)
        angulos.append(angulo)
    medidas = [LONGITUD * math.sin(a) + azar.gauss(0, SIGMA_POSICION) for a in angulos]
    return angulos, medidas
```

## Las pruebas

Cópialas a tu archivo, después del banco, y llama a `comprobar(discretizar, predecir, corregir, medir, diferencias, estimar, diagnostico, ekf_pendulo)` cuando creas que tienes una etapa terminada. Van en orden, y las de cada etapa fallarán hasta que tengas lo suyo. Todas juntas tardan menos de un segundo.

```python
def comprobar(discretizar, predecir, corregir, medir, diferencias, estimar, diagnostico, ekf_pendulo):
    def rms(estimada, verdad, desde=200):
        pares = list(zip(estimada[desde:], verdad[desde:]))
        return math.sqrt(sum((a - b) ** 2 for a, b in pares) / len(pares))

    # Etapa 1: el modelo discreto, contra una integración fina del continuo
    A, B = discretizar(45.3, 0.0138, PERIODO)
    assert abs(A[1][1] - math.exp(-1 / 13.8)) < 1e-12 and [A[0][2], A[1][2], A[2][2]] == [B[0], B[1], 1.0]
    theta, w, h = 0.0, 10.0, PERIODO / 10_000
    for _ in range(10_000):
        theta, w = theta + w * h, w + (45.3 * (1.5 + 0.2) - w) / 0.0138 * h
    x = [sum(A[i][j] * v for j, v in enumerate([0.0, 10.0, 0.2])) + B[i] * 1.5 for i in range(3)]
    assert abs(x[0] - theta) < 1e-5 and abs(x[1] - w) < 1e-3 and x[2] == 0.2

    # Etapa 2: predecir y corregir, a mano y con datos del propio modelo
    x, P, e, S = corregir([0.0, 0.0], [[4.0, 0.0], [0.0, 1.0]], [1.0, 0.0], 2.0, 4.0)
    assert (x, P, e, S) == ([1.0, 0.0], [[2.0, 0.0], [0.0, 1.0]], 2.0, 8.0)
    x, P = predecir([1.0, 2.0], [[1.0, 0.0], [0.0, 1.0]], [[1.0, 1.0], [0.0, 1.0]], [0.0, 1.0], 3.0,
                    [[0.0, 0.0], [0.0, 0.5]])
    assert x == [3.0, 5.0] and P == [[2.0, 1.0], [1.0, 1.5]]
    azar, R = random.Random(2026), Q_ENC**2 / 12
    Q = [[0.0] * 3, [0.0] * 3, [0.0, 0.0, 1e-4]]
    real, xe, Pe = [0.0, 0.0, -0.5], [0.0, 0.0, 0.0], [[R, 0, 0], [0, 1.0, 0], [0, 0, 1.0]]
    innov, var, err, pw = [], [], [], []
    for k in range(5000):
        xe, Pe, e, S = corregir(xe, Pe, [1.0, 0.0, 0.0], real[0] + azar.gauss(0, math.sqrt(R)), R)
        innov.append(e)
        var.append(S)
        err.append(xe[1] - real[1])
        pw.append(Pe[1][1])
        xe, Pe = predecir(xe, Pe, A, B, 1.5, Q)
        real = [sum(A[i][j] * real[j] for j in range(3)) + B[i] * 1.5 for i in range(3)]
        real[2] += azar.gauss(0, 0.01)
    nis, r1 = diagnostico(innov, var)
    assert 0.92 < nis < 1.08 and abs(r1) < 0.05
    assert 0.85 < sum(v * v for v in err[200:]) / sum(pw[200:]) < 1.15

    # Etapa 3: el encoder como ruido uniforme, blanco solo si el motor gira
    assert medir(0.0) == Q_ENC / 2 and medir(-1e-9) == -Q_ENC / 2 and medir(Q_ENC * 7.2) == Q_ENC * 7.5
    tensiones, cargas = perfil()
    motor = simular_motor(tensiones, cargas)
    medidas = [medir(theta) for theta, _, _ in motor]
    errores = [m - theta for m, (theta, _, _) in zip(medidas, motor)]
    assert 0.95 < sum(v * v for v in errores) / len(errores) / R < 1.08
    lentos = [medir(0.03 * k * PERIODO) - 0.03 * k * PERIODO for k in range(3000)]
    assert diagnostico(lentos, [1.0] * 3000)[1] > 0.9

    # Etapa 4: el motor de verdad, con solo la tensión y las cuentas
    velocidad = [w for _, w, _ in motor]
    estados, innov, var = estimar(medidas, tensiones, 1e-4)
    kalman = rms([s[1] for s in estados], velocidad)
    senales = observador_senales(medidas, [i for _, _, i in motor], 0.9)
    assert kalman < rms(diferencias(medidas), velocidad) / 4 and kalman < rms(senales, velocidad) / 4
    zona = [sum(s[2] for s in estados[a:a + 500]) / 500 for a in (500, 1500, 2500)]
    assert abs(zona[0] + 0.50) < 0.03 and abs(zona[1] - zona[0] + 0.294) < 0.03

    # Etapa 5: sintonizar Q con la innovación, sin conocer la velocidad real
    pruebas = {q: estimar(medidas, tensiones, q) for q in (1e-6, 1e-5, 1e-4, 1e-3, 1e-2)}
    nis = {q: diagnostico(i, v)[0] for q, (_, i, v) in pruebas.items()}
    errores = {q: rms([s[1] for s in e], velocidad) for q, (e, _, _) in pruebas.items()}
    assert min(nis, key=lambda q: abs(nis[q] - 1)) == min(errores, key=errores.get) == 1e-4
    assert diagnostico(*pruebas[1e-6][1:])[1] > 0.5 and abs(diagnostico(innov, var)[1]) < 0.05

    # Etapa 6: el filtro extendido con un péndulo y un sensor no lineal
    for angulo, cota in ((0.2, 1.2), (1.2, 0.3)):
        angulos, posiciones = simular_pendulo(1000, angulo)
        extendido = rms(ekf_pendulo(posiciones), angulos, 0)
        assert extendido < 0.05 and extendido < cota * rms(ekf_pendulo(posiciones, lineal=True), angulos, 0)
    return "todas las pruebas superadas"
```

## Etapa 1: el modelo discreto

El filtro necesita un modelo que diga cómo pasa el estado de una muestra a la siguiente. El del capítulo 19 de *Señales y control* relaciona la velocidad del eje del motor con la tensión: ω' = (K·u − ω)/τ, con K = 45,3 rad/s/V y τ = 13,8 ms. Le faltan cosas que el banco sí tiene: la zona muerta de 0,5 V de la fricción seca, la carga, la fluctuación. Todas actúan como una tensión que se suma o se resta a la aplicada, así que el modelo las junta en una **perturbación equivalente** d, en voltios, que se suma a u:

ω' = (K·(u + d) − ω)/τ,  θ' = ω,  d' = 0

d no es constante (la carga cambia), pero el modelo no sabe cómo cambia, y lo más honrado es decir eso: d sigue igual salvo un empujón aleatorio en cada muestra, un paseo aleatorio (capítulo 17) cuya varianza por paso, q_d, será el único número que hay que sintonizar.

Con u y d constantes durante un periodo T, la ecuación de la velocidad tiene solución exacta (capítulo 3 de *Ecuaciones diferenciales*): ω se acerca a K·(u + d) con el factor a = e^(−T/τ). Integrando ω se obtiene θ:

ω[k + 1] = a·ω[k] + K·(1 − a)·(u + d)
θ[k + 1] = θ[k] + τ·(1 − a)·ω[k] + K·(T − τ·(1 − a))·(u + d)

`discretizar` devuelve A, con las filas de θ, ω y d, y B, la columna de la tensión. Como d entra igual que u, la tercera columna de A es B con un 1 abajo. La prueba compara un paso del modelo discreto con una integración del continuo en 10.000 pasos de Euler.

<details class="ej" markdown="1">
<summary>Pista: de dónde sale el término de θ</summary>

En el intervalo, ω(t) = K·(u + d) + (ω[k] − K·(u + d))·e^(−t/τ). Integra de 0 a T: el término constante da K·(u + d)·T y la exponencial, (ω[k] − K·(u + d))·τ·(1 − a). Agrupa lo que multiplica a ω[k] y lo que multiplica a (u + d). Por qué no Euler: con T = 1 ms y τ = 13,8 ms, Euler da 1 − a = T/τ = 0,0725 en lugar de 0,0699, un 3,7 % de más en el término de la tensión, y ese error se convertiría en un sesgo que d tendría que absorber.
</details>

## Etapa 2: predecir y corregir

Son las ecuaciones del capítulo 23 con matrices, para una medida escalar y = H·x + v con Var(v) = R:

- **Predecir**: x⁻ = A·x + B·u y P⁻ = A·P·Aᵀ + Q. La covarianza de A·x es A·P·Aᵀ (capítulo 8), y Q suma la incertidumbre nueva que el modelo no explica.
- **Corregir**: la innovación e = y − H·x⁻, su varianza S = H·P⁻·Hᵀ + R, la ganancia K = P⁻·Hᵀ/S, y x = x⁻ + K·e, P = P⁻ − K·H·P⁻.

Con una sola medida, S es un número y no hay que invertir ninguna matriz.

La prueba hace dos cuentas a mano y después genera 5000 muestras con el propio modelo discreto, con empujones aleatorios en d y ruido de medida gaussiano de varianza R (`random.Random(2026)`). Ahí el filtro es el óptimo, y se tiene que cumplir lo que dice la teoría: el error real de la velocidad tiene la varianza que promete P[1][1]; la innovación normalizada, e/√S, tiene varianza 1; y es blanca, sin correlación de una muestra a la siguiente.

<details class="ej" markdown="1">
<summary>Pista: por qué la innovación tiene que ser blanca</summary>

La innovación es la parte de la medida que la predicción no podía saber. Si la innovación de hoy estuviera correlada con la de ayer, la de ayer diría algo sobre la de hoy, y un filtro mejor lo habría usado para predecir. En el filtro óptimo no queda nada aprovechable: es el principio de ortogonalidad del capítulo 23, aplicado al pasado entero.
</details>

<details class="ej" markdown="1">
<summary>Pista: el parámetro que vas a necesitar en la etapa 6</summary>

En el filtro extendido, la predicción de la medida no es H·x⁻, sino una función no lineal h(x⁻), mientras que H es su derivada. Deja que `corregir` acepte la predicción de la medida como argumento opcional y use H·x⁻ si no se la dan.
</details>

## Etapa 3: el encoder como ruido

El firmware no ve θ: ve la cuenta, el entero ⌊θ/q⌋ con q = 2π/2000 rad. La mejor posición que se puede dar con esa cuenta es el centro del escalón, (cuenta + ½)·q: el error queda entre −q/2 y q/2. Si el motor gira lo bastante y de forma algo irregular, el sitio donde cae θ dentro del escalón es «cualquiera», y el error es uniforme (capítulo 5), con media cero y varianza q²/12. Esa es la R del filtro: R = q²/12, sin tener que medir nada, solo porque se sabe cómo funciona el sensor.

Pero la cuantificación es una función determinista de θ, no ruido, y el filtro supone ruido blanco. La prueba mira las dos caras: con el motor del banco girando, la varianza del error está a un 5 % de q²/12; casi parado, a 0,03 rad/s, el error es un diente de sierra lentísimo, con una correlación a un paso de más de 0,9. Ahí el filtro recibe muestra tras muestra el mismo error, lo cree independiente y se fía de más.

<details class="ej" markdown="1">
<summary>Pista: el centro, también con ángulos negativos</summary>

`math.floor` redondea hacia abajo también con negativos (`math.floor(-0.3)` es −1), que es lo que hace un contador de cuadratura: la cuenta −1 va de −q a 0. `int()` redondearía hacia cero y juntaría dos escalones en uno, el doble de ancho.
</details>

## Etapa 4: el motor de verdad

`estimar` monta el filtro con A y B de la etapa 1, H = [1, 0, 0], R = q²/12 y Q con un solo elemento distinto de cero, q_d en la casilla de d. Empieza con x = [0, 0, 0] y una P grande en ω y d (no se sabe nada) y pequeña en θ (el motor arranca en la cuenta 0). En cada muestra, corrige con la medida y predice la siguiente con la tensión que se va a aplicar. `diferencias` es lo que avanza la posición medida entre dos lecturas, dividido entre T.

Con q_d = 10⁻⁴ V² por muestra, la prueba exige que el filtro se equivoque, en error eficaz desde los 200 ms, menos de la cuarta parte que las diferencias y que el observador de *Señales y control* con sus polos en 0,9. Y comprueba algo que el filtro no sabe que está calculando: el valor medio de d. Sin carga, d sale en −0,50 V, la zona muerta de la fricción seca que el capítulo 19 de *Señales y control* calculó como R·T_F/k. Con la carga de 0,2 N·m, d baja otros 0,29 V: el par de la carga reflejado en el eje del motor, 0,2/(187,7·0,72) = 1,48 mN·m, multiplicado por R/k = 199 V/(N·m). El filtro, sin que nadie se lo haya dicho, está midiendo la fricción y la carga.

<details class="ej" markdown="1">
<summary>Pista: el orden de corregir y predecir</summary>

La medida k corrige la predicción k, hecha con la tensión del periodo anterior. Si predices antes de corregir, usas una tensión que todavía no ha actuado y la estimación sale adelantada un milisegundo.
</details>

<details class="ej" markdown="1">
<summary>Pista: la primera diferencia</summary>

Antes de la primera medida, el motor estaba en el centro de la cuenta 0, q/2. Si restas cero, la primera velocidad sale con media cuenta de más.
</details>

## Etapa 5: sintonizar con la innovación

R sale del sensor; Q es una confesión de cuánto se equivoca el modelo, y en el capítulo 26 de *Señales y control* se ajustaba «probando». Probando, ¿contra qué? En la mesa no tienes la velocidad real para calcular el error. Lo que sí tienes es la innovación, y la etapa 2 dijo cómo es la de un filtro bien sintonizado: varianza la que predice S, y blanca. `diagnostico` mide las dos cosas sobre e/√S, descartando el arranque: la media de su cuadrado (el NIS, *normalized innovation squared*), que debe estar cerca de 1, y su autocorrelación a un paso, que debe estar cerca de 0.

Con q_d demasiado pequeño, el filtro tarda en seguir a la carga y la innovación se queda varias muestras seguidas del mismo signo: correlación positiva, y NIS mayor que 1, porque se sorprende más de lo previsto. Con q_d demasiado grande, persigue el ruido de cada medida: correlación negativa (lo que sobra en una muestra se devuelve en la siguiente) y NIS menor que 1. La prueba barre q_d de 10⁻⁶ a 10⁻² y exige que el q_d con el NIS más cercano a 1 sea el que da menos error real. Es decir: **la innovación encuentra la mejor sintonía sin conocer la verdad**.

<details class="ej" markdown="1">
<summary>Pista: la autocorrelación de un registro</summary>

Resta la media y divide la suma de productos de cada valor con el siguiente entre la suma de cuadrados, como el estimador del capítulo 17. Con 2800 muestras independientes, el valor sale de ±2/√2800 ≈ ±0,04 por puro azar en el 95 % de los casos: un 0,01 es ruido; un 0,4, no.
</details>

## Etapa 6: el filtro extendido

Hasta aquí, A, B y H eran fijas. Muchos problemas no son lineales. Un péndulo de 0,5 m que oscila con amplitudes grandes obedece φ'' = −(g/L)·sin φ − b·φ', y una cámara que lo mira de frente no ve el ángulo, sino la posición horizontal de la masa, x = L·sin φ, con 2 cm de ruido. Con φ pequeño, sin φ ≈ φ y el problema es lineal; con 1,2 rad (69°), L·φ se pasa un 29 % de L·sin φ, y el periodo de verdad es un 10 % más largo que el de las oscilaciones pequeñas.

El **filtro de Kalman extendido** usa el modelo no lineal para predecir la media y una linealización para propagar la covarianza:

- Predicción: x⁻ = f(x), con el paso de Euler del péndulo (T = 10 ms), y P⁻ = F·P·Fᵀ + Q, con F la jacobiana de f en x: [[1, T], [−T·(g/L)·cos φ, 1 − T·b]].
- Corrección: e = y − L·sin φ⁻, con H = [L·cos φ⁻, 0], la derivada de la medida en la predicción.

Es una apuesta: si el error es pequeño frente a la curvatura, la linealización vale; si no, P deja de describir el error y el filtro puede perderse sin avisar. `ekf_pendulo` lo implementa con `corregir` y `predecir`, y con `lineal=True`, el filtro lineal de ángulos pequeños, el que saldría de aproximar sin φ por φ. La prueba exige que los dos acierten con 0,2 rad y que, con 1,2 rad, el extendido se equivoque menos de 0,05 rad y menos de un tercio que el lineal.

<details class="ej" markdown="1">
<summary>Pista: reutilizar predecir con una jacobiana</summary>

En el filtro extendido, la media se predice con f y la covarianza con F: calcula x⁻ tú mismo y usa `predecir` solo para la covarianza, con F como A. Calcula F con el x corregido, antes de sobrescribirlo.
</details>

## Para ir más allá

- **El cuarto estado.** El modelo ignora el retardo de 0,57 ms que el capítulo 19 de *Señales y control* atribuyó a la inductancia. Añade la corriente como estado, con la ecuación eléctrica, y mira si el error baja y si cambia el q_d óptimo.
- **Pasar por cero.** Invertir el giro hace que d salte de −0,5 a +0,5 V de golpe, y el paseo aleatorio con q_d = 10⁻⁴ tarda en seguirlo. Prueba un perfil que invierta el giro y compara tres arreglos: q_d mayor, un q_d que crece cuando el NIS de las últimas muestras se dispara, y un EKF con la fricción tanh dentro del modelo.
- **En el ATmega.** En régimen, P y K dejan de cambiar: el filtro es un observador con ganancias fijas, tres multiplicaciones y tres sumas por muestra. Calcula K en el PC y pásalo a coma fija como el observador del capítulo 26 de *Señales y control*.
- **Máxima verosimilitud.** Con innovaciones normales e independientes, la log-verosimilitud es −½·Σ(ln S[k] + e[k]²/S[k]) más una constante (capítulo 12). Maximízala sobre q_d y compárala con el NIS.

## Solución

<details class="ej" markdown="1">
<summary>Solución completa</summary>

```python
def producto(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(len(b))) for j in range(len(b[0]))] for i in range(len(a))]


def traspuesta(a):
    return [list(fila) for fila in zip(*a)]


def discretizar(ganancia, tau, periodo):
    a = math.exp(-periodo / tau)
    b_w = ganancia * (1 - a)
    b_theta = ganancia * (periodo - tau * (1 - a))
    A = [[1.0, tau * (1 - a), b_theta], [0.0, a, b_w], [0.0, 0.0, 1.0]]
    return A, [b_theta, b_w, 0.0]


def predecir(x, P, A, B, u, Q):
    x = [sum(A[i][j] * x[j] for j in range(len(x))) + B[i] * u for i in range(len(x))]
    P = producto(producto(A, P), traspuesta(A))
    return x, [[P[i][j] + Q[i][j] for j in range(len(x))] for i in range(len(x))]


def corregir(x, P, H, y, R, prediccion=None):
    n = len(x)
    PH = [sum(P[i][j] * H[j] for j in range(n)) for i in range(n)]
    S = sum(H[i] * PH[i] for i in range(n)) + R
    e = y - (sum(H[i] * x[i] for i in range(n)) if prediccion is None else prediccion)
    K = [v / S for v in PH]
    x = [x[i] + K[i] * e for i in range(n)]
    P = [[P[i][j] - K[i] * PH[j] for j in range(n)] for i in range(n)]
    return x, P, e, S


def medir(theta):
    return (math.floor(theta / Q_ENC) + 0.5) * Q_ENC


def diferencias(medidas):
    return [(y - antes) / PERIODO for antes, y in zip([0.5 * Q_ENC] + medidas, medidas)]


def estimar(medidas, tensiones, q_d, ganancia=45.3, tau=0.0138):
    A, B = discretizar(ganancia, tau, PERIODO)
    Q = [[0.0] * 3, [0.0] * 3, [0.0, 0.0, q_d]]
    x, P = [0.0, 0.0, 0.0], [[Q_ENC**2, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]]
    estados, innovaciones, varianzas = [], [], []
    for y, u in zip(medidas, tensiones):
        x, P, e, S = corregir(x, P, [1.0, 0.0, 0.0], y, Q_ENC**2 / 12)
        estados.append(x)
        innovaciones.append(e)
        varianzas.append(S)
        x, P = predecir(x, P, A, B, u, Q)
    return estados, innovaciones, varianzas


def diagnostico(innovaciones, varianzas, descartar=200):
    z = [e / math.sqrt(s) for e, s in zip(innovaciones[descartar:], varianzas[descartar:])]
    nis = sum(v * v for v in z) / len(z)
    media = sum(z) / len(z)
    r1 = sum((a - media) * (b - media) for a, b in zip(z, z[1:])) / sum((v - media) ** 2 for v in z)
    return nis, r1


def ekf_pendulo(medidas, lineal=False):
    g_l, T = G_PENDULO / LONGITUD, T_PENDULO
    Q = [[0.0, 0.0], [0.0, SIGMA_EMPUJON**2]]
    x = [math.asin(max(-1.0, min(1.0, medidas[0] / LONGITUD))), 0.0]
    P = [[0.01, 0.0], [0.0, 1.0]]
    angulos = []
    for y in medidas:
        seno, coseno = (x[0], 1.0) if lineal else (math.sin(x[0]), math.cos(x[0]))
        x, P, _, _ = corregir(x, P, [LONGITUD * coseno, 0.0], y, SIGMA_POSICION**2,
                              prediccion=LONGITUD * seno)
        angulos.append(x[0])
        seno, coseno = (x[0], 1.0) if lineal else (math.sin(x[0]), math.cos(x[0]))
        F = [[1.0, T], [-T * g_l * coseno, 1 - T * ROCE_PENDULO]]
        x = [x[0] + T * x[1], x[1] + T * (-g_l * seno - ROCE_PENDULO * x[1])]
        _, P = predecir([0.0, 0.0], P, F, [0.0, 0.0], 0.0, Q)
    return angulos


print(comprobar(discretizar, predecir, corregir, medir, diferencias, estimar, diagnostico, ekf_pendulo))  # => todas las pruebas superadas
```

</details>

Detalles que merece la pena mirar:

- **Una sola `corregir` para todo.** Con la medida escalar, la misma función sirve para el motor (H fija) y para el péndulo (H y la predicción de la medida recalculadas en cada muestra).
- **P no depende de las medidas.** En el filtro lineal, P y K evolucionan igual sea cual sea el registro: se pueden calcular antes, y en régimen son constantes. Es lo que permite llevar el filtro a un microcontrolador con ganancias fijas. En el extendido, no: H y F dependen de la estimación, y P con ellas.

**Las cuatro velocidades.** El error eficaz desde los 200 ms, con los dos polos del observador de *Señales y control*, el de allí (0,9) y el mejor de un barrido (0,7):

```python
tensiones, cargas = perfil()
motor = simular_motor(tensiones, cargas)
medidas = [medir(theta) for theta, _, _ in motor]
velocidad = [w for _, w, _ in motor]
corrientes = [i for _, _, i in motor]


def error_eficaz(estimada, verdad, desde=200):
    pares = list(zip(estimada[desde:], verdad[desde:]))
    return math.sqrt(sum((a - b) ** 2 for a, b in pares) / len(pares))


estados, innovaciones, varianzas = estimar(medidas, tensiones, 1e-4)
errores = {"diferencias": error_eficaz(diferencias(medidas), velocidad),
           "observador 0,9": error_eficaz(observador_senales(medidas, corrientes, 0.9), velocidad),
           "observador 0,7": error_eficaz(observador_senales(medidas, corrientes, 0.7), velocidad),
           "Kalman": error_eficaz([s[1] for s in estados], velocidad)}
print({nombre: round(valor, 2) for nombre, valor in errores.items()})  # => {'diferencias': 1.32, 'observador 0,9': 1.27, 'observador 0,7': 0.39, 'Kalman': 0.25}
```

Las diferencias se equivocan 1,32 rad/s, casi lo que predice restar dos errores de cuantificación independientes: (q/T)/√6 = 1,28 rad/s. El observador con los polos en 0,9, que en *Señales y control* daba 0,23 rad/s con la carga constante, aquí se queda en 1,27: con la carga fluctuando, unos 10 ms de constante de tiempo son demasiado lentos para seguirla. Con los polos en 0,7 baja a 0,39, pero para saberlo hay que conocer la velocidad real. El filtro de Kalman, con 0,25 rad/s, gana a los dos sin sensor de corriente.

![Gráfica de la velocidad del motor frente al tiempo, de 950 a 1100 milisegundos, alrededor del escalón de carga de 0,2 N·m en el instante 1000, con el eje vertical de 26 a 50 rad/s. La velocidad real, en azul, ronda los 46 rad/s, baja a unos 34 en los 25 ms que siguen al escalón y se asienta hacia 32, con una ondulación lenta por la fluctuación de la carga. Las diferencias de cuentas, puntos grises, saltan entre dos valores separados 3,14 rad/s, por encima y por debajo de la real. El observador con los polos en 0,9, en trazo negro discontinuo, empieza a bajar unos 10 ms tarde y va hasta 6 rad/s por encima de la real; no la alcanza hasta pasados unos 50 ms. El filtro de Kalman, en amarillo, va pegado a la real en todo el tramo, con apenas un par de milisegundos de retraso en la bajada.](figures/24-prob-kalman-speed.svg "El escalón de carga: las diferencias saltan, el observador lento se queda atrás y el filtro de Kalman sigue a la velocidad real")

¿Y lo que promete el filtro? En régimen, P[1][1] es la varianza que el filtro cree tener en la velocidad, y d, en cada tramo, lo que ha estimado de perturbación:

```python
A, B = discretizar(45.3, 0.0138, PERIODO)
x, P = [0.0] * 3, [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]]
for _ in range(3000):
    x, P, _, _ = corregir(x, P, [1.0, 0.0, 0.0], 0.0, Q_ENC**2 / 12)
    regimen = P
    x, P = predecir(x, P, A, B, 0.0, [[0.0] * 3, [0.0] * 3, [0.0, 0.0, 1e-4]])
tramos = [sum(s[2] for s in estados[a:a + 500]) / 500 for a in (500, 1500, 2500)]
print(round(math.sqrt(regimen[1][1]), 3), [round(d, 3) for d in tramos])  # => 0.237 [-0.504, -0.801, -0.497]
```

Promete 0,237 rad/s y consigue 0,25: su incertidumbre es creíble. Y d sale en −0,50 V sin carga, a 1,5 y a 0,8 V (la zona muerta no depende de la tensión), y en −0,80 V con la carga: los 0,29 V de la etapa 4.

**El barrido de q_d.** Lo que haría un ingeniero en la mesa, con lo que tiene (el NIS y la correlación de la innovación) y, al lado, lo que no tendría (el error real):

```python
for q_d in (1e-6, 1e-5, 1e-4, 1e-3, 1e-2):
    e, i, v = estimar(medidas, tensiones, q_d)
    nis, r1 = diagnostico(i, v)
    print(f"{q_d:.0e}", round(error_eficaz([s[1] for s in e], velocidad), 3), round(nis, 2), round(r1, 2))
```

```text
1e-06 0.581 7.12 0.85
1e-05 0.352 1.91 0.44
1e-04 0.253 1.07 0.01
1e-03 0.321 0.9 -0.17
1e-02 0.544 0.8 -0.28
```

El error real dibuja una U con el fondo en 10⁻⁴, y justo ahí el NIS vale 1,07 y la correlación, 0,01: la innovación tiene la varianza que el filtro predice y no le queda nada aprovechable. A la izquierda, el filtro se fía demasiado del modelo: innovaciones siete veces mayores de lo previsto y correladas a 0,85, la firma de un filtro que va por detrás. A la derecha, se fía demasiado de las medidas: NIS por debajo de 1 y correlación negativa, la firma de un filtro que persigue el ruido.

![Tres gráficas, una encima de otra, frente al ruido de proceso q_d en escala logarítmica de 10⁻⁶ a 10⁻² voltios al cuadrado por muestra, con una línea vertical discontinua en 10⁻⁴. Arriba, el error eficaz real de la velocidad, de 0 a 0,7 rad/s: una curva en U que baja de 0,58 a un mínimo de 0,25 en 10⁻⁴ y sube hasta 0,54. En medio, el NIS de la innovación, en escala logarítmica de 0,3 a 10: baja de 7,1 a 0,8 y pasa por 1 cerca de 10⁻⁴. Abajo, la autocorrelación a un paso de la innovación, en amarillo, de −0,4 a 1: baja de 0,85 a −0,28 y cruza el cero en 10⁻⁴.](figures/24-prob-kalman-tuning.svg "Sintonizar sin conocer la verdad: donde la innovación tiene la varianza prevista y es blanca, el error real es mínimo")

**El filtro como observador.** En régimen, el error de estimación evoluciona como e[k + 1] = A·(I − K·H)·e[k], y los autovalores de esa matriz son los polos del observador equivalente. Con numpy, una sola vez:

```py
import numpy as np
x, P = [0.0] * 3, [[1.0, 0, 0], [0, 1.0, 0], [0, 0, 1.0]]
for _ in range(3000):
    x, P = predecir(x, P, A, B, 0.0, [[0.0] * 3, [0.0] * 3, [0.0, 0.0, 1e-4]])
    _, P_siguiente, _, S = corregir(x, P, [1.0, 0.0, 0.0], 0.0, Q_ENC**2 / 12)
    K = [P[i][0] / S for i in range(3)]
    P = P_siguiente
polos = np.linalg.eigvals(np.array(A) @ (np.eye(3) - np.outer(K, [1.0, 0.0, 0.0])))
print([round(k, 3) for k in K], np.round(polos, 3), np.round(abs(polos), 3))
```

```text
[0.448, 132.088, 8.192] [0.813+0.237j 0.813-0.237j 0.716+0.j   ] [0.846 0.846 0.716]
```

Un polo real en 0,72 y dos complejos de módulo 0,85: no tres polos iguales, como el observador de *Señales y control*, sino los que piden Q y R. Coincide con lo que encontró el barrido del observador (0,7 era mejor que 0,9), pero sin conocer la velocidad real.

**El péndulo.** El error eficaz del ángulo, en radianes, sacándolo directamente de la medida con un arcoseno, con el filtro lineal y con el extendido, para tres amplitudes:

```python
for angulo in (0.2, 0.6, 1.2):
    angulos, posiciones = simular_pendulo(1000, angulo)
    directo = [math.asin(max(-1.0, min(1.0, y / LONGITUD))) for y in posiciones]
    lineal, extendido = ekf_pendulo(posiciones, lineal=True), ekf_pendulo(posiciones)
    print(angulo, [round(error_eficaz(a, angulos, 0), 3) for a in (directo, lineal, extendido)])
```

```text
0.2 [0.041, 0.009, 0.009]
0.6 [0.044, 0.021, 0.015]
1.2 [0.063, 0.136, 0.034]
```

Con 0,2 rad, los dos filtros son iguales y cuatro veces mejores que la medida directa. Con 1,2 rad, el lineal se equivoca 0,136 rad, el doble que no filtrar nada: lee cada medida como L·φ en lugar de L·sin φ, así que se queda corto en los extremos, y su modelo, un 10 % más rápido que el péndulo, lo adelanta. El extendido, con el seno dentro del modelo, se queda en 0,034.

![Gráfica del ángulo del péndulo frente al tiempo, de 0 a 3 segundos, con el eje vertical de −1,5 a 1,5 radianes, para una amplitud inicial de 1,2 rad. El ángulo real, en azul, oscila con un periodo de unos 1,56 s y extremos de entre 1,15 y 1,2 rad. El filtro extendido, en amarillo, va pegado al real. El filtro lineal, en gris discontinuo, se queda corto en los extremos, con unos 0,95 rad, y va adelantado: cruza el cero antes que el real en cada oscilación.](figures/24-prob-ekf-pendulum.svg "Con amplitudes grandes, el filtro lineal se adelanta; el extendido, con el seno en el modelo, sigue al péndulo")

El libro termina con la idea con la que empezó: lo que no se conoce del todo se describe con una media y una varianza, y hay una regla para actualizarlas cuando llega información nueva.
