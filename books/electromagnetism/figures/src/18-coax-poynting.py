"""Capítulo 18: el vector de Poynting en un coaxial que lleva energía de una fuente a una carga."""

from typing import Final

from figures.em_induction import field_marks, label, meter, resistor, wire
from figures.style import BLUE, BLUE_BG, INK, MUTE, YEL, Tone
from figures.svg import Canvas

AXIS_Y: Final = 160.0
CORE_HALF: Final = 7.0                  # semigrosor del conductor interior, px
SHIELD_GAP: Final = 85.0                # del eje a la cara interior de la malla, px
SHIELD_W: Final = 8.0
X_START: Final = 110.0
X_END: Final = 490.0
SOURCE_X: Final = 60.0
LOAD_X: Final = 540.0
E_COLUMNS: Final = (150.0, 450.0)
H_COLUMNS: Final = (205.0, 395.0)
H_OFFSETS: Final = (32.0, 64.0)
S_CENTER: Final = 300.0
S_ROWS: Final = ((20.0, 96.0), (44.0, 60.0), (68.0, 34.0))   # (distancia al eje, longitud), px
MARK: Final = 4.0
DIELECTRIC: Final = Tone(BLUE_BG, BLUE_BG)
METAL: Final = Tone(MUTE, MUTE)


def cable(c: Canvas) -> None:
    length = X_END - X_START
    c.rect(X_START, AXIS_Y - SHIELD_GAP, length, 2 * SHIELD_GAP, tone=DIELECTRIC, radius=0,
           width=0)
    for top in (AXIS_Y - SHIELD_GAP - SHIELD_W, AXIS_Y + SHIELD_GAP):
        c.rect(X_START, top, length, SHIELD_W, tone=METAL, radius=0, width=0)
    c.rect(X_START, AXIS_Y - CORE_HALF, length, 2 * CORE_HALF, tone=METAL, radius=0, width=0)
    label(c, X_START + 40, AXIS_Y - SHIELD_GAP - SHIELD_W - 14, "malla", color=MUTE, small=True)
    label(c, X_END - 50, AXIS_Y - SHIELD_GAP - SHIELD_W - 14, "dieléctrico", color=BLUE,
          small=True)


def ends(c: Canvas) -> None:
    shield = AXIS_Y + SHIELD_GAP + SHIELD_W / 2
    middle = (AXIS_Y + shield) / 2
    wire(c, [(X_START, AXIS_Y), (SOURCE_X, AXIS_Y), (SOURCE_X, middle)])
    wire(c, [(X_START, shield), (SOURCE_X, shield), (SOURCE_X, middle)])
    meter(c, SOURCE_X, middle, "~")
    label(c, SOURCE_X, shield + 20, "fuente", small=True)
    wire(c, [(X_END, AXIS_Y), (LOAD_X, AXIS_Y)])
    wire(c, [(X_END, shield), (LOAD_X, shield)])
    resistor(c, (LOAD_X, AXIS_Y), (LOAD_X, shield))
    label(c, LOAD_X, shield + 20, "carga", small=True)


def fields(c: Canvas) -> None:
    reach = SHIELD_GAP - 6
    for x in E_COLUMNS:
        for sign in (-1, 1):
            c.arrow([(x, AXIS_Y + sign * (CORE_HALF + 4)), (x, AXIS_Y + sign * reach)],
                    color=BLUE, width=1.2)
    label(c, E_COLUMNS[0] + 12, AXIS_Y - SHIELD_GAP + 14, "E", color=BLUE)
    field_marks(c, H_COLUMNS, [AXIS_Y - d for d in H_OFFSETS], into=False, r=MARK)
    field_marks(c, H_COLUMNS, [AXIS_Y + d for d in H_OFFSETS], into=True, r=MARK)
    label(c, H_COLUMNS[0] + 16, AXIS_Y - H_OFFSETS[1], "H", color=INK)
    for distance, length in S_ROWS:
        for sign in (-1, 1):
            y = AXIS_Y + sign * distance
            c.arrow([(S_CENTER - length / 2, y), (S_CENTER + length / 2, y)], color=YEL,
                    width=3.0)
    label(c, S_CENTER - S_ROWS[0][1] / 2 - 14, AXIS_Y - S_ROWS[0][0], "S", color=YEL)


def draw() -> str:
    c = Canvas(590, 300)
    cable(c)
    ends(c)
    fields(c)
    label(c, 300, 285, "S = E \u00d7 H: en el dieléctrico, de la fuente a la carga", color=MUTE,
          small=True)
    return c.render()
