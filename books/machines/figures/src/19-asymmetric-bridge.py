"""Capítulo 19: una fase de un semipuente asimétrico (dos interruptores y dos diodos)."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

SMALL = 12
TOP, MID, BOTTOM = 9.0, 4.5, 0.0
LEFT, RIGHT = 0.0, 5.0


def draw() -> str:
    with schem.drawing() as d:
        elm.Line().right().at((LEFT - 1.5, TOP)).tox(RIGHT + 0.6)
        elm.Label().at((LEFT - 1.7, TOP)).label("+V", halign="right")
        elm.Line().right().at((LEFT - 1.5, BOTTOM)).tox(RIGHT + 0.6)
        elm.Ground().theta(0).at((LEFT - 1.5, BOTTOM))
        elm.Switch().down().at((LEFT, TOP)).toy(MID)
        elm.Dot().at((LEFT, MID))
        elm.Diode().up().at((LEFT, BOTTOM)).toy(MID)
        elm.Inductor2(loops=4).right().at((LEFT, MID)).tox(RIGHT).label("fase")
        elm.Dot().at((RIGHT, MID))
        elm.Diode().up().at((RIGHT, MID)).toy(TOP)
        elm.Switch().down().at((RIGHT, MID)).toy(BOTTOM)
        for name, y in (("S1", (TOP + MID) / 2), ("D2", MID / 2)):
            elm.Label().at((LEFT - 0.5, y)).label(name, halign="right")
        for name, y in (("D1", (TOP + MID) / 2), ("S2", MID / 2)):
            elm.Label().at((RIGHT + 0.5, y)).label(name, halign="left")
        elm.Label().at((RIGHT + 2.2, MID)).label(
            "S1 y S2 cerrados: +V en la fase\n"
            "uno solo cerrado: casi 0 V\n"
            "los dos abiertos: la corriente\n"
            "vuelve al bus por D1 y D2: \N{MINUS SIGN}V",
            fontsize=SMALL, color=schem.GRAY, halign="left",
        )
    return schem.to_svg(d)
