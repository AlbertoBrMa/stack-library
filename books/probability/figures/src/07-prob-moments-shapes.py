"""Capítulo 7: cuatro densidades con media 0 y varianza 1 y formas distintas."""

import math
from collections.abc import Callable
from typing import Final

from figures.calc_labels import legend
from figures.ode_plot import steady
from figures.plot_axes import Plot, spaced, ticks
from figures.prob_plot import normal_pdf
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

X_LO, X_HI, Y_HI = -4.0, 5.0, 1.05
STEPS: Final = 600
HALF_WIDTH: Final = math.sqrt(3)          # uniforme de varianza 1 en [-√3, √3]
LAPLACE_SCALE: Final = 1 / math.sqrt(2)   # Laplace de varianza 1: 2·b² = 1


def uniform(x: float) -> float:
    return 1 / (2 * HALF_WIDTH) if abs(x) <= HALF_WIDTH else 0.0


def laplace(x: float) -> float:
    return steady(math.exp(-abs(x) / LAPLACE_SCALE) / (2 * LAPLACE_SCALE))


def shifted_exponential(x: float) -> float:
    return steady(math.exp(-(x + 1))) if x >= -1 else 0.0


def curve(f: Callable[[float], float], lo: float, hi: float) -> list[tuple[float, float]]:
    """La curva en [lo, hi] con sus saltos verticales en los bordes (vale 0 fuera)."""
    inside = [(x, f(x)) for x in spaced(lo, hi, STEPS)]
    return [(lo, 0.0), *inside, (hi, 0.0)]


def draw() -> str:
    c = Canvas(640, 340)
    ax = Plot(70, 30, 540, 250, (X_LO, X_HI), (0, Y_HI))
    ax.frame(c, ticks([-4, -3, -2, -1, 0, 1, 2, 3, 4, 5]), ticks([0, 0.25, 0.5, 0.75, 1], 2),
             "x", "densidad")
    ax.curve(c, curve(uniform, -HALF_WIDTH, HALF_WIDTH), color=MUTE)
    ax.curve(c, curve(laplace, X_LO, X_HI), color=BLUE)
    ax.curve(c, [(x, normal_pdf(x)) for x in spaced(X_LO, X_HI, STEPS)], color=INK)
    ax.curve(c, curve(shifted_exponential, -1, X_HI), color=YEL)
    legend(c, 390, 60, [
        ("uniforme: asimetría 0, exceso −1,2", MUTE),  # noqa: RUF001
        ("normal: 0 y 0", INK),
        ("Laplace: 0 y 3", BLUE),
        ("exponencial desplazada: 2 y 6", YEL),
    ], backdrop=True)
    return c.render()
