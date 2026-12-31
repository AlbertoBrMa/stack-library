"""Capítulo 23: el ATmega328P conectado a un SX1276 por SPI, con sus líneas de control."""

from typing import Final

from figures.blocks import BlockDiagram
from figures.style import ACCENT, PLAIN

WIDTH: Final = 600.0
HEIGHT: Final = 300.0
MCU: Final = (20.0, 60.0, 190.0, 180.0)
RADIO: Final = (390.0, 60.0, 190.0, 180.0)
LINES: Final = (
    ("SCK", 96.0),
    ("MOSI", 124.0),
    ("MISO", 152.0),
    ("NSS", 180.0),
    ("DIO0", 208.0),
)


def draw() -> str:
    d = BlockDiagram(WIDTH, HEIGHT)
    mx, my, mw, mh = MCU
    rx, ry, rw, rh = RADIO
    d.box(mx, my, mw, mh, "ATmega328P", ["16 MHz, con C", "SPI en modo maestro"], tone=ACCENT)
    d.box(rx, ry, rw, rh, "SX1276", ["LoRa a 868 MHz", "SPI esclavo"], tone=PLAIN)
    for name, y in LINES:
        if name == "MISO" or name == "DIO0":
            d.arrow((rx, y), (mx + mw, y))
        else:
            d.arrow((mx + mw, y), (rx, y))
        d.label((mx + mw + rx) / 2, y - 8.0, name)
    d.label(WIDTH / 2, 268.0, "Los pines concretos están en el texto del capítulo.")
    return d.svg()
