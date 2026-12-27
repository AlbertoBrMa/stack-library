"""Capítulo 24: el par más cercano y la franja alrededor de la recta divisoria."""

import itertools
import math

from figures.style import BLUE, BLUE_BG, INK, MUTE, SMALL_SIZE, YEL, Tone
from figures.svg import Canvas, TextStyle

LEFT = [(1.0, 1.5), (2.2, 4.4), (1.4, 6.0), (3.0, 2.6), (4.0, 5.2), (3.3, 6.6), (2.7, 1.3)]
RIGHT = [(6.3, 1.4), (7.6, 3.2), (8.4, 6.0), (6.4, 6.3), (9.0, 2.2), (7.2, 5.2)]
CROSS = ((4.6, 3.7), (5.4, 3.3))
X_CUT = 5.0
SCALE = 56
ORIGIN = (40, 450)


def px(p: tuple[float, float]) -> tuple[float, float]:
    return ORIGIN[0] + p[0] * SCALE, ORIGIN[1] - p[1] * SCALE


def closest(points: list[tuple[float, float]]) -> tuple[tuple[float, float], ...]:
    return min(itertools.combinations(points, 2), key=lambda pq: math.dist(*pq))


def draw() -> str:
    c = Canvas(620, 490)
    left, right = [*LEFT, CROSS[0]], [*RIGHT, CROSS[1]]
    best_l, best_r = closest(LEFT), closest(RIGHT)
    d = min(math.dist(*best_l), math.dist(*best_r))
    x0, y_top = px((X_CUT - d, 7.2))
    x1, y_bottom = px((X_CUT + d, 0.6))
    c.rect(x0, y_top, x1 - x0, y_bottom - y_top, tone=Tone(BLUE_BG, BLUE_BG), radius=0, width=0)
    c.line([px((X_CUT, 7.4)), px((X_CUT, 0.4))], color=INK, dashed=True)
    c.text(*px((X_CUT, 7.6)), "x = 5", TextStyle(size=SMALL_SIZE, color=MUTE))
    c.text((x0 + x1) / 2, y_bottom + 16, "franja de anchura 2d",
           TextStyle(size=SMALL_SIZE, color=BLUE))
    for pair in (best_l, best_r):
        c.line([px(pair[0]), px(pair[1])], color=BLUE, width=3)
        mid = px(((pair[0][0] + pair[1][0]) / 2, (pair[0][1] + pair[1][1]) / 2))
        c.text(mid[0] + 10, mid[1] - 10, "d", TextStyle(size=SMALL_SIZE, color=BLUE))
    c.line([px(CROSS[0]), px(CROSS[1])], color=YEL, width=3)
    c.text(px(CROSS[1])[0] + 10, px(CROSS[1])[1] + 16, "< d",
           TextStyle(size=SMALL_SIZE, color=YEL, anchor="start", weight="600"))
    for p in left + right:
        inside = abs(p[0] - X_CUT) < d
        c.circle(*px(p), 5, fill=INK if inside else MUTE)
    return c.render()
