"""Capítulo 11: la etapa del proyecto, no inversor de ganancia 2 seguido de un filtro RC."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

SMALL = 12


def draw() -> str:
    with schem.drawing() as d:
        op = elm.Opamp(leads=True).right().flip()
        op.label("X1", loc="center", ofst=(-0.5, 0), fontsize=SMALL)
        elm.Line().left(1.2).at(op.in2)
        elm.Dot(open=True).label("ent\n(TP1)", loc="left")
        elm.Line().right(0.8).at(op.out)
        out = elm.Dot().label("TP2", loc="top", fontsize=SMALL)
        elm.Line().right(0.6)
        elm.Resistor().right().length(2.6).label("R3  10 kΩ  5 %", loc="bottom")
        f = elm.Dot().label("sal (TP3)", loc="right")
        elm.Capacitor().down().length(2.2).at(f.center).label("C1\n100 nF\n10 %", loc="bottom")
        elm.Ground().theta(0)
        elm.Line().left(0.6).at(op.in1)
        n = elm.Dot()
        elm.Line().down(1.4).at(n.center)
        corner = elm.Dot()
        elm.Resistor().right().tox(out.center).label("R2  10 kΩ  5 %", loc="bottom")
        elm.Line().up().toy(out.center)
        elm.Resistor().down().length(2.0).at(corner.center).label("R1\n10 kΩ\n5 %", loc="bottom")
        elm.Ground().theta(0)
        elm.Label().at((op.center.x - 0.3, op.center.y + 1.6)).label(
            "X1: ½ MCP6002, a 5 V", color=schem.GRAY, fontsize=SMALL)
    return schem.to_svg(d)
