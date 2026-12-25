"""Capítulo 8: el driver de lado alto que mueve el MIRF9540N del buck de referencia."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem
from schemdraw.util import Point

TOP = 7.5
Y_BASE = 2.0
X_BASE = 4.0
X_PP = 7.5
Y_N = 4.5
SMALL = 12
UNIT = 3.0  # la unidad de schemdraw por defecto


def input_network() -> Point:
    """El pin, R1 con Csp en paralelo; devuelve el nudo de la base de Q1."""
    pin = elm.Dot(open=True).at((0, Y_BASE)).label("OC1A\n0/5 V", loc="left")
    elm.Line().right(0.6).at(pin.center)
    split = elm.Dot()
    elm.Line().up(0.9)
    elm.Capacitor().right(UNIT * 0.8).label("Csp  220 pF", loc="top", fontsize=SMALL)
    elm.Line().down(0.9)
    r1 = elm.Resistor().right(UNIT * 0.8).at(split.center)
    r1.label("R1  1 kΩ", loc="bottom", fontsize=SMALL)
    node: Point = elm.Dot().center
    return node


def draw() -> str:
    with schem.drawing() as d:
        base = input_network()
        elm.Line().right().tox(X_BASE)
        q1 = elm.BjtNpn(circle=True).right().anchor("base")
        elm.Label().at((q1.collector[0] + 0.3, Y_BASE)).label("Q1\n2N3904", halign="left")
        elm.Resistor().down().at(base).toy(0).label("R1b\n10 kΩ", loc="bottom")
        elm.Line().down().at(q1.emitter).toy(0)
        elm.Line().up().at(q1.collector).toy(Y_N)
        node = elm.Dot().label("n", loc="left")
        elm.Resistor().up().toy(TOP).label("R2\n1 kΩ", loc="bottom")
        elm.Line().right().at(node.center).tox(X_PP)
        split2 = elm.Dot()
        elm.Line().up(1.0)
        q2 = elm.BjtNpn(circle=True).right().anchor("base")
        elm.Label().at((X_PP - 0.2, Y_N + 1.7)).label("Q2\n2N3904", halign="right")
        elm.Line().down(1.0).at(split2.center)
        q3 = elm.BjtPnp(circle=True).right().anchor("base")
        elm.Label().at((X_PP - 0.2, Y_N - 1.7)).label("Q3\n2N3906", halign="right")
        elm.Line().up().at(q2.collector).toy(TOP)
        elm.Line().down().at(q3.collector).toy(0)
        elm.Line().at(q2.emitter).to(q3.emitter)
        g = elm.Dot().at((q2.emitter[0], Y_N))
        elm.Label().at((g.center[0] + 0.35, Y_N + 0.3)).label("g")
        elm.Line().right(0.4).at(g.center)
        elm.Resistor().right(UNIT * 0.8).label("Rgate\n4,7 Ω", loc="bottom")
        m1 = elm.PFet().right().reverse().anchor("gate")
        elm.Label().at((m1.source[0] + 0.3, m1.gate[1])).label("M1\nMIRF9540N", halign="left")
        elm.Line().up().at(m1.source).toy(TOP)
        elm.Line().down(0.8).at(m1.drain)
        elm.Dot(open=True).label("sw", loc="bottom")
        elm.Line().left().at((m1.source[0], TOP)).tox(q1.collector[0])
        elm.Dot().at((q2.collector[0], TOP))
        elm.Vdd().theta(0).at((m1.source[0] - 1.5, TOP)).label("Vin  12 V")
        elm.Line().left().at((q3.collector[0], 0)).tox(base[0])
        elm.Dot().at((q1.emitter[0], 0))
        elm.Ground().theta(0).at((X_PP - 1.5, 0))
    return schem.to_svg(d)
