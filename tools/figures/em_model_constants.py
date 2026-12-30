"""Constantes físicas de *Electromagnetismo y ondas* (SI de 2019, valores CODATA 2022).

Desde la redefinición del SI de 2019, c, e, h y k son exactas y μ0 y ε0 se miden: ya no vale
μ0 = 4π·10⁻⁷ exacto (con CODATA 2022 la diferencia relativa es de -1,3·10⁻¹⁰, menor
que su incertidumbre de 1,6·10⁻¹⁰; con CODATA 2018 era de +5,5·10⁻¹⁰). Fuente: NIST, CODATA 2022
(https://physics.nist.gov/cuu/Constants/). Todos los modelos del libro las importan de aquí.
"""

import math
from typing import Final

C0: Final = 299_792_458.0               # m/s, exacta
E_CHARGE: Final = 1.602176634e-19       # C, exacta
K_BOLTZMANN: Final = 1.380649e-23       # J/K, exacta
MU0: Final = 1.25663706127e-6           # N/A², CODATA 2022
EPS0: Final = 8.8541878188e-12          # F/m, CODATA 2022
ETA0: Final = math.sqrt(MU0 / EPS0)     # Ω, impedancia del vacío (≈ 376,73)
K_COULOMB: Final = 1 / (4 * math.pi * EPS0)   # N·m²/C²

__all__ = ["C0", "EPS0", "ETA0", "E_CHARGE", "K_BOLTZMANN", "K_COULOMB", "MU0"]
