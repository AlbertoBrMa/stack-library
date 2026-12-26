"""Capítulo 19: la parada libre del motor de referencia, sano y con el rozamiento triplicado."""

import math

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas

K, J, T_F, B_V = 0.0218, 1.6e-6, 2.5e-3, 1.4e-6
DT = 1e-4
T_END = 0.3


def coast(extra: float) -> list[tuple[float, float]]:
    """Tensión en bornes (ms, V) con los bornes al aire: E = k·ω."""
    w, t, points = 521.0, 0.0, []
    while t < T_END:
        points.append((t * 1e3, K * w))
        w -= DT * ((T_F + extra) * math.tanh(w / 2) + B_V * w) / J
        t += DT
    return points


def draw() -> str:
    c = Canvas(660, 340)
    ax = Plot(70, 40, 560, 220, (0, 300), (0, 12))
    ax.frame(c, ticks([0, 50, 100, 150, 200, 250, 300], unit="ms"),
             ticks([0, 2, 4, 6, 8, 10, 12], unit="V"), "tiempo desde que se suelta la alimentación",
             "tensión en bornes (E = k·ω)", x_grid=True)
    ax.curve(c, coast(0.0), color=BLUE)
    ax.curve(c, coast(5e-3), color=YEL)
    ax.curve(c, [(0, 5.68), (300, 5.68)], color=MUTE, dashed=True)
    ax.label(c, 150, 6.6, "sano: la mitad a los 137 ms", BLUE)
    ax.label(c, 58, 3.0, "rozamiento triple: 52 ms", YEL)
    ax.note(c, 298, 4.9, "la mitad: 5,68 V", color=MUTE, anchor="end")
    return c.render()
