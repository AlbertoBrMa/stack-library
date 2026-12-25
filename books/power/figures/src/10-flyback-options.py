"""Capítulo 10: tres formas de cortar la corriente del bobinado (avalancha, diodo, diodo y TVS)."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

SMALL = 12
TOP = 7.0
Y_D = 3.0
X_MOTOR = 2.0
X_DIODE = 6.0
X_TVS = 9.0


def draw() -> str:
    with schem.drawing() as d:
        elm.Vdd().theta(0).at((X_MOTOR, TOP)).label("Vin  12 V")
        elm.Line().right().at((X_MOTOR, TOP)).tox(X_TVS)
        elm.Motor().down().at((X_MOTOR, TOP)).toy(Y_D).label("M", loc="bottom")
        drain = elm.Dot().at((X_MOTOR, Y_D)).label("d", loc="left")
        elm.Line().right().at(drain.center).tox(X_TVS)
        d1 = elm.Schottky().up().at((X_DIODE, Y_D)).toy(TOP)
        d1.label("D1\nDSS34", loc="bottom", fontsize=SMALL)
        elm.Dot().at((X_DIODE, Y_D))
        elm.Dot().at((X_DIODE, TOP))
        d2 = elm.Schottky().up().at((X_TVS, Y_D)).length(2.0)
        d2.label("D1", loc="bottom", fontsize=SMALL)
        tvs = elm.Zener().down().at((X_TVS, TOP)).toy(d2.end[1])
        tvs.label("Dz\nDSMAJ15A", loc="top", fontsize=SMALL)
        m1 = elm.NFet().right().reverse().anchor("drain").at(drain.center)
        elm.Label().at((m1.drain[0] + 0.35, m1.gate[1])).label("M1\nMIRLZ44N", halign="left")
        elm.Line().down(0.6).at(m1.source)
        elm.Ground().theta(0)
        elm.Line().left(0.8).at(m1.gate)
        elm.Dot(open=True).label("0 → 5 V", loc="left")
        for x, text in ((X_DIODE, "con diodo"), (X_TVS, "diodo y TVS")):
            elm.Label().at((x, Y_D - 0.7)).label(text, fontsize=SMALL, color=schem.GRAY)
        elm.Label().at((X_MOTOR - 1.0, 5.0)).label(
            "sin nada:\nsolo la avalancha\nde M1", fontsize=SMALL, color=schem.GRAY, halign="right"
        )
    return schem.to_svg(d)
