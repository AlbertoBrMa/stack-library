"""Capítulo 8: el lazo proporcional de velocidad del motor, en bloques."""

from figures.blocks import BlockDiagram
from figures.style import ACCENT, BG, INK, WARM

Y = 70


def draw() -> str:
    d = BlockDiagram(660, 170)
    d.label(48, Y + 18, "consigna \N{GREEK SMALL LETTER OMEGA}ref")
    d.arrow((10, Y), (92, Y))
    d.canvas.circle(104, Y, 12, fill=BG, stroke=INK)
    d.label(92, Y - 20, "+", color=INK)
    d.label(116, Y + 22, "\N{MINUS SIGN}", color=INK)
    d.arrow((116, Y), (196, Y))
    d.label(156, Y - 14, "error")
    kp = d.box(196, Y - 28, 110, 56, "Kp", ["V por rad/s"], tone=WARM)
    d.arrow(kp.right(), (386, Y))
    d.label(346, Y - 14, "tensión V")
    motor = d.box(386, Y - 32, 180, 64, "motor G(s)", ["k / ((Ls+R)(Js+B) + k\N{SUPERSCRIPT TWO})"],
                  tone=ACCENT)
    d.arrow(motor.right(), (650, Y))
    d.label(620, Y - 16, "\N{GREEK SMALL LETTER OMEGA}")
    d.line((610, Y), (610, 140), (104, 140))
    d.arrow((104, 140), (104, Y + 12))
    d.label(360, 154, "velocidad medida (encoder)")
    return d.svg()
