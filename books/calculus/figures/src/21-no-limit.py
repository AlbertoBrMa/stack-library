"""Capítulo 21: las curvas de nivel de x·y/(x² + y²) son rectas que se juntan en el origen."""

import math
from typing import Final

from figures.plot_axes import Plot, decimal
from figures.style import BG, BLUE, INK, MUTE, SMALL_SIZE, THIN, YEL, Tone
from figures.svg import Canvas, TextStyle

SIZE: Final = 420.0
SPAN: Final = (-1.0, 1.0)
PLOT: Final = Plot(30.0, 30.0, 360.0, 360.0, SPAN, SPAN)
LEVELS: Final = (0.0, 0.3, 0.4, 0.5, -0.3, -0.4, -0.5)
GAP: Final = 0.06         # las rectas no llegan al origen, donde la función no está definida
REACH: Final = 1.0        # hasta dónde llegan, en la coordenada mayor
LABEL_PX: Final = 16.0    # px más allá del final de la recta
HOLE_R: Final = 4.0
FRAME: Final = Tone("none", MUTE)
AXIS_NAME_AT: Final = (0.93, 0.07)   # nombre del eje x; el del y, con las coordenadas al revés


def slopes(level: float) -> list[float]:
    """Pendientes m con m/(1 + m²) = nivel: las dos raíces de nivel·m² - m + nivel = 0."""
    if level == 0:
        return [0.0, math.inf]
    root = math.sqrt(1 - 4 * level * level)
    return sorted({(1 - root) / (2 * level), (1 + root) / (2 * level)})


def direction(m: float) -> tuple[float, float]:
    if math.isinf(m):
        return 0.0, 1.0
    scale = max(1.0, abs(m))
    return 1 / scale, m / scale


def color_of(level: float) -> str:
    if level == 0:
        return MUTE
    return BLUE if level > 0 else YEL


def ray_pair(c: Canvas, level: float, m: float) -> None:
    ux, uy = direction(m)
    if ux < 0 or (ux == 0 and uy < 0):
        ux, uy = -ux, -uy
    for sign in (1, -1):
        start = PLOT.px(sign * ux * GAP, sign * uy * GAP)
        end = PLOT.px(sign * ux * REACH, sign * uy * REACH)
        c.line([start, end], color=color_of(level))
    x, y = PLOT.px(ux * REACH, uy * REACH)
    if abs(ux) >= 1:
        x += LABEL_PX
    if abs(uy) >= 1:
        y -= math.copysign(LABEL_PX, uy)
    c.text(x, y, decimal(level), TextStyle(size=SMALL_SIZE, color=INK))


def draw() -> str:
    c = Canvas(SIZE, SIZE)
    c.rect(PLOT.left, PLOT.top, PLOT.width, PLOT.height, tone=FRAME, radius=0, width=THIN)
    name = TextStyle(size=SMALL_SIZE, color=MUTE, italic=True)
    for (x, y), text in ((AXIS_NAME_AT, "x"), (AXIS_NAME_AT[::-1], "y")):
        c.text(*PLOT.px(x, y), text, name)
    for level in LEVELS:
        for m in slopes(level):
            ray_pair(c, level, m)
    c.circle(*PLOT.px(0.0, 0.0), HOLE_R, fill=BG, stroke=INK)
    return c.render()
