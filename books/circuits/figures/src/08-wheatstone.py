"""Capítulo 8: el puente de Wheatstone, dos divisores en paralelo y la salida entre A y B."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

HALF = 3
WIDTH = 5


def draw() -> str:
    with schem.drawing() as d:
        top = elm.Dot().at((WIDTH / 2, 0)).label("V", loc="top")
        elm.Line().left(WIDTH / 2)
        elm.Resistor().down().length(HALF).label("R1")
        a = elm.Dot()
        elm.Resistor().down().length(HALF).label("R2")
        elm.Line().right(WIDTH / 2)
        elm.Dot()
        elm.Ground().theta(0)
        elm.Line().right(WIDTH / 2).at(top.center)
        elm.Resistor().down().length(HALF).label("R3", loc="bottom")
        b = elm.Dot()
        elm.Resistor().down().length(HALF).label("R4\n(sensor)", loc="bottom")
        elm.Line().left(WIDTH / 2)
        elm.Line().right(1.2).at(a.center)
        elm.Dot(open=True).label("A", loc="top")
        elm.Line().left(1.2).at(b.center)
        elm.Dot(open=True).label("B", loc="top")
        output = "salida: V_A \N{MINUS SIGN} V_B"
        elm.Label().at((WIDTH / 2, -HALF - 0.45)).label(output, fontsize=12)
    return schem.to_svg(d)
