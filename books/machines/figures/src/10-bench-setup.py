"""Capítulo 10: montaje de los ensayos desde el generador por el devanado de 230 V."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

SMALL = 12
TOP = 4.0


def draw() -> str:
    with schem.drawing() as d:
        t = elm.Transformer(t1=10, t2=6).at((10.0, TOP)).anchor("p1")
        low = t.p2[1]
        elm.SourceSin().up().at((0, low)).toy(TOP).label("generador\n7,07 V\n50 Hz", loc="bottom")
        elm.Resistor().right().label("50 Ω (interna)", loc="top", fontsize=SMALL)
        elm.Dot().label("CH2", loc="bottom", color=schem.BLUE_LINE)
        elm.Resistor().right().label("Rmedida", loc="top", fontsize=SMALL)
        ch1 = elm.Dot().label("CH1", loc="bottom", color=schem.BLUE_LINE)
        elm.Line().right().tox(t.p1[0])
        elm.Line().left().at(t.p2).tox(0)
        elm.Ground().theta(0).at((ch1.center[0], low))
        elm.Label().at((t.p1[0] - 0.4, (TOP + low) / 2)).label("230 V", fontsize=SMALL,
                                                                halign="right")
        elm.Line().right(1.2).at(t.s1)
        a = elm.Dot(open=True)
        elm.Line().right(1.2).at(t.s2)
        b = elm.Dot(open=True)
        elm.Label().at((a.center[0] + 0.4, (a.center[1] + b.center[1]) / 2)).label(
            "12 V + 12 V:\nabiertos,\nen corto\no con 24 Ω", fontsize=SMALL, halign="left"
        )
        elm.Label().at((0, low - 1.2)).label(
            "corriente = (CH2 \N{MINUS SIGN} CH1) / Rmedida"
            " (1 kΩ en vacío, 100 Ω en cortocircuito)",
            fontsize=SMALL, color=schem.GRAY, halign="left",
        )
    return schem.to_svg(d)
