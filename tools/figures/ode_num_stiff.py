"""Rigidez (capítulo 16 de *Ecuaciones diferenciales*): estabilidad y métodos implícitos.

- `r_euler`, `r_rk4`, `r_tableau`: funciones de estabilidad R(z) de los métodos explícitos (solo
  sumas y productos de complejos: no pasan por la libm);
- `stable_outline`: el borde |R(z)| = 1 en una rejilla, como polilíneas (`em_fields.contour`);
- `bdf2_locus`: el lugar de las raíces de módulo 1 de BDF2;
- `FILTER_A`, `FILTER_B`, `filter_rhs`: el circuito del RC de referencia con el filtro de 100 us;
- `implicit_euler_step` y `geometric_run`: Euler implícito con Newton y un paso que crece en
  progresión geométrica, como el capítulo (para Robertson).
"""

import math
from collections.abc import Callable, Sequence
from typing import Final

from figures.em_fields import Grid, contour, join
from figures.linalg import solve
from figures.ode_model_ref import ROBERTSON_K
from figures.ode_num_rk import EmbeddedTableau
from figures.ode_plot import State, System, steady

type Stability = Callable[[complex], complex]
type Jacobian = Callable[[float, State], list[list[float]]]
type Outline = list[list[tuple[float, float]]]

NEWTON_TOL: Final = 1e-10
NEWTON_FLOOR: Final = 1e-6
NEWTON_MAX: Final = 8
SIXTH: Final = 1.0 / 6.0
TWENTY_FOURTH: Final = 1.0 / 24.0
BISECTIONS: Final = 60
BOUNDARY_SEARCH: Final = (-10.0, -0.5)    # |R| > 1 en el primero y < 1 en el segundo

FILTER_A: Final = ((-11.0, 10.0), (1e4, -1e4))       # va' y vb' del capítulo 16, en V/s
FILTER_B: Final = (5.0, 0.0)


class NewtonError(ArithmeticError):
    def __init__(self, t: float) -> None:
        super().__init__(f"Newton no converge en t = {t}")


def r_euler(z: complex) -> complex:
    return 1 + z


def r_rk4(z: complex) -> complex:
    return 1 + z + z * z / 2 + z * z * z * SIXTH + z * z * z * z * TWENTY_FOURTH


def r_tableau(tab: EmbeddedTableau) -> Stability:
    """R(z) de una tabla explícita: un paso sobre y' = z·y desde y = 1 con h = 1."""

    def r(z: complex) -> complex:
        stages: list[complex] = []
        for row in tab.a:
            stages.append(z * (1 + sum(a * k for a, k in zip(row, stages, strict=False))))
        return 1 + sum(b * k for b, k in zip(tab.b, stages, strict=True))

    return r


def real_boundary(r: Stability) -> float:
    """El z < 0 donde |R(z)| cruza 1 sobre el eje real, por bisección en BOUNDARY_SEARCH."""
    lo, hi = BOUNDARY_SEARCH
    for _ in range(BISECTIONS):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if abs(r(mid)) > 1 else (lo, mid)
    return hi


def stable_outline(r: Stability, grid: Grid) -> Outline:
    """Polilíneas del borde |R(z)| = 1 (con |R|² - 1, que no necesita raíces)."""

    def excess(x: float, y: float) -> float:
        w = r(complex(x, y))
        return w.real * w.real + w.imag * w.imag - 1

    return [list(line) for line in join(contour(excess, grid, 0.0))]


def bdf2_locus(theta: float) -> tuple[float, float]:
    """z = (3ζ² - 4ζ + 1)/(2ζ²) con ζ = e^(iθ): el z para el que ζ es raíz de módulo 1."""
    zeta = complex(steady(math.cos(theta)), steady(math.sin(theta)))
    z = (3 * zeta * zeta - 4 * zeta + 1) / (2 * zeta * zeta)
    return z.real, z.imag


def filter_rhs(_t: float, y: State) -> State:
    return tuple(
        sum(a * x for a, x in zip(row, y, strict=True)) + b
        for row, b in zip(FILTER_A, FILTER_B, strict=True)
    )


def filter_fast_eigenvalue() -> float:
    """El autovalor rápido de FILTER_A (el más negativo), en 1/s."""
    (a, b), (c, d) = FILTER_A
    trace, det = a + d, a * d - b * c
    return trace / 2 - math.sqrt(trace * trace / 4 - det)


def robertson_jacobian(_t: float, y: State) -> list[list[float]]:
    """Jacobiano de `ode_model_ref.robertson`."""
    k1, k2, k3 = ROBERTSON_K
    _a, b, c = y
    return [[-k1, k3 * c, k3 * b], [k1, -2 * k2 * b - k3 * c, -k3 * b], [0.0, 2 * k2 * b, 0.0]]


def implicit_euler_step(f: System, jac: Jacobian, t: float, y: State, h: float) -> State:
    """y_n+1 = y_n + h·f(t + h, y_n+1), resuelta con Newton completo desde y_n."""
    z = list(y)
    n = len(z)
    for _ in range(NEWTON_MAX):
        j = jac(t + h, tuple(z))
        g = [zi - yi - h * fi for zi, yi, fi in zip(z, y, f(t + h, tuple(z)), strict=True)]
        m = [[float(i == k) - h * j[i][k] for k in range(n)] for i in range(n)]
        delta = solve(m, [-gi for gi in g])
        z = [zi + di for zi, di in zip(z, delta, strict=True)]
        if max(abs(d) / (NEWTON_FLOOR + abs(zi)) for d, zi in zip(delta, z, strict=True)) < (
            NEWTON_TOL
        ):
            return tuple(z)
    raise NewtonError(t + h)


def geometric_run(
    f: System, jac: Jacobian, y0: State, h0: float, growth: float, t_end: float,
) -> list[tuple[float, State]]:
    """Euler implícito desde t = 0 con pasos h0, h0·growth, h0·growth²… hasta t_end."""
    t, y, h = 0.0, y0, h0
    points = [(t, y)]
    while t < t_end:
        step = min(h, t_end - t)
        y = implicit_euler_step(f, jac, t, y, step)
        t, h = t + step, h * growth
        points.append((t, y))
    return points


def thin_out(values: Sequence[tuple[float, float]], every: int) -> list[tuple[float, float]]:
    """Uno de cada `every` puntos, y siempre el último (para no dibujar miles de vértices)."""
    kept = list(values[::every])
    if values and kept[-1] != values[-1]:
        kept.append(values[-1])
    return kept


__all__ = [
    "FILTER_A", "FILTER_B", "NewtonError", "Outline", "bdf2_locus", "filter_fast_eigenvalue",
    "filter_rhs", "geometric_run", "implicit_euler_step", "r_euler", "r_rk4", "r_tableau",
    "real_boundary", "robertson_jacobian", "stable_outline", "thin_out",
]
