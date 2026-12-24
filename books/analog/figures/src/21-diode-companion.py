"""Capítulo 21: el modelo compañero del diodo, linealizado en vd (conductancia y fuente)."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem
from schemdraw.util import Point

MINUS = "\N{MINUS SIGN}"
HEIGHT = 3.0


def draw() -> str:
    with schem.drawing() as d:
        elm.Dot(open=True).label("a", loc="top")
        elm.Diode().down().length(HEIGHT)
        elm.Dot(open=True).label("k", loc="bottom")
        elm.Label().at(Point((1.6, -HEIGHT / 2))).label("≈", fontsize=24)
        top = Point((3.4, 0))
        elm.Dot(open=True).at(top).label("a", loc="top")
        elm.Line().right(1.0).at(top)
        elm.Resistor().down().length(HEIGHT).label("g", loc="top")
        left = elm.Line().right(2.4)
        elm.Line().right(2.4).at(top + Point((1.0, 0)))
        elm.SourceI().down().length(HEIGHT).label(f"i {MINUS} g·vd", loc="bottom")
        elm.Line().left(1.2).at(left.end)
        bottom = Point((top.x, -HEIGHT))
        elm.Line().at(Point((top.x + 1.0, -HEIGHT))).to(bottom)
        elm.Dot(open=True).at(bottom).label("k", loc="bottom")
    return schem.to_svg(d)
