"""Capítulo 15: las bobinas con su diodo y la sonda DRV5055A1 conectada al ADC0 del ATmega."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

SMALL = 12
MCU_PINS = [
    elm.IcPin(name="PC0 (ADC0)", side="left", slot="2/2", anchorname="ADC0"),
    elm.IcPin(name="AVCC", side="left", slot="1/2", anchorname="AVCC"),
]
SENSOR_PINS = [
    elm.IcPin(name="VCC", pin="1", side="top"),
    elm.IcPin(name="GND", pin="2", side="bottom"),
    elm.IcPin(name="OUT", pin="3", side="right"),
]
PROBE_ORIGIN = (0.0, -7.0)
CAP_RUN = 3.0
NAME_INSET = 2.9      # el nombre del chip, a la izquierda del rótulo OUT


def coils() -> None:
    source = elm.SourceI().up().label("≤ 2 A\n≤ 12 V", loc="bottom", fontsize=SMALL)
    elm.MeterA().right()
    elm.Line().right(1.0)
    top = elm.Dot()
    elm.Inductor2().down().length(1.6).label("L1 2,42 Ω", loc="bottom", fontsize=SMALL)
    elm.Inductor2().down().length(1.6).label("L2 2,42 Ω", loc="bottom", fontsize=SMALL)
    bottom = elm.Dot()
    elm.Line().left().tox(source.start)
    elm.Line().right(2.6).at(top.center)
    elm.Diode().down().toy(bottom.center).reverse().label("1N5408", loc="bottom", fontsize=SMALL)
    elm.Line().left().tox(bottom.center)


def probe() -> None:
    hall = elm.Ic(pins=SENSOR_PINS, size=(4.2, 2.2), plblsize=SMALL)
    hall.theta(0).at(PROBE_ORIGIN)
    elm.Label().at((hall.OUT.x - NAME_INSET, hall.OUT.y)).label("DRV5055A1")
    elm.Line().up(0.8).at(hall.VCC)
    top = elm.Dot()
    elm.Vdd().theta(0).label("+5 V")
    elm.Line().left(CAP_RUN).at(top.center)
    cap = elm.Capacitor().down().toy(hall.GND.y - 0.8).label("100 nF", loc="top", fontsize=SMALL)
    elm.Ground().theta(0)
    elm.Line().down(0.8).at(hall.GND)
    elm.Line().left().tox(cap.end)
    elm.Resistor().right().at(hall.OUT).label("1 kΩ", fontsize=SMALL)
    mcu = elm.Ic(pins=MCU_PINS, size=(3.4, 2.0), label="ATmega328P", leadlen=0.6, plblsize=SMALL)
    mcu.anchor("ADC0")
    elm.Line().left(0.8).at(mcu.AVCC)
    elm.Line().down(0.6)
    elm.Label().label("AVCC = +5 V", loc="bottom", fontsize=SMALL)


def draw() -> str:
    with schem.drawing() as d:
        coils()
        probe()
    return schem.to_svg(d)
