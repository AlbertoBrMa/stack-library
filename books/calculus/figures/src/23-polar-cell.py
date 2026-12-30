"""Capítulo 23: dos celdas polares con los mismos Δr y Δθ; la de fuera es más grande."""

import math
from typing import Final

from figures.calc_common import arc_points
from figures.style import BLUE, BLUE_BG, INK, MUTE, SMALL_SIZE, THIN, YEL, YEL_BG
from figures.svg import Canvas, Point, TextStyle

WIDTH: Final = 440.0
HEIGHT: Final = 400.0
ORIGIN: Final = (40.0, 360.0)
SCALE: Final = 80.0                   # px por unidad de radio
RADII: Final = (1.0, 2.0, 3.0, 4.0)
RAY_STEP: Final = 15                  # grados entre rayos
RAY_END: Final = 90
GRID_R: Final = 4.2
DR: Final = 0.5
THETA0: Final = math.radians(30)
DTHETA: Final = math.radians(15)
OUTER_R: Final = 3.0
INNER_R: Final = 1.0
ARC_STEPS: Final = 24
ANGLE_MARK_R: Final = 0.55
LABEL_GAP: Final = 16.0
TEXT: Final = TextStyle(size=SMALL_SIZE, color=INK, italic=True)


def to_px(r: float, theta: float) -> Point:
    return ORIGIN[0] + SCALE * r * math.cos(theta), ORIGIN[1] - SCALE * r * math.sin(theta)


def arc(r: float, start: float, stop: float) -> list[Point]:
    return [(ORIGIN[0] + SCALE * x, ORIGIN[1] - SCALE * y)
            for x, y in arc_points(r, start, stop, ARC_STEPS)]


def grid(c: Canvas) -> None:
    for r in RADII:
        c.line(arc(r, 0.0, math.pi / 2), color=MUTE, width=THIN)
    for degrees in range(0, RAY_END + 1, RAY_STEP):
        c.line([ORIGIN, to_px(GRID_R, math.radians(degrees))], color=MUTE, width=THIN)


def cell(c: Canvas, r: float, fill: str, stroke: str) -> None:
    outline = arc(r, THETA0, THETA0 + DTHETA) + arc(r + DR, THETA0 + DTHETA, THETA0)
    c.polygon(outline, fill=fill, stroke=stroke)


def labels(c: Canvas) -> None:
    radial_mid = to_px(OUTER_R + DR / 2, THETA0)
    c.text(radial_mid[0] + LABEL_GAP * math.sin(THETA0), radial_mid[1] + LABEL_GAP, "Δr", TEXT)
    mid_angle = THETA0 + DTHETA / 2
    ax, ay = to_px(OUTER_R + DR, mid_angle)
    c.text(ax + LABEL_GAP * math.cos(mid_angle) + 8, ay - LABEL_GAP * math.sin(mid_angle),
           "r·Δθ", TextStyle(size=SMALL_SIZE, color=INK, italic=True, anchor="start"))
    c.line(arc(ANGLE_MARK_R, THETA0, THETA0 + DTHETA), color=INK)
    mx, my = to_px(ANGLE_MARK_R + 0.25, mid_angle)
    c.text(mx, my, "Δθ", TEXT)


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    grid(c)
    cell(c, OUTER_R, BLUE_BG, BLUE)
    cell(c, INNER_R, YEL_BG, YEL)
    labels(c)
    return c.render()
