"""Capítulo 23: el paso banda de dos etapas, paso bajo R1 y C1 de 10 nF y paso alto C2 y R2."""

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
        elm.Capacitor().right().label("C2")
        out = elm.Dot()
        elm.Line().right(1.2)
        elm.Dot(open=True).label("sal", loc="right")
        elm.Resistor().down().length(HEIGHT).at(out.center).label("R2", loc="bottom")
        elm.Line().left().tox(a.center)
        elm.Dot()
        elm.Line().left().tox(0)
        elm.Dot(open=True).label("0", loc="left")
        elm.Capacitor().down().length(HEIGHT).at(a.center).label("C1").label(
            "10 nF", loc="bottom",
        )
    return schem.to_svg(d)
