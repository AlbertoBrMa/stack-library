"""Capítulo 11: el cascodo (Q2 en base común encima de Q1 en emisor común)."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem
from schemdraw.util import Point

SHUNT = 2.0
X_B, X_CB, X_BC, X_Q = 1.6, 3.6, 5.4, 7.2
Y_BC = 3.4


def to_ground(start: Point, part: elm.Element, label: str, loc: str = "bottom") -> None:
    part.down().at(start).length(SHUNT).label(label, loc=loc)
    elm.Ground().theta(0)


def to_supply(start: Point, label: str, loc: str = "bottom") -> None:
    elm.Resistor().up().at(start).length(SHUNT * 1.2).label(label, loc=loc)
    elm.Vdd().theta(0).label("+9 V")


def draw() -> str:
    with schem.drawing() as d:
        q1 = elm.BjtNpn(circle=True).at((X_Q, 0)).anchor("base")
        q1.label("Q1\nemisor común", loc="right", ofst=(0.2, 0))
        q2 = elm.BjtNpn(circle=True).at((X_Q, Y_BC)).anchor("base")
        q2.label("Q2\nbase común", loc="right", ofst=(0.2, 0))
        # Entrada y polarización de Q1.
        elm.Dot(open=True).at((X_B - 2.6, 0)).label("in", loc="left")
        elm.Capacitor().right().tox(X_B).label("Cin\n10 \N{MICRO SIGN}F")
        b = elm.Dot()
        elm.Label().at((X_B - 0.3, -0.4)).label("b")
        elm.Line().right().tox(q1.base)
        to_supply(b.center, "R1\n56 kΩ")
        to_ground(b.center, elm.Resistor(), "R2\n10 kΩ")
        elm.Line().down(0.4).at(q1.emitter)
        e = elm.Dot().label("e", loc="left")
        to_ground(e.center, elm.Resistor(), "RE\n1 kΩ", loc="top")
        elm.Line().right(1.6).at(e.center)
        to_ground(elm.Dot().center, elm.Capacitor(polar=True), "CE\n100 \N{MICRO SIGN}F")
        # Nudo x entre los dos transistores.
        elm.Line().at(q1.collector).to(q2.emitter)
        mid = ((q1.collector[1] + q2.emitter[1]) / 2)
        elm.Dot().at((q1.collector[0], mid)).label("x (≈ 2,2 V)", loc="left")
        # Base de Q2: R3, R4 y CB.
        elm.Line().at(q2.base).to((X_CB, Y_BC))
        bc = elm.Dot().at((X_BC, Y_BC))
        elm.Label().at(((X_BC + X_Q) / 2 - 0.1, Y_BC + 0.65)).label("bc\n≈ 2,8 V")
        to_supply(bc.center, "R3\n47 kΩ", loc="top")
        to_ground(bc.center, elm.Resistor(), "R4\n22 kΩ")
        to_ground(Point((X_CB, Y_BC)), elm.Capacitor(), "CB\n10 \N{MICRO SIGN}F", loc="top")
        # Colector de Q2: RC, Cout y la carga.
        elm.Line().up(0.4).at(q2.collector)
        c = elm.Dot().label("c", loc="left")
        to_supply(c.center, "RC\n4,7 kΩ", loc="top")
        cout = elm.Capacitor(polar=True).right().at(c.center).length(d.unit * 1.2)
        cout.label("Cout\n10 \N{MICRO SIGN}F")
        out = elm.Dot()
        elm.Line().right(0.8)
        elm.Dot(open=True).label("out", loc="right")
        to_ground(out.center, elm.Resistor(), "RL\n10 kΩ")
    return schem.to_svg(d)
