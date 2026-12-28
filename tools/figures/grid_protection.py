"""Piezas de figura para las protecciones de *Sistemas eléctricos de potencia* (capítulos 17 a 19).

`tc_plot` prepara el papel doble logarítmico de las curvas tiempo-corriente y `relay` dibuja,
sobre un esquema unifilar vertical, el transformador de intensidad y el relé al que alimenta, con
su número ANSI. Las curvas de la IEC 60255-151 y los ajustes de los relés están en
`grid_model_relays`.
"""

from collections.abc import Sequence
from typing import Final

from figures.plot_axes import Plot, Tick, ticks
from figures.style import ACCENT, BLUE, INK, PLAIN, SMALL_SIZE, STROKE, THIN, Tone
from figures.svg import Canvas, TextStyle

CT_RADIUS: Final = 7.0          # círculo del transformador de intensidad
RELAY_GAP: Final = 26.0         # distancia del TI a la caja del relé
RELAY_HEIGHT: Final = 22.0
RELAY_CHAR: Final = 8.0         # px por carácter del número del relé
RELAY_PAD: Final = 10.0         # margen horizontal dentro de la caja


def tc_plot(
    c: Canvas,
    box: tuple[float, float, float, float],
    i_range: tuple[float, float],
    t_range: tuple[float, float],
    labels: tuple[str, str],
    *,
    i_ticks: Sequence[float],
    t_ticks: Sequence[float],
) -> Plot:
    """Ejes doble logarítmicos (corriente abajo, tiempo a la izquierda) con su rejilla."""
    left, top, width, height = box
    ax = Plot(left, top, width, height, i_range, t_range, x_log=True, y_log=True)
    x_marks: list[Tick] = ticks(i_ticks)
    y_marks: list[Tick] = ticks(t_ticks)
    ax.frame(c, x_marks, y_marks, labels[0], labels[1], x_grid=True)
    return ax


def relay(
    c: Canvas, x: float, y: float, code: str, *, side: int = 1, accent: bool = False,
) -> tuple[float, float]:
    """TI en (x, y) y su relé al lado: side 1, a la derecha; -1, a la izquierda; 0, debajo.

    Con 1 y -1 el conductor es vertical; con 0, horizontal. Devuelve el centro de la caja.
    """
    color = BLUE if accent else INK
    c.circle(x, y, CT_RADIUS, fill="none", stroke=color)
    w = len(code) * RELAY_CHAR + 2 * RELAY_PAD
    if side == 0:
        top = y + CT_RADIUS + RELAY_GAP
        c.line([(x, y + CT_RADIUS), (x, top)], color=color, width=THIN, dashed=True)
        center = (x, top + RELAY_HEIGHT / 2)
    else:
        near = x + side * (CT_RADIUS + RELAY_GAP)
        c.line([(x + side * CT_RADIUS, y), (near, y)], color=color, width=THIN, dashed=True)
        center = (near + side * w / 2, y)
    tone: Tone = ACCENT if accent else PLAIN
    c.rect(center[0] - w / 2, center[1] - RELAY_HEIGHT / 2, w, RELAY_HEIGHT, tone=tone, radius=3,
           width=STROKE)
    c.text(*center, code, TextStyle(size=SMALL_SIZE, color=color, mono=True))
    return center


__all__ = ["CT_RADIUS", "relay", "tc_plot"]
