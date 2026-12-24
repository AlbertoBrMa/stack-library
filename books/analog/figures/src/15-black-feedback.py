"""Capítulo 15: el lazo de Black (sumador, amplificador A y realimentación β)."""

from figures.blocks import BlockDiagram
from figures.style import ACCENT, BG, FONT_SIZE, INK, WARM

WIDTH = 520
MAIN_Y = 50
LOOP_Y = 140
SUM_X = 120
RADIUS = 18
MINUS = "\N{MINUS SIGN}"


def draw() -> str:
    d = BlockDiagram(WIDTH, 180)
    d.label(24, MAIN_Y, "x", size=FONT_SIZE, color=INK, mono=True)
    d.arrow((36, MAIN_Y), (SUM_X - RADIUS, MAIN_Y))
    d.canvas.circle(SUM_X, MAIN_Y, RADIUS, fill=BG, stroke=INK)
    d.label(SUM_X, MAIN_Y, "Σ", size=FONT_SIZE, color=INK)
    d.label(SUM_X - 28, MAIN_Y - 14, "+", size=FONT_SIZE, color=INK)
    d.label(SUM_X - 14, MAIN_Y + 34, MINUS, size=FONT_SIZE, color=INK)
    amp = d.box(214, MAIN_Y - 28, 136, 56, "A", ["grande, imprecisa"], tone=ACCENT)
    d.arrow((SUM_X + RADIUS, MAIN_Y), amp.left())
    d.label((SUM_X + RADIUS + amp.x) / 2, MAIN_Y - 14, f"e = x {MINUS} β·y", mono=True)
    node_x = 410
    d.line(amp.right(), (node_x, MAIN_Y))
    d.canvas.circle(node_x, MAIN_Y, 3.5, fill=INK)
    d.arrow((node_x, MAIN_Y), (WIDTH - 40, MAIN_Y))
    d.label(WIDTH - 24, MAIN_Y, "y", size=FONT_SIZE, color=INK, mono=True)
    beta = d.box(214, LOOP_Y - 22, 136, 44, "β", tone=WARM)
    d.arrow((node_x, MAIN_Y), (node_x, LOOP_Y), beta.right())
    d.arrow(beta.left(), (SUM_X, LOOP_Y), (SUM_X, MAIN_Y + RADIUS))
    d.label((SUM_X + beta.x) / 2, LOOP_Y - 14, "β·y", mono=True)
    return d.svg()
