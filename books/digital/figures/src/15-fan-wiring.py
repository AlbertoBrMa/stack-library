"""Capítulo 15: el ventilador de cuatro hilos y los dos pulsadores, conectados al ATmega328P."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem
from schemdraw.util import Point

SMALL = 12

# schemdraw coloca las patillas de los lados izquierdo y derecho de abajo arriba.
MCU_PINS = [
    elm.IcPin(name="PD7 (D7)", side="right", anchorname="PD7"),
    elm.IcPin(name="PD4 (D4)", side="right", anchorname="PD4"),
    elm.IcPin(name="PD3 (D3)", side="right", anchorname="PD3"),
    elm.IcPin(name="PB0 (D8)", side="right", anchorname="PB0"),
]

FAN_PINS = [
    elm.IcPin(name="PWM", side="left", anchorname="PWM"),
    elm.IcPin(name="tacómetro", side="left", anchorname="TACH"),
    elm.IcPin(name="+5 V (rojo)", side="top", anchorname="VCC"),
    elm.IcPin(name="masa (negro)", side="bottom", anchorname="GND"),
]


def button_to_ground(start: Point, label: str) -> None:
    elm.Line().right(3.4).at(start)
    elm.Button().right().length(2).label(label, fontsize=SMALL)
    elm.Line().right(0.4)
    elm.Ground().theta(0)


def draw() -> str:
    with schem.drawing() as d:
        mcu = elm.Ic(pins=MCU_PINS, pinspacing=1.2, edgepadH=0.6, size=(3.6, 4.8), plblsize=SMALL)
        mcu.label("ATmega328P", loc="top")
        fan = elm.Ic(
            pins=FAN_PINS, pinspacing=1.2, edgepadH=1.0, size=(4.2, 3.6), plblsize=SMALL,
        )
        fan.at(mcu.PB0 + Point((5.6, 0))).anchor("TACH")
        fan.label("ventilador 5 V", loc="top", ofst=(-1.9, 0.1))
        tach = mcu.PB0 + Point((2.2, 0))
        elm.Line().at(fan.TACH).to(tach).label("pulsos", loc="bottom", fontsize=SMALL)
        elm.Arrow().at(tach).to(mcu.PB0)
        elm.Dot().at(tach)
        elm.Resistor().up().length(3.0).at(tach).label("10 kΩ", loc="bottom", fontsize=SMALL)
        top = elm.Dot()
        elm.Vdd().theta(0).label("+5 V")
        elm.Line().right().at(top.center).tox(fan.VCC)
        elm.Line().down().toy(fan.VCC)
        elm.Arrow().at(mcu.PD3).to(fan.PWM).label("PWM 25 kHz", fontsize=SMALL)
        elm.Ground().theta(0).at(fan.GND)
        button_to_ground(mcu.PD4, "subir")
        button_to_ground(mcu.PD7, "bajar")
        elm.Label().at(mcu.PD7 + Point((1.7, -0.9))).label(
            "pull-ups internos en PD4 y PD7", fontsize=SMALL, color=schem.GRAY,
        )
    return schem.to_svg(d)
