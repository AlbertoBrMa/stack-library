"""Capítulo 21: ángulos de G2 y G3 respecto a G1 tras la falta despejada en cinco ciclos."""

import math

from figures.grid_model import F_WSCC_HZ
from figures.grid_model_nine import nine_bus_swing
from figures.grid_stability import Trace, traces
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, YEL
from figures.svg import Canvas


def draw() -> str:
    swing = nine_bus_swing(5 / F_WSCC_HZ, t_end=2.0)
    d21 = [(t, math.degrees(d[1] - d[0])) for t, d in swing]
    d31 = [(t, math.degrees(d[2] - d[0])) for t, d in swing]
    c = Canvas(640, 380)
    ax = Plot(70, 40, 530, 270, (0, 2.0), (0, 100))
    ax.frame(c, ticks([0, 0.5, 1.0, 1.5, 2.0], 1, "s"), [(v, f"{v}°") for v in range(0, 101, 20)],
             "tiempo", "ángulo respecto a G1")
    traces(c, ax, [
        Trace(d21, BLUE, label="δ2 \N{MINUS SIGN} δ1", label_at=(0.42, 92)),
        Trace(d31, YEL, label="δ3 \N{MINUS SIGN} δ1", label_at=(0.02, 46)),
    ])
    ax.note(c, 1.98, 92, "despeje en 5 ciclos (83 ms)", anchor="end")
    return c.render()
