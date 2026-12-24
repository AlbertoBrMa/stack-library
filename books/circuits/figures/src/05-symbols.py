"""Capítulo 5: los símbolos de los esquemas (resistencia IEC y ANSI, pila, unión, masa)."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem
from schemdraw.util import Point

ROW = 1.5
TEXT_X = 3.6


def draw() -> str:
    with schem.drawing() as d:
        elm.ResistorIEC().right().length(2.7).at((0, 0)).label("R1")
        elm.Label().at((TEXT_X, 0)).label("resistencia (IEC)", halign="left")
        elm.Resistor().right().length(2.7).at((0, -ROW)).label("R1")
        elm.Label().at((TEXT_X, -ROW)).label("la misma, en ANSI", halign="left")
        cell = elm.BatteryCell().up().length(1.8).reverse().at((1.35, -2.2 * ROW - 0.9))
        elm.Label().at(cell.center + Point((0.5, 0.35))).label("+", fontsize=12)
        elm.Label().at((TEXT_X, -2.2 * ROW)).label("pila: raya larga = +", halign="left")
        elm.Line().right(2.7).at((0, -3.4 * ROW))
        elm.Line().down(0.6).at((1.35, -3.4 * ROW))
        elm.Dot().at((1.35, -3.4 * ROW))
        elm.Label().at((TEXT_X, -3.4 * ROW)).label("unión de cables", halign="left")
        elm.Line().down(0.5).at((1.35, -4.4 * ROW + 0.5))
        elm.Ground().theta(0)
        elm.Label().at((TEXT_X, -4.4 * ROW)).label("masa (0 V)", halign="left")
    return schem.to_svg(d)
