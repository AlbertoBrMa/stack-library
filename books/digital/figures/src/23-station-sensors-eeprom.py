"""Capítulo 23: los sensores (NTC y LDR en divisores) y la EEPROM 24C02 de la estación."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem
from schemdraw.util import Point

SMALL = 12

# schemdraw coloca las patillas de los lados izquierdo y derecho de abajo arriba.
MCU_PINS = [
    elm.IcPin(name="PC1 (A1)", side="left", slot="1/4", anchorname="PC1"),
    elm.IcPin(name="PC0 (A0)", side="left", slot="4/4", anchorname="PC0"),
    elm.IcPin(name="PC5 SCL (A5)", side="right", slot="2/4", anchorname="SCL"),
    elm.IcPin(name="PC4 SDA (A4)", side="right", slot="3/4", anchorname="SDA"),
]

EEPROM_PINS = [
    elm.IcPin(name="SCL", pin="6", side="left", slot="1/2"),
    elm.IcPin(name="SDA", pin="5", side="left", slot="2/2"),
    elm.IcPin(name="WP", pin="7", side="right"),
    elm.IcPin(name="A2", pin="3", side="right"),
    elm.IcPin(name="A1", pin="2", side="right"),
    elm.IcPin(name="A0", pin="1", side="right"),
    elm.IcPin(name="VCC", pin="8", side="top"),
    elm.IcPin(name="GND", pin="4", side="bottom"),
]


def divider(pin: Point, run: float, sensor: type[elm.Element], top: str, bottom: str) -> None:
    """Sensor de +5 V al nudo y resistencia fija del nudo a masa; el nudo, a la patilla."""
    node = pin + Point((-run, 0))
    elm.Line().at(pin).to(node)
    elm.Dot().at(node)
    sensor().up().length(2.0).at(node).label(top, loc="top", fontsize=SMALL)
    elm.Vdd().theta(0).label("+5 V")
    elm.Resistor().down().length(1.8).at(node).label(bottom, loc="top", fontsize=SMALL)
    elm.Ground().theta(0)


def eeprom(chip: elm.Ic) -> None:
    """VCC a +5 V con 100 nF de desacoplo; GND, A0, A1, A2 y WP a masa."""
    elm.Line().up(1.6).at(chip.VCC)
    top = elm.Dot()
    elm.Vdd().theta(0).label("+5 V")
    elm.Line().right(1.4).at(top.center)
    elm.Capacitor().down().length(1.0).label("100 nF", loc="bottom", fontsize=SMALL)
    elm.Ground().theta(0)
    elm.Ground().theta(0).at(chip.GND)
    rail_x = chip.A0.x + 0.6
    for name in ("A0", "A1", "A2", "WP"):
        elm.Line().right().at(getattr(chip, name)).tox(rail_x)
    elm.Line().at((rail_x, chip.A0.y)).to((rail_x, chip.WP.y - 0.6))
    elm.Ground().theta(0)


def bus_line(start: Point, end: Point, pull_x: float, rail_y: float) -> None:
    """Línea del bus con su pull-up de 4,7 kΩ y un codo para llegar a la altura de la patilla."""
    corner_x = end.x - 0.8
    elm.Line().at(start).to((corner_x, start.y))
    elm.Line().to((corner_x, end.y))
    elm.Line().to(end)
    elm.Dot().at((pull_x, start.y))
    elm.Resistor().up().at((pull_x, start.y)).toy(rail_y).label(
        "4,7 kΩ", loc="bottom", fontsize=SMALL,
    )
    elm.Vdd().theta(0).label("+5 V")


def draw() -> str:
    with schem.drawing() as d:
        mcu = elm.Ic(pins=MCU_PINS, pinspacing=1.0, edgepadH=0.5, size=(3.4, 4.2), plblsize=SMALL)
        mcu.theta(0).label("ATmega328P", loc="top")
        divider(mcu.PC0, 1.4, elm.Thermistor, "NTC 10 kΩ", "10 kΩ 1 %")
        divider(mcu.PC1, 4.0, elm.Photoresistor, "LDR", "2,2 kΩ")
        chip = elm.Ic(pins=EEPROM_PINS, pinspacing=0.8, edgepadH=0.6, size=(2.8, 3.4),
                      plblsize=SMALL)
        chip.theta(0).at(mcu.SDA + Point((4.8, 0.4))).anchor("SDA")
        chip.label("24C02", loc="top", ofst=(-0.9, 0.05))
        rail_y = mcu.SDA.y + 2.6
        bus_line(mcu.SDA, chip.SDA, mcu.SDA.x + 0.8, rail_y)
        bus_line(mcu.SCL, chip.SCL, mcu.SCL.x + 2.7, rail_y)
        eeprom(chip)
    return schem.to_svg(d)
