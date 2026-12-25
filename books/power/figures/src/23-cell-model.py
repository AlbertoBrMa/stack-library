"""Capítulo 23: modelo de primer orden de una celda (OCV según el estado de carga, R0 y R1 C1)."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

UNIT = 3.0
SMALL = 12


def draw() -> str:
    with schem.drawing() as d:
        n = elm.Dot(open=True).at((0, 0)).label("n  (\N{MINUS SIGN})", loc="left")
        src = elm.SourceControlledV().up().at(n.center).length(UNIT * 1.2)
        elm.Label().at((src.center[0] - 0.8, src.center[1])).label("OCV(SoC)", halign="right")
        a = elm.Dot().label("a", loc="top")
        elm.Line().right(0.6).at(a.center)
        left = elm.Dot()
        elm.Line().up(1.0)
        elm.Resistor().right(UNIT).label("R1", loc="top")
        elm.Line().down(1.0)
        right = elm.Dot()
        elm.Line().down(1.0).at(left.center)
        elm.Capacitor().right(UNIT).label("C1", loc="bottom")
        elm.Line().up(1.0)
        elm.Line().right(0.6).at(right.center)
        b = elm.Dot().label("b", loc="top")
        elm.Resistor().right(UNIT).at(b.center).label("R0", loc="top")
        elm.Dot(open=True).label("p  (+)", loc="right")
        notes = (
            "SoC = ∫ i dt / capacidad",
            "v(p, n) = OCV \N{MINUS SIGN} i·R0 \N{MINUS SIGN} v(R1 C1)",
        )
        for k, note in enumerate(notes):
            elm.Label().at((UNIT * 1.2, 0.9 - 0.7 * k)).label(
                note, fontsize=SMALL, color=schem.GRAY, halign="left"
            )
    return schem.to_svg(d)
