"""Capítulo 18: el termostato (divisor con NTC en ADC0, MOSFET con el ventilador y pulsadores)."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem
from schemdraw.util import Point

SMALL = 12

# schemdraw coloca las patillas de los lados izquierdo y derecho de abajo arriba.
MCU_PINS = [
    elm.IcPin(name="PC0 / ADC0 (A0)", side="left", slot="2/2", anchorname="ADC0"),
    elm.IcPin(name="PB1 (D9)", side="right", slot="1/2", anchorname="PB1"),
    elm.IcPin(name="PD2", side="bottom", anchorname="PD2"),
    elm.IcPin(name="PD3", side="bottom", anchorname="PD3"),
]


def button_to_ground(start: Point, label: str, side: str) -> None:
    elm.Button().down().length(1.6).at(start).label(label, loc=side, fontsize=SMALL)
    elm.Ground().theta(0)


def sensor(adc: Point) -> None:
    """NTC arriba y 10 kΩ al 1 % abajo, con 100 nF en paralelo con la resistencia fija."""
    node = adc + Point((-2.4, 0))
    elm.Line().at(adc).to(node)
    elm.Dot().at(node)
    elm.Thermistor().up().length(2.4).at(node).label("NTC 10 kΩ", loc="top", fontsize=SMALL)
    elm.Vdd().theta(0).label("+5 V")
    elm.Resistor().down().length(2.4).at(node).label("10 kΩ 1 %", loc="bottom", fontsize=SMALL)
    elm.Dot()
    elm.Ground().theta(0)
    elm.Line().left(1.8).at(node)
    elm.Capacitor().down().length(2.4).label("100 nF", loc="top", fontsize=SMALL)
    elm.Line().right(1.8)


def load(pb1: Point) -> None:
    """Puerta con 100 Ω en serie y 100 kΩ a masa; ventilador y diodo entre +5 V y el drenador."""
    elm.Resistor().right().length(2.0).at(pb1).label("100 Ω", fontsize=SMALL)
    gate = elm.Dot()
    elm.Resistor().down().length(2.2).at(gate.center).label("100 kΩ", loc="bottom", fontsize=SMALL)
    elm.Ground().theta(0)
    elm.Line().right(0.8).at(gate.center)
    fet = elm.NFet().reverse().anchor("gate")
    fet.label("MOSFET N\nde nivel lógico", loc="right", fontsize=SMALL)
    elm.Ground().theta(0).at(fet.source)
    elm.Line().up(0.4).at(fet.drain)
    drain = elm.Dot()
    elm.Motor().up().length(2.2).label("ventilador 5 V", loc="top", fontsize=SMALL)
    top = elm.Dot()
    elm.Vdd().theta(0).label("+5 V")
    elm.Line().right(1.4).at(drain.center)
    elm.Diode().up().length(2.2).label("diodo", loc="bottom", fontsize=SMALL)
    elm.Line().to(top.center)


def draw() -> str:
    with schem.drawing() as d:
        mcu = elm.Ic(pins=MCU_PINS, pinspacing=1.4, edgepadH=0.6, size=(4.4, 3.4), plblsize=SMALL)
        mcu.label("ATmega328P", loc="top")
        sensor(mcu.ADC0)
        button_to_ground(mcu.PD2, "subir (D2)", "top")
        button_to_ground(mcu.PD3, "bajar (D3)", "bottom")
        load(mcu.PB1)
    return schem.to_svg(d)
