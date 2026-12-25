"""Capítulo 13: el buck-boost inversor de 12 V a -5 V (bobina a masa, diodo hacia la salida)."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

TOP = 3.5
X_FET = 3.4
MU = "\N{MICRO SIGN}"


def draw() -> str:
    with schem.drawing() as d:
        elm.SourceV().up().at((0, 0)).toy(TOP).label("Vin\n12 V", loc="bottom")
        elm.Line().right().tox(1.8)
        cin = elm.Dot()
        elm.Capacitor().down().toy(0).label(f"Cin\n22 {MU}F", loc="bottom")
        elm.Line().right().at(cin.center).tox(X_FET)
        q = elm.PFet().theta(90).anchor("source").at((X_FET, TOP))
        elm.Label().at((q.center[0], TOP - 0.55)).label("M1  MIRF9540N", fontsize=12)
        elm.Line().up(0.5).at(q.gate)
        elm.Dot(open=True).label("puerta: 12 V / 0 V", loc="top", fontsize=12)
        elm.Line().right(1.0).at(q.drain)
        sw = elm.Dot().label("sw", loc="top")
        elm.Schottky().right(d.unit * 1.6).reverse().label("D1  DSS34", loc="top")
        out = elm.Dot().label("sal (\N{MINUS SIGN}5 V)", loc="top")
        elm.Capacitor().down().toy(0).label(f"Cout\n100 {MU}F", loc="bottom")
        elm.Line().right(2.4).at(out.center)
        load = elm.Resistor().down().toy(0).label("carga\n10 Ω", loc="bottom")
        elm.Line().left().at(load.end).tox(0)
        elm.Inductor().down().at(sw.center).toy(0).label(f"L\n100 {MU}H", loc="bottom")
        elm.Dot().at((out.center[0], 0))
        elm.Dot().at((sw.center[0], 0))
        elm.Dot().at((cin.center[0], 0))
        elm.Ground().theta(0).at((0.9, 0))
    return schem.to_svg(d)
