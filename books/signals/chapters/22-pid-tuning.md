# Sintonizar un PID

Un PID tiene tres números, y elegirlos es la parte del control que más tiempo se lleva en la práctica. El capítulo 20 usó un PI de Kp = 2 W/K y Ti = 120 s «razonable» sin decir de dónde salía; el 21 midió sus márgenes. Este capítulo explica cómo se llega a esos números desde el modelo de la planta, con los métodos que usa la industria, y qué compromiso esconde cada uno.

Verás los dos métodos de **Ziegler y Nichols** (el de la curva de reacción y el de la oscilación en lazo cerrado), la variante segura de este último con un **relé**, la sintonía **lambda** o **IMC** y la regla **SIMC** de Skogestad, que es de donde sale el PI de referencia. Los compararás sobre la planta térmica con cuatro números: sobreoscilación, rechazo de perturbaciones, margen de fase y sensibilidad máxima. Y terminarás con un procedimiento **a mano** para cuando no hay modelo, y con la sintonía del lazo de velocidad del motor. Todo parte de la identificación del capítulo 19: **K = 5,0 K/W, τ = 300 s y θ = 15 s**.

## Las herramientas

Los cálculos de este capítulo usan las piezas de los dos anteriores, sin cambios: la planta térmica de dos polos con el actuador limitado, el PID estándar con la derivada filtrada sobre la medida y la integración condicional (capítulo 20), y la función que calcula el cruce, los márgenes y la sensibilidad máxima sobre el FOPDT con su retardo exacto (capítulo 21). Además, una versión del ensayo del capítulo 20 que añade la **integral del error absoluto** (IAE) tras el ventilador, la medida más usada del rechazo de perturbaciones: el área entre la medida y la consigna, en K·s. Cuanto menor, mejor.

```python
import cmath
import math

RTH, C_TH, TAU_S, T_AMB, P_LIM = 5.0, 60.0, 15.0, 25.0, 10.08   # planta térmica (capítulo 18)
K_P, TAU_P, THETA_P = 5.0, 300.0, 15.0                           # su FOPDT (capítulo 19)

def simular(control, t_fin=3000.0, dt=0.1, ref=50.0, t0=T_AMB, ventilador=None):
    t_dis = t_sen = t0
    rth, salida = RTH, []
    for n in range(round(t_fin / dt)):
        t = n * dt
        if ventilador is not None and t >= ventilador:
            rth = 3.5
        r = ref(t) if callable(ref) else ref
        p = min(max(control(r, t_sen, dt), 0.0), P_LIM)
        t_dis += dt * (p - (t_dis - T_AMB) / rth) / C_TH
        t_sen += dt * (t_dis - t_sen) / TAU_S
        salida.append((t + dt, t_dis, t_sen, p))
    return salida

class PID:
    def __init__(self, kp, ti=math.inf, td=0.0, n=10.0, b=1.0, i0=0.0):
        self.kp, self.ti, self.td, self.n, self.b = kp, ti, td, n, b
        self.i, self.d, self.y_previa = i0, 0.0, None

    def __call__(self, r, y, dt):
        e = r - y
        if self.td > 0 and self.y_previa is not None:
            tf = self.td / self.n
            self.d = (tf * self.d - self.kp * self.td * (y - self.y_previa)) / (tf + dt)
        self.y_previa = y
        u = self.kp * (self.b * r - y) + self.i + self.d
        if not ((u > P_LIM and e > 0) or (u < 0 and e < 0)):
            self.i += self.kp * dt / self.ti * e
        return u

def ensayo(kp, ti=math.inf, td=0.0, dt=0.1):
    """Escalón 48 → 50 °C a los 100 s y ventilador a los 1500 s: pico, establecimiento, hueco, IAE."""
    r = simular(PID(kp, ti, td, i0=4.6), dt=dt, ref=lambda t: 48.0 if t < 100 else 50.0,
                t0=48.0, ventilador=1500.0)
    sube = [x for x in r if 100 < x[0] < 1500]
    baja = [x for x in r if x[0] >= 1500]
    asentado = max(x[0] for x in sube if abs(x[2] - 50) > 0.04) - 100
    iae = sum(abs(50 - x[2]) * dt for x in baja)
    return round(max(x[2] for x in sube), 2), round(asentado), round(min(x[2] for x in baja), 2), round(iae)

def g_planta(w, theta=THETA_P):
    s = 1j * w
    return K_P * cmath.exp(-theta * s) / (TAU_P * s + 1)

def pid_s(w, kp, ti=math.inf, td=0.0, n=10.0):
    s = 1j * w
    return kp * (1 + 1 / (ti * s) + td * s / (1 + td * s / n))

def margenes(lazo, w_min=1e-5, w_max=10.0, puntos=8000):
    ws = [w_min * (w_max / w_min) ** (k / puntos) for k in range(puntos + 1)]
    fases, previa = [], None
    for w in ws:
        p = math.degrees(cmath.phase(lazo(w)))
        if previa is not None:
            p -= 360 * round((p - previa) / 360)
        fases.append(p)
        previa = p
    modulos = [abs(lazo(w)) for w in ws]
    ic = next(i for i in range(1, len(ws)) if modulos[i - 1] >= 1 > modulos[i])
    ig = next((i for i in range(1, len(ws)) if fases[i - 1] > -180 >= fases[i]), None)
    mg = math.inf if ig is None else -20 * math.log10(modulos[ig])
    return ws[ic], 180 + fases[ic], mg, max(1 / abs(1 + lazo(w)) for w in ws)

def robustez(kp, ti=math.inf, td=0.0, theta=THETA_P):
    """Margen de fase (°) y sensibilidad máxima del diseño sobre el FOPDT."""
    _, mf, _, ms = margenes(lambda w: pid_s(w, kp, ti, td) * g_planta(w, theta))
    return round(mf, 1), round(ms, 2)

print(ensayo(2.0, 120.0), robustez(2.0, 120.0))  # => (50.33, 262, 49.15, 129) (52.5, 1.65)
```

El PI de referencia: 0,33 K de pico en el escalón de 2 K, 262 s para asentarse, un hueco de 0,85 K con el ventilador y un IAE de 129 K·s; 52,5° de margen de fase y Ms = 1,65. Son los números con los que se compara todo lo que viene.

## Qué se le pide a un lazo

Antes de sintonizar hay que saber qué se quiere, porque los objetivos tiran en direcciones opuestas:

- **Seguir la consigna**: llegar deprisa y sin pasarse demasiado. Se mide con la sobreoscilación y el tiempo de establecimiento.
- **Rechazar perturbaciones**: que el ventilador, el ambiente o la carga muevan la salida lo menos posible y durante el menor tiempo. Se mide con el hueco y el IAE.
- **Robustez**: que el lazo siga portándose bien si la planta no es exactamente la del modelo. Se mide con los márgenes y, mejor, con Ms (capítulo 21).
- **Esfuerzo del actuador y ruido**: que el mando no salte con cada escalón del ADC ni pase la vida saturado.

Las tres primeras se pelean: rechazar mejor las perturbaciones pide más ganancia, y más ganancia es menos margen. Como el capítulo 20 vio con la ponderación de la consigna, el seguimiento se puede separar en parte (con b o con una rampa de consigna, capítulo 25); lo que no se puede separar es el compromiso entre **rechazo de perturbaciones y robustez**. Cada método de sintonía elige un punto de esa curva.

En la planta térmica, las perturbaciones (el aire, el ambiente) son lo habitual y la consigna cambia poco: un horno se ajusta una vez y se deja. Eso inclina hacia rechazar bien las perturbaciones, con la robustez como límite.

## Ziegler y Nichols: la curva de reacción

En 1942, John Ziegler y Nathaniel Nichols, de la Taylor Instrument Company, publicaron *Optimum Settings for Automatic Controllers*, dos recetas que siguen en los manuales ochenta años después. La primera parte de la respuesta de la planta a un escalón, la **curva de reacción**, resumida en la pendiente máxima y el retardo aparente. Con el FOPDT, la pendiente máxima normalizada es K/τ y el producto que importa, a = K·θ/τ. Las reglas:

| Controlador | Kp | Ti | Td |
|---|---|---|---|
| P | 1/a | — | — |
| PI | 0,9/a | 3,33·θ | — |
| PID | 1,2/a | 2·θ | 0,5·θ |

(Ziegler y Nichols usaban la tangente del capítulo 19 para leer θ; aquí se aplican al FOPDT de dos puntos.) El criterio con el que las ajustaron fue la **razón de decaimiento de un cuarto**: que cada pico de la respuesta sea la cuarta parte del anterior. Es un criterio agresivo, pensado para rechazar perturbaciones deprisa en las plantas de proceso de la época.

```python
a = K_P * THETA_P / TAU_P
zn_curva = {"PI": (0.9 / a, 3.33 * THETA_P, 0.0), "PID": (1.2 / a, 2 * THETA_P, 0.5 * THETA_P)}
print({k: tuple(round(x, 2) for x in v) for k, v in zn_curva.items()})  # => {'PI': (3.6, 49.95, 0.0), 'PID': (4.8, 30.0, 7.5)}
print([(ensayo(*v), robustez(*v)) for v in zn_curva.values()])  # => [((50.47, 152, 49.48, 30), (21.3, 3.73)), ((50.51, 162, 49.68, 18), (32.1, 4.27))]
```

El PI de Ziegler y Nichols tiene casi el doble de Kp y un Ti dos veces y media más corto que el de referencia. El ventilador apenas se nota (IAE de 30 frente a 129), pero el margen de fase, 21°, y la sensibilidad máxima, 3,7, están muy lejos de lo recomendable: en el FOPDT, cualquier cambio de la planta lo pondría a oscilar. El PID mejora el margen (32°), pero sigue en zona de riesgo. Sobre la planta de dos polos las respuestas al escalón no parecen tan malas (un 24 % y un 26 % de sobreoscilación), porque ese modelo tiene más margen que su FOPDT (capítulo 21); en la mesa, con los retardos del muestreo y del NTC, estaría más cerca del FOPDT.

## Ziegler y Nichols: la oscilación en lazo cerrado

La segunda receta no necesita un escalón en lazo abierto. Con el lazo cerrado y solo acción proporcional, se sube Kp hasta que la salida oscila de forma mantenida, ni creciendo ni apagándose: esa es la **ganancia última** Ku, y el periodo de la oscilación, el **periodo último** Tu. Son los dos números que el capítulo 21 calculó con Nyquist: Ku = 6,41 W/K y Tu = 58,8 s. Las reglas:

| Controlador | Kp | Ti | Td |
|---|---|---|---|
| P | 0,5·Ku | — | — |
| PI | 0,45·Ku | Tu/1,2 | — |
| PID | 0,6·Ku | Tu/2 | Tu/8 |

```python
K_U, T_U = 6.41, 58.8                                    # capítulo 21
zn_osc = {"PI": (0.45 * K_U, T_U / 1.2, 0.0), "PID": (0.6 * K_U, T_U / 2, T_U / 8)}
print({k: tuple(round(x, 2) for x in v) for k, v in zn_osc.items()})  # => {'PI': (2.88, 49.0, 0.0), 'PID': (3.85, 29.4, 7.35)}
print([(ensayo(*v), robustez(*v)) for v in zn_osc.values()])  # => [((50.66, 176, 49.4, 39), (27.7, 2.69)), ((50.65, 228, 49.61, 25), (34.4, 2.56))]
```

Resultados parecidos a los de la curva de reacción y con el mismo carácter: rechazo excelente, márgenes escasos (28° y 34°). La razón de un cuarto, traducida a márgenes, es un lazo al que le falta poco para oscilar.

El método tiene un problema práctico más serio que los márgenes: hay que llevar la planta **al borde de la inestabilidad** para medir Ku. Con un horno, una caldera o un reactor químico, eso es inaceptable, y en cualquier planta lleva tiempo (cada prueba de Kp hay que dejarla asentarse). En 1984, Karl Johan Åström y Tore Hägglund propusieron una alternativa segura: sustituir el proporcional por un **relé**, un todo o nada alrededor de la potencia de trabajo. El lazo oscila solo, siempre a la frecuencia en la que la fase de la planta vale −180° (la de Tu), y con una amplitud pequeña que fijas tú con la altura del relé. Si el relé conmuta ±d y la salida oscila ±a, la ganancia última es aproximadamente

Ku ≈ 4·d / (π·a)

porque el primer armónico de una onda cuadrada de amplitud d tiene amplitud 4d/π (capítulo 4). En la planta térmica, a 50 °C (5 W) con un relé de ±2 W, simulado sobre el FOPDT (con la planta de dos polos, sin retardo, el relé conmutaría sin parar: el retardo es lo que hace que la prueba funcione):

```python
from collections import deque

def simular_fopdt(control, t_fin=3000.0, dt=0.1, ref=50.0, t0=50.0):
    """El FOPDT de la planta, en grados, con el retardo como una cola de muestras."""
    y, cola, salida = t0, deque([(t0 - T_AMB) / K_P] * round(THETA_P / dt)), []
    for n in range(round(t_fin / dt)):
        p = min(max(control(ref, y, dt), 0.0), P_LIM)
        cola.append(p)
        y += dt * (T_AMB + K_P * cola.popleft() - y) / TAU_P
        salida.append((n * dt + dt, y, p))
    return salida

def prueba_rele(d=2.0, p0=5.0):
    r = simular_fopdt(lambda ref, y, dt: p0 + (d if y < ref else -d))
    cola = [x for x in r if x[0] > 1500]
    amplitud = (max(x[1] for x in cola) - min(x[1] for x in cola)) / 2
    subidas = [b[0] for a, b in zip(cola, cola[1:]) if a[2] < p0 < b[2]]
    periodo = (subidas[-1] - subidas[0]) / (len(subidas) - 1)
    return round(amplitud, 3), round(periodo, 1), round(4 * d / (math.pi * amplitud), 2)

print(prueba_rele())  # => (0.49, 58.8, 5.2)
```

La temperatura oscila ±0,49 K alrededor de 50 °C, con un periodo de 58,8 s, exactamente Tu. La ganancia última estimada sale de 5,2 W/K, un 19 % por debajo de los 6,41 reales: la salida no es una senoide sino algo más parecido a un triángulo, y la fórmula del primer armónico se equivoca en esa proporción con plantas dominadas por un retardo. El error va hacia el lado prudente (un Ku menor da ganancias menores) y la prueba ha durado una media hora sin que la temperatura se moviera más de medio grado. Es como sintonizan muchos controladores industriales cuando se pulsa «autotune».

![Gráfica de la prueba del relé sobre el modelo de la planta térmica, de 1500 a 1800 s. Arriba, la temperatura oscila con forma casi triangular entre unos 49,5 y 50,5 °C, con un periodo de 58,8 s. Abajo, la potencia del relé salta entre 3 y 7 W cada vez que la temperatura cruza los 50 °C, con un retraso de unos 15 s entre el cambio de potencia y el cambio de tendencia de la temperatura.](figures/22-relay-test.svg "La prueba del relé: oscilación pequeña y controlada que da Tu y una estimación de Ku")

## La sintonía lambda

Los métodos de Ziegler y Nichols dan números sin decir qué respuesta se busca. La idea de la sintonía por **modelo interno** (IMC, de Morari y Zafiriou en los años ochenta), de la que la sintonía **lambda** es su versión para el PI, es la contraria: elegir primero la respuesta en lazo cerrado que se quiere, y despejar el controlador.

Para un FOPDT, la respuesta más rápida que se puede pedir sin hacer locuras es «el mismo retardo, y después un primer orden de constante λ»:

T(s) = e^(−θ·s) / (λ·s + 1)

λ es el único parámetro de diseño: la constante de tiempo del lazo cerrado. De T = C·G/(1 + C·G), despejando el controlador, C = T/(G·(1 − T)). Con la aproximación e^(−θ·s) ≈ 1 − θ·s en el denominador, el álgebra se simplifica a un PI:

C(s) = (τ·s + 1) / (K·(λ + θ)·s)  →  **Kp = τ / (K·(λ + θ))**, **Ti = τ**

El cero del PI cancela el polo de la planta, y lo que queda es un integrador con retardo que cruza en 1/(λ + θ). Tres virtudes: una sola perilla con significado físico (λ en segundos), robustez que se controla directamente (con λ = θ, unos 60° de margen; con λ = 3θ, unos 75°) y la ausencia de sobreoscilación ante la consigna. Con λ = 3θ, un valor prudente muy usado en la industria del papel, donde nació:

```python
lambda_pi = (TAU_P / (K_P * (3 * THETA_P + THETA_P)), TAU_P)
print(lambda_pi, ensayo(*lambda_pi), robustez(*lambda_pi))  # => (1.0, 300.0) (50.0, 175, 48.53, 635) (75.7, 1.25)
```

Sin sobreoscilación, con 76° de margen y Ms = 1,25: un lazo a prueba de casi todo. Pero el ventilador lo saca 1,47 K de la consigna, y el IAE es de 635 K·s, cinco veces el del PI de referencia y veinte veces el de Ziegler y Nichols. La culpa es de Ti = τ = 300 s. Cancelar el polo lento de la planta funciona muy bien para la consigna, pero ese polo sigue ahí para las perturbaciones que entran por la planta: el integrador tarda τ en corregirlas. En una planta dominada por la constante de tiempo (τ ≫ θ, como esta, con τ/θ = 20), la sintonía lambda es lentísima ante perturbaciones.

## SIMC: la regla de Skogestad

En 2003, Sigurd Skogestad publicó *Simple analytic rules for model reduction and PID controller tuning*, con una corrección sencilla a la sintonía IMC que la arregla para las plantas lentas: el tiempo integral no debe pasar de 4·(τc + θ), porque con un Ti mayor el lazo tarda en rechazar las perturbaciones sin ganar nada a cambio. Las reglas **SIMC** para el PI son:

**Kp = τ / (K·(τc + θ))**,  **Ti = mín(τ, 4·(τc + θ))**

con τc el nombre que le da Skogestad a λ, y una recomendación por defecto: **τc = θ**, un buen equilibrio entre rapidez y robustez (Ms en torno a 1,6–1,7 y unos 50° de margen). Con la planta térmica, τc = 15 s:

```python
simc = [(tc, TAU_P / (K_P * (tc + THETA_P)), min(TAU_P, 4 * (tc + THETA_P))) for tc in (7.5, 15.0, 30.0)]
print([(tc, round(kp, 2), ti) for tc, kp, ti in simc])  # => [(7.5, 2.67, 90.0), (15.0, 2.0, 120.0), (30.0, 1.33, 180.0)]
print([(ensayo(kp, ti), robustez(kp, ti)) for _, kp, ti in simc])  # => [((50.5, 156, 49.32, 72), (41.3, 2.08)), ((50.33, 262, 49.15, 129), (52.5, 1.65)), ((50.14, 358, 48.84, 289), (65.1, 1.36))]
```

Con τc = θ sale **Kp = 2 W/K y Ti = 120 s**: el PI de referencia de los capítulos 20 y 21. Ese es su origen. Y τc funciona como una perilla de agresividad con consecuencias previsibles: con τc = θ/2, más rápido y menos robusto (Ms = 2,1, IAE de 72); con τc = 2θ, más lento y más robusto (Ms = 1,36, IAE de 289). Entre los extremos de Ziegler y Nichols (rápido y frágil) y de lambda (robusto y lento), SIMC deja elegir con un solo número.

Para un PID, SIMC usa el modelo de segundo orden y pone el segundo polo en Td (forma serie: Td = τ2), con lo que la derivada cancela el polo del sensor. Con la planta de dos polos sin retardo eso daría un lazo tan rápido como se quisiera, y la realidad lo frenaría por el retardo del muestreo: es mejor partir del FOPDT y usar la regla del PI, o añadir una derivada pequeña (Td ≈ θ/3 en forma estándar), comprobando los márgenes.

## La comparación

Todo junto, con los mismos cuatro números (los de los PID, con Td y N = 10):

```python
disenos = {
    "ZN curva PI": zn_curva["PI"], "ZN curva PID": zn_curva["PID"],
    "ZN oscilación PI": zn_osc["PI"], "ZN oscilación PID": zn_osc["PID"],
    "SIMC τc = θ": (2.0, 120.0, 0.0), "lambda 3θ": (*lambda_pi, 0.0),
}
for nombre, v in disenos.items():
    print(f"{nombre:18} {ensayo(*v)} {robustez(*v)}")
```

```text
ZN curva PI        (50.47, 152, 49.48, 30) (21.3, 3.73)
ZN curva PID       (50.51, 162, 49.68, 18) (32.1, 4.27)
ZN oscilación PI   (50.66, 176, 49.4, 39) (27.7, 2.69)
ZN oscilación PID  (50.65, 228, 49.61, 25) (34.4, 2.56)
SIMC τc = θ        (50.33, 262, 49.15, 129) (52.5, 1.65)
lambda 3θ          (50.0, 175, 48.53, 635) (75.7, 1.25)
```

Ordenados por rechazo de perturbaciones (el IAE, la cuarta cifra del primer paréntesis), quedan ordenados al revés por robustez (Ms, la última cifra): es la curva del compromiso, y cada método cae en un punto distinto de ella. Ninguno es «el bueno». Con una planta cuyo modelo conoces bien y que no cambia, puedes acercarte a Ziegler y Nichols; con una planta que cambia (el NTC que se despega, el ventilador que va y viene), te conviene un Ms de 1,4 a 1,7. Para la planta térmica del libro, SIMC con τc = θ es el punto de partida; los capítulos 24 y 27 lo usan.

![Gráfica de tres respuestas de la temperatura medida, de 0 a 3000 s, con el escalón de consigna de 48 a 50 °C a los 100 s y el ventilador a los 1500 s, sobre el eje de 48 a 51 °C. El PID de Ziegler y Nichols en lazo cerrado se pasa hasta 50,65 °C con un rebote y, con el ventilador, apenas baja a 49,61 °C y se recupera enseguida. El PI de SIMC se pasa hasta 50,33 °C, se asienta en unos 260 s y baja a 49,15 °C con el ventilador, recuperándose en unos cinco minutos. El PI lambda sube sin pasarse, pero con el ventilador baja a 48,53 °C y tarda más de veinte minutos en volver.](figures/22-tuning-comparison.svg "Tres sintonías de la planta térmica: Ziegler y Nichols, SIMC y lambda")

## Sintonizar a mano

A veces no hay modelo ni tiempo para identificarlo, o el modelo es tan malo que los números de las reglas solo sirven de punto de partida. El procedimiento clásico, que funciona con casi cualquier planta estable:

1. **Solo proporcional**, con Kp pequeño. Súbelo en pasos de un factor 1,5 a 2, haciendo un escalón pequeño de consigna cada vez, hasta que la respuesta tenga una sobreoscilación clara pero sin rebotes (un 10–20 %). Si llegas a ver una oscilación sostenida, ese es Ku: vuelve a la mitad.
2. **Añade la integral** con un Ti grande (del orden de la constante de tiempo de la planta, que habrás intuido en el paso 1) y redúcelo hasta que el error desaparezca a un ritmo aceptable sin que la respuesta empiece a oscilar lentamente. Si oscila, vuelve atrás un factor 2.
3. **Baja Kp un poco** (un 10–20 %): la integral añade retraso de fase y se come parte del margen que tenías.
4. **Añade derivada** solo si la necesitas: si quieres más rapidez de la que permite el PI. Empieza con Td ≈ Ti/8 y N = 10, y sube Kp de nuevo con cuidado. Si el mando empieza a temblar, baja N o quita la derivada.

Y los síntomas que dicen qué tocar:

| Síntoma | Causa probable | Qué tocar |
|---|---|---|
| Oscilación lenta, que tarda en apagarse | Ti demasiado corto | subir Ti |
| Oscilación más rápida, de periodo cercano a Tu | Kp demasiado alto | bajar Kp |
| Llega muy despacio a la consigna, sin pasarse | Ti demasiado largo | bajar Ti |
| El mando tiembla con el ruido | derivada demasiado fuerte o sin filtrar | bajar N o Td |
| Se pasa mucho tras un cambio de consigna, pero rechaza bien | ganancia alta para la consigna | b < 1 o rampa de consigna |
| Se pasa mucho tras un arranque largo | saturación del integrador | anti-windup (capítulo 24) |

## El motor: un lazo de velocidad

El lazo de velocidad del motor de referencia (capítulo 19: K = 45,3 rad/s/V, τ = 13,8 ms, θ = 0,57 ms; más 1,5 ms de muestreo a 1 kHz, θ total = 2,07 ms) es un caso de libro para la sintonía lambda o SIMC, por la razón contraria a la planta térmica: τ/θ ≈ 7 y τ < 4·(τc + θ) para cualquier τc razonable, así que SIMC da Ti = τ y cancela el polo mecánico. Con τc = θ:

```python
k_mot, tau_mot, theta_mot = 45.3, 13.8e-3, 0.565e-3 + 1.5e-3
tc = theta_mot
kp_mot, ti_mot = tau_mot / (k_mot * (tc + theta_mot)), min(tau_mot, 4 * (tc + theta_mot))
print(round(kp_mot, 4), round(ti_mot * 1e3, 1), round(kp_mot * 200, 2))  # => 0.0738 13.8 14.75
```

Kp = 0,074 V por rad/s y Ti = 13,8 ms. La última cifra es el primer golpe de mando ante un escalón de 200 rad/s (unas 1900 rpm): 14,8 V, más de los 12 V que da el puente H. El actuador se saturará en los escalones grandes, y el lazo será tan rápido como permita la tensión, no la sintonía (capítulo 18). Hay otra limitación que la sintonía no ve: la corriente. Un escalón de tensión de 12 V con el motor parado pide 2,77 A, y la reductora no aguanta más de 0,54 A de forma continua (capítulo 9 de *Potencia*). Por eso el lazo de velocidad de un motor de verdad no manda la tensión, sino la consigna de un lazo de **corriente** interno, mucho más rápido, que la limita: es la **cascada** del capítulo 25, y el proyecto del capítulo 28.

La posición es una planta integradora (capítulo 19), y SIMC tiene reglas propias para ella: con G = k′·e^(−θ·s)/s, Kp = 1/(k′·(τc + θ)) y Ti = 4·(τc + θ). En un lazo de posición, además, la integral se suele evitar o limitar mucho: la planta ya integra, y el error en régimen ante una consigna fija es cero sin ella.

## En la mesa

Haz la prueba del relé sobre la planta térmica, como lo haría un «autotune». Con la planta en régimen a 50 °C (con el PI de referencia, que deja la potencia en unos 5 W), sustituye el controlador por un relé: 7 W si la medida está por debajo de 50 °C y 3 W si está por encima, con el PWM lento. Deja que oscile unos 20 minutos y mide, en los últimos 10, la amplitud de pico a pico de la medida y el periodo. Las precauciones de siempre: no toques el disipador, no la dejes sola, la fuente limitada a 1,3 A.

| Medida | Esperado (FOPDT simulado) | Margen razonable |
|---|---|---|
| Amplitud de la medida | ±0,49 K | ±0,15 K |
| Periodo | 58,8 s | ±25 % |
| Ku estimada = 4·2/(π·a) | 5,2 W/K | ±30 % |

Con tu Ku y tu Tu, calcula el PI de Ziegler y Nichols, y con tu identificación del capítulo 19, el de SIMC con τc = θ. Prueba los dos con el escalón de consigna de 48 a 50 °C y el ventilador. Lo esperado es el carácter de la tabla de la comparación: Ziegler y Nichols, más pico y mucho mejor rechazo; SIMC, más tranquilo.

## Avería

El horno, sintonizado con el PID de Ziegler y Nichols en lazo cerrado, ha funcionado bien durante meses. Después de desmontar el NTC para limpiarlo y volver a pegarlo, el lazo oscila de forma permanente con unos 3 minutos de periodo. Con el PI de SIMC, el mismo montaje funciona, aunque rebota más que antes.

<details class="ej" markdown="1">
<summary>¿Qué ha cambiado y por qué un controlador lo aguanta y el otro no?</summary>

El NTC, mal pegado, responde más despacio: el retardo efectivo de la planta ha crecido. Si θ ha pasado de 15 a 25 s:

```python
print(robustez(*zn_osc["PID"], theta=25.0), robustez(2.0, 120.0, theta=25.0))  # => (-3.1, 22.08) (32.9, 2.69)
```

El PID de Ziegler y Nichols, que tenía 34° de margen de fase, se queda con un margen negativo: inestable. El PI de SIMC baja de 52,5° a 33° y Ms sube a 2,7: estable, pero con los rebotes que ves. Es la diferencia entre un Ms de 2,6 y uno de 1,65 traducida a la mesa: un diseño robusto aguanta que la planta cambie; uno agresivo, no. Hay dos arreglos, y conviene hacer los dos: volver a pegar bien el NTC (con pasta térmica y cinta de aluminio) y sintonizar con más margen, comprobando los márgenes con un θ algo mayor que el medido, como seguro contra este tipo de cambios.
</details>

## Resumen

- Sintonizar es elegir un punto del compromiso entre **rechazo de perturbaciones** y **robustez**; el seguimiento de la consigna se puede ajustar aparte (b, rampas).
- **Ziegler y Nichols** (1942), con la curva de reacción (a = Kθ/τ) o con la ganancia y el periodo últimos (Ku, Tu): rechazo excelente y márgenes escasos (20°–35°, Ms de 2,5 a 4,3 en la planta térmica). Buscan una razón de decaimiento de un cuarto.
- La **prueba del relé** (Åström y Hägglund) da Tu exacto y Ku ≈ 4d/(πa) sin llevar la planta al borde: en la planta térmica, 58,8 s y 5,2 W/K (el real, 6,41).
- La **sintonía lambda** (IMC) elige la constante de tiempo del lazo cerrado: Kp = τ/(K(λ + θ)), Ti = τ. Robusta y sin sobreoscilación, pero lenta ante perturbaciones si τ ≫ θ.
- **SIMC** (Skogestad) corrige Ti = mín(τ, 4(τc + θ)); con τc = θ es un buen punto de partida. Para la planta térmica: **Kp = 2 W/K y Ti = 120 s**, el PI de referencia del libro (52,5°, Ms = 1,65).
- **A mano**: P hasta una sobreoscilación clara, I hasta quitar el error sin oscilar lento, bajar Kp un poco y D solo si hace falta.
- En el **motor**, SIMC cancela el polo mecánico (Ti = 13,8 ms), y el actuador (12 V) y la corriente que aguanta la reductora limitan más que la sintonía: hace falta un lazo de corriente en cascada.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Calcula el PI lambda con λ = θ y compáralo con el SIMC de τc = θ. ¿Qué parámetro cambia y qué efecto tiene en el ventilador?</summary>

Con λ = θ, Kp es el mismo que en SIMC (τ/(K·2θ) = 2 W/K): la diferencia está solo en Ti, que en lambda es τ = 300 s y en SIMC, 4·2θ = 120 s.

```python
print(ensayo(2.0, 300.0), robustez(2.0, 300.0))  # => (50.09, 126, 49.09, 318) (61.3, 1.59)
```

Con Ti = 300 s el margen sube algo y la sobreoscilación baja, pero el IAE del ventilador se dispara, porque la integral, con un Ti dos veces y media más largo, tarda dos veces y media más en devolver la temperatura a la consigna. Es el efecto de la corrección de Skogestad en una sola cifra: en una planta lenta, recortar Ti a 4·(τc + θ) mejora mucho el rechazo de perturbaciones a cambio de muy poca robustez.
</details>

<details class="ej" markdown="1">
<summary>2. Con la prueba del relé, ¿qué pasa con la amplitud de la oscilación si doblas la altura del relé a ±4 W? ¿Cambia el periodo? ¿Y la Ku estimada?</summary>

```python
print(prueba_rele(d=4.0))  # => (0.979, 58.8, 5.2)
```

La amplitud se dobla, porque el sistema es lineal y el relé solo escala la entrada; el periodo no cambia, porque lo fija la frecuencia a la que la fase de la planta vale −180°, que no depende de la amplitud; y la Ku estimada tampoco, porque d y a crecen en la misma proporción. En una planta real no lineal (la convección del disipador, la zona muerta de un motor), la Ku estimada sí cambiaría con d, y eso es una prueba sencilla de linealidad. En la práctica, d se elige lo más pequeño posible para no molestar al proceso, pero lo bastante grande para que la oscilación salga claramente por encima del ruido del sensor (aquí, varias cuentas del ADC).
</details>

<details class="ej" markdown="1">
<summary>3. Una IA te propone, para la planta térmica, el PID «óptimo» que le sale de minimizar el IAE del ventilador con un algoritmo de optimización sobre el modelo de dos polos: Kp = 20 W/K, Ti = 25 s, Td = 12 s. ¿Lo pondrías en el horno?</summary>

Antes, sus márgenes sobre el FOPDT:

```python
r = simular_fopdt(PID(20.0, 25.0, 12.0, i0=4.6), t0=48.0)
cola = [x for x in r if x[0] > 2000]
print(round(min(x[1] for x in cola), 2), round(max(x[1] for x in cola), 2), min(x[2] for x in cola), max(x[2] for x in cola))  # => 49.32 50.69 0.0 10.08
```

Sobre el FOPDT, con los retardos que el modelo de dos polos no tiene, es inestable: al cabo de media hora, la temperatura sigue oscilando ±0,7 K y la potencia salta de 0 a 10 W en cada ciclo, un ciclo límite que solo frena la saturación del actuador (la función `margenes` ni siquiera da un número con sentido: el cruce cae a una frecuencia donde el retardo ya ha dado varias vueltas). El optimizador ha hecho exactamente lo que se le pidió (minimizar el IAE sobre ese modelo) y ha explotado su punto débil: el modelo de dos polos no tiene retardo y permite ganancias que la planta real no aguanta. Una optimización sin una restricción de robustez (Ms ≤ 1,6, por ejemplo, o los márgenes sobre un modelo con el retardo real) siempre busca el borde. Y con Kp = 20 W/K, cada escalón del ADC (0,1 K) son 2 W de mando: el actuador temblaría con el ruido. Rechazado: optimiza, si quieres, pero con la restricción de Ms y sobre el modelo con retardo.
</details>
