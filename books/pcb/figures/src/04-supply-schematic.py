"""Capítulo 4: la fuente regulada dibujada con orden (entrada a la izquierda, masa abajo)."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

MU = "\N{MICRO SIGN}"
OHM = "\N{OHM SIGN}"


def draw() -> str:
    with schem.drawing() as d:
        d.config(unit=2.5)
        j1 = elm.Dot(open=True).label("J1\n9 V\n(6\N{EN DASH}26 V)", loc="left")
        elm.Line().right(1.5)
        tp1 = elm.Dot().label("TP1 VIN", loc="top", color=schem.BLUE_LINE)
        elm.Line().right(1.5)
        n_c1 = elm.Dot()
        elm.Line().right(1.5)
        u1 = (
            elm.Ic(
                pins=[
                    elm.IcPin(name="IN", pin="1", side="left"),
                    elm.IcPin(name="OUT", pin="3", side="right"),
                    elm.IcPin(name="GND", pin="2", side="bottom"),
                ],
                size=(2.6, 1.6),
                pinspacing=1.0,
                edgepadW=0.8,
                plblsize=12,
            )
            .anchor("inL1")
            .label("U1\nLM2940CT-5.0", loc="top", ofst=0.2)
        )
        elm.Line().right(1.2).at(u1.OUT)
        n_c2 = elm.Dot()
        elm.Line().right(1.8)
        n_r = elm.Dot()
        elm.Line().right(1.5)
        tp2 = elm.Dot().label("TP2 +5V", loc="top", color=schem.BLUE_LINE)
        elm.Line().right(1.2)
        elm.Dot(open=True).label("J2\n+5 V\n1 A", loc="right")
        ground_y = n_c1.center[1] - 4.2
        elm.Capacitor().down().at(n_c1.center).toy(ground_y + 0.0).label(
            f"C1\n0,47 {MU}F\n50 V X7R", loc="bottom"
        )
        elm.Capacitor(polar=True).down().at(n_c2.center).toy(ground_y).label(
            f"C2\n47 {MU}F 35 V\nESR 0,1\N{EN DASH}1 {OHM}", loc="bottom"
        )
        elm.Resistor().down().at(n_r.center).length(2.1).label(f"R1\n1 k{OHM}\n¼ W", loc="bottom")
        elm.LED().down().toy(ground_y).label("D1\nverde", loc="bottom")
        elm.Line().down().at(u1.GND).toy(ground_y)
        rail = elm.Line().left().at((tp2.center[0], ground_y)).tox(j1.center[0])
        elm.Dot(open=True).at(rail.end).label("J1 GND", loc="left")
        elm.Dot().at((u1.GND[0], ground_y))
        elm.Dot().at((n_c1.center[0], ground_y))
        elm.Dot().at((n_c2.center[0], ground_y))
        elm.Dot().at((n_r.center[0], ground_y))
        elm.Ground().theta(0).at((u1.GND[0], ground_y))
        elm.Dot().at((tp1.center[0], ground_y)).label(
            "TP3 GND", loc="bottom", color=schem.BLUE_LINE
        )
        elm.Line().right(1.2).at((tp2.center[0], ground_y))
        elm.Dot(open=True).label("J2 GND", loc="right")
    return schem.to_svg(d)
