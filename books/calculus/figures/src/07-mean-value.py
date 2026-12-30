"""Capítulo 7: el teorema del valor medio en la carga del RC de referencia entre 0 y 2 s."""

import math

from figures.calc_common import dot, straight, through
from figures.calc_model_rc import TAU_S, V_SOURCE, rc_charge_voltage
from figures.plot_axes import Plot, decimal, ticks
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

ENDS = (0.0, 2.0)
charge = rc_charge_voltage


def draw() -> str:
    c = Canvas(600, 380)
    ax = Plot(80, 40, 470, 270, (0.0, 3.0), (0.0, 5.0))
    ax.frame(c, ticks(range(4), unit="s"), ticks(range(6), unit="V"), "tiempo t",
             "v(t) = 5·(1 \N{MINUS SIGN} e⁻ᵗ)")
    ax.function(c, charge, color=INK)
    a, b = ((t, charge(t)) for t in ENDS)
    mean = (b[1] - a[1]) / (b[0] - a[0])
    mid = TAU_S * math.log(V_SOURCE / (TAU_S * mean))   # (5/τ)·e^(-t/τ) = pendiente media
    through(ax, c, a, b, (0.0, 2.6), color=YEL)
    straight(ax, c, (mid, charge(mid)), mean, (0.0, 2.6), color=BLUE)
    dot(ax, c, *a, color=YEL)
    dot(ax, c, *b, color=YEL)
    dot(ax, c, mid, charge(mid), color=BLUE)
    c.line([ax.px(mid, 0.0), ax.px(mid, charge(mid))], color=MUTE, dashed=True)
    ax.label(c, 1.55, 1.25, f"secante: pendiente media {decimal(mean, 2)} V/s", YEL)
    ax.label(c, 0.05, 4.55, f"tangente en c = {decimal(mid, 3)} s: la misma pendiente", BLUE)
    return c.render()
