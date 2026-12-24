"""Capítulo 22: el circuito del análisis nodal en alterna (R1, C1, L1 y R2; nodos a y b)."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

HEIGHT = 3.6


def draw() -> str:
    with schem.drawing() as d:
        elm.Dot(open=True).at((0, 0)).label("ent", loc="left")
        elm.Resistor().right().label("R1").label("1 kΩ", loc="bottom")
        a = elm.Dot().label("a", loc="top")
        elm.Inductor().right().label("L1").label("10 mH", loc="bottom")
        elm.Dot().label("b", loc="top")
        elm.Resistor().down().length(HEIGHT).label("R2\n470 Ω", loc="bottom")
        elm.Line().left().tox(a.center)
        elm.Dot()
        elm.Line().left().tox(0)
        elm.Dot(open=True).label("0", loc="left")
        elm.Capacitor().down().length(HEIGHT).at(a.center).label("C1\n100 nF")
    return schem.to_svg(d)
