"""Capítulo 21: la temperatura de la placa como superficie, con dos cortes y el plano tangente."""

import math
from typing import Final

from figures.calc_common import dot_px
from figures.calc_multi import (
    Scene,
    Stroke,
    Vec3,
    View,
    axis_names,
    axis_strokes,
    curve_on,
    draw_scene,
    surface,
)
from figures.calc_multi_model import PLATE_POINT as POINT
from figures.calc_multi_model import temperature, temperature_gradient
from figures.plot_axes import spaced
from figures.style import BLUE, BLUE_BG, INK, YEL
from figures.svg import Canvas

WIDTH: Final = 600.0
HEIGHT: Final = 350.0
SPAN: Final = (-3.0, 3.0)
CELLS: Final = 24
CURVE_STEPS: Final = 60
Z_OFFSET: Final = 20.0     # °C que se quitan para que la superficie no flote muy alta
LIFT: Final = 8.0
PATCH: Final = 0.7         # semilado del trozo de plano tangente
PLANE_OPACITY: Final = 0.75
VIEW: Final = View((300.0, 245.0), 52.0, 4.2, math.radians(-35), math.radians(28))
AXES: Final = (4.2, 4.2, 55.0)


def height(x: float, y: float) -> float:
    return temperature(x, y) - Z_OFFSET


def tangent_plane(x: float, y: float) -> float:
    (x0, y0), (tx, ty) = POINT, temperature_gradient(*POINT)
    return height(x0, y0) + tx * (x - x0) + ty * (y - y0)


def plane_patch(c: Canvas) -> None:
    x0, y0 = POINT
    corners = [(x0 - PATCH, y0 - PATCH), (x0 + PATCH, y0 - PATCH), (x0 + PATCH, y0 + PATCH),
               (x0 - PATCH, y0 + PATCH)]
    c.polygon([VIEW.px(p) for p in curve_on(tangent_plane, corners)], fill=BLUE_BG, stroke=BLUE,
              opacity=PLANE_OPACITY)
    for color, (dx, dy) in ((BLUE, (PATCH, 0.0)), (YEL, (0.0, PATCH))):
        ends: list[Vec3] = curve_on(tangent_plane, [(x0 - dx, y0 - dy), (x0 + dx, y0 + dy)])
        c.line([VIEW.px(p) for p in ends], color=color, dashed=True)
    dot_px(c, VIEW.px((x0, y0, height(x0, y0))), color=INK)


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    x0, y0 = POINT
    scene = Scene(surface(height, SPAN, SPAN, CELLS))
    scene.strokes += axis_strokes(AXES)
    along_x = [(x, y0) for x in spaced(*SPAN, CURVE_STEPS)]
    along_y = [(x0, y) for y in spaced(*SPAN, CURVE_STEPS)]
    scene.strokes.append(Stroke(curve_on(height, along_x), color=BLUE, lift=LIFT))
    scene.strokes.append(Stroke(curve_on(height, along_y), color=YEL, lift=LIFT))
    draw_scene(c, VIEW, scene)
    plane_patch(c)
    axis_names(c, VIEW, AXES, ("x (cm)", "y (cm)", "T"))
    return c.render()
