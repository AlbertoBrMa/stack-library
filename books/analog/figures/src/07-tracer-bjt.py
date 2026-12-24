"""Capítulo 7: el trazador de curvas para el 2N3904 (pot y RB a la base, RC al colector)."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem


def draw() -> str:
    with schem.drawing() as d:
        elm.Vdd().theta(0).label("+9 V")
        top = elm.Dot()
        elm.Line().down(d.unit * 0.4)
        pot = elm.Potentiometer().down().length(d.unit * 1.4).label("pot\n10 kΩ", loc="top")
        bottom = elm.Line().down(d.unit * 0.3)
        gnd = elm.Dot()
        elm.Ground().theta(0).label("0 V", loc="right", ofst=(0.2, -0.1))
        cursor = elm.Line().right(d.unit * 0.6).at(pot.tap)
        elm.Label().at(cursor.center).label("cursor", fontsize=12, ofst=(0, 0.35))
        elm.Resistor().right().label("RB")
        b = elm.Line().right(d.unit * 0.3)
        q1 = elm.BjtNpn(circle=True).anchor("base").label("Q1\n2N3904", loc="right", ofst=(0.2, 0))
        elm.Label().at((b.end[0] - 0.2, b.end[1] + 0.35)).label("b")
        elm.Resistor().up().at(q1.collector).toy(top.center).label("RC", loc="bottom")
        elm.Line().left().tox(top.center)
        elm.Label().at((q1.collector[0] - 0.3, q1.collector[1] + 0.35)).label("c")
        elm.Line().down().at(q1.emitter).toy(gnd.center)
        elm.Line().left().tox(gnd.center)
        elm.Label().at((q1.emitter[0] - 0.3, q1.emitter[1] - 0.35)).label("e")
        del bottom
    return schem.to_svg(d)
