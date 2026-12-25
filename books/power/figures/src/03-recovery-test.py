"""Capítulo 3: el banco de la recuperación inversa (fuente de +5,5 V a -12 V, 5 Ω y el diodo)."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

MINUS = "\N{MINUS SIGN}"

HIGH = 3.0


def draw() -> str:
    with schem.drawing() as d:
        elm.SourceSquare().up().at((0, 0)).toy(HIGH).label(f"+5,5 V → {MINUS}12 V", loc="bottom")
        elm.Resistor().right().label("R  5 Ω", loc="top")
        elm.Dot().label("k", loc="top")
        elm.Line().right(1.0)
        elm.Diode().down().toy(0).label("diodo\nen prueba", loc="bottom")
        elm.Line().left().tox(0)
        elm.Ground().theta(0).at((1.5, 0))
    return schem.to_svg(d)
