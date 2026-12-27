"""Capítulo 24: planificación de intervalos con la regla de terminar antes."""

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, BLUE_BG, MUTE, SMALL_SIZE, Tone
from figures.svg import Canvas, TextStyle

MEETINGS = [(1, 4), (3, 5), (0, 6), (5, 7), (3, 9), (5, 9), (6, 10), (8, 11), (8, 12),
            (2, 14), (12, 16)]
CHOSEN = {(1, 4), (5, 7), (8, 11), (12, 16)}
ROW_H = 24
BAR_H = 16


def draw() -> str:
    c = Canvas(640, 400)
    ax = Plot(110, 30, 500, ROW_H * len(MEETINGS), (0, 16), (0, len(MEETINGS)))
    ax.frame(c, ticks(range(0, 17, 2)), [], "hora", "", x_grid=True)
    for _, end in sorted(CHOSEN):
        c.line([(ax.x(end), ax.top), (ax.x(end), ax.bottom)], color=BLUE, width=1, dashed=True)
    for row, (start, end) in enumerate(MEETINGS):
        y = ax.top + row * ROW_H + (ROW_H - BAR_H) / 2
        chosen = (start, end) in CHOSEN
        tone = Tone(BLUE_BG, BLUE) if chosen else Tone("none", MUTE)
        c.rect(ax.x(start), y, ax.x(end) - ax.x(start), BAR_H, tone=tone, radius=3,
               width=2 if chosen else 1)
        label = f"({start}, {end})"
        c.text(ax.left - 10, y + BAR_H / 2, label,
               TextStyle(size=SMALL_SIZE, mono=True, anchor="end",
                         color=BLUE if chosen else MUTE, weight="600" if chosen else "normal"))
    c.text(ax.right, ax.bottom + 56, "azul: elegidas (ordenadas por hora de fin)",
           TextStyle(size=SMALL_SIZE, color=MUTE, anchor="end"))
    return c.render()
