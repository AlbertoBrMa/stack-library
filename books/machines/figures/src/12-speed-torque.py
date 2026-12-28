"""Capítulo 12: velocidad frente a par de la máquina de ejemplo en derivación y en serie."""

import math

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas

W0 = 2 * math.pi * 1500 / 60
V, RA, RS, TURNS = 220.0, 0.5, 0.2, 40


def e0(i_f: float) -> float:
    return 6.0 + 300.0 * i_f / (0.5 + i_f)


def rpm(w: float) -> float:
    return w * 60 / (2 * math.pi)


def shunt(torque: float, i_f: float) -> float:
    k = e0(i_f) / W0
    return rpm((V - RA * torque / k) / k)


def series_point(ia: float) -> tuple[float, float]:
    k = e0(ia / TURNS) / W0
    return k * ia, rpm((V - (RA + RS) * ia) / k)


def draw() -> str:
    c = Canvas(640, 380)
    ax = Plot(80, 40, 520, 260, (0, 130), (0, 3200))
    ax.frame(c, ticks(range(0, 131, 20)), ticks(range(0, 3201, 800)),
             "par (N·m)", "velocidad (rpm)")
    ax.curve(c, [series_point(ia / 4) for ia in range(40, 330)], color=YEL)
    ax.function(c, lambda t: shunt(t, 1.0), color=BLUE)
    ax.function(c, lambda t: shunt(t, 0.5), color=MUTE, dashed=True)
    ax.curve(c, [(52.5, 0), (52.5, 3200)], color=MUTE, dashed=True)
    ax.label(c, 70, 1000, "derivación, I_f = 1 A", BLUE)
    ax.label(c, 66, 2120, "derivación, I_f = 0,5 A", MUTE)
    ax.label(c, 16, 2900, "serie", YEL)
    ax.note(c, 54, 300, "par nominal", color=MUTE)
    return c.render()
