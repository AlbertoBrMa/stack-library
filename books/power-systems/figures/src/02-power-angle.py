"""Capítulo 2: P12 y Q12 frente al ángulo entre dos nudos (V1 = V2 = 1, X = 0,1 p.u.)."""

import math

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, BLUE_BG, YEL, Tone
from figures.svg import Canvas

X = 0.1
WORK_LIMIT = 30.0          # grados: la zona de trabajo habitual


def p12(deg: float) -> float:
    return math.sin(math.radians(deg)) / X


def q12(deg: float) -> float:
    return (1 - math.cos(math.radians(deg))) / X


def draw() -> str:
    c = Canvas(600, 330)
    plot = Plot(70, 40, 480, 230, (0, 180), (0, 20))
    x0, y0 = plot.px(0, 20)
    x1, _ = plot.px(WORK_LIMIT, 0)
    c.rect(x0, y0, x1 - x0, plot.height, tone=Tone(BLUE_BG, BLUE_BG), radius=0, width=0)
    plot.frame(c, ticks(range(0, 181, 30), unit="°"), ticks(range(0, 21, 5)),
               "ángulo δ entre los nudos", "potencia (p.u.)", x_grid=True)
    plot.function(c, p12, color=BLUE)
    plot.function(c, q12, color=YEL)
    plot.label(c, 138, 9.6, "P12 = sen δ / X", BLUE)
    plot.label(c, 36, 14.6, "Q12 = (1 \N{MINUS SIGN} cos δ) / X", YEL)
    plot.note(c, 2, 18.6, "zona de")
    plot.note(c, 2, 17.4, "trabajo")
    return c.render()
