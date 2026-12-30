"""Datos de las figuras del capítulo 15 de *Probabilidad y procesos aleatorios* (regresión).

La Pt100 sale de `la_space_model` (las mismas 21 medidas de *Álgebra lineal*); las calibraciones
repetidas y los chips de la regresión hacia la media repiten, con su semilla y en su orden, el
código del capítulo. Los sorteos se usan tal cual y lo que se dibuja y pasa por la libm se
redondea con `ode_plot.steady`.
"""

import math
import random
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Final

from figures.la_space_model import (
    A_IEC,
    B_IEC,
    R0,
    SIGMA,
    iec_resistance,
    pt100_measurements,
    pt100_temps,
    residuals,
)
from figures.linalg import Matrix, dot, solve
from figures.ode_plot import steady

DEGREE: Final = 2
REPEAT_SEED: Final = 2027
REPEATS: Final = 2000
CHIPS_SEED: Final = 2028
CHIPS: Final = 10000
OFFSET_SIGMA: Final = 1.0       # mV
NOISE_SIGMA: Final = 0.5        # mV
REWORK_LIMIT: Final = 2.0       # mV


@dataclass(frozen=True)
class Fit:
    coef: list[float]
    inverse: Matrix             # (AᵀA)⁻¹
    s: float                    # desviación típica estimada del ruido

    def leverage(self, t: float) -> float:
        """gᵀ(AᵀA)⁻¹g con g = (1, T, T², …): la varianza de la curva en T, en unidades de σ²."""
        g = [t**k for k in range(len(self.coef))]
        return sum(g[i] * self.inverse[i][j] * g[j] for i in range(len(g)) for j in range(len(g)))


def _columns(ts: Sequence[float], degree: int) -> list[list[float]]:
    return [[t**k for t in ts] for k in range(degree + 1)]


def fit(ts: Sequence[float], ys: Sequence[float], degree: int = DEGREE) -> Fit:
    columns = _columns(ts, degree)
    ata = [[dot(ci, cj) for cj in columns] for ci in columns]
    coef = solve(ata, [dot(c, ys) for c in columns])
    size = degree + 1
    by_column = [solve(ata, [float(i == j) for i in range(size)]) for j in range(size)]
    inverse = [[by_column[j][i] for j in range(size)] for i in range(size)]
    rss = sum(r * r for r in residuals(ts, ys, degree))
    return Fit(coef, inverse, math.sqrt(rss / (len(ts) - size)))


def reference_fit() -> Fit:
    return fit(pt100_temps(), pt100_measurements())


def repeated_coefficients() -> list[tuple[float, float]]:
    """(A, B) de las 2000 calibraciones simuladas del capítulo, con A = c1/c0 y B = c2/c0."""
    rng = random.Random(REPEAT_SEED)  # noqa: S311 - datos sintéticos reproducibles
    ts = pt100_temps()
    out = []
    for _ in range(REPEATS):
        ys = [iec_resistance(t) + rng.gauss(0, SIGMA) for t in ts]
        c0, c1, c2 = fit(ts, ys).coef
        out.append((c1 / c0, c2 / c0))
    return out


def coefficient_covariance() -> Matrix:
    """Covarianza de (A, B) por el método delta, J sigma^2 (A^T A)^-1 J^T (coeficientes reales).

    A = c1/c0 y B = c2/c0, así que la fila k de J es (-c_k/c0^2, 1/c0 en c_k).
    """
    inverse = reference_fit().inverse
    c0 = R0
    true = (R0, R0 * A_IEC, R0 * B_IEC)
    size = len(true)
    jac = []
    for k in (1, 2):
        row = [-true[k] / c0**2, 0.0, 0.0]
        row[k] = 1 / c0
        jac.append(row)
    return [
        [SIGMA**2 * sum(gi[a] * inverse[a][b] * gj[b] for a in range(size) for b in range(size))
         for gj in jac]
        for gi in jac
    ]


def band_halfwidth(fitted: Fit, t: float, quantile: float, *, prediction: bool) -> float:
    """Semianchura de la banda en T: t·s·sqrt(lev) (confianza) o t·s·sqrt(1 + lev) (predicción)."""
    lev = fitted.leverage(t) + (1.0 if prediction else 0.0)
    return steady(quantile * fitted.s * math.sqrt(lev))


def reference_residuals() -> list[tuple[float, float]]:
    ts = pt100_temps()
    return [(t, steady(r)) for t, r in zip(ts, residuals(ts, pt100_measurements(), DEGREE),
                                         strict=True)]


def ellipse_points(cov: Matrix, center: tuple[float, float], k: float,
                   steps: int = 120) -> list[tuple[float, float]]:
    """Contorno de Mahalanobis k de una normal de covarianza 2x2 `cov` (por Cholesky)."""
    l11 = math.sqrt(cov[0][0])
    l21 = cov[1][0] / l11
    l22 = math.sqrt(cov[1][1] - l21 * l21)
    out = []
    for i in range(steps + 1):
        u, v = k * math.cos(2 * math.pi * i / steps), k * math.sin(2 * math.pi * i / steps)
        out.append((steady(center[0] + l11 * u), steady(center[1] + l21 * u + l22 * v)))
    return out


def inside_fraction(points: Sequence[tuple[float, float]], cov: Matrix,
                    center: tuple[float, float], k: float) -> float:
    """Fracción de los puntos con distancia de Mahalanobis menor que k."""
    det = cov[0][0] * cov[1][1] - cov[0][1] * cov[1][0]
    count = 0
    for x, y in points:
        dx, dy = x - center[0], y - center[1]
        d2 = (cov[1][1] * dx * dx - 2 * cov[0][1] * dx * dy + cov[0][0] * dy * dy) / det
        count += d2 < k * k
    return count / len(points)


def offsets() -> tuple[list[float], list[float]]:
    """Primera y segunda medida del offset de los 10.000 chips, en mV."""
    rng = random.Random(CHIPS_SEED)  # noqa: S311 - datos sintéticos reproducibles
    truth = [rng.gauss(0.0, OFFSET_SIGMA) for _ in range(CHIPS)]
    first = [v + rng.gauss(0.0, NOISE_SIGMA) for v in truth]
    second = [v + rng.gauss(0.0, NOISE_SIGMA) for v in truth]
    return first, second


def regression_slope() -> float:
    return OFFSET_SIGMA**2 / (OFFSET_SIGMA**2 + NOISE_SIGMA**2)


__all__ = [
    "REWORK_LIMIT",
    "Fit",
    "band_halfwidth",
    "coefficient_covariance",
    "ellipse_points",
    "fit",
    "inside_fraction",
    "offsets",
    "reference_fit",
    "reference_residuals",
    "regression_slope",
    "repeated_coefficients",
]
