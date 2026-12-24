"""Capítulo 19: el Schmitt inversor con el MCP6002 a 5 V (umbral por R1 y R2, histéresis por R3)."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

SMALL = 12


def draw() -> str:
    with schem.drawing() as d:
        op = elm.Opamp(leads=True).right().flip()
        op.label("MCP6002", loc="bottom", fontsize=SMALL)
        elm.Line().left(0.8).at(op.in2)
        p = elm.Dot().label("p", loc="bottom", fontsize=SMALL)
        elm.Line().left(1.8)
        divider = elm.Dot()
        elm.Resistor().up().length(2.4).at(divider.center).label("R1\n120 kΩ", loc="top")
        elm.Vdd().theta(0).label("5 V")
        elm.Resistor().down().length(3.2).at(divider.center).label("R2\n100 kΩ", loc="bottom")
        elm.Ground().theta(0)
        elm.Line().left(0.6).at(op.in1)
        elm.Line().down(1.4)
        elm.Dot(open=True).label("in", loc="bottom")
        elm.Line().right(0.6).at(op.out)
        out = elm.Dot()
        elm.Line().right(0.8)
        elm.Dot(open=True).label("out", loc="right")
        elm.Line().up(2.0).at(out.center)
        elm.Resistor().left().tox(p.center).label("R3  1 MΩ")
        elm.Line().down().toy(p.center)
    return schem.to_svg(d)
