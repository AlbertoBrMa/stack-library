"""Capítulo 9: el puente que no se reduce con serie y paralelo (nodos t, a y b; R5 en medio)."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem
from figures.circuits_parts import battery

HALF = 3.3


def draw() -> str:
    with schem.drawing() as d:
        cell = battery("9 V", 2 * HALF)
        elm.Dot().label("+9 V", loc="left")
        elm.Resistor().right().label("Rs").label("100 Ω", loc="bottom")
        elm.Line().right(d.unit * 0.4)
        t = elm.Dot().label("t", loc="top")
        elm.Resistor().down().length(HALF).label("R1").label("1 kΩ", loc="bottom")
        a = elm.Dot().label("a", loc="left")
        elm.Resistor().down().length(HALF).label("R2").label("2,2 kΩ", loc="bottom")
        join = elm.Dot()
        elm.Line().left().tox(cell.start)
        elm.Line().right(d.unit * 1.6).at(t.center)
        elm.Resistor().down().length(HALF).label("R3", loc="bottom").label("2,2 kΩ")
        b = elm.Dot().label("b", loc="right")
        elm.Resistor().down().length(HALF).label("R4", loc="bottom").label("1 kΩ")
        elm.Line().left().tox(join.center)
        elm.Resistor().at(a.center).to(b.center).label("R5").label("4,7 kΩ", loc="bottom")
        elm.Ground().theta(0).at(cell.start).label("masa", loc="left")
    return schem.to_svg(d)
