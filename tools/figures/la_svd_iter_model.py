"""Capítulo 24 de *Álgebra lineal*: la matriz de Laplace de la caja, su relleno y tres iteraciones.

La caja es la del capítulo 9 de *Electromagnetismo y ondas*: un cuadrado de `n` intervalos por
lado con la tapa a 1 V y los otros tres lados a 0 V. Las incógnitas son los (n - 1)² nodos
interiores, numerados por filas de la rejilla (`i·m + j`, con `j` creciendo hacia la tapa). Los
históricos de residuo de Jacobi, Gauss-Seidel y el gradiente conjugado son los que dibuja la
figura de convergencia y los que cuenta el capítulo (571, 290 y 37 iteraciones con n = 16).
"""

import math
from collections.abc import Callable
from typing import Final

from figures.linalg import Vector, dot, norm

DIAGONAL: Final = 4.0
TOLERANCE: Final = 1e-6
MAX_ITERATIONS: Final = 100_000
LID_VOLTS: Final = 1.0


class NoConvergenceError(ArithmeticError):
    def __init__(self) -> None:
        super().__init__(f"la iteración no ha convergido en {MAX_ITERATIONS} pasos")


def laplace_pattern(m: int) -> list[set[int]]:
    """Columnas no nulas de cada fila de la matriz de Laplace de una rejilla de m por m nodos."""
    rows = []
    for i in range(m):
        for j in range(m):
            near = [(i, j), (i - 1, j), (i + 1, j), (i, j - 1), (i, j + 1)]
            rows.append({a * m + b for a, b in near if 0 <= a < m and 0 <= b < m})
    return rows


def fill_pattern(rows: list[set[int]]) -> list[set[int]]:
    """Patrón de L + U tras eliminar en orden sin pivotar (eliminación simbólica)."""
    result = [set(row) for row in rows]
    for k in range(len(result)):
        upper = {j for j in result[k] if j > k}
        for i in upper:
            result[i] |= upper
    return result


def _neighbours(m: int, node: int) -> list[int]:
    i, j = divmod(node, m)
    near = [(i - 1, j), (i + 1, j), (i, j - 1), (i, j + 1)]
    return [a * m + b for a, b in near if 0 <= a < m and 0 <= b < m]


def box(n: int) -> tuple[Callable[[Vector], Vector], Vector, int]:
    """Producto por la matriz de la caja, el lado derecho (la tapa) y los nodos por lado."""
    m = n - 1
    links = [_neighbours(m, node) for node in range(m * m)]

    def apply(x: Vector) -> Vector:
        return [DIAGONAL * x[k] - sum(x[t] for t in links[k]) for k in range(m * m)]

    b = [LID_VOLTS if node % m == m - 1 else 0.0 for node in range(m * m)]
    return apply, b, m


def _relative_residual(apply: Callable[[Vector], Vector], b: Vector, x: Vector) -> float:
    return norm([s - t for s, t in zip(b, apply(x), strict=True)]) / norm(b)


def relaxation_history(n: int, *, in_place: bool) -> list[float]:
    """Residuo relativo tras cada pasada de Jacobi (`in_place=False`) o Gauss-Seidel (`True`)."""
    apply, b, m = box(n)
    links = [_neighbours(m, node) for node in range(m * m)]
    x = [0.0] * (m * m)
    history = [1.0]
    while history[-1] >= TOLERANCE:
        if len(history) > MAX_ITERATIONS:
            raise NoConvergenceError
        source = x if in_place else x[:]
        for k in range(m * m):
            x[k] = (b[k] + sum(source[t] for t in links[k])) / DIAGONAL
        history.append(_relative_residual(apply, b, x))
    return history


def cg_history(n: int) -> tuple[Vector, list[float]]:
    """Solución y residuo relativo tras cada iteración del gradiente conjugado."""
    apply, b, m = box(n)
    x = [0.0] * (m * m)
    r, p = b[:], b[:]
    rr = dot(r, r)
    history = [1.0]
    while history[-1] >= TOLERANCE:
        if len(history) > MAX_ITERATIONS:
            raise NoConvergenceError
        ap = apply(p)
        alpha = rr / dot(p, ap)
        x = [s + alpha * t for s, t in zip(x, p, strict=True)]
        r = [s - alpha * t for s, t in zip(r, ap, strict=True)]
        new_rr = dot(r, r)
        history.append(math.sqrt(new_rr) / norm(b))
        p = [s + new_rr / rr * t for s, t in zip(r, p, strict=True)]
        rr = new_rr
    return x, history


__all__ = [
    "NoConvergenceError",
    "box",
    "cg_history",
    "fill_pattern",
    "laplace_pattern",
    "relaxation_history",
]
