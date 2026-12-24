"""Capítulo 25: la práctica de la curva del LED, +9 V, una resistencia R y el LED."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem


def draw() -> str:
    with schem.drawing() as d:
        elm.Vdd().theta(0).at((0, 0)).label("+9 V")
        elm.Resistor().down().length(3).at((0, 0)).label("R")
        elm.LED().down().length(3).label("LED\n(ánodo arriba:\nla pata larga)")
        elm.Ground().theta(0).label("0 V", loc="right")
    return schem.to_svg(d)
