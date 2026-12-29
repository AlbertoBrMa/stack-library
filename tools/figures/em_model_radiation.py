"""Modelos del dipolo con corriente senoidal (capítulos 27 y 28 de *Electromagnetismo y ondas*).

Todas las longitudes van en longitudes de onda (k = 2π). La corriente es la senoidal de un hilo
alimentado en el centro, I(z) = sin(k(L/2 - |z|)), y la impedancia sale del método de la FEM
inducida (Balanis, *Antenna Theory*, 4.ª ed., sec. 4.6 y 8.5), con Si y Ci integradas con
Gauss-Legendre.
"""

import math
from collections.abc import Callable
from typing import Final

from figures.em_model_constants import ETA0

K: Final = 2 * math.pi
EULER_GAMMA: Final = 0.5772156649015329
GAUSS_ORDER: Final = 8
SEGMENTS_PER_UNIT: Final = 8        # tramos de Gauss por unidad de argumento en Si y Ci
MIN_SEGMENTS: Final = 4
NEWTON_TOL: Final = 1e-15
ON_AXIS: Final = 1e-12            # sin θ por debajo del cual el campo es nulo


class GaussOrderError(ValueError):
    def __init__(self, n: int) -> None:
        super().__init__(f"la cuadratura necesita al menos un nodo, no {n}")


def gauss_legendre(n: int) -> tuple[list[float], list[float]]:
    """Nodos y pesos de Gauss-Legendre en [-1, 1] (Newton sobre la recurrencia de Bonnet)."""
    if n < 1:
        raise GaussOrderError(n)
    nodes, weights = [], []
    for i in range(1, n + 1):
        x = math.cos(math.pi * (i - 0.25) / (n + 0.5))
        derivative = 1.0
        for _ in range(100):
            p_prev, p = 1.0, x
            for degree in range(2, n + 1):
                p_prev, p = p, ((2 * degree - 1) * x * p - (degree - 1) * p_prev) / degree
            derivative = n * (x * p - p_prev) / (x * x - 1)
            step = p / derivative
            x -= step
            if abs(step) < NEWTON_TOL:
                break
        nodes.append(x)
        weights.append(2 / ((1 - x * x) * derivative * derivative))
    return nodes, weights


NODES, WEIGHTS = gauss_legendre(GAUSS_ORDER)


def _integrate(f: Callable[[float], float], a: float, b: float) -> float:
    segments = max(MIN_SEGMENTS, math.ceil(abs(b - a) * SEGMENTS_PER_UNIT))
    h = (b - a) / segments
    return sum(f(a + (i + (x + 1) / 2) * h) * w * h / 2
               for i in range(segments) for x, w in zip(NODES, WEIGHTS, strict=True))


def si(x: float) -> float:
    """Seno integral: integral de sin t / t desde 0 hasta x."""
    return _integrate(lambda t: math.sin(t) / t, 0.0, x)


def cin(x: float) -> float:
    """Integral de (1 - cos t) / t desde 0 hasta x (sin singularidad en 0)."""
    return _integrate(lambda t: (1 - math.cos(t)) / t, 0.0, x)


def ci(x: float) -> float:
    """Coseno integral, Ci(x) = gamma + ln x - Cin(x), para x > 0 (gamma, la de Euler)."""
    return EULER_GAMMA + math.log(x) - cin(x)


def pattern(length: float, theta: float) -> float:
    """|Eθ| relativo de un dipolo de longitud `length` con corriente senoidal (sin normalizar)."""
    s = math.sin(theta)
    if s < ON_AXIS:
        return 0.0
    half = K * length / 2
    return abs(math.cos(half * math.cos(theta)) - math.cos(half)) / s


def induced_emf(length: float, radius: float) -> complex:
    """Impedancia de entrada del dipolo de longitud `length` y radio `radius` (FEM inducida)."""
    kl = K * length
    c, s = math.cos(kl), math.sin(kl)
    r = (EULER_GAMMA + math.log(kl) - ci(kl) + s / 2 * (si(2 * kl) - 2 * si(kl))
         + c / 2 * (EULER_GAMMA + math.log(kl / 2) + ci(2 * kl) - 2 * ci(kl)))
    x = (2 * si(kl) + c * (2 * si(kl) - si(2 * kl))
         - s * (2 * ci(kl) - ci(2 * kl) - ci(2 * K * radius**2 / length)))
    feed = math.sin(kl / 2) ** 2
    return complex(ETA0 / (2 * math.pi) * r, ETA0 / (4 * math.pi) * x) / feed


__all__ = ["GaussOrderError", "ci", "cin", "gauss_legendre", "induced_emf", "pattern", "si"]
