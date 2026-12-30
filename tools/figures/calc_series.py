"""Series de la parte IV de *Cálculo*: sumas parciales, polinomios de Taylor y la cota de Lagrange.

Los polinomios de Taylor se evalúan término a término, como en el capítulo 18, para que las figuras
dibujen exactamente lo que el capítulo calcula.
"""

import math
from collections.abc import Iterable


class DegreeError(ValueError):
    def __init__(self, degree: int) -> None:
        super().__init__(f"el grado de un polinomio de Taylor no puede ser negativo: {degree}")


def _check(degree: int) -> None:
    if degree < 0:
        raise DegreeError(degree)


def partial_sums(terms: Iterable[float]) -> list[float]:
    """S₁, S₂, … de los términos dados, en orden."""
    sums: list[float] = []
    total = 0.0
    for term in terms:
        total += term
        sums.append(total)
    return sums


def exp_taylor(x: float, degree: int) -> float:
    """1 + x + x²/2! + … + xⁿ/n!, con n = `degree`."""
    _check(degree)
    term, total = 1.0, 1.0
    for k in range(1, degree + 1):
        term *= x / k
        total += term
    return total


def sin_taylor(x: float, degree: int) -> float:
    """x - x³/3! + x⁵/5! - …, con los términos de grado ≤ `degree`."""
    _check(degree)
    term, total, k = x, 0.0, 1
    while k <= degree:
        total += term
        term *= -x * x / ((k + 1) * (k + 2))
        k += 2
    return total


def ln1p_taylor(x: float, degree: int) -> float:
    """x - x²/2 + x³/3 - …, con los términos de grado ≤ `degree`."""
    _check(degree)
    return math.fsum((-1) ** (k + 1) * x**k / k for k in range(1, degree + 1))


def lagrange_bound(bound: float, distance: float, degree: int) -> float:
    """Cota del resto de Lagrange, M·|x - a|ⁿ⁺¹/(n + 1)!, con M ≥ |f⁽ⁿ⁺¹⁾| en el intervalo."""
    _check(degree)
    return bound * abs(distance) ** (degree + 1) / math.factorial(degree + 1)


__all__ = [
    "DegreeError", "exp_taylor", "lagrange_bound", "ln1p_taylor", "partial_sums", "sin_taylor",
]
