"""Capítulo 24: la entrada del ADC del ATmega328P con dos canales multiplexados."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import itertools

import schemdraw.elements as elm
from figures import schem
from schemdraw.util import Point

SMALL = 12
ROW = 2.4  # separación entre los dos canales
EN_DASH = "\N{EN DASH}"


def chip_outline(x0: float, y0: float, x1: float, y1: float) -> None:
    """Rectángulo de trazos que marca lo que está dentro del chip."""
    corners = [Point((x0, y0)), Point((x1, y0)), Point((x1, y1)), Point((x0, y1)), Point((x0, y0))]
    for start, end in itertools.pairwise(corners):
        elm.Line().at(start).to(end).linestyle("--").color(schem.GRAY)
    elm.Label().at(Point((x0 + 0.2, y0 - 0.4))).label(
        "dentro del ATmega328P", color=schem.GRAY, fontsize=SMALL, halign="left",
    )


def draw() -> str:
    with schem.drawing() as d:
        # Canal A: un cable a masa.
        elm.Ground().theta(0).at(Point((0, 0)))
        elm.Line().up(0.6).at(Point((0, 0)))
        pa = elm.Dot().label("pa (canal A)", loc="left", fontsize=SMALL)
        elm.Line().right().at(pa.center).tox(4.6)
        elm.Switch().right().label("SA", fontsize=SMALL)
        a_end = elm.Line().right(0.8)
        # Canal B: 2,5 V a través de la resistencia de la fuente.
        vb = elm.SourceV().up().at(Point((-2.6, -ROW - 1.6))).length(1.6)
        vb.label("VB\n2,5 V", loc="bottom")
        elm.Ground().theta(0).at(vb.start)
        elm.Resistor().right().at(vb.end).length(2.6).label("Rb\n10 kΩ o 125 kΩ", fontsize=SMALL)
        pb = elm.Dot().label("pb", loc="bottom", fontsize=SMALL)
        elm.Line().right().tox(4.6)
        elm.Switch().right().label("SB", fontsize=SMALL)
        elm.Line().right(0.8)
        m = elm.Line().up().toy(a_end.end.y)
        node = elm.Dot().at(m.end).label("m", loc="top", fontsize=SMALL)
        ri = elm.Resistor().right().at(node.center).length(2.6)
        ri.label(f"Ri\n1{EN_DASH}100 kΩ", fontsize=SMALL)
        c = elm.Dot().label("c", loc="top", fontsize=SMALL)
        elm.Capacitor().down().length(2.0).at(c.center).label("Cs\n14 pF", loc="bottom")
        elm.Ground().theta(0)
        del pb
        chip_outline(3.8, 2.2, c.center.x + 1.6, -ROW - 1.0)
    return schem.to_svg(d)
