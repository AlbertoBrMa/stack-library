"""Métodos simplécticos del capítulo 17 de *Ecuaciones diferenciales*.

- el oscilador normalizado dx/dt = -y, dy/dt = x (el LC con x = corriente, y = tensión, ω0 = 1), con
  Euler, RK4, Euler simpléctico (primero x, luego y con la x nueva) y Verlet (medio paso de x,
  paso entero de y, medio paso de x), en el mismo orden que el texto;
- el péndulo de referencia de `ode_model_ref` (dθ/dt = ω, dω/dt = -(g/L)·sen θ) con Euler, RK4,
  Euler simpléctico y Verlet; los valores del péndulo pasan por `ode_plot.steady` para no depender
  de la libm. Los dos RK4 son envoltorios de `ode_plot.rk4_step`;
- `shoelace`, el área de un polígono, y `blob`, la mancha elíptica de condiciones iniciales.
"""

import math
from collections.abc import Callable, Sequence
from typing import Final

from figures.ode_model_ref import GRAVITY, PENDULUM_LENGTH, pendulum, pendulum_acceleration
from figures.ode_plot import State, rk4_step, steady

Pair = tuple[float, float]
Step = Callable[[float, float, float], Pair]

HALF: Final = 0.5


def osc_euler(x: float, y: float, h: float) -> Pair:
    return x - h * y, y + h * x


def oscillator(_t: float, s: State) -> State:
    x, y = s
    return (-y, x)


def _pair(s: State) -> Pair:
    a, b = s
    return a, b


def osc_rk4(x: float, y: float, h: float) -> Pair:
    """RK4 en el oscilador: como es lineal, cada etapa es una rotación de la anterior."""
    return _pair(rk4_step(oscillator, 0.0, (x, y), h))


def osc_symplectic(x: float, y: float, h: float) -> Pair:
    x = x - h * y
    return x, y + h * x


def osc_verlet(x: float, y: float, h: float) -> Pair:
    x = x - h * HALF * y
    y = y + h * x
    return x - h * HALF * y, y


def pend_euler(th: float, w: float, h: float) -> Pair:
    return th + h * w, w + h * pendulum_acceleration(th)


def pend_symplectic(th: float, w: float, h: float) -> Pair:
    w = w + h * pendulum_acceleration(th)
    return th + h * w, w


def pend_verlet(th: float, w: float, h: float) -> Pair:
    w = w + h * HALF * pendulum_acceleration(th)
    th = th + h * w
    return th, w + h * HALF * pendulum_acceleration(th)


def pend_rk4(th: float, w: float, h: float) -> Pair:
    return _pair(rk4_step(pendulum, 0.0, (th, w), h))


def pend_energy(th: float, w: float) -> float:
    """Energía por unidad de m·L²: ω²/2 - (g/L)·cos θ."""
    return w * w * HALF - GRAVITY / PENDULUM_LENGTH * math.cos(th)


def orbit(step: Step, start: Pair, h: float, steps: int) -> list[Pair]:
    """Los `steps + 1` puntos de la trayectoria desde `start`, sin redondear."""
    points = [start]
    for _ in range(steps):
        points.append(step(*points[-1], h))
    return points


def blob(center: Pair, semi: Pair, count: int) -> list[Pair]:
    """`count` puntos de la elipse de centro `center` y semiejes `semi`, en sentido antihorario."""
    turn = 2 * math.pi / count
    return [(steady(center[0] + semi[0] * math.cos(k * turn)),
             steady(center[1] + semi[1] * math.sin(k * turn))) for k in range(count)]


def advect(step: Step, points: Sequence[Pair], h: float, steps: int) -> list[Pair]:
    """Cada punto de `points` tras `steps` pasos del método, redondeado con `steady`."""
    moved = []
    for point in points:
        th, w = point
        for _ in range(steps):
            th, w = step(th, w, h)
        moved.append((steady(th), steady(w)))
    return moved


def shoelace(points: Sequence[Pair]) -> float:
    """Área del polígono cerrado (fórmula del cordón)."""
    pairs = zip(points, [*points[1:], points[0]], strict=True)
    return abs(sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in pairs)) * HALF


def energy_error(step: Step, start: Pair, h: float, steps: int) -> list[float]:
    """Error relativo de la energía del péndulo tras cada paso (1..steps), redondeado."""
    th, w = start
    e0 = pend_energy(th, w)
    errors = []
    for _ in range(steps):
        th, w = step(th, w, h)
        errors.append(steady((pend_energy(th, w) - e0) / abs(e0), 6))
    return errors


def band(values: Sequence[float], bins: int) -> list[Pair]:
    """Mínimo y máximo de cada uno de `bins` tramos consecutivos de `values` (el último, corto)."""
    size = -(-len(values) // bins)
    return [(min(values[k:k + size]), max(values[k:k + size]))
            for k in range(0, len(values), size)]


__all__ = [
    "Pair", "Step", "advect", "band", "blob", "energy_error", "orbit", "osc_euler", "osc_rk4",
    "osc_symplectic", "osc_verlet", "oscillator", "pend_energy", "pend_euler", "pend_rk4",
    "pend_symplectic", "pend_verlet", "shoelace",
]
