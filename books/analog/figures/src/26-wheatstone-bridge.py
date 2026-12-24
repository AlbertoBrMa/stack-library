"""Capítulo 26: el puente de Wheatstone completo, con dos galgas estiradas y dos comprimidas."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

MINUS = "\N{MINUS SIGN}"
SHRUNK = f"R(1 {MINUS} x)"
STRETCHED = "R(1 + x)"
ARM = 2.4
SPACING = 4.0


def draw() -> str:
    with schem.drawing() as d:
        elm.Vdd().theta(0).label("Vexc")
        elm.Line().down(0.6)
        top = elm.Dot()
        elm.Line().left(SPACING / 2).at(top.center)
        elm.Resistor().down().length(ARM).label(SHRUNK, loc="top")
        outp = elm.Dot()
        elm.Resistor().down().length(ARM).label(STRETCHED, loc="top")
        left_bottom = elm.Line().right(SPACING / 2)
        elm.Line().right(SPACING / 2).at(top.center)
        elm.Resistor().down().length(ARM).label(STRETCHED, loc="bottom")
        outn = elm.Dot()
        elm.Resistor().down().length(ARM).label(SHRUNK, loc="bottom")
        elm.Line().left(SPACING / 2)
        elm.Dot().at(left_bottom.end)
        elm.Line().down(0.6).at(left_bottom.end)
        elm.Ground().theta(0)
        elm.Line().left(1.6).at(outp.center)
        elm.Dot(open=True).label("outp", loc="left")
        elm.Line().right(1.6).at(outn.center)
        elm.Dot(open=True).label("outn", loc="right")
    return schem.to_svg(d)
