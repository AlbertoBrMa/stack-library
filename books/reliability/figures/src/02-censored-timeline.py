"""Capítulo 2: un ensayo de vida parado a las 3000 h, con fallos y unidades censuradas."""

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE, SMALL_SIZE
from figures.svg import Canvas, TextStyle

STOP = 3000
FAILURES = {2: 700.0, 4: 1500.0, 5: 2200.0, 8: 2800.0}
UNITS = 10
CROSS = 6


def draw() -> str:
    c = Canvas(640, 400)
    ax = Plot(90, 50, 500, 270, (0, 3500), (0.5, UNITS + 0.5))
    y_ticks = [(float(u), f"unidad {u}") for u in range(1, UNITS + 1)]
    ax.frame(c, ticks(range(0, 3501, 500), unit="h"), [], "horas de ensayo", "")
    for value, text in y_ticks:
        c.text(ax.left - 8, ax.y(value), text,
               TextStyle(anchor="end", size=SMALL_SIZE, color=MUTE))
    c.line([ax.px(STOP, 0.5), ax.px(STOP, UNITS + 0.5)], color=MUTE, dashed=True)
    ax.note(c, STOP, UNITS + 0.9, "fin del ensayo", color=MUTE, anchor="middle")
    for u in range(1, UNITS + 1):
        end = FAILURES.get(u, STOP)
        ax.curve(c, [(0, u), (end, u)], color=BLUE if u in FAILURES else INK, width=3)
        x, y = ax.px(end, u)
        if u in FAILURES:
            c.line([(x - CROSS, y - CROSS), (x + CROSS, y + CROSS)], color=BLUE, width=2)
            c.line([(x - CROSS, y + CROSS), (x + CROSS, y - CROSS)], color=BLUE, width=2)
        else:
            c.circle(x, y, 5, fill="none", stroke=INK)
            c.arrow([(x + 7, y), (x + 34, y)], color=MUTE)
    legend = TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE)
    x0, y0 = ax.left + 6, 382.0
    c.line([(x0 - CROSS, y0 - CROSS), (x0 + CROSS, y0 + CROSS)], color=BLUE, width=2)
    c.line([(x0 - CROSS, y0 + CROSS), (x0 + CROSS, y0 - CROSS)], color=BLUE, width=2)
    c.text(x0 + 14, y0, "fallo", legend)
    c.circle(x0 + 76, y0, 5, fill="none", stroke=INK)
    c.text(x0 + 88, y0, "censurada: sigue viva y su vida real es mayor", legend)
    return c.render()
