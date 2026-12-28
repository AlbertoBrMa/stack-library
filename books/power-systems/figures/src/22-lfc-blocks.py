"""Capítulo 22: el lazo de regulación primaria de un área, en bloques."""

from figures.blocks import BlockDiagram
from figures.sig_control import summer, summer_point
from figures.style import ACCENT, INK, WARM

Y, Y_BACK = 90.0, 200.0


def draw() -> str:
    d = BlockDiagram(660, 270)
    sx = 90.0
    summer(d, sx, Y, {"left": "+", "top": "-"})
    d.arrow((sx, 22), summer_point(sx, Y, "top"))
    d.label(sx + 8, 18, "ΔPcarga", anchor="start", color=INK)
    plant = d.box(170, Y - 30, 190, 60, "sistema", ["1 / (2H·s + D)"], tone=ACCENT)
    d.arrow(summer_point(sx, Y, "right"), plant.left())
    d.arrow(plant.right(), (650, Y))
    d.label(640, Y - 16, "Δf", anchor="end", color=INK)
    d.canvas.circle(560, Y, 3, fill=INK)
    droop = d.box(470, Y_BACK - 26, 110, 52, "estatismo", ["\N{MINUS SIGN}1/R"], tone=WARM)
    d.arrow((560, Y), (560, Y_BACK - 26))
    sx2 = 400.0
    summer(d, sx2, Y_BACK, {"right": "+", "top": "+"})
    d.arrow(droop.left(), summer_point(sx2, Y_BACK, "right"))
    d.arrow((sx2, Y + 50), summer_point(sx2, Y_BACK, "top"))
    d.label(sx2 + 8, Y + 46, "ΔPref (secundaria)", anchor="start", color=INK)
    turbine = d.box(150, Y_BACK - 36, 210, 72, "regulador y turbina",
                    ["(1 + F·Trh·s) /", "(1 + Tg·s)(1 + Tch·s)(1 + Trh·s)"])
    d.arrow(summer_point(sx2, Y_BACK, "left"), turbine.right())
    d.arrow(turbine.left(), (sx, Y_BACK), summer_point(sx, Y, "bottom"))
    d.label(sx - 8, Y_BACK - 40, "ΔPm", anchor="end", color=INK)
    d.label(sx - 22, Y + 22, "+", color=INK)
    return d.svg()
