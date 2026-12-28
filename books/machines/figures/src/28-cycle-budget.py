"""Capítulo 28: el presupuesto de ciclos de un periodo de 0,5 ms, medido en simavr."""

from figures.style import ACCENT, INK, MUTE, MUTED, SMALL_SIZE, WARM
from figures.svg import Canvas, TextStyle

PERIOD = 8000
X0, WIDTH = 190, 470
ROWS = (
    ("en marcha", ((1832, "I2C", ACCENT), (1710, "foc_paso", WARM))),
    ("calibrando", ((1832, "I2C", ACCENT), (1100, "", WARM))),
    ("con divisiones", ((1832, "I2C", ACCENT), (4137, "foc_paso con /127", WARM))),
)


def x(cycles: float) -> float:
    return X0 + WIDTH * cycles / PERIOD


def draw() -> str:
    c = Canvas(700, 250)
    label = TextStyle(anchor="end", color=INK)
    inner = TextStyle(size=SMALL_SIZE, color=INK)
    for row, (name, parts) in enumerate(ROWS):
        y = 40 + row * 60
        c.text(X0 - 12, y + 18, name, label)
        start = 0
        for cycles, text, tone in parts:
            c.rect(x(start), y, x(start + cycles) - x(start), 36, tone=tone, radius=2)
            content = f"{text}: {cycles}" if text else str(cycles)
            c.text((x(start) + x(start + cycles)) / 2, y + 18, content, inner)
            start += cycles
        c.rect(x(start), y, x(PERIOD) - x(start), 36, tone=MUTED, radius=2, dashed=True)
        free = TextStyle(size=SMALL_SIZE, color=MUTE)
        c.text((x(start) + x(PERIOD)) / 2, y + 18, f"libre: {PERIOD - start}", free)
    axis = 40 + len(ROWS) * 60
    c.line(((x(0), axis), (x(PERIOD), axis)), color=MUTE)
    for cycles in range(0, PERIOD + 1, 2000):
        c.line(((x(cycles), axis), (x(cycles), axis + 5)), color=MUTE)
        c.text(x(cycles), axis + 16, str(cycles), TextStyle(size=SMALL_SIZE, color=MUTE))
    c.text(x(PERIOD / 2), axis + 36, "ciclos de reloj en un periodo del lazo (8000 = 0,5 ms)",
           TextStyle(size=SMALL_SIZE, color=MUTE))
    return c.render()
