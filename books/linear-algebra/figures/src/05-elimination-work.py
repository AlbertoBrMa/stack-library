"""Capítulo 5: lo que toca cada paso de la eliminación en una matriz de 6 por 6."""

from figures.la_sys import note, pattern
from figures.style import ACCENT, BG, MUTE, PLAIN, SOLID, WARM, Tone
from figures.svg import Canvas, TextStyle

N = 6
STEPS = 3
CELL = 20.0
LEFT = 20.0
TOP = 34.0
GAP = 56.0
PANEL = N * CELL
LEGEND_TOP = TOP + PANEL + 36
LEGEND_ROW = 22.0
TITLE = TextStyle(weight="600")
ZEROED = Tone(MUTE, MUTE, BG)
LEGEND = (
    (SOLID, "pivote"),
    (WARM, "fila del pivote: se usa, no cambia"),
    (ZEROED, "debajo del pivote: pasa a ser cero"),
    (ACCENT, "bloque que se actualiza: 2 operaciones por casilla"),
    (PLAIN, "filas ya terminadas"),
    (None, "ceros de pasos anteriores"),
)


def _tone(i: int, j: int, k: int) -> Tone | None:
    """Tono de la casilla (i, j) durante el paso k (contando desde 0)."""
    if j < k and i > j:
        return None
    if i < k:
        return PLAIN
    if i == k:
        return SOLID if j == k else WARM if j > k else PLAIN
    if j == k:
        return ZEROED
    return ACCENT if j > k else None


def _legend(c: Canvas) -> None:
    for row, (tone, text) in enumerate(LEGEND):
        y = LEGEND_TOP + row * LEGEND_ROW
        pattern(c, LEFT, y - CELL / 2, [[tone]], cell=CELL)
        note(c, LEFT + CELL + 10, y, text)


def draw() -> str:
    width = LEFT * 2 + STEPS * PANEL + (STEPS - 1) * GAP
    c = Canvas(width, LEGEND_TOP + len(LEGEND) * LEGEND_ROW)
    for k in range(STEPS):
        x = LEFT + k * (PANEL + GAP)
        c.text(x + PANEL / 2, TOP - 16, f"paso {k + 1}", TITLE)
        tones = [[_tone(i, j, k) for j in range(N)] for i in range(N)]
        pattern(c, x, TOP, tones, cell=CELL)
    _legend(c)
    return c.render()
