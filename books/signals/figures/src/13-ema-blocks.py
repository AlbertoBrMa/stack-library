"""Capítulo 13: diagrama de bloques de la media exponencial (alfa = 1/16)."""

from figures.blocks import BlockDiagram
from figures.style import ACCENT, BG, INK, SMALL_SIZE, WARM
from figures.svg import TextStyle

Y = 80
R = 16
SUM1 = 150.0
SUM2 = 380.0
NODE = 480.0
BOTTOM = 205.0


def adder(d: BlockDiagram, x: float, signs: tuple[str, str]) -> None:
    d.canvas.circle(x, Y, R, fill=BG, stroke=INK)
    d.canvas.text(x, Y, "+")
    style = TextStyle(size=SMALL_SIZE, weight="700")
    d.canvas.text(x - R - 8, Y - 12, signs[0], style)
    d.canvas.text(x + 12, Y + R + 10, signs[1], style)


def draw() -> str:
    d = BlockDiagram(630, 235)
    d.label(28, Y - 18, "x[n]", mono=True, color=INK, size=14)
    d.arrow((14, Y), (SUM1 - R, Y))
    adder(d, SUM1, ("+", "\N{MINUS SIGN}"))
    gain = d.box(215, Y - 24, 90, 48, "\N{GREEK SMALL LETTER ALPHA} = 1/16", tone=ACCENT)
    d.arrow((SUM1 + R, Y), gain.left())
    d.arrow(gain.right(), (SUM2 - R, Y))
    adder(d, SUM2, ("+", "+"))
    d.arrow((SUM2 + R, Y), (580, Y))
    d.label(545, Y - 18, "y[n]", mono=True, color=INK, size=14)
    d.canvas.circle(NODE, Y, 3, fill=INK)
    delay = d.box(NODE - 35, 125, 70, 44, "z\N{SUPERSCRIPT MINUS}\N{SUPERSCRIPT ONE}", tone=WARM)
    d.arrow((NODE, Y), delay.top())
    d.line(delay.bottom(), (NODE, BOTTOM), (SUM1, BOTTOM))
    d.arrow((SUM1, BOTTOM), (SUM1, Y + R))
    d.canvas.circle(SUM2, BOTTOM, 3, fill=INK)
    d.arrow((SUM2, BOTTOM), (SUM2, Y + R))
    d.label(265, BOTTOM + 16, "y[n\N{MINUS SIGN}1]", mono=True)
    d.label(NODE + 46, 147, "memoria de", anchor="start")
    d.label(NODE + 46, 163, "una muestra", anchor="start")
    return d.svg()
