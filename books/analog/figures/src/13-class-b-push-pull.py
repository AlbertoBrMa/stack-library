"""Capítulo 13: el push-pull complementario en clase B (NPN arriba y PNP abajo)."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

SPLIT = 1.4


def draw() -> str:
    with schem.drawing() as d:
        ent = elm.Dot(open=True).label("ent", loc="left")
        elm.Line().right(d.unit * 0.4)
        node = elm.Dot()
        elm.Line().up(SPLIT)
        q1 = elm.BjtNpn(circle=True).theta(0).anchor("base")
        q1.label("Q1\n2N3904", loc="right", ofst=(0.2, 0))
        elm.Line().down(SPLIT).at(node.center)
        q2 = elm.BjtPnp(circle=True).theta(0).anchor("base")
        q2.label("Q2\n2N3906", loc="right", ofst=(0.2, 0))
        elm.Line().up(0.4).at(q1.collector)
        elm.Vdd().theta(0).label("+9 V")
        elm.Line().down(0.4).at(q2.collector)
        elm.Vss().theta(0).label("\N{MINUS SIGN}9 V")
        elm.Line().at(q1.emitter).to(q2.emitter)
        sal = elm.Dot().at((q1.emitter[0], ent.center[1]))
        elm.Line().right(d.unit * 1.2).at(sal.center)
        elm.Dot().label("sal", loc="top")
        elm.Resistor().down().label("RL\n100 Ω", loc="bottom")
        elm.Ground().theta(0).label("0 V", loc="right", ofst=(0.2, -0.1))
    return schem.to_svg(d)
