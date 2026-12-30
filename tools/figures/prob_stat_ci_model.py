"""Datos de las figuras del capítulo 13 de *Probabilidad y procesos aleatorios* (intervalos).

Cada función repite, con la misma semilla y en el mismo orden, el código del capítulo que cita;
lo que pasa por la libm se redondea con `ode_plot.steady`.
"""

import math
import random
from collections.abc import Callable
from statistics import NormalDist, fmean, median, stdev
from typing import Final

from figures.ode_plot import bisect, steady
from figures.prob_basic_model import binomial
from figures.prob_plot import SEED
from figures.prob_stat_model import READINGS, REF_MU, REF_SIGMA

type Interval = tuple[float, float]
type Method = Callable[[int, int], Interval]

Z95: Final = NormalDist().inv_cdf(0.975)
COVERAGE_SEED: Final = 2027
INTERVALS: Final = 100
SIMULATIONS: Final = 10000
LATENCY_SEED: Final = 2028
LATENCY_MEDIAN: Final = 20.0    # ms
LATENCY_LOG_SIGMA: Final = 0.6
LATENCY_COUNT: Final = 40
RESAMPLES: Final = 2000
SIMPSON_STEPS: Final = 2000
T_SEARCH_TOP: Final = 100.0
BISECTION_ROUNDS: Final = 60


def _generator(seed: int) -> random.Random:
    return random.Random(seed)  # noqa: S311 - datos sintéticos reproducibles, no criptografía


def coverage_intervals() -> list[Interval]:
    """Los cien intervalos del 95 % con la sigma conocida de la primera simulación del capítulo."""
    rng = _generator(COVERAGE_SEED)
    half = Z95 * REF_SIGMA / math.sqrt(READINGS)
    out = []
    for _ in range(INTERVALS):
        m = steady(fmean([rng.gauss(REF_MU, REF_SIGMA) for _ in range(READINGS)]))
        out.append((m - half, m + half))
    return out


def t_statistics() -> list[float]:
    """(media - mu)/(s/raíz de n) de la simulación con s y 1,96 (la segunda tanda de `azar`)."""
    rng = _generator(SEED)
    for _ in range(SIMULATIONS * READINGS):
        rng.gauss(REF_MU, REF_SIGMA)
    out = []
    for _ in range(SIMULATIONS):
        xs = [rng.gauss(REF_MU, REF_SIGMA) for _ in range(READINGS)]
        out.append(steady((fmean(xs) - REF_MU) / (stdev(xs) / math.sqrt(READINGS))))
    return out


def _t_density(t: float, nu: float) -> float:
    c = math.exp(math.lgamma((nu + 1) / 2) - math.lgamma(nu / 2)) / math.sqrt(nu * math.pi)
    return c * math.pow(1 + t * t / nu, -(nu + 1) / 2)


def t_pdf(t: float, nu: float) -> float:
    return steady(_t_density(t, nu))


def t_cdf(t: float, nu: float, steps: int = SIMPSON_STEPS) -> float:
    """P(T <= t) por la regla de Simpson entre 0 y |t|, como `t_distribucion` del capítulo 13."""
    if t < 0:
        return 1 - t_cdf(-t, nu, steps)
    h = t / steps
    total = _t_density(0.0, nu) + _t_density(t, nu)
    total += sum((4 if k % 2 else 2) * _t_density(k * h, nu) for k in range(1, steps))
    return 0.5 + total * h / 3


def t_quantile(p: float, nu: float) -> float:
    return steady(bisect(lambda t: t_cdf(t, nu) - p, 0.0, T_SEARCH_TOP, BISECTION_ROUNDS))


def wald(k: int, n: int) -> Interval:
    p = k / n
    half = Z95 * math.sqrt(p * (1 - p) / n)
    return p - half, p + half


def wilson(k: int, n: int) -> Interval:
    p = k / n
    centre = (p + Z95 * Z95 / (2 * n)) / (1 + Z95 * Z95 / n)
    half = Z95 * math.sqrt(p * (1 - p) / n + Z95 * Z95 / (4 * n * n)) / (1 + Z95 * Z95 / n)
    return centre - half, centre + half


def coverage(method: Method, n: int, p: float) -> float:
    """Cobertura exacta: suma de las probabilidades binomiales de los k que aciertan."""
    total = 0.0
    for k in range(n + 1):
        lo, hi = method(k, n)
        if lo <= p <= hi:
            total += binomial(n, p, k)
    return steady(total)


def bootstrap_medians() -> tuple[float, list[float]]:
    """La mediana de las 40 latencias del capítulo y sus 2000 medianas bootstrap, ordenadas."""
    rng = _generator(LATENCY_SEED)
    data = [rng.lognormvariate(math.log(LATENCY_MEDIAN), LATENCY_LOG_SIGMA)
            for _ in range(LATENCY_COUNT)]
    resampled = sorted(median([data[rng.randrange(LATENCY_COUNT)] for _ in data])
                       for _ in range(RESAMPLES))
    return steady(median(data)), [steady(m) for m in resampled]


def percentile_interval(sorted_values: list[float], confidence: float = 0.95) -> Interval:
    tail = round(len(sorted_values) * (1 - confidence) / 2)
    return sorted_values[tail], sorted_values[len(sorted_values) - 1 - tail]


__all__ = [
    "LATENCY_MEDIAN", "Z95", "bootstrap_medians", "coverage", "coverage_intervals",
    "percentile_interval", "t_cdf", "t_pdf", "t_quantile", "t_statistics", "wald", "wilson",
]
