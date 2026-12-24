"""Capítulo 10: el seguidor de emisor Q2 detrás del colector de Q1 (colector común)."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem


def draw() -> str:
    with schem.drawing() as d:
        elm.Dot(open=True).label("c (entrada)", loc="left")
        elm.Line().right(d.unit * 0.6)
        q2 = elm.BjtNpn(circle=True).anchor("base").label("Q2\n2N3904", loc="right", ofst=(0.2, 0))
        elm.Line().up(d.unit * 0.4).at(q2.collector)
        elm.Vdd().theta(0).label("+9 V (vcc)")
        elm.Line().down(d.unit * 0.6).at(q2.emitter)
        s = elm.Dot().label("s", loc="left")
        elm.Resistor().down().label("RE2\n2,2 kΩ", loc="top")
        gnd = elm.Dot()
        elm.Ground().theta(0).label("masa", loc="right", ofst=(0.2, -0.1))
        elm.Capacitor(polar=True).right().at(s.center).label("Cout\n220 \N{MICRO SIGN}F")
        out = elm.Dot()
        elm.Line().right(d.unit * 0.6)
        elm.Dot(open=True).label("out", loc="right")
        elm.Resistor().down().at(out.center).toy(gnd.center).label("RL", loc="bottom")
        elm.Line().left().tox(gnd.center)
    return schem.to_svg(d)
