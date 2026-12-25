"""Capítulo 4: medir la ESR con el generador (50 Ω de salida) y el osciloscopio."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

HIGH = 3.0
SMALL = 12
MU = "\N{MICRO SIGN}"


def draw() -> str:
    with schem.drawing() as d:
        elm.SourceSin().up().at((0, 0)).toy(HIGH).label("generador\n10 Vpp", loc="bottom")
        elm.Resistor().right().label("Rg  50 Ω", loc="top")
        node = elm.Dot().label("c", loc="top")
        elm.Line().right(1.2)
        elm.Capacitor(polar=True).down().toy(0).label(f"100 {MU}F\nen prueba", loc="bottom")
        elm.Line().left().tox(0)
        elm.Line().right(3.2).at(node.center)
        elm.Dot(open=True).label("osciloscopio\ncanal 1", loc="right")
        elm.Ground().theta(0).at((1.0, 0))
    return schem.to_svg(d)
