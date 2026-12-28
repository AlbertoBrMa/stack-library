"""Balance de calor de un RZ1-K de dos conductores al aire (capítulo 6, «Con el ordenador»).

El conductor calienta su aislamiento de XLPE y la cubierta, y la superficie del cable suelta el
calor por convección natural y radiación. Los diámetros y el espesor del XLPE son los de
`inst_model_cables`; los 3,5 K·m/W del aislamiento, el relleno y la cubierta son una suposición del
libro, y el coeficiente de convección, el simplificado de un cilindro horizontal en aire
(h = 1,32·(ΔT/d)^0,25).
"""

import math
from typing import Final

from figures.inst_model_cables import (
    AMBIENT_AIR,
    BETA_CU,
    MAX_TEMP,
    RZ1K_2X_OUTER,
    RZ1K_XLPE_MM,
    WIRES,
)

RHO_THERMAL: Final = 3.5          # K·m/W
EMISSIVITY: Final = 0.9
SIGMA: Final = 5.670e-8           # W/(m²·K⁴), Stefan-Boltzmann
CONVECTION: Final = 1.32          # W/(m^1,75·K^1,25), cilindro horizontal en aire
KELVIN: Final = 273.15
BISECTIONS: Final = 60
SETTLE_STEPS: Final = 50          # iteraciones de punto fijo con la resistencia en caliente
SURFACE_SPAN: Final = 300.0       # K por encima del ambiente donde se busca la superficie
CURRENT_SPAN: Final = (1.0, 300.0)   # A, intervalo donde se busca la Iz


def _surface_temp(q: float, ambient: float, d: float) -> float:
    """Temperatura de la superficie que suelta q W/m por convección natural y radiación."""
    lo, hi = ambient + 1e-6, ambient + SURFACE_SPAN
    for _ in range(BISECTIONS):
        ts = (lo + hi) / 2
        conv = CONVECTION * ((ts - ambient) / d) ** 0.25
        rad = EMISSIVITY * SIGMA * ((ts + KELVIN) ** 4 - (ambient + KELVIN) ** 4) / (ts - ambient)
        if (conv + rad) * math.pi * d * (ts - ambient) > q:
            hi = ts
        else:
            lo = ts
    return ts


def conductor_temp(current: float, section: float, ambient: float = AMBIENT_AIR) -> float:
    """Temperatura del conductor de un RZ1-K 2x`section` al aire con `current` amperios."""
    d = RZ1K_2X_OUTER[section] / 1000
    dc = WIRES[section].conductor_mm / 1000
    d1 = dc + 2 * RZ1K_XLPE_MM / 1000
    t_ins = RHO_THERMAL / (2 * math.pi) * math.log(d1 / dc)
    t_sheath = RHO_THERMAL / (2 * math.pi) * math.log(d / (2 * d1))
    theta = MAX_TEMP["XLPE"]
    for _ in range(SETTLE_STEPS):
        w = current**2 * WIRES[section].r20_ohm_km / 1000 * (BETA_CU + theta) / (BETA_CU + 20)
        theta = _surface_temp(2 * w, ambient, d) + 2 * w * t_sheath + w * t_ins
    return theta


def iz_free_air(section: float) -> float:
    """Corriente que lleva el conductor a 90 °C con 40 °C de aire, por bisección."""
    lo, hi = CURRENT_SPAN
    for _ in range(BISECTIONS):
        i = (lo + hi) / 2
        if conductor_temp(i, section) > MAX_TEMP["XLPE"]:
            hi = i
        else:
            lo = i
    return i


__all__ = ["conductor_temp", "iz_free_air"]
