"""Capítulo 20: el PID en forma paralela, con la derivada filtrada y el actuador que se satura."""

from figures.blocks import BlockDiagram
from figures.sig_control import summer, summer_point
from figures.style import ACCENT, INK, MUTED, PLAIN, WARM

ROWS = (50.0, 125.0, 200.0)


def draw() -> str:
    d = BlockDiagram(640, 250)
    split = 70.0
    d.label(16, ROWS[1] - 16, "e", color=INK)
    d.line((10, ROWS[1]), (split, ROWS[1]))
    d.canvas.circle(split, ROWS[1], 3, fill=INK)
    titles = (
        ("Proporcional", ["Kp"], ACCENT),
        ("Integral", ["(Kp/Ti)·\N{INTEGRAL} e dt"], PLAIN),
        ("Derivada", ["Kp·Td·d/dt, filtro Td/N"], WARM),
    )
    sx, sy = 390.0, ROWS[1]
    for y, (title, lines, tone) in zip(ROWS, titles, strict=True):
        box = d.box(110, y - 28, 200, 56, title, lines, tone=tone)
        d.arrow((split, ROWS[1]), (split, y), box.left())
        side = "top" if y < sy else ("bottom" if y > sy else "left")
        target = summer_point(sx, sy, side)
        d.arrow(box.right(), (target[0], y) if side != "left" else target, target)
    summer(d, sx, sy, {"top": "+", "left": "+", "bottom": "+"})
    sat = d.box(450, ROWS[1] - 28, 110, 56, "Saturación", ["de 0 a 10 W"], tone=MUTED)
    d.arrow(summer_point(sx, sy, "right"), sat.left())
    d.label(420, ROWS[1] - 16, "u", color=INK)
    d.arrow(sat.right(), (632, ROWS[1]))
    d.label(600, ROWS[1] - 16, "P", color=INK)
    return d.svg()
