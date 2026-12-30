"""Los números de la parte II de *Ecuaciones diferenciales* (capítulos 6 a 9): única fuente.

El RLC es el de referencia (`ode_model_ref`); aquí se añaden la forma normalizada de segundo
orden, y'' + 2ζω0·y' + ω0²·y = ω0²·u, con su respuesta libre, al escalón y al impulso, la
respuesta en frecuencia y el **electrolítico sobre sus patillas** de los capítulos 6 y 7: una
masa de 10 g sobre un muelle (las patillas) con un amortiguamiento pequeño, valores de ejemplo
del orden de los de un condensador alto. Todo lo que pasa por la libm sale por `ode_plot.steady`.
"""

import cmath
import math
import random
from collections.abc import Sequence
from typing import Final

from figures.ode_model_ref import GRAVITY, RLC_C, RLC_L, RLC_R, rlc_damping
from figures.ode_plot import steady
from figures.plot_axes import decimal

RLC_W0: Final = 1 / math.sqrt(RLC_L * RLC_C)        # 10⁴ rad/s
CRITICAL: Final = 1.0
CRITICAL_TOLERANCE: Final = 1e-9

# El electrolítico: m·x'' + b·x' + k·x = F (SI).
CAP_MASS: Final = 0.010             # kg
CAP_STIFFNESS: Final = 9000.0       # N/m
CAP_DAMPING: Final = 0.38           # N·s/m
TAP_VELOCITY: Final = 0.05          # m/s que deja el golpe
RING_RATE: Final = 10_000           # muestras por segundo
RING_SAMPLES: Final = 2000
RING_NOISE_UM: Final = 0.5          # μm de ruido (desviación típica)
RING_SEED: Final = 2026
RING_THRESHOLD_UM: Final = 5.0
RING_WINDOW: Final = 15             # muestras a cada lado para buscar un pico
MICRO: Final = 1e6
GRAVITY_ACCEL: Final = GRAVITY      # m/s², la vibración de 1 g del capítulo 7
GLUE_STIFFNESS_FACTOR: Final = 4.0  # supuesto: el adhesivo cuadruplica la rigidez...
GLUE_ZETA: Final = 0.1              # ...y sube el amortiguamiento a ζ = 0,1


def parameters(a2: float, a1: float, a0: float) -> tuple[float, float]:
    """ω0 y ζ de a2·y'' + a1·y' + a0·y = (lo que sea)."""
    return math.sqrt(a0 / a2), a1 / (2 * math.sqrt(a0 * a2))


def roots(zeta: float, w0: float) -> tuple[complex, complex]:
    """Raíces de r² + 2ζω0·r + ω0² = 0, la de parte real (o imaginaria) mayor primero."""
    sigma = zeta * w0
    root = cmath.sqrt(sigma * sigma - w0 * w0)
    return -sigma + root, -sigma - root


def free_state(zeta: float, w0: float, y0: float, dy0: float, t: float) -> tuple[float, float]:
    """(y, y') de y'' + 2ζω0·y' + ω0²·y = 0 con y(0) = y0 e y'(0) = dy0."""
    sigma = zeta * w0
    if abs(zeta - CRITICAL) < CRITICAL_TOLERANCE:
        b = dy0 + sigma * y0
        e = math.exp(-sigma * t)
        return steady((y0 + b * t) * e), steady((b - sigma * (y0 + b * t)) * e)
    r1, r2 = roots(zeta, w0)
    a = (dy0 - r2 * y0) / (r1 - r2)
    e1, e2 = a * cmath.exp(r1 * t), (y0 - a) * cmath.exp(r2 * t)
    return steady((e1 + e2).real), steady((r1 * e1 + r2 * e2).real)


def step(zeta: float, w0: float, t: float) -> float:
    """Respuesta a un escalón unidad desde el reposo: 1 más la libre que parte de y = -1."""
    return steady(1.0 + free_state(zeta, w0, -1.0, 0.0, t)[0])


def impulse(zeta: float, w0: float, t: float) -> float:
    """Respuesta al impulso de ω0²/(s² + 2ζω0·s + ω0²): la libre con y(0) = 0, y'(0) = ω0²."""
    return free_state(zeta, w0, 0.0, w0 * w0, t)[0]


def response(zeta: float, ratio: float) -> complex:
    """H(jω)/H(0) = 1/(1 - r² + 2jζr), con r = ω/ω0."""
    return 1 / complex(1 - ratio * ratio, 2 * zeta * ratio)


def forced_from_rest(zeta: float, w0: float, w: float, t: float) -> float:
    """y'' + 2ζω0·y' + ω0²·y = ω0²·sin(ωt) desde el reposo: permanente más transitorio."""
    h = response(zeta, w / w0)
    yp0, dyp0 = h.imag, w * h.real
    phase = cmath.exp(1j * w * t)
    return steady((h * phase).imag + free_state(zeta, w0, -yp0, -dyp0, t)[0])


def zv_shaper(zeta: float, w0: float) -> tuple[float, float, float]:
    """Conformador ZV (Singer y Seering, 1990): amplitudes A1, A2 y el instante del segundo."""
    k = math.exp(-zeta * math.pi / math.sqrt(1 - zeta * zeta))
    return 1 / (1 + k), k / (1 + k), math.pi / (w0 * math.sqrt(1 - zeta * zeta))


def delayed_decay(k: float, delay: float, h: float, t_end: float) -> list[float]:
    """y'(t) = -k·y(t - T) con y = 1 para t <= 0, por Euler (método de los pasos)."""
    lag = round(delay / h)
    y = [1.0] * (lag + 1)
    for _ in range(round(t_end / h)):
        y.append(y[-1] - h * k * y[-1 - lag])
    return y[lag:]


def rlc_zetas() -> list[float]:
    """ζ de los tres RLC de referencia: 0,1, 1 y 5."""
    return [rlc_damping(r) for r in RLC_R]


def rlc_labels() -> list[str]:
    """Rótulos «R = 20 Ω (ζ = 0,1)» de los tres RLC de referencia, en el orden de RLC_R."""
    return [f"R = {decimal(r)} Ω (ζ = {decimal(zeta)})"
            for r, zeta in zip(RLC_R, rlc_zetas(), strict=True)]


def cap_parameters() -> tuple[float, float]:
    """ω0 y ζ del electrolítico."""
    return parameters(CAP_MASS, CAP_DAMPING, CAP_STIFFNESS)


def cap_glued_parameters() -> tuple[float, float]:
    """ω0 y ζ del electrolítico pegado a la placa (los dos supuestos de arriba)."""
    w0, _ = cap_parameters()
    return w0 * math.sqrt(GLUE_STIFFNESS_FACTOR), GLUE_ZETA


def ring_down() -> list[float]:
    """Desplazamiento medido tras el golpe, en μm, con ruido de `random.Random(2026)`."""
    w0, zeta = cap_parameters()
    gen = random.Random(RING_SEED)  # noqa: S311 - ruido sintético reproducible, no criptografía
    return [
        free_state(zeta, w0, 0.0, TAP_VELOCITY, n / RING_RATE)[0] * MICRO
        + gen.gauss(0, RING_NOISE_UM)
        for n in range(RING_SAMPLES)
    ]


def peaks(x: Sequence[float], threshold: float, window: int) -> list[int]:
    """Índices de los máximos locales (en ±window muestras) que pasan de `threshold`."""
    return [n for n in range(window, len(x) - window)
            if x[n] > threshold and x[n] == max(x[n - window:n + window + 1])]


def line_fit(xs: Sequence[float], ys: Sequence[float]) -> tuple[float, float]:
    """Pendiente y ordenada de la recta de mínimos cuadrados."""
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys, strict=True))
    sxx = sum((x - mx) ** 2 for x in xs)
    slope = sxy / sxx
    return slope, my - slope * mx


__all__ = [
    "CAP_DAMPING", "CAP_MASS", "CAP_STIFFNESS", "GRAVITY_ACCEL", "RING_RATE",
    "RING_THRESHOLD_UM", "RING_WINDOW", "RLC_W0", "TAP_VELOCITY", "cap_glued_parameters",
    "cap_parameters", "delayed_decay", "forced_from_rest", "free_state", "impulse", "line_fit",
    "parameters", "peaks", "response", "ring_down", "rlc_labels", "rlc_zetas", "roots", "step",
    "zv_shaper",
]
