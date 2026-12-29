"""Capítulo 3: tres campos para ver divergencia y rotacional (radial, giro y cizalla)."""

from collections.abc import Callable
from typing import Final

from figures.em_fields import Grid, arrow_grid
from figures.plot_axes import Plot
from figures.style import BLUE, INK, MUTE
from figures.svg import Canvas, TextStyle

PANEL: Final = 220.0
GAP: Final = 20.0
TITLE_H: Final = 26.0
CAPTION_H: Final = 40.0
SPAN: Final = (-1.2, 1.2)
ARROWS: Final = Grid(-1.0, 1.0, -1.0, 1.0, 7, 7)

Field = Callable[[float, float], tuple[float, float]]


def radial(x: float, y: float) -> tuple[float, float]:
    return x, y


def swirl(x: float, y: float) -> tuple[float, float]:
    return -y, x


def shear(x: float, y: float) -> tuple[float, float]:
    return y, 0.0


PANELS: Final[tuple[tuple[str, Field, str, str], ...]] = (
    ("radial (x, y, 0)", radial, "div > 0", "rot = 0"),
    ("giro (\N{MINUS SIGN}y, x, 0)", swirl, "div = 0", "rot hacia fuera"),
    ("cizalla (y, 0, 0)", shear, "div = 0", "rot hacia dentro"),
)


def draw() -> str:
    c = Canvas(3 * PANEL + 2 * GAP, TITLE_H + PANEL + CAPTION_H)
    for k, (title, field, div, rot) in enumerate(PANELS):
        left = k * (PANEL + GAP)
        middle = left + PANEL / 2
        c.text(middle, TITLE_H - 8, title, TextStyle(anchor="middle", color=INK))
        box = [(left, TITLE_H), (left + PANEL, TITLE_H), (left + PANEL, TITLE_H + PANEL),
               (left, TITLE_H + PANEL)]
        c.polygon(box, fill="none", stroke=MUTE)
        plot = Plot(left, TITLE_H, PANEL, PANEL, SPAN, SPAN)
        arrow_grid(c, plot, field, ARROWS, color=BLUE, log=False)
        bottom = TITLE_H + PANEL
        c.text(middle, bottom + 16, div, TextStyle(anchor="middle", color=MUTE))
        c.text(middle, bottom + 34, rot, TextStyle(anchor="middle", color=MUTE))
    return c.render()
