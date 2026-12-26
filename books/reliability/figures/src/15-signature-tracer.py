"""Capítulo 15: el trazador de firmas con un generador y el osciloscopio en modo XY."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

OHM = "\N{OHM SIGN}"


def draw() -> str:
    with schem.drawing() as d:
        d.config(unit=2.5)
        gen = elm.SourceSin().up()
        elm.Label().at((gen.center[0] - 0.7, gen.center[1])).label(
            "generador\n10 V de pico\n100 Hz", loc="left", halign="right")
        elm.Line().right(0.8)
        elm.Resistor().right().label(f"Rs\n1 k{OHM}", loc="top")
        a = elm.Dot().label("A", loc="top")
        elm.Line().right(1.2)
        elm.Dot(open=True).label("canal X", loc="right", color=schem.BLUE_LINE)
        dut = elm.RBox().down().at(a.center).label("DUT", loc="bottom", ofst=0.1)
        k = elm.Dot().label("K", loc="left")
        elm.Line().right(1.2).at(k.center)
        elm.Dot(open=True).label("canal Y\n10 mV/mA", loc="right", color=schem.BLUE_LINE)
        elm.Resistor().down().at(k.center).label(f"Rm\n10 {OHM}", loc="bottom")
        bottom = elm.Line().left().tox(gen.start)
        elm.Line().up().toy(gen.start)
        elm.Ground().theta(0).at(bottom.center)
        del dut
    return schem.to_svg(d)
