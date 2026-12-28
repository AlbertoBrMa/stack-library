"""Constantes de red comunes a los modelos de *Instalaciones eléctricas y protecciones*.

Hay dos tensiones fase-neutro, y no es un descuido: la nominal de la UNE-EN 60038 (230 V), con
la que se calculan caídas de tensión, defectos a tierra, cargas y el neutro cortado; y la que usa
la IEC 60909 para los cortocircuitos, Un/√3 = 230,94 V, que luego corrige el factor c. Es la de
los cortocircuitos de los capítulos 3, 8 y 19, la misma que usa pandapower.
"""

import math
from typing import Final

from figures.grid_model import F_HZ

U_LINE: Final = 400.0                 # V, tensión nominal entre fases
U_PHASE: Final = 230.0                # V, fase-neutro nominal (UNE-EN 60038)
U0_SC: Final = U_LINE / math.sqrt(3)  # V, fase-neutro de la IEC 60909 (230,94 V)
C_MAX: Final = 1.10                   # factor de tensión del cortocircuito máximo (IEC 60909)
C_MIN: Final = 0.95                   # factor del mínimo (NRZ002 de e-distribución, tabla 17)
C_FACTOR: Final = {"max": C_MAX, "min": C_MIN}


def ik_phase_neutral(loop: complex, case: str) -> float:
    """Cortocircuito fase-neutro (A) con el bucle `loop` (Ω) y el c del caso «max» o «min»."""
    return C_FACTOR[case] * U0_SC / abs(loop)


__all__ = ["C_FACTOR", "C_MAX", "C_MIN", "F_HZ", "U0_SC", "U_LINE", "U_PHASE", "ik_phase_neutral"]
