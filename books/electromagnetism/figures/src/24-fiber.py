"""Capítulo 24: una fibra de salto de índice (índices exagerados para que se vea el zigzag)."""

import math

from figures.em_model_waves import snell
from figures.style import BLUE, BLUE_BG, INK, MUTE, SMALL_SIZE, THIN, YEL, YEL_BG
from figures.svg import Canvas, Point, TextStyle

N_CORE, N_CLAD = 1.5, 1.3      # exagerados: NA = 0,75
END_X, RIGHT = 150.0, 620.0
AXIS_Y, CORE_HALF, CLAD_HALF = 150.0, 40.0, 80.0
GUIDED_DEG, LOST_DEG = 35.0, 62.0
RAY_IN = 110.0


def bounce(start: Point, angle: float) -> list[Point]:
    """Zigzag dentro del núcleo desde `start`, con `angle` (rad) respecto al eje."""
    pts, (x, y), up = [start], start, True
    while x < RIGHT:
        target = AXIS_Y - CORE_HALF if up else AXIS_Y + CORE_HALF
        next_x = x + abs(target - y) / math.tan(angle)
        if next_x > RIGHT:
            pts.append((RIGHT, y + (target - y) * (RIGHT - x) / (next_x - x)))
            break
        x, y = next_x, target
        pts.append((x, y))
        up = not up
    return pts


def entry(c: Canvas, outside_deg: float, color: str) -> tuple[Point, float]:
    inside = snell(1.0, N_CORE, math.radians(outside_deg)) or 0.0
    start = (END_X, AXIS_Y)
    origin = (END_X - RAY_IN * math.cos(math.radians(outside_deg)),
              AXIS_Y + RAY_IN * math.sin(math.radians(outside_deg)))
    c.line([origin, start], color=color)
    return start, inside


def draw() -> str:
    c = Canvas(640, 300)
    c.polygon([(END_X, AXIS_Y - CLAD_HALF), (RIGHT, AXIS_Y - CLAD_HALF),
               (RIGHT, AXIS_Y + CLAD_HALF), (END_X, AXIS_Y + CLAD_HALF)], fill=YEL_BG)
    c.polygon([(END_X, AXIS_Y - CORE_HALF), (RIGHT, AXIS_Y - CORE_HALF),
               (RIGHT, AXIS_Y + CORE_HALF), (END_X, AXIS_Y + CORE_HALF)], fill=BLUE_BG)
    c.line([(END_X, AXIS_Y - CLAD_HALF), (END_X, AXIS_Y + CLAD_HALF)], color=INK)
    accept = math.degrees(math.asin(math.sqrt(N_CORE**2 - N_CLAD**2)))
    for sign in (1, -1):
        far = (END_X - RAY_IN * math.cos(math.radians(accept)),
               AXIS_Y + sign * RAY_IN * math.sin(math.radians(accept)))
        c.line([(END_X, AXIS_Y), far], color=MUTE, width=THIN, dashed=True)
    start, inside = entry(c, GUIDED_DEG, BLUE)
    c.arrow(bounce(start, inside), color=BLUE)
    start, inside = entry(c, LOST_DEG, YEL)
    hit = (END_X + CORE_HALF / math.tan(inside), AXIS_Y - CORE_HALF)
    escape = snell(N_CORE, N_CLAD, math.pi / 2 - inside) or 0.0
    out = (hit[0] + CORE_HALF * math.tan(escape), AXIS_Y - CLAD_HALF)
    c.arrow([start, hit, out], color=YEL)
    small_end = TextStyle(anchor="end", size=SMALL_SIZE)
    c.text(RIGHT - 6, AXIS_Y - CLAD_HALF + 14, "revestimiento, n2", small_end)
    c.text(RIGHT - 6, AXIS_Y + 24, "núcleo, n1", small_end)
    c.text(60, 40, "aire", TextStyle(anchor="start"))
    c.text(20, 270, "cono de aceptación θa: sen θa = NA = √(n1² \u2212 n2²)",
           TextStyle(anchor="start", size=SMALL_SIZE))
    c.text(RIGHT, 30, "índices exagerados para que se vea el zigzag",
           TextStyle(size=SMALL_SIZE, anchor="end", color=MUTE))
    return c.render()
