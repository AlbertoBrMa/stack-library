"""Capítulo 7: el circuito de Kirchhoff, R1 en serie y R2, R3 en paralelo, con I1, I2 e I3."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem
from figures.circuits_parts import battery, current


def draw() -> str:
    with schem.drawing() as d:
        cell = battery("9 V")
        elm.Dot().label("1", loc="left")
        elm.Resistor().right().label("R1").label("330 Ω", loc="bottom")
        wire = elm.Line().right(d.unit * 0.8)
        current(wire, "I1")
        elm.Dot().label("2", loc="top")
        elm.Line().right(d.unit * 0.3)
        split = elm.Dot()
        r2 = elm.Line().down(1.2)
        current(r2, "I2", loc="bottom")
        elm.Resistor().down().length(3.3).label("R2").label("470 Ω", loc="bottom")
        elm.Line().down().toy(cell.start)
        bottom = elm.Line().left().tox(cell.start)
        elm.Line().right(d.unit * 1.1).at(split.center)
        r3 = elm.Line().down(1.2)
        current(r3, "I3", loc="bottom")
        elm.Resistor().down().length(3.3).label("R3").label("680 Ω", loc="bottom")
        elm.Line().down().toy(cell.start)
        elm.Line().left().tox(bottom.start)
        elm.Dot().at(bottom.start)
        elm.Ground().theta(0).at(bottom.center).label("0 (masa)", loc="right")
    return schem.to_svg(d)
