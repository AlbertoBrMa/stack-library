"""Capítulo 22: la cuerda pulsada a un quinto, seis instantáneas por d'Alembert."""

from functools import partial
from typing import Final

from figures.ode_pde_model import STRING_C, STRING_LENGTH, dalembert
from figures.ode_pde_plot import MM, profile
from figures.plot_axes import Plot, decimal, ticks
from figures.style import BLUE, INK, SMALL_SIZE
from figures.svg import Canvas, TextStyle

WIDTH: Final = 560.0
LEFT: Final = 50.0
TOP: Final = 28.0
PANEL_W: Final = 420.0
PANEL_H: Final = 48.0
PANEL_GAP: Final = 22.0
Y_SPAN: Final = (-2.4, 2.4)
MS: Final = 1e-3
PERIOD: Final = 2 * STRING_LENGTH / STRING_C
INSTANTS: Final = (0.5 * MS, 1.5 * MS, 2.5 * MS, PERIOD / 2, PERIOD)
TIMES: Final = ((0.0, "t = 0"), *((t, f"{decimal(t / MS, 1)} ms") for t in INSTANTS))
STEPS: Final = 260
LABEL_STYLE: Final = TextStyle(anchor="start", size=SMALL_SIZE, color=INK)
HEIGHT: Final = TOP + len(TIMES) * (PANEL_H + PANEL_GAP) + 30.0


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    last = len(TIMES) - 1
    for k, (t, label) in enumerate(TIMES):
        panel = Plot(LEFT, TOP + k * (PANEL_H + PANEL_GAP), PANEL_W, PANEL_H,
                     (0.0, STRING_LENGTH / MM), Y_SPAN)
        x_ticks = ticks(range(0, 651, 130)) if k == last else []
        x_name = "x (mm)" if k == last else ""
        y_name = "desplazamiento (mm)" if k == 0 else ""
        panel.frame(c, x_ticks, ticks((-2, 0, 2)), x_name, y_name)
        points = profile(partial(dalembert, t=t), STEPS, STRING_LENGTH)
        panel.curve(c, points, color=BLUE)
        c.text(panel.right + 10, panel.y(0.0), label, LABEL_STYLE)
    return c.render()
