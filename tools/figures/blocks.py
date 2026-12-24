"""Diagramas de bloques: cajas con título y detalle, grupos, buses y flechas con etiqueta."""

from collections.abc import Sequence
from dataclasses import dataclass

from figures.style import (
    BLUE,
    FONT_SIZE,
    INK,
    MUTE,
    PAD,
    PLAIN,
    SMALL_SIZE,
    STROKE,
    Tone,
)
from figures.svg import Canvas, Point, TextStyle

LINE_GAP = 4
BUS_THICKNESS = 12


@dataclass(frozen=True)
class Box:
    """Rectángulo ya dibujado; sus métodos dan puntos del borde para unir flechas."""

    x: float
    y: float
    w: float
    h: float

    def top(self, t: float = 0.5) -> Point:
        return (self.x + self.w * t, self.y)

    def bottom(self, t: float = 0.5) -> Point:
        return (self.x + self.w * t, self.y + self.h)

    def left(self, t: float = 0.5) -> Point:
        return (self.x, self.y + self.h * t)

    def right(self, t: float = 0.5) -> Point:
        return (self.x + self.w, self.y + self.h * t)

    @property
    def center(self) -> Point:
        return (self.x + self.w / 2, self.y + self.h / 2)


class BlockDiagram:
    """Lienzo con piezas de diagrama de bloques. Las coordenadas son píxeles a tamaño real."""

    def __init__(self, width: float, height: float) -> None:
        self.canvas = Canvas(width, height)

    def box(
        self, x: float, y: float, w: float, h: float, title: str,
        lines: Sequence[str] = (), *, tone: Tone = PLAIN, mono: bool = False,
    ) -> Box:
        """Caja con un título en negrita y, debajo, líneas de detalle más pequeñas."""
        self.canvas.rect(x, y, w, h, tone=tone)
        heights = [FONT_SIZE] + [SMALL_SIZE] * len(lines)
        total = sum(heights) + LINE_GAP * len(lines)
        cursor = y + (h - total) / 2
        style = TextStyle(weight="600", color=tone.text, mono=mono)
        self.canvas.text(x + w / 2, cursor + FONT_SIZE / 2, title, style)
        cursor += FONT_SIZE + LINE_GAP
        detail = TextStyle(size=SMALL_SIZE, color=MUTE)
        for line in lines:
            self.canvas.text(x + w / 2, cursor + SMALL_SIZE / 2, line, detail)
            cursor += SMALL_SIZE + LINE_GAP
        return Box(x, y, w, h)

    def group(self, x: float, y: float, w: float, h: float, label: str, *, tone: Tone) -> Box:
        """Contenedor de otras cajas, con su nombre arriba a la izquierda."""
        self.canvas.rect(x, y, w, h, tone=tone, radius=10, width=STROKE + 0.5)
        style = TextStyle(anchor="start", weight="700", color=tone.stroke)
        self.canvas.text(x + PAD, y + PAD + FONT_SIZE / 2, label, style)
        return Box(x, y, w, h)

    def bus(self, x1: float, x2: float, y: float, label: str = "", *, color: str = BLUE) -> Box:
        """Barra gruesa horizontal (un bus); la etiqueta va a su derecha."""
        top = y - BUS_THICKNESS / 2
        self.canvas.rect(x1, top, x2 - x1, BUS_THICKNESS, tone=Tone(color, color), radius=3)
        if label:
            style = TextStyle(anchor="start", color=MUTE, size=SMALL_SIZE)
            self.canvas.text(x2 + PAD, y, label, style)
        return Box(x1, top, x2 - x1, BUS_THICKNESS)

    def arrow(
        self, *points: Point, both: bool = False, color: str = INK, dashed: bool = False,
    ) -> None:
        self.canvas.arrow(points, color=color, start=both, dashed=dashed)

    def line(self, *points: Point, color: str = INK, width: float = STROKE) -> None:
        self.canvas.line(points, color=color, width=width)

    def label(
        self, x: float, y: float, text: str, *,
        anchor: str = "middle", color: str = MUTE, size: float = SMALL_SIZE,
        mono: bool = False, weight: str = "normal",
    ) -> None:
        style = TextStyle(size=size, anchor=anchor, color=color, mono=mono, weight=weight)
        self.canvas.text(x, y, text, style)

    def svg(self) -> str:
        return self.canvas.render()
