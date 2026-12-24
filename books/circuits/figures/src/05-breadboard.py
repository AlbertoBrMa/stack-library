"""Capítulo 5: qué agujeros une por dentro la placa de prototipos (raíles, tiras, canal)."""

from figures.style import ACCENT, BG, INK, MUTE, MUTED, SMALL_SIZE, WARM, Tone
from figures.svg import Canvas, TextStyle

COLUMNS = (10, 11, 12, 13, 14)
HIGHLIGHT = 12
X0 = 70
DX = 34
DY = 24
HOLE = 4
NOTE_X = 262
TOP_ROWS = "abcde"
BOTTOM_ROWS = "fghij"
RAIL_Y = (30, 58)
TOP_Y = 112
CHANNEL_Y = TOP_Y + 5 * DY
BOTTOM_Y = CHANNEL_Y + 34

NOTE = TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE)


def col_x(i: int) -> float:
    return X0 + i * DX


def holes(c: Canvas, y: float) -> None:
    for i in range(len(COLUMNS)):
        c.circle(col_x(i), y, HOLE, fill=BG, stroke=INK)


def strips(c: Canvas, rows: str, y0: float, accent: Tone) -> None:
    for i, column in enumerate(COLUMNS):
        tone = accent if column == HIGHLIGHT else MUTED
        c.rect(col_x(i) - 11, y0 - 12, 22, len(rows) * DY, tone=tone, dashed=tone is MUTED)
    for r, row in enumerate(rows):
        y = y0 + r * DY
        c.text(X0 - 34, y, row)
        holes(c, y)


def notes(c: Canvas, y: float, lines: tuple[str, ...]) -> None:
    for k, line in enumerate(lines):
        c.text(NOTE_X, y + k * 17, line, NOTE)


def draw() -> str:
    c = Canvas(460, BOTTOM_Y + 5 * DY + 8)
    right = col_x(len(COLUMNS) - 1)
    for sign, y in zip(("+", "\N{MINUS SIGN}"), RAIL_Y, strict=True):
        c.rect(X0 - 14, y - 11, right - X0 + 28, 22, tone=MUTED, dashed=True)
        c.text(X0 - 34, y, sign, TextStyle(weight="bold"))
        holes(c, y)
    notes(c, sum(RAIL_Y) / 2, ("raíl: toda la fila unida",))
    for i, column in enumerate(COLUMNS):
        c.text(col_x(i), TOP_Y - 28, str(column), TextStyle(size=SMALL_SIZE, color=MUTE))
    strips(c, TOP_ROWS, TOP_Y, ACCENT)
    column_note = ("cada columna a\N{EN DASH}e:", "una tira de 5 agujeros", "unidos (un nodo)")
    notes(c, TOP_Y + 1.5 * DY, column_note)
    c.rect(X0 - 20, CHANNEL_Y - 2, right - X0 + 40, 18, tone=MUTED)
    c.text((X0 + right) / 2, CHANNEL_Y + 7, "canal central", TextStyle(size=SMALL_SIZE, color=MUTE))
    strips(c, BOTTOM_ROWS, BOTTOM_Y, WARM)
    notes(c, BOTTOM_Y + 1.5 * DY, ("f\N{EN DASH}j: otra tira,", "separada de la a\N{EN DASH}e"))
    return c.render()
