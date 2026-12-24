"""Capítulo 25: el rectificador en puente (D1 a D4) con el condensador de filtrado y la carga."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

LEG = 2.7
WIDTH = 5.4


def draw() -> str:
    with schem.drawing() as d:
        elm.Diode().up().length(LEG).at((0, 0)).label("D3")
        a = elm.Dot().label("borne a", loc="left")
        elm.Diode().up().length(LEG).label("D1")
        elm.Diode().up().length(LEG).at((WIDTH, 0)).label("D4", loc="bottom")
        b = elm.Dot().label("borne b", loc="right")
        elm.Diode().up().length(LEG).label("D2", loc="bottom")
        elm.SourceSin().right().at(a.center).to(b.center).label("9 V ef", loc="bottom").label(
            "adaptador",
        )
        elm.Line().at((0, 2 * LEG)).to((WIDTH + 4.8, 2 * LEG))
        elm.Dot().at((WIDTH, 2 * LEG))
        elm.Dot().at((WIDTH + 2.4, 2 * LEG)).label("sal", loc="top")
        elm.Line().at((0, 0)).to((WIDTH + 4.8, 0))
        elm.Dot().at((WIDTH, 0))
        elm.Ground().theta(0).at((WIDTH / 2, 0)).label("0 V", loc="right")
        elm.Capacitor(polar=True).down().at((WIDTH + 2.4, 2 * LEG)).to((WIDTH + 2.4, 0)).label(
            "C1\n1000 \N{MICRO SIGN}F", loc="bottom",
        )
        elm.Dot().at((WIDTH + 2.4, 0))
        elm.Resistor().down().at((WIDTH + 4.8, 2 * LEG)).to((WIDTH + 4.8, 0)).label(
            "RL\n100 Ω", loc="bottom",
        )
    return schem.to_svg(d)
