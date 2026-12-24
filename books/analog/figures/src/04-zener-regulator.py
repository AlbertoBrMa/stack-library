"""Capítulo 4: el regulador paralelo (resistencia en serie y zener en paralelo con la carga)."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem


def draw() -> str:
    with schem.drawing() as d:
        start = elm.Dot(open=True).label("ent", loc="left")
        elm.Resistor().right().label("R1\n270 Ω")
        node = elm.Dot()
        elm.Line().right(d.unit * 0.9)
        load = elm.Dot()
        elm.Line().right(d.unit * 0.6)
        elm.Dot(open=True).label("sal", loc="right")
        elm.Resistor().down().at(load.center).label("RL", loc="bottom")
        ret = elm.Line().left().tox(start.center)
        elm.Dot(open=True).label("0 V", loc="left")
        elm.Line().right(d.unit * 0.6).at((load.center[0], ret.start[1]))
        elm.Dot(open=True)
        zener = elm.Zener().down().at(node.center).reverse().label("DZ\n5,1 V", loc="bottom")
        elm.Dot().at(zener.end)
        elm.Dot().at((load.center[0], ret.start[1]))
        elm.Ground().theta(0).at((start.center[0] + 1, ret.start[1]))
    return schem.to_svg(d)
