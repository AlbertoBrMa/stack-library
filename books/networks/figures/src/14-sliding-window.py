"""Capítulo 14: la ventana deslizante del emisor sobre el flujo de bytes."""

from figures.style import ACCENT, MUTE, MUTED, PLAIN, SMALL_SIZE, THIN, WARM, Tone
from figures.svg import Canvas, TextStyle

LEFT, CELL, CELLS_PER_REGION = 30, 20, 7
STRIP_Y, STRIP_H = 70, 30
REGIONS: list[tuple[str, Tone, bool]] = [
    ("confirmados", MUTED, False),
    ("enviados, sin ACK", ACCENT, False),
    ("se pueden enviar", WARM, False),
    ("no aún", PLAIN, True),
]
POINTERS = ("último ACK", "siguiente", "ACK + ventana")


def x_at(region: int) -> float:
    return LEFT + region * CELLS_PER_REGION * CELL


def draw() -> str:
    canvas = Canvas(x_at(len(REGIONS)) + LEFT, 160)
    small = TextStyle(size=SMALL_SIZE, color=MUTE)
    for i, (name, tone, dashed) in enumerate(REGIONS):
        x = x_at(i)
        canvas.rect(x, STRIP_Y, CELLS_PER_REGION * CELL, STRIP_H, tone=tone, radius=0,
                    dashed=dashed)
        for cell in range(1, CELLS_PER_REGION):
            tick_x = x + cell * CELL
            canvas.line([(tick_x, STRIP_Y), (tick_x, STRIP_Y + STRIP_H)], color=MUTE, width=THIN)
        canvas.text(x + CELLS_PER_REGION * CELL / 2, STRIP_Y - 14, name,
                    TextStyle(size=SMALL_SIZE, color=tone.text))
    canvas.text(LEFT - 14, STRIP_Y + STRIP_H / 2, "…", small)
    canvas.text(x_at(len(REGIONS)) + 14, STRIP_Y + STRIP_H / 2, "…", small)
    for i, label in enumerate(POINTERS, start=1):
        x = x_at(i)
        canvas.arrow([(x, STRIP_Y + STRIP_H + 30), (x, STRIP_Y + STRIP_H + 3)], color=MUTE)
        canvas.text(x, STRIP_Y + STRIP_H + 42, label, TextStyle(size=SMALL_SIZE))
    x1, x2, y = x_at(1) + 2, x_at(3) - 2, 30
    canvas.line([(x1, y + 6), (x1, y), (x2, y), (x2, y + 6)], color=MUTE)
    canvas.text((x1 + x2) / 2, y - 12, "ventana: avanza con cada ACK →", TextStyle(size=SMALL_SIZE))
    return canvas.render()
