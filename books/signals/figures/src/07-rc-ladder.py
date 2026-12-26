"""Capítulo 7: la escalera RC de dos secciones (10 kΩ y 100 nF en cada una)."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem


def draw() -> str:
    with schem.drawing() as d:
        elm.Dot(open=True).label("vin", loc="left")
        elm.Resistor().right().label("R1\n10 kΩ")
        v1 = elm.Dot().label("v1", loc="top")
        elm.Capacitor().down().label("C1\n100 nF", loc="bottom")
        bottom1 = elm.Ground().theta(0)
        elm.Resistor().right().at(v1.center).label("R2\n10 kΩ")
        v2 = elm.Dot()
        elm.Capacitor().down().label("C2\n100 nF", loc="bottom")
        elm.Ground().theta(0)
        elm.Line().right(d.unit * 0.8).at(v2.center)
        elm.Dot(open=True).label("v2", loc="right")
        del bottom1
    return schem.to_svg(d)
