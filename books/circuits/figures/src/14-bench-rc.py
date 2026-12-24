"""Capítulo 14: la práctica de carga (9 V y 100 kΩ), con el multímetro en el condensador."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem
from figures.circuits_parts import battery

HEIGHT = 4.5


def draw() -> str:
    with schem.drawing() as d:
        cell = battery("9 V", HEIGHT)
        elm.Resistor().right().label("100 kΩ")
        top = elm.Dot()
        elm.Capacitor(polar=True).down().length(HEIGHT).label("100 \N{MICRO SIGN}F", loc="bottom")
        bottom = elm.Dot()
        elm.Line().left().tox(cell.start)
        elm.Ground().theta(0).at(cell.start).label("0 V", loc="left")
        elm.Line().right(d.unit * 0.8).at(top.center)
        jumper = elm.Dot()
        elm.Line().down().toy(bottom.center).linestyle("--").color(schem.GRAY).label(
            "cable para\ndescargar", loc="bottom", color=schem.GRAY, fontsize=12,
        )
        elm.Line().left().tox(bottom.center)
        elm.Dot()
        elm.Line().right(d.unit * 0.9).at(jumper.center)
        elm.Dot(open=True).label("multímetro (V)", loc="right")
        elm.Line().right(d.unit * 0.9).at((jumper.center.x, bottom.center.y))
        elm.Dot(open=True).label("multímetro (COM)", loc="right")
        elm.Dot().at((jumper.center.x, bottom.center.y))
    return schem.to_svg(d)
