"""Capítulo 8: el circuito que se reduce por pasos (R3 y R4 en serie, en paralelo con R2)."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem
from figures.circuits_parts import battery


def draw() -> str:
    with schem.drawing() as d:
        cell = battery("9 V", 6)
        elm.Dot().label("1", loc="left")
        elm.Resistor().right().label("R1").label("1 kΩ", loc="bottom")
        elm.Dot().label("2", loc="top")
        elm.Line().right(d.unit * 0.4)
        split = elm.Dot()
        elm.Resistor().down().length(6).label("R2").label("2,2 kΩ", loc="bottom")
        join = elm.Dot()
        elm.Line().left().tox(cell.start)
        elm.Line().right(d.unit * 1.1).at(split.center)
        elm.Resistor().down().length(3).label("R3").label("1 kΩ", loc="bottom")
        elm.Dot().label("3", loc="right")
        elm.Resistor().down().length(3).label("R4").label("3,3 kΩ", loc="bottom")
        elm.Line().left().tox(join.center)
        elm.Ground().theta(0).at(cell.start).label("0", loc="left")
    return schem.to_svg(d)
