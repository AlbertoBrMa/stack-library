"""Capítulo 15: nube de (A, B) de 2000 calibraciones simuladas y sus elipses de 1 y 2 sigma."""

from typing import Final

from figures.calc_common import dot
from figures.la_space_model import A_IEC, B_IEC
from figures.plot_axes import Plot, ticks
from figures.prob_plot import scatter
from figures.prob_stat_reg_model import (
    coefficient_covariance,
    ellipse_points,
    inside_fraction,
    reference_fit,
    repeated_coefficients,
)
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

A_SCALE: Final = 1e3
B_SCALE: Final = 1e7
AX: Final = Plot(80, 30, 520, 290, (3.875, 3.945), (-7.2, -4.4))
CROSS: Final = 7.0
SIGMA: Final = "\N{GREEK SMALL LETTER SIGMA}"
LEVELS: Final = (1.0, 2.0)
NORM_LABEL: Final = (3.918, -5.45)
MINE_LABEL: Final = (3.913, -5.15)


def _scaled(points: list[tuple[float, float]]) -> list[tuple[float, float]]:
    return [(a * A_SCALE, b * B_SCALE) for a, b in points]


def _cross(c: Canvas, x: float, y: float) -> None:
    px, py = AX.px(x, y)
    c.line([(px - CROSS, py), (px + CROSS, py)], color=YEL, width=2.0)
    c.line([(px, py - CROSS), (px, py + CROSS)], color=YEL, width=2.0)


def _callout(c: Canvas, point: tuple[float, float], at: tuple[float, float], text: str) -> None:
    c.line([AX.px(*point), AX.px(*at)], color=MUTE, width=1.0)
    AX.label(c, *at, text)


def draw() -> str:
    c = Canvas(640, 380)
    AX.frame(c, ticks((3.88, 3.89, 3.90, 3.91, 3.92, 3.93, 3.94), digits=2),
             ticks((-7.0, -6.5, -6.0, -5.5, -5.0, -4.5), digits=1),
             "A (\N{MULTIPLICATION SIGN}10\N{SUPERSCRIPT MINUS}\N{SUPERSCRIPT THREE})",
             "B (\N{MULTIPLICATION SIGN}10\N{SUPERSCRIPT MINUS}\N{SUPERSCRIPT SEVEN})")
    cloud = repeated_coefficients()
    scatter(c, AX, _scaled(cloud), color=BLUE, radius=1.2)
    cov, center = coefficient_covariance(), (A_IEC, B_IEC)
    shares = []
    for k in LEVELS:
        AX.curve(c, _scaled(ellipse_points(cov, center, k)), color=INK, width=1.8)
        shares.append(round(100 * inside_fraction(cloud, cov, center, k)))
    norm = (A_IEC * A_SCALE, B_IEC * B_SCALE)
    _cross(c, *norm)
    c0, c1, c2 = reference_fit().coef
    mine = (c1 / c0 * A_SCALE, c2 / c0 * B_SCALE)
    dot(AX, c, *mine, color=YEL, hollow=True, r=5.0)
    _callout(c, norm, NORM_LABEL, "norma IEC 60751")
    _callout(c, mine, MINE_LABEL, "calibración del capítulo")
    AX.note(c, 3.913, -4.55, f"elipses del método delta, {SIGMA}²·(AᵀA)⁻¹:", color=MUTE)
    AX.note(c, 3.913, -4.72, f"dentro de 1{SIGMA}, {shares[0]} % de los puntos", color=INK)
    AX.note(c, 3.913, -4.89, f"dentro de 2{SIGMA}, {shares[1]} %", color=INK)
    return c.render()
