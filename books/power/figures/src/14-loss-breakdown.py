"""Capítulo 14: reparto de las pérdidas del buck de referencia en la simulación."""

from figures.style import ACCENT, MUTE, MUTED, SMALL_SIZE, THIN
from figures.svg import Canvas, TextStyle

LOSSES = [("diodo", 206.0), ("MOSFET", 48.0), ("bobina", 48.0), ("condensador de salida", 0.4)]
LEFT, BAR_MAX, ROW, TOP = 170, 400, 44, 20
SCALE = BAR_MAX / 220


def draw() -> str:
    c = Canvas(LEFT + BAR_MAX + 120, TOP + ROW * len(LOSSES) + 40)
    for k, (name, mw) in enumerate(LOSSES):
        y = TOP + k * ROW
        c.text(LEFT - 12, y + 14, name, TextStyle(anchor="end"))
        width = max(mw * SCALE, 2)
        c.rect(LEFT, y, width, 28, tone=ACCENT if k == 0 else MUTED, radius=3)
        value = f"{mw:g} mW".replace(".", ",")
        c.text(
            LEFT + width + 8, y + 14, value, TextStyle(anchor="start", mono=True, size=SMALL_SIZE)
        )
    base = TOP + ROW * len(LOSSES)
    c.line([(LEFT, base), (LEFT + BAR_MAX, base)], color=MUTE, width=THIN)
    for mw in (0, 100, 200):
        x = LEFT + mw * SCALE
        c.line([(x, base), (x, base + 5)], color=MUTE, width=THIN)
        c.text(x, base + 18, f"{mw} mW", TextStyle(size=SMALL_SIZE, color=MUTE))
    return c.render()
