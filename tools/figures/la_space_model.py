"""Datos de la parte III de *Álgebra lineal*: la Pt100 de referencia y los ajustes de las figuras.

Es la única fuente de las medidas sintéticas de los capítulos 13 y 14: la curva de la IEC 60751
para T ≥ 0 °C, R(T) = R0·(1 + A·T + B·T²), en 21 temperaturas de 0 a 200 °C, más un ruido
gaussiano de sigma = 0,05 Ω de `random.Random(2026)`, en el mismo orden que el código de los
capítulos. `random.gauss` usa la libm (log, cos), así que las medidas se redondean a
`DIGITS` cifras decimales: las figuras no dependen del último bit.
"""

import random
from collections.abc import Sequence
from typing import Final

from figures.linalg import dot, solve

R0: Final = 100.0
A_IEC: Final = 3.9083e-3
B_IEC: Final = -5.775e-7
SIGMA: Final = 0.05
SEED: Final = 2026
STEP_C: Final = 10.0
POINTS: Final = 21
DIGITS: Final = 9

LINE_T: Final = (0.0, 1.0, 2.0, 3.0)
LINE_Y: Final = (1.0, 2.0, 4.0, 5.0)


def iec_resistance(t: float) -> float:
    return R0 * (1 + A_IEC * t + B_IEC * t * t)


def pt100_temps() -> list[float]:
    return [STEP_C * k for k in range(POINTS)]


def pt100_measurements() -> list[float]:
    """Las 21 resistencias medidas, en ohmios, en el orden de `pt100_temps`."""
    rng = random.Random(SEED)  # noqa: S311 - ruido sintético reproducible, no criptografía
    return [round(iec_resistance(t) + rng.gauss(0, SIGMA), DIGITS) for t in pt100_temps()]


def poly_fit(ts: Sequence[float], ys: Sequence[float], degree: int) -> list[float]:
    """Coeficientes c0…c_degree del polinomio de mínimos cuadrados (ecuaciones normales)."""
    columns = [[t**k for t in ts] for k in range(degree + 1)]
    ata = [[dot(ci, cj) for cj in columns] for ci in columns]
    atb = [dot(ci, ys) for ci in columns]
    return solve(ata, atb)


def poly_value(coef: Sequence[float], t: float) -> float:
    return sum(c * t**k for k, c in enumerate(coef))


def residuals(ts: Sequence[float], ys: Sequence[float], degree: int) -> list[float]:
    coef = poly_fit(ts, ys, degree)
    return [y - poly_value(coef, t) for t, y in zip(ts, ys, strict=True)]


__all__ = [
    "A_IEC", "B_IEC", "LINE_T", "LINE_Y", "R0", "SIGMA", "iec_resistance", "poly_fit",
    "poly_value", "pt100_measurements", "pt100_temps", "residuals",
]
