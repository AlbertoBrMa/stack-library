"""Capítulo 9: lo que estampa cada elemento en la matriz del MNA y en el lado derecho."""

from figures.la_matrix import CELL_H, matrix
from figures.la_sys import labelled_matrix
from figures.style import ACCENT, MUTE, SMALL_SIZE, WARM
from figures.svg import Canvas, TextStyle

MINUS = "\N{MINUS SIGN}"
TOP = 64
TITLE = TextStyle(weight="600", anchor="start", size=SMALL_SIZE + 1)
SUB = TextStyle(size=SMALL_SIZE, color=MUTE, anchor="start")
VECTOR_GAP = 26
CAPTION_Y = TOP + 3 * CELL_H + 30


def _titles(c: Canvas, x: float, title: str, subtitle: str) -> None:
    c.text(x, 16, title, TITLE)
    c.text(x, 34, subtitle, SUB)


def _vector(c: Canvas, x: float, rows: list[list[str]]) -> None:
    box = matrix(c, x, TOP, rows, marks={(k, 0): WARM for k, r in enumerate(rows) if r[0]})
    c.text(box.x + box.width / 2, TOP - 12, "b", TextStyle(size=SMALL_SIZE, color=MUTE))


def draw() -> str:
    c = Canvas(680, CAPTION_Y + 10)
    _titles(c, 10, "resistencia", "g = 1/R entre i y j")
    g_rows = [["+g", f"{MINUS}g"], [f"{MINUS}g", "+g"]]
    labelled_matrix(c, 40, TOP, g_rows, ["i", "j"],
                    marks={(i, j): ACCENT for i in range(2) for j in range(2)})
    _titles(c, 200, "fuente de tensión", f"V de i (+) a j ({MINUS}), corriente k")
    v_rows = [["", "", "+1"], ["", "", f"{MINUS}1"], ["+1", f"{MINUS}1", ""]]
    box = labelled_matrix(c, 230, TOP, v_rows, ["i", "j", "k"],
                          marks={(0, 2): ACCENT, (1, 2): ACCENT, (2, 0): ACCENT, (2, 1): ACCENT})
    _vector(c, box.right + VECTOR_GAP, [[""], [""], ["V"]])
    c.text(230, CAPTION_Y, "la casilla (k, k) es un cero: hay que pivotar", SUB)
    _titles(c, 520, "fuente de corriente", "I sale de i y entra en j")
    _vector(c, 560, [[f"{MINUS}I"], ["+I"]])
    c.text(540, TOP + 0.5 * CELL_H, "i", TextStyle(size=SMALL_SIZE, color=MUTE, anchor="end"))
    c.text(540, TOP + 1.5 * CELL_H, "j", TextStyle(size=SMALL_SIZE, color=MUTE, anchor="end"))
    return c.render()
