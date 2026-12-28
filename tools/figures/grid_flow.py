"""Figuras del flujo de cargas de *Sistemas eléctricos de potencia* (capítulos 9 a 12).

`reference_network` dibuja el unifilar de la red de transporte de referencia (N1 a N5, a 220 kV,
G1 y G3 con sus transformadores elevadores, cargas en N2, N4 y N5) con un rótulo por línea y por
nudo, para enseñar sobre él flujos, tensiones o contingencias. `grouped_bars` pinta barras
agrupadas sobre un `plot_axes.Plot` (una categoría por grupo, una serie por color).
"""

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Final

from figures.grid_model import REF_LOADS, REF_UNITS, ref_line
from figures.grid_oneline import GEN_RADIUS, bus, generator, load, transformer
from figures.plot_axes import Plot
from figures.style import ARROW_LENGTH, BLUE, INK, MUTE, SMALL_SIZE, Tone, text_width
from figures.svg import Canvas, Point, TextStyle, arrow_head

NETWORK_WIDTH: Final = 660.0
NETWORK_HEIGHT: Final = 385.0
STUB: Final = 22.0          # tramo vertical de una línea al salir de su barra
LABEL_PAD: Final = 4.0      # margen del fondo de un rótulo
LINE_HEIGHT: Final = 15.0   # interlineado de los rótulos de dos líneas
FLOW_MARK: Final = 10.0     # px desde el codo hasta la base de la punta que da el sentido
TOP_Y: Final = 160.0
BOTTOM_Y: Final = 330.0
GEN_TOP: Final = 12.0
TRAFO_DROP: Final = 10.0    # cable del generador al transformador
LOAD_INSET: Final = 12.0    # px desde el extremo derecho de la barra hasta la carga
LOAD_DROP: Final = 3.0      # px bajo la barra donde empieza la flecha de la carga
NAME_RISE: Final = 14.0     # px sobre una barra de arriba hasta la última línea de su rótulo
NAME_DROP: Final = 16.0     # px bajo una barra de abajo hasta la primera línea de su rótulo
LINE_STYLE: Final = TextStyle(size=SMALL_SIZE, color=INK)
ACCENT_STYLE: Final = TextStyle(size=SMALL_SIZE, color=BLUE)
NODE_STYLE: Final = TextStyle(size=SMALL_SIZE, anchor="start", color=INK)
LEGEND_SWATCH: Final = 12.0
LEGEND_GAP: Final = 6.0     # px entre el cuadrito y su texto
LEGEND_SPACING: Final = 24.0
CATEGORY_DROP: Final = 16.0  # px bajo el eje de los nombres de las categorías


@dataclass(frozen=True)
class Bar:
    """Barra de un nudo: centro, semiancho y si está arriba (líneas hacia abajo) o abajo."""

    x: float
    y: float
    half: float

    @property
    def top(self) -> bool:
        return self.y < (TOP_Y + BOTTOM_Y) / 2


BARS: Final[Mapping[str, Bar]] = {
    "N1": Bar(170, TOP_Y, 60), "N3": Bar(480, TOP_Y, 60),
    "N2": Bar(100, BOTTOM_Y, 60), "N4": Bar(330, BOTTOM_Y, 60), "N5": Bar(560, BOTTOM_Y, 60),
}
# Línea: desplazamiento de su extremo en la barra de origen y en la de destino.
LINE_OFFSETS: Final[Mapping[str, tuple[float, float]]] = {
    "L12": (-40.0, -20.0), "L13": (40.0, -40.0), "L24": (20.0, -45.0),
    "L34": (-15.0, -5.0), "L35": (40.0, 0.0), "L45": (25.0, -45.0),
}


def _stub_end(name: str, offset: float, other: str) -> tuple[Point, Point]:
    bar, far = BARS[name], BARS[other]
    x = bar.x + offset
    down = bar.top if bar.top == far.top else far.y > bar.y
    sign = 1.0 if down else -1.0
    return (x, bar.y), (x, bar.y + sign * STUB)


def line_path(name: str) -> list[Point]:
    """Puntos de la línea `name`: barra, final del tramo vertical, el otro tramo, la otra barra."""
    line = ref_line(name)
    da, db = LINE_OFFSETS[name]
    start, knee_a = _stub_end(line.start, da, line.end)
    end, knee_b = _stub_end(line.end, db, line.start)
    return [start, knee_a, knee_b, end]


def _boxed(c: Canvas, x: float, y: float, lines: Sequence[str], style: TextStyle) -> None:
    width = max(text_width(t, SMALL_SIZE) for t in lines) + 2 * LABEL_PAD
    height = LINE_HEIGHT * len(lines) + LABEL_PAD
    c.backdrop(x - width / 2, y - height / 2, width, height, radius=3)
    first = y - LINE_HEIGHT * (len(lines) - 1) / 2
    for k, text in enumerate(lines):
        c.text(x, first + k * LINE_HEIGHT, text, style)


def _flow_mark(c: Canvas, a: Point, b: Point, color: str) -> None:
    """Punta de flecha sobre el tramo de a a b, a FLOW_MARK de a, apuntando hacia b."""
    length = math.dist(a, b)
    ux, uy = (b[0] - a[0]) / length, (b[1] - a[1]) / length
    base = (a[0] + ux * FLOW_MARK, a[1] + uy * FLOW_MARK)
    tip = (base[0] + ux * ARROW_LENGTH, base[1] + uy * ARROW_LENGTH)
    c.polygon(arrow_head(tip, base), fill=color)


def _draw_line(
    c: Canvas, name: str, label: str, flow: int | None, *, opened: bool, accent: bool,
) -> None:
    path = line_path(name)
    color = MUTE if opened else BLUE if accent else INK
    c.line(path, color=color, dashed=opened)
    a, b = path[1], path[2]
    if flow is not None and not opened:
        if flow > 0:
            _flow_mark(c, a, b, color)
        else:
            _flow_mark(c, b, a, color)
    if label:
        style = ACCENT_STYLE if accent else LINE_STYLE
        _boxed(c, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, label.split("\n"), style)


def _draw_units(c: Canvas) -> None:
    for unit in REF_UNITS:
        bar = BARS[unit.bus]
        generator(c, bar.x, GEN_TOP, unit.gen)
        below = GEN_TOP + 2 * GEN_RADIUS
        c.line([(bar.x, below), (bar.x, below + TRAFO_DROP)])
        bottom = transformer(c, bar.x, below + TRAFO_DROP, unit.trafo)
        c.line([bottom, (bar.x, bar.y)])
    for ld in REF_LOADS:
        bar = BARS[ld.bus]
        load(c, bar.x + bar.half - LOAD_INSET, bar.y + LOAD_DROP, ld.name)


def _draw_bar(c: Canvas, node: str, label: str, *, accent: bool) -> None:
    bar = BARS[node]
    bus(c, bar.x - bar.half, bar.x + bar.half, bar.y, accent=accent)
    lines = [t for t in (node, *label.split("\n")) if t]
    style = TextStyle(size=SMALL_SIZE, anchor="start", color=BLUE if accent else INK)
    y0 = bar.y - NAME_RISE - LINE_HEIGHT * (len(lines) - 1) if bar.top else bar.y + NAME_DROP
    for k, text in enumerate(lines):
        c.text(bar.x - bar.half, y0 + k * LINE_HEIGHT, text, style)


def reference_network(
    c: Canvas,
    line_labels: Mapping[str, str] | None = None,
    node_labels: Mapping[str, str] | None = None,
    *,
    flows: Mapping[str, int] | None = None,
    opened: frozenset[str] = frozenset(),
    accent: frozenset[str] = frozenset(),
) -> None:
    """Unifilar de la red de referencia en un lienzo de `NETWORK_WIDTH` por `NETWORK_HEIGHT`.

    `line_labels` y `node_labels` admiten «\\n» para dos líneas. `flows` da el sentido de la
    potencia activa de cada línea (+1 del primer nudo al segundo, -1 al revés). Las líneas de
    `opened` salen discontinuas y grises; las de `accent` (líneas o nudos), en azul.
    """
    line_labels, node_labels, flows = line_labels or {}, node_labels or {}, flows or {}
    for name in LINE_OFFSETS:
        _draw_line(c, name, line_labels.get(name, ""), flows.get(name),
                   opened=name in opened, accent=name in accent)
    _draw_units(c)
    for node in BARS:
        _draw_bar(c, node, node_labels.get(node, ""), accent=node in accent)


def grouped_bars(
    c: Canvas,
    ax: Plot,
    categories: Sequence[str],
    series: Sequence[tuple[str, Sequence[float]]],
    *,
    fill: float = 0.7,
) -> None:
    """Barras agrupadas: una posición x = 0, 1, 2… por categoría y una barra por serie.

    `series` son pares (color, valores). El eje x de `ax` debe ir de -0,5 a n - 0,5; las barras
    negativas cuelgan hacia abajo desde y = 0. Los nombres de las categorías van bajo el eje.
    """
    group = fill / len(series)
    base = ax.y(max(ax.y_range[0], 0.0))
    for k, name in enumerate(categories):
        for j, (color, values) in enumerate(series):
            left = ax.x(k - fill / 2 + j * group)
            right = ax.x(k - fill / 2 + (j + 1) * group)
            top = ax.y(min(max(values[k], ax.y_range[0]), ax.y_range[1]))
            y, h = min(top, base), abs(top - base)
            c.rect(left, y, right - left, h, tone=Tone(color, color), radius=1, width=0)
        c.text(ax.x(k), ax.bottom + CATEGORY_DROP, name, TextStyle(size=SMALL_SIZE, color=MUTE))


def legend(c: Canvas, x: float, y: float, entries: Sequence[tuple[str, str]]) -> None:
    """Leyenda en horizontal: un cuadrito del color y su texto, uno detrás de otro."""
    for color, text in entries:
        c.rect(x, y - LEGEND_SWATCH / 2, LEGEND_SWATCH, LEGEND_SWATCH, tone=Tone(color, color),
               radius=2, width=0)
        c.text(x + LEGEND_SWATCH + LEGEND_GAP, y, text, NODE_STYLE)
        x += LEGEND_SWATCH + LEGEND_GAP + text_width(text, SMALL_SIZE) + LEGEND_SPACING


__all__ = [
    "BARS", "LINE_OFFSETS", "NETWORK_HEIGHT", "NETWORK_WIDTH", "Bar", "grouped_bars", "legend",
    "line_path", "reference_network",
]
