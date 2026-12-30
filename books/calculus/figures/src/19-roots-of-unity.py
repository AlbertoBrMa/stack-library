"""Capítulo 19: las raíces octavas de la unidad sobre la circunferencia de radio 1."""

import cmath
import math
from typing import Final

from figures.calc_series_complex import ComplexPlane
from figures.style import BLUE, INK, MUTE
from figures.svg import Canvas

N: Final = 8
LABEL_RADIUS: Final = 1.12
LABEL_TURN: Final = 0.13      # rad: los rótulos se apartan de los ejes
SUBSCRIPTS: Final = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")


def draw() -> str:
    c = Canvas(420, 420)
    plane = ComplexPlane(210, 210, 140, 1.15)
    plane.axes(c)
    plane.circle(c, 1.0, color=MUTE, dashed=False)
    roots = [cmath.exp(2j * math.pi * k / N) for k in range(N)]
    plane.path(c, [*roots, roots[0]], color=BLUE, dashed=True)
    plane.arc(c, 0.3, 0.0, 2 * math.pi / N, color=INK)
    plane.vector(c, roots[1], color=INK)
    plane.label(c, cmath.rect(0.3, math.pi / N), "45°", color=INK, offset=(6, 0))
    for k, z in enumerate(roots):
        plane.dot(c, z, color=BLUE)
        spot = cmath.rect(LABEL_RADIUS, 2 * math.pi * k / N + LABEL_TURN)
        plane.label(c, spot, f"z{str(k).translate(SUBSCRIPTS)}", color=BLUE, anchor="middle",
                    offset=(0, 0))
    return c.render()
