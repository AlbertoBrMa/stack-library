"""Capítulo 2: el inversor CMOS (un MOSFET P arriba y uno N abajo, puertas y drenadores unidos)."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

SMALL = 12


def note(x: float, y: float, text: str) -> None:
    elm.Label().at((x, y)).label(text, halign="left", fontsize=SMALL, color=schem.GRAY)


def draw() -> str:
    with schem.drawing() as d:
        p = elm.PFet().right().reverse()
        elm.Line().up(0.8).at(p.source)
        elm.Vdd().theta(0).label("VCC")
        out = elm.Line().down(1).at(p.drain)
        n = elm.NFet().right().reverse().anchor("drain").at(out.end)
        elm.Line().down(0.8).at(n.source)
        elm.Ground().theta(0).label("0 V", loc="right")
        mid = elm.Dot().at(out.center)
        elm.Line().right(2.2).at(mid.center)
        elm.Dot(open=True).label("out", loc="right")
        x = p.gate[0] - 0.8
        elm.Line().left().at(p.gate).tox(x)
        elm.Line().down().toy(n.gate)
        elm.Line().right().tox(n.gate)
        g = elm.Dot().at((x, out.center[1]))
        elm.Line().left(1.2).at(g.center)
        elm.Dot(open=True).label("in", loc="left")
        for fet, name, sign in ((p, "MOSFET P", 1), (n, "MOSFET N", -1)):
            x0 = fet.source[0] + 0.2
            mid_y = (fet.source[1] + fet.drain[1]) / 2
            note(x0, fet.source[1] - sign * 0.15, "fuente")
            note(x0, fet.drain[1] + sign * 0.15, "drenador")
            elm.Label().at((x0 + 1.6, mid_y)).label(name, halign="left")
    return schem.to_svg(d)
