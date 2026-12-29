"""Campos en el plano para *Electromagnetismo y ondas*: flechas, isolíneas, líneas de campo, cargas.

Las funciones trabajan en coordenadas del problema (metros, o lo que use la figura) y dibujan a
través de un `Plot` de `plot_axes`, que hace la conversión a píxeles. Un campo vectorial es una
función `(x, y) -> (Fx, Fy)` y uno escalar, `(x, y) -> V`: las figuras los sacan de los modelos.
"""

import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Final

from figures.plot_axes import Plot
from figures.style import ARROW_LENGTH, BG, BLUE, INK, STROKE, THIN, YEL_BG
from figures.svg import Canvas, TextStyle

type Vec = tuple[float, float]
type VectorField = Callable[[float, float], Vec]
type ScalarField = Callable[[float, float], float]
type Segment = tuple[Vec, Vec]

ARROW_PX: Final = 22.0      # longitud máxima de una flecha de la rejilla, en píxeles
MIN_ARROW_PX: Final = ARROW_LENGTH + 3.0   # más corta, la punta se comería el trazo
MARK_R: Final = 3.5         # radio de los símbolos de corriente que entra y sale del papel
CROSS_ARM: Final = 0.7      # semibrazo de la cruz de «entra», en radios del símbolo
DOT_R: Final = 1.2          # radio del punto de «sale»
CHARGE_R: Final = 9.0       # radio del círculo de una carga puntual
SIGN_ARM: Final = 0.5       # semibrazo del signo más o menos, en radios del círculo
SINGLE_CROSSING: Final = 2    # una isolínea entra y sale de la celda
SADDLE: Final = 4             # la celda es una silla: dos tramos
MIN_POINTS: Final = 2         # puntos para trazar una línea
REVERSAL: Final = 0.0          # producto escalar entre pasos seguidos que cuenta como vuelta
ZIGZAG: Final = 2             # vueltas seguidas que paran la línea
STALL: Final = 1e-3           # paso efectivo, en pasos, por debajo del cual la línea se para
JOIN_SCALE: Final = 1e9       # dos extremos a menos de 1e-9 unidades son el mismo punto


@dataclass(frozen=True)
class Grid:
    """Rejilla regular de `nx` por `ny` puntos que cubre el rectángulo [x0, x1] por [y0, y1]."""

    x0: float
    x1: float
    y0: float
    y1: float
    nx: int
    ny: int

    def xs(self) -> list[float]:
        return [self.x0 + (self.x1 - self.x0) * i / (self.nx - 1) for i in range(self.nx)]

    def ys(self) -> list[float]:
        return [self.y0 + (self.y1 - self.y0) * j / (self.ny - 1) for j in range(self.ny)]


def arrow_grid(
    c: Canvas, plot: Plot, field: VectorField, grid: Grid, *,
    color: str = BLUE, log: bool = True,
) -> None:
    """Flechas centradas en cada punto de la rejilla, en la dirección del campo.

    Con `log` (por defecto) la longitud crece con el logaritmo del módulo, porque los campos de
    cargas y corrientes cambian órdenes de magnitud en poca distancia; sin él, es proporcional.
    """
    samples = [(x, y, field(x, y)) for x in grid.xs() for y in grid.ys()]
    sizes = [math.hypot(*f) for _, _, f in samples]
    top = max(sizes)
    if top == 0:
        return
    floor = top * 1e-3
    for (x, y, (fx, fy)), size in zip(samples, sizes, strict=True):
        if size == 0:
            continue
        rel = math.log(max(size, floor) / floor) / math.log(top / floor) if log else size / top
        length = max(MIN_ARROW_PX, rel * ARROW_PX)
        ux, uy = fx / size, -fy / size          # en pantalla, y crece hacia abajo
        cx, cy = plot.px(x, y)
        tail = (cx - ux * length / 2, cy - uy * length / 2)
        tip = (cx + ux * length / 2, cy + uy * length / 2)
        c.arrow([tail, tip], color=color, width=THIN)


def _crossing(p: Vec, q: Vec, vp: float, vq: float, level: float) -> Vec:
    if q < p:       # mismo orden en las dos celdas que comparten el borde: mismo punto, bit a bit
        p, q, vp, vq = q, p, vq, vp
    t = (level - vp) / (vq - vp)
    return p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])


def _cell_segments(corners: Sequence[Vec], values: Sequence[float], level: float) -> list[Segment]:
    points = [
        _crossing(corners[k], corners[(k + 1) % 4], values[k], values[(k + 1) % 4], level)
        for k in range(4)
        if (values[k] < level) != (values[(k + 1) % 4] < level)
    ]
    if len(points) == SINGLE_CROSSING:
        return [(points[0], points[1])]
    if len(points) == SADDLE:        # silla: se unen por parejas siguiendo el borde de la celda
        return [(points[0], points[1]), (points[2], points[3])]
    return []


def contour(field: ScalarField, grid: Grid, level: float) -> list[Segment]:
    """Segmentos de la isolínea `field = level` por cuadrados en marcha (marching squares)."""
    xs, ys = grid.xs(), grid.ys()
    values = [[field(x, y) for y in ys] for x in xs]
    segments: list[Segment] = []
    for i in range(grid.nx - 1):
        for j in range(grid.ny - 1):
            corners = [(xs[i], ys[j]), (xs[i + 1], ys[j]),
                       (xs[i + 1], ys[j + 1]), (xs[i], ys[j + 1])]
            cell = [values[i][j], values[i + 1][j], values[i + 1][j + 1], values[i][j + 1]]
            if all(math.isfinite(v) for v in cell):
                segments += _cell_segments(corners, cell, level)
    return segments


def _key(p: Vec) -> tuple[int, int]:
    return round(p[0] * JOIN_SCALE), round(p[1] * JOIN_SCALE)


def join(segments: Sequence[Segment]) -> list[list[Vec]]:
    """Une los segmentos de `contour` que comparten extremo en polilíneas continuas."""
    ends: dict[tuple[int, int], list[int]] = {}
    for k, (p, q) in enumerate(segments):
        ends.setdefault(_key(p), []).append(k)
        ends.setdefault(_key(q), []).append(k)
    used = [_key(p) == _key(q) for p, q in segments]   # tramos de longitud nula (vértices)
    lines: list[list[Vec]] = []
    for k, segment in enumerate(segments):
        if used[k]:
            continue
        used[k] = True
        line = list(segment)
        for forward in (True, False):
            while True:
                tip = line[-1] if forward else line[0]
                nxt = next((n for n in ends[_key(tip)] if not used[n]), None)
                if nxt is None:
                    break
                used[nxt] = True
                p, q = segments[nxt]
                far = q if _key(p) == _key(tip) else p
                if forward:
                    line.append(far)
                else:
                    line.insert(0, far)
        lines.append(line)
    return lines


def draw_contour(
    c: Canvas, plot: Plot, segments: Sequence[Segment], *,
    color: str = INK, dashed: bool = False,
) -> None:
    for line in join(segments):
        c.line([plot.px(*p) for p in line], color=color, width=THIN, dashed=dashed)


def _unit(field: VectorField, x: float, y: float) -> Vec:
    fx, fy = field(x, y)
    size = math.hypot(fx, fy)
    return (0.0, 0.0) if size == 0 or not math.isfinite(size) else (fx / size, fy / size)


def field_line(
    field: VectorField, start: Vec, *, step: float, steps: int,
    stop: Callable[[float, float], bool] | None = None,
) -> list[Vec]:
    """Línea de campo desde `start` (Runge-Kutta 4 sobre la dirección del campo).

    Con `step` negativo recorre la línea hacia atrás. Se para tras `steps` pasos, donde el campo
    se anula, cuando `stop(x, y)` es cierto (fuera de la figura, dentro de una carga…) o cuando el
    paso se da la vuelta dos veces seguidas: un zigzag junto a un punto de campo nulo, donde la
    forma dependería del último bit del cálculo (un solo giro brusco junto a un hilo no la para).
    """
    line = [start]
    x, y = start
    previous: Vec | None = None
    reversals = 0
    for _ in range(steps):
        k1 = _unit(field, x, y)
        k2 = _unit(field, x + step / 2 * k1[0], y + step / 2 * k1[1])
        k3 = _unit(field, x + step / 2 * k2[0], y + step / 2 * k2[1])
        k4 = _unit(field, x + step * k3[0], y + step * k3[1])
        dx = (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0]) / 6
        dy = (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1]) / 6
        if math.hypot(dx, dy) < STALL:      # campo nulo, o direcciones que se anulan
            break
        turned = previous is not None and dx * previous[0] + dy * previous[1] < REVERSAL
        reversals = reversals + 1 if turned else 0
        if reversals == ZIGZAG:     # ida y vuelta: se quita el último punto, que era la ida
            line.pop()
            break
        previous = (dx, dy)
        x, y = x + step * dx, y + step * dy
        line.append((x, y))
        if stop is not None and stop(x, y):
            break
    return line


def draw_line(
    c: Canvas, plot: Plot, line: Sequence[Vec], *, color: str = INK, arrow_at: float | None = 0.5,
) -> None:
    """Polilínea de una línea de campo, con una punta de flecha a esa fracción de su longitud."""
    pixels = [plot.px(*p) for p in line]
    if len(pixels) < MIN_POINTS:
        return
    c.line(pixels, color=color, width=STROKE)
    if arrow_at is not None:
        k = min(len(pixels) - 2, max(0, round(arrow_at * (len(pixels) - 1))))
        c.arrow([pixels[k], pixels[k + 1]], color=color, width=STROKE)


def charge(
    c: Canvas, plot: Plot, x: float, y: float, positive: bool, *, r: float = CHARGE_R,
) -> None:
    """Carga puntual: círculo con un más (positiva) o un menos (negativa)."""
    cx, cy = plot.px(x, y)
    c.circle(cx, cy, r, fill=YEL_BG if positive else BG, stroke=INK)
    d = r * SIGN_ARM
    c.line([(cx - d, cy), (cx + d, cy)], width=STROKE)
    if positive:
        c.line([(cx, cy - d), (cx, cy + d)], width=STROKE)


def current_mark(
    c: Canvas, x: float, y: float, into: bool, *, r: float = MARK_R, fill: str = YEL_BG,
) -> None:
    """Corriente perpendicular al papel, en píxeles: cruz si entra, punto si sale."""
    c.circle(x, y, r, fill=fill, stroke=INK)
    if into:
        d = r * CROSS_ARM
        c.line([(x - d, y - d), (x + d, y + d)], width=THIN)
        c.line([(x - d, y + d), (x + d, y - d)], width=THIN)
    else:
        c.circle(x, y, DOT_R * r / MARK_R, fill=INK)


def tag(c: Canvas, plot: Plot, x: float, y: float, text: str, color: str = INK) -> None:
    """Rótulo centrado en un punto del problema (para nombrar cargas, regiones o curvas)."""
    c.text(*plot.px(x, y), text, TextStyle(anchor="middle", color=color))


__all__ = [
    "ARROW_PX", "CHARGE_R", "MARK_R", "MIN_ARROW_PX", "Grid", "ScalarField", "Segment", "Vec",
    "VectorField", "arrow_grid", "charge", "contour", "current_mark", "draw_contour", "draw_line",
    "field_line", "join", "tag",
]
