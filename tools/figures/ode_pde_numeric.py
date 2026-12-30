"""Diferencias finitas para la aleta del capítulo 21 (extremos a 0 K y 60 K al principio).

- `eigenvalue`: autovalores del sistema de N nodos del método de líneas;
- `ftcs`: el método explícito con un r dado;
- `thomas`: sistemas tridiagonales (lanza `SingularPivotError` si un pivote se anula);
- `theta_run`: Euler implícito (θ = 1) o Crank-Nicolson (θ = ½) con paso fijo;
- `semidiscrete`: la solución exacta del sistema de EDO de N nodos (sin error de tiempo).

Los números son los del capítulo; las figuras los pasan por `ode_plot.steady`.
"""

import math
from collections.abc import Sequence

from figures.ode_pde_model import ALPHA, LENGTH, U0


class SingularPivotError(ZeroDivisionError):
    def __init__(self, row: int) -> None:
        super().__init__(f"pivote nulo en la fila {row}: la matriz no es diagonalmente dominante")


def spacing(n: int) -> float:
    """Separación entre los n nodos interiores de la aleta."""
    return LENGTH / (n + 1)


def eigenvalue(k: int, n: int) -> float:
    """λ_k = -(4·alfa/Δx²)·sin²(kπ/(2(n + 1)))."""
    return -4 * ALPHA / spacing(n) ** 2 * math.sin(k * math.pi / (2 * (n + 1))) ** 2


def _second_difference(u: Sequence[float]) -> list[float]:
    """u_{i-1} - 2·u_i + u_{i+1}, con los extremos a cero."""
    n = len(u)
    return [(u[i - 1] if i > 0 else 0.0) - 2 * u[i] + (u[i + 1] if i < n - 1 else 0.0)
            for i in range(n)]


def ftcs(n: int, r: float, steps: int) -> list[float]:
    """La aleta a U0 tras `steps` pasos de FTCS con r = alfa·Δt/Δx²."""
    u = [U0] * n
    for _ in range(steps):
        u = [ui + r * di for ui, di in zip(u, _second_difference(u), strict=True)]
    return u


def thomas(
    below: Sequence[float], diagonal: Sequence[float], above: Sequence[float],
    rhs: Sequence[float],
) -> list[float]:
    """Resuelve el sistema tridiagonal; below[0] y above[-1] no se usan."""
    n = len(rhs)
    c, e = [0.0] * n, [0.0] * n
    for i in range(n):
        pivot = diagonal[i] - (below[i] * c[i - 1] if i else 0.0)
        if pivot == 0.0:
            raise SingularPivotError(i)
        c[i] = above[i] / pivot if i < n - 1 else 0.0
        e[i] = (rhs[i] - (below[i] * e[i - 1] if i else 0.0)) / pivot
    x = [0.0] * n
    x[-1] = e[-1]
    for i in range(n - 2, -1, -1):
        x[i] = e[i] - c[i] * x[i + 1]
    return x


def theta_step(u: Sequence[float], r: float, theta: float) -> list[float]:
    """Un paso del método θ con los extremos a cero."""
    n = len(u)
    a = r * theta
    rhs = [ui + r * (1 - theta) * di for ui, di in zip(u, _second_difference(u), strict=True)]
    return thomas([-a] * n, [1 + 2 * a] * n, [-a] * n, rhs)


def theta_run(n: int, dt: float, t_final: float, theta: float) -> list[float]:
    """La aleta a U0 avanzada hasta t_final con pasos dt del método θ."""
    r = ALPHA * dt / spacing(n) ** 2
    u = [U0] * n
    for _ in range(round(t_final / dt)):
        u = theta_step(u, r, theta)
    return u


def semidiscrete(n: int, t: float) -> list[float]:
    """Suma de los modos discretos de la aleta a U0: el sistema de EDO resuelto exactamente."""
    u = [0.0] * n
    for k in range(1, n + 1):
        mode = [math.sin(k * math.pi * i / (n + 1)) for i in range(1, n + 1)]
        beta = 2 / (n + 1) * sum(U0 * m for m in mode)
        decay = math.exp(eigenvalue(k, n) * t)
        u = [ui + beta * m * decay for ui, m in zip(u, mode, strict=True)]
    return u
