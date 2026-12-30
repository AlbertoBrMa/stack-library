"""Capítulo 13: error frente a evaluaciones de cada regla, para la carga del RC de referencia."""

import math
from collections.abc import Callable
from typing import Final

from figures.calc_common import dot
from figures.calc_labels import power_ticks
from figures.calc_model_rc import rc_charge_millicoulombs, rc_current_ma
from figures.plot_axes import Plot, decades
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

type Func = Callable[[float], float]
type Rule = Callable[[Func, float, float, int], float]

EXACT: Final = rc_charge_millicoulombs(1.0)
PIECES: Final = tuple(2**k for k in range(1, 11))     # 2 ... 1024
SIMPSON_MAX: Final = 64       # más allá, el error baja del 1e-11 y depende del redondeo
GAUSS_NODES: Final = tuple(range(1, 6))
NEWTON_STEPS: Final = 50
DIGITS: Final = 3             # cifras significativas del error dibujado
Y_RANGE: Final = (1e-14, 1.0)
X_RANGE: Final = (0.8, 2000.0)
GAUSS_DOT: Final = 4.0


def left(f: Func, a: float, b: float, n: int) -> float:
    h = (b - a) / n
    return h * sum(f(a + k * h) for k in range(n))


def midpoint(f: Func, a: float, b: float, n: int) -> float:
    h = (b - a) / n
    return h * sum(f(a + (k + 0.5) * h) for k in range(n))


def trapezoid(f: Func, a: float, b: float, n: int) -> float:
    h = (b - a) / n
    return h * ((f(a) + f(b)) / 2 + sum(f(a + k * h) for k in range(1, n)))


def simpson(f: Func, a: float, b: float, n: int) -> float:
    h = (b - a) / n
    odd = sum(f(a + k * h) for k in range(1, n, 2))
    even = sum(f(a + k * h) for k in range(2, n, 2))
    return h / 3 * (f(a) + f(b) + 4 * odd + 2 * even)


def legendre(n: int, x: float) -> tuple[float, float]:
    previous, current = 1.0, x
    for k in range(2, n + 1):
        previous, current = current, ((2 * k - 1) * x * current - (k - 1) * previous) / k
    return current, n * (x * current - previous) / (x * x - 1)


def gauss(f: Func, a: float, b: float, n: int) -> float:
    centre, radius, total = (a + b) / 2, (b - a) / 2, 0.0
    for k in range(1, n + 1):
        x = math.cos(math.pi * (k - 0.25) / (n + 0.5))
        for _ in range(NEWTON_STEPS):
            p, dp = legendre(n, x)
            x -= p / dp
        weight = 2 / ((1 - x * x) * legendre(n, x)[1] ** 2)
        total += weight * f(centre + radius * x)
    return radius * total


def error(value: float) -> float:
    return float(f"{abs(value - EXACT):.{DIGITS - 1}e}")


def series(rule: Rule, counts: tuple[int, ...], extra: int) -> list[tuple[float, float]]:
    return [(n + extra, error(rule(rc_current_ma, 0.0, 1.0, n))) for n in counts]


def draw() -> str:
    c = Canvas(660, 400)
    ax = Plot(80, 30, 390, 300, X_RANGE, Y_RANGE, x_log=True, y_log=True)
    ax.frame(c, decades(1, 1000), power_ticks(range(-14, 1, 2)), "evaluaciones de la función",
             "error absoluto",
             x_grid=True)
    simpson_counts = tuple(n for n in PIECES if n <= SIMPSON_MAX)
    lines = (
        (series(left, PIECES, 0), MUTE, "izquierda (pendiente \N{MINUS SIGN}1)", 2e-4),
        (series(trapezoid, PIECES, 1), YEL, "trapecio (\N{MINUS SIGN}2)", 1e-7),
        (series(midpoint, PIECES, 0), INK, "punto medio (\N{MINUS SIGN}2)", 5e-9),
        (series(simpson, simpson_counts, 1), BLUE, "Simpson (\N{MINUS SIGN}4)", 1e-10),
    )
    for points, color, text, label_y in lines:
        ax.curve(c, points, color=color)
        ax.label(c, points[-1][0] * 1.15, label_y, text, color)
    for x, y in series(gauss, GAUSS_NODES, 0):
        dot(ax, c, x, y, color=BLUE, r=GAUSS_DOT)
    ax.label(c, 6.0, 1e-13, "Gauss-Legendre (puntos)", BLUE)
    return c.render()
