"""Capítulo 8: el amplificador de referencia (divisor R1-R2, RC y RE)."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem


def draw() -> str:
    with schem.drawing() as d:
        elm.Vdd().theta(0).label("+9 V")
        top = elm.Dot()
        elm.Resistor().down().label("R1\n56 kΩ", loc="top")
        base = elm.Dot()
        elm.Resistor().down().label("R2\n10 kΩ", loc="top")
        gnd = elm.Dot()
        elm.Ground().theta(0).label("0 V", loc="right", ofst=(0.2, -0.1))
        b = elm.Line().right(d.unit * 0.8).at(base.center)
        q1 = elm.BjtNpn(circle=True).anchor("base").label("Q1\nQ2N3904", loc="right", ofst=(0.2, 0))
        elm.Label().at((b.end[0] - 0.25, b.end[1] + 0.35)).label("b")
        elm.Resistor().up().at(q1.collector).toy(top.center).label("RC\n4,7 kΩ", loc="bottom")
        elm.Line().left().tox(top.center)
        elm.Label().at((q1.collector[0] - 0.3, q1.collector[1] + 0.35)).label("c")
        elm.Resistor().down().at(q1.emitter).toy(gnd.center).label("RE\n1 kΩ", loc="bottom")
        elm.Line().left().tox(gnd.center)
        elm.Label().at((q1.emitter[0] - 0.3, q1.emitter[1] - 0.35)).label("e")
    return schem.to_svg(d)
