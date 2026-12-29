"""Capítulo 18: el condensador que se carga y las dos superficies de la ley de Ampère."""

from typing import Final

from figures.em_induction import field_marks, label
from figures.style import BLUE, BLUE_BG, INK, MUTE, STROKE, THIN, YEL, YEL_BG, Tone
from figures.svg import Canvas

AXIS_Y: Final = 170.0
PLATE_L: Final = 300.0                  # x de la placa izquierda
PLATE_R: Final = 350.0
PLATE_HALF: Final = 90.0
WIRE_IN: Final = 30.0
WIRE_OUT: Final = 560.0
LOOP_X: Final = 170.0                   # la circunferencia C, vista de lado (una elipse)
LOOP_RX: Final = 14.0
LOOP_RY: Final = 48.0
E_ROWS: Final = (-60.0, -20.0, 20.0, 60.0)
B_XS: Final = (318.0, 332.0)
B_YS: Final = (-80.0, -40.0)
MARK: Final = 3.5
BAG_CLEARANCE: Final = 25.0          # la bolsa rodea el borde de la placa
GAP_TONE: Final = Tone(BLUE_BG, BLUE_BG)


def plates(c: Canvas) -> None:
    for x in (PLATE_L, PLATE_R):
        c.line([(x, AXIS_Y - PLATE_HALF), (x, AXIS_Y + PLATE_HALF)], color=INK, width=4)
    c.line([(WIRE_IN, AXIS_Y), (PLATE_L, AXIS_Y)], color=INK, width=STROKE)
    c.line([(PLATE_R, AXIS_Y), (WIRE_OUT, AXIS_Y)], color=INK, width=STROKE)
    c.arrow([(WIRE_IN + 20, AXIS_Y), (WIRE_IN + 70, AXIS_Y)], color=YEL, width=2.5)
    label(c, WIRE_IN + 45, AXIS_Y - 14, "I", color=YEL)
    c.arrow([(WIRE_OUT - 70, AXIS_Y), (WIRE_OUT - 20, AXIS_Y)], color=YEL, width=2.5)
    label(c, WIRE_OUT - 45, AXIS_Y - 14, "I", color=YEL)
    for dy in E_ROWS:
        c.arrow([(PLATE_L + 6, AXIS_Y + dy), (PLATE_R - 6, AXIS_Y + dy)], color=BLUE, width=THIN)
    label(c, PLATE_R + 50, AXIS_Y - PLATE_HALF + 10, "E crece", color=BLUE, small=True)


def surfaces(c: Canvas) -> None:
    top, bottom = AXIS_Y - LOOP_RY, AXIS_Y + LOOP_RY
    c.ellipse(LOOP_X, AXIS_Y, LOOP_RX, LOOP_RY, fill=YEL_BG, stroke=INK)
    label(c, LOOP_X - 34, AXIS_Y - LOOP_RY + 6, "S1", small=True)
    label(c, LOOP_X, bottom + 16, "C", color=INK)
    high, low = AXIS_Y - PLATE_HALF - BAG_CLEARANCE, AXIS_Y + PLATE_HALF + BAG_CLEARANCE
    inside = (PLATE_L + PLATE_R) / 2
    bag = (f"M {LOOP_X} {top} C {PLATE_L - 60} {high} {inside - 10} {high} {inside} {high + 10} "
           f"L {inside} {low - 10} C {inside - 10} {low} {PLATE_L - 60} {low} {LOOP_X} {bottom}")
    c.path(bag, fill="none", stroke=MUTE, width=STROKE)
    label(c, PLATE_L - 70, AXIS_Y - PLATE_HALF - 18, "S2", color=MUTE, small=True)


def draw() -> str:
    c = Canvas(590, 360)
    c.rect(PLATE_L, AXIS_Y - PLATE_HALF, PLATE_R - PLATE_L, 2 * PLATE_HALF, tone=GAP_TONE,
           radius=0, width=0)
    plates(c)
    surfaces(c)
    field_marks(c, B_XS, [AXIS_Y + y for y in B_YS], into=False, r=MARK)
    field_marks(c, B_XS, [AXIS_Y - y for y in B_YS], into=True, r=MARK)
    label(c, PLATE_R + 70, AXIS_Y + PLATE_HALF - 10, "B entre las placas", color=INK,
          small=True)
    label(c, 295, 345, "S1 corta el cable (pasa I); S2 pasa entre las placas (solo pasa ∂D/∂t)",
          color=MUTE, small=True)
    return c.render()
