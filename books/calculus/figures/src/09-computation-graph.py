"""Capítulo 9: el grafo de f(x, y) = x·y + sin x en (2, 3), con sus valores y sus grad."""

import math

from figures.blocks import BlockDiagram, Box
from figures.plot_axes import decimal
from figures.style import ACCENT, BLUE, MUTE, PLAIN, SMALL_SIZE, WARM, Tone, text_width

X, Y = 2.0, 3.0
BOX_W, BOX_H = 120.0, 58.0
COLUMNS = (20.0, 250.0, 500.0)
ROWS = (40.0, 190.0)
DIGITS = 3
LABEL_PAD = 4.0


def number(value: float) -> str:
    return decimal(value) if value.is_integer() else decimal(value, DIGITS)


def node(d: BlockDiagram, col: int, row: float, title: str, value: float, grad: float,
         tone: Tone = PLAIN) -> Box:
    lines = [f"valor {number(value)}", f"grad {number(grad)}"]
    return d.box(COLUMNS[col], row, BOX_W, BOX_H, title, lines, tone=tone)


def edge(d: BlockDiagram, a: Box, b: Box, local: str, at: tuple[float, float]) -> None:
    d.arrow(a.right(), b.left())
    w = text_width(local, SMALL_SIZE) + 2 * LABEL_PAD
    d.canvas.backdrop(at[0] - w / 2, at[1] - 9, w, 18, radius=3)
    d.label(at[0], at[1], local, color=BLUE)


def draw() -> str:
    d = BlockDiagram(660, 320)
    a_val, b_val = X * Y, math.sin(X)
    y = node(d, 0, ROWS[0], "y", Y, X, ACCENT)
    x = node(d, 0, ROWS[1], "x", X, Y + math.cos(X), ACCENT)
    a = node(d, 1, ROWS[0], "a = x·y", a_val, 1.0)
    b = node(d, 1, ROWS[1], "b = sin x", b_val, 1.0)
    f = node(d, 2, (ROWS[0] + ROWS[1]) / 2, "f = a + b", a_val + b_val, 1.0, WARM)
    edge(d, y, a, "∂a/∂y = x = 2", (195, ROWS[0] + 12))
    edge(d, x, a, "∂a/∂x = y = 3", (195, 144))
    edge(d, x, b, "∂b/∂x = cos 2", (195, ROWS[1] + 46))
    edge(d, a, f, "∂f/∂a = 1", (435, 92))
    edge(d, b, f, "∂f/∂b = 1", (435, 236))
    d.label(330, 290, "grad de x = 1·3 + 1·cos 2: se suman los dos caminos", color=MUTE)
    return d.svg()
