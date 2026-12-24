"""Capítulo 12: el par diferencial (Q1 y Q2 con los emisores unidos y la cola RT a -9 V)."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

GAP = 4.0


def draw() -> str:
    with schem.drawing() as d:
        q1 = elm.BjtNpn(circle=True).anchor("base").at((0, 0))
        q2 = elm.BjtNpn(circle=True).reverse().anchor("base").at((GAP, 0))
        elm.Label().at((q1.base[0] - 0.2, -0.6)).label("Q1", halign="right")
        elm.Label().at((q2.base[0] + 0.2, -0.6)).label("Q2", halign="left")
        elm.Line().left(0.8).at(q1.base)
        elm.Dot(open=True).label("in1", loc="left")
        elm.Line().right(0.8).at(q2.base)
        elm.Dot(open=True).label("in2", loc="right")
        for q, name, side in ((q1, "1", "left"), (q2, "2", "right")):
            elm.Line().up(0.5).at(q.collector)
            elm.Dot().label("c" + name, loc=side)
            loc = "bottom" if side == "right" else "top"
            elm.Resistor().up().label(f"RC{name}\n10 kΩ", loc=loc)
            elm.Vdd().theta(0).label("+9 V")
        tail_y = q1.emitter[1] - 0.8
        middle = (q1.emitter[0] + q2.emitter[0]) / 2
        elm.Line().down().at(q1.emitter).toy(tail_y)
        elm.Line().right().tox(q2.emitter)
        elm.Line().up().toy(q2.emitter)
        tail = elm.Dot().at((middle, tail_y)).label("t", loc="top")
        elm.Resistor().down().at(tail.center).label("RT\n8,2 kΩ", loc="bottom")
        elm.Vss().theta(0).label("\N{MINUS SIGN}9 V")
    return schem.to_svg(d)
