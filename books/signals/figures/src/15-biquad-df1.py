"""Capítulo 15: biquad en forma directa I (dos retardos de entrada, dos de salida, una suma)."""

from figures.blocks import BlockDiagram
from figures.style import ACCENT, MUTE, PLAIN, WARM

W = 640
SUM_X = 300
ROWS = (60, 150, 240)


def draw() -> str:
    d = BlockDiagram(W, 340)
    total = d.box(SUM_X, 40, 60, 240, "Σ", tone=ACCENT)
    left_x, right_x = 40, 560
    d.label(left_x - 26, ROWS[0] - 16, "x[n]", anchor="start", mono=True, size=14)
    d.label(right_x + 6, ROWS[0] - 16, "y[n]", anchor="start", mono=True, size=14)
    d.line((14, ROWS[0]), (left_x, ROWS[0]))
    d.arrow((SUM_X + 60, ROWS[0]), (right_x + 50, ROWS[0]))
    for side in ("x", "y"):
        tap = left_x if side == "x" else right_x
        for k in range(2):
            y0, y1 = ROWS[k], ROWS[k + 1]
            delay = d.box(tap - 26, (y0 + y1) / 2 - 16, 52, 32, "z⁻¹", tone=PLAIN, mono=True)
            d.arrow((tap, y0), delay.top())
            d.line(delay.bottom(), (tap, y1))
        for k, y in enumerate(ROWS):
            if side == "x":
                coef = d.box(130, y - 18, 70, 36, f"b{k}", tone=WARM, mono=True)
                d.line((tap, y), coef.left())
                d.arrow(coef.right(), (SUM_X, y))
            elif k > 0:
                coef = d.box(420, y - 18, 70, 36, f"\N{MINUS SIGN}a{k}", tone=WARM, mono=True)
                d.line((tap, y), coef.right())
                d.arrow(coef.left(), (SUM_X + 60, y))
    d.label(total.center[0], 306, "acumulador de 32 bits; la salida se redondea a 16",
            color=MUTE)
    return d.svg()
