"""Capítulo 2: tres pilas de 1,5 V en serie, con la masa abajo y los nodos numerados."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem
from figures.circuits_parts import battery

CELL = 2.7


def draw() -> str:
    with schem.drawing() as d:
        elm.Dot().label("nodo 0 (masa)", loc="left")
        bottom = elm.Ground().theta(0)
        d.here = bottom.start
        cells = []
        for node, name in ((1, "A"), (2, "B"), (3, "C")):
            cells.append(battery(f"pila {name}, 1,5 V", CELL, loc="bottom"))
            elm.Dot().label(f"nodo {node}", loc="left")
        top = cells[-1].end
        elm.Line().right(d.unit * 1.4).at(top)
        elm.Resistor().down().toy(bottom.start).label("R1\n10 kΩ", loc="bottom")
        elm.Line().left().tox(bottom.start)
    return schem.to_svg(d)
