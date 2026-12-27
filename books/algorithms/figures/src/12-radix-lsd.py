"""Capítulo 12: radix sort LSD en base 10, una pasada estable por cifra."""

from figures.dsa_sort import Step, array_steps, steps_height
from figures.style import ACCENT
from figures.svg import Canvas

DATA = [170, 45, 75, 90, 802, 24, 2, 66]
LABEL_W = 120
CELL_W = 48
NAMES = ["unidades", "decenas", "centenas"]


POWERS = (1, 10, 100)


def digit(x: int, d: int) -> int:
    return (x // POWERS[d]) % 10


def steps() -> list[Step]:
    rows = [Step("entrada", [str(v) for v in DATA])]
    a = list(DATA)
    for d, name in enumerate(NAMES):
        a = sorted(a, key=lambda x: digit(x, d))   # estable, como counting sort
        digits = "".join(str(digit(x, d)) for x in a)
        rows.append(Step(f"por {name}", [str(v) for v in a],
                         dict.fromkeys(range(len(a)), ACCENT) if d == len(NAMES) - 1 else {},
                         note=f"cifras: {digits}"))
    return rows


STEPS = steps()


def draw() -> str:
    c = Canvas(640, steps_height(STEPS) + 12)
    array_steps(c, 0, 6, STEPS, label_w=LABEL_W, cell_w=CELL_W)
    return c.render()
