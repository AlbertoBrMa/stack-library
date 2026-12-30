"""El péndulo del capítulo 24 de *Probabilidad*: el filtro extendido frente al lineal.

Un péndulo de 0,5 m con rozamiento viscoso, empujones aleatorios en la velocidad y una cámara que
mide la posición horizontal de la masa, L·sin(phi), con 2 cm de ruido (semilla 2026, en el mismo
orden que el capítulo: primero el movimiento y después las medidas). El estado se redondea con
`ode_plot.steady` en cada periodo de muestreo, para que el seno de la libm no llegue a las figuras.
"""

import math
from collections.abc import Sequence
from typing import Final

from figures.ode_plot import steady
from figures.prob_plot import rng

GRAVITY: Final = 9.81
LENGTH: Final = 0.5
DAMPING: Final = 0.05
PERIOD: Final = 0.01
SUBSTEPS: Final = 20
POSITION_SIGMA: Final = 0.02
KICK_SIGMA: Final = 0.01
SEED: Final = 2026
START_P: Final = ((0.01, 0.0), (0.0, 1.0))


def simulate(n: int, angle: float) -> tuple[list[float], list[float]]:
    gen = rng(SEED)
    w, h, angles = 0.0, PERIOD / SUBSTEPS, []
    for _ in range(n):
        for _ in range(SUBSTEPS):
            w += (-GRAVITY / LENGTH * math.sin(angle) - DAMPING * w) * h
            angle += w * h
        w = steady(w + gen.gauss(0, KICK_SIGMA))
        angle = steady(angle)
        angles.append(angle)
    return angles, [LENGTH * math.sin(a) + gen.gauss(0, POSITION_SIGMA) for a in angles]


def _model(phi: float, linear: bool) -> tuple[float, float]:
    return (phi, 1.0) if linear else (math.sin(phi), math.cos(phi))


def ekf(measured: Sequence[float], *, linear: bool = False) -> list[float]:
    """Filtro extendido (o lineal de ángulos pequeños) del capítulo; devuelve los ángulos."""
    g_l = GRAVITY / LENGTH
    x = [math.asin(max(-1.0, min(1.0, measured[0] / LENGTH))), 0.0]
    p = [list(row) for row in START_P]
    out = []
    for y in measured:
        sine, cosine = _model(x[0], linear)
        ph = [p[0][0] * LENGTH * cosine, p[1][0] * LENGTH * cosine]
        s = LENGTH * cosine * ph[0] + POSITION_SIGMA**2
        e = y - LENGTH * sine
        x = [x[i] + ph[i] / s * e for i in range(2)]
        p = [[p[i][j] - ph[i] / s * ph[j] for j in range(2)] for i in range(2)]
        out.append(x[0])
        sine, cosine = _model(x[0], linear)
        f = [[1.0, PERIOD], [-PERIOD * g_l * cosine, 1 - PERIOD * DAMPING]]
        x = [x[0] + PERIOD * x[1], x[1] + PERIOD * (-g_l * sine - DAMPING * x[1])]
        fp = [[sum(f[i][k] * p[k][j] for k in range(2)) for j in range(2)] for i in range(2)]
        p = [[sum(fp[i][k] * f[j][k] for k in range(2)) for j in range(2)] for i in range(2)]
        p[1][1] += KICK_SIGMA**2
    return out


__all__ = ["PERIOD", "ekf", "simulate"]
