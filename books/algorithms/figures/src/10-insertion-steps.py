"""Capítulo 10: la ordenación por inserción de 5, 2, 4, 6, 1, 3, vuelta a vuelta."""

from figures.dsa_sort import Step, array_steps, steps_height
from figures.style import ACCENT, WARM, Tone
from figures.svg import Canvas

START = [5, 2, 4, 6, 1, 3]
LABEL_W = 70


def trace() -> list[Step]:
    """Una fila por vuelta: azul el prefijo ya ordenado, amarillo el elemento recién colocado."""
    a = list(START)
    steps = [Step("inicio", [str(v) for v in a], {0: ACCENT}, note="prefijo ordenado: 5",
                  indices=True)]
    for i in range(1, len(a)):
        x, j = a[i], i
        while j > 0 and x < a[j - 1]:
            a[j] = a[j - 1]
            j -= 1
        a[j] = x
        tones: dict[int, Tone] = {k: ACCENT for k in range(i + 1)}
        tones[j] = WARM
        moved = i - j
        note = f"{x} sube {moved} puesto" + ("" if moved == 1 else "s")
        steps.append(Step(f"i = {i}", [str(v) for v in a], tones, note=note))
    return steps


STEPS = trace()


def draw() -> str:
    c = Canvas(500, steps_height(STEPS) + 12)
    array_steps(c, 0, 6, STEPS, label_w=LABEL_W)
    return c.render()
