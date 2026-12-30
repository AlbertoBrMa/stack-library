"""Los números del capítulo 24 de *Probabilidad*: el motor de referencia y su filtro de Kalman.

- El banco del capítulo: el modelo físico del motor de *Señales y control* 26 con una carga que
  fluctúa (AR(1) de 0,02 N·m eficaces y 20 ms, semilla 2026), el perfil de tensión y carga y el
  observador de tres estados de allí (ruido de la corriente con la semilla 2027).
- El filtro: el primer orden identificado (K = 45,3 rad/s/V, tau = 13,8 ms) con la perturbación
  equivalente d como tercer estado, la cuantificación del encoder como ruido de varianza q^2/12 y
  el diagnóstico de la innovación (NIS y autocorrelación a un paso).

Las operaciones van en el mismo orden que en el capítulo, para que salgan los mismos números. El
motor (sus parámetros y su integración) es el de `sig_realworld`; el estado se redondea con
`ode_plot.steady` en cada periodo de muestreo, para que la tangente hiperbólica y los sorteos no
lleven el último bit de la libm a las figuras.
"""

import itertools
import math
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Final

from figures.ode_plot import steady
from figures.prob_plot import rng
from figures.sig_realworld import COUNTS, D_M, J_M, K_M, TF_M, Motor

PERIOD: Final = 1e-3
SUBSTEPS: Final = 100
Q_ENC: Final = 2 * math.pi / COUNTS
LOAD_SIGMA: Final = 0.02
LOAD_TAU: Final = 0.02
PLANT_SEED: Final = 2026
CURRENT_SEED: Final = 2027
CURRENT_NOISE: Final = 0.01
MODEL_FRICTION: Final = 0.7
GAIN: Final = 45.3
TAU: Final = 0.0138
BEST_Q: Final = 1e-4
SKIP: Final = 200
HIGH_VOLTS: Final = 1.5
LOW_VOLTS: Final = 0.8
STEP_LOAD: Final = 0.2
LOAD_ON: Final = 1000
LOAD_OFF: Final = 2000
LENGTH: Final = 3000

Matrix = list[list[float]]


@dataclass(frozen=True)
class Sample:
    theta: float
    omega: float
    current: float


def profile() -> tuple[list[float], list[float]]:
    volts = [HIGH_VOLTS] * LOAD_OFF + [LOW_VOLTS] * (LENGTH - LOAD_OFF)
    loads = [STEP_LOAD if LOAD_ON <= k < LOAD_OFF else 0.0 for k in range(LENGTH)]
    return volts, loads


def simulate_motor(volts: Sequence[float], loads: Sequence[float]) -> list[Sample]:
    gen = rng(PLANT_SEED)
    motor, wobble = Motor(), 0.0
    alpha = steady(math.exp(-PERIOD / LOAD_TAU))
    out = []
    for v, load in zip(volts, loads, strict=True):
        wobble = alpha * wobble + LOAD_SIGMA * math.sqrt(1 - alpha**2) * gen.gauss(0, 1)
        motor.advance(v, PERIOD, load + wobble, dt=PERIOD / SUBSTEPS)
        motor.i, motor.w, motor.theta = steady(motor.i), steady(motor.w), steady(motor.theta)
        out.append(Sample(motor.theta, motor.w, motor.i))
    return out


def measure(theta: float) -> float:
    return (math.floor(theta / Q_ENC) + 0.5) * Q_ENC


def differences(measured: Sequence[float]) -> list[float]:
    previous = [0.5 * Q_ENC, *measured[:-1]]
    return [(y - before) / PERIOD for before, y in zip(previous, measured, strict=True)]


def signals_observer(
    measured: Sequence[float], currents: Sequence[float], pole: float,
) -> list[float]:
    """El observador de tres estados de *Señales y control* 26, con los tres polos en `pole`."""
    gen = rng(CURRENT_SEED)
    c, q = PERIOD**2 / (2 * J_M), 1 - pole
    l1, l3 = 3 * q, q**3 * J_M / PERIOD**2
    l2 = (3 * q * q - c * l3) / PERIOD
    theta = w = d = 0.0
    out = []
    for y, i in zip(measured, currents, strict=True):
        torque = (K_M * (i + CURRENT_NOISE * gen.uniform(-1, 1))
                  - MODEL_FRICTION * TF_M * math.tanh(w / 2) - D_M * w)
        e, total = y - theta, torque + d
        theta += PERIOD * w + c * total + l1 * e
        w += PERIOD / J_M * total + l2 * e
        d += l3 * e
        out.append(w)
    return out


def discretize() -> tuple[Matrix, list[float]]:
    a = steady(math.exp(-PERIOD / TAU))
    b_w = GAIN * (1 - a)
    b_theta = GAIN * (PERIOD - TAU * (1 - a))
    return [[1.0, TAU * (1 - a), b_theta], [0.0, a, b_w], [0.0, 0.0, 1.0]], [b_theta, b_w, 0.0]


def _product(a: Matrix, b: Matrix) -> Matrix:
    return [[sum(a[i][k] * b[k][j] for k in range(len(b))) for j in range(len(b[0]))]
            for i in range(len(a))]


@dataclass(frozen=True)
class Estimate:
    states: list[list[float]]
    innovations: list[float]
    variances: list[float]


def estimate(measured: Sequence[float], volts: Sequence[float], q_d: float) -> Estimate:
    """El filtro de Kalman del capítulo: corrige con la medida k y predice la k + 1."""
    a_m, b = discretize()
    a_t = [list(row) for row in zip(*a_m, strict=True)]
    r = Q_ENC**2 / 12
    x, p = [0.0, 0.0, 0.0], [[Q_ENC**2, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]]
    out = Estimate([], [], [])
    for y, u in zip(measured, volts, strict=True):
        ph = [row[0] for row in p]
        s = ph[0] + r
        e = y - x[0]
        x = [x[i] + ph[i] / s * e for i in range(3)]
        p = [[p[i][j] - ph[i] / s * ph[j] for j in range(3)] for i in range(3)]
        out.states.append(x)
        out.innovations.append(e)
        out.variances.append(s)
        x = [sum(a_m[i][j] * x[j] for j in range(3)) + b[i] * u for i in range(3)]
        p = _product(_product(a_m, p), a_t)
        p[2][2] += q_d
    return out


def diagnostics(result: Estimate) -> tuple[float, float]:
    """NIS y autocorrelación a un paso de la innovación normalizada, sin el arranque."""
    z = [e / math.sqrt(s) for e, s in
         zip(result.innovations[SKIP:], result.variances[SKIP:], strict=True)]
    nis = sum(v * v for v in z) / len(z)
    mean = sum(z) / len(z)
    lag = sum((a - mean) * (b - mean) for a, b in itertools.pairwise(z))
    return nis, lag / sum((v - mean) ** 2 for v in z)


def rms(estimated: Sequence[float], truth: Sequence[float], skip: int = SKIP) -> float:
    pairs = list(zip(estimated[skip:], truth[skip:], strict=True))
    return math.sqrt(sum((a - b) ** 2 for a, b in pairs) / len(pairs))
