"""Álgebra lineal mínima para los modelos de las figuras, con la biblioteca estándar.

`solve` sirve para sistemas reales (el flujo de cargas de *Sistemas eléctricos de potencia*,
las placas del capítulo 8 de *Electromagnetismo y ondas*) y complejos (el método de los
momentos del capítulo 28). Las operaciones y su orden son las de las versiones que había en
cada módulo, para que las figuras no cambien ni en el último bit.

El resto (`dot`, `norm`, `unit`, `mat_vec`, `mat_mat`, `transpose`) son las operaciones con
listas de los modelos de *Álgebra lineal*, escritas una sola vez: sumas en orden, de izquierda a
derecha, y la norma con `math.sqrt`, que IEEE 754 redondea igual en cualquier máquina.
"""

import math
from collections.abc import Sequence
from typing import Final

SINGULAR: Final = 1e-300      # pivote por debajo del cual el sistema se da por singular

type Vector = list[float]
type Matrix = list[list[float]]


class SingularMatrixError(ValueError):
    def __init__(self) -> None:
        super().__init__("el sistema es singular")


def _augmented[T: (float, complex)](a: Sequence[Sequence[T]], b: Sequence[T]) -> list[list[T]]:
    """Copia de la matriz con el término independiente como última columna."""
    rows: list[list[T]] = []
    for row, value in zip(a, b, strict=True):
        copy = list(row)
        copy.append(value)       # no `[*row, value]`: mypy no deduce el tipo con T restringido
        rows.append(copy)
    return rows


def solve[T: (float, complex)](a: Sequence[Sequence[T]], b: Sequence[T]) -> list[T]:
    """Eliminación de Gauss con pivote parcial, sobre una copia; lanza `SingularMatrixError`."""
    n = len(b)
    m = _augmented(a, b)
    for col in range(n):
        pivot = max(range(col, n), key=lambda r: abs(m[r][col]))
        if abs(m[pivot][col]) < SINGULAR:
            raise SingularMatrixError
        m[col], m[pivot] = m[pivot], m[col]
        for r in range(col + 1, n):
            factor = m[r][col] / m[col][col]
            for c in range(col, n + 1):
                m[r][c] -= factor * m[col][c]
    x: list[T] = list(b)
    for r in range(n - 1, -1, -1):
        x[r] = (m[r][n] - sum(m[r][c] * x[c] for c in range(r + 1, n))) / m[r][r]
    return x


def dot(x: Sequence[float], y: Sequence[float]) -> float:
    return sum(a * b for a, b in zip(x, y, strict=True))


def norm(v: Sequence[float]) -> float:
    """Norma euclídea."""
    return math.sqrt(sum(x * x for x in v))


def unit(v: Sequence[float]) -> Vector:
    length = norm(v)
    return [x / length for x in v]


def mat_vec(a: Sequence[Sequence[float]], v: Sequence[float]) -> Vector:
    return [dot(row, v) for row in a]


def mat_mat(a: Sequence[Sequence[float]], b: Sequence[Sequence[float]]) -> Matrix:
    return [[sum(a[i][k] * b[k][j] for k in range(len(b))) for j in range(len(b[0]))]
            for i in range(len(a))]


def transpose(a: Sequence[Sequence[float]]) -> Matrix:
    return [list(column) for column in zip(*a, strict=True)]


__all__ = [
    "SINGULAR", "Matrix", "SingularMatrixError", "Vector", "dot", "mat_mat", "mat_vec", "norm",
    "solve", "transpose", "unit",
]
