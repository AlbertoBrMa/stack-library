"""Capítulo 22: el bus I2C, dos líneas de drenador abierto con sus pull-ups y tres chips."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem
from schemdraw.util import Point

SMALL = 12
SDA_Y = 0.0
SCL_Y = -1.2
RAIL_Y = 2.6
END_X = 14.6
DEVICES = [
    (4.4, "ATmega328P", "(maestro)"),
    (8.2, "24C02", "(0x50)"),
    (12.0, "sensor", "(0x48)"),
]


def device(x: float, name: str, detail: str) -> None:
    pins = [
        elm.IcPin(name="SDA", side="top", anchorname="SDA"),
        elm.IcPin(name="SCL", side="top", anchorname="SCL"),
    ]
    chip = elm.Ic(pins=pins, size=(2.6, 1.6), plblsize=SMALL, pinspacing=1.2).theta(0)
    chip.at(Point((x, SCL_Y - 0.6))).anchor("SDA")
    chip.label(f"{name}\n{detail}", loc="center", ofst=(0, -0.2), fontsize=SMALL)
    elm.Line().at(chip.SDA).toy(SDA_Y)
    elm.Dot()
    elm.Line().at(chip.SCL).toy(SCL_Y)
    elm.Dot()


def draw() -> str:
    with schem.drawing() as d:
        elm.Line().at((0, SDA_Y)).to((END_X, SDA_Y)).label("SDA", loc="left")
        elm.Label().at((END_X + 0.5, SDA_Y)).label("…")
        elm.Line().at((0, SCL_Y)).to((END_X, SCL_Y)).label("SCL", loc="left")
        elm.Label().at((END_X + 0.5, SCL_Y)).label("…")
        for x, line_y in ((1.4, SDA_Y), (2.8, SCL_Y)):
            elm.Dot().at((x, line_y))
            elm.Resistor().up().at((x, line_y)).toy(RAIL_Y).label("Rp", loc="bottom")
        elm.Dot().at((1.4, RAIL_Y))
        elm.Line().at((1.4, RAIL_Y)).to((2.8, RAIL_Y))
        elm.Line().left(0.6).at((1.4, RAIL_Y))
        elm.Vdd().theta(0).label("+5 V")
        for x, name, detail in DEVICES:
            device(x, name, detail)
    return schem.to_svg(d)
