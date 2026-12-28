"""Piezas de figura para autoconsumo y recarga en *Instalaciones eléctricas y protecciones*.

Símbolos de esquema unifilar que no están en `grid_oneline` ni en `inst_symbols`, con el mismo
convenio (se dibujan en vertical desde (x, y) hacia abajo y devuelven el punto de salida): el
campo de paneles, la batería, el punto de recarga (SAVE) y la sonda de corriente; la entrada de
la vivienda de referencia, de la red al embarrado del cuadro, y su cuadro con los dos
diferenciales; y el área entre dos curvas de una gráfica, para sombrear balances de energía.
"""

from collections.abc import Callable, Sequence
from typing import Final, NamedTuple

from figures import grid_oneline as g
from figures import inst_symbols as s
from figures.inst_model_house import CPM_FUSE, HOUSE_IGA, RCD_SENSITIVITY_MA, rcd_groups
from figures.inst_plot import fill_area
from figures.plot_axes import Plot
from figures.style import BG, INK, MUTE, SMALL_SIZE, THIN, Tone
from figures.svg import Canvas, Point, TextStyle

PANEL_W: Final = 44.0
PANEL_H: Final = 26.0
PANEL_COLS: Final = 4
PANEL_ROWS: Final = 2
CELL_LONG: Final = 26.0           # placa larga (+) de la batería
CELL_SHORT: Final = 12.0          # placa corta (negativo)
CELL_GAP: Final = 7.0
CELLS: Final = 2
STATION_W: Final = 46.0
STATION_H: Final = 30.0
FEED: Final = 18.0                # tramo de cable entre aparatos de la entrada
DI_LABEL_AT: Final = 1.4          # rótulo de la DI, en tramos FEED bajo el contador
SENSOR_AT: Final = 0.6            # sonda, en tramos FEED bajo el contador
PLATE_WIDTH: Final = 3.0          # grosor de la placa corta de la batería
PLUS_GAP: Final = 3.0             # px entre la placa larga y el «+»
BRANCH_STUB: Final = 20.0         # cable bajo cada diferencial del cuadro
BRANCH_TEXT: Final = 34.0         # px bajo el diferencial del rótulo de sus circuitos
PANEL_NOTE_RISE: Final = 14.0     # px sobre la barra del rótulo del cuadro
RIGHT_NOTE: Final = TextStyle(size=SMALL_SIZE, anchor="end", color=MUTE)


class Entrance(NamedTuple):
    """Puntos de la entrada de la vivienda: salida del IGA, pie del fusible y altura de la sonda."""

    out: Point
    fuse_bottom: float
    sensor_y: float


def pv_array(c: Canvas, x: float, y: float, label: str = "") -> Point:
    """Campo de paneles colgado de (x, y): un módulo con sus células; devuelve (x, y)."""
    left, top = x - PANEL_W / 2, y + s.LEAD
    c.line([(x, y), (x, top)])
    c.rect(left, top, PANEL_W, PANEL_H, radius=1)
    for col in range(1, PANEL_COLS):
        xx = left + PANEL_W * col / PANEL_COLS
        c.line([(xx, top), (xx, top + PANEL_H)], color=MUTE, width=THIN)
    for row in range(1, PANEL_ROWS):
        yy = top + PANEL_H * row / PANEL_ROWS
        c.line([(left, yy), (left + PANEL_W, yy)], color=MUTE, width=THIN)
    g.side_label(c, x + PANEL_W / 2 + g.LABEL_GAP, top + PANEL_H / 2, label)
    return (x, y)


def battery(c: Canvas, x: float, y: float, label: str = "") -> Point:
    """Batería colgada de (x, y): pares de placa larga (+) y corta; devuelve (x, y)."""
    yy = y + s.LEAD
    c.line([(x, y), (x, yy)])
    for _ in range(CELLS):
        c.line([(x - CELL_LONG / 2, yy), (x + CELL_LONG / 2, yy)])
        c.line([(x - CELL_SHORT / 2, yy + CELL_GAP), (x + CELL_SHORT / 2, yy + CELL_GAP)],
               width=PLATE_WIDTH)
        yy += 2 * CELL_GAP
    c.text(x + CELL_LONG / 2 + PLUS_GAP, y + s.LEAD - 2, "+", g.NOTE)
    g.side_label(c, x + CELL_LONG / 2 + g.LABEL_GAP + 6, y + s.LEAD + CELLS * CELL_GAP, label)
    return (x, y)


def ev_station(c: Canvas, x: float, y: float, label: str = "", inner: str = "SAVE") -> Point:
    """Punto de recarga colgado de (x, y): caja con su rótulo; devuelve el punto de abajo."""
    top = y + s.LEAD
    c.line([(x, y), (x, top)])
    c.rect(x - STATION_W / 2, top, STATION_W, STATION_H, radius=3, tone=Tone(BG, INK))
    c.text(x, top + STATION_H / 2, inner, g.CENTERED)
    g.side_label(c, x + STATION_W / 2 + g.LABEL_GAP, top + STATION_H / 2, label)
    return (x, top + STATION_H)


def current_sensor(c: Canvas, x: float, y: float, label: str = "", *, right: bool = True) -> Point:
    """Sonda de corriente (transformador de medida) abrazando el cable vertical en (x, y)."""
    s.ct_ring(c, x, y)
    if label:
        dx = s.CT_RADIUS + g.LABEL_GAP / 2
        c.text(x + dx if right else x - dx, y, label, g.NOTE if right else RIGHT_NOTE)
    return (x + (s.CT_RADIUS if right else -s.CT_RADIUS), y)


def service_entrance(
    c: Canvas, x: float, y: float, *, meter: str, di: str, iga: str,
    sensor: str = "", sensor_left: bool = False, fuse_rating: int = CPM_FUSE,
) -> Entrance:
    """De la red de BT al cuadro: red, CPM con fusible y contador, DI e IGA.

    `y` es el borde de abajo del cuadro de la red exterior. Si se da `sensor`, dibuja la sonda en
    la DI, a la salida del contador.
    """
    g.grid(c, x, y, "red de BT")
    fuse_out = s.fuse(c, x, y, f"CPM: fusibles {fuse_rating} A")
    p = s.meter(c, x, fuse_out[1], meter)
    end = p[1] + 2 * FEED
    c.line([p, (x, end)])
    g.side_label(c, x + g.LABEL_GAP, p[1] + FEED * DI_LABEL_AT, di)
    sensor_y = p[1] + FEED * SENSOR_AT
    if sensor:
        current_sensor(c, x, sensor_y, sensor, right=not sensor_left)
    return Entrance(s.breaker(c, x, end, iga), fuse_out[1], sensor_y)


def house_panel(c: Canvas, bus_y: float, branch_xs: Sequence[float], note_x: float) -> None:
    """Los dos diferenciales del cuadro de la vivienda colgados de la barra, con sus circuitos."""
    for k, (x, group) in enumerate(zip(branch_xs, rcd_groups(), strict=True)):
        p = s.rcd(c, x, bus_y, f"ID{k + 1} {HOUSE_IGA} A {RCD_SENSITIVITY_MA} mA")
        c.line([p, (x, p[1] + BRANCH_STUB)])
        c.text(x, p[1] + BRANCH_TEXT, f"{group[0].name} a {group[-1].name}", g.CENTERED)
    c.text(note_x, bus_y - PANEL_NOTE_RISE, "cuadro general de mando y protección", g.NOTE)


def fill_between(
    c: Canvas, ax: Plot, xs: Sequence[float],
    lower: Callable[[float], float], upper: Callable[[float], float], tone: Tone,
) -> None:
    """Polígono entre dos curvas y = lower(x) e y = upper(x) donde upper > lower."""
    top = [(x, max(upper(x), lower(x))) for x in xs]
    fill_area(c, ax, top, [(x, lower(x)) for x in xs], fill=tone.fill)


__all__ = [
    "CELLS", "CELL_GAP", "FEED", "PANEL_H", "STATION_H", "Entrance", "battery",
    "current_sensor", "ev_station", "fill_between", "house_panel", "pv_array",
    "service_entrance",
]
