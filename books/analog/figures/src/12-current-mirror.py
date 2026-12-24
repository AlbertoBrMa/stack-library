"""Capítulo 12: el espejo de corriente (Q1 conectado como diodo con Rref, Q2 copia)."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

GAP = 3.0


def draw() -> str:
    with schem.drawing() as d:
        # Q1 con la base a la derecha, Q2 con la base a la izquierda, frente a frente.
        q1 = elm.BjtNpn(circle=True).reverse().anchor("base").at((0, 0))
        q2 = elm.BjtNpn(circle=True).anchor("base").at((GAP, 0))
        q2.label("Q2", loc="right", ofst=(0.1, 0))
        elm.Line().at(q1.base).to(q2.base)
        elm.Label().at((q1.collector[0] - 0.75, 0)).label("Q1", halign="right")
        # Q1 como diodo: el colector unido a las bases.
        elm.Line().up(0.6).at(q1.collector)
        node_d = elm.Dot().label("d", loc="left")
        elm.Line().right().tox(q1.base[0] + 0.7)
        link = elm.Line().down().toy(q1.base)
        elm.Dot().at(link.end)
        elm.Resistor().up().at(node_d.center).label("Rref\n8,2 kΩ", loc="top")
        elm.Vdd().theta(0).label("+9 V")
        elm.Line().up(0.6).at(q2.collector)
        elm.Dot().label("y", loc="right")
        elm.Resistor().up().label("carga", loc="bottom")
        elm.Vdd().theta(0).label("+9 V")
        for q in (q1, q2):
            elm.Line().down(0.4).at(q.emitter)
            elm.Ground().theta(0)
    return schem.to_svg(d)
