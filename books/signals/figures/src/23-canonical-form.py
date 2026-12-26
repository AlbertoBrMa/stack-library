"""Capítulo 23: la forma canónica controlable de una función de segundo orden."""

from figures.blocks import BlockDiagram
from figures.sig_control import summer, summer_point
from figures.style import ACCENT, INK, PLAIN

Y = 70.0


def draw() -> str:
    d = BlockDiagram(640, 300)
    d.arrow((10, Y), summer_point(70, Y, "left"))
    d.label(24, Y - 16, "u", color=INK)
    summer(d, 70, Y, {"left": "+", "bottom": "-"})
    i1 = d.box(140, Y - 24, 70, 48, "\N{INTEGRAL}", tone=ACCENT)
    d.arrow(summer_point(70, Y, "right"), i1.left())
    d.label(112, Y - 16, "x2\N{PRIME}", color=INK)
    i2 = d.box(300, Y - 24, 70, 48, "\N{INTEGRAL}", tone=ACCENT)
    d.arrow(i1.right(), i2.left())
    d.label(255, Y - 16, "x2", color=INK)
    d.line(i2.right(), (460, Y))
    d.label(420, Y - 16, "x1", color=INK)
    a1 = d.box(220, 130, 60, 40, "a1")
    a2 = d.box(380, 190, 60, 40, "a2")
    for box, x_tap in ((a1, 250.0), (a2, 410.0)):
        d.canvas.circle(x_tap, Y, 3, fill=INK)
        d.arrow((x_tap, Y), box.top())
    d.line(a1.left(), (70, a1.left()[1]))
    d.line(a2.left(), (70, a2.left()[1]))
    d.arrow((70, a2.left()[1]), summer_point(70, Y, "bottom"))
    out = d.box(490, 120, 130, 70, "Salida", ["y = c1·x1 + c2·x2", "+ d·u"], tone=PLAIN)
    d.arrow((460, Y), (555, Y), out.top())
    d.arrow((250, Y), (250, 100), (520, 100), (520, 120))
    d.arrow(out.bottom(), (555, 280))
    d.label(570, 270, "y", color=INK)
    return d.svg()
