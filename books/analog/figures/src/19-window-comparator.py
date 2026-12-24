"""Capítulo 19: el comparador de ventana (dos comparadores LM393 y un solo pull-up)."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem
from schemdraw.util import Point

SMALL = 12
GAP = 3.4


def draw() -> str:
    with schem.drawing() as d:
        high = elm.Opamp(leads=True).right().flip()
        high.label("LM393", loc="center", ofst=(-0.1, 0), fontsize=SMALL)
        low = elm.Opamp(leads=True).right().flip().at(Point((high.out.x, high.out.y - GAP)))
        low.anchor("out")
        low.label("LM393", loc="center", ofst=(-0.1, 0), fontsize=SMALL)
        elm.Line().left(1.2).at(high.in2)
        elm.Dot(open=True).label("VH", loc="left")
        elm.Line().left(1.2).at(low.in1)
        elm.Dot(open=True).label("VL", loc="left")
        elm.Line().left(0.6).at(high.in1)
        join = elm.Line().down().toy(low.in2)
        elm.Line().right().at(join.end).tox(low.in2)
        sig = elm.Dot().at(Point((join.end.x, (high.in1.y + low.in2.y) / 2)))
        elm.Line().left(0.6).at(sig.center)
        elm.Dot(open=True).label("sig", loc="left")
        node_x = high.out.x + 1.4
        elm.Line().right().at(high.out).tox(node_x)
        top = elm.Line().down().toy((high.out.y + low.out.y) / 2)
        elm.Line().right().at(low.out).tox(node_x)
        elm.Line().up().toy(top.end)
        node = elm.Dot().at(top.end)
        elm.Line().right(1.2).at(node.center)
        pull = elm.Dot()
        elm.Resistor().up().length(2.4).label("pull-up", loc="bottom")
        elm.Vdd().theta(0).label("5 V")
        elm.Line().right(1.0).at(pull.center)
        elm.Dot(open=True).label("dentro\n(alto = en rango)", loc="right", fontsize=SMALL)
    return schem.to_svg(d)
