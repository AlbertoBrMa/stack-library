"""Piezas comunes de las figuras de *Ecuaciones diferenciales*, sobre un `plot_axes.Plot`.

Cálculo (solo para dibujar: los capítulos programan sus propios métodos a la vista):

- `steady`: redondea un número para que la figura no dependa del último bit de la libm;
- `axpy` y `combine`: y + h·k y y + h·Σ wᵢ·kᵢ, las sumas de estados de los Runge-Kutta;
- `rk4_step` y `rk4`: un paso de RK4 clásico y una integración de paso fijo de y' = f(t, y);
- `bisect`: la raíz de g entre dos puntos con signos distintos, con un número fijo de mitades.

Dibujo:

- `window_runs`: trozos de una trayectoria dentro de una ventana (recorta en los dos ejes);
- `trajectory`: dibuja una trayectoria recortada, con una punta de flecha opcional;
- `slope_field`: segmentos cortos de pendiente f(t, y), todos de la misma longitud en pantalla;
- `direction_field`: flechas de la misma longitud con la dirección del campo de un plano de fases;
- `equilibrium`: un punto de equilibrio, lleno si es estable y hueco si no.
"""

import itertools
from collections.abc import Callable, Sequence
from typing import Final

from figures.em_fields import Grid
from figures.la_plane import clip_to_window
from figures.plot_axes import Plot
from figures.style import BG, BLUE, INK, MUTE, THIN
from figures.svg import Canvas

State = tuple[float, ...]
System = Callable[[float, State], State]
Point = tuple[float, float]
Span = tuple[float, float]

STEADY_DIGITS: Final = 9
SLOPE_PX: Final = 14.0
HALF: Final = 0.5
SIXTH: Final = 1.0 / 6.0
MIN_POINTS: Final = 2
BISECT_ROUNDS: Final = 80


class StepCountError(ValueError):
    def __init__(self, steps: int) -> None:
        super().__init__(f"hacen falta al menos un paso (pedidos {steps})")


def steady(value: float, digits: int = STEADY_DIGITS) -> float:
    """`value` con `digits` cifras significativas: igual en cualquier máquina con otra libm."""
    return float(f"{value:.{digits}g}")


def axpy(y: State, k: State, h: float) -> State:
    """y + h·k, componente a componente."""
    return tuple(a + h * b for a, b in zip(y, k, strict=True))


def combine(y: State, h: float, weights: Sequence[float], ks: Sequence[State]) -> State:
    """y + h·Σ wᵢ·kᵢ, con la suma en el orden de las etapas (los pesos que falten valen 0)."""
    return tuple(
        yj + h * sum(w * k[j] for w, k in zip(weights, ks, strict=False))
        for j, yj in enumerate(y)
    )


def rk4_step(f: System, t: float, y: State, h: float) -> State:
    """Un paso de Runge-Kutta clásico de orden 4."""
    k1 = f(t, y)
    k2 = f(t + HALF * h, axpy(y, k1, HALF * h))
    k3 = f(t + HALF * h, axpy(y, k2, HALF * h))
    k4 = f(t + h, axpy(y, k3, h))
    return tuple(
        a + h * SIXTH * (b1 + 2 * b2 + 2 * b3 + b4)
        for a, b1, b2, b3, b4 in zip(y, k1, k2, k3, k4, strict=True)
    )


def rk4(f: System, t0: float, y0: State, h: float, steps: int) -> list[tuple[float, State]]:
    """Puntos (t, y) de `steps` pasos de RK4 desde (t0, y0), cada componente pasado por `steady`."""
    if steps < 1:
        raise StepCountError(steps)
    out = [(t0, tuple(steady(v) for v in y0))]
    t, y = t0, y0
    for k in range(1, steps + 1):
        y = rk4_step(f, t, y, h)
        t = t0 + k * h
        out.append((steady(t), tuple(steady(v) for v in y)))
    return out


def bisect(g: Callable[[float], float], a: float, b: float,
           rounds: int = BISECT_ROUNDS) -> float:
    """Raíz de g en [a, b] (g(a) y g(b) de signos distintos) tras `rounds` mitades."""
    ga = g(a)
    for _ in range(rounds):
        c = (a + b) / 2
        gc = g(c)
        if (gc > 0) == (ga > 0):
            a, ga = c, gc
        else:
            b = c
    return (a + b) / 2


def window_runs(points: Sequence[Point], xs: Span, ys: Span) -> list[list[Point]]:
    """Tramos seguidos de la polilínea dentro de la ventana xs por ys, cortados en el borde."""
    runs: list[list[Point]] = []
    current: list[Point] = []
    for p, q in itertools.pairwise(points):
        piece = _segment_in_window(p, q, xs, ys)
        if piece is None:
            if current:
                runs.append(current)
                current = []
            continue
        a, b = piece
        if not current:
            current = [a]
        elif current[-1] != a:
            runs.append(current)
            current = [a]
        current.append(b)
        if b != q:
            runs.append(current)
            current = []
    if current:
        runs.append(current)
    return [r for r in runs if len(r) > 1]


def _segment_in_window(p: Point, q: Point, xs: Span, ys: Span) -> tuple[Point, Point] | None:
    """El segmento p→q (no la recta entera) recortado a la ventana; None si queda fuera."""
    if p == q:
        inside = xs[0] <= p[0] <= xs[1] and ys[0] <= p[1] <= ys[1]
        return (p, q) if inside else None
    line = clip_to_window(p, q, xs, ys)
    if line is None:
        return None
    a, b = line
    dx, dy = q[0] - p[0], q[1] - p[1]
    along = abs(dx) >= abs(dy)

    def param(r: Point) -> float:
        return (r[0] - p[0]) / dx if along else (r[1] - p[1]) / dy

    ta, tb = sorted((param(a), param(b)))
    lo, hi = max(ta, 0.0), min(tb, 1.0)
    if lo >= hi:
        return None

    def at(s: float) -> Point:
        if s == 0.0:
            return p
        if s == 1.0:
            return q
        return (p[0] + s * dx, p[1] + s * dy)

    return at(lo), at(hi)


def trajectory(
    c: Canvas,
    plot: Plot,
    points: Sequence[Point],
    *,
    color: str = BLUE,
    width: float = THIN,
    dashed: bool = False,
    arrow_at: float | None = None,
) -> None:
    """Trayectoria en unidades de los datos, recortada a la gráfica (no aplastada contra el borde).

    Con `arrow_at` (fracción de 0 a 1 de los puntos) pone una punta de flecha en el sentido del
    recorrido en ese punto, si cae dentro de la gráfica.
    """
    xs = (min(plot.x_range), max(plot.x_range))
    ys = (min(plot.y_range), max(plot.y_range))
    for run in window_runs(points, xs, ys):
        c.line([plot.px(x, y) for x, y in run], color=color, width=width, dashed=dashed)
    if arrow_at is None or len(points) < MIN_POINTS:
        return
    k = min(max(int(arrow_at * (len(points) - 1)), 1), len(points) - 1)
    p, q = points[k - 1], points[k]
    if all(xs[0] <= r[0] <= xs[1] and ys[0] <= r[1] <= ys[1] for r in (p, q)):
        c.arrow([plot.px(*p), plot.px(*q)], color=color, width=width)


def slope_field(
    c: Canvas,
    plot: Plot,
    f: Callable[[float, float], float],
    grid: Grid,
    *,
    length: float = SLOPE_PX,
    color: str = MUTE,
) -> None:
    """Campo de pendientes de y' = f(t, y): un segmento de `length` px centrado en cada punto."""
    for t in grid.xs():
        for y in grid.ys():
            x0, y0 = plot.px(t, y)
            x1, y1 = plot.px(t + 1.0, y + steady(f(t, y)))
            dx, dy = x1 - x0, y1 - y0
            norm = (dx * dx + dy * dy) ** HALF
            ux, uy = dx / norm, dy / norm
            half = length / 2
            c.line([(x0 - ux * half, y0 - uy * half), (x0 + ux * half, y0 + uy * half)],
                   color=color, width=THIN)


def direction_field(
    c: Canvas,
    plot: Plot,
    field: Callable[[float, float], tuple[float, ...]],
    grid: Grid,
    *,
    length: float = SLOPE_PX,
    color: str = MUTE,
) -> None:
    """Flechas de la misma longitud con la dirección de (x', y') en cada punto del plano de fases.

    A diferencia de `em_fields.arrow_grid`, todas miden lo mismo: en un retrato de fase importa el
    sentido del movimiento, no su rapidez. Los equilibrios (campo nulo) se saltan.
    """
    for x in grid.xs():
        for y in grid.ys():
            fx, fy = (steady(v) for v in field(x, y))
            if fx == 0.0 and fy == 0.0:
                continue
            x0, y0 = plot.px(x, y)
            x1, y1 = plot.px(x + fx, y + fy)
            dx, dy = x1 - x0, y1 - y0
            norm = (dx * dx + dy * dy) ** HALF
            ux, uy = dx / norm * length / 2, dy / norm * length / 2
            c.arrow([(x0 - ux, y0 - uy), (x0 + ux, y0 + uy)], color=color, width=THIN)


def equilibrium(c: Canvas, plot: Plot, point: Point, *, stable: bool, color: str = INK) -> None:
    """Punto de equilibrio: lleno si es estable, hueco si no."""
    x, y = plot.px(*point)
    c.circle(x, y, 4.0, fill=color if stable else BG, stroke=color)
