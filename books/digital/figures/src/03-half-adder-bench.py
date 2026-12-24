"""Capítulo 3, en la mesa: semisumador con un 74HC86 (S) y un 74HC08 (C), interruptores y LED."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem
from schemdraw.util import Point

SMALL = 12

# schemdraw coloca las patillas de los lados izquierdo y derecho de abajo arriba.
GATE_PINS = [
    elm.IcPin(name="1B", pin="2", side="left"),
    elm.IcPin(name="1A", pin="1", side="left"),
    elm.IcPin(name="1Y", pin="3", side="right"),
    elm.IcPin(name="VCC", pin="14", side="top"),
    elm.IcPin(name="GND", pin="7", side="bottom"),
]


def switch_input(start: Point, name: str) -> None:
    """+5 V, interruptor y resistencia de pull-down de 10 kΩ; el nodo es la entrada."""
    elm.Vdd().theta(0).at(start).label("+5 V")
    elm.Switch().down().at(start).length(1.6)
    node = elm.Dot()
    elm.Resistor().down().length(1.8).label("10 kΩ", loc="bottom", fontsize=SMALL)
    elm.Ground().theta(0)
    elm.Line().right(1).at(node.center)
    elm.Dot(open=True).label(name, loc="right")


def gate(origin: Point, name: str, output: str) -> None:
    chip = elm.Ic(pins=GATE_PINS, pinspacing=1, edgepadH=0.5, size=(2.6, 2.4), plblsize=SMALL)
    chip.at(origin).label(name, loc="top", ofst=(-0.9, 0.05))
    for pin, net in (("pin1", "A"), ("pin2", "B")):
        elm.Line().left(0.8).at(getattr(chip, pin))
        elm.Dot(open=True).label(net, loc="left")
    elm.Line().up(1.2).at(chip.VCC)
    top = elm.Dot()
    elm.Vdd().theta(0).label("+5 V")
    elm.Line().right(2).at(top.center)
    elm.Capacitor().down().length(1).label("100 nF", loc="bottom", fontsize=SMALL)
    elm.Ground().theta(0)
    elm.Ground().theta(0).at(chip.GND)
    elm.Label().at((chip.GND[0] + 0.6, chip.GND[1] - 0.5)).label(
        "patillas 4, 5, 9, 10, 12 y 13 a masa", halign="left", fontsize=SMALL, color=schem.GRAY,
    )
    elm.Line().right(0.5).at(chip.pin3)
    elm.Resistor().right().length(2.2).label("1 kΩ", fontsize=SMALL)
    elm.LED().right().length(1.8).label(output, fontsize=14)
    elm.Line().right(0.4)
    elm.Ground().theta(0)


def draw() -> str:
    with schem.drawing() as d:
        switch_input(Point((0, 3)), "A")
        switch_input(Point((3, 3)), "B")
        gate(Point((7.6, 0)), "74HC86", "S")
        gate(Point((7.6, -6.4)), "74HC08", "C")
    return schem.to_svg(d)
