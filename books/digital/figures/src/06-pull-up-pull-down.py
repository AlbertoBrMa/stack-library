"""Capítulo 6: un pulsador con pull-up a +5 V frente a uno con pull-down a masa."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem
from schemdraw.util import Point

SMALL = 12
GAP = 7


def output(node: Point) -> None:
    elm.Line().left(1.6).at(node)
    elm.Dot(open=True).label("entrada", loc="left")


def pull_up(origin: Point) -> None:
    elm.Vdd().theta(0).at(origin).label("+5 V")
    elm.Resistor().down().at(origin).length(2.4).label("R pull-up", loc="bottom", fontsize=SMALL)
    node = elm.Dot()
    elm.Button().down().length(2.4).label("pulsador", loc="bottom", fontsize=SMALL)
    elm.Ground().theta(0)
    output(node.center)
    elm.Label().at(origin + Point((-0.6, -6.6))).label("suelto = 1, pulsado = 0")


def pull_down(origin: Point) -> None:
    elm.Vdd().theta(0).at(origin).label("+5 V")
    elm.Button().down().at(origin).length(2.4).label("pulsador", loc="bottom", fontsize=SMALL)
    node = elm.Dot()
    elm.Resistor().down().length(2.4).label("R pull-down", loc="bottom", fontsize=SMALL)
    elm.Ground().theta(0)
    output(node.center)
    elm.Label().at(origin + Point((-0.6, -6.6))).label("suelto = 0, pulsado = 1")


def draw() -> str:
    with schem.drawing() as d:
        pull_up(Point((0, 0)))
        pull_down(Point((GAP, 0)))
    return schem.to_svg(d)
