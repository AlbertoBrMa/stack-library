"""Capítulo 5: el esquema de la primera netlist, una pila de 9 V y R1 de 1 kΩ."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem
from figures.circuits_parts import battery


def draw() -> str:
    with schem.drawing() as d:
        cell = battery("9 V")
        elm.Dot().label("mas", loc="left")
        elm.Line().right(d.unit * 1.2)
        elm.Resistor().down().length(4.5).label("R1").label("1 kΩ", loc="bottom")
        elm.Line().left().tox(cell.start)
        elm.Ground().theta(0).at(cell.start)
        elm.Label().at(cell.start).label("masa (0)", loc="left", halign="right")
    return schem.to_svg(d)
