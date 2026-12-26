"""Capítulo 7: la SOA de un MOSFET de 55 V a 25 °C de cápsula y recalculada a 80 °C y 110 °C."""

import math

from figures.plot_axes import Plot, decades, logspace
from figures.style import BLUE, INK, MUTE, SMALL_SIZE, YEL
from figures.svg import Canvas, TextStyle

FOSTER = [(0.05, 30e-6), (0.3, 0.5e-3), (1.05, 10e-3)]
I_MAX, V_MAX = 160.0, 55.0
VS = logspace(1, V_MAX, 120)


def zth(t: float) -> float:
    return sum(r * (1 - math.exp(-t / tau)) for r, tau in FOSTER)


def line(t: float | None, tj: float, tc: float) -> list[tuple[float, float]]:
    z = 1.4 if t is None else zth(t)
    return [(v, min(I_MAX, (tj - tc) / z / v)) for v in VS]


def draw() -> str:
    c = Canvas(640, 420)
    ax = Plot(80, 40, 520, 290, (1, 100), (0.1, 1000), x_log=True, y_log=True)
    ax.frame(c, decades(1, 100, "V"), decades(0.1, 1000, "A"),
             "tensión drenador-fuente", "corriente de drenador", x_grid=True)
    for t in (100e-6, 1e-3, 10e-3):
        ax.curve(c, line(t, 175, 25), color=INK)
    hot: tuple[float | None, ...] = (1e-3, 10e-3, None)
    for t_hot in hot:
        ax.curve(c, line(t_hot, 110, 80), color=BLUE, width=2.5)
    ax.curve(c, [(V_MAX, 0.1), (V_MAX, I_MAX)], color=MUTE, dashed=True)
    ax.curve(c, [(12, 24), (1, 24)], color=YEL, width=2.5)
    ax.label(c, 1.1, 250, "cápsula a 25 °C, unión a 175 °C: 100 \N{MICRO SIGN}s, 1 ms, 10 ms", INK)
    ax.label(c, 1.1, 0.6, "cápsula a 80 °C, unión a 110 °C: 1 ms, 10 ms, continua", BLUE)
    c.line([(110, 398), (140, 398)], color=YEL, width=2.5)
    c.text(148, 398, "arranque suave de 0,5 ms: 24 A mientras la tensión baja de 12 V a 0",
           TextStyle(anchor="start", size=SMALL_SIZE, color=YEL))
    ax.note(c, 52, 600, "55 V", color=MUTE, anchor="end")
    return c.render()
