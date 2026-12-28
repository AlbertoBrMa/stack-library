"""Electrodos de tierra en un terreno uniforme (capítulo 13 de *Instalaciones eléctricas*).

Cada electrodo se parte en trozos rectos y se resuelve por el método del potencial medio, con la
imagen de cada trozo en la superficie del terreno: da la resistencia de tierra, el reparto de la
corriente y el potencial de la superficie. La vivienda de referencia está en `inst_model_earth`.
"""

import itertools
import math
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Final

from figures.inst_model_earth import HOUSE_PLAN, RING_DEPTH, RING_SECTION

ROD_LENGTH: Final = 2.0          # m, pica de referencia
ROD_RADIUS: Final = 0.007        # m
ROD_PARTS: Final = 8
RING_PARTS: Final = 8            # trozos por lado del anillo

type Point3 = tuple[float, float, float]


@dataclass(frozen=True)
class Segment:
    """Trozo recto de electrodo, de `a` a `b` (z positiva hacia abajo), de radio `radius`."""

    a: Point3
    b: Point3
    radius: float

    @property
    def length(self) -> float:
        return math.dist(self.a, self.b)

    def midpoint(self) -> Point3:
        return tuple((p + q) / 2 for p, q in zip(self.a, self.b, strict=True))  # type: ignore[return-value]


def _line_potential(seg: Segment, point: Point3) -> float:
    """Potencial en `point` de 1 A repartido en `seg`, en medio infinito, dividido por rho/4π."""
    ax, ay, az = seg.a
    ux, uy, uz = (q - p for p, q in zip(seg.a, seg.b, strict=True))
    length = seg.length
    ux, uy, uz = ux / length, uy / length, uz / length
    dx, dy, dz = point[0] - ax, point[1] - ay, point[2] - az
    along = dx * ux + dy * uy + dz * uz
    across2 = max(dx * dx + dy * dy + dz * dz - along * along, seg.radius**2)
    s0, s1 = -along, length - along
    total = math.asinh(s1 / math.sqrt(across2)) - math.asinh(s0 / math.sqrt(across2))
    return total / length


def _mirror(seg: Segment) -> Segment:
    return Segment((seg.a[0], seg.a[1], -seg.a[2]), (seg.b[0], seg.b[1], -seg.b[2]), seg.radius)


def _unit_potential(seg: Segment, point: Point3, rho: float) -> float:
    """Potencial en `point` de 1 A en `seg`, con su imagen en la superficie del terreno."""
    total = _line_potential(seg, point) + _line_potential(_mirror(seg), point)
    return total * rho / (4 * math.pi)


def current_shares(segments: Sequence[Segment], rho: float) -> tuple[float, list[float]]:
    """Método del potencial medio: (resistencia de tierra, reparto de 1 A entre los trozos).

    Todos los trozos están al mismo potencial; se reparte la corriente para que lo estén en sus
    puntos medios, y la resistencia es ese potencial común entre la corriente total.
    """
    matrix = [[_unit_potential(sj, si.midpoint(), rho) for sj in segments] for si in segments]
    currents = _solve(matrix, [1.0] * len(segments))
    total = sum(currents)
    return 1.0 / total, [i / total for i in currents]


def electrode_resistance(segments: Sequence[Segment], rho: float) -> float:
    return current_shares(segments, rho)[0]


def surface_fraction(segments: Sequence[Segment], rho: float, x: float, y: float) -> float:
    """Potencial de la superficie en (x, y), como fracción del potencial del electrodo."""
    resistance, shares = current_shares(segments, rho)
    point = (x, y, 0.0)
    v = sum(i * _unit_potential(s, point, rho) for i, s in zip(shares, segments, strict=True))
    return v / resistance


def rod_segments(x: float, y: float, top: float = 0.0, length: float = ROD_LENGTH,
                 radius: float = ROD_RADIUS, parts: int = ROD_PARTS) -> list[Segment]:
    """Pica vertical desde `top` (m de profundidad), partida en `parts` trozos."""
    step = length / parts
    return [Segment((x, y, top + k * step), (x, y, top + (k + 1) * step), radius)
            for k in range(parts)]


def _solve(a: list[list[float]], b: list[float]) -> list[float]:
    """Gauss con pivote parcial (sistemas pequeños, sin dependencias)."""
    n = len(b)
    m = [[*row, b[k]] for k, row in enumerate(a)]
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(m[r][col]))
        m[col], m[piv] = m[piv], m[col]
        for r in range(col + 1, n):
            f = m[r][col] / m[col][col]
            for c in range(col, n + 1):
                m[r][c] -= f * m[col][c]
    x = [0.0] * n
    for r in range(n - 1, -1, -1):
        x[r] = (m[r][n] - sum(m[r][c] * x[c] for c in range(r + 1, n))) / m[r][r]
    return x


def ring_segments(
    plan: tuple[float, float] = HOUSE_PLAN, depth: float = RING_DEPTH,
    section_mm2: float = RING_SECTION, per_side: int = RING_PARTS,
) -> list[Segment]:
    """El anillo rectangular de la cimentación partido en trozos iguales por lado."""
    radius = math.sqrt(section_mm2 / math.pi) / 1000
    w, h = plan
    corners = [(0.0, 0.0), (w, 0.0), (w, h), (0.0, h), (0.0, 0.0)]
    segments = []
    for (x0, y0), (x1, y1) in itertools.pairwise(corners):
        for k in range(per_side):
            p = (x0 + (x1 - x0) * k / per_side, y0 + (y1 - y0) * k / per_side, depth)
            q = (x0 + (x1 - x0) * (k + 1) / per_side, y0 + (y1 - y0) * (k + 1) / per_side, depth)
            segments.append(Segment(p, q, radius))
    return segments


__all__ = ["Point3", "Segment", "current_shares", "electrode_resistance", "ring_segments",
           "rod_segments", "surface_fraction"]
