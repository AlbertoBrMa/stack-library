"""Capítulo 23: curvas PV de dos nudos (E = 1, X = 0,5) con tres factores de potencia."""

import math

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas

X = 0.5
STEPS = 300


def branches(tan_phi: float) -> tuple[list[tuple[float, float]], list[tuple[float, float]], float]:
    """Ramas superior e inferior (P, V) hasta la nariz, y la potencia de la nariz."""
    sen = math.sin(math.atan(tan_phi))
    p_nose = math.cos(math.atan(tan_phi)) / (2 * X * (1 + sen))
    upper, lower = [], []
    for k in range(STEPS + 1):
        p = p_nose * k / STEPS
        a = 0.5 - p * tan_phi * X
        root = math.sqrt(max(a * a - X * X * p * p * (1 + tan_phi**2), 0.0))
        upper.append((p, math.sqrt(a + root)))
        lower.append((p, math.sqrt(max(a - root, 0.0))))
    return upper, lower, p_nose


def draw() -> str:
    c = Canvas(640, 400)
    ax = Plot(80, 40, 520, 290, (0, 1.5), (0, 1.2))
    ax.frame(c, ticks([0, 0.25, 0.5, 0.75, 1.0, 1.25, 1.5], 2),
             ticks([0, 0.2, 0.4, 0.6, 0.8, 1.0, 1.2], 1), "potencia de la carga P (p.u.)",
             "tensión de la carga V (p.u.)")
    tan95 = math.tan(math.acos(0.95))
    cases = [(tan95, YEL, "cos φ 0,95 ind.", (0.3, 0.58)),
             (0.0, BLUE, "cos φ 1", (1.02, 0.66)),
             (-tan95, MUTE, "cos φ 0,95 cap.", (0.5, 1.13))]
    for tan_phi, color, text, at in cases:
        upper, lower, p_nose = branches(tan_phi)
        ax.curve(c, upper, color=color)
        ax.curve(c, lower, color=color, dashed=True)
        c.circle(*ax.px(p_nose, upper[-1][1]), 4, fill=color)
        ax.label(c, at[0], at[1], text, color)
    ax.note(c, 1.45, 0.1, "en discontinuo, la rama inferior (inestable)", color=MUTE, anchor="end")
    return c.render()
