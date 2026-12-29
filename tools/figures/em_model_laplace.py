"""Relajación en una rejilla para *Electromagnetismo y ondas* (capítulo 9).

La caja cuadrada con la tapa a 1 V y los otros lados a 0 V, resuelta por Jacobi, Gauss-Seidel y
SOR, y su solución exacta por separación de variables. Es la única fuente de los números de las
figuras del capítulo 9; los algoritmos son los mismos que los del texto.
"""

import math
from collections.abc import Sequence
from dataclasses import dataclass
from enum import Enum
from typing import Final

from figures.em_fields import Vec

LID_VOLTS: Final = 1.0
CENTER_EXACT: Final = 0.25        # por superposición de las cuatro cajas giradas
SERIES_TERMS: Final = 200


class Method(Enum):
    JACOBI = "Jacobi"
    GAUSS_SEIDEL = "Gauss-Seidel"
    SOR = "SOR"


@dataclass(frozen=True)
class Solution:
    """Potenciales `v[i][j]` en los nodos (xs[i], ys[j]) de una rejilla, uniforme o no."""

    xs: tuple[float, ...]
    ys: tuple[float, ...]
    v: tuple[tuple[float, ...], ...]

    def _cell(self, x: float, y: float) -> tuple[int, int, float, float]:
        i = min(max(_index(self.xs, x), 0), len(self.xs) - 2)
        j = min(max(_index(self.ys, y), 0), len(self.ys) - 2)
        tx = (x - self.xs[i]) / (self.xs[i + 1] - self.xs[i])
        ty = (y - self.ys[j]) / (self.ys[j + 1] - self.ys[j])
        return i, j, tx, ty

    def at(self, x: float, y: float) -> float:
        """Interpolación bilineal dentro de la celda que contiene (x, y)."""
        i, j, tx, ty = self._cell(x, y)
        v = self.v
        bottom = v[i][j] * (1 - tx) + v[i + 1][j] * tx
        top = v[i][j + 1] * (1 - tx) + v[i + 1][j + 1] * tx
        return bottom * (1 - ty) + top * ty

    def field(self, x: float, y: float) -> Vec:
        """E = -grad V de la interpolación bilineal (constante a trozos dentro de cada celda)."""
        i, j, tx, ty = self._cell(x, y)
        v, dx, dy = self.v, self.xs[i + 1] - self.xs[i], self.ys[j + 1] - self.ys[j]
        dvx = (v[i + 1][j] - v[i][j]) * (1 - ty) + (v[i + 1][j + 1] - v[i][j + 1]) * ty
        dvy = (v[i][j + 1] - v[i][j]) * (1 - tx) + (v[i + 1][j + 1] - v[i + 1][j]) * tx
        return -dvx / dx, -dvy / dy


def _index(coords: Sequence[float], value: float) -> int:
    """Índice de la celda [coords[k], coords[k + 1]] que contiene `value` (búsqueda binaria)."""
    lo, hi = 0, len(coords) - 1
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if coords[mid] <= value:
            lo = mid
        else:
            hi = mid
    return lo


def box(n: int) -> list[list[float]]:
    """Caja de n x n intervalos de lado 1: v[i][j], con la tapa (j = n, sin esquinas) a 1 V."""
    v = [[0.0] * (n + 1) for _ in range(n + 1)]
    for i in range(1, n):
        v[i][n] = LID_VOLTS
    return v


def optimal_omega(n: int) -> float:
    """El ω de Young para la caja cuadrada de n intervalos."""
    return 2 / (1 + math.sin(math.pi / n))


def sweep(v: list[list[float]], method: Method, omega: float = 1.0) -> float:
    """Una pasada por los nodos interiores; devuelve el mayor cambio."""
    n = len(v) - 1
    old = [row[:] for row in v] if method is Method.JACOBI else v
    factor = omega if method is Method.SOR else 1.0
    change = 0.0
    for i in range(1, n):
        for j in range(1, n):
            mean = (old[i - 1][j] + old[i + 1][j] + old[i][j - 1] + old[i][j + 1]) / 4
            step = factor * (mean - v[i][j])
            v[i][j] += step
            change = max(change, abs(step))
    return change


def center_errors(n: int, method: Method, sweeps: int) -> list[float]:
    """Error |V - 0,25| en el centro de la caja tras cada pasada (la primera, antes de empezar)."""
    v = box(n)
    omega = optimal_omega(n)
    errors = [abs(v[n // 2][n // 2] - CENTER_EXACT)]
    for _ in range(sweeps):
        sweep(v, method, omega)
        errors.append(abs(v[n // 2][n // 2] - CENTER_EXACT))
    return errors


def box_solution(n: int, tol: float, sweeps: int | None = None) -> Solution:
    """La caja resuelta por SOR hasta que ningún nodo cambie más de `tol` o, con `sweeps`, esas
    pasadas justas (las figuras las fijan: ω sale de un seno y otra libm podría mover el corte).
    """
    v = box(n)
    omega = optimal_omega(n)
    if sweeps is None:
        while sweep(v, Method.SOR, omega) >= tol:
            pass
    else:
        for _ in range(sweeps):
            sweep(v, Method.SOR, omega)
    coords = tuple(k / n for k in range(n + 1))
    return Solution(coords, coords, tuple(tuple(row) for row in v))


def box_series(x: float, y: float, terms: int = SERIES_TERMS) -> float:
    """La solución exacta por separación de variables (con sinh(kπy)/sinh(kπ) sin desbordar)."""
    total = 0.0
    for k in range(1, 2 * terms, 2):
        ratio = ((math.exp(k * math.pi * (y - 1)) - math.exp(-k * math.pi * (y + 1)))
                 / (1 - math.exp(-2 * k * math.pi)))
        total += 4 / (k * math.pi) * math.sin(k * math.pi * x) * ratio
    return total


__all__ = [
    "CENTER_EXACT", "LID_VOLTS", "Method", "Solution", "box", "box_series", "box_solution",
    "center_errors", "optimal_omega", "sweep",
]
