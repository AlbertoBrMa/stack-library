"""Capítulo 23: error de Euler y de Runge-Kutta 4 con un paso de 5 s sobre un primer orden."""

import math

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE
from figures.svg import Canvas

TAU, DT = 15.0, 5.0


def slope(y: float) -> float:
    return (1.0 - y) / TAU


def errors() -> tuple[list[tuple[float, float]], list[tuple[float, float]]]:
    ye = yr = 0.0
    euler, rk4 = [(0.0, 0.0)], [(0.0, 0.0)]
    for k in range(1, 13):
        ye += DT * slope(ye)
        k1 = slope(yr)
        k2 = slope(yr + DT / 2 * k1)
        k3 = slope(yr + DT / 2 * k2)
        k4 = slope(yr + DT * k3)
        yr += DT / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
        exact = 1 - math.exp(-k * DT / TAU)
        euler.append((k * DT, ye - exact))
        rk4.append((k * DT, yr - exact))
    return euler, rk4


def draw() -> str:
    c = Canvas(640, 360)
    ax = Plot(80, 40, 520, 250, (0, 60), (-0.005, 0.08))
    ax.frame(c, ticks(range(0, 61, 10), unit="s"), ticks((0, 0.02, 0.04, 0.06, 0.08), 2),
             "tiempo", "error frente a la solución exacta")
    euler, rk4 = errors()
    ax.curve(c, euler, color=INK)
    ax.curve(c, rk4, color=BLUE)
    for pts, color in ((euler, INK), (rk4, BLUE)):
        for x, y in pts:
            c.circle(*ax.px(x, y), 3, fill=color)
    ax.label(c, 22, 0.074, "Euler, paso de 5 s", INK)
    ax.label(c, 30, 0.007, "Runge-Kutta 4, paso de 5 s", BLUE)
    ax.note(c, 59, -0.003, "\N{GREEK SMALL LETTER TAU} = 15 s", color=MUTE, anchor="end")
    return c.render()
