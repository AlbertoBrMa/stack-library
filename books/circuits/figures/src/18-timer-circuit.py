"""Capítulo 18: el temporizador, R1 de 100 kΩ que carga C1 y S1 con R3 que lo descarga."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem
from figures.circuits_parts import battery

HEIGHT = 5.4


def draw() -> str:
    with schem.drawing() as d:
        cell = battery("9 V", HEIGHT)
        elm.Dot().label("+9 V", loc="left")
        elm.Resistor().right().label("R1").label("100 kΩ", loc="bottom")
        c_top = elm.Dot()
        cap = elm.Capacitor(polar=True).down().length(HEIGHT).label("C1")
        cap.label("100 \N{MICRO SIGN}F", loc="bottom")
        c_bottom = elm.Dot()
        elm.Line().left().tox(cell.start)
        elm.Ground().theta(0).at(cell.start).label("GND", loc="left")
        elm.Line().right(d.unit * 1.2).at(c_top.center)
        s_top = elm.Dot()
        elm.Resistor().down().length(HEIGHT / 2).label("R3", loc="bottom").label("1 kΩ")
        elm.Button().down().length(HEIGHT / 2).label("pulsador S1", loc="bottom")
        s_bottom = elm.Dot()
        elm.Line().left().tox(c_bottom.center)
        elm.Line().right(d.unit * 0.9).at(s_top.center)
        elm.Dot(open=True).label("(V) multímetro", loc="right")
        elm.Line().right(d.unit * 0.9).at(s_bottom.center)
        elm.Dot(open=True).label("(COM)", loc="right")
    return schem.to_svg(d)
