"""Capítulo 21: el 74HC595 gobernado por el SPI del ATmega328P, con un LED por salida."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem
from schemdraw.util import Point

SMALL = 12

# schemdraw coloca las patillas de los lados izquierdo y derecho de abajo arriba.
HC595_PINS = [
    elm.IcPin(name="OE", pin="13", side="left", invert=True),
    elm.IcPin(name="RCLK", pin="12", side="left"),
    elm.IcPin(name="SRCLK", pin="11", side="left"),
    elm.IcPin(name="SER", pin="14", side="left"),
    elm.IcPin(name="SRCLR", pin="10", side="left", invert=True),
    elm.IcPin(name="QH'", pin="9", side="right"),
    elm.IcPin(name="QH", pin="7", side="right"),
    elm.IcPin(name="QB", pin="1", side="right"),
    elm.IcPin(name="QA", pin="15", side="right"),
    elm.IcPin(name="VCC", pin="16", side="top"),
    elm.IcPin(name="GND", pin="8", side="bottom"),
]

MCU_PINS = [
    elm.IcPin(name="PB2 SS (D10)", side="right", anchorname="SS"),
    elm.IcPin(name="PB5 SCK (D13)", side="right", anchorname="SCK"),
    elm.IcPin(name="PB3 MOSI (D11)", side="right", anchorname="MOSI"),
]


def led_to_ground(start: Point) -> None:
    elm.Line().right(0.6).at(start)
    elm.Resistor().right().length(2.2).label("470 Ω", fontsize=SMALL)
    elm.LED().right().length(1.8)
    elm.Line().right(0.4)
    elm.Ground().theta(0)


def supply(chip: elm.Ic) -> None:
    """VCC a +5 V con su condensador de desacoplo de 100 nF, y GND a masa."""
    elm.Line().up(1.6).at(chip.VCC)
    top = elm.Dot()
    elm.Vdd().theta(0).label("+5 V")
    elm.Line().right(2.2).at(top.center)
    elm.Capacitor().down().length(1.2).label("100 nF", loc="bottom", fontsize=SMALL)
    elm.Ground().theta(0)
    elm.Ground().theta(0).at(chip.GND)


def draw() -> str:
    with schem.drawing() as d:
        mcu = elm.Ic(pins=MCU_PINS, pinspacing=1.2, edgepadH=0.6, size=(4.4, 3.6), plblsize=SMALL)
        mcu.label("ATmega328P", loc="top")
        chip = elm.Ic(pins=HC595_PINS, pinspacing=1.2, edgepadH=0.6, size=(4, 7.2), plblsize=SMALL)
        chip.at(mcu.MOSI + Point((4.6, 0))).anchor("SER")
        chip.label("74HC595", loc="top", ofst=(-1.1, 0.05))
        for src, dst in (("MOSI", "SER"), ("SCK", "SRCLK"), ("SS", "RCLK")):
            elm.Line().at(getattr(mcu, src)).to(getattr(chip, dst))
        elm.Line().left(1.2).at(chip.SRCLR)
        elm.Vdd().theta(0).label("+5 V")
        elm.Line().left(1.2).at(chip.OE)
        elm.Ground().theta(0)
        supply(chip)
        for pin in (chip.QA, chip.QB, chip.QH):
            led_to_ground(pin)
        elm.Line().right(1.2).at(chip.pin9)
        elm.Dot(open=True).label("al siguiente 595", loc="right", fontsize=SMALL)
    return schem.to_svg(d)
