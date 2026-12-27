"""Capítulo 7: sondeos medios según el factor de carga, teoría de Knuth y medidas del capítulo."""

import math
from collections.abc import Callable

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, MUTE, SMALL_SIZE, YEL
from figures.svg import Canvas, TextStyle

ALPHAS = [k / 200 for k in range(1, 191)]
# Medidas de medir_abierta en el capítulo (m = 4096, semilla 1), comprobadas con check_examples.
LINEAR = {0.5: (1.5, 2.7), 0.75: (2.4, 7.9), 0.9: (5.9, 50.8)}
DOUBLE = {0.5: (1.4, 2.1), 0.75: (1.9, 4.0), 0.9: (2.6, 10.1)}
Y_MAX = 12.0


def draw() -> str:
    c = Canvas(620, 380)
    ax = Plot(70, 40, 500, 270, (0, 0.95), (0, Y_MAX))
    ax.frame(c, ticks([0, 0.2, 0.4, 0.6, 0.8], 1), ticks([0, 2, 4, 6, 8, 10, 12]),
             "factor de carga \N{GREEK SMALL LETTER ALPHA}", "sondeos por búsqueda")
    two_thirds = ax.x(2 / 3)
    c.line([(two_thirds, ax.top), (two_thirds, ax.bottom)], color=MUTE, dashed=True)
    ax.note(c, 2 / 3 - 0.01, 11.4, "dict: 2/3", color=MUTE, anchor="end")
    def below(f: Callable[[float], float]) -> list[tuple[float, float]]:
        return [(a, f(a)) for a in ALPHAS if f(a) <= Y_MAX + 0.5]

    curves = [
        ("lineal, sin éxito", lambda a: 0.5 * (1 + 1 / (1 - a) ** 2), BLUE, True),
        ("lineal, con éxito", lambda a: 0.5 * (1 + 1 / (1 - a)), BLUE, False),
        ("azar ideal, sin éxito", lambda a: 1 / (1 - a), YEL, True),
        ("azar ideal, con éxito", lambda a: math.log(1 / (1 - a)) / a, YEL, False),
    ]
    bx, by = ax.px(0.015, 11.6)
    c.backdrop(bx, by, 220, ax.y(6.6) - by, radius=4)
    for row, (name, f, color, dashed) in enumerate(curves):
        ax.curve(c, below(f), color=color, dashed=dashed)
        lx, ly = ax.px(0.03, 11 - row)
        c.line([(lx, ly), (lx + 30, ly)], color=color, dashed=dashed, width=2)
        c.text(lx + 38, ly, name, TextStyle(size=SMALL_SIZE, color=color, anchor="start"))
    for table, color in ((LINEAR, BLUE), (DOUBLE, YEL)):
        for a, (ok, fail) in table.items():
            for v in (ok, fail):
                if v <= Y_MAX:
                    c.circle(*ax.px(a, v), 4, fill=color)
    lx, ly = ax.px(0.03, 7)
    c.circle(lx + 15, ly, 4, fill=MUTE)
    legend = TextStyle(size=SMALL_SIZE, color=MUTE, anchor="start")
    c.text(lx + 38, ly, "medidas del capítulo", legend)
    return c.render()
