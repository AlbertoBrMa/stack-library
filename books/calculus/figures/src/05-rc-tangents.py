"""Capítulo 5: la carga del RC de referencia y su tangente en tres instantes."""

from figures.calc_common import dot, straight
from figures.calc_model_rc import TAU_S, V_SOURCE, rc_charge_slope, rc_charge_voltage
from figures.plot_axes import Plot, decimal, ticks
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

INSTANTS = (0.0, 1.0, 2.5)


def draw() -> str:
    c = Canvas(620, 380)
    ax = Plot(80, 40, 500, 270, (0.0, 5.0), (0.0, 6.0))
    ax.frame(c, ticks(range(6), unit="s"), ticks(range(7), unit="V"),
             "tiempo t (τ = 1 s)", "tensión del condensador v(t)")
    straight(ax, c, (0.0, V_SOURCE), 0.0, (0.0, 5.0), color=MUTE, dashed=True)
    ax.function(c, rc_charge_voltage, color=INK)
    for t, color in zip(INSTANTS, (BLUE, YEL, YEL), strict=True):
        v, slope = rc_charge_voltage(t), rc_charge_slope(t)
        straight(ax, c, (t, v), slope, (max(0.0, t - 1.2), t + 1.4), color=color)
        dot(ax, c, t, v, color=color)
    start = rc_charge_slope(0.0)
    first = f"tangente en t = 0: {decimal(start)} V/s, llega a {decimal(start * TAU_S)} V en t = τ"
    ax.label(c, 1.9, 2.9, first, BLUE)
    for t, at in ((1.0, (1.5, 1.7)), (2.5, (3.0, 3.85))):
        ax.label(c, *at, f"t = {decimal(t)} s: {decimal(rc_charge_slope(t), 2)} V/s", YEL)
    return c.render()
