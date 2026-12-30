"""Datos de las figuras del capítulo 16 de *Probabilidad y procesos aleatorios* (Bayes).

Beta incompleta regularizada (fracción continua de Lentz), intervalos creíbles de la beta-binomial
con su cobertura exacta, y la cadena de Metropolis-Hastings del ADC del capítulo 12, con la misma
semilla y el mismo orden de llamadas al generador que el capítulo. Lo que pasa por la libm se
redondea con `ode_plot.steady`.
"""

import math
import random
from collections.abc import Sequence
from itertools import pairwise
from statistics import NormalDist
from typing import Final

from figures.ode_plot import bisect, steady
from figures.prob_basic_model import binomial

BOARDS: Final = 50
BAD: Final = 3
HISTORY_PRIOR: Final = (2.0, 98.0)
FLAT_PRIOR: Final = (1.0, 1.0)
LEVEL: Final = 0.95
ADC_COUNTS: Final = {511: 1, 512: 296, 513: 103}
CHAIN_SEED: Final = 2028
CHAIN_LENGTH: Final = 20_000
BURN_IN: Final = 2000
GOOD_STEP: Final = 0.03
CHAIN_START: Final = (512.3, 0.3)
_TINY: Final = 1e-300
_MAX_TERMS: Final = 300
_TOLERANCE: Final = 1e-15
_BISECTIONS: Final = 80

Interval = tuple[float, float]
Point = tuple[float, float]


def beta_pdf(p: float, a: float, b: float) -> float:
    if not 0.0 < p < 1.0:
        return 0.0
    log_norm = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
    return steady(math.exp(log_norm + (a - 1) * math.log(p) + (b - 1) * math.log1p(-p)))


def beta_name(params: tuple[float, float]) -> str:
    """El rótulo «Beta(a, b)» de una distribución beta."""
    a, b = params
    return f"Beta({a:g}, {b:g})"


def _continued_fraction(a: float, b: float, x: float) -> float:
    c, d = 1.0, 1.0 / (1.0 - (a + b) * x / (a + 1))
    f = d
    for m in range(1, _MAX_TERMS):
        even = m * (b - m) * x / ((a + 2 * m - 1) * (a + 2 * m))
        odd = -(a + m) * (a + b + m) * x / ((a + 2 * m) * (a + 2 * m + 1))
        for term in (even, odd):
            d = 1.0 + term * d
            d = 1.0 / (d if abs(d) > _TINY else _TINY)
            c = 1.0 + term / c
            c = c if abs(c) > _TINY else _TINY
            f *= c * d
        if abs(c * d - 1.0) < _TOLERANCE:
            break
    return f


def beta_inc(a: float, b: float, x: float) -> float:
    """I_x(a, b) = P(p <= x) para p ~ Beta(a, b)."""
    if x <= 0.0 or x >= 1.0:
        return 0.0 if x <= 0.0 else 1.0
    if x > (a + 1) / (a + b + 2):
        return 1.0 - beta_inc(b, a, 1.0 - x)
    log_front = (math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
                 + a * math.log(x) + b * math.log1p(-x))
    return steady(math.exp(log_front) * _continued_fraction(a, b, x) / a)


def beta_quantile(q: float, a: float, b: float) -> float:
    return bisect(lambda x: beta_inc(a, b, x) - q, 0.0, 1.0, _BISECTIONS)


def credible_intervals(prior: tuple[float, float], n: int = BOARDS) -> list[Interval]:
    """Intervalo creíble central de cada resultado k = 0..n de la beta-binomial."""
    a0, b0 = prior
    tail = (1 - LEVEL) / 2
    return [(beta_quantile(tail, a0 + k, b0 + n - k), beta_quantile(1 - tail, a0 + k, b0 + n - k))
            for k in range(n + 1)]


def coverage(p: float, intervals: Sequence[Interval]) -> float:
    """Cobertura exacta: suma de la binomial sobre los k cuyo intervalo contiene a p."""
    n = len(intervals) - 1
    return sum(binomial(n, p, k) for k, (lo, hi) in enumerate(intervals) if lo <= p <= hi)


_NORMAL: Final = NormalDist()


def adc_log_posterior(mu: float, sigma: float) -> float:
    """Log-posteriori del ADC con priori plana en mu y en ln sigma (salvo una constante)."""
    if sigma <= 0:
        return -math.inf
    total = -math.log(sigma)
    for k, times in ADC_COUNTS.items():
        p = _NORMAL.cdf((k + 0.5 - mu) / sigma) - _NORMAL.cdf((k - 0.5 - mu) / sigma)
        if p <= 0:
            return -math.inf
        total += times * math.log(p)
    return steady(total)


def metropolis(step: float, n: int = CHAIN_LENGTH, start: Point = CHAIN_START) -> list[Point]:
    """La cadena del capítulo: paso normal de desviación `step` en los dos ejes."""
    rng = random.Random(CHAIN_SEED)  # noqa: S311 - simulación reproducible
    x, lx = start, adc_log_posterior(*start)
    chain = []
    for _ in range(n):
        y = (x[0] + rng.gauss(0, step), x[1] + rng.gauss(0, step))
        ly = adc_log_posterior(*y)
        if math.log(rng.random()) < ly - lx:
            x, lx = y, ly
        chain.append(x)
    return chain


def acceptance(chain: Sequence[Point]) -> float:
    """Fracción de iteraciones en que la cadena se ha movido."""
    moves = sum(a != b for a, b in pairwise(chain))
    return moves / (len(chain) - 1)


__all__ = [
    "ADC_COUNTS", "BAD", "BOARDS", "BURN_IN", "FLAT_PRIOR", "GOOD_STEP", "HISTORY_PRIOR",
    "acceptance", "adc_log_posterior", "beta_inc", "beta_name", "beta_pdf", "beta_quantile",
    "coverage", "credible_intervals", "metropolis",
]
