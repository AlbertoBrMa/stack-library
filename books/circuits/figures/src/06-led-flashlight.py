"""Capítulo 6: la linterna, una pila de 9 V, la resistencia R y el LED hasta masa."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem
from figures.circuits_parts import battery
from figures.style import SMALL_SIZE
from schemdraw.util import Point


def draw() -> str:
    with schem.drawing() as d:
        cell = battery("9 V")
        elm.Line().right(d.unit * 0.3)
        elm.Resistor().right().label("R (a calcular)")
        elm.Dot().label("A", loc="top")
        led = elm.LED().right().label("LED", loc="top", ofst=(0.75, -0.55))
        below = led.center + Point((0, -0.55))
        elm.Label().at(below + Point((-0.3, 0))).label("ánodo", halign="right", fontsize=SMALL_SIZE)
        elm.Label().at(below + Point((0.3, 0))).label("cátodo", halign="left", fontsize=SMALL_SIZE)
        elm.Line().right(d.unit * 0.3)
        elm.Line().down().toy(cell.start)
        bottom = elm.Line().left().tox(cell.start)
        elm.Ground().theta(0).at(bottom.center).label("masa", loc="right")
    return schem.to_svg(d)
