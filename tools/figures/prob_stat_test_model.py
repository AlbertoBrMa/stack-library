"""Datos de las figuras del capítulo 14 de *Probabilidad y procesos aleatorios* (contrastes).

Cada función repite, con la misma semilla y en el mismo orden, el código del capítulo que cita;
lo que pasa por la libm se redondea con `ode_plot.steady`.

Las miradas del test A/A usan `random.binomialvariate`, como el capítulo 14: sumar 250
comparaciones `rng.random() < p` daría la misma distribución pero otra secuencia de sorteos, y la
figura dejaría de enseñar las tasas que imprime el texto. `binomialvariate` pasa por `log` y
`sqrt` de la libm, pero solo para aceptar o rechazar un candidato entero: un último bit distinto
solo cambiaría una cuenta si el sorteo cayera justo en el borde, y el algoritmo (BTRS desde la
3.12) es el mismo en 3.14 y 3.15.
"""

import math
import random
from statistics import NormalDist, fmean, stdev
from typing import Final

from figures.ode_plot import steady
from figures.prob_plot import SEED
from figures.prob_stat_ci_model import t_quantile

NULL_MEAN: Final = 10.000       # kΩ
LOT_MEAN: Final = 10.03
LOT_SIGMA: Final = 0.04
LOT_SIZE: Final = 20
SIMULATIONS: Final = 20000
IDEAS_SEED: Final = 2027
EFFECT: Final = 0.5
PER_GROUP: Final = 30
REAL_SHARE: Final = 0.10
AA_SEED: Final = 2030
METRICS: Final = 20
LOOKS: Final = 20
BATCH: Final = 250
PEEK_RUNS: Final = 2000
CONVERSION: Final = 0.05
ALPHA: Final = 0.05
NORMAL: Final = NormalDist()


def _generator(seed: int) -> random.Random:
    return random.Random(seed)  # noqa: S311 - datos sintéticos reproducibles, no criptografía


def _t_stat(xs: list[float], mu: float) -> float:
    return (fmean(xs) - mu) / (stdev(xs) / math.sqrt(len(xs)))


def lot_and_null() -> tuple[float, list[float]]:
    """El estadístico del lote de veinte resistencias y los 20.000 simulados con H0 cierta."""
    rng = _generator(SEED)
    observed = _t_stat([rng.gauss(LOT_MEAN, LOT_SIGMA) for _ in range(LOT_SIZE)], NULL_MEAN)
    null = [steady(_t_stat([rng.gauss(NULL_MEAN, LOT_SIGMA) for _ in range(LOT_SIZE)], NULL_MEAN))
            for _ in range(SIMULATIONS)]
    return steady(observed), null


def _p_value_z(z: float) -> float:
    return steady(2 * (1 - NORMAL.cdf(abs(z))))


def idea_p_values() -> tuple[list[float], list[float]]:
    """Los p-valores de las ideas sin efecto y de las ideas con efecto, por separado."""
    rng = _generator(IDEAS_SEED)
    null: list[float] = []
    real: list[float] = []
    for _ in range(SIMULATIONS):
        is_real = rng.random() < REAL_SHARE
        z = rng.gauss(EFFECT * math.sqrt(PER_GROUP / 2) if is_real else 0.0, 1.0)
        (real if is_real else null).append(_p_value_z(z))
    return null, real


def power_approx(d: float, n: int) -> float:
    """Potencia de la t bilateral con alfa = 0,05 en la aproximación normal (las dos colas)."""
    shift, critical = d * math.sqrt(n), NORMAL.inv_cdf(1 - ALPHA / 2)
    return steady(NORMAL.cdf(shift - critical) + NORMAL.cdf(-shift - critical))


def power_simulated(d: float, n: int, runs: int, seed: int) -> float:
    rng = _generator(seed)
    critical = t_quantile(1 - ALPHA / 2, n - 1)
    hits = sum(abs(_t_stat([rng.gauss(d, 1.0) for _ in range(n)], 0.0)) > critical
               for _ in range(runs))
    return hits / runs


def _first_significant_look(rng: random.Random) -> int | None:
    """Mirada (1…LOOKS) en la que un test A/A da p < 0,05 por primera vez, o None."""
    first = None
    a = b = 0
    for k in range(1, LOOKS + 1):
        a += rng.binomialvariate(BATCH, CONVERSION)
        b += rng.binomialvariate(BATCH, CONVERSION)
        visits = k * BATCH
        pooled = (a + b) / (2 * visits)
        z = (b - a) / visits / math.sqrt(pooled * (1 - pooled) * 2 / visits)
        if first is None and 2 * (1 - NORMAL.cdf(abs(z))) < ALPHA:
            first = k
    return first


def peeking_rates() -> list[float]:
    """Tasa de falsos positivos parando en la primera mirada significativa, con 1…LOOKS miradas."""
    rng = _generator(AA_SEED)
    for _ in range(SIMULATIONS * METRICS):
        rng.gauss(0.0, 1.0)
    firsts = [_first_significant_look(rng) for _ in range(PEEK_RUNS)]
    return [sum(f is not None and f <= k for f in firsts) / PEEK_RUNS for k in range(1, LOOKS + 1)]


__all__ = [
    "ALPHA", "BATCH", "LOOKS", "idea_p_values", "lot_and_null", "peeking_rates", "power_approx",
    "power_simulated",
]
