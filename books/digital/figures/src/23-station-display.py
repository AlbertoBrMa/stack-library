"""Capítulo 23: el display multiplexado de la estación (74HC595 por SPI y dos NPN)."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem
from schemdraw.util import Point

SMALL = 12

# schemdraw coloca las patillas de los lados izquierdo y derecho de abajo arriba.
MCU_PINS = [
    elm.IcPin(name="PB1 (D9)", side="right", anchorname="PB1"),
    elm.IcPin(name="PB0 (D8)", side="right", anchorname="PB0"),
    elm.IcPin(name="PB2 (D10)", side="right", anchorname="SS"),
    elm.IcPin(name="PB5 SCK (D13)", side="right", anchorname="SCK"),
    elm.IcPin(name="PB3 MOSI (D11)", side="right", anchorname="MOSI"),
]

HC595_PINS = [
    elm.IcPin(name="OE", pin="13", side="left", invert=True),
    elm.IcPin(name="RCLK", pin="12", side="left"),
    elm.IcPin(name="SRCLK", pin="11", side="left"),
    elm.IcPin(name="SER", pin="14", side="left"),
    elm.IcPin(name="SRCLR", pin="10", side="left", invert=True),
    elm.IcPin(name="QA…QH", pin="15, 1\u20137", side="right", slot="2/5", anchorname="Q"),
]

DISPLAY_PINS = [
    elm.IcPin(name="a…g, dp", side="left", anchorname="SEG"),
    elm.IcPin(name="dec.", side="bottom", anchorname="TENS"),
    elm.IcPin(name="uni.", side="bottom", anchorname="UNITS"),
]


def digit_driver(pin: Point, lead: float, base_y: float, base_x: float, cathode: Point) -> None:
    """Pin → 820 Ω → base del NPN; colector al cátodo común del dígito y emisor a masa."""
    elm.Line().right(lead).at(pin)
    elm.Line().down().toy(base_y)
    elm.Line().right().tox(base_x - 2.2)
    elm.Resistor().right().length(2.2).label("820 Ω", fontsize=SMALL)
    npn = elm.BjtNpn().theta(0).anchor("base")
    elm.Ground().theta(0).at(npn.emitter)
    elm.Line().up().at(npn.collector).toy(cathode.y)


def draw() -> str:
    with schem.drawing() as d:
        mcu = elm.Ic(pins=MCU_PINS, pinspacing=1.2, edgepadH=0.6, size=(4.2, 6.0), plblsize=SMALL)
        mcu.label("ATmega328P", loc="top")
        chip = elm.Ic(
            pins=HC595_PINS, pinspacing=1.2, edgepadH=0.6, size=(3.0, 6.0), plblsize=SMALL,
        )
        chip.at(mcu.MOSI + Point((3.6, 0))).anchor("SER")
        chip.label("74HC595", loc="top")
        for src, dst in (("MOSI", "SER"), ("SCK", "SRCLK"), ("SS", "RCLK")):
            elm.Line().at(getattr(mcu, src)).to(getattr(chip, dst))
        elm.Line().left(1.0).at(chip.SRCLR)
        elm.Vdd().theta(0).label("+5 V")
        elm.Line().left(1.0).at(chip.OE)
        elm.Ground().theta(0)
        elm.Line().right(0.6).at(chip.Q)
        elm.Resistor().right().length(2.2).label("8 \u00d7 470 Ω", fontsize=SMALL)
        display = elm.Ic(pins=DISPLAY_PINS, pinspacing=1.4, edgepadW=0.5, size=(2.8, 2.0),
                         plblsize=SMALL).anchor("SEG")
        display.label("display de 2 dígitos,\ncátodo común", loc="top", fontsize=SMALL)
        bottom = mcu.PB1.y - 1.4
        digit_driver(mcu.PB0, 1.6, bottom, display.TENS.x - 0.75, display.TENS)
        digit_driver(mcu.PB1, 0.8, bottom - 2.2, display.UNITS.x - 0.75, display.UNITS)
    return schem.to_svg(d)
