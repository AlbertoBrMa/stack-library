"""Capítulo 19: resistencia entre bornes girando el eje de un rotor de 7 delgas."""

import math

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, YEL
from figures.svg import Canvas

STEPS = 28


def r_terminals(coils: list[float], a: float, width: float = 0.3, r_brush: float = 0.1) -> float:
    """El modelo del capítulo: dos caminos en paralelo entre las escobillas."""
    n = len(coils)

    def touched(x: float) -> set[int]:
        return {k % n for k in range(math.floor(x) - 1, math.floor(x) + 3)
                if abs(x - k) < 0.5 + width / 2}

    ta, tb = touched(a), touched(a + n / 2)

    def path(step: int) -> float:
        k = next(s for s in ta if (s + step) % n not in ta)
        r = 0.0
        while k not in tb:
            r += coils[k if step == 1 else (k - 1) % n]
            k = (k + step) % n
        return r

    r1, r2 = path(1), path(-1)
    both = r2 if r1 == math.inf else r1 if r2 == math.inf else r1 * r2 / (r1 + r2)
    return both + 2 * r_brush


def turn(coils: list[float]) -> list[tuple[float, float]]:
    n = len(coils)
    return [(k * 360 / STEPS, r_terminals(coils, k * n / STEPS)) for k in range(STEPS)]


def draw() -> str:
    c = Canvas(660, 340)
    ax = Plot(70, 40, 560, 220, (0, 360), (2, 12))
    ax.frame(c, ticks([0, 60, 120, 180, 240, 300, 360], unit="°"),
             ticks([2, 4, 6, 8, 10, 12], unit="Ω"), "posición del eje",
             "resistencia entre bornes", x_grid=True)
    series = [
        ([2.6] * 7, BLUE),
        ([2.6] * 6 + [math.inf], YEL),
        ([2.6] * 6 + [0.2], INK),
    ]
    for coils, color in series:
        points = turn(coils)
        ax.curve(c, points, color=color, width=1.0)
        for x, y in points:
            c.circle(*ax.px(x, y), 2.5, fill=color)
    ax.label(c, 5, 11.3, "bobina abierta", YEL)
    ax.label(c, 5, 5.5, "sano", BLUE)
    ax.label(c, 5, 2.7, "bobina en cortocircuito", INK)
    return c.render()
