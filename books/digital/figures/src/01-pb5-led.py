"""Capítulo 1: el LED de la placa Arduino en PB5 (D13), con su resistencia, hacia masa."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

SMALL = 12


def draw() -> str:
    with schem.drawing() as d:
        pins = [elm.IcPin(name="PB5 (D13)", side="right", anchorname="PB5")]
        mcu = elm.Ic(pins=pins, size=(3.2, 1.6), plblsize=SMALL).label("ATmega328P", loc="top")
        elm.Line().right(0.6).at(mcu.PB5)
        resistor = elm.Resistor().right().length(2.4).label("R", loc="top")
        resistor.label("según el modelo", loc="bottom", fontsize=SMALL)
        elm.LED().right().length(2).label("LED", loc="top")
        elm.Line().right(0.5)
        elm.Ground().theta(0).label("0 V", loc="right")
    return schem.to_svg(d)
