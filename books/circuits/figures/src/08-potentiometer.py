"""Capítulo 8: el potenciómetro como divisor (tres terminales) y como resistencia variable."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem


def draw() -> str:
    with schem.drawing() as d:
        elm.Dot(open=True).at((0, 0)).label("V", loc="left")
        elm.Line().right(0.6)
        pot = elm.Potentiometer().right().flip()
        elm.Line().right(0.6)
        elm.Dot(open=True).label("0", loc="right")
        elm.Line().down(0.6).at(pot.tap)
        elm.Dot(open=True).label("Vout", loc="bottom")
        elm.Label().at((2.1, 1.6)).label("como divisor")
        elm.Dot(open=True).at((7.5, 0))
        elm.Line().right(0.6)
        rheo = elm.Potentiometer().right().flip()
        elm.Line().down(0.6).at(rheo.tap)
        elm.Dot(open=True)
        elm.Label().at((9.6, 1.6)).label("como resistencia variable")
    return schem.to_svg(d)
