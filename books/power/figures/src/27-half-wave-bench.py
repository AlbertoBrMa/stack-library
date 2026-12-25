"""Capítulo 27: el rectificador de media onda con condensador, a escala de mesa."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

SMALL = 12
TOP = 6.0
MID = 2.4


def draw() -> str:
    with schem.drawing() as d:
        gen = elm.SourceSin().up().at((0, 0)).length(3.0)
        elm.Label().at((-0.8, 1.5)).label("generador", halign="right", fontsize=SMALL)
        elm.Resistor().up().toy(TOP).label("50 Ω\n(interna)", loc="bottom", fontsize=SMALL)
        elm.Line().right(1.0)
        elm.Diode().right().label("D1  1N4148", loc="top", fontsize=SMALL)
        elm.Dot().label("k", loc="top")
        elm.Line().right(1.2)
        split = elm.Dot()
        elm.Capacitor(polar=True).down().toy(MID).label(
            "C1\n100 \N{MICRO SIGN}F", loc="bottom", fontsize=SMALL
        )
        elm.Line().right(2.4).at(split.center)
        elm.Resistor().down().toy(MID).label("RL\n1 kΩ", loc="bottom", fontsize=SMALL)
        elm.Line().left(2.4)
        r = elm.Dot().label("r", loc="left")
        elm.Resistor().down().at(r.center).toy(0).label("Rsh\n10 Ω", loc="bottom", fontsize=SMALL)
        elm.Line().left().tox(gen.start[0])
        elm.Ground().theta(0).at((2.0, 0))
        x_scope = r.center[0] + 6.0
        elm.Line().right().at((split.center[0] + 2.4, TOP)).tox(x_scope)
        elm.Dot(open=True).label("CH1", loc="right")
        elm.Line().right().at((r.center[0] + 2.4, MID)).tox(x_scope)
        elm.Dot(open=True).label("CH2", loc="right")
        elm.Line().right().at((r.center[0], 0)).tox(x_scope)
        elm.Dot(open=True).label("masa del\nosciloscopio", loc="right", fontsize=SMALL)
        elm.Dot().at((split.center[0] + 2.4, TOP))
        elm.Dot().at((r.center[0] + 2.4, MID))
    return schem.to_svg(d)
