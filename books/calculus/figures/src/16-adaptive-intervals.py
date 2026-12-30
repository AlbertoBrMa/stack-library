"""Capítulo 16: dónde dividen el intervalo Simpson adaptativo y Gauss-Kronrod global."""

import math

from figures.calc_apply_adaptive import Partition, kronrod_partition, simpson_partition
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, MUTE, SMALL_SIZE, THIN, YEL
from figures.svg import Canvas, TextStyle

TOL = 1e-8
PEAK_AT = 0.7
PEAK_WIDTH = 0.03
PEAK_HEIGHT = 0.5
STEPS = 800
ROW_GAP = 46
MARK = 14


def f(x: float) -> float:
    return math.sqrt(x) + PEAK_HEIGHT * math.exp(-(((x - PEAK_AT) / PEAK_WIDTH) ** 2))


def marks(c: Canvas, ax: Plot, row_y: float, partition: Partition, color: str, name: str) -> None:
    joints = sorted({a for a, _ in partition.spans} | {partition.spans[-1][1]})
    c.line([(ax.left, row_y), (ax.right, row_y)], color=MUTE, width=THIN)
    for x in joints:
        c.line([(ax.x(x), row_y - MARK / 2), (ax.x(x), row_y + MARK / 2)], color=color, width=THIN)
    text = f"{name}: {len(partition.spans)} tramos, {partition.evaluations} evaluaciones"
    c.text(ax.left, row_y + MARK + 4, text, TextStyle(anchor="start", size=SMALL_SIZE, color=color))


def draw() -> str:
    c = Canvas(640, 420)
    ax = Plot(80, 40, 520, 200, (0, 1), (0, 1.5))
    ax.frame(c, ticks([0, 0.25, 0.5, 0.7, 1]), ticks([0, 0.5, 1]), "x",
             "f(x) = √x + campana en 0,7")
    ax.function(c, f, steps=STEPS, color=BLUE)
    marks(c, ax, ax.bottom + 70, simpson_partition(f, 0, 1, TOL), YEL, "Simpson adaptativo")
    marks(c, ax, ax.bottom + 70 + ROW_GAP + MARK, kronrod_partition(f, 0, 1, TOL), BLUE,
          "Gauss-Kronrod global")
    return c.render()
