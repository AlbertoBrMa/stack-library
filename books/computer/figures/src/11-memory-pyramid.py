"""Capítulo 11: la jerarquía de memoria como pirámide, con los tamaños de la máquina del autor."""

from figures.style import ACCENT, MUTE, MUTED, PLAIN, SMALL_SIZE, WARM, Tone
from figures.svg import Canvas, TextStyle

CENTRE = 270
TOP = 16
SIDE_X = 44
ROW = 36
TOP_HALF = 46
STEP = 22
NOTE_X = CENTRE + TOP_HALF + 7 * STEP + 14
LEVELS: tuple[tuple[str, str, Tone], ...] = (
    ("registros", "cientos de bytes", ACCENT),
    ("L1", "32 KiB por núcleo (datos)", ACCENT),
    ("L2", "1 MiB por núcleo", ACCENT),
    ("L3", "96 MiB compartida", ACCENT),
    ("RAM (DRAM)", "30 GiB", WARM),
    ("SSD / disco duro", "terabytes", PLAIN),
    ("red (otra máquina)", "sin límite práctico", MUTED),
)


def draw() -> str:
    height = TOP + len(LEVELS) * ROW + 24
    canvas = Canvas(NOTE_X + 170, height)
    note = TextStyle(size=SMALL_SIZE, color=MUTE, anchor="start")
    for index, (name, size, tone) in enumerate(LEVELS):
        y = TOP + index * ROW
        top_half, bottom_half = TOP_HALF + index * STEP, TOP_HALF + (index + 1) * STEP
        shape = [
            (CENTRE - top_half, y),
            (CENTRE + top_half, y),
            (CENTRE + bottom_half, y + ROW),
            (CENTRE - bottom_half, y + ROW),
        ]
        canvas.polygon(shape, fill=tone.fill, stroke=tone.stroke)
        canvas.text(CENTRE, y + ROW / 2, name, TextStyle(color=tone.text))
        canvas.line(
            [(CENTRE + bottom_half - STEP / 2 + 6, y + ROW / 2), (NOTE_X - 6, y + ROW / 2)],
            color=MUTE,
            width=1,
            dashed=True,
        )
        canvas.text(NOTE_X, y + ROW / 2, size, note)
    bottom = TOP + len(LEVELS) * ROW
    side = TextStyle(size=SMALL_SIZE, color=MUTE)
    canvas.arrow([(SIDE_X, bottom - 4), (SIDE_X, TOP + 14)], color=MUTE)
    canvas.text(SIDE_X, TOP, "más rápida", side)
    canvas.text(SIDE_X, bottom + 10, "más grande", side)
    return canvas.render()
