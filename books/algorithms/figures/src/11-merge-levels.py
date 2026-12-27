"""Capítulo 11: mergesort de abajo arriba; cada nivel fusiona grupos del doble de tamaño."""

from figures.dsa_sort import Step, array_steps, steps_height
from figures.style import ACCENT, WARM, Tone
from figures.svg import Canvas

START = [38, 27, 43, 3, 9, 82, 10, 1]
LABEL_W = 70
CELL_W = 42


def level(size: int) -> Step:
    """Los grupos de `size` casillas ya fusionados, alternando azul y amarillo."""
    values: list[int] = []
    for k in range(0, len(START), size):
        values += sorted(START[k:k + size])
    tones: dict[int, Tone] = {i: ACCENT if (i // size) % 2 == 0 else WARM
                              for i in range(len(START))}
    groups = len(START) // size
    note = "8 grupos de 1" if size == 1 else f"{groups} grupo" + ("s" if groups > 1 else "")
    return Step(f"tamaño {size}", [str(v) for v in values], tones, note=note)


STEPS = [level(1), level(2), level(4), level(8)]


def draw() -> str:
    c = Canvas(560, steps_height(STEPS, gap=22) + 12)
    array_steps(c, 0, 6, STEPS, label_w=LABEL_W, cell_w=CELL_W, gap=22)
    return c.render()
