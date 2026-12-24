"""Capítulo 25: la pila inicial de una tarea, fabricada como si la hubiera interrumpido el tick."""

from dataclasses import dataclass

from figures.style import ACCENT, BLUE, FONT_SIZE, MUTE, MUTED, PLAIN, SMALL_SIZE, WARM, Tone
from figures.svg import Canvas, TextStyle

INDEX_X = 92
CELL_X = 102
CELL_W = 210
NOTE_X = CELL_X + CELL_W + 14
TOP = 30
ROW = 32


@dataclass(frozen=True)
class Slot:
    index: str
    content: str
    note: str = ""
    tone: Tone = PLAIN
    height: float = ROW
    dashed: bool = False


SLOTS = [
    Slot("pila[159]", "PC, byte bajo", "lo que deja una interrupción:", ACCENT),
    Slot("pila[158]", "PC, byte alto", "reti salta a la función de la tarea", ACCENT),
    Slot("pila[157]", "r0"),
    Slot("pila[156]", "SREG = 0x80", "I = 1: arranca con interrupciones", WARM),
    Slot("pila[155…125]", "r1 = 0 … r31 = 0", "31 registros, a 0", height=56),
    Slot("pila[124]", "", "← sp de la tarea: el primer hueco libre", dashed=True),
    Slot("pila[123…0]", "relleno 0xA5", "para medir cuánto se usa", MUTED, height=56),
]


def draw() -> str:
    height = TOP + sum(s.height for s in SLOTS) + 12
    canvas = Canvas(NOTE_X + 262, height)
    head = TextStyle(size=SMALL_SIZE, color=MUTE, anchor="start")
    canvas.text(CELL_X, 12, "direcciones altas arriba; la pila crece hacia abajo", head)
    index = TextStyle(size=SMALL_SIZE, color=MUTE, mono=True, anchor="end")
    y: float = TOP
    for slot in SLOTS:
        canvas.rect(CELL_X, y, CELL_W, slot.height, tone=slot.tone, radius=0, dashed=slot.dashed)
        mid = y + slot.height / 2
        canvas.text(INDEX_X, mid, slot.index, index)
        if slot.content:
            style = TextStyle(size=FONT_SIZE, mono=True, color=slot.tone.text)
            canvas.text(CELL_X + CELL_W / 2, mid, slot.content, style)
        if slot.note:
            color = BLUE if slot.dashed else MUTE
            style = TextStyle(size=SMALL_SIZE, color=color, anchor="start")
            canvas.text(NOTE_X, mid, slot.note, style)
        y += slot.height
    pc_bottom = TOP + 2 * ROW
    canvas.line([(NOTE_X - 6, TOP + 6), (NOTE_X - 6, pc_bottom - 6)], color=MUTE, width=1)
    return canvas.render()
