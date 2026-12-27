"""Capítulo 12: counting sort de 2, 5, 3, 0, 2, 3, 0, 3 con claves de 0 a 5."""

from figures.dsa_sort import Step, array_steps, steps_height
from figures.style import ACCENT, WARM
from figures.svg import Canvas

DATA = [2, 5, 3, 0, 2, 3, 0, 3]
K = 6
LABEL_W = 80
GAP = 20


def steps() -> list[Step]:
    counts = [DATA.count(v) for v in range(K)]
    starts = [sum(counts[:v]) for v in range(K)]
    return [
        Step("entrada", [str(v) for v in DATA], note="n = 8"),
        Step("cuenta", [str(x) for x in counts], dict.fromkeys(range(K), WARM),
             note="índice = clave", indices=True),
        Step("inicio", [str(x) for x in starts], dict.fromkeys(range(K), WARM),
             note="sumas acumuladas", indices=True),
        Step("salida", [str(v) for v in sorted(DATA)], dict.fromkeys(range(len(DATA)), ACCENT),
             note="cada x va a inicio[x]", indices=True),
    ]


STEPS = steps()


def draw() -> str:
    c = Canvas(560, steps_height(STEPS, gap=GAP) + 12)
    array_steps(c, 0, 6, STEPS, label_w=LABEL_W, gap=GAP)
    return c.render()
