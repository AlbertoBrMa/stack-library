"""Capítulo 4: el condensador real (capacidad, ESR, ESL y fuga)."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem


def draw() -> str:
    with schem.drawing() as d:
        elm.Dot(open=True).at((0, 0)).label("+", loc="left")
        elm.Line().right(0.8)
        top = elm.Dot()
        elm.Capacitor().right().label("C", loc="top")
        bottom_end = elm.Dot()
        elm.Resistor().right().label("ESR", loc="top")
        elm.Inductor().right().label("ESL", loc="top")
        elm.Line().right(0.8)
        elm.Dot(open=True).label("\N{MINUS SIGN}", loc="right")
        # Resistencia de fuga en paralelo con la capacidad.
        elm.Line().down(1.2).at(top.center)
        elm.Resistor().right().tox(bottom_end.center[0]).label("R fuga", loc="bottom")
        elm.Line().up().toy(0)
    return schem.to_svg(d)
