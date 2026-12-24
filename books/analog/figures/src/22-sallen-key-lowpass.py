"""Capítulo 22: la sección Sallen-Key paso bajo de ganancia unidad."""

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
        elm.Line().left(0.8).at(op.in2)
        p = elm.Dot().label("p", loc="top", fontsize=SMALL)
        elm.Capacitor().down().length(2.0).at(p.center).label("C2", loc="bottom")
        mid(elm.Line().down(0.01).end)
        elm.Resistor().left().length(2.4).at(p.center).label("R2")
        x = elm.Dot().label("x", loc="bottom", fontsize=SMALL)
        elm.Resistor().left().length(2.4).label("R1")
        elm.Dot(open=True).label("in", loc="left")
        # El seguidor: la salida vuelve directa a la entrada inversora.
        elm.Line().right(0.6).at(op.out)
        follower = elm.Dot()
        elm.Line().right(0.8)
        feedback = elm.Dot()
        elm.Line().right(0.8)
        elm.Dot(open=True).label("out", loc="right")
        elm.Line().left(0.6).at(op.in1)
        elm.Line().up(1.1)
        elm.Line().right().tox(follower.center)
        elm.Line().down().toy(follower.center)
        # C1 lleva al nodo x parte de la salida.
        top_y = op.in1.y + 2.4
        elm.Line().up().at(x.center).toy(top_y)
        elm.Capacitor().right().tox(feedback.center).label("C1")
        elm.Line().down().toy(feedback.center)
    return schem.to_svg(d)
