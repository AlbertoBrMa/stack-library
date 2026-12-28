"""Capítulo 16: la regla del 1,45 con un cable de 2,5 mm² y dos protecciones de 20 A."""

from figures.plot_axes import Plot, decimal, ticks
from figures.style import BLUE, INK, MUTE, SMALL_SIZE, YEL
from figures.svg import Canvas, TextStyle

IZ = 21.0
IB = 14.0
IN = 20.0
CASES = (("automático C20 (UNE-EN 60898-1)", 1.45, BLUE, "cumple"),
         ("fusible gG 20 A (UNE-EN 60269)", 1.6, YEL, "no cumple: hace falta In ≤ 18,9 A"))
ROW_GAP = 110.0
TOP = 70.0
MARK = 7.0
BREAKER_FACTOR = 1.45
NOTE = TextStyle(size=SMALL_SIZE, anchor="start", color=INK)


def draw() -> str:
    c = Canvas(640, 290)
    limit = 1.45 * IZ
    for k, (name, factor, color, verdict) in enumerate(CASES):
        ax = Plot(60, TOP + k * ROW_GAP, 540, 0, (10, 35), (0, 1))
        y = ax.top
        c.line([(ax.left, y), (ax.right, y)], color=INK)
        for value, text in ticks([10, 15, 20, 25, 30, 35]):
            c.line([(ax.x(value), y), (ax.x(value), y + 4)], color=MUTE)
            c.text(ax.x(value), y + 16, text, TextStyle(size=SMALL_SIZE, color=MUTE))
        c.text(ax.left, y - 38, name, TextStyle(size=SMALL_SIZE, anchor="start", color=color))
        trip = "I2" if factor == BREAKER_FACTOR else "If"
        for value, text in ((IB, "IB"), (IN, "In"), (factor * IN, trip)):
            c.circle(ax.x(value), y, MARK / 2 + 1, fill=color)
            right = value > limit
            c.text(ax.x(value) + (6 if right else -6), y - 14, f"{text} = {decimal(value, 1)}",
                   TextStyle(size=SMALL_SIZE, anchor="start" if right else "end", color=color))
        c.text(ax.left, y + 40, verdict, NOTE)
    for value, text in ((IZ, "Iz = 21 A"), (limit, f"1,45·Iz = {decimal(limit, 2)} A")):
        x = 60 + (value - 10) / 25 * 540
        c.line([(x, TOP - 30), (x, TOP + ROW_GAP + 30)], color=MUTE, dashed=True)
        c.text(x, TOP + ROW_GAP + 62, text, TextStyle(size=SMALL_SIZE, color=MUTE))
    c.text(320, TOP + ROW_GAP + 84, "corriente (A), cable de cobre de 2,5 mm²",
           TextStyle(size=SMALL_SIZE, color=MUTE))
    return c.render()
