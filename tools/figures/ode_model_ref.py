"""Los sistemas de referencia de *Ecuaciones diferenciales*: única fuente de sus números.

Si un dato cambia en un capítulo, se cambia aquí y se regeneran las figuras. El RC es el de
*Cálculo* (`calc_model_rc`); el RLC, el de *Circuitos* 16 y *Álgebra lineal* 23; la planta térmica,
la de *Señales y control*. Los lados derechos devuelven la derivada del estado, f(t, y), con el
estado como tupla (lo que espera `ode_plot.rk4`).
"""

import math
from typing import Final

from figures.calc_model_rc import C_FARAD, R_OHM, TAU_S, V_SOURCE
from figures.ode_plot import State, System

__all__ = ["C_FARAD", "R_OHM", "TAU_S", "V_SOURCE"]

# RLC serie (estado: corriente de la bobina en A, tensión del condensador en V).
RLC_L: Final = 10e-3
RLC_C: Final = 1e-6
RLC_R: Final = (20.0, 200.0, 1000.0)          # ζ = 0,1, 1 (crítico) y 5
RLC_STEP: Final = 1.0                          # V del escalón de entrada

# Planta térmica: G(s) = K/((τ1·s + 1)(τ2·s + 1)), en K/W y segundos.
THERMAL_GAIN: Final = 5.0
THERMAL_TAU1: Final = 300.0
THERMAL_TAU2: Final = 15.0

# Péndulo simple (estado: ángulo en rad, velocidad angular en rad/s).
GRAVITY: Final = 9.81
PENDULUM_LENGTH: Final = 1.0
PENDULUM_DAMPING: Final = 0.5                 # s⁻¹, el rozamiento viscoso de los capítulos 11 y 14

# Van der Pol: x'' - μ(1 - x²)x' + x = 0.
VDP_MU: Final = (1.0, 1000.0)

# Lorenz (los valores de su artículo de 1963).
LORENZ_SIGMA: Final = 10.0
LORENZ_RHO: Final = 28.0
LORENZ_BETA: Final = 8.0 / 3.0
LORENZ_START: Final = (1.0, 1.0, 1.0)

# Lotka-Volterra: x' = a·x - b·x·y (presas), y' = -c·y + d·x·y (depredadores).
LV_A: Final = 1.0
LV_B: Final = 0.1
LV_C: Final = 1.5
LV_D: Final = 0.075
LV_START: Final = (10.0, 5.0)

# SIR por fracciones de la población, tiempo en días (R0 = beta/gamma = 3).
SIR_BETA: Final = 0.3
SIR_GAMMA: Final = 0.1
SIR_I0: Final = 1e-3
SEIR_SIGMA: Final = 0.2                        # día⁻¹: cinco días de latencia (capítulo 13)

# Robertson (cinética química rígida clásica).
ROBERTSON_K: Final = (0.04, 3e7, 1e4)


def rlc_step(r: float, u: float = RLC_STEP) -> System:
    """Lado derecho del RLC serie con una entrada constante de `u` voltios (el escalón, si no)."""

    def f(_t: float, y: State) -> State:
        i, v = y
        return ((u - r * i - v) / RLC_L, i / RLC_C)

    return f


def rlc_damping(r: float) -> float:
    """ζ = (R/2)·√(C/L)."""
    return r / 2 * math.sqrt(RLC_C / RLC_L)


def pendulum_acceleration(theta: float) -> float:
    """θ'' del péndulo sin rozamiento: -(g/L)·sin θ."""
    return -GRAVITY / PENDULUM_LENGTH * math.sin(theta)


def pendulum(_t: float, y: State) -> State:
    theta, omega = y
    return (omega, pendulum_acceleration(theta))


def damped_pendulum(_t: float, y: State) -> State:
    """Péndulo con rozamiento viscoso: θ'' = -(g/L)·sin θ - b·θ', con b = PENDULUM_DAMPING."""
    theta, omega = y
    return (omega, pendulum_acceleration(theta) - PENDULUM_DAMPING * omega)


def van_der_pol(mu: float) -> System:
    def f(_t: float, y: State) -> State:
        x, v = y
        return (v, mu * (1 - x * x) * v - x)

    return f


def lorenz(_t: float, y: State) -> State:
    x, yy, z = y
    return (LORENZ_SIGMA * (yy - x), x * (LORENZ_RHO - z) - yy, x * yy - LORENZ_BETA * z)


def lotka_volterra(_t: float, y: State) -> State:
    x, yy = y
    return (LV_A * x - LV_B * x * yy, -LV_C * yy + LV_D * x * yy)


def sir(_t: float, y: State) -> State:
    s, i, _r = y
    return (-SIR_BETA * s * i, SIR_BETA * s * i - SIR_GAMMA * i, SIR_GAMMA * i)


def robertson(_t: float, y: State) -> State:
    k1, k2, k3 = ROBERTSON_K
    a, b, c = y
    return (-k1 * a + k3 * b * c, k1 * a - k2 * b * b - k3 * b * c, k2 * b * b)

