"""Capítulo 21: el ángulo de G2 respecto a G1 a los dos lados del tiempo crítico."""

import math

from figures.grid_model_nine import nine_bus_swing
from figures.grid_stability import Trace, traces
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, YEL
from figures.svg import Canvas

TOP = 360.0


def _relative(tc: float) -> list[tuple[float, float]]:
    swing = nine_bus_swing(tc, t_end=1.5)
    return [(t, math.degrees(d[1] - d[0])) for t, d in swing if d[1] - d[0] < math.radians(TOP)]


def draw() -> str:
    c = Canvas(640, 380)
    ax = Plot(70, 40, 530, 270, (0, 1.5), (-90, TOP))
    ax.frame(c, ticks([0, 0.25, 0.5, 0.75, 1.0, 1.25, 1.5], 2, "s"),
             [(v, f"{v}°".replace("-", "\N{MINUS SIGN}")) for v in range(-90, 361, 90)],
             "tiempo", "δ2 \N{MINUS SIGN} δ1")
    traces(c, ax, [
        Trace(_relative(0.160), BLUE, label="despeje a 160 ms: vuelve", label_at=(0.95, 60)),
        Trace(_relative(0.170), YEL, label="despeje a 170 ms: se separa", label_at=(0.05, 300)),
    ])
    return c.render()
