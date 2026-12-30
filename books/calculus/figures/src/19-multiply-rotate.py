"""Capítulo 19: al multiplicar dos complejos, los módulos se multiplican y los ángulos se suman."""

import cmath
from typing import Final

from figures.calc_series_complex import ComplexPlane
from figures.style import BLUE, INK, YEL
from figures.svg import Canvas

Z: Final = 2 + 1j
W: Final = 1 + 1j
ARC_RADIUS: Final = 0.7


def draw() -> str:
    c = Canvas(480, 380)
    plane = ComplexPlane(110, 330, 92, 3.1)
    plane.axes(c, tick_step=1.0, negative=0.6)
    product = Z * W
    plane.arc(c, ARC_RADIUS, 0.0, cmath.phase(product), color=YEL)
    for value, color in ((Z, INK), (W, BLUE), (product, YEL)):
        plane.vector(c, value, color=color)
    plane.label(c, Z, "z = 2 + i", color=INK, offset=(8, -4))
    plane.label(c, Z, "|z| ≈ 2,24; 26,6°", color=INK, offset=(8, 12))
    plane.label(c, W, "w = 1 + i", color=BLUE, offset=(8, -24))
    plane.label(c, W, "|w| ≈ 1,41; 45°", color=BLUE, offset=(8, -8))
    plane.label(c, product, "z·w = 1 + 3i", color=YEL, offset=(8, -4))
    plane.label(c, product, "|z·w| ≈ 3,16 = 2,24·1,41", color=YEL, offset=(8, 12))
    plane.label(c, cmath.rect(ARC_RADIUS + 0.08, 0.17), "71,6° = 26,6° + 45°", color=YEL,
                offset=(0, 0))
    return c.render()
