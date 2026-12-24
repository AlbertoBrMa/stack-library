"""Capítulo 17: la pila de la T16 en el momento más profundo de fact(4), con SP en 249."""

from figures.style import ACCENT, BLUE, MUTE, SMALL_SIZE, WARM
from figures.svg import Canvas, TextStyle

ADDRESS_X = 118
CELL_X = 128
CELL_W = 60
ROW = 32
TOP = 34
TEXT_X = CELL_X + CELL_W + 14
# Dirección, valor y qué es; las vueltas que mete CALL y las n que mete PUSH R0.
ENTRIES = (
    (255, 2, "vuelta a main (tras CALL en 1)"),
    (254, 4, "n del primer nivel"),
    (253, 13, "vuelta a fact (tras CALL en 12)"),
    (252, 3, "n del segundo nivel"),
    (251, 13, "vuelta a fact"),
    (250, 2, "n del tercer nivel"),
    (249, 13, "vuelta a fact"),
)


def draw() -> str:
    canvas = Canvas(TEXT_X + 230, TOP + len(ENTRIES) * ROW + 12)
    header = TextStyle(size=SMALL_SIZE, color=MUTE)
    canvas.text(
        ADDRESS_X, TOP - 14, "dirección", TextStyle(size=SMALL_SIZE, color=MUTE, anchor="end")
    )
    canvas.text(CELL_X + CELL_W / 2, TOP - 14, "valor", header)
    canvas.text(TEXT_X, TOP - 14, "qué es", TextStyle(size=SMALL_SIZE, color=MUTE, anchor="start"))
    for index, (address, value, meaning) in enumerate(ENTRIES):
        y = TOP + index * ROW
        tone = WARM if meaning.startswith("vuelta") else ACCENT
        canvas.rect(CELL_X, y, CELL_W, ROW, tone=tone, radius=0)
        canvas.text(CELL_X + CELL_W / 2, y + ROW / 2, str(value), TextStyle(mono=True))
        address_style = TextStyle(size=SMALL_SIZE, color=MUTE, mono=True, anchor="end")
        canvas.text(ADDRESS_X, y + ROW / 2, str(address), address_style)
        canvas.text(TEXT_X, y + ROW / 2, meaning, TextStyle(anchor="start"))
    sp_y = TOP + (len(ENTRIES) - 0.5) * ROW
    canvas.arrow([(40, sp_y), (ADDRESS_X - 34, sp_y)], color=BLUE)
    canvas.text(12, sp_y, "SP", TextStyle(anchor="start", color=BLUE, weight="600", mono=True))
    return canvas.render()
