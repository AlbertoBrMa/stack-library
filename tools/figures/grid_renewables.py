"""Piezas de figura de la parte VI de *Sistemas eléctricos de potencia* (la red con renovables).

- `shade`: franja sombreada en una gráfica, para marcar un intervalo (un hueco, las horas de sol).
- `capacitor_bank`: batería de condensadores en un esquema unifilar (dos placas y tierra).
- `reference_feeder`: el alimentador de media tensión de referencia en vertical (red de 132 kV,
  transformador, barra B0 y los seis nudos con sus cargas), con extras opcionales en cada nudo.

El modelo eléctrico del alimentador (el flujo de cargas) está en `grid_model_feeder`.
"""

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Final

from figures import grid_oneline as g
from figures.grid_model_feeder import BASE_KV, GRID_KV, NODES, TRAFO_MVA
from figures.plot_axes import Plot
from figures.style import BLUE, BLUE_BG, INK, MUTE, SMALL_SIZE, YEL_BG, Tone
from figures.svg import Canvas, Point, TextStyle

PLATE_HALF: Final = 12.0      # semiancho de una placa del condensador
PLATE_GAP: Final = 7.0
PLATE_WIDTH: Final = 2.5      # grosor de las placas
PLATE_LABEL_GAP: Final = 6.0  # px entre las placas y el rótulo
LEAD: Final = 14.0            # cable entre la barra y la primera placa
BUS_HALF: Final = 40.0        # semiancho de las barras de los nudos
NODE_STEP: Final = 58.0       # separación vertical entre nudos
GRID_DROP: Final = 30.0       # del borde de arriba a la conexión de la red de 132 kV
STUB: Final = 12.0            # cable corto entre dos símbolos seguidos
TRAFO_TO_B0: Final = 24.0
ATTACH: Final = 12.0          # distancia del extremo de la barra a la carga y a los extras
NOTE_DROP: Final = 14.0       # px bajo la barra de la nota de un nudo
PV_DROP: Final = 8.0          # cable de la barra al inversor
PV_LABEL_GAP: Final = 5.0     # px entre el inversor y su rótulo
SHADE_LABEL_Y: Final = 12.0   # px bajo el techo de la gráfica del rótulo de una franja
RIGHT_LABEL: Final = TextStyle(size=SMALL_SIZE, anchor="end", color=INK)
NOTE: Final = TextStyle(size=SMALL_SIZE, anchor="start", color=MUTE)

# Un extra se dibuja colgado de la barra de un nudo: recibe el lienzo y el punto de la barra
# donde se engancha, a la izquierda del nudo.
Extra = Callable[[Canvas, Point], None]


class ShadeRangeError(ValueError):
    def __init__(self, x0: float, x1: float) -> None:
        super().__init__(f"franja vacía o al revés: {x0} → {x1}")


def shade(
    c: Canvas, ax: Plot, x0: float, x1: float, label: str = "", *, warm: bool = False,
) -> None:
    """Franja vertical entre x0 y x1 (unidades de los datos), de arriba abajo de la gráfica."""
    if x1 <= x0:
        raise ShadeRangeError(x0, x1)
    left, right = ax.x(x0), ax.x(x1)
    fill = YEL_BG if warm else BLUE_BG
    c.rect(left, ax.top, right - left, ax.height, tone=Tone(fill, fill), radius=0, width=0)
    if label:
        c.text((left + right) / 2, ax.top + SHADE_LABEL_Y, label,
               TextStyle(size=SMALL_SIZE, color=MUTE))


def capacitor_bank(c: Canvas, x: float, y: float, label: str = "") -> None:
    """Batería de condensadores colgada de (x, y): cable, dos placas y tierra."""
    top = y + LEAD
    c.line([(x, y), (x, top)])
    for plate in (top, top + PLATE_GAP):
        c.line([(x - PLATE_HALF, plate), (x + PLATE_HALF, plate)], width=PLATE_WIDTH)
    earth = top + PLATE_GAP + LEAD
    c.line([(x, top + PLATE_GAP), (x, earth)])
    g.ground(c, x, earth)
    if label:
        c.text(x + PLATE_HALF + PLATE_LABEL_GAP, top + PLATE_GAP / 2, label, NOTE)


@dataclass
class Feeder:
    """Posiciones del alimentador dibujado: `buses[k]` es el centro de la barra Bk."""

    x: float
    buses: dict[int, Point] = field(default_factory=dict)


def _head(c: Canvas, x: float, top: float) -> float:
    """Red de 132 kV y transformador; devuelve la y de la barra B0."""
    grid_y = top + GRID_DROP
    g.grid(c, x, grid_y, f"red de {GRID_KV:g} kV")
    c.line([(x, grid_y), (x, grid_y + STUB)])
    bottom = g.transformer(c, x, grid_y + STUB, f"{GRID_KV:g}/{BASE_KV:g} kV, {TRAFO_MVA:g} MVA")
    y0 = bottom[1] + TRAFO_TO_B0
    c.line([(x, bottom[1]), (x, y0)])
    return y0


def reference_feeder(
    c: Canvas, x: float, top: float, *,
    extras: dict[int, Extra] | None = None,
    notes: dict[int, str] | None = None,
    accent: frozenset[int] = frozenset(),
) -> Feeder:
    """Red de 132 kV, transformador 132/20 kV y la barra B0, con los nudos B1 a B6 debajo.

    Cada nudo lleva su carga a la derecha; `extras` cuelga algo más a la izquierda (la
    fotovoltaica, un condensador) y `notes` escribe un texto a la derecha de la carga.
    """
    extras = extras or {}
    notes = notes or {}
    feeder = Feeder(x)
    y0 = _head(c, x, top)
    for k in range(NODES):
        y = y0 + k * NODE_STEP
        if k:
            c.line([(x, y - NODE_STEP), (x, y)], color=BLUE if k in accent else INK)
        g.bus(c, x - BUS_HALF, x + BUS_HALF, y, accent=k in accent)
        c.text(x - BUS_HALF - g.LABEL_GAP, y, f"B{k}", RIGHT_LABEL)
        if k:
            g.load(c, x + BUS_HALF - ATTACH, y)
        if k in extras:
            extras[k](c, (x - BUS_HALF + ATTACH, y))
        if k in notes:
            c.text(x + BUS_HALF + ATTACH, y + NOTE_DROP, notes[k], NOTE)
        feeder.buses[k] = (x, y)
    return feeder


def pv_extra(label: str) -> Extra:
    """Extra de nudo: un inversor fotovoltaico colgado de la barra, con su rótulo."""

    def draw(c: Canvas, at: Point) -> None:
        x, y = at
        c.line([(x, y), (x, y + PV_DROP)])
        g.inverter(c, x, y + PV_DROP)
        c.text(x - g.INVERTER_SIDE / 2 - PV_LABEL_GAP, y + PV_DROP + g.INVERTER_SIDE / 2,
               label, TextStyle(size=SMALL_SIZE, anchor="end", color=BLUE))

    return draw


def capacitor_extra(label: str) -> Extra:
    """Extra de nudo: una batería de condensadores con su rótulo."""

    def draw(c: Canvas, at: Point) -> None:
        x, y = at
        capacitor_bank(c, x, y)
        c.text(x - PLATE_HALF - PLATE_LABEL_GAP, y + LEAD + PLATE_GAP / 2, label,
               TextStyle(size=SMALL_SIZE, anchor="end", color=INK))

    return draw


__all__ = [
    "NODE_STEP", "Extra", "Feeder", "ShadeRangeError", "capacitor_bank", "capacitor_extra",
    "pv_extra", "reference_feeder", "shade",
]
