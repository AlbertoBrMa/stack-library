"""Capítulo 9: el modo directo, con el par (valor, derivada) que viaja por sin(x²) en x = 1,5."""

import itertools
import math

from figures.blocks import BlockDiagram
from figures.plot_axes import decimal
from figures.style import ACCENT, MUTE, PLAIN, WARM

X = 1.5
BOX_W, BOX_H = 150.0, 64.0
LEFTS = (20.0, 245.0, 470.0)
TOP = 30.0
DIGITS = 3


def pair(value: float, slope: float) -> str:
    return f"Dual({decimal(round(value, DIGITS))}; {decimal(round(slope, DIGITS))})"


def draw() -> str:
    d = BlockDiagram(640, 170)
    u, du = X * X, 2 * X
    y, dy = math.sin(u), math.cos(u) * du
    steps = [
        ("x", [pair(X, 1.0), "semilla: dx/dx = 1"], ACCENT),
        ("u = x²", [pair(u, du), "derivada: 2·1,5·1"], PLAIN),
        ("y = sin u", [pair(y, dy), "derivada: cos(2,25)·3"], WARM),
    ]
    boxes = [d.box(left, TOP, BOX_W, BOX_H, title, lines, tone=tone)
             for left, (title, lines, tone) in zip(LEFTS, steps, strict=True)]
    for a, b in itertools.pairwise(boxes):
        d.arrow(a.right(), b.left())
    d.label(320, TOP + BOX_H + 34,
            "cada operación calcula su valor y, con la regla de la cadena, su derivada", color=MUTE)
    d.label(320, TOP + BOX_H + 56, f"resultado: dy/dx = 2x·cos x² = {decimal(dy, 3)} en x = 1,5",
            color=MUTE)
    return d.svg()
