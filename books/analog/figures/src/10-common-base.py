"""Capítulo 10: la base común (entrada por el emisor, base a masa en alterna con CB)."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

GROUND_Y = -3.8


def draw() -> str:
    with schem.drawing() as d:
        # Base abajo, emisor a la izquierda y colector a la derecha.
        q1 = elm.BjtNpn(circle=True).theta(90).flip().anchor("base")
        elm.Label().at((q1.base[0] - 0.35, q1.emitter[1] + 1.05)).label("Q1\n2N3904")
        elm.Line().left(1.2).at(q1.emitter)
        e = elm.Dot().label("e", loc="top")
        elm.Capacitor(polar=True).left().reverse().label("Cin\n100 \N{MICRO SIGN}F")
        elm.Dot(open=True).label("vin", loc="left")
        elm.Resistor().down().at(e.center).toy(GROUND_Y).label("RE\n1 kΩ", loc="top")
        left = elm.Dot()
        # Base: R2 y CB a masa, R1 a +9 V.
        elm.Line().down(0.8).at(q1.base)
        b = elm.Dot().label("b", loc="left")
        elm.Resistor().down().toy(GROUND_Y).label("R2\n10 kΩ", loc="top")
        elm.Dot()
        elm.Line().right(1.6).at(b.center)
        b2 = elm.Dot()
        elm.Capacitor().down().toy(GROUND_Y).label("CB\n10 \N{MICRO SIGN}F", loc="bottom")
        elm.Dot()
        elm.Resistor().right().at(b2.center).label("R1\n56 kΩ", loc="bottom")
        elm.Vdd().theta(0).label("+9 V")
        # Colector: RC a +9 V, Cout y RL.
        elm.Line().up(0.5).at(q1.collector)
        c = elm.Dot().label("c", loc="left")
        elm.Resistor().up().label("RC\n4,7 kΩ", loc="bottom")
        elm.Vdd().theta(0).label("+9 V")
        cout = elm.Capacitor(polar=True).right().at(c.center).length(d.unit * 1.6)
        cout.label("Cout\n10 \N{MICRO SIGN}F")
        out = elm.Dot()
        elm.Line().right(0.8)
        elm.Dot(open=True).label("out", loc="right")
        elm.Resistor().down().at(out.center).toy(GROUND_Y).label("RL\n10 kΩ", loc="bottom")
        elm.Line().left().tox(left.center)
        elm.Ground().theta(0).at(((left.center[0] + q1.base[0]) / 2, GROUND_Y)).label(
            "masa", loc="right", ofst=(0.2, -0.1),
        )
    return schem.to_svg(d)
