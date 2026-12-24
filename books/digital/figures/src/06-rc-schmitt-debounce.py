"""Capítulo 6: el antirrebote en hardware, un RC seguido de un inversor Schmitt 74HC14."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
import schemdraw.logic as logic
from figures import schem
from schemdraw.util import Point

SMALL = 12


def draw() -> str:
    with schem.drawing() as d:
        elm.Vdd().theta(0).label("+5 V")
        elm.Line().down(0.5)
        elm.Resistor().right().length(2.6).label(["R1", "10 kΩ"], fontsize=SMALL)
        a = elm.Dot().label("a", loc="top", ofst=(0, 0.1))
        elm.Resistor().right().length(2.6).label(["R2", "10 kΩ"], fontsize=SMALL)
        c = elm.Dot().label("c", loc="top", ofst=(0, 0.1))
        elm.Line().right(1.2)
        gate = logic.SchmittNot().right().label("74HC14", loc="bottom", fontsize=SMALL)
        elm.Line().right(0.8).at(gate.out)
        out = elm.Dot(open=True)
        elm.Label().at(out.center + Point((0.25, 0))).label("salida", loc="right")
        elm.Button().down().at(a.center).length(2.2).label("pulsador", loc="bottom", fontsize=SMALL)
        elm.Ground().theta(0)
        elm.Capacitor().down().at(c.center).length(2.2).label(
            ["C", "1 \N{MICRO SIGN}F"], loc="bottom", fontsize=SMALL,
        )
        elm.Ground().theta(0)
    return schem.to_svg(d)
