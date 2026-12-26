"""Capítulo 8: tres protecciones contra la polaridad inversa, una encima de otra."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem
from schemdraw.util import Point

SMALL = 12
ROW = 5.2
HEIGHT = 3.0
WIDTH = 9.0


def frame(y: float, title: str) -> tuple[Point, Point]:
    """Entrada a la izquierda y circuito a la derecha; devuelve los dos nodos de arriba."""
    left, right = Point((0, y)), Point((WIDTH, y))
    elm.Label().at(Point((0, y + 1.3))).label(title, halign="left", fontsize=14)
    elm.Dot(open=True).at(left).label("+ entrada", loc="left", fontsize=SMALL)
    minus = elm.Dot(open=True).at(Point((0, y - HEIGHT)))
    minus.label("\N{MINUS SIGN}", loc="left", fontsize=SMALL)
    elm.Line().right(WIDTH).at(Point((0, y - HEIGHT)))
    load = elm.Resistor().down().length(HEIGHT).at(right)
    load.label("circuito", loc="bottom", fontsize=SMALL)
    return left, right


def draw() -> str:
    with schem.drawing() as d:
        start, end = frame(0, "a) Diodo en serie (rectificador o Schottky)")
        elm.Line().right(2.5).at(start)
        elm.Diode().right(3.0).label("D1", fontsize=SMALL)
        elm.Line().right().tox(end)

        start, end = frame(-ROW, "b) MOSFET de canal P con Zener de puerta")
        elm.Line().right(2.5).at(start)
        q = elm.AnalogPFet(bulk=True).theta(-90).anchor("drain")
        elm.Label().at(q.drain + Point((0.2, 0.5))).label("D", fontsize=SMALL)
        elm.Label().at(q.source + Point((-0.2, 0.5))).label("S", fontsize=SMALL)
        elm.Label().at(q.gate + Point((-0.3, -0.3))).label("Q1", halign="right", fontsize=SMALL)
        elm.Line().right().at(q.source).tox(end)
        elm.Line().down(0.9).at(q.gate)
        node = elm.Dot()
        rg = elm.Resistor().down().toy(-ROW - HEIGHT)
        rg.label("Rg\n10 kΩ", loc="top", fontsize=SMALL)
        elm.Dot()
        elm.Zener().right(2.6).at(node.center).reverse()
        elm.Label().at(node.center + Point((1.3, -0.7))).label("DZ 15 V", fontsize=SMALL)
        elm.Line().up().toy(-ROW)
        elm.Dot()

        start, end = frame(-2 * ROW, "c) Fusible y diodo en paralelo, al revés")
        elm.Line().right(1.5).at(start)
        elm.Fuse().right(2.5).label("F1", fontsize=SMALL)
        top = elm.Dot()
        elm.Diode().down().length(HEIGHT).at(top.center).reverse()
        elm.Label().at(top.center + Point((0.4, -1.5))).label("D2", halign="left", fontsize=SMALL)
        elm.Line().right().at(top.center).tox(end)
    return schem.to_svg(d)
