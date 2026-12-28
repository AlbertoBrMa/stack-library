"""Datos y cálculos de la parte III de *Instalaciones eléctricas y protecciones* (capítulos 10-14).

Única fuente de los números que dibujan las figuras de esos capítulos: la tierra de la vivienda de
referencia, los valores convencionales del cuerpo humano, la tabla de la ITC-RAT-13, los tiempos de
corte de los diferenciales y las semiesferas equivalentes de un electrodo (los electrodos reales, en
`inst_model_electrodes`). Cada dato lleva su
procedencia; los capítulos repiten las cuentas en sus bloques de Python y un test comprueba que
coinciden.
"""

import itertools
import math
from dataclasses import dataclass
from typing import Final

from figures.inst_model_common import U_PHASE

# --- La vivienda de referencia (capítulo 13; ITC-BT-18, tablas 3 y 5) ---
RHO_SOIL: Final = 200.0          # Ω·m, arena arcillosa (tabla 3: 50 a 500 Ω·m)
RHO_DRY: Final = 600.0           # Ω·m, la misma en un verano seco (hipótesis del libro)
HOUSE_PLAN: Final = (12.0, 8.0)  # m, planta de la vivienda
RING_DEPTH: Final = 0.8          # m, recomendación de la GUÍA-BT-26
RING_SECTION: Final = 35.0       # mm², cobre desnudo
RB_SERVICE: Final = 20.0         # Ω, tierra de servicio del neutro en el CT (hipótesis del libro)
RA_SHOP: Final = 6.7             # Ω, tierra del local comercial de referencia (capítulo 17)

# --- El cuerpo (ITC-RAT-13, apartado 1.1) ---
Z_BODY: Final = 1000.0           # Ω, mano-pies
R_SHOE: Final = 2000.0           # Ω por pie, calzado de suela aislante
FOOT_FACTOR: Final = 3.0         # resistencia de contacto de un pie = 3·rho_s

# --- Tiempos máximos de corte de un diferencial de tipo general (GUÍA-BT-24, anexo I) ---
RCD_MULTIPLES: Final = (1.0, 2.0, 5.0)
RCD_TIMES: Final = (0.3, 0.15, 0.04)
RCD_THRESHOLD: Final = 0.5       # dispara entre 0,5·IΔn e IΔn
# Tipo S (selectivo), UNE-EN 61008-1, tabla 1: tiempo máximo de corte y mínimo de no actuación en
# IΔn, 2·IΔn y 5·IΔn. El mínimo de 0,04 s es el de la columna de 500 A; las figuras lo extienden
# desde 5·IΔn, donde la norma ya no fija nada más.
RCD_S_MAX_TIMES: Final = (0.5, 0.2, 0.15)
RCD_S_MIN_TIMES: Final = (0.13, 0.06, 0.05)
RCD_S_MIN_FLOOR: Final = 0.04

# --- ITC-RAT-13, tabla 1: tensión de contacto aplicada admisible ---
UCA_TIMES: Final = (0.05, 0.10, 0.20, 0.30, 0.40, 0.50, 1.00, 2.00, 5.00, 10.00)
UCA_VOLTS: Final = (735.0, 633.0, 528.0, 420.0, 310.0, 204.0, 107.0, 90.0, 81.0, 80.0)
UCA_LONG: Final = 50.0           # V, para más de 10 s

# --- Puntos de las zonas tiempo-corriente publicados en fuentes abiertas (mA, s) ---
PERCEPTION_MA: Final = 0.5       # curva a (NTP 400, INSST)
LET_GO_MA: Final = 10.0          # no soltar en contactos largos (NTP 400)


@dataclass(frozen=True)
class ShockPoint:
    current_ma: float
    time_s: float
    text: str


SHOCK_POINTS: Final = (
    ShockPoint(50.0, 0.13, "no soltar (INSST)"),
    ShockPoint(50.0, 0.90, "fibrilación (INSST)"),
    ShockPoint(100.0, 0.50, "junto a c1 (ABB)"),
)


def ring_resistance_itc(rho: float, length: float) -> float:
    """Conductor enterrado horizontalmente: R = 2·rho/L (ITC-BT-18, tabla 5)."""
    return 2 * rho / length


def ring_length(plan: tuple[float, float] = HOUSE_PLAN) -> float:
    return 2 * (plan[0] + plan[1])


RA_HOUSE: Final = ring_resistance_itc(RHO_SOIL, ring_length())
RA_HOUSE_DRY: Final = ring_resistance_itc(RHO_DRY, ring_length())


def feet_resistance(rho_surface: float, *, shoes: bool = True) -> float:
    """Los dos pies en paralelo, cada uno con su calzado y su contacto 3·rho_s."""
    one = (R_SHOE if shoes else 0.0) + FOOT_FACTOR * rho_surface
    return one / 2


def rcd_max_time(current: float, rated: float) -> float | None:
    """Tiempo máximo de corte (s); None por debajo de IΔn, donde no está obligado a disparar."""
    time = None
    for multiple, limit in zip(RCD_MULTIPLES, RCD_TIMES, strict=True):
        if current >= multiple * rated:
            time = limit
    return time


type Edge = list[tuple[float, float]]


def staircase(start: float, steps: tuple[float, ...], values: tuple[float, ...],
              end: float) -> Edge:
    """Escalera (I, t) desde `start` hasta `end` que salta a values[k + 1] en cada steps[k]."""
    points = [(start, values[0])]
    for current, (before, after) in zip(steps, itertools.pairwise(values), strict=True):
        points += [(current, before), (current, after)]
    return [*points, (end, values[-1])]


def rcd_max_edge(rated: float, end: float, times: tuple[float, ...] = RCD_TIMES,
                 start: float = 1.0) -> Edge:
    """Tiempo máximo de corte (I en A, t en s) desde `start`·IΔn: vale cada valor hasta el
    múltiplo siguiente."""
    steps = tuple(m * rated for m in RCD_MULTIPLES[1:])
    return staircase(start * rated, steps, times, end)


def rcd_s_edges(rated: float, end: float) -> tuple[Edge, Edge]:
    """Bordes (mínimo de no actuación, máximo de corte) de un diferencial S desde 0,5·IΔn.

    El mínimo de cada múltiplo vale desde el anterior: es lo que la norma garantiza en medio.
    """
    start = RCD_THRESHOLD * rated
    steps = tuple(m * rated for m in RCD_MULTIPLES)
    low = staircase(start, steps, (*RCD_S_MIN_TIMES, RCD_S_MIN_FLOOR), end)
    return low, rcd_max_edge(rated, end, RCD_S_MAX_TIMES, RCD_THRESHOLD)


def uca(time: float) -> float:
    """Tensión de contacto aplicada admisible (V), interpolada en el logaritmo del tiempo."""
    if time > UCA_TIMES[-1]:
        return UCA_LONG
    t = max(time, UCA_TIMES[0])
    for k in range(1, len(UCA_TIMES)):
        if t <= UCA_TIMES[k]:
            x0, x1 = math.log(UCA_TIMES[k - 1]), math.log(UCA_TIMES[k])
            f = (math.log(t) - x0) / (x1 - x0)
            return UCA_VOLTS[k - 1] + f * (UCA_VOLTS[k] - UCA_VOLTS[k - 1])
    return UCA_VOLTS[-1]


def tt_fault(
    ra: float = RA_HOUSE, rb: float = RB_SERVICE, u0: float = U_PHASE,
) -> tuple[float, float]:
    """Falta franca fase-masa en TT: (corriente de defecto en A, tensión de la masa en V)."""
    current = u0 / (ra + rb)
    return current, current * ra


def fall_of_potential(resistance: float, rho: float, distance: float, probe: float) -> float:
    """Resistencia aparente con la sonda a `probe` m y el electrodo de corriente a `distance` m.

    Electrodo y electrodo auxiliar como semiesferas (la del electrodo, con la resistencia dada).
    """
    k = rho / (2 * math.pi)
    radius = hemisphere_radius(rho, resistance)
    return k * (1 / radius - 1 / (distance - radius) - 1 / probe + 1 / (distance - probe))


def hemisphere_potential(rho: float, current: float, distance: float) -> float:
    """Potencial del suelo a `distance` de un electrodo semiesférico: rho·I/(2πx)."""
    return rho * current / (2 * math.pi * distance)


def hemisphere_distance(rho: float, current: float, potential: float) -> float:
    """Distancia (m) a la que el potencial del suelo baja a `potential` voltios."""
    return rho * current / (2 * math.pi * potential)


def hemisphere_radius(rho: float, resistance: float) -> float:
    """Radio (m) de la semiesfera con la misma resistencia de tierra: rho/(2π·R)."""
    return rho / (2 * math.pi * resistance)


__all__ = [
    "FOOT_FACTOR", "HOUSE_PLAN", "LET_GO_MA", "PERCEPTION_MA", "RA_HOUSE", "RA_HOUSE_DRY",
    "RA_SHOP", "RB_SERVICE", "RCD_MULTIPLES", "RCD_S_MAX_TIMES", "RCD_S_MIN_FLOOR",
    "RCD_S_MIN_TIMES", "RCD_THRESHOLD", "RCD_TIMES", "RHO_DRY", "RHO_SOIL", "RING_DEPTH",
    "RING_SECTION", "R_SHOE", "SHOCK_POINTS", "UCA_LONG", "UCA_TIMES", "UCA_VOLTS", "Z_BODY",
    "Edge", "ShockPoint", "fall_of_potential", "feet_resistance", "hemisphere_distance",
    "hemisphere_potential", "hemisphere_radius", "rcd_max_edge", "rcd_max_time", "rcd_s_edges",
    "ring_length", "ring_resistance_itc", "staircase", "tt_fault", "uca",
]
