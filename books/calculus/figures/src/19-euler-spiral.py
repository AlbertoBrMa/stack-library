"""Capítulo 19: las sumas parciales de la serie de e^(iπ) forman una espiral que se cierra en -1."""

import math
from typing import Final

from figures.calc_series_complex import ComplexPlane
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas

TERMS: Final = 13
LABELLED: Final = 6


def partial_sums(theta: float, count: int) -> list[complex]:
    sums: list[complex] = []
    total, term = 0j, 1 + 0j
    for k in range(count):
        total += term
        sums.append(total)
        term *= 1j * theta / (k + 1)
    return sums


def draw() -> str:
    c = Canvas(540, 500)
    plane = ComplexPlane(280, 245, 48, 4.4)
    plane.axes(c, tick_step=1.0)
    plane.circle(c, 1.0, color=MUTE)
    sums = partial_sums(math.pi, TERMS)
    plane.path(c, sums, color=BLUE)
    for z in sums:
        plane.dot(c, z, color=BLUE)
    for k, z in enumerate(sums[:LABELLED]):
        plane.label(c, z, f"S{str(k).translate(str.maketrans('0123456789', '₀₁₂₃₄₅₆₇₈₉'))}",
                    color=BLUE, offset=(6, 14 if z.imag < 0 else -10))
    plane.dot(c, -1 + 0j, color=YEL, hollow=True)
    return c.render()
