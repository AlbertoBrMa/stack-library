"""Capítulo 14: el circuito RC, una fuente V con R en serie y el condensador C (tensión v)."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

HEIGHT = 4.5


def draw() -> str:
    with schem.drawing() as d:
        source = elm.SourceV().up().length(HEIGHT).label("V")
        elm.Resistor().right().label("R")
        top = elm.Dot()
        elm.Capacitor().down().length(HEIGHT).label("C", loc="bottom")
        bottom = elm.Dot()
        elm.Line().left().tox(source.start)
        elm.Line().right(d.unit * 0.9).at(top.center)
        elm.Dot(open=True).label("v (tensión del condensador)", loc="right")
        elm.Line().right(d.unit * 0.9).at(bottom.center)
        elm.Dot(open=True).label("0", loc="right")
    return schem.to_svg(d)
