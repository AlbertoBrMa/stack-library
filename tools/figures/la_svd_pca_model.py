"""Los datos del capítulo 21 (análisis de componentes principales): única fuente para las figuras.

`sensor_data` es la tabla de 300 medidas de los cinco sensores del armario de un convertidor, con
la misma semilla y el mismo orden de sorteos que el capítulo; cada valor se redondea a la resolución
del sensor, así que un último bit distinto de la libm (que `gauss` usa) no cambia nada. `arc_data`
son las lecturas de un sensor de ángulo, en un arco de circunferencia, para el ejemplo no lineal.
"""

import math
import random
from collections.abc import Sequence
from typing import Final, NamedTuple

from figures.la_svd_model import svd_jacobi
from figures.linalg import Matrix

SEED: Final = 2026
SAMPLES: Final = 300
NAMES: Final = ("T disipador", "T ambiente", "corriente", "batería", "ventilador")
ARC_POINTS: Final = 41
ARC_DEGREES: Final = 120
ARC_DIGITS: Final = 4


class Pca(NamedTuple):
    """Medias, direcciones principales (filas) y varianzas de cada componente, de mayor a menor."""

    means: list[float]
    directions: Matrix
    variances: list[float]


def sensor_data(samples: int = SAMPLES) -> Matrix:
    """T del disipador y ambiente (°C), corriente (A), batería (V) y ventilador (rpm)."""
    rng = random.Random(SEED)  # noqa: S311 - datos sintéticos reproducibles, no criptografía
    rows: Matrix = []
    for _ in range(samples):
        load, ambient = rng.gauss(0, 1), rng.gauss(0, 1)
        rows.append([
            round(45 + 8 * load + 3 * ambient + rng.gauss(0, 0.5), 2),
            round(25 + 3 * ambient + rng.gauss(0, 0.3), 2),
            round(5 + 1.5 * load + rng.gauss(0, 0.05), 2),
            round(12.6 - 0.15 * load + rng.gauss(0, 0.02), 2),
            float(round(2000 + 400 * load + 150 * ambient + rng.gauss(0, 30))),
        ])
    return rows


def arc_data() -> Matrix:
    """(cos θ, sin θ) de 0 a 120° en pasos iguales, redondeados a cuatro decimales."""
    step = math.radians(ARC_DEGREES) / (ARC_POINTS - 1)
    return [[round(math.cos(k * step), ARC_DIGITS), round(math.sin(k * step), ARC_DIGITS)]
            for k in range(ARC_POINTS)]


def columns(rows: Sequence[Sequence[float]], picked: Sequence[int]) -> Matrix:
    return [[row[j] for j in picked] for row in rows]


def deviations(rows: Sequence[Sequence[float]], means: Sequence[float]) -> list[float]:
    """Desviación típica muestral (con n - 1) de cada columna, alrededor de `means`."""
    n = len(rows)
    return [math.sqrt(sum((row[j] - means[j]) ** 2 for row in rows) / (n - 1))
            for j in range(len(means))]


def pca(rows: Sequence[Sequence[float]], *, standardize: bool = False) -> Pca:
    """PCA por la SVD de los datos centrados (y divididos por su desviación típica si se pide)."""
    n, p = len(rows), len(rows[0])
    means = [sum(row[j] for row in rows) / n for j in range(p)]
    centred = [[row[j] - means[j] for j in range(p)] for row in rows]
    if standardize:
        spread = deviations(rows, means)
        centred = [[r[j] / spread[j] for j in range(p)] for r in centred]
    svd = svd_jacobi(centred)
    return Pca(means, svd.v, [s * s / (n - 1) for s in svd.s])


def explained(variances: Sequence[float]) -> list[float]:
    """Fracción de la varianza total que recoge cada componente."""
    total = sum(variances)
    return [v / total for v in variances]


__all__ = [
    "NAMES", "Pca", "arc_data", "columns", "deviations", "explained", "pca", "sensor_data",
]
