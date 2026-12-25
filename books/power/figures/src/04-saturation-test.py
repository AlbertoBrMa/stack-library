"""Capítulo 4: aplicar 12 V a una bobina durante 50 microsegundos para ver si se satura."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

HIGH = 3.0
MU = "\N{MICRO SIGN}"


def draw() -> str:
    with schem.drawing() as d:
        elm.SourceV().up().at((0, 0)).toy(HIGH).label("12 V", loc="bottom")
        elm.Switch().right().label(f"cerrado\n50 {MU}s", loc="top")
        x = elm.Dot().label("x", loc="top")
        elm.Line().right(2.4)
        elm.Inductor().down().toy(0).label(f"L\n100 {MU}H", loc="bottom")
        elm.Line().left().tox(0)
        diode = elm.Schottky().up().at((x.center[0], 0)).toy(HIGH).label("DSS34", loc="bottom")
        elm.Dot().at(diode.start)
        elm.Ground().theta(0).at((1.0, 0))
    return schem.to_svg(d)
