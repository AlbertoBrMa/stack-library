"""Capítulo 23: la suma de Riemann doble de x² + x·y en [0, 2] x [0, 1], un prisma por celda."""

import math
from typing import Final

from figures.calc_multi import Scene, View, axis_names, axis_strokes, draw_scene, prism
from figures.plot_axes import spaced
from figures.style import BLUE, BLUE_BG
from figures.svg import Canvas

WIDTH: Final = 560.0
HEIGHT: Final = 340.0
X_SPAN: Final = (0.0, 2.0)
Y_SPAN: Final = (0.0, 1.0)
COLUMNS: Final = 8
ROWS: Final = 4
VIEW: Final = View((110.0, 255.0), 150.0, 34.0, math.radians(-28), math.radians(24))
AXES: Final = (2.4, 1.4, 6.2)


def height(x: float, y: float) -> float:
    return x * x + x * y


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    xs, ys = spaced(*X_SPAN, COLUMNS), spaced(*Y_SPAN, ROWS)
    scene = Scene()
    for i in range(COLUMNS):
        for j in range(ROWS):
            mid = height((xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2)
            scene.solids.append(prism((xs[i], xs[i + 1]), (ys[j], ys[j + 1]), mid,
                                      top=BLUE_BG, stroke=BLUE))
    scene.strokes += axis_strokes(AXES)
    draw_scene(c, VIEW, scene)
    axis_names(c, VIEW, AXES, ("x", "y", "z"))
    return c.render()
