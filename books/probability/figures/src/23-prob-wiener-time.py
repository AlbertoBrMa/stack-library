"""Capítulo 23: el AR(1) medido con ruido, el filtro de Kalman causal y el suavizador."""

from typing import Final

from figures.calc_labels import legend
from figures.plot_axes import Plot, ticks
from figures.prob_est_wiener_model import kalman, record, smoother
from figures.prob_plot import indexed, scatter
from figures.style import BLUE, INK, MUTE, SMALL_SIZE, YEL
from figures.svg import Canvas, TextStyle

LENGTH: Final = 4096                 # el registro entero del capítulo
SHOWN: Final = 150
LEGEND_TOP: Final = 388
DOT_R: Final = 2.0
AX: Final = Plot(70, 30, 560, 300, (0.0, float(SHOWN)), (-3.5, 3.5))


def draw() -> str:
    c = Canvas(660, 460)
    signal, measured = record(LENGTH)
    AX.frame(c, ticks((0, 25, 50, 75, 100, 125, 150)), ticks((-3, -2, -1, 0, 1, 2, 3)),
             "muestra", "valor")
    scatter(c, AX, indexed(measured, range(SHOWN)), color=MUTE, radius=DOT_R)
    for series, color, dashed in ((signal, BLUE, False), (kalman(measured), YEL, False),
                                  (smoother(measured), INK, True)):
        AX.curve(c, indexed(series, range(SHOWN)), color=color, dashed=dashed)
    legend(c, 90, LEGEND_TOP, [("señal verdadera", BLUE), ("Kalman causal", YEL),
                        ("suavizado no causal (Wiener)", INK)])
    c.dots([(420, LEGEND_TOP)], DOT_R, color=MUTE)
    c.text(430, LEGEND_TOP, "medidas", TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE))
    return c.render()
