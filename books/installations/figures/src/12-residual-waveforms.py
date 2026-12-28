"""Capítulo 12: formas de la corriente diferencial y los tipos que garantizan detectarlas."""

import math
from collections.abc import Callable
from typing import Final

from figures.grid_oneline import NOTE
from figures.plot_axes import Plot
from figures.style import BLUE, INK, MUTE, SMALL_SIZE, THIN
from figures.svg import Canvas, TextStyle

PERIOD_MS: Final = 20.0
SPAN_MS: Final = 40.0
ROW_H: Final = 62.0
ROW_GAP: Final = 40.0
OFFSET: Final = 0.35            # continua superpuesta, en proporción de la cresta (ilustrativa)
LEFT: Final = 40.0
WIDTH: Final = 360.0
TYPES_X: Final = 440.0


def _sine(t: float) -> float:
    return math.sin(2 * math.pi * t / PERIOD_MS)


def _half_wave(t: float) -> float:
    return max(_sine(t), 0.0)


def _half_wave_dc(t: float) -> float:
    return _half_wave(t) * (1 - OFFSET) + OFFSET


def _smooth_dc(_t: float) -> float:
    return 0.7


ROWS: Final[tuple[tuple[str, Callable[[float], float], str, str], ...]] = (
    ("alterna senoidal", _sine, "AC, A, F y B", "todos"),
    ("continua pulsante (media onda)", _half_wave, "A, F y B", "no la garantiza el AC"),
    ("pulsante + continua alisada (≤ 6 mA)", _half_wave_dc, "A, F y B", "F hasta 10 mA"),
    ("continua alisada", _smooth_dc, "solo B", "ciega a los demás"),
)


def draw() -> str:
    c = Canvas(640, 4 * (ROW_H + ROW_GAP) + 30)
    c.text(TYPES_X, 18, "la detectan:", NOTE)
    for k, (name, f, types, note) in enumerate(ROWS):
        top = 40 + k * (ROW_H + ROW_GAP)
        ax = Plot(LEFT, top, WIDTH, ROW_H, (0, SPAN_MS), (-1.1, 1.1))
        c.line([ax.px(0, 0), ax.px(SPAN_MS, 0)], color=MUTE, width=THIN)
        c.line([ax.px(0, -1.1), ax.px(0, 1.1)], color=MUTE, width=THIN)
        ax.function(c, f, color=BLUE)
        c.text(LEFT, top - 12, name, TextStyle(size=SMALL_SIZE, color=INK, anchor="start"))
        c.text(TYPES_X, top + ROW_H / 2 - 9, types, TextStyle(anchor="start", weight="bold"))
        c.text(TYPES_X, top + ROW_H / 2 + 11, note, NOTE)
    bottom = 40 + 3 * (ROW_H + ROW_GAP) + ROW_H
    c.text(LEFT + WIDTH / 2, bottom + 22, "dos periodos de 50 Hz (40 ms)",
           TextStyle(size=SMALL_SIZE, color=MUTE))
    return c.render()
