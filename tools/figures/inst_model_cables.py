"""Datos de cálculo de cables de *Instalaciones eléctricas y protecciones* (capítulos 5 a 9).

Única fuente de los números de cables que usan las figuras; los capítulos copian los mismos
valores en sus bloques de código, que tienen que ser independientes. Fuentes, todas públicas:

- Intensidades admisibles al aire (40 °C): tabla A de la Guía Técnica de Aplicación GUÍA-BT-19
  (feb. 2009, rev. 2), que reproduce la tabla A.52-1 bis de la UNE 20460-5-523:2004.
- Factores de temperatura: tablas 6 y 13 de la ITC-BT-07 (BOE-A-2002-18099, texto consolidado).
- Factores de agrupamiento: tabla E de la GUÍA-BT-19 (tabla A.52-3 de la misma norma).
- Resistividades y coeficiente de temperatura: tabla 2 de la GUÍA-BT-ANEXO 2 (feb. 2026).
- Resistencias máximas a 20 °C de los conductores de clase 5 (UNE-EN 60228) y dimensiones:
  fichas de Prysmian de los cables H07Z1-K (AS) y RZ1-K (AS) (consultadas en diciembre de 2026).
- Constante k del cortocircuito: tabla de la GUÍA-BT-22 (oct. 2005, rev. 1).
"""

import math
from typing import Final, NamedTuple

from figures.inst_model_common import U_PHASE

SECTIONS: Final = (1.5, 2.5, 4.0, 6.0, 10.0, 16.0, 25.0, 35.0, 50.0)   # mm², las de la tabla A
AMBIENT_AIR: Final = 40.0   # °C, temperatura de referencia de las tablas al aire en España
MAX_TEMP: Final = {"PVC": 70.0, "XLPE": 90.0}            # servicio permanente, °C
SHORT_TEMP: Final = {"PVC": 160.0, "XLPE": 250.0}        # cortocircuito de hasta 5 s, °C

# Columnas 2 a 13 de la tabla A de la GUÍA-BT-19 (cobre, al aire a 40 °C), en amperios.
_TABLE_A: Final = {
    1.5: (11, 11.5, 13, 13.5, 15, 16, 16.5, 19, 20, 21, 24, None),
    2.5: (15, 16, 17.5, 18.5, 21, 22, 23, 26, 26.5, 29, 33, None),
    4.0: (20, 21, 23, 24, 27, 30, 31, 34, 36, 38, 45, None),
    6.0: (25, 27, 30, 32, 36, 37, 40, 44, 46, 49, 57, None),
    10.0: (34, 37, 40, 44, 50, 52, 54, 60, 65, 68, 76, None),
    16.0: (45, 49, 54, 59, 66, 70, 73, 81, 87, 91, 105, None),
    25.0: (59, 64, 70, 77, 84, 88, 95, 103, 110, 116, 123, 140),
    35.0: (None, 77, 86, 96, 104, 110, 119, 127, 137, 144, 154, 174),
    50.0: (None, 94, 103, 117, 125, 133, 145, 155, 167, 175, 188, 210),
}

# Columna de la tabla A para cada (método, conductores cargados, aislamiento).
_COLUMN: Final = {
    ("A1", 3, "PVC"): 3, ("A1", 2, "PVC"): 4, ("A1", 3, "XLPE"): 6, ("A1", 2, "XLPE"): 7,
    ("A2", 3, "PVC"): 2, ("A2", 2, "PVC"): 3, ("A2", 3, "XLPE"): 5, ("A2", 2, "XLPE"): 6,
    ("B1", 3, "PVC"): 5, ("B1", 2, "PVC"): 6, ("B1", 3, "XLPE"): 8, ("B1", 2, "XLPE"): 10,
    ("B2", 3, "PVC"): 4, ("B2", 2, "PVC"): 5, ("B2", 3, "XLPE"): 7, ("B2", 2, "XLPE"): 8,
    ("C", 3, "PVC"): 6, ("C", 2, "PVC"): 8, ("C", 3, "XLPE"): 9, ("C", 2, "XLPE"): 11,
    ("E", 3, "PVC"): 7, ("E", 2, "PVC"): 9, ("E", 3, "XLPE"): 10, ("E", 2, "XLPE"): 12,
    ("F", 3, "PVC"): 8, ("F", 2, "PVC"): 10, ("F", 3, "XLPE"): 11, ("F", 2, "XLPE"): 13,
}
METHODS: Final = ("A1", "A2", "B1", "B2", "C", "E", "F")

# Tabla E, fila 1 (empotrados o embutidos): factor por número de circuitos agrupados.
GROUPING_EMBEDDED: Final = {1: 1.0, 2: 0.80, 3: 0.70, 4: 0.70, 6: 0.55, 9: 0.50, 12: 0.45}

# Tabla 2 de la GUÍA-BT-ANEXO 2: resistividad (Ω·mm²/m) a 20, 70 y 90 °C y alfa (1/°C).
RESISTIVITY: Final = {"Cu": (0.018, 0.021, 0.023), "Al": (0.029, 0.033, 0.036)}
ALPHA: Final = {"Cu": 0.00392, "Al": 0.00403}
# Los cortocircuitos (capítulos 8 y 19) usan otro alfa del cobre, a propósito: el del cobre
# recocido de la IEC 60228, 1/(234,5 + 20) ≈ 0,00393, coherente con la b de la cuenta adiabática.
BETA_CU: Final = 234.5               # °C, inverso del coeficiente del cobre a 0 °C (IEC 60949)
ALPHA_CU_SHORT: Final = 0.00393

GAMMA_90: Final = 44.0      # conductividad del cobre a 90 °C, tabla 3 de la GUÍA-BT-ANEXO 2
DROP_LIMIT: Final = {"DI": 1.5, "circuito": 3.0}   # %, caídas máximas de la vivienda

# Constante k de la GUÍA-BT-22 (A·s^0,5/mm²) para S ≤ 300 mm².
K_SHORT: Final = {("Cu", "PVC"): 115.0, ("Cu", "XLPE"): 143.0,
                  ("Al", "PVC"): 76.0, ("Al", "XLPE"): 94.0}


class Wire(NamedTuple):
    """Un conductor H07Z1-K de clase 5: resistencia máxima a 20 °C y dimensiones (ficha)."""

    section: float          # mm²
    r20_ohm_km: float       # resistencia máxima a 20 °C (UNE-EN 60228, clase 5)
    insulation_mm: float    # espesor del aislamiento
    outer_mm: float         # diámetro exterior

    @property
    def conductor_mm(self) -> float:
        """Diámetro del haz de hilos: el exterior menos dos espesores de aislamiento."""
        return self.outer_mm - 2 * self.insulation_mm


WIRES: Final = {w.section: w for w in (
    Wire(1.5, 13.30, 0.7, 3.0), Wire(2.5, 7.98, 0.8, 3.6), Wire(4.0, 4.95, 0.8, 4.1),
    Wire(6.0, 3.30, 0.8, 4.7), Wire(10.0, 1.91, 1.0, 6.1), Wire(16.0, 1.21, 1.0, 7.1),
    Wire(25.0, 0.78, 1.2, 8.7), Wire(35.0, 0.554, 1.2, 9.8), Wire(50.0, 0.386, 1.4, 11.6),
)}


# Cables RZ1-K: diámetro exterior de los de dos conductores y del 3G2,5 (fichas de Prysmian) y
# espesor del aislamiento de XLPE (catálogo de Prysmian).
RZ1K_2X_OUTER: Final = {1.5: 9.8, 2.5: 10.6, 4.0: 11.6, 6.0: 12.7, 10.0: 14.5, 16.0: 16.5}
RZ1K_3G_OUTER: Final = {2.5: 11.1}
RZ1K_XLPE_MM: Final = 0.7


class UnknownCaseError(KeyError):
    def __init__(self, case: object) -> None:
        super().__init__(f"la tabla A no tiene valor para {case!r}")


def table_iz(section: float, method: str, loaded: int, insulation: str) -> float:
    """Intensidad admisible de la tabla A (A); lanza `UnknownCaseError` si la casilla está vacía."""
    key = (method, loaded, insulation)
    if key not in _COLUMN or section not in _TABLE_A:
        raise UnknownCaseError((section, *key))
    value = _TABLE_A[section][_COLUMN[key] - 2]
    if value is None:
        raise UnknownCaseError((section, *key))
    return float(value)


def ambient_factor(ambient: float, insulation: str, reference: float = AMBIENT_AIR) -> float:
    """Factor de temperatura ambiente: sqrt((tmax - ta)/(tmax - tref)), el de las tablas 6 y 13."""
    theta = MAX_TEMP[insulation]
    return math.sqrt((theta - ambient) / (theta - reference))


def resistance(r20: float, theta: float, metal: str = "Cu") -> float:
    """Resistencia a θ °C a partir de la de 20 °C, con el alfa de la tabla 2."""
    return r20 * (1 + ALPHA[metal] * (theta - 20.0))


def k_adiabatic(heat_capacity: float, rho20: float, alpha: float,
                theta_start: float, theta_end: float) -> float:
    """k adiabática: k² = c·(b + 20)/rho20 · ln((b + tf)/(b + ti)), con b = 1/alpha - 20.

    `heat_capacity` en J/(mm³·K) y `rho20` en Ω·mm (Ω·mm²/mm); devuelve A·s^0,5/mm².
    """
    beta = 1 / alpha - 20.0
    ratio = (beta + theta_end) / (beta + theta_start)
    return math.sqrt(heat_capacity * (beta + 20.0) / rho20 * math.log(ratio))


def drop_mono_pct(current: float, length: float, section: float, rho: float,
                  voltage: float = U_PHASE) -> float:
    """Caída de tensión (%) de un tramo monofásico con cos phi = 1: 2·L·I·rho/(S·U)."""
    return 2 * length * current * rho / section / voltage * 100


def short_circuit_temperature(current: float, seconds: float, section: float,
                              theta_start: float = MAX_TEMP["PVC"]) -> float:
    """Temperatura (°C) de un conductor de cobre y PVC tras `seconds` de cortocircuito adiabático.

    Despeja la temperatura de I²·t = K²·S²·ln((b + tf)/(b + ti)), con la constante del material K
    sacada de la k de la GUÍA-BT-22, que vale para ir de 70 a 160 °C.
    """
    ratio = (BETA_CU + SHORT_TEMP["PVC"]) / (BETA_CU + MAX_TEMP["PVC"])
    material = K_SHORT[("Cu", "PVC")] ** 2 / math.log(ratio)
    heating = current**2 * seconds / (material * section**2)
    return (BETA_CU + theta_start) * math.exp(heating) - BETA_CU


__all__ = [
    "ALPHA", "ALPHA_CU_SHORT", "AMBIENT_AIR", "BETA_CU", "DROP_LIMIT", "GAMMA_90",
    "GROUPING_EMBEDDED", "K_SHORT", "MAX_TEMP", "METHODS", "RESISTIVITY", "RZ1K_2X_OUTER",
    "RZ1K_3G_OUTER", "RZ1K_XLPE_MM", "SECTIONS", "SHORT_TEMP", "WIRES", "UnknownCaseError",
    "Wire", "ambient_factor", "drop_mono_pct", "k_adiabatic", "resistance",
    "short_circuit_temperature", "table_iz",
]
