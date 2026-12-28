"""Piezas de figura para las protecciones de *Instalaciones eléctricas y protecciones* (15 a 19).

- `band`: la banda de disparo de un automático o un diferencial (entre su borde rápido y su borde
  lento) rellena sobre unos ejes tiempo-corriente de `grid_protection.tc_plot`;
- `breaker_edges` y `fuse_points`: los puntos de esas curvas en amperios, sacados de
  `inst_model_protection`;
- `chain`: una salida de cuadro dibujada de arriba abajo como una cadena de aparatos
  (fusible, automático, diferencial, contador, interruptor) con sus rótulos, que acaba en un
  punto libre para seguir con una barra, una carga o una tierra de `grid_oneline`.
"""

import math
from collections.abc import Callable, Sequence
from typing import Final

from figures.inst_model_protection import FLOOR_S, MAGNETIC, GgFuse, breaker_time
from figures.inst_plot import BAND_OPACITY, fill_area
from figures.inst_symbols import breaker, fuse, meter, rcd, switch
from figures.plot_axes import Plot, logspace
from figures.style import INK, THIN
from figures.svg import Canvas, Point

SAMPLES: Final = 240
FUSE_START: Final = 1.02       # la curva de fusión empieza un 2 % por encima de su asíntota
LINK: Final = 10.0             # tramo de conductor entre dos aparatos de una cadena

type Curve = list[tuple[float, float]]
type Symbol = Callable[[Canvas, float, float, str], Point]

SYMBOLS: Final[dict[str, Symbol]] = {
    "fuse": fuse, "breaker": breaker, "rcd": rcd, "meter": meter, "switch": switch,
}


class SymbolError(ValueError):
    def __init__(self, kind: str) -> None:
        super().__init__(f"aparato desconocido: {kind!r} (usa {', '.join(SYMBOLS)})")


def breaker_edges(curve: str, rating: float, i_max: float) -> tuple[Curve, Curve]:
    """Bordes rápido y lento (I en A, t en s) de un automático, de 1,05 In a `i_max`.

    El borde rápido baja en vertical a su umbral magnético bajo y el lento al alto, como en las
    hojas de los fabricantes.
    """
    low, high = MAGNETIC[curve]
    edges: list[Curve] = []
    for edge, threshold in (("fast", low), ("slow", high)):
        pts = [(m * rating, breaker_time(m, curve, edge))
               for m in logspace(1.05, threshold * 0.999, SAMPLES)]
        pts = [(i, t) for i, t in pts if t < math.inf]
        pts += [(threshold * rating, FLOOR_S), (i_max, FLOOR_S)]
        edges.append(pts)
    return edges[0], edges[1]


def fuse_points(fuse_model: GgFuse, i_max: float, t_min: float = FLOOR_S) -> Curve:
    """Curva de fusión (I en A, t en s) desde un 2 % por encima de su asíntota hasta `i_max`."""
    currents = logspace(fuse_model.asymptote * FUSE_START, i_max, SAMPLES)
    pts = [(i, fuse_model.time(i)) for i in currents]
    return [(i, t) for i, t in pts if t >= t_min]


def band(
    c: Canvas, ax: Plot, fast: Curve, slow: Curve, *, fill: str, stroke: str = INK,
    width: float = THIN,
) -> None:
    """Rellena la banda entre los dos bordes (recortada al eje vertical) y los dibuja."""
    fill_area(c, ax, fast, slow, fill=fill, opacity=BAND_OPACITY)
    ax.curve(c, fast, color=stroke, width=width)
    ax.curve(c, slow, color=stroke, width=width)


def chain(c: Canvas, x: float, y: float, items: Sequence[tuple[str, str]]) -> Point:
    """Aparatos en serie hacia abajo desde (x, y): pares (tipo, rótulo). Devuelve la salida."""
    point = (x, y)
    for k, (kind, label) in enumerate(items):
        if kind not in SYMBOLS:
            raise SymbolError(kind)
        if k:
            c.line([point, (x, point[1] + LINK)])
            point = (x, point[1] + LINK)
        point = SYMBOLS[kind](c, x, point[1], label)
    return point


def chain_height(items: Sequence[tuple[str, str]]) -> float:
    """Alto que ocupa `chain` con esos aparatos (para colocar lo que va debajo)."""
    probe = Canvas(10, 10)
    return chain(probe, 0, 0, items)[1]


__all__ = ["BAND_OPACITY", "SYMBOLS", "SymbolError", "band", "breaker_edges", "chain",
           "chain_height", "fuse_points"]
