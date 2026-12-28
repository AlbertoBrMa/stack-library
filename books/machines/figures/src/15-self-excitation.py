"""Capítulo 15: autoexcitación del generador de inducción con condensadores (curva supuesta)."""

import math

from figures.plot_axes import Plot, ticks
from figures.style import BG, BLUE, INK, MUTE, YEL
from figures.svg import Canvas

E_MAX, SLOPE = 325.0, 90.0
UF = "\N{MICRO SIGN}F"
V_PHASE = 400 / math.sqrt(3)


def vacio(i_m: float) -> float:
    return E_MAX * math.tanh(SLOPE * i_m / E_MAX)


def draw() -> str:
    c = Canvas(640, 380)
    ax = Plot(80, 40, 520, 260, (0, 6), (0, 300))
    ax.frame(c, ticks(range(0, 7), unit="A"), ticks(range(0, 301, 50), unit="V"),
             "corriente de magnetización", "tensión por fase")
    ax.function(c, vacio, color=BLUE)
    i_op = math.atanh(V_PHASE / E_MAX) * E_MAX / SLOPE
    x_c = V_PHASE / i_op
    ax.curve(c, [(0, 0), (4.0, 4.0 * x_c)], color=YEL)
    ax.curve(c, [(0, 0), (3.3, 3.3 * SLOPE)], color=MUTE, dashed=True)
    ax.curve(c, [(0, 0), (2.7, 2.7 * 110.0)], color=MUTE)
    x, y = ax.px(i_op, V_PHASE)
    c.circle(x, y, 4, fill=BG, stroke=INK)
    ax.label(c, i_op + 0.1, V_PHASE - 28, "230,9 V con 3,21 A", INK)
    ax.label(c, 4.0, 285, f"44,2 {UF} (72 Ω)", YEL)
    ax.label(c, 2.1, 285, f"35,4 {UF}: límite", MUTE)
    ax.label(c, 0.3, 285, f"29 {UF}: no se ceba", MUTE)
    ax.label(c, 4.2, 250, "curva de vacío (supuesta)", BLUE)
    return c.render()
