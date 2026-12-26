"""Capítulo 9: dos copias de la configuración en la EEPROM y un corte a mitad de escritura."""

from figures.style import ACCENT, MUTE, MUTED, SMALL_SIZE, WARM, Tone
from figures.svg import Canvas, TextStyle

FIELDS = ("seq", "consigna", "kp", "ti", "crc")
CELL_W = 62
CELL_H = 28
STRIP_X = 150
VERDICT_X = STRIP_X + CELL_W * 5 + 18

type Cell = tuple[str, Tone]

EMPTY: Cell = ("FFFF", MUTED)
OLD = [("1", ACCENT), ("550", ACCENT), ("2", ACCENT), ("120", ACCENT), ("bien", ACCENT)]
NEW = [("2", ACCENT), ("600", ACCENT), ("2", ACCENT), ("120", ACCENT), ("bien", ACCENT)]
CUT = [("2", WARM), ("600", WARM), ("02 FF", WARM), EMPTY, EMPTY]

STAGES: list[tuple[str, list[Cell], list[Cell], list[str]]] = [
    ("1. Primera copia", OLD, [EMPTY] * 5, ["B no cuadra:", "gana A (seq 1)"]),
    ("2. Corte en B", OLD, CUT, ["B, CRC mal:", "sigue A (seq 1)"]),
    ("3. B reescrita", OLD, NEW, ["las dos valen:", "gana B (seq 2)"]),
]


def strip(c: Canvas, y: float, name: str, cells: list[Cell]) -> None:
    c.text(STRIP_X - 12, y + CELL_H / 2, name, TextStyle(anchor="end", weight="600"))
    for k, (text, tone) in enumerate(cells):
        x = STRIP_X + k * CELL_W
        c.rect(x, y, CELL_W, CELL_H, tone=tone, radius=0)
        c.text(x + CELL_W / 2, y + CELL_H / 2, text, TextStyle(mono=True, color=tone.text))


def draw() -> str:
    c = Canvas(640, 352)
    small = TextStyle(size=SMALL_SIZE, color=MUTE)
    for k, field in enumerate(FIELDS):
        c.text(STRIP_X + k * CELL_W + CELL_W / 2, 18, field, small)
    y = 36.0
    for title, a, b, verdict in STAGES:
        c.text(10, y + CELL_H + 2, title, TextStyle(anchor="start", size=SMALL_SIZE))
        strip(c, y, "A", a)
        strip(c, y + CELL_H + 6, "B", b)
        for k, line in enumerate(verdict):
            c.text(VERDICT_X, y + 18 + k * 18, line, TextStyle(anchor="start", size=SMALL_SIZE))
        y += 2 * CELL_H + 52
    legend = "azul: escrito y con CRC bien; amarillo: a medias; gris: borrado (0xFF)"
    c.text(STRIP_X, y - 22, legend, TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE))
    return c.render()
