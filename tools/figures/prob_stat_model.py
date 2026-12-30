"""Datos de las figuras de la parte III de *Probabilidad y procesos aleatorios* (capítulos 12 a 16).

Es la única fuente de las simulaciones que dibujan las figuras: cada función repite, con la misma
semilla y en el mismo orden, el código del capítulo que cita, para que la figura enseñe los mismos
números que el texto. Los sorteos se usan tal cual y lo que se dibuja (los resultados, y lo que
pasa por `exp` o `log`) se redondea con `ode_plot.steady`, para que el SVG no dependa del último
bit.
"""

import math
import random
from statistics import fmean
from typing import Final

from figures.ode_plot import steady
from figures.prob_plot import SEED

REF_MU: Final = 2.5             # V: la referencia del capítulo 12
REF_SIGMA: Final = 0.010        # V: su ruido
READINGS: Final = 5             # lecturas por experimento
EXPERIMENTS: Final = 20000
SERIAL_SEED: Final = 2027
SERIAL_TOTAL: Final = 1000      # placas fabricadas
SERIAL_SEEN: Final = 10         # números de serie vistos
SERIAL_RUNS: Final = 10000


def _generator(seed: int) -> random.Random:
    return random.Random(seed)  # noqa: S311 - datos sintéticos reproducibles, no criptografía


def variance_estimates() -> list[float]:
    """s² entre la varianza verdadera (divisor n - 1) de los 20.000 experimentos del capítulo 12."""
    rng = _generator(SEED)
    out = []
    for _ in range(EXPERIMENTS):
        xs = [rng.gauss(REF_MU, REF_SIGMA) for _ in range(READINGS)]
        m = fmean(xs)
        out.append(steady(sum((x - m) ** 2 for x in xs) / (READINGS - 1) / REF_SIGMA**2))
    return out


def scaled_chi2_pdf(y: float, dof: int) -> float:
    """Densidad de una chi-cuadrado de `dof` grados de libertad dividida entre dof (la de s²/σ²)."""
    if y <= 0:
        return 0.0
    x = dof * y
    log_f = (dof / 2 - 1) * math.log(x) - x / 2 - (dof / 2) * math.log(2) - math.lgamma(dof / 2)
    return steady(dof * math.exp(log_f))


def exp_relative_loglik(n: int, ratio: float) -> float:
    """Log-verosimilitud de la exponencial menos su máximo, en r = tasa/estimación."""
    return steady(n * (math.log(ratio) - ratio + 1))


def serial_estimates() -> dict[str, list[float]]:
    """Los tres estimadores del número de placas del capítulo 12, en el orden de su código."""
    rng = _generator(SERIAL_SEED)
    out: dict[str, list[float]] = {"momentos": [], "máximo": [], "corregido": []}
    for _ in range(SERIAL_RUNS):
        seen = rng.sample(range(1, SERIAL_TOTAL + 1), SERIAL_SEEN)
        top = max(seen)
        out["momentos"].append(2 * fmean(seen) - 1)
        out["máximo"].append(float(top))
        out["corregido"].append(top * (1 + 1 / SERIAL_SEEN) - 1)
    return out


__all__ = [
    "EXPERIMENTS", "READINGS", "SERIAL_TOTAL", "exp_relative_loglik", "scaled_chi2_pdf",
    "serial_estimates", "variance_estimates",
]
