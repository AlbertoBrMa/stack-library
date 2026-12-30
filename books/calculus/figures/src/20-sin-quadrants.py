"""Capítulo 20: los cuatro cuadrantes de la reducción del seno y el coseno."""

import cmath
import math
from typing import Final

from figures.calc_common import arc_points
from figures.calc_series_complex import ComplexPlane
from figures.style import BLUE, BLUE_BG, INK, MUTE, SMALL_SIZE, YEL
from figures.svg import Canvas, TextStyle

M: Final = "\N{MINUS SIGN}"
SECTORS: Final = (
    ("k mod 4 = 0", "sin x = sin r", "cos x = cos r"),
    ("k mod 4 = 1", "sin x = cos r", f"cos x = {M}sin r"),
    ("k mod 4 = 2", f"sin x = {M}sin r", f"cos x = {M}cos r"),
    ("k mod 4 = 3", f"sin x = {M}cos r", "cos x = sin r"),
)
LABEL_RADII: Final = (1.95, 1.62, 1.95, 1.62)
SHADE_STEPS: Final = 30
LINE_GAP: Final = 16
EXAMPLE: Final = math.pi / 2 + 0.5     # un x del cuadrante 1, con r = 0,5


def sector_label(c: Canvas, plane: ComplexPlane, k: int) -> None:
    x, y = plane.px(cmath.rect(LABEL_RADII[k], k * math.pi / 2))
    title, sine, cosine = SECTORS[k]
    c.text(x, y - LINE_GAP, title, TextStyle(size=SMALL_SIZE, color=BLUE, weight="bold"))
    c.text(x, y, sine, TextStyle(size=SMALL_SIZE, color=INK))
    c.text(x, y + LINE_GAP, cosine, TextStyle(size=SMALL_SIZE, color=INK))


def draw() -> str:
    c = Canvas(640, 520)
    plane = ComplexPlane(320, 260, 120, 1.25)
    corners = [plane.px(cmath.rect(1.0, math.pi / 4 + k * math.pi / 2)) for k in range(4)]
    arc = [complex(x, y) for x, y in arc_points(1.0, -math.pi / 4, math.pi / 4, SHADE_STEPS)]
    c.polygon([plane.px(z) for z in (0j, *arc)], fill=BLUE_BG)
    plane.axes(c)
    plane.circle(c, 1.0, color=MUTE, dashed=False)
    for corner in corners:
        c.line([plane.px(0j), corner], color=MUTE, dashed=True)
    for k in range(4):
        sector_label(c, plane, k)
    plane.vector(c, cmath.rect(1.0, EXAMPLE), color=YEL)
    plane.arc(c, 0.45, math.pi / 2, EXAMPLE, color=YEL)
    plane.label(c, cmath.rect(1.0, EXAMPLE), "x", color=YEL, anchor="end", offset=(-6, -4))
    plane.label(c, cmath.rect(0.5, (math.pi / 2 + EXAMPLE) / 2), "r", color=YEL,
                anchor="end", offset=(-4, -2))
    plane.label(c, cmath.rect(0.98, 0.0), "|r| ≤ π/4", color=BLUE, anchor="end", offset=(-6, -12))
    return c.render()
