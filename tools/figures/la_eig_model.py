"""Ejemplos de la parte IV de *Álgebra lineal* (capítulos 15 a 17): única fuente de sus números.

- La matriz de referencia A = [[3, 2], [1, 4]], con autovalores 5 y 2 y autovectores (1, 1) y
  (2, -1), de los capítulos 15 y 16.
- La cadena LC de diez tramos del capítulo 15 (la matriz tridiagonal 2, -1) y su vector de
  partida aleatorio, `random.Random(2026)`.
- La forma cuadrática [[5, 2], [2, 2]] del capítulo 17, con autovalores 6 y 1, y la hessiana de
  la placa de *Cálculo* en el punto de `calc_multi_model.PLATE_POINT`.
El resonador digital está en `la_eig_iir_model` y el algoritmo QR, en `la_eig_qr_model`. Lo que
sale de la libm (senos, cosenos, la exponencial de la placa) se redondea aquí a `DIGITS` cifras,
para que las figuras no dependan del último bit. Si un capítulo cambia uno de estos datos, se
cambia aquí y se regeneran las figuras.
"""

import math
import random
from collections.abc import Sequence
from typing import Final

from figures.calc_multi_model import temperature_hessian
from figures.la_plane import Matrix2, Vec2
from figures.linalg import Matrix, dot, mat_vec, norm, unit

REFERENCE: Final[Matrix2] = ((3.0, 2.0), (1.0, 4.0))
REFERENCE_PAIRS: Final[tuple[tuple[float, Vec2], ...]] = ((5.0, (1.0, 1.0)), (2.0, (2.0, -1.0)))
REFERENCE_START: Final[Vec2] = (1.0, 0.0)

LADDER_NODES: Final = 10
SEED: Final = 2026
DIGITS: Final = 9

EIGEN_BASIS: Final[Matrix2] = ((1.0, 2.0), (1.0, -1.0))   # P: columnas (1, 1) y (2, -1)

QUADRATIC: Final[Matrix2] = ((5.0, 2.0), (2.0, 2.0))
QUADRATIC_PAIRS: Final[tuple[tuple[float, Vec2], ...]] = ((6.0, (2.0, 1.0)), (1.0, (1.0, -2.0)))


def ladder_matrix(n: int = LADDER_NODES) -> Matrix:
    """La tridiagonal con 2 en la diagonal y -1 en las vecinas: K de la cadena LC."""
    return [[2.0 if i == j else -1.0 if abs(i - j) == 1 else 0.0 for j in range(n)]
            for i in range(n)]


def ladder_top_mode(n: int = LADDER_NODES) -> list[float]:
    """Autovector del mayor autovalor de K: sin(i·nπ/(n + 1)), normalizado."""
    return unit([round(math.sin(i * n * math.pi / (n + 1)), DIGITS) for i in range(1, n + 1)])


def ladder_eigenvalues(n: int = LADDER_NODES) -> list[float]:
    """Los autovalores de K en orden creciente: 2 - 2·cos(kπ/(n + 1)), k = 1 … n."""
    return [round(2 - 2 * math.cos(k * math.pi / (n + 1)), DIGITS) for k in range(1, n + 1)]


def ladder_start(n: int = LADDER_NODES) -> list[float]:
    """El vector de partida del capítulo: n valores uniformes en [-1, 1] de Random(2026)."""
    rng = random.Random(SEED)  # noqa: S311 - datos reproducibles, no criptografía
    return [rng.uniform(-1, 1) for _ in range(n)]


def power_errors(a: Sequence[Sequence[float]], start: Sequence[float],
                 target: Sequence[float], steps: int) -> list[float]:
    """‖xₖ - (±)v‖ del método de la potencia para k = 0 … steps (v unitario, signo alineado)."""
    x = unit(start)
    errors = []
    for k in range(steps + 1):
        if k:
            x = unit(mat_vec(a, x))
        sign = 1.0 if dot(x, target) >= 0 else -1.0
        errors.append(norm([p - sign * q for p, q in zip(x, target, strict=True)]))
    return errors


def matrix2(a: Matrix2) -> Matrix:
    return [list(row) for row in a]


def plate_hessian(x: float, y: float) -> Matrix2:
    """`calc_multi_model.temperature_hessian`, redondeada a `DIGITS` cifras, en K/cm²."""
    (a, b), (c, d) = temperature_hessian(x, y)
    return ((round(a, DIGITS), round(b, DIGITS)), (round(c, DIGITS), round(d, DIGITS)))


def symmetric_pairs(s: Matrix2) -> list[tuple[float, Vec2]]:
    """Autovalores (de mayor a menor) y autovectores unitarios de una simétrica de 2 por 2."""
    (a, b), (_, d) = s
    middle, radius = (a + d) / 2, math.hypot((a - d) / 2, b)
    pairs = []
    for lam in (middle + radius, middle - radius):
        v = unit([b, lam - a]) if b else ([1.0, 0.0] if lam == a else [0.0, 1.0])
        pairs.append((round(lam, DIGITS), (round(v[0], DIGITS), round(v[1], DIGITS))))
    return pairs


__all__ = [
    "DIGITS", "EIGEN_BASIS", "LADDER_NODES", "QUADRATIC", "QUADRATIC_PAIRS", "REFERENCE",
    "REFERENCE_PAIRS", "REFERENCE_START", "SEED", "ladder_eigenvalues", "ladder_matrix",
    "ladder_start", "ladder_top_mode", "matrix2", "plate_hessian", "power_errors",
    "symmetric_pairs",
]
