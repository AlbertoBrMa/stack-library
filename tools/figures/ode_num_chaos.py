"""Caos del capítulo 18 de *Ecuaciones diferenciales*: Lorenz, mapa logístico y péndulo forzado.

Todo es aritmética de coma flotante sin libm (salvo `math.dist`, que solo usa la raíz cuadrada,
exacta en IEEE 754), así que las trayectorias caóticas salen iguales byte a byte en cualquier
máquina: el péndulo forzado usa `poly_sin`, un seno polinómico propio, en lugar de `math.sin`.

- `lorenz_run` y `separations`: trayectorias de Lorenz con RK4 de paso fijo y su distancia;
  todos los RK4 del módulo son `ode_plot.rk4_step`;
- `benettin`: el exponente de Lyapunov máximo con renormalización periódica (usa `math.log`:
  su resultado es para los tests, no para dibujar);
- `logistic_tail`: los valores del mapa logístico tras un transitorio;
- `forced_pendulum` y `poincare`: el péndulo forzado y amortiguado y su sección de Poincaré,
  θ'' + θ'/Q + sen θ = A·cos(ωd·t), con Q = 2 y ωd = 2/3 (los parámetros de Baker y Gollub).
"""

import math
from collections.abc import Sequence
from typing import Final

from figures.ode_model_ref import LORENZ_START, lorenz
from figures.ode_plot import State, System, rk4_step

TWO_PI: Final = 2 * math.pi
HALF_PI: Final = math.pi / 2
SIN_TERMS: Final = 10                        # hasta x^19: error < 1e-17 en [-π/2, π/2]
PENDULUM_Q: Final = 2.0
DRIVE_W: Final = 2.0 / 3.0
DRIVE_PERIOD: Final = TWO_PI / DRIVE_W
LORENZ_H: Final = 0.01
LORENZ_LYAPUNOV: Final = 0.906               # valor publicado (≈ 0,9056); los tests lo miden


def lorenz_run(start: State = LORENZ_START, h: float = LORENZ_H, steps: int = 1000) -> list[State]:
    """Los `steps + 1` estados de Lorenz con RK4 de paso h desde `start` (sin redondear)."""
    states = [start]
    for k in range(steps):
        states.append(rk4_step(lorenz, k * h, states[-1], h))
    return states


def separations(a: Sequence[State], b: Sequence[State]) -> list[float]:
    """Distancia euclídea entre los estados de dos trayectorias, paso a paso."""
    return [math.dist(p, q) for p, q in zip(a, b, strict=True)]


def benettin(steps: int, every: int, d0: float = 1e-8, start: State = LORENZ_START) -> float:
    """Exponente de Lyapunov máximo de Lorenz: separa d0, renormaliza cada `every` pasos."""
    p = lorenz_run(start, LORENZ_H, 1000)[-1]
    q = (p[0] + d0, *p[1:])
    total, blocks = 0.0, 0
    for k in range(1, steps + 1):
        p = rk4_step(lorenz, 0.0, p, LORENZ_H)
        q = rk4_step(lorenz, 0.0, q, LORENZ_H)
        if k % every == 0:
            d = math.dist(p, q)
            total += math.log(d / d0)
            blocks += 1
            q = tuple(a + (b - a) * d0 / d for a, b in zip(p, q, strict=True))
    return total / (blocks * every * LORENZ_H)


def logistic_tail(r: float, x0: float, transient: int, keep: int) -> list[float]:
    """Los `keep` valores de x ← r·x·(1 - x) que siguen a `transient` iteraciones."""
    x = x0
    for _ in range(transient):
        x = r * x * (1 - x)
    tail = []
    for _ in range(keep):
        x = r * x * (1 - x)
        tail.append(x)
    return tail


def poly_sin(x: float) -> float:
    """Seno con reducción al intervalo [-π/2, π/2] y serie de Taylor: sin libm."""
    x -= TWO_PI * round(x / TWO_PI)
    if x > HALF_PI:
        x = math.pi - x
    elif x < -HALF_PI:
        x = -math.pi - x
    term, total, x2 = x, x, x * x
    for n in range(1, SIN_TERMS):
        term *= -x2 / ((2 * n) * (2 * n + 1))
        total += term
    return total


def forced_pendulum(drive: float) -> System:
    """θ'' + θ'/Q + sen θ = A·cos(ωd·t) con A = `drive`, con `poly_sin` en lugar de la libm."""

    def f(t: float, y: State) -> State:
        th, w = y
        return w, -w / PENDULUM_Q - poly_sin(th) + drive * poly_sin(DRIVE_W * t + HALF_PI)

    return f


def wrap(theta: float) -> float:
    """Ángulo llevado a [-π, π)."""
    return (theta + math.pi) % TWO_PI - math.pi


def poincare(drive: float, periods: int, *, skip: int = 100, per_period: int = 100,
             start: tuple[float, float] = (0.2, 0.0)) -> list[tuple[float, float]]:
    """(θ, ω) una vez por periodo de la fuerza, tras `skip` periodos de transitorio."""
    h = DRIVE_PERIOD / per_period
    f = forced_pendulum(drive)
    y: State = start
    points = []
    for k in range(skip + periods):
        for n in range(per_period):
            y = rk4_step(f, (k * per_period + n) * h, y, h)
        if k >= skip:
            points.append((wrap(y[0]), y[1]))
    return points


__all__ = [
    "DRIVE_PERIOD", "LORENZ_H", "LORENZ_LYAPUNOV", "benettin", "forced_pendulum", "logistic_tail",
    "lorenz_run", "poincare", "poly_sin", "separations", "wrap",
]
