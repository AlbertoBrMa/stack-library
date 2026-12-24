"""Capítulo 23: el filtro paso bajo RC, R de 1 kΩ en serie y C de 100 nF a masa."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

HEIGHT = 3.6


def draw() -> str:
    with schem.drawing() as d:
        elm.Dot(open=True).at((0, 0)).label("ent", loc="left")
        elm.Resistor().right().label("R").label("1 kΩ", loc="bottom")
        mid = elm.Dot()
        elm.Line().right(1.8)
        elm.Dot(open=True).label("sal", loc="right")
        elm.Capacitor().down().length(HEIGHT).at(mid.center).label("C").label(
            "100 nF", loc="bottom",
        )
        elm.Dot()
        elm.Line().left().tox(0)
        elm.Dot(open=True).label("0", loc="left")
    return schem.to_svg(d)
