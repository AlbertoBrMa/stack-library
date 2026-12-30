"""El motor de Monte Carlo del capítulo 11 de *Probabilidad y procesos aleatorios*, en figuras.

- `radical_inverse` y `halton_point`: la secuencia de Halton (bases 2, 3, 5, 7, 11);
- `gauss5`, `GAUSS5_EXACT` y `GAUSS5_SIGMA`: la integral de prueba sobre [0, 1]⁵, su valor exacto y
  la desviación típica de f(**U**), que da el error típico teórico sigma/√N;
- `plain_stderr` y `antithetic_stderr`: el error típico estimado con N evaluaciones (con
  `standard_error`), y `halton_error`, el error absoluto de los N primeros puntos de Halton;
- `failure_boundary`: el borde del suceso raro del divisor (salida a más de 25 mV de 2,5 V) y
  `DESIGN_POINT`, la esquina del peor caso donde se centra el sorteo por importancia.
"""

import math
import random
from typing import Final

from figures.ode_plot import steady
from figures.prob_limit_model import V_NOMINAL, VIN

PRIMES: Final = (2, 3, 5, 7, 11)
DIMENSION: Final = 5
GAUSS5_EXACT: Final = (math.sqrt(math.pi) / 2 * math.erf(1)) ** DIMENSION
_SQUARE_EXACT: Final = (math.sqrt(math.pi / 8) * math.erf(math.sqrt(2))) ** DIMENSION
GAUSS5_SIGMA: Final = math.sqrt(_SQUARE_EXACT - GAUSS5_EXACT**2)
FAILURE_LIMIT: Final = 0.025                    # V
DESIGN_POINT: Final = (-0.01, 0.01)             # desviaciones relativas de R₁ y R₂


def radical_inverse(k: int, base: int) -> float:
    """Las cifras de k en la base dada, en orden inverso tras la coma (van der Corput)."""
    x, weight = 0.0, 1.0 / base
    while k:
        k, digit = divmod(k, base)
        x += digit * weight
        weight /= base
    return x


def halton_point(k: int, dimension: int = DIMENSION) -> list[float]:
    return [radical_inverse(k, b) for b in PRIMES[:dimension]]


def gauss5(u: list[float]) -> float:
    return math.exp(-sum(x * x for x in u))


def standard_error(values: list[float]) -> float:
    """s/√n de unos valores independientes, con s la desviación típica muestral."""
    n = len(values)
    mean = sum(values) / n
    return steady(math.sqrt(sum((v - mean) ** 2 for v in values) / (n - 1) / n))


def plain_stderr(n: int, azar: random.Random) -> float:
    """Error típico estimado del Monte Carlo directo con n evaluaciones."""
    return standard_error([gauss5([azar.random() for _ in range(DIMENSION)]) for _ in range(n)])


def antithetic_stderr(n: int, azar: random.Random) -> float:
    """Error típico estimado con n/2 parejas antitéticas (n evaluaciones)."""
    pairs = []
    for _ in range(n // 2):
        u = [azar.random() for _ in range(DIMENSION)]
        pairs.append((gauss5(u) + gauss5([1 - x for x in u])) / 2)
    return standard_error(pairs)


def halton_error(n: int) -> float:
    total = sum(gauss5(halton_point(k)) for k in range(1, n + 1))
    return steady(abs(total / n - GAUSS5_EXACT))


def failure_boundary(e1: float, upper: bool) -> float:
    """e₂ en el borde del suceso para una desviación e₁ de R₁: salida alta (upper) o baja."""
    ratio = (V_NOMINAL + (FAILURE_LIMIT if upper else -FAILURE_LIMIT)) / VIN
    return ((2 + e1) * ratio - 1) / (1 - ratio)


__all__ = [
    "DESIGN_POINT", "DIMENSION", "FAILURE_LIMIT", "GAUSS5_EXACT", "GAUSS5_SIGMA",
    "antithetic_stderr", "failure_boundary", "gauss5", "halton_error", "halton_point",
    "plain_stderr", "radical_inverse", "standard_error",
]
