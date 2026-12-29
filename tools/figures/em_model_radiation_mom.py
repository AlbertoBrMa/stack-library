"""El dipolo por el método de los momentos (capítulo 28 de *Electromagnetismo y ondas*).

Es el programa del proyecto, con tipos: ecuación de Pocklington en potenciales mixtos, núcleo
reducido del hilo fino, triángulos como funciones base y de prueba (Galerkin) y generador de
hueco nulo en el nodo central. Longitudes en longitudes de onda.
"""

import cmath
import math
from typing import Final

from figures.em_model_constants import ETA0
from figures.em_model_radiation import NODES, WEIGHTS
from figures.linalg import SingularMatrixError, solve

K: Final = 2 * math.pi
MIN_SEGMENTS: Final = 2

type Halves = list[list[complex]]
type PairTable = dict[tuple[int, int], tuple[Halves, complex]]


class SegmentCountError(ValueError):
    def __init__(self, n: int) -> None:
        super().__init__(f"el número de segmentos tiene que ser par y al menos 2, no {n}")


class RadiusError(ValueError):
    def __init__(self, radius: float) -> None:
        super().__init__(f"el radio {radius} tiene que ser positivo y menor que un segmento")


def segment_integrals(z: float, z1: float, z2: float, radius: float) -> tuple[complex, complex]:
    """Integrales de G y de u·G sobre [z1, z2], con la parte 1/R analítica."""
    d = z2 - z1
    flat = math.asinh((z2 - z) / radius) - math.asinh((z1 - z) / radius)
    ramp = (math.hypot(z2 - z, radius) - math.hypot(z1 - z, radius) + (z - z1) * flat) / d
    smooth0 = smooth1 = 0j
    for x, w in zip(NODES, WEIGHTS, strict=True):
        u = (x + 1) / 2
        r = math.hypot(z - (z1 + u * d), radius)
        g = (cmath.exp(-1j * K * r) - 1) / r * w * d / 2
        smooth0 += g
        smooth1 += g * u
    return (flat + smooth0) / (4 * math.pi), (ramp + smooth1) / (4 * math.pi)


def _pair(edges: list[float], radius: float, p: int, q: int) -> tuple[Halves, complex]:
    d = edges[1] - edges[0]
    halves: Halves = [[0j, 0j], [0j, 0j]]
    plain = 0j
    for x, w in zip(NODES, WEIGHTS, strict=True):
        u = (x + 1) / 2
        i0, i1 = segment_integrals(edges[p] + u * d, edges[q], edges[q + 1], radius)
        weight = w * d / 2
        for s, outer in enumerate((1 - u, u)):
            for t, inner in enumerate((i0 - i1, i1)):
                halves[s][t] += outer * inner * weight
        plain += i0 * weight
    return halves, plain


def _matrix(edges: list[float], radius: float) -> list[list[complex]]:
    n = len(edges) - 1
    d = edges[1] - edges[0]
    table: PairTable = {(p, q): _pair(edges, radius, p, q) for p in range(n) for q in range(n)}

    def halves(m: int) -> tuple[tuple[int, int, float], tuple[int, int, float]]:
        return (m - 1, 1, 1 / d), (m, 0, -1 / d)

    z = [[0j] * (n - 1) for _ in range(n - 1)]
    for m in range(1, n):
        for node in range(1, n):
            total = 0j
            for p, s, dp in halves(m):
                for q, t, dq in halves(node):
                    tri, plain = table[p, q]
                    total += 1j * K * ETA0 * tri[s][t] + ETA0 / (1j * K) * dp * dq * plain
            z[m - 1][node - 1] = total
    return z


def dipole(length: float, radius: float, n: int) -> tuple[complex, list[complex]]:
    """Impedancia de entrada y corrientes en los n + 1 nodos (ceros en las puntas), con 1 V."""
    if n < MIN_SEGMENTS or n % 2:
        raise SegmentCountError(n)
    if not 0 < radius < length / n:
        raise RadiusError(radius)
    edges = [-length / 2 + i * length / n for i in range(n + 1)]
    feed = [1.0 + 0j if m == n // 2 else 0j for m in range(1, n)]
    currents = [0j, *solve(_matrix(edges, radius), feed), 0j]
    return 1 / currents[n // 2], currents


__all__ = ["RadiusError", "SegmentCountError", "SingularMatrixError", "dipole", "segment_integrals"]
