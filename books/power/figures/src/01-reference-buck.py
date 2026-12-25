"""Capítulo 1: el buck de referencia (MOSFET P arriba, Schottky abajo, filtro LC y carga)."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

TOP = 3.5
X_CIN = 2.0
X_FET = 3.4
SMALL = 12
MU = "\N{MICRO SIGN}"


def draw() -> str:
    with schem.drawing() as d:
        # Entrada: fuente de 12 V y condensador de entrada.
        elm.SourceV().up().at((0, 0)).toy(TOP).label("Vin\n12 V", loc="bottom")
        elm.Line().right().tox(X_CIN)
        cin_top = elm.Dot()
        elm.Capacitor().down().toy(0).label(f"Cin\n22 {MU}F", loc="bottom")
        elm.Line().right().at(cin_top.center).tox(X_FET)
        # MOSFET de canal P: fuente a Vin (izquierda), drenador al nodo sw (derecha).
        q = elm.PFet().theta(90).anchor("source").at((X_FET, TOP))
        elm.Label().at((q.center[0], TOP - 0.55)).label("M1  MIRF9540N", fontsize=SMALL)
        elm.Line().up(0.5).at(q.gate)
        elm.Dot(open=True).label("puerta: 12 V / 0 V a 100 kHz", loc="top", fontsize=SMALL)
        elm.Line().right(1.0).at(q.drain)
        sw = elm.Dot().label("sw", loc="top")
        elm.Inductor().right(d.unit * 1.2).label(f"L  100 {MU}H\nDCR 50 mΩ", loc="top")
        out = elm.Dot().label("sal", loc="top")
        elm.Capacitor().down().toy(0).label(f"Cout\n100 {MU}F\nESR 50 mΩ", loc="bottom")
        elm.Line().right(3.0).at(out.center)
        load = elm.Resistor().down().toy(0).label("carga\n5 Ω", loc="bottom")
        elm.Line().left().at(load.end).tox(0)
        # Diodo Schottky de masa a sw (el cátodo arriba, en sw).
        diode = elm.Schottky().up().at((sw.center[0], 0)).toy(sw.center[1])
        diode.label("D1\nDSS34", loc="top")
        elm.Dot().at(diode.start)
        elm.Dot().at((out.center[0], 0))
        elm.Dot().at((X_CIN, 0))
        elm.Ground().theta(0).at((1.0, 0))
    return schem.to_svg(d)
