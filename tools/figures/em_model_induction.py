"""Inducción de *Electromagnetismo y ondas* (capítulos 16 a 19): la transferencia inalámbrica.

Única fuente de los números de las figuras de la parte IV: las bobinas de referencia del
capítulo 17 (20 espiras de hilo de 0,8 mm sobre tubo de 75 mm), su inductancia y su mutua por
la suma de espiras coaxiales (fórmula de Maxwell con las integrales elípticas de
`em_model_magneto`), y el enlace serie-serie del capítulo 19 a la fundamental del puente.
Longitudes en metros, inductancias en henrios, potencias en vatios.
"""

import math
from dataclasses import dataclass
from typing import Final

from figures.em_model_constants import MU0
from figures.em_model_magneto import elliptic_ke

F_CPU: Final = 16e6
TOP_NOMINAL: Final = 54
SELF_TERM: Final = 2.0          # μ0·R·(ln(8R/a) - 2): autoinducción de una espira de hilo


@dataclass(frozen=True)
class Coil:
    """Bobina de una capa: `turns` espiras de radio medio `radius`, separadas `pitch`."""

    turns: int
    radius: float
    pitch: float
    wire_radius: float

    @property
    def length(self) -> float:
        return (self.turns - 1) * self.pitch

    def positions(self, start: float = 0.0) -> list[float]:
        return [start + k * self.pitch for k in range(self.turns)]


WPT_COIL: Final = Coil(20, 37.9e-3, 0.9e-3, 0.4e-3)
C_RES: Final = 27e-9            # F, polipropileno ±5 %
R_AC: Final = 0.35              # Ω, estimada (efecto pelicular y de proximidad)
R_DS: Final = 0.24              # Ω por transistor del DRV8313 a 25 °C
R_SERIES: Final = 22.0
R_LOAD: Final = 10.0
V_BUS: Final = 9.0
GAPS_MM: Final = (5, 10, 20, 30, 40, 60, 80)


def loop_mutual(r1: float, r2: float, d: float) -> float:
    """Mutua exacta entre dos espiras coaxiales de radios r1 y r2 separadas d (Maxwell)."""
    m = 4 * r1 * r2 / ((r1 + r2) ** 2 + d * d)
    k_big, e_big = elliptic_ke(m)
    k = math.sqrt(m)
    return MU0 * math.sqrt(r1 * r2) * ((2 / k - k) * k_big - 2 / k * e_big)


def loop_self(radius: float, wire_radius: float) -> float:
    return MU0 * radius * (math.log(8 * radius / wire_radius) - SELF_TERM)


def self_inductance(coil: Coil) -> float:
    zs = coil.positions()
    total = coil.turns * loop_self(coil.radius, coil.wire_radius)
    for i, z1 in enumerate(zs):
        for z2 in zs[i + 1:]:
            total += 2 * loop_mutual(coil.radius, coil.radius, z2 - z1)
    return total


def mutual(coil: Coil, gap: float) -> float:
    """Mutua entre dos bobinas iguales y coaxiales; `gap`, entre centros de espiras enfrentadas."""
    second = coil.positions(coil.length + gap)
    return sum(loop_mutual(coil.radius, coil.radius, z2 - z1)
               for z1 in coil.positions() for z2 in second)


def coupling(coil: Coil, gap: float) -> float:
    return mutual(coil, gap) / self_inductance(coil)


def bridge_frequency(top: int = TOP_NOMINAL) -> float:
    """Frecuencia de la cuadrada del Timer1 en CTC con conmutación."""
    return F_CPU / (2 * (top + 1))


@dataclass(frozen=True)
class Link:
    i1: float             # corriente de pico del emisor, A
    i2: float             # corriente de pico del receptor, A
    p_load: float         # potencia en la carga, W
    eff_total: float      # carga / lo que da el puente
    eff_link: float       # carga / lo que entra en C1 + L1


def link(k: float, f: float, inductance: float) -> Link:
    """Enlace serie-serie a la fundamental de la cuadrada de ±V_BUS (capítulo 19)."""
    w = 2 * math.pi * f
    v1 = 4 / math.pi * V_BUS
    reactance = w * inductance - 1 / (w * C_RES)
    z1 = complex(R_SERIES + 2 * R_DS + R_AC, reactance)
    z2 = complex(R_LOAD + R_AC, reactance)
    zm = 1j * w * k * inductance
    i1 = v1 / (z1 - zm**2 / z2)
    i2 = -zm * i1 / z2
    p_load = abs(i2) ** 2 / 2 * R_LOAD
    p_in = (v1 * i1.conjugate()).real / 2
    p_coil = p_in - abs(i1) ** 2 / 2 * (R_SERIES + 2 * R_DS)
    return Link(abs(i1), abs(i2), p_load, p_load / p_in, p_load / p_coil)


__all__ = [
    "C_RES", "GAPS_MM", "R_AC", "R_DS", "R_LOAD", "R_SERIES", "TOP_NOMINAL", "V_BUS", "WPT_COIL",
    "Coil", "Link", "bridge_frequency", "coupling", "link", "loop_mutual", "loop_self", "mutual",
    "self_inductance",
]
