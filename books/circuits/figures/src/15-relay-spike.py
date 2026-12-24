"""Capítulo 15: la bobina del relé (100 mH y 63 Ω) a 4,5 V, el interruptor que se abre y 100 pF."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem


def draw() -> str:
    with schem.drawing() as d:
        elm.Vdd().theta(0).at((0, 0)).label("+4,5 V")
        lb = elm.Inductor().down().length(3).at((0, 0)).label("Lb").label("100 mH", loc="bottom")
        rb = elm.Resistor().down().length(3).label("Rb").label("63 Ω", loc="bottom")
        box = elm.EncircleBox([lb, rb], padx=0.3, pady=-0.2, includelabels=True)
        box.linestyle("--").color(schem.GRAY).label("bobina", loc="left", color=schem.GRAY)
        elm.Line().down(0.9)
        node = elm.Dot().label("d", loc="left")
        elm.Switch(action="open").down().length(3).label("interruptor", loc="top")
        corner = elm.Dot()
        elm.Ground().theta(0).label("0 V", loc="left")
        elm.Line().right(d.unit * 1.2).at(node.center)
        elm.Capacitor().down().toy(corner.center).label("100 pF", loc="bottom")
        elm.Line().left().tox(corner.center)
    return schem.to_svg(d)
