"""Capítulo 5: medir β con dos resistencias (RB a la base y RC al colector, desde +9 V)."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem


def draw() -> str:
    with schem.drawing() as d:
        q1 = elm.BjtNpn(circle=True).label("Q1\n2N3904", loc="right", ofst=(0.2, 0))
        elm.Resistor().up().at(q1.collector).label("RC\n1 kΩ", loc="bottom")
        top_c = elm.Dot()
        elm.Line().left(d.unit * 0.6).at(q1.base)
        elm.Resistor().up().toy(top_c.center).label("RB\n470 kΩ", loc="top")
        rail = elm.Line().right().tox(top_c.center)
        elm.Vdd().theta(0).at(rail.start).label("+9 V")
        elm.Label().at(q1.base).label("b", ofst=(-0.55, 0.3))
        elm.Label().at(q1.collector).label("c", loc="left", ofst=(-0.1, 0.3))
        elm.Line().down(d.unit * 0.3).at(q1.emitter)
        elm.Ground().theta(0).label("0 V", loc="right", ofst=(0.2, -0.1))
    return schem.to_svg(d)
