"""Capítulo 9: el modelo del motor de continua, con la parte mecánica como circuito."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

SMALL = 12
TOP = 4.0
X_MECH = 9.0
MU = "\N{MICRO SIGN}"
OMEGA = "\N{GREEK SMALL LETTER OMEGA}"


def draw() -> str:
    with schem.drawing() as d:
        a = elm.Dot(open=True).at((0, TOP)).label("a", loc="left")
        elm.Resistor().right().at(a.center).label("R  4,33 Ω", loc="top")
        elm.Inductor().right().label("L  2,34 mH", loc="top")
        elm.Line().right(0.5)
        elm.SourceControlledV().down().reverse().toy(0).label(f"E = k·{OMEGA}", loc="top")
        elm.Line().left().tox(0)
        elm.Dot(open=True).label("b", loc="left")
        elm.Label().at((3.0, -0.8)).label("parte eléctrica", fontsize=SMALL, color=schem.GRAY)
        # Parte mecánica: la velocidad es la tensión del nudo w.
        t = elm.SourceControlledI().up().at((X_MECH, 0)).toy(TOP).label("par\nk·i", loc="bottom")
        w = elm.Dot().at(t.end).label(f"w ({OMEGA}, rad/s)", loc="top")
        elm.Line().right(2.4).at(w.center)
        cj = elm.Capacitor().down().toy(0)
        cj.label(f"J\n1,6 {MU}F", loc="bottom")
        elm.Line().right(2.2).at((cj.start[0], TOP))
        load = elm.Resistor().down().toy(0)
        load.label("fricción\ny carga", loc="bottom")
        elm.Line().left().at(load.end).tox(X_MECH)
        elm.Ground().theta(0).at((X_MECH + 1.0, 0))
        elm.Label().at((X_MECH + 2.2, -0.8)).label(
            "parte mecánica", fontsize=SMALL, color=schem.GRAY
        )
    return schem.to_svg(d)
