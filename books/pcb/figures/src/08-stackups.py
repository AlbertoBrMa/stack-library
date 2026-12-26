"""Capítulo 8: la placa de dos capas y el apilado de referencia de cuatro capas."""

from figures.pcb_copper import Layer, stackup
from figures.style import BLUE, MUTE, SMALL_SIZE
from figures.svg import Canvas, TextStyle

MU = "\N{MICRO SIGN}"
X = 170
WIDTH = 260
CU = 12.0


def draw() -> str:
    c = Canvas(640, 420)
    title = TextStyle(anchor="start", weight="600")
    c.text(20, 20, "Dos capas (1,6 mm)", title)
    stackup(
        c,
        X,
        40,
        WIDTH,
        [
            Layer("F (arriba)", f"cobre 35 {MU}m", CU, copper=True),
            Layer("FR-4", "1,53 mm, \N{GREEK SMALL LETTER EPSILON}r = 4,5", 90, copper=False),
            Layer("B (abajo)", f"cobre 35 {MU}m", CU, copper=True),
        ],
    )
    c.text(20, 186, "Cuatro capas, apilado de referencia (1,6 mm)", title)
    centers = stackup(
        c,
        X,
        206,
        WIDTH,
        [
            Layer("L1 señal", f"cobre 35 {MU}m", CU, copper=True),
            Layer("prepreg", "0,20 mm, \N{GREEK SMALL LETTER EPSILON}r = 4,4", 26, copper=False),
            Layer("L2 masa", f"plano, 17,5 {MU}m", CU * 0.6, copper=True),
            Layer("núcleo", "\N{ALMOST EQUAL TO} 1,1 mm", 100, copper=False),
            Layer("L3 alimentación", f"plano, 17,5 {MU}m", CU * 0.6, copper=True),
            Layer("prepreg", "0,20 mm, \N{GREEK SMALL LETTER EPSILON}r = 4,4", 26, copper=False),
            Layer("L4 señal", f"cobre 35 {MU}m", CU, copper=True),
        ],
    )
    note = TextStyle(size=SMALL_SIZE, color=BLUE)
    mid = X + WIDTH / 2
    c.text(mid, centers[1], "L1 tiene la masa a 0,20 mm", note)
    c.text(mid, centers[5], "L4 tiene la alimentación a 0,20 mm", note)
    c.text(mid, centers[3], "gruesos no a escala", TextStyle(size=SMALL_SIZE, color=MUTE))
    return c.render()
