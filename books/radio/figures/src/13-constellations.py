"""Capítulo 13: constelaciones de QPSK (2 bits por símbolo) y 16-QAM (4 bits), con codificación
Gray."""

import math
from typing import Final

from figures.style import ACCENT, INK, MUTE, WARM
from figures.svg import Canvas, TextStyle

WIDTH: Final = 600.0
HEIGHT: Final = 300.0
SCALE: Final = 52.0
QAM_SCALE: Final = (
    24.0  # la forma es la de la energía unitaria; aquí solo cambia la escala del dibujo
)
PANEL_X: Final = (150.0, 450.0)
CENTER_Y: Final = 140.0
QPSK_LEVELS: Final = (-1, 1)
QAM_LEVELS: Final = (-3, -1, 1, 3)
GRAY_2: Final = {-3: "00", -1: "01", 1: "11", 3: "10"}  # codificación Gray por eje


CORNER_LEVEL = 3


def axes(c: Canvas, cx: float, span: float) -> None:
    c.line([(cx - span, CENTER_Y), (cx + span, CENTER_Y)], color=MUTE, width=0.8)
    c.line([(cx, CENTER_Y - span), (cx, CENTER_Y + span)], color=MUTE, width=0.8)
    c.text(cx + span, CENTER_Y + 14, "I", TextStyle(size=12, color=MUTE))
    c.text(cx + 8, CENTER_Y - span, "Q", TextStyle(size=12, color=MUTE, anchor="start"))


def point(
    c: Canvas, cx: float, i: float, q: float, label: str, tone: str, scale: float = SCALE
) -> None:
    x, y = cx + i * scale, CENTER_Y - q * scale
    c.circle(x, y, 5, fill=tone)
    c.text(x, y - 16, label, TextStyle(size=12, color=INK, mono=True))


def draw_qpsk(c: Canvas, cx: float) -> None:
    axes(c, cx, 1.6 * SCALE)
    norm = 1 / math.sqrt(2)
    for i in QPSK_LEVELS:
        for q in QPSK_LEVELS:
            bits = ("1" if i > 0 else "0") + ("1" if q > 0 else "0")
            point(c, cx, i * norm, q * norm, bits, ACCENT.stroke)


def draw_qam(c: Canvas, cx: float) -> None:
    axes(c, cx, 3.6 * QAM_SCALE)
    for i in QAM_LEVELS:
        for q in QAM_LEVELS:
            label = GRAY_2[i] + GRAY_2[q]
            corner = abs(i) == CORNER_LEVEL and abs(q) == CORNER_LEVEL
            point(c, cx, i, q, label, WARM.stroke if corner else ACCENT.stroke, QAM_SCALE)


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    c.text(PANEL_X[0], 30, "QPSK: 4 símbolos", TextStyle(size=14, weight="600"))
    c.text(PANEL_X[1], 30, "16-QAM: 16 símbolos", TextStyle(size=14, weight="600"))
    draw_qpsk(c, PANEL_X[0])
    draw_qam(c, PANEL_X[1])
    c.text(
        WIDTH / 2,
        HEIGHT - 16,
        "QAM: cada eje lleva 2 bits en Gray; las esquinas (amarillo) son los símbolos"
        " de mayor potencia",
        TextStyle(size=12, color=MUTE),
    )
    return c.render()
