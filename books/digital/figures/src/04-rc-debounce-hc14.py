"""Capítulo 4, en la mesa: pulsador con antirrebote RC y un inversor Schmitt del 74HC14."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
import schemdraw.logic as logic
from figures import schem

SMALL = 12


def draw() -> str:
    with schem.drawing() as d:
        elm.Vdd().theta(0).label("+5 V")
        elm.Resistor().down().length(2).label("10 kΩ", loc="bottom", fontsize=SMALL)
        node = elm.Dot()
        elm.Button().down().length(1.8).label("pulsador", loc="top", fontsize=SMALL)
        elm.Ground().theta(0)
        elm.Line().right(2).at(node.center)
        cap_top = elm.Dot()
        elm.Capacitor().down().length(1.8).label("1 \u00b5F", loc="bottom", fontsize=SMALL)
        elm.Ground().theta(0)
        elm.Line().right(2.4).at(cap_top.center).label("pin 1 (1A)", loc="top", fontsize=SMALL)
        gate = logic.SchmittNot().right().label("74HC14", loc="bottom", fontsize=SMALL)
        elm.Line().right(2.4).at(gate.out).label("pin 2 (1Y)", loc="top", fontsize=SMALL)
        elm.Dot(open=True).label("CLK del 74HC161", loc="right")
    return schem.to_svg(d)
