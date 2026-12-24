"""Capítulo 22: la cadena de confianza de la CA de juguete (hoja, intermedia y raíz)."""

from figures.blocks import BlockDiagram
from figures.style import ACCENT, MUTE, PLAIN, WARM

X, W, H, GAP = 20, 290, 64, 40


def draw() -> str:
    d = BlockDiagram(X + W + 150, 3 * H + 2 * GAP + 20)
    root = d.box(X, 10, W, H, "raíz", ["CN=CA raíz", "autofirmada, en el almacén de confianza"],
                 tone=ACCENT)
    middle = d.box(X, 10 + H + GAP, W, H, "intermedia", ["CN=CA intermedia"], tone=PLAIN)
    leaf = d.box(X, 10 + 2 * (H + GAP), W, H, "hoja", ["CN=localhost"], tone=WARM)
    for lower, upper in ((leaf, middle), (middle, root)):
        d.arrow(lower.top(), upper.bottom())
        d.label(lower.top()[0] + 10, (lower.top()[1] + upper.bottom()[1]) / 2, "firmada por",
                anchor="start")
    d.label(X + W + 14, root.center[1], "la tiene el cliente", anchor="start")
    d.label(X + W + 14, (middle.y + leaf.y + leaf.h) / 2, "las envía el servidor", anchor="start")
    bx = X + W + 6
    d.line((bx - 4, middle.y), (bx, middle.y), (bx, leaf.y + leaf.h), (bx - 4, leaf.y + leaf.h),
           color=MUTE)
    return d.svg()
