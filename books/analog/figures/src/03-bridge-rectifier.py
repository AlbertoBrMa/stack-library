"""Capítulo 3: el puente de diodos con su condensador de filtrado y la carga."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

SIDE = 2.4


def draw() -> str:
    with schem.drawing() as d:
        left = elm.Dot()
        elm.Diode().theta(45).length(SIDE).label("D1", loc="top")
        top = elm.Dot().label("sal", loc="top")
        elm.Diode().theta(-45).length(SIDE).reverse().label("D2", loc="top")
        right = elm.Dot()
        elm.Diode().theta(-135).length(SIDE).reverse().label("D4", loc="bottom")
        bottom = elm.Dot()
        elm.Diode().theta(135).length(SIDE).label("D3", loc="bottom")
        # Entrada en alterna (el transformador de 9 V AC) entre a1 y b.
        elm.Line().left(1).at(left.center)
        elm.Dot(open=True).label("a1", loc="left")
        elm.Line().right(1).at(right.center)
        elm.Dot(open=True).label("b", loc="right")
        # Salida: C1 y RL entre sal y 0 V.
        elm.Line().right().at(top.center).tox(right.center[0] + 2.6)
        out = elm.Dot()
        cap = elm.Capacitor(polar=True).down().toy(bottom.center)
        cap.label("C1\n220 \N{MICRO SIGN}F", loc="bottom")
        neg = elm.Dot()
        elm.Line().right(2).at(out.center)
        elm.Resistor().down().toy(bottom.center).label("RL\n1 kΩ", loc="bottom")
        elm.Line().left().tox(neg.center)
        elm.Line().left().at(neg.center).tox(bottom.center)
        elm.Line().down(0.6).at(bottom.center)
        elm.Ground().theta(0).label("0 V", loc="right", ofst=(0.1, 0.4))
    return schem.to_svg(d)
