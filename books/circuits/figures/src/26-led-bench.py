"""Capítulo 26: la práctica, cinco ramas de 330 Ω y LED gobernadas por un NPN y un pulsador."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem
from figures.circuits_parts import battery
from schemdraw.util import Point

SMALL = 12
HEIGHT = 9.6


def draw() -> str:
    with schem.drawing() as d:
        cell = battery("9 V", HEIGHT)
        elm.Dot().label("+9 V", loc="left")
        elm.Line().right(d.unit * 0.6)
        press = elm.Dot()
        elm.Line().right(d.unit * 1.4)
        branch = elm.Resistor().down().length(2.4).label("330 Ω", loc="bottom")
        led = elm.LED().down().length(2.4)
        box = elm.EncircleBox([branch, led], padx=0.4, pady=-0.3, includelabels=True)
        box.linestyle("--").color(schem.GRAY).label(
            "\N{MULTIPLICATION SIGN}5 ramas\nen paralelo",
            loc="right", color=schem.GRAY, fontsize=SMALL,
        )
        elm.Line().down(0.4)
        elm.Dot().label("c", loc="left", fontsize=SMALL)
        q = elm.BjtNpn(circle=True).right().anchor("collector").label("Q1", loc="right")
        elm.Button().down().length(2.4).at(press.center).label("pulsador", loc="top", ofst=0.3)
        elm.Line().down().toy(q.base)
        elm.Resistor().right().tox(q.base.x - 1.2).label("RB 820 Ω")
        b = elm.Dot().label("b", loc="top", fontsize=SMALL)
        elm.Line().right().tox(q.base)
        elm.Resistor().down().at(b.center).toy(cell.start).label(
            "10 kΩ\n(base a masa)", loc="top",
        )
        elm.Dot()
        elm.Line().right().tox(q.emitter).at((b.center.x, cell.start.y))
        elm.Line().up().toy(q.emitter)
        elm.Label().at(q.emitter + Point((0.35, -0.3))).label("e", fontsize=SMALL)
        elm.Line().left().tox(cell.start).at((b.center.x, cell.start.y))
        elm.Ground().theta(0).at(cell.start).label("0 V", loc="left")
    return schem.to_svg(d)
