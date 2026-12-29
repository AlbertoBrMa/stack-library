"""Capítulo 27: diagramas de campo de dipolos de 0,1, 0,5, 1 y 1,5 longitudes de onda."""

import math

from figures.em_model_radiation import pattern
from figures.em_radiation import Pattern, PolarFrame
from figures.style import BLUE, INK, MUTE, SMALL_SIZE, YEL
from figures.svg import Canvas, TextStyle

WIDTH, HEIGHT = 640, 420
FRAME = PolarFrame(250, 215, 165)
SAMPLES = 721
LEGEND_X, LEGEND_Y, LEGEND_STEP, SWATCH = 470, 150, 30, 26
CURVES = (                       # (longitud en λ, rótulo, color, discontinua)
    (0.1, "L = 0,1 λ (corto)", MUTE, False),
    (0.5, "L = λ/2", BLUE, False),
    (1.0, "L = λ", YEL, False),
    (1.5, "L = 1,5 λ", BLUE, True),
)


def normalized_pattern(length: float) -> Pattern:
    top = max(pattern(length, math.pi * k / (SAMPLES - 1)) for k in range(SAMPLES))
    return lambda theta: pattern(length, theta) / top


def legend(c: Canvas) -> None:
    for i, (_, label, color, dashed) in enumerate(CURVES):
        y = LEGEND_Y + i * LEGEND_STEP
        c.line([(LEGEND_X, y), (LEGEND_X + SWATCH, y)], color=color, dashed=dashed)
        style = TextStyle(anchor="start", size=SMALL_SIZE, color=INK)
        c.text(LEGEND_X + SWATCH + 8, y, label, style)


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    FRAME.frame(c)
    for length, _, color, dashed in CURVES:
        FRAME.curve(c, normalized_pattern(length), color=color, dashed=dashed)
    legend(c)
    note = TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE)
    c.text(LEGEND_X, LEGEND_Y + len(CURVES) * LEGEND_STEP + 10, "campo normalizado", note)
    c.text(LEGEND_X, LEGEND_Y + len(CURVES) * LEGEND_STEP + 28, "a su máximo", note)
    return c.render()
