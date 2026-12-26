"""Capítulo 18: lecturas de un escalón de carga y la exponencial ajustada a la recuperación."""

import math
import random

from figures.plot_axes import Plot, ticks
from figures.rel_cell import Cell
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas

TAU, A_FIT, V_INF = 29.8, 0.0346, 3.737
T_LOAD, T_END = 60.0, 240.0


def readings() -> list[tuple[float, float]]:
    """Las lecturas de muestra del capítulo: 1 A durante 60 s y 180 s de reposo."""
    cell = Cell("liion", 3.35, r0=0.060, r1=0.040, c1=30 / 0.040, soc=0.5)
    rng = random.Random(7)  # noqa: S311 (datos de muestra, no criptografía)
    points, t, nxt = [], 0.0, 0.0
    while t < T_END:
        v = cell.step(1.0 if t < T_LOAD else 0.0, 0.01)
        t += 0.01
        if t >= nxt - 1e-9:
            points.append((t, round(v + rng.gauss(0, 0.0005), 3)))
            nxt += 1.0
    return points


def draw() -> str:
    c = Canvas(660, 360)
    ax = Plot(80, 40, 550, 240, (0, 240), (3.63, 3.75))
    ys = ticks([3.64, 3.66, 3.68, 3.70, 3.72, 3.74], 2, "V")
    xs = ticks([0, 60, 120, 180, 240], unit="s")
    ax.frame(c, xs, ys, "tiempo", "tensión en bornes de la celda", x_grid=True)
    for t, v in readings()[::2]:
        c.circle(*ax.px(t, v), 1.8, fill=BLUE)
    fit = [(60 + k, V_INF - A_FIT * math.exp(-k / TAU)) for k in range(1, 181)]
    ax.curve(c, fit, color=YEL)
    ax.label(c, 3, 3.705, "1 A: cae 60 mV de golpe", BLUE)
    ax.label(c, 64, 3.69, "salto: R0 ≈ 59 mΩ", MUTE)
    ax.label(c, 120, 3.728, "exponencial: τ = 29,8 s, R1 = 40 mΩ", YEL)
    return c.render()
