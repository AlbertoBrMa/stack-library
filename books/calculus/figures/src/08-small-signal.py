"""Capítulo 8: la exponencial del transistor y su tangente en el punto de trabajo de 1 mA."""

import math

from figures.calc_common import dot, straight
from figures.calc_func_model import THERMAL_V
from figures.plot_axes import Plot, decimal, spaced, ticks
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

VT = THERMAL_V            # V: kT/q a 27 °C, como en *Analógica*
X_START = 0.58           # V: borde izquierdo de la gráfica
V_Q = 0.65               # V: tensión base-emisor en reposo (elegida para la figura)
I_Q = 1.0                # mA en reposo
SWING = 0.010            # V: la señal de ±10 mV que se dibuja


def collector(v: float) -> float:
    return I_Q * math.exp((v - V_Q) / VT)


def draw() -> str:
    c = Canvas(600, 400)
    ax = Plot(80, 40, 470, 290, (X_START, 0.70), (0.0, 3.0))
    ax.frame(c, ticks([0.58, 0.60, 0.62, 0.64, 0.66, 0.68, 0.70], 2, "V"),
             ticks([0, 0.5, 1, 1.5, 2, 2.5, 3], unit="mA"), "tensión base-emisor V_BE",
             "corriente de colector I_C", x_grid=True)
    top = V_Q + VT * math.log(3.0 / I_Q)
    ax.function(c, collector, spaced(X_START, top, 300), color=INK)
    gm = I_Q / VT
    straight(ax, c, (V_Q, I_Q), gm, (0.60, 0.70), color=BLUE)
    for v in (V_Q - SWING, V_Q + SWING):
        c.line([ax.px(v, 0.0), ax.px(v, collector(v))], color=YEL, dashed=True)
        dot(ax, c, v, collector(v), color=YEL, hollow=True)
    dot(ax, c, V_Q, I_Q, color=BLUE)
    low, high = V_Q - SWING, V_Q + SWING
    curve = f"{decimal(collector(low), 2)} y {decimal(collector(high), 2)} mA"
    line = f"{decimal(I_Q - gm * SWING, 2)} y {decimal(I_Q + gm * SWING, 2)} mA"
    swing = f"±{decimal(SWING * 1e3)} mV"
    ax.label(c, 0.583, 2.75, f"tangente en 1 mA: g_m = I_C/V_T = {decimal(gm, 1)} mS", BLUE)
    ax.label(c, 0.583, 2.4, f"{swing}: la curva da {curve}", YEL)
    ax.label(c, 0.583, 2.05, f"la tangente, {line}", MUTE)
    return c.render()
