"""Capítulo 4, en la mesa: contador de 4 bits con un 74HC161 y un LED por salida."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem
from schemdraw.util import Point

SMALL = 12
TO_VCC = ("1", "9", "7", "10")  # CLR', LOAD', ENP y ENT
TO_GND = ("3", "4", "5", "6")  # A a D
OUTPUTS = (("14", "bit 0"), ("13", "bit 1"), ("12", "bit 2"), ("11", "bit 3"))

# schemdraw coloca las patillas de los lados izquierdo y derecho de abajo arriba.
HC161_PINS = [
    elm.IcPin(name="D", pin="6", side="left"),
    elm.IcPin(name="C", pin="5", side="left"),
    elm.IcPin(name="B", pin="4", side="left"),
    elm.IcPin(name="A", pin="3", side="left"),
    elm.IcPin(name="CLK", pin="2", side="left"),
    elm.IcPin(name="ENT", pin="10", side="left"),
    elm.IcPin(name="ENP", pin="7", side="left"),
    elm.IcPin(name="LOAD", pin="9", side="left", invert=True),
    elm.IcPin(name="CLR", pin="1", side="left", invert=True),
    elm.IcPin(name="RCO", pin="15", side="right", slot="1/9"),
    elm.IcPin(name="QD", pin="11", side="right", slot="3/9"),
    elm.IcPin(name="QC", pin="12", side="right", slot="5/9"),
    elm.IcPin(name="QB", pin="13", side="right", slot="7/9"),
    elm.IcPin(name="QA", pin="14", side="right", slot="9/9"),
    elm.IcPin(name="VCC", pin="16", side="top"),
    elm.IcPin(name="GND", pin="8", side="bottom"),
]


def tie(chip: elm.Ic, pins: tuple[str, ...], x: float) -> Point:
    """Une varias patillas del lado izquierdo con una línea vertical en `x`; devuelve su extremo."""
    for pin in pins:
        elm.Line().left().at(getattr(chip, f"pin{pin}")).tox(x)
        elm.Dot()
    ys = [getattr(chip, f"pin{pin}")[1] for pin in pins]
    elm.Line().at(Point((x, min(ys)))).toy(max(ys))
    return Point((x, max(ys)))


def draw() -> str:
    with schem.drawing() as d:
        chip = elm.Ic(pins=HC161_PINS, pinspacing=0.9, edgepadH=0.5, size=(3, 9), plblsize=SMALL)
        chip.label("74HC161", loc="top", ofst=(-0.9, 0.05))
        top = tie(chip, TO_VCC, chip.pin1[0] - 0.8)
        elm.Line().up(0.6).at(top)
        elm.Vdd().theta(0).label("+5 V")
        gnd_x = chip.pin1[0] - 0.8
        for pin in TO_GND:
            elm.Line().left().at(getattr(chip, f"pin{pin}")).tox(gnd_x)
            elm.Dot()
        elm.Line().at(Point((gnd_x, chip.pin3[1]))).toy(chip.pin6[1] - 0.6)
        elm.Ground().theta(0)
        elm.Line().left(2.4).at(chip.pin2)
        elm.Dot(open=True).label("reloj\n(555 o 74HC14)", loc="left", fontsize=SMALL)
        elm.Line().up(1.2).at(chip.VCC)
        vcc = elm.Dot()
        elm.Vdd().theta(0).label("+5 V")
        elm.Line().right(2.2).at(vcc.center)
        elm.Capacitor().down().length(1).label("100 nF", loc="bottom", fontsize=SMALL)
        elm.Ground().theta(0)
        elm.Ground().theta(0).at(chip.GND)
        for pin, bit in OUTPUTS:
            elm.Line().right(0.5).at(getattr(chip, f"pin{pin}"))
            elm.Resistor().right().length(2).label("1 kΩ", fontsize=SMALL)
            elm.LED().right().length(1.6).label(bit, loc="bottom", fontsize=SMALL)
            elm.Line().right(0.4)
            elm.Ground().theta(0)
        elm.Line().right(0.8).at(chip.pin15)
        elm.Dot(open=True).label("sin usar", loc="right", fontsize=SMALL, color=schem.GRAY)
    return schem.to_svg(d)
