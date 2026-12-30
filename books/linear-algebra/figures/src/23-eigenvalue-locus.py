"""Capítulo 23: los autovalores del RLC serie al subir R de 0 a 1000 Ω, en el plano complejo."""

from typing import Final

from figures.calc_common import dot
from figures.la_svd_rlc_model import R_CRITICAL, R_OVER, R_UNDER, eigenvalues
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, BLUE_BG, INK, YEL
from figures.svg import Canvas

UNIT: Final = 1e4                     # los ejes van en unidades de 10⁴ s⁻¹ (ω₀ = 1)
AX: Final = Plot(60, 40, 550, 150, (-10.5, 0.5), (-1.5, 1.5))
SAMPLES: Final = 400
DIGITS: Final = 5
MARKED: Final = ((R_UNDER, "20 Ω", (0.15, 0.25), (0,)), (R_CRITICAL, "200 Ω", (-0.3, 0.3), (0,)),
                 (R_OVER, "1000 Ω", (-0.3, 0.3), (0, 1)))   # qué autovalores se rotulan


def _scaled(z: complex) -> tuple[float, float]:
    return round(z.real / UNIT, DIGITS), round(z.imag / UNIT, DIGITS)


def draw() -> str:
    c = Canvas(640, 250)
    lo_x = AX.x_range[0]
    lo_y, hi_y = AX.y_range
    c.polygon([AX.px(lo_x, lo_y), AX.px(0.0, lo_y), AX.px(0.0, hi_y), AX.px(lo_x, hi_y)],
              fill=BLUE_BG)
    AX.frame(c, ticks((-10, -8, -6, -4, -2, 0)), ticks((-1, 0, 1)),
             "parte real (10⁴ s⁻¹)", "parte imaginaria (10⁴ s⁻¹)", x_grid=True)
    rs = [R_OVER * k / SAMPLES for k in range(SAMPLES + 1)]
    for branch in (0, 1):
        complex_part = [_scaled(eigenvalues(r)[branch]) for r in rs if r <= R_CRITICAL]
        real_part = [_scaled(eigenvalues(r)[branch]) for r in rs if r >= R_CRITICAL]
        AX.curve(c, complex_part, color=BLUE)
        AX.curve(c, real_part, color=YEL)
    for r, name, (dx, dy), labelled in MARKED:
        for branch, z in enumerate(eigenvalues(r)):
            x, y = _scaled(z)
            dot(AX, c, x, y, color=INK)
            if branch in labelled:
                AX.note(c, x + dx, y + dy, name, color=INK)
    return c.render()
