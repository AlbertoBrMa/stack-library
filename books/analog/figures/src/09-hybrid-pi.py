"""Capítulo 9: el modelo híbrido-π del bipolar (r_π, g_m·v_be y r_o)."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem


def draw() -> str:
    with schem.drawing() as d:
        base = elm.Dot(open=True).label("b (base)", loc="left")
        elm.Line().right(d.unit * 0.8)
        rpi = elm.Resistor().down().label("r_π", loc="top")
        rpi.label(("+", "v_be", "\N{MINUS SIGN}"), loc="bottom")
        bottom = elm.Line().left().tox(base.center)
        elm.Dot(open=True).label("e (emisor)", loc="left")
        elm.Line().right(d.unit * 1.2).at(rpi.end)
        gm = elm.Dot()
        elm.SourceControlledI().up().reverse().label("g_m·v_be", loc="bottom")
        elm.Line().right(d.unit * 1.1)
        top_o = elm.Dot()
        elm.Line().right(d.unit * 0.7)
        elm.Dot(open=True).label("c (colector)", loc="right")
        elm.Resistor().down().at(top_o.center).label("r_o", loc="bottom")
        elm.Dot()
        elm.Line().left().tox(gm.center)
        elm.Line().right(d.unit * 0.7).at((top_o.center[0], bottom.start[1]))
        elm.Dot(open=True).label("e", loc="right")
        elm.Dot().at(rpi.end)
    return schem.to_svg(d)
