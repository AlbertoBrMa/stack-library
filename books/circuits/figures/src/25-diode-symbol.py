"""Capítulo 25: el símbolo del diodo, ánodo (P), cátodo (N, la banda) y sentido de conducción."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem
from schemdraw.util import Point

SMALL = 12


def draw() -> str:
    with schem.drawing() as d:
        elm.Dot(open=True).at((0, 0)).label("ánodo", loc="left")
        diode = elm.Diode().right().length(4)
        elm.Dot(open=True).label("cátodo", loc="right")
        below = diode.center + Point((0, -0.75))
        elm.Label().at(below + Point((-0.55, 0))).label("P", fontsize=SMALL, color=schem.GRAY)
        elm.Label().at(below + Point((0.3, 0))).label("N", fontsize=SMALL, color=schem.GRAY)
        elm.Label().at(below + Point((1.25, 0))).label("banda", fontsize=SMALL, color=schem.GRAY)
        elm.Arrow().right(2.4).at(diode.center + Point((-1.2, 1.0))).color(schem.BLUE_LINE).label(
            "sentido en que conduce", fontsize=SMALL, color=schem.BLUE_LINE,
        )
    return schem.to_svg(d)
