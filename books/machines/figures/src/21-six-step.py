"""Capítulo 21: la onda de seis pulsos, respecto al punto medio del bus y respecto al neutro."""

import math

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK
from figures.svg import Canvas

VDC = 12.0
STEPS = [2 / 3, 1 / 3, -1 / 3, -2 / 3, -1 / 3, 1 / 3]  # v_aN en unidades de Vdc, desde -30°


def staircase(values: list[float], start: float) -> list[tuple[float, float]]:
    """Escalera de peldaños de 60° que empieza en `start` grados."""
    points = []
    for k in range(7):
        v = values[k % 6]
        a = max(0.0, start + 60 * k)
        b = min(360.0, start + 60 * (k + 1))
        if b > a:
            points += [(a, v), (b, v)]
    return points


def draw() -> str:
    c = Canvas(640, 470)
    x_ticks = ticks(range(0, 361, 60), unit="°")
    top = Plot(70, 40, 530, 130, (0, 360), (-8, 8))
    top.frame(c, x_ticks, ticks((-6, 0, 6)), "", "v_aO (V)", tick_gap=14)
    square = [(0, 6), (180, 6), (180, -6), (360, -6)]
    top.curve(c, [(x, y) for x, y in square], color=INK)
    low = Plot(70, 250, 530, 160, (0, 360), (-10, 10))
    low.frame(c, x_ticks, ticks((-8, -4, 0, 4, 8)), "ángulo eléctrico", "v_aN (V)")
    stairs = [(x, VDC * v) for x, v in staircase([1 / 3, 2 / 3, 1 / 3, -1 / 3, -2 / 3, -1 / 3], 0)]
    low.curve(c, stairs, color=INK)
    peak = 2 * VDC / math.pi
    low.function(c, lambda x: peak * math.sin(math.radians(x)), color=BLUE, dashed=True)
    low.label(c, 200, 8.6, "fundamental: 7,64 V de pico", BLUE)
    return c.render()
