"""Capítulo 2: la práctica (el diodo interno de un IRLZ44N como estufa y como termómetro)."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

HIGH = 3.6
X_FET = 4.4
SMALL = 12


def draw() -> str:
    with schem.drawing() as d:
        src = elm.SourceI().down().at((0, HIGH)).toy(0)
        src.label("fuente:\n1 A", loc="bottom")
        q = elm.NFet().right().reverse().anchor("drain").at((X_FET, HIGH - 0.6))
        elm.Label().at((X_FET + 0.3, HIGH / 2)).label("IRLZ44N", halign="left")
        elm.Line().up().at(q.drain).toy(HIGH)
        top = elm.Dot()
        elm.Line().left().at(top.center).tox(0)
        elm.Line().down().at(q.source).toy(0)
        bottom = elm.Dot()
        elm.Line().left().at(bottom.center).tox(0)
        # Puerta unida a la fuente del MOSFET.
        gate_left = (q.gate[0] - 0.8, q.gate[1])
        elm.Line().left().at(q.gate).tox(gate_left[0])
        elm.Line().down().toy(0)
        elm.Dot()
        # El diodo interno, dibujado aparte: ánodo en la fuente, cátodo en el drenador.
        x_d = X_FET + 3.4
        elm.Line().right().at(top.center).tox(x_d)
        diode_top = elm.Dot()
        elm.Diode().down().at(diode_top.center).toy(0).reverse()
        elm.Label().at((x_d + 0.2, HIGH / 2)).label("diodo interno", fontsize=SMALL, halign="left")
        elm.Line().left().at((x_d, 0)).tox(bottom.center[0])
        elm.Dot().at((x_d, 0))
        x_v = x_d + 3.0
        elm.Line().right().at(diode_top.center).tox(x_v)
        elm.MeterV().down().toy(0).label("V (en las patillas)", loc="bottom", fontsize=SMALL)
        elm.Line().left().tox(x_d)
        elm.Label().at((X_FET - 0.1, HIGH + 0.4)).label("D", fontsize=SMALL)
        elm.Label().at((X_FET - 0.1, -0.4)).label("S", fontsize=SMALL)
        elm.Label().at((gate_left[0] + 0.3, q.gate[1] + 0.3)).label("G", fontsize=SMALL)
    return schem.to_svg(d)
