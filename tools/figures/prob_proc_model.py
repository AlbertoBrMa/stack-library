"""Los procesos aleatorios de los capítulos 17, 19 y 21 de *Probabilidad*: datos de sus figuras.

Cada conjunto de datos consume los números aleatorios en el mismo orden que su capítulo, con la
semilla del libro, así que las figuras dibujan lo mismo que el texto imprime. Los sorteos se
usan tal cual (la política de `prob_plot`): las figuras redondean con `steady` lo que dibujan.

- `AR_COEF`, `AR_SIGMA_W`: el AR(1) de referencia del capítulo 17 (a = 0,9 y varianza 1);
- `white`, `ar1`, `walk`, `pink`: ruido blanco, AR(1), paseo aleatorio y ruido rosa
  como suma de AR(1) con memorias repartidas en escala logarítmica (capítulo 18);
- `autocorrelation`, `allan`: estimadores de los capítulos 17 y 19;
- `unit_steps`, `bit_walk`: el paseo de ±1 a partir de bits (capítulo 21);
- `ou_exact`: el Ornstein-Uhlenbeck con su discretización exacta (el RC con ruido térmico);
- `colored_noises`: el blanco, el rosa y el marrón de los capítulos 18 y 19.
"""

import itertools
import math
import random
from collections.abc import Sequence
from functools import cache
from typing import Final

from figures.ode_plot import steady
from figures.prob_plot import rng

AR_COEF: Final = 0.9                       # el AR(1) de referencia del capítulo 17
AR_SIGMA_W: Final = math.sqrt(1 - AR_COEF * AR_COEF)    # para que su varianza sea 1
PINK_EXPONENTS: Final = range(10)          # τ = 10^(k/2) muestras, de 1 a 10^4,5
PINK_PER_DECADE: Final = 2
NOISE_SAMPLES: Final = 65536


class ShortSeriesError(ValueError):
    def __init__(self, length: int, needed: int) -> None:
        super().__init__(f"hacen falta al menos {needed} valores, no {length}")


def white(n: int, gen: random.Random, sigma: float = 1.0) -> list[float]:
    return [gen.gauss(0, sigma) for _ in range(n)]


def ar1(n: int, a: float, sigma_w: float, gen: random.Random) -> list[float]:
    """n muestras de X[k] = a·X[k-1] + W[k], arrancando ya en régimen (como los capítulos)."""
    x = gen.gauss(0, sigma_w / math.sqrt(1 - a * a))
    out = []
    for _ in range(n):
        x = a * x + gen.gauss(0, sigma_w)
        out.append(x)
    return out


def walk(steps: Sequence[float]) -> list[float]:
    """Suma acumulada de los pasos: S[n] = paso 1 + … + paso n."""
    return list(itertools.accumulate(steps))


def pink(n: int, gen: random.Random) -> list[float]:
    """Ruido rosa: diez AR(1) de varianza 1 con τ = 1…10^4,5 muestras, dos por década."""
    total = [0.0] * n
    for k in PINK_EXPONENTS:
        a = steady(math.exp(-1 / 10 ** (k / PINK_PER_DECADE)))
        total = [t + v for t, v in zip(total, ar1(n, a, math.sqrt(1 - a * a), gen), strict=True)]
    return total


def autocorrelation(x: Sequence[float], k_max: int) -> list[float]:
    """Autocorrelación estimada rho[k], k = 0…k_max, dividiendo entre N (capítulo 17)."""
    n = len(x)
    if n <= k_max:
        raise ShortSeriesError(n, k_max + 1)
    mean = sum(x) / n
    d = [v - mean for v in x]
    cov = [sum(d[i] * d[i + k] for i in range(n - k)) / n for k in range(k_max + 1)]
    return [c / cov[0] for c in cov]


def allan(x: Sequence[float], m: int) -> float:
    """Desviación de Allan con bloques de m muestras (capítulo 19)."""
    means = [sum(x[i:i + m]) / m for i in range(0, len(x) - m + 1, m)]
    if len(means) < 2:  # noqa: PLR2004 - hacen falta dos bloques para una diferencia
        raise ShortSeriesError(len(x), 2 * m)
    jumps = [b - a for a, b in itertools.pairwise(means)]
    return math.sqrt(sum(j * j for j in jumps) / (2 * len(jumps)))


def unit_steps(bits: int, n: int) -> list[int]:
    """Los n pasos ±1 de un entero de n bits al azar, del bit menos significativo al más."""
    return [1 if (bits >> k) & 1 else -1 for k in range(n)]


def bit_walk(n: int, gen: random.Random) -> list[int]:
    """Posiciones S[0] = 0, S[1]…S[n] de un paseo de ±1 sorteado con `getrandbits(n)`."""
    return [0, *itertools.accumulate(unit_steps(gen.getrandbits(n), n))]


def ou_exact(n: int, a: float, sigma: float, gen: random.Random) -> list[float]:
    """Ornstein-Uhlenbeck muestreado: AR(1) con coeficiente a y varianza estacionaria sigma²."""
    return ar1(n, a, sigma * math.sqrt(1 - a * a), gen)


type Series = tuple[float, ...]


@cache
def colored_noises() -> tuple[Series, Series, Series]:
    """Blanco, rosa y marrón de 65.536 muestras, sorteados en el orden de los capítulos 18 y 19.

    Van en tuplas porque la caché las comparte entre figuras: nadie puede modificarlas.
    """
    gen = rng()
    white_noise = tuple(white(NOISE_SAMPLES, gen))
    pink_noise = tuple(pink(NOISE_SAMPLES, gen))
    return white_noise, pink_noise, tuple(walk(white(NOISE_SAMPLES, gen)))


__all__ = [
    "AR_COEF", "AR_SIGMA_W", "NOISE_SAMPLES", "ShortSeriesError", "allan", "ar1", "autocorrelation",
    "bit_walk", "colored_noises", "ou_exact", "pink", "unit_steps", "walk", "white",
]
