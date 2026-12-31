"""Capítulo 13: el mismo mensaje, 10110010, enviado con ASK, FSK y PSK."""

import math
from typing import Final

from figures.style import ACCENT, BLUE, MUTE, WARM, YEL
from figures.svg import Canvas, TextStyle

WIDTH: Final = 600.0
BITS: Final = (1, 0, 1, 1, 0, 0, 1, 0)
LEFT: Final = 120.0
BIT_W: Final = 56.0
ROW_H: Final = 92.0
TOP: Final = 46.0
AMP: Final = 26.0
STEPS: Final = 48
HEIGHT: Final = TOP + 3 * ROW_H + 10


def carrier(bit: int, row: int, j: int) -> float:
    """Valor de la portadora en el paso j de un bit, según la modulación de la fila."""
    t = j / STEPS
    if row == 0:  # ASK: la portadora solo está presente con un 1
        return math.sin(2 * math.pi * 3 * t) if bit else 0.0
    if row == 1:  # FSK: dos frecuencias, una por cada valor
        return math.sin(2 * math.pi * (2 if bit else 4) * t)
    phase = 0.0 if bit else math.pi  # PSK: la fase salta 180° con cada cambio de bit
    return math.sin(2 * math.pi * 3 * t + phase)


def row_points(row: int, base: float) -> list[tuple[float, float]]:
    points = []
    for index, bit in enumerate(BITS):
        for j in range(STEPS):
            x = LEFT + index * BIT_W + j * BIT_W / STEPS
            points.append((x, base - AMP * carrier(bit, row, j)))
    return points


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    names = ("ASK: amplitud", "FSK: frecuencia", "PSK: fase")
    tones = (ACCENT, WARM, ACCENT)
    for row in range(3):
        base = TOP + row * ROW_H + AMP + 14
        c.text(
            10,
            base,
            names[row],
            TextStyle(anchor="start", size=13, weight="600", color=tones[row].text),
        )
        c.line([(LEFT, base), (LEFT + len(BITS) * BIT_W, base)], color=MUTE, width=0.8, dashed=True)
        c.line(row_points(row, base), color=BLUE if row != 1 else YEL, width=1.4)
        for index, bit in enumerate(BITS):
            x = LEFT + index * BIT_W + BIT_W / 2
            c.text(x, base - AMP - 16, str(bit), TextStyle(size=13, color=MUTE, mono=True))
            if index:
                edge = LEFT + index * BIT_W
                c.line(
                    [(edge, base - AMP - 8), (edge, base + AMP + 8)],
                    color=MUTE,
                    width=0.8,
                    dashed=True,
                )
    c.text(
        WIDTH / 2,
        HEIGHT - 6,
        "bits enviados: 1 0 1 1 0 0 1 0 (línea de puntos: límite de bit)",
        TextStyle(size=12, color=MUTE),
    )
    return c.render()
