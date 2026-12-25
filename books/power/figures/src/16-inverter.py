"""Capítulo 16: el inversor de condensadores conmutados (cuatro interruptores, C1 y C2)."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

TOP, MID, LOW = 4.0, 0.6, -2.2
X_P, X_OUT, X_LOAD, X_S3 = 3.6, 7.0, 8.8, 10.4
MU = "\N{MICRO SIGN}"
SMALL = 12


def draw() -> str:
    with schem.drawing() as d:
        elm.SourceV().up().at((0, LOW)).toy(TOP).label("Vin\n5 V", loc="bottom")
        elm.Switch().right().tox(X_P).label("S1  φ1", loc="top")
        p = elm.Dot().label("p", loc="left")
        elm.Capacitor().down().toy(MID).label(f"C1\n10 {MU}F", loc="bottom")
        n = elm.Dot().label("n", loc="left")
        elm.Switch().down().toy(LOW).label("S2  φ1", loc="bottom")
        elm.Switch().right().at(n.center).tox(X_OUT).label("S4  φ2", loc="top")
        out = elm.Dot().label("sal ≈ \N{MINUS SIGN}Vin", loc="top")
        elm.Capacitor().down().toy(LOW).label(f"C2\n10 {MU}F", loc="bottom")
        elm.Line().right().at(out.center).tox(X_LOAD)
        elm.Resistor().down().toy(LOW).label("carga", loc="bottom")
        elm.Line().up(1.0).at(p.center)
        elm.Line().right().tox(X_S3)
        elm.Switch().down().toy(LOW).label("S3  φ2", loc="bottom")
        elm.Line().left().tox(0)
        for x in (X_P, X_OUT, X_LOAD):
            elm.Dot().at((x, LOW))
        elm.Ground().theta(0).at((1.5, LOW))
        note = "φ1: S1 y S2 cargan C1 a Vin.   φ2: S3 y S4 lo ponen al revés sobre C2."
        elm.Label().at((X_S3 / 2, LOW - 1.2)).label(note, fontsize=SMALL, color=schem.GRAY)
    return schem.to_svg(d)
