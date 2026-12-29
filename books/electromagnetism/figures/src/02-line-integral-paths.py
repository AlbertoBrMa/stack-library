"""Capítulo 2: dos caminos de A a B en el campo que gira, (-y, x)."""

from typing import Final

from figures.em_fields import Grid, arrow_grid, tag
from figures.plot_axes import Plot
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

SIZE: Final = 380.0
SPAN: Final = (-0.3, 1.3)
ARROWS: Final = Grid(-0.2, 1.2, -0.2, 1.2, 8, 8)
A: Final = (0.0, 0.0)
B: Final = (1.0, 1.0)
CORNER: Final = (1.0, 0.0)
PATH_WIDTH: Final = 3.0


def swirl(x: float, y: float) -> tuple[float, float]:
    return -y, x


def draw() -> str:
    c = Canvas(SIZE, SIZE)
    plot = Plot(0, 0, SIZE, SIZE, SPAN, SPAN)
    arrow_grid(c, plot, swirl, ARROWS, color=MUTE, log=False)
    c.arrow([plot.px(*A), plot.px(*B)], color=BLUE, width=PATH_WIDTH)
    c.line([plot.px(*A), plot.px(*CORNER)], color=YEL, width=PATH_WIDTH)
    c.arrow([plot.px(*CORNER), plot.px(*B)], color=YEL, width=PATH_WIDTH)
    for (x, y), name in ((A, "A"), (B, "B")):
        c.circle(*plot.px(x, y), 4, fill=INK)
        tag(c, plot, x - 0.07, y + 0.07, name)
    tag(c, plot, 0.42, 0.62, "directo: 0", BLUE)
    tag(c, plot, 1.12, 0.45, "rodeo: 1", YEL)
    return c.render()
