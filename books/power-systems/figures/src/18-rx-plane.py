"""Capítulo 18: zonas mho y cuadrilateral en el plano R-X, con tres faltas al 80 % de L12."""

import math

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, BLUE_BG, INK, MUTE, YEL
from figures.svg import Canvas

ZL = complex(3.6, 24.0)
ZONES = ((1, 0.8 * ZL), (2, 1.2 * ZL), (3, 2.0 * ZL))
ANGLE = math.atan2(ZL.imag, ZL.real)
R_REACH = 20.0
FAULTS = (
    (complex(2.88, 19.2), "franca", INK),
    (complex(18.09, 19.2), "Rf = 10 Ω", BLUE),
    (complex(18.6, 15.3), "Rf = 10 Ω, exportando 30°", YEL),
)
SCALE = 7.0
DIAG = math.sqrt(0.5)


def draw() -> str:
    c = Canvas(640, 560)
    ax = Plot(70, 40, 75 * SCALE, 65 * SCALE, (-25, 50), (-10, 55))
    ax.frame(c, ticks(range(-20, 51, 10)), ticks(range(-10, 51, 10)), "R (Ω)", "X (Ω)",
             x_grid=True)
    x1 = 19.2
    shift = x1 / math.tan(ANGLE)
    quad = [(-R_REACH, 0), (R_REACH, 0), (R_REACH + shift, x1), (-R_REACH + shift, x1)]
    c.polygon([ax.px(r, x) for r, x in quad], fill=BLUE_BG, stroke=BLUE)
    for k, reach in ZONES:
        center = reach / 2
        c.circle(*ax.px(center.real, center.imag), abs(reach) / 2 * SCALE, fill="none",
                 stroke=INK)
        corner = center + abs(reach) / 2 * complex(-DIAG, DIAG)
        ax.label(c, corner.real - 12.5, corner.imag + 1, f"mho zona {k}", INK)
    ax.curve(c, [(0, 0), (ZL.real, ZL.imag)], color=MUTE, width=3)
    ax.label(c, ZL.real + 0.5, ZL.imag + 1.5, "L12", MUTE)
    for z, text, color in FAULTS:
        c.circle(*ax.px(z.real, z.imag), 5, fill=color)
        ax.label(c, z.real + 1, z.imag - 2.5, text, color)
    ax.label(c, 21, 2.5, "cuadrilateral zona 1", BLUE)
    ax.note(c, 49, -7, "carga de L12 (205,5 + j79,6 Ω): fuera →", color=MUTE, anchor="end")
    return c.render()
