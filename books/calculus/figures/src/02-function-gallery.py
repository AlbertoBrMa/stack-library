"""Capítulo 2: cinco funciones que conviene reconocer (recta, parábola, 1/x, √x y |x|)."""

import math
from typing import Final

from figures.calc_common import Function, clipped
from figures.calc_func import AxisNames, origin_axes, title
from figures.plot_axes import Plot
from figures.style import BLUE
from figures.svg import Canvas

PANEL_W: Final = 132.0
PANEL_GAP: Final = 10.0
SPAN: Final = (-2.2, 2.2)
POLE_GAP: Final = 0.3       # 1/x no está definida en 0: cada rama empieza un poco antes
NO_NAMES: Final = AxisNames("", "")


def reciprocal_branches() -> list[tuple[float, float, Function]]:
    return [(SPAN[0], -POLE_GAP, lambda x: 1 / x), (POLE_GAP, SPAN[1], lambda x: 1 / x)]


PANELS: Final[list[tuple[str, list[tuple[float, float, Function]]]]] = [
    ("y = 0,5·x + 1", [(SPAN[0], SPAN[1], lambda x: 0.5 * x + 1)]),
    ("y = x²", [(SPAN[0], SPAN[1], lambda x: x * x)]),
    ("y = 1/x", reciprocal_branches()),
    ("y = √x", [(0.0, SPAN[1], math.sqrt)]),
    ("y = |x|", [(SPAN[0], SPAN[1], abs)]),
]


def panel(c: Canvas, left: float, name: str, pieces: list[tuple[float, float, Function]]) -> None:
    ax = Plot(left + 8, 40, PANEL_W - 16, PANEL_W - 16, SPAN, SPAN)
    origin_axes(ax, c, [], [], NO_NAMES)
    for a, b, f in pieces:
        clipped(ax, c, f, a, b, color=BLUE)
    title(c, left + 8, 16, name)


def draw() -> str:
    width = len(PANELS) * PANEL_W + (len(PANELS) - 1) * PANEL_GAP
    c = Canvas(width, PANEL_W + 40)
    for k, (name, pieces) in enumerate(PANELS):
        panel(c, k * (PANEL_W + PANEL_GAP), name, pieces)
    return c.render()
