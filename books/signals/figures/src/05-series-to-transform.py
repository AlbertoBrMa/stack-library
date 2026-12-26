"""Capítulo 5: de la serie de un tren de pulsos a la transformada del pulso solo."""

import math

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, MUTE
from figures.svg import Canvas

TP = 1e-3
F_MAX = 3000.0


def envelope_ms(f: float) -> float:
    """|A·τp·sinc(π·f·τp)| en milisegundos, con A = 1 V."""
    x = math.pi * f * TP
    return 1.0 if x == 0 else abs(math.sin(x) / x)


def panel(c: Canvas, top: float, period: float, title: str) -> None:
    ax = Plot(80, top, 540, 130, (0, F_MAX), (0, 1.05))
    x_ticks = ticks([0, 500, 1000, 1500, 2000, 2500, 3000])
    ax.frame(c, x_ticks, ticks([0, 0.5, 1]), "frecuencia (Hz)", "T·|c_n| (ms)")
    ax.function(c, envelope_ms, color=MUTE, dashed=True)
    lines = []
    n = 0
    while n / period <= F_MAX:
        lines.append((n / period, envelope_ms(n / period)))
        n += 1
    ax.stems(c, lines, color=BLUE)
    ax.note(c, 1550, 0.85, title, color=BLUE)


def draw() -> str:
    c = Canvas(660, 420)
    panel(c, 40, 4e-3, "periodo de 4 ms: rayas cada 250 Hz")
    panel(c, 245, 16e-3, "periodo de 16 ms: rayas cada 62,5 Hz")
    return c.render()
