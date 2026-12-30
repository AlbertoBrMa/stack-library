"""Capítulo 8: número de condición de la matriz de Hilbert y error de la solución con la LU.

El error sale de resolver H·x = H·(1, …, 1) en `float` con eliminación y pivoteo parcial
(`linalg.solve`, la misma cuenta que la LU del capítulo); solo usa sumas, restas, productos y
divisiones. El eje vertical es el del exponente (`la_logplot`), para no depender del último bit
de la libm.
"""

import sys
from fractions import Fraction

from figures.calc_labels import legend
from figures.la_logplot import decade_ticks, exponent
from figures.la_sys_model import condition_inf, hilbert
from figures.linalg import solve
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

SIZES = range(2, 15)
EPS = sys.float_info.epsilon
PLOT = Plot(70, 30, 500, 300, (2.0, 14.0), (-16.0, 20.0))


def _error(n: int) -> float:
    h = hilbert(n)
    b = [float(sum(row, Fraction(0))) for row in h]
    x = solve([[float(v) for v in row] for row in h], b)
    return max(abs(v - 1) for v in x)


def draw() -> str:
    c = Canvas(640, 390)
    PLOT.frame(c, ticks(range(2, 15, 2)), decade_ticks(range(-16, 21, 4)), "tamaño n",
               "κ∞ y error")
    kappas = {n: condition_inf(hilbert(n)) for n in SIZES}
    PLOT.curve(c, [(n, exponent(kappas[n] * Fraction(EPS))) for n in SIZES], color=MUTE,
               dashed=True)
    PLOT.curve(c, [(n, exponent(kappas[n])) for n in SIZES], color=YEL)
    PLOT.curve(c, [(n, exponent(_error(n))) for n in SIZES], color=BLUE)
    c.line([PLOT.px(2, 0), PLOT.px(14, 0)], color=INK)
    PLOT.note(c, 2.3, 0.8, "error relativo 1: ninguna cifra correcta")
    legend(c, PLOT.left + 20, PLOT.top + 20,
           [("número de condición κ∞", YEL), ("error de la solución con la LU", BLUE),
            ("κ∞·ε", MUTE)], backdrop=True)
    return c.render()
