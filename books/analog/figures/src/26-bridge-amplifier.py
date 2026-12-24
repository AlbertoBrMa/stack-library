"""Capítulo 26: el amplificador de instrumentación del puente (ganancia 779 sobre 0,495 V)."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import analog_b_ina, schem
from schemdraw.util import Point


def draw() -> str:
    with schem.drawing() as d:
        ina = analog_b_ina.instrumentation_amp(Point((0, 0)), "sal", filtered=False)
        elm.Line().left(1).at(ina.outn)
        elm.Dot(open=True).label("outn", loc="left")
        elm.Line().left(1).at(ina.outp)
        elm.Dot(open=True).label("outp", loc="left")
        analog_b_ina.reference(Point((-3.0, -8.6)), filtered=False)
    return schem.to_svg(d)
