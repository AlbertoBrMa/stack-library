"""Capítulo 4: error relativo de (1 - cos x)/x² con la fórmula ingenua y con la reescrita.

La figura es ruido de redondeo, que cambia con el último bit de x: las abscisas salen de
`decade_points` (sin libm), el seno y el coseno de su serie en decimal y los cuadrados de x·x
(`x ** 2` llama a `pow` de la libm), así que sale igual en cualquier máquina.
"""

import math
from decimal import Decimal, localcontext
from typing import Final

from figures.calc_common import decade_points
from figures.calc_labels import legend, power_ticks
from figures.plot_axes import Plot
from figures.style import BLUE, YEL
from figures.svg import Canvas

X_EXPONENTS: Final = (-9, -1)
X_SPAN: Final = (1e-9, 1e-1)
ERROR_FLOOR: Final = 1e-17
PER_DECADE: Final = 20
DIGITS: Final = 60
TINY: Final = Decimal(10) ** -80


def _series(x: Decimal, first_power: int) -> Decimal:
    """Serie de Taylor del coseno (first_power = 0) o del seno (1), con DIGITS cifras."""
    term = x**first_power / math.factorial(first_power)
    total = Decimal(0)
    k = first_power
    while abs(term) > TINY:
        total += term
        term = -term * x * x / ((k + 1) * (k + 2))
        k += 2
    return total


def rounded_cos(x: float) -> float:
    """cos x redondeado correctamente a doble: no depende de la libm de la máquina."""
    with localcontext() as ctx:
        ctx.prec = DIGITS
        return float(_series(Decimal(x), 0))


def rounded_sin(x: float) -> float:
    with localcontext() as ctx:
        ctx.prec = DIGITS
        return float(_series(Decimal(x), 1))


def naive(x: float) -> float:
    return (1 - rounded_cos(x)) / (x * x)


def stable(x: float) -> float:
    half = rounded_sin(x / 2)
    return 2 * half * half / (x * x)


def exact(x: float) -> float:
    """El valor de la función calculado con DIGITS cifras y redondeado a doble."""
    with localcontext() as ctx:
        ctx.prec = DIGITS
        d = Decimal(x)
        return float((1 - _series(d, 0)) / (d * d))


def relative_error(f: float, x: float) -> float:
    return max(abs(f - exact(x)) / exact(x), ERROR_FLOOR)


def draw() -> str:
    c = Canvas(640, 360)
    ax = Plot(80, 30, 400, 270, X_SPAN, (ERROR_FLOOR, 1.0), x_log=True, y_log=True)
    ax.frame(c, power_ticks(range(-9, 0, 2)), power_ticks(range(-16, 1, 4)), "x", "error relativo",
             x_grid=True)
    xs = decade_points(*X_EXPONENTS, PER_DECADE)
    ax.curve(c, [(x, relative_error(naive(x), x)) for x in xs], color=YEL)
    ax.curve(c, [(x, relative_error(stable(x), x)) for x in xs], color=BLUE)
    legend(c, 500, 60, [("ingenua", YEL), ("reescrita", BLUE)])
    return c.render()
