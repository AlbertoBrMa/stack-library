"""Capítulo 3: árbol de probabilidades de la prueba de placas (ICT)."""

from fractions import Fraction
from typing import Final

from figures.blocks import BlockDiagram, Box
from figures.plot_axes import decimal
from figures.style import ACCENT, BLUE, INK, MUTE, PLAIN, SMALL_SIZE, Tone
from figures.svg import TextStyle

P_DEFECTIVE: Final = Fraction(2, 100)
SENSITIVITY: Final = Fraction(95, 100)
FALSE_ALARM: Final = Fraction(3, 100)
WIDTH: Final = 640.0
HEIGHT: Final = 340.0
BOX_H: Final = 34.0
ROOT: Final = (10.0, 80.0)
STATE_X: Final = 160.0
STATE_W: Final = 110.0
LEAF_X: Final = 360.0
LEAF_W: Final = 130.0
RESULT_X: Final = 515.0
STATE_Y: Final = (75.0, 235.0)
LEAF_DY: Final = 40.0
LABEL_PAD: Final = 4.0
SUM_Y: Final = 326.0


def branch(d: BlockDiagram, a: Box, b: Box, p: Fraction) -> None:
    start, end = a.right(), b.left()
    d.arrow(start, end)
    mid = ((start[0] + end[0]) / 2, (start[1] + end[1]) / 2 - LABEL_PAD)
    up = end[1] < start[1]
    d.canvas.backdrop(mid[0] - 16, mid[1] - 9, 32, 16, radius=3)
    d.label(mid[0], mid[1], decimal(float(p)), color=INK if up else MUTE, mono=True)


def leaves(d: BlockDiagram, parent: Box, y: float, p_parent: Fraction, p_flag: Fraction) -> None:
    for k, (name, p) in enumerate((("marcada mala", p_flag), ("marcada buena", 1 - p_flag))):
        flagged = k == 0
        tone: Tone = ACCENT if flagged else PLAIN
        leaf = d.box(LEAF_X, y + (k - 0.5) * 2 * LEAF_DY - BOX_H / 2, LEAF_W, BOX_H, name,
                     tone=tone)
        branch(d, parent, leaf, p)
        style = TextStyle(anchor="start", size=SMALL_SIZE, color=BLUE if flagged else MUTE,
                          mono=True)
        d.canvas.text(RESULT_X, leaf.center[1], f"= {decimal(float(p_parent * p))}", style)


def draw() -> str:
    d = BlockDiagram(WIDTH, HEIGHT)
    root = d.box(ROOT[0], (STATE_Y[0] + STATE_Y[1]) / 2 - BOX_H / 2, 90.0, BOX_H, "placa")
    for name, y, p, p_flag in (("defectuosa", STATE_Y[0], P_DEFECTIVE, SENSITIVITY),
                               ("buena", STATE_Y[1], 1 - P_DEFECTIVE, FALSE_ALARM)):
        state = d.box(STATE_X, y - BOX_H / 2, STATE_W, BOX_H, name)
        branch(d, root, state, p)
        leaves(d, state, y, p, p_flag)
    flagged = P_DEFECTIVE * SENSITIVITY + (1 - P_DEFECTIVE) * FALSE_ALARM
    d.label(RESULT_X - 10, SUM_Y, f"marcadas malas: {decimal(float(flagged))}", color=BLUE,
            weight="600")
    return d.svg()
