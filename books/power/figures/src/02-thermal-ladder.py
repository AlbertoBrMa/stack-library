"""Capítulo 2: el circuito térmico (potencia como corriente, temperaturas como tensiones)."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

HIGH = 3.0
SMALL = 12


def draw() -> str:
    with schem.drawing() as d:
        src = elm.SourceI().up().at((0, 0)).toy(HIGH).label("P\n(vatios)", loc="bottom")
        tj = elm.Dot().at(src.end).label("Tj", loc="top")
        elm.Resistor().right().at(tj.center).label("RθJC", loc="top")
        tc = elm.Dot().label("Tc", loc="top")
        elm.Resistor().right().label("RθCS", loc="top")
        ts = elm.Dot().label("Ts", loc="top")
        elm.Resistor().right().label("RθSA", loc="top")
        ta = elm.Dot().label("Ta", loc="top")
        elm.Line().right(1.0)
        corner = elm.Dot(radius=0)
        amb = elm.SourceV().up().at((corner.center[0], 0)).toy(HIGH)
        amb.label("Ta\n(ambiente)", loc="bottom")
        elm.Line().left().at((corner.center[0], 0)).tox(0)
        elm.Ground().theta(0).at((corner.center[0] / 2, 0))
        elm.Label().at((corner.center[0] / 2 + 1.2, -0.5)).label("0 °C", fontsize=SMALL)
        elm.Label().at((tj.center[0] + 1.5, HIGH - 0.75)).label("unión → cápsula", fontsize=SMALL)
        elm.Label().at((tc.center[0] + 1.5, HIGH - 0.75)).label("pasta o aislante", fontsize=SMALL)
        elm.Label().at((ts.center[0] + 1.5, HIGH - 0.75)).label("disipador → aire", fontsize=SMALL)
        del ta
    return schem.to_svg(d)
