"""Capítulo 27: calentamiento del devanado en S1, S2 10 min y S3 25 % (modelo de primer orden)."""

import math
from collections.abc import Callable

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

TAU, DT_N = 25.0, 80.0
P_CTE, P_VAR = 158.0, 376.0
STEP = 0.05
T_END = 120


def steady(k: float) -> float:
    return DT_N * (P_CTE + P_VAR * k * k) / (P_CTE + P_VAR)


def run(load: Callable[[float], float]) -> list[tuple[float, float]]:
    theta, out = 0.0, []
    for n in range(int(T_END / STEP) + 1):
        t = n * STEP
        out.append((t, theta))
        k = load(t)
        target = steady(k) if k > 0 else 0.0
        theta += (target - theta) * (1 - math.exp(-STEP / TAU))
    return out


def draw() -> str:
    c = Canvas(640, 380)
    ax = Plot(70, 40, 530, 270, (0, T_END), (0, 100))
    ax.frame(c, ticks(range(0, 121, 20), unit=" min"), ticks(range(0, 101, 20), unit=" K"),
             "tiempo", "calentamiento del devanado")
    ax.function(c, lambda _t: DT_N, color=MUTE, dashed=True)
    ax.curve(c, run(lambda _t: 1.0), color=INK)
    ax.curve(c, run(lambda t: 1.97 if t < 10 else 0.0), color=YEL)  # noqa: PLR2004
    ax.curve(c, run(lambda t: 2.12 if t % 10 < 2.5 else 0.0), color=BLUE)  # noqa: PLR2004
    ax.label(c, 70, 90, "S1, carga nominal", INK)
    ax.label(c, 14, 92, "S2 10 min, 1,97 veces", YEL)
    ax.label(c, 62, 30, "S3 25 %, 2,12 veces", BLUE)
    ax.label(c, 1, 84, "80 K admisibles", MUTE)
    return c.render()
