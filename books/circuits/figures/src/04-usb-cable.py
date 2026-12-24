"""Capítulo 4: la caída de tensión en los dos conductores de un cable USB con 2 A."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

SMALL = 12


def draw() -> str:
    with schem.drawing() as d:
        source = elm.SourceV().up().length(d.unit * 2).label("cargador\n5 V")
        elm.Resistor().right().length(d.unit * 1.6).label("0,213 Ω").label(
            "cable (ida)", loc="bottom", fontsize=SMALL,
        )
        elm.Dot().label("2", loc="top", fontsize=SMALL)
        elm.Line().right(d.unit * 0.8)
        elm.SourceI().down().length(d.unit * 2).label("móvil\n2 A", loc="bottom")
        elm.Line().left(d.unit * 0.8)
        elm.Dot().label("3", loc="bottom", fontsize=SMALL)
        ret = elm.Resistor().left().tox(source.start).label("0,213 Ω", loc="bottom").label(
            "cable (vuelta)", loc="top", fontsize=SMALL,
        )
        elm.Ground().theta(0).at(ret.end)
    return schem.to_svg(d)
