"""Capítulo 22: el paso banda de realimentación múltiple (MFB) con el operacional como inversor."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem
from schemdraw.util import Point

SMALL = 12


def mid(at: Point) -> None:
    """Símbolo de la masa virtual de 2,5 V, que en este capítulo se llama mid."""
    elm.GroundSignal().theta(0).at(at).label("mid", loc="right", fontsize=SMALL)


def draw() -> str:
    with schem.drawing() as d:
        op = elm.Opamp(leads=True).right()
        elm.Line().left(0.6).at(op.in2)
        mid(elm.Line().down(0.6).end)
        elm.Line().left(0.6).at(op.in1)
        n = elm.Dot().label("n", loc="bottom", fontsize=SMALL)
        elm.Capacitor().left().length(2.2).label("C2", loc="bottom")
        x = elm.Dot().label("x", loc="bottom", ofst=(-0.3, 0), fontsize=SMALL)
        elm.Resistor().left().length(2.4).label("R1", loc="bottom")
        elm.Dot(open=True).label("in", loc="left")
        elm.Resistor().down().length(2.4).at(x.center).label("R2", loc="top")
        mid(elm.Line().down(0.01).end)
        elm.Line().right(0.6).at(op.out)
        r3_node = elm.Dot()
        elm.Line().right(0.8)
        c1_node = elm.Dot()
        elm.Line().right(0.8)
        elm.Dot(open=True).label("out", loc="right")
        # R3, de la salida a la entrada inversora n.
        elm.Line().up(1.4).at(n.center)
        elm.Resistor().right().tox(r3_node.center).label("R3")
        elm.Line().down().toy(r3_node.center)
        # C1, de la salida al nodo x.
        elm.Line().up(2.8).at(x.center)
        elm.Capacitor().right().tox(c1_node.center).label("C1")
        elm.Line().down().toy(c1_node.center)
    return schem.to_svg(d)
