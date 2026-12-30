"""Capítulo 16: regiones de estabilidad de los métodos explícitos (arriba) e implícitos (abajo).

Las de arriba se sombrean donde |R(z)| <= 1; abajo, el semiplano izquierdo, común a los tres
métodos implícitos, va sombreado, y cada curva es el borde de su región: Euler implícito y BDF2
son inestables solo dentro de la suya, y el trapecio, a la derecha del eje imaginario.
"""

import math
from typing import Final

from figures.calc_func import AxisNames, origin_axes, title
from figures.calc_labels import legend
from figures.em_fields import Grid
from figures.ode_num_rk import DORMAND_PRINCE
from figures.ode_num_stiff import bdf2_locus, r_euler, r_rk4, r_tableau, stable_outline
from figures.plot_axes import Plot, spaced, ticks
from figures.style import BLUE, BLUE_BG, INK, MUTE, STROKE, YEL
from figures.svg import Canvas

SCALE: Final = 40.0
X_SPAN: Final = (-4.5, 4.5)
Y_SPAN: Final = (-4.0, 4.0)
WIDTH: Final = SCALE * (X_SPAN[1] - X_SPAN[0])
HEIGHT: Final = SCALE * (Y_SPAN[1] - Y_SPAN[0])
TOP: Final = Plot(40.0, 50.0, WIDTH, HEIGHT, X_SPAN, Y_SPAN)
BOTTOM: Final = Plot(40.0, 450.0, WIDTH, HEIGHT, X_SPAN, Y_SPAN)
GRID: Final = Grid(-4.5, 4.5, -4.0, 4.0, 181, 161)
FILL_OPACITY: Final = 0.3
LOCUS_POINTS: Final = 240
TICKS: Final = ticks([-4, -2, 2, 4])
NAMES: Final = AxisNames("Re z", "Im z")


def r_backward_inverse(z: complex) -> complex:
    """1/R(z) de Euler implícito: |R| = 1 donde |1 - z| = 1, sin dividir entre cero."""
    return 1 - z


def explicit_panel(c: Canvas) -> None:
    regions = ((r_euler, MUTE, "Euler"), (r_rk4, YEL, "RK4"),
               (r_tableau(DORMAND_PRINCE), BLUE, "Dormand-Prince 5(4)"))
    for r, color, _ in reversed(regions):
        for line in stable_outline(r, GRID):
            pixels = [TOP.px(x, y) for x, y in line]
            c.polygon(pixels, fill=color, opacity=FILL_OPACITY)
            c.line(pixels, color=color, width=STROKE)
    origin_axes(TOP, c, TICKS, TICKS, NAMES, color=INK)
    title(c, TOP.left - 30, 20, "Explícitos: estables dentro de su región (acotada)")
    legend(c, TOP.left + 250, TOP.top + 20, [(text, color) for _, color, text in regions],
           backdrop=True)




def draw() -> str:
    c = Canvas(460, 830)
    explicit_panel(c)
    half = BOTTOM.x(0.0) - BOTTOM.left
    c.polygon([(BOTTOM.left, BOTTOM.top), (BOTTOM.left + half, BOTTOM.top),
               (BOTTOM.left + half, BOTTOM.bottom), (BOTTOM.left, BOTTOM.bottom)], fill=BLUE_BG)
    for line in stable_outline(r_backward_inverse, GRID):
        c.line([BOTTOM.px(x, y) for x, y in line], color=MUTE, width=STROKE)
    locus = [bdf2_locus(t) for t in spaced(0.0, 2 * math.pi, LOCUS_POINTS)]
    c.line([BOTTOM.px(x, y) for x, y in locus], color=BLUE, width=STROKE)
    origin_axes(BOTTOM, c, TICKS, TICKS, NAMES, color=INK)
    c.line([BOTTOM.px(0.0, Y_SPAN[0]), BOTTOM.px(0.0, Y_SPAN[1])], color=YEL, width=3.0)
    title(c, BOTTOM.left - 30, 420, "Implícitos: estables en todo el semiplano izquierdo")
    BOTTOM.note(c, -4.3, -3.4, "estable con cualquier h", color=BLUE)
    legend(c, BOTTOM.left + 200, BOTTOM.top + 20,
           [("Euler implícito: inestable dentro", MUTE), ("trapecio: borde = eje imaginario", YEL),
            ("BDF2: inestable dentro", BLUE)], backdrop=True)
    return c.render()
