"""Capítulo 16: el campo eléctrico inducido por un B que crece dentro de un solenoide largo."""

import math
from typing import Final

from figures.em_fields import Grid, arrow_grid, current_mark, tag
from figures.plot_axes import Plot
from figures.style import BLUE, BLUE_BG, INK, MUTE, SMALL_SIZE, THIN, YEL
from figures.svg import Canvas, TextStyle

WIDTH: Final = 560.0
HEIGHT: Final = 380.0
NOTE_H: Final = 30.0
SPAN_X: Final = (-3.3, 3.3)
SPAN_Y: Final = (-2.2, 2.2)
RADIUS: Final = 1.0                    # radio del solenoide (unidad de longitud de la figura)
PATH_R: Final = 2.0                    # camino de integración
ARROWS: Final = Grid(-3.0, 3.0, -2.0, 2.0, 13, 9)
DOTS: Final = ((-0.25, -0.25), (0.25, -0.25), (-0.25, 0.25), (0.25, 0.25), (-0.75, 0.25),
                (0.75, -0.25), (-0.25, 0.75), (0.25, -0.75))
DOT_R: Final = 4.0
CIRCLE_STEPS: Final = 120


def induced(x: float, y: float) -> tuple[float, float]:
    """E de un B uniforme que crece dentro de rho < RADIUS: horario, ∝ rho dentro y 1/rho fuera."""
    rho = math.hypot(x, y)
    if rho == 0:
        return 0.0, 0.0
    size = rho if rho < RADIUS else RADIUS**2 / rho
    return size * y / rho, -size * x / rho


def circle(c: Canvas, plot: Plot, r: float, *, color: str, dashed: bool) -> None:
    pts = [plot.px(r * math.cos(2 * math.pi * k / CIRCLE_STEPS),
                   r * math.sin(2 * math.pi * k / CIRCLE_STEPS)) for k in range(CIRCLE_STEPS + 1)]
    c.line(pts, color=color, width=THIN if dashed else 1.5, dashed=dashed)


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT + NOTE_H)
    plot = Plot(0, 0, WIDTH, HEIGHT, SPAN_X, SPAN_Y)
    cx, cy = plot.px(0, 0)
    c.circle(cx, cy, plot.x(RADIUS) - cx, fill=BLUE_BG, stroke=INK)
    for x, y in DOTS:
        current_mark(c, *plot.px(x, y), into=False, r=DOT_R, fill="none")
    arrow_grid(c, plot, induced, ARROWS, color=BLUE, log=False)
    circle(c, plot, PATH_R, color=MUTE, dashed=True)
    tag(c, plot, 1.55, 1.55, "camino", MUTE)
    tag(c, plot, 2.75, 0.3, "E", BLUE)
    c.text(WIDTH / 2, HEIGHT + NOTE_H / 2, "B sale del papel y crece dentro del círculo (puntos)",
           TextStyle(color=YEL, size=SMALL_SIZE))
    return c.render()
