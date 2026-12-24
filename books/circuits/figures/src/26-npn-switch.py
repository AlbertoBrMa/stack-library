"""Capítulo 26: el NPN saturado desde un pin de 5 V, RB de 270 Ω y la carga RL de 33 Ω."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem
from schemdraw.util import Point


def draw() -> str:
    with schem.drawing() as d:
        q = elm.BjtNpn(circle=True).at((0, 0)).label("Q1", loc="right")
        elm.Resistor().up().at(q.collector).length(3).label("RL", loc="bottom").label("33 Ω")
        elm.Vdd().theta(0).label("+5 V")
        elm.Label().at(q.collector + Point((-0.3, 0.4))).label("c", fontsize=12)
        elm.Label().at(q.emitter + Point((-0.3, -0.4))).label("e", fontsize=12)
        elm.Line().left(0.6).at(q.base)
        elm.Dot().label("b", loc="top", fontsize=12)
        elm.Resistor().left().label("RB").label("270 Ω", loc="bottom")
        elm.Dot(open=True).label("pin (5 V)", loc="left")
        elm.Line().down(0.6).at(q.emitter)
        elm.Ground().theta(0).label("0 V", loc="right")
    return schem.to_svg(d)
