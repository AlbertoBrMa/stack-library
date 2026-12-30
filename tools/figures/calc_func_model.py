"""Números de referencia de *Cálculo* que dibujan varias figuras (el RC está en `calc_model_rc`).

- La celda de juguete del capítulo 1 (`cell_voltage`, la misma fórmula que `v_celda`).
- La senoidal de la red: 325 V de pico y 50 Hz (capítulos 10 y 14).
- La tensión térmica kT/q a 27 °C, la temperatura nominal de SPICE (capítulo 8, como en
  *Electrónica analógica*), con las constantes exactas del SI de `em_model_constants`.
Si cambia un dato en un capítulo, se cambia aquí y se regeneran las figuras.
"""

import math
from typing import Final

from figures.em_model_constants import E_CHARGE, K_BOLTZMANN

CELL_HOURS: Final = 2.0          # descarga a 1 A de una celda de 2 Ah
CELL_NOMINAL_V: Final = 3.7
CELL_CURRENT_A: Final = 1.0
CELL_FULL_V: Final = 4.2         # V al empezar
CELL_SAG_V: Final = 0.25         # V que cae al principio (la polarización que se asienta)…
CELL_SAG_FRACTION: Final = 0.05  # …en este 5 % de la descarga
CELL_SLOPE_V: Final = 0.45       # V que baja de forma casi lineal durante la descarga
CELL_KNEE_V: Final = 0.5         # V del desplome final…
CELL_KNEE_POWER: Final = 12      # …que solo se nota cerca del final: u¹²

MAINS_PEAK_V: Final = 325.0
MAINS_HZ: Final = 50.0

SPICE_TNOM_K: Final = 300.15     # 27 °C, la temperatura nominal de SPICE
THERMAL_V: Final = K_BOLTZMANN * SPICE_TNOM_K / E_CHARGE


def cell_voltage(t_h: float) -> float:
    """Tensión de juguete de la celda del capítulo 1 a 1 A, t_h horas después de empezar.

    No es una medida: tiene la forma típica de una celda de litio (de 4,2 V a 3,0 V) con
    u = t_h/2 h, la fracción de la descarga.
    """
    u = t_h / CELL_HOURS
    sag = CELL_SAG_V * (1 - math.exp(-u / CELL_SAG_FRACTION))
    return CELL_FULL_V - sag - CELL_SLOPE_V * u - CELL_KNEE_V * u**CELL_KNEE_POWER


def mains(t_s: float) -> float:
    """Senoidal de referencia (V) en el instante t_s."""
    return MAINS_PEAK_V * math.sin(2 * math.pi * MAINS_HZ * t_s)


__all__ = [
    "CELL_CURRENT_A", "CELL_HOURS", "CELL_NOMINAL_V", "MAINS_HZ", "MAINS_PEAK_V", "SPICE_TNOM_K",
    "THERMAL_V", "cell_voltage", "mains",
]
