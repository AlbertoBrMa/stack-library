"""Capítulo 6: dos LED en paralelo, cada uno con su resistencia de 680 Ω."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

BRANCH = 1.8


def draw() -> str:
    with schem.drawing() as d:
        elm.Dot(open=True).at((0, 0)).label("+", loc="left")
        elm.Line().right(1)
        left = elm.Dot()
        elm.Resistor().right().label("680 Ω")
        elm.LED().right()
        right = elm.Dot()
        elm.Line().right(1)
        elm.Ground().theta(0).label("masa", loc="right")
        elm.Line().down(BRANCH).at(left.center)
        elm.Resistor().right().label("680 Ω", loc="bottom")
        elm.LED().right()
        elm.Line().up(BRANCH).to(right.center)
    return schem.to_svg(d)
