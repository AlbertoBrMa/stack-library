# Proyecto: simulador de lazos de control

En los capítulos 18 a 22 has simulado lazos con funciones escritas a medida para cada caso: la planta térmica con dos pasos de Euler, el FOPDT con una cola, el PID como una clase que se llamaba en el bucle. Funciona, pero cada planta nueva pedía reescribir el bucle. En este proyecto construirás un **simulador de lazos de control** general, pequeño y con la biblioteca estándar: cualquier función de transferencia, retardos, bloques en serie, un PID con saturación y *anti-windup*, el bucle del lazo cerrado, las medidas de la respuesta y el cálculo de márgenes. Al terminar, la planta térmica, el motor o cualquier otra se describen en una línea y se ensayan en dos.

Repasa antes la función de transferencia y la respuesta temporal (capítulos 8 y 9), la identificación (capítulo 19), el PID con sus detalles (capítulo 20), los márgenes y la sensibilidad (capítulo 21) y la regla SIMC (capítulo 22). Del lado numérico, solo hace falta saber qué es integrar una ecuación diferencial paso a paso, que se explica aquí.

!!! nota "Cómo hacer este proyecto"
    Hazlo sin IA: el objetivo es que entiendas cómo se simula un lazo por dentro, y eso solo se consigue escribiéndolo tú. Ve etapa por etapa, ejecuta las pruebas al terminar cada una (las de las etapas siguientes fallarán hasta que llegues a ellas: es normal) y abre las pistas solo cuando lleves un rato atascado. La solución completa está al final, plegada.

## Qué vas a construir

Un módulo con diez piezas: `FuncionTransferencia`, `Retardo`, `Serie`, `PID`, `Lazo` (que devuelve un resultado con los tiempos, la consigna, la salida y el mando), tres medidas (`sobreoscilacion`, `establecimiento` e `iae`), y dos herramientas de diseño (`margenes` y `simc`). Así se ensaya la planta térmica de referencia con el PI de SIMC:

```py
planta = Serie(FuncionTransferencia([5.0], [300.0, 1.0]), Retardo(15.0))   # el FOPDT del capítulo 19
kp, ti = simc(5.0, 300.0, 15.0)                                           # (2.0, 120.0)
pid = PID(kp, ti, u_min=0.0, u_max=10.08)                                 # el actuador, de 0 a 10 W

res = Lazo(planta, pid, dt=0.1).simular(3000.0, ref=lambda t: 25.0)      # de 25 a 50 °C
print(sobreoscilacion(res, 0.0, 25.0), establecimiento(res, 25.0, 0.5), iae(res))

wc, mf, mg, ms = margenes(lambda w: pid.frecuencia(w) * planta.frecuencia(w))
print(f"cruce {wc:.4f} rad/s, MF {mf:.1f}°, MG {mg:.1f} dB, Ms {ms:.2f}")
```

Las temperaturas van en **incrementos** sobre el ambiente: la planta lineal no sabe nada de los 25 °C, y es la forma natural de trabajar con funciones de transferencia (capítulo 19). Para empezar desde un régimen que no sea el reposo, `simular` acepta el mando de partida, `u0`, y deja la planta y el integrador del PID en el equilibrio que le corresponde.

![Diagrama de bloques del simulador. El bucle del objeto Lazo, que se repite cada dt: la consigna r(t) entra con signo más en un sumador, la medida entra con signo menos, y el error e va al PID, con su método paso(r, y, dt) y la saturación entre u_min y u_max. El mando u entra en la planta, un objeto Serie con una FuncionTransferencia y un Retardo, cuya salida es y. La salida vuelve al sumador a través del bloque Medida, que entrega la salida del paso anterior: un retardo de una muestra, como en un controlador real.](figures/23-simulator-loop.svg "Las piezas del simulador: bloques con paso y frecuencia, el lazo y las medidas")

Cada bloque tiene dos caras, y esa es la idea del diseño: un método `paso(u, dt)` que avanza en el tiempo y devuelve la salida, y un método `frecuencia(w)` que devuelve el número complejo de su respuesta en frecuencia. Con la primera se simula; con la segunda, se calculan márgenes. Son dos vistas de la misma función de transferencia, y que salgan del mismo objeto evita que el modelo que simulas y el que analizas sean distintos sin que te des cuenta.

## Las pruebas

```python
import math


def cerca(valor, referencia, tolerancia):
    return abs(valor - referencia) <= tolerancia


def comprobar(FuncionTransferencia, Retardo, Serie, PID, Lazo,
              sobreoscilacion, establecimiento, iae, margenes, simc):
    # Etapa 1: funciones de transferencia en el tiempo y en frecuencia.
    p = FuncionTransferencia([5.0], [300.0, 1.0])
    y = [p.paso(1.0, 0.1) for _ in range(3000)]
    assert cerca(y[-1], 5 * (1 - math.exp(-1)), 1e-6), "primer orden: 63,2 % en τ"
    assert p.ganancia_estatica() == 5.0
    assert cerca(abs(p.frecuencia(1 / 300)), 5 / math.sqrt(2), 1e-9), "−3 dB en 1/τ"
    q = FuncionTransferencia([1.0], [1.0, 0.4, 1.0])
    pico = max(q.paso(1.0, 0.01) for _ in range(2000))
    assert cerca(pico, 1 + math.exp(-math.pi * 0.2 / math.sqrt(0.96)), 1e-4), "ζ = 0,2"
    r = FuncionTransferencia([1.0, 1.0], [1.0, 3.0, 2.0])
    y = [r.paso(1.0, 0.001) for _ in range(1000)]
    assert cerca(y[-1], 0.5 * (1 - math.exp(-2)), 1e-6), "un cero que cancela un polo"
    impropia_bien = FuncionTransferencia([2.0, 1.0], [1.0, 1.0])
    assert cerca(impropia_bien.paso(1.0, 1e-4), 2.0, 1e-3), "grado igual: paso directo"

    # Etapa 2: retardos y bloques en serie.
    fopdt = Serie(FuncionTransferencia([5.0], [300.0, 1.0]), Retardo(15.0))
    y = [fopdt.paso(1.0, 0.1) for _ in range(3150)]
    assert y[149] == 0.0 and y[151] > 0.0, "nada hasta θ = 15 s"
    assert cerca(y[-1], 5 * (1 - math.exp(-1)), 1e-6), "63,2 % en θ + τ"
    assert cerca(abs(fopdt.frecuencia(0.01)), 5 / math.sqrt(10), 1e-9)
    assert cerca(math.degrees(math.atan2(fopdt.frecuencia(0.01).imag,
                 fopdt.frecuencia(0.01).real)), -80.16, 0.01), "−arctan(3) − 0,15 rad"
    fopdt.en_equilibrio(2.0)
    assert cerca(fopdt.paso(2.0, 0.1), 10.0, 1e-9), "en equilibrio, quieto"

    # Etapa 3: el PID.
    c = PID(2.0)
    assert c.paso(1.0, 0.25, 0.1) == 1.5, "solo P: Kp·e"
    c = PID(2.0, 10.0)
    for _ in range(10):
        u = c.paso(1.0, 0.0, 0.1)
    assert cerca(u, 2.0 + 0.02 * 9, 1e-9), "la integral suma Kp·dt/Ti·e en cada paso"
    c = PID(1.0, 1.0, u_min=0.0, u_max=1.0)
    us = [c.paso(5.0, 0.0, 0.1) for _ in range(50)]
    assert max(us) == 1.0 and c.i < 0.5, "satura y no integra hacia fuera"
    c = PID(1.0, td=1.0)
    c.paso(0.0, 0.0, 0.1)
    assert c.paso(1.0, 0.0, 0.1) == 1.0, "la derivada no ve la consigna"
    assert c.paso(1.0, 0.1, 0.1) < 0.9 - 0.4, "pero sí la medida, filtrada"
    assert cerca(abs(PID(4.0, 120.0, 10.0).frecuencia(1000.0)), 4 * 11, 0.01), "Kp·(1 + N)"

    # Etapa 4: el lazo cerrado.
    termica = FuncionTransferencia([5.0], [4500.0, 315.0, 1.0])
    picos = []
    for aw in (False, True):
        res = Lazo(termica, PID(2.0, 120.0, u_min=0.0, u_max=10.08, antiwindup=aw), 0.1)
        picos.append(max(res.simular(2500.0, lambda t: 25.0).y))
    assert cerca(picos[0], 35.8, 0.05) and cerca(picos[1], 25.0, 0.01), "windup (capítulo 20)"
    res = Lazo(termica, PID(2.0, 120.0, u_min=0.0, u_max=10.08), 0.1).simular(
        1500.0, lambda t: 23.0 if t < 100 else 25.0, u0=4.6)
    assert cerca(res.y[0], 23.0, 1e-9) and cerca(res.u[0], 4.6, 1e-9), "parte del régimen con u0"
    assert cerca(max(res.y), 25.33, 0.01), "el ensayo del capítulo 20"
    assert len(res.t) == 15000 and cerca(res.t[-1], 1500.0, 1e-6)

    # Etapa 5: las medidas.
    res = Lazo(Serie(FuncionTransferencia([5.0], [300.0, 1.0]), Retardo(15.0)),
               PID(2.0, 120.0), 0.1).simular(3000.0, lambda t: 1.0)
    assert cerca(sobreoscilacion(res, 0.0, 1.0), 17.3, 0.1)
    assert cerca(establecimiento(res, 1.0, 0.02), 266.3, 0.5)
    assert cerca(iae(res), 48.0, 0.1)
    assert cerca(iae(res, desde=1000.0), 0.0, 0.01), "a partir de 1000 s, nada"

    # Etapa 6: el diseño en frecuencia.
    planta = Serie(FuncionTransferencia([5.0], [300.0, 1.0]), Retardo(15.0))
    kp, ti = simc(5.0, 300.0, 15.0)
    assert (kp, ti) == (2.0, 120.0), "SIMC con τc = θ (capítulo 22)"
    pid = PID(kp, ti)
    wc, mf, mg, ms = margenes(lambda w: pid.frecuencia(w) * planta.frecuencia(w))
    assert cerca(wc, 0.0342, 1e-3) and cerca(mf, 52.5, 0.1), "los del capítulo 21"
    assert cerca(mg, 9.65, 0.05) and cerca(ms, 1.65, 0.01)
    _, _, mg2, _ = margenes(lambda w: pid.frecuencia(w) * termica.frecuencia(w))
    assert mg2 == math.inf, "dos polos y un integrador: la fase no llega a −180°"
    return "todas las pruebas superadas"
```

`comprobar` recibe tus diez piezas. Las tolerancias son estrechas donde hay una solución analítica (un primer orden, un segundo orden, un retardo) y algo más anchas donde el resultado depende de detalles numéricos legítimos, como el paso de integración. Los números de las etapas 4 a 6 son los de los capítulos 20 a 22: si tu simulador da otra cosa, hay un error en él o en la forma de llamarlo.

## Etapa 1: de la función de transferencia a las ecuaciones

Una función de transferencia es una descripción en frecuencia; para simular en el tiempo hacen falta ecuaciones diferenciales de primer orden, una por cada estado. El paso de una a otra es la **forma canónica controlable**. Para un denominador de grado n normalizado, sⁿ + a₁·sⁿ⁻¹ + … + aₙ, se toma una cadena de n integradores: x₁ es la salida del último, x₂ su entrada, y así hasta xₙ, cuya derivada cierra la cadena con la entrada y las realimentaciones:

x₁′ = x₂, x₂′ = x₃, …, xₙ′ = u − aₙ·x₁ − aₙ₋₁·x₂ − … − a₁·xₙ

La salida es una combinación de los estados con los coeficientes del numerador: con el numerador b₁·sⁿ⁻¹ + … + bₙ (estrictamente propio), y = bₙ·x₁ + bₙ₋₁·x₂ + … + b₁·xₙ. Si el numerador es del mismo grado que el denominador (b₀·sⁿ + …), se separa la parte directa: y = b₀·u más lo anterior con cada bᵢ sustituido por bᵢ − b₀·aᵢ.

![Diagrama de bloques de la forma canónica controlable de una función de transferencia de segundo orden. La entrada u entra con signo más en un sumador, cuya salida es x2 prima. Un integrador la convierte en x2, y otro integrador convierte x2 en x1. De x2 sale una rama con ganancia a1 que vuelve al sumador con signo menos, y de x1 otra con ganancia a2, también con signo menos. La salida y es la suma de c1 por x1 y c2 por x2, más d por u si el numerador tiene el mismo grado que el denominador.](figures/23-canonical-form.svg "Forma canónica controlable de segundo orden: una cadena de integradores con realimentaciones")

Para avanzar los estados un paso dt con la entrada constante (un retenedor de orden cero, como un controlador digital), usa **Runge-Kutta de orden 4**. El Euler de los capítulos anteriores (x += dt·x′) funciona con pasos muy cortos, pero comete un error proporcional a dt; RK4 evalúa la derivada cuatro veces dentro del paso (al principio, dos veces en el centro y al final) y combina las pendientes con pesos 1, 2, 2 y 1, con un error proporcional a dt⁴. Con un primer orden de τ = 15 s y un paso de 5 s (un paso exagerado a propósito, un tercio de τ), Euler llega a equivocarse en un 7 % del escalón y RK4, en menos de una diezmilésima:

![Gráfica del error de la respuesta al escalón de un primer orden de τ = 15 s frente a la solución exacta, en función del tiempo, de 0 a 60 s, simulada con un paso de 5 s. El error de Euler, con un punto cada 5 s, sube hasta 0,072 a los 15 s y baja después hasta 0,011 a los 60 s. El de Runge-Kutta 4, en la misma escala, es indistinguible de cero: no pasa de una diezmilésima.](figures/23-euler-vs-rk4.svg "Error de Euler y de Runge-Kutta 4 con un paso de 5 s, sobre un primer orden de 15 s")

Además de `paso`, la clase necesita `frecuencia(w)` (evaluar los dos polinomios en s = jω y dividir), `ganancia_estatica()` (el cociente de los términos independientes, es decir, G(0)) y `en_equilibrio(u0)`, que pone los estados en el régimen que corresponde a una entrada constante.

<details class="ej" markdown="1">
<summary>Pista: los índices de la forma canónica</summary>

Guarda los coeficientes normalizados como una lista `a = [a1, a2, …, an]` y los estados como `x = [x1, …, xn]`. Entonces las derivadas son `x[1:]` (cada estado es la derivada del anterior) seguido de `u − Σ a[n−1−i]·x[i]`: el último coeficiente, aₙ, multiplica a x₁. Para el numerador, rellénalo con ceros por la izquierda hasta n + 1 coeficientes, normalízalo con el mismo a₀ que el denominador y separa b₀. Comprueba la forma con un caso que sepas resolver a mano: 1/(s + 2) da x₁′ = u − 2·x₁, y = x₁.
</details>

<details class="ej" markdown="1">
<summary>Pista: el equilibrio</summary>

En régimen, todas las derivadas son cero: x₂ = … = xₙ = 0 y la última ecuación da 0 = u₀ − aₙ·x₁, así que x₁ = u₀/aₙ. Con aₙ = 0 la planta integra y no tiene régimen con una entrada constante distinta de cero; no hace falta tratar ese caso en las pruebas.
</details>

## Etapa 2: el retardo y los bloques en serie

Un retardo θ con pasos de dt es una **cola** de round(θ/dt) muestras: en cada paso entra la entrada nueva y sale la de hace θ segundos. Como dt no se conoce hasta la primera llamada a `paso`, crea la cola entonces, llena con el valor de equilibrio. Su respuesta en frecuencia es e^(−jωθ) y su ganancia estática, 1.

`Serie` encadena bloques: `paso` pasa la salida de cada uno como entrada del siguiente, `frecuencia` multiplica las respuestas y `ganancia_estatica` las ganancias. Para el equilibrio, cada bloque se pone en el régimen de **su** entrada, que es la entrada de la serie multiplicada por las ganancias de los bloques anteriores.

<details class="ej" markdown="1">
<summary>Pista: por qué la prueba exige y[149] == 0 y no y[150]</summary>

Con dt = 0,1 s y θ = 15 s, la cola tiene 150 muestras. La primera entrada distinta de cero (la del paso 0) sale por el retardo en el paso 150, y el bloque de primer orden que va antes la había integrado durante un paso: y[150] ya es algo mayor que cero, y y[149] es exactamente cero. El orden importa: el primer orden va antes que el retardo en la serie, pero la salida del conjunto es la misma que en el orden contrario, porque los dos bloques son lineales e invariantes y conmutan (capítulo 3). Lo que no conmuta es la condición inicial si no se pone el equilibrio en el orden correcto.
</details>

## Etapa 3: el PID

El PID es el del capítulo 20, con tres cambios para que sea una pieza autónoma: los límites del actuador van dentro (`u_min`, `u_max`, por defecto infinitos) y `paso` devuelve el mando **ya saturado**; tiene `reiniciar(u0)`, que deja la integral en u₀ para arrancar sin golpe desde un régimen; y tiene `frecuencia(w)`, la C(jω) del PID estándar con la derivada filtrada.

<details class="ej" markdown="1">
<summary>Pista: el orden de las operaciones en el paso</summary>

Primero la derivada (con la medida de este paso y la del anterior; en la primera llamada no hay anterior, así que no se calcula), luego el mando sin saturar con P + I + D, luego la decisión de integrar (si el mando sin saturar se sale del límite y el error empuja hacia fuera, no se integra) y, por último, la saturación. Integrar después de calcular el mando, y no antes, es lo que hace que un PI con Kp·dt/Ti dé exactamente Kp·e + (k − 1)·Kp·dt/Ti·e en el paso k: la prueba de la integral lo comprueba.
</details>

## Etapa 4: el lazo cerrado

`Lazo(planta, controlador, dt)` guarda las piezas y `simular(t_fin, ref, perturbacion=…, u0=0.0)` ejecuta el bucle. En cada paso k, con t = k·dt: la consigna r(t), el mando u con la salida del paso anterior, la salida nueva con u más la perturbación (una perturbación **en la entrada** de la planta, como una pérdida de potencia o un par de carga), y se guardan t + dt, r, y y u. Antes del bucle, la planta en equilibrio con u₀, el PID reiniciado con u₀ y la salida inicial, u₀ por la ganancia estática.

El resultado es un objeto con cuatro listas de la misma longitud, `t`, `r`, `y` y `u`. Fíjate en el instante que se guarda: la salida calculada al final del paso k corresponde a t = (k + 1)·dt.

<details class="ej" markdown="1">
<summary>Pista: el retardo de una muestra que nadie ve</summary>

El controlador usa la salida del paso anterior para calcular el mando de este, y el mando de este no afecta a la salida hasta el final del paso. Es medio periodo de retardo del retenedor más el cálculo, como en un microcontrolador de verdad (capítulo 21). Con dt = 0,1 s y una planta de 300 s no se nota; con un motor y dt = 1 ms, sí, y esa es la razón de que el capítulo 21 añadiera 1,5 ms al retardo del motor. Un simulador que calculara el mando con la salida del mismo paso sería más optimista que el controlador real.
</details>

## Etapa 5: medir la respuesta

Tres funciones sobre un resultado:

- `sobreoscilacion(res, inicial, final)`: en tanto por ciento del escalón, (pico − final)/(final − inicial), con el pico como el máximo de la salida si el escalón sube (el mínimo, si baja).
- `establecimiento(res, final, banda, desde=0.0)`: el último instante en que la salida está fuera de final ± banda, menos `desde`. La banda es absoluta, en las unidades de la salida (para el 2 % de un escalón unitario, 0,02).
- `iae(res, desde=0.0)`: la integral del error absoluto |r − y| desde ese instante, con la regla de los rectángulos.

<details class="ej" markdown="1">
<summary>Pista: el establecimiento cuando nunca sale de la banda</summary>

Si a partir de `desde` la salida no sale nunca de la banda, el establecimiento es cero, no un error. Busca los instantes fuera de la banda y, si no hay ninguno, devuelve cero. Y no busques el **primer** instante dentro de la banda: una respuesta que entra, sale y vuelve a entrar no se ha establecido hasta la última vez.
</details>

## Etapa 6: el diseño en frecuencia

`margenes(lazo)` es la función del capítulo 21: recibe una función de ω que devuelve L(jω) y devuelve el cruce, el margen de fase, el margen de ganancia (infinito si la fase no llega a −180°) y la sensibilidad máxima. `simc(k, tau, theta, tc=None)` es la regla del capítulo 22 para un FOPDT, con τc = θ por defecto.

<details class="ej" markdown="1">
<summary>Pista: por qué pasar una función y no los bloques</summary>

Con `lambda w: pid.frecuencia(w) * planta.frecuencia(w)`, `margenes` no necesita saber nada de bloques: vale para cualquier ganancia de lazo, incluida una medida con un analizador de redes y guardada en una tabla (interpolando). Es el mismo desacoplamiento de los dos métodos de cada bloque: el análisis en frecuencia solo necesita evaluar números complejos.
</details>

## Para ir más allá

- **Bloques en paralelo y realimentación interna**: una clase `Paralelo` (suma) y otra `Realimentacion(G, H)` que resuelva G/(1 + G·H) paso a paso. Con ellas se arma la cascada del capítulo 25.
- **Plantas no lineales**: un bloque `Saturacion`, otro `ZonaMuerta` (la fricción seca del motor) y otro `Cuantificador` (el ADC de 10 bits). Mira cómo un lazo estable entra en ciclo límite con la zona muerta y un integrador (capítulo 21).
- **El PID discreto de verdad**: un controlador que solo se ejecuta cada Ts (mayor que dt) y mantiene el mando entre muestras, para estudiar el efecto del periodo de muestreo antes del capítulo 24.
- **Ruido en la medida**: suma un ruido gaussiano (`random.gauss` con semilla fija) a y antes del controlador, y mira qué le pasa al mando con la derivada y con distintos N.
- **El lugar de las raíces**: con los polinomios de la `FuncionTransferencia`, la ecuación característica y el Durand-Kerner del capítulo 21, dibuja el lugar con Kp.
- **La planta térmica no lineal**: una clase propia con la Rth que depende de la temperatura (convección natural), para ver cuánto se equivoca el modelo lineal lejos del punto de trabajo.

## Solución

<details class="ej" markdown="1">
<summary>La solución completa</summary>

```python
import cmath
from collections import deque


class FuncionTransferencia:
    """num(s)/den(s), coeficientes de mayor a menor grado; forma canónica controlable."""

    def __init__(self, num, den):
        if len(num) > len(den):
            raise ValueError("una función de transferencia impropia no se puede simular")
        self.num, self.den = list(num), list(den)
        self.a = [c / den[0] for c in den[1:]]            # sⁿ + a1·sⁿ⁻¹ + … + an
        b = [0.0] * (len(den) - len(num)) + [c / den[0] for c in num]
        self.d = b[0]                                      # parte directa (grado igual)
        n = len(self.a)
        self.c = [b[n - i] - self.d * self.a[n - i - 1] for i in range(n)]
        self.x = [0.0] * n

    def ganancia_estatica(self):
        return self.num[-1] / self.den[-1]

    def frecuencia(self, w):
        s = 1j * w

        def evalua(p):
            return sum(c * s ** (len(p) - 1 - k) for k, c in enumerate(p))

        return evalua(self.num) / evalua(self.den)

    def _derivadas(self, x, u):
        n = len(x)
        return x[1:] + [u - sum(self.a[n - 1 - i] * x[i] for i in range(n))]

    def en_equilibrio(self, u0):
        self.x = [0.0] * len(self.a)
        if self.x:
            self.x[0] = u0 / self.a[-1]

    def paso(self, u, dt):
        """Runge-Kutta 4 con la entrada constante durante el paso; devuelve la salida."""
        x = self.x
        if x:
            k1 = self._derivadas(x, u)
            k2 = self._derivadas([xi + dt / 2 * k for xi, k in zip(x, k1)], u)
            k3 = self._derivadas([xi + dt / 2 * k for xi, k in zip(x, k2)], u)
            k4 = self._derivadas([xi + dt * k for xi, k in zip(x, k3)], u)
            self.x = [xi + dt / 6 * (a + 2 * b + 2 * c + d)
                      for xi, a, b, c, d in zip(x, k1, k2, k3, k4)]
        return sum(ci * xi for ci, xi in zip(self.c, self.x)) + self.d * u


class Retardo:
    def __init__(self, theta):
        self.theta, self.u0, self.cola = theta, 0.0, None

    def ganancia_estatica(self):
        return 1.0

    def frecuencia(self, w):
        return cmath.exp(-1j * w * self.theta)

    def en_equilibrio(self, u0):
        self.u0, self.cola = u0, None

    def paso(self, u, dt):
        if self.cola is None:                              # dt se conoce aquí
            self.cola = deque([self.u0] * round(self.theta / dt))
        self.cola.append(u)
        return self.cola.popleft()


class Serie:
    def __init__(self, *bloques):
        self.bloques = bloques

    def ganancia_estatica(self):
        return math.prod(b.ganancia_estatica() for b in self.bloques)

    def frecuencia(self, w):
        return math.prod(b.frecuencia(w) for b in self.bloques)

    def en_equilibrio(self, u0):
        for b in self.bloques:
            b.en_equilibrio(u0)
            u0 *= b.ganancia_estatica()

    def paso(self, u, dt):
        for b in self.bloques:
            u = b.paso(u, dt)
        return u


class PID:
    def __init__(self, kp, ti=math.inf, td=0.0, n=10.0, b=1.0,
                 u_min=-math.inf, u_max=math.inf, antiwindup=True):
        self.kp, self.ti, self.td, self.n, self.b = kp, ti, td, n, b
        self.u_min, self.u_max, self.antiwindup = u_min, u_max, antiwindup
        self.reiniciar()

    def reiniciar(self, u0=0.0):
        self.i, self.d, self.y_previa = u0, 0.0, None

    def frecuencia(self, w):
        s = 1j * w
        return self.kp * (1 + 1 / (self.ti * s) + self.td * s / (1 + self.td * s / self.n))

    def paso(self, r, y, dt):
        e = r - y
        if self.td > 0 and self.y_previa is not None:
            tf = self.td / self.n
            self.d = (tf * self.d - self.kp * self.td * (y - self.y_previa)) / (tf + dt)
        self.y_previa = y
        u = self.kp * (self.b * r - y) + self.i + self.d
        satura = (u > self.u_max and e > 0) or (u < self.u_min and e < 0)
        if not (self.antiwindup and satura):
            self.i += self.kp * dt / self.ti * e
        return min(max(u, self.u_min), self.u_max)


class Resultado:
    def __init__(self):
        self.t, self.r, self.y, self.u = [], [], [], []


class Lazo:
    def __init__(self, planta, controlador, dt):
        self.planta, self.controlador, self.dt = planta, controlador, dt

    def simular(self, t_fin, ref, perturbacion=lambda t: 0.0, u0=0.0):
        self.planta.en_equilibrio(u0)
        self.controlador.reiniciar(u0)
        y = u0 * self.planta.ganancia_estatica()
        res = Resultado()
        for k in range(round(t_fin / self.dt)):
            t = k * self.dt
            r = ref(t)
            u = self.controlador.paso(r, y, self.dt)       # con la salida del paso anterior
            y = self.planta.paso(u + perturbacion(t), self.dt)
            res.t.append(t + self.dt)
            res.r.append(r)
            res.y.append(y)
            res.u.append(u)
        return res


def sobreoscilacion(res, inicial, final):
    pico = max(res.y) if final >= inicial else min(res.y)
    return 100 * (pico - final) / (final - inicial)


def establecimiento(res, final, banda, desde=0.0):
    fuera = [t for t, y in zip(res.t, res.y) if t >= desde and abs(y - final) > banda]
    return (fuera[-1] - desde) if fuera else 0.0


def iae(res, desde=0.0):
    dt = res.t[1] - res.t[0]
    return sum(abs(r - y) * dt for t, r, y in zip(res.t, res.r, res.y) if t >= desde)


def margenes(lazo, w_min=1e-5, w_max=10.0, puntos=8000):
    ws = [w_min * (w_max / w_min) ** (k / puntos) for k in range(puntos + 1)]
    fases, previa = [], None
    for w in ws:
        p = math.degrees(cmath.phase(lazo(w)))
        if previa is not None:
            p -= 360 * round((p - previa) / 360)           # sin saltos de 360°
        fases.append(p)
        previa = p
    modulos = [abs(lazo(w)) for w in ws]
    ic = next(i for i in range(1, len(ws)) if modulos[i - 1] >= 1 > modulos[i])
    ig = next((i for i in range(1, len(ws)) if fases[i - 1] > -180 >= fases[i]), None)
    mg = math.inf if ig is None else -20 * math.log10(modulos[ig])
    return ws[ic], 180 + fases[ic], mg, max(1 / abs(1 + lazo(w)) for w in ws)


def simc(k, tau, theta, tc=None):
    tc = theta if tc is None else tc
    return tau / (k * (tc + theta)), min(tau, 4 * (tc + theta))


print(comprobar(FuncionTransferencia, Retardo, Serie, PID, Lazo, sobreoscilacion, establecimiento, iae, margenes, simc))  # => todas las pruebas superadas
```

Y el ejemplo del principio, con la planta térmica de 25 a 50 °C, ya funcionando:

```python
planta = Serie(FuncionTransferencia([5.0], [300.0, 1.0]), Retardo(15.0))
kp, ti = simc(5.0, 300.0, 15.0)
pid = PID(kp, ti, u_min=0.0, u_max=10.08)
res = Lazo(planta, pid, dt=0.1).simular(3000.0, ref=lambda t: 25.0)
print(round(max(res.y), 2), round(establecimiento(res, 25.0, 0.5)), round(iae(res)))  # => 25.0 330 2819
wc, mf, mg, ms = margenes(lambda w: pid.frecuencia(w) * planta.frecuencia(w))
print(f"cruce {wc:.4f} rad/s, MF {mf:.1f}°, MG {mg:.1f} dB, Ms {ms:.2f}")  # => cruce 0.0342 rad/s, MF 52.5°, MG 9.6 dB, Ms 1.65
```

En el arranque en frío, el actuador saturado decide la subida (capítulo 18) y el *anti-windup* evita que se pase: la salida no supera los 25 K y el establecimiento en ±0,5 K, 330 s, lo marca el tiempo que tardan 10 W en calentar el disipador. Los márgenes son los del capítulo 21, al décimo.

Y el motor de referencia, con su lazo de velocidad del capítulo 22 (en rad/s del eje del motor y voltios, con el puente H limitado a ±12 V y el retardo del muestreo a 1 kHz sumado al de la planta), un escalón de 200 rad/s desde el régimen a 6 V:

```python
motor = Serie(FuncionTransferencia([45.3], [13.8e-3, 1.0]), Retardo(2.07e-3))
pi_motor = PID(0.0738, 13.8e-3, u_min=-12.0, u_max=12.0)
res = Lazo(motor, pi_motor, dt=1e-4).simular(0.1, ref=lambda t: 271.8 if t < 0.01 else 471.8, u0=6.0)
print(round(max(res.u), 2), round(max(res.y), 1), round(establecimiento(res, 471.8, 4.0, desde=0.01) * 1e3, 1))  # => 12.0 471.6 46.5
```

El mando toca los 12 V durante el escalón (el golpe proporcional pedía 14,8 V) y la velocidad se acerca a 471,8 rad/s sin pasarse, pero tarda 46,5 ms en entrar en ±4 rad/s, cuando la sintonía prometía unos pocos milisegundos. Dos razones. La primera: para mantener 471,8 rad/s hacen falta 10,4 V, y con 12 V de techo solo quedan 1,6 V de sobra para acelerar al final. La segunda, más interesante: durante la saturación, la integración condicional deja la integral congelada en los 6 V del principio, y al salir tiene que subirla hasta 10,4 V con un error ya pequeño, lo que lleva decenas de milisegundos. Es el lado malo de la integración condicional, y la razón de que el capítulo 24 compare otras formas de *anti-windup*. El modelo lineal no ve la corriente: con 6 V de golpe de más en bornes, el motor pediría más de un amperio durante el arranque, por encima de lo que aguanta la reductora (capítulo 9 de *Potencia*). Esa es la razón del lazo de corriente en cascada del capítulo 25.

**Detalles que merece la pena mirar**

- **La forma canónica no es la única.** La observable, la diagonal (con los polos) o la de Jordan dan la misma función de transferencia con otros estados. La controlable es la más fácil de escribir desde los coeficientes; con polinomios de grado alto, sus coeficientes son muy sensibles a los redondeos, y los programas serios trabajan con secciones de segundo orden en serie (los *biquads* del capítulo 15).
- **RK4 con la entrada constante** es exactamente lo que hace un controlador digital con su retenedor de orden cero. Si la entrada cambiara dentro del paso (una consigna en rampa continua), habría que evaluarla en los puntos intermedios.
- **El retardo cuantificado.** round(θ/dt) muestras: con θ = 2,07 ms y dt = 0,1 ms, 21 muestras, 2,1 ms. Para retardos que no son múltiplos de dt, una interpolación lineal entre dos muestras de la cola lo arregla.
- **La medida usa la salida del paso anterior**, una muestra de retardo deliberada que hace el simulador igual de pesimista que el controlador real. Si se quita (usando una salida «sin retardo» calculada antes del mando), los lazos rápidos salen más estables de lo que serán.
- **`margenes` barre 8000 frecuencias**: es lento, pero no se equivoca con los cruces múltiples ni con las vueltas del retardo, que es donde fallan los métodos más listos. Si hay varios cruces de 0 dB, devuelve el primero, que no siempre es el que manda: mira la curva (capítulo 21 de *Potencia*, donde había tres).
- **Una sola fuente de verdad**: como `paso` y `frecuencia` salen de los mismos coeficientes, el modelo que simulas y el que analizas no pueden separarse. Es una buena regla para cualquier herramienta de diseño, y una buena razón para usar este simulador en los capítulos que siguen.
</details>
