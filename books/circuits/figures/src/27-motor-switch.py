"""Capítulo 27: el motor en el lado bajo de un IRLZ44N, con su diodo, condensadores y pulsador."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem
from figures.circuits_parts import battery
from schemdraw.util import Point

SMALL = 12
HEIGHT = 7.8
LOAD = 3.0
COLUMN = 2.4


def draw() -> str:
    with schem.drawing() as d:
        cell = battery("pilas\n6 V", HEIGHT)
        elm.Dot().label("+6 V", loc="left")
        elm.Line().right(COLUMN)
        bulk = elm.Dot()
        elm.Line().right(COLUMN)
        press = elm.Dot()
        elm.Line().right(COLUMN * 2)
        motor_top = elm.Dot()
        elm.Line().right(COLUMN)
        cap_top = elm.Dot()
        elm.Line().right(COLUMN)
        elm.Diode().down().length(LOAD).label("D1\n(cátodo\narriba)", loc="bottom")
        elm.Line().left(COLUMN)
        cap_bottom = elm.Dot()
        elm.Line().left(COLUMN)
        drain = elm.Dot().label("D", loc="left", fontsize=SMALL)
        elm.Motor().down().at(motor_top.center).toy(drain.center).label("motor M", loc="top")
        cap = elm.Capacitor().down().at(cap_top.center).toy(cap_bottom.center)
        cap.label("100 nF", loc="bottom")
        q = elm.AnalogNFet(bulk=True).right().reverse().anchor("drain").at(drain.center)
        elm.Label().at(q.bulk + Point((0.8, 0))).label("IRLZ44N", halign="left")
        elm.Line().right(0.4).at(q.bulk)
        elm.Line().down().toy(q.source)
        elm.Line().left(0.4)
        elm.Line().down().at(q.source).toy(cell.start)
        elm.Line().left().tox(cell.start)
        elm.Ground().theta(0).at(cell.start).label("0 V", loc="left")
        reservoir = elm.Capacitor(polar=True).down().at(bulk.center).toy(cell.start)
        reservoir.label("470 \N{MICRO SIGN}F")
        elm.Dot()
        elm.Button().down().length(2.4).at(press.center).label("pulsador", loc="top", ofst=0.3)
        elm.Line().down().toy(q.gate)
        elm.Resistor().right().length(2.4).label("100 Ω")
        node = elm.Dot()
        elm.Line().right().tox(q.gate)
        elm.Label().at(q.gate).label("G", loc="top", ofst=(-0.3, 0.05), fontsize=SMALL)
        elm.Label().at(q.source).label("S", loc="left", ofst=(-0.1, -0.3), fontsize=SMALL)
        elm.Resistor().down().at(node.center).toy(cell.start).label("100 kΩ", loc="bottom")
        elm.Dot()
    return schem.to_svg(d)
