"""Distancias exactas a la normal del capítulo 10 de *Probabilidad y procesos aleatorios*.

La distancia de Kolmogórov entre la suma estandarizada de n variables y la normal estándar,
calculada con la distribución exacta de cada suma (sin simular):

- `exponential_distance`: n exponenciales de media 1 (la suma es una gamma);
- `uniform_distance`: n uniformes en [0, 1] (Irwin-Hall, con fracciones para evitar la
  cancelación de la suma alternada);
- `bernoulli_distance`: n Bernoulli (binomial), mirando a los dos lados de cada salto.

Los valores pasan por `ode_plot.steady`, para que la figura no dependa de la libm.
"""

import math
from fractions import Fraction
from typing import Final

from figures.ode_plot import steady
from figures.prob_basic_model import binomial
from figures.prob_plot import normal_cdf

Z_SPAN: Final = 5.0          # la distancia se busca en |z| ≤ 5
GRID: Final = 2000           # puntos de la búsqueda para las sumas continuas
UNIFORM_GRID: Final = 400    # menos puntos con fracciones: la curva es suave
UNIFORM_VAR: Final = Fraction(1, 12)


def _grid(points: int) -> list[float]:
    return [-Z_SPAN + 2 * Z_SPAN * i / points for i in range(points + 1)]


def gamma_cdf(x: float, n: int) -> float:
    """P(S ≤ x) para la suma S de n exponenciales de media 1."""
    if x <= 0:
        return 0.0
    term = total = 1.0
    for k in range(1, n):
        term *= x / k
        total += term
    return 1 - math.exp(-x) * total


def exponential_distance(n: int) -> float:
    root = math.sqrt(n)
    return steady(max(abs(gamma_cdf(n + z * root, n) - normal_cdf(z)) for z in _grid(GRID)))


def irwin_hall_cdf(x: Fraction, n: int) -> Fraction:
    """P(U₁ + … + Uₙ ≤ x), exacta para x racional."""
    if x <= 0:
        return Fraction(0)
    if x >= n:
        return Fraction(1)
    total = sum((-1) ** k * math.comb(n, k) * (x - k) ** n for k in range(math.floor(x) + 1))
    return Fraction(total) / math.factorial(n)


def uniform_distance(n: int) -> float:
    sigma = math.sqrt(float(n * UNIFORM_VAR))
    gaps = []
    for z in _grid(UNIFORM_GRID):
        x = Fraction(n, 2) + Fraction(z * sigma)
        gaps.append(abs(float(irwin_hall_cdf(x, n)) - normal_cdf(z)))
    return steady(max(gaps))


def bernoulli_distance(n: int, p: float = 0.5) -> float:
    """Mayor diferencia entre la binomial estandarizada y Φ, antes y después de cada salto."""
    sigma = math.sqrt(n * p * (1 - p))
    cdf, gap = 0.0, 0.0
    for k in range(n + 1):
        phi = normal_cdf((k - n * p) / sigma)
        gap = max(gap, abs(cdf - phi))
        cdf += binomial(n, p, k)
        gap = max(gap, abs(cdf - phi))
    return steady(gap)


__all__ = [
    "bernoulli_distance", "exponential_distance", "gamma_cdf", "irwin_hall_cdf",
    "uniform_distance",
]
