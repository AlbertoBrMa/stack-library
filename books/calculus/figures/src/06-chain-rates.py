"""Capítulo 6: la regla de la cadena como dos ritmos de cambio que se multiplican."""

from figures.blocks import BlockDiagram
from figures.style import ACCENT, BLUE, MUTE, PLAIN, WARM

BOX_W, BOX_H = 150.0, 64.0
ROW_Y = 40.0
XS = (130.0, 360.0)              # px: borde izquierdo de cada caja


def draw() -> str:
    d = BlockDiagram(640, 230)
    g = d.box(XS[0], ROW_Y, BOX_W, BOX_H, "u = g(x)", ["Δu ≈ g\N{PRIME}(x)·Δx"], tone=ACCENT)
    f = d.box(XS[1], ROW_Y, BOX_W, BOX_H, "y = f(u)", ["Δy ≈ f\N{PRIME}(u)·Δu"], tone=WARM)
    mid = ROW_Y + BOX_H / 2
    d.arrow((40, mid), g.left())
    d.arrow(g.right(), f.left())
    d.arrow(f.right(), (600, mid))
    d.label(60, mid - 14, "x", color=BLUE, size=14)
    d.label((XS[0] + BOX_W + XS[1]) / 2, mid - 14, "u", color=BLUE, size=14)
    d.label(580, mid - 14, "y", color=BLUE, size=14)
    d.label(g.center[0], ROW_Y + BOX_H + 22, "multiplica los cambios por g\N{PRIME}(x)")
    d.label(f.center[0], ROW_Y + BOX_H + 22, "multiplica los cambios por f\N{PRIME}(u)")
    d.box(130, 160, 380, 44, "Δy ≈ f\N{PRIME}(u)·g\N{PRIME}(x)·Δx", tone=PLAIN)
    d.label(320, 220, "dy/dx = dy/du · du/dx", color=MUTE)
    return d.svg()
