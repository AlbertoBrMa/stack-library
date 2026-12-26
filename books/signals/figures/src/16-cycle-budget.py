"""Capítulo 16: ciclos de cada pieza (simavr) frente a los 1600 de una muestra a 10 kHz."""

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE, SMALL_SIZE, YEL, Tone
from figures.svg import Canvas, TextStyle

BUDGET = 1600
BARS = [
    ("biquad en Q15", 408, BLUE),
    ("interrupción con el biquad Q15", 542, BLUE),
    ("FIR de 31, simétrico (cap. 14)", 1146, INK),
    ("biquad en float", 1348, YEL),
    ("interrupción con el biquad float", 1661, YEL),
    ("FIR de 31, directo (cap. 14)", 2167, INK),
]
ROW = 34
TOP = 30


def draw() -> str:
    c = Canvas(660, TOP + ROW * len(BARS) + 70)
    ax = Plot(250, TOP, 380, ROW * len(BARS), (0, 2400), (0, len(BARS)))
    ax.frame(c, ticks(range(0, 2401, 400)), [], "ciclos del procesador por muestra", "")
    label = TextStyle(anchor="end", size=SMALL_SIZE, color=INK)
    value = TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE)
    for i, (name, cycles, color) in enumerate(BARS):
        y = TOP + ROW * i + ROW / 2
        c.rect(ax.x(0), y - 10, ax.x(cycles) - ax.x(0), 20, tone=Tone(color, color), radius=3)
        c.text(ax.left - 10, y, name, label)
        c.text(ax.x(cycles) + 6, y, f"{cycles}", value)
    x = ax.x(BUDGET)
    c.line([(x, TOP - 14), (x, ax.bottom)], color=INK, width=2, dashed=True)
    c.text(x, TOP - 20, "1600: una muestra a 10 kHz", TextStyle(size=SMALL_SIZE, color=INK))
    return c.render()

