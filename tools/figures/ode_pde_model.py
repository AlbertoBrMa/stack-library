"""La aleta de referencia de la parte V de *Ecuaciones diferenciales*: única fuente de sus números.

Aleta de aluminio 6063-T5 (valores típicos de la Aluminum Association): 100 mm de largo y una
sección de 20 x 2 mm, con aire quieto (h = 10 W/(m²·K) contando la radiación). Dos problemas de
los capítulos 20 y 21:

- `cooling_series`: la aleta a 60 K sobre dos bloques, con los dos extremos a 0 K y los lados
  aislados (serie de senos);
- `fin_steady` y `fin_transient`: la base a 60 K sobre el aire desde t = 0, la punta aislada y los
  lados al aire (la ecuación de la aleta).

Las funciones devuelven números en bruto; las figuras los pasan por `ode_plot.steady`.
"""

import math
from typing import Final

K_AL: Final = 209.0                  # W/(m·K)
RHO_AL: Final = 2700.0               # kg/m³
C_AL: Final = 900.0                  # J/(kg·K)
ALPHA: Final = K_AL / (RHO_AL * C_AL)    # m²/s
LENGTH: Final = 0.100                # m
WIDTH: Final = 20e-3                 # m
THICKNESS: Final = 2e-3              # m
AREA: Final = WIDTH * THICKNESS
PERIMETER: Final = 2 * (WIDTH + THICKNESS)
H_AIR: Final = 10.0                  # W/(m²·K)
FIN_M: Final = math.sqrt(H_AIR * PERIMETER / (K_AL * AREA))   # 1/m
U0: Final = 60.0                     # K: la aleta sobre los bloques (capítulo 20)
THETA_BASE: Final = 60.0             # K: la base sobre el aire
SERIES_TERMS: Final = 200
HALF: Final = 0.5


def mode_tau(k: int) -> float:
    """Constante de tiempo del modo sin(kπx/L) con los extremos fijos."""
    return LENGTH**2 / (ALPHA * (k * math.pi) ** 2)


def mode_amplitude(k: int, t: float) -> float:
    """Amplitud del modo k de la aleta a 60 K: 240/(kπ)·e^(-t/τ_k) si k es impar, 0 si es par."""
    if k % 2 == 0:
        return 0.0
    return 4 * U0 / (k * math.pi) * math.exp(-t / mode_tau(k))


def cooling_series(x: float, t: float, terms: int = SERIES_TERMS) -> float:
    """Temperatura sobre la de los bloques, en K, en la posición x (m) y el instante t (s)."""
    return sum(mode_amplitude(k, t) * math.sin(k * math.pi * x / LENGTH)
               for k in range(1, 2 * terms, 2))


def fin_steady(x: float) -> float:
    """Estacionario de la aleta: θ_b·cosh(m(L - x))/cosh(mL)."""
    return THETA_BASE * math.cosh(FIN_M * (LENGTH - x)) / math.cosh(FIN_M * LENGTH)


def fin_mu(k: int) -> float:
    """Número de onda del modo k con la base fija y la punta aislada: (k - ½)·π/L."""
    return (k - HALF) * math.pi / LENGTH


def fin_mode_rate(k: int) -> float:
    """Ritmo de caída del modo k de la aleta, alfa·(μ_k² + m²), en 1/s."""
    return ALPHA * (fin_mu(k) ** 2 + FIN_M**2)


def fin_transient(x: float, t: float, terms: int = SERIES_TERMS) -> float:
    """Aleta a la temperatura del aire con la base a θ_b desde t = 0 (no la evalúes en t = 0)."""
    total = fin_steady(x)
    for k in range(1, terms + 1):
        mu = fin_mu(k)
        c_k = -2 / LENGTH * THETA_BASE * mu / (mu**2 + FIN_M**2)
        total += c_k * math.sin(mu * x) * math.exp(-fin_mode_rate(k) * t)
    return total


# La cuerda del capítulo 22: guitarra en La2 (110 Hz), 650 mm, pulsada a un quinto con 2 mm.
STRING_LENGTH: Final = 0.65          # m
STRING_F1: Final = 110.0             # Hz
STRING_C: Final = 2 * STRING_LENGTH * STRING_F1   # m/s
PLUCK_HEIGHT: Final = 2.0            # mm
PLUCK_POINT: Final = STRING_LENGTH / 5


def pluck_shape(x: float) -> float:
    """Forma inicial de la cuerda pulsada (mm), un triángulo con el vértice en PLUCK_POINT."""
    if x <= PLUCK_POINT:
        return PLUCK_HEIGHT * x / PLUCK_POINT
    return PLUCK_HEIGHT * (STRING_LENGTH - x) / (STRING_LENGTH - PLUCK_POINT)


def _odd_extension(x: float) -> float:
    x = x % (2 * STRING_LENGTH)
    if x <= STRING_LENGTH:
        return pluck_shape(x)
    return -pluck_shape(2 * STRING_LENGTH - x)


def dalembert(x: float, t: float) -> float:
    """Desplazamiento (mm) de la cuerda pulsada y soltada sin velocidad, por d'Alembert."""
    return (_odd_extension(x - STRING_C * t) + _odd_extension(x + STRING_C * t)) / 2
