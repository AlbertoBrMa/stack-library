"""Álgebra lineal mínima para los modelos de las figuras, con la biblioteca estándar.

`solve` sirve para sistemas reales (el flujo de cargas de *Sistemas eléctricos de potencia*,
las placas del capítulo 8 de *Electromagnetismo y ondas*) y complejos (el método de los
momentos del capítulo 28). Las operaciones y su orden son las de las versiones que había en
cada módulo, para que las figuras no cambien ni en el último bit.
"""

from collections.abc import Sequence
from typing import Final

SINGULAR: Final = 1e-300      # pivote por debajo del cual el sistema se da por singular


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


__all__ = ["SINGULAR", "SingularMatrixError", "solve"]
