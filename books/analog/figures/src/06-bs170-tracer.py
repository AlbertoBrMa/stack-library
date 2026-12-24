"""Capítulo 6: trazar la curva I_D-V_GS de un BS170 (potenciómetro a la puerta y RD al drenador)."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem


def draw() -> str:
    with schem.drawing() as d:
        elm.Vdd().theta(0).label("+9 V")
        top = elm.Dot()
        elm.Resistor().down().label("Rtop\n10 kΩ", loc="top")
        pot = elm.Potentiometer().down().label("pot\n10 kΩ", loc="top")
        bottom = elm.Dot()
        elm.Ground().theta(0).label("0 V", loc="right", ofst=(0.2, -0.1))
        cursor = elm.Line().right(d.unit * 1.3).at(pot.tap)
        elm.Label().at(cursor.center).label("cursor", loc="top", fontsize=12, ofst=(0, 0.2))
        m1 = elm.NFet(bulk=True).reverse().anchor("gate")
        elm.Line().at(m1.bulk).to(m1.source)  # sustrato unido a la fuente, como en el BS170
        elm.Label().at((m1.gate[0] - 0.45, m1.gate[1] + 0.45)).label("g")
        x = m1.drain[0]
        elm.Label().at((x + 0.45, m1.gate[1])).label("M1\nBS170", halign="left")
        elm.Label().at((x + 0.3, m1.drain[1] + 0.45)).label("d")
        elm.Label().at((x + 0.3, m1.source[1] - 0.45)).label("s")
        elm.Resistor().up().at(m1.drain).label("RD\n220 Ω", loc="bottom")
        elm.Line().left().tox(top.center)
        elm.Line().down().at(m1.source).toy(bottom.center)
        elm.Line().left().tox(bottom.center)
    return schem.to_svg(d)
