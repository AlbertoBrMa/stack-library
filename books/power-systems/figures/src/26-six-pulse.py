"""Capítulo 26: la corriente de un rectificador de seis pulsos y su espectro."""

import math

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE
from figures.svg import Canvas

FUNDAMENTAL = 2 * math.sqrt(3) / math.pi  # amplitud de la fundamental de un bloque de 120°
LAST = 25
EDGES = [(0.0, 0.0), (30.0, 0.0), (30.0, 1.0), (150.0, 1.0), (150.0, 0.0), (210.0, 0.0),
         (210.0, -1.0), (330.0, -1.0), (330.0, 0.0), (360.0, 0.0)]


def spectrum() -> list[tuple[float, float]]:
    """Armónicos 6k ± 1 de amplitud 1/h, en % de la fundamental (los demás son cero)."""
    return [(float(h), 100.0 / h) for h in range(1, LAST + 1) if h == 1 or h % 6 in {1, 5}]


def draw() -> str:
    c = Canvas(640, 560)
    wave = Plot(90, 40, 500, 190, (0.0, 360.0), (-1.3, 1.3))
    wave.frame(c, ticks([0.0, 90.0, 180.0, 270.0, 360.0], 0, "°"), ticks([-1.0, 0.0, 1.0], 0),
               "ángulo de la tensión de la fase", "corriente de fase (p.u. de la continua)")
    wave.curve(c, EDGES, color=BLUE)
    wave.function(c, lambda d: FUNDAMENTAL * math.sin(math.radians(d)), color=MUTE, dashed=True)
    wave.label(c, 160.0, 1.15, "fundamental: amplitud 1,10", MUTE)
    bars = Plot(90, 330, 500, 170, (0.0, 26.0), (0.0, 100.0))
    bars.frame(c, ticks([1.0, 5.0, 7.0, 11.0, 13.0, 17.0, 19.0, 23.0, 25.0], 0),
               ticks([0.0, 20.0, 40.0, 60.0, 80.0, 100.0], 0, " %"),
               "orden del armónico", "amplitud (% de la fundamental)")
    bars.stems(c, spectrum(), color=INK)
    bars.label(c, 8.0, 60.0, "6k ± 1, de amplitud 1/h; ni pares ni múltiplos de 3", BLUE)
    return c.render()
