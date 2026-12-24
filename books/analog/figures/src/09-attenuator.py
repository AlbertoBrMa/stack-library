"""Capítulo 9: el atenuador 1:100 entre el generador y la entrada del amplificador."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem


def draw() -> str:
    with schem.drawing() as d:
        gen = elm.SourceSin().up().label("generador\n1 Vpp, 1 kHz", loc="top")
        elm.Resistor().right().label("Ra\n10 kΩ")
        node = elm.Dot().label("in", loc="top")
        elm.Capacitor().right().label("Cin\n10 \N{MICRO SIGN}F")
        elm.Dot(open=True).label("b (amplificador)", loc="right")
        rb = elm.Resistor().down().at(node.center).label("Rb\n100 Ω", loc="bottom")
        elm.Dot()
        elm.Line().left().tox(gen.start)
        elm.Line().right(d.unit).at(rb.end)
        elm.Dot(open=True).label("masa", loc="right")
        elm.Ground().theta(0).at(gen.start)
    return schem.to_svg(d)
