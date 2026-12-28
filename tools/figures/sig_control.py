"""Lazos de control en bloques, para las figuras.

`summer` dibuja el círculo de un sumador con el signo de cada entrada (`summer_body`, solo el
círculo y su símbolo, para quien pone los signos a su manera). `feedback_loop` dibuja el
lazo completo de los capítulos de control: consigna, sumador, controlador, planta, una
perturbación que se suma a la salida de la planta (opcional) y el sensor en la rama de vuelta.
La planta térmica simulada y su PID están en `sig_plants`.
"""

from collections.abc import Sequence
from dataclasses import dataclass, field

from figures.blocks import BlockDiagram, Box
from figures.style import BG, FONT_SIZE, INK, PLAIN, Tone
from figures.svg import Canvas, Point, TextStyle

SUMMER_RADIUS = 14
SIGMA = "\N{GREEK CAPITAL LETTER SIGMA}"
BOX_H = 58
ROW_Y = 96
SIDE = {"left": (-1, 0), "right": (1, 0), "top": (0, -1), "bottom": (0, 1)}


@dataclass(frozen=True)
class Stage:
    """Un bloque del lazo: título, líneas de detalle y tono."""

    title: str
    lines: Sequence[str] = field(default_factory=tuple)
    tone: Tone = PLAIN


def summer_body(c: Canvas, center: Point, symbol: str = SIGMA) -> None:
    """Círculo del sumador con su símbolo en el centro (Σ, o + en otros libros), sin los signos."""
    x, y = center
    c.circle(x, y, SUMMER_RADIUS, fill=BG, stroke=INK)
    c.text(x, y, symbol, TextStyle(size=FONT_SIZE, color=INK))


def summer(d: BlockDiagram, x: float, y: float, signs: dict[str, str]) -> None:
    """Sumador centrado en (x, y); `signs` da el signo de la entrada de cada lado."""
    summer_body(d.canvas, (x, y))
    for side, sign in signs.items():
        dx, dy = SIDE[side]
        # El signo va junto a la entrada, desplazado hacia la esquina para no tapar la flecha.
        sx = x + dx * 22 + (dy != 0) * 12
        sy = y + dy * 22 + (dx != 0) * -12
        text = "\N{MINUS SIGN}" if sign == "-" else "+"
        d.label(sx, sy, text, size=FONT_SIZE, color=INK)


def summer_point(x: float, y: float, side: str) -> Point:
    """Punto del borde del sumador en el lado dado."""
    dx, dy = SIDE[side]
    return (x + dx * SUMMER_RADIUS, y + dy * SUMMER_RADIUS)


@dataclass(frozen=True)
class LoopLabels:
    """Nombres de las señales del lazo: consigna, error, mando, salida y perturbación."""

    ref: str = "r"
    error: str = "e"
    command: str = "u"
    output: str = "y"
    disturbance: str = "d"
    measured: str = "y medida"


def _stage_box(d: BlockDiagram, x: float, w: float, stage: Stage, y: float = ROW_Y) -> Box:
    return d.box(x, y - BOX_H / 2, w, BOX_H, stage.title, stage.lines, tone=stage.tone)


def feedback_loop(
    controller: Stage,
    plant: Stage,
    sensor: Stage,
    *,
    labels: LoopLabels | None = None,
    disturbance: bool = True,
    width: float = 640,
) -> str:
    """Lazo de realimentación negativa con la perturbación sumada a la salida de la planta."""
    names = labels or LoopLabels()
    d = BlockDiagram(width, 250)
    sx = 70.0
    summer(d, sx, ROW_Y, {"left": "+", "bottom": "-"})
    d.arrow((10, ROW_Y), summer_point(sx, ROW_Y, "left"))
    d.label(6, ROW_Y - 30, names.ref, anchor="start", color=INK)
    box_w = (width - 260) / 2
    ctrl = _stage_box(d, sx + 50, box_w, controller)
    d.arrow(summer_point(sx, ROW_Y, "right"), ctrl.left())
    d.label(sx + 32, ROW_Y - 16, names.error, color=INK)
    plant_x = ctrl.x + box_w + 46
    plant_box = _stage_box(d, plant_x, box_w, plant)
    d.arrow(ctrl.right(), plant_box.left())
    d.label(ctrl.x + box_w + 23, ROW_Y - 16, names.command, color=INK)
    out_x = plant_x + box_w
    if disturbance:
        dx = out_x + 40
        summer(d, dx, ROW_Y, {"left": "+", "top": "+"})
        d.arrow(plant_box.right(), summer_point(dx, ROW_Y, "left"))
        d.arrow((dx, 20), summer_point(dx, ROW_Y, "top"))
        d.label(dx - 10, 18, names.disturbance, anchor="end", color=INK)
        out_x = dx + SUMMER_RADIUS
    d.arrow((out_x, ROW_Y), (width - 6, ROW_Y))
    tap = (out_x + width) / 2
    d.label(width - 8, ROW_Y - 16, names.output, anchor="end", color=INK)
    sensor_y = 200.0
    sens = _stage_box(d, (width - box_w) / 2, box_w, sensor, sensor_y)
    d.canvas.circle(tap, ROW_Y, 3, fill=INK)
    d.arrow((tap, ROW_Y), (tap, sensor_y), sens.right())
    d.arrow(sens.left(), (sx, sensor_y), summer_point(sx, ROW_Y, "bottom"))
    d.label(sx + 10, sensor_y - 16, names.measured, anchor="start", color=INK)
    return d.svg()


__all__ = [
    "SIGMA",
    "SUMMER_RADIUS",
    "LoopLabels",
    "Stage",
    "feedback_loop",
    "summer",
    "summer_body",
    "summer_point",
]
