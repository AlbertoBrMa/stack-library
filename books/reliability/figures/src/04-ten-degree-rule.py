"""Capítulo 4: factor de aceleración por cada 10 °C según Arrhenius, frente a la regla del 2."""

import math

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE, YEL, YEL_BG
from figures.svg import Canvas

K = 8.617e-5
ENERGIES = ((1.0, INK), (0.7, BLUE), (0.5, YEL))


def factor(ea: float, t_c: float) -> float:
    t = t_c + 273.15
    return math.exp(ea / K * (1 / t - 1 / (t + 10)))


def draw() -> str:
    c = Canvas(640, 400)
    ax = Plot(90, 40, 500, 280, (20, 130), (1, 4))
    band = [ax.px(60, 4), ax.px(95, 4), ax.px(95, 1), ax.px(60, 1)]
    c.polygon(band, fill=YEL_BG)
    ax.frame(c, ticks(range(20, 131, 10), unit="°C"), ticks([1, 1.5, 2, 2.5, 3, 3.5, 4], 1),
             "temperatura", "factor por el que se divide la vida al subir 10 °C")
    ts = [20 + k * 0.5 for k in range(221)]
    ax.curve(c, [(20, 2), (130, 2)], color=MUTE, dashed=True)
    for ea, color in ENERGIES:
        ax.curve(c, [(t, factor(ea, t)) for t in ts], color=color)
    ax.label(c, 24, 3.75, "Ea = 1,0 eV", INK)
    ax.label(c, 24, 2.65, "Ea = 0,7 eV", BLUE)
    ax.label(c, 24, 1.62, "Ea = 0,5 eV", YEL)
    ax.label(c, 31, 2.1, "regla de los 10 °C", MUTE)
    ax.note(c, 77.5, 3.85, "B ≈ 2 según un fabricante", color=MUTE, anchor="middle")
    return c.render()
