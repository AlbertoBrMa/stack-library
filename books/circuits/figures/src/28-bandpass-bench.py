"""Capítulo 28: el paso banda de mesa, paso alto C1 y R1 seguido de paso bajo R2 y C2."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

HEIGHT = 3.6


def draw() -> str:
    with schem.drawing() as d:
        elm.Dot(open=True).at((0, 0)).label("ent", loc="left")
        elm.Capacitor().right().label("C1").label("1 \N{MICRO SIGN}F", loc="bottom")
        a = elm.Dot().label("a", loc="top")
        elm.Resistor().right().label("R2").label("10 kΩ", loc="bottom")
        out = elm.Dot()
        elm.Line().right(1.2)
        elm.Dot(open=True).label("sal", loc="right")
        elm.Capacitor().down().length(HEIGHT).at(out.center).label("C2\n1 nF", loc="bottom")
        elm.Line().left().tox(a.center)
        elm.Dot()
        elm.Line().left().tox(0)
        elm.Dot(open=True).label("0 V", loc="left")
        elm.Resistor().down().length(HEIGHT).at(a.center).label("R1\n1 kΩ")
    return schem.to_svg(d)
