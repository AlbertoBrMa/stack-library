"""Capítulo 3: medir la R_DS(on) de un IRLZ44N con 1 A y la puerta ajustable."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

HIGH = 4.0
X_FET = 7.0
SMALL = 12


def draw() -> str:
    with schem.drawing() as d:
        # Fuente de laboratorio en modo corriente, entre el drenador y la fuente del MOSFET.
        x_src = X_FET + 3.0
        elm.SourceI().up().at((x_src, 0)).toy(HIGH).label("fuente:\n1 A", loc="bottom")
        elm.Line().left().tox(X_FET)
        q = elm.NFet().right().reverse().anchor("drain").at((X_FET, HIGH - 0.7))
        elm.Line().up().at(q.drain).toy(HIGH)
        elm.Dot()
        elm.Line().down().at(q.source).toy(0)
        s = elm.Dot()
        elm.Line().right().at(s.center).tox(x_src)
        elm.Label().at((X_FET + 0.25, HIGH / 2 + 0.2)).label("IRLZ44N", halign="left")
        # Puerta: pila de 9 V con un potenciómetro de 10 kΩ.
        elm.Battery().up().at((0, 0)).toy(HIGH).label("9 V", loc="top").reverse()
        elm.Line().right(1.6)
        pot = elm.Potentiometer().down().toy(0)
        elm.Label().at((pot.start[0] + 0.9, HIGH - 0.6)).label("10 kΩ", fontsize=SMALL)
        elm.Line().left().tox(0)
        elm.Line().right().at(pot.tap).tox(q.gate[0] - 1.4)
        elm.Line().up().toy(q.gate[1])
        g = elm.Dot()
        elm.Line().right().tox(q.gate[0])
        elm.Resistor().down().at(g.center).toy(0).label("100 kΩ", loc="bottom", fontsize=SMALL)
        elm.Line().left().at((s.center[0], 0)).tox(pot.end[0])
        elm.Dot().at((g.center[0], 0))
        elm.Ground().theta(0).at((s.center[0] - 1.0, 0))
        elm.Label().at((X_FET - 0.3, HIGH + 0.35)).label("D", fontsize=SMALL)
        elm.Label().at((X_FET - 0.3, -0.4)).label("S", fontsize=SMALL)
        elm.Label().at((g.center[0], q.gate[1] + 0.4)).label("G", fontsize=SMALL)
    return schem.to_svg(d)
