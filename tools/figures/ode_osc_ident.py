"""Los cálculos del capítulo 9 de *Ecuaciones diferenciales* que dibujan sus figuras.

- `green_varying`: la función de Green de y' = -a(t)·y + x(t) con a(t) = 1 + 0,5·sin t, un sistema
  lineal que cambia con el tiempo;
- `mls`, `measure` e `identify`: la identificación de la respuesta al impulso del RLC de 20 Ω con
  una secuencia de longitud máxima (10 bits, tomas 10 y 7) repetida, medida con ruido y promediada
  por periodos, igual que en el capítulo (`random.Random(2026)`, una llamada a `gauss` por muestra
  en el orden del texto: 1, 4 y 16 periodos).
"""

import math
import random
from collections.abc import Sequence
from typing import Final

from figures.ode_model_ref import RLC_R, rlc_step
from figures.ode_osc_model import RLC_W0, rlc_zetas, step
from figures.ode_plot import State, rk4_step, steady

VARYING_MEAN: Final = 1.0
VARYING_SWING: Final = 0.5
MLS_BITS: Final = 10
MLS_TAPS: Final = (10, 7)
SAMPLE_DT: Final = 10e-6
SUBSTEPS: Final = 2
NOISE_V: Final = 0.05
SEED: Final = 2026
PERIOD_COUNTS: Final = (1, 4, 16)


def green_varying(t: float, tau: float) -> float:
    """G(t, τ) = exp(-∫τ^t a(s) ds) para t ≥ τ y 0 antes."""
    if t < tau:
        return 0.0
    integral = VARYING_MEAN * (t - tau) - VARYING_SWING * (math.cos(t) - math.cos(tau))
    return steady(math.exp(-integral))


def mls() -> list[float]:
    """Secuencia de longitud máxima de ±1 (2¹⁰ - 1 muestras)."""
    state = [1] * MLS_BITS
    out = []
    for _ in range(2 ** MLS_BITS - 1):
        out.append(1.0 if state[-1] else -1.0)
        state = [state[MLS_TAPS[0] - 1] ^ state[MLS_TAPS[1] - 1], *state[:-1]]
    return out


def _sample(state: State, u: float) -> State:
    """Un periodo de muestreo del RLC de 20 Ω con la entrada `u` constante."""
    f = rlc_step(RLC_R[0], u)
    h = SAMPLE_DT / SUBSTEPS
    for k in range(SUBSTEPS):
        state = rk4_step(f, k * h, state, h)
    return state


def measure(x: Sequence[float], periods: int, gen: random.Random) -> list[float]:
    """Salida media por periodo, tras un periodo de arranque que se descarta."""
    p = len(x)
    state: State = (0.0, 0.0)
    y = []
    for n in range((periods + 1) * p):
        state = _sample(state, x[n % p])
        y.append(state[1] + gen.gauss(0, NOISE_V))
    return [sum(y[(m + 1) * p + n] for m in range(periods)) / periods for n in range(p)]


def identify(x: Sequence[float], y: Sequence[float]) -> list[float]:
    """h estimada por correlación circular, corregida por la autocorrelación de la MLS."""
    p = len(x)
    c = [sum(y[n] * x[(n - k) % p] for n in range(p)) for k in range(p)]
    total = sum(c)
    return [steady((ck + total) / (p + 1) / SAMPLE_DT) for ck in c]


def identified() -> dict[int, list[float]]:
    """h estimada con 1, 4 y 16 periodos, en el orden del capítulo."""
    x = mls()
    gen = random.Random(SEED)  # noqa: S311 - ruido sintético reproducible, no criptografía
    return {m: identify(x, measure(x, m, gen)) for m in PERIOD_COUNTS}


def pulse_response(k: int) -> float:
    """Lo que la identificación estima de verdad: (s((k+1)·Δt) - s(k·Δt))/Δt."""
    zeta = rlc_zetas()[0]
    return steady((step(zeta, RLC_W0, (k + 1) * SAMPLE_DT) - step(zeta, RLC_W0, k * SAMPLE_DT))
                  / SAMPLE_DT)


__all__ = [
    "PERIOD_COUNTS", "SAMPLE_DT", "green_varying", "identified", "identify", "measure", "mls",
    "pulse_response",
]
