"""Capítulo 8: tres pasos del método de Newton para x² - 2 = 0 desde x₀ = 3."""

import itertools
import math

from figures.calc_common import dot, straight
from figures.plot_axes import Plot, decimal, spaced, ticks
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

START = 3.0
STEPS = 3
TARGET = 2.0
LABELLED = 2           # x₃ queda pegado a x₂: se cita en el rótulo de arriba


def f(x: float) -> float:
    return x * x - TARGET


def iterates() -> list[float]:
    xs = [START]
    for _ in range(STEPS):
        x = xs[-1]
        xs.append(x - f(x) / (2 * x))
    return xs


def draw() -> str:
    c = Canvas(600, 400)
    ax = Plot(80, 40, 470, 290, (0.0, 3.4), (-2.5, 8.0))
    ax.frame(c, ticks([0, 0.5, 1, 1.5, 2, 2.5, 3]), ticks(range(-2, 9, 2)), "x",
             "f(x) = x² \N{MINUS SIGN} 2", x_grid=True)
    straight(ax, c, (0.0, 0.0), 0.0, (0.0, 3.4), color=MUTE)
    top = math.sqrt(8.0 + TARGET)
    ax.function(c, f, spaced(0.0, top, 300), color=INK)
    xs = iterates()
    for k, (x, nxt) in enumerate(itertools.pairwise(xs)):
        c.line([ax.px(x, 0.0), ax.px(x, f(x))], color=MUTE, dashed=True)
        straight(ax, c, (x, f(x)), 2 * x, (nxt, x), color=BLUE)
        dot(ax, c, x, f(x), color=BLUE)
        dot(ax, c, nxt, 0.0, color=YEL)
        if k < LABELLED:
            ax.note(c, nxt, -0.7 - 0.7 * k, f"x{'₁₂'[k]} = {decimal(nxt, 4)}", color=YEL)
    ax.note(c, START, -0.7, "x₀ = 3", color=YEL, anchor="middle")
    ax.label(c, 0.1, 7.2, "cada tangente corta el eje en el siguiente xₙ", BLUE)
    ax.label(c, 0.1, 6.0, f"x₃ = {decimal(xs[3], 6)} (√2 = {decimal(math.sqrt(TARGET), 6)})", YEL)
    return c.render()
