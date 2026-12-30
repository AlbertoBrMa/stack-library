"""El RLC serie del capítulo 23 (el del capítulo 16 de *Circuitos*): única fuente de sus números.

L = 10 mH y C = 1 μF; el estado es (i, v), corriente de la bobina en amperios y tensión del
condensador en voltios. Las trayectorias se avanzan con la exponencial exacta de A·dt, calculada una
vez escalando y elevando al cuadrado: solo sumas, productos y divisiones, así que las figuras no
dependen del último bit de la libm.
"""

import cmath
import math
from collections.abc import Sequence
from typing import Final

from figures.linalg import Matrix, mat_mat

L_HENRY: Final = 10e-3
C_FARAD: Final = 1e-6
R_UNDER: Final = 20.0
R_CRITICAL: Final = 200.0
R_OVER: Final = 1000.0
SERIES_TERMS: Final = 18
SCALED_NORM: Final = 0.5        # se escala A·t hasta que su norma no pase de esto

type State = tuple[float, float]


def rlc_matrix(r: float) -> Matrix:
    """A de x' = A·x con x = (i, v)."""
    return [[-r / L_HENRY, -1 / L_HENRY], [1 / C_FARAD, 0.0]]


def eigenvalues(r: float) -> tuple[complex, complex]:
    """Raíces de λ² + (R/L)·λ + 1/(LC) = 0, la de parte imaginaria positiva (o mayor) primero."""
    half = -r / (2 * L_HENRY)
    root = cmath.sqrt(half * half - 1 / (L_HENRY * C_FARAD))
    return half + root, half - root


def expm(m: Matrix) -> Matrix:
    """e^M: serie de Taylor de M/2ˢ y s cuadrados."""
    norm = max(sum(abs(x) for x in row) for row in m)
    s = 0
    while norm / 2**s > SCALED_NORM:
        s += 1
    scaled = [[x / 2**s for x in row] for row in m]
    n = len(m)
    total = [[float(i == j) for j in range(n)] for i in range(n)]
    term = [row[:] for row in total]
    for k in range(1, SERIES_TERMS):
        term = [[x / k for x in row] for row in mat_mat(term, scaled)]
        total = [[a + b for a, b in zip(ra, rb, strict=True)] for ra, rb in zip(total, term,
                                                                               strict=True)]
    for _ in range(s):
        total = mat_mat(total, total)
    return total


def trajectory(r: float, start: State, steps: Sequence[tuple[float, int]]) -> list[State]:
    """Estados desde `start`, avanzando `count` pasos de `dt` segundos por cada (dt, count)."""
    points = [start]
    i, v = start
    for dt, count in steps:
        e = expm([[x * dt for x in row] for row in rlc_matrix(r)])
        for _ in range(count):
            i, v = e[0][0] * i + e[0][1] * v, e[1][0] * i + e[1][1] * v
            points.append((i, v))
    return points


def eigenvector_slope(lam: float) -> float:
    """Corriente (A) por voltio a lo largo del autovector real (λ·C, 1)."""
    return lam * C_FARAD


def natural_frequency() -> float:
    return 1 / math.sqrt(L_HENRY * C_FARAD)


__all__ = [
    "C_FARAD", "L_HENRY", "R_CRITICAL", "R_OVER", "R_UNDER", "State", "eigenvalues",
    "eigenvector_slope", "expm", "natural_frequency", "rlc_matrix", "trajectory",
]
