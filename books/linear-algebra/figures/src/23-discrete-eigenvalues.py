"""Capítulo 23: autovalores de A_d para el RLC de 20 Ω con tres métodos y dos pasos."""

import cmath
from collections.abc import Callable
from typing import Final

from figures.calc_labels import legend
from figures.calc_series_complex import ComplexPlane
from figures.la_svd_rlc_model import R_UNDER, eigenvalues
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas, Point

PLANE: Final = ComplexPlane(250.0, 250.0, 160.0, 1.45)
STEPS_US: Final = (50, 100)
LABELLED_ABOVE: Final = 100        # los de 100 μs, rotulados arriba; los de 50 μs, debajo
MICRO: Final = 1e-6
DIGITS: Final = 6
ABOVE: Final[Point] = (7.0, -8.0)
BELOW: Final[Point] = (7.0, 10.0)
METHODS: Final[tuple[tuple[Callable[[complex], complex], str], ...]] = (
    (lambda z: cmath.exp(z), BLUE),            # exacto: e^(λT)
    (lambda z: 1 + z, YEL),                    # Euler hacia delante
    (lambda z: 1 / (1 - z), MUTE),             # Euler hacia atrás
)


def _mark(c: Canvas, z: complex, step: int, color: str) -> None:
    point = complex(round(z.real, DIGITS), round(z.imag, DIGITS))
    PLANE.dot(c, point, color=color)
    if z.imag > 0:
        PLANE.label(c, point, f"{step} \N{MICRO SIGN}s", color=color,
                    offset=ABOVE if step == LABELLED_ABOVE else BELOW)


def draw() -> str:
    c = Canvas(520, 500)
    legend(c, 20, 24, [("exacto: e^(λT)", BLUE), ("Euler hacia delante: 1 + λT", YEL),
                       ("Euler hacia atrás: 1/(1 \N{MINUS SIGN} λT)", MUTE)])
    PLANE.axes(c, 0.5)
    PLANE.circle(c, 1.0, color=INK, dashed=False)
    for step in STEPS_US:
        for discrete, color in METHODS:
            for lam in eigenvalues(R_UNDER):
                _mark(c, discrete(lam * step * MICRO), step, color)
    return c.render()
