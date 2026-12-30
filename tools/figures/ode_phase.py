"""Piezas de los retratos de fase de la Parte III de *Ecuaciones diferenciales* (capítulos 10-14).

Todo trabaja sobre un `ode_plot.System` de dos componentes:

- `linear`: el sistema x' = A·x de una matriz de 2 por 2;
- `orbit`: la trayectoria (x, y) con el RK4 de `ode_plot` (con `h` negativo, hacia atrás);
- `real_eigen`: autovalores reales y autovectores unitarios de una matriz de 2 por 2;
- `jacobian`: el jacobiano numérico por diferencias centradas, redondeado con `steady`;
- `separatrices`: las cuatro ramas que salen de una silla por sus autovectores;
- `eigen_line`: la recta discontinua de un autovector por un equilibrio, recortada a la gráfica;
- `orbits`: varias trayectorias del mismo color con su flecha.
"""

import math
from collections.abc import Sequence
from typing import Final

from figures.ode_plot import Point, State, System, rk4, steady, trajectory
from figures.plot_axes import Plot
from figures.style import BLUE, MUTE, THIN
from figures.svg import Canvas

Matrix2 = tuple[tuple[float, float], tuple[float, float]]

DIFF_STEP: Final = 1e-6
SADDLE_OFFSET: Final = 1e-3
PLANE_DIM: Final = 2
LINE_REACH: Final = 1e3          # semilongitud de una recta propia, en unidades de los datos


class NotASaddleError(ValueError):
    def __init__(self, point: Point) -> None:
        super().__init__(f"el equilibrio {point} no es una silla")


def linear(a: Matrix2) -> System:
    """x' = A·x."""

    def f(_t: float, y: State) -> State:
        x0, x1 = y
        return (a[0][0] * x0 + a[0][1] * x1, a[1][0] * x0 + a[1][1] * x1)

    return f


def orbit(system: System, start: Point, h: float, steps: int) -> list[Point]:
    """Puntos (x, y) de `steps` pasos de RK4 desde `start`; con h < 0, hacia el pasado."""
    return [(y[0], y[1]) for _t, y in rk4(system, 0.0, start, h, steps)]


def real_eigen(a: Matrix2) -> list[tuple[float, Point]]:
    """Autovalores reales con su autovector unitario, de menor a mayor; vacío si son complejos."""
    half_trace = (a[0][0] + a[1][1]) / 2
    det = a[0][0] * a[1][1] - a[0][1] * a[1][0]
    disc = half_trace * half_trace - det
    if disc < 0:
        return []
    root = math.sqrt(disc)
    out: list[tuple[float, Point]] = []
    for lam in (half_trace - root, half_trace + root):
        vx, vy = (a[0][1], lam - a[0][0]) if a[0][1] != 0 else (lam - a[1][1], a[1][0])
        if vx == 0 and vy == 0:
            vx, vy = (1.0, 0.0) if not out else (0.0, 1.0)
        norm = math.hypot(vx, vy)
        out.append((steady(lam), (steady(vx / norm), steady(vy / norm))))
    return out


def jacobian(system: System, point: Point, step: float = DIFF_STEP) -> Matrix2:
    """Jacobiano por diferencias centradas en `point`, con cada derivada pasada por `steady`."""
    cols: list[Point] = []
    for k in range(2):
        e = (step, 0.0) if k == 0 else (0.0, step)
        fp = system(0.0, (point[0] + e[0], point[1] + e[1]))
        fm = system(0.0, (point[0] - e[0], point[1] - e[1]))
        cols.append((steady((fp[0] - fm[0]) / (2 * step)), steady((fp[1] - fm[1]) / (2 * step))))
    return (cols[0][0], cols[1][0]), (cols[0][1], cols[1][1])


def separatrices(
    system: System, saddle: Point, h: float, steps: int, offset: float = SADDLE_OFFSET,
) -> list[tuple[bool, list[Point]]]:
    """Las cuatro ramas de la silla: (True, rama estable, hacia atrás) o (False, inestable)."""
    eig = real_eigen(jacobian(system, saddle))
    if len(eig) != PLANE_DIM or not eig[0][0] < 0 < eig[1][0]:
        raise NotASaddleError(saddle)
    branches: list[tuple[bool, list[Point]]] = []
    for lam, (vx, vy) in eig:
        stable = lam < 0
        for sign in (1.0, -1.0):
            start = (saddle[0] + sign * offset * vx, saddle[1] + sign * offset * vy)
            path = orbit(system, start, -h if stable else h, steps)
            branches.append((stable, [saddle, *path]))
    return branches


def eigen_line(c: Canvas, plot: Plot, point: Point, direction: Point, *, color: str = MUTE) -> None:
    """Recta discontinua por `point` con la dirección dada, recortada a la gráfica."""
    ends = [(point[0] + s * LINE_REACH * direction[0], point[1] + s * LINE_REACH * direction[1])
            for s in (-1.0, 1.0)]
    trajectory(c, plot, ends, color=color, width=THIN, dashed=True)


def orbits(
    c: Canvas, plot: Plot, paths: Sequence[Sequence[Point]], *,
    color: str = BLUE, arrow_at: float | None = None,
) -> None:
    """Varias trayectorias del mismo color, cada una con su flecha en la misma fracción."""
    for path in paths:
        trajectory(c, plot, path, color=color, arrow_at=arrow_at)
