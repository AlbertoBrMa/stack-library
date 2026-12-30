"""Piezas comunes de las gráficas de *Cálculo*, sobre un `plot_axes.Plot`.

- `dot` y `dots`: puntos marcados, llenos (la función toma ese valor) o huecos (no lo toma);
- `straight` y `through`: rectas (tangentes, secantes) recortadas al rango vertical;
- `visible_runs` y `clipped`: una curva cortada (no aplastada) donde se sale del rango vertical;
- `shade_under`: el área entre una función y una altura fija, con `inst_plot.fill_area`;
- `arc_points`: arcos y circunferencias en coordenadas de los datos (y hacia arriba);
- `decade_points`: abscisas de un eje logarítmico calculadas sin la libm.
"""

import itertools
import math
from collections.abc import Callable, Sequence
from decimal import Decimal, localcontext
from typing import Final

from figures.inst_plot import Curve, fill_area
from figures.plot_axes import Plot, sample, spaced
from figures.style import BG, INK, STROKE
from figures.svg import Canvas, Point

type Function = Callable[[float], float]
type Span = tuple[float, float]

DOT_RADIUS: Final = 3.5
CURVE_STEPS: Final = 400        # tramos de una curva recortada
SHADE_STEPS: Final = 200        # tramos del borde de un área sombreada
SHADE_OPACITY: Final = 0.55     # área translúcida, que deja ver la rejilla y lo que haya debajo
JOIN_WIDTH: Final = 1.0         # px de la línea discontinua que une unos puntos
DECIMAL_DIGITS: Final = 30      # cifras de las potencias de diez de `decade_points`


class EmptySegmentError(ValueError):
    def __init__(self, span: Span) -> None:
        super().__init__(f"la recta no tiene ningún tramo dentro de la gráfica en {span}")


def dot_px(
    c: Canvas, point: Point, *, color: str = INK, hollow: bool = False, r: float = DOT_RADIUS,
) -> None:
    """Punto marcado en un píxel: lleno, o hueco (relleno del fondo) si `hollow`."""
    c.circle(*point, r, fill=BG if hollow else color, stroke=color)


def dot(
    ax: Plot, c: Canvas, x: float, y: float, *,
    color: str = INK, hollow: bool = False, r: float = DOT_RADIUS,
) -> None:
    """Punto marcado en (x, y), en unidades de los datos."""
    dot_px(c, ax.px(x, y), color=color, hollow=hollow, r=r)


def dots(
    ax: Plot, c: Canvas, points: Sequence[tuple[float, float]], *,
    color: str = INK, hollow: bool = False, joined: bool = False,
) -> None:
    """Un punto en cada (x, y); `joined` los une con una línea fina discontinua."""
    if joined and len(points) > 1:
        ax.curve(c, points, color=color, dashed=True, width=JOIN_WIDTH)
    for x, y in points:
        dot(ax, c, x, y, color=color, hollow=hollow)


def _line_ends(ax: Plot, point: tuple[float, float], slope: float, xs: Span) -> list[Point]:
    """Extremos de la recta entre xs, recortada al rango vertical de la gráfica."""
    (x0, y0), (lo, hi) = point, ax.y_range
    a, b = sorted(xs)
    if slope != 0:
        cuts = sorted(((lo - y0) / slope + x0, (hi - y0) / slope + x0))
        a, b = max(a, cuts[0]), min(b, cuts[1])
    elif not lo <= y0 <= hi:
        b = a - 1
    if a >= b:
        raise EmptySegmentError(xs)
    return [ax.px(x, y0 + slope * (x - x0)) for x in (a, b)]


def straight(
    ax: Plot, c: Canvas, point: tuple[float, float], slope: float, xs: Span, *,
    color: str = INK, dashed: bool = False, width: float = STROKE,
) -> None:
    """Recta de pendiente `slope` por `point` (en unidades de los datos), dibujada entre xs."""
    c.line(_line_ends(ax, point, slope, xs), color=color, dashed=dashed, width=width)


def through(
    ax: Plot, c: Canvas, p: tuple[float, float], q: tuple[float, float], xs: Span, *,
    color: str = INK, dashed: bool = False,
) -> None:
    """Secante: la recta que pasa por p y q, dibujada entre xs."""
    straight(ax, c, p, (q[1] - p[1]) / (q[0] - p[0]), xs, color=color, dashed=dashed)


def _cut(p: Point, q: Point, y_edge: float) -> Point:
    """Punto del segmento de p a q a la altura y_edge."""
    t = (y_edge - p[1]) / (q[1] - p[1])
    return p[0] + t * (q[0] - p[0]), y_edge


def _edge(y: float, span: Span) -> float:
    """El borde del rango más cercano a y (o y mismo, si está dentro)."""
    return min(max(y, span[0]), span[1])


def _visible_part(p: Point, q: Point, span: Span) -> tuple[Point, Point] | None:
    """Trozo del segmento de p a q dentro del rango vertical; None si no entra."""
    p_edge, q_edge = _edge(p[1], span), _edge(q[1], span)
    p_in, q_in = p_edge == p[1], q_edge == q[1]
    if p_in and q_in:
        return p, q
    if p_in:
        return p, _cut(p, q, q_edge)
    if q_in:
        return _cut(q, p, p_edge), q
    if p_edge == q_edge:
        return None
    return _cut(p, q, p_edge), _cut(p, q, q_edge)


def visible_runs(points: Sequence[Point], y_range: Span) -> list[list[Point]]:
    """Tramos de la curva dentro del rango vertical, cortados justo en el borde que cruzan.

    Un segmento que salta de un borde al otro entre dos muestras se dibuja entre los dos cortes:
    para una asíntota vertical, cada rama se muestrea aparte.
    """
    runs: list[list[Point]] = []
    current: list[Point] = []
    for p, q in itertools.pairwise(points):
        part = _visible_part(p, q, y_range)
        if part is not None:
            current = current or [part[0]]
            current.append(part[1])
        if part is None or part[1] != q:
            runs.append(current)
            current = []
    runs.append(current)
    return [run for run in runs if len(run) > 1]


def clipped(
    ax: Plot, c: Canvas, f: Function, a: float, b: float, *,
    steps: int = CURVE_STEPS, color: str = INK, dashed: bool = False, width: float = STROKE,
) -> None:
    """Curva y = f(x) de a a b, sin dibujar lo que se sale del rango vertical."""
    for run in visible_runs(sample(f, a, b, steps), ax.y_range):
        ax.curve(c, run, color=color, dashed=dashed, width=width)


def shade_under(
    ax: Plot, c: Canvas, f: Function, span: Span, *,
    fill: str, base: float = 0.0, opacity: float | None = None, steps: int = SHADE_STEPS,
) -> Curve:
    """Rellena entre y = f(x) y y = base en el tramo `span`; devuelve los puntos de la curva."""
    top = sample(f, *span, steps)
    fill_area(c, ax, top, [(x, base) for x, _ in top], fill=fill, opacity=opacity)
    return top


def arc_points(radius: float, start: float, stop: float, steps: int) -> list[tuple[float, float]]:
    """Puntos (x, y) de un arco centrado en el origen, de `start` a `stop` radianes.

    El ángulo es el de las matemáticas (positivo en sentido antihorario, con y hacia arriba):
    para dibujarlo en píxeles, cada figura le aplica su `px`. `stop` puede ser menor que `start`.
    """
    angles = [start + (stop - start) * u for u in spaced(0.0, 1.0, steps)]
    return [(radius * math.cos(a), radius * math.sin(a)) for a in angles]


def decade_points(lo_exp: int, hi_exp: int, per_decade: int) -> list[float]:
    """10^(k/per_decade) de 10^lo_exp a 10^hi_exp, con decimal y redondeados a doble.

    Sin `math.log10` ni `10.0 ** x`: no dependen de la libm de la máquina, así que una figura de
    ruido de redondeo, que cambia con el último bit de x, sale igual en todas.
    """
    with localcontext() as ctx:
        ctx.prec = DECIMAL_DIGITS
        ten = Decimal(10)
        exponents = range(lo_exp * per_decade, hi_exp * per_decade + 1)
        return [float(ten ** (Decimal(k) / per_decade)) for k in exponents]


__all__ = [
    "CURVE_STEPS", "DOT_RADIUS", "SHADE_OPACITY", "SHADE_STEPS", "EmptySegmentError", "Function",
    "Span",
    "arc_points", "clipped", "decade_points", "dot", "dot_px", "dots", "shade_under", "straight",
    "through", "visible_runs",
]
