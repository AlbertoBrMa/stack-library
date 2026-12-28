"""El neutro cortado (capítulos 18 y 26 de *Instalaciones eléctricas y protecciones*).

Tres grupos de cargas resistivas monofásicas, uno por fase, con el neutro de la red cortado: el
centro de la estrella flota donde lo pone el teorema de Millman, y cada grupo recibe la tensión
entre su fase y ese centro.
"""

import cmath
import math
from typing import Final

from figures.inst_model_common import U_PHASE

PHASE_ANGLES: Final = (0.0, -120.0, 120.0)       # grados de L1, L2 y L3
SHOP_NIGHT_W: Final = (1500.0, 2100.0, 200.0)    # local de noche (capítulo 18)
STREET_CASE_W: Final = (300.0, 4000.0, 2000.0)   # L1 (la vivienda), L2 y L3 (capítulo 26)

type Powers = tuple[float, float, float]


def phase_sources() -> list[complex]:
    """Fasores de las tensiones fase-neutro de la red (V)."""
    return [cmath.rect(U_PHASE, math.radians(a)) for a in PHASE_ANGLES]


def floating_neutral(powers_w: Powers) -> complex:
    """Tensión del centro de la estrella de cargas respecto al neutro de la red (V)."""
    y = [p / U_PHASE**2 for p in powers_w]
    return sum(e * yi for e, yi in zip(phase_sources(), y, strict=True)) / sum(y)


def load_voltages(powers_w: Powers) -> list[float]:
    """Tensión eficaz que recibe cada grupo con el neutro cortado (V)."""
    vn = floating_neutral(powers_w)
    return [abs(e - vn) for e in phase_sources()]


__all__ = ["PHASE_ANGLES", "SHOP_NIGHT_W", "STREET_CASE_W", "Powers", "floating_neutral",
           "load_voltages", "phase_sources"]
