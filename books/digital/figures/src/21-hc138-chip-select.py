"""Capítulo 21: un 74HC138 genera el SS de tres esclavos SPI a partir de cuatro pines."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem
from schemdraw.util import Point

SMALL = 12

# schemdraw coloca las patillas de los lados izquierdo y derecho de abajo arriba.
HC138_PINS = [
    elm.IcPin(name="G1", pin="6", side="left"),
    elm.IcPin(name="G2B", pin="5", side="left", invert=True),
    elm.IcPin(name="G2A", pin="4", side="left", invert=True),
    elm.IcPin(name="C", pin="3", side="left"),
    elm.IcPin(name="B", pin="2", side="left"),
    elm.IcPin(name="A", pin="1", side="left"),
    elm.IcPin(name="Y2", pin="13", side="right", invert=True, slot="4/6"),
    elm.IcPin(name="Y1", pin="14", side="right", invert=True, slot="5/6"),
    elm.IcPin(name="Y0", pin="15", side="right", invert=True, slot="6/6"),
]

MCU_PINS = [
    elm.IcPin(name="PB2", side="right"),
    elm.IcPin(name="PC2", side="right"),
    elm.IcPin(name="PC1", side="right"),
    elm.IcPin(name="PC0", side="right"),
]


def draw() -> str:
    with schem.drawing() as d:
        mcu = elm.Ic(pins=MCU_PINS, pinspacing=1.2, edgepadH=0.6, size=(2.6, 4.8), plblsize=SMALL)
        mcu.label("ATmega328P", loc="top")
        chip = elm.Ic(pins=HC138_PINS, pinspacing=1.2, edgepadH=0.6, size=(3, 7.2), plblsize=SMALL)
        chip.at(mcu.PC0 + Point((3.4, 0))).anchor("A")
        chip.label("74HC138", loc="top")
        for src, dst in (("PC0", "A"), ("PC1", "B"), ("PC2", "C"), ("PB2", "G2A")):
            elm.Line().at(getattr(mcu, src)).to(getattr(chip, dst))
        elm.Line().left(1.2).at(chip.G2B)
        elm.Ground().theta(0)
        elm.Line().left(2.4).at(chip.G1)
        elm.Vdd().theta(0).label("+5 V")
        slaves = (("Y0", "de la flash"), ("Y1", "del convertidor"), ("Y2", "de la pantalla"))
        for pin, slave in slaves:
            elm.Line().right(1.6).at(getattr(chip, pin))
            elm.Dot(open=True).label(f"SS {slave}", loc="right", fontsize=SMALL)
        elm.Label().at(chip.G1 + Point((-4.0, -1.0))).label(
            "con PB2 a 1, todas las salidas a 1", fontsize=SMALL, color=schem.GRAY,
        )
    return schem.to_svg(d)
