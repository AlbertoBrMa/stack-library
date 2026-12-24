"""Capítulo 10: el divisor de 9 V, 10 kΩ y 4,7 kΩ, y su equivalente de Thévenin."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem
from figures.circuits_parts import battery
from schemdraw.util import Point

HEIGHT = 4.5
GAP = 3.6


def output(at: Point) -> None:
    elm.Line().right(1.2).at(at)
    elm.Dot(open=True).label("salida", loc="right")


def draw() -> str:
    with schem.drawing() as d:
        cell = battery("9 V", HEIGHT)
        elm.Resistor().right().label("10 kΩ")
        mid = elm.Dot()
        elm.Resistor().down().length(HEIGHT).label("4,7 kΩ", loc="bottom")
        corner = elm.Dot()
        elm.Line().left().tox(cell.start)
        elm.Ground().theta(0).at(cell.start).label("masa", loc="left")
        output(mid.center)
        arrow_y = mid.center.y - HEIGHT / 2
        elm.Arrow().right(1.8).at((corner.center.x + 2.6, arrow_y)).color(schem.GRAY)
        start = Point((corner.center.x + 2.6 + 1.8 + GAP - 1.2, cell.start.y))
        thevenin = elm.SourceV().up().length(HEIGHT).at(start).label("Vth\n2,878 V")
        elm.Resistor().right().label("Rth").label("3,197 kΩ", loc="bottom")
        top = elm.Dot()
        elm.Line().down().toy(thevenin.start)
        elm.Line().left().tox(thevenin.start)
        elm.Ground().theta(0).at(thevenin.start).label("masa", loc="left")
        output(top.center)
    return schem.to_svg(d)
