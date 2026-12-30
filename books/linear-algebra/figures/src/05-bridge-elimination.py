"""Capítulo 5: la matriz ampliada del puente antes y después de cada paso de la eliminación."""

from figures.la_matrix import CELL_H, Cell, column_widths
from figures.la_sys import augmented, note, short, short_rows
from figures.la_sys_model import Step, bridge_matrix, bridge_rhs, elimination_steps
from figures.style import ACCENT, WARM, Tone
from figures.svg import Canvas, TextStyle

WIDTH = 620
LEFT = 20
MATRIX_X = 150
NOTES_X = 470
TOP = 16
BLOCK = 3 * CELL_H + 30
TITLES = ("original", "tras el paso 1", "tras el paso 2")
SUBSCRIPTS = "₁₂₃"
TITLE = TextStyle(anchor="start", weight="600")


def _rows(step: Step) -> list[list[str]]:
    return short_rows(step.augmented)


def _marks(step: Step, n: int) -> dict[Cell, Tone]:
    """El pivote que toca usar (azul) y los ceros que acaba de crear el paso (amarillo)."""
    marks: dict[Cell, Tone] = {}
    if step.pivot > 0:
        k = step.pivot - 1
        marks |= {(r, k): WARM for r in range(k + 1, n)}
    if step.pivot < n - 1:
        marks[(step.pivot, step.pivot)] = ACCENT
    return marks


def _multipliers(step: Step) -> list[str]:
    k = step.pivot
    return [f"m{SUBSCRIPTS[k + j]}{SUBSCRIPTS[k - 1]} = {short(f)}"
            for j, f in enumerate(step.multipliers)]


def draw() -> str:
    steps = elimination_steps(bridge_matrix(), bridge_rhs())
    n = len(steps[0].augmented)
    all_rows = [row for step in steps for row in _rows(step)]
    widths = column_widths(all_rows)
    c = Canvas(WIDTH, TOP + BLOCK * len(steps))
    for index, (step, title) in enumerate(zip(steps, TITLES, strict=True)):
        top = TOP + index * BLOCK
        c.text(LEFT, top + 1.5 * CELL_H, title, TITLE)
        augmented(c, MATRIX_X, top, _rows(step), marks=_marks(step, n), widths=widths)
        for line, text in enumerate(_multipliers(step)):
            note(c, NOTES_X, top + (line + 1) * CELL_H, text)
    return c.render()
