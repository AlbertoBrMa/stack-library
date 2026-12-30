"""Capítulo 4: f(y) = y·(1 - y) de la logística y, debajo, su línea de fases."""

from typing import Final

from figures.ode_first import phase_line
from figures.ode_first_model import LOGISTIC_K, LOGISTIC_R
from figures.plot_axes import AXIS_TEXT, Plot, decimal, ticks
from figures.style import BLUE, INK, THIN
from figures.svg import Canvas

WIDTH: Final = 600.0
HEIGHT: Final = 390.0
Y_SPAN: Final = (-0.25, 1.25)
GRAPH: Final = Plot(70.0, 30.0, 480.0, 230.0, Y_SPAN, (-0.35, 0.3))
LINE: Final = Plot(70.0, 320.0, 480.0, 30.0, Y_SPAN, (0.0, 1.0))
LEVEL: Final = 0.5
EQUILIBRIA: Final = (0.0, LOGISTIC_K)
STEPS: Final = 150
LABEL_DROP: Final = 22.0
TITLE_RISE: Final = 24.0


def rate(y: float) -> float:
    return LOGISTIC_R * y * (1 - y / LOGISTIC_K)


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    GRAPH.frame(c, ticks((-0.25, 0.0, 0.25, 0.5, 0.75, 1.0, 1.25)),
                ticks((-0.3, -0.2, -0.1, 0.0, 0.1, 0.2, 0.3)), "y", "f(y) = y·(1 \N{MINUS SIGN} y)")
    GRAPH.curve(c, [(Y_SPAN[0], 0.0), (Y_SPAN[1], 0.0)], color=INK, width=THIN)
    GRAPH.function(c, rate, steps=STEPS, color=BLUE)
    phase_line(c, LINE, rate, EQUILIBRIA, LEVEL)
    x0, y0 = LINE.px(Y_SPAN[0], LEVEL)
    c.text(x0, y0 - TITLE_RISE, "línea de fases", AXIS_TEXT)
    for point in EQUILIBRIA:
        x, y = LINE.px(point, LEVEL)
        c.text(x, y + LABEL_DROP, f"y = {decimal(point)}", AXIS_TEXT)
    return c.render()
