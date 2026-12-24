"""Capítulo 12: el divisor del termistor, NTC arriba y Rf de 10 kΩ abajo, y el multímetro."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem
from figures.circuits_parts import battery

HEIGHT = 4.5


def draw() -> str:
    with schem.drawing() as d:
        cell = battery("3 V", HEIGHT)
        elm.Dot().label("+3 V", loc="left")
        elm.Thermistor().right().label("NTC")
        out = elm.Dot().label("Vout", loc="top")
        elm.Resistor().down().length(HEIGHT).label("Rf").label("10 kΩ", loc="bottom")
        corner = elm.Dot()
        elm.Line().left().tox(cell.start)
        elm.Ground().theta(0).at(cell.start).label("masa", loc="left")
        elm.Line().right(d.unit * 0.9).at(out.center)
        elm.Dot(open=True).label("(+) multímetro", loc="right")
        elm.Line().right(d.unit * 0.9).at(corner.center)
        elm.Dot(open=True).label("(\N{MINUS SIGN}) multímetro", loc="right")
    return schem.to_svg(d)
