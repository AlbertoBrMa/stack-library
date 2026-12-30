"""Los números de la Parte I de *Ecuaciones diferenciales* (capítulos 1 a 5).

Son la única fuente de los datos de sus figuras:

- El disipador de la planta térmica de referencia en su modelo de un polo (C = τ/K = 60 J/K,
  Rth = 5 K/W, ambiente a 25 °C), con la ganancia y la constante de tiempo de `ode_model_ref`.
- La celda 18650 de 3,35 Ah con una carga de potencia constante del capítulo 1 (la tabla de
  tensión en vacío es la de `rel_cell`, la del capítulo 23 de *Electrónica de potencia*).
- El IRLZ44N que se calienta solo del capítulo 4 (R_DS(on) de 25 mΩ a 25 °C que se multiplica por
  2,2 hasta 175 °C, 62 °C/W sin disipador, capítulo 2 de *Electrónica de potencia*).
- La logística del capítulo 4.

Todo lo que pasa por la libm sale redondeado con `ode_plot.steady`.
"""

import itertools
import math
from typing import Final

from figures.ode_model_ref import THERMAL_GAIN, THERMAL_TAU1
from figures.ode_plot import bisect, steady
from figures.rel_cell import SECONDS_PER_HOUR, ocv

AMBIENT_C: Final = 25.0
HEATSINK_RTH: Final = THERMAL_GAIN                  # K/W
HEATSINK_C: Final = THERMAL_TAU1 / THERMAL_GAIN     # J/K
HEATSINK_POWER: Final = 10.0                        # W del ejemplo del capítulo 1

CELL_CHEMISTRY: Final = "liion"
CELL_AH: Final = 3.35
CELL_R: Final = 0.035 + 0.025                       # Ω: R0 + R1 de la celda
CELL_CUTOFF: Final = 2.5                            # V en bornes
LOAD_W: Final = 5.0

MOSFET_R25: Final = 0.025                           # Ω
MOSFET_T_REF: Final = 25.0                          # °C a los que se da MOSFET_R25
MOSFET_TJ_MAX: Final = 175.0                        # °C, unión máxima de la hoja de datos
MOSFET_R_GROWTH: Final = 2.2                        # R_DS(on) a TJ_MAX / R_DS(on) a T_REF
MOSFET_K: Final = math.log(MOSFET_R_GROWTH) / (MOSFET_TJ_MAX - MOSFET_T_REF)   # 1/K
MOSFET_RTH: Final = 62.0                            # K/W, sin disipador
MOSFET_CTH: Final = 2.0                             # J/K, orden de magnitud de un TO-220

LOGISTIC_R: Final = 1.0
LOGISTIC_K: Final = 1.0


class BatteryEmptyError(ValueError):
    def __init__(self, power: float) -> None:
        super().__init__(f"la celda no puede dar {power} W")


def heatsink_temperature(t: float, start: float, power: float = HEATSINK_POWER) -> float:
    """T(t) = T∞ + (T0 - T∞)·e^(-t/τ), con T∞ = 25 + P·Rth."""
    final = AMBIENT_C + power * HEATSINK_RTH
    return steady(final + (start - final) * math.exp(-t / THERMAL_TAU1))


def cell_current(soc: float, power: float = LOAD_W) -> float:
    """Corriente que da `power` en bornes: la raíz pequeña de R·i² - E·i + P = 0."""
    e = ocv(CELL_CHEMISTRY, soc)
    disc = e * e - 4 * CELL_R * power
    if disc < 0:
        raise BatteryEmptyError(power)
    return (e - math.sqrt(disc)) / (2 * CELL_R)


def cell_terminal(soc: float, power: float = LOAD_W) -> float:
    return ocv(CELL_CHEMISTRY, soc) - CELL_R * cell_current(soc, power)


def cell_discharge(step_s: float, power: float = LOAD_W) -> list[tuple[float, float, float]]:
    """(horas, tensión en bornes, corriente) con Euler hasta el corte."""
    rows = []
    t, soc = 0.0, 1.0
    while (v := cell_terminal(soc, power)) >= CELL_CUTOFF:
        i = cell_current(soc, power)
        rows.append((t / SECONDS_PER_HOUR, v, i))
        soc -= step_s * i / (CELL_AH * SECONDS_PER_HOUR)
        t += step_s
    return rows


def mosfet_heating(rise: float, current: float) -> float:
    """dΔT/dt del MOSFET (K/s) con la unión `rise` grados por encima del ambiente."""
    return steady((mosfet_generated(rise, current) - rise / MOSFET_RTH) / MOSFET_CTH)


def mosfet_critical_current() -> float:
    """Corriente de la silla-nodo: f = 0 y f' = 0 a la vez dan ΔT = 1/K."""
    return math.sqrt(1 / (MOSFET_RTH * MOSFET_K * math.e * MOSFET_R25))


def mosfet_generated(rise: float, current: float) -> float:
    """Calor generado (W): I²·R25·e^(K·ΔT)."""
    return steady(current * current * MOSFET_R25 * math.exp(MOSFET_K * rise))


def mosfet_equilibrium_current(rise: float) -> float:
    """Corriente con la que `rise` es un equilibrio: I²·R25·e^(K·ΔT) = ΔT/Rθ."""
    return steady(math.sqrt(rise / (MOSFET_RTH * MOSFET_R25 * math.exp(MOSFET_K * rise))))


def mosfet_equilibria(current: float, top: float = 400.0, steps: int = 4000) -> list[float]:
    """Subidas ΔT de equilibrio entre 0 y `top`, por cambios de signo y bisección."""
    roots = []
    grid = [top * k / steps for k in range(steps + 1)]
    for a, b in itertools.pairwise(grid):
        if mosfet_heating(a, current) * mosfet_heating(b, current) < 0:
            roots.append(steady(bisect(lambda rise: mosfet_heating(rise, current), a, b)))
    return roots


def logistic(t: float, start: float) -> float:
    """Solución de y' = r·y·(1 - y/K) desde y(0) = start."""
    grow = math.exp(LOGISTIC_R * t)
    return steady(LOGISTIC_K * start * grow / (LOGISTIC_K + start * (grow - 1)))


__all__ = [
    "AMBIENT_C", "CELL_AH", "CELL_CUTOFF", "HEATSINK_C", "HEATSINK_POWER", "HEATSINK_RTH",
    "LOAD_W", "LOGISTIC_K", "LOGISTIC_R", "MOSFET_CTH", "MOSFET_K", "MOSFET_R25", "MOSFET_RTH",
    "MOSFET_R_GROWTH", "MOSFET_TJ_MAX", "MOSFET_T_REF",
    "BatteryEmptyError", "cell_current", "cell_discharge", "cell_terminal", "heatsink_temperature",
    "logistic", "mosfet_critical_current", "mosfet_equilibria", "mosfet_equilibrium_current",
    "mosfet_generated", "mosfet_heating",
]
