"""Capítulo 13: el seguidor de emisor en clase A con RE a -9 V y la carga acoplada con CO."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem


def draw() -> str:
    with schem.drawing() as d:
        elm.Dot(open=True).label("ent", loc="left")
        elm.Line().right(d.unit * 0.5)
        q1 = elm.BjtNpn(circle=True).anchor("base").label("Q1\n2N3904", loc="right", ofst=(0.2, 0))
        elm.Line().up(0.5).at(q1.collector)
        elm.Vdd().theta(0).label("+9 V")
        elm.Line().down(d.unit * 0.4).at(q1.emitter)
        sal = elm.Dot().label("sal", loc="left")
        elm.Resistor().down().label("RE\n470 Ω", loc="top")
        elm.Vss().theta(0).label("\N{MINUS SIGN}9 V")
        elm.Capacitor().right().at(sal.center).label("CO\n1000 \N{MICRO SIGN}F")
        elm.Dot(open=True).label("car", loc="top")
        elm.Resistor().down().label("RL\n100 Ω", loc="bottom")
        elm.Ground().theta(0).label("0 V", loc="right", ofst=(0.2, -0.1))
    return schem.to_svg(d)
