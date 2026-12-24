"""Capítulo 8: el divisor de tensión (dos resistencias en serie y la salida en el punto medio)."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem


def draw() -> str:
    with schem.drawing() as d:
        source = elm.SourceV().up().length(d.unit * 2).label("V")
        elm.Line().right(d.unit)
        elm.Resistor().down().label("R1")
        middle = elm.Dot()
        elm.Resistor().down().label("R2")
        bottom = elm.Line().left().tox(source.start)
        elm.Ground().at(bottom.center)
        elm.Line().right(d.unit * 0.8).at(middle.center)
        elm.Dot(open=True).label("Vout", loc="right")
    return schem.to_svg(d)
