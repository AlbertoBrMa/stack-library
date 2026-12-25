"""Capítulo 7: la prueba con carga inductiva fijada (fuente de corriente, Schottky y MIRLZ44N)."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

TOP = 6.0
X_SUPPLY = -5.0
X_LOAD = 3.0
X_DIODE = 6.5
SMALL = 12


def draw() -> str:
    with schem.drawing() as d:
        elm.SourceV().up().at((X_SUPPLY, 0)).toy(TOP).label("Vdd\n12 V", loc="top")
        elm.Line().right().tox(X_DIODE)
        elm.Dot().at((X_LOAD, TOP))
        load = elm.SourceI().down().length(2.5).at((X_LOAD, TOP))
        load.label("IL  2 A\n(la bobina)", loc="bottom")
        drain = elm.Dot().at(load.end).label("D", loc="left", ofst=(-0.1, 0.1))
        diode = elm.Schottky().up().at((X_DIODE, drain.center[1])).toy(TOP)
        diode.label("DL\nDSS34", loc="bottom")
        elm.Line().left().at((X_DIODE, drain.center[1])).tox(X_LOAD)
        m1 = elm.NFet().right().reverse().anchor("drain").at(drain.center)
        elm.Label().at((m1.drain[0] + 0.4, m1.gate[1])).label("M1\nMIRLZ44N", halign="left")
        elm.Line().down().at(m1.source).toy(0)
        elm.Line().left().tox(X_SUPPLY)
        elm.Ground().theta(0).at((0, 0))
        elm.Line().left(0.5).at(m1.gate)
        elm.Dot().label("G", loc="top")
        elm.Resistor().left(d.unit * 0.7).label("Rg", loc="top")
        src = elm.Dot(open=True).label("0 → 5 V", loc="left")
        elm.Label().at((src.center[0] - 1.5, src.center[1] - 1.0)).label(
            "o bien Ig = 1 mA hacia G", fontsize=SMALL, halign="left"
        )
    return schem.to_svg(d)
