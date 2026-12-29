"""Capítulo 18: el vector de Poynting entra por la superficie de un hilo con resistencia."""

from typing import Final

from figures.em_induction import field_marks, label
from figures.style import BLUE, INK, MUTE, YEL, YEL_BG, Tone
from figures.svg import Canvas

AXIS_Y: Final = 150.0
WIRE_HALF: Final = 12.0
X_START: Final = 40.0
X_END: Final = 550.0
E_XS: Final = (90.0, 190.0, 290.0, 390.0, 490.0)
E_LEN: Final = 34.0
H_XS: Final = (150.0, 200.0, 390.0, 440.0)
H_GAP: Final = 42.0                     # del eje a las marcas de H, px
S_XS: Final = (240.0, 290.0, 340.0)
S_FAR: Final = 110.0                    # del eje al principio de las flechas de S, px
S_NEAR: Final = WIRE_HALF + 4
MARK: Final = 4.5
WIRE_TONE: Final = Tone(YEL_BG, INK)


def conductor(c: Canvas) -> None:
    c.rect(X_START, AXIS_Y - WIRE_HALF, X_END - X_START, 2 * WIRE_HALF, tone=WIRE_TONE, radius=0)
    for x in E_XS:
        c.arrow([(x - E_LEN / 2, AXIS_Y), (x + E_LEN / 2, AXIS_Y)], color=BLUE, width=1.2)
    label(c, E_XS[0] - E_LEN / 2 - 12, AXIS_Y, "E", color=BLUE, small=True)
    c.arrow([(X_START + 20, AXIS_Y - WIRE_HALF - 16), (X_START + 70, AXIS_Y - WIRE_HALF - 16)],
            color=YEL, width=2.5)
    label(c, X_START + 45, AXIS_Y - WIRE_HALF - 30, "I", color=YEL)


def fields(c: Canvas) -> None:
    field_marks(c, H_XS, [AXIS_Y - H_GAP], into=False, r=MARK)
    field_marks(c, H_XS, [AXIS_Y + H_GAP], into=True, r=MARK)
    label(c, H_XS[0] + 16, AXIS_Y - H_GAP, "H", color=INK)
    for x in S_XS:
        for sign in (-1, 1):
            c.arrow([(x, AXIS_Y + sign * S_FAR), (x, AXIS_Y + sign * S_NEAR)], color=YEL,
                    width=3.0)
    label(c, S_XS[-1] + 18, AXIS_Y - S_FAR + 10, "S", color=YEL)


def draw() -> str:
    c = Canvas(590, 300)
    conductor(c)
    fields(c)
    label(c, 295, 285, "La energía que se disipa entra por la superficie del hilo", color=MUTE,
          small=True)
    return c.render()
