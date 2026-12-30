"""El ajuste de la carga RC del proyecto del capítulo 26 de *Cálculo*, con números normales.

Única fuente de los datos de sus figuras: las mismas medidas sintéticas que genera el capítulo
(`random.Random(2026)`, una llamada a `gauss` por punto), el coste medio y los caminos del
descenso de gradiente y de Gauss-Newton. Las derivadas van escritas a mano: el capítulo las saca
con la diferenciación automática del capítulo 9, y un test comprueba que coinciden.
"""

import math
import random
from typing import Final

from figures.calc_model_rc import V_SOURCE

SEED: Final = 2026
V_TRUE: Final = V_SOURCE  # V
TAU_TRUE: Final = 1.1     # s: el condensador de 100 μF resulta ser de 110 μF
SIGMA: Final = 0.05       # V: ruido de las medidas
SAMPLES: Final = 41
DT: Final = 0.1           # s

type Data = list[tuple[float, float]]
type Point = tuple[float, float]


class SingularNormalsError(ValueError):
    def __init__(self) -> None:
        super().__init__("JᵀJ es singular: las medidas no distinguen los dos parámetros")


def measurements(sigma: float = SIGMA, seed: int = SEED) -> Data:
    """Las 41 medidas (t, v) del enunciado, idénticas a las de `medidas_sinteticas`."""
    rng = random.Random(seed)  # noqa: S311 - ruido sintético reproducible, no criptografía
    return [(k * DT, V_TRUE * (1 - math.exp(-k * DT / TAU_TRUE)) + rng.gauss(0.0, sigma))
            for k in range(SAMPLES)]


def model(t: float, v_final: float, tau: float) -> float:
    return v_final * (1 - math.exp(-t / tau))


def jacobian_row(t: float, v_final: float, tau: float) -> Point:
    """(∂modelo/∂V, ∂modelo/∂τ) en el instante t."""
    decay = math.exp(-t / tau)
    return 1 - decay, -v_final * t / tau**2 * decay


def cost(v_final: float, tau: float, data: Data) -> float:
    """Media de los cuadrados de los residuos."""
    return sum((v - model(t, v_final, tau)) ** 2 for t, v in data) / len(data)


def gradient(v_final: float, tau: float, data: Data) -> Point:
    """Gradiente del coste: -(2/n)·Σ rₖ·Jₖ."""
    gv = gt = 0.0
    for t, v in data:
        r = v - model(t, v_final, tau)
        jv, jt = jacobian_row(t, v_final, tau)
        gv, gt = gv - 2 * r * jv, gt - 2 * r * jt
    return gv / len(data), gt / len(data)


def descent_path(data: Data, start: Point, step: float, iterations: int) -> list[Point]:
    path = [start]
    for _ in range(iterations):
        v_final, tau = path[-1]
        gv, gt = gradient(v_final, tau, data)
        path.append((v_final - step * gv, tau - step * gt))
    return path


def gauss_newton_step(data: Data, v_final: float, tau: float) -> Point:
    """(ΔV, Δτ) de las ecuaciones normales (JᵀJ)·Δ = Jᵀr, resueltas por Cramer."""
    a = b = c = g1 = g2 = 0.0
    for t, v in data:
        r = v - model(t, v_final, tau)
        jv, jt = jacobian_row(t, v_final, tau)
        a, b, c = a + jv * jv, b + jv * jt, c + jt * jt
        g1, g2 = g1 + jv * r, g2 + jt * r
    det = a * c - b * b
    if det <= 0:
        raise SingularNormalsError
    return (c * g1 - b * g2) / det, (a * g2 - b * g1) / det


def gauss_newton_path(data: Data, start: Point, iterations: int) -> list[Point]:
    path = [start]
    for _ in range(iterations):
        v_final, tau = path[-1]
        dv, dt = gauss_newton_step(data, v_final, tau)
        path.append((v_final + dv, tau + dt))
    return path


__all__ = [
    "DT", "SAMPLES", "SEED", "SIGMA", "TAU_TRUE", "V_TRUE", "Data", "SingularNormalsError",
    "cost", "descent_path", "gauss_newton_path", "gauss_newton_step", "gradient", "jacobian_row",
    "measurements", "model",
]
