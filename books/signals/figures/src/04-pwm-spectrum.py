"""Capítulo 4: espectro de amplitud del PWM de 5 V con D = 0,5 y D = 0,25."""

import math

from figures.plot_axes import Plot, decimal, ticks
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas

N_MAX = 12


def amplitude(n: int, d: float) -> float:
    if n == 0:
        return 5 * d
    return 10 / (n * math.pi) * abs(math.sin(n * math.pi * d))


def panel(
    c: Canvas, top: float, d: float, color: str, x_label: str, mean_at: tuple[float, float]
) -> None:
    ax = Plot(80, top, 520, 170, (-0.5, N_MAX + 0.5), (0, 3.5))
    ax.frame(c, ticks(range(N_MAX + 1)), ticks([0, 1, 2, 3], unit="V"), x_label,
             f"amplitud de pico, D = {decimal(d)}")
    ax.function(c, lambda n: 10 / (n * math.pi), [0.9 + k * 0.05 for k in range(233)],
                color=MUTE, dashed=True)
    ax.stems(c, [(n, amplitude(n, d)) for n in range(N_MAX + 1)], color=color)
    ax.label(c, 7.6, 2.6, "envolvente 10/(nπ)", MUTE)
    mean = decimal(5 * d)
    ax.label(c, *mean_at, f"n = 0: media 5·D = {mean} V", color)


def draw() -> str:
    c = Canvas(640, 520)
    panel(c, 40, 0.5, BLUE, "", (1.2, 2.5))
    panel(c, 290, 0.25, YEL, "armónico n (frecuencia n·f₀)", (3.3, 2.0))
    return c.render()
