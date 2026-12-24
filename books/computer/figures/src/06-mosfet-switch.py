"""Capítulo 6: el transistor MOSFET visto como un interruptor de tres patas."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem


def draw() -> str:
    with schem.drawing() as d:
        fet = elm.NFet().right().label("nMOS", loc="left")
        elm.Line().up(1).at(fet.drain)
        elm.Dot(open=True).label("drenador", loc="right")
        elm.Line().down(1).at(fet.source)
        elm.Dot(open=True).label("fuente", loc="right")
        elm.Line().right(1.5).at(fet.gate)
        elm.Dot(open=True).label("puerta (control)", loc="right")
    return schem.to_svg(d)
