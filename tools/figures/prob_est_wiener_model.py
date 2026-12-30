"""Los números del capítulo 23 de *Probabilidad*: dos sensores, el AR(1) con ruido y sus filtros.

- Los dos sensores del disipador (NTC de 0,5 K y termopar de 0,2 K) y el error de combinarlos.
- El AR(1) de referencia del capítulo 17 (a = 0,9, sigma_X = 1) medido con ruido blanco unitario,
  generado con la semilla 2027 en el mismo orden que el capítulo: primero la señal, con
  `prob_proc_model.ar1`, y después el ruido.
- Su densidad espectral bilateral, la ganancia del filtro de Wiener no causal, el filtro de
  Kalman causal y su suavizador hacia atrás (en régimen permanente es el filtro de Wiener no
  causal), sin pasar por la FFT.

Lo que pasa por la libm (el coseno del espectro) se redondea con `ode_plot.steady`.
"""

import math
import random
from typing import Final

from figures.ode_plot import steady
from figures.prob_proc_model import AR_COEF, AR_SIGMA_W, ar1, white

NTC_SIGMA: Final = 0.5               # K
COUPLE_SIGMA: Final = 0.2            # K
NOISE_VAR: Final = 1.0
AR_SEED: Final = 2027
RICCATI_STEPS: Final = 200


def combined_rms(w: float) -> float:
    """Error eficaz de w·NTC + (1 - w)·termopar, con ruidos independientes."""
    return math.sqrt(w * w * NTC_SIGMA**2 + (1 - w) ** 2 * COUPLE_SIGMA**2)


def best_weight() -> float:
    return COUPLE_SIGMA**2 / (NTC_SIGMA**2 + COUPLE_SIGMA**2)


def spectrum(f: float) -> float:
    """Densidad espectral bilateral del AR(1), en ciclos por muestra."""
    return steady(AR_SIGMA_W**2 / (1 - 2 * AR_COEF * math.cos(2 * math.pi * f) + AR_COEF**2))


def wiener_gain(f: float) -> float:
    s = spectrum(f)
    return s / (s + NOISE_VAR)


def record(n: int) -> tuple[list[float], list[float]]:
    """La señal AR(1) y su medida con ruido, como en el capítulo."""
    gen = random.Random(AR_SEED)  # noqa: S311 - datos sintéticos reproducibles
    signal = ar1(n, AR_COEF, AR_SIGMA_W, gen)
    noise = white(n, gen, math.sqrt(NOISE_VAR))
    return signal, [x + v for x, v in zip(signal, noise, strict=True)]


def steady_gain() -> tuple[float, float]:
    """Ganancia K y varianza del error P del filtro de Kalman en régimen (Riccati iterada)."""
    p = 1.0
    gain = 0.0
    for _ in range(RICCATI_STEPS):
        predicted = AR_COEF**2 * p + AR_SIGMA_W**2
        gain = predicted / (predicted + NOISE_VAR)
        p = (1 - gain) * predicted
    return gain, p


def kalman(measured: list[float]) -> list[float]:
    """Filtro causal en régimen: x̂[n] = a·x̂[n-1] + K·(y[n] - a·x̂[n-1])."""
    gain, _ = steady_gain()
    estimate, out = 0.0, []
    for y in measured:
        predicted = AR_COEF * estimate
        estimate = predicted + gain * (y - predicted)
        out.append(estimate)
    return out


def smoother(measured: list[float]) -> list[float]:
    """Suavizador de Rauch-Tung-Striebel en régimen: el filtro causal corregido hacia atrás."""
    _, p = steady_gain()
    back_gain = AR_COEF * p / (AR_COEF**2 * p + AR_SIGMA_W**2)
    filtered = kalman(measured)
    out = filtered[:]
    for k in range(len(out) - 2, -1, -1):
        out[k] = filtered[k] + back_gain * (out[k + 1] - AR_COEF * filtered[k])
    return out
