"""Capítulo 20: la trama 8N1 de la letra O (0x4F), el bit menos significativo primero."""

from figures.style import ACCENT, BLUE, FONT_SIZE, INK, MUTE, SMALL_SIZE, STROKE, THIN, WARM
from figures.svg import Canvas, TextStyle

COLUMN = 50
LEFT = 10
LABEL_Y = 14
BAND_TOP = 28
HIGH = 44
LOW = 84
VALUE_Y = 104
BAND_BOTTOM = 116

# (rótulo, nivel de la línea); el byte 0x4F = 0100 1111 sale empezando por b0.
BITS = [
    ("reposo", 1), ("inicio", 0),
    *((f"b{i}", (0x4F >> i) & 1) for i in range(8)),
    ("parada", 1), ("reposo", 1),
]


def draw() -> str:
    width = LEFT * 2 + COLUMN * len(BITS)
    canvas = Canvas(width, BAND_BOTTOM + 30)
    label = TextStyle(size=SMALL_SIZE, color=MUTE)
    value = TextStyle(size=FONT_SIZE, mono=True)
    for i, (name, level) in enumerate(BITS):
        x = LEFT + i * COLUMN
        band = BAND_BOTTOM - BAND_TOP
        if name == "inicio":
            canvas.rect(x, BAND_TOP, COLUMN, band, tone=ACCENT, radius=0, width=THIN)
        elif name == "parada":
            canvas.rect(x, BAND_TOP, COLUMN, band, tone=WARM, radius=0, width=THIN)
        elif i > 0:
            canvas.line([(x, BAND_TOP), (x, BAND_BOTTOM)], color=MUTE, width=THIN, dashed=True)
        canvas.text(x + COLUMN / 2, LABEL_Y, name, label)
        if name != "reposo":
            canvas.text(x + COLUMN / 2, VALUE_Y, str(level), value)
    points: list[tuple[float, float]] = []
    for i, (_, level) in enumerate(BITS):
        y = HIGH if level else LOW
        x = LEFT + i * COLUMN
        if points and points[-1][1] != y:
            points.append((x, points[-1][1]))
        points.append((x, y))
        points.append((x + COLUMN, y))
    canvas.line(points, color=BLUE, width=STROKE + 0.5)
    note = TextStyle(size=SMALL_SIZE, color=INK)
    data_mid = LEFT + 6 * COLUMN
    canvas.text(data_mid, BAND_BOTTOM + 18, "0x4F = 0100 1111: b0 primero", note)
    return canvas.render()
