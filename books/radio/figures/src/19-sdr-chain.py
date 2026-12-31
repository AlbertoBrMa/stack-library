"""Capítulo 19: la cadena de un receptor por software, del aire a las muestras IQ."""

from typing import Final

from figures.blocks import BlockDiagram
from figures.style import ACCENT, PLAIN, WARM

WIDTH: Final = 670.0
BOX_W: Final = 180.0
BOX_H: Final = 74.0
GAP: Final = 50.0
MARGIN: Final = 10.0
ROW_1: Final = MARGIN
ROW_2: Final = MARGIN + BOX_H + 70.0


def draw() -> str:
    d = BlockDiagram(WIDTH, ROW_2 + BOX_H + MARGIN)
    xs = [MARGIN + i * (BOX_W + GAP) for i in range(3)]
    antena = d.box(xs[0], ROW_1, BOX_W, BOX_H, "Antena", ["señal de 433 a 868 MHz"], tone=PLAIN)
    front = d.box(
        xs[1],
        ROW_1,
        BOX_W,
        BOX_H,
        "Front-end analógico",
        ["filtro, LNA, mezclador con OL"],
        tone=ACCENT,
    )
    adc = d.box(
        xs[2], ROW_1, BOX_W, BOX_H, "ADC de 8 bits", ["2,4 millones de muestras/s"], tone=PLAIN
    )
    iq = d.box(xs[2], ROW_2, BOX_W, BOX_H, "Muestras IQ", ["pares (I, Q) en bytes"], tone=WARM)
    dsp = d.box(
        xs[1],
        ROW_2,
        BOX_W,
        BOX_H,
        "Procesado en el PC",
        ["quitar continua, filtrar, decimar"],
        tone=ACCENT,
    )
    out = d.box(
        xs[0], ROW_2, BOX_W, BOX_H, "Demodulación", ["FM, AM o ASK: audio o bits"], tone=PLAIN
    )
    d.arrow(antena.right(), front.left())
    d.arrow(front.right(), adc.left())
    d.arrow(adc.bottom(), iq.top())
    d.arrow(iq.left(), dsp.right())
    d.arrow(dsp.left(), out.right())
    return d.svg()
