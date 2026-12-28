"""Capítulo 18: fem senoidal, corriente en bloques de seis pasos y el par que resulta."""

import math

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas


def block(deg: float) -> int:
    a = deg % 360
    if 30 <= a < 150:  # noqa: PLR2004
        return 1
    if 210 <= a < 330:  # noqa: PLR2004
        return -1
    return 0


def six_step(deg: float) -> float:
    t = math.radians(deg)
    return sum(math.sin(t - 2 * math.pi * k / 3) * block(deg - 120 * k) for k in range(3))


def draw() -> str:
    c = Canvas(620, 520)
    degs = [k / 2 for k in range(721)]
    x_ticks = ticks(range(0, 361, 60), unit="\N{DEGREE SIGN}")
    top = Plot(70, 40, 500, 160, (0, 360), (-1.3, 1.3))
    top.frame(c, x_ticks, ticks([-1, 0, 1]), "ángulo eléctrico", "fase A: fem e intensidad")
    top.function(c, lambda d: math.sin(math.radians(d)), degs, color=BLUE)
    top.curve(c, [(d, 0.8 * block(d)) for d in degs], color=YEL)
    top.label(c, 70, 1.15, "fem senoidal", BLUE)
    top.label(c, 160, 0.55, "corriente en bloques", YEL)
    low = Plot(70, 300, 500, 160, (0, 360), (1.3, 2.1))
    low.frame(c, x_ticks, ticks([1.4, 1.6, 1.8, 2.0], 1), "ángulo eléctrico",
              "par (fem de pico \N{MULTIPLICATION SIGN} corriente)")
    low.function(c, six_step, degs, color=BLUE)
    low.curve(c, [(0, 1.5), (360, 1.5)], color=MUTE, dashed=True)
    low.curve(c, [(0, 2.0), (360, 2.0)], color=INK, dashed=True)
    low.label(c, 8, 1.86, "seis pasos con fem senoidal: entre 1,5 y 1,73", BLUE)
    low.label(c, 200, 1.42, "fem y corriente senoidales: 1,5", MUTE)
    low.label(c, 200, 2.04, "fem trapezoidal y bloques: 2", INK)
    return c.render()
