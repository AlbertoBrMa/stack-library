"""Capítulo 14: forma directa de un FIR (línea de retardos, multiplicadores y una suma)."""

from figures.blocks import BlockDiagram
from figures.style import ACCENT, MUTE, PLAIN, WARM

W = 660
DELAY_W = 56
STEP = 150


def draw() -> str:
    d = BlockDiagram(W, 330)
    y_line = 60
    xs = [70 + STEP * k for k in range(4)]
    d.arrow((10, y_line), (xs[0] + 24, y_line))
    names = ["x[n]", "x[n\N{MINUS SIGN}1]", "x[n\N{MINUS SIGN}2]", "x[n\N{MINUS SIGN}N+1]"]
    for k in range(3):
        box = d.box(xs[k] + 47, y_line - 20, DELAY_W, 40, "z⁻¹", tone=PLAIN, mono=True)
        d.arrow((xs[k], y_line), box.left())
        end = xs[k + 1] if k < len(xs) - 2 else xs[3] - 44
        d.line(box.right(), (end, y_line))
    d.label(xs[3] - 32, y_line, "…", size=14)
    d.arrow((xs[3] - 20, y_line), (xs[3], y_line))
    coefs = ["h0", "h1", "h2", "h(N\N{MINUS SIGN}1)"]
    sum_box = d.box(W / 2 - 40, 230, 80, 44, "Σ", tone=ACCENT)
    for k, x in enumerate(xs):
        d.label(x + 6, y_line + 18, names[k], anchor="start", mono=True)
        mult = d.box(x - 32, 130, 64, 40, coefs[k], tone=WARM, mono=True)
        d.arrow((x, y_line), mult.top())
        d.arrow(mult.bottom(), sum_box.top((k + 0.5) / 4))
    d.arrow(sum_box.right(), (W - 70, 252))
    d.label(W - 64, 252, "y[n]", anchor="start", mono=True, size=14)
    d.label(W / 2, 306, "los retardos son un búfer circular de N posiciones",
            color=MUTE)
    return d.svg()
