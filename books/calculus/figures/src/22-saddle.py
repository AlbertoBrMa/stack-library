"""Capítulo 22: el punto de silla de x² - y², con sus dos cortes por el origen."""

import math
from typing import Final

from figures.calc_common import dot_px
from figures.calc_multi import (
    Scene,
    Stroke,
    View,
    axis_names,
    axis_strokes,
    curve_on,
    draw_scene,
    surface,
)
from figures.plot_axes import spaced
from figures.style import BLUE, INK, YEL
from figures.svg import Canvas

WIDTH: Final = 560.0
HEIGHT: Final = 340.0
SPAN: Final = (-1.5, 1.5)
CELLS: Final = 20
CURVE_STEPS: Final = 40
LIFT: Final = 14.0
VIEW: Final = View((280.0, 175.0), 95.0, 42.0, math.radians(-30), math.radians(25))
AXES: Final = (2.0, 2.0, 2.6)


def saddle(x: float, y: float) -> float:
    return x * x - y * y


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    scene = Scene(surface(saddle, SPAN, SPAN, CELLS))
    scene.strokes += axis_strokes(AXES)
    line = spaced(*SPAN, CURVE_STEPS)
    scene.strokes.append(Stroke(curve_on(saddle, [(x, 0.0) for x in line]), color=BLUE, lift=LIFT))
    scene.strokes.append(Stroke(curve_on(saddle, [(0.0, y) for y in line]), color=YEL, lift=LIFT))
    draw_scene(c, VIEW, scene)
    dot_px(c, VIEW.px((0.0, 0.0, 0.0)), color=INK)
    axis_names(c, VIEW, AXES, ("x", "y", "z"))
    return c.render()
