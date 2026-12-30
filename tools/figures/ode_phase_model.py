"""Datos de la Parte III de *Ecuaciones diferenciales* (capítulos 10-14) que no son de referencia.

Los sistemas de referencia (RLC, péndulo con y sin rozamiento, Van der Pol, Lotka-Volterra, SIR
y la latencia del SEIR) están en `ode_model_ref`; aquí van los ejemplos propios de estos
capítulos, con los mismos números que el texto: las matrices del capítulo 10, el generador del
capítulo 11 (la máquina contra el nudo infinito de *Sistemas eléctricos de potencia* 20), el foco
que esconde un centro lineal, el puente de Wien del capítulo 12, el SEIR del 13 y la competencia
del proyecto del 14.
"""

import math
from typing import Final

from figures.ode_model_ref import SEIR_SIGMA, SIR_BETA, SIR_GAMMA
from figures.ode_phase import Matrix2
from figures.ode_plot import State, System

# Capítulo 10: un ejemplo de cada tipo de equilibrio.
NODE: Final[Matrix2] = ((-3.0, 1.0), (1.0, -3.0))
SADDLE: Final[Matrix2] = ((1.0, 2.0), (2.0, 1.0))
FOCUS: Final[Matrix2] = ((-1.0, -4.0), (1.0, -1.0))
CENTER: Final[Matrix2] = ((0.0, -4.0), (1.0, 0.0))
JORDAN: Final[Matrix2] = ((-2.0, 1.0), (0.0, -2.0))
STAR: Final[Matrix2] = ((-2.0, 0.0), (0.0, -2.0))

# El foco escondido: x' = -y + a·x·r², y' = x + a·y·r² (centro lineal; en polares, r' = a·r³).
HIDDEN_A: Final = (-1.0, 1.0)

# El generador contra el nudo infinito (Sistemas eléctricos de potencia 20, antes de la falta).
GEN_FREQ: Final = 50.0
GEN_H: Final = 4.0                             # s
GEN_PM: Final = 0.8                            # p.u.
GEN_EMF: Final = 1.0668                        # p.u., E' detrás de X'd
GEN_X: Final = 0.70                            # p.u., X'd + transformador + dos líneas
GEN_D: Final = 3.0                             # p.u., amortiguamiento del capítulo 20 de Sistemas
GEN_PMAX: Final = GEN_EMF / GEN_X

# Capítulo 12: puente de Wien con un amplificador de ganancia v_out = K0·v - K3·v³.
WIEN_R: Final = 10e3
WIEN_C: Final = 15e-9
WIEN_K0: Final = 3.2
WIEN_K3: Final = 0.8 / 3                       # V⁻²: amplitud prevista de 1 V en la entrada +

# Capítulo 14: dos especies que compiten (conejos x y ovejas y).
COMPETITION: Final = ((3.0, 1.0, 2.0), (2.0, 1.0, 1.0))   # x' = x(3 - x - 2y), y' = y(2 - x - y)


def hidden_focus(a: float) -> System:
    def f(_t: float, y: State) -> State:
        x0, x1 = y
        r2 = x0 * x0 + x1 * x1
        return (-x1 + a * x0 * r2, x0 + a * x1 * r2)

    return f


def generator(damping: float) -> System:
    """Estado (δ en rad, Δω en rad/s eléctricos): (2H/ωs)·Δω' = Pm - Pmáx·sin δ - (D/ωs)·Δω."""
    ws = 2 * math.pi * GEN_FREQ

    def f(_t: float, y: State) -> State:
        delta, dw = y
        push = ws * (GEN_PM - GEN_PMAX * math.sin(delta)) - damping * dw
        return (dw, push / (2 * GEN_H))

    return f


def generator_equilibria() -> tuple[float, float]:
    """Ángulos del equilibrio estable y de la silla, en rad."""
    d0 = math.asin(GEN_PM / GEN_PMAX)
    return d0, math.pi - d0


def wien(_t: float, y: State) -> State:
    """Estado (tensión de Cs, tensión de la entrada +) del puente de Wien."""
    vs, vp = y
    out = WIEN_K0 * vp - WIEN_K3 * vp**3
    rc = WIEN_R * WIEN_C
    return ((out - vp - vs) / rc, (out - 2 * vp - vs) / rc)


def competition(_t: float, y: State) -> State:
    (a, b, c), (d, e, f) = COMPETITION
    x0, x1 = y
    return (x0 * (a - b * x0 - c * x1), x1 * (d - e * x0 - f * x1))


def seir(_t: float, y: State) -> State:
    """SEIR con las tasas del SIR de referencia y la latencia SEIR_SIGMA."""
    s, e, i, _r = y
    contagios = SIR_BETA * s * i
    return (-contagios, contagios - SEIR_SIGMA * e, SEIR_SIGMA * e - SIR_GAMMA * i, SIR_GAMMA * i)
