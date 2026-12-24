"""Capítulo 25: la bobina del relé, el interruptor S1 y el diodo de libre circulación."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

SMALL = 12


def draw() -> str:
    with schem.drawing() as d:
        elm.Vdd().theta(0).at((0, 0)).label("+5 V")
        top = elm.Dot()
        coil = elm.Inductor().down().length(2.7).label("L1").label("20 mH", loc="bottom")
        res = elm.Resistor().down().length(2.7).label("RL").label("70 Ω", loc="bottom")
        box = elm.EncircleBox([coil, res], padx=0.3, pady=-0.2, includelabels=True)
        box.linestyle("--").color(schem.GRAY).label("bobina", loc="left", color=schem.GRAY)
        elm.Line().down(0.9)
        sw = elm.Dot().label("sw", loc="left")
        elm.Switch(action="open").down().length(3).label(
            "S1\n(se abre a\nlos 10 ms)", loc="top", ofst=0.3,
        )
        corner = elm.Dot()
        elm.Ground().theta(0).label("0 V", loc="left")
        elm.Line().right(d.unit).at(sw.center)
        cp = elm.Dot()
        elm.Capacitor().down().toy(corner.center).label("Cp\n100 pF", loc="bottom")
        elm.Line().left().tox(corner.center)
        elm.Line().right(d.unit * 0.8).at(cp.center).linestyle("--").color(schem.BLUE_LINE)
        elm.Diode().up().toy(top.center).linestyle("--").color(schem.BLUE_LINE).label(
            "D1\n(segunda\nsimulación)", loc="bottom", color=schem.BLUE_LINE, fontsize=SMALL,
        )
        elm.Line().left().tox(top.center).linestyle("--").color(schem.BLUE_LINE)
    return schem.to_svg(d)
