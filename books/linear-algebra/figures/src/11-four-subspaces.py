"""Capítulo 11: los cuatro subespacios de una matriz de m por n y rango r."""

from typing import Final

from figures.style import ACCENT, BLUE, MUTE, MUTED, SMALL_SIZE, Tone
from figures.svg import Canvas, TextStyle

BOX_W: Final = 190
BOX_H: Final = 78
LEFT_X: Final = 34
RIGHT_X: Final = 420
TOP_Y: Final = 50
GAP: Final = 6
CORNER: Final = 12
TITLE_STYLE: Final = TextStyle(weight="bold")
NOTE: Final = "cada pareja es perpendicular y sus dimensiones suman n (izquierda) o m (derecha)"
NOTE_STYLE: Final = TextStyle(size=SMALL_SIZE, color=MUTE)


def _box(c: Canvas, x: float, y: float, lines: tuple[str, str], tone: Tone) -> None:
    c.rect(x, y, BOX_W, BOX_H, tone=tone)
    c.text(x + BOX_W / 2, y + BOX_H / 2 - 10, lines[0], TextStyle(color=tone.text))
    c.text(x + BOX_W / 2, y + BOX_H / 2 + 12, lines[1], TextStyle(color=tone.text))


def _perpendicular(c: Canvas, x: float, y: float) -> None:
    """Símbolo ⟂ a la izquierda de la junta entre las dos cajas de un lado."""
    c.text(x - CORNER, y, "⟂", TextStyle(color=MUTE))


def _side(c: Canvas, x: float, space: str, upper: tuple[str, str], lower: tuple[str, str]) -> None:
    c.text(x + BOX_W / 2, TOP_Y - 24, space, TITLE_STYLE)
    _box(c, x, TOP_Y, upper, ACCENT)
    _box(c, x, TOP_Y + BOX_H + GAP, lower, MUTED)
    _perpendicular(c, x, TOP_Y + BOX_H + GAP / 2)


def draw() -> str:
    c = Canvas(640, 262)
    _side(c, LEFT_X, "Rⁿ  (las x)", ("espacio fila C(Aᵀ)", "dimensión r"),
          ("espacio nulo N(A)", "dimensión n \N{MINUS SIGN} r"))
    _side(c, RIGHT_X, "Rᵐ  (los b)", ("espacio columna C(A)", "dimensión r"),
          ("nulo por la izquierda N(Aᵀ)", "dimensión m \N{MINUS SIGN} r"))
    mid_top = TOP_Y + BOX_H / 2
    c.arrow([(LEFT_X + BOX_W + 8, mid_top), (RIGHT_X - 8, mid_top)], color=BLUE)
    c.text((LEFT_X + BOX_W + RIGHT_X) / 2, mid_top - 14, "A·x", TextStyle(color=BLUE))
    zero_y = TOP_Y + BOX_H + GAP
    zero_x = RIGHT_X - 30
    low_mid = TOP_Y + BOX_H * 1.5 + GAP
    c.arrow([(LEFT_X + BOX_W + 8, low_mid), (zero_x - 6, zero_y + 2)], color=MUTE)
    c.circle(zero_x, zero_y, 3.5, fill=MUTE)
    c.text(zero_x, zero_y - 14, "0", TextStyle(color=MUTE))
    c.text(320, 244, NOTE, NOTE_STYLE)
    return c.render()
