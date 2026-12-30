"""Capítulo 19: el complejo 3 + 4i en el plano, con su módulo, su argumento y su conjugado."""

import cmath
import math
from typing import Final

from figures.calc_series_complex import ComplexPlane
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas

Z: Final = 3 + 4j
ARC_RADIUS: Final = 1.1


def draw() -> str:
    c = Canvas(475, 460)
    plane = ComplexPlane(230, 230, 45, 4.4)
    plane.axes(c, tick_step=1.0)
    plane.path(c, [complex(Z.real, 0), Z, complex(0, Z.imag)], color=MUTE, dashed=True)
    theta = cmath.phase(Z)
    plane.arc(c, ARC_RADIUS, 0.0, theta, color=BLUE)
    plane.vector(c, Z, color=BLUE)
    plane.vector(c, Z.conjugate(), color=YEL)
    plane.dot(c, Z, color=BLUE)
    plane.dot(c, Z.conjugate(), color=YEL)
    plane.label(c, Z, "z = 3 + 4i", color=BLUE)
    plane.label(c, Z.conjugate(), "z̄ = 3 \N{MINUS SIGN} 4i", color=YEL, offset=(6, 14))
    plane.label(c, Z / 2, "|z| = 5", color=BLUE, anchor="end", offset=(-8, -6))
    degrees = f"{math.degrees(theta):.2f}".replace(".", ",")
    plane.label(c, cmath.rect(ARC_RADIUS, theta / 2), f"θ ≈ {degrees}°", color=BLUE,
                offset=(6, -2))
    return c.render()
