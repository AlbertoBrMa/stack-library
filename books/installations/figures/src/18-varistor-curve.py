"""Capítulo 18: curva tensión-corriente del varistor de ejemplo, con Uc, Up y la categoría II."""

import math

from figures.inst_model_protection import varistor_voltage
from figures.plot_axes import Plot, logspace, ticks
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

MU = "\N{MICRO SIGN}"

I_RANGE = (1e-6, 1e4)
U_RANGE = (0.0, 2600.0)
UC_PEAK = 275 * math.sqrt(2)
CATEGORY_II = 2500.0
IN_A = 5000.0
SAMPLES = 200
I_TICKS = [(1e-6, f"1 {MU}A"), (1e-3, "1 mA"), (1.0, "1 A"), (1e3, "1 kA"), (1e4, "10 kA")]


def draw() -> str:
    c = Canvas(640, 380)
    ax = Plot(70, 40, 540, 260, I_RANGE, U_RANGE, x_log=True)
    ax.frame(c, list(I_TICKS), ticks([0, 500, 1000, 1500, 2000, 2500]),
             "corriente (escala logarítmica)", "tensión (V)", x_grid=True)
    pts = [(i, varistor_voltage(i)) for i in logspace(I_RANGE[0], I_RANGE[1], SAMPLES)]
    ax.curve(c, pts, color=BLUE, width=2.0)
    for level, color, text, dy in ((UC_PEAK, MUTE, "389 V: cresta de Uc = 275 V", -240),
                                   (CATEGORY_II, YEL, "2,5 kV: categoría II", -110)):
        ax.curve(c, [(I_RANGE[0], level), (I_RANGE[1], level)], color=color, dashed=True)
        ax.label(c, 2e-6, level + dy, text, color)
    up = varistor_voltage(IN_A)
    c.circle(*ax.px(IN_A, up), 5, fill=INK)
    ax.label(c, 1.0, up + 100, f"Up = {up / 1000:.2f} kV con In = 5 kA".replace(".", ","), INK)
    return c.render()
