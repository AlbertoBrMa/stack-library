"""Capítulo 8: una línea de campo se dobla al pasar del aire a un dieléctrico de εr = 4."""

import math
from typing import Final

from figures.plot_axes import decimal
from figures.style import ACCENT, BLUE, INK, MUTE, SMALL_SIZE, THIN, YEL
from figures.svg import Canvas, TextStyle

WIDTH: Final = 560.0
HEIGHT: Final = 330.0
BOUNDARY_Y: Final = 160.0
CROSS_X: Final = 230.0
ER_TOP: Final = 1.0
ER_BOTTOM: Final = 4.0
THETA_TOP: Final = math.radians(20)          # con la perpendicular, como en el capítulo
LINE_UP: Final = 140.0                       # px de línea en el aire
LINE_DOWN: Final = 190.0                     # px de línea en el dieléctrico
E_TOP: Final = 110.0                         # px del campo en el aire
DECOMP_X: Final = 440.0                      # donde se dibuja la descomposición
NOTE: Final = TextStyle(size=SMALL_SIZE, color=MUTE, anchor="start")


def theta_bottom() -> float:
    """tan θ2 = tan θ1 · ε2/ε1: en el material de mayor εr la línea se tumba."""
    return math.atan(math.tan(THETA_TOP) * ER_BOTTOM / ER_TOP)


def components(below: bool) -> tuple[float, float]:
    """Componentes (tangencial, normal) del campo en píxeles a cada lado de la frontera."""
    tangential = E_TOP * math.sin(THETA_TOP)
    normal = E_TOP * math.cos(THETA_TOP)
    return tangential, normal * (ER_TOP / ER_BOTTOM if below else 1.0)


def draw_decomposition(c: Canvas, y0: float, below: bool) -> None:
    t, n = components(below)
    origin = (DECOMP_X, y0)
    c.arrow([origin, (DECOMP_X + t, y0)], color=YEL)
    c.arrow([origin, (DECOMP_X, y0 + n)], color=BLUE)
    c.arrow([origin, (DECOMP_X + t, y0 + n)], color=INK, width=THIN)
    c.line([(DECOMP_X + t, y0), (DECOMP_X + t, y0 + n)], color=MUTE, width=THIN, dashed=True)


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    c.rect(0, BOUNDARY_Y, WIDTH, HEIGHT - BOUNDARY_Y, tone=ACCENT, radius=0)
    c.line([(0, BOUNDARY_Y), (WIDTH, BOUNDARY_Y)], color=INK)
    start = (CROSS_X - LINE_UP * math.sin(THETA_TOP), BOUNDARY_Y - LINE_UP * math.cos(THETA_TOP))
    t2 = theta_bottom()
    end = (CROSS_X + LINE_DOWN * math.sin(t2), BOUNDARY_Y + LINE_DOWN * math.cos(t2))
    c.arrow([start, (CROSS_X, BOUNDARY_Y)], color=INK)
    c.arrow([(CROSS_X, BOUNDARY_Y), end], color=INK)
    c.line([(CROSS_X, BOUNDARY_Y - 110), (CROSS_X, BOUNDARY_Y + 110)], color=MUTE, width=THIN,
           dashed=True)
    c.text(CROSS_X - 30, BOUNDARY_Y - 60, "θ1 = 20°", TextStyle(size=SMALL_SIZE, anchor="end"))
    c.text(CROSS_X + 8, BOUNDARY_Y + 80, f"θ2 = {decimal(math.degrees(t2), 1)}°",
           TextStyle(size=SMALL_SIZE, anchor="start"))
    c.text(12, 20, "aire, εr = 1", NOTE)
    c.text(12, BOUNDARY_Y + 20, "dieléctrico, εr = 4", NOTE)
    draw_decomposition(c, 30.0, below=False)
    draw_decomposition(c, BOUNDARY_Y + 30, below=True)
    c.text(DECOMP_X - 6, 60, "E normal", TextStyle(size=SMALL_SIZE, anchor="end", color=BLUE))
    c.text(DECOMP_X + 20, 18, "E tangencial (igual)", TextStyle(size=SMALL_SIZE, color=YEL))
    c.text(DECOMP_X - 6, BOUNDARY_Y + 44, "E normal / 4",
           TextStyle(size=SMALL_SIZE, anchor="end", color=BLUE))
    return c.render()
