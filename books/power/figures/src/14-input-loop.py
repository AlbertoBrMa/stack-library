"""Capítulo 14: la entrada del buck, con la inductancia del cable y el condensador de entrada."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

TOP = 3.0
MU = "\N{MICRO SIGN}"


def draw() -> str:
    with schem.drawing() as d:
        elm.SourceV().up().at((0, 0)).toy(TOP).label("fuente\n12 V", loc="bottom")
        elm.Inductor().right(d.unit * 1.0).label(f"Lcable\n1 {MU}H", loc="top")
        elm.Resistor().right(d.unit * 0.9).label("Rcable\n50 mΩ", loc="top")
        vin = elm.Dot().label("vin", loc="top")
        elm.Capacitor().down().toy(0).label(
            f"Cin  22 {MU}F\n(9,2 {MU}F a 12 V)\nESR 5 mΩ", loc="bottom"
        )
        elm.Line().right(4.2).at(vin.center)
        x0 = vin.center[0] + 4.2
        elm.Rect(corner1=(x0, TOP + 0.5), corner2=(x0 + 3.8, -0.5)).at((0, 0))
        elm.Label().at((x0 + 1.9, TOP / 2)).label(
            "resto del buck\n(MOSFET, diodo,\nbobina, salida)"
        )
        elm.Line().left().at((x0, 0)).tox(0)
        elm.Dot().at((vin.center[0], 0))
        elm.Ground().theta(0).at((1.0, 0))
        elm.Label().at((x0 - 1.4, TOP + 0.35)).label(
            "pulsos de 1 A", fontsize=12, color=schem.BLUE_LINE
        )
        elm.Label().at((d.unit * 1.45, TOP - 0.45)).label(
            "media: 0,43 A", fontsize=12, color=schem.GRAY
        )
    return schem.to_svg(d)
