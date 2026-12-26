"""Piezas para las figuras del diagnóstico (parte III de *Fiabilidad y reparación*).

- `decision`: el rombo de una pregunta en un diagrama de flujo, sobre un `svg.Canvas`.
- `Mark` y `marked_board`: una placa de KiCad (o una ventana de ella), leída del `.kicad_pcb`
  versionado con `kicad_view`, con puntos de medida numerados y su leyenda debajo.
- Firmas V-I de un trazador de curvas (una senoidal a través de una resistencia en serie):
  `static_signature` para lo que solo depende de la tensión (resistencias, diodos, aperturas) y
  `capacitor_signature` para un condensador, cuya firma es una elipse.
"""

import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

from figures import kicad_view
from figures.style import BG, BLUE, FONT_SIZE, INK, MUTE, PLAIN, SMALL_SIZE, Tone
from figures.svg import Canvas, Point, TextStyle

THERMAL_VOLTAGE = 0.02585   # V: kT/q a 27 °C, la temperatura por defecto de SPICE
MAX_EXPONENT = 200.0        # recorte del exponente de exp(): evita OverflowError lejos del codo
MARK_RADIUS = 9.0
LEGEND_LINE = 20.0
BISECTION_STEPS = 80

type Element = Callable[[float], float]


def decision(
    c: Canvas, cx: float, cy: float, w: float, h: float, lines: Sequence[str],
    *, tone: Tone = PLAIN,
) -> tuple[Point, Point, Point, Point]:
    """Rombo centrado en (cx, cy) con su texto; devuelve los vértices: arriba, dcha., abajo, izq."""
    top, bottom = (cx, cy - h / 2), (cx, cy + h / 2)
    right, left = (cx + w / 2, cy), (cx - w / 2, cy)
    c.polygon([top, right, bottom, left], fill=tone.fill, stroke=tone.stroke)
    style = TextStyle(size=SMALL_SIZE, color=tone.text)
    first = cy - (len(lines) - 1) * (SMALL_SIZE + 2) / 2
    for k, line in enumerate(lines):
        c.text(cx, first + k * (SMALL_SIZE + 2), line, style)
    return top, right, bottom, left


@dataclass(frozen=True)
class Mark:
    """Punto de medida: etiqueta corta, posición en mm de la placa y explicación para la leyenda."""

    label: str
    x: float
    y: float
    note: str


@dataclass(frozen=True)
class Window:
    """Ventana de la placa en mm (izquierda, arriba, derecha, abajo) y escala en px por mm."""

    left: float
    top: float
    right: float
    bottom: float
    scale: float = 12.0


def legend_height(marks: Sequence[Mark]) -> float:
    return LEGEND_LINE * len(marks) + 8 if marks else 0.0


def marked_board(
    path: Path, window: Window, marks: Sequence[Mark], *,
    layers: tuple[str, ...] = ("B.Cu", "F.Cu"), margin: float = 12.0,
) -> str:
    """SVG de la ventana de la placa con un círculo numerado en cada punto y la leyenda debajo."""
    board = kicad_view.load(path)
    frame = kicad_view.Frame(window.left, window.top, window.scale, margin)
    width = frame.d(window.right - window.left) + 2 * margin
    height = frame.d(window.bottom - window.top) + 2 * margin
    c = Canvas(width, height + legend_height(marks))
    view = kicad_view.View(layers=layers, scale=window.scale, margin=margin)
    kicad_view.draw(c, board, frame, view)
    label_style = TextStyle(size=SMALL_SIZE, weight="700", color=BLUE)
    note_style = TextStyle(size=SMALL_SIZE, anchor="start", color=INK)
    for k, mark in enumerate(marks):
        px, py = frame.p(mark.x, mark.y)
        c.circle(px, py, MARK_RADIUS, fill=BG, stroke=BLUE)
        c.text(px, py, mark.label, label_style)
        ly = height + 4 + LEGEND_LINE * (k + 0.5)
        c.circle(margin + MARK_RADIUS, ly, MARK_RADIUS, fill=BG, stroke=BLUE)
        c.text(margin + MARK_RADIUS, ly, mark.label, label_style)
        c.text(margin + 2 * MARK_RADIUS + 8, ly, mark.note, note_style)
    return c.render()


# --- Firmas V-I ----------------------------------------------------------------------------


def resistor(r: float) -> Element:
    return lambda v: v / r


def open_circuit() -> Element:
    return lambda _v: 0.0


def diode(i_s: float, n: float, *, bv: float | None = None, i_bv: float = 1e-3,
          n_bv: float = 1.0) -> Element:
    """Shockley en directa y, si hay `bv`, una ruptura exponencial en inversa a partir de -bv."""
    def current(v: float) -> float:
        forward = i_s * (math.exp(min(v / (n * THERMAL_VOLTAGE), MAX_EXPONENT)) - 1)
        if bv is None:
            return forward
        breakdown = (-v - bv) / (n_bv * THERMAL_VOLTAGE)
        return forward - i_bv * math.exp(min(breakdown, MAX_EXPONENT))
    return current


def parallel(*elements: Element) -> Element:
    return lambda v: sum(e(v) for e in elements)


def solve_dut(element: Element, v_source: float, r_series: float) -> float:
    """Tensión del componente con la fuente v_source en serie con r_series (bisección).

    La corriente de todo lo que se trata aquí crece con la tensión, así que la ecuación
    (v_source - v) / r_series = i(v) tiene una sola solución entre 0 y v_source.
    """
    lo, hi = min(0.0, v_source), max(0.0, v_source)
    for _ in range(BISECTION_STEPS):
        mid = (lo + hi) / 2
        if (v_source - mid) / r_series > element(mid):
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def static_signature(
    element: Element, v_peak: float, r_series: float, steps: int = 200,
) -> list[tuple[float, float]]:
    """Puntos (tensión, corriente) del componente durante un periodo de la senoidal."""
    points = []
    for k in range(steps + 1):
        vs = v_peak * math.sin(2 * math.pi * k / steps)
        v = solve_dut(element, vs, r_series)
        points.append((v, (vs - v) / r_series))
    return points


def capacitor_signature(
    c: float, f: float, v_peak: float, r_series: float, steps: int = 200,
) -> list[tuple[float, float]]:
    """Elipse (tensión, corriente) de un condensador en régimen senoidal."""
    z_c = 1 / (2j * math.pi * f * c)
    i_phasor = v_peak / (r_series + z_c)
    v_phasor = i_phasor * z_c
    points = []
    for k in range(steps + 1):
        rot = complex(math.cos(2 * math.pi * k / steps), math.sin(2 * math.pi * k / steps))
        points.append(((v_phasor * rot).imag, (i_phasor * rot).imag))
    return points


def caption(c: Canvas, x: float, y: float, text: str) -> None:
    """Título pequeño de una viñeta de una figura con varias gráficas."""
    c.text(x, y, text, TextStyle(size=FONT_SIZE, anchor="start", weight="600", color=MUTE))


__all__ = [
    "Mark", "Window", "capacitor_signature", "caption", "decision", "diode", "legend_height",
    "marked_board", "open_circuit", "parallel", "resistor", "solve_dut", "static_signature",
]
