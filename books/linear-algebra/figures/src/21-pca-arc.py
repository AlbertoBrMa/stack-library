"""Capítulo 21: lecturas de un sensor de ángulo en un arco y las dos componentes de su PCA."""

import math
from typing import Final

from figures.la_plane import Vec2, VectorPlane
from figures.la_svd_pca_model import arc_data, pca
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

PLANE: Final = VectorPlane(220.0, 210.0, 140.0, 1.35)
SPREAD: Final = 2.0
DOT_R: Final = 3.0


def draw() -> str:
    points = arc_data()
    result = pca(points)
    centre: Vec2 = (result.means[0], result.means[1])
    c = Canvas(440, 420)
    PLANE.axes(c, 0.5)
    first = result.directions[0]
    PLANE.line_through(c, centre, (centre[0] + first[0], centre[1] + first[1]), color=MUTE,
                       dashed=True)
    for x, y in points:
        c.circle(*PLANE.px((x, y)), DOT_R, fill=BLUE)
    for direction, variance, color in zip(result.directions, result.variances, (YEL, INK),
                                          strict=True):
        length = SPREAD * math.sqrt(variance)
        PLANE.vector(c, (length * direction[0], length * direction[1]), start=centre,
                     color=color)
    PLANE.dot(c, centre)
    return c.render()
