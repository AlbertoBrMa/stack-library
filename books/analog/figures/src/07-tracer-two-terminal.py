"""Capítulo 7: el trazador de curvas para dos terminales (potenciómetro, Rm y el componente)."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem


def draw() -> str:
    with schem.drawing() as d:
        elm.Vdd().theta(0).label("+9 V")
        pot = elm.Potentiometer().down().length(d.unit * 1.4).label("pot\n10 kΩ", loc="top")
        bottom = elm.Line().down(d.unit * 0.3)
        elm.Ground().theta(0).label("0 V", loc="right", ofst=(0.2, -0.1))
        cursor = elm.Line().right(d.unit * 0.6).at(pot.tap)
        elm.Label().at(cursor.center).label("cursor", fontsize=12, ofst=(0, 0.35))
        elm.Resistor().right().label("Rm")
        node = elm.Dot().label("a", loc="top")
        elm.Line().right(d.unit * 0.7)
        elm.Dot(open=True)
        elm.RBox().down().at(node.center).toy(bottom.end).label("componente", loc="bottom")
        elm.Line().left().tox(bottom.end)
        elm.Dot().at(bottom.end)
    return schem.to_svg(d)
