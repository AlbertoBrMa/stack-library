"""Capítulo 14: el antirrebote RC, pull-up R1 de 10 kΩ, C1 y el pulsador con R2 de 100 Ω."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem


def draw() -> str:
    with schem.drawing() as d:
        elm.Vdd().theta(0).at((0, 0)).label("5 V")
        elm.Resistor().down().length(3.6).at((0, 0)).label("R1").label("10 kΩ", loc="bottom")
        out = elm.Dot()
        elm.Resistor().down().length(2.7).label("R2", loc="bottom").label("100 Ω")
        elm.Button().down().length(2.7).label("pulsador", loc="bottom")
        corner = elm.Dot()
        elm.Ground().theta(0).label("0 V", loc="left")
        elm.Line().right(d.unit * 0.8).at(out.center)
        cap = elm.Dot()
        elm.Capacitor().down().toy(corner.center).label("C1").label(
            "1 \N{MICRO SIGN}F", loc="bottom",
        )
        elm.Line().left().tox(corner.center)
        elm.Line().right(d.unit * 0.8).at(cap.center)
        elm.Dot(open=True).label("salida (al microcontrolador)", loc="right")
    return schem.to_svg(d)
