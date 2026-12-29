"""Ondas en materiales para *Electromagnetismo y ondas* (capítulos 21 a 24).

Un solo sitio para los datos.

Propagación en un medio con pérdidas (permitividad compleja), profundidad de penetración, la
función de Bessel de argumento complejo del efecto pelicular, la lámina de blindaje de Schelkunoff
tratada como un tramo de línea y las ranuras. Los capítulos hacen las mismas cuentas a la vista.
"""

import cmath
import math
from typing import Final

from figures.em_model_constants import C0, EPS0, ETA0, MU0

SIGMA_CU: Final = 5.80e7          # S/m, cobre recocido del patrón internacional (IACS)
SIGMA_AL: Final = 3.77e7          # S/m, aluminio puro (2,65e-8 Ω·m)
NP_TO_DB: Final = 20 * math.log10(math.e)
BESSEL_TERMS: Final = 80          # sobran para |x| < 30 (a/δ hasta 20)
N_GLASS: Final = 1.52             # vidrio de sosa y cal (y óptico típico) en el visible
WR90_A: Final = 22.86e-3          # m, anchura interior de la guía WR-90
WR90_B: Final = 10.16e-3          # m, altura interior
WR90_BAND: Final = (8.2e9, 12.4e9)   # Hz, banda recomendada


def propagation(
    f: float, er: float = 1.0, tand: float = 0.0, sigma: float = 0.0, mur: float = 1.0,
) -> tuple[complex, complex]:
    """Constante de propagación \u03b3 = \u03b1 + jβ e impedancia η de un medio con pérdidas."""
    w = 2 * math.pi * f
    eps_c = er * EPS0 * (1 - 1j * tand) - 1j * sigma / w
    mu = mur * MU0
    return 1j * w * cmath.sqrt(mu * eps_c), cmath.sqrt(mu / eps_c)


def skin_depth(f: float, sigma: float = SIGMA_CU, mur: float = 1.0) -> float:
    return 1 / math.sqrt(math.pi * f * mur * MU0 * sigma)


def bessel(order: int, x: complex, terms: int = BESSEL_TERMS) -> complex:
    """J0 o J1 de un argumento complejo, por su serie de potencias."""
    total, term = 0j, (x / 2) ** order / math.factorial(order)
    for m in range(terms):
        total += term
        term *= -((x / 2) ** 2) / ((m + 1) * (m + 1 + order))
    return total


def wire_current(r_over_a: float, a_over_delta: float) -> float:
    """|J(\u03c1)/J(a)| en un hilo redondo: J0(k\u03c1)/J0(ka) con k = (1 \u2212 j)/δ."""
    k_a = (1 - 1j) * a_over_delta
    return abs(bessel(0, k_a * r_over_a) / bessel(0, k_a))


def shielding_db(
    f: float, thickness: float, sigma: float, mur: float = 1.0, zw: float = ETA0,
) -> float:
    """Eficacia de una lámina con onda de impedancia zw a los dos lados (exacta, como una línea)."""
    gamma, eta_m = propagation(f, sigma=sigma, mur=mur)
    q = (zw - eta_m) / (zw + eta_m)
    through = 4 * zw * eta_m / (zw + eta_m) ** 2 * cmath.exp(-gamma * thickness)
    transmission = through / (1 - q**2 * cmath.exp(-2 * gamma * thickness))
    return -20 * math.log10(abs(transmission))


def absorption_db(f: float, thickness: float, sigma: float, mur: float = 1.0) -> float:
    return NP_TO_DB * thickness / skin_depth(f, sigma, mur)


def zw_magnetic(f: float, r: float) -> float:
    """Impedancia del campo cercano de una espira pequeña a la distancia r (capítulo 26)."""
    return ETA0 * 2 * math.pi * r / (C0 / f)


def slot_db(f: float, length: float) -> float:
    """Regla de Ott para una ranura de longitud L: 20·log10(λ/(2L)), nunca negativa."""
    return max(0.0, 20 * math.log10(C0 / f / (2 * length)))


def snell(n1: float, n2: float, theta_i: float) -> float | None:
    """Ángulo de transmisión (rad), o None si hay reflexión total."""
    s = n1 * math.sin(theta_i) / n2
    return None if s > 1 else math.asin(s)


def fresnel(n1: float, n2: float, theta_i: float) -> tuple[complex, complex]:
    """Γs y Γp de campo eléctrico; en incidencia normal, Γs = Γp = (n1 \u2212 n2)/(n1 + n2)."""
    s = n1 * math.sin(theta_i) / n2
    cos_t = cmath.sqrt(1 - s**2)
    cos_i = math.cos(theta_i)
    gs = (n1 * cos_i - n2 * cos_t) / (n1 * cos_i + n2 * cos_t)
    gp = (n1 * cos_t - n2 * cos_i) / (n1 * cos_t + n2 * cos_i)
    return gs, gp


def waveguide_cutoff(m: int, n: int, a: float = WR90_A, b: float = WR90_B) -> float:
    """Frecuencia de corte del modo TEmn o TMmn de una guía rectangular llena de aire."""
    return C0 / 2 * math.sqrt((m / a) ** 2 + (n / b) ** 2)


def guide_beta(f: float, fc: float) -> float:
    """Constante de fase de un modo (0 por debajo del corte)."""
    k, kc = 2 * math.pi * f / C0, 2 * math.pi * fc / C0
    return math.sqrt(k**2 - kc**2) if k > kc else 0.0


__all__ = [
    "NP_TO_DB",
    "N_GLASS",
    "SIGMA_AL",
    "SIGMA_CU",
    "WR90_A",
    "WR90_B",
    "WR90_BAND",
    "absorption_db",
    "bessel",
    "fresnel",
    "guide_beta",
    "propagation",
    "shielding_db",
    "skin_depth",
    "slot_db",
    "snell",
    "waveguide_cutoff",
    "wire_current",
    "zw_magnetic",
]
