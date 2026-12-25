"""Capítulo 26: filtro LC de entrada con su rama de amortiguamiento delante del buck."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

SMALL = 12
TOP = 4.5


def draw() -> str:
    with schem.drawing() as d:
        src = elm.SourceV().up().at((0, 0)).toy(TOP)
        elm.Label().at((-0.8, TOP / 2)).label("12 V", halign="right")
        elm.Inductor2().right().at(src.end).label(
            "Lf  10 \N{MICRO SIGN}H", loc="top", fontsize=SMALL
        )
        elm.Line().right(1.0)
        node = elm.Dot().label("ent", loc="top", fontsize=SMALL)
        elm.Capacitor().down().at(node.center).toy(0).label(
            "Cf\n22 \N{MICRO SIGN}F", loc="bottom", fontsize=SMALL
        )
        elm.Dot()
        elm.Line().right(2.6).at(node.center)
        branch = elm.Dot()
        elm.Resistor().down().at(branch.center).length(2.2).label(
            "Rd\n0,68 Ω", loc="bottom", fontsize=SMALL
        )
        elm.Capacitor(polar=True).down().toy(0).label(
            "Cd\n100 \N{MICRO SIGN}F", loc="bottom", fontsize=SMALL
        )
        elm.Dot()
        elm.Line().right(2.0).at(branch.center)
        buck = elm.Ic(
            pins=[
                elm.IcPin(name="", side="left", slot="1/2"),
                elm.IcPin(name="", side="left", slot="2/2"),
            ],
            size=(3.0, 3.0),
            leadlen=0.0,
        )
        buck.anchor("inL2").label("buck\nP = 5,56 W\nconstante", fontsize=SMALL)
        elm.Line().down().at(buck.inL1).toy(0)
        elm.Line().left().tox(0)
        elm.Ground().theta(0).at((1.5, 0))
    return schem.to_svg(d)
