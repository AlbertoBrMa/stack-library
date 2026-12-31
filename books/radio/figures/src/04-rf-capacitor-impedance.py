"""Capítulo 4: impedancia de un condensador de 100 nF real frente al ideal, de 100 kHz a 1 GHz."""

from math import pi

from figures.plot_axes import Plot, logspace
from figures.style import BLUE, MUTE
from figures.svg import Canvas, TextStyle

WIDTH = 600
HEIGHT = 340
C_F = 100e-9
L_H = 1e-9
R_OHM = 0.05
PLOT = Plot(70.0, 24.0, 500.0, 260.0, (1e5, 1e9), (0.01, 100.0), x_log=True, y_log=True)
X_TICKS = [(1e5, "100 kHz"), (1e6, "1 MHz"), (1e7, "10 MHz"), (1e8, "100 MHz"), (1e9, "1 GHz")]
Y_TICKS = [(0.01, "0,01 Ω"), (0.1, "0,1 Ω"), (1.0, "1 Ω"), (10.0, "10 Ω"), (100.0, "100 Ω")]


def z_real(f: float) -> float:
    w = 2 * pi * f
    return abs(complex(R_OHM, w * L_H - 1 / (w * C_F)))


def z_ideal(f: float) -> float:
    return 1 / (2 * pi * f * C_F)


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    PLOT.frame(c, X_TICKS, Y_TICKS, "frecuencia", "|Z|")
    xs = logspace(1e5, 1e9, 400)
    PLOT.curve(c, [(x, z_ideal(x)) for x in xs], color=MUTE, dashed=True)
    PLOT.curve(c, [(x, z_real(x)) for x in xs], color=BLUE)
    PLOT.curve(c, [(868e6, 0.01), (868e6, 100.0)], color=MUTE, dashed=True)
    x, y = PLOT.px(16e6, R_OHM)
    c.circle(x, y, 4, fill=BLUE)
    PLOT.note(c, 16e6, 0.5, "autorresonancia: 16 MHz", color=BLUE, anchor="middle")
    PLOT.note(c, 868e6, 30.0, "868 MHz", color=MUTE, anchor="end")
    c.text(
        PLOT.right - 6,
        PLOT.top + 14,
        "azul: real (ESR 50 mΩ, ESL 1 nH); gris: ideal",
        TextStyle(anchor="end", size=12, color=MUTE),
    )
    return c.render()
