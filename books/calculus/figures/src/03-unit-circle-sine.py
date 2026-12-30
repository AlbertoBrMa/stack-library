"""Capítulo 3: el seno como altura de un punto que gira en la circunferencia de radio 1."""

import math
from typing import Final

from figures.calc_common import arc_points, dot
from figures.calc_func import AxisNames, origin_axes
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

THETA: Final = 1.0
SPAN: Final = (-1.35, 1.35)
ARC_RADIUS: Final = 0.25
CIRCLE_STEPS: Final = 200
HALF_PI: Final = math.pi / 2
ANGLE_TICKS: Final = [
    (HALF_PI, "π/2"), (math.pi, "π"), (3 * HALF_PI, "3π/2"), (2 * math.pi, "2π"),
]


def circle_panel(c: Canvas) -> Plot:
    ax = Plot(30, 40, 200, 200, SPAN, SPAN)
    origin_axes(ax, c, [], [])
    ax.curve(c, arc_points(1.0, 0.0, 2 * math.pi, CIRCLE_STEPS), color=INK)
    x, y = math.cos(THETA), math.sin(THETA)
    ax.curve(c, [(0.0, 0.0), (x, y)], color=BLUE)
    ax.curve(c, [(x, 0.0), (x, y)], color=BLUE, dashed=True)
    ax.curve(c, [(0.0, 0.0), (x, 0.0)], color=YEL)
    ax.curve(c, arc_points(ARC_RADIUS, 0.0, THETA, CIRCLE_STEPS), color=MUTE)
    dot(ax, c, x, y, color=BLUE)
    ax.note(c, 0.3, 0.13, "θ", color=MUTE)
    ax.note(c, 1.02, -0.15, "1", color=MUTE)
    ax.note(c, x / 2, -0.17, "cos θ", color=YEL, anchor="middle")
    ax.note(c, 0.95, y / 2, "sin θ", color=BLUE)
    return ax


def sine_panel(c: Canvas) -> Plot:
    ax = Plot(300, 40, 300, 200, (0.0, 2 * math.pi), SPAN)
    origin_axes(ax, c, ANGLE_TICKS, ticks((-1, 1)), AxisNames("θ", "sin θ"))
    ax.function(c, math.sin, color=BLUE)
    dot(ax, c, THETA, math.sin(THETA), color=BLUE)
    return ax


def draw() -> str:
    c = Canvas(660, 270)
    circle = circle_panel(c)
    sine = sine_panel(c)
    height = math.sin(THETA)
    c.line([circle.px(math.cos(THETA), height), sine.px(THETA, height)],
           color=MUTE, width=1.0, dashed=True)
    return c.render()
