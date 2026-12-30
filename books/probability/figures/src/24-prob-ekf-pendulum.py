"""Capítulo 24: el péndulo con 1,2 rad de amplitud, el filtro extendido y el lineal."""

from typing import Final

from figures.calc_labels import legend
from figures.plot_axes import Plot, ticks
from figures.prob_est_pendulum_model import PERIOD, ekf, simulate
from figures.prob_plot import indexed
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas

AMPLITUDE: Final = 1.2
SAMPLES: Final = 1000
SHOWN: Final = 300
AX: Final = Plot(70, 30, 560, 280, (0.0, SHOWN * PERIOD), (-1.5, 1.5))


def draw() -> str:
    c = Canvas(660, 430)
    angles, measured = simulate(SAMPLES, AMPLITUDE)
    AX.frame(c, ticks((0, 0.5, 1, 1.5, 2, 2.5, 3), digits=1),
             ticks((-1.5, -1, -0.5, 0, 0.5, 1, 1.5), digits=1), "tiempo (s)", "ángulo (rad)")
    series = ((angles, BLUE, False), (ekf(measured), YEL, False),
              (ekf(measured, linear=True), MUTE, True))
    for values, color, dashed in series:
        AX.curve(c, indexed(values, range(SHOWN), PERIOD), color=color, dashed=dashed)
    legend(c, 90, 370, [("ángulo real", BLUE), ("filtro extendido", YEL),
                        ("filtro lineal (ángulos pequeños)", MUTE)])
    return c.render()
