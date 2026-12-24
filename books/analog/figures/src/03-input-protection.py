"""Capítulo 3: la entrada de un microcontrolador protegida con resistencia y diodos."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem


def draw() -> str:
    with schem.drawing() as d:
        elm.Dot(open=True).label("ent", loc="left")
        elm.Resistor().right().label("R1\n10 kΩ")
        pin = elm.Dot().label("pin", loc="bottom", ofst=(0.45, -0.1))
        elm.Arrow().right(d.unit * 1.2)
        elm.Label().label("pin del ATmega", loc="right")
        elm.Diode().up().at(pin.center).label("D1", loc="bottom")
        elm.Vdd().theta(0).label("+5 V")
        elm.Diode().down().at(pin.center).reverse().label("D2", loc="bottom")
        elm.Ground().theta(0)
    return schem.to_svg(d)
