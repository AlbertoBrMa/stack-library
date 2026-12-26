"""Capítulo 14: el bloque reconstruido, un regulador ajustable de la familia 1117."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

OHM = "\N{OHM SIGN}"


def draw() -> str:
    with schem.drawing() as d:
        d.config(unit=2.5)
        j1 = elm.Dot(open=True).label("J1-1\n+5 V (USB)", loc="left")
        elm.Line().right(1.5)
        n_c1 = elm.Dot()
        elm.Line().right(1.5)
        u1 = (
            elm.Ic(
                pins=[
                    elm.IcPin(name="VIN", pin="3", side="left"),
                    elm.IcPin(name="VOUT", pin="2, 4", side="right"),
                    elm.IcPin(name="ADJ", pin="1", side="bottom"),
                ],
                size=(2.8, 1.6),
                pinspacing=1.0,
                edgepadW=0.8,
                plblsize=12,
            )
            .anchor("inL1")
            .label("U1\n1117 ajustable\nSOT-223", loc="top", ofst=0.2)
        )
        elm.Line().right(3.2).at(u1.VOUT)
        n_r1 = elm.Dot()
        elm.Line().right(2.0)
        n_c2 = elm.Dot()
        elm.Line().right(1.5)
        elm.Dot(open=True).label("+3,3 V", loc="right")
        ground_y = n_c1.center[1] - 5.0
        elm.Capacitor().down().at(n_c1.center).toy(ground_y).label("C1\n(sin marca)", loc="bottom")
        elm.Capacitor().down().at(n_c2.center).toy(ground_y).label("C2\n(sin marca)", loc="bottom")
        r1 = elm.Resistor().down().at(n_r1.center).length(2.5).label(
            f"R1  121\n120 {OHM}", loc="bottom")
        adj = elm.Dot().at(r1.end)
        elm.Line().left().at(adj.center).tox(u1.ADJ[0])
        elm.Line().up().toy(u1.ADJ[1])
        elm.Resistor().down().at(adj.center).toy(ground_y).label(f"R2  29A\n196 {OHM}",
                                                                 loc="bottom")
        rail = elm.Line().left().at((n_c2.center[0], ground_y)).tox(j1.center[0])
        elm.Dot(open=True).at(rail.end).label("J1-2\nmasa", loc="left")
        for x in (n_c1.center[0], n_r1.center[0]):
            elm.Dot().at((x, ground_y))
        elm.Label().at((u1.VOUT[0] + 0.2, n_r1.center[1] - 1.0)).label(
            "VOUT \N{MINUS SIGN} ADJ\n= 1,25 V", loc="right", color=schem.BLUE_LINE)
    return schem.to_svg(d)
