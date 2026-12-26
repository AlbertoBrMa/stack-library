"""Capítulo 19: la respuesta al escalón de la planta térmica y su primer orden con retardo."""

import math

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

K, T1, T2, DP = 5.0, 300.0, 15.0, 5.76
TAU, THETA = 300.1, 15.1
FINAL = K * DP


def plant(t: float) -> float:
    return FINAL * (1 - (T1 * math.exp(-t / T1) - T2 * math.exp(-t / T2)) / (T1 - T2))


def fopdt(t: float) -> float:
    return FINAL * (1 - math.exp(-(t - THETA) / TAU)) if t > THETA else 0.0


def draw() -> str:
    c = Canvas(640, 560)
    ax = Plot(70, 40, 530, 270, (0, 1500), (0, 32))
    ax.frame(c, ticks(range(0, 1501, 250), unit="s"), ticks(range(0, 31, 5), unit="K"),
             "tiempo desde el escalón", "incremento de temperatura")
    ax.function(c, lambda _t: FINAL, color=MUTE, dashed=True)
    ax.function(c, plant, color=INK)
    ax.function(c, fopdt, color=BLUE, dashed=True)
    for frac, t in ((0.283, 115.2), (0.632, 315.3)):
        y = frac * FINAL
        c.line([ax.px(0, y), ax.px(t, y), ax.px(t, 0)], color=YEL, width=1.0, dashed=True)
        c.circle(*ax.px(t, y), 4, fill=YEL)
    ax.label(c, 130, 6.5, "28,3 % a los 115 s", YEL)
    ax.label(c, 330, 16.5, "63,2 % a los 315 s", YEL)
    ax.label(c, 1150, 31.2, "final: 28,8 K", MUTE)
    ax.label(c, 700, 21, "planta (dos polos)", INK)
    ax.label(c, 700, 17.5, "K = 5,0 K/W, \N{GREEK SMALL LETTER TAU} = 300 s, "
             "\N{GREEK SMALL LETTER THETA} = 15 s", BLUE)
    err = Plot(70, 410, 530, 90, (0, 1500), (-0.6, 0.6))
    err.frame(c, ticks(range(0, 1501, 250), unit="s"), ticks((-0.5, 0, 0.5), 1, "K"),
              "tiempo desde el escalón", "planta menos ajuste")
    err.function(c, lambda t: plant(t) - fopdt(t), steps=750, color=INK)
    return c.render()
