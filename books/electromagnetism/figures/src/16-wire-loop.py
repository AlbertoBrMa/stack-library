"""Capítulo 16: el flujo de un hilo recto a través de una espira rectangular, tira a tira."""

import math
from typing import Final

from figures.em_induction import field_marks, label
from figures.style import BLUE, BLUE_BG, INK, MUTE, STROKE, THIN, YEL
from figures.svg import Canvas

SCALE: Final = 9.0                       # px por milímetro
WIRE_X: Final = 70.0
TOP: Final = 50.0
D_MM, W_MM, L_MM = 5.0, 20.0, 30.0        # los del ejemplo del capítulo
COLUMNS: Final = 7                        # columnas de cruces, con separación proporcional a rho
ROWS: Final = 8
STRIP_AT: Final = 0.45                    # posición de la tira d(rho), en fracción del ancho
STRIP_PX: Final = 12.0
MARK: Final = 3.5


def mark_columns(left: float, width: float) -> list[float]:
    """Columnas equiespaciadas en ln(rho): más juntas cerca del hilo, donde B es mayor."""
    lo, hi = math.log(D_MM), math.log(D_MM + W_MM)
    rhos = [math.exp(lo + (hi - lo) * (k + 0.5) / COLUMNS) for k in range(COLUMNS)]
    return [WIRE_X + rho * SCALE for rho in rhos if WIRE_X + rho * SCALE < left + width]


def draw() -> str:
    c = Canvas(480, 395)
    left, width, height = WIRE_X + D_MM * SCALE, W_MM * SCALE, L_MM * SCALE
    bottom = TOP + height
    c.arrow([(WIRE_X, bottom + 30), (WIRE_X, TOP - 30)], color=YEL, width=2.5)
    label(c, WIRE_X - 14, TOP - 20, "I", color=YEL)
    strip_x = left + STRIP_AT * width
    c.polygon([(strip_x, TOP), (strip_x + STRIP_PX, TOP), (strip_x + STRIP_PX, bottom),
               (strip_x, bottom)], fill=BLUE_BG)
    ys = [TOP + height * (k + 0.5) / ROWS for k in range(ROWS)]
    field_marks(c, mark_columns(left, width), ys, into=True, r=MARK)
    c.line([(left, TOP), (left + width, TOP), (left + width, bottom), (left, bottom), (left, TOP)],
           color=BLUE, width=STROKE)
    dim_y = bottom + 22
    c.arrow([(WIRE_X, dim_y), (left, dim_y)], color=MUTE, width=THIN, start=True)
    label(c, (WIRE_X + left) / 2, dim_y + 14, "d", color=MUTE, small=True)
    c.arrow([(left, dim_y), (left + width, dim_y)], color=MUTE, width=THIN, start=True)
    label(c, left + width / 2, dim_y + 14, "w", color=MUTE, small=True)
    c.arrow([(left + width + 18, TOP), (left + width + 18, bottom)], color=MUTE, width=THIN,
            start=True)
    label(c, left + width + 28, TOP + height / 2, "L", color=MUTE, small=True)
    label(c, strip_x + STRIP_PX / 2, TOP - 12, "d\u03c1", color=BLUE, small=True)
    c.arrow([(WIRE_X, TOP + height * 0.92), (strip_x, TOP + height * 0.92)], color=BLUE,
            width=THIN)
    label(c, (WIRE_X + strip_x) / 2, TOP + height * 0.92 - 10, "\u03c1", color=BLUE, small=True)
    c.arrow([(left + width + 45, TOP + height / 2), (left + width + 95, TOP + height / 2)],
            color=INK)
    label(c, left + width + 70, TOP + height / 2 - 14, "v")
    label(c, left + width / 2, bottom + 58,
          "B entra en el papel (cruces), más intenso cerca del hilo", color=MUTE, small=True)
    return c.render()
