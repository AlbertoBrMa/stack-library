"""Capítulo 2, en la mesa: un inversor del 74HC04 con un potenciómetro en la entrada y un LED."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

SMALL = 12
UNUSED = (("6A", "13"), ("5A", "11"), ("4A", "9"), ("3A", "5"), ("2A", "3"))

# schemdraw coloca las patillas de los lados izquierdo y derecho de abajo arriba.
HC04_PINS = [
    *(elm.IcPin(name=name, pin=pin, side="left") for name, pin in UNUSED),
    elm.IcPin(name="1A", pin="1", side="left"),
    elm.IcPin(name="1Y", pin="2", side="right", slot="6/6"),
    elm.IcPin(name="VCC", pin="14", side="top"),
    elm.IcPin(name="GND", pin="7", side="bottom"),
]


def draw() -> str:
    with schem.drawing() as d:
        chip = elm.Ic(pins=HC04_PINS, pinspacing=0.9, edgepadH=0.5, size=(3, 6), plblsize=SMALL)
        chip.label("74HC04", loc="top", ofst=(-0.9, 0.05))
        elm.Line().up(1.6).at(chip.VCC)
        top = elm.Dot()
        elm.MeterA().up().length(2).label("mA", loc="bottom", ofst=(0.25, 0))
        elm.Vdd().theta(0).label("+5 V")
        elm.Line().right(1.8).at(top.center)
        elm.Capacitor().down().length(1.2).label("100 nF", loc="bottom", fontsize=SMALL)
        elm.Ground().theta(0)
        elm.Ground().theta(0).at(chip.GND)
        bus_x = chip.pin3[0] - 0.8
        for _, pin in UNUSED:
            elm.Line().left().at(getattr(chip, f"pin{pin}")).tox(bus_x)
            elm.Dot()
        elm.Line().at((bus_x, chip.pin3[1])).toy(chip.pin13[1] - 0.8)
        elm.Ground().theta(0)
        elm.Label().at((bus_x - 0.35, chip.pin9[1])).label(
            "entradas\nsin usar", halign="right", fontsize=SMALL, color=schem.GRAY,
        )
        pot = elm.Potentiometer().up().flip().length(2.4).anchor("tap")
        pot.at((bus_x - 2.6, chip.pin1[1]))
        pot.label("10 kΩ", loc="top", fontsize=SMALL)
        elm.Line().right().at(pot.tap).to(chip.pin1)
        elm.Vdd().theta(0).at(pot.end).label("+5 V")
        elm.Ground().theta(0).at(pot.start)
        elm.Line().right(0.5).at(chip.pin2)
        elm.Resistor().right().length(2.2).label("1 kΩ", fontsize=SMALL)
        elm.LED().right().length(1.8).label("LED", fontsize=SMALL)
        elm.Line().right(0.4)
        elm.Ground().theta(0)
    return schem.to_svg(d)
