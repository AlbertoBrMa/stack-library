"""Capítulo 24: escalar y desplazar una señal bipolar con tres resistencias y un seguidor."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

SMALL = 12


def draw() -> str:
    with schem.drawing() as d:
        op = elm.Opamp(leads=True).right()
        elm.Line().left(1.8).at(op.in2)
        a = elm.Dot().label("Va", loc="bottom", ofst=(0.35, 0), fontsize=SMALL)
        elm.Resistor().left().length(2.4).label("R1")
        elm.Dot(open=True).label("vin", loc="left")
        elm.Resistor().up().length(2.6).at(a.center).label("R2", loc="top")
        elm.Vdd().theta(0).label("5 V")
        elm.Resistor().down().length(2.2).at(a.center).label("R3", loc="top")
        elm.Ground().theta(0)
        elm.Line().right(0.6).at(op.out)
        out = elm.Dot()
        elm.Line().right(0.8)
        elm.Dot(open=True).label("al ADC", loc="right")
        elm.Line().left(0.6).at(op.in1)
        elm.Line().up(1.1)
        elm.Line().right().tox(out.center)
        elm.Line().down().toy(out.center)
    return schem.to_svg(d)
