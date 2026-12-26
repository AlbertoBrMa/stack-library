"""Capítulo 1: cuatro sistemas del libro como bloques con su entrada y su salida."""

from figures.blocks import BlockDiagram
from figures.style import ACCENT, PLAIN, WARM

ROWS = [
    ("tensión del generador", "RC de referencia", ("1 kΩ y 100 nF",), "tensión del condensador",
     PLAIN),
    ("tensión media (PWM)", "Motor y puente H", ("capítulo 9 de Potencia",), "velocidad", PLAIN),
    ("potencia (W)", "Horno de juguete", ("resistencia y disipador",), "temperatura medida",
     WARM),
    ("muestras x[n] del ADC", "Media móvil", ("código en el ATmega",), "muestras y[n]", ACCENT),
]


def draw() -> str:
    d = BlockDiagram(660, 330)
    for k, (entrada, titulo, detalle, salida, tone) in enumerate(ROWS):
        y = 20 + k * 78
        box = d.box(240, y, 180, 56, titulo, detalle, tone=tone)
        d.arrow((170, y + 28), box.left())
        d.arrow(box.right(), (490, y + 28))
        d.label(165, y + 28, entrada, anchor="end", size=12)
        d.label(495, y + 28, salida, anchor="start", size=12)
    return d.svg()
