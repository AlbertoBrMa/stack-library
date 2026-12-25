"""Capítulo 26: el buck de referencia con su lazo caliente y su lazo de salida."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

SMALL = 12
TOP = 5.0


def draw() -> str:
    with schem.drawing() as d:
        src = elm.SourceV().up().at((0, 0)).toy(TOP)
        elm.Label().at((-0.8, TOP / 2)).label("12 V", halign="right")
        elm.Line().right(3.2).at(src.end)
        n_in = elm.Dot()
        cin = elm.Capacitor().down().at(n_in.center).toy(0)
        elm.Label().at((n_in.center[0] - 0.4, TOP / 2)).label(
            "Cin\n22 \N{MICRO SIGN}F", halign="right", fontsize=SMALL
        )
        elm.Line().right(1.4).at(n_in.center)
        m1 = elm.PFet().up().anchor("source").label("M1", loc="top", fontsize=SMALL)
        elm.Line().right(1.4).at(m1.drain)
        sw = elm.Dot()
        elm.Label().at((sw.center[0] + 0.2, TOP - 0.45)).label(
            "sw: 0 ↔ 12 V", halign="left", fontsize=SMALL
        )
        d1 = (
            elm.Diode()
            .down()
            .at(sw.center)
            .toy(0)
            .reverse()
            .label("D1", loc="bottom", fontsize=SMALL)
        )
        lind = (
            elm.Inductor2()
            .right()
            .at(sw.center)
            .label("L  100 \N{MICRO SIGN}H", loc="top", fontsize=SMALL)
        )
        elm.Line().right(1.2)
        n_out = elm.Dot()
        cout = (
            elm.Capacitor()
            .down()
            .at(n_out.center)
            .toy(0)
            .label("Cout\n100 \N{MICRO SIGN}F", loc="bottom", fontsize=SMALL)
        )
        elm.Line().right(2.4).at(n_out.center)
        load = elm.Resistor().down().toy(0).label("5 Ω", loc="bottom", fontsize=SMALL)
        g1 = elm.Line().left().at((load.end[0], 0)).tox(n_out.center[0])
        g2 = elm.Line().left().tox(sw.center[0])
        g3 = elm.Line().left().tox(n_in.center[0])
        elm.Line().left().tox(0)
        elm.Ground().theta(0).at((1.6, 0))
        hot = elm.LoopCurrent([m1, d1, g3, cin], pad=0.35).color(schem.BLUE_LINE)
        hot.label("lazo\ncaliente", fontsize=SMALL, color=schem.BLUE_LINE)
        out = elm.LoopCurrent([lind, load, g1, d1], pad=0.35).color(schem.ORANGE)
        out.label("lazo de\nsalida", fontsize=SMALL, color=schem.ORANGE)
        del cout, g2
    return schem.to_svg(d)
