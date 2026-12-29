"""Las pérdidas y la carta de Smith del coaxial de referencia (Belden 8240, RG-58).

Los datos del cable (diámetros, εr, tan δ, atenuación nominal) están en `em_model_coax`. Lo
usan las figuras del capítulo 23.
"""

import math
from dataclasses import dataclass

from figures.em_model_coax import (
    COAX_INNER_D,
    COAX_OUTER_D,
    COAX_TAND,
    coax_capacitance,
    coax_log_ratio,
    coax_z0,
)
from figures.em_model_constants import MU0
from figures.em_model_waves import NP_TO_DB, SIGMA_CU


@dataclass(frozen=True)
class Rlgc:
    """Parámetros por metro de una línea: Ω/m, H/m, S/m y F/m."""

    resistance: float
    inductance: float
    conductance: float
    capacitance: float


def coax_rlgc(f: float, sigma: float = SIGMA_CU, tand: float = COAX_TAND) -> Rlgc:
    """Resistencia por efecto pelicular en los dos conductores y fuga por tan δ."""
    rs = math.sqrt(math.pi * f * MU0 / sigma)
    c = coax_capacitance()
    return Rlgc(
        resistance=rs / (2 * math.pi) * (2 / COAX_INNER_D + 2 / COAX_OUTER_D),
        inductance=MU0 / (2 * math.pi) * coax_log_ratio(),
        conductance=2 * math.pi * f * c * tand,
        capacitance=c,
    )


def loss_db_per_100m(f: float) -> tuple[float, float]:
    """Atenuación del conductor y del dieléctrico, en dB/100 m (aproximación de pocas pérdidas)."""
    p = coax_rlgc(f)
    z0 = coax_z0()
    return p.resistance / (2 * z0) * NP_TO_DB * 100, p.conductance * z0 / 2 * NP_TO_DB * 100


def reflection(z: complex) -> complex:
    """Coeficiente de reflexión de una impedancia normalizada: su punto en la carta de Smith."""
    return (z - 1) / (z + 1)


def toward_generator(gamma: complex, electrical_turns: float) -> complex:
    """Γ a una distancia de la carga de `electrical_turns` longitudes de onda (gira 2βd)."""
    return gamma * complex(math.cos(4 * math.pi * electrical_turns),
                           -math.sin(4 * math.pi * electrical_turns))


def vswr(gamma: complex) -> float:
    return (1 + abs(gamma)) / (1 - abs(gamma))


__all__ = ["Rlgc", "coax_rlgc", "loss_db_per_100m", "reflection", "toward_generator", "vswr"]
