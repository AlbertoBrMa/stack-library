"""Lienzo SVG mínimo, sin dependencias, para las figuras dibujadas a mano."""

import math
from collections.abc import Sequence
from dataclasses import dataclass, field
from xml.sax.saxutils import escape, quoteattr

from figures.style import (
    ARROW_HALF_WIDTH,
    ARROW_LENGTH,
    BG,
    FONT_SIZE,
    INK,
    MONO,
    PLAIN,
    RADIUS,
    SANS_FALLBACK,
    STROKE,
    Tone,
)

type Point = tuple[float, float]


def num(value: float) -> str:
    """Número corto para el SVG: dos decimales como mucho y sin ceros de sobra."""
    text = f"{value:.2f}".rstrip("0").rstrip(".")
    return "0" if text == "-0" else text


def points_attr(points: Sequence[Point]) -> str:
    return " ".join(f"{num(x)},{num(y)}" for x, y in points)


def arrow_head(tip: Point, origin: Point) -> list[Point]:
    """Triángulo de una punta de flecha que llega a `tip` viniendo desde `origin`."""
    dx, dy = tip[0] - origin[0], tip[1] - origin[1]
    length = math.hypot(dx, dy) or 1.0
    ux, uy = dx / length, dy / length
    base = (tip[0] - ux * ARROW_LENGTH, tip[1] - uy * ARROW_LENGTH)
    return [
        tip,
        (base[0] - uy * ARROW_HALF_WIDTH, base[1] + ux * ARROW_HALF_WIDTH),
        (base[0] + uy * ARROW_HALF_WIDTH, base[1] - ux * ARROW_HALF_WIDTH),
    ]


def shorten(tip: Point, origin: Point, by: float) -> Point:
    """El punto de `origin` a `tip` que se queda a `by` de la punta (para que la línea no asome)."""
    dx, dy = tip[0] - origin[0], tip[1] - origin[1]
    length = math.hypot(dx, dy) or 1.0
    return (tip[0] - dx / length * by, tip[1] - dy / length * by)


@dataclass(frozen=True)
class TextStyle:
    size: float = FONT_SIZE
    anchor: str = "middle"
    weight: str = "normal"
    color: str = INK
    mono: bool = False
    italic: bool = False


@dataclass
class Canvas:
    width: float
    height: float
    parts: list[str] = field(default_factory=list)

    def rect(
        self, x: float, y: float, w: float, h: float, *,
        tone: Tone = PLAIN, radius: float = RADIUS, dashed: bool = False, width: float = STROKE,
    ) -> None:
        dash = ' stroke-dasharray="5 4"' if dashed else ""
        self.parts.append(
            f'<rect x="{num(x)}" y="{num(y)}" width="{num(w)}" height="{num(h)}" rx="{num(radius)}"'
            f' fill="{tone.fill}" stroke="{tone.stroke}" stroke-width="{num(width)}"{dash}/>'
        )

    def backdrop(self, x: float, y: float, w: float, h: float, *, radius: float) -> None:
        """Recuadro del color del fondo, sin borde: tapa las líneas que cruzan un texto."""
        self.rect(x, y, w, h, tone=Tone(BG, BG), radius=radius, width=0)

    def line(
        self, points: Sequence[Point], *,
        color: str = INK, width: float = STROKE, dashed: bool = False,
    ) -> None:
        dash = ' stroke-dasharray="5 4"' if dashed else ""
        self.parts.append(
            f'<polyline points="{points_attr(points)}" fill="none" stroke="{color}"'
            f' stroke-width="{num(width)}" stroke-linejoin="round" stroke-linecap="round"{dash}/>'
        )

    def polygon(
        self, points: Sequence[Point], *, fill: str, stroke: str = "none",
        opacity: float | None = None,
    ) -> None:
        """Polígono cerrado; con `opacity`, el relleno es translúcido (deja ver lo de debajo)."""
        alpha = "" if opacity is None else f' fill-opacity="{num(opacity)}"'
        self.parts.append(
            f'<polygon points="{points_attr(points)}" fill="{fill}"{alpha} stroke="{stroke}"'
            ' stroke-linejoin="round"/>'
        )

    def arrow(
        self, points: Sequence[Point], *,
        color: str = INK, width: float = STROKE, start: bool = False, dashed: bool = False,
    ) -> None:
        """Línea quebrada con punta al final (y al principio si `start`)."""
        body = list(points)
        body[-1] = shorten(points[-1], points[-2], ARROW_LENGTH - 1)
        if start:
            body[0] = shorten(points[0], points[1], ARROW_LENGTH - 1)
            self.polygon(arrow_head(points[0], points[1]), fill=color)
        self.line(body, color=color, width=width, dashed=dashed)
        self.polygon(arrow_head(points[-1], points[-2]), fill=color)

    def path(self, d: str, *, fill: str = "none", stroke: str = INK, width: float = STROKE) -> None:
        self.parts.append(
            f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{num(width)}"'
            ' stroke-linejoin="round"/>'
        )

    def circle(self, cx: float, cy: float, r: float, *, fill: str, stroke: str = "none") -> None:
        self.parts.append(
            f'<circle cx="{num(cx)}" cy="{num(cy)}" r="{num(r)}" fill="{fill}" stroke="{stroke}"'
            f' stroke-width="{num(STROKE)}"/>'
        )

    def dots(self, points: Sequence[Point], r: float, *, color: str) -> None:
        """Puntos llenos de radio r en un solo `<path>`: un subtrazo de longitud cero por punto.

        Con extremos redondos, cada subtrazo se pinta como un círculo de diámetro igual al grosor
        de línea; una nube de miles de puntos ocupa así unos 16 bytes por punto, no 100.
        """
        if not points:
            return
        d = "".join(f"M{num(x)} {num(y)}h0" for x, y in points)
        self.parts.append(
            f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{num(2 * r)}"'
            ' stroke-linecap="round"/>'
        )

    def ellipse(
        self, cx: float, cy: float, rx: float, ry: float, *, fill: str, stroke: str = "none",
    ) -> None:
        self.parts.append(
            f'<ellipse cx="{num(cx)}" cy="{num(cy)}" rx="{num(rx)}" ry="{num(ry)}" fill="{fill}"'
            f' stroke="{stroke}" stroke-width="{num(STROKE)}"/>'
        )

    def text(
        self, x: float, y: float, content: str, style: TextStyle | None = None, *,
        rotate: float = 0,
    ) -> None:
        """Texto centrado en vertical en `y`; `rotate` lo gira esos grados alrededor de (x, y).

        El ángulo es el de SVG: positivo en el sentido de las agujas del reloj (-90 se lee de
        abajo arriba).
        """
        s = style or TextStyle()
        attrs = [
            f'x="{num(x)}"', f'y="{num(y)}"', f'font-size="{num(s.size)}"',
            f'text-anchor="{s.anchor}"', 'dominant-baseline="central"', f'fill="{s.color}"',
        ]
        if s.weight != "normal":
            attrs.append(f'font-weight="{s.weight}"')
        if s.mono:
            attrs.append(f"font-family={quoteattr(MONO)}")
        if s.italic:
            attrs.append('font-style="italic"')
        element = f"<text {' '.join(attrs)}>{escape(content)}</text>"
        if rotate:
            turn = f'<g transform="rotate({num(rotate)} {num(x)} {num(y)})">'
            self.parts += [turn, element, "</g>"]
        else:
            self.parts.append(element)

    def render(self) -> str:
        head = (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {num(self.width)} '
            f'{num(self.height)}" width="{num(self.width)}" height="{num(self.height)}"'
            f' font-family="{SANS_FALLBACK}" font-size="{FONT_SIZE}">'
        )
        return "\n".join([head, *self.parts, "</svg>"]) + "\n"
