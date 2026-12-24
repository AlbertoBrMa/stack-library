"""Capítulo 7: el latch D, dos AND y un NOT delante del biestable SR."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

from itertools import pairwise

import schemdraw.elements as elm
import schemdraw.logic as logic
from figures import schem

SMALL = 12
TAP_D = 1.0
TAP_E = 3.2
E_Y = -1.25

# schemdraw coloca las patillas del lado izquierdo y derecho de abajo arriba.
SR_PINS = [
    elm.IcPin(name="R", side="left"),
    elm.IcPin(name="S", side="left"),
    elm.IcPin(name="Q'", side="right", anchorname="QN"),
    elm.IcPin(name="Q", side="right"),
]


def wire(*points: tuple[float, float]) -> None:
    for start, end in pairwise(points):
        elm.Line().at(start).to(end)


def draw() -> str:
    with schem.drawing() as d:
        and_s = logic.And().anchor("in1").at((4.5, 0))
        and_r = logic.And().anchor("in1").at((4.5, -2.0))
        for gate, name in ((and_s, "S = D AND E"), (and_r, "R = NOT D AND E")):
            at = ((gate.in1.x + gate.out.x) / 2, gate.in1.y + 0.5)
            d.add(elm.Label().at(at).label(name, fontsize=SMALL, color=schem.GRAY))
        elm.Line().right(4.5).at((0, 0)).label("D", loc="left")
        elm.Dot().at((TAP_D, 0))
        wire((TAP_D, 0), (TAP_D, and_r.in2.y), (1.6, and_r.in2.y))
        logic.Not().right().at((1.6, and_r.in2.y))
        wire((3.4, and_r.in2.y), and_r.in2)
        elm.Line().right(TAP_E).at((0, E_Y)).label("E", loc="left")
        elm.Dot().at((TAP_E, E_Y))
        wire((TAP_E, E_Y), (TAP_E, and_s.in2.y), and_s.in2)
        wire((TAP_E, E_Y), (TAP_E, and_r.in1.y), and_r.in1)
        sr = elm.Ic(pins=SR_PINS, pinspacing=1.5, edgepadH=0.6, size=(2.4, 2.4), plblsize=SMALL)
        sr.at((8.2, and_s.out.y)).anchor("S").label("biestable SR", loc="top", fontsize=SMALL)
        wire(and_s.out, sr.S)
        wire(and_r.out, (7.6, and_r.out.y), (7.6, sr.R.y), sr.R)
        elm.Line().right(1).at(sr.Q)
        elm.Line().right(1).at(sr.QN)
    return schem.to_svg(d)
