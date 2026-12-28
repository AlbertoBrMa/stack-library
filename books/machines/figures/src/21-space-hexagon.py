"""Capítulo 21: el hexágono de los vectores espaciales y la descomposición de una referencia."""

import math

from figures.geometry import polar
from figures.mach_drives import hexagon, vector
from figures.style import BLUE, MUTE, SMALL_SIZE, YEL
from figures.svg import Canvas, TextStyle

CENTER = (330.0, 260.0)
R = 180.0  # 2/3·Vdc en píxeles
LABELS = ["V1 (100)", "V2 (110)", "V3 (010)", "V4 (011)", "V5 (001)", "V6 (101)"]


def circle(c: Canvas, radius: float, dashed: bool) -> None:
    pts = [polar(CENTER, radius, k) for k in range(0, 361, 4)]
    c.line(pts, color=MUTE, dashed=dashed)


def draw() -> str:
    c = Canvas(660, 520)
    hexagon(c, CENTER, R, LABELS)
    circle(c, R * 0.75, dashed=True)              # Vdc/2
    circle(c, R * math.sqrt(3) / 2, dashed=False)  # Vdc/√3
    c.text(CENTER[0] - 12, CENTER[1] + 16, "V0, V7", TextStyle(size=SMALL_SIZE, anchor="end"))
    theta, v = 25.0, R * 0.8
    t1 = 2 / math.sqrt(3) * v * math.sin(math.radians(60 - theta))
    t2 = 2 / math.sqrt(3) * v * math.sin(math.radians(theta))
    corner = vector(c, CENTER, t1, 0, color=YEL)
    vector(c, corner, t2, 60, color=YEL)
    c.text(CENTER[0] + t1 / 2 + 10, CENTER[1] + 18, "T1/Ts · V1",
           TextStyle(size=SMALL_SIZE, color=YEL))
    mid = polar(corner, t2 / 2, 60)
    c.text(mid[0] + 10, mid[1] + 4, "T2/Ts · V2",
           TextStyle(size=SMALL_SIZE, color=YEL, anchor="start"))
    vector(c, CENTER, v, theta, color=BLUE, label="V_ref", label_gap=26)
    c.text(20, 470, "discontinua: Vdc/2, límite del PWM senoidal",
           TextStyle(size=SMALL_SIZE, anchor="start", color=MUTE))
    c.text(20, 492, "continua: Vdc/√3, límite de la SVPWM (inscrita en el hexágono)",
           TextStyle(size=SMALL_SIZE, anchor="start", color=MUTE))
    return c.render()
