"""Capítulo 23: el RLC serie de la resonancia, L1 de 10 mH, C1 de 100 nF y R1 de 10 Ω a masa."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

HEIGHT = 3.6


def draw() -> str:
    with schem.drawing() as d:
        elm.Dot(open=True).at((0, 0)).label("ent", loc="left")
        elm.Inductor().right().label("L1").label("10 mH", loc="bottom")
        elm.Dot().label("a", loc="top")
        elm.Capacitor().right().label("C1").label("100 nF", loc="bottom")
        elm.Dot().label("b", loc="right")
        elm.Resistor().down().length(HEIGHT).label("R1", loc="bottom").label("10 Ω")
        elm.Line().left().tox(0)
        elm.Dot(open=True).label("0", loc="left")
    return schem.to_svg(d)
