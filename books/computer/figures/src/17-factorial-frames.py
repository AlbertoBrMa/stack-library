"""Capítulo 17: la pila de x86-64 en la llamada más profunda de factorial(5), con sus marcos."""

from figures.style import ACCENT, BLUE, MUTE, MUTED, PLAIN, SMALL_SIZE, Tone
from figures.svg import Canvas, TextStyle

COL_X = 96
COL_W = 270
ROW = 28
TOP = 30
POINTER_X = COL_X + COL_W + 50
FRAME_5 = ("dirección de vuelta a main", "rbp de main", "n = 5   [rbp-8]", "(relleno)")
FRAME_1 = ("vuelta a factorial(2), al imul", "rbp de factorial(2)", "n = 1   [rbp-8]", "(relleno)")


def pointer(canvas: Canvas, y: float, label: str) -> None:
    canvas.arrow([(POINTER_X, y), (COL_X + COL_W + 4, y)], color=BLUE)
    style = TextStyle(anchor="start", color=BLUE, weight="600", mono=label == "rsp")
    canvas.text(POINTER_X + 8, y, label, style)


def bracket(canvas: Canvas, top: float, bottom: float, label: str) -> None:
    x = COL_X - 14
    canvas.line(
        [(x + 6, top + 2), (x, top + 2), (x, bottom - 2), (x + 6, bottom - 2)], color=MUTE, width=1
    )
    canvas.text(
        x - 6, (top + bottom) / 2, label, TextStyle(size=SMALL_SIZE, color=MUTE, anchor="end")
    )


def draw() -> str:
    rows: list[tuple[str, Tone, bool]] = [("marco de main", MUTED, False)]
    rows += [(text, PLAIN, False) for text in FRAME_5]
    rows.append(("… factorial(4), (3), (2)", MUTED, True))
    rows += [(text, ACCENT, False) for text in FRAME_1]
    bottom = TOP + len(rows) * ROW
    canvas = Canvas(POINTER_X + 190, bottom + 34)
    edge = TextStyle(size=SMALL_SIZE, color=MUTE)
    canvas.text(COL_X + COL_W / 2, TOP - 14, "direcciones altas", edge)
    canvas.text(COL_X + COL_W / 2, bottom + 16, "direcciones bajas", edge)
    for index, (text, tone, gap) in enumerate(rows):
        y = TOP + index * ROW
        canvas.rect(COL_X, y, COL_W, ROW, tone=tone, radius=0, dashed=gap)
        mono = "[" in text or text.startswith("n =")
        canvas.text(COL_X + COL_W / 2, y + ROW / 2, text, TextStyle(color=tone.text, mono=mono))
    pointer(canvas, TOP + ROW, "marco de factorial(5)")
    pointer(canvas, TOP + 6 * ROW, "marco de factorial(1)")
    pointer(canvas, bottom, "rsp")
    bracket(canvas, TOP + ROW, TOP + 5 * ROW, "32 bytes")
    bracket(canvas, TOP + 6 * ROW, bottom, "32 bytes")
    return canvas.render()
