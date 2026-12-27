"""Capítulo 11: la partición de Lomuto de 7, 2, 9, 4, 1, 8, 5 con el último como pivote."""

from figures.dsa_sort import Step, array_steps, steps_height
from figures.style import ACCENT, SOLID, WARM, Tone
from figures.svg import Canvas

LABEL_W = 92
CELL_W = 42


def tones(less: range, geq: range, pivot: int) -> dict[int, Tone]:
    out: dict[int, Tone] = dict.fromkeys(less, ACCENT)
    out.update(dict.fromkeys(geq, WARM))
    out[pivot] = SOLID
    return out


def row(label: str, values: list[int], out: dict[int, Tone], pointers: dict[int, str],
        note: str, *, indices: bool = False) -> Step:
    return Step(label, [str(v) for v in values], out, pointers, note, indices=indices)


STEPS = [
    row("inicio", [7, 2, 9, 4, 1, 8, 5], tones(range(0), range(0), 6),
        {0: "i, j", 6: "pivote"}, "nada decidido", indices=True),
    row("en j = 4", [2, 4, 9, 7, 1, 8, 5], tones(range(2), range(2, 4), 6),
        {2: "i", 4: "j"}, "1 < 5: cambia a[2] y a[4]"),
    row("fin del bucle", [2, 4, 1, 7, 9, 8, 5], tones(range(3), range(3, 6), 6),
        {3: "i"}, "menores | mayores o iguales"),
    row("final", [2, 4, 1, 5, 9, 8, 7], tones(range(3), range(4, 7), 3),
        {3: "pivote"}, "el 5 ya está en su sitio"),
]


def draw() -> str:
    c = Canvas(640, steps_height(STEPS) + 12)
    array_steps(c, 0, 6, STEPS, label_w=LABEL_W, cell_w=CELL_W)
    return c.render()
