"""Capítulo 14: el amplificador de auriculares (emisor común y push-pull en clase AB)."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

from typing import Literal

import schemdraw.elements as elm
from figures import schem

SMALL = 12
X_Q1 = 1.6  # base de Q1
X_OUT = 4.6  # bases de Q2 y Q3
Y_C = 1.2
Y_B1 = 5.6
RAIL = 7.8
GROUND = -4.0


Align = Literal["left", "right"]


def node_label(at: tuple[float, float], text: str, halign: Align = "left") -> None:
    elm.Label().at(at).label(text, fontsize=SMALL, halign=halign, color=schem.GRAY)


def input_stage(q1: elm.Element) -> None:
    """Entrada por C1 y divisor R1-R2 de la base de Q1, con la línea de +9 V y la masa."""
    b = elm.Dot().at((0, 0))
    elm.Line().at(b.center).to(q1.base)
    node_label((0.25, 0.3), "b")
    elm.Capacitor(polar=True).left().at(b.center).label("C1\n10 \N{MICRO SIGN}F")
    elm.Dot(open=True).label("ent", loc="left")
    elm.Resistor().up().at(b.center).toy(RAIL).label("R1\n56 kΩ", loc="top")
    elm.Dot()
    elm.Vdd().theta(0).label("+9 V")
    elm.Resistor().down().at(b.center).toy(GROUND).label("R2\n10 kΩ", loc="top")
    elm.Dot()
    elm.Ground().theta(0)


def emitter_network(q1: elm.Element) -> None:
    """RE del emisor de Q1 a masa, y RG en serie con CE."""
    x_c = q1.collector[0]
    elm.Line().down(1.0).at(q1.emitter)
    e = elm.Dot()
    node_label((x_c - 0.25, e.center[1]), "e", halign="right")
    elm.Resistor().down().toy(GROUND).label("RE\n1 kΩ", loc="top")
    elm.Dot()
    elm.Resistor().right().at(e.center).length(2.4).label("RG\n680 Ω")
    elm.Dot()
    node_label((x_c + 2.25, e.center[1] + 0.3), "x", halign="right")
    elm.Capacitor(polar=True).down().toy(GROUND).label("CE\n100 \N{MICRO SIGN}F", loc="top")
    elm.Dot()


def collector_chain(q1: elm.Element, q2: elm.Element, q3: elm.Element) -> None:
    """Del colector de Q1 suben D2, D1, el trimmer RV y RC; b1 y c van a las bases de salida."""
    x_c = q1.collector[0]
    elm.Line().up().at(q1.collector).toy(Y_C)
    c = elm.Dot()
    node_label((x_c + 0.25, Y_C - 0.3), "c")
    for name, node, y in (("D2", "d2", Y_C + 1.4), ("D1", "d1", Y_C + 2.8)):
        elm.Diode().up().length(1.4).reverse().label(name, loc="bottom")
        elm.Dot()
        node_label((x_c - 0.25, y), node, halign="right")
    elm.ResistorVar().up().toy(Y_B1).label("RV\n1 kΩ", loc="bottom")
    b1 = elm.Dot()
    node_label((x_c - 0.25, Y_B1), "b1", halign="right")
    elm.Resistor().up().toy(RAIL).label("RC\n4,7 kΩ", loc="bottom")
    elm.Dot()
    elm.Line().at(b1.center).to(q2.base)
    elm.Line().at(c.center).to(q3.base)


def output_stage(q2: elm.Element, q3: elm.Element) -> None:
    """Q2 arriba y Q3 abajo, RE2 y RE3 entre los emisores, CO y la carga."""
    elm.Line().up().at(q2.collector).toy(RAIL)
    elm.Line().left().tox(0)
    sal0_y = (q2.emitter[1] + q3.emitter[1]) / 2
    elm.Resistor().down().at(q2.emitter).toy(sal0_y).label("RE2\n2,2 Ω", loc="top")
    sal0 = elm.Dot()
    elm.Resistor().down().toy(q3.emitter).label("RE3\n2,2 Ω", loc="top")
    node_label((q2.emitter[0] + 0.25, q2.emitter[1] - 0.25), "e2")
    node_label((q3.emitter[0] + 0.25, q3.emitter[1] + 0.25), "e3")
    elm.Line().down().at(q3.collector).toy(GROUND)
    elm.Dot()
    elm.Capacitor(polar=True).right().at(sal0.center).label("CO\n470 \N{MICRO SIGN}F")
    node_label((sal0.center[0] + 0.25, sal0_y - 0.35), "sal0")
    elm.Dot().label("sal", loc="top")
    elm.Resistor().down().toy(GROUND).label("RL\n32 Ω", loc="bottom")
    elm.Line().left().tox(0)


def draw() -> str:
    with schem.drawing() as d:
        q1 = elm.BjtNpn(circle=True).at((X_Q1, 0)).anchor("base")
        q1.label("Q1\n2N3904", loc="right", ofst=(0.15, 0))
        q2 = elm.BjtNpn(circle=True).at((X_OUT, Y_B1)).anchor("base")
        q2.label("Q2\n2N3904", loc="right", ofst=(0.15, 0))
        q3 = elm.BjtPnp(circle=True).at((X_OUT, Y_C)).anchor("base")
        q3.label("Q3\n2N3906", loc="right", ofst=(0.15, 0))
        input_stage(q1)
        emitter_network(q1)
        collector_chain(q1, q2, q3)
        output_stage(q2, q3)
    return schem.to_svg(d)
