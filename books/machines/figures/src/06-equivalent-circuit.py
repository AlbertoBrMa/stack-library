"""Capítulo 6: circuito equivalente del transformador con el transformador ideal en medio."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

SMALL = 12


def draw() -> str:
    with schem.drawing() as d:
        top = 3.0
        t = elm.Transformer(t1=6, t2=6).at((11.4, top)).anchor("p1")
        low = t.p2[1]
        elm.Dot(open=True).at((0, top)).label("v1", loc="left")
        elm.Resistor().right().label("R1", loc="top")
        elm.Inductor2().right().label("Xd1", loc="top")
        elm.Line().right(0.8)
        e1 = elm.Dot().label("e1", loc="top")
        elm.Line().right(0.8)
        n_fe = elm.Dot()
        elm.Resistor().down().toy(low).label("Rfe", loc="bottom")
        elm.Dot()
        elm.Line().right(1.6).at(n_fe.center)
        n_m = elm.Dot()
        elm.Inductor2().down().toy(low).label("Xm", loc="bottom")
        elm.Dot()
        elm.Line().right().at(n_m.center).tox(t.p1[0])
        elm.Line().left().at(t.p2).tox(0)
        elm.Dot(open=True)
        elm.Label().at(((t.p1[0] + t.s1[0]) / 2, low - 0.6)).label(
            "ideal N1 : N2", fontsize=SMALL
        )
        elm.Line().right(0.6).at(t.s1)
        elm.Inductor2().right().label("Xd2", loc="top")
        elm.Resistor().right().label("R2", loc="top")
        out = elm.Dot(open=True).label("v2", loc="top")
        elm.Line().right(1.0)
        elm.Resistor().down().toy(t.s2[1]).label("Z", loc="bottom")
        elm.Line().left().tox(t.s2[0])
        elm.Dot(open=True).at((out.center[0], t.s2[1]))
        elm.Label().at((e1.center[0] + 1.6, top + 1.0)).label(
            "rama magnetizante: i0 = iFe + im", fontsize=SMALL, color=schem.GRAY
        )
    return schem.to_svg(d)
