"""Capítulo 6: tres salidas de drenador abierto en un mismo cable, con un pull-up compartido."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem
from schemdraw.util import Point

SMALL = 12
SPACING = 4.4
CHIPS = ("chip A", "chip B", "chip C")


def open_drain(tap: Point, name: str) -> None:
    """Solo el MOSFET de abajo: su drenador al bus, la fuente a masa."""
    elm.Line().down(1.0).at(tap)
    fet = elm.NFet().right().reverse().anchor("drain")
    elm.Label().at(tap + Point((0.1, -0.5))).label(name, loc="right")
    elm.Ground().theta(0).at(fet.source)
    elm.Line().left(0.6).at(fet.gate)
    elm.Dot(open=True).label("tira a 0\no suelta", loc="left", fontsize=SMALL)


def draw() -> str:
    with schem.drawing() as d:
        elm.Dot(open=True).label("bus", loc="left")
        start = Point((0, 0))
        taps = [start + Point((1.6 + i * SPACING, 0)) for i in range(len(CHIPS))]
        elm.Line().right(taps[-1].x + 1.2).at(start)
        pull_up = taps[0] + Point((-0.8, 0))
        elm.Dot().at(pull_up)
        elm.Resistor().up().at(pull_up).length(2.2).label("R pull-up", loc="bottom", fontsize=SMALL)
        elm.Vdd().theta(0).label("+5 V")
        for tap, name in zip(taps, CHIPS, strict=True):
            elm.Dot().at(tap)
            open_drain(tap, name)
    return schem.to_svg(d)
