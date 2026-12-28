"""Datos y modelos del centro de transformación de cliente (capítulo 24 de *Instalaciones*).

Única fuente de los números de sus figuras:

- la impedancia de la red de 20 kV en el nudo B3 del alimentador de *Sistemas eléctricos de
  potencia*, sacada de pandapower (`calc_sc` con la red `red_ct()` del capítulo; directa y
  homopolar, esta con los 3·25,4 Ω del neutro de la subestación);
- el electrodo de la tierra de protección: bucle de 6 por 5 m con ocho picas, con la resistencia
  proporcional a la resistividad que da el proyecto tipo MT 2.11.01 de i-DE (13,41 Ω con
  200 Ω·m);
- el potencial del terreno alrededor del electrodo, visto de lejos como una semiesfera.
"""

import math
from typing import Final

from figures.inst_model_common import C_MAX
from figures.inst_model_earth import RHO_SOIL, hemisphere_distance, hemisphere_potential
from figures.inst_model_supply import MV_KV

U_MT: Final = MV_KV * 1e3        # V, tensión nominal del alimentador
Z1_B3: Final = complex(2.153588, 3.595108)     # Ω, directa en B3
Z0_B3: Final = complex(3.046385, 86.502815)    # Ω, homopolar en B3
R_ELECTRODE_200: Final = 13.41  # Ω con 200 Ω·m, bucle de 6 por 5 m con ocho picas (MT 2.11.01)
KR_ELECTRODE: Final = R_ELECTRODE_200 / 200.0  # Ω/(Ω·m)
JOIN_LIMIT: Final = 1000.0       # V: por debajo, el proyecto tipo admite tierras unidas
TT_LIMIT: Final = 1200.0         # V, ITC-BT-18 apartado 11, con despeje en 5 s o menos


def electrode_resistance(rho: float = RHO_SOIL) -> float:
    """Resistencia de la tierra de protección del centro, en Ω."""
    return KR_ELECTRODE * rho


def earth_fault_current(r_earth: float) -> float:
    """Corriente de una falta fase-tierra en el centro, en A, con la tierra `r_earth` en serie."""
    u0 = C_MAX * U_MT / math.sqrt(3)
    return abs(3 * u0 / (2 * Z1_B3 + Z0_B3 + 3 * r_earth))


def ground_potential(current: float, distance: float, rho: float = RHO_SOIL) -> float:
    """Potencial del terreno a `distance` metros del electrodo, visto como semiesfera, en V."""
    return hemisphere_potential(rho, current, distance)


def separation(current: float, limit: float, rho: float = RHO_SOIL) -> float:
    """Distancia a la que el potencial del terreno baja a `limit` voltios, en m."""
    return hemisphere_distance(rho, current, limit)


__all__ = [
    "JOIN_LIMIT", "KR_ELECTRODE", "R_ELECTRODE_200", "TT_LIMIT", "U_MT", "Z0_B3", "Z1_B3",
    "earth_fault_current", "electrode_resistance", "ground_potential", "separation",
]
