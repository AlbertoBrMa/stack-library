"""Capítulo 24: el presupuesto de enlace de referencia, paso a paso hasta el margen."""

import itertools
from typing import Final

from figures.blocks import BlockDiagram
from figures.style import ACCENT, PLAIN, WARM

WIDTH: Final = 600.0
BOX_W: Final = 440.0
BOX_H: Final = 50.0
GAP: Final = 26.0
MARGIN: Final = 10.0
STEPS: Final = (
    ("Potencia de salida: +14 dBm", "el módulo, a 868 MHz", PLAIN),
    ("Antena del transmisor: +2 dBi", "ganancia respecto a la isótropa", PLAIN),
    (
        "Pérdida en el espacio libre: -91,2 dB",
        "a 1 km y 868 MHz (32,44 + 20 log d + 20 log f)",
        WARM,
    ),
    ("Antena del receptor: +2 dBi", "la misma antena en los dos extremos", PLAIN),
    ("Potencia en el receptor: -73,2 dBm", "14 + 2 - 91,2 + 2", ACCENT),
    ("Sensibilidad de SF12 y 125 kHz: -137 dBm", "tabla del SX1276, revisión 7", PLAIN),
    ("Margen del enlace: 63,8 dB", "lo que sobra para lluvia, obstáculos y envejecimiento", ACCENT),
)


def draw() -> str:
    height = MARGIN * 2 + len(STEPS) * BOX_H + (len(STEPS) - 1) * GAP
    d = BlockDiagram(WIDTH, height)
    x = (WIDTH - BOX_W) / 2
    boxes = []
    for i, (title, detail, tone) in enumerate(STEPS):
        y = MARGIN + i * (BOX_H + GAP)
        boxes.append(d.box(x, y, BOX_W, BOX_H, title, [detail], tone=tone))
    for upper, lower in itertools.pairwise(boxes):
        d.arrow(upper.bottom(), lower.top())
    return d.svg()
