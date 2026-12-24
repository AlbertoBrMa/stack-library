"""Capítulo 12: la práctica de la mesa, un LED con 330 Ω en PB1 y un pulsador a masa en PD2."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem
from schemdraw.util import Point

SMALL = 12


def draw() -> str:
    pins = [
        elm.IcPin(name="PD2 (D2)", side="right", anchorname="PD2"),
        elm.IcPin(name="PB1 (D9)", side="right", anchorname="PB1"),
    ]
    with schem.drawing() as d:
        mcu = elm.Ic(pins=pins, pinspacing=1.6, edgepadH=0.6, size=(3.2, 3.2), plblsize=SMALL)
        mcu.label("ATmega328P", loc="top")
        elm.Line().right(0.6).at(mcu.PB1)
        elm.Resistor().right().length(2.2).label("330 Ω", fontsize=SMALL)
        elm.LED().right().length(1.8).label("LED rojo", loc="bottom", fontsize=SMALL)
        elm.Line().right(0.4)
        elm.Ground().theta(0)
        elm.Line().right(0.6).at(mcu.PD2)
        elm.Button().right().length(2.2).label("pulsador", loc="bottom", fontsize=SMALL)
        elm.Line().right(2.2)
        ground = elm.Ground().theta(0)
        note = "sin resistencia: pull-up interno"
        elm.Label().at(ground.start + Point((0.5, 0))).label(note, loc="right", fontsize=SMALL)
    return schem.to_svg(d)
