"""Capítulo 18: el modelo promediado del buck, con fuentes controladas."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

TOP = 3.5
X_I = 2.0
X_V = 5.0
MU = "\N{MICRO SIGN}"


def draw() -> str:
    with schem.drawing() as d:
        elm.SourceV().up().at((0, 0)).toy(TOP)
        elm.Label().at((-0.9, TOP / 2)).label("Vin\n12 V")
        elm.Line().right().tox(X_I)
        elm.Dot()
        ci = elm.SourceControlledI().down().toy(0).color(schem.BLUE_LINE)
        ci.label("d·i_L", loc="bottom")
        cv = elm.SourceControlledV().up().at((X_V, 0)).toy(TOP).color(schem.BLUE_LINE)
        cv.label("d·Vin", loc="bottom")
        elm.Dot().label("sw", loc="top")
        elm.Line().right(0.6)
        elm.Inductor().right().label(f"L  100 {MU}H", loc="top")
        elm.Resistor().right().label("DCR  50 mΩ", loc="top")
        out = elm.Dot().label("out", loc="top")
        elm.Capacitor().down().length(1.75).label(f"C\n100 {MU}F", loc="bottom")
        elm.Resistor().down().toy(0).label("ESR\n50 mΩ", loc="bottom")
        elm.Line().right(2.2).at(out.center)
        load = elm.Resistor().down().toy(0).label("R\n5 Ω", loc="bottom")
        elm.Line().left().at(load.end).tox(0)
        for x in (X_I, X_V, out.center[0]):
            elm.Dot().at((x, 0))
        elm.Ground().theta(0).at((3.5, 0))
    return schem.to_svg(d)
