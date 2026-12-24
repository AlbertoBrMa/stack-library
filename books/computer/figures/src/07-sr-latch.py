"""Capítulo 7: el biestable SR, dos NOR con la salida de cada una en la entrada de la otra."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

from itertools import pairwise

import schemdraw.elements as elm
import schemdraw.logic as logic
from figures import schem

SMALL = 12
TAP_Q = 5.6
TAP_QN = 6.1
LEFT_Q = 2.4
LEFT_QN = 1.9


def wire(*points: tuple[float, float]) -> None:
    for start, end in pairwise(points):
        elm.Line().at(start).to(end)


def draw() -> str:
    with schem.drawing() as d:
        top = logic.Nor().anchor("in1").at((3, 0))
        bottom = logic.Nor().anchor("in1").at((3, -2.5))
        for gate in (top, bottom):
            at = ((gate.in1.x + gate.out.x) / 2, gate.in1.y + 0.5)
            d.add(elm.Label().at(at).label("NOR", fontsize=SMALL, color=schem.GRAY))
        elm.Line().right(3).at((0, 0)).label("R", loc="left")
        elm.Line().right(3).at((0, bottom.in2.y)).label("S", loc="left")
        elm.Line().right(7.5 - top.out.x).at(top.out).label("Q", loc="right")
        elm.Line().right(7.5 - bottom.out.x).at(bottom.out).label("Q'", loc="right")
        elm.Dot().at((TAP_Q, top.out.y))
        wire((TAP_Q, top.out.y), (TAP_Q, -1.1), (LEFT_Q, -1.1), (LEFT_Q, bottom.in1.y), bottom.in1)
        elm.Dot().at((TAP_QN, bottom.out.y))
        wire((TAP_QN, bottom.out.y), (TAP_QN, -1.6), (LEFT_QN, -1.6), (LEFT_QN, top.in2.y), top.in2)
    return schem.to_svg(d)
