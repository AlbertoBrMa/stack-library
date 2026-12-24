"""Capítulo 23: el no inversor cuyo ruido se refiere a la entrada (Rs, RF y RG)."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

SMALL = 12


def draw() -> str:
    with schem.drawing() as d:
        op = elm.Opamp(leads=True).right().flip()
        elm.Resistor().left().length(2.6).at(op.in2).label("Rs")
        elm.Dot(open=True).label("fuente", loc="left")
        elm.Line().left(0.6).at(op.in1)
        elm.Line().down(1.2)
        n = elm.Dot().label("n", loc="left", fontsize=SMALL)
        elm.Resistor().down().length(2.2).at(n.center).label("RG", loc="top")
        elm.GroundSignal().theta(0).label("mid", loc="right", fontsize=SMALL)
        elm.Line().right(0.6).at(op.out)
        out = elm.Dot()
        elm.Line().right(0.8)
        elm.Dot(open=True).label("out", loc="right")
        elm.Line().down().at(out.center).toy(n.center)
        elm.Resistor().left().tox(n.center).label("RF", loc="bottom")
    return schem.to_svg(d)
