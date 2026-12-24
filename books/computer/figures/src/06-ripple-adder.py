"""Capítulo 6: el sumador de 16 bits en cascada (ripple carry); el acarreo va a la izquierda."""

from figures.blocks import BlockDiagram
from figures.style import ACCENT, BLUE, INK

WIDTH = 640
BOX_W = 72
BOX_H = 52
TOP = 50
CARRY_Y = TOP + BOX_H / 2
# Bit que suma cada sumador completo y la x de su caja.
ADDERS = ((15, 120), (1, 300), (0, 430))


def draw() -> str:
    d = BlockDiagram(WIDTH, 190)
    for bit, x in ADDERS:
        d.box(x, TOP, BOX_W, BOX_H, "SC", tone=ACCENT)
        for offset, name in ((20, "a"), (BOX_W - 20, "b")):
            d.arrow((x + offset, 22), (x + offset, TOP))
            d.label(x + offset, 12, f"{name}{bit}", mono=True, color=INK)
        bottom = TOP + BOX_H
        d.arrow((x + BOX_W / 2, bottom), (x + BOX_W / 2, bottom + 36))
        d.label(x + BOX_W / 2, bottom + 48, f"s{bit}", mono=True, color=INK)
    d.arrow((WIDTH - 10, CARRY_Y), (430 + BOX_W, CARRY_Y), color=BLUE)
    d.label(WIDTH - 10, CARRY_Y + 18, "acarreo de entrada", anchor="end")
    d.arrow((430, CARRY_Y), (300 + BOX_W, CARRY_Y), color=BLUE)
    d.arrow((300, CARRY_Y), (120 + BOX_W, CARRY_Y), color=BLUE, dashed=True)
    d.label((300 + 120 + BOX_W) / 2, CARRY_Y - 14, "SC2 … SC14")
    d.arrow((120, CARRY_Y), (10, CARRY_Y), color=BLUE)
    d.label(10, CARRY_Y + 18, "acarreo de salida", anchor="start")
    d.label(WIDTH / 2, 176, "el acarreo avanza de derecha a izquierda", color=BLUE)
    return d.svg()
