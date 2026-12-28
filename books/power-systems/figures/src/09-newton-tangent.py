"""Capítulo 9: Newton-Raphson en una variable, f(δ) = 3,5·sen δ - 2, y sus dos tangentes."""

import math

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE, SMALL_SIZE, YEL
from figures.svg import Canvas, TextStyle

K = 3.5
P = 2.0


def f(d: float) -> float:
    return K * math.sin(d) - P


def df(d: float) -> float:
    return K * math.cos(d)


def draw() -> str:
    c = Canvas(600, 360)
    ax = Plot(70, 30, 490, 250, (0, 1.2), (-2.2, 1.4))
    ax.frame(c, ticks([0, 0.2, 0.4, 0.6, 0.8, 1.0, 1.2], 1), ticks([-2, -1, 0, 1]),
             "δ (rad)", "f(δ) (p.u.)")
    ax.curve(c, [(0, 0), (1.2, 0)], color=INK, width=1.0)
    ax.function(c, f, color=BLUE)
    points = [0.0]
    for _ in range(2):
        points.append(points[-1] - f(points[-1]) / df(points[-1]))
    for k, colour in ((0, YEL), (1, MUTE)):
        d0 = points[k]
        slope = df(d0)
        end = min(1.2, d0 + (1.4 - f(d0)) / slope)          # hasta salir de la gráfica
        ax.curve(c, [(d0, f(d0)), (end, f(d0) + slope * (end - d0))], color=colour, dashed=True)
        c.circle(*ax.px(d0, f(d0)), 4, fill=colour)
    label = TextStyle(size=SMALL_SIZE, color=INK)
    for k, name in enumerate(("δ0", "δ1", "δ2")):
        x = ax.x(points[k])
        c.circle(x, ax.y(0), 3, fill=INK)
        c.text(x + (0 if k == 0 else -10 if k == 1 else 12), ax.y(0) + 16, name, label)
    ax.label(c, 0.42, -1.75, "tangente en δ0: pendiente 3,5", YEL)
    ax.label(c, 0.8, -0.6, "tangente en δ1", MUTE)
    ax.label(c, 0.04, 0.9, "f(δ) = 3,5·sen δ \N{MINUS SIGN} 2", BLUE)
    ax.label(c, 0.8, -0.25, "raíz: 0,6082 rad", INK)
    return c.render()
