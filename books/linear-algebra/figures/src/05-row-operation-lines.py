"""Capítulo 5: restar a una ecuación un múltiplo de otra gira su recta alrededor de la solución."""

from figures.la_plane import VectorPlane
from figures.style import BLUE, INK
from figures.svg import Canvas

EXTENT = 4.4
SCALE = 46
SIZE = 2 * EXTENT * SCALE + 40
SOLUTION = (1.0, 3.0)
FIRST = ((0.0, 5.0), (2.5, 0.0))          # 2x + y = 5
SECOND = ((-2.0, 4.0), (4.0, 2.0))        # x + 3y = 10
COMBINED = ((-1.0, 3.0), (3.0, 3.0))      # 2,5·y = 7,5


def draw() -> str:
    c = Canvas(SIZE + 20, SIZE)
    plane = VectorPlane(SIZE / 2, SIZE / 2, SCALE, EXTENT)
    plane.axes(c)
    plane.line_through(c, *FIRST, color=INK, width=1.5)
    plane.line_through(c, *SECOND, color=INK, width=1.5)
    plane.line_through(c, *COMBINED, color=BLUE, dashed=True, width=2)
    plane.dot(c, SOLUTION, color=BLUE)
    plane.label(c, (2.2, 0.9), "2x + y = 5", offset=(8, 0))
    plane.label(c, (-3.9, 4.6), "x + 3y = 10", offset=(0, 0))
    plane.label(c, (-4.2, 3.0), "2,5·y = 7,5", color=BLUE, offset=(0, -10))
    plane.label(c, SOLUTION, "(1, 3)", color=BLUE, offset=(8, 16))
    return c.render()
