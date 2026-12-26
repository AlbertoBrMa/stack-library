"""Capítulo 2: promediar 16 lecturas seguidas no quita un zumbido de 50 Hz; promediar 20 ms, sí."""

import math
import random

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas

FS = 16e6 / 128 / 13


def reading(t: float, rng: random.Random) -> float:
    return 1000 + 20 * math.sin(2 * math.pi * 50 * t) + rng.gauss(0, 5)


def averaged(count: int, rng: random.Random) -> list[tuple[float, float]]:
    points = []
    for k in range(50):
        t0 = k * 0.002
        mean = sum(reading(t0 + i / FS, rng) for i in range(count)) / count
        points.append((t0 * 1000, mean))
    return points


def draw() -> str:
    rng = random.Random(3)  # noqa: S311 (ruido de la figura, con semilla fija)
    c = Canvas(640, 360)
    ax = Plot(80, 40, 500, 240, (0, 100), (960, 1040))
    ax.frame(c, ticks([0, 20, 40, 60, 80, 100], unit="ms"),
             ticks([960, 980, 1000, 1020, 1040], unit="mV"),
             "instante de cada lectura", "lectura del sensor (1 V + 50 Hz + ruido)")
    for t, v in [(k / 4, reading(k / 4000, rng)) for k in range(400)]:
        c.circle(*ax.px(t, v), 1.3, fill=MUTE)
    for count, color in ((16, YEL), (192, BLUE)):
        pts = averaged(count, rng)
        ax.curve(c, pts, color=color)
    ax.label(c, 2, 1033, "media de 16 lecturas (1,7 ms)", YEL)
    ax.label(c, 52, 968, "media de 192 lecturas (20 ms)", BLUE)
    return c.render()
