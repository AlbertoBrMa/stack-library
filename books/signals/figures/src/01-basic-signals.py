"""Capítulo 1: las seis señales básicas del libro, cada una en su pequeña gráfica."""

import math
from collections.abc import Callable

from figures.plot_axes import Plot
from figures.style import BLUE, FONT_SIZE, INK, MUTE
from figures.svg import Canvas, TextStyle

W, H = 250, 90
COLUMNS = (60, 380)
ROWS = (50, 200, 350)
DUTY = 0.3
TITLE = TextStyle(anchor="start", weight="600", size=FONT_SIZE)


def panel(
    c: Canvas, col: int, row: int, title: str, f: Callable[[float], float],
    y_range: tuple[float, float] = (-0.2, 1.2), note: str = "",
) -> Plot:
    ax = Plot(COLUMNS[col], ROWS[row], W, H, (-1.0, 4.0), y_range)
    c.text(ax.left, ax.top - 22, title, TITLE)
    zero = ax.y(0)
    c.line([(ax.left, zero), (ax.right, zero)], color=MUTE, width=1)
    origin = ax.x(0)
    c.line([(origin, ax.top), (origin, ax.bottom)], color=MUTE, width=1)
    c.text(ax.right + 6, zero, "t", TextStyle(anchor="start", size=12, color=MUTE))
    c.text(origin + 4, zero + 14, "0", TextStyle(anchor="start", size=12, color=MUTE))
    xs = [-1 + 5 * k / 600 for k in range(601)]
    ax.curve(c, [(x, f(x)) for x in xs], color=BLUE)
    if note:
        c.text(ax.right, ax.top + 6, note, TextStyle(anchor="end", size=12, color=MUTE))
    return ax


def draw() -> str:
    c = Canvas(680, 470)
    panel(c, 0, 0, "Escalón u(t)", lambda t: 1.0 if t >= 0 else 0.0)
    ax = panel(c, 1, 0, "Impulso: pulso de área 1", lambda t: 0.0, (-0.2, 1.2),
               "ancho Δ, altura 1/Δ")
    x0, x1 = ax.x(0), ax.x(0.25)
    c.line([(x0, ax.y(0)), (x0, ax.y(1.1)), (x1, ax.y(1.1)), (x1, ax.y(0))], color=BLUE)
    c.arrow([(x1 + 30, ax.y(0.5)), (x1 + 4, ax.y(0.5))], color=INK)
    c.text(x1 + 34, ax.y(0.5), "Δ → 0", TextStyle(anchor="start", size=12, color=INK))
    panel(c, 0, 1, "Rampa r(t) = t·u(t)", lambda t: max(t, 0.0) / 3.5)
    panel(c, 1, 1, "Exponencial e^(\N{MINUS SIGN}t/τ)·u(t)",
          lambda t: math.exp(-t / 0.8) if t >= 0 else 0.0)
    panel(c, 0, 2, "Senoide A·sin(2πft + φ)", lambda t: 0.8 * math.sin(2 * math.pi * t / 1.6 + 0.5),
          (-1.2, 1.2))
    panel(c, 1, 2, "Cuadrada o PWM (D = 0,3)",
          lambda t: 1.0 if (t / 1.25) % 1 < DUTY else 0.0)
    return c.render()
