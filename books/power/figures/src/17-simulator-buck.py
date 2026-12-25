"""Capítulo 17: el buck que integra el simulador, con sus dos variables de estado (iL y vC)."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

TOP = 4.4
MU = "\N{MICRO SIGN}"
SMALL = 12


def draw() -> str:
    with schem.drawing() as d:
        elm.SourceV().up().at((0, 0)).toy(TOP).label("Vin\n12 V", loc="bottom")
        elm.Switch(action="close").right(d.unit * 1.0).label("S  (Ron 10 mΩ)", loc="top")
        sw = elm.Dot().label("sw", loc="top")
        elm.Inductor().right(d.unit * 0.9).label(f"L  100 {MU}H", loc="top")
        elm.Resistor().right(d.unit * 0.8).label("DCR\n50 mΩ", loc="top")
        out = elm.Dot().label("vsal", loc="top")
        elm.Line().down(0.6)
        elm.Resistor().down(d.unit * 0.7).label("ESR\n50 mΩ", loc="bottom")
        cap = elm.Capacitor().down().toy(0).label(f"C\n100 {MU}F", loc="bottom")
        elm.Line().right(2.6).at(out.center)
        load = elm.Resistor().down().toy(0).label("R\n5 Ω", loc="bottom")
        elm.Line().left().at(load.end).tox(0)
        diode = elm.Schottky().up().at((sw.center[0], 0)).toy(TOP).label("D\nDSS34", loc="bottom")
        elm.Dot().at(diode.start)
        elm.Dot().at((cap.end[0], 0))
        elm.Ground().theta(0).at((1.0, 0))
        mid_l = sw.center[0] + d.unit * 0.45
        elm.Line().right(0.9).at((mid_l - 0.45, TOP - 0.55)).color(schem.BLUE_LINE)
        elm.Arrow().right(0.01).at((mid_l + 0.45, TOP - 0.55)).color(schem.BLUE_LINE)
        elm.Label().at((mid_l, TOP - 0.95)).label("iL", fontsize=14, color=schem.BLUE_LINE)
        elm.Label().at((cap.center[0] - 1.2, cap.center[1])).label(
            "vC", fontsize=14, color=schem.BLUE_LINE
        )
    return schem.to_svg(d)
