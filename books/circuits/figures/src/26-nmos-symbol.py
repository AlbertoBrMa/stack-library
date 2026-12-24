"""Capítulo 26: el símbolo del MOSFET de canal N, con drenador, puerta y fuente."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

SMALL = 12


def draw() -> str:
    with schem.drawing() as d:
        q = elm.AnalogNFet(bulk=True).reverse().at((0, 0))
        elm.Line().up(0.8).at(q.drain)
        elm.Label().label("drenador (D)", loc="top")
        elm.Line().down(0.8).at(q.source)
        elm.Label().label("fuente (S)", loc="bottom")
        elm.Line().left(1).at(q.gate)
        elm.Label().label("puerta (G)", loc="left", halign="right")
        elm.Label().at((q.source.x + 0.6, q.center.y)).label(
            "canal N", halign="left", fontsize=SMALL, color=schem.GRAY,
        )
    return schem.to_svg(d)
