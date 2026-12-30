"""Capítulo 3: girar y después inclinar no es inclinar y después girar."""

from typing import Final

from figures.la_plane import Matrix2, VectorPlane, compose
from figures.la_vec import shape_image, shape_outline
from figures.style import BLUE, BLUE_BG, INK, YEL, YEL_BG
from figures.svg import Canvas, TextStyle

WIDTH: Final = 600.0
HEIGHT: Final = 316.0
SCALE: Final = 50.0
EXTENT: Final = 2.5
CENTRE_Y: Final = 176.0
TITLE_Y: Final = 12.0
ROTATE: Final[Matrix2] = ((0.0, -1.0), (1.0, 0.0))
SHEAR: Final[Matrix2] = ((1.0, 1.0), (0.0, 1.0))


def panel(c: Canvas, cx: float, title: str, a: Matrix2, fill: str, stroke: str) -> None:
    plane = VectorPlane(cx, CENTRE_Y, SCALE, EXTENT)
    plane.axes(c)
    shape_outline(plane, c)
    shape_image(plane, c, a, fill=fill, stroke=stroke)
    c.text(cx, TITLE_Y, title, TextStyle(color=INK))


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    panel(c, WIDTH / 4, "primero el giro, después la cizalla (CR)", compose(SHEAR, ROTATE),
          BLUE_BG, BLUE)
    panel(c, 3 * WIDTH / 4, "primero la cizalla, después el giro (RC)", compose(ROTATE, SHEAR),
          YEL_BG, YEL)
    return c.render()
