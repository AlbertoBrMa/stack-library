"""Capítulo 13: el push-pull en clase AB, polarizado con dos diodos y con resistencias de emisor."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

X_Q = 3.2
Y_B2 = -5.0
RAIL = 2.4
SMALL = 12


def draw() -> str:
    with schem.drawing() as d:
        q1 = elm.BjtNpn(circle=True).at((X_Q, 0)).anchor("base")
        q1.label("Q1\n2N3904", loc="right", ofst=(0.2, 0))
        q2 = elm.BjtPnp(circle=True).at((X_Q, Y_B2)).anchor("base")
        q2.label("Q2\n2N3906", loc="right", ofst=(0.2, 0))
        # Cadena de polarización: R1, D1, Rx, D2 y R2.
        b1 = elm.Dot().at((0, 0))
        elm.Resistor().up().at(b1.center).length(RAIL).label("R1\n4,7 kΩ", loc="top")
        elm.Vdd().theta(0).label("+9 V")
        elm.Diode().down().at(b1.center).length(1.7).label("D1", loc="top")
        elm.Dot().label("m", loc="right", fontsize=SMALL)
        elm.Resistor().down().length(1.6).label("Rx", loc="top")
        ent = elm.Dot()
        elm.Diode().down().length(1.7).label("D2", loc="top")
        b2 = elm.Dot()
        elm.Resistor().down().length(RAIL).label("R2\n4,7 kΩ", loc="top")
        elm.Vss().theta(0).label("\N{MINUS SIGN}9 V")
        elm.Line().left(1.2).at(ent.center)
        elm.Dot(open=True).label("ent", loc="left")
        elm.Line().at(b1.center).to(q1.base)
        elm.Line().at(b2.center).to(q2.base)
        elm.Label().at((X_Q / 2, 0.35)).label("b1", fontsize=SMALL)
        elm.Label().at((X_Q / 2, Y_B2 + 0.35)).label("b2", fontsize=SMALL)
        # Salida: colectores a los raíles, resistencias de emisor y la carga.
        elm.Line().up().at(q1.collector).toy(RAIL)
        elm.Vdd().theta(0).label("+9 V")
        elm.Line().down().at(q2.collector).toy(Y_B2 - RAIL)
        elm.Vss().theta(0).label("\N{MINUS SIGN}9 V")
        sal_y = (q1.emitter[1] + q2.emitter[1]) / 2
        elm.Resistor().down().at(q1.emitter).toy(sal_y).label("Re1\n4,7 Ω", loc="top")
        sal = elm.Dot()
        elm.Resistor().down().toy(q2.emitter).label("Re2\n4,7 Ω", loc="top")
        elm.Line().right(d.unit * 0.9).at(sal.center)
        elm.Dot().label("sal", loc="top")
        elm.Resistor().down().label("RL\n100 Ω", loc="bottom")
        elm.Ground().theta(0).label("0 V", loc="right", ofst=(0.2, -0.1))
        e1 = elm.Label().at((q1.emitter[0] + 0.3, q1.emitter[1] - 0.2))
        e1.label("e1", fontsize=SMALL, halign="left")
        e2 = elm.Label().at((q2.emitter[0] + 0.3, q2.emitter[1] + 0.2))
        e2.label("e2", fontsize=SMALL, halign="left")
    return schem.to_svg(d)
