"""El coaxial de referencia de *Electromagnetismo y ondas*: Belden 8240 (RG-58).

Única fuente de sus datos para todas las figuras del libro. Van separados en tres grupos para
que no se mezclen: lo que da la hoja de datos de Belden
(https://catalog.belden.com/techdata/en/8240_techdata.pdf), las hipótesis del libro (la hoja
no da εr ni tan δ) y lo que se calcula con ellos. Los valores nominales de la hoja y los
calculados no coinciden del todo (52 Ω frente a ≈ 50,3 Ω, 0,66 frente a 1/√2,25 ≈ 0,667),
y los capítulos usan unos u otros según lo que cuenten.
"""

import math
from typing import Final

from figures.em_model_constants import EPS0, ETA0

# Hoja de datos de Belden 8240.
COAX_INNER_D: Final = 0.8382e-3          # m, conductor interior (20 AWG macizo, 0,033 in)
COAX_OUTER_D: Final = 2.95e-3            # m, diámetro del dieléctrico (0,116 in)
COAX_C_DATASHEET: Final = 93.5e-12       # F/m, capacidad nominal
COAX_Z0_DATASHEET: Final = 52.0          # Ω, impedancia nominal
COAX_VELOCITY_DATASHEET: Final = 0.66    # fracción de c, velocidad de propagación nominal
FT_PER_100: Final = 30.48                # m en 100 pies (la hoja da la atenuación por 100 ft)
DATASHEET_DB_100FT: Final = [            # atenuación nominal (frecuencia en Hz, dB/100 ft)
    (1e6, 0.3), (10e6, 1.1), (50e6, 2.5), (100e6, 3.8), (200e6, 5.6), (400e6, 8.4),
    (700e6, 11.7), (900e6, 13.7), (1000e6, 14.5),
]

# Hipótesis del libro.
COAX_ER: Final = 2.25                    # polietileno macizo, valor de libro
COAX_TAND: Final = 3e-4                  # tangente de pérdidas del polietileno (capítulo 23)

# Calculados a partir de los anteriores.
COAX_A: Final = COAX_INNER_D / 2         # m, radio del vivo
COAX_B: Final = COAX_OUTER_D / 2         # m, radio del dieléctrico (donde empieza la malla)


def coax_log_ratio() -> float:
    """ln(b/a), el factor geométrico de la capacidad, la inductancia y la impedancia."""
    return math.log(COAX_B / COAX_A)


def coax_capacitance(a: float = COAX_A, b: float = COAX_B, er: float = COAX_ER) -> float:
    """Capacidad por metro (F/m) de un coaxial ideal: 2πε/ln(b/a)."""
    return 2 * math.pi * EPS0 * er / math.log(b / a)


def coax_z0() -> float:
    """Impedancia característica calculada (Ω): η0·ln(b/a)/(2π·√εr)."""
    return ETA0 / (2 * math.pi * math.sqrt(COAX_ER)) * coax_log_ratio()


__all__ = [
    "COAX_A", "COAX_B", "COAX_C_DATASHEET", "COAX_ER", "COAX_INNER_D", "COAX_OUTER_D",
    "COAX_TAND", "COAX_VELOCITY_DATASHEET", "COAX_Z0_DATASHEET", "DATASHEET_DB_100FT",
    "FT_PER_100", "coax_capacitance", "coax_log_ratio", "coax_z0",
]
