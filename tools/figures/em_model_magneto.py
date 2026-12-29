"""Magnetostática de *Electromagnetismo y ondas* (capítulos 12 a 15): espiras, bobinas e hilos.

Única fuente de los números de las figuras de la parte III: la espira circular exacta (con las
integrales elípticas completas), los pares de bobinas de Helmholtz y anti-Helmholtz, el solenoide
finito como suma de espiras, el coaxial y la pareja de hilos. Las bobinas de Helmholtz de
referencia (capítulo 15) son `HELMHOLTZ`. Todas las corrientes en amperios y las longitudes en
metros; los campos, en teslas.
"""

import math
from dataclasses import dataclass
from typing import Final

from figures.em_model_constants import MU0

type Field2 = tuple[float, float]

AGM_TOL: Final = 1e-15          # convergencia de la media aritmético-geométrica
AXIS_TOL: Final = 1e-12         # por debajo de este rho (en radios), el punto está en el eje
HELMHOLTZ_FACTOR: Final = (4 / 5) ** 1.5


class OnWireError(ValueError):
    def __init__(self) -> None:
        super().__init__("el campo de un hilo filiforme no está definido sobre el propio hilo")


def elliptic_ke(m: float) -> tuple[float, float]:
    """Integrales elípticas completas K(m) y E(m), con m = k², por la media aritmético-geométrica.

    Se usan para el campo exacto de una espira fuera del eje.
    """
    a, b, power, total = 1.0, math.sqrt(1 - m), 0.5, m / 2
    while abs(a - b) > AGM_TOL:
        c = (a - b) / 2
        a, b = (a + b) / 2, math.sqrt(a * b)
        power *= 2
        total += power * c**2
    k = math.pi / (2 * a)
    return k, k * (1 - total)


def loop_field(radius: float, rho: float, z: float) -> Field2:
    """(B_rho, B_z) de una espira filiforme de radio `radius` en z = 0 con 1 A, en (rho, z)."""
    rho = abs(rho)
    if rho < AXIS_TOL * radius:
        return 0.0, MU0 * radius**2 / (2 * (radius**2 + z**2) ** 1.5)
    q = (radius + rho) ** 2 + z**2
    m = 4 * radius * rho / q
    if m >= 1:
        raise OnWireError
    k, e = elliptic_ke(m)
    far = (radius - rho) ** 2 + z**2
    pre = MU0 / (2 * math.pi * math.sqrt(q))
    b_z = pre * (k + (radius**2 - rho**2 - z**2) / far * e)
    b_rho = pre * z / rho * (-k + (radius**2 + rho**2 + z**2) / far * e)
    return b_rho, b_z


@dataclass(frozen=True)
class CoilPair:
    """Dos bobinas coaxiales de `turns` espiras filiformes, en z = ±spacing/2.

    Con `opposed`, la segunda lleva la corriente al revés (anti-Helmholtz).
    """

    radius: float
    spacing: float
    turns: int
    opposed: bool = False

    def field(self, current: float, rho: float, z: float) -> Field2:
        half = self.spacing / 2
        b1 = loop_field(self.radius, rho, z + half)
        b2 = loop_field(self.radius, rho, z - half)
        sign = -1.0 if self.opposed else 1.0
        scale = self.turns * current
        return scale * (b1[0] + sign * b2[0]), scale * (b1[1] + sign * b2[1])

    def centre(self, current: float) -> float:
        return self.field(current, 0.0, 0.0)[1]


@dataclass(frozen=True)
class Winding:
    """Las bobinas de Helmholtz de referencia del capítulo 15 y su hilo."""

    pair: CoilPair
    wire_diameter: float
    resistivity_20c: float

    def wire_length(self) -> float:
        return 2 * 2 * math.pi * self.pair.radius * self.pair.turns

    def resistance(self) -> float:
        area = math.pi * self.wire_diameter**2 / 4
        return self.resistivity_20c * self.wire_length() / area


HELMHOLTZ: Final = Winding(CoilPair(0.075, 0.075, 150), 0.8e-3, 1 / 58 * 1e-6)
ANTI_HELMHOLTZ: Final = CoilPair(0.075, 0.075, 150, opposed=True)


def helmholtz_constant(radius: float, turns: int) -> float:
    """B en el centro de un par de Helmholtz ideal por amperio: (4/5)^(3/2)·μ0·N/R."""
    return HELMHOLTZ_FACTOR * MU0 * turns / radius


def solenoid_field(radius: float, length: float, turns: int, rho: float, z: float) -> Field2:
    """(B_rho, B_z) con 1 A de un solenoide de `turns` espiras repartidas a lo largo de `length`.

    Las espiras van centradas en z = 0, en tramos iguales.
    """
    total_rho = total_z = 0.0
    for n in range(turns):
        z_n = -length / 2 + length * (n + 0.5) / turns
        b_rho, b_z = loop_field(radius, rho, z - z_n)
        total_rho += b_rho
        total_z += b_z
    return total_rho, total_z


def coax_field(current: float, rho: float, inner: float, outer: float) -> float:
    """B_phi de un coaxial con el conductor interior macizo y la malla como un tubo delgado."""
    if rho < inner:
        return MU0 * current * rho / (2 * math.pi * inner**2)
    if rho < outer:
        return MU0 * current / (2 * math.pi * rho)
    return 0.0


def wire_pair_potential(current: float, gap: float, x: float, y: float) -> float:
    """A_z de dos hilos paralelos en x = ±gap/2 con corrientes opuestas.

    El de la izquierda lleva la corriente hacia +z (sale del papel).
    """
    d_left = math.hypot(x + gap / 2, y)
    d_right = math.hypot(x - gap / 2, y)
    if d_left == 0 or d_right == 0:
        raise OnWireError
    return MU0 * current / (2 * math.pi) * math.log(d_right / d_left)


__all__ = [
    "ANTI_HELMHOLTZ", "HELMHOLTZ", "CoilPair", "Field2", "OnWireError", "Winding", "coax_field",
    "elliptic_ke", "helmholtz_constant", "loop_field", "solenoid_field", "wire_pair_potential",
]
