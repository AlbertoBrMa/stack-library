"""Capítulo 1: el primer circuito, una pila de 9 V con una resistencia de 1 kΩ."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem
from figures.circuits_parts import battery


def draw() -> str:
    with schem.drawing() as d:
        cell = battery("9 V")
        elm.Line().right(d.unit * 1.2)
        elm.Resistor().down().length(4.5).label("R1").label("1 kΩ", loc="bottom")
        elm.Line().left().tox(cell.start)
        elm.Label().at(cell.end).label("nodo 1", loc="left", halign="right")
        elm.Ground().theta(0).at(cell.start)
        elm.Label().at(cell.start).label("nodo 0 (masa)", loc="left", halign="right")
    return schem.to_svg(d)
