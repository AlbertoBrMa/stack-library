"""Capítulo 14: el espectro en la entrada con la frecuencia imagen de un superheterodino."""

from typing import Final

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas, TextStyle

WIDTH: Final = 600.0
HEIGHT: Final = 336.0
RF: Final = 433.92
IF: Final = 10.7
LO: Final = RF + IF
IMAGE: Final = LO + IF
PLOT: Final = Plot(60.0, 30.0, 510.0, 220.0, (425.0, 465.0), (0.0, 1.15))


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    PLOT.frame(
        c,
        ticks((425, 430, 435, 440, 445, 450, 455, 460, 465), 0),
        ticks((0.0, 0.5, 1.0)),
        "frecuencia (MHz)",
        "amplitud en la entrada",
    )
    PLOT.stems(c, [(RF, 1.0)], color=BLUE)
    PLOT.stems(c, [(IMAGE, 0.9)], color=YEL)
    c.line([PLOT.px(LO, 0.0), PLOT.px(LO, 1.1)], color=MUTE, dashed=True)
    PLOT.label(c, RF, 1.0, "señal deseada 433,92 MHz", BLUE)
    PLOT.label(c, IMAGE, 0.9, "imagen 455,32 MHz", YEL)
    c.text(
        PLOT.px(LO, 0.0)[0] + 6,
        PLOT.y(0.45),
        "OL 444,62 MHz",
        TextStyle(size=12, color=MUTE, anchor="start"),
    )
    c.text(
        WIDTH / 2,
        HEIGHT - 8,
        "OL por encima de la señal: la imagen queda a 2 FI de la deseada, del otro lado del OL",
        TextStyle(size=12, color=MUTE),
    )
    return c.render()
