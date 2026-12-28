"""Capítulo 13: diagrama fasorial del motor de referencia en el punto nominal."""

import cmath
import math

from figures.mach_induction import InductionMotor
from figures.style import BLUE, INK, MUTE, SMALL_SIZE, YEL
from figures.svg import Canvas, Point, TextStyle

ORIGIN = (40.0, 70.0)
V_SCALE = 1.25     # px por voltio
I_SCALE = 32.0     # px por amperio


def px(z: complex, scale: float) -> Point:
    return (ORIGIN[0] + z.real * scale, ORIGIN[1] - z.imag * scale)


def draw() -> str:
    m = InductionMotor()
    i1, i2 = m.currents(0.035)
    v1 = complex(m.v_phase, 0)
    e1 = v1 - complex(m.r1, m.x1) * i1
    im = e1 / complex(0, m.xm)
    c = Canvas(400, 230)
    c.line([(ORIGIN[0] - 10, ORIGIN[1]), (390, ORIGIN[1])], color=MUTE, width=1.0, dashed=True)
    c.arrow([ORIGIN, px(v1, V_SCALE)], color=INK)
    c.arrow([ORIGIN, px(e1, V_SCALE)], color=MUTE)
    c.arrow([ORIGIN, px(i1, I_SCALE)], color=BLUE)
    c.arrow([ORIGIN, px(i2, I_SCALE)], color=YEL)
    c.arrow([ORIGIN, px(im, I_SCALE)], color=YEL)
    c.line([px(i2, I_SCALE), px(i1, I_SCALE)], color=MUTE, width=1.0, dashed=True)
    small = TextStyle(size=SMALL_SIZE, anchor="start")
    x, y = px(v1, V_SCALE)
    c.text(x - 60, y - 14, "V1 = 230,9 V", small)
    x, y = px(e1, V_SCALE)
    c.text(x + 6, y + 4, "E1 = 213,9 V", TextStyle(size=SMALL_SIZE, anchor="start", color=MUTE))
    x, y = px(i1, I_SCALE)
    c.text(x + 6, y + 6, "I1 = 7,55 A", TextStyle(size=SMALL_SIZE, anchor="start", color=BLUE))
    x, y = px(i2, I_SCALE)
    c.text(x + 6, y + 18, "I2' = 6,79 A", TextStyle(size=SMALL_SIZE, anchor="start", color=YEL))
    x, y = px(im, I_SCALE)
    c.text(x + 8, y, "Im = 2,85 A", TextStyle(size=SMALL_SIZE, anchor="start", color=YEL))
    phi = math.degrees(-cmath.phase(i1))
    label = f"\N{GREEK SMALL LETTER PHI} = {phi:.1f}°".replace(".", ",")
    blue = TextStyle(size=SMALL_SIZE, anchor="start", color=BLUE)
    c.text(ORIGIN[0] + 120, ORIGIN[1] + 30, label, blue)
    return c.render()
