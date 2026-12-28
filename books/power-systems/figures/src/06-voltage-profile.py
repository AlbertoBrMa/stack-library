"""Capítulo 6: tensión a lo largo de 300 km de línea sin pérdidas según la carga."""

import math

from figures.grid_model import LOSSLESS_BETA as BETA
from figures.grid_model import LOSSLESS_ZC as ZC
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

LENGTH = 300.0
CASES = [(0.0, "vacío", YEL), (0.5, "0,5 SIL", MUTE), (1.0, "SIL", BLUE), (1.5, "1,5 SIL", INK)]


def profile(fraction: float) -> list[tuple[float, float]]:
    """|V| a lo largo de la línea, con 1 p.u. en el origen y una resistencia al final."""
    cos_l, sin_l = math.cos(BETA * LENGTH), math.sin(BETA * LENGTH)
    if fraction == 0:
        vr: complex = 1 / cos_l
        ir: complex = 0
    else:
        r_load = ZC / fraction
        vr = 1 / (cos_l + 1j * ZC * sin_l / r_load)
        ir = vr / r_load
    points = []
    for k in range(61):
        x = LENGTH * k / 60
        d = BETA * (LENGTH - x)
        v = vr * math.cos(d) + 1j * ZC * ir * math.sin(d)
        points.append((x, abs(complex(v))))
    return points


def draw() -> str:
    c = Canvas(620, 340)
    ax = Plot(80, 40, 420, 220, (0, 300), (0.92, 1.08))
    ax.frame(c, ticks(range(0, 301, 50), unit="km"), ticks([0.92, 0.96, 1.0, 1.04, 1.08], 2),
             "distancia al origen", "tensión (por unidad)", x_grid=True)
    for fraction, name, color in CASES:
        pts = profile(fraction)
        ax.curve(c, pts, color=color)
        end = pts[-1][1]
        ax.note(c, 306, end, f"{name}: {end:.3f}".replace(".", ","), color=color)
    return c.render()
