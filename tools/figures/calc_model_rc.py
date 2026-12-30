"""El RC de referencia de *Cálculo*: 10 kΩ, 100 μF (τ = 1 s) y una fuente de 5 V.

Única fuente de sus números en las figuras (si cambia un dato en un capítulo, se cambia aquí y se
regeneran). Las funciones de t dan la carga desde 0 V y la descarga desde 5 V; las de (t, v) son el
lado derecho de la ecuación diferencial, dv/dt = f(t, v), para el método de Euler del capítulo 25.
"""

import math
from typing import Final

R_OHM: Final = 10e3
C_FARAD: Final = 100e-6
TAU_S: Final = R_OHM * C_FARAD
V_SOURCE: Final = 5.0
I0_MA: Final = V_SOURCE / R_OHM * 1e3


def _decay(t: float) -> float:
    return math.exp(-t / TAU_S)


def rc_charge_voltage(t: float) -> float:
    """Tensión (V) del condensador que se carga desde 0 V: 5·(1 - e^(-t/τ))."""
    return V_SOURCE * (1 - _decay(t))


def rc_discharge_voltage(t: float) -> float:
    """Tensión (V) del condensador que se descarga desde 5 V: 5·e^(-t/τ)."""
    return V_SOURCE * _decay(t)


def rc_charge_slope(t: float) -> float:
    """Ritmo de cambio (V/s) de la tensión de carga: la derivada de `rc_charge_voltage`."""
    return V_SOURCE / TAU_S * _decay(t)


def rc_current_ma(t: float) -> float:
    """Corriente de carga (mA): 0,5·e^(-t/τ)."""
    return I0_MA * _decay(t)


def rc_charge_millicoulombs(t: float) -> float:
    """Carga (mC, o mA·s) que ha entrado en el condensador hasta t: C·v."""
    return C_FARAD * rc_charge_voltage(t) * 1e3


def rc_charging_rate(t: float, v: float) -> float:
    """dv/dt = (5 - v)/τ, la carga; no depende de t (la ecuación es autónoma)."""
    del t
    return (V_SOURCE - v) / TAU_S


def rc_discharging_rate(t: float, v: float) -> float:
    """dv/dt = -v/τ, la descarga."""
    del t
    return -v / TAU_S


def rc_charge_from(t: float, v0: float) -> float:
    """Solución de la carga que empieza en v0: v = 5 - (5 - v0)·e^(-t/τ)."""
    return V_SOURCE - (V_SOURCE - v0) * _decay(t)


__all__ = [
    "C_FARAD", "I0_MA", "R_OHM", "TAU_S", "V_SOURCE", "rc_charge_from", "rc_charge_millicoulombs",
    "rc_charge_slope", "rc_charge_voltage", "rc_charging_rate", "rc_current_ma",
    "rc_discharge_voltage", "rc_discharging_rate",
]
