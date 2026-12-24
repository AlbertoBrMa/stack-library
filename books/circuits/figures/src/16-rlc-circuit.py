"""Capítulo 16: el RLC en serie (fuente V, R, L y C), con la salida en el condensador."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

HEIGHT = 4.5


def draw() -> str:
    with schem.drawing() as d:
        source = elm.SourceV().up().length(HEIGHT).label("V")
        elm.Resistor().right().label("R")
        elm.Inductor().right().label("L")
        top = elm.Dot()
        elm.Capacitor().down().length(HEIGHT).label("C", loc="bottom")
        bottom = elm.Dot()
        elm.Line().left().tox(source.start)
        elm.Line().right(d.unit * 0.9).at(top.center)
        elm.Dot(open=True).label("v (condensador)", loc="right")
        elm.Line().right(d.unit * 0.9).at(bottom.center)
        elm.Dot(open=True).label("0", loc="right")
    return schem.to_svg(d)
