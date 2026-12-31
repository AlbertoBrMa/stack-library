"""Capítulo 9: un cuadripolo con sus ondas incidentes y reflejadas en cada puerto."""

from figures.blocks import BlockDiagram
from figures.style import ACCENT, INK


def draw() -> str:
    d = BlockDiagram(440, 200)
    d.box(150, 60, 140, 80, "Cuadripolo", ["S11, S12, S21, S22"], tone=ACCENT)
    d.label(80, 42, "puerto 1", color=INK)
    d.arrow((30, 70), (150, 70))
    d.label(80, 88, "a1 entra", anchor="middle")
    d.arrow((150, 120), (30, 120))
    d.label(80, 138, "b1 sale")
    d.arrow((290, 70), (410, 70))
    d.label(350, 88, "a2 entra")
    d.arrow((410, 120), (290, 120))
    d.label(350, 138, "b2 sale")
    d.label(220, 180, "Bₓ = ondas que salen; aₓ = ondas que entran en el puerto x")
    return d.svg()
