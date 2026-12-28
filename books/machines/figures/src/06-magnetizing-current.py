"""Capítulo 6: flujo senoidal y corriente magnetizante deformada por la saturación."""

import math

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE
from figures.svg import Canvas

F = 50
W = 2 * math.pi * F
LAM_MAX = math.sqrt(2) * 230 / W
L0 = 55.0
I_PEAK = 37.6        # mA: pico de la corriente con la curva del libro
I_LINEAR = 28.1      # mA: pico de la senoide con la misma fundamental


def i_mag(lam: float) -> float:
    return lam / L0 * (1 + (lam / LAM_MAX) ** 8)


def draw() -> str:
    c = Canvas(640, 360)
    ax = Plot(80, 40, 500, 250, (0, 20), (-40, 40))
    ax.frame(c, ticks([0, 5, 10, 15, 20], unit="ms"), ticks([-40, -20, 0, 20, 40]),
             "tiempo", "corriente (mA) y flujo (escalado)", x_grid=True)
    scale = 30 / LAM_MAX     # el flujo se dibuja con 30 de pico, en las unidades del eje
    ax.function(c, lambda t: scale * LAM_MAX * math.sin(W * t / 1000), color=MUTE, dashed=True)
    ax.function(c, lambda t: I_LINEAR * math.sin(W * t / 1000), color=INK, dashed=True)
    ax.function(c, lambda t: 1000 * i_mag(LAM_MAX * math.sin(W * t / 1000)), color=BLUE)
    ax.label(c, 5.6, I_PEAK, "corriente: 37,6 mA de pico", BLUE)
    ax.label(c, 0.6, -16, "núcleo lineal (negro): 28,1 mA de pico", INK)
    ax.label(c, 0.6, -30, "flujo λ (gris): 1,04 V·s de pico", MUTE)
    return c.render()
