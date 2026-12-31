"""Capítulo 16: conexión del proyecto ASK: un ATmega328P con un emisor y un receptor de 433,92
MHz."""

from typing import Final

from figures.blocks import BlockDiagram
from figures.style import ACCENT, MUTE, PLAIN, WARM

WIDTH: Final = 640.0
BOX_W: Final = 170.0
BOX_H: Final = 74.0


def draw() -> str:
    d = BlockDiagram(WIDTH, 290)
    mcu = d.box(
        235,
        96,
        BOX_W,
        110,
        "ATmega328P",
        ["PD4: salida de datos", "PD2 (INT0): entrada de datos", "5 V y masa por el USB"],
        tone=ACCENT,
    )
    tx = d.box(
        20,
        40,
        BOX_W,
        BOX_H,
        "Emisor 433,92 MHz",
        ["5 V, masa, DATA", "antena de hilo de 17 cm"],
        tone=PLAIN,
    )
    rx = d.box(
        450,
        40,
        BOX_W,
        BOX_H,
        "Receptor 433,92 MHz",
        ["5 V, masa, DATA", "antena de hilo de 17 cm"],
        tone=PLAIN,
    )
    led = d.box(20, 190, BOX_W, BOX_H, "LED de prueba", ["en PB5, con resistencia"], tone=WARM)
    d.arrow(mcu.left(0.3), tx.right(0.5))
    d.arrow(rx.left(0.5), mcu.right(0.3))
    d.arrow(mcu.left(0.7), led.right(0.5))
    d.label(
        WIDTH / 2,
        262,
        "la trama viaja por el aire; los módulos solo ven niveles 1 y 0 en DATA",
        color=MUTE,
    )
    return d.svg()
