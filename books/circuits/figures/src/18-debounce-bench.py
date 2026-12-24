"""Capítulo 18: el antirrebote de la mesa, R4 de 10 kΩ, el pulsador S1 en el nodo a, y R2 con C."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem
from figures.circuits_parts import battery

HEIGHT = 4.5


def draw() -> str:
    with schem.drawing() as d:
        cell = battery("4,5 V", HEIGHT)
        elm.Dot().label("+4,5 V", loc="left")
        elm.Resistor().right().label("R4").label("10 kΩ", loc="bottom")
        a = elm.Dot().label("a", loc="top")
        elm.Button().down().length(HEIGHT).label("S1", loc="top")
        a_bottom = elm.Dot()
        elm.Line().left().tox(cell.start)
        elm.Ground().theta(0).at(cell.start).label("GND", loc="left")
        elm.Resistor().right().at(a.center).label("R2")
        out = elm.Dot()
        elm.Capacitor().down().length(HEIGHT).label("C", loc="bottom")
        out_bottom = elm.Dot()
        elm.Line().left().tox(a_bottom.center)
        elm.Line().right(d.unit * 0.9).at(out.center)
        elm.Dot(open=True).label("salida (V) multímetro", loc="right")
        elm.Line().right(d.unit * 0.9).at(out_bottom.center)
        elm.Dot(open=True).label("(COM)", loc="right")
    return schem.to_svg(d)
