"""Capítulo 13: el boost de 5 V a 12 V (bobina a la entrada, MOSFET N a masa, diodo a la salida)."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

TOP = 3.5
MU = "\N{MICRO SIGN}"


def draw() -> str:
    with schem.drawing() as d:
        elm.SourceV().up().at((0, 0)).toy(TOP).label("Vin\n5 V", loc="bottom")
        elm.Line().right(1.6)
        cin = elm.Dot()
        elm.Capacitor().down().toy(0).label(f"Cin\n22 {MU}F", loc="bottom")
        elm.Inductor().right(d.unit * 1.5).at(cin.center).label(
            f"L  100 {MU}H\nDCR 50 mΩ", loc="top"
        )
        sw = elm.Dot().label("sw", loc="top")
        elm.Schottky().right(d.unit * 1.1).label("D1  DSS34", loc="top")
        out = elm.Dot().label("sal", loc="top")
        elm.Capacitor().down().toy(0).label(f"Cout\n100 {MU}F\nESR 50 mΩ", loc="bottom")
        elm.Line().right(2.6).at(out.center)
        load = elm.Resistor().down().toy(0).label("carga\n48 Ω", loc="bottom")
        elm.Line().left().at(load.end).tox(0)
        elm.Line().down(0.6).at(sw.center)
        q = elm.NFet().right().reverse().anchor("drain")
        elm.Line().down().at(q.source).toy(0)
        elm.Dot()
        elm.Line().left(0.9).at(q.gate)
        elm.Dot(open=True).label("puerta 0 / 5 V", loc="top", fontsize=12)
        elm.Label().at((q.center[0] + 0.9, q.center[1])).label(
            "M1\nMIRLZ44N", fontsize=12, halign="left"
        )
        elm.Dot().at((out.center[0], 0))
        elm.Dot().at((cin.center[0], 0))
        elm.Ground().theta(0).at((0.8, 0))
    return schem.to_svg(d)
