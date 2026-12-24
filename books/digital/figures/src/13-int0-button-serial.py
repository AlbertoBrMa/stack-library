"""Capítulo 13: un pulsador en PD2 (INT0) con el pull-up interno, y la UART hacia el PC."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
import schemdraw.flow as flow
from figures import schem

SMALL = 12


def box(text: str, width: float) -> flow.Box:
    """Caja con su nombre dentro (el adaptador USB-serie, el PC)."""
    block = flow.Box(w=width, h=0.9)
    block.label(text)
    return block


def draw() -> str:
    pins = [
        elm.IcPin(name="PD1 (TXD)", side="right", anchorname="TXD"),
        elm.IcPin(name="PD2 (D2)", side="right", anchorname="PD2"),
    ]
    with schem.drawing() as d:
        mcu = elm.Ic(pins=pins, pinspacing=1.8, edgepadH=0.5, size=(3.6, 2.8), plblsize=SMALL)
        mcu.label("ATmega328P", loc="top")
        # El pull-up está dentro del chip; se dibuja en su nudo, junto a la patilla.
        elm.Line().right(1.0).at(mcu.PD2)
        node = elm.Dot()
        elm.Resistor().up().at(node.center).length(1.6).label(
            ["20 a 50 kΩ", "R_pu interno"], loc="bottom", fontsize=SMALL,
        )
        elm.Vdd().theta(0).label("+5 V")
        elm.Line().right(1.8).at(node.center)
        elm.Button().right().length(2.2).label("pulsador", loc="bottom", fontsize=SMALL)
        elm.Line().right(0.6)
        elm.Ground().theta(0)
        elm.Line().right(0.8).at(mcu.TXD)
        usb = box("USB-serie", 2.2).anchor("W")
        elm.Line().right(0.8).at(usb.E)
        box("PC", 1.2).anchor("W")
    return schem.to_svg(d)
