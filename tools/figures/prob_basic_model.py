"""Distribuciones discretas de la parte I de *Probabilidad y procesos aleatorios*.

Son las mismas fórmulas que programan los capítulos 4 y 6; aquí solo sirven para dibujar, y lo
que pasa por la libm (las potencias y la exponencial) se redondea con `ode_plot.steady`.

- `binomial`, `poisson`, `hypergeometric`, `geometric`: funciones de masa;
- `cumulative`: la función de distribución de una función de masa en los enteros desde 0.
"""

import math
from collections.abc import Callable

from figures.ode_plot import steady

type Pmf = Callable[[int], float]


def binomial(n: int, p: float, k: int) -> float:
    """P(X = k) para X ~ Bin(n, p): éxitos en n pruebas independientes."""
    if not 0 <= k <= n:
        return 0.0
    return steady(math.comb(n, k) * p**k * (1 - p) ** (n - k))


def poisson(lam: float, k: int) -> float:
    """P(X = k) para X ~ Poisson(λ)."""
    if k < 0:
        return 0.0
    return steady(lam**k * math.exp(-lam) / math.factorial(k))


def hypergeometric(total: int, marked: int, n: int, k: int) -> float:
    """P(X = k): marcados en una muestra de n sin reemplazo de `total` con `marked` marcados."""
    return math.comb(marked, k) * math.comb(total - marked, n - k) / math.comb(total, n)


def geometric(p: float, k: int) -> float:
    """P(N = k) para N ~ Geom(p), con N el número de intentos hasta el primer éxito (k ≥ 1)."""
    if k < 1:
        return 0.0
    return steady((1 - p) ** (k - 1) * p)


def cumulative(pmf: Pmf, k: int) -> float:
    """F(k) = P(X ≤ k) para una variable con valores enteros no negativos."""
    return sum(pmf(j) for j in range(k + 1))


__all__ = ["Pmf", "binomial", "cumulative", "geometric", "hypergeometric", "poisson"]
