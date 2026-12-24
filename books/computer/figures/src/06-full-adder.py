"""Capítulo 6: el sumador completo, hecho con dos semisumadores (XOR y AND) y una OR."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

from itertools import pairwise

import schemdraw.elements as elm
import schemdraw.logic as logic
from figures import schem

SMALL = 12
TAP_A = 1.4
TAP_B = 2.1
TAP_S1 = 5.6
TAP_CIN = 6.3


def wire(*points: tuple[float, float]) -> None:
    for start, end in pairwise(points):
        elm.Line().at(start).to(end)


def draw() -> str:
    with schem.drawing() as d:
        x1 = logic.Xor().anchor("in1").at((3, 0))
        a1 = logic.And().anchor("in1").at((3, -2.0))
        x2 = logic.Xor().anchor("in1").at((7.5, x1.out.y))
        a2 = logic.And().anchor("in1").at((7.5, -3.5))
        orr = logic.Or().anchor("in1").at((11, -2.25))
        for gate, name in ((x1, "XOR"), (a1, "AND"), (x2, "XOR"), (a2, "AND"), (orr, "OR")):
            at = ((gate.in1.x + gate.out.x) / 2, gate.in1.y + 0.5)
            d.add(elm.Label().at(at).label(name, fontsize=SMALL, color=schem.GRAY))
        elm.Line().right(3).at((0, 0)).label("a", loc="left")
        elm.Line().right(3).at((0, -0.5)).label("b", loc="left")
        elm.Dot().at((TAP_A, 0))
        wire((TAP_A, 0), (TAP_A, a1.in1.y), a1.in1)
        elm.Dot().at((TAP_B, -0.5))
        wire((TAP_B, -0.5), (TAP_B, a1.in2.y), a1.in2)
        wire(x1.out, x2.in1)
        d.add(elm.Label().at((x1.out.x + 0.4, x1.out.y + 0.25)).label("s1", fontsize=SMALL))
        elm.Dot().at((TAP_S1, x1.out.y))
        wire((TAP_S1, x1.out.y), (TAP_S1, a2.in1.y), a2.in1)
        cin_y = -4.75
        elm.Line().right(TAP_CIN).at((0, cin_y)).label("acarreo_entrada", loc="left")
        wire((TAP_CIN, cin_y), (TAP_CIN, x2.in2.y), x2.in2)
        elm.Dot().at((TAP_CIN, a2.in2.y))
        wire((TAP_CIN, a2.in2.y), a2.in2)
        wire(a1.out, orr.in1)
        d.add(elm.Label().at((a1.out.x + 0.4, a1.out.y + 0.25)).label("c1", fontsize=SMALL))
        wire(a2.out, (10.4, a2.out.y), (10.4, orr.in2.y), orr.in2)
        d.add(elm.Label().at((a2.out.x + 0.4, a2.out.y + 0.25)).label("c2", fontsize=SMALL))
        elm.Line().right(1).at(x2.out).label("suma", loc="right")
        elm.Line().right(1).at(orr.out).label("acarreo", loc="right")
    return schem.to_svg(d)
