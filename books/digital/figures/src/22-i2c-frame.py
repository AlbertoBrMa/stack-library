"""Capítulo 22: la trama I2C en la que el maestro escribe dos bytes en el esclavo 0x50."""

from dataclasses import dataclass

from figures.style import ACCENT, MUTE, SMALL_SIZE, WARM, Tone
from figures.svg import Canvas, TextStyle

BIT = 20
LEFT = 10
TOP = 10
HEIGHT = 40
TICK = 5
BYTE = 8


@dataclass(frozen=True)
class Part:
    bits: int
    text: str
    below: tuple[str, ...]
    tone: Tone = ACCENT
    digits: bool = False


FRAME = [
    Part(2, "S", ("START",)),
    Part(7, "1010000", ("dirección", "(7 bits)"), digits=True),
    Part(1, "0", ("R/W = 0", "escribir")),
    Part(1, "A", (), WARM),
    Part(8, "dato 1", ("8 bits",)),
    Part(1, "A", (), WARM),
    Part(8, "dato 2", ("8 bits",)),
    Part(1, "A", (), WARM),
    Part(2, "P", ("STOP",)),
]


def draw_part(canvas: Canvas, part: Part, x: float) -> None:
    width = part.bits * BIT
    canvas.rect(x, TOP, width, HEIGHT, tone=part.tone, radius=0)
    mid = TOP + HEIGHT / 2
    if part.digits:
        for i, digit in enumerate(part.text):
            canvas.text(x + (i + 0.5) * BIT, mid, digit, TextStyle(mono=True))
    else:
        canvas.text(x + width / 2, mid, part.text, TextStyle(mono=len(part.text) == 1))
    if part.digits or part.bits == BYTE:
        for i in range(1, part.bits):
            canvas.line([(x + i * BIT, TOP), (x + i * BIT, TOP + TICK)], color=MUTE, width=1)
    note = TextStyle(size=SMALL_SIZE, color=MUTE)
    for i, line in enumerate(part.below):
        canvas.text(x + width / 2, TOP + HEIGHT + 14 + i * 15, line, note)


def legend(canvas: Canvas, y: float) -> None:
    x: float = LEFT
    items = ((ACCENT, "lo pone el maestro"), (WARM, "A: ACK, lo pone el esclavo tras cada byte"))
    for tone, text in items:
        canvas.rect(x, y - 7, 14, 14, tone=tone, radius=2)
        canvas.text(x + 22, y, text, TextStyle(size=SMALL_SIZE, color=MUTE, anchor="start"))
        x += 170


def draw() -> str:
    total = sum(p.bits for p in FRAME) * BIT
    canvas = Canvas(LEFT * 2 + total, TOP + HEIGHT + 78)
    x: float = LEFT
    for part in FRAME:
        draw_part(canvas, part, x)
        x += part.bits * BIT
    legend(canvas, TOP + HEIGHT + 62)
    return canvas.render()
