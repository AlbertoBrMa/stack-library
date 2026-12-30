"""Los problemas de contorno del capítulo 23 de *Ecuaciones diferenciales*, en forma cerrada.

- `shot_profile` y `robin_slope`: la aleta de referencia con la punta al aire, disparada desde
  la base con una pendiente cualquiera y con la pendiente que cumple la condición de la punta;
- `well_levels` y `well_state`: el pozo cuántico de 1 nm y 1 eV con la masa del electrón libre,
  con los niveles de las ecuaciones trascendentes y las funciones de onda empalmadas en el borde.

Las funciones devuelven números en bruto; las figuras los pasan por `ode_plot.steady`.
"""

import math
from typing import Final

from figures.ode_pde_model import FIN_M, H_AIR, K_AL, LENGTH, THETA_BASE
from figures.ode_plot import bisect

PLANCK: Final = 6.62607015e-34       # J·s, exacta
ELECTRON_MASS: Final = 9.1093837139e-31   # kg, CODATA 2022
ELEMENTARY_CHARGE: Final = 1.602176634e-19   # C, exacta
NM2: Final = 1e18                    # m² a nm²
HBAR2_2M: Final = (PLANCK / (2 * math.pi)) ** 2 / (2 * ELECTRON_MASS) / ELEMENTARY_CHARGE * NM2
WELL_HALF: Final = 0.5               # nm
WELL_DEPTH: Final = 1.0              # eV
EVEN_BRACKET: Final = (0.01, 0.5)    # eV
ODD_BRACKET: Final = (0.4, 0.99)     # eV


def shot_profile(x: float, slope: float) -> float:
    """θ(x) de la aleta con θ(0) = θ_b y θ'(0) = slope: θ_b·cosh(mx) + slope/m·sinh(mx)."""
    return THETA_BASE * math.cosh(FIN_M * x) + slope / FIN_M * math.sinh(FIN_M * x)


def robin_slope() -> float:
    """Pendiente en la base que cumple -k·θ'(L) = h·θ(L) en la punta."""
    bi = H_AIR / (FIN_M * K_AL)
    ml = FIN_M * LENGTH
    return -THETA_BASE * FIN_M * (math.sinh(ml) + bi * math.cosh(ml)) / (
        math.cosh(ml) + bi * math.sinh(ml))


def _wavenumbers(energy: float) -> tuple[float, float]:
    """k dentro del pozo y kappa en la barrera, en 1/nm."""
    return math.sqrt(energy / HBAR2_2M), math.sqrt((WELL_DEPTH - energy) / HBAR2_2M)


def _even_condition(energy: float) -> float:
    k, kappa = _wavenumbers(energy)
    return k * math.tan(k * WELL_HALF) - kappa


def _odd_condition(energy: float) -> float:
    k, kappa = _wavenumbers(energy)
    return -k / math.tan(k * WELL_HALF) - kappa


def well_levels() -> tuple[float, float]:
    """Energías (eV) del estado par y del impar: k·tan(ka) = kappa y -k·cot(ka) = kappa."""
    return bisect(_even_condition, *EVEN_BRACKET), bisect(_odd_condition, *ODD_BRACKET)


def well_state(x: float, energy: float, *, even: bool) -> float:
    """ψ(x) sin normalizar: cos(kx) o sin(kx) dentro y una exponencial que empalma fuera."""
    k, kappa = _wavenumbers(energy)
    inside = math.cos if even else math.sin
    if abs(x) <= WELL_HALF:
        return inside(k * x)
    edge = inside(k * WELL_HALF) * math.exp(-kappa * (abs(x) - WELL_HALF))
    return edge if even or x > 0 else -edge
