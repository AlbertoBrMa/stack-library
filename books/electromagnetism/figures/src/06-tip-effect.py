"""Capítulo 6: dos esferas unidas por un cable, al mismo potencial: la pequeña tiene más campo."""

import math
from typing import Final

from figures.em_electro import Seeds, Tracing, draw_seeded, either, outside
from figures.em_fields import tag
from figures.em_model_constants import K_COULOMB
from figures.em_model_electro import Charge, point_field
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, BLUE_BG, INK, MUTE, SMALL_SIZE
from figures.svg import Canvas, TextStyle

WIDTH: Final = 620.0
R_BIG: Final = 1.0
R_SMALL: Final = 0.25
X_BIG: Final = -1.6
X_SMALL: Final = 2.2
V_SPHERE: Final = 1.0                  # el mismo potencial en las dos (unidades arbitrarias)
TOP: Final = Plot(10, 10, 600, 250, (-3.6, 3.6), (-1.5, 1.5))
AXIS: Final = Plot(70, 320, 520, 170, (-3.6, 3.6), (0.0, 4.5))
LINES_PER_RADIUS: Final = 24           # líneas proporcionales a la carga, que va con el radio
WIRE_DROP: Final = 1.3


def spheres() -> list[tuple[float, float]]:
    return [(X_BIG, R_BIG), (X_SMALL, R_SMALL)]


def charges() -> list[Charge]:
    """Cargas de las esferas, como puntuales en sus centros: Q = 4πε0·R·V, proporcional a R."""
    return [Charge(r * V_SPHERE, x, 0.0) for x, r in spheres()]


def surface_field(x: float) -> float:
    """Módulo del campo en el eje, fuera de las esferas, en unidades de V/R_grande."""
    if any(abs(x - cx) < r for cx, r in spheres()):
        return math.nan
    return math.hypot(*point_field(charges())(x, 0.0)) / K_COULOMB


def inside_sphere(x: float, y: float) -> bool:
    return any(math.hypot(x - cx, y) < r for cx, r in spheres())


def draw_top(c: Canvas) -> None:
    field = point_field(charges())
    stop = either(outside(TOP), inside_sphere)
    scale = TOP.width / (TOP.x_range[1] - TOP.x_range[0])
    for x, r in spheres():
        count = round(LINES_PER_RADIUS * r)
        seeds = Seeds(x, 0.0, r * 1.01, count, phase=math.pi / count)
        draw_seeded(c, TOP, field, seeds, Tracing(step=0.02, steps=400, arrow_at=0.4), stop)
    for x, r in spheres():
        c.circle(*TOP.px(x, 0.0), r * scale, fill=BLUE_BG, stroke=BLUE)
    left, right = TOP.px(X_BIG, -R_BIG), TOP.px(X_SMALL, -R_SMALL)
    drop = TOP.px(0, -WIRE_DROP)[1]
    c.line([left, (left[0], drop), (right[0], drop), right], color=INK)
    tag(c, TOP, X_BIG, 0.0, "R")
    TOP.label(c, X_SMALL + 0.3, -0.4, "R/4")


def draw_axis(c: Canvas) -> None:
    AXIS.frame(c, ticks([-3, -2, -1, 0, 1, 2, 3]), ticks([0, 1, 2, 3, 4]),
               "posición en el eje que une los centros",
               "módulo del campo, en unidades de V/R (R, el radio de la grande)")
    steps = 720
    x0, x1 = AXIS.x_range
    xs = [x0 + (x1 - x0) * k / steps for k in range(steps + 1)]
    segment: list[tuple[float, float]] = []
    for x in xs:
        e = surface_field(x)
        if math.isnan(e):
            if segment:
                AXIS.curve(c, segment, color=BLUE)
            segment = []
        else:
            segment.append((x, e))
    AXIS.curve(c, segment, color=BLUE)
    c.text(AXIS.x(X_SMALL), AXIS.top - 8, "4 V/R", TextStyle(size=SMALL_SIZE, color=MUTE))


def draw() -> str:
    c = Canvas(WIDTH, 540)
    draw_top(c)
    draw_axis(c)
    return c.render()
