"""Capítulo 15: factor de falta a tierra frente al cociente Z0/Z1 (Z1 reactiva pura)."""

import cmath
import math

from figures.plot_axes import Plot, decades, logspace, ticks
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas

A = cmath.rect(1, 2 * math.pi / 3)
RATIO_MIN, RATIO_MAX = 0.1, 1000.0


def factor(z0: complex) -> float:
    """Mayor tensión de las fases sanas en una falta fase-tierra franca, con Z1 = Z2 = j1."""
    z1 = 1j
    i0 = 1 / (2 * z1 + z0)
    v0, v1, v2 = -z0 * i0, 1 - z1 * i0, -z1 * i0
    return max(abs(v0 + A ** 2 * v1 + A * v2), abs(v0 + A * v1 + A ** 2 * v2))


def draw() -> str:
    c = Canvas(640, 330)
    p = Plot(70, 30, 540, 230, (RATIO_MIN, RATIO_MAX), (0.8, 2.0), x_log=True)
    p.frame(c, decades(RATIO_MIN, RATIO_MAX), ticks([0.8, 1.0, 1.2, 1.4, 1.6, 1.8, 2.0], 1),
            "Z0/Z1 (escala logarítmica)", "fases sanas (p.u.)", x_grid=True)
    xs = logspace(RATIO_MIN, RATIO_MAX, 400)
    p.curve(c, [(RATIO_MIN, math.sqrt(3)), (RATIO_MAX, math.sqrt(3))], color=MUTE, dashed=True)
    p.function(c, lambda r: factor(1j * r), xs, color=BLUE)
    p.function(c, lambda r: factor(complex(r, 0)), xs, color=YEL)
    p.label(c, 0.12, 1.79, "√3: neutro aislado", MUTE)
    p.label(c, 12, 1.42, "Z0 reactiva", BLUE)
    p.label(c, 20, 1.93, "Z0 resistiva", YEL)
    for name, ratio in (("N1", 0.45), ("N5", 1.38)):
        x, y = p.px(ratio, factor(1j * ratio))
        c.circle(x, y, 4, fill=BLUE)
        p.note(c, ratio, factor(1j * ratio) - 0.07, name, color=BLUE, anchor="middle")
    return c.render()
