"""Capítulo 9: traza de la búsqueda binaria de 23 con el intervalo semiabierto [lo, hi)."""

from figures.dsa_sort import Step, array_steps, steps_height
from figures.style import ACCENT, MUTED, WARM, Tone
from figures.svg import Canvas

VALUES = ["2", "5", "8", "12", "16", "23", "23", "38", "56", "72"]
CELL_W = 36
LABEL_W = 70


def tones(lo: int, hi: int, mid: int | None) -> dict[int, Tone]:
    """Gris lo que ya se sabe menor que 23, amarillo lo que se sabe mayor o igual."""
    out: dict[int, Tone] = {i: MUTED for i in range(lo)}
    out.update({i: WARM for i in range(hi, len(VALUES))})
    if mid is not None:
        out[mid] = ACCENT
    return out


STEPS = [
    Step("vuelta 1", VALUES, tones(0, 10, 5), {0: "lo", 5: "mid", 10: "hi"},
         "23 ≥ 23: hi = 5", indices=True),
    Step("vuelta 2", VALUES, tones(0, 5, 2), {0: "lo", 2: "mid", 5: "hi"}, "8 < 23: lo = 3"),
    Step("vuelta 3", VALUES, tones(3, 5, 4), {3: "lo", 4: "mid", 5: "hi"}, "16 < 23: lo = 5"),
    Step("final", VALUES, tones(5, 5, None), {5: "lo = hi"}, "devuelve 5"),
]


def draw() -> str:
    height = steps_height(STEPS)
    c = Canvas(560, height + 20)
    array_steps(c, 0, 10, STEPS, label_w=LABEL_W, cell_w=CELL_W)
    return c.render()
