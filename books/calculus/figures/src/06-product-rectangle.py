"""Capítulo 6: la regla del producto como el área de un rectángulo que crece."""

from figures.style import ACCENT, MUTE, PLAIN, SMALL_SIZE, WARM, Tone
from figures.svg import Canvas, TextStyle

LEFT, BOTTOM = 70.0, 260.0       # px: esquina de abajo a la izquierda del rectángulo f·g
F_PX, G_PX = 330.0, 190.0        # px: los lados f y g
DF_PX, DG_PX = 70.0, 46.0        # px: los incrementos Δf y Δg
NOTE = TextStyle(size=SMALL_SIZE, color=MUTE)


def area(c: Canvas, x: float, y: float, w: float, h: float, label: str, tone: Tone) -> None:
    c.rect(x, y, w, h, tone=tone, radius=0)
    c.text(x + w / 2, y + h / 2, label, TextStyle(color=tone.text))


def draw() -> str:
    c = Canvas(560, 320)
    top = BOTTOM - G_PX
    area(c, LEFT, top, F_PX, G_PX, "f·g (el área de antes)", PLAIN)
    area(c, LEFT + F_PX, top, DF_PX, G_PX, "g·Δf", ACCENT)
    area(c, LEFT, top - DG_PX, F_PX, DG_PX, "f·Δg", ACCENT)
    area(c, LEFT + F_PX, top - DG_PX, DF_PX, DG_PX, "Δf·Δg", WARM)
    c.text(LEFT + F_PX / 2, BOTTOM + 20, "f", NOTE)
    c.text(LEFT + F_PX + DF_PX / 2, BOTTOM + 20, "Δf", NOTE)
    c.text(LEFT - 16, top + G_PX / 2, "g", NOTE)
    c.text(LEFT - 16, top - DG_PX / 2, "Δg", NOTE)
    c.text(LEFT + (F_PX + DF_PX) / 2, BOTTOM + 46,
           "Δ(f·g) = g·Δf + f·Δg + Δf·Δg", TextStyle(color=MUTE))
    return c.render()
